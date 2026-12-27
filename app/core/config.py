from __future__ import annotations

import json
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized application configuration loaded from environment variables."""

    # Application
    app_name: str = "Accounting AI Question Service"
    app_env: str = "development"
    debug: bool = False
    log_level: str = "INFO"
    cors_allow_origins: str = "*"

    # Shared external .NET Web API settings
    dotnet_api_base_url: str = "http://localhost:5085"
    dotnet_api_timeout: float = 30.0
    dotnet_api_verify_ssl: bool | None = None
    dotnet_api_token: str = Field(default="", repr=False)

    # HTTP transport resilience settings
    http_max_retries: int = 2
    http_retry_backoff_seconds: float = 0.25
    http_max_connections: int = 50
    http_max_keepalive_connections: int = 20

    # Legacy accounting overrides (preserved for backward compatibility)
    accounting_api_base_url: str = ""
    accounting_api_timeout: float | None = None
    accounting_tools_json: str = "{}"

    # Redis cache settings
    redis_url: str = "redis://localhost:6379/0"
    cache_ttl_seconds: int = 120
    answer_cache_ttl_seconds: int = 120
    conversation_ttl_seconds: int = 1800
    memory_cache_max_entries: int = 1000

    # ChromaDB / SQLite-backed vector store & embeddings
    chroma_path: str = "./storage/chroma"
    embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    vector_top_k: int = 5

    # Active AI provider configuration
    ai_provider: str = "gemini"

    # Google Gemini configuration
    gemini_api_key: str = Field(default="", repr=False)
    gemini_model: str = ""

    # Anthropic Claude configuration (preserved)
    anthropic_api_key: str = Field(default="", repr=False)
    claude_model: str = "claude-sonnet-4-5"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def effective_api_base_url(self) -> str:
        return (self.accounting_api_base_url or self.dotnet_api_base_url or "http://localhost:5085").strip()

    @property
    def effective_api_timeout(self) -> float:
        if self.accounting_api_timeout is not None:
            return float(self.accounting_api_timeout)
        return float(self.dotnet_api_timeout)

    @property
    def cors_origins_list(self) -> list[str]:
        raw = (self.cors_allow_origins or "").strip()
        if not raw:
            return []
        if raw == "*":
            return ["*"]
        if raw.startswith("["):
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, list):
                    return [str(item).strip() for item in parsed if str(item).strip()]
            except json.JSONDecodeError:
                pass
        return [origin.strip() for origin in raw.split(",") if origin.strip()]

    def get_tools_override(self) -> dict[str, dict]:
        """Parse optional ACCOUNTING_TOOLS_JSON override from environment."""
        try:
            configured = json.loads(self.accounting_tools_json or "{}")
        except json.JSONDecodeError as exc:
            raise RuntimeError("ACCOUNTING_TOOLS_JSON must be valid JSON") from exc
        if not isinstance(configured, dict):
            raise RuntimeError("ACCOUNTING_TOOLS_JSON must be a JSON object")
        return configured


settings = Settings()
