"""Trusted equal-factor diagram; no model-provided layout or TeX."""

import textwrap
from pathlib import Path

from .errors import ReelError
from .io import write_json
from .layout_checks import check_text_boxes, visible_text_boxes
from .power_rule import check_proof
from .symbolic import expression, latex_node


def scene_class(lesson, storyboard, request):
    import sympy as sp
    from manim import (
        AnimationGroup,
        FadeIn,
        FadeOut,
        MathTex,
        Rectangle,
        Scene,
        Succession,
        SurroundingRectangle,
        Text,
        VGroup,
        Wait,
    )

    n, coefficient = check_proof(lesson)
    table = lesson.expression_table
    claims = {c.claim_id: c for c in lesson.claims}
    ink, blue, yellow = "#F5F2E9", "#74C6E7", "#FFC76D"
    center = -0.45
    layouts, roles = [], {}

    def tex(ref):
        return sp.latex(expression(table[ref]))

    def fit(obj):
        if obj.width > 6.6:
            obj.scale_to_fit_width(6.6)
        if any(isinstance(part, MathTex) and part.font_size < 48 for part in obj.get_family()):
            raise ReelError(
                "power_math_density",
                "Power-rule equation needs a smaller lesson at readable size",
                4,
            )
        return obj

    class PowerScene(Scene):
        def track(self, obj, role, refs=()):
            obj = fit(obj)
            box = [
                float((obj.get_left()[0] + 4.5) * 120),
                float((8 - obj.get_top()[1]) * 120),
                float((obj.get_right()[0] + 4.5) * 120),
                float((8 - obj.get_bottom()[1]) * 120),
            ]
            check_text_boxes([{"slot": role, "bbox_final_px": box}])
            roles[id(obj)] = role
            layouts.append(
                {
                    "scene_id": self.scene_id,
                    "role": role,
                    "bbox_final_px": box,
                    "claim_ids": list(refs),
                }
            )
            if role in {"nonzero_step", "change_per_step"}:
                layouts[-1]["domain_refs"] = ["power.step"]
            return obj

        def words(self, value, y, role="explanation"):
            for width in range(27, 0, -1):
                obj = Text(
                    "\n".join(textwrap.wrap(value, width, break_long_words=False)),
                    font="Avenir Next",
                    font_size=40,
                    color=ink,
                    line_spacing=0.25,
                )
                if obj.width <= 6.6:
                    return self.track(obj.move_to([center, y, 0]), role)
            raise ReelError("power_text_density", "Power-rule text cannot fit at readable size", 4)

        def math(self, value, y, role="proof_math", refs=(), color=ink):
            obj = fit(MathTex(value, font_size=62, color=color))
            return self.track(obj.move_to([center, y, 0]), role, refs)

        def replace(self, old, new):
            stages = []
            if old:
                stages.append(AnimationGroup(*[FadeOut(o) for o in old], run_time=0.25))
            if new:
                stages.append(AnimationGroup(*[FadeIn(o) for o in new], run_time=0.65))
            return Succession(*stages) if stages else Wait(0.01)

        def body_for(self, new):
            animation = self.replace(self.body, new)
            self.body = new
            return [animation]

        def factors_for(self):
            prefix = sp.latex(sp.Rational(coefficient)) + r"\cdot" if coefficient != 1 else ""
            self.factor_cells = [
                MathTex(
                    (prefix if j == 0 else r"\cdot") + r"(x+h)",
                    font_size=60,
                    color=ink,
                )
                for j in range(n)
            ]
            rows = [
                fit(VGroup(*self.factor_cells[j : j + 2]).arrange(buff=0.12))
                for j in range(0, n, 2)
            ]
            factors = VGroup(*rows).arrange([0, -1, 0], buff=0.2)
            factors.move_to([center, 2.7, 0])
            for cell in self.factor_cells:
                self.track(
                    cell, "shifted_factor", ["power.shifted_factorization", "power.expansion"]
                )
            self.factors = self.track(
                factors,
                "shifted_factors",
                ["power.shifted_factorization", "power.expansion"],
            )
            return self.factors

        def dispatch(self, event):
            action, ref = event["action"], event.get("target_ref")
            if action == "header":
                scene = next(s for s in storyboard.scenes if s.scene_id == self.scene_id)
                heading = self.words(scene.heading, 5.55, "heading")
                old = [self.header] if self.header is not None else []
                self.header = heading
                return [self.replace(old, [heading])]
            if ref == "power.factorization":
                function = self.math(r"f(x)=" + tex("fx"), 3.8, refs=[ref])
                if action == "formula":
                    return self.body_for([function])
                factors = r"\cdot ".join(
                    [sp.latex(sp.Rational(coefficient))] * (coefficient != 1) + ["x"] * n
                )
                return self.body_for(
                    [
                        function,
                        self.math(factors, 2.25, "equal_factors", [ref]),
                        self.words(f"{n} equal position factors", 0.6),
                    ]
                )
            if ref == "power.single_factor":
                j = event["step_index"]
                pieces = [sp.latex(sp.Rational(coefficient))] if coefficient != 1 else []
                pieces += ["h", *(["x"] * (n - 1))]
                unit = self.math(
                    r"\cdot ".join(pieces) + "=" + tex("power.first"),
                    0.8,
                    "one_factor_contribution",
                    [ref, "power.unit_factorization"],
                    yellow,
                )
                first = tex("power.first")
                total = first + "".join(
                    ("" if first.startswith("-") else "+") + first for _ in range(j)
                )
                accumulated = self.math(
                    total, -0.6, "accumulated_contributions", [ref, "power.contributions"], blue
                )
                if j == 0:
                    parent = self.factors_for()
                    box = SurroundingRectangle(self.factor_cells[j], color=yellow, buff=0.08)
                    new = [parent, unit, accumulated, box]
                    self.contribution_slots = [unit, accumulated, box]
                    return self.body_for(new)
                box = SurroundingRectangle(self.factor_cells[j], color=yellow, buff=0.08)
                new = [unit, accumulated, box]
                animation = self.replace(self.contribution_slots, new)
                self.body = [self.factors, *new]
                self.contribution_slots = new
                return [animation]
            if ref == "power.shifted_factorization":
                parent = self.factors_for()
                return self.body_for(
                    [
                        self.words("Every factor gains the same step", 4.2),
                        parent,
                        self.math(r"h=\text{tiny step}", 0.8, "step_meaning", [ref]),
                    ]
                )
            if ref == "power.contributions":
                return self.body_for(
                    [
                        self.words(f"{n} places to choose one step", 3.8),
                        self.math(tex("power.leading"), 2.1, refs=[ref], color=yellow),
                        self.words(f"The other {n - 1} position factors remain", 0.3),
                    ]
                )
            if ref == "power.expansion":
                equation = (
                    r"\begin{aligned}\Delta y&="
                    + tex("power.leading")
                    + r"\\&+"
                    + tex("power.extra")
                    + r"\end{aligned}"
                )
                return self.body_for(
                    [
                        self.words("The complete height change", 4.0),
                        self.math(equation, 2.15, refs=[ref]),
                        self.words("Extra terms contain more step factors", -0.55),
                    ]
                )
            if action == "nonzero":
                note = self.math(r"h\ne0", -1.7, "nonzero_step", ["power.factor_step"], blue)
                self.body.append(note)
                return [FadeIn(note)]
            if action == "quotient_simplify":
                self.rate = self.math(
                    tex("power.rate_leading") + "+" + tex("power.rate_extra"),
                    2.3,
                    "change_per_step",
                    ["power.expansion", "power.factor_step"],
                    yellow,
                )
                return self.body_for(
                    [
                        self.words("Height change per step", 4.0),
                        self.rate,
                        self.words("Extra part still contains a step", 0.5),
                        self.math(r"h\ne0", -1.3, "nonzero_step", ["power.factor_step"], blue),
                    ]
                )
            if ref == "power.limit":
                return self.body_for(
                    [
                        self.words("The extra step terms vanish", 4.0),
                        self.math(tex("df"), 2.3, "surviving_rate", [ref], yellow),
                        self.math(r"h\longrightarrow0", 0.5, "shrinking_step", [ref], blue),
                    ]
                )
            if ref == "derivative":
                return self.body_for(
                    [
                        self.words("The derivative rule", 4.0),
                        self.math(
                            r"f'(x)=" + tex("df"), 2.5, refs=[ref, "power.limit"], color=yellow
                        ),
                    ]
                )
            if action == "question":
                beat = next(
                    b
                    for scene in storyboard.scenes
                    for b in scene.beats
                    if b.beat_id == event["beat_id"]
                )
                return self.body_for(
                    [
                        self.math(r"f(x)=" + tex("fx"), 4.0, refs=["power.factorization"]),
                        self.words(beat.text, 1.7, "question"),
                    ]
                )
            claim = claims[ref]
            at_ref = next(iter(claim.substitutions.values()))
            if action == "substitute":
                source = lesson.extensions["visual_math"]["substitutions"][ref]["expression_ref"]
                value = latex_node(table[source])
            else:
                value = tex(claim.expected_ref)
            return self.body_for(
                [
                    self.words("Use the same derivative rule", 4.0),
                    self.math(r"f'(" + tex(at_ref) + ")=" + value, 2.3, refs=[ref], color=yellow),
                ]
            )

        def construct(self):
            self.camera.background_color = "#111822"
            self.body, self.header, self.snapshots = [], None, []
            self.scene_id = "s1"
            rail = Rectangle(
                width=6.5, height=0.025, fill_color="#36404E", fill_opacity=1, stroke_width=0
            ).move_to([center, 4.85, 0])
            self.add(rail)
            events = list(request["timeline"]["events"])
            for timing in request["timeline"]["scenes"]:
                events.append(
                    {
                        "start_frame": timing["start_frame"],
                        "scene_id": timing["scene_id"],
                        "action": "header",
                    }
                )
            events.sort(key=lambda e: (e["start_frame"], e["action"] != "header"))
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
                end = (
                    batches[i + 1][0]
                    if i + 1 < len(batches)
                    else request["timeline"]["total_frames"]
                )
                frames = min(max(1, end - start), 36)
                animations = []
                for event in batch:
                    self.scene_id = event["scene_id"]
                    animations.extend(self.dispatch(event))
                self.play(*animations, run_time=frames / 30)
                clock = start + frames
                boxes = visible_text_boxes(self.mobjects, (Text, MathTex), roles)
                self.snapshots.append(
                    {
                        "frame": clock,
                        "scene_id": self.scene_id,
                        "text": boxes,
                        **check_text_boxes(boxes),
                    }
                )
            if clock < request["timeline"]["total_frames"]:
                self.wait((request["timeline"]["total_frames"] - clock) / 30)
            write_json(
                Path(request["layout_output"]),
                {
                    "mode": "equal_factor_power_rule",
                    "passed": True,
                    "width": request["width"],
                    "height": request["height"],
                    "objects": layouts,
                    "visible_text_snapshots": self.snapshots,
                    "text_collision_pairs_checked": sum(s["pairs_checked"] for s in self.snapshots),
                    "events": len(request["timeline"]["events"]),
                    "alignment": request["timeline"]["alignment"],
                    "transition_policy": "Replace old text before new text; retain parent factors while highlighting successive contributions.",
                    "limitations": "Settled text boxes and bound identities do not prove every transitional frame or human understanding.",
                },
            )

    return PowerScene
