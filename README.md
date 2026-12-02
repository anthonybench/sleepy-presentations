# SleepyPresentations

Talk into a microphone. Get back a Manim video whose visuals land in sync
with what you said.

One page, one button. Everything else is the knowledge layer getting smarter.

How it all works under the hood, for developers: [`docs/`](docs/README.md).

```
 record ─▶ transcribe ─▶ direct ─▶ render ─▶ learn
 (browser)  (whisper,     (Claude    (manim +  (Claude harvests new
            word times)   agent)     ffmpeg)    techniques into the library)
```

## Setup (macOS)

```bash
brew install ffmpeg pango pkg-config cairo      # manim's native deps
python3 -m venv .venv            # Python 3.10+ && source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env  # choose how to reach Claude (see "Connecting to Claude")
claude login          # once, if you use login mode and haven't signed in yet

python app.py         # → http://localhost:5050
```

### Connecting to Claude

Set `SLEEPY_AUTH` in `.env` (git-ignored):

| Mode | Uses | Good for |
|---|---|---|
| `login` (default) | whatever account Claude Code is signed into on this machine (`claude login`): your company's Claude login at work, your own Claude account at home | your own machine; no keys to manage |
| `api_key` | `ANTHROPIC_API_KEY` from `.env`, billed per token via console.anthropic.com | machines with no Claude login, servers, sharing the tool with others |

In `login` mode, any `ANTHROPIC_API_KEY` in your shell is ignored. Claude Code would
otherwise prefer the key over your login without telling you. The home page shows which
account is connected, or what's wrong; click the status line to check again.

The Inter font makes everything look right: `brew install --cask font-inter`.

The first recording downloads the Whisper model (~150 MB for `base.en`).

## Using it

- **Record** with the button, or **upload audio**: use the link under it, or drag a file onto the page. Anything ffmpeg can read works (m4a, mp3, wav, flac, even a .mov).
- **Metronome**: a silent, visual 4-beat pulse to help you pace yourself while you talk. Toggle it and set the BPM under the record button. Beat one restarts when you hit record. The setting is remembered.
- Each finished presentation has **stitch audio + video into one file**, plus separate video-only and audio-only downloads.

## How it works

| Stage | What happens | Where |
|---|---|---|
| transcribe | `faster-whisper` → word-level timestamps | `sleepy/transcribe.py` |
| direct | Claude agent reads the transcript + `knowledge_library/`, writes `plan.json` and `scene.py`, runs `python -m sleepy.render check`, renders preview frames and **looks at them**, fixes, repeats | `sleepy/prompts/direct.md` |
| render | Manim renders `Presentation` to a silent `video.mp4`. Failures go back to the agent (2 repair passes). The page plays it in sync with your audio; **stitch** (button, or `python -m sleepy.render stitch <id>`) makes a combined `presentation.mp4` only when you ask | `sleepy/render.py` |
| learn | A second agent compares the scene to the library and adds/generalizes items. Every new item must render on its own or it's quarantined | `sleepy/prompts/learn.md` |

### Sync

Generated scenes subclass `SyncedScene` (`sleepy/runtime.py`). The audio is
the clock:

```python
self.play_at(self.t("thirty thousand"), GrowFromEdge(bar, DOWN))   # start when it's said
self.play_until(self.t("next point"), FadeOut(old))                # end when it's said
self.finish()                                                      # hold to the end of the audio
```

`self.t(phrase)` looks the phrase up in the word-level transcript, so the
agent anchors beats to *words*, never to hand-typed seconds.

### Knowledge library

```
knowledge_library/
  STYLE.md        house style (palette, type, rules)
  INDEX.md        auto-generated catalogue — the agent's table of contents
  items/<id>/
    meta.json     id, category, tags, summary, when_to_use, functions, status, use_count…
    snippet.py    reusable function(s) + `class Example` that renders standalone
    sample_transcript.json   (optional) fake timings for Example
```

Generated scenes **copy** snippets rather than import them, so old
presentations keep rendering after the library is refactored.

### Library tooling

```bash
python -m tools.library stats       # coverage by category, usage, never-used items
python -m tools.library validate    # schema + snippet checks
python -m tools.library dupes       # near-duplicate detection (text + Manim-construct fingerprints)
python -m tools.library test        # render every Example — catches rot after a manim upgrade
python -m tools.library review      # Claude writes a merge/generalize/gaps report to knowledge_library/reviews/
```

### Training the library

Start easy and ramp up: a 30-second talk with one statistic, then a list,
then a process, then comparisons, then a full 5-minute talk. Each run that
needs something new leaves it behind in `items/`. Run `dupes` / `review`
every so often and consolidate.

## Config (env vars, or `.env`)

| Var | Default | |
|---|---|---|
| `SLEEPY_AUTH` | `login` | `login` or `api_key`. See "Connecting to Claude" |
| `ANTHROPIC_API_KEY` | | only used when `SLEEPY_AUTH=api_key` |
| `SLEEPY_BRAND` | `default` | brand folder for name, logo, fonts and colours. See [docs/branding.md](docs/branding.md) |
| `SLEEPY_WHISPER_MODEL` | `base.en` | `small.en` is more accurate, slower |
| `SLEEPY_RENDER_QUALITY` | `m` | `l` 480p15 · `m` 720p30 · `h` 1080p60 · `k` 4K |
| `SLEEPY_CLAUDE_MODEL` | your login's default | e.g. a specific Claude model id |
| `SLEEPY_DIRECT_MAX_TURNS` / `SLEEPY_LEARN_MAX_TURNS` | 60 / 40 | agent budgets |
| `PORT` | 5050 | |

## Going to production later

Use `SLEEPY_AUTH=api_key`: a Claude subscription login is for your own use,
and anything other people use should run on an API key. Beyond that you'd want a
real job queue (RQ/Celery) instead of the in-process worker, a per-user data
dir, and rendering in a sandbox since the agent writes and runs Python.
