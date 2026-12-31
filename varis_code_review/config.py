"""V.A.R.I.S. Code Review Tool — Configuration"""
import os
from pathlib import Path

PROJECT = Path(__file__).parent.resolve()
CACHE_DB = PROJECT / "review_cache.db"


def load_env_file(path: Path | None = None):
    """Load KEY=VALUE lines from a .env file into environment."""
    env_path = path or PROJECT / ".env"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip())


# Load .env before reading any environment-derived settings
load_env_file()

# OpenRouter settings — read from .env (OPENROUTER_API_KEY, REVIEW_MODEL)
OPENROUTER_BASE_URL = "https://openrouter.ai/api"
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
REVIEW_MODEL = os.getenv("REVIEW_MODEL", "openai/gpt-4o-mini")

# Review settings
MAX_FILE_SIZE_KB = 500
REVIEW_CATEGORIES = [
    "bugs",
    "security",
    "style",
    "performance",
    "maintainability",
]

# Supported languages for AST parsing
SUPPORTED_EXTENSIONS = {".py": "python", ".js": "javascript", ".ts": "typescript"}

# Default CLI output
DEFAULT_OUTPUT_FORMAT = "text"  # text | json | html

# Quiet mode default
QUIET_HOURS_START = 22
QUIET_HOURS_END = 7
