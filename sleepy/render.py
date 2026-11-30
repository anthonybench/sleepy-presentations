"""Render helpers. Also a CLI the agent uses to test its own work:

    python -m sleepy.render check  <presentation_id>          # fast: runs the scene, no video
    python -m sleepy.render frames <presentation_id> [t ...]  # low-q render + PNG stills to look at
    python -m sleepy.render final  <presentation_id>          # full render -> silent video.mp4
    python -m sleepy.render stitch <presentation_id>          # video.mp4 + audio -> presentation.mp4
    python -m sleepy.render item   <knowledge_item_id>        # render a knowledge item's Example
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from .config import KNOWLEDGE_ITEMS_DIR, RENDER_QUALITY, ROOT
from .store import pdir

SCENE_CLASS = "Presentation"


def _env(transcript: Path | None) -> dict:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    if transcript:
        env["SLEEPY_TRANSCRIPT"] = str(transcript)
    return env


def _manim(scene_file: Path, cls: str, media_dir: Path, quality: str,
           transcript: Path | None, extra: list[str] = (), timeout: int = 3600):
    cmd = [sys.executable, "-m", "manim", "render", f"-q{quality}", "--disable_caching",
           "--media_dir", str(media_dir), *extra, str(scene_file), cls]
    return subprocess.run(cmd, cwd=scene_file.parent, env=_env(transcript),
                          capture_output=True, text=True, timeout=timeout)


def _tail(proc, n=60) -> str:
    out = (proc.stdout or "") + "\n" + (proc.stderr or "")
    return "\n".join(out.strip().splitlines()[-n:])


def _find_video(media_dir: Path, cls: str) -> Path | None:
    hits = sorted(media_dir.glob(f"videos/**/{cls}.mp4"), key=lambda p: p.stat().st_mtime)
    return hits[-1] if hits else None


def check(pid: str) -> tuple[bool, str]:
    d = pdir(pid)
    proc = _manim(d / "scene.py", SCENE_CLASS, d / "media_check", "l",
                  d / "transcript.json", ["--dry_run"], timeout=600)
    return proc.returncode == 0, _tail(proc)


def frames(pid: str, times: list[float]) -> tuple[bool, str]:
    d = pdir(pid)
    media = d / "media_preview"
    proc = _manim(d / "scene.py", SCENE_CLASS, media, "l", d / "transcript.json", timeout=1800)
    if proc.returncode != 0:
        return False, _tail(proc)
    video = _find_video(media, SCENE_CLASS)
    out = d / "preview"
    out.mkdir(exist_ok=True)
    for f in out.glob("*.png"):
        f.unlink()
    if not times:
        import json
        dur = json.loads((d / "transcript.json").read_text())["duration"]
        times = [round(dur * i / 8, 2) for i in range(1, 8)]
    made = []
    for t in times:
        png = out / f"t{t:07.2f}.png"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(t), "-i", str(video),
                        "-frames:v", "1", str(png)], check=False)
        if png.exists():
            made.append(str(png))
    return True, "frames written:\n" + "\n".join(made)


def final(pid: str) -> tuple[bool, str]:
    d = pdir(pid)
    media = d / "media"
    proc = _manim(d / "scene.py", SCENE_CLASS, media, RENDER_QUALITY, d / "transcript.json")
    if proc.returncode != 0:
        return False, _tail(proc)
    video = _find_video(media, SCENE_CLASS)
    if not video:
        return False, "manim finished but no video was found"
    # Silent video only. Audio is stitched in on demand (see stitch()).
    out = d / "video.mp4"
    cp = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-an",
                         "-c:v", "copy", "-movflags", "+faststart", str(out)],
                        capture_output=True, text=True)
    if cp.returncode != 0:
        return False, cp.stderr
    (d / "presentation.mp4").unlink(missing_ok=True)  # a re-render invalidates any old stitch
    return True, str(out)


def stitch(pid: str) -> tuple[bool, str]:
    """Combine the rendered video with the original audio into presentation.mp4."""
    d = pdir(pid)
    video = d / "video.mp4"
    if not video.exists():
        return False, "No rendered video yet."
    out = d / "presentation.mp4"
    tmp = d / "presentation.tmp.mp4"
    mux = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video),
                          "-i", str(d / "audio.wav"), "-map", "0:v", "-map", "1:a",
                          "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                          "-movflags", "+faststart", str(tmp)], capture_output=True, text=True)
    if mux.returncode != 0:
        tmp.unlink(missing_ok=True)
        return False, mux.stderr
    tmp.replace(out)
    return True, str(out)


def item(item_id: str, quality: str = "l") -> tuple[bool, str]:
    d = KNOWLEDGE_ITEMS_DIR / item_id
    sample = d / "sample_transcript.json"
    proc = _manim(d / "snippet.py", "Example", ROOT / ".cache" / "item_renders" / item_id,
                  quality, sample if sample.exists() else None, timeout=900)
    return proc.returncode == 0, _tail(proc, 25)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(2)
    cmd, target, *rest = sys.argv[1:]
    if cmd == "check":
        ok, msg = check(target)
    elif cmd == "frames":
        ok, msg = frames(target, [float(x) for x in rest])
    elif cmd == "final":
        ok, msg = final(target)
    elif cmd == "stitch":
        ok, msg = stitch(target)
    elif cmd == "item":
        ok, msg = item(target)
    else:
        print(__doc__)
        sys.exit(2)
    print(("OK\n" if ok else "FAILED\n") + msg)
    sys.exit(0 if ok else 1)
