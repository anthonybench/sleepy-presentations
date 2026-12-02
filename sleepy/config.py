"""Central configuration. Everything is overridable with env vars."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_dotenv(path: Path) -> None:
    """Minimal .env loader (KEY=VALUE lines). Real environment variables win."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip().removeprefix("export ").strip(), v.strip().strip("'\"")
        if k and k not in os.environ:
            os.environ[k] = v


_load_dotenv(ROOT / ".env")
DATA_DIR = Path(os.environ.get("SLEEPY_DATA_DIR", ROOT / "data"))
PRESENTATIONS_DIR = DATA_DIR / "presentations"
KNOWLEDGE_DIR = ROOT / "knowledge_library"
KNOWLEDGE_ITEMS_DIR = KNOWLEDGE_DIR / "items"

# faster-whisper model: tiny.en / base.en / small.en / medium.en / large-v3
WHISPER_MODEL = os.environ.get("SLEEPY_WHISPER_MODEL", "base.en")

# Manim quality for the final render: l (480p15), m (720p30), h (1080p60), k (4k)
RENDER_QUALITY = os.environ.get("SLEEPY_RENDER_QUALITY", "m")

# How Claude is reached — see sleepy/auth.py and .env.example.
#   login   (default) the account Claude Code is signed into on this machine (`claude login`)
#   api_key an Anthropic API key from ANTHROPIC_API_KEY (billed per token, no login needed)
AUTH_MODE = os.environ.get("SLEEPY_AUTH", "login").strip().lower()

# Claude model override (None = whatever your Claude Code login defaults to)
CLAUDE_MODEL = os.environ.get("SLEEPY_CLAUDE_MODEL") or None

# How many agent turns each stage may take before we give up
DIRECT_MAX_TURNS = int(os.environ.get("SLEEPY_DIRECT_MAX_TURNS", "60"))
LEARN_MAX_TURNS = int(os.environ.get("SLEEPY_LEARN_MAX_TURNS", "40"))

PRESENTATIONS_DIR.mkdir(parents=True, exist_ok=True)
KNOWLEDGE_ITEMS_DIR.mkdir(parents=True, exist_ok=True)
