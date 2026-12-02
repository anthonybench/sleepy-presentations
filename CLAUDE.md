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
- `docs/` is the human developer documentation for every core mechanism. When you change a
  mechanism (pipeline stages, runtime API, library format, auth, API routes), update the matching doc.
- Branding: name/logo/fonts/colours come from `brands/<brand>/brand.json` via `sleepy/brand.py`. Never hard-code
  colours or font names in `static/app.css`, templates, scenes or snippets: use CSS variables / runtime constants.
- Docker: `Dockerfile` + `docker-compose.yml`; published by `.github/workflows/docker.yml`. `.dockerignore` must keep
  excluding `.env` and every brand except `default/` and `_example/` (customer logos and licensed fonts).
