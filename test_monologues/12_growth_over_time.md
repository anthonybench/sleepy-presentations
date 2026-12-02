# Growth Over Time

**Targets:** line-graph-draw (never used yet), number-counter · **Length:** ~25s
A time series with every value stated, one per year, so the line should draw as each year is said. Two things to watch:
- **Honest scale:** 40 → 2,000 is a 50x range. The early points will hug the bottom; that's correct. Labels should show the real values, and no values that weren't said should appear.
- **Number matching:** Whisper may write years and amounts as digits ("2021", "2,000") or words ("twenty twenty one"). If beats fire early, check `transcript.txt` against the `self.t(...)` phrases in `scene.py`.

Read only the part between the lines.

---

We launched in twenty twenty one with forty customers.

A year later, a hundred and fifty.

In twenty twenty three, six hundred.

And this year, we passed two thousand.

That's fifty times bigger in four years.

---
