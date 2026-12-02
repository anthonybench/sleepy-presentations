# Running without AI

Two of the four stages need Claude: **direct** and **learn**. Everything else is ordinary
local software. This page covers what still works without Claude, how to do the AI's jobs by
hand, and where you'd plug in a different model.

## What needs Claude

| Piece | Needs Claude? |
|---|---|
| Recording, upload, playback, stitching, downloads | No |
| Transcription (faster-whisper, local) | No |
| Rendering, `check`, `frames`, `item` | No |
| `tools.library` stats / validate / test / dupes / index | No |
| Director (writing `plan.json` + `scene.py`) | **Yes** |
| Render repair passes | **Yes** (they rerun the director) |
| Librarian (growing the library) | **Yes** |
| `tools.library review` | **Yes** |

Without Claude, a new recording gets transcribed, then fails at `directing` with "Claude
isn't connected". The transcript is kept, so you can take over from there.

## Directing a presentation by hand

1. **Get a transcript.** Record or upload in the app as usual. When it fails at directing,
   `data/presentations/<id>/` already contains `audio.wav`, `transcript.json` and
   `transcript.txt`.

2. **Plan the beats.** Read `transcript.txt`. For each moment worth a visual, note the
   exact words it should land on, and pick an item from `knowledge_library/INDEX.md`
   if one fits. `plan.json` is optional when directing by hand, but write at least
   `{"title": "…", "summary": "…", "knowledge_used": [...]}`: the title shows in the UI
   and `knowledge_used` keeps usage counts honest.

3. **Write `scene.py`.** Start from this template and paste in the snippet functions you
   chose (from `knowledge_library/items/<id>/snippet.py`, without their `Example` class):

   ```python
   from sleepy.runtime import *

   # from knowledge: title-card
   # ...paste functions here...

   class Presentation(SyncedScene):
       def construct(self):
           # one block per beat, each anchored to a phrase from transcript.txt
           ...
           self.finish()
   ```

   Each library item's `Example` class shows how to call its functions. See
   [scenes-and-sync.md](scenes-and-sync.md) for `t`, `play_at` and `play_until`.

4. **Iterate.**
   ```bash
   python -m sleepy.render check <id>               # until it prints OK
   python -m sleepy.render frames <id> 3.2 8.5 14   # look at the PNGs in <id>/preview/
   ```

5. **Finish.** Click **Retry** in the app. The pipeline skips transcription, sees a working
   `scene.py`, renders it and marks the presentation done. The learn stage fails quietly
   without Claude; that's expected and non-fatal. Or render from the command line with
   `python -m sleepy.render final <id>`. In that case `meta.json` isn't updated, so the
   UI will still show the presentation as failed until you Retry.

## Growing the library by hand

When you wrote a technique worth keeping, turn it into an item. The format and the
validate → render → index loop are in
[knowledge-library.md](knowledge-library.md#doing-library-work-by-hand). In short:
copy the helper into `items/<new-id>/snippet.py`, add an `Example`, write `meta.json`,
then run `validate`, `render item` and `index`.

What the librarian applied, and you should too: generalize an existing item with an optional
parameter rather than adding a near-duplicate; keep talk-specific details (particular
wording, particular data) out of the library.

## Swapping in another model

All AI calls go through one function, `sleepy/agent.py` → `run_agent()`. It relies on
three things a replacement must also provide:

1. **An agent loop with tools**, not a single completion: the director reads files, writes
   files, runs `python -m sleepy.render check/frames`, and looks at PNG images to judge
   layout. Any agent framework with file tools, a restricted shell and image input can
   stand in.
2. **The same restrictions**: tool allow-list, writable-directory guard, turn limit (see
   [agents-and-auth.md](agents-and-auth.md#sandboxing)).
3. **Logging** each step through `on_log`, so `log.txt` stays useful.

The prompts in `sleepy/prompts/` aren't Claude-specific and can be reused. The pipeline
doesn't depend on the agent's final message: it checks the files the agent left behind
(`scene.py` passes `check`, items render). Any agent that leaves the right files behind
will work.

A much simpler alternative is a non-agent model: send the transcript, `INDEX.md` and the
relevant snippets in one request, ask for `scene.py` back, then loop "run `check`, send the
error back" a few times. You'd lose the visual self-review, but simple talks would still
work.
