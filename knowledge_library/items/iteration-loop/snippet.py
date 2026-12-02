from sleepy.runtime import *


def iteration_loop(radius: float = 0.6, color=ACCENT, top: str | None = None,
                   bottom: str | None = None) -> VGroup:
    """Build VGroup(cycle, top_label, bottom_label): two curved arrows chasing each other
    round a circle (the universal 'iterate / repeat / cycle' glyph) plus optional MUTED
    words above and below (an empty VGroup when omitted, so indices stay stable).

    Reveal (~0.5s): scene.play(FadeIn(loop[0], scale=0.6), FadeIn(loop[1]), FadeIn(loop[2]))
    Spin with spin_loop(); light a word on its cue by passing
    loop[1].animate.set_color(FG) as an extra animation to spin_loop.
    Exit: FadeOut(loop, scale=0.4) - reads as the loop 'collapsing' into the next step."""
    a1 = CurvedArrow(radius * RIGHT, radius * LEFT, angle=PI * 0.85, color=color, stroke_width=4)
    a2 = CurvedArrow(radius * LEFT, radius * RIGHT, angle=PI * 0.85, color=color, stroke_width=4)
    cycle = VGroup(a1, a2)
    t = (Text(top, font=FONT, color=MUTED).scale(0.4).next_to(cycle, UP, buff=0.25)
         if top else VGroup())
    b = (Text(bottom, font=FONT, color=MUTED).scale(0.4).next_to(cycle, DOWN, buff=0.25)
         if bottom else VGroup())
    return VGroup(cycle, t, b)


def spin_loop(scene, loop: VGroup, until: float, *extra, turns_per_sec: float = 0.5):
    """Rotate the loop's cycle clockwise at a steady rate from now until `until`
    (a transcript time, e.g. self.t("and iterations")), playing any `extra`
    animations alongside. Chain several calls to keep it spinning across cues
    without a visible stop (all use linear rate)."""
    cycle = loop[0]
    dur = max(0.25, until - scene.now)
    scene.play(Rotate(cycle, angle=-TAU * turns_per_sec * dur), *extra,
               run_time=dur, rate_func=linear)


class Example(SyncedScene):
    def construct(self):
        loop = iteration_loop(radius=0.8, top="build", bottom="measure")
        self.play_at(self.t("we"), FadeIn(loop[0], scale=0.6), FadeIn(loop[1]),
                     FadeIn(loop[2]), run_time=0.5)
        self.wait_until(self.t("build") - 0.1)
        spin_loop(self, loop, self.t("and"), loop[1].animate.set_color(FG))
        spin_loop(self, loop, self.t("measure", end=True), loop[2].animate.set_color(FG))
        spin_loop(self, loop, self.t("again", end=True), turns_per_sec=0.35)
        self.play(FadeOut(loop, scale=0.4), run_time=0.4)
        self.finish()
