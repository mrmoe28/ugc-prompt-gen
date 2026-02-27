from sqlmodel import SQLModel, create_engine, Session
import os
from dotenv import load_dotenv
from sqlalchemy import text

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./ugc_prompt_gen.db")
engine = create_engine(DATABASE_URL, echo=False)


def _ensure_column(table: str, column: str, ddl: str):
    # Lightweight migration helper for SQLite dev/prototype environments.
    with engine.begin() as conn:
        rows = conn.execute(text(f"PRAGMA table_info({table})")).fetchall()
        col_names = {r[1] for r in rows}
        if column not in col_names:
            conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {ddl}"))


def _run_lightweight_migrations():
    if not DATABASE_URL.startswith("sqlite"):
        return

    _ensure_column("library", "workspace_id", "workspace_id INTEGER")
    _ensure_column("libraryitem", "workspace_id", "workspace_id INTEGER")
    _ensure_column("template", "workspace_id", "workspace_id INTEGER")
    _ensure_column("template", "current_version", "current_version INTEGER DEFAULT 1")
    _ensure_column("generationrun", "workspace_id", "workspace_id INTEGER")
    _ensure_column("generationrun", "average_quality_score", "average_quality_score FLOAT")
    _ensure_column("generatedprompt", "workspace_id", "workspace_id INTEGER")
    _ensure_column("generatedprompt", "quality_score", "quality_score INTEGER")
    _ensure_column("conversation", "workspace_id", "workspace_id INTEGER")
    _ensure_column("chatmessage", "workspace_id", "workspace_id INTEGER")
    _ensure_column("workspace", "stripe_customer_id", "stripe_customer_id TEXT")
    _ensure_column("workspace", "stripe_subscription_id", "stripe_subscription_id TEXT")
    _ensure_column("workspace", "subscription_status", "subscription_status TEXT DEFAULT 'inactive'")
    _ensure_column("workspace", "current_period_end", "current_period_end DATETIME")


def init_db():
    SQLModel.metadata.create_all(engine)
    _run_lightweight_migrations()

def get_session():
    return Session(engine)
