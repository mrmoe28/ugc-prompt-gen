import os
import httpx
from typing import Dict, Any
from dotenv import load_dotenv
from sqlmodel import select

from .db import get_session
from .models import LLMSettings

load_dotenv()
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.1:8b")
LM_STUDIO_BASE_URL = os.getenv("LM_STUDIO_BASE_URL", "http://localhost:1234/v1")
LM_STUDIO_MODEL = os.getenv("LM_STUDIO_MODEL", "local-model")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "http://localhost:1234/v1")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "local-model")

_default_settings = {
    "provider": LLM_PROVIDER,
    "ollama_base_url": OLLAMA_BASE_URL,
    "ollama_model": OLLAMA_MODEL,
    "lm_studio_base_url": LM_STUDIO_BASE_URL,
    "lm_studio_model": LM_STUDIO_MODEL,
    "openai_base_url": OPENAI_BASE_URL,
    "openai_model": OPENAI_MODEL,
    "temperature": 0.8,
    "max_tokens": 1000,
}


def _ensure_settings_row(workspace_id: int) -> LLMSettings:
    with get_session() as s:
        row = s.exec(select(LLMSettings).where(LLMSettings.workspace_id == workspace_id)).first()
        if not row:
            row = LLMSettings(workspace_id=workspace_id)
            s.add(row)
            s.commit()
            s.refresh(row)
        return row


def get_settings(workspace_id: int) -> Dict[str, Any]:
    row = _ensure_settings_row(workspace_id)
    return {
        "provider": row.provider,
        "ollama_base_url": row.ollama_base_url,
        "ollama_model": row.ollama_model,
        "lm_studio_base_url": row.lm_studio_base_url,
        "lm_studio_model": row.lm_studio_model,
        "openai_base_url": row.openai_base_url,
        "openai_model": row.openai_model,
        "temperature": row.temperature,
        "max_tokens": row.max_tokens,
    }


def update_settings(workspace_id: int, settings: Dict[str, Any]) -> Dict[str, Any]:
    row = _ensure_settings_row(workspace_id)
    with get_session() as s:
        row = s.exec(select(LLMSettings).where(LLMSettings.workspace_id == workspace_id)).first()
        if not row:
            row = LLMSettings(workspace_id=workspace_id)
        for key in _default_settings.keys():
            if key in settings and settings[key] is not None and hasattr(row, key):
                setattr(row, key, settings[key])
        s.add(row)
        s.commit()
        s.refresh(row)
    return get_settings(workspace_id)


async def call_ollama(prompt: str, settings: Dict[str, Any]):
    """Call Ollama API for text generation"""
    url = f"{settings.get('ollama_base_url', OLLAMA_BASE_URL)}/api/generate"
    payload = {
        "model": settings.get("ollama_model", OLLAMA_MODEL),
        "prompt": prompt,
        "max_tokens": settings.get("max_tokens", 400),
        "temperature": settings.get("temperature", 0.8),
        "stream": False,
    }
    async with httpx.AsyncClient(timeout=60.0) as client:
        r = await client.post(url, json=payload)
        r.raise_for_status()
        data = r.json()
        # Ollama returns a response field with the generated text
        if isinstance(data, dict) and "response" in data:
            return data["response"]
        return data.get("output", "") if isinstance(data, dict) else str(data)


async def call_lm_studio(prompt: str, settings: Dict[str, Any]):
    """Call LM Studio OpenAI-compatible API"""
    url = f"{settings.get('lm_studio_base_url', LM_STUDIO_BASE_URL)}/chat/completions"
    payload = {
        "model": settings.get("lm_studio_model", LM_STUDIO_MODEL),
        "messages": [{"role": "user", "content": prompt}],
        "temperature": settings.get("temperature", 0.8),
        "max_tokens": settings.get("max_tokens", 400),
    }
    async with httpx.AsyncClient(timeout=60.0) as client:
        r = await client.post(url, json=payload)
        r.raise_for_status()
        data = r.json()
        # Extract text from OpenAI-compatible response
        choices = data.get("choices") or []
        if choices:
            msg = choices[0].get("message") or {}
            return msg.get("content", "")
        return data.get("text", "")


async def call_openai_compatible(prompt: str, settings: Dict[str, Any]):
    """Call OpenAI-compatible API"""
    url = f"{settings.get('openai_base_url', OPENAI_BASE_URL)}/chat/completions"
    payload = {
        "model": settings.get("openai_model", OPENAI_MODEL),
        "messages": [{"role": "user", "content": prompt}],
        "temperature": settings.get("temperature", 0.8),
        "max_tokens": settings.get("max_tokens", 400),
    }
    async with httpx.AsyncClient(timeout=60.0) as client:
        r = await client.post(url, json=payload)
        r.raise_for_status()
        data = r.json()
        # Extract text
        choices = data.get("choices") or []
        if choices:
            msg = choices[0].get("message") or {}
            return msg.get("content", "")
        return data.get("text", "")


async def generate_rewrite(base_prompt: str, llm_settings: Dict[str, Any] | None = None):
    """Generate rewrite using configured LLM provider"""
    settings = {**_default_settings, **(llm_settings or {})}
    provider = settings.get("provider", "ollama")
    
    if provider == "ollama":
        return await call_ollama(base_prompt, settings)
    elif provider == "lm-studio":
        return await call_lm_studio(base_prompt, settings)
    else:  # openai-compatible
        return await call_openai_compatible(base_prompt, settings)

