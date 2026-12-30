"""V.A.R.I.S. Code Review Tool — Configuration"""
import os
from pathlib import Path

PROJECT = Path(__file__).parent.resolve()
CACHE_DB = PROJECT / "review_cache.db"

# Anthropic API key — set via environment variable or .env file
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
ANTHROPIC_MODEL = "claude-sonnet-5-6"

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
