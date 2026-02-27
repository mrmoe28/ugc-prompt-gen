from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
import os
from dotenv import load_dotenv
from .db import init_db
from .routers import libraries, templates, generate, chat, conversation, analytics, subscriptions
from .models import Library, LibraryItem, Template
from .auth import get_auth_context, AuthContext, ensure_bootstrap_workspace
from .billing import get_usage_snapshot

load_dotenv()
app = FastAPI(title="UGC Prompt Generator")

origins = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:5174").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(libraries.router)
app.include_router(templates.router)
app.include_router(generate.router)
app.include_router(chat.router)
app.include_router(conversation.router)
app.include_router(analytics.router)
app.include_router(subscriptions.router)

@app.on_event("startup")
def on_startup():
    init_db()
    default_key = ensure_bootstrap_workspace()
    # seed defaults if empty
    from .db import get_session
    from sqlalchemy import func, select
    with get_session() as s:
        libs = s.scalars(select(func.count(Library.id))).first()
        if not libs or libs == 0:
            from .models import Workspace
            ws = s.exec(select(Workspace)).first()
            if ws and ws.id:
                seed_data(s, ws.id)
    print(f"Bootstrapped API key: {default_key}")

def seed_data(s, workspace_id: int):
    # minimal seed
    default_libs = {
        "person": ["young woman", "young man", "mom", "dad"],
        "makeup_state": ["no makeup", "light makeup", "natural look"],
        "mood": ["happy", "thoughtful", "excited"],
        "room": ["bedroom", "living room", "kitchen"],
        "lighting": ["soft warm lamp", "dim night lamp", "cool daylight"],
        "time": ["night", "evening", "late night"],
        "speech_style": ["casual", "energetic", "soft spoken"],
        "hook": ["You won't believe this", "Quick tip", "Listen up"],
        "value_line": ["this changed my life", "saved me time", "felt so easy"],
        "cta": ["check it out", "try it now", "link in bio"],
        "micro_imperfection": ["pauses", "laughs", "hair tuck"]
    }
    for name, items in default_libs.items():
        lib = Library(workspace_id=workspace_id, name=name, description=f"Seed library {name}")
        s.add(lib)
        s.commit()
        s.refresh(lib)
        for it in items:
            s.add(LibraryItem(library_id=lib.id, workspace_id=workspace_id, text=it))
    s.commit()
    tpl = Template(
        workspace_id=workspace_id,
        name="UGC Night Bedroom",
        body='Vertical 9:16 UGC-style selfie video. A {person}, {makeup_state}, {mood}, standing in a {lighting} {room} at {time}. Natural smartphone camera feel, slight hand movement. She speaks {speech_style}: "{hook} {value_line} {cta}"',
    )
    s.add(tpl)
    s.commit()


@app.get("/config")
def get_config():
    import os
    return {
        "llm_provider": os.getenv("LLM_PROVIDER", "ollama"),
        "ollama_model": os.getenv("OLLAMA_MODEL", "llama3.1:8b"),
        "openai_base_url": os.getenv("OPENAI_BASE_URL", "http://localhost:1234/v1")
    }


@app.get("/settings")
def get_settings(ctx: AuthContext = Depends(get_auth_context)):
    """Get current LLM settings"""
    from .llm import get_settings
    return get_settings(ctx.workspace_id)


@app.post("/settings")
def update_settings(settings: dict, ctx: AuthContext = Depends(get_auth_context)):
    """Update LLM settings"""
    from .llm import update_settings
    return update_settings(ctx.workspace_id, settings)


@app.post("/test-llm")
async def test_llm(payload: dict, ctx: AuthContext = Depends(get_auth_context)):
    """Test LLM connection with provided config"""
    from .llm import generate_rewrite
    from .llm import get_settings
    prompt = payload.get('prompt', 'Hello')
    config = payload.get('config', {})
    
    try:
        # Merge config with temperature override for test
        persisted = get_settings(ctx.workspace_id)
        test_config = {**persisted, **config, "temperature": 0.2, "max_tokens": 50}
        response = await generate_rewrite(prompt, test_config)
        return {"response": response, "status": "success"}
    except Exception as e:
        return {"error": str(e), "status": "error"}


@app.get("/billing/usage")
def usage(ctx: AuthContext = Depends(get_auth_context)):
    return get_usage_snapshot(ctx)
