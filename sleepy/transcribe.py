"""Audio -> word-level timestamped transcript (local, via faster-whisper)."""
from __future__ import annotations

import json
import subprocess
from functools import lru_cache
from pathlib import Path

from .config import WHISPER_MODEL


def to_wav(src: Path, dst: Path) -> None:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src),
                    "-ac", "1", "-ar", "16000", str(dst)], check=True)


@lru_cache(maxsize=1)
def _model():
    from faster_whisper import WhisperModel
    return WhisperModel(WHISPER_MODEL, device="auto", compute_type="int8")


def load_pcm(path: Path, sr: int = 16000):
    """Decode any audio file to mono float32 at `sr` using ffmpeg.

    We hand Whisper raw samples instead of a path so it never touches PyAV,
    whose API changes (e.g. PyAV 15 dropping `metadata_errors`) break
    faster-whisper's built-in decoder.
    """
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-i", str(path),
                          "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def transcribe(wav: Path) -> dict:
    audio = load_pcm(wav)
    segments, info = _model().transcribe(audio, word_timestamps=True, vad_filter=True)
    segs, words = [], []
    for s in segments:
        segs.append({"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()})
        for w in s.words or []:
            words.append({"w": w.word.strip(), "start": round(w.start, 2), "end": round(w.end, 2)})
    return {
        "duration": round(info.duration, 2),
        "text": " ".join(s["text"] for s in segs),
        "segments": segs,
        "words": words,
    }


def compact(transcript: dict) -> str:
    """Human/agent-friendly version: one segment per line plus word timings."""
    lines = [f"# duration: {transcript['duration']}s", "", "## segments"]
    for s in transcript["segments"]:
        lines.append(f"[{s['start']:7.2f} - {s['end']:7.2f}] {s['text']}")
    lines += ["", "## words (start time)"]
    lines.append(" ".join(f"{w['w']}@{w['start']}" for w in transcript["words"]))
    return "\n".join(lines)


def run(audio: Path, out_dir: Path) -> dict:
    wav = out_dir / "audio.wav"
    to_wav(audio, wav)
    t = transcribe(wav)
    (out_dir / "transcript.json").write_text(json.dumps(t, indent=2))
    (out_dir / "transcript.txt").write_text(compact(t))
    return t
