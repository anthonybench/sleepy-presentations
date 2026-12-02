"""How SleepyPresentations reaches Claude.

The agents run through the Claude Agent SDK, which drives the Claude Code CLI.
The CLI decides which credentials to use, in this order:

    1. ANTHROPIC_API_KEY in the environment  (an API key, billed per token)
    2. the account `claude login` signed into (a Claude subscription, personal or company)

That order is a trap: a stray ANTHROPIC_API_KEY in your shell silently wins over
your login. So the mode is explicit (SLEEPY_AUTH in .env, see .env.example), and
enforced here:

    login    remove any API key from this process so the CLI always uses your login
    api_key  require ANTHROPIC_API_KEY and use it
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import time

from .config import AUTH_MODE

MODES = ("login", "api_key")
_API_KEY_VARS = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")

_cache: tuple[float, dict] | None = None


def apply() -> None:
    """Make the environment match the chosen mode. Call once at startup."""
    if AUTH_MODE == "login":
        for k in _API_KEY_VARS:
            os.environ.pop(k, None)


def _cli_status() -> dict:
    exe = shutil.which("claude")
    if not exe:
        return {"error": "The Claude Code CLI (`claude`) isn't installed or isn't on PATH."}
    try:
        out = subprocess.run([exe, "auth", "status", "--json"], capture_output=True,
                             text=True, timeout=20)
        return json.loads(out.stdout)
    except (subprocess.TimeoutExpired, json.JSONDecodeError, OSError) as e:
        return {"error": f"Couldn't read `claude auth status`: {e}"}


def status(max_age: float = 60) -> dict:
    """{ok, mode, label, problem}. Cached briefly; safe to call per request."""
    global _cache
    if _cache and time.time() - _cache[0] < max_age:
        return _cache[1]
    res = {"ok": False, "mode": AUTH_MODE, "label": "", "problem": None}
    if AUTH_MODE not in MODES:
        res["problem"] = f"SLEEPY_AUTH must be one of {', '.join(MODES)} (got '{AUTH_MODE}'). Check .env."
    elif AUTH_MODE == "api_key" and not os.environ.get("ANTHROPIC_API_KEY"):
        res["problem"] = "SLEEPY_AUTH=api_key, but ANTHROPIC_API_KEY isn't set. Add it to .env."
    else:
        s = _cli_status()
        if s.get("error"):
            res["problem"] = s["error"]
        elif not s.get("loggedIn"):
            res["problem"] = "Not signed in to Claude. Run `claude login` in a terminal."
        elif AUTH_MODE == "api_key":
            key = os.environ["ANTHROPIC_API_KEY"]
            res.update(ok=True, label=f"API key …{key[-4:]}")
        else:
            who = s.get("email") or "your Claude account"
            plan = s.get("subscriptionType")
            org = s.get("orgName")
            extra = " · ".join(x for x in (org, f"{plan} plan" if plan else None) if x)
            res.update(ok=True, label=f"{who}" + (f" ({extra})" if extra else ""))
    _cache = (time.time(), res)
    return res


def require() -> None:
    """Raise a readable error before spending time on an agent run that can't authenticate."""
    s = status()
    if not s["ok"]:
        raise RuntimeError("Claude isn't connected: " + s["problem"])
