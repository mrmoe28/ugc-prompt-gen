from typing import Literal

from fastapi import APIRouter, Depends, Header, Request
from pydantic import BaseModel, HttpUrl

from ..auth import AuthContext, get_auth_context
from ..stripe_billing import (
    cancel_subscription_at_period_end,
    create_billing_portal_session,
    create_checkout_session,
    handle_stripe_webhook,
    workspace_subscription_snapshot,
)

router = APIRouter(prefix="/billing", tags=["billing"])


class CheckoutIn(BaseModel):
    plan: Literal["pro", "team"]
    success_url: HttpUrl
    cancel_url: HttpUrl


class PortalIn(BaseModel):
    return_url: HttpUrl


@router.post("/stripe/checkout-session")
def stripe_checkout(payload: CheckoutIn, ctx: AuthContext = Depends(get_auth_context)):
    return create_checkout_session(
        ctx=ctx,
        plan=payload.plan,
        success_url=str(payload.success_url),
        cancel_url=str(payload.cancel_url),
    )


@router.post("/stripe/portal-session")
def stripe_portal(payload: PortalIn, ctx: AuthContext = Depends(get_auth_context)):
    return create_billing_portal_session(ctx=ctx, return_url=str(payload.return_url))


@router.post("/stripe/cancel")
def stripe_cancel(ctx: AuthContext = Depends(get_auth_context)):
    return cancel_subscription_at_period_end(ctx)


@router.get("/subscription")
def subscription_status(ctx: AuthContext = Depends(get_auth_context)):
    return workspace_subscription_snapshot(ctx)


@router.post("/stripe/webhook")
async def stripe_webhook(
    request: Request,
    stripe_signature: str = Header(default="", alias="stripe-signature"),
):
    payload = await request.body()
    return handle_stripe_webhook(payload, stripe_signature)
