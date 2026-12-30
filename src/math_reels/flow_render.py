"""Trusted continuous mathematical animation, driven by timed narrative actions."""

import math
import textwrap
from pathlib import Path

from .contracts import (
    Derivative,
    Equality,
    Evaluation,
    PolynomialDifferenceQuotient,
    PolynomialLimit,
)
from .errors import ReelError
from .io import write_json
from .layout_checks import check_text_boxes, segment_hits_box, visible_text_boxes
from .symbolic import expression, latex_node, numerical


def action_frames(action):
    return (
        90
        if action == "average_rate"
        else 84
        if action == "approach"
        else 60
        if action == "quotient_simplify"
        else 30
    )


def scene_class(lesson, storyboard, request):
    from .power_rule import uses_power_reason
    from .teaching import uses_assumed_algebra, uses_concrete_quotient

    if uses_power_reason(lesson):
        from .power_render import scene_class as power_scene
        return power_scene(lesson, storyboard, request)

    if uses_concrete_quotient(lesson):
        from .beginner_render import scene_class as concrete_scene

        return concrete_scene(lesson, storyboard, request)
    import numpy as np
    import sympy as sp
    from manim import (
        AnimationGroup,
        Axes,
        Create,
        DecimalNumber,
        Dot,
        FadeIn,
        FadeOut,
        Indicate,
        Line,
        MathTex,
        Rectangle,
        ReplacementTransform,
        Scene,
        Succession,
        Text,
        UpdateFromAlphaFunc,
        VGroup,
        Wait,
        Write,
    )

    ink, muted, blue, yellow = "#F5F2E9", "#B9BEC9", "#74C6E7", "#FFC76D"
    center = -0.45
    table = lesson.expression_table
    claims = {c.claim_id: c for c in lesson.claims}
    derivative = next(
        (c for c in lesson.claims if isinstance(c, Derivative) and c.expression_ref == "fx"), None
    )
    evaluations = [
        c for c in lesson.claims if isinstance(c, Evaluation) and c.expression_ref == "fx"
    ]
    layouts = []
    roles = {}
    current_scene = "s1"

    def track(obj, role):
        if obj is None:
            return obj
        x0, x1 = obj.get_left()[0], obj.get_right()[0]
        y0, y1 = obj.get_top()[1], obj.get_bottom()[1]
        box = [
            float((x0 + 4.5) * 120),
            float((8 - y0) * 120),
            float((x1 + 4.5) * 120),
            float((8 - y1) * 120),
        ]
        if box[0] < 71 or box[2] > 901 or box[1] < 239 or box[3] > 1501:
            raise ReelError("flow_layout", f"Critical {role} leaves safe area: {box}", 4)
        if box[3] > 1235:
            raise ReelError(
                "flow_layout", f"Critical {role} collides with the reserved caption area: {box}", 4
            )
        layouts.append({"scene_id": current_scene, "role": role, "bbox_final_px": box})
        roles[id(obj)] = role
        return obj

    def replace_text(old, new):
        stages = []
        if old:
            stages.append(AnimationGroup(*[FadeOut(o) for o in old], run_time=0.25))
        if new:
            stages.append(AnimationGroup(*[FadeIn(o) for o in new], run_time=0.65))
        return Succession(*stages) if stages else Wait(0.01)

    def segment(start, end, color):
        if np.linalg.norm(end - start) < 1e-9:
            return Dot(start, color=color, radius=0.035)
        return Line(start, end, color=color, stroke_width=4)

    def text(value, size=40, width=27, color=ink):
        for candidate_width in range(width, 0, -1):
            obj = Text(
                "\n".join(textwrap.wrap(value, candidate_width, break_long_words=False)),
                font="Avenir Next",
                font_size=size,
                color=color,
                line_spacing=0.25,
            )
            if obj.width <= 6.75:
                return obj
        raise ReelError("flow_layout", "Narrative text exceeds readable width", 4)

    def at_value(ref):
        return float(expression(table[ref]))

    def point_eval(ref):
        value = expression(table[ref])
        return next(
            c
            for c in evaluations
            if any(expression(table[r]) == value for r in c.substitutions.values())
        )

    def pair(prefix="worked"):
        rows = [c for c in evaluations if c.claim_id.startswith(prefix + ".")]
        return [next(iter(c.substitutions.values())) for c in rows[:2]]

    def eval_lhs(c):
        point = next(iter(c.substitutions.values()))
        prime = "'" if derivative and c.expression_ref == derivative.expected_ref else ""
        return rf"f{prime}({latex_node(table[point])})"

    def substitute_node(c):
        meta = lesson.extensions.get("visual_math", {}).get("substitutions", {}).get(c.claim_id)
        return table[meta["expression_ref"]] if meta else table[c.expected_ref]

    def parts(c, kind, step_index=None):
        quotient_meta = lesson.extensions.get("visual_math", {}).get("quotient_steps", {})
        steps = (
            lesson.extensions.get("visual_math", {})
            .get("calculation_steps", {})
            .get(c.claim_id, [])
        )
        intermediate = table[steps[step_index]["expression_ref"]] if kind == "calculate" else None
        if isinstance(c, Derivative):
            variable = sp.latex(sp.Symbol(c.variable))
            return rf"f'({variable})", latex_node(table[c.expected_ref]), None
        if isinstance(c, Evaluation):
            if kind == "formula" and expression(table[c.expression_ref]).free_symbols:
                var = sp.latex(next(iter(expression(table[c.expression_ref]).free_symbols)))
                prime = "'" if derivative and c.expression_ref == derivative.expected_ref else ""
                return rf"f{prime}({var})", latex_node(table[c.expression_ref]), None
            lhs = eval_lhs(c) if c.substitutions else latex_node(table[c.expression_ref])
            return (
                lhs,
                latex_node(
                    intermediate
                    if kind == "calculate"
                    else substitute_node(c)
                    if kind == "substitute"
                    else table[c.expected_ref]
                ),
                None,
            )
        if isinstance(c, PolynomialLimit):
            variable = sp.latex(sp.Symbol(c.variable))
            at = latex_node(table[c.approach])
            source = (
                table[quotient_meta[c.expression_ref]["rate"]["expression_ref"]]
                if c.expression_ref in quotient_meta
                else table[c.expression_ref]
            )
            lhs = rf"\lim_{{{variable}\to {at}}}\left({latex_node(source)}\right)"
            rhs = (
                latex_node(intermediate)
                if kind == "calculate"
                else (
                    latex_node(substitute_node(c))
                    if kind == "substitute"
                    else latex_node(table[c.expected_ref])
                    if kind == "result"
                    else "?"
                )
            )
            return lhs, rhs, "Limit of simplified rate" if c.variable == "h" else None
        if isinstance(c, PolynomialDifferenceQuotient):
            at = latex_node(table[c.at_ref])
            h = sp.latex(sp.Symbol(c.increment))
            meta = quotient_meta[c.claim_id]
            if kind == "quotient_step":
                numerator = latex_node(table[meta["steps"][step_index]["expression_ref"]])
                return rf"\frac{{{numerator}}}{{{h}}}", None, rf"{h} \ne 0"
            if kind in {"quotient_divide", "quotient_simplify"}:
                numerator_index = 0 if kind == "quotient_simplify" else -1
                factored = latex_node(table[meta["steps"][numerator_index]["expression_ref"]])
                return (
                    rf"\frac{{{factored}}}{{{h}}}",
                    latex_node(table[meta["rate"]["expression_ref"]]),
                    rf"{h} \ne 0",
                )
            return (
                rf"\frac{{f({at}+{h})-f({at})}}{{{h}}}",
                "?",
                rf"{h}=\text{{horizontal step}},\quad {h}\ne 0",
            )
        if isinstance(c, Equality):
            if c.claim_id in {"worked.slope", "checkpoint.slope"} and uses_assumed_algebra(lesson):
                prefix = c.claim_id.split(".")[0]
                up = claims[prefix + ".rise"]
                across = claims[prefix + ".run"]
                run = expression(table[across.rhs_ref])
                if run == 0 or expression(table[up.rhs_ref]) / run != expression(table[c.rhs_ref]):
                    raise ReelError("flow_ratio_mismatch", "The displayed rise/run must equal the proved slope", 4)
                return (
                    rf"\frac{{{latex_node(table[up.rhs_ref])}}}{{{latex_node(table[across.rhs_ref])}}}",
                    latex_node(table[c.rhs_ref]) if kind == "result" else "?",
                    None,
                )
            if c.claim_id == "identity":
                return (
                    latex_node(table[c.lhs_ref]),
                    latex_node(table[c.rhs_ref]) if kind in {"transform", "result"} else "?",
                    None,
                )
            ref = (
                steps[step_index]["expression_ref"]
                if kind == "calculate"
                else steps[-1]["expression_ref"]
                if kind == "result" and steps
                else c.lhs_ref
            )
            return (
                latex_node(table[ref]),
                latex_node(table[c.rhs_ref]) if kind == "result" else "?",
                None,
            )
        raise ReelError("flow_claim", "Unsupported visual claim", 4)

    class FlowScene(Scene):
        def construct(self):
            nonlocal current_scene
            self.camera.background_color = "#111822"
            self.axes = None
            self.curve = None
            self.point = None
            self.point_label = None
            self.local_line = None
            self.companion = None
            self.connection = None
            self.legend = None
            self.math_panel = None
            self.math_note = None
            self.math_backdrop = None
            self.question = None
            self.step_objects = []
            self.step_labels = []
            self.active_points = []
            self.snapshots = []
            self.header = None
            self.rail = Rectangle(
                width=6.5, height=0.025, fill_color="#36404E", fill_opacity=1, stroke_width=0
            ).move_to([center, 4.85, 0])
            self.add(self.rail)
            self.progress = None
            events = []
            for i, scene in enumerate(storyboard.scenes):
                timing = next(
                    s for s in request["timeline"]["scenes"] if s["scene_id"] == scene.scene_id
                )
                events.append(
                    {
                        "start_frame": timing["start_frame"],
                        "action": "header",
                        "scene_id": scene.scene_id,
                        "index": i,
                    }
                )
            events += request["timeline"]["events"]
            events.sort(key=lambda e: (e["start_frame"], 0 if e["action"] == "header" else 1))
            groups = []
            for event in events:
                if groups and groups[-1][0] == event["start_frame"]:
                    groups[-1][1].append(event)
                else:
                    groups.append((event["start_frame"], [event]))
            clock = 0
            for i, (start, batch) in enumerate(groups):
                if start > clock:
                    self.wait((start - clock) / 30)
                    clock = start
                next_frame = (
                    groups[i + 1][0] if i + 1 < len(groups) else request["timeline"]["total_frames"]
                )
                available = max(1, next_frame - start)
                desired = max(action_frames(e["action"]) for e in batch)
                frames = min(desired, available)
                animations = []
                for event in batch:
                    current_scene = event["scene_id"]
                    animations.extend(self.dispatch(event))
                if animations:
                    self.play(*animations, run_time=frames / 30)
                else:
                    self.wait(frames / 30)
                clock += frames
                boxes = visible_text_boxes(self.mobjects, (Text, MathTex, DecimalNumber), roles)
                self.snapshots.append(
                    {
                        "frame": clock,
                        "scene_id": current_scene,
                        "text": boxes,
                        **check_text_boxes(boxes),
                    }
                )
            if clock < request["timeline"]["total_frames"]:
                self.wait((request["timeline"]["total_frames"] - clock) / 30)
            if clock > request["timeline"]["total_frames"]:
                raise ReelError(
                    "flow_timing", "Visual events exceeded the measured narration timeline", 4
                )
            write_json(
                Path(request["layout_output"]),
                {
                    "objects": layouts,
                    "width": request["width"],
                    "height": request["height"],
                    "passed": True,
                    "mode": "continuous_narrative_actions",
                    "events": len(request["timeline"]["events"]),
                    "alignment": request["timeline"]["alignment"],
                    "visible_text_snapshots": self.snapshots,
                    "text_collision_pairs_checked": sum(x["pairs_checked"] for x in self.snapshots),
                    "transition_policy": "Old heading/legend/math/question text fades out before its replacement enters; graph geometry moves independently.",
                    "limitations": "Checks cover settled co-visible text/math boxes. Graph vectors intentionally intersect; human readability and timing review remain required.",
                },
            )

        def header_for(self, event):
            draft = next(s for s in storyboard.scenes if s.scene_id == event["scene_id"])
            new = track(text(draft.heading, 40, 27).move_to([center, 5.55, 0]), "heading")
            fill = Rectangle(
                width=6.5 * (event["index"] + 1) / len(storyboard.scenes),
                height=0.04,
                fill_color=blue,
                fill_opacity=1,
                stroke_width=0,
            )
            fill.move_to([self.rail.get_left()[0] + fill.width / 2, 4.85, 0])
            anim = [
                replace_text([self.header] if self.header else [], [new]),
                ReplacementTransform(self.progress, fill) if self.progress else FadeIn(fill),
            ]
            self.header, self.progress = new, fill
            return anim

        def ensure_graph(self):
            if self.axes is not None:
                return []
            refs = [r for c in evaluations for r in c.substitutions.values()]
            values = [at_value(r) for r in refs]
            xmin = max(-10, math.floor(min(values)) - 1)
            xmax = min(10, math.ceil(max(values)) + 1)
            node = table["fx"]
            ys = [numerical(node, x) for x in np.linspace(xmin, xmax, 128)]
            if not all(math.isfinite(v) and abs(v) < 1e6 for v in ys):
                raise ReelError("flow_plot", "Curve exceeds finite drawing bounds", 4)
            self.low = min(0, math.floor(min(ys)))
            self.high = max(1, math.ceil(max(ys)))
            step = max(1, math.ceil((self.high - self.low) / 4))
            self.xmin, self.xmax = xmin, xmax
            chars = max(len(str(self.low)), len(str(self.high + step)))
            self.axes = Axes(
                x_range=[xmin, xmax, max(1, math.ceil((xmax - xmin) / 6))],
                y_range=[self.low, self.high + 0.15 * step, step],
                x_length=5.7 - max(0, chars - 2) * 0.35,
                y_length=3.7,
                tips=False,
                axis_config={
                    "color": muted,
                    "stroke_width": 2,
                    "include_numbers": True,
                    "font_size": 58,
                    "numbers_to_exclude": [0],
                },
            ).move_to([-0.3, 2.25, 0])
            self.curve = self.axes.plot(
                lambda x: numerical(node, x),
                x_range=[xmin, xmax, (xmax - xmin) / 256],
                color=blue,
                stroke_width=5,
                use_smoothing=False,
            )
            height_title = Text("Height", font="Avenir Next", font_size=40, color=muted).move_to(
                [-2.8, 4.45, 0]
            )
            gutter_right = max(
                [float(self.axes.y_axis.n2p(self.low)[0]),
                 *(float(tick.get_right()[0]) for tick in self.axes.y_axis.numbers)]
            )
            height_title.next_to(
                np.array([gutter_right, 4.45, 0]), np.array([1, 0, 0]), buff=0.14
            )
            labels = VGroup(track(height_title, "height_axis_title"))
            self.height_title = height_title
            track(VGroup(self.axes, self.curve, labels), "curve")
            return [FadeIn(self.axes), Create(self.curve), FadeIn(labels)]

        def set_point(self, ref, show_label=True):
            x = at_value(ref)
            y = numerical(table["fx"], x)
            location = self.axes.c2p(x, y)
            self.anchor_x, self.anchor_y = x, y
            animations = []
            if self.point is None:
                self.point = Dot(location, color=ink, radius=0.075)
                animations.append(FadeIn(self.point))
            else:
                animations.append(self.point.animate.move_to(location))
            if show_label:
                c = point_eval(ref)
                label = MathTex(
                    rf"\left({latex_node(table[ref])},{latex_node(table[c.expected_ref])}\right)",
                    font_size=58,
                    color=blue,
                )
                connector = (location, location)
                if derivative:
                    tangent = self.line_at(x, y, self.slope_at(ref))
                    connector = (tangent.get_start(), tangent.get_end())
                self.place_point_label(label, location, connector, [])
                track(label, "point_label")
                animations.append(
                    replace_text([self.point_label] if self.point_label else [], [label])
                )
                self.point_label = label
            return animations

        def place_point_label(self, label, location, connector, other_labels):
            # Try readable positions against actual axis numbers and geometry.
            # A text-only collision pass cannot catch text drawn over a line.
            points = [self.axes.c2p(x, numerical(table["fx"], x)) for x in np.linspace(self.xmin, self.xmax, 257)]
            segments = [*zip(points[:-1], points[1:], strict=True), connector]
            obstacles = [*self.axes.x_axis.numbers, *self.axes.y_axis.numbers, *other_labels]
            for buff in [0.25, 0.45, 0.65, 0.85]:
                for side in [(-1, 1), (1, 1), (0, 1), (-1, -1), (1, -1), (0, -1)]:
                    label.next_to(location, np.array([*side, 0]), buff=buff)
                    box = [float(label.get_left()[0]), float(label.get_bottom()[1]), float(label.get_right()[0]), float(label.get_top()[1])]
                    if not (-3.9 <= box[0] < box[2] <= 3.0 and 0.2 <= box[1] < box[3] <= 4.05):
                        continue
                    padded = [box[0] - 0.14, box[1] - 0.14, box[2] + 0.14, box[3] + 0.14]
                    if any(segment_hits_box(a, b, padded) for a, b in segments):
                        continue
                    if any(not (padded[2] <= o.get_left()[0] or o.get_right()[0] <= padded[0] or padded[3] <= o.get_bottom()[1] or o.get_top()[1] <= padded[1]) for o in obstacles):
                        continue
                    return label
            raise ReelError("flow_point_layout", "Endpoint labels need more space away from graph lines and axis numbers", 4)

        def line_at(self, x, y, slope):
            xa, xb = max(self.xmin, x - 1.1), min(self.xmax, x + 1.1)
            if slope:
                bounds = sorted([x + (self.low - y) / slope, x + (self.high - y) / slope])
                xa = max(xa, bounds[0])
                xb = min(xb, bounds[1])
            return Line(
                self.axes.c2p(xa, y + slope * (xa - x)),
                self.axes.c2p(xb, y + slope * (xb - x)),
                color=yellow,
                stroke_width=4,
            )

        def slope_at(self, ref):
            value = expression(table[ref])
            c = next(
                c
                for c in lesson.claims
                if derivative
                and isinstance(c, Evaluation)
                and c.expression_ref == derivative.expected_ref
                and any(expression(table[r]) == value for r in c.substitutions.values())
            )
            return at_value(c.expected_ref)

        def legend_for(self, value):
            label = text(value, 40, 24, color=yellow).move_to([0.9, 4.45, 0])
            # The axis title follows the actual tick gutter. Reserve its measured
            # width before placing the line label in the same horizontal band.
            left = max(float(label.get_left()[0]), float(self.height_title.get_right()[0]) + 0.14)
            label.shift(np.array([left - float(label.get_left()[0]), 0, 0]))
            track(label, "line_label")
            anim = replace_text([self.legend] if self.legend else [], [label])
            self.legend = label
            return anim

        def math_for(self, cid, kind, step_index=None):
            c = claims[cid]
            lhs, rhs, note = parts(c, kind, step_index)
            centered = self.axes is None
            tex_parts = [lhs] if rhs is None else [lhs, "=", rhs]
            self.limit_chain_target = None
            chain_claims = [cid]
            if cid in {"worked.slope", "checkpoint.slope"} and isinstance(c, Equality) and uses_assumed_algebra(lesson):
                prefix = cid.split(".")[0]
                chain_claims.extend([prefix + ".rise", prefix + ".run"])
            if isinstance(c, PolynomialLimit) and c.variable == "h" and kind == "result":
                evaluation = claims.get(cid.replace(".limit", ".slope.eval"))
                if isinstance(evaluation, Evaluation):
                    if expression(table[evaluation.expected_ref]) != expression(
                        table[c.expected_ref]
                    ):
                        raise ReelError(
                            "derivative_limit_mismatch",
                            "The derivative and quotient limit must agree exactly",
                            4,
                        )
                    tex_parts = [eval_lhs(evaluation), "=", lhs, "=", rhs]
                    self.limit_chain_target = evaluation.claim_id
                    chain_claims.append(evaluation.claim_id)
            new = MathTex(*tex_parts, font_size=62, color=ink, substrings_to_isolate=["x"])
            if new.width > 6.6:
                new.scale_to_fit_width(6.6)
            if new.font_size < 48:
                raise ReelError(
                    "flow_math_density", "Equation exceeds readable size; split the concept", 4
                )
            new.set_z_index(3)
            if kind in {"substitute", "calculate", "result"}:
                new[-1].set_color(yellow)
            old = [
                o
                for o in [self.math_panel, self.math_note, self.math_backdrop, self.question]
                if o is not None
            ]
            if isinstance(c, PolynomialDifferenceQuotient) and self.step_labels:
                old.extend(self.step_labels)
                ids = {id(o) for o in self.step_labels}
                self.step_objects = [o for o in self.step_objects if id(o) not in ids]
                self.step_labels = []
            note_obj = None
            if note:
                note_obj = (
                    MathTex(note, font_size=48, color=muted)
                    if "\\ne" in note
                    else text(note, 40, 28, color=muted)
                )
                note_obj.set_z_index(3)
            content = [new, *([note_obj] if note_obj is not None else [])]
            footer_center = -1.30
            if not centered:
                baselines = [
                    float(label.get_bottom()[1])
                    for axis in [self.axes.x_axis, self.axes.y_axis]
                    for label in axis.numbers
                ]
                baselines.extend(float(label.get_bottom()[1]) for label in self.step_labels)
                top, bottom = min(baselines) - 0.14, -2.25
                available = top - bottom - (note_obj.height + 0.18 if note_obj is not None else 0)
                if new.height > available:
                    factor = available / new.height
                    if factor <= 0 or new.font_size * factor < 48:
                        raise ReelError(
                            "flow_math_density",
                            "Math and its domain note need more space at the readable font floor",
                            4,
                        )
                    new.scale(factor)
                footer_center = (top + bottom) / 2
            panel = VGroup(*content).arrange(np.array([0, -1, 0]), buff=0.18)
            panel.move_to([center, 1.2 if centered else footer_center, 0])
            track(new, "animated_math")
            layouts[-1].update(claim_id=cid, claim_ids=chain_claims, phase=kind)
            if note_obj is not None:
                track(note_obj, "domain_note")
            self.math_panel, self.math_note = new, note_obj
            self.math_backdrop = self.question = None
            animations = [replace_text(old, content)]
            if kind in {"substitute", "result"} and self.axes:
                target_eval = (
                    c
                    if isinstance(c, Evaluation)
                    else next(
                        (
                            row
                            for row in evaluations
                            if row.claim_id == cid.replace(".limit", ".eval")
                        ),
                        None,
                    )
                )
                if target_eval and target_eval.substitutions:
                    ref = next(iter(target_eval.substitutions.values()))
                    matches = next(
                        (
                            r
                            for row in evaluations
                            for r in row.substitutions.values()
                            if expression(table[r]) == expression(table[ref])
                        ),
                        None,
                    )
                    if matches:
                        animations += self.set_point(matches)
                        if derivative:
                            line = self.line_at(
                                at_value(matches),
                                numerical(table["fx"], at_value(matches)),
                                self.slope_at(matches),
                            )
                            animations.append(
                                ReplacementTransform(self.local_line, line)
                                if self.local_line
                                else Create(line)
                            )
                            self.local_line = line
            return animations

        def dispatch(self, event):
            action = event["action"]
            target = event.get("target_ref")
            if action == "average_rate":
                quotient = claims[target]
                return [
                    *self.dispatch({"action": "secant", "target_ref": quotient.at_ref}),
                    *self.dispatch(
                        {"action": "horizontal_step", "target_ref": target, "show_label": False}
                    ),
                    *self.dispatch(
                        {"action": "vertical_change", "target_ref": target, "show_label": False}
                    ),
                    *self.math_for(target, "average_rate"),
                ]
            if action == "header":
                return self.header_for(event)
            if action == "trace":
                animations = self.ensure_graph()
                formula = MathTex(
                    rf"f(x)={latex_node(table[lesson.extensions['visual_math']['normal_function']['expression_ref']])}",
                    font_size=62,
                    color=ink,
                ).move_to([center, -1.25, 0])
                track(formula, "function_definition")
                self.math_panel = formula
                return [*animations, Write(formula)]
            if action == "point":
                return [*self.ensure_graph(), *self.set_point(target)]
            if action == "points":
                animations = self.ensure_graph()
                refs = pair(event.get("prefix", "worked"))
                points = [self.axes.c2p(at_value(ref), numerical(table["fx"], at_value(ref))) for ref in refs]
                point_labels = []
                for ref, p in zip(refs, points, strict=True):
                    dot = Dot(p, color=ink, radius=0.075)
                    c = point_eval(ref)
                    label = MathTex(
                        rf"({latex_node(table[ref])},{latex_node(table[c.expected_ref])})",
                        font_size=58,
                        color=blue,
                    )
                    self.place_point_label(label, p, points, point_labels)
                    point_labels.append(label)
                    track(label, "secant_point")
                    self.active_points.extend([dot, label])
                    animations += [FadeIn(dot), FadeIn(label)]
                line = Line(*points, color=yellow, stroke_width=4)
                self.local_line = line
                return [*animations, Create(line)]
            if action in {"run", "rise"}:
                refs = pair()
                a, b = map(at_value, refs)
                ya, yb = numerical(table["fx"], a), numerical(table["fx"], b)
                line = (
                    segment(self.axes.c2p(a, ya), self.axes.c2p(b, ya), blue)
                    if action == "run"
                    else segment(self.axes.c2p(b, ya), self.axes.c2p(b, yb), color=yellow)
                )
                c = claims[target]
                color = blue if action == "run" else yellow
                label = (
                    VGroup(
                        text("Across:" if action == "run" else "Up:", 36, color=color),
                        MathTex(latex_node(table[c.rhs_ref]), font_size=58, color=color),
                    )
                    .arrange(np.array([1, 0, 0]), buff=0.18)
                    .move_to([-2.05 if action == "run" else 1.2, -0.30, 0])
                )
                track(VGroup(line, label), action)
                self.step_objects.extend([line, label])
                self.step_labels.append(label)
                return [Create(line), Write(label)]
            if action == "secant":
                animations = self.ensure_graph()
                x = at_value(target)
                y = numerical(table["fx"], x)
                buddy_record = lesson.extensions.get("visual_math", {}).get("secant")
                buddy = (
                    at_value(buddy_record["buddy_ref"])
                    if buddy_record
                    else x - 1
                    if x - 1 >= self.xmin
                    else x + 1
                )
                self.anchor_x, self.anchor_y, self.buddy_x = x, y, buddy
                slope = (numerical(table["fx"], buddy) - y) / (buddy - x)
                self.local_line = self.line_at(x, y, slope)
                self.companion = Dot(
                    self.axes.c2p(buddy, numerical(table["fx"], buddy)), color=yellow, radius=0.065
                )
                return [
                    *animations,
                    Create(self.local_line),
                    FadeIn(self.companion),
                    self.legend_for("Average climb"),
                ]
            if action in {"horizontal_step", "vertical_change"}:
                if self.local_line is None:
                    raise ReelError(
                        "flow_sequence", "Connect two points before measuring changes", 4
                    )
                left, right = sorted([self.anchor_x, self.buddy_x])
                yl, yr = numerical(table["fx"], left), numerical(table["fx"], right)
                horizontal = action == "horizontal_step"
                line = (
                    segment(
                        self.axes.c2p(left, yl),
                        self.axes.c2p(right, yl),
                        color=blue,
                    )
                    if horizontal
                    else segment(
                        self.axes.c2p(right, yl),
                        self.axes.c2p(right, yr),
                        color=yellow,
                    )
                )
                label = text(
                    "Across: h" if horizontal else "Up change",
                    36,
                    14,
                    color=blue if horizontal else yellow,
                ).move_to([-2.05 if horizontal else 1.2, -0.30, 0])
                if not event.get("show_label", True):
                    track(line, action)
                    self.step_objects.append(line)
                    return [Create(line)]
                track(VGroup(line, label), action)
                self.step_objects.extend([line, label])
                self.step_labels.append(label)
                return [Create(line), FadeIn(label)]
            if action == "approach":
                clearing = [FadeOut(obj) for obj in self.step_objects]
                self.step_objects = []
                self.step_labels = []
                if self.math_backdrop is not None:
                    clearing.append(FadeOut(self.math_backdrop))
                    self.math_backdrop = None
                    if self.math_panel is not None:
                        clearing.append(FadeOut(self.math_panel))
                        self.math_panel = None
                    if self.math_note is not None:
                        clearing.append(FadeOut(self.math_note))
                        self.math_note = None
                qmeta = (
                    lesson.extensions.get("visual_math", {})
                    .get("quotient_steps", {})
                    .get("worked.quotient")
                )
                if qmeta:
                    rate = MathTex(
                        latex_node(table[qmeta["rate"]["expression_ref"]]),
                        font_size=62,
                        color=yellow,
                    ).move_to([center, -1.7, 0])
                    label = text("Average slope", 34, 24).move_to([center, -0.95, 0])
                    track(rate, "moving_rate")
                    track(label, "rate_label")
                    old = [o for o in [self.math_panel, self.math_note] if o is not None]
                    self.math_panel, self.math_note = rate, label
                    clearing.append(replace_text(old, [rate, label]))
                if derivative:
                    if self.local_line is None or self.companion is None:
                        raise ReelError(
                            "flow_sequence", "A secant must precede its approach animation", 4
                        )
                    a, y, b = self.anchor_x, self.anchor_y, self.buddy_x
                    exact = self.slope_at(target)
                    group = VGroup(self.local_line, self.companion)

                    def update(mob, alpha):
                        moving = a + (b - a) * (1 - alpha)
                        slope = (
                            (numerical(table["fx"], moving) - y) / (moving - a)
                            if abs(moving - a) > 1e-4
                            else exact
                        )
                        mob[0].become(self.line_at(a, y, slope))
                        mob[1].move_to(
                            self.axes.c2p(moving, numerical(table["fx"], moving))
                        ).set_opacity(1 - alpha)

                    return [
                        *clearing,
                        UpdateFromAlphaFunc(group, update),
                        self.legend_for("Toward tangent"),
                    ]
                x = at_value(target)
                if self.point is None:
                    self.point = Dot(
                        self.axes.c2p(x, numerical(table["fx"], x)), color=ink, radius=0.075
                    )
                    self.add(self.point)
                starts = [max(self.xmin, x - 0.8), min(self.xmax, x + 0.8)]
                self.companion = VGroup(*[
                    Dot(self.axes.c2p(start, numerical(table["fx"], start)), color=color, radius=0.075)
                    for start, color in zip(starts, [blue, yellow], strict=True)
                ])
                self.add(self.companion)

                def update_points(group, alpha):
                    for dot, start in zip(group, starts, strict=True):
                        moving = start + (x - start) * alpha
                        dot.move_to(self.axes.c2p(moving, numerical(table["fx"], moving)))
                        dot.set_opacity(1 - alpha)

                return [*clearing, UpdateFromAlphaFunc(self.companion, update_points)]
            if action == "derivative_value":
                if (
                    getattr(self, "limit_chain_target", None) == target
                    and self.math_panel is not None
                ):
                    return [
                        Indicate(self.math_panel[0], color=yellow, scale_factor=1.08),
                        self.legend_for("Local slope"),
                    ]
                return [*self.math_for(target, "result"), self.legend_for("Local slope")]
            if action in {
                "formula",
                "substitute",
                "calculate",
                "result",
                "transform",
                "quotient_step",
                "quotient_divide",
                "quotient_simplify",
            }:
                animations = self.math_for(target, action, event.get("step_index"))
                if derivative and action == "formula" and isinstance(claims[target], Derivative):
                    animations.append(self.legend_for("Local slope"))
                return animations
            if action == "nonzero":
                if self.math_note is None:
                    return []
                return [Indicate(self.math_note, color=yellow, scale_factor=1.12)]
            if action == "question":
                # Clear the old answer before using the footer for the exact
                # spoken question. A card over the graph obscures its givens.
                old = [
                    o
                    for o in [
                        self.math_panel,
                        self.math_note,
                        self.math_backdrop,
                        self.question,
                        self.point_label,
                        self.local_line,
                        self.companion,
                        self.legend,
                        *self.step_objects,
                        *self.active_points,
                    ]
                    if o is not None
                ]
                self.math_panel = self.math_note = self.math_backdrop = None
                self.question = self.point_label = self.local_line = None
                self.companion = self.legend = None
                self.step_objects, self.active_points = [], []
                self.step_labels = []
                beat = next(
                    b for s in storyboard.scenes for b in s.beats if b.beat_id == event["beat_id"]
                )
                question = track(
                    text(beat.text, 40, 30).move_to([center, -1.25 if self.axes else 1.2, 0]),
                    "checkpoint",
                )
                graph = []
                if self.axes is not None:
                    if "checkpoint.slope" in claims and isinstance(
                        claims["checkpoint.slope"], Equality
                    ):
                        graph = self.dispatch({"action": "points", "prefix": "checkpoint"})
                    else:
                        cp = next(
                            (c for c in evaluations if c.claim_id.startswith("checkpoint.")), None
                        )
                        if cp is not None:
                            graph = self.set_point(
                                next(iter(cp.substitutions.values())),
                                show_label=derivative is not None,
                            )
                self.question = question
                stages = [AnimationGroup(*[FadeOut(o) for o in old], run_time=0.25)] if old else []
                stages.append(AnimationGroup(FadeIn(question), *graph, run_time=0.65))
                return [Succession(*stages)]
            if action == "highlight":
                return (
                    [Indicate(self.math_panel[-1], color=yellow, scale_factor=1.1)]
                    if self.math_panel
                    else []
                )
            raise ReelError("flow_action", "Unknown trusted narrative action", 4)

    return FlowScene
