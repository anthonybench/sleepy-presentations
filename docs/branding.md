# Branding

The app's name, logo, fonts and colours (in the web UI **and** in rendered videos) come from
a **brand**. With no brand set, you get the default SleepyPresentations look. To dress the
app up for another organization, give it its own brand folder and select it with one setting.

```
brands/
  default/brand.json     the SleepyPresentations brand: the default, and the base for all others
  _example/              a complete custom brand to copy (light theme, logo, Google fonts)
  <customer>/            your other brands (git-ignored, see below)
    brand.json
    logo.svg  logo-small.svg  favicon.png  fonts/…
```

## Selecting a brand

In `.env` (or the environment):

```bash
SLEEPY_BRAND=acme                  # a folder under brands/
SLEEPY_BRAND=/srv/brands/acme      # or any path (absolute, or relative to the repo)
```

Unset, or `default`, uses `brands/default/`. Restart the server after changing it
(`./refresh.sh`). A broken brand stops the server at startup with a list of what's wrong,
so a misconfigured brand never reaches users half-applied.

Only `brands/default/` and `brands/_example/` are tracked in git. Other brand folders are
ignored, so one customer's logo and name never ship in the code given to another. Keep each
customer's brand with that customer's deployment, or in a separate private repo, and point
`SLEEPY_BRAND` at it.

## `brand.json`

A custom brand only needs `name`. Everything else falls back to the default brand, following
these rules:

| Field | Falls back to the default? | Notes |
|---|---|---|
| `name` | **no** (required) | Tab title, accessible label, and the wordmark if `wordmark` is unset |
| `wordmark` | **no** | List of parts, joined with **no space**: `["Sleepy", "Presentations"]`. Defaults to `[name]`. |
| `wordmark_italic_first` | **no** | Sets the first part in italic (the default brand's "*Sleepy*Presentations") |
| `logo` | **no** | File in the brand folder (SVG or PNG). Shown above the wordmark on the home page and beside it on presentation pages. |
| `logo_small` | **no** | Compact version (e.g. just the icon) for the small header on presentation pages. Defaults to `logo`. |
| `show_name` | **no** | `false` hides the wordmark when the logo already contains the name. Ignored if there's no logo. |
| `favicon` | **no** | File in the brand folder. Defaults to the logo. |
| `footer` | **no** | Muted logo + text strip on rendered videos, see below. No footer if unset. |
| `scheme` | yes | `dark` or `light`: tells the browser how to draw scrollbars and form controls |
| `colors` | yes, per key | UI colours, see below |
| `fonts` | yes, per role | `display` and `body`, see below |
| `video` | yes, per key | Colours and font of rendered videos, see below |

Identity fields deliberately don't fall back, so a customer brand can never show your name
or logo by accident.

### `colors` (web UI)

| Key | Used for |
|---|---|
| `bg` | page background |
| `panel` | the sidebar |
| `fg` | text |
| `muted` | secondary text, dates, quiet buttons |
| `accent` | focus and highlights, the in-progress state, the wordmark shimmer |
| `accent2` | second shimmer colour, metronome downbeat |
| `success` | "done" status dots |
| `danger` | record button, errors, delete |

Every other colour in `static/app.css` (borders, hover and selected backgrounds, dimmed
dots) is **derived** from these with CSS `color-mix()`, so a light brand works without
listing 20 colours. To fine-tune one, add it under `colors` using the variable's name
without the `--`, e.g. `"border": "#cccccc"`. The derived names are listed at the top of
`static/app.css`.

Values can be any CSS colour (`#hex`, `rgb(…)`, `color-mix(…)`).

### `fonts` (web UI)

```json
"fonts": {
  "display": {"family": "Fraunces", "fallback": "Georgia, serif", "weight": 300,
              "google": "Fraunces:ital,opsz,wght@0,9..144,300;1,9..144,300"},
  "body":    {"family": "Inter", "fallback": "system-ui, sans-serif",
              "google": "Inter:wght@400;500"}
}
```

- `display` is used for the wordmark and presentation titles; `body` for everything else.
- A role is replaced **as a whole**. If you set `body`, the default's Google spec isn't mixed in.
- `google`: the `family=` part of a Google Fonts CSS2 URL. Get it from fonts.google.com →
  "Get embed code". Spaces are fine.
- Self-hosted fonts instead (licensed brand fonts, or no requests to Google):
  ```json
  "body": {"family": "Acme Sans", "files": [
    {"src": "fonts/AcmeSans-Regular.woff2", "weight": 400},
    {"src": "fonts/AcmeSans-Medium.woff2",  "weight": 500},
    {"src": "fonts/AcmeSans-Italic.woff2",  "weight": 400, "style": "italic"}
  ]}
  ```
  The files go in the brand folder and are served from `/brand/…`.
- `weight` (display only): the weight used for the wordmark and titles.

### `video` (rendered videos)

```json
"video": {
  "bg": "#0e0f13", "fg": "#e8e6e3", "muted": "#8a8f98",
  "accent": "#7aa2f7", "accent2": "#bb9af7", "accent3": "#9ece6a", "warn": "#e0af68",
  "palette": ["#7aa2f7", "#bb9af7", "#9ece6a", "#e0af68", "#f7768e", "#2ac3de"],
  "font": "Inter"
}
```

These become the constants scenes use (`BG`, `FG`, `MUTED`, `ACCENT`, `ACCENT_2`,
`ACCENT_3`, `WARN`, `PALETTE`, `FONT` in `sleepy/runtime.py`). Their meaning is defined in
`knowledge_library/STYLE.md`.

- Colours must be hex (`#rrggbb`), because Manim needs them.
- `font` is a font family name. Manim draws text with the system's fonts (through Pango),
  so the font must either be **installed on the machine that renders**, or be shipped
  with the brand in `font_files` (paths in the brand folder, `.otf`/`.ttf`):
  ```json
  "font": "Cabinet Grotesk",
  "font_files": ["fonts/CabinetGrotesk-Regular.otf", "fonts/CabinetGrotesk-Medium.otf"]
  ```
  Those files are registered for each render process only (`manimpango.register_font`);
  nothing is installed system-wide. Web fonts in `fonts` aren't used for video. If the
  font isn't found, Pango silently uses a default font. `SLEEPY_FONT` overrides the family
  if set.
- The video theme is usually the brand's UI colours, but it doesn't have to be. A light
  UI with dark videos is fine.

### `footer` (rendered videos)

A quiet, slide-deck-style footer on every rendered video: a logo at the bottom left, and
optional text on each side.

```json
"footer": {
  "logo": "logo-dark.svg",
  "left": "",
  "right": "{title}  ·  {date}",
  "color": "muted",
  "opacity": 0.75
}
```

| Key | Notes |
|---|---|
| `logo` | File in the brand folder, PNG or SVG (SVG needs `rsvg-convert`: `brew install librsvg`). Drawn at about 3.4% of the frame height. |
| `left` / `right` | Text. `{title}` (the presentation's title) and `{date}` (when it was recorded, e.g. "Nov 30, 2026") are filled in. Leading/trailing separators are trimmed if a field is empty. |
| `color` | A video colour name (`muted`, `fg`, `accent`…) or hex. Default `muted`. |
| `opacity` | 0–1 for the whole strip, logo included. Default 0.7. |
| `font_file` | Optional font file in the brand folder. Defaults to the first `video.font_files`, then the system font matching `video.font`. |

How it works (`sleepy/footer.py`): the footer is drawn into a transparent PNG and overlaid
onto Manim's output with ffmpeg when `video.mp4` is made, so it isn't part of the scene and
no scene code can clear it (scenes fade out "everything on screen" all the time). It sits in
the bottom strip that `STYLE.md` reserves (`y < -3.4`). The director's preview frames get
the same footer, so it sees the final composition. With a footer, `video.mp4` is
re-encoded (H.264, CRF 18); without one, Manim's video is copied as-is.

## What a brand changes, and what it doesn't

- **New** renders use the brand's video theme and footer. Videos already rendered keep the look they
  were made with. To restyle one, run `python -m sleepy.render final <id>` with the brand
  set. It re-renders `video.mp4` from the existing scene, with no AI involved. (Retry in the
  UI would also work, but it re-runs the learning stage too.)
- Generated scenes and library snippets refer to the constants, not colour values, so the
  same library works under every brand. That holds only if snippets avoid literal colours,
  including Manim's own `WHITE` or `BLACK`. STYLE.md tells the agents this; check for it
  when reviewing library changes.
- The brand is server-wide: one running server shows one brand. Serving several
  organizations from one server would need per-request brand selection, which isn't built.

## Checking a brand

```bash
SLEEPY_BRAND=acme python -c "from sleepy import brand; print(brand.load()['name'])"   # validates
SLEEPY_BRAND=acme python -m tools.library test   # every library item renders in the brand's video theme
SLEEPY_BRAND=acme python app.py                  # look at it
```

`python -m sleepy.render item <id>` with the brand set renders one item, so you can look at
the light/dark contrast. Output is in `.cache/item_renders/<id>/`.

## How it works (code)

- `sleepy/brand.py`: `load()` reads the default brand, merges the selected brand over it,
  and validates the result; the result is cached for the life of the process.
  `web_context()` turns it into template values: name, wordmark, logo/favicon URLs, the
  Google Fonts URL, and a CSS block of `@font-face` rules plus `:root` variables.
  `video_theme()` returns the `video` section.
- `templates/index.html` puts the name in `<title>` and the wordmark, links the fonts, and
  inlines the CSS block **after** `app.css`, so brand values override the derived defaults.
- `app.py` validates the brand at startup and serves the brand folder at `/brand/<file>`
  (except `brand.json`).
- `sleepy/runtime.py` sets its style constants from `video_theme()` at import. Renders run
  in subprocesses that inherit the environment (and read `.env`), so they use the same brand
  as the server.
