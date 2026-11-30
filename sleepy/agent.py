"""Thin wrapper around the Claude Agent SDK.

Auth: the SDK drives the Claude Code CLI, which uses whatever you're logged
into (`claude login` → your Claude subscription). Nothing to configure.

Production later: set ANTHROPIC_API_KEY in the environment and the very same
code bills against the API instead. (Make sure it's *unset* for now, or it
will take precedence over your subscription login.)
"""
from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Callable

from claude_agent_sdk import (AssistantMessage, ClaudeAgentOptions, HookMatcher, ResultMessage,
                              TextBlock, ToolUseBlock, query)

from .config import CLAUDE_MODEL, ROOT


def _write_guard(writable: list[Path]):
    """PreToolUse hook: Write/Edit only inside the given directories."""
    roots = [p.resolve() for p in writable]

    async def hook(input_data, tool_use_id, context):
        path = (input_data.get("tool_input") or {}).get("file_path", "")
        p = Path(path) if Path(path).is_absolute() else (ROOT / path)
        p = p.resolve()
        if any(p == r or r in p.parents for r in roots):
            return {}
        return {"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": f"In this stage you may only write inside: "
                                        f"{', '.join(str(r) for r in roots)}",
        }}
    return hook


def run_agent(prompt: str, system_prompt: str, *, allowed_tools: list[str],
              max_turns: int, on_log: Callable[[str], None], writable: list[Path],
              cwd: Path = ROOT) -> ResultMessage | None:
    """Run one agentic task to completion, streaming a readable log."""

    options = ClaudeAgentOptions(
        hooks={"PreToolUse": [HookMatcher(matcher="Write|Edit|MultiEdit",
                                          hooks=[_write_guard(writable)])]},
        system_prompt=system_prompt,
        allowed_tools=allowed_tools,
        # Anything not in allowed_tools is denied rather than prompting —
        # this runs headless inside a web server.
        permission_mode="dontAsk",
        max_turns=max_turns,
        cwd=str(cwd),
        model=CLAUDE_MODEL,
    )

    async def _go():
        result = None
        async for msg in query(prompt=prompt, options=options):
            if isinstance(msg, AssistantMessage):
                for block in msg.content:
                    if isinstance(block, TextBlock) and block.text.strip():
                        on_log("claude: " + block.text.strip().replace("\n", " ")[:400])
                    elif isinstance(block, ToolUseBlock):
                        arg = block.input.get("file_path") or block.input.get("command") \
                            or block.input.get("pattern") or ""
                        on_log(f"tool: {block.name} {str(arg)[:200]}")
            elif isinstance(msg, ResultMessage):
                result = msg
        return result

    return asyncio.run(_go())
