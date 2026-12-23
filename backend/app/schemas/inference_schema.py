"""Platform-admin-only diagnostics; does not expose candidate assessment decisions."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.inference.contracts import Complexity


class GenerationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    prompt: str = Field(min_length=1, max_length=12000)
    complexity: Complexity | None = None
    max_new_tokens: int = Field(default=128, ge=1, le=384)


class GenerationOutput(BaseModel):
    text: str
    model_key: str
    model_id: str
    prompt_tokens: int
    completion_tokens: int
    latency_seconds: float
    attempts: int
    used_fallback: bool


class JSONExampleRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    prompt: str = Field(min_length=1, max_length=4000)


class JSONExampleOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    summary: str = Field(min_length=1, max_length=600)
    keywords: list[str] = Field(max_length=10)


class VoiceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=4000)


class TranscriptionOutput(BaseModel):
    text: str


class ModelCatalogItem(BaseModel):
    key: str
    model_id: str
    kind: str
    loaded: bool
