"""Brand footer: a muted logo + text strip composited onto rendered videos.

Configured per brand (brand.json → "footer", see docs/branding.md). It's drawn after
Manim renders, as a transparent full-frame PNG overlaid with ffmpeg, rather than inside
the scene: scenes routinely clear the stage by fading out every mobject, which would take
a footer with them. It sits in the bottom strip that STYLE.md keeps free (y < -3.4).
"""
from __future__ import annotations

import json
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from . import brand

# Layout, as fractions of the frame (Manim's frame is 14.22 x 8 units)
_BASELINE_FROM_BOTTOM = 0.3 / 8      # centre line of the footer, 0.3 units above the bottom edge
_TEXT_HEIGHT = 0.023                 # cap-height-ish text size, relative to frame height
_LOGO_HEIGHT = 0.034
_SIDE_MARGIN = (14.222 / 2 - 6.4) / 14.222   # aligned with the safe frame edge |x| = 6.4
_GAP = 0.012                         # logo ↔ text gap, relative to frame width


class _SafeDict(dict):
    def __missing__(self, key):
        return "{" + key + "}"


def _fields(pdir: Path | None) -> dict:
    out = {"title": "", "date": ""}
    if not pdir:
        return out
    for name in ("plan.json", "meta.json"):
        p = pdir / name
        if p.exists() and not out["title"]:
            out["title"] = json.loads(p.read_text()).get("title") or ""
    mp = pdir / "meta.json"
    if mp.exists():
        created = json.loads(mp.read_text()).get("created_at")
        if created:
            d = datetime.fromisoformat(created).astimezone()
            out["date"] = f"{d:%b} {d.day}, {d.year}"
    return out


def _font(f: dict, theme: dict, px: int) -> ImageFont.ImageFont:
    path = (str(brand.load()["dir"] / f["font_file"]) if f.get("font_file")
            else next(iter(theme.get("font_files", [])), None))
    if not path and shutil.which("fc-match"):
        r = subprocess.run(["fc-match", "-f", "%{file}", theme["font"]], capture_output=True, text=True)
        path = r.stdout.strip() or None
    try:
        return ImageFont.truetype(path, px) if path else ImageFont.load_default(px)
    except OSError:
        return ImageFont.load_default(px)


def _logo(path: Path, height: int) -> Image.Image:
    if path.suffix.lower() == ".svg":
        exe = shutil.which("rsvg-convert")
        if not exe:
            raise RuntimeError("An SVG footer logo needs rsvg-convert (brew install librsvg), "
                               "or use a PNG logo.")
        png = subprocess.run([exe, "-h", str(height * 2), str(path)], capture_output=True,
                             check=True).stdout
        from io import BytesIO
        im = Image.open(BytesIO(png)).convert("RGBA")
    else:
        im = Image.open(path).convert("RGBA")
    w = max(1, round(im.width * height / im.height))
    return im.resize((w, height), Image.LANCZOS)


def _hex(c: str, theme: dict) -> tuple[int, int, int]:
    c = theme.get(c, c)  # a video token name ("muted", "fg") or a hex colour
    c = c.lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def image(width: int, height: int, pdir: Path | None = None) -> Image.Image | None:
    """The footer as a transparent width x height RGBA image, or None if the brand has none."""
    b = brand.load()
    f = b.get("footer")
    if not f:
        return None
    theme = b["video"]
    fields = _SafeDict(_fields(pdir))
    left = f.get("left", "").format_map(fields).strip(" ·|-")
    right = f.get("right", "").format_map(fields).strip(" ·|-")
    color = _hex(f.get("color", "muted"), theme)
    alpha = round(255 * float(f.get("opacity", 0.7)))

    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    font = _font(f, theme, max(8, round(height * _TEXT_HEIGHT * 1.35)))
    cy = height - round(height * _BASELINE_FROM_BOTTOM)
    x = round(width * _SIDE_MARGIN)

    if f.get("logo"):
        logo = _logo(b["dir"] / f["logo"], max(8, round(height * _LOGO_HEIGHT)))
        img.alpha_composite(logo, (x, cy - logo.height // 2))
        x += logo.width + round(width * _GAP)
    if left:
        draw.text((x, cy), left, font=font, fill=color + (255,), anchor="lm")
    if right:
        draw.text((width - round(width * _SIDE_MARGIN), cy), right, font=font,
                  fill=color + (255,), anchor="rm")

    # one opacity for the whole strip, logo included: present but quiet
    a = img.getchannel("A").point(lambda v: v * alpha // 255)
    img.putalpha(a)
    return img


def _size(video: Path) -> tuple[int, int]:
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height", "-of", "csv=p=0:s=x", str(video)],
                         capture_output=True, text=True, check=True).stdout.strip()
    w, h = out.split("x")
    return int(w), int(h)


def apply_to_video(src: Path, dst: Path, pdir: Path | None = None) -> tuple[bool, str]:
    """Write src + footer to dst (silent, faststart). Without a footer, a plain stream copy."""
    import tempfile
    w, h = _size(src)
    fimg = image(w, h, pdir)
    if fimg is None:
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-an", "-c:v", "copy",
               "-movflags", "+faststart", str(dst)]
        cp = subprocess.run(cmd, capture_output=True, text=True)
        return cp.returncode == 0, cp.stderr
    with tempfile.TemporaryDirectory(prefix="sleepy-footer-") as tmp:
        png = Path(tmp) / "footer.png"
        fimg.save(png)
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-i", str(png),
               "-filter_complex", "[0:v][1:v]overlay=0:0:format=auto", "-an",
               "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", str(dst)]
        cp = subprocess.run(cmd, capture_output=True, text=True)
    return cp.returncode == 0, cp.stderr


def apply_to_png(png: Path, pdir: Path | None = None) -> None:
    """Draw the footer onto a preview still, so the director sees the final frame."""
    im = Image.open(png).convert("RGBA")
    fimg = image(im.width, im.height, pdir)
    if fimg is not None:
        im.alpha_composite(fimg)
        im.convert("RGB").save(png)
