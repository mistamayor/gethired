"""Claude (Anthropic) AI provider."""

import os
import logging
from typing import AsyncGenerator

import anthropic

from backend.ai.base import AIProvider, build_system_prompt

logger = logging.getLogger(__name__)


class ClaudeProvider(AIProvider):
    """Anthropic Claude implementation."""

    def __init__(self):
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise RuntimeError(
                "ANTHROPIC_API_KEY not set. Cannot use Claude provider."
            )
        self._client = anthropic.AsyncAnthropic(api_key=api_key)

    @property
    def provider_name(self) -> str:
        return "Claude (Anthropic)"

    async def stream_answer(self, question: str, context: dict) -> AsyncGenerator[str, None]:
        """Stream answer tokens from Claude."""
        system_prompt = build_system_prompt(context)

        async with self._client.messages.stream(
            model="claude-sonnet-4-5",
            max_tokens=512,
            system=system_prompt,
            messages=[
                {"role": "user", "content": f"Interview question: {question}"}
            ],
        ) as stream:
            async for text in stream.text_stream:
                yield text
