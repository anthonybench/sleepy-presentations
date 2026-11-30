"""Knowledge-library maintenance.

    python -m tools.library stats            # counts by category/status, most/least used
    python -m tools.library validate         # schema + snippet checks for every item
    python -m tools.library dupes [--min .45]  # likely near-duplicates (text + code similarity)
    python -m tools.library test [ids...]    # render every item's Example (catches rot)
    python -m tools.library index            # rebuild INDEX.md
    python -m tools.library review           # ask Claude for a consolidation report (writes, never edits)
"""
from __future__ import annotations

import argparse
import ast
import json
import math
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from sleepy import knowledge, render  # noqa: E402
from sleepy.config import KNOWLEDGE_DIR  # noqa: E402


# ------------------------------------------------------------------ stats ---
def cmd_stats(_):
    items = knowledge.items()
    print(f"{len(items)} items\n")
    for k in ("category", "status"):
        print(f"by {k}:")
        for v, n in Counter(i.get(k) for i in items).most_common():
            print(f"  {v:<12} {n}")
        print()
    ranked = sorted(items, key=lambda i: -i.get("use_count", 0))
    print("most used:", ", ".join(f"{i['id']}({i.get('use_count', 0)})" for i in ranked[:8]))
    never = [i["id"] for i in items if not i.get("use_count")]
    print("never used:", ", ".join(never) or "—")
    tags = Counter(t for i in items for t in i.get("tags", []))
    print("top tags:", ", ".join(f"{t}({n})" for t, n in tags.most_common(15)))


# --------------------------------------------------------------- validate ---
def cmd_validate(_):
    bad = 0
    for i in knowledge.items():
        d = Path(i["_dir"])
        errs = knowledge.validate({k: v for k, v in i.items() if k != "_dir"}, d)
        try:
            ast.parse((d / "snippet.py").read_text())
        except SyntaxError as e:
            errs.append(f"syntax error: {e}")
        if errs:
            bad += 1
            print(f"✗ {i['id']}: " + "; ".join(errs))
    print(f"\n{len(knowledge.items()) - bad} ok, {bad} with problems")
    return 1 if bad else 0


# ------------------------------------------------------------------ dupes ---
_tok = re.compile(r"[a-z_][a-z0-9_]+")
_STOP = set("the a an of to and or in on for with is it that this as at by from be self scene "
            "def return import none true false run_time float str list int".split())


def _bag(text: str) -> Counter:
    return Counter(t for t in _tok.findall(text.lower()) if t not in _STOP and len(t) > 2)


def _cos(a: Counter, b: Counter) -> float:
    dot = sum(a[k] * b[k] for k in a.keys() & b.keys())
    na, nb = math.sqrt(sum(v * v for v in a.values())), math.sqrt(sum(v * v for v in b.values()))
    return dot / (na * nb) if na and nb else 0.0


def _manim_calls(src: str) -> Counter:
    """Which Manim constructs a snippet leans on — a decent 'technique fingerprint'."""
    return Counter(re.findall(r"\b([A-Z][A-Za-z]+)\(", src))


def cmd_dupes(args):
    items = [i for i in knowledge.items() if i.get("status") != "deprecated"]
    feats = []
    for i in items:
        src = (Path(i["_dir"]) / "snippet.py").read_text()
        src_wo_example = src.split("class Example")[0]
        text = " ".join([i["title"], i["summary"], i["when_to_use"], " ".join(i.get("tags", []))])
        feats.append((_bag(text), _manim_calls(src_wo_example)))
    # Down-weight constructs every snippet uses (Text, VGroup...) with IDF.
    n = len(feats)
    for k in (0, 1):
        df = Counter(t for f in feats for t in f[k])
        for f in feats:
            for t in list(f[k]):
                f[k][t] *= math.log((1 + n) / (1 + df[t]))
    pairs = []
    for a in range(len(items)):
        for b in range(a + 1, len(items)):
            s_text = _cos(feats[a][0], feats[b][0])
            s_code = _cos(feats[a][1], feats[b][1])
            score = 0.6 * s_text + 0.4 * s_code
            if score >= args.min:
                pairs.append((score, s_text, s_code, items[a]["id"], items[b]["id"]))
    for score, st, sc, x, y in sorted(pairs, reverse=True):
        print(f"{score:.2f}  (text {st:.2f}, code {sc:.2f})  {x}  ↔  {y}")
    if not pairs:
        print(f"no pairs above {args.min}")


# ------------------------------------------------------------------- test ---
def cmd_test(args):
    ids = args.ids or [i["id"] for i in knowledge.items() if i.get("status") != "deprecated"]
    fails = 0
    for iid in ids:
        ok, msg = render.item(iid)
        print(("✓ " if ok else "✗ ") + iid)
        if not ok:
            fails += 1
            print("   " + msg.replace("\n", "\n   ")[-1200:])
    print(f"\n{len(ids) - fails}/{len(ids)} render")
    return 1 if fails else 0


def cmd_index(_):
    knowledge.build_index()
    print(f"wrote {KNOWLEDGE_DIR / 'INDEX.md'}")


# ----------------------------------------------------------------- review ---
def cmd_review(_):
    """Have Claude read the whole library and write a consolidation report."""
    from sleepy.agent import run_agent

    reports = KNOWLEDGE_DIR / "reviews"
    reports.mkdir(exist_ok=True)
    out = reports / f"review-{datetime.now():%Y%m%d-%H%M}.md"
    import io, contextlib  # noqa: E401
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        cmd_dupes(argparse.Namespace(min=0.35))
        cmd_stats(None)
    system = ("You are reviewing the SleepyPresentations Manim knowledge library for quality. "
              "Read knowledge_library/INDEX.md, STYLE.md and every items/*/snippet.py + meta.json. "
              f"Write ONE markdown report to {out} with sections: Merge candidates (which items, "
              "the unified signature you'd propose), Generalize (items that should gain a parameter), "
              "Deprecate (dead or superseded), Gaps (common presentation moments with no item), "
              "Style drift (items breaking STYLE.md). Be concrete. Do not edit any item.")
    prompt = "Heuristic signals to start from:\n```\n" + buf.getvalue() + "\n```"
    run_agent(prompt, system, allowed_tools=["Read", "Glob", "Grep", "Write"], max_turns=40,
              on_log=print, writable=[reports])
    print(f"\nreport: {out}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("stats").set_defaults(fn=cmd_stats)
    sub.add_parser("validate").set_defaults(fn=cmd_validate)
    d = sub.add_parser("dupes")
    d.add_argument("--min", type=float, default=0.45)
    d.set_defaults(fn=cmd_dupes)
    t = sub.add_parser("test")
    t.add_argument("ids", nargs="*")
    t.set_defaults(fn=cmd_test)
    sub.add_parser("index").set_defaults(fn=cmd_index)
    sub.add_parser("review").set_defaults(fn=cmd_review)
    args = p.parse_args()
    sys.exit(args.fn(args) or 0)


if __name__ == "__main__":
    main()
