"""Brands: the name, logo, fonts and colours the app (and its videos) wear.

    brands/default/brand.json      the SleepyPresentations look: used when no brand is set
    brands/<name>/brand.json       another brand, selected with SLEEPY_BRAND=<name> (or a path)
    brands/<name>/<files>          its logo, favicon, font files

A brand only lists what differs from the default. How a custom brand combines with it:

    identity  name, wordmark(+_italic_first), logo, favicon, show_name  NOT inherited: a customer brand
              never shows the default brand's name or logo by accident
    colors    per key        (override only the colours you need)
    fonts     per role       (a role, "display" or "body", is replaced as a whole)
    video     per key        (palette is replaced as a whole)

See docs/branding.md.
"""
from __future__ import annotations

import json
import os
import re
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote

from .config import ROOT

BRANDS_DIR = ROOT / "brands"
DEFAULT_DIR = BRANDS_DIR / "default"

IDENTITY = ("name", "wordmark", "wordmark_italic_first", "logo", "logo_small", "favicon", "show_name",
            "footer")
UI_COLOR_KEYS = ("bg", "panel", "fg", "muted", "accent", "accent2", "success", "danger")
VIDEO_COLOR_KEYS = ("bg", "fg", "muted", "accent", "accent2", "accent3", "warn")
SCHEMES = ("dark", "light")

_HEX = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
_CSS_VALUE = re.compile(r"^[#\w(),.%\s-]+$")      # colours, color-mix(...), var(...)
_CSS_KEY = re.compile(r"^[a-z][a-z0-9-]*$")
_FONT_FAMILY = re.compile(r"^[\w .'\"-]+$")
_FONT_FALLBACK = re.compile(r"^[\w ,.'\"-]+$")


class BrandError(ValueError):
    pass


def _read(d: Path) -> dict:
    p = d / "brand.json"
    if not p.exists():
        raise BrandError(f"No brand.json in {d}")
    try:
        b = json.loads(p.read_text())
    except json.JSONDecodeError as e:
        raise BrandError(f"{p} is not valid JSON: {e}") from e
    # Video font files are resolved against the folder of the brand that lists them.
    v = b.get("video", {})
    if "font_files" in v:
        v["font_files"] = [str((d / f).resolve()) for f in v["font_files"]]
    return b


def _resolve_dir(sel: str) -> Path:
    """SLEEPY_BRAND is a folder name under brands/, or a path (absolute or relative to the repo)."""
    if "/" in sel or sel.startswith("."):
        d = Path(sel).expanduser()
        return d if d.is_absolute() else (ROOT / d)
    return BRANDS_DIR / sel


def _merge(base: dict, over: dict) -> dict:
    out = {k: v for k, v in base.items() if k not in IDENTITY}
    for k in IDENTITY:
        if k in over:
            out[k] = over[k]
    out["show_name"] = over.get("show_name", True)
    out["scheme"] = over.get("scheme", base.get("scheme", "dark"))
    out["colors"] = {**base.get("colors", {}), **over.get("colors", {})}
    out["fonts"] = {**base.get("fonts", {}), **over.get("fonts", {})}
    out["video"] = {**base.get("video", {}), **over.get("video", {})}
    return out


def _validate(b: dict, d: Path) -> None:
    errs = []
    if not isinstance(b.get("name"), str) or not b["name"].strip():
        errs.append("'name' is required")
    wm = b.get("wordmark")
    if wm is not None and not (isinstance(wm, list) and all(isinstance(x, str) for x in wm)):
        errs.append("'wordmark' must be a list of strings, e.g. [\"Acme\", \"Studio\"]")
    for k in ("logo", "logo_small", "favicon"):
        if b.get(k) and not (d / b[k]).is_file():
            errs.append(f"'{k}' file not found: {d / b[k]}")
    if b.get("scheme") not in SCHEMES:
        errs.append(f"'scheme' must be one of {SCHEMES}")
    for k, v in b.get("colors", {}).items():
        if not _CSS_KEY.match(k) or not isinstance(v, str) or not _CSS_VALUE.match(v):
            errs.append(f"colors.{k}: bad key or value {v!r}")
    missing = [k for k in UI_COLOR_KEYS if k not in b.get("colors", {})]
    if missing:
        errs.append(f"colors missing: {missing}")
    for role in ("display", "body"):
        f = b.get("fonts", {}).get(role)
        if not isinstance(f, dict) or not _FONT_FAMILY.match(f.get("family", "")):
            errs.append(f"fonts.{role}.family is required")
            continue
        if f.get("fallback") and not _FONT_FALLBACK.match(f["fallback"]):
            errs.append(f"fonts.{role}.fallback: bad value")
        for spec in f.get("files", []):
            if not (d / spec.get("src", "")).is_file():
                errs.append(f"fonts.{role}.files: not found: {d / spec.get('src', '')}")
    v = b.get("video", {})
    for k in VIDEO_COLOR_KEYS:
        if not _HEX.match(str(v.get(k, ""))):
            errs.append(f"video.{k} must be a hex colour like #7aa2f7")
    pal = v.get("palette")
    if not (isinstance(pal, list) and pal and all(_HEX.match(str(c)) for c in pal)):
        errs.append("video.palette must be a non-empty list of hex colours")
    if not v.get("font"):
        errs.append("video.font is required")
    for f in v.get("font_files", []):
        if not Path(f).is_file():
            errs.append(f"video.font_files: not found: {f}")
    ft = b.get("footer")
    if ft is not None:
        if not isinstance(ft, dict):
            errs.append("'footer' must be an object")
        else:
            for k in ("logo", "font_file"):
                if ft.get(k) and not (d / ft[k]).is_file():
                    errs.append(f"footer.{k}: not found: {d / ft[k]}")
            if not (ft.get("logo") or ft.get("left") or ft.get("right")):
                errs.append("footer needs at least one of logo, left, right")
            op = ft.get("opacity", 0.7)
            if not isinstance(op, (int, float)) or not 0 < op <= 1:
                errs.append("footer.opacity must be between 0 and 1")
            col = ft.get("color", "muted")
            if col not in VIDEO_COLOR_KEYS and not _HEX.match(str(col)):
                errs.append(f"footer.color must be a video colour name {VIDEO_COLOR_KEYS} or hex")
    if errs:
        raise BrandError(f"Brand at {d} is invalid:\n  - " + "\n  - ".join(errs))


@lru_cache(maxsize=1)
def load() -> dict:
    """The active brand, merged over the default and validated. Raises BrandError."""
    base = _read(DEFAULT_DIR)
    sel = os.environ.get("SLEEPY_BRAND", "").strip()
    d = _resolve_dir(sel) if sel and sel != "default" else DEFAULT_DIR
    if d.resolve() == DEFAULT_DIR.resolve():
        b = _merge(base, base)
    else:
        if not d.is_dir():
            raise BrandError(f"SLEEPY_BRAND={sel!r}: no folder at {d}")
        b = _merge(base, _read(d))
    b["id"] = d.name
    b["dir"] = d
    _validate(b, d)
    return b


# ------------------------------------------------------------- web UI ---
def _font_css(role: str, f: dict) -> str:
    out = []
    for spec in f.get("files", []):
        url = "/brand/" + quote(spec["src"])
        fmt = {"woff2": "woff2", "woff": "woff", "ttf": "truetype", "otf": "opentype"}.get(
            spec["src"].rsplit(".", 1)[-1].lower(), "woff2")
        out.append(f"@font-face {{ font-family: '{f['family']}'; src: url('{url}') format('{fmt}'); "
                   f"font-weight: {int(spec.get('weight', 400))}; "
                   f"font-style: {'italic' if spec.get('style') == 'italic' else 'normal'}; "
                   f"font-display: swap; }}")
    return "\n".join(out)


def web_context() -> dict:
    """Everything templates/index.html needs to wear the brand."""
    b = load()
    fonts = b["fonts"]
    google = [f["google"] for f in fonts.values() if f.get("google")]
    google_url = ("https://fonts.googleapis.com/css2?" + "&".join(
        "family=" + quote(g, safe=":;@,.") for g in google) + "&display=swap") if google else None
    lines = [f"--{k}: {v};" for k, v in b["colors"].items()]
    for role in ("display", "body"):
        f = fonts[role]
        default_fb = "Georgia, serif" if role == "display" else "system-ui, sans-serif"
        lines.append(f"--font-{role}: '{f['family']}', {f.get('fallback') or default_fb};")
    lines.append(f"--display-weight: {int(fonts['display'].get('weight', 400))};")
    css = "\n".join(_font_css(r, f) for r, f in fonts.items() if f.get("files"))
    css += "\n:root {\n  color-scheme: " + b["scheme"] + ";\n  " + "\n  ".join(lines) + "\n}\n"
    wordmark = b.get("wordmark") or [b["name"]]
    return {
        "name": b["name"],
        "wordmark": wordmark,
        "italic_first": bool(b.get("wordmark_italic_first")) and len(wordmark) > 1,
        "show_name": b.get("show_name", True) or not b.get("logo"),
        "logo_url": "/brand/" + quote(b["logo"]) if b.get("logo") else None,
        "logo_small_url": "/brand/" + quote(b.get("logo_small") or b["logo"]) if b.get("logo") else None,
        "favicon_url": "/brand/" + quote(b["favicon"]) if b.get("favicon") else
                       ("/brand/" + quote(b["logo"]) if b.get("logo") else None),
        "google_fonts_url": google_url,
        "css": css,
    }


# -------------------------------------------------------------- video ---
def video_theme() -> dict:
    """Colours and font for rendered scenes (sleepy/runtime.py)."""
    return dict(load()["video"])


def register_video_fonts() -> None:
    """Make the brand's video font files usable by Manim without installing them system-wide."""
    files = load()["video"].get("font_files", [])
    if not files:
        return
    import manimpango
    for f in files:
        manimpango.register_font(f)
