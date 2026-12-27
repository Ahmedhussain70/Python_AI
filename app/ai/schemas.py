from __future__ import annotations

from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(min_length=2, max_length=5000)
    conversation_id: str | None = Field(default=None, max_length=128)
    auth_context: dict[str, Any] | None = None
    access_token: str | None = None
    reset_conversation: bool = False


class IngestRequest(BaseModel):
    document_id: str
    text: str = Field(min_length=1)
    metadata: dict[str, Any] = {}


class PeriodRange(BaseModel):
    """Normalized inclusive accounting date range."""

    start_date: str | None = None
    end_date: str | None = None
    label: str | None = None

    def is_complete(self) -> bool:
        return bool(self.start_date and self.end_date)

    def to_compact(self) -> dict[str, str] | None:
        if not self.start_date and not self.end_date:
            return None
        out: dict[str, str] = {}
        if self.start_date:
            out["start_date"] = self.start_date
        if self.end_date:
            out["end_date"] = self.end_date
        if self.label:
            out["label"] = self.label
        return out


class ConversationState(BaseModel):
    """Structured multi-turn state preserved across clarification steps."""

    conversation_id: str
    original_question: str | None = None
    intent: str | None = None
    tool_name: str | None = None
    metrics: list[str] = Field(default_factory=list)
    period: PeriodRange = Field(default_factory=PeriodRange)
    filters: dict[str, Any] = Field(default_factory=dict)
    parameters: dict[str, Any] = Field(default_factory=dict)
    missing_fields: list[str] = Field(default_factory=list)
    pending_clarification: str | None = None
    status: str = "idle"  # "idle" | "needs_clarification" | "ready"
    turns: list[dict[str, Any]] = Field(default_factory=list)
    updated_at: str | None = None


def new_conversation_id() -> str:
    return uuid4().hex
