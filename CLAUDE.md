# SleepyPresentations — notes for Claude

- Flask single-page app (`app.py`, `templates/index.html`, `static/`). Keep the UI aggressively minimal.
- Pipeline: `sleepy/pipeline.py` (transcribe → direct → render → learn), one background worker thread.
- Agent prompts live in `sleepy/prompts/*.md` (Python `.format` templates — escape literal braces as `{{ }}`).
- Generated scenes: `from sleepy.runtime import *`, `class Presentation(SyncedScene)`. Never name an
  attribute `duration` on a Scene — manim uses it internally (use `audio_duration`).
- Knowledge items: `knowledge_library/items/<id>/{meta.json,snippet.py}`; `snippet.py` must define
  `class Example`. Validate with `python -m tools.library validate` and `test`.
- `INDEX.md` is generated — run `python -m tools.library index`, don't hand-edit.
- Render output is a silent `video.mp4`; `presentation.mp4` (with audio) exists only after the user stitches.
  Older presentations may only have `presentation.mp4` — the UI handles both.
- `data/` is runtime output and is git-ignored.
