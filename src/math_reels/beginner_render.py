"""Meaning-first derivative diagram with distinct graph/measurement/text regions.

Only fixed trusted actions and independently verified finite quantities enter
this template. No model-selected layout, code, raw TeX or executable callbacks.
"""

import math
import textwrap
from pathlib import Path

from .beginner_story import number_text
from .errors import ReelError
from .io import write_json
from .layout_checks import check_text_boxes
from .symbolic import latex_node, numerical
from .visual_math import ground


def scene_class(lesson, storyboard, request):
    import numpy as np
    from manim import (
        AnimationGroup,
        Axes,
        Create,
        Dot,
        FadeIn,
        FadeOut,
        Line,
        MathTex,
        Rectangle,
        Scene,
        Succession,
        Text,
        UpdateFromAlphaFunc,
        VGroup,
        Wait,
    )

    ink, muted, blue, yellow = "#F5F2E9", "#B9BEC9", "#74C6E7", "#FFC76D"
    center = -0.45
    table = lesson.expression_table
    claims = {c.claim_id: c for c in lesson.claims}
    samples = lesson.extensions["visual_math"]["measurements"]

    def position(prefix):
        c = claims[prefix + ".eval"]
        return float(ground(table[next(iter(c.substitutions.values()))]))

    def numeral(ref, size=58, color=ink):
        node = table[ref]
        rendered = number_text(node)
        return MathTex(
            latex_node(node) if "/" in rendered else rendered, font_size=size, color=color
        )

    def words(value, size=38, width=31, color=ink):
        obj = Text(
            "\n".join(textwrap.wrap(value, width, break_long_words=False)),
            font="Avenir Next",
            font_size=size,
            color=color,
            line_spacing=1.0,
        )
        if obj.width > 6.8:
            raise ReelError(
                "beginner_text_density", "Text needs a shorter sentence, not a smaller font", 4
            )
        return obj

    def faded(old, new):
        groups = []
        if old:
            groups.append(AnimationGroup(*[FadeOut(o) for o in old], run_time=0.25))
        if new:
            groups.append(AnimationGroup(*[FadeIn(o) for o in new], run_time=0.45))
        return Succession(*groups) if groups else Wait(0.01)

    class BeginnerScene(Scene):
        def construct(self):
            self.camera.background_color = "#111822"
            self.visible = {}
            self.records = []
            self.snapshots = []
            self.scene_id = "s1"
            self.footer = {}
            self.axes = None
            self.point = self.companion = self.line = None
            self.run_line = self.rise_line = None
            self.anchor = position("worked")
            self.sample_index = 0
            self.current_value_ref = None
            self.header = None
            rail = Rectangle(
                width=6.7, height=0.025, fill_color="#36404E", fill_opacity=1, stroke_width=0
            ).move_to([center, 4.7, 0])
            self.add(rail)
            events = []
            for scene in storyboard.scenes:
                timing = next(
                    s for s in request["timeline"]["scenes"] if s["scene_id"] == scene.scene_id
                )
                events.append(
                    {
                        "start_frame": timing["start_frame"],
                        "action": "header",
                        "scene_id": scene.scene_id,
                    }
                )
            events += request["timeline"]["events"]
            events.sort(key=lambda e: (e["start_frame"], 0 if e["action"] == "header" else 1))
            batches = []
            for event in events:
                if batches and batches[-1][0] == event["start_frame"]:
                    batches[-1][1].append(event)
                else:
                    batches.append((event["start_frame"], [event]))
            clock = 0
            for i, (start, batch) in enumerate(batches):
                if start > clock:
                    self.wait((start - clock) / 30)
                    clock = start
                end = (
                    batches[i + 1][0]
                    if i + 1 < len(batches)
                    else request["timeline"]["total_frames"]
                )
                frames = min(
                    max(1, end - start), 90 if any(e["action"] == "approach" for e in batch) else 36
                )
                actions = []
                for event in batch:
                    self.scene_id = event["scene_id"]
                    actions.extend(self.dispatch(event))
                if actions:
                    self.play(*actions, run_time=frames / 30)
                else:
                    self.wait(frames / 30)
                clock += frames
                result = check_text_boxes(list(self.visible.values()))
                self.snapshots.append(
                    {
                        "frame": clock,
                        "scene_id": self.scene_id,
                        "text": list(self.visible.values()),
                        **result,
                    }
                )
            if clock < request["timeline"]["total_frames"]:
                self.wait((request["timeline"]["total_frames"] - clock) / 30)
            if clock > request["timeline"]["total_frames"]:
                raise ReelError("beginner_timing", "Visuals exceeded measured narration", 4)
            write_json(
                Path(request["layout_output"]),
                {
                    "objects": self.records,
                    "width": request["width"],
                    "height": request["height"],
                    "passed": True,
                    "mode": "concrete_beginner_diagram",
                    "events": len(request["timeline"]["events"]),
                    "alignment": request["timeline"]["alignment"],
                    "visible_text_snapshots": self.snapshots,
                    "text_collision_pairs_checked": sum(s["pairs_checked"] for s in self.snapshots),
                    "transition_policy": "old text fades out before replacement text enters the same region",
                    "limitations": "Checks cover co-visible text/math boxes and fixed fade transitions; graph vectors intentionally intersect. Human readability review remains required.",
                },
            )

        def reserve(self, slot, obj, claim_ids=()):
            box = [
                float((obj.get_left()[0] + 4.5) * 120),
                float((8 - obj.get_top()[1]) * 120),
                float((obj.get_right()[0] + 4.5) * 120),
                float((8 - obj.get_bottom()[1]) * 120),
            ]
            item = {
                "slot": slot,
                "role": slot,
                "bbox_final_px": box,
                "scene_id": self.scene_id,
                "claim_ids": list(claim_ids),
            }
            self.visible[slot] = item
            check_text_boxes(list(self.visible.values()))
            self.records.append(item)
            return obj

        def replace_footer(self, items):
            old = list(self.footer.values())
            for slot in self.footer:
                self.visible.pop(slot, None)
            self.footer = {}
            for slot, obj, refs in items:
                self.footer[slot] = self.reserve(slot, obj, refs)
            return faded(old, list(self.footer.values()))

        def graph(self):
            if self.axes is not None:
                return []
            values = [position("worked"), position("checkpoint"), position("worked") + 1]
            xmin, xmax = max(-10, math.floor(min(values)) - 1), min(10, math.ceil(max(values)) + 1)
            ys = [numerical(table["fx"], x) for x in np.linspace(xmin, xmax, 128)]
            if not all(math.isfinite(y) and abs(y) < 1e6 for y in ys):
                raise ReelError("beginner_plot", "Graph exceeds drawing bounds", 4)
            self.low, self.high = min(0, math.floor(min(ys))), max(1, math.ceil(max(ys)))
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
            ).move_to([-0.30, 2.25, 0])
            curve = self.axes.plot(
                lambda x: numerical(table["fx"], x),
                x_range=[xmin, xmax, (xmax - xmin) / 256],
                color=blue,
                stroke_width=5,
                use_smoothing=False,
            )
            for axis_name, axis in [("x", self.axes.x_axis), ("y", self.axes.y_axis)]:
                for i, label in enumerate(axis.numbers):
                    self.reserve(f"axis.{axis_name}.{i}", label)
            return [FadeIn(self.axes), Create(curve)]

        def line_at(self, x, slope):
            y = numerical(table["fx"], x)
            a, b = max(self.xmin, x - 1.1), min(self.xmax, x + 1.1)
            if slope:
                bounds = sorted([x + (self.low - y) / slope, x + (self.high - y) / slope])
                a, b = max(a, bounds[0]), min(b, bounds[1])
            return Line(
                self.axes.c2p(a, y + slope * (a - x)),
                self.axes.c2p(b, y + slope * (b - x)),
                color=yellow,
                stroke_width=5,
            )

        def measurement_items(self, sample, include_equation=True):
            items = [
                ("across.label", words("ACROSS", 40, color=blue).move_to([-2.15, -0.375, 0]), []),
                ("across.value", numeral(sample["across_ref"]).move_to([-2.15, -1.0, 0]), []),
                ("up.label", words("UP / DOWN", 40, color=yellow).move_to([1.25, -0.375, 0]), []),
                (
                    "up.value",
                    numeral(sample["up_ref"]).move_to([1.25, -1.0, 0]),
                    sample["claim_ids"],
                ),
            ]
            if include_equation:
                eq = MathTex(
                    number_text(table[sample["up_ref"]]),
                    r"\div",
                    number_text(table[sample["across_ref"]]),
                    "=",
                    number_text(table[sample["rate_ref"]]),
                    font_size=56,
                    color=ink,
                ).move_to([center, -1.8, 0])
                items.append(
                    ("measurement.equation", eq, sample["claim_ids"] + ["worked.quotient"])
                )
            return items

        def rise_at(self, x, y, h, up):
            start, end = self.axes.c2p(x + h, y), self.axes.c2p(x + h, up)
            if np.linalg.norm(end - start) < 1e-9:
                return Dot(start, color=yellow, radius=0.035)
            return Line(start, end, color=yellow, stroke_width=6)

        def dispatch(self, event):
            action, target = event["action"], event.get("target_ref")
            if action == "header":
                scene = next(s for s in storyboard.scenes if s.scene_id == self.scene_id)
                self.visible.pop("heading", None)
                new = self.reserve("heading", words(scene.heading, 40).move_to([center, 5.35, 0]))
                animation = faded([self.header] if self.header else [], [new])
                self.header = new
                # The question action owns its footer replacement. Clearing it
                # here would schedule old FadeOut and new FadeIn concurrently
                # when header/question share the same frame.
                return [animation]
            if action == "trace":
                normal = lesson.extensions["visual_math"]["normal_function"]["expression_ref"]
                formula = MathTex(
                    r"f(x)=" + latex_node(table[normal]), font_size=54, color=ink
                ).move_to([center, -1.6, 0])
                return [*self.graph(), self.replace_footer([("function", formula, [])])]
            if action == "point":
                point = claims["worked.eval"]
                x = float(ground(table[target]))
                y = numerical(table["fx"], x)
                self.point = Dot(self.axes.c2p(x, y), color=ink, radius=0.085)
                badge = words(
                    "Here: "
                    + number_text(table[target])
                    + " across, "
                    + number_text(table[point.expected_ref])
                    + " up",
                    36,
                ).move_to([center, -0.7, 0])
                self.footer["point.badge"] = self.reserve("point.badge", badge, [point.claim_id])
                return [FadeIn(self.point), FadeIn(badge)]
            if action == "secant":
                sample = samples[0]
                x = self.anchor
                h = float(ground(table[sample["across_ref"]]))
                y = numerical(table["fx"], x)
                self.companion = Dot(
                    self.axes.c2p(x + h, numerical(table["fx"], x + h)), color=yellow, radius=0.075
                )
                self.line = self.line_at(x, float(ground(table[sample["rate_ref"]])))
                return [self.replace_footer([]), Create(self.line), FadeIn(self.companion)]
            if action in {"horizontal_step", "vertical_change"}:
                x = self.anchor
                h = float(ground(table[samples[0]["across_ref"]]))
                y = numerical(table["fx"], x)
                if action == "horizontal_step":
                    self.run_line = Line(
                        self.axes.c2p(x, y), self.axes.c2p(x + h, y), color=blue, stroke_width=6
                    )
                    items = self.measurement_items(samples[0], False)[:2]
                    return [Create(self.run_line), self.replace_footer(items)]
                self.rise_line = self.rise_at(x, y, h, numerical(table["fx"], x + h))
                return [
                    Create(self.rise_line),
                    self.replace_footer(self.measurement_items(samples[0], False)),
                ]
            if action == "average_rate":
                return [self.replace_footer(self.measurement_items(samples[0]))]
            if action == "approach":
                first, last = samples
                x = self.anchor
                y = numerical(table["fx"], x)
                h0, h1 = [float(ground(table[s["across_ref"]])) for s in [first, last]]
                bundle = VGroup(self.line, self.companion, self.run_line, self.rise_line)

                def update(group, alpha):
                    h = h0 + (h1 - h0) * alpha
                    up = numerical(table["fx"], x + h)
                    group[0].become(self.line_at(x, (up - y) / h))
                    group[1].move_to(self.axes.c2p(x + h, up))
                    group[2].put_start_and_end_on(self.axes.c2p(x, y), self.axes.c2p(x + h, y))
                    group[3].become(self.rise_at(x, y, h, up))

                old = list(self.footer.values())
                for slot in self.footer:
                    self.visible.pop(slot, None)
                self.footer = {}
                for slot, obj, refs in self.measurement_items(last):
                    self.footer[slot] = self.reserve(slot, obj, refs)
                return [
                    Succession(
                        AnimationGroup(*[FadeOut(o) for o in old], run_time=0.2),
                        UpdateFromAlphaFunc(bundle, update, run_time=2),
                        AnimationGroup(*[FadeIn(o) for o in self.footer.values()], run_time=0.5),
                    )
                ]
            if action == "result":
                c = claims[target]
                prefix = "checkpoint" if target.startswith("checkpoint") else "worked"
                x = position(prefix)
                y = numerical(table["fx"], x)
                slope = float(ground(table[c.expected_ref]))
                new_line = self.line_at(x, slope)
                old_vectors = [
                    o
                    for o in [self.line, self.companion, self.run_line, self.rise_line]
                    if o is not None
                ]
                self.line, self.companion, self.run_line, self.rise_line = (
                    new_line,
                    None,
                    None,
                    None,
                )
                self.anchor = x
                self.current_value_ref = c.expected_ref
                label = words("Steepness right here", 36).move_to([center, -0.7, 0])
                value = numeral(c.expected_ref, 82, yellow).move_to([center, -1.65, 0])
                return [
                    faded(old_vectors, [new_line]),
                    self.point.animate.move_to(self.axes.c2p(x, y)),
                    self.replace_footer(
                        [("result.label", label, [target]), ("result.value", value, [target])]
                    ),
                ]
            if action == "derivative_value":
                c = claims[target]
                if ground(table[c.expected_ref]) != ground(table[self.current_value_ref]):
                    raise ReelError(
                        "beginner_derivative_binding",
                        "Named derivative disagrees with the displayed steepness",
                        4,
                    )
                value = numeral(c.expected_ref, 82, yellow).move_to([center, -1.65, 0])
                label = words("Derivative = steepness here", 34).move_to([center, -0.7, 0])
                return [
                    self.replace_footer(
                        [("result.label", label, [target]), ("result.value", value, [target])]
                    )
                ]
            if action == "question":
                beat = next(
                    b for s in storyboard.scenes for b in s.beats if b.beat_id == event["beat_id"]
                )
                x = position("checkpoint")
                y = numerical(table["fx"], x)
                question = words(beat.text, 36, 30).move_to([center, -1.0, 0])
                old_vectors = [
                    o
                    for o in [self.line, self.companion, self.run_line, self.rise_line]
                    if o is not None
                ]
                self.line = self.companion = self.run_line = self.rise_line = None
                return [
                    *[FadeOut(o) for o in old_vectors],
                    self.point.animate.move_to(self.axes.c2p(x, y)),
                    self.replace_footer([("question", question, [])]),
                ]
            raise ReelError(
                "beginner_action", "Unsupported action in the concrete derivative template", 4
            )

    return BeginnerScene
