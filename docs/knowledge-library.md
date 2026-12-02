# The knowledge library

`knowledge_library/` is the app's long-term memory: reusable Manim techniques that the
director copies into scenes. It's tracked in git, shared by every presentation, and changed
by the librarian agent after each run, so **review its diffs like any other code**.

```
knowledge_library/
  STYLE.md          house style (hand-written)
  INDEX.md          generated catalogue, one line per item: never edit by hand
  items/<id>/
    meta.json       description + bookkeeping
    snippet.py      the reusable functions + class Example
    sample_transcript.json   optional fake word timings for Example
  _quarantine/      items rejected by verification (git-ignored)
  reviews/          reports from `tools.library review`
```

## An item

### `meta.json`

```json
{
  "id": "bar-chart-grow",
  "title": "Growing bar chart",
  "category": "chart",
  "tags": ["bar", "chart", "compare", "numbers"],
  "summary": "Bars grow up from a baseline…",
  "when_to_use": "The speaker compares a handful (2-7) of quantities they actually state…",
  "functions": ["bar_chart", "grow_bars", "show_chart_frame", "reveal_bar"],
  "status": "seed",
  "supersedes": [],
  "source": "seed",
  "created_at": "2026-11-18T00:00:00+00:00",
  "use_count": 3,
  "last_used_at": "2026-11-30T20:44:48+00:00",
  "changelog": ["2026-11-30 (from 20261130-124312-24c5): bar_chart() gained value_texts…"]
}
```

| Field | Notes |
|---|---|
| `id` | kebab-case, **must equal the folder name** |
| `category` | one of `text transition chart diagram emphasis layout math camera sync data other` (`knowledge.CATEGORIES`) |
| `summary` / `when_to_use` | What the director reads in `INDEX.md` when choosing. They're effectively prompts, so make them specific. |
| `functions` | Every name must exist as a top-level `def` or `class` in `snippet.py` |
| `status` | `seed` (hand-made), `learned` (added by the librarian), `deprecated` (hidden from `INDEX.md`) |
| `source` | `seed`, or the presentation id that taught it |
| `use_count`, `last_used_at` | Updated automatically from `plan.json` → `knowledge_used` |
| `changelog` | Optional. The librarian appends a line when it edits an item. |

Required keys (checked by `knowledge.validate`): `id title category tags summary
when_to_use functions status`.

### `snippet.py`

```python
from sleepy.runtime import *


def keyword_pop(scene, text: str, at: float, color=ACCENT) -> VGroup:
    """Docstring: what it looks like, every argument, and how its timing works."""
    ...


class Example(SyncedScene):          # required, renders standalone in a few seconds
    def construct(self):
        keyword_pop(self, "Ship it", self.t("ship"))
        self.finish()
```

Conventions for helper functions:

- Take `scene` as the first argument when the function plays animations itself; return
  `VGroup`s when it only builds mobjects.
- Take times (`at`, `until`) as arguments, normally values from `scene.t(...)`, rather than
  calling `t()` internally.
- Use the style constants, never literal colours.
- When generalizing, **add optional parameters with defaults**. Don't change existing
  signatures, because scenes copied earlier versions and future scenes rely on the current
  documented behaviour.

If `Example` uses `self.t(...)`, add `sample_transcript.json`:

```json
{"duration": 5.0, "words": [{"w": "ship", "start": 1.2, "end": 1.5}], "segments": []}
```

`python -m sleepy.render item <id>` renders `Example` against it.

## How the library grows

1. The director uses existing items where they fit. When nothing fits, it writes a new
   helper at the top of `scene.py` and lists it in `plan.json` → `new_techniques`.
2. After a successful render, the librarian reads the scene and plan and decides for each
   new technique:
   - **already covered** → nothing, or an improvement to the existing item
   - **a variant** → generalize the existing item with a new optional parameter
   - **truly new and reusable** → a new item (at most 3 per run)
   - **specific to this talk** → skip it
3. The pipeline verifies every added or edited item by rendering it, and quarantines or
   reverts failures (details in [pipeline.md](pipeline.md#4-learn-the-librarian-agent)).
4. `INDEX.md` is regenerated, sorted by category and then by `use_count`.

## Maintenance tooling (`tools/library.py`)

```bash
python -m tools.library stats       # counts by category and status, most and never used, top tags
python -m tools.library validate    # schema + function names + Python syntax for every item
python -m tools.library test [ids]  # render every Example (run this after upgrading manim)
python -m tools.library dupes       # likely near-duplicates (--min 0.45 by default)
python -m tools.library index       # rebuild INDEX.md
python -m tools.library review      # needs Claude: writes a merge/generalize/gaps report to reviews/
```

`dupes` compares items two ways and combines the scores (60% text, 40% code):
- **text**: word overlap of title, summary, when_to_use and tags
- **code**: which Manim constructors (`Rectangle(`, `GrowFromEdge(`, …) the snippet uses,
  outside `Example`

Constructs that every snippet uses (`Text`, `VGroup`) are down-weighted. A high score is a
hint to read both items, not proof they're duplicates.

## Doing library work by hand

**Add an item:** create `items/<id>/` with `meta.json` and `snippet.py`, following the
formats above (`"status": "seed"`, `"source": "seed"`, `"use_count": 0`). Then:

```bash
python -m tools.library validate && python -m sleepy.render item <id> && python -m tools.library index
```

**Merge two items:** move the functions into one item, keeping every public function name
working (a thin wrapper is fine). Set the other item's `status` to `deprecated`, list it in
the survivor's `supersedes`, and rebuild the index. Deprecated items stay on disk and in
old scenes, but the director no longer sees them.

**Review a librarian change:** `git diff knowledge_library/`. Check that function
signatures stayed backward-compatible and that `when_to_use` still says when to pick this
item over its neighbours.

**Recover a quarantined item:** fix it in `_quarantine/<id>/`, move it back to `items/`,
then validate and render it.
