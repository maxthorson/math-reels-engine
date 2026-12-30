"""Trusted discovery sequence; the local writer authors only connected speech."""

from copy import deepcopy

from pydantic import TypeAdapter

from .contracts import (
    Add,
    Derivative,
    Equality,
    Evaluation,
    Expr,
    Integer,
    Mul,
    PolynomialDifferenceQuotient,
    PolynomialLimit,
    Pow,
    Rational,
    Symbol,
)
from .creative import Storyboard
from .errors import ReelError
from .symbolic import expression
from .teaching import uses_assumed_algebra, uses_concrete_quotient, word_target
from .visual_math import augment

EXPR_ADAPTER = TypeAdapter(Expr)

STORY_SYSTEM = """Write a tiny discovery story for a mathematical animation. Return only JSON. Each beat has a fixed visual_cue and word_target, followed by your text. Read that cue, then write ONE short spoken clause that explains EXACTLY that visible step. The text should be about 5–9 words. All clauses join into one connected paragraph, so use commas and links like but, so, then, because. Target105–120 spoken words total for a causal explanation, with room to explain why. Shorten ideas BEFORE writing; never join or truncate words to fit.
Teach WHY each operation helps. For a derivative lesson, explicitly name taking the derivative and explain why its limiting change-per-step is the tangent slope. Do not jump from a picture to a memorized rule. A stationary point beat states its position and height; motion is narrated only in a motion beat. Start with a question a viewer wants answered. Build from an observation through visible steps toward the answer. Ordinary speech explains quantities and actions; the screen carries notation.
Never recite f of x, x equals or f prime. Say at three, double the position, two times three. No symbols, stage directions, production commands, abbreviations, hyphenation or invented numbers. In particular, do not invent nearby point coordinates. Do not copy instructions such as trace, mark or highlight into speech. Each result clause ends with its provided answer. Keep the current step's meaning; do not move the rule into the checkpoint or repeat the worked example in its answer. The checkpoint asks its actual fresh question, hides its answer, and is followed by the provided calculation and reveal. The engine adds the thinking pause. Finish by resolving the opening question, not a new definition. Headings are short meaningful labels. Publishing copy is accurate, with a specific next concept and no mastery promises or ads."""


EDIT_SYSTEM = """Shorten this mathematics narration to110–125words total, under135. Preserve every mathematical reason and fact already present; remove repeated setup. The text cells JOIN INTO ONE PARAGRAPH: split a grammatical sentence across consecutive cells when useful. A cell may be a short2–6word sentence fragment, not a separate complete sentence. Keep the fixed cell order. Preserve position/height values, subtraction for CHANGE, both cross terms, cancellation of equal heights, the common NONZERO step, the limit and the NAME derivative wherever those apply. Fix all listed errors. Do not add explanations, new numbers, headings in speech or filler. Do not join or truncate words. Return only the required JSON."""


def editing_brief(previous, lesson, feedback):
    draft = deepcopy(previous)
    fixed = blueprint(lesson)["phases"]
    for i, scene in enumerate(draft["scenes"]):
        for j, beat in enumerate(scene["beats"]):
            binding = fixed[i][j]
            scene["beats"][j] = {
                "text_to_shorten": beat["text"],
                "visual_action": binding["action"],
            }
    return {
        "task": "Edit the connected paragraph across these text cells. Use short sentence fragments across cell boundaries to eliminate repeated subjects and setup. Keep all mathematical reasons and values.",
        "corrections": feedback,
        "draft": draft,
    }


def blueprint(lesson):
    lesson = augment(lesson)
    from .power_rule import phases, uses_power_reason

    if uses_power_reason(lesson):
        return {"mode": "power_rule", "phases": phases(lesson)}
    claims = {c.claim_id: c for c in lesson.claims}

    def find(test):
        return next((c for c in lesson.claims if test(c)), None)

    def a(action, target, step_index=None):
        return {"action": action, "target_ref": target, "step_index": step_index}

    def calculation(cid, first="substitute"):
        steps = lesson.extensions["visual_math"]["calculation_steps"].get(cid, [])
        return [
            a(first, cid),
            *(
                []
                if uses_assumed_algebra(lesson)
                else [a("calculate", cid, i) for i in range(len(steps))]
            ),
            a("result", cid),
        ]

    derivative = find(lambda c: isinstance(c, Derivative))
    quotient = find(
        lambda c: isinstance(c, PolynomialDifferenceQuotient) and c.claim_id.startswith("worked.")
    )
    limit = find(lambda c: isinstance(c, PolynomialLimit) and c.claim_id.startswith("worked."))
    secant = claims.get("worked.slope")
    evaluated = find(
        lambda c: (
            isinstance(c, Evaluation)
            and c.claim_id.startswith("worked.")
            and (not derivative or c.expression_ref == derivative.expected_ref)
        )
    )
    checkpoint = lesson.checkpoint.claim_ids[0]
    point = find(
        lambda c: (
            isinstance(c, Evaluation)
            and c.expression_ref == "fx"
            and c.claim_id.startswith("worked.")
        )
    )
    point_ref = next(iter(point.substitutions.values())) if point and point.substitutions else None
    graph = (
        "fx" in lesson.expression_table
        and len(expression(lesson.expression_table["fx"]).free_symbols) == 1
        and point_ref is not None
    )
    if quotient:
        mode, worked = "difference_quotient", limit.claim_id
        if uses_concrete_quotient(lesson):
            return {
                "mode": mode,
                "phases": [
                    [a("trace", "fx"), a("point", point_ref)],
                    [
                        a("secant", point_ref),
                        a("horizontal_step", quotient.claim_id),
                        a("vertical_change", quotient.claim_id),
                        a("average_rate", quotient.claim_id),
                    ],
                    [
                        a("approach", point_ref),
                        a("result", worked),
                        a("derivative_value", "worked.slope.eval"),
                    ],
                    [a("question", checkpoint)],
                    [a("result", checkpoint), a("derivative_value", "checkpoint.slope.eval")],
                ],
            }
        steps = lesson.extensions["visual_math"]["quotient_steps"][quotient.claim_id]["steps"]
        phases = [
            [a("trace", "fx"), a("point", point_ref)],
            (
                [a("average_rate", quotient.claim_id)]
                if uses_assumed_algebra(lesson)
                else [
                    a("secant", point_ref),
                    a("horizontal_step", quotient.claim_id),
                    a("vertical_change", quotient.claim_id),
                    a("formula", quotient.claim_id),
                ]
            ),
            (
                [a("quotient_simplify", quotient.claim_id)]
                if uses_assumed_algebra(lesson)
                else [
                    *[a("quotient_step", quotient.claim_id, i) for i in range(len(steps))],
                    a("quotient_divide", quotient.claim_id),
                ]
            ),
            [
                a("approach", point_ref),
                a("result", worked),
                a("derivative_value", "worked.slope.eval"),
            ],
            [a("question", checkpoint)],
            [
                a(
                    "quotient_simplify" if uses_assumed_algebra(lesson) else "quotient_divide",
                    "checkpoint.quotient",
                ),
                a("result", checkpoint),
                a("derivative_value", "checkpoint.slope.eval"),
            ],
        ]
        if not graph:
            phases[0] = [a("formula", quotient.claim_id)]
            phases[1] = [a("nonzero", quotient.claim_id)]
            phases[3] = [a("result", worked), a("derivative_value", "worked.slope.eval")]
        if any(len(p) > 8 for p in phases):
            raise ReelError(
                "narrative_density", "Split this causal derivation into smaller linked concepts", 4
            )
        return {"mode": mode, "phases": phases}
    elif derivative:
        mode, worked = "derivative", evaluated.claim_id
        middle = (
            [a("secant", point_ref), a("approach", point_ref)]
            if graph
            else [a("formula", derivative.claim_id)]
        )
        calc = [a("formula", derivative.claim_id), *calculation(worked)]
    elif secant and isinstance(secant, Equality):
        mode, worked = "secant", secant.claim_id
        middle = [a("run", "worked.run"), a("rise", "worked.rise")]
        calc = calculation(worked, "formula")
    elif limit:
        mode, worked = "polynomial_limit", limit.claim_id
        middle = [a("formula", worked)] + ([a("approach", point_ref)] if graph else [])
        calc = calculation(worked)
    else:
        mode = "evaluation"
        worked = (
            evaluated.claim_id
            if evaluated
            else next(
                (
                    c.claim_id
                    for c in lesson.claims
                    if c.claim_id not in lesson.checkpoint.claim_ids
                    and not c.claim_id.startswith("visual.")
                ),
                None,
            )
        )
        if worked is None:
            raise ReelError("narrative_plan", "No verified worked example available", 4)
        identity = claims.get("identity")
        middle = [a("transform", identity.claim_id)] if identity else [a("formula", worked)]
        calc = calculation(worked)
    opening = (
        [a("trace", "fx"), a("points", "fx") if mode == "secant" else a("point", point_ref)]
        if graph
        else [a("formula", worked)]
    )
    phases = [
        opening,
        middle,
        calc,
        [a("question", checkpoint)],
        [
            *calculation(checkpoint),
            *([] if uses_assumed_algebra(lesson) else [a("highlight", checkpoint)]),
        ],
    ]
    if any(len(p) > 8 for p in phases):
        raise ReelError(
            "narrative_density", "Too many visible steps for one tiny reel; simplify the example", 4
        )
    return {"mode": mode, "phases": phases}


def spoken(node):
    """Describe an allowlisted AST as words for the writer, never executable text."""
    if isinstance(node, Integer):
        return str(node.value) if node.value >= 0 else "negative " + str(-node.value)
    if isinstance(node, Rational):
        return f"{node.numerator} divided by {node.denominator}"
    if isinstance(node, Symbol):
        return "the position" if node.name == "x" else "the step"
    if isinstance(node, Pow):
        power = (
            "squared"
            if node.exponent == 2
            else "cubed"
            if node.exponent == 3
            else f"to power {node.exponent}"
        )
        return f"{spoken(node.base)} {power}"
    if isinstance(node, Add | Mul):
        return (" plus " if isinstance(node, Add) else " times ").join(spoken(n) for n in node.args)
    raise ValueError("Unsupported spoken expression")


def word_quotas(phases, total=120):
    count = sum(map(len, phases))
    base, extra = divmod(total, count)
    quotas, index = [], 0
    for phase in phases:
        quotas.append([base + (index + j < extra) for j in range(len(phase))])
        index += len(phase)
    return quotas


def voice_brief(lesson):
    lesson = augment(lesson)
    plan = blueprint(lesson)
    table = lesson.expression_table
    claims = {c.claim_id: c for c in lesson.claims}
    meta = lesson.extensions["visual_math"]
    quotas = (
        [[8, 9], [5, 5, 4, 15], [20, 17, 10], [7], [8, 4]]
        if uses_concrete_quotient(lesson)
        else word_quotas(plan["phases"], 100 if uses_assumed_algebra(lesson) else 120)
    )
    if plan["mode"] == "power_rule":
        n = len(plan["phases"][1]) - 2
        quotas = [[8, 6, 8], [10, *([4] * (n - 1)), 9, 7], [11, 8, 10, 6], [5, 4], [7], [5, 4]]

    def describe(beat):
        action, ref = beat["action"], beat["target_ref"]
        c = claims.get(ref)
        if plan["mode"] == "power_rule":
            from .power_rule import cell_fact

            return cell_fact(lesson, beat)
        if plan["mode"] == "secant" and action == "formula" and ref.startswith("worked."):
            return (
                "Divide the height DIFFERENCE "
                + spoken(table[claims["worked.rise"].rhs_ref])
                + " by the across distance "
                + spoken(table[claims["worked.run"].rhs_ref])
                + ". Explain why division gives a comparison for each one across; do not confuse height with its difference."
            )
        if plan["mode"] == "secant" and action == "result" and ref.startswith("worked."):
            return (
                "Reveal "
                + spoken(table[c.rhs_ref])
                + ", the average height change for each one across over this WHOLE stretch. After its meaning, name this the secant slope; it is not the steepness at a single point."
            )
        if uses_concrete_quotient(lesson):
            sample = meta["measurements"][0]
            plain = {
                "trace": "Ask a SHORT concrete question about how steep an imaginary hill is right where we stand. Do not give coordinates yet.",
                "secant": "Pick a second spot. No numbers or measurement explanation yet; those follow.",
                "horizontal_step": "State ONLY the gap: "
                + spoken(table[sample["across_ref"]])
                + " across, continuing the sentence.",
                "vertical_change": "Describe a DIFFERENCE from our first spot, not the other spot's absolute height: "
                + spoken(table[sample["up_ref"]])
                + " more/less high according to its sign. Do not repeat the across gap.",
                "average_rate": "Explain dividing up by across: "
                + spoken(table[sample["rate_ref"]])
                + " up for each one across, averaged over this whole stretch.",
                "approach": "Explicitly say the GAP STAYS ABOVE ZERO as the second point comes closer. Explain why: the hill bends, and smaller gaps focus on our first spot. Do not recite the decimals.",
                "derivative_value": "ONLY NOW name the new idea: that exact steepness right at one spot is called the derivative. Define the meaning before the label; a value is not a geometric line.",
            }
            if action == "derivative_value" and ref.startswith("checkpoint"):
                return "Briefly name that answer the derivative here; do not repeat its definition."
            if action in plain:
                return plain[action]
            if action == "point":
                point = next(
                    row
                    for row in lesson.claims
                    if isinstance(row, Evaluation)
                    and row.expression_ref == "fx"
                    and ref in row.substitutions.values()
                )
                return (
                    "Here we stand at "
                    + spoken(table[ref])
                    + " across and height "
                    + spoken(table[point.expected_ref])
                    + ". Briefly orient the viewer to those two quantities, without an extra height-versus-slope lecture."
                )
            if action == "result":
                if ref.startswith("checkpoint"):
                    return (
                        "Repeat the smaller-step method and reveal "
                        + spoken(table[c.expected_ref])
                        + ", in one short clause. Do not repeat the definition or height-change interpretation."
                    )
                return (
                    "State the verified steepness "
                    + spoken(table[c.expected_ref])
                    + ". It is a RATIO: tiny height changes are about that many TIMES AS MUCH as the across movement here. Never say a tiny step gives that fixed number of units up, or a whole unit has exactly that rise."
                )
        if action == "trace":
            normal = meta.get("normal_function")
            shown = table[normal["expression_ref"]] if normal else table[ref]
            question = (
                "why does taking the derivative find steepness here?"
                if plan["mode"] in {"derivative", "difference_quotient"}
                else lesson.objective
            )
            return (
                f"Curve: {spoken(shown)}. Opening question: {question}. Do not give its answer yet."
            )
        if action in {"point", "points"}:
            rows = [
                r
                for r in lesson.claims
                if isinstance(r, Evaluation)
                and r.expression_ref == "fx"
                and r.claim_id.startswith("worked.")
            ]
            if action == "point":
                rows = [r for r in rows if ref in r.substitutions.values()]
            facts = [
                f"position {spoken(table[next(iter(r.substitutions.values()))])}, height {spoken(table[r.expected_ref])}"
                for r in rows
            ]
            return (
                "Point: "
                + "; ".join(facts)
                + (
                    ". STATE these position and height values, and explain that height alone is not steepness. The point is stationary; do not mention sliding yet."
                    if plan["mode"] in {"derivative", "difference_quotient", "secant"}
                    else ". STATE the input position and its function height. The point is stationary; explain why evaluating the function selects this height."
                )
            )
        if action == "secant":
            return "Connect two points: their line measures average slope between them. Do not slide or shrink the step in this beat."
        if action == "approach":
            return (
                "Shrink the horizontal step toward zero. The two-point line approaches a tangent, changing average slope into local slope. This is WHY we take a limit."
                if plan["mode"] in {"derivative", "difference_quotient"}
                else f"Move along the curve toward position {spoken(table[ref])}."
            )
        if action == "horizontal_step":
            return "Identify the horizontal distance as the step, labeled h. This is the RUN. Do not discuss the height or division in this line."
        if action == "vertical_change":
            return "Identify ONLY the height CHANGE, the RISE. Explain that we compare two heights, not the initial height alone. Save division for the following formula line."
        if action == "quotient_step":
            item = meta["quotient_steps"][ref]["steps"][beat["step_index"]]
            facts = meta["quotient_steps"][ref]
            square = any(step["kind"] == "product" for step in meta["quotient_steps"][ref]["steps"])
            rule = spoken(table[meta["normal_function"]["expression_ref"]])
            directions = {
                "substitute": f"New position: {facts['at']} plus the step. Apply the function rule, {rule}, to that WHOLE NEW POSITION to obtain its height. Subtract starting height {facts['initial_height']} to measure CHANGE.",
                "product": "Explain ONLY WHY the square becomes a product: squaring means multiplying two identical factors. Do not repeat the already stated new position or initial height.",
                "distribute": f"Multiply EVERY part by every opposite part. Each cross term is {facts['at']} times the step, and there are TWO such contributions. The ordinary product gives starting height {facts['initial_height']}; step times step gives step squared.",
                "combine": (
                    f"The two equal contributions each contain {facts['at']} times the step. Add those matching contributions; this is WHY the coefficient doubles."
                    if square
                    else "Collect matching powers in the expanded polynomial, adding all the contributions to each power."
                ),
                "cancel": f"The starting {facts['initial_height']} and subtracted {facts['initial_height']} cancel. WHY: we need only the height CHANGE, not the initial height.",
                "factor": "WHY factoring works: every remaining term contains the step, so it is a common factor. Say that reason briefly, rather than just giving the command.",
            }
            return directions[item["kind"]]
        if action == "quotient_divide":
            facts = meta["quotient_steps"][ref]
            return (
                "Divide by the nonzero horizontal step, cancelling its common factor. The average change-per-step is now "
                + spoken(table[facts["rate"]["expression_ref"]])
                + ". Explain the reason for division."
            )
        if action == "average_rate":
            return "Briefly recall height change divided by horizontal step as average slope between two points. Show the connecting line, rise, run and ratio together; these are familiar supporting skills, not four separate explanations."
        if action == "quotient_simplify":
            facts = meta["quotient_steps"][ref]
            return (
                "Use familiar polynomial algebra to simplify the difference quotient to "
                + spoken(table[facts["rate"]["expression_ref"]])
                + ". Keep this brief: algebra is assumed support, not the new lesson. The step remains nonzero during division; the new reasoning is why its limit gives local slope."
            )
        if action == "derivative_value":
            return "Explicitly NAME this calculation: taking the derivative finds the limiting height-change per horizontal step, so its value is the tangent's LOCAL SLOPE. This is a reason, not an unrelated rule."
        if action == "question":
            checkpoint_points = [
                r
                for row in lesson.claims
                if isinstance(row, Evaluation)
                and row.expression_ref == "fx"
                and row.claim_id.startswith("checkpoint.")
                for r in row.substitutions.values()
            ]
            if plan["mode"] in {"derivative", "difference_quotient"}:
                return (
                    "Ask for the local slope at position "
                    + spoken(table[checkpoint_points[0]])
                    + ". This is a fresh question; do not give the answer. Say position, never x equals."
                )
            if plan["mode"] == "secant":
                return (
                    "Ask for average slope between positions "
                    + " and ".join(spoken(table[r]) for r in checkpoint_points)
                    + ". Do not give its answer."
                )
            if isinstance(c, PolynomialLimit):
                return (
                    "Ask what height the polynomial approaches as position tends to "
                    + spoken(table[c.approach])
                    + ". No answer yet."
                )
            return (
                "Ask for the function height at position "
                + spoken(table[checkpoint_points[0]])
                + ". No answer yet."
            )
        if action == "highlight":
            return "Takeaway connects to the opening question. In a slope story, steepness differs from height."
        if action == "nonzero":
            return "Highlight that the increment must stay nonzero while dividing; zero is allowed only later in the polynomial extension."
        if action == "calculate":
            op = meta["calculation_steps"][ref][beat["step_index"]]["operation"]
            return f"Animate this arithmetic change: {spoken(EXPR_ADAPTER.validate_python(op['before']))} becomes {spoken(EXPR_ADAPTER.validate_python(op['after']))}. Describe only this operation."
        if action in {"run", "rise"}:
            return f"Draw the {'horizontal change' if action == 'run' else 'vertical change'}: {spoken(table[c.lhs_ref])}, which is {spoken(table[c.rhs_ref])}."
        if isinstance(c, Derivative):
            return (
                "Local slope rule: " + spoken(table[c.expected_ref]) + ". Meaning in plain speech."
            )
        if isinstance(c, PolynomialDifferenceQuotient):
            return "Write the change in height divided by a nonzero horizontal step. Explain WHY we subtract starting height and divide by distance; leave the simplification for its own steps."
        if action == "transform":
            return "Transform two verified equivalent ways of writing the same expression."
        if action == "formula":
            if isinstance(c, Equality):
                return (
                    "Build the average climb calculation: "
                    + spoken(table[c.lhs_ref])
                    + ". Do not give its result yet."
                )
            if isinstance(c, PolynomialLimit):
                return "Show the polynomial limit question: what value does the height approach?"
            return "Show the calculation rule for " + spoken(table[c.expression_ref])
        if action == "substitute":
            if isinstance(c, Evaluation):
                inputs = ", ".join(spoken(table[v]) for v in c.substitutions.values())
                return f"Value inserted into the rule: {inputs}. Rule: {spoken(table[c.expression_ref])}. No result yet."
            if isinstance(c, PolynomialLimit):
                return f"Insert approach value {spoken(table[c.approach])} into the continuous polynomial expression {spoken(table[c.expression_ref])}, never into an original zero denominator."
            return "Keep the verified calculation visible."
        if action == "result" and isinstance(c, PolynomialLimit) and c.variable == "h":
            return (
                "Let the step tend to zero: its extra contribution disappears, so the simplified rate approaches "
                + spoken(table[c.expected_ref])
                + ". This is a LIMIT, not division by zero. Say the rate at the clause end."
            )
        if action == "result":
            result = c.rhs_ref if isinstance(c, Equality) else c.expected_ref
            op = meta["final_operations"].get(ref)
            instruction = "Final arithmetic"
            if op:
                instruction += ": " + spoken(EXPR_ADAPTER.validate_python(op["before"]))
            return (
                instruction
                + f". Answer revealed: {spoken(table[result])}; say it near the clause end."
            )
        raise ReelError("narrative_action", "No writing direction for this action", 4)

    return {
        "lesson_question": lesson.objective,
        "story_kind": plan["mode"],
        "steps_in_order": [
            {
                "heading_needed": True,
                "spoken_clauses_in_order": [
                    {"visible_step": describe(b), "suggested_spoken_words": quota}
                    for b, quota in zip(phase, quotas, strict=True)
                ],
            }
            for phase, quotas in zip(plan["phases"], quotas, strict=True)
        ],
        "word_budget": f"{word_target(lesson)} total. Explain the new target's reasons; use assumed supporting skills briefly. Do not read directions or repeat facts. Do not move actions into another beat.",
    }


def assemble(raw, lesson):
    data = deepcopy(raw)
    plan = blueprint(lesson)
    brief = voice_brief(lesson)
    problems = []
    if len(data.get("scenes", [])) != len(plan["phases"]):
        raise ReelError("narrative_sequence", "Writer must cover all required discovery phases", 4)
    for i, (scene, fixed) in enumerate(zip(data["scenes"], plan["phases"], strict=True)):
        if set(scene) != {"heading", "beats"} or len(scene["beats"]) != len(fixed):
            raise ReelError(
                "narrative_sequence",
                "Writer may supply only a heading and each required spoken clause",
                4,
            )
        scene["scene_id"] = f"s{i + 1}"
        for j, (beat, binding) in enumerate(zip(scene["beats"], fixed, strict=True)):
            cue = brief["steps_in_order"][i]["spoken_clauses_in_order"][j]
            if "visual_cue" in beat:
                if (
                    beat.pop("visual_cue") != cue["visible_step"]
                    or beat.pop("word_target", None) != cue["suggested_spoken_words"]
                ):
                    raise ReelError("narrative_sequence", "The fixed writing cue changed", 4)
            if set(beat) != {"text"}:
                raise ReelError(
                    "narrative_sequence",
                    "Visual actions and references are owned by the compiler",
                    4,
                )
            import re

            if re.search(
                r"\b(?:f\s+(?:of|prime)|x\s+equals)\b|[0-9][A-Za-z]|[A-Za-z][0-9]",
                beat["text"],
                re.I,
            ):
                problems.append(
                    f"s{i + 1}.b{j + 1}: describe quantities in ordinary words; say position and its number, never x equals or f of x. Leave notation on screen."
                )
            beat.update(binding)
    result = Storyboard.model_validate(data)
    words = sum(len(s.narration.split()) for s in result.scenes)
    if not 55 <= words <= 135:
        problems.append(
            f"Use{word_target(lesson)} total words rather than {words}; keep target reasoning clear and routine support brief."
        )
    if problems:
        raise ReelError("story_requirements", "\n".join(problems), 4)
    check_language(result, lesson)
    return result


def check_language(storyboard, lesson):
    import re

    from .beginner_story import contains_number
    from .narrative_language import has_nonzero_condition
    from .planning import ground_value
    from .story_facts import planning_speech_issues

    problems = planning_speech_issues(" ".join(s.narration for s in storyboard.scenes))
    motion = (
        r"\b(?:slide|slides|sliding|move|moves|moving|closer|approach|approaches|shrink|shrinks)\b"
    )
    for scene in storyboard.scenes:
        for beat in scene.beats:
            if beat.action in {"point", "secant"} and re.search(motion, beat.text, re.I):
                problems.append(
                    f"{beat.beat_id}: this is a stationary point or connecting line. Save sliding/shrinking for approach."
                )
            if beat.action == "point":
                point = next(
                    c
                    for c in lesson.claims
                    if isinstance(c, Evaluation)
                    and c.expression_ref == "fx"
                    and beat.target_ref in c.substitutions.values()
                )
                for ref in [beat.target_ref, point.expected_ref]:
                    if not contains_number(beat.text, ground_value(lesson.expression_table[ref])):
                        problems.append(
                            f"{beat.beat_id}: state BOTH the position and height from the cue before discussing slope."
                        )
    ordered = [b for scene in storyboard.scenes for b in scene.beats]
    first_division = next(
        (i for i, b in enumerate(ordered) if b.action in {"quotient_divide", "quotient_simplify"}),
        None,
    )
    if first_division is not None and not has_nonzero_condition(
        " ".join(b.text for b in ordered[: first_division + 1])
    ):
        problems.append(
            "State that the step is NONZERO before cancelling its common factor; retain this reason when shortening."
        )
    if any(isinstance(c, Derivative) for c in lesson.claims):
        if not any(
            "derivative" in b.text.lower()
            for s in storyboard.scenes
            for b in s.beats
            if b.action in {"derivative_value", "formula"}
        ):
            problems.append(
                "Name the derivative explicitly and explain why limiting height change per horizontal step is local slope."
            )
    if problems:
        raise ReelError("narrative_explanation", "\n".join(dict.fromkeys(problems)), 4)
    from .narrative_language import check_action_cues

    check_action_cues(storyboard, lesson)
    from .power_rule import speech_issues, uses_power_reason

    if uses_power_reason(lesson):
        issues = speech_issues(storyboard, lesson)
        if issues:
            raise ReelError("power_reason_explanation", "\n".join(issues), 4)
    return True


def schema(lesson, include_cues=True):
    data = Storyboard.model_json_schema()
    definitions = data["$defs"] = {}
    phases = []
    fixed = blueprint(lesson)["phases"]
    brief = voice_brief(lesson)
    for i, actions in enumerate(fixed):
        clauses = []
        for j, action in enumerate(actions):
            text = {
                "type": "string",
                "minLength": 1,
                "maxLength": min(180, (500 - len(actions) + 1) // len(actions)),
                "pattern": r"^[A-Za-z0-9 ,.!?'’;:]+$"
                if action["action"] != "question"
                else r"^[A-Za-z0-9 ,.!?'’;:]+\?$",
            }
            clauses.append(
                {
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {
                        "visual_cue": {
                            "const": brief["steps_in_order"][i]["spoken_clauses_in_order"][j][
                                "visible_step"
                            ]
                        },
                        "word_target": {
                            "const": brief["steps_in_order"][i]["spoken_clauses_in_order"][j][
                                "suggested_spoken_words"
                            ]
                        },
                        "text": text,
                    },
                    "required": ["visual_cue", "word_target", "text"],
                }
            )
        name = f"NarrativeScene{i + 1}"
        definitions[name] = {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "heading": {"type": "string", "minLength": 1, "maxLength": 32},
                "beats": {
                    "type": "array",
                    "prefixItems": clauses,
                    "items": False,
                    "minItems": len(actions),
                    "maxItems": len(actions),
                },
            },
            "required": ["heading", "beats"],
        }
        phases.append({"$ref": f"#/$defs/{name}"})
    data["properties"]["scenes"] = {
        "type": "array",
        "prefixItems": phases,
        "items": False,
        "minItems": len(fixed),
        "maxItems": len(fixed),
    }
    if not include_cues:
        for phase in definitions.values():
            for item in phase["properties"]["beats"]["prefixItems"]:
                item["properties"] = {"text": item["properties"]["text"]}
                item["required"] = ["text"]
    return data


def phase_headings(lesson):
    """Short semantic labels; narration and title remain model-authored."""
    plan = blueprint(lesson)
    if plan["mode"] == "power_rule":
        return [
            "Why this power rule?",
            "One factor at a time",
            "What survives?",
            "Try the rule",
            "Your turn",
            "Same rule, new input",
        ]
    if uses_concrete_quotient(lesson):
        return [
            "How steep right here?",
            "Measure one step",
            "Make the step smaller",
            "Your turn",
            "Same idea, new spot",
        ]
    if len(plan["phases"]) == 6:
        return [
            "Height is not slope",
            "Compare two points",
            "Simplify the rate" if uses_assumed_algebra(lesson) else "Find the height change",
            "Why the derivative",
            "Your turn",
            "Same idea, new point",
        ]
    if plan["mode"] == "secant":
        return [
            "Across this stretch",
            "Measure the changes",
            "Compare up with across",
            "Your turn",
            "Same method, new points",
        ]
    if plan["mode"] == "polynomial_limit":
        return [
            "Which height?",
            "Near the point",
            "Why substitution works",
            "Your turn",
            "Same idea, new spot",
        ]
    if plan["mode"] == "derivative":
        return [
            "How steep here?",
            "Height and steepness",
            "Apply the derivative rule",
            "Your turn",
            "Same rule, new point",
        ]
    return [
        "Start with the question",
        "See the idea",
        "Work it through",
        "Your turn",
        "What the answer means",
    ]
