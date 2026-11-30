from sleepy.runtime import *


def keyword_pop(scene, phrase: str, at: float, color=ACCENT, position=ORIGIN, scale: float = 0.9):
    """Pop `phrase` in at time `at` and sweep an underline. Returns the VGroup (text, line)."""
    txt = Text(phrase, font=FONT, color=FG).scale(scale).move_to(position)
    line = Line(txt.get_corner(DL), txt.get_corner(DR), color=color, stroke_width=4).shift(DOWN * 0.18)
    scene.wait_until(at)
    txt.scale(1.15).set_opacity(0)
    scene.play(txt.animate.scale(1 / 1.15).set_opacity(1), run_time=0.35, rate_func=smooth)
    scene.play(Create(line), run_time=0.45)
    return VGroup(txt, line)


class Example(SyncedScene):
    def construct(self):
        g = keyword_pop(self, "Problems are solved once", self.t("solved"))
        self.wait_until(self.t("again"))
        self.play(FadeOut(g))
        self.finish()
