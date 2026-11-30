from sleepy.runtime import *


def split_columns(left: str, right: str, header_y: float = 2.8, col_x: float = 3.2,
                  divider_top: float = 2.3, divider_bottom: float = -2.2):
    """Build a two-column comparison stage (nothing is animated).

    left / right: header labels, e.g. "BEFORE" / "AFTER", "OLD WAY" / "NEW WAY".
    col_x: column centers sit at x = -col_x and +col_x; place column content there.
    Returns (left_header, right_header, divider). Headers start MUTED."""
    lh = Text(left, font=FONT, color=MUTED, weight=LIGHT).scale(0.6).move_to([-col_x, header_y, 0])
    rh = Text(right, font=FONT, color=MUTED, weight=LIGHT).scale(0.6).move_to([col_x, header_y, 0])
    div = Line([0, divider_top, 0], [0, divider_bottom, 0], color=MUTED, stroke_width=1.5).set_opacity(0.5)
    return lh, rh, div


def show_split(scene, lh, rh, div, at: float, run_time: float = 0.7):
    """Slide both headers in toward the center and draw the divider, starting at `at`."""
    scene.play_at(at, FadeIn(lh, shift=RIGHT * 0.3), FadeIn(rh, shift=LEFT * 0.3),
                  Create(div), run_time=run_time)


def focus_column(scene, active, inactive, at: float, color=ACCENT, run_time: float = 0.4):
    """At `at`, light `active` header in `color` (slightly enlarged) and return `inactive`
    to MUTED at normal size. Pass inactive=None for the first focus. Call again with the
    roles swapped when the speaker moves to the other side ("Before..." -> "After...")."""
    grow = 1.0 if getattr(active, "_focused", False) else 1.1
    anims = [active.animate.set_color(color).scale(grow)]
    active._focused = True
    if inactive is not None:
        shrink = 1 / 1.1 if getattr(inactive, "_focused", False) else 1.0
        anims.append(inactive.animate.set_color(MUTED).scale(shrink))
        inactive._focused = False
    scene.play_at(at, *anims, run_time=run_time)


class Example(SyncedScene):
    def construct(self):
        lh, rh, div = split_columns("BEFORE", "AFTER")
        show_split(self, lh, rh, div, self.t("compare"))

        focus_column(self, lh, None, self.t("Before"), color=WARN)
        old = Text("4 hours", font=FONT, weight=LIGHT, color=FG).scale(1.0).move_to([-3.2, 0.5, 0])
        self.play_at(self.t("four"), FadeIn(old, shift=UP * 0.15), run_time=0.4)

        focus_column(self, rh, lh, self.t("After"), color=ACCENT_3)
        new = Text("5 minutes", font=FONT, weight=LIGHT, color=FG).scale(1.0).move_to([3.2, 0.5, 0])
        self.play_at(self.t("five"), FadeIn(new, shift=UP * 0.15), run_time=0.4)

        self.play_at(self.t("result"), old.animate.set_opacity(0.3),
                     new.animate.set_color(ACCENT_3), run_time=0.5)
        self.finish()
