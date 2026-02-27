from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Any
from sqlmodel import select
from ..db import get_session
from ..models import Library, LibraryItem, Template, GenerationRun, GeneratedPrompt
from ..schemas import ChatRequest, ChatResponse, GeneratedPromptOut, PlaceholderMapping
import random
import json
import re
from ..llm import generate_rewrite, get_settings
from ..auth import AuthContext, get_auth_context
from ..billing import enforce_usage_limits, record_usage

router = APIRouter(prefix="/chat", tags=["chat"])

# Intent recognition keywords mapping
INTENT_KEYWORDS = {
    "person": ["man", "woman", "girl", "boy", "mom", "dad", "parent", "homeowner", "customer"],
    "mood": ["happy", "excited", "thoughtful", "skeptical", "surprised", "confident"],
    "room": ["bedroom", "living room", "kitchen", "bathroom", "office", "home"],
    "lighting": ["lamp", "daylight", "sunlight", "warm", "cool", "bright"],
    "time": ["morning", "afternoon", "evening", "night", "late night"],
    "speech_style": ["casual", "energetic", "soft spoken", "excited", "conversational"],
}

def infer_libraries_from_message(message: str, workspace_id: int) -> Dict[str, str]:
    """
    Infer which libraries are relevant based on keywords in the message.
    Returns a dict mapping placeholder names to library names.
    """
    message_lower = message.lower()
    inferred = {}
    
    # Get all available libraries
    with get_session() as s:
        libs = s.exec(select(Library).where(Library.workspace_id == workspace_id)).all()
        lib_names = {lib.name for lib in libs}
    
    # Match keywords to infer libraries
    for lib_name, keywords in INTENT_KEYWORDS.items():
        if lib_name in lib_names:
            for keyword in keywords:
                if keyword.lower() in message_lower:
                    inferred[lib_name] = lib_name
                    break
    
    return inferred

def build_placeholder_mapping(
    template_body: str,
    inferred_libs: Dict[str, str],
    workspace_id: int,
) -> Dict[str, PlaceholderMapping]:
    """
    Map template placeholders to libraries.
    """
    placeholders = re.findall(r'\{([^}]+)\}', template_body)
    mapping = {}
    
    for placeholder in placeholders:
        # Try exact match
        if placeholder in inferred_libs:
            mapping[placeholder] = PlaceholderMapping(library=placeholder)
        # Try to find a matching library
        elif placeholder in inferred_libs.values():
            mapping[placeholder] = PlaceholderMapping(library=placeholder)
        # Use first inferred library as fallback
        elif inferred_libs:
            default_lib = list(inferred_libs.values())[0]
            mapping[placeholder] = PlaceholderMapping(library=default_lib)
        # Last resort: try to find any available library
        else:
            with get_session() as s:
                first_lib = s.exec(
                    select(Library).where(Library.workspace_id == workspace_id)
                ).first()
                if first_lib:
                    mapping[placeholder] = PlaceholderMapping(library=first_lib.name)
    
    return mapping

def pick_from_library(libname: str, workspace_id: int, strategy: str = "random"):
    """Pick a random item from a library"""
    with get_session() as s:
        lib = s.exec(
            select(Library).where(
                Library.name == libname,
                Library.workspace_id == workspace_id,
            )
        ).first()
        if not lib:
            raise HTTPException(status_code=400, detail=f"Library '{libname}' not found")
        items = s.exec(
            select(LibraryItem).where(
                LibraryItem.library_id == lib.id,
                LibraryItem.workspace_id == workspace_id,
            )
        ).all()
        if not items:
            raise HTTPException(status_code=400, detail=f"Library '{libname}' has no items")
        weights = [it.weight if it.weight else 1.0 for it in items]
        choice = random.choices(items, weights=weights, k=1)[0]
        return choice.text

def fill_template(
    body: str,
    mapping: Dict[str, PlaceholderMapping],
    workspace_id: int,
    seed: Any = None,
):
    """Fill template with random library items"""
    variables = {}
    for key, cfg in mapping.items():
        libname = cfg.library
        variables[key] = pick_from_library(libname, workspace_id, cfg.strategy)
    
    prompt = body
    for k, v in variables.items():
        prompt = prompt.replace(f"{{{k}}}", v)
    
    return prompt, variables

@router.post("/", response_model=ChatResponse)
async def chat(req: ChatRequest, ctx: AuthContext = Depends(get_auth_context)):
    """
    Process a natural language chat message and generate prompts.
    Automatically infers intent, maps to libraries, and generates prompts.
    """
    try:
        enforce_usage_limits(ctx, req.count)
        # Get template
        with get_session() as s:
            template = s.exec(select(Template).where(Template.workspace_id == ctx.workspace_id)).first()
            if not template:
                raise HTTPException(status_code=404, detail="No templates found")
        
        # Infer libraries
        inferred_libs = infer_libraries_from_message(req.message, ctx.workspace_id)
        library_mappings = build_placeholder_mapping(template.body, inferred_libs, ctx.workspace_id)
        
        # If no mappings found, use defaults
        if not library_mappings:
            with get_session() as s:
                libs = s.exec(select(Library).where(Library.workspace_id == ctx.workspace_id)).all()
                if libs:
                    for placeholder in re.findall(r'\{([^}]+)\}', template.body):
                        library_mappings[placeholder] = PlaceholderMapping(library=libs[0].name)
        
        with get_session() as s:
            # Create generation run
            run = GenerationRun(
                workspace_id=ctx.workspace_id,
                template_id=template.id,
                mode="llm" if req.use_llm_polish else "mix",
                count=req.count
            )
            s.add(run)
            s.commit()
            s.refresh(run)
            
            # Generate prompts
            prompts_out = []
            for i in range(req.count):
                base_prompt, variables = fill_template(template.body, library_mappings, ctx.workspace_id)
                
                final_prompt = base_prompt
                if req.use_llm_polish:
                    try:
                        instruction = (
                            "Rewrite the following UGC prompt to be natural and authentic. "
                            "Keep it believable, casual, and relatable. "
                            "Return ONLY the final prompt text.\n\n"
                            f"Base prompt:\n{base_prompt}\n"
                        )
                        llm_out = await generate_rewrite(
                            instruction,
                            {
                                **get_settings(ctx.workspace_id),
                                "temperature": req.temperature,
                                "max_tokens": 400,
                            }
                        )
                        final_prompt = llm_out.strip().strip('"')
                    except Exception:
                        pass  # Use base prompt if LLM fails
                
                # Save to database
                gp = GeneratedPrompt(
                    workspace_id=ctx.workspace_id,
                    run_id=run.id,
                    index=i,
                    prompt_text=final_prompt,
                    variables_json=json.dumps(variables)
                )
                s.add(gp)
                prompts_out.append(GeneratedPromptOut(
                    index=i,
                    prompt_text=final_prompt,
                    variables=variables
                ))
            
            s.commit()
        record_usage(ctx, "chat_request", req.count)
        
        # Build response
        response_text = f"Generated {req.count} UGC prompts based on your request: {req.message[:50]}..."
        inferred_libs_str = {k: v for k, v in inferred_libs.items()}
        
        return ChatResponse(
            response_text=response_text,
            prompts=prompts_out,
            inferred_template=template.name,
            inferred_libraries=inferred_libs_str if inferred_libs_str else None
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")
