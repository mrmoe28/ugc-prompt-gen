import hashlib
import os
import secrets
from dataclasses import dataclass
from typing import Optional

from fastapi import Header, HTTPException
from sqlmodel import select

from .db import get_session
from .models import ApiKey, Workspace, PlanTier, LLMSettings


@dataclass
class AuthContext:
    workspace_id: int
    workspace_name: str
    plan: str
    monthly_prompt_limit: int
    monthly_request_limit: int


def hash_api_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


def _create_workspace_defaults(workspace: Workspace):
    with get_session() as s:
        cfg = s.exec(select(LLMSettings).where(LLMSettings.workspace_id == workspace.id)).first()
        if not cfg:
            s.add(LLMSettings(workspace_id=workspace.id))
            s.commit()


def ensure_bootstrap_workspace() -> str:
    default_name = os.getenv("DEFAULT_WORKSPACE_NAME", "Default Workspace")
    default_key = os.getenv("DEFAULT_API_KEY", "ugc-dev-key-change-me")

    with get_session() as s:
        ws = s.exec(select(Workspace).where(Workspace.name == default_name)).first()
        if not ws:
            ws = Workspace(
                name=default_name,
                plan=PlanTier.free,
                monthly_prompt_limit=int(os.getenv("DEFAULT_MONTHLY_PROMPT_LIMIT", "500")),
                monthly_request_limit=int(os.getenv("DEFAULT_MONTHLY_REQUEST_LIMIT", "100")),
            )
            s.add(ws)
            s.commit()
            s.refresh(ws)

        key_hash = hash_api_key(default_key)
        existing = s.exec(
            select(ApiKey).where(
                ApiKey.workspace_id == ws.id,
                ApiKey.key_hash == key_hash,
            )
        ).first()
        if not existing:
            s.add(ApiKey(workspace_id=ws.id, name="default", key_hash=key_hash, active=True))
            s.commit()

    _create_workspace_defaults(ws)
    return default_key


def create_api_key(workspace_id: int, name: str = "generated") -> str:
    raw = "ugc_" + secrets.token_urlsafe(24)
    with get_session() as s:
        s.add(ApiKey(workspace_id=workspace_id, name=name, key_hash=hash_api_key(raw), active=True))
        s.commit()
    return raw


def get_auth_context(x_api_key: Optional[str] = Header(default=None)) -> AuthContext:
    if not x_api_key:
        raise HTTPException(status_code=401, detail="Missing X-API-Key header")

    hashed = hash_api_key(x_api_key)
    with get_session() as s:
        key = s.exec(
            select(ApiKey).where(
                ApiKey.key_hash == hashed,
                ApiKey.active == True,
            )
        ).first()
        if not key:
            raise HTTPException(status_code=401, detail="Invalid API key")

        ws = s.get(Workspace, key.workspace_id)
        if not ws:
            raise HTTPException(status_code=401, detail="Workspace not found")

        return AuthContext(
            workspace_id=ws.id or 0,
            workspace_name=ws.name,
            plan=ws.plan.value if hasattr(ws.plan, "value") else str(ws.plan),
            monthly_prompt_limit=ws.monthly_prompt_limit,
            monthly_request_limit=ws.monthly_request_limit,
        )
