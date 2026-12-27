from __future__ import annotations

import hashlib
import json
from typing import Any


def cache_key(prefix: str, structured_query: dict[str, Any]) -> str:
    """Build a deterministic SHA-256 cache key from structured query meaning."""
    raw = json.dumps(
        structured_query,
        sort_keys=True,
        ensure_ascii=False,
        default=str,
        separators=(",", ":"),
    )
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return f"{prefix}:{digest}"


def build_auth_scope(
    auth_context: dict[str, Any] | None = None,
    access_token: str | None = None,
) -> str:
    """Return a non-secret deterministic auth scope digest for cache key isolation."""
    if not auth_context and not access_token:
        return "anonymous"
    payload = {
        "auth_context": auth_context or {},
        "token_hash": hashlib.sha256(access_token.encode("utf-8")).hexdigest() if access_token else None,
    }
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return "auth:" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]
