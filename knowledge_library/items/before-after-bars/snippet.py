from sleepy.runtime import *


def shrink_compare(scene, old_value: float, new_value: float, fmt, at_old: float,
                   at_new: float, until: float, width: float = 8.0, left_x: float = -4.6,
                   y_old: float = 0.6, y_new: float = -1.0, height: float = 0.55,
                   old_tag: str = "before", new_tag: str = "after", color=ACCENT,
                   pulse: bool = True) -> VGroup:
    """Before/after horizontal bars for a stated change ("from X to Y").

    at_old:        a MUTED 'before' bar grows from the left edge (left_x), labelled fmt(old_value),
                   with a small MUTED `old_tag` above it. Time it to the old number word.
    at_new..until: an accent 'after' bar appears below at the old length and shrinks (or grows,
                   if new > old) with its left edge fixed to the new length, while its label
                   counts from old to new (rush_from easing). Time `until` to the end of the
                   new number word, e.g. self.t("400", end=True).
    fmt:    callable value -> str for both labels, e.g. lambda v: f"{v:,.0f}"; for mixed units
            pass a converter (minutes -> "9 hours" / "45 min") so the bar lengths stay honest.
    width:  length of the longer of the two bars; the scale is max(old, new).
    pulse:  Indicate the final label once it lands (+0.5 s).
    Leave ~1 s right of left_x + width for the labels. Returns VGroup of everything for clearing
    (or just section_wipe)."""
    vmax = max(old_value, new_value) or 1

    def tag(s, y):
        return Text(s, font=FONT, color=MUTED).scale(0.38).move_to(
            [left_x, y + height / 2 + 0.28, 0], aligned_edge=LEFT)

    old_bar = Rectangle(width=max(width * old_value / vmax, 0.05), height=height, stroke_width=0,
                        fill_color=MUTED, fill_opacity=0.55).move_to([left_x, y_old, 0], aligned_edge=LEFT)
    old_lab = Text(fmt(old_value), font=FONT, weight=LIGHT, color=FG).scale(0.6) \
        .next_to(old_bar, RIGHT, buff=0.25)
    old_tag_m = tag(old_tag, y_old)
    scene.wait_until(at_old)
    scene.play(GrowFromEdge(old_bar, LEFT), FadeIn(old_tag_m), FadeIn(old_lab, shift=LEFT * 0.2),
               run_time=0.5)

    tracker = ValueTracker(old_value)

    def make_bar():
        w = max(width * tracker.get_value() / vmax, 0.05)
        return Rectangle(width=w, height=height, stroke_width=0, fill_color=color,
                         fill_opacity=0.9).move_to([left_x, y_new, 0], aligned_edge=LEFT)

    bar = always_redraw(make_bar)
    lab = always_redraw(lambda: Text(fmt(tracker.get_value()), font=FONT, weight=LIGHT, color=color)
                        .scale(0.75).next_to(bar, RIGHT, buff=0.25))
    new_tag_m = tag(new_tag, y_new)
    scene.wait_until(at_new)
    scene.add(bar, lab)
    scene.play(FadeIn(new_tag_m), run_time=0.2)
    scene.play_until(until, tracker.animate.set_value(new_value), rate_func=rush_from)
    bar.clear_updaters()
    lab.clear_updaters()
    if pulse:
        scene.play(Indicate(lab, color=color, scale_factor=1.15), run_time=0.5)
    return VGroup(old_bar, old_lab, old_tag_m, bar, lab, new_tag_m)


class Example(SyncedScene):
    def construct(self):
        head = Text("Support tickets", font=FONT, color=FG).scale(0.6).move_to(UP * 2.4)
        self.play_at(self.t("support"), FadeIn(head, shift=DOWN * 0.2), run_time=0.4)
        shrink_compare(self, 1200, 400, lambda v: f"{v:,.0f}",
                       at_old=self.t("twelve"), at_new=self.t("to"),
                       until=self.t("four hundred", end=True))
        self.finish()
