# Architecture

## The parts

```
 browser (templates/index.html, static/app.js)
    │  POST audio, poll status, play video
    ▼
 Flask server (app.py) ──────────────── serves data/presentations/<id>/ files
    │  enqueue(id)
    ▼
 one background worker thread (sleepy/pipeline.py)
    │
    ├─ transcribe ─ faster-whisper, local, no network   (sleepy/transcribe.py)
    ├─ direct ───── Claude agent writes plan + scene     (sleepy/agent.py, prompts/direct.md)
    ├─ render ───── manim + ffmpeg, subprocesses         (sleepy/render.py)
    └─ learn ────── Claude agent updates the library     (prompts/learn.md)
                         │
                         ▼
                 knowledge_library/ (git-tracked, shared by all presentations)
```

There is **one Python process**: Flask handles requests on its own threads, and a single
daemon thread (`sleepy-worker`) processes presentations **one at a time** from an in-memory
queue. Rendering is CPU-heavy, so the work is deliberately serialized. There's no database:
all state is files on disk.

## Source layout

| Path | Role |
|---|---|
| `app.py` | Flask app: page, JSON API, media files. Starts the worker. |
| `sleepy/config.py` | All settings (env vars, or `.env`) and the main paths |
| `sleepy/store.py` | Presentation folders and their `meta.json` (thread-safe writes) |
| `sleepy/pipeline.py` | The queue, the worker, and the four stages |
| `sleepy/transcribe.py` | ffmpeg → 16 kHz mono → faster-whisper → word timestamps |
| `sleepy/agent.py` | Wrapper around the Claude Agent SDK, including the write sandbox |
| `sleepy/brand.py` | Loads the active brand (name, logo, fonts, colours for UI and video) |
| `sleepy/footer.py` | Draws the brand footer and overlays it on rendered videos and preview stills |
| `sleepy/auth.py` | Chooses and checks how Claude is reached (login vs API key) |
| `sleepy/prompts/*.md` | System prompts for the director and the librarian |
| `sleepy/render.py` | Manim/ffmpeg helpers, also a CLI the agents call |
| `sleepy/runtime.py` | `SyncedScene` and the style constants. Imported by every scene. |
| `sleepy/knowledge.py` | Library schema, validation, `INDEX.md` generation, usage counts |
| `tools/library.py` | Library maintenance CLI (stats, validate, dupes, test, index, review) |
| `brands/` | Brand folders: `default/` (yours) and `_example/`, see [branding.md](branding.md) |
| `knowledge_library/` | The library itself (see [knowledge-library.md](knowledge-library.md)) |
| `test_monologues/` | Scripts to read aloud when testing, easy → hard |
| `refresh.sh` | Kill whatever is on the port, clear `__pycache__`, restart the server |
| `data/` | Runtime output, git-ignored |

## A presentation on disk

Each recording gets a folder `data/presentations/<id>/`. The id is
`YYYYMMDD-HHMMSS-xxxx` (local time plus 4 random hex digits), so folders sort by date.

| File | Written by | Contents |
|---|---|---|
| `meta.json` | store / pipeline | status, stage, title, summary, error, timestamps, learned/updated/rejected |
| `recording.<ext>` | upload | The original file, untouched |
| `audio.wav` | transcribe | 16 kHz mono copy, used by Whisper and for playback/stitching |
| `transcript.json` | transcribe | `{duration, text, segments[], words[{w, start, end}]}` |
| `transcript.txt` | transcribe | Compact text version for the director to read |
| `plan.json` | director | Title, summary, beats, which library items were used, new techniques |
| `scene.py` | director | The Manim scene (`class Presentation(SyncedScene)`) |
| `video.mp4` | render | The final video, **silent** |
| `presentation.mp4` | stitch | Video + audio, only when the user asks for it |
| `log.txt` | pipeline | Stage markers, every agent message and tool call, errors |
| `media/`, `media_check/`, `media_preview/`, `preview/` | render | Manim scratch output and preview PNGs |

Older presentations may have only `presentation.mp4` and no `video.mp4`; the UI handles
both (see [web-app.md](web-app.md)).

## Status values

`meta.json` → `status` is one of:

```
queued → transcribing → directing → rendering → learning → done
                     (any stage can end in) → failed
```

`stage` holds the same value while work is in progress; the UI uses it for the progress
steps. On `failed`, `error` holds a short message, and `log.txt` has the full traceback.

## Design decisions worth knowing

- **The audio is the clock.** Scenes never hard-code times; they look up when words are
  spoken. See [scenes-and-sync.md](scenes-and-sync.md).
- **Scenes copy library code instead of importing it.** Each `scene.py` is self-contained,
  so changing the library never breaks an old presentation. The cost: improving an item
  only helps future presentations.
- **Video and audio are kept separate** until you stitch. The browser plays the silent
  video with the WAV kept in sync, so finishing a render never requires re-encoding audio.
- **Agents are sandboxed** to specific tools and specific writable folders. See
  [agents-and-auth.md](agents-and-auth.md).
- **The library only accepts code that renders.** The pipeline re-renders everything the
  librarian touched and throws out or reverts what fails.
