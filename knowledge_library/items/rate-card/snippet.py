from sleepy.runtime import *


def dot_grid(n: int, cols: int | None = None, radius: float = 0.07, spacing: float = 0.2,
             color=FG) -> VGroup:
    """Build N small filled dots in a grid (row-major, top-left first) as a pictogram
    for a stated count. Centered on ORIGIN.

    cols:    dots per row (default ceil(sqrt(n)); e.g. 10 -> cols=5, 100 -> cols=10)
    radius:  dot radius; spacing: centre-to-centre distance.
    Deal in (~0.8s): LaggedStart(*[FadeIn(d, scale=0.3) for d in grid], lag_ratio=4/n)."""
    cols = cols or int(np.ceil(np.sqrt(n)))
    dots = VGroup(*[Dot(radius=radius, color=color) for _ in range(n)])
    dots.arrange_in_grid(cols=cols, buff=spacing - 2 * radius)
    return dots.move_to(ORIGIN)


def rate_card(value: str, unit: str, n_dots: int, cols: int | None = None, color=FG,
              num_scale: float = 1.3, dot_radius: float = 0.07, dot_spacing: float = 0.2) -> VGroup:
    """Build VGroup(number, unit, grid): a big LIGHT number, a MUTED unit beneath it
    ('/ week', 'per day', 'users'), and a dot_grid of n_dots below that, so a stated
    count reads as both a number and a quantity. Centered on ORIGIN; place with
    .move_to / .next_to. Several cards side by side (rising left->right, connected by
    Arrows, earlier ones dimmed with .animate.set_opacity(0.5)) make a growth staircase.
    For counts > ~150 shrink dot_radius/dot_spacing or let one dot stand for many."""
    num = Text(value, font=FONT, weight=LIGHT, color=color).scale(num_scale)
    u = Text(unit, font=FONT, color=MUTED).scale(0.45).next_to(num, DOWN, buff=0.15)
    grid = dot_grid(n_dots, cols=cols, radius=dot_radius, spacing=dot_spacing, color=color)
    grid.next_to(u, DOWN, buff=0.35)
    return VGroup(num, u, grid).move_to(ORIGIN)


def show_rate_card(scene, card: VGroup, num_at: float, unit_at: float | None = None,
                   dots_until: float | None = None):
    """Animate a rate_card on a SyncedScene.

    num_at:     time the number pops in (0.4s FadeIn from 1.3x scale) - the number word.
    unit_at:    time the unit + dots start (default: right after the number) - the unit word.
    dots_until: time the dots must have finished dealing in (default: +0.8s)."""
    num, unit, grid = card
    scene.play_at(num_at, FadeIn(num, scale=1.3), run_time=0.4)
    scene.wait_until(unit_at if unit_at is not None else scene.now)
    end = dots_until if dots_until is not None else scene.now + 0.8
    scene.play_until(end, FadeIn(unit, shift=UP * 0.1),
                     LaggedStart(*[FadeIn(d, scale=0.3) for d in grid],
                                 lag_ratio=min(0.5, 4.0 / max(len(grid), 1))),
                     min_run_time=0.5)


class Example(SyncedScene):
    def construct(self):
        c1 = rate_card("1", "/ month", 1).move_to([-3.5, -0.8, 0])
        show_rate_card(self, c1, num_at=self.t("one"), unit_at=self.t("month"),
                       dots_until=self.t("month", end=True))
        c2 = rate_card("10", "/ week", 10, cols=5).move_to([0.0, -0.3, 0])
        show_rate_card(self, c2, num_at=self.t("ten"), unit_at=self.t("week"),
                       dots_until=self.t("week", end=True))
        c3 = rate_card("100", "/ day", 100, cols=10, color=ACCENT, num_scale=1.5,
                       dot_radius=0.06, dot_spacing=0.17).move_to([3.8, 0.4, 0])
        self.play_at(self.t("hundred") - 0.4, c1.animate.set_opacity(0.5),
                     c2.animate.set_opacity(0.5), run_time=0.3)
        show_rate_card(self, c3, num_at=self.t("hundred"), unit_at=self.t("day"),
                       dots_until=self.t("day", end=True) + 0.4)
        self.finish()
