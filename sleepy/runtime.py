"""Runtime helpers imported by every generated scene.

    from sleepy.runtime import *

    class Presentation(SyncedScene):
        def construct(self):
            title = Text("Hello")
            self.play_at(self.t("today we"), Write(title), run_time=1.2)
            self.play_until(self.t("first point"), FadeOut(title))
            ...
            self.finish()

The core idea: the audio is the clock. Every beat is anchored to a timestamp
from the transcript, and the helpers below pad with waits / stretch run_times
so the visuals land exactly when the words are spoken.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

from manim import *  # noqa: F401,F403  (re-exported for generated scenes)
from manim import Scene, config

# ---------------------------------------------------------------- style ---
# Values come from the active brand's "video" section (brands/<brand>/brand.json,
# see sleepy/brand.py). Token meanings are in knowledge_library/STYLE.md.
from sleepy.brand import register_video_fonts as _register_video_fonts  # noqa: E402
from sleepy.brand import video_theme as _video_theme  # noqa: E402

_theme = _video_theme()
_register_video_fonts()
BG = _theme["bg"]
FG = _theme["fg"]
MUTED = _theme["muted"]
ACCENT = _theme["accent"]
ACCENT_2 = _theme["accent2"]
ACCENT_3 = _theme["accent3"]
WARN = _theme["warn"]
PALETTE = list(_theme["palette"])
FONT = os.environ.get("SLEEPY_FONT") or _theme["font"]

config.background_color = BG


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9']+", "", s.lower())


class SyncedScene(Scene):
    """A Scene whose clock is the recorded monologue."""

    transcript_path: str | None = None

    def setup(self):
        path = self.transcript_path or os.environ.get("SLEEPY_TRANSCRIPT")
        if path and Path(path).exists():
            self.transcript = json.loads(Path(path).read_text())
        else:
            self.transcript = {"duration": 0, "words": [], "segments": []}
        self.words = self.transcript["words"]
        self.audio_duration = float(self.transcript.get("duration") or 0)
        self._cursor = 0.0

    # ---- clock ---------------------------------------------------------
    @property
    def now(self) -> float:
        return float(self.renderer.time)

    def wait_until(self, t: float) -> None:
        dt = t - self.now
        if dt > 1 / 60:
            self.wait(dt)

    def play_at(self, t: float, *anims, run_time: float = 1.0, **kw) -> None:
        """Start the animation at time t (waits if early, starts now if late)."""
        self.wait_until(t)
        self.play(*anims, run_time=run_time, **kw)

    def play_until(self, t: float, *anims, min_run_time: float = 0.25, **kw) -> None:
        """Stretch the animation so it ends at time t."""
        self.play(*anims, run_time=max(min_run_time, t - self.now), **kw)

    def finish(self, tail: float = 0.5) -> None:
        """Hold the last frame until the audio ends."""
        self.wait_until(self.audio_duration + tail)

    # ---- transcript lookups -------------------------------------------
    def t(self, phrase: str, after: float | None = None, end: bool = False,
          default: float | None = None) -> float:
        """Timestamp when `phrase` is spoken (first match after `after`).

        Matching is case/punctuation-insensitive and works across word
        boundaries. `end=True` returns when the phrase *finishes*. Each call
        advances an internal cursor, so repeated phrases resolve in order.
        """
        start_from = self._cursor if after is None else after
        target = [_norm(p) for p in phrase.split() if _norm(p)]
        n = len(target)
        for i, w in enumerate(self.words):
            if w["start"] < start_from - 1e-6:
                continue
            window = [_norm(x["w"]) for x in self.words[i:i + n]]
            if window == target:
                hit = self.words[i + n - 1]["end"] if end else w["start"]
                self._cursor = w["start"]
                return float(hit)
        if default is not None:
            return default
        # Graceful fallback: don't crash a render over a mis-heard word.
        return self.now

    def words_between(self, t0: float, t1: float) -> list[dict]:
        return [w for w in self.words if t0 <= w["start"] < t1]
