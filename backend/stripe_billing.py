import os
from datetime import datetime
from typing import Any

from fastapi import HTTPException
from sqlmodel import select

from .auth import AuthContext
from .billing import apply_plan_to_workspace
from .db import get_session
from .models import Workspace, PlanTier


def _stripe():
    try:
        import stripe  # type: ignore
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Stripe SDK missing: {exc}")

    secret_key = os.getenv("STRIPE_SECRET_KEY")
    if not secret_key:
        raise HTTPException(status_code=500, detail="STRIPE_SECRET_KEY is not configured")
    stripe.api_key = secret_key
    return stripe


def _price_for_plan(plan: str) -> str:
    if plan == PlanTier.pro.value:
        price = os.getenv("STRIPE_PRICE_PRO")
    elif plan == PlanTier.team.value:
        price = os.getenv("STRIPE_PRICE_TEAM")
    else:
        raise HTTPException(status_code=400, detail="Only pro/team upgrades are supported")
    if not price:
        raise HTTPException(status_code=500, detail=f"Missing Stripe price config for plan '{plan}'")
    return price


def _plan_from_price_id(price_id: str | None) -> str:
    if not price_id:
        return PlanTier.free.value
    if price_id == os.getenv("STRIPE_PRICE_PRO"):
        return PlanTier.pro.value
    if price_id == os.getenv("STRIPE_PRICE_TEAM"):
        return PlanTier.team.value
    return PlanTier.free.value


def _period_end_from_subscription(sub: dict[str, Any]) -> datetime | None:
    raw = sub.get("current_period_end")
    if not raw:
        return None
    try:
        return datetime.utcfromtimestamp(int(raw))
    except Exception:
        return None


def _ensure_customer_for_workspace(workspace_id: int) -> str:
    stripe = _stripe()
    with get_session() as s:
        ws = s.get(Workspace, workspace_id)
        if not ws:
            raise HTTPException(status_code=404, detail="Workspace not found")
        if ws.stripe_customer_id:
            return ws.stripe_customer_id
        customer = stripe.Customer.create(
            name=ws.name,
            metadata={"workspace_id": str(workspace_id)},
        )
        ws.stripe_customer_id = customer["id"]
        s.add(ws)
        s.commit()
        return customer["id"]


def create_checkout_session(
    ctx: AuthContext,
    plan: str,
    success_url: str,
    cancel_url: str,
) -> dict[str, str]:
    stripe = _stripe()
    price_id = _price_for_plan(plan)
    customer_id = _ensure_customer_for_workspace(ctx.workspace_id)

    metadata = {
        "workspace_id": str(ctx.workspace_id),
        "target_plan": plan,
    }
    session = stripe.checkout.Session.create(
        mode="subscription",
        customer=customer_id,
        success_url=success_url,
        cancel_url=cancel_url,
        line_items=[{"price": price_id, "quantity": 1}],
        metadata=metadata,
        allow_promotion_codes=True,
        subscription_data={"metadata": metadata},
    )
    return {"id": session["id"], "url": session["url"]}


def create_billing_portal_session(ctx: AuthContext, return_url: str) -> dict[str, str]:
    stripe = _stripe()
    customer_id = _ensure_customer_for_workspace(ctx.workspace_id)
    portal = stripe.billing_portal.Session.create(
        customer=customer_id,
        return_url=return_url,
    )
    return {"url": portal["url"]}


def cancel_subscription_at_period_end(ctx: AuthContext) -> dict[str, Any]:
    stripe = _stripe()
    with get_session() as s:
        ws = s.get(Workspace, ctx.workspace_id)
        if not ws:
            raise HTTPException(status_code=404, detail="Workspace not found")
        if not ws.stripe_subscription_id:
            raise HTTPException(status_code=400, detail="No active subscription found")

        sub = stripe.Subscription.modify(
            ws.stripe_subscription_id,
            cancel_at_period_end=True,
        )
        ws.subscription_status = sub.get("status", ws.subscription_status)
        ws.current_period_end = _period_end_from_subscription(sub)
        s.add(ws)
        s.commit()

        return {
            "ok": True,
            "cancel_at_period_end": sub.get("cancel_at_period_end", True),
            "current_period_end": ws.current_period_end,
            "subscription_status": ws.subscription_status,
        }


def workspace_subscription_snapshot(ctx: AuthContext) -> dict[str, Any]:
    with get_session() as s:
        ws = s.get(Workspace, ctx.workspace_id)
        if not ws:
            raise HTTPException(status_code=404, detail="Workspace not found")
        return {
            "workspace": ws.name,
            "plan": ws.plan.value if hasattr(ws.plan, "value") else str(ws.plan),
            "subscription_status": ws.subscription_status,
            "stripe_customer_id": ws.stripe_customer_id,
            "stripe_subscription_id": ws.stripe_subscription_id,
            "current_period_end": ws.current_period_end,
        }


def _update_workspace_for_subscription(subscription: dict[str, Any]):
    customer_id = subscription.get("customer")
    if not customer_id:
        return

    status = subscription.get("status", "inactive")
    sub_id = subscription.get("id")
    period_end = _period_end_from_subscription(subscription)
    price_id = None
    items = (((subscription.get("items") or {}).get("data")) or [])
    if items:
        price_id = ((items[0].get("price") or {}).get("id"))
    plan = _plan_from_price_id(price_id)
    if status not in {"active", "trialing", "past_due"}:
        plan = PlanTier.free.value

    with get_session() as s:
        ws = s.exec(select(Workspace).where(Workspace.stripe_customer_id == customer_id)).first()
        if not ws:
            return
        ws.stripe_subscription_id = sub_id
        ws.subscription_status = status
        ws.current_period_end = period_end
        s.add(ws)
        s.commit()
        apply_plan_to_workspace(
            ws.id or 0,
            plan=plan,
            subscription_status=status,
            current_period_end=period_end,
        )


def _checkout_completed(session_obj: dict[str, Any]):
    workspace_id = ((session_obj.get("metadata") or {}).get("workspace_id"))
    customer_id = session_obj.get("customer")
    subscription_id = session_obj.get("subscription")
    if not workspace_id or not customer_id:
        return
    try:
        ws_id = int(workspace_id)
    except ValueError:
        return

    with get_session() as s:
        ws = s.get(Workspace, ws_id)
        if not ws:
            return
        ws.stripe_customer_id = customer_id
        if subscription_id:
            ws.stripe_subscription_id = subscription_id
            ws.subscription_status = "active"
        s.add(ws)
        s.commit()


def handle_stripe_webhook(payload: bytes, signature: str) -> dict[str, Any]:
    stripe = _stripe()
    endpoint_secret = os.getenv("STRIPE_WEBHOOK_SECRET")
    if not endpoint_secret:
        raise HTTPException(status_code=500, detail="STRIPE_WEBHOOK_SECRET is not configured")

    try:
        event = stripe.Webhook.construct_event(payload=payload, sig_header=signature, secret=endpoint_secret)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid webhook signature: {exc}")

    event_type = event.get("type")
    data_object = ((event.get("data") or {}).get("object")) or {}

    if event_type == "checkout.session.completed":
        _checkout_completed(data_object)
    elif event_type in {"customer.subscription.created", "customer.subscription.updated", "customer.subscription.deleted"}:
        _update_workspace_for_subscription(data_object)

    return {"received": True, "event_type": event_type}
