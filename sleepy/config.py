"""Central configuration. Everything is overridable with env vars."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("SLEEPY_DATA_DIR", ROOT / "data"))
PRESENTATIONS_DIR = DATA_DIR / "presentations"
KNOWLEDGE_DIR = ROOT / "knowledge_library"
KNOWLEDGE_ITEMS_DIR = KNOWLEDGE_DIR / "items"

# faster-whisper model: tiny.en / base.en / small.en / medium.en / large-v3
WHISPER_MODEL = os.environ.get("SLEEPY_WHISPER_MODEL", "base.en")

# Manim quality for the final render: l (480p15), m (720p30), h (1080p60), k (4k)
RENDER_QUALITY = os.environ.get("SLEEPY_RENDER_QUALITY", "m")

# Claude model override (None = whatever your Claude Code login defaults to)
CLAUDE_MODEL = os.environ.get("SLEEPY_CLAUDE_MODEL") or None

# How many agent turns each stage may take before we give up
DIRECT_MAX_TURNS = int(os.environ.get("SLEEPY_DIRECT_MAX_TURNS", "60"))
LEARN_MAX_TURNS = int(os.environ.get("SLEEPY_LEARN_MAX_TURNS", "40"))

PRESENTATIONS_DIR.mkdir(parents=True, exist_ok=True)
KNOWLEDGE_ITEMS_DIR.mkdir(parents=True, exist_ok=True)
