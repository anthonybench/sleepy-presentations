"""Filesystem-backed presentation store.

data/presentations/<id>/
    meta.json         status, stage, title, timestamps, error
    recording.<ext>   the original recording
    audio.wav         16 kHz mono copy (transcription + muxing)
    transcript.json   {"duration", "text", "segments": [...], "words": [{w,start,end}]}
    transcript.txt    compact, timestamped version for the agent
    plan.json         the agent's beat sheet (title, beats, knowledge_used)
    scene.py          the generated Manim scene
    video.mp4         rendered video (silent)
    presentation.mp4  video + audio stitched together (only when requested)
    log.txt           pipeline + agent log
"""
from __future__ import annotations

import json
import secrets
import threading
from datetime import datetime, timezone
from pathlib import Path

from .config import PRESENTATIONS_DIR

_lock = threading.Lock()

STATUSES = ("queued", "transcribing", "directing", "rendering", "learning", "done", "failed")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def new_id() -> str:
    return datetime.now().strftime("%Y%m%d-%H%M%S-") + secrets.token_hex(2)


def pdir(pid: str) -> Path:
    if "/" in pid or ".." in pid:
        raise ValueError("bad id")
    return PRESENTATIONS_DIR / pid


def read_meta(pid: str) -> dict:
    return json.loads((pdir(pid) / "meta.json").read_text())


def write_meta(pid: str, **updates) -> dict:
    with _lock:
        path = pdir(pid) / "meta.json"
        meta = json.loads(path.read_text()) if path.exists() else {}
        meta.update(updates)
        meta["updated_at"] = now_iso()
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(meta, indent=2))
        tmp.replace(path)
        return meta


def create(audio_bytes: bytes, ext: str, title: str = "Untitled", source: str = "recording",
           original_name: str | None = None) -> str:
    pid = new_id()
    d = pdir(pid)
    d.mkdir(parents=True)
    (d / f"recording.{ext}").write_bytes(audio_bytes)
    write_meta(pid, id=pid, title=title, status="queued", stage="queued",
               created_at=now_iso(), audio=f"recording.{ext}", error=None,
               source=source, original_name=original_name)
    return pid


def log(pid: str, line: str) -> None:
    with open(pdir(pid) / "log.txt", "a") as f:
        f.write(f"[{datetime.now().strftime('%H:%M:%S')}] {line}\n")


def delete(pid: str) -> None:
    import shutil
    d = pdir(pid)
    if not (d / "meta.json").exists():
        raise FileNotFoundError(pid)
    shutil.rmtree(d)


def list_all() -> list[dict]:
    out = []
    for d in sorted(PRESENTATIONS_DIR.iterdir(), reverse=True):
        mp = d / "meta.json"
        if not mp.exists():
            continue
        meta = json.loads(mp.read_text())
        tp = d / "transcript.json"
        meta["transcript_text"] = json.loads(tp.read_text()).get("text", "") if tp.exists() else ""
        out.append(meta)
    return out


def get(pid: str) -> dict:
    meta = read_meta(pid)
    d = pdir(pid)
    tp = d / "transcript.json"
    meta["transcript_text"] = json.loads(tp.read_text()).get("text", "") if tp.exists() else ""
    # Older presentations only have a pre-stitched presentation.mp4.
    meta["has_silent_video"] = (d / "video.mp4").exists()
    meta["has_stitched"] = (d / "presentation.mp4").exists()
    meta["has_video"] = meta["has_silent_video"] or meta["has_stitched"]
    lp = d / "log.txt"
    meta["log_tail"] = lp.read_text().splitlines()[-12:] if lp.exists() else []
    return meta
