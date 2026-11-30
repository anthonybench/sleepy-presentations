from sleepy.runtime import *


def count_to(scene, value: float, at: float, until: float | None = None, start: float = 0,
             decimals: int = 0, prefix: str = "", suffix: str = "", caption: str | None = None,
             color=FG, position=UP * 0.3, scale: float = 1.6, caption_after: bool = False):
    """Count from `start` to `value`, beginning at `at` and ending at `until` (or 1.5s).

    position / scale: where and how big the number is (defaults = centered hero stat).
      For side-by-side stats (e.g. a column in a comparison) use a smaller scale (~1.2)
      and a column position. For a unit word use suffix=" hours".
    caption_after: if True the caption fades in after the count lands instead of before.
    Returns the VGroup(number, [caption]) so the caller can clear it."""
    tracker = ValueTracker(start)
    pos = np.array(position, dtype=float)
    num = always_redraw(lambda: Text(f"{prefix}{tracker.get_value():,.{decimals}f}{suffix}",
                                     font=FONT, weight=LIGHT, color=color).scale(scale).move_to(pos))
    group = VGroup(num)
    buff = 0.4 * scale / 1.6

    def show_caption():
        cap = Text(caption, font=FONT, color=MUTED).scale(0.45).next_to(num, DOWN, buff=buff)
        group.add(cap)
        scene.play(FadeIn(cap, shift=UP * 0.1), run_time=0.3)

    scene.wait_until(at)
    scene.add(num)
    if caption and not caption_after:
        show_caption()
    end = until if until is not None else scene.now + 1.5
    scene.play_until(end, tracker.animate.set_value(value), rate_func=rush_from)
    num.clear_updaters()
    if caption and caption_after:
        show_caption()
    return group


def percent_ring(radius: float = 1.6, position=ORIGIN) -> Circle:
    """Faint circular track for percent_ring_count(). Show it early (Create, ~0.8 s),
    e.g. on "the one number", so the fill has somewhere to go when the value is spoken."""
    return Circle(radius=radius, color=MUTED, stroke_width=10, stroke_opacity=0.25).move_to(position)


def percent_ring_count(scene, track: Circle, value: float, at: float, until: float | None = None,
                       color=ACCENT, suffix: str = "%", scale: float = 1.3,
                       caption: str | None = None) -> VGroup:
    """Ring variant of count_to: an accent arc fills clockwise from 12 o'clock around
    `track` to `value`% while the number counts up in the ring's center.

    at / until: the fill starts at `at` and lands at `until` (default 1.5 s later),
      rush_from easing — time it from the number to just after it is said.
    caption: optional MUTED line faded in under the ring after the count lands.
    Returns VGroup(arc, number[, caption]) frozen at the final value; FadeOut it
    together with the track (or section_wipe)."""
    tracker = ValueTracker(0)
    r, pos = track.radius, track.get_center()

    def make_arc():
        v = max(tracker.get_value(), 0.05)
        return Arc(radius=r, start_angle=PI / 2, angle=-TAU * v / 100, color=color,
                   stroke_width=10).move_arc_center_to(pos)

    arc = always_redraw(make_arc)
    num = always_redraw(lambda: Text(f"{tracker.get_value():.0f}{suffix}", font=FONT, weight=LIGHT,
                                     color=FG).scale(scale).move_to(pos))
    scene.wait_until(at)
    scene.add(arc, num)
    end = until if until is not None else scene.now + 1.5
    scene.play_until(end, tracker.animate.set_value(value), rate_func=rush_from)
    arc.clear_updaters()
    num.clear_updaters()
    group = VGroup(arc, num)
    if caption:
        cap = Text(caption, font=FONT, color=MUTED).scale(0.45).next_to(track, DOWN, buff=0.4)
        group.add(cap)
        scene.play(FadeIn(cap, shift=UP * 0.1), run_time=0.4)
    return group


class Example(SyncedScene):
    def construct(self):
        # Ring variant; plain count_to(self, 87, at, until, suffix="%", caption=...) works the same way.
        track = percent_ring(radius=1.4, position=UP * 0.4)
        self.play_at(self.t("about"), Create(track), run_time=0.5)
        g = percent_ring_count(self, track, 87, self.t("eighty"), self.t("percent", end=True),
                               caption="of slides go unread")
        self.wait_until(self.t("wow"))
        self.play(FadeOut(g), FadeOut(track))
        self.finish()
