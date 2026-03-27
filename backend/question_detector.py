"""Detects interview questions from transcript utterances."""

import asyncio
import logging
import time
from typing import Callable

logger = logging.getLogger(__name__)

QUESTION_STARTERS = [
    "what", "how", "tell", "why", "describe",
    "can you", "could you", "walk me through",
    "have you", "give me", "explain", "share",
    "talk me through", "where", "when", "who",
    "do you", "did you", "would you", "are you",
    "is there", "were you",
]

SILENCE_THRESHOLD = 2.5  # seconds


class QuestionDetector:
    """Detects end-of-question from final transcript utterances."""

    def __init__(self, on_question: Callable[[str], None] | None = None):
        self.on_question = on_question
        self._buffer: list[str] = []
        self._last_utterance_time: float = 0
        self._silence_task: asyncio.Task | None = None
        self._pending_question: str | None = None

    def feed_utterance(self, text: str):
        """Feed a final transcript utterance into the detector."""
        self._buffer.append(text)
        if len(self._buffer) > 10:
            self._buffer.pop(0)

        self._last_utterance_time = time.time()

        # Check if this utterance is a question
        if self._is_question(text):
            self._pending_question = text
            self._emit_question(text)
        else:
            # Set up silence-based end-of-turn detection
            self._pending_question = text
            self._schedule_silence_check()

    def _is_question(self, text: str) -> bool:
        """Heuristic check if text is a question."""
        lower = text.lower().strip()

        # Ends with question mark
        if text.strip().endswith("?"):
            return True

        # Starts with a question word/phrase
        for starter in QUESTION_STARTERS:
            if lower.startswith(starter):
                return True

        return False

    def _emit_question(self, text: str):
        """Emit a detected question with rolling context."""
        # Build context from buffer
        if len(self._buffer) > 1:
            # Use last few utterances as context for multi-part questions
            recent = self._buffer[-3:]
            full_question = " ".join(recent)
        else:
            full_question = text

        logger.info(f"Question detected: {full_question}")
        self._pending_question = None

        if self.on_question:
            self.on_question(full_question)

    def _schedule_silence_check(self):
        """Schedule a check for silence threshold."""
        if self._silence_task and not self._silence_task.done():
            self._silence_task.cancel()

        try:
            loop = asyncio.get_event_loop()
            self._silence_task = loop.create_task(self._check_silence())
        except RuntimeError:
            pass

    async def _check_silence(self):
        """Wait for silence threshold, then trigger end-of-turn."""
        await asyncio.sleep(SILENCE_THRESHOLD)

        elapsed = time.time() - self._last_utterance_time
        if elapsed >= SILENCE_THRESHOLD and self._pending_question:
            logger.info("Silence threshold reached — treating as end-of-turn")
            self._emit_question(self._pending_question)

    def reset(self):
        """Clear the buffer and cancel pending checks."""
        self._buffer.clear()
        self._pending_question = None
        if self._silence_task and not self._silence_task.done():
            self._silence_task.cancel()
