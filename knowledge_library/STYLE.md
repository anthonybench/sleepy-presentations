# House Style

Every video follows this. The colour and font values come from the active brand
(`brands/<brand>/brand.json` → `video`) and are exposed as constants by `sleepy/runtime.py`.
**Always use the constants, never literal colours or font names**, so the same scene and the
same library items work under any brand, light or dark.

**Mood:** calm, precise, uncluttered. Think late-night whiteboard, not corporate deck.

| Token | Use | Default brand |
|---|---|---|
| `BG` | background (set automatically) | `#0e0f13` |
| `FG` | primary text | `#e8e6e3` |
| `MUTED` | secondary text, axes, inactive states | `#8a8f98` |
| `ACCENT` | the one thing to look at | `#7aa2f7` |
| `ACCENT_2` | secondary highlight | `#bb9af7` |
| `ACCENT_3` | positive / growth | `#9ece6a` |
| `WARN` | caution / contrast | `#e0af68` |
| `PALETTE` | categorical series, in order | 6 colours |
| `FONT` | all `Text(...)`: always pass `font=FONT` | `Inter` |

## Rules
- One focal point at a time. Use `ACCENT` for it; everything else `FG`/`MUTED`.
- Don't assume a dark background: things like `WHITE`, `BLACK` or `GREY` from manim break
  under a light brand. Use `FG`, `BG`, `MUTED`.
- Text: ≤ 7 words per line, ≤ 3 lines on screen. Prefer `weight=LIGHT` for big type.
- Keep content inside the safe frame: `|x| ≤ 6.4`, `|y| ≤ 3.4`. The strip below `y = -3.4` is
  reserved: a brand footer (logo, title) may be drawn there after rendering, and it shows in
  preview frames.
- Motion is purposeful and short: 0.3–1.2 s for most transitions, `smooth` rate func.
- Clear the stage at section boundaries (see `section-wipe`).
- Data: only numbers the speaker actually says. Label units.
- Avoid MathTex unless the content is mathematical (it needs a LaTeX install).
