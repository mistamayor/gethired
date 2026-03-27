"""Gemini (Google) AI provider."""

import os
import logging
from typing import AsyncGenerator

import google.generativeai as genai

from backend.ai.base import AIProvider, build_system_prompt

logger = logging.getLogger(__name__)


class GeminiProvider(AIProvider):
    """Google Gemini implementation."""

    def __init__(self):
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError(
                "GEMINI_API_KEY not set. Cannot use Gemini provider."
            )
        genai.configure(api_key=api_key)
        self._model = None
        self._last_system_prompt = None

    @property
    def provider_name(self) -> str:
        return "Gemini (Google)"

    def _get_model(self, system_prompt: str):
        """Get or create model with the given system prompt."""
        if self._model is None or self._last_system_prompt != system_prompt:
            self._model = genai.GenerativeModel(
                model_name="gemini-2.0-flash",
                system_instruction=system_prompt,
            )
            self._last_system_prompt = system_prompt
        return self._model

    async def stream_answer(self, question: str, context: dict) -> AsyncGenerator[str, None]:
        """Stream answer tokens from Gemini."""
        system_prompt = build_system_prompt(context)
        model = self._get_model(system_prompt)

        response = await model.generate_content_async(
            f"Interview question: {question}",
            stream=True,
        )

        async for chunk in response:
            if chunk.text:
                yield chunk.text
