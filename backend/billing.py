from datetime import datetime, timezone

from fastapi import HTTPException
from sqlmodel import select

from .auth import AuthContext
from .db import get_session
from .models import UsageEvent, Workspace, PlanTier


PLAN_LIMITS: dict[str, tuple[int, int]] = {
    PlanTier.free.value: (500, 100),
    PlanTier.pro.value: (10_000, 2_500),
    PlanTier.team.value: (100_000, 20_000),
}


def _month_start_utc() -> datetime:
    now = datetime.now(timezone.utc)
    return datetime(now.year, now.month, 1, tzinfo=timezone.utc).replace(tzinfo=None)


def _workspace_month_usage(workspace_id: int) -> tuple[int, int]:
    month_start = _month_start_utc()
    with get_session() as s:
        events = s.exec(
            select(UsageEvent).where(
                UsageEvent.workspace_id == workspace_id,
                UsageEvent.created_at >= month_start,
            )
        ).all()
    total_requests = sum(e.request_count for e in events)
    total_prompts = sum(e.prompt_count for e in events)
    return total_requests, total_prompts


def enforce_usage_limits(ctx: AuthContext, incoming_prompt_count: int):
    req_used, prompts_used = _workspace_month_usage(ctx.workspace_id)

    if req_used + 1 > ctx.monthly_request_limit:
        raise HTTPException(
            status_code=402,
            detail="Monthly request limit reached. Upgrade your plan.",
        )
    if prompts_used + incoming_prompt_count > ctx.monthly_prompt_limit:
        raise HTTPException(
            status_code=402,
            detail="Monthly prompt limit reached. Upgrade your plan.",
        )


def record_usage(ctx: AuthContext, event_type: str, prompt_count: int):
    with get_session() as s:
        s.add(
            UsageEvent(
                workspace_id=ctx.workspace_id,
                event_type=event_type,
                request_count=1,
                prompt_count=max(0, int(prompt_count)),
            )
        )
        s.commit()


def get_usage_snapshot(ctx: AuthContext) -> dict:
    req_used, prompts_used = _workspace_month_usage(ctx.workspace_id)
    return {
        "workspace": ctx.workspace_name,
        "plan": ctx.plan,
        "request_limit": ctx.monthly_request_limit,
        "requests_used": req_used,
        "prompt_limit": ctx.monthly_prompt_limit,
        "prompts_used": prompts_used,
        "requests_remaining": max(0, ctx.monthly_request_limit - req_used),
        "prompts_remaining": max(0, ctx.monthly_prompt_limit - prompts_used),
    }


def apply_plan_to_workspace(
    workspace_id: int,
    plan: str,
    subscription_status: str | None = None,
    current_period_end: datetime | None = None,
):
    normalized_plan = plan if plan in PLAN_LIMITS else PlanTier.free.value
    prompt_limit, request_limit = PLAN_LIMITS[normalized_plan]
    with get_session() as s:
        ws = s.get(Workspace, workspace_id)
        if not ws:
            raise HTTPException(status_code=404, detail="Workspace not found")
        ws.plan = PlanTier(normalized_plan)
        ws.monthly_prompt_limit = prompt_limit
        ws.monthly_request_limit = request_limit
        if subscription_status is not None:
            ws.subscription_status = subscription_status
        if current_period_end is not None or subscription_status == "canceled":
            ws.current_period_end = current_period_end
        s.add(ws)
        s.commit()
