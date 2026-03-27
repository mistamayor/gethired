"""AI provider factory."""

from backend.ai.base import AIProvider
from backend.ai.claude_provider import ClaudeProvider
from backend.ai.gemini_provider import GeminiProvider


def get_provider(provider: str) -> AIProvider:
    """Return the appropriate AI provider instance."""
    if provider == "claude":
        return ClaudeProvider()
    elif provider == "gemini":
        return GeminiProvider()
    else:
        raise ValueError(f"Unknown provider: {provider}")
