# Scenes and sync

Every presentation's `scene.py` is an ordinary Manim file. What makes it line up with the
audio is `SyncedScene` in `sleepy/runtime.py`.

## The shape of a scene

```python
from sleepy.runtime import *          # all of manim + SyncedScene + style constants


# from knowledge: keyword-pop
def keyword_pop(scene, text, at, color=ACCENT):
    ...                                # copied from knowledge_library/items/keyword-pop/snippet.py


class Presentation(SyncedScene):       # the class name must be exactly "Presentation"
    def construct(self):
        title = Text("Four hours", font=FONT, weight=LIGHT)
        self.play_at(self.t("let's look"), Write(title), run_time=1.0)
        self.play_until(self.t("by hand"), FadeOut(title))
        keyword_pop(self, "Five minutes", self.t("five minutes"))
        self.finish()                  # hold the last frame until the audio ends
```

Rules:

- The class must be called `Presentation` (`render.py` looks for that name).
- Copy library functions into the file, with a `# from knowledge: <id>` comment, instead
  of importing from `knowledge_library/`.
- **Never set an attribute called `duration` on a Scene.** Manim uses that name
  internally. The runtime uses `audio_duration`.
- Always end with `self.finish()`, or the video will be shorter than the audio.

## How the audio becomes the clock

Manim builds a video by playing animations one after another. Its internal clock
(`self.renderer.time`, exposed as `self.now`) is how many seconds of video exist so far.
`SyncedScene` keeps that clock aligned with the recording:

| Method | What it does |
|---|---|
| `self.t("phrase")` | Seconds into the audio when the phrase **starts** being spoken |
| `self.t("phrase", end=True)` | When the phrase **finishes** |
| `self.wait_until(t)` | Wait (hold the frame) until the clock reaches `t`. Does nothing if already past. |
| `self.play_at(t, *anims, run_time=1.0)` | Wait until `t`, then play. The animation **starts** on the word. |
| `self.play_until(t, *anims)` | Play now, stretched so it **ends** at `t` (minimum 0.25 s) |
| `self.finish(tail=0.5)` | Hold until the end of the audio plus `tail` seconds |
| `self.words_between(t0, t1)` | The transcript words spoken in that window |
| `self.audio_duration` | Length of the recording in seconds |

`self.t()` matching details (see `SyncedScene.t`):

- Case and punctuation are ignored, and the phrase can span several words
  (`"thirty thousand"`).
- It searches **forward from a cursor**. Each successful lookup moves the cursor to that
  match, so if a word is said twice, the second `t("word")` finds the second one. Pass
  `after=<seconds>` to search from a specific time.
- **If the phrase isn't found, it does not raise.** It returns `default` if given,
  otherwise the current clock (`self.now`), meaning "play immediately". This keeps a render
  alive when Whisper mishears a word, but the animation will fire at the wrong moment. When
  something is mistimed, check the phrase against `transcript.txt` first.
- Numbers are matched as Whisper wrote them. If it wrote `4` rather than `four`, use
  `self.t("4")`.

Being late is fine: if the scene is already past `t` (a previous animation ran long),
`play_at` simply starts immediately. Drift doesn't add up, because every beat is anchored
to an absolute time.

## Where the transcript comes from

`SyncedScene.setup()` reads the JSON file named by the `SLEEPY_TRANSCRIPT` environment
variable, which `render.py` sets to the presentation's `transcript.json`. With no transcript,
`t()` returns the current time and `audio_duration` is 0, so the scene still runs, just
untimed. Knowledge items use a fake `sample_transcript.json` for the same purpose.

## Style constants

Exported from `runtime.py`: `BG FG MUTED ACCENT ACCENT_2 ACCENT_3 WARN PALETTE FONT`.
The values come from the active brand's `video` section (see [branding.md](branding.md));
their meanings are in `knowledge_library/STYLE.md`. The background colour is set globally.
Pass `font=FONT` to every `Text(...)`, and never use literal colours (including manim's
`WHITE`/`BLACK`), or the scene breaks under a light brand. The font must be installed on
the machine; `SLEEPY_FONT` overrides it. STYLE.md has the house rules (one focal point, ≤ 7 words per
line, keep within `|x| ≤ 6.4, |y| ≤ 3.4`; the strip below is reserved for the brand footer, avoid `MathTex` unless LaTeX is installed).

## The render CLI

The agents use these commands, and so can you:

```bash
python -m sleepy.render check  <id>            # runs construct() with --dry_run: catches errors, writes no video
python -m sleepy.render frames <id> 2.5 6.1    # 480p render, then PNG stills at those seconds → <id>/preview/
python -m sleepy.render frames <id>            # no times: 7 evenly spaced stills
python -m sleepy.render final  <id>            # full-quality render → video.mp4 (silent)
python -m sleepy.render stitch <id>            # video.mp4 + audio.wav → presentation.mp4
python -m sleepy.render item   <item-id>       # render a knowledge item's Example
```

Each prints `OK` or `FAILED` followed by the last lines of Manim's output, and exits 0 or 1.
Every render runs Manim in a subprocess with `--disable_caching`, with the project root on
`PYTHONPATH` so `from sleepy.runtime import *` works from any folder.

## Debugging a scene by hand

1. `python -m sleepy.render check <id>`. A Python error shows the line in `scene.py`.
2. `python -m sleepy.render frames <id> <times>` and open the PNGs in
   `data/presentations/<id>/preview/`.
3. For a full low-quality video, run Manim directly:
   ```bash
   cd data/presentations/<id>
   SLEEPY_TRANSCRIPT=transcript.json PYTHONPATH=../../.. python -m manim render -ql scene.py Presentation
   ```
4. To check the timing, play the silent video next to the audio in the app (it syncs
   them), or stitch it.
