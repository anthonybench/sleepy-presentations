# Agents and auth

## How Claude is called

The app doesn't call the Claude API directly. It uses the **Claude Agent SDK** (Python
package `claude-agent-sdk`), which starts the **Claude Code CLI** as a subprocess. The CLI
runs the agent loop: the model asks to use a tool (read a file, run a command), the CLI runs
it and returns the result, and this repeats until the task is done or the turn limit is hit.

`sleepy/agent.py` → `run_agent(prompt, system_prompt, allowed_tools, max_turns, on_log,
writable)` wraps one complete agent task:

- `system_prompt`: the role (from `sleepy/prompts/*.md`)
- `prompt`: the task ("Direct presentation `<id>`…")
- every message is streamed to `on_log` (`log.txt`): the agent's text as `claude: …`, tool
  calls as `tool: <name> <path or command>`
- returns the SDK's `ResultMessage` (turn count, cost, final text)

It's synchronous: it runs its own `asyncio` loop, so the worker thread just calls it.

## Sandboxing

The agents write and run Python, so each run is limited in three ways:

1. **Allowed tools** (`allowed_tools`), with `permission_mode="dontAsk"`, which means
   anything not on the list is **denied**, never asked about (nobody is there to answer):
   - director and librarian: `Read Glob Grep Write Edit` plus
     `Bash(python -m sleepy.render:*)`, so the only shell commands allowed are the render
     CLI.
   - `tools.library review`: read tools plus `Write`.
2. **Writable directories**: a `PreToolUse` hook (`_write_guard`) checks the target path of
   every `Write`/`Edit`. Paths outside the allowed folders are denied, with a message
   telling the agent where it may write.
   - director: only its presentation folder
   - librarian: only `knowledge_library/items/`
   - review: only `knowledge_library/reviews/`
3. **Turn limits**: `SLEEPY_DIRECT_MAX_TURNS` (60), `SLEEPY_LEARN_MAX_TURNS` (40; the
   librarian's repair pass gets half).

This is guard-rails, not a security boundary. `python -m sleepy.render` executes the
scene file, and that file is written by the agent. Before exposing this to other people, run
renders in a container or VM.

A gotcha this caused: a denied command looks to the agent like a generic failure. The
librarian once concluded that "Bash is blocked" after one denied `python -c`, and skipped
verification. The prompt now explains exactly which commands are allowed, and the pipeline
verifies the librarian's work regardless (see [pipeline.md](pipeline.md)).

## The prompts

`sleepy/prompts/direct.md` and `learn.md` are the agents' instructions. They're
**Python `str.format` templates**:

- placeholders: `{pdir}`, `{pid}`, `{duration}` (director), `{schema}` (librarian)
- literal braces, e.g. in JSON examples, **must be doubled**: `{{ }}`. One single brace
  breaks the stage with a `KeyError`/`ValueError` at format time.

Changing the prompts is the main way to change agent behaviour. When you edit one,
re-run a couple of `test_monologues/` and read the `log.txt` to see the effect.

## Auth: how the CLI gets credentials

The Claude Code CLI looks for credentials in this order:

1. `ANTHROPIC_API_KEY` in the environment (an API key, billed per token)
2. `CLAUDE_CODE_OAUTH_TOKEN` in the environment (a long-lived subscription token from
   `claude setup-token`: how a Docker container uses a subscription)
3. the account `claude login` signed into on this machine (a Claude subscription:
   personal, Team or Enterprise)

Order 1-before-2 means a stray API key in your shell silently overrides your login.
`sleepy/auth.py` makes the choice explicit with `SLEEPY_AUTH` (in `.env`):

| `SLEEPY_AUTH` | Effect |
|---|---|
| `login` (default) | `auth.apply()` **removes** `ANTHROPIC_API_KEY`/`ANTHROPIC_AUTH_TOKEN` from the process environment at startup, so the CLI always uses the login |
| `api_key` | Requires `ANTHROPIC_API_KEY` (from the shell or `.env`) |

- `auth.cli_path()` finds the CLI the SDK will actually run: the copy bundled inside
  `claude-agent-sdk` first, then `claude` on `PATH`.
- `auth.status()` runs `<cli> auth status --json` (cached for 60 s) and returns
  `{ok, mode, label, problem}`. `GET /api/auth` exposes it, and the home page shows it.
- `auth.require()` runs at the start of every `run_agent` and raises a readable
  `RuntimeError` ("Claude isn't connected: …") so a misconfigured machine fails fast.
- In `api_key` mode, the status check confirms that a key is present, but not that it's
  valid. A bad key shows up as an agent error in `log.txt`.

`.env` is parsed by `sleepy/config.py` (simple `KEY=VALUE` lines). Real environment
variables take precedence over `.env`.

A Claude subscription login is meant for your own use. Anything other people use should
run on an API key.

## Choosing the model

`SLEEPY_CLAUDE_MODEL` sets a specific model for all agents. Unset, the CLI uses its default
for your account. Cheaper models will work, but expect more failed checks and repair
passes on the director, which is the stage that needs the most capability.
