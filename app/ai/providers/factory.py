from __future__ import annotations

from app.ai.providers.base import AIProvider
from app.ai.providers.claude_provider import ClaudeProvider
from app.ai.providers.gemini_provider import GeminiProvider
from app.core.config import Settings
from app.core.error_messages import get_user_error_message
from app.core.exceptions import ConfigurationError


class AIProviderFactory:
    """Selects and caches configured AI provider instances (Gemini or Claude)."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._providers: dict[str, AIProvider] = {}

    def get_active_provider_name(self) -> str:
        return (self._settings.ai_provider or "gemini").strip().lower()

    def ensure_configured(self, *, response_language: str = "en") -> str:
        """Validate the active AI provider and its API key before running a workflow."""
        provider = self.get_active_provider_name()
        if provider == "gemini":
            if not self._settings.gemini_api_key:
                raise ConfigurationError(
                    get_user_error_message("gemini_not_configured", response_language),
                    error_code="gemini_not_configured",
                )
            return provider
        if provider == "claude":
            if not self._settings.anthropic_api_key:
                raise ConfigurationError(
                    get_user_error_message("claude_not_configured", response_language),
                    error_code="claude_not_configured",
                )
            return provider
        raise ConfigurationError(
            get_user_error_message("unsupported_ai_provider", response_language),
            error_code="unsupported_ai_provider",
        )

    def get_provider(self, name: str | None = None) -> AIProvider:
        provider_name = (name or self.get_active_provider_name()).strip().lower()
        if provider_name not in self._providers:
            if provider_name == "gemini":
                self._providers[provider_name] = GeminiProvider(
                    api_key=self._settings.gemini_api_key,
                    model=self._settings.gemini_model,
                )
            elif provider_name == "claude":
                self._providers[provider_name] = ClaudeProvider(
                    api_key=self._settings.anthropic_api_key,
                    model=self._settings.claude_model,
                )
            else:
                raise ConfigurationError(
                    f"Unsupported AI_PROVIDER '{provider_name}'. Expected 'gemini' or 'claude'.",
                    error_code="unsupported_ai_provider",
                )
        return self._providers[provider_name]

    def register_provider(self, name: str, provider: AIProvider) -> None:
        """Allow registering custom or mock providers cleanly for extensibility and tests."""
        self._providers[name.strip().lower()] = provider
