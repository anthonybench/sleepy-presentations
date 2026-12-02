from sleepy.runtime import *


def bar_chart(labels: list[str], values: list[float], height: float = 4.0, width: float = 8.0,
              unit: str = "", colors=None, value_texts: list[str] | None = None,
              cat_scale: float = 0.38) -> VGroup:
    """Build a minimal bar chart. Returns VGroup(baseline, bars, value_labels, cat_labels).
    Bars are built at full height (scale fixed up front); animate with grow_bars() (all at
    once) or show_chart_frame() + reveal_bar() (one bar per spoken number).
      value_texts: optional display string per bar; heights still come from `values`. Use for
                   mixed units so the chart stays honest, e.g. values=[240, 120, 5] (minutes)
                   with value_texts=["4 hrs", "2 hrs", "5 min"].
      cat_scale:   text scale of the category labels (raise to ~0.48 for 2-3 short labels)."""
    colors = colors or PALETTE
    n, vmax = len(values), max(values) or 1
    slot = width / n
    base = Line(LEFT * width / 2, RIGHT * width / 2, color=MUTED, stroke_width=2).shift(DOWN * height / 2)
    bars, vals, cats = VGroup(), VGroup(), VGroup()
    for i, (lab, v) in enumerate(zip(labels, values)):
        h = max(0.02, height * v / vmax)
        b = Rectangle(width=slot * 0.55, height=h, fill_color=colors[i % len(colors)], fill_opacity=0.9,
                      stroke_width=0)
        b.move_to(base.get_left() + RIGHT * slot * (i + 0.5), aligned_edge=DOWN)
        bars.add(b)
        txt = value_texts[i] if value_texts else f"{v:g}{unit}"
        vals.add(Text(txt, font=FONT, color=FG).scale(0.4).next_to(b, UP, buff=0.12))
        cats.add(Text(lab, font=FONT, color=MUTED).scale(cat_scale).next_to(b, DOWN, buff=0.2)
                 .set_y(base.get_y() - 0.3))
    return VGroup(base, bars, vals, cats).move_to(ORIGIN)


def grow_bars(scene, chart: VGroup, at: float, stagger: float = 0.15, run_time: float = 1.2):
    base, bars, vals, cats = chart
    scene.play_at(at, Create(base), FadeIn(cats), run_time=0.5)
    scene.play(LaggedStart(*[GrowFromEdge(b, DOWN) for b in bars], lag_ratio=stagger), run_time=run_time)
    scene.play(LaggedStart(*[FadeIn(v, shift=UP * 0.1) for v in vals], lag_ratio=stagger), run_time=0.5)


def show_chart_frame(scene, chart: VGroup, at: float | None = None, run_time: float = 0.6):
    """Show only the baseline + category labels (bars stay hidden): the empty stage for
    reveal_bar(). Starts at `at` if given, else immediately."""
    base, bars, vals, cats = chart
    anims = [Create(base), FadeIn(cats)]
    if at is not None:
        scene.play_at(at, *anims, run_time=run_time)
    else:
        scene.play(*anims, run_time=run_time)


def reveal_bar(scene, chart: VGroup, i: int, at: float, run_time: float = 0.8,
               dim_previous: bool = True, emphasize: bool = False, color=None):
    """Grow bar i (and fade in its value label) at time `at`. Call once per number as it is spoken.

    Use when the speaker states a series of values one by one: build the whole chart up
    front so the scale never changes, call show_chart_frame(), then reveal_bar() per value
    timed to the number word (e.g. self.t("twelve")).
      dim_previous: earlier bars drop to low opacity and their labels go MUTED, so the newest
                    value is the single focal point.
      emphasize:    the value label pops in at 1.4x; use for the punchline number.
      color:        optional color for this value + category label (e.g. ACCENT_3 for growth).
    Typical run_time 0.6-1.0 s.
    """
    base, bars, vals, cats = chart
    if emphasize:
        vals[i].scale(1.4).next_to(bars[i], UP, buff=0.12)
    if color is not None:
        vals[i].set_color(color)
    anims = [GrowFromEdge(bars[i], DOWN),
             FadeIn(vals[i], shift=UP * 0.15, scale=0.6 if emphasize else 1.0),
             cats[i].animate.set_color(color or FG)]
    if dim_previous:
        for j in range(i):
            anims += [bars[j].animate.set_fill(opacity=0.35), vals[j].animate.set_color(MUTED),
                      cats[j].animate.set_color(MUTED)]
    scene.play_at(at, *anims, run_time=run_time, rate_func=smooth)


class Example(SyncedScene):
    def construct(self):
        # Sequential reveal: one bar per spoken beat; the last is the emphasized punchline.
        # (For all-at-once, use grow_bars(self, c, self.t("users")) instead.)
        c = bar_chart(["2023", "2024", "2025"], [12, 30, 74], unit="k", colors=[ACCENT, ACCENT, ACCENT_3])
        show_chart_frame(self, c, self.t("look"))
        reveal_bar(self, c, 0, self.t("how"), run_time=0.6)
        reveal_bar(self, c, 1, self.t("users"), run_time=0.6)
        reveal_bar(self, c, 2, self.t("three"), run_time=0.8, emphasize=True, color=ACCENT_3)
        self.finish()
