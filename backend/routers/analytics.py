from typing import Dict, Any, Optional, List

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, conint
from sqlmodel import select

from ..auth import AuthContext, get_auth_context
from ..db import get_session
from ..models import GeneratedPrompt, PromptFeedback, GenerationRun

router = APIRouter(prefix="/analytics", tags=["analytics"])


class FeedbackIn(BaseModel):
    generated_prompt_id: int
    rating: conint(ge=1, le=5)  # type: ignore[valid-type]
    notes: Optional[str] = None


@router.post("/feedback")
def submit_feedback(payload: FeedbackIn, ctx: AuthContext = Depends(get_auth_context)):
    with get_session() as s:
        gp = s.get(GeneratedPrompt, payload.generated_prompt_id)
        if not gp or gp.workspace_id != ctx.workspace_id:
            raise HTTPException(status_code=404, detail="Generated prompt not found")

        fb = PromptFeedback(
            workspace_id=ctx.workspace_id,
            generated_prompt_id=payload.generated_prompt_id,
            rating=int(payload.rating),
            notes=payload.notes,
        )
        s.add(fb)
        s.commit()
        s.refresh(fb)
        return {"id": fb.id, "status": "ok"}


@router.get("/summary")
def summary(ctx: AuthContext = Depends(get_auth_context)) -> Dict[str, Any]:
    with get_session() as s:
        runs = s.exec(
            select(GenerationRun).where(GenerationRun.workspace_id == ctx.workspace_id)
        ).all()
        feedback_rows = s.exec(
            select(PromptFeedback).where(PromptFeedback.workspace_id == ctx.workspace_id)
        ).all()

    avg_quality = None
    quality_values = [r.average_quality_score for r in runs if r.average_quality_score is not None]
    if quality_values:
        avg_quality = round(sum(quality_values) / len(quality_values), 2)

    avg_feedback = None
    if feedback_rows:
        avg_feedback = round(sum(f.rating for f in feedback_rows) / len(feedback_rows), 2)

    return {
        "workspace": ctx.workspace_name,
        "total_runs": len(runs),
        "avg_generation_quality": avg_quality,
        "feedback_count": len(feedback_rows),
        "avg_feedback_rating": avg_feedback,
    }


@router.get("/top-prompts")
def top_prompts(
    min_quality: int = 7,
    limit: int = 20,
    ctx: AuthContext = Depends(get_auth_context),
) -> List[Dict[str, Any]]:
    with get_session() as s:
        rows = s.exec(
            select(GeneratedPrompt).where(
                GeneratedPrompt.workspace_id == ctx.workspace_id,
                GeneratedPrompt.quality_score >= min_quality,
            )
        ).all()
    rows = sorted(rows, key=lambda r: (r.quality_score or 0, r.created_at), reverse=True)[:limit]
    return [
        {
            "id": r.id,
            "run_id": r.run_id,
            "quality_score": r.quality_score,
            "prompt_text": r.prompt_text,
            "created_at": r.created_at,
        }
        for r in rows
    ]
