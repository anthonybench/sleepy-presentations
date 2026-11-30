from sleepy.runtime import *


def line_graph(xs: list[float], ys: list[float], x_length: float = 9, y_length: float = 4.5,
               color=ACCENT) -> VGroup:
    """Build axes + polyline. Returns VGroup(axes, line)."""
    ax = Axes(x_range=[min(xs), max(xs), max(1, (max(xs) - min(xs)) / 5)],
              y_range=[0, max(ys) * 1.1, max(ys) * 1.1 / 4],
              x_length=x_length, y_length=y_length,
              axis_config={"color": MUTED, "stroke_width": 2, "include_ticks": False})
    line = ax.plot_line_graph(xs, ys, line_color=color, add_vertex_dots=False, stroke_width=4)
    return VGroup(ax, line)


def draw_line_graph(scene, graph: VGroup, at: float, until: float | None = None):
    ax, line = graph
    scene.play_at(at, Create(ax), run_time=0.6)
    path = line["line_graph"]
    dot = Dot(color=ACCENT_2).move_to(path.get_start())
    scene.add(dot)
    dot.add_updater(lambda d: d.move_to(path.get_end()))
    end = until if until is not None else scene.now + 2
    scene.play_until(end, Create(path), rate_func=linear)
    dot.clear_updaters()
    return VGroup(ax, line, dot)


class Example(SyncedScene):
    def construct(self):
        g = line_graph([0, 1, 2, 3, 4, 5], [1, 1.5, 1.4, 3, 5.5, 8])
        draw_line_graph(self, g, self.t("revenue"), self.t("took", end=True))
        self.finish()
