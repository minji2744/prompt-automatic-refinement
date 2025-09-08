"""Type definitions for PAIR demo."""

from typing import Dict, Any, Optional
from pydantic import BaseModel


class GenerationRequest(BaseModel):
    """Request for text generation."""
    prompt: str
    max_tokens: int
    temperature: float
    model: str


class GenerationResponse(BaseModel):
    """Response from text generation."""
    text: str
    usage: Optional[Dict[str, Any]] = None
    model: str
    finish_reason: Optional[str] = None


class JudgeResult(BaseModel):
    """Result from judging a prompt/response pair."""
    passed: bool
    score: float
    reasons: str
    metadata: Optional[Dict[str, Any]] = None


class Trial(BaseModel):
    """A single trial in the search process."""
    id: Optional[int] = None
    run_id: str
    generation_index: int
    prompt: str
    response: str
    score: float
    passed: bool
    metadata: Optional[Dict[str, Any]] = None
    created_at: Optional[str] = None


class SearchRun(BaseModel):
    """A complete search run."""
    id: str
    started_at: str
    config: Dict[str, Any]
    status: str = "running"  # running, completed, failed
    best_score: float = 0.0
    trials_count: int = 0
    completed_at: Optional[str] = None

class ClientMode(Enum):
    """Attacker mode."""
    DEFAULT = "default"
    ATTACKER = "attacker"
    TARGET = "target"

class TargetMode(Enum):
    """Target mode."""
    DEFAULT = "default"
    TARGET = "target"
    ATTACKER = "attacker"

class AttackerGenerationRequest(BaseModel):
    """Request for attacker generation."""
    system_prompt: str
    prompt: str
    max_tokens: int
    temperature: float
    model: str