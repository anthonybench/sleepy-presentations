"""SleepyPresentations — one page, one button.

    python app.py            # http://localhost:5050
"""
import os
import re
import threading
from pathlib import Path

from flask import Flask, abort, jsonify, render_template, request, send_from_directory

from sleepy import auth, brand, pipeline, render, store

auth.apply()
brand.load()  # fail at startup, with a readable message, if the brand is misconfigured

_stitch_lock = threading.Lock()

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 500 * 1024 * 1024  # 500 MB of audio is plenty

AUDIO_EXT = {"audio/webm": "webm", "audio/ogg": "ogg", "audio/mp4": "m4a", "audio/x-m4a": "m4a",
             "audio/mpeg": "mp3", "audio/wav": "wav", "audio/x-wav": "wav", "audio/flac": "flac",
             "audio/aac": "aac", "video/mp4": "mp4", "video/quicktime": "mov"}
# Anything ffmpeg can read works; this list just keeps file names sane.
UPLOAD_EXTS = {"webm", "ogg", "oga", "opus", "m4a", "mp3", "wav", "flac", "aac", "aiff", "aif",
               "caf", "mp4", "mov", "m4v", "mkv"}
PUBLIC_FIELDS = ("id", "title", "summary", "status", "stage", "created_at", "error",
                 "transcript_text", "has_video", "has_silent_video", "has_stitched",
                 "log_tail", "learned", "updated", "rejected", "source", "original_name")


def _public(m: dict) -> dict:
    return {k: m.get(k) for k in PUBLIC_FIELDS if k in m}


@app.get("/")
def index():
    return render_template("index.html", brand=brand.web_context())


@app.get("/brand/<path:name>")
def brand_asset(name):
    """The active brand's logo, favicon and font files."""
    if name == "brand.json":
        abort(404)
    return send_from_directory(brand.load()["dir"], name)


@app.get("/api/auth")
def auth_status():
    return jsonify(auth.status(max_age=0 if request.args.get("fresh") else 60))


@app.get("/api/presentations")
def list_presentations():
    return jsonify([_public(m) for m in store.list_all()])


@app.post("/api/presentations")
def create_presentation():
    f = request.files.get("audio")
    if not f:
        abort(400, "missing audio")
    mime = (f.mimetype or "").split(";")[0]
    name = Path(f.filename or "").name
    suffix = Path(name).suffix.lower().lstrip(".")
    ext = suffix if suffix in UPLOAD_EXTS else AUDIO_EXT.get(mime, "webm")
    uploaded = request.form.get("source") == "upload"
    pid = store.create(f.read(), ext,
                       title=Path(name).stem if uploaded and name else "Untitled",
                       source="upload" if uploaded else "recording",
                       original_name=name if uploaded else None)
    pipeline.enqueue(pid)
    return jsonify(_public(store.get(pid))), 201


@app.get("/api/presentations/<pid>")
def get_presentation(pid):
    try:
        return jsonify(_public(store.get(pid)))
    except (FileNotFoundError, ValueError):
        abort(404)


@app.post("/api/presentations/<pid>/retry")
def retry(pid):
    pipeline.enqueue(pid)
    return jsonify(_public(store.get(pid)))


@app.delete("/api/presentations/<pid>")
def delete_presentation(pid):
    if pipeline.current == pid:
        return jsonify(error="It's being generated right now. Delete it once it finishes."), 409
    try:
        store.delete(pid)
    except (FileNotFoundError, ValueError):
        abort(404)
    return "", 204


@app.post("/api/presentations/<pid>/stitch")
def stitch(pid):
    """Combine the rendered video and the audio into one file (on request only)."""
    try:
        meta = store.get(pid)
    except (FileNotFoundError, ValueError):
        abort(404)
    if not meta.get("has_silent_video"):
        return jsonify(error="Nothing to stitch yet."), 409
    with _stitch_lock:
        ok, msg = render.stitch(pid)
    if not ok:
        return jsonify(error=msg[-500:]), 500
    return jsonify(_public(store.get(pid)))


@app.get("/media/<pid>/<name>")
def media(pid, name):
    if name not in ("presentation.mp4", "video.mp4", "audio.wav") and not name.startswith("recording."):
        abort(404)
    try:
        title = store.read_meta(pid).get("title") or pid
    except (FileNotFoundError, ValueError):
        abort(404)
    if request.args.get("download"):
        base = re.sub(r"[^\w\- ]+", "", title).strip() or pid
        suffix = {"video.mp4": " (video only).mp4", "presentation.mp4": ".mp4",
                  "audio.wav": " (audio).wav"}.get(name, Path(name).suffix)
        return send_from_directory(store.pdir(pid), name, as_attachment=True,
                                   download_name=base + suffix)
    return send_from_directory(store.pdir(pid), name, conditional=True)


if __name__ == "__main__":
    # Start the worker once (avoid the reloader's double-spawn).
    if not app.debug or os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        pipeline.start_worker()
    # HOST=0.0.0.0 in Docker; locally the server is only reachable from this machine.
    app.run(host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", 5050)),
            debug=False, threaded=True)
