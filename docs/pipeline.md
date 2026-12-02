# The pipeline

Everything here is in `sleepy/pipeline.py`. Entry point: `process(pid)`.

## Queue and worker

- `enqueue(pid)` sets the status to `queued` and puts the id on a `queue.Queue`.
- `start_worker()` runs once at server start. It **re-queues every presentation that isn't
  `done` or `failed`**, so work interrupted by a restart resumes. Then it starts one daemon
  thread running `_loop()`.
- `_loop()` takes ids one at a time. A presentation deleted while queued is skipped. Any
  exception marks the presentation `failed`, with the traceback in `log.txt`.
- `pipeline.current` holds the id being worked on; the API uses it to refuse deleting a
  presentation mid-run.

## Stages are resumable

`process()` checks what already exists before doing each stage, so **Retry continues
where things stopped** rather than starting over:

| Stage | Skipped when |
|---|---|
| transcribe | `transcript.json` exists |
| direct | `scene.py` exists **and** passes `render.check` |
| render | never skipped |
| learn | never skipped |

To force a stage to run again, delete its output. For example, delete `scene.py` to
re-direct with the same transcript, or delete `transcript.json` to re-transcribe (say,
after switching to a bigger Whisper model).

## 1. Transcribe (`sleepy/transcribe.py`)

1. ffmpeg converts the recording to `audio.wav` (16 kHz, mono).
2. ffmpeg decodes that again to raw float32 samples, which are handed to faster-whisper.
   Whisper gets samples rather than a path because faster-whisper's own decoder (PyAV)
   breaks between versions.
3. Whisper runs with `word_timestamps=True` and a voice-activity filter, and the result is
   saved as `transcript.json` (machine-readable) and `transcript.txt` (compact text for the
   agent: segments, then `word@start` pairs).

The model (`SLEEPY_WHISPER_MODEL`, default `base.en`) is loaded once per process and
downloaded on first use. If no words are detected, the stage fails with "No speech
detected".

## 2. Direct (the director agent)

1. `knowledge.build_index()` regenerates `knowledge_library/INDEX.md` so the agent sees the
   current library.
2. `_direct()` runs a Claude agent with the system prompt `sleepy/prompts/direct.md`. The
   agent:
   - reads `transcript.txt`, `STYLE.md`, `INDEX.md`, the snippets it wants, and `runtime.py`
   - writes `plan.json` (the beat sheet) and `scene.py` (copying library functions into it)
   - runs `python -m sleepy.render check <id>` until the scene runs without errors
   - runs `python -m sleepy.render frames <id> <times...>`, then **reads the PNGs** (the
     agent can see images) and fixes layout problems, up to 3 rounds
   - replies with the title
3. The pipeline runs `render.check` itself. If it still fails, the stage fails.
4. The title and summary from `plan.json` are copied into `meta.json`.

`plan.json` format:

```json
{
  "title": "Four Hours to Five Minutes",
  "summary": "one sentence",
  "beats": [
    {"start": 0.0, "end": 3.3, "quote": "Let's look at how long it takes",
     "intent": "Pose the question", "visual": "A clock draws and its hand sweeps",
     "knowledge_items": [], "new_technique": "clock-sweep"}
  ],
  "knowledge_used": ["pictogram-icons", "bar-chart-grow"],
  "new_techniques": [{"name": "...", "function": "clock_icon", "description": "..."}]
}
```

`knowledge_used` drives usage counts; `new_techniques` tells the librarian where to look.

## 3. Render (`sleepy/render.py`)

`render.final(pid)` runs Manim at `SLEEPY_RENDER_QUALITY` (default `m`, 720p30) and writes
the result to `video.mp4` without audio (`-an`, `+faststart` so browsers can play it before
it fully downloads). If the brand has a footer, it's overlaid here (re-encoding the video);
otherwise the video stream is copied as-is. See [branding.md](branding.md). Any old `presentation.mp4` is deleted
because it no longer matches.

If the render fails, the error goes back to the director (`_direct(..., error=msg)`) for a
repair, up to **2 repair passes** (3 render attempts in total). After that the stage fails.

The render module's other commands (`check`, `frames`, `stitch`, `item`) are described in
[scenes-and-sync.md](scenes-and-sync.md) and [operations.md](operations.md).

## 4. Learn (the librarian agent)

Learning is **best-effort**: if this stage throws, the error is logged and the presentation
is still marked `done`. The video is already finished.

1. `knowledge.bump_usage(plan["knowledge_used"])` increments `use_count` and sets
   `last_used_at` on each item the director used.
2. The pipeline takes a hash snapshot of every item folder and a full **backup copy** of
   `knowledge_library/items/` in a temp directory.
3. The librarian agent runs with `sleepy/prompts/learn.md`. It may add up to 3 items or edit
   existing ones (see [knowledge-library.md](knowledge-library.md)).
4. **Verification, done by the pipeline itself** (`_verify`): for every item that was added
   or changed, check `meta.json` against the schema and render the item's `Example` with
   `render.item()`.
5. If anything failed, the librarian gets **one repair pass** with the errors. Everything
   is then verified again, because the repair might touch other items.
6. Anything still failing is removed:
   - a **new** item moves to `knowledge_library/_quarantine/<id>` (or `<id>-<pid>` if that
     name is taken)
   - an **edited** item is restored from the backup
7. `meta.json` records `learned`, `updated` and `rejected`; the UI shows them.
8. `INDEX.md` is rebuilt.

Why the pipeline verifies instead of trusting the agent: in early runs the librarian had a
shell command denied, wrongly concluded it had no shell at all, and saved items it had
never rendered. It said so in its log, but nothing acted on it.

## Reading `log.txt`

```
[12:43:15] == directing ==                    stage marker
[12:43:20] tool: Read .../transcript.txt      every tool call the agent makes
[12:43:31] claude: I'll use bar-chart-grow…   the agent's own text (truncated to 400 chars)
[12:44:46] director finished: turns=23 cost=$0.700
[12:44:48] == learning ==
[12:45:40] verify bar-chart-grow: ok          pipeline verification
[12:45:41] librarian finished: updated bar-chart-grow
```

`cost` is what the SDK reports. On a subscription login it's an estimate, not a bill.
