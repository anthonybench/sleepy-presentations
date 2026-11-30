from sleepy.runtime import *


def bullet_list(items: list[str], width: float = 9.0) -> VGroup:
    """Build bullets (dot + short text), left aligned, centered as a block."""
    rows = VGroup()
    for s in items:
        dot = Dot(radius=0.06, color=ACCENT)
        txt = Text(s, font=FONT, color=FG).scale(0.55)
        rows.add(VGroup(dot, txt).arrange(RIGHT, buff=0.3))
    rows.arrange(DOWN, aligned_edge=LEFT, buff=0.45)
    if rows.width > width:
        rows.scale_to_fit_width(width)
    return rows.move_to(ORIGIN)


def reveal_bullets(scene, rows: VGroup, times: list[float], dim_previous: bool = True):
    """Reveal rows[i] at times[i]. Previous rows dim to MUTED so focus follows speech."""
    for i, (row, t) in enumerate(zip(rows, times)):
        anims = [FadeIn(row, shift=RIGHT * 0.25)]
        if dim_previous and i > 0:
            anims.append(rows[i - 1][1].animate.set_color(MUTED))
        scene.play_at(t, *anims, run_time=0.5)


class Example(SyncedScene):
    def construct(self):
        rows = bullet_list(["Record", "Transcribe", "Animate"])
        reveal_bullets(self, rows, [self.t("record"), self.t("transcribe"), self.t("animate")])
        self.finish()
