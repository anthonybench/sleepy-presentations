# SleepyPresentations developer docs

These docs explain how the application works, so a developer can maintain, debug and
extend it by reading files instead of asking an AI assistant. The top-level
[`README.md`](../README.md) covers setup and day-to-day use. These pages cover the
mechanisms underneath.

## The idea in one paragraph

You talk; the app produces a [Manim](https://www.manim.community/) video whose visuals
appear exactly when you say the matching words. A local speech model transcribes the audio
with a timestamp for every word. A Claude agent (the **director**) writes a Manim scene,
anchoring each animation to a spoken phrase. Most of the scene's code comes from a growing
**knowledge library** of reusable animation techniques. After each video, a second agent
(the **librarian**) saves any new technique back into the library. Over time the director
needs to invent less.

## Reading order

| Doc | Read it to understand |
|---|---|
| [architecture.md](architecture.md) | The parts, how they connect, where every file lives |
| [pipeline.md](pipeline.md) | What happens to a recording, stage by stage, including failure and retry |
| [scenes-and-sync.md](scenes-and-sync.md) | How a generated scene is written and how it syncs to the audio |
| [knowledge-library.md](knowledge-library.md) | The library's format, how it grows, how it's verified and maintained |
| [agents-and-auth.md](agents-and-auth.md) | How Claude is called, sandboxed, prompted and authenticated |
| [web-app.md](web-app.md) | The Flask API, the single-page frontend, playback and stitching |
| [branding.md](branding.md) | Changing the name, logo, fonts and colours for another organization |
| [operations.md](operations.md) | Setup, config, running, cleaning up, troubleshooting |
| [without-ai.md](without-ai.md) | What still works without Claude, and how to do the AI's jobs by hand |

## Glossary

| Term | Meaning |
|---|---|
| **presentation** | One recording and everything made from it, in `data/presentations/<id>/` |
| **transcript** | Whisper's output: segments plus a start/end time for every word |
| **director** | The Claude agent that turns a transcript into `plan.json` + `scene.py` |
| **librarian** | The Claude agent that harvests new techniques from a finished scene into the library |
| **beat** | One moment of the talk paired with one visual (an entry in `plan.json`) |
| **knowledge item** | One reusable technique: `knowledge_library/items/<id>/` (`meta.json` + `snippet.py`) |
| **SyncedScene** | The Manim `Scene` subclass in `sleepy/runtime.py` whose clock is the audio |
| **anchor** | A time looked up from the transcript with `self.t("phrase")` |
| **stitch** | Muxing the silent rendered video with the original audio into one `.mp4` |
| **brand** | The name, logo, fonts and colours of the UI and videos: `brands/<name>/brand.json` |
| **quarantine** | `knowledge_library/_quarantine/`: new items that failed verification |
