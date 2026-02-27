from fastapi import APIRouter, HTTPException, Depends
from typing import List, Optional, Dict, Any, Tuple
from sqlmodel import select, Session
from datetime import datetime
import json
import re
import random

from ..db import get_session, engine
from ..models import (
    Conversation, ChatMessage, Library, LibraryItem, Template,
    GenerationRun, GeneratedPrompt
)
from ..schemas import GeneratedPromptOut
from ..llm import generate_rewrite, get_settings
from ..relevance import (
    build_generation_spec, validate_prompt, score_prompt
)
from ..text_cleanup import cleanup_prompt
from ..auth import AuthContext, get_auth_context
from ..billing import enforce_usage_limits, record_usage

from pydantic import BaseModel

# Constants for validation and retry logic
MAX_TRIES_PER_ROW = 2  # Reduced for faster processing with slow LM Studio
MIN_SCORE = 6

def enhance_prompt_without_llm(base_prompt: str, message: str) -> str:
    """Enhance prompt without LLM by adding UGC-specific details."""
    enhancements = [
        " Speak naturally as if sharing with a friend, not reading a script.",
        " Show genuine emotional reaction - smile, nod, or eyes lighting up.",
        " Use hand gestures to emphasize points. Keep movements authentic and organic.",
        " Pause for 1-2 seconds before the call-to-action to build anticipation.",
        " Make eye contact with the camera. Lean in slightly for intimacy.",
        " Include a brief moment of hesitation or thinking to feel more real.",
        " Use transitions like 'the best part is' or 'but wait' to keep viewers engaged.",
        " Show the product or details from multiple angles in quick cuts.",
    ]
    
    # Add 1-2 enhancements based on message content
    import random
    selected = random.sample(enhancements, min(2, len(enhancements)))
    
    enhanced = base_prompt
    for enhancement in selected:
        enhanced += enhancement
    
    return enhanced

class ChatMessageRequest(BaseModel):
    message: str
    count: int = 10
    temperature: float = 0.7
    use_llm_polish: bool = True

router = APIRouter(prefix="/chat", tags=["chat"])

# Intent keywords for auto-detection
INTENT_KEYWORDS = {
    "person": ["man", "woman", "girl", "boy", "mom", "dad", "parent", "homeowner", "customer", "person"],
    "mood": ["happy", "excited", "thoughtful", "skeptical", "surprised", "confident"],
    "room": ["bedroom", "living room", "kitchen", "bathroom", "office", "home"],
    "lighting": ["lamp", "daylight", "sunlight", "warm", "cool", "bright"],
    "time": ["morning", "afternoon", "evening", "night", "late night"],
    "speech_style": ["casual", "energetic", "soft spoken", "excited", "conversational"],
}

def infer_libraries_from_message(message: str, session: Session, workspace_id: int) -> Dict[str, str]:
    """Infer relevant libraries based on keywords in message."""
    message_lower = message.lower()
    inferred = {}
    
    # Get all available libraries
    libs = session.exec(select(Library).where(Library.workspace_id == workspace_id)).all()
    lib_names = {lib.name for lib in libs}
    
    # Match keywords
    for lib_name, keywords in INTENT_KEYWORDS.items():
        if lib_name in lib_names:
            for keyword in keywords:
                if keyword.lower() in message_lower:
                    inferred[lib_name] = lib_name
                    break
    
    return inferred

def select_best_template(session: Session, inferred_libs: Dict[str, str], workspace_id: int) -> Optional[Template]:
    """Select best template based on inferred libraries."""
    template = session.exec(select(Template).where(Template.workspace_id == workspace_id)).first()
    if template:
        return template
    return None

def build_placeholder_mapping(
    template_body: str,
    inferred_libs: Dict[str, str],
    session: Session,
    workspace_id: int,
) -> Dict[str, Dict[str, str]]:
    """Map template placeholders to libraries by matching placeholder name or inferred type."""
    placeholders = re.findall(r'\{([^}]+)\}', template_body)
    mapping = {}
    
    # Get all available library names
    all_libs = session.exec(select(Library).where(Library.workspace_id == workspace_id)).all()
    lib_name_map = {lib.name: lib for lib in all_libs}
    
    for placeholder in placeholders:
        # First try exact match: placeholder name matches a library name
        if placeholder in lib_name_map:
            mapping[placeholder] = {"library": placeholder, "strategy": "random"}
        # Then try inferred match: placeholder is in inferred libraries
        elif placeholder in inferred_libs:
            mapping[placeholder] = {"library": inferred_libs[placeholder], "strategy": "random"}
        # Otherwise find a library (prefer any available, don't reuse inferred)
        elif all_libs:
            # Use any available library other than already mapped ones
            used_libs = {m.get("library") for m in mapping.values()}
            available = [lib for lib in all_libs if lib.name not in used_libs]
            if available:
                mapping[placeholder] = {"library": available[0].name, "strategy": "random"}
            else:
                # Last resort: use first available library
                mapping[placeholder] = {"library": all_libs[0].name, "strategy": "random"}
    
    return mapping

def pick_from_library(session: Session, libname: str, workspace_id: int, used_items: set = None) -> str:
    """Pick random item from library, avoiding items already used in this prompt."""
    if used_items is None:
        used_items = set()
    
    lib = session.exec(
        select(Library).where(
            Library.name == libname,
            Library.workspace_id == workspace_id,
        )
    ).first()
    if not lib:
        raise HTTPException(status_code=400, detail=f"Library '{libname}' not found")
    
    items = session.exec(
        select(LibraryItem).where(
            LibraryItem.library_id == lib.id,
            LibraryItem.workspace_id == workspace_id,
        )
    ).all()
    if not items:
        raise HTTPException(status_code=400, detail=f"Library '{libname}' has no items")
    
    # Filter out items already used in this prompt
    available_items = [it for it in items if it.text not in used_items]
    
    # If all items used, allow reuse but prioritize unused
    if not available_items:
        available_items = items
    
    weights = [it.weight if it.weight else 1.0 for it in available_items]
    choice = random.choices(available_items, weights=weights, k=1)[0]
    used_items.add(choice.text)
    return choice.text

def fill_template(
    session: Session,
    body: str,
    mapping: Dict[str, Dict[str, str]],
    workspace_id: int,
) -> Tuple[str, Dict[str, str]]:
    """Fill template with random library items, avoiding duplicates within the same prompt."""
    variables = {}
    used_items = set()  # Track used items per prompt to avoid duplicates
    
    for key, cfg in mapping.items():
        libname = cfg.get("library")
        variables[key] = pick_from_library(session, libname, workspace_id, used_items)
    
    prompt = body
    for k, v in variables.items():
        prompt = prompt.replace(f"{{{k}}}", v)
    
    return prompt, variables

@router.post("/conversations")
def create_conversation(
    title: Optional[str] = None,
    ctx: AuthContext = Depends(get_auth_context),
) -> Dict[str, Any]:
    """Create a new conversation."""
    with get_session() as session:
        conv = Conversation(workspace_id=ctx.workspace_id, title=title or "New Chat")
        session.add(conv)
        session.commit()
        session.refresh(conv)
        return {"id": conv.id, "title": conv.title, "created_at": conv.created_at}

@router.get("/conversations")
def list_conversations(ctx: AuthContext = Depends(get_auth_context)) -> List[Dict[str, Any]]:
    """List all conversations."""
    with get_session() as session:
        convs = session.exec(
            select(Conversation).where(
                Conversation.workspace_id == ctx.workspace_id
            ).order_by(Conversation.created_at.desc())
        ).all()
        return [
            {
                "id": c.id,
                "title": c.title,
                "created_at": c.created_at,
                "updated_at": c.updated_at,
                "message_count": len(c.messages) if c.messages else 0,
            }
            for c in convs
        ]

@router.get("/conversations/{conversation_id}")
def get_conversation(
    conversation_id: int,
    ctx: AuthContext = Depends(get_auth_context),
) -> Dict[str, Any]:
    """Get conversation with all messages."""
    with get_session() as session:
        conv = session.get(Conversation, conversation_id)
        if not conv or conv.workspace_id != ctx.workspace_id:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        messages = []
        for msg in (conv.messages or []):
            msg_dict = {
                "id": msg.id,
                "role": msg.role,
                "content": msg.content,
                "created_at": msg.created_at,
            }
            if msg.prompts_json:
                try:
                    msg_dict["prompts"] = json.loads(msg.prompts_json)
                except:
                    msg_dict["prompts"] = []
            messages.append(msg_dict)
        
        return {
            "id": conv.id,
            "title": conv.title,
            "created_at": conv.created_at,
            "updated_at": conv.updated_at,
            "messages": messages,
        }

@router.post("/conversations/{conversation_id}/message")
async def post_message(
    conversation_id: int,
    req: ChatMessageRequest,
    ctx: AuthContext = Depends(get_auth_context),
) -> Dict[str, Any]:
    """Post a message and get AI response with generated prompts."""
    message = req.message
    count = req.count
    temperature = req.temperature
    use_llm_polish = req.use_llm_polish
    
    enforce_usage_limits(ctx, count)
    with get_session() as session:
        # Verify conversation exists
        conv = session.get(Conversation, conversation_id)
        if not conv or conv.workspace_id != ctx.workspace_id:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        # Save user message
        user_msg = ChatMessage(
            workspace_id=ctx.workspace_id,
            conversation_id=conversation_id,
            role="user",
            content=message,
            metadata_json=json.dumps({"count": count, "temperature": temperature, "use_llm_polish": use_llm_polish}),
        )
        session.add(user_msg)
        session.commit()
        
        try:
            # Build generation spec from user message for validation
            generation_spec = build_generation_spec(message)
            
            # Infer intent and select template
            inferred_libs = infer_libraries_from_message(message, session, ctx.workspace_id)
            template = select_best_template(session, inferred_libs, ctx.workspace_id)
            
            if not template:
                raise HTTPException(status_code=400, detail="No templates available")
            
            # Build placeholder mapping
            mapping = build_placeholder_mapping(template.body, inferred_libs, session, ctx.workspace_id)
            
            # Generate prompts with validation and retry loop
            prompts_out = []
            quality_scores = []
            for i in range(count):
                best_prompt = None
                best_score = 0
                best_variables = {}
                
                # Retry loop: find best base prompt WITHOUT LLM (fast validation/retry)
                for attempt in range(MAX_TRIES_PER_ROW):
                    try:
                        # Generate base prompt
                        base_prompt, variables = fill_template(
                            session, template.body, mapping, ctx.workspace_id
                        )
                        
                        # Clean up repetition
                        cleaned_prompt = cleanup_prompt(base_prompt)
                        
                        # Validate the prompt (fast check without LLM)
                        is_valid, issues = validate_prompt(cleaned_prompt, generation_spec)
                        score = score_prompt(cleaned_prompt, generation_spec)
                        
                        # Keep track of best attempt so far
                        if score > best_score:
                            best_score = score
                            best_prompt = cleaned_prompt
                            best_variables = variables
                        
                        # If validation passes, we have our base - break to apply LLM polish
                        if is_valid:
                            break
                        
                    except Exception as e:
                        # Log attempt failure but continue retrying
                        continue
                
                # Now apply LLM polish ONCE to the best prompt we found
                final_prompt = best_prompt or "Error generating prompt"
                if use_llm_polish and best_prompt:
                    try:
                        # Apply LLM polish with constrained rewrite (do this once, not in retry loop)
                        required_phrases = generation_spec.get("required_phrases", [])
                        constraint_text = ""
                        if required_phrases:
                            constraint_text = f"\nConstraints:\n- Must mention: {', '.join(required_phrases)}"
                        
                        instruction = (
                            f"SYSTEM: You rewrite UGC video prompts. Preserve intent and required phrases. "
                            f"Do NOT add new personas. Do NOT change service/topic. "
                            f"Return ONLY the final prompt text.\n\n"
                            f"User request: {message}\n"
                            f"{constraint_text}\n\n"
                            f"Base prompt to rewrite:\n{best_prompt}\n\n"
                            f"Rewrite this as a detailed UGC script. Keep it believable and authentic."
                        )
                        llm_out = await generate_rewrite(
                            instruction,
                            {
                                **get_settings(ctx.workspace_id),
                                "temperature": temperature,
                                "max_tokens": 800,
                            }
                        )
                        final_prompt = llm_out.strip().strip('"')
                    except Exception as e:
                        # Fall back to enhancement without LLM if polish fails
                        final_prompt = enhance_prompt_without_llm(best_prompt, message)
                
                # Add final prompt to output
                prompts_out.append({
                    "index": i,
                    "prompt_text": final_prompt,
                    "variables": best_variables,
                    "quality_score": best_score,
                })
                quality_scores.append(best_score)
            
            # Save assistant message with prompts
            response_text = f"Generated {count} UGC prompts for: {message[:60]}..."
            assistant_msg = ChatMessage(
                workspace_id=ctx.workspace_id,
                conversation_id=conversation_id,
                role="assistant",
                content=response_text,
                prompts_json=json.dumps(prompts_out),
                metadata_json=json.dumps({
                    "template_id": template.id,
                    "template_name": template.name,
                    "inferred_libraries": inferred_libs,
                    "count": count,
                    "temperature": temperature,
                }),
            )
            session.add(assistant_msg)
            run = GenerationRun(
                workspace_id=ctx.workspace_id,
                template_id=template.id,
                mode="llm" if use_llm_polish else "mix",
                count=count,
                average_quality_score=(
                    sum(quality_scores) / len(quality_scores) if quality_scores else None
                ),
            )
            session.add(run)
            
            # Update conversation
            conv.updated_at = datetime.utcnow()
            if conv.title == "New Chat":
                conv.title = message[:50]
            
            session.commit()
            session.refresh(assistant_msg)
            record_usage(ctx, "chat_request", count)
            
            return {
                "message_id": assistant_msg.id,
                "response_text": response_text,
                "prompts": prompts_out,
                "inferred_libraries": inferred_libs,
                "template_name": template.name,
            }
        
        except HTTPException:
            session.rollback()
            raise
        except Exception as e:
            session.rollback()
            raise HTTPException(status_code=500, detail=f"Error: {str(e)}")

@router.delete("/conversations/{conversation_id}")
def delete_conversation(
    conversation_id: int,
    ctx: AuthContext = Depends(get_auth_context),
) -> Dict[str, str]:
    """Delete a conversation."""
    with get_session() as session:
        conv = session.get(Conversation, conversation_id)
        if not conv or conv.workspace_id != ctx.workspace_id:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        session.delete(conv)
        session.commit()
        return {"status": "deleted"}
