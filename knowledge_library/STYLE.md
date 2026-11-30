# House Style

Every SleepyPresentations video follows this. Constants live in `sleepy/runtime.py`.

**Mood:** calm, dark, precise. Think late-night whiteboard, not corporate deck.

| Token | Value | Use |
|---|---|---|
| `BG` | `#0e0f13` | background (set automatically) |
| `FG` | `#e8e6e3` | primary text |
| `MUTED` | `#8a8f98` | secondary text, axes, inactive states |
| `ACCENT` | `#7aa2f7` | the one thing to look at |
| `ACCENT_2` | `#bb9af7` | secondary highlight |
| `ACCENT_3` | `#9ece6a` | positive / growth |
| `WARN` | `#e0af68` | caution / contrast |
| `PALETTE` | list | categorical series, in order |
| `FONT` | `Inter` | all `Text(...)` — always pass `font=FONT` |

## Rules
- One focal point at a time. Use `ACCENT` for it; everything else `FG`/`MUTED`.
- Text: ≤ 7 words per line, ≤ 3 lines on screen. Prefer `weight=LIGHT` for big type.
- Keep content inside the safe frame: `|x| ≤ 6.4`, `|y| ≤ 3.4`.
- Motion is purposeful and short: 0.3–1.2 s for most transitions, `smooth` rate func.
- Clear the stage at section boundaries (see `section-wipe`).
- Data: only numbers the speaker actually says. Label units.
- Avoid MathTex unless the content is mathematical (it needs a LaTeX install).
