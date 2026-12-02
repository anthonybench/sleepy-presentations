from sleepy.runtime import *


def recap_card(label: str, value: str, note: str | None = None, color=ACCENT,
               direction=DOWN, arrow_color=ACCENT_3, min_width: float = 3.4) -> VGroup:
    """Build (don't animate) a small framed stat card: MUTED label on top, a big LIGHT value
    with a direction arrow beside it, and an optional MUTED note below ('was 1,200').

    direction:   DOWN (a drop that is good news), UP (growth), or None for no arrow.
    arrow_color: ACCENT_3 for good news; WARN for a bad-news change.
    min_width:   frame width floor so cards in a row look uniform.
    Returns VGroup(frame, body). Arrange 2-4 with VGroup(...).arrange(RIGHT, buff=0.45),
    then scale_to_fit_width(12.6) if wider, and animate with drop_cards()."""
    lab = Text(label, font=FONT, color=MUTED).scale(0.42)
    val = Text(value, font=FONT, weight=LIGHT, color=color).scale(0.95)
    if direction is not None:
        d = np.array(direction, dtype=float)
        arrow = Arrow(-d * 0.35, d * 0.35, buff=0, color=arrow_color, stroke_width=5,
                      max_tip_length_to_length_ratio=0.35)
        row = VGroup(arrow, val).arrange(RIGHT, buff=0.2)
    else:
        row = VGroup(val)
    parts = [lab, row]
    if note:
        parts.append(Text(note, font=FONT, color=MUTED).scale(0.38))
    body = VGroup(*parts).arrange(DOWN, buff=0.3)
    frame = RoundedRectangle(corner_radius=0.2, width=max(min_width, body.width + 0.6),
                             height=body.height + 0.7, stroke_color=MUTED, stroke_width=1.5)
    frame.move_to(body)
    return VGroup(frame, body)


def drop_cards(scene, cards: VGroup, times: list[float], run_time: float = 0.35,
               settle_color=None):
    """Drop each card in from above at its cue time (one time per card, e.g. on each word of a
    rhythmic recap 'down, down and under'). run_time ~0.3-0.4 s keeps it punchy.
    settle_color: if given, all frames light up in this color once the last card lands (0.5 s)."""
    for card, at in zip(cards, times):
        scene.play_at(at, FadeIn(card, shift=DOWN * 0.4), run_time=run_time)
    if settle_color is not None:
        scene.play(*[c[0].animate.set_stroke(settle_color, width=2) for c in cards], run_time=0.5)


class Example(SyncedScene):
    def construct(self):
        cards = VGroup(
            recap_card("Tickets", "400", "was 1,200"),
            recap_card("Response", "45 min", "was 9 hours"),
            recap_card("Revenue", "$2.1M", "was $1.6M", direction=UP),
        ).arrange(RIGHT, buff=0.45).move_to(UP * 0.3)
        if cards.width > 12.6:
            cards.scale_to_fit_width(12.6)
        drop_cards(self, cards, [self.t("down"), self.t("down"), self.t("up")], settle_color=ACCENT)
        self.finish()
