# The web app

A single page served by Flask. No build step, no framework: `templates/index.html`,
`static/app.js`, `static/app.css`. The name, logo, fonts and colours are injected into
the template from the active brand (see [branding.md](branding.md)). `app.css` contains no
literal colours or font names, only CSS variables. The UI is kept deliberately minimal: a record button,
a list, a player.

## API (`app.py`)

| Method & path | Does |
|---|---|
| `GET /` | The page |
| `GET /brand/<file>` | The active brand's logo, favicon and font files (never `brand.json`) |
| `GET /api/auth` | Claude connection status (`?fresh=1` skips the 60 s cache) |
| `GET /api/presentations` | All presentations, newest first |
| `POST /api/presentations` | Multipart upload: `audio` file, optional `source=upload`. Creates and queues a presentation. Returns 201. |
| `GET /api/presentations/<id>` | One presentation |
| `POST /api/presentations/<id>/retry` | Queue it again (resumes, see [pipeline.md](pipeline.md#stages-are-resumable)) |
| `DELETE /api/presentations/<id>` | Delete the folder. 409 if the worker is on it right now. |
| `POST /api/presentations/<id>/stitch` | Make `presentation.mp4` (409 if there's no video yet) |
| `GET /media/<id>/<file>` | Serves `video.mp4`, `presentation.mp4`, `audio.wav` or `recording.*` only. `?download=1` sends it as an attachment named after the title. |

API responses are `meta.json` filtered through `PUBLIC_FIELDS`, plus computed fields from
`store.get()`: `transcript_text`, `has_silent_video`, `has_stitched`, `has_video`, and
`log_tail` (the last 12 log lines). **A new `meta.json` field isn't visible to the
frontend until you add it to `PUBLIC_FIELDS`.**

Upload limits: 500 MB. The file extension is kept if it's in `UPLOAD_EXTS`, otherwise it's
guessed from the MIME type. Anything ffmpeg can read works.

## Frontend (`static/app.js`)

- **Routing** by URL hash: `#/` is the home page (record), `#/p/<id>` is a presentation.
- **List** (left nav): fetched on load, filtered client-side by title and transcript text.
  It re-polls every 4 s while anything is in progress. Delete takes two clicks: the first
  arms the button for 3 s.
- **Recording**: `MediaRecorder` (webm/opus where supported), posted as `source=recording`.
  Upload is the file picker or drag-and-drop onto the page.
- **Metronome**: a silent visual 4-beat pulse to help pace your speech. Its settings are
  saved in `localStorage`.
- **Detail view**: shows progress steps while processing (polls every 3 s), the error
  and a Retry button on failure, and when done: the player, the library notes
  (learned / improved / rejected), and download links.
- **Auth line**: the bottom of the home page shows `Claude: <account>`, or the problem in red.
  Click it to check again.

## Playback without stitching

A finished render is a silent `video.mp4`. The page plays it in a `<video>` while a hidden
`<audio>` element plays `audio.wav`, and `syncAudioToVideo()` keeps them together. It
mirrors play, pause, seek, rate and volume, and re-aligns the audio whenever it drifts more
than 0.12 s from the video. Old presentations that only have `presentation.mp4` play that
file directly, with no separate audio.

## Stitching

"stitch audio + video into one file" calls `render.stitch()`: ffmpeg copies the video
stream and encodes the WAV to AAC 192k into `presentation.tmp.mp4`, then renames it to
`presentation.mp4`. Writing to a temp file first means a failed stitch never leaves a broken
file. A lock (`_stitch_lock`) allows one stitch at a time. Re-rendering deletes the stitched
file, because it would be out of date.
