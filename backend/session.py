"""Session model — stores CV, job description, and preferences."""

import json
import logging
from pathlib import Path

from pydantic import BaseModel

logger = logging.getLogger(__name__)

PROFILES_DIR = Path(__file__).parent.parent / "profiles"
DEFAULT_PROFILE = PROFILES_DIR / "default.json"


class Session(BaseModel):
    cv_text: str = ""
    job_description: str = ""
    company_name: str = ""
    role_title: str = ""
    tone: str = "professional"
    ai_provider: str = "claude"  # "claude" or "gemini"

    def save(self, path: Path = DEFAULT_PROFILE):
        """Save session to JSON file."""
        PROFILES_DIR.mkdir(parents=True, exist_ok=True)
        path.write_text(self.model_dump_json(indent=2))
        logger.info(f"Session saved to {path}")

    @classmethod
    def load(cls, path: Path = DEFAULT_PROFILE) -> "Session":
        """Load session from JSON file, or return default."""
        if path.exists():
            try:
                data = json.loads(path.read_text())
                return cls(**data)
            except Exception as e:
                logger.warning(f"Failed to load session: {e}")
        return cls()

    def context_dict(self) -> dict:
        """Return the context dict expected by AI providers."""
        return {
            "cv_text": self.cv_text,
            "job_description": self.job_description,
            "company_name": self.company_name,
            "role_title": self.role_title,
            "tone": self.tone,
        }
