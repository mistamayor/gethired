"""Abstract base class for AI providers."""

from abc import ABC, abstractmethod
from typing import AsyncGenerator


SYSTEM_PROMPT_TEMPLATE = """You are a real-time interview assistant. The candidate is in a live job interview right now.
When given a question, provide a concise, confident, first-person answer they can say out loud.
Draw directly on their CV and the job description provided.
Keep answers under 120 words. Use bullet points only if listing 3+ items.
Sound natural and human, not robotic or over-rehearsed.

CANDIDATE CV:
{cv_text}

JOB DESCRIPTION:
{job_description}

COMPANY: {company_name}
ROLE: {role_title}
TONE: {tone}"""


def build_system_prompt(context: dict) -> str:
    """Build the system prompt from session context."""
    return SYSTEM_PROMPT_TEMPLATE.format(
        cv_text=context.get("cv_text", "Not provided"),
        job_description=context.get("job_description", "Not provided"),
        company_name=context.get("company_name", "Not specified"),
        role_title=context.get("role_title", "Not specified"),
        tone=context.get("tone", "professional"),
    )


class AIProvider(ABC):
    @abstractmethod
    async def stream_answer(self, question: str, context: dict) -> AsyncGenerator[str, None]:
        """
        context = {
            "cv_text": str,
            "job_description": str,
            "company_name": str,
            "role_title": str,
            "tone": str
        }
        Yields answer tokens one by one.
        """
        pass

    @property
    @abstractmethod
    def provider_name(self) -> str:
        pass
