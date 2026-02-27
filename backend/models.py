from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List
from datetime import datetime
from enum import Enum


class PlanTier(str, Enum):
    free = "free"
    pro = "pro"
    team = "team"


class Workspace(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    plan: PlanTier = Field(default=PlanTier.free)
    monthly_prompt_limit: int = Field(default=500)
    monthly_request_limit: int = Field(default=100)
    stripe_customer_id: Optional[str] = Field(default=None, index=True)
    stripe_subscription_id: Optional[str] = Field(default=None, index=True)
    subscription_status: str = Field(default="inactive")
    current_period_end: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ApiKey(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    workspace_id: int = Field(foreign_key="workspace.id")
    name: str
    key_hash: str
    active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)

class Library(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    workspace_id: Optional[int] = Field(default=None, foreign_key="workspace.id", index=True)
    name: str
    description: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    items: List["LibraryItem"] = Relationship(back_populates="library")

class LibraryItem(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    library_id: int = Field(foreign_key="library.id")
    workspace_id: Optional[int] = Field(default=None, foreign_key="workspace.id", index=True)
    text: str
    weight: Optional[float] = None
    tags: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    library: Optional[Library] = Relationship(back_populates="items")

class Template(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    workspace_id: Optional[int] = Field(default=None, foreign_key="workspace.id", index=True)
    name: str
    body: str
    current_version: int = Field(default=1)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class TemplateVersion(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    template_id: int = Field(foreign_key="template.id", index=True)
    workspace_id: Optional[int] = Field(default=None, foreign_key="workspace.id", index=True)
    version: int
    body: str
    note: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class GenerationRun(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    workspace_id: Optional[int] = Field(default=None, foreign_key="workspace.id", index=True)
    template_id: Optional[int] = Field(foreign_key="template.id")
    mode: str
    count: int
    seed: Optional[int] = None
    average_quality_score: Optional[float] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

class GeneratedPrompt(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    workspace_id: Optional[int] = Field(default=None, foreign_key="workspace.id", index=True)
    run_id: Optional[int] = Field(foreign_key="generationrun.id")
    index: int
    prompt_text: str
    variables_json: str
    quality_score: Optional[int] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

class Conversation(SQLModel, table=True):
    """Chat conversation thread"""
    id: Optional[int] = Field(default=None, primary_key=True)
    workspace_id: Optional[int] = Field(default=None, foreign_key="workspace.id", index=True)
    title: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    messages: List["ChatMessage"] = Relationship(back_populates="conversation")

class ChatMessage(SQLModel, table=True):
    """Individual message in a conversation"""
    id: Optional[int] = Field(default=None, primary_key=True)
    workspace_id: Optional[int] = Field(default=None, foreign_key="workspace.id", index=True)
    conversation_id: int = Field(foreign_key="conversation.id")
    role: str  # "user" or "assistant"
    content: str  # The message text
    metadata_json: Optional[str] = None  # JSON with temperature, count, etc.
    prompts_json: Optional[str] = None  # Generated prompts if assistant message
    created_at: datetime = Field(default_factory=datetime.utcnow)
    conversation: Optional[Conversation] = Relationship(back_populates="messages")


class LLMSettings(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    workspace_id: int = Field(foreign_key="workspace.id", unique=True, index=True)
    provider: str = Field(default="ollama")
    ollama_base_url: str = Field(default="http://localhost:11434")
    ollama_model: str = Field(default="llama3.1:8b")
    lm_studio_base_url: str = Field(default="http://localhost:1234/v1")
    lm_studio_model: str = Field(default="local-model")
    openai_base_url: str = Field(default="http://localhost:1234/v1")
    openai_model: str = Field(default="local-model")
    temperature: float = Field(default=0.8)
    max_tokens: int = Field(default=1000)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class UsageEvent(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    workspace_id: int = Field(foreign_key="workspace.id", index=True)
    event_type: str = Field(index=True)  # generate_request | chat_request
    request_count: int = Field(default=1)
    prompt_count: int = Field(default=0)
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)


class PromptFeedback(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    workspace_id: int = Field(foreign_key="workspace.id", index=True)
    generated_prompt_id: int = Field(foreign_key="generatedprompt.id", index=True)
    rating: int  # 1-5
    notes: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)
