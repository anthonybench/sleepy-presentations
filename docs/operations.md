# Operations

## Requirements

- macOS (the setup instructions assume Homebrew; Linux works with equivalent packages)
- Python 3.10+
- `ffmpeg`, plus Manim's native dependencies: `pango pkg-config cairo`
- the Claude Code CLI (`claude`), signed in or with an API key (see
  [agents-and-auth.md](agents-and-auth.md))
- optional: the Inter font (`brew install --cask font-inter`)

## Setup

```bash
brew install ffmpeg pango pkg-config cairo
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # choose SLEEPY_AUTH
claude login                # if using login mode
python app.py               # http://localhost:5050
```

The first transcription downloads the Whisper model (~150 MB for `base.en`) into the
Hugging Face cache.

## Running

- `python app.py` binds to `127.0.0.1:$PORT` (default 5050), local only.
- `./refresh.sh` kills whatever is listening on the port, clears `__pycache__`, activates
  `.venv` and starts the server. Use it after pulling or editing code.
- The worker starts with the server, and anything left unfinished is resumed.

## Docker

`Dockerfile` builds a two-stage image: compilers and `-dev` headers stay in the build stage,
and the runtime stage has Python, ffmpeg, cairo/pango, librsvg, fontconfig and the Inter
font. It runs as a non-root user `app` (uid 1000), listens on `0.0.0.0:5050`
(`HOST`/`PORT`), and has a health check on `/`.

| Volume | Holds | If you don't keep it |
|---|---|---|
| `/app/data` | recordings, transcripts, scenes, videos | presentations are lost with the container |
| `/app/knowledge_library` | the library, which grows with use | the library resets to the seeds on every new container |
| `/home/app/.claude` | Claude login, if you run `docker exec -it sleepy claude login` | you sign in again |
| `/home/app/.cache/huggingface` | the Whisper model | it's downloaded again (~150 MB) |

A **named** volume on `/app/knowledge_library` starts as a copy of the seed library baked
into the image. After that, it's yours: upgrading the image doesn't overwrite it, so new seed
items in a later release won't appear by themselves. Copy them in from the repo if you want them.

`docker-compose.yml` also bind-mounts `./brands` read-only, so brands that aren't in the
image (customer brands are excluded by `.dockerignore`) can be selected with `SLEEPY_BRAND`.

Claude inside the container: `SLEEPY_AUTH=api_key` + `ANTHROPIC_API_KEY`, or a subscription
token in `CLAUDE_CODE_OAUTH_TOKEN` (made with `claude setup-token` on your own machine). The
Agent SDK's bundled CLI is linked as `claude` in the image, so `claude setup-token` and
`claude login` also work through `docker exec`.

Publishing: `.github/workflows/docker.yml` builds `linux/amd64` and `linux/arm64` images and
pushes them to Docker Hub on pushes to `main` (`:latest`) and `v*` tags, then syncs
`README.md` to the Docker Hub page with links made absolute. It needs the repository secrets
`DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN`.

## Configuration

Set in the environment or in `.env` (environment wins). Defined in `sleepy/config.py`.

| Variable | Default | Meaning |
|---|---|---|
| `SLEEPY_AUTH` | `login` | `login` or `api_key` |
| `ANTHROPIC_API_KEY` | | used only with `SLEEPY_AUTH=api_key` |
| `SLEEPY_CLAUDE_MODEL` | CLI default | model for all agents |
| `SLEEPY_DIRECT_MAX_TURNS` | 60 | director turn budget |
| `SLEEPY_LEARN_MAX_TURNS` | 40 | librarian turn budget |
| `SLEEPY_WHISPER_MODEL` | `base.en` | `tiny.en` / `base.en` / `small.en` / `medium.en` / `large-v3` |
| `SLEEPY_RENDER_QUALITY` | `m` | `l` 480p15, `m` 720p30, `h` 1080p60, `k` 4K |
| `SLEEPY_BRAND` | `default` | brand folder name under `brands/`, or a path. See [branding.md](branding.md). |
| `SLEEPY_FONT` | brand's video font | overrides the font for all scene text |
| `SLEEPY_DATA_DIR` | `./data` | where presentations are stored |
| `HOST` | `127.0.0.1` | interface to listen on (`0.0.0.0` in Docker) |
| `PORT` | 5050 | web server port |

## Disk usage and cleanup

- `data/presentations/<id>/media*/` folders are Manim scratch output. After a presentation
  is `done`, they can be deleted; `video.mp4` is the real output.
- `.cache/item_renders/` holds knowledge-item test renders and can always be deleted.
- `knowledge_library/_quarantine/` holds rejected items; delete them once you've looked.
- Deleting a presentation in the UI deletes its whole folder.

## Testing changes

There's no automated test suite. Checks, from cheapest to most expensive:

```bash
python -m tools.library validate          # library schema
python -m tools.library test              # every library Example renders
python -m sleepy.render check <id>        # an existing scene still runs
```

End to end: record or upload one of `test_monologues/` (they go from easy to hard, see
its README) and read the presentation's `log.txt`.

## Troubleshooting

| Symptom | Look at |
|---|---|
| Red auth line / "Claude isn't connected" | `claude auth status`; `.env` → `SLEEPY_AUTH`; `claude login` |
| "No speech detected" | The recording is silent or very short. Try playing `audio.wav`. |
| Stuck in `directing` for a long time | `log.txt`: the agent may be looping on check/frames. It stops at the turn limit. |
| "Scene still fails its check after directing" | Run `python -m sleepy.render check <id>` and read the error. Fix `scene.py` by hand and Retry. |
| Animations at the wrong moment | A `self.t("…")` phrase doesn't match `transcript.txt`, so it fell back to "now" (see [scenes-and-sync.md](scenes-and-sync.md)) |
| Text in the wrong font (videos) | The brand's `video.font` isn't installed on this machine. Install it or set `SLEEPY_FONT`. |
| Server won't start: `BrandError` | The message lists each problem in `brand.json`, see [branding.md](branding.md) |
| `MathTex` / LaTeX errors | No LaTeX installed. Use `Text` instead, or install MacTeX. |
| Library items broke after a manim upgrade | `python -m tools.library test`, then fix the failing snippets |
| Learning failed (but the video is fine) | `log.txt` after `== learning ==`. It's non-fatal, so just look at what was rejected. |
| A code change doesn't take effect | `./refresh.sh`. The server doesn't auto-reload. |
