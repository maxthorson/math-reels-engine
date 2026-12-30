"""Trusted Manim scene; only validated typed lesson and storyboard data enter."""

import json
import math
import re
import sys
import textwrap
from pathlib import Path

from .contracts import Derivative, Evaluation, LessonPlan
from .creative import Storyboard
from .io import write_json
from .planning import check_storyboard
from .symbolic import equation_tex, expression, numerical


def main():
    request = json.load(sys.stdin)
    lesson = LessonPlan.model_validate(request["lesson"])
    storyboard = Storyboard.model_validate(request["storyboard"])
    check_storyboard(storyboard, lesson)

    import numpy as np
    from manim import (
        Axes,
        Circle,
        Create,
        Dot,
        FadeIn,
        FadeOut,
        Line,
        MathTex,
        Rectangle,
        Scene,
        Text,
        VGroup,
        tempconfig,
    )
    from manim.utils import tex_file_writing

    original = tex_file_writing.make_tex_compilation_command

    def safe_tex_command(*args, **kwargs):
        command = original(*args, **kwargs)
        return [command[0], "-no-shell-escape", *command[1:]]

    tex_file_writing.make_tex_compilation_command = safe_tex_command
    height = request["height"]
    width = request["width"]
    ratio = width / 1080
    layout = []
    ink, muted, blue, yellow = "#F5F2E9", "#B9BEC9", "#74C6E7", "#FFC76D"
    left, right = -3.9, 3.0
    center_x = (left + right) / 2

    def track(obj, role, scene_id):
        x0, x1 = obj.get_left()[0], obj.get_right()[0]
        y0, y1 = obj.get_top()[1], obj.get_bottom()[1]
        box = [(x0 + 4.5) * 120, (8 - y0) * 120, (x1 + 4.5) * 120, (8 - y1) * 120]
        if box[0] < 71 or box[2] > 901 or box[1] < 239 or box[3] > 1501:
            raise ValueError(f"Critical {role} leaves safe box: {box}")
        layout.append({"scene_id": scene_id, "role": role, "bbox_final_px": box})
        return obj

    def text(value, font_size=36, max_chars=26, color=ink):
        value = re.sub(r"\b([a-z])\s*=\s*(-?\d+)\b", lambda m: m[0].replace(" ", "\u00a0"), value)
        lines = "\n".join(textwrap.wrap(value, max_chars, break_long_words=False))
        obj = Text(lines, font="Avenir Next", font_size=font_size, color=color, line_spacing=1.15)
        if obj.width > 6.75:
            raise ValueError("Text is too wide at a readable size; repair the storyboard")
        return obj

    class ReelScene(Scene):
        def construct(self):
            self.camera.background_color = "#111822"
            for index, draft in enumerate(storyboard.scenes):
                scene_id = draft.scene_id
                duration = request["scene_frames"][scene_id] / 30
                heading = track(text(draft.heading, 36, 25).move_to([center_x, 5.25, 0]), "heading", scene_id)
                rail = Rectangle(width=6.5, height=0.025, fill_color="#36404E", fill_opacity=1, stroke_width=0).move_to([center_x, 4.3, 0])
                fill = Rectangle(width=6.5 * (index + 1) / len(storyboard.scenes), height=0.04, fill_color=blue, fill_opacity=1, stroke_width=0)
                fill.align_to(rail, np.array([-1, 0, 0])).move_to([rail.get_left()[0] + fill.width / 2, 4.3, 0])
                group = VGroup(heading, rail, fill)
                visual = VGroup()
                if draft.visual == "graph":
                    node = lesson.expression_table[draft.function_ref]
                    values = [numerical(node, x) for x in np.linspace(draft.x_min, draft.x_max, 128)]
                    if not all(math.isfinite(v) and abs(v) < 1e6 for v in values):
                        raise ValueError("Plot range exceeds safe finite bounds")
                    low, high = min(0, math.floor(min(values))), max(1, math.ceil(max(values)))
                    step = max(1, math.ceil((high - low) / 4))
                    label_chars = max(len(str(low)), len(str(high + step)))
                    plot_width = 6.1 - max(0, label_chars - 2) * 0.35
                    axes = Axes(x_range=[draft.x_min, draft.x_max, 1], y_range=[low, high + step * 0.15, step], x_length=plot_width, y_length=3.6, tips=False, axis_config={"color": muted, "stroke_width": 2, "include_numbers": True, "font_size": 44}).move_to([center_x, 1.5, 0])
                    curve = axes.plot(lambda x, node=node: numerical(node, x), x_range=[draft.x_min, draft.x_max, (draft.x_max - draft.x_min) / 256], color=blue, stroke_width=5, use_smoothing=False)
                    visual.add(axes, curve)
                    variable = str(next(iter(expression(node).free_symbols)))
                    x_label = Text(variable, font="Avenir Next", font_size=30, color=muted).move_to([2.78, 0.1, 0])
                    prime = "'" if any(isinstance(c, Derivative) and c.expected_ref == draft.function_ref for c in lesson.claims) else ""
                    y_label = Text(f"f{prime}({variable})", font="Avenir Next", font_size=30, color=muted).move_to([-3.2, 3.75, 0])
                    visual.add(x_label, y_label)
                    points = []
                    for ref in draft.point_x_refs:
                        x = float(expression(lesson.expression_table[ref]))
                        y = numerical(node, x)
                        point = axes.c2p(x, y)
                        points.append(point)
                        visual.add(Dot(point, color=yellow, radius=0.075))
                        import sympy as sp
                        point_claim = next(c for c in lesson.claims if isinstance(c, Evaluation) and c.expression_ref == draft.function_ref and ref in c.substitutions.values() and c.claim_id in draft.claim_ids)
                        exact_x = sp.latex(expression(lesson.expression_table[ref]))
                        exact_y = sp.latex(expression(lesson.expression_table[point_claim.expected_ref]))
                        point_label = MathTex(rf"\left({exact_x},{exact_y}\right)", color=yellow, font_size=38)
                        side = 1 if x < (draft.x_min + draft.x_max) / 2 else -1
                        point_label.next_to(point, np.array([side, 1, 0]), buff=0.14)
                        visual.add(point_label)
                    if len(points) == 2:
                        visual.add(Line(points[0], points[1], color=yellow, stroke_width=4))
                    elif len(points) == 1:
                        point_ref = draft.point_x_refs[0]
                        derivative = next((c for c in lesson.claims if isinstance(c, Derivative) and c.expression_ref == draft.function_ref), None)
                        slope_claim = next((c for c in lesson.claims if derivative and isinstance(c, Evaluation) and c.expression_ref == derivative.expected_ref and point_ref in c.substitutions.values()), None)
                        if slope_claim:
                            slope = float(expression(lesson.expression_table[slope_claim.expected_ref]))
                            x = float(expression(lesson.expression_table[point_ref]))
                            y = numerical(node, x)
                            xa, xb = max(draft.x_min, x - 0.8), min(draft.x_max, x + 0.8)
                            if slope:
                                bounds = sorted([x + (low - y) / slope, x + (high - y) / slope])
                                xa, xb = max(xa, bounds[0]), min(xb, bounds[1])
                            visual.add(Line(axes.c2p(xa, y + slope * (xa - x)), axes.c2p(xb, y + slope * (xb - x)), color=yellow, stroke_width=4))
                    track(visual, "graph", scene_id)
                elif draft.visual == "checkpoint":
                    question = text(lesson.checkpoint.prompt, 34, 26).move_to([center_x, 1.2, 0])
                    ring = Circle(radius=0.3, color=yellow).move_to([center_x, -1, 0])
                    visual.add(question, ring)
                    track(question, "checkpoint", scene_id)
                equations = VGroup()
                for line in draft.equations:
                    obj = MathTex(equation_tex(line, lesson), color=ink, font_size=66)
                    if obj.width > 6.6:
                        obj.scale_to_fit_width(6.6)
                    if obj.height < 0.4:
                        obj.scale(0.4 / obj.height)
                    if obj.width > 6.75:
                        raise ValueError("Equation too wide at readable size")
                    equations.add(obj)
                if equations:
                    equations.arrange(np.array([0, -1, 0]), buff=0.6)
                    equations.move_to([center_x, -1.25 if draft.visual == "graph" else 1.2, 0])
                    track(equations, "math", scene_id)
                    visual.add(equations)
                group.add(visual)
                self.play(FadeIn(heading), FadeIn(rail), FadeIn(fill), run_time=0.2)
                if visual:
                    self.play(Create(visual) if draft.visual == "graph" else FadeIn(visual), run_time=0.6)
                else:
                    self.wait(0.6)
                self.wait(max(0, duration - 1.0))
                self.play(FadeOut(group), run_time=0.2)

    target = Path(request["output"]).resolve()
    settings = {"pixel_width": width, "pixel_height": height, "frame_width": 9, "frame_height": 16, "frame_rate": 30, "renderer": "cairo", "media_dir": str(Path.cwd() / "manim"), "output_file": str(target), "write_to_movie": True, "format": "mp4", "verbosity": "WARNING", "disable_caching": False, "tex_dir": str(Path.cwd() / "tex")}
    with tempconfig(settings):
        if request.get("timeline", {}).get("events"):
            from .flow_render import scene_class
            scene_class(lesson,storyboard,request)().render()
            return
        ReelScene().render()
    write_json(Path(request["layout_output"]), {"objects": layout, "scale": ratio, "width": width, "height": height, "passed": True, "font": "Avenir Next", "math": "trusted SymPy to LaTeX to Manim MathTex"})


if __name__ == "__main__":
    main()
