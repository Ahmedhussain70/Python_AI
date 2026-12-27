from __future__ import annotations

import logging
import re

_REDACT_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"(Bearer\s+)[A-Za-z0-9._\-+/=]+", re.IGNORECASE), r"\1[REDACTED]"),
    (re.compile(r"(sk-[A-Za-z0-9_\-]{12,})"), "[REDACTED_API_KEY]"),
    (re.compile(r"(AIza[0-9A-Za-z_\-]{20,})"), "[REDACTED_API_KEY]"),
    (
        re.compile(
            r"((?:api[_-]?key|access[_-]?token|authorization|password|secret)\s*[:=]\s*[\"']?)([^\"'\s&,;\}]+)",
            re.IGNORECASE,
        ),
        r"\1[REDACTED]",
    ),
]


def redact_sensitive_text(text: str) -> str:
    """Mask bearer tokens, API keys, and credential assignments in log strings."""
    sanitized = text
    for pattern, replacement in _REDACT_PATTERNS:
        sanitized = pattern.sub(replacement, sanitized)
    return sanitized


class SecretRedactionFilter(logging.Filter):
    """Logging filter that prevents credentials or tokens from entering log output."""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            message = record.getMessage()
            redacted = redact_sensitive_text(message)
            if redacted != message:
                record.msg = redacted
                record.args = ()
        except Exception:
            # Never break logging because of formatting edge cases.
            pass
        return True


def configure_logging(level: str = "INFO") -> None:
    """Configure root structured logging once with secret redaction enabled."""
    numeric_level = getattr(logging, (level or "INFO").upper(), logging.INFO)
    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)

    if not root_logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter(
                fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
                datefmt="%Y-%m-%dT%H:%M:%S",
            )
        )
        root_logger.addHandler(handler)

    redaction_filter = SecretRedactionFilter()
    for handler in root_logger.handlers:
        if not any(isinstance(f, SecretRedactionFilter) for f in handler.filters):
            handler.addFilter(redaction_filter)
