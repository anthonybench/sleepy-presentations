from sleepy.runtime import *


def title_card(title: str, subtitle: str | None = None) -> VGroup:
    """Build (don't animate) a centered title + optional subtitle."""
    t = Text(title, font=FONT, weight=LIGHT, color=FG).scale_to_fit_width(min(10, 0.55 * len(title)))
    if t.height > 1.2:
        t.scale_to_fit_height(1.2)
    group = VGroup(t)
    if subtitle:
        s = Text(subtitle, font=FONT, color=MUTED).scale(0.45).next_to(t, DOWN, buff=0.35)
        group.add(s)
    return group.move_to(ORIGIN)


def show_title_card(scene, card: VGroup, at: float, run_time: float = 1.4):
    """Write the title at `at`, fade the subtitle up just after."""
    scene.play_at(at, Write(card[0]), run_time=run_time)
    if len(card) > 1:
        scene.play(FadeIn(card[1], shift=UP * 0.2), run_time=0.6)


def clear_title_card(scene, card: VGroup, until: float | None = None):
    anims = [FadeOut(card, shift=UP * 0.3)]
    if until is not None:
        scene.play_until(until, *anims)
    else:
        scene.play(*anims, run_time=0.6)


class Example(SyncedScene):
    def construct(self):
        card = title_card("Sleepy Presentations", "a tiny demo")
        show_title_card(self, card, self.t("welcome"))
        self.wait_until(self.t("today"))
        clear_title_card(self, card)
        self.finish()
