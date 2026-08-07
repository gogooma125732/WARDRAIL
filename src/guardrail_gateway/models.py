from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class Verdict(StrEnum):
    SAFE = "safe"
    DANGEROUS = "dangerous"
    ERROR = "error"


class CheckResult(BaseModel):
    verdict: Verdict
    source: Literal["classifier", "nemo", "policy"]
    reason: str | None = None
    latency_ms: float | None = None


class GuardrailDecision(BaseModel):
    allowed: bool
    checks: list[CheckResult]
    request_id: str


class Message(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str = Field(min_length=1)


class ChatRequest(BaseModel):
    messages: list[Message] = Field(min_length=1)
    temperature: float = Field(default=0.2, ge=0, le=2)
    max_tokens: int = Field(default=1024, ge=1, le=8192)

    @field_validator("messages")
    @classmethod
    def require_user_message(cls, messages: list[Message]) -> list[Message]:
        if not any(message.role == "user" for message in messages):
            raise ValueError("at least one user message is required")
        return messages


class GuardrailCheckRequest(BaseModel):
    text: str = Field(min_length=1)


class ChatResponse(BaseModel):
    content: str
    guardrail: GuardrailDecision

