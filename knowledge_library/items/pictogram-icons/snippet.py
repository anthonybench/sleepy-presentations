from sleepy.runtime import *


def slide_stack(n: int = 10, cols: int = 5, w: float = 0.62, h: float = 0.4, buff: float = 0.12,
                color=FG):
    """Grid of `n` tiny slide rectangles, each with two faint 'text' lines.

    Deal them in one by one (~0.9s total):
        scene.play(LaggedStart(*[FadeIn(s, shift=DOWN*0.2) for s in grid], lag_ratio=0.12))
    'Forgotten' state: grid.animate.set_stroke(opacity=0.2)."""
    slides = VGroup()
    for _ in range(n):
        r = RoundedRectangle(width=w, height=h, corner_radius=0.05, color=color, stroke_width=1.5)
        l1 = Line(LEFT * w * 0.3, RIGHT * w * 0.3, stroke_width=1.5, color=MUTED).shift(UP * h * 0.12)
        l2 = Line(LEFT * w * 0.3, RIGHT * w * 0.1, stroke_width=1.5, color=MUTED).shift(DOWN * h * 0.15)
        slides.add(VGroup(r, l1, l2))
    slides.arrange_in_grid(cols=cols, buff=buff)
    return slides


def waveform_icon(n: int = 9, height: float = 0.5, bar_w: float = 0.07, gap: float = 0.07,
                  color=ACCENT):
    """Row of rounded vertical bars suggesting speech / audio (deterministic heights).
    Draw in with LaggedStart(*[GrowFromCenter(b) for b in wave], lag_ratio=0.08)."""
    pattern = [0.35, 0.6, 1.0, 0.7, 0.45, 0.85, 0.55, 0.3, 0.65, 0.9, 0.4]
    return VGroup(*[
        RoundedRectangle(width=bar_w, height=height * pattern[i % len(pattern)],
                         corner_radius=bar_w / 2, color=color, fill_color=color,
                         fill_opacity=1, stroke_width=0)
        for i in range(n)
    ]).arrange(RIGHT, buff=gap)


def pulse_waveform(scene, wave, run_time: float = 0.4, times: int = 1):
    """Make the bars 'talk': alternate bars stretch/squash and return (there_and_back)."""
    for _ in range(times):
        scene.play(*[b.animate.stretch(0.5 if i % 2 else 1.4, 1) for i, b in enumerate(wave)],
                   run_time=run_time, rate_func=there_and_back)


def video_frame_icon(width: float = 2.4, color=FG, play_color=ACCENT_3):
    """Rounded 16:9 frame with a filled play triangle. Returns VGroup(frame, play).
    Reveal: Create(icon[0]) (~0.5s) then GrowFromCenter(icon[1]) (~0.3s);
    emphasize later with Indicate(icon[1], color=play_color)."""
    frame = RoundedRectangle(width=width, height=width * 9 / 16, corner_radius=0.12,
                             color=color, stroke_width=2)
    play = Triangle(color=play_color, fill_color=play_color, fill_opacity=1, stroke_width=0)
    play.rotate(-PI / 2).scale(width * 0.12).move_to(frame)
    return VGroup(frame, play)


def clock_icon(radius: float = 1.0, color=FG, hand_color=ACCENT) -> VGroup:
    """Line-art clock: circle, 12 tick marks (quarter ticks longer), one hand pointing at 12.
    Returns VGroup(face, ticks, hand, hub).
    Reveal (~0.9s): scene.play(Create(c[0]), FadeIn(c[1]), FadeIn(c[2]), FadeIn(c[3]))
    then say 'time passing' with sweep_clock()."""
    face = Circle(radius=radius, color=color, stroke_width=3)
    ticks = VGroup()
    for k in range(12):
        ang = PI / 2 - k * TAU / 12
        d = np.array([np.cos(ang), np.sin(ang), 0])
        L = 0.18 if k % 3 == 0 else 0.1
        ticks.add(Line(d * (radius - L * radius), d * radius * 0.97,
                       color=MUTED, stroke_width=2.5 if k % 3 == 0 else 1.5))
    hand = Line(ORIGIN, UP * radius * 0.72, color=hand_color, stroke_width=5)
    hub = Dot(ORIGIN, radius=0.06 * radius + 0.02, color=hand_color)
    return VGroup(face, ticks, hand, hub)


def sweep_clock(scene, clock: VGroup, turns: float = 1.0, run_time: float = 1.0,
                rate_func=smooth, until: float | None = None):
    """Rotate the clock hand clockwise by `turns` revolutions about the clock centre.
    until: if given (e.g. self.t("make")), stretch the sweep to end exactly then
           (SyncedScene.play_until; pair with rate_func=linear for a steady tick)."""
    face, ticks, hand, hub = clock
    anim = Rotate(hand, angle=-TAU * turns, about_point=face.get_center())
    if until is not None:
        scene.play_until(until, anim, rate_func=rate_func)
    else:
        scene.play(anim, run_time=run_time, rate_func=rate_func)


class Example(Scene):
    def construct(self):
        slides = slide_stack(10).move_to(LEFT * 4)
        self.play(LaggedStart(*[FadeIn(s, shift=DOWN * 0.2) for s in slides], lag_ratio=0.12),
                  run_time=0.9)
        self.play(slides.animate.set_stroke(opacity=0.2), run_time=0.4)

        wave = waveform_icon().move_to(ORIGIN)
        self.play(LaggedStart(*[GrowFromCenter(b) for b in wave], lag_ratio=0.08), run_time=0.5)
        pulse_waveform(self, wave, times=2)

        video = video_frame_icon(width=2.2).move_to(RIGHT * 4)
        self.play(Create(video[0]), run_time=0.5)
        self.play(GrowFromCenter(video[1]), run_time=0.3)
        self.play(Indicate(video[1], color=ACCENT_3, scale_factor=1.3), run_time=0.6)

        self.play(FadeOut(VGroup(slides, wave, video)), run_time=0.3)
        clock = clock_icon(radius=1.2)
        self.play(Create(clock[0]), FadeIn(clock[1]), FadeIn(clock[2]), FadeIn(clock[3]), run_time=0.7)
        sweep_clock(self, clock, turns=1.25, run_time=1.0)
        self.wait(0.4)
