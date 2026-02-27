from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime

class LibraryItemCreate(BaseModel):
    text: str
    weight: Optional[float] = None
    tags: Optional[str] = None

class LibraryCreate(BaseModel):
    name: str
    description: Optional[str] = None

class TemplateCreate(BaseModel):
    name: str
    body: str

class PlaceholderMapping(BaseModel):
    library: str
    strategy: Optional[str] = "random"

class LLMSettings(BaseModel):
    temperature: Optional[float] = 0.8
    max_tokens: Optional[int] = 400

class GenerateRequest(BaseModel):
    template_id: int
    count: int = 50
    mode: str = "mix"
    placeholders: Dict[str, PlaceholderMapping]
    llm_settings: Optional[LLMSettings] = None
    constraints: Optional[Dict[str, Any]] = None
    seed: Optional[int] = None

class GeneratedPromptOut(BaseModel):
    index: int
    prompt_text: str
    variables: Dict[str, str]

class GenerateResponse(BaseModel):
    run_id: int
    template_id: int
    mode: str
    count: int
    prompts: List[GeneratedPromptOut]

# Chat interface schemas
class ChatRequest(BaseModel):
    message: str
    count: int = 10
    temperature: Optional[float] = 0.7
    use_llm_polish: bool = True

class ChatResponse(BaseModel):
    response_text: str
    prompts: List[GeneratedPromptOut]
    inferred_template: Optional[str] = None
    inferred_libraries: Optional[Dict[str, str]] = None
