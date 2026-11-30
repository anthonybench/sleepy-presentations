"""recording -> transcript -> (agent) plan + scene -> render -> (agent) learn.

One background worker processes presentations sequentially (rendering is heavy).
"""
from __future__ import annotations

import json
import queue
import threading
import traceback
from pathlib import Path

from . import knowledge, render, store, transcribe
from .agent import run_agent
from .config import DIRECT_MAX_TURNS, KNOWLEDGE_ITEMS_DIR, LEARN_MAX_TURNS

PROMPTS = Path(__file__).parent / "prompts"

READ_TOOLS = ["Read", "Glob", "Grep"]
RENDER_BASH = ["Bash(python -m sleepy.render:*)", "Bash(python3 -m sleepy.render:*)"]

_q: "queue.Queue[str]" = queue.Queue()
_started = False
current: str | None = None  # id the worker is processing right now


def enqueue(pid: str) -> None:
    store.write_meta(pid, status="queued", stage="queued", error=None)
    _q.put(pid)


def start_worker() -> None:
    global _started
    if _started:
        return
    _started = True
    # Resume anything interrupted by a server restart.
    for m in store.list_all():
        if m.get("status") not in ("done", "failed"):
            _q.put(m["id"])
    threading.Thread(target=_loop, daemon=True, name="sleepy-worker").start()


def _loop() -> None:
    global current
    while True:
        pid = _q.get()
        if not (store.pdir(pid) / "meta.json").exists():
            continue  # deleted while queued
        current = pid
        try:
            process(pid)
        except Exception as e:  # noqa: BLE001
            try:
                store.log(pid, traceback.format_exc())
                store.write_meta(pid, status="failed", error=str(e)[:500])
            except Exception:  # noqa: BLE001
                traceback.print_exc()
        finally:
            current = None


def _stage(pid: str, name: str) -> None:
    store.write_meta(pid, status=name, stage=name)
    store.log(pid, f"== {name} ==")


def process(pid: str) -> None:
    d = store.pdir(pid)
    meta = store.read_meta(pid)
    logf = lambda s: store.log(pid, s)  # noqa: E731

    # 1. transcribe -------------------------------------------------------
    if not (d / "transcript.json").exists():
        _stage(pid, "transcribing")
        t = transcribe.run(d / meta["audio"], d)
        logf(f"transcribed {t['duration']}s, {len(t['words'])} words")
        if not t["words"]:
            raise RuntimeError("No speech detected in the recording.")
    t = json.loads((d / "transcript.json").read_text())

    # 2. direct (plan + scene, self-checked) ------------------------------
    knowledge.build_index()
    if not (d / "scene.py").exists() or not render.check(pid)[0]:
        _stage(pid, "directing")
        _direct(pid, t, logf)
        ok, msg = render.check(pid)
        if not ok:
            raise RuntimeError("Scene still fails its check after directing:\n" + msg[-800:])
    plan = json.loads((d / "plan.json").read_text()) if (d / "plan.json").exists() else {}
    store.write_meta(pid, title=plan.get("title") or meta.get("title"),
                     summary=plan.get("summary", ""))

    # 3. final render (with up to 2 agent repair passes) ----------------
    _stage(pid, "rendering")
    for attempt in range(3):
        ok, msg = render.final(pid)
        if ok:
            break
        logf(f"final render failed (attempt {attempt + 1}):\n{msg[-1500:]}")
        if attempt == 2:
            raise RuntimeError("Final render failed:\n" + msg[-800:])
        _direct(pid, t, logf, error=msg)

    # 4. learn ---------------------------------------------------------------
    _stage(pid, "learning")
    knowledge.bump_usage(plan.get("knowledge_used", []))
    try:
        _learn(pid, logf)
    except Exception:  # noqa: BLE001 — learning is best-effort; the video is done
        logf("learning failed (non-fatal):\n" + traceback.format_exc())
    knowledge.build_index()

    store.write_meta(pid, status="done", stage="done", error=None)
    logf("done")


def _direct(pid: str, t: dict, logf, error: str | None = None) -> None:
    d = store.pdir(pid)
    system = (PROMPTS / "direct.md").read_text().format(
        pdir=str(d), pid=pid, duration=t["duration"])
    if error:
        prompt = (f"`{d}/scene.py` failed its final render with this error. Fix it, "
                  f"re-run the check, and reply with the title.\n\n```\n{error[-3000:]}\n```")
    else:
        prompt = f"Direct presentation `{pid}`. Start by reading `{d}/transcript.txt`."
    res = run_agent(prompt, system, allowed_tools=READ_TOOLS + ["Write", "Edit"] + RENDER_BASH,
                    max_turns=DIRECT_MAX_TURNS, on_log=logf, writable=[d])
    if res:
        logf(f"director finished: turns={res.num_turns} cost=${res.total_cost_usd or 0:.3f}")


def _snapshot() -> dict:
    """item id -> hash of its files, to detect what the librarian changed."""
    import hashlib
    out = {}
    for d in KNOWLEDGE_ITEMS_DIR.iterdir():
        if d.is_dir():
            h = hashlib.sha1()
            for f in sorted(d.glob("*")):
                if f.is_file():
                    h.update(f.read_bytes())
            out[d.name] = h.hexdigest()
    return out


def _learn(pid: str, logf) -> None:
    d = store.pdir(pid)
    system = (PROMPTS / "learn.md").read_text().format(
        pdir=str(d), pid=pid, schema=json.dumps(knowledge.SCHEMA, indent=2))
    prompt = f"Harvest reusable techniques from presentation `{pid}`."
    before = {p.name for p in KNOWLEDGE_ITEMS_DIR.iterdir()}
    snap = _snapshot()
    res = run_agent(prompt, system, allowed_tools=READ_TOOLS + ["Write", "Edit"] + RENDER_BASH,
                    max_turns=LEARN_MAX_TURNS, on_log=logf, writable=[KNOWLEDGE_ITEMS_DIR])
    added = sorted({p.name for p in KNOWLEDGE_ITEMS_DIR.iterdir()} - before)
    # Drop anything the librarian left broken so the library never rots.
    for iid in added:
        idir = KNOWLEDGE_ITEMS_DIR / iid
        meta_p = idir / "meta.json"
        errs = knowledge.validate(json.loads(meta_p.read_text()), idir) if meta_p.exists() else ["no meta.json"]
        if errs:
            logf(f"quarantining {iid}: {errs}")
            q = KNOWLEDGE_ITEMS_DIR.parent / "_quarantine"
            q.mkdir(exist_ok=True)
            idir.rename(q / iid)
    after = _snapshot()
    updated = sorted(i for i in snap if i in after and after[i] != snap[i])
    if updated:
        logf(f"updated items: {updated}")
    store.write_meta(pid, learned=[i for i in added if (KNOWLEDGE_ITEMS_DIR / i).exists()],
                     updated=updated)
    if res:
        logf(f"librarian finished: {(res.result or '').strip()[:300]}")
