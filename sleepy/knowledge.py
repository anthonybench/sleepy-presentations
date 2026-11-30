"""The knowledge layer: a growing library of reusable Manim techniques.

knowledge_library/
    STYLE.md                 house style every presentation follows
    INDEX.md                 auto-generated one-line-per-item catalogue (agents read this first)
    items/<id>/
        meta.json            see SCHEMA below
        snippet.py           reusable function(s) + `class Example(...)` that renders standalone
        sample_transcript.json  (optional) fake transcript so Example can use SyncedScene timing
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from .config import KNOWLEDGE_DIR, KNOWLEDGE_ITEMS_DIR
from .store import now_iso

CATEGORIES = ["text", "transition", "chart", "diagram", "emphasis", "layout",
              "math", "camera", "sync", "data", "other"]

SCHEMA = {
    "id": "kebab-case, same as folder name",
    "title": "short human name",
    "category": f"one of {CATEGORIES}",
    "tags": "list of lowercase keywords",
    "summary": "one sentence: what it looks like",
    "when_to_use": "one or two sentences: what kind of speech moment it fits",
    "functions": "names of the reusable callables defined in snippet.py",
    "status": "seed | learned | deprecated",
    "supersedes": "list of item ids this one replaces (optional)",
    "source": "'seed' or the presentation id that taught it",
    "created_at": "ISO timestamp",
    "use_count": "int, bumped each time a presentation uses it",
}

REQUIRED = ["id", "title", "category", "tags", "summary", "when_to_use", "functions", "status"]


def items() -> list[dict]:
    out = []
    for d in sorted(KNOWLEDGE_ITEMS_DIR.iterdir()):
        mp = d / "meta.json"
        if d.is_dir() and mp.exists():
            m = json.loads(mp.read_text())
            m["_dir"] = str(d)
            out.append(m)
    return out


def validate(meta: dict, d: Path) -> list[str]:
    errs = [f"missing '{k}'" for k in REQUIRED if k not in meta]
    if meta.get("id") != d.name:
        errs.append(f"id '{meta.get('id')}' != folder '{d.name}'")
    if meta.get("category") not in CATEGORIES:
        errs.append(f"bad category '{meta.get('category')}'")
    snip = d / "snippet.py"
    if not snip.exists():
        errs.append("no snippet.py")
    else:
        src = snip.read_text()
        if not re.search(r"^class Example\(", src, re.M):
            errs.append("snippet.py has no `class Example(...)`")
        for fn in meta.get("functions", []):
            if not re.search(rf"^(def|class) {re.escape(fn)}\b", src, re.M):
                errs.append(f"function '{fn}' not found in snippet.py")
    return errs


def build_index() -> str:
    """Regenerate INDEX.md: the cheap table of contents the agent reads first."""
    rows = [i for i in items() if i.get("status") != "deprecated"]
    lines = ["# Knowledge Index (auto-generated — do not edit by hand)", "",
             f"{len(rows)} active items. Read `items/<id>/snippet.py` for code.", ""]
    for cat in CATEGORIES:
        group = [i for i in rows if i.get("category") == cat]
        if not group:
            continue
        lines.append(f"## {cat}")
        for i in sorted(group, key=lambda x: -x.get("use_count", 0)):
            tags = ", ".join(i.get("tags", []))
            lines.append(f"- **{i['id']}** — {i['summary']} _Use when:_ {i['when_to_use']} "
                         f"`[{tags}]` (used {i.get('use_count', 0)}x)")
        lines.append("")
    text = "\n".join(lines)
    (KNOWLEDGE_DIR / "INDEX.md").write_text(text)
    return text


def bump_usage(ids: list[str]) -> None:
    for iid in set(ids):
        mp = KNOWLEDGE_ITEMS_DIR / iid / "meta.json"
        if mp.exists():
            m = json.loads(mp.read_text())
            m["use_count"] = int(m.get("use_count", 0)) + 1
            m["last_used_at"] = now_iso()
            mp.write_text(json.dumps(m, indent=2))
