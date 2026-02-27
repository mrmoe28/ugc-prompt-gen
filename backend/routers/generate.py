from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Any
from sqlmodel import select
from ..db import get_session
from ..models import Library, LibraryItem, Template, GenerationRun, GeneratedPrompt
from ..schemas import GenerateRequest, GenerateResponse, GeneratedPromptOut
import random
import json
from ..llm import generate_rewrite, get_settings
from ..relevance import validate_prompt, score_prompt
from ..text_cleanup import cleanup_prompt
from ..auth import AuthContext, get_auth_context
from ..billing import enforce_usage_limits, record_usage

# Constants for validation and retry logic
MAX_TRIES_PER_ROW = 2  # Reduced for faster processing with slow LM Studio
MIN_SCORE = 6

def enhance_prompt_without_llm(base_prompt: str) -> str:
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
    
    # Add 1-2 enhancements
    selected = random.sample(enhancements, min(2, len(enhancements)))
    
    enhanced = base_prompt
    for enhancement in selected:
        enhanced += enhancement
    
    return enhanced

router = APIRouter(prefix="/generate", tags=["generate"])


def pick_from_library(libname: str, workspace_id: int, strategy: str = "random", used_items: set = None):
    with get_session() as s:
        if used_items is None:
            used_items = set()
        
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
        
        # Filter out items already used in this prompt
        available_items = [it for it in items if it.text not in used_items]
        
        # If all items used, allow reuse
        if not available_items:
            available_items = items
        
        # simple weight support
        weights = [it.weight if it.weight else 1.0 for it in available_items]
        choice = random.choices(available_items, weights=weights, k=1)[0]
        used_items.add(choice.text)
        return choice.text


def fill_template(body: str, mapping: Dict[str, Any], workspace_id: int, seed: Any = None, used_items: set = None):
    # mapping maps placeholder -> {library: name}
    if used_items is None:
        used_items = set()
    
    variables = {}
    for key, cfg in mapping.items():
        libname = cfg.get("library")
        variables[key] = pick_from_library(libname, workspace_id, cfg.get("strategy", "random"), used_items)
    # replace {placeholder}
    prompt = body
    for k, v in variables.items():
        prompt = prompt.replace(f"{{{k}}}", v)
    return prompt, variables

@router.post("/", response_model=GenerateResponse)
async def generate(req: GenerateRequest, ctx: AuthContext = Depends(get_auth_context)):
    # seed
    if req.seed is not None:
        random.seed(req.seed)
    enforce_usage_limits(ctx, req.count)

    with get_session() as s:
        template = s.get(Template, req.template_id)
        if not template or template.workspace_id != ctx.workspace_id:
            raise HTTPException(status_code=404, detail="Template not found")

        run = GenerationRun(
            workspace_id=ctx.workspace_id,
            template_id=template.id,
            mode=req.mode,
            count=req.count,
            seed=req.seed,
        )
        s.add(run)
        s.commit()
        s.refresh(run)

        run_id = run.id or 0
        prompts_out = []
        quality_scores = []
        
        # Create minimal spec for validation (no user message for /generate endpoint)
        minimal_spec = {
            "required_phrases": [],
            "persona_tag": None,
            "topic_keywords": [],
            "tone_tags": [],
        }
        
        for i in range(req.count):
            best_prompt = None
            best_score = 0
            best_variables = {}
            
            # Retry loop: find best base prompt WITHOUT LLM (fast validation/retry)
            for attempt in range(MAX_TRIES_PER_ROW):
                try:
                    # Generate base prompt
                    base_prompt, variables = fill_template(
                        template.body,
                        {k: v.dict() for k, v in req.placeholders.items()},
                        ctx.workspace_id,
                    )
                    
                    # Clean up repetition
                    cleaned_prompt = cleanup_prompt(base_prompt)
                    
                    # Score the base prompt for quality (fast check without LLM)
                    score = score_prompt(cleaned_prompt, minimal_spec)
                    
                    # Keep track of best attempt
                    if score > best_score:
                        best_score = score
                        best_prompt = cleaned_prompt
                        best_variables = variables
                    
                    # If score is acceptable, break to apply LLM polish
                    if score >= MIN_SCORE:
                        break
                    
                except Exception as e:
                    continue
            
            # Now apply LLM polish ONCE to the best prompt we found
            final_prompt = best_prompt or "Error generating prompt"
            if req.mode == "llm" and best_prompt:
                try:
                    instruction = (
                        "You are a professional UGC (User Generated Content) script writer. "
                        "Expand and enhance the following base prompt into a detailed, engaging, "
                        "and professional UGC script. The script should:\n"
                        "- Be 2-4 sentences long with vivid, descriptive language\n"
                        "- Include specific actions, emotions, and reactions the actor should portray\n"
                        "- Feel natural, authentic, and conversational (like real user content)\n"
                        "- Include details about tone, pacing, and emotional beats\n"
                        "- Specify what the viewer should see (setting, products, reactions)\n"
                        "- Be believable and relatable, avoiding overly polished or scripted language\n"
                        "- Preserve 'Vertical 9:16', 'UGC selfie feel', real home setting elements\n"
                        "- Make it compelling enough to capture attention in the first few seconds\n"
                        "- Do NOT add new personas or duplicate existing ones\n\n"
                        f"Base prompt:\n{best_prompt}\n\n"
                        "Now write the expanded, detailed UGC script. Return ONLY the final script, no additional commentary."
                    )
                    persisted = get_settings(ctx.workspace_id)
                    override = req.llm_settings.dict() if req.llm_settings else {}
                    llm_out = await generate_rewrite(instruction, {**persisted, **override})
                    final_prompt = llm_out.strip().strip('"')
                except Exception as e:
                    # Fall back to best cleaned prompt if polish fails
                    final_prompt = best_prompt
            
            # Add final prompt to output
            prompts_out.append(
                GeneratedPromptOut(index=i, prompt_text=final_prompt, variables=best_variables)
            )
            gp = GeneratedPrompt(
                workspace_id=ctx.workspace_id,
                run_id=run_id,
                index=i,
                prompt_text=final_prompt,
                variables_json=json.dumps(best_variables)
                ,
                quality_score=best_score,
            )
            s.add(gp)
            quality_scores.append(best_score)
        
        run.average_quality_score = (
            sum(quality_scores) / len(quality_scores) if quality_scores else None
        )
        s.add(run)
        s.commit()
        record_usage(ctx, "generate_request", req.count)
        return GenerateResponse(run_id=run_id, template_id=template.id or 0, mode=req.mode, count=req.count, prompts=prompts_out)
