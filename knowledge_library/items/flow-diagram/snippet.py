from sleepy.runtime import *


def flow_diagram(steps: list[str], width: float = 12.0) -> VGroup:
    """Build VGroup(boxes, arrows). Boxes start dim; light_step() activates them."""
    boxes = VGroup()
    for s in steps:
        label = Text(s, font=FONT, color=MUTED).scale(0.42)
        box = RoundedRectangle(corner_radius=0.18, width=max(2.0, label.width + 0.6), height=1.0,
                               stroke_color=MUTED, stroke_width=2)
        boxes.add(VGroup(box, label))
    boxes.arrange(RIGHT, buff=0.9)
    if boxes.width > width:
        boxes.scale_to_fit_width(width)
    arrows = VGroup(*[Arrow(a.get_right(), b.get_left(), buff=0.12, color=MUTED, stroke_width=3,
                            max_tip_length_to_length_ratio=0.25)
                      for a, b in zip(boxes[:-1], boxes[1:])])
    return VGroup(boxes, arrows).move_to(ORIGIN)


def light_step(scene, diagram: VGroup, i: int, at: float, color=ACCENT):
    """Activate box i (and the arrow leading into it) at time `at`."""
    boxes, arrows = diagram
    box, label = boxes[i]
    anims = [box.animate.set_stroke(color, 3).set_fill(color, 0.12), label.animate.set_color(FG)]
    if i > 0:
        anims.append(arrows[i - 1].animate.set_color(color))
    scene.play_at(at, *anims, run_time=0.45)


class Example(SyncedScene):
    def construct(self):
        d = flow_diagram(["Record", "Transcribe", "Direct", "Render"])
        self.play(FadeIn(d), run_time=0.5)
        for i, w in enumerate(["record", "transcribe", "direct", "render"]):
            light_step(self, d, i, self.t(w))
        self.finish()
