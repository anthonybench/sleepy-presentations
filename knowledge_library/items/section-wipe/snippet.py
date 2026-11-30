from sleepy.runtime import *


def section_wipe(scene, at: float | None = None, run_time: float = 0.8, color=ACCENT):
    """Clear all mobjects with a sweeping line. Starts at `at` if given."""
    if at is not None:
        scene.wait_until(at)
    line = Line(UP * 4.5, DOWN * 4.5, color=color, stroke_width=3).move_to(RIGHT * 8)
    scene.add(line)
    olds = [m for m in scene.mobjects if m is not line]
    scene.play(line.animate.move_to(LEFT * 8),
               *[FadeOut(m, shift=LEFT * 1.5) for m in olds],
               run_time=run_time, rate_func=smooth)
    scene.remove(line)


class Example(SyncedScene):
    def construct(self):
        self.add(Text("Part one", font=FONT, color=FG))
        section_wipe(self, self.t("next"))
        self.play(FadeIn(Text("Part two", font=FONT, color=FG)))
        self.finish()
