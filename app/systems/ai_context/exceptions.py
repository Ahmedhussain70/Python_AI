from __future__ import annotations

from app.systems.base.exceptions import SystemDomainError


class AIContextSystemError(SystemDomainError):
    """Raised on AI context system integration failures."""

    system_name = "ai_context"
