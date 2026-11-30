from sleepy.runtime import *


def hockey_stick(width: float = 9.0, height: float = 4.2, knee: float = 0.55,
                 flat_color=MUTED, rise_color=ACCENT_3) -> VGroup:
    """Schematic 'flat, then took off' growth sketch (no numbers, no ticks).

    Returns VGroup(axes, flat, marker, rise):
      axes   - VGroup(x_line, y_line), MUTED
      flat   - nearly horizontal segment from the origin to the knee
      marker - dashed vertical line at the knee (the inflection moment)
      rise   - steep CubicBezier from the knee to the top-right corner
    `knee` is the fraction of the width where growth turns. Centered on ORIGIN.
    Animate by hand (Create each part on its phrase) or with draw_hockey_stick().
    """
    o = np.array([-width / 2, -height / 2, 0.0])
    x_line = Line(o, o + RIGHT * width, color=MUTED, stroke_width=2)
    y_line = Line(o, o + UP * height, color=MUTED, stroke_width=2)
    kx = o[0] + width * knee
    p0 = o + np.array([0.2, 0.45, 0.0])
    p1 = np.array([kx, o[1] + 0.6, 0.0])
    flat = Line(p0, p1, color=flat_color, stroke_width=5)
    end = np.array([o[0] + width - 0.2, o[1] + height - 0.1, 0.0])
    rise = CubicBezier(p1, p1 + RIGHT * width * 0.25, end + DOWN * height * 0.45, end,
                       color=rise_color, stroke_width=5)
    marker = DashedLine([kx, o[1], 0], [kx, o[1] + height, 0], color=MUTED,
                        stroke_width=2, dash_length=0.12)
    return VGroup(VGroup(x_line, y_line), flat, marker, rise)


def draw_hockey_stick(scene, hs: VGroup, flat_at: float, rise_at: float,
                      flat_until: float | None = None, knee_at: float | None = None,
                      rise_until: float | None = None, axes_at: float | None = None,
                      flat_label: str | None = "flat", knee_label: str | None = None,
                      rise_label: str | None = "took off") -> VGroup:
    """Animate a hockey_stick() in speech order and return everything shown.

    axes_at   - when the axes draw (default: just before flat_at, 0.6 s)
    flat_at / flat_until - the flat segment draws linearly over this span
                (default min 0.8 s) — time it to "growth was flat".
    knee_at   - dashed marker + optional knee_label (e.g. "mid last year") drop in;
                skipped if None.
    rise_at / rise_until - the steep curve draws with rush_into (accelerating) —
                time it to "suddenly ... took off" (default 1.0 s).
    Labels are short words; pass None to omit any. Ends with a Flash at the tip.
    Returns VGroup(hs, labels) so the caller can FadeOut / section_wipe it."""
    axes, flat, marker, rise = hs
    labels = VGroup()
    if axes_at is None:
        axes_at = max(scene.now, flat_at - 0.6)
    scene.play_at(axes_at, Create(axes), run_time=0.6)

    anims = [Create(flat)]
    if flat_label:
        fl = Text(flat_label, font=FONT, color=MUTED).scale(0.5).next_to(flat, UP, buff=0.25)
        labels.add(fl)
        anims.append(FadeIn(fl))
    scene.wait_until(flat_at)
    scene.play_until(max(flat_until or 0, scene.now + 0.8), *anims, rate_func=linear)

    if knee_at is not None:
        anims = [Create(marker)]
        if knee_label:
            kl = Text(knee_label, font=FONT, color=MUTED).scale(0.38).next_to(marker, DOWN, buff=0.15)
            labels.add(kl)
            anims.append(FadeIn(kl, shift=UP * 0.1))
        scene.play_at(knee_at, *anims, run_time=0.6)

    scene.wait_until(rise_at)
    scene.play_until(max(rise_until or 0, scene.now + 1.0), Create(rise), rate_func=rush_into)
    color = rise.get_color()
    flash = [Flash(rise.get_end(), color=color)]
    if rise_label:
        rl = Text(rise_label, font=FONT, color=color).scale(0.6)
        rl.next_to(rise.get_end(), LEFT, buff=0.4).shift(DOWN * 0.2)
        labels.add(rl)
        flash.append(FadeIn(rl, shift=UP * 0.15))
    scene.play(*flash, run_time=0.5)
    return VGroup(hs, labels)


class Example(SyncedScene):
    def construct(self):
        hs = hockey_stick(width=8.5, height=4.0, knee=0.55).shift(DOWN * 0.2)
        g = draw_hockey_stick(self, hs, flat_at=self.t("flat"), flat_until=self.t("while", end=True),
                              knee_at=self.t("then"), knee_label="mid last year",
                              rise_at=self.t("took"), rise_until=self.t("off", end=True) + 0.2)
        self.play(FadeOut(g), run_time=0.4)
        self.finish()
