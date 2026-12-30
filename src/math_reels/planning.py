from fractions import Fraction

from .contracts import (
    Add,
    Derivative,
    EditorialItem,
    Equality,
    Evaluation,
    Integer,
    LessonPlan,
    Mul,
    Narration,
    PolynomialDifferenceQuotient,
    PolynomialLimit,
    Pow,
    Rational,
    Ref,
)
from .creative import EquationLine, MathDraft, Storyboard
from .errors import ReelError


def next_concept_id(title):
    from .io import digest

    return "concept.topic." + digest(title.strip().casefold())[:16]


def make_lesson(draft: MathDraft, storyboard: Storyboard | None = None):
    editorial = list(draft.editorial_review_items)
    if storyboard is None:
        narration = [
            Narration(
                segment_id="pending",
                scene_id="pending",
                text="Structured plan awaiting creative storyboard",
                editorial_item_ids=[draft.editorial_review_items[0].id],
            )
        ]
    else:
        from .io import digest

        for scene in storyboard.scenes:
            auto_id = (
                f"editorial.auto.{digest({'scene': scene.scene_id, 'text': scene.narration})[:16]}"
            )
            if not scene.claim_ids and not scene.editorial_item_ids:
                scene.editorial_item_ids.append(auto_id)
            if auto_id in scene.editorial_item_ids and auto_id not in {
                item.id for item in editorial
            }:
                editorial.append(
                    EditorialItem(
                        id=auto_id,
                        text=scene.narration,
                        justification="Unformalized narration: independent human semantic review required; not a verified mathematical claim",
                    )
                )
        narration = [
            Narration(
                segment_id=f"n{i}",
                scene_id=s.scene_id,
                text=s.narration,
                claim_ids=s.claim_ids,
                editorial_item_ids=s.editorial_item_ids,
                pause_after_ms=s.pause_after_ms,
            )
            for i, s in enumerate(storyboard.scenes)
        ]
    prepared = None
    if storyboard is not None and any(s.beats for s in storyboard.scenes):
        from .visual_math import augment

        prepared = augment(make_lesson(draft))
    return LessonPlan(
        id=f"lesson.{draft.concept_id}",
        concept_ref=Ref(id=draft.concept_id),
        objective=draft.objective,
        assumed_prerequisites=[Ref(id=next_concept_id(t)) for t in draft.prerequisite_titles],
        explanation_summary=draft.summary,
        symbols=draft.symbols,
        domains=draft.domains,
        expression_table=prepared.expression_table if prepared else draft.expression_table,
        given_expression_refs=draft.given_expression_refs,
        claims=prepared.claims if prepared else draft.claims,
        narration=narration,
        checkpoint=draft.checkpoint,
        next_refs=[Ref(id=next_concept_id(storyboard.next_concept))] if storyboard else [],
        editorial_review_items=editorial,
        extensions={
            **({"visual_math": prepared.extensions["visual_math"]} if prepared else {}),
            **({"teaching_plan": draft.teaching_plan.model_dump()} if draft.teaching_plan else {}),
            "curriculum": {
                "misconceptions": draft.misconceptions,
                "links_review_status": "proposed",
            },
            "future_app": {
                "optional_placement": "metadata_only_no_learner_runtime",
                "skip_allowed": True,
                "watch_or_skip_implies_mastery": False,
                "checkpoint_establishes_mastery": False,
            },
        },
    )


def check_storyboard(storyboard: Storyboard, lesson: LessonPlan):
    from .power_rule import check_proof, uses_power_reason
    if uses_power_reason(lesson):
        check_proof(lesson)
    if any(s.beats for s in storyboard.scenes):
        from .narrative import blueprint, check_language

        check_language(storyboard, lesson)
        fixed = blueprint(lesson)["phases"]
        actual = [
            [
                {"action": b.action, "target_ref": b.target_ref, "step_index": b.step_index}
                for b in s.beats
            ]
            for s in storyboard.scenes
        ]
        if actual != fixed:
            raise ReelError(
                "narrative_sequence",
                "Narrative actions must match the trusted, verified discovery sequence",
                4,
            )
    expressions = lesson.expression_table
    claims = {c.claim_id: c for c in lesson.claims}
    editorial = {e.id for e in lesson.editorial_review_items}
    scenes = [s.scene_id for s in storyboard.scenes]
    if len(set(scenes)) != len(scenes):
        raise ReelError("storyboard_references", "Scene IDs must be unique", 4)
    checkpoints = [i for i, s in enumerate(storyboard.scenes) if s.visual == "checkpoint"]
    if len(checkpoints) != 1 or checkpoints[0] == len(scenes) - 1:
        raise ReelError(
            "checkpoint_reveal",
            "Include exactly one checkpoint scene followed by an answer scene",
            4,
        )
    for scene in storyboard.scenes:
        if (
            not set(scene.claim_ids) <= claims.keys()
            or not set(scene.editorial_item_ids) <= editorial
        ):
            raise ReelError("storyboard_references", "Unknown scene claim/editorial binding", 4)
        if not scene.claim_ids and not scene.editorial_item_ids:
            raise ReelError(
                "storyboard_coverage", "Every scene needs claim or editorial bindings", 4
            )
        for eq in scene.equations:
            if eq.left_ref not in expressions or (
                eq.right_ref is not None and eq.right_ref not in expressions
            ):
                raise ReelError("storyboard_expression", "Unknown display expression reference", 4)
            if not set(eq.claim_ids) <= claims.keys():
                raise ReelError("storyboard_coverage", "Unknown equation claim", 4)
            if eq.right_ref is None:
                supported = eq.left_ref in lesson.given_expression_refs or any(
                    eq.left_ref in c.model_dump().values()
                    for c in [claims[x] for x in eq.claim_ids]
                )
            else:
                supported = False
                for cid in eq.claim_ids:
                    c = claims[cid]
                    if isinstance(c, Equality) and {c.lhs_ref, c.rhs_ref} == {
                        eq.left_ref,
                        eq.right_ref,
                    }:
                        supported = True
                    elif (
                        isinstance(c, Evaluation)
                        and c.expression_ref == eq.left_ref
                        and c.expected_ref == eq.right_ref
                        and eq.relation == "="
                    ):
                        supported = True
                    elif (
                        isinstance(c, Derivative)
                        and c.expression_ref == eq.left_ref
                        and c.expected_ref == eq.right_ref
                        and eq.relation == "→"
                    ):
                        supported = True
                    elif (
                        isinstance(c, PolynomialLimit | PolynomialDifferenceQuotient)
                        and c.expression_ref == eq.left_ref
                        and c.expected_ref == eq.right_ref
                        and eq.relation == "="
                    ):
                        supported = True
            if not supported:
                raise ReelError(
                    "unsupported_display_claim",
                    "Every displayed relation must bind to the exact verified claim; differentiation uses an arrow",
                    4,
                )
        if scene.visual == "graph":
            if len(scene.equations) > 1 and not scene.beats:
                raise ReelError(
                    "graph_density",
                    "A graph scene can fit at most one equation; move other equations to another scene",
                    4,
                )
            from .symbolic import expression

            if (
                scene.function_ref in expressions
                and len(expression(expressions[scene.function_ref]).free_symbols) != 1
            ):
                raise ReelError("graph_variables", "A 2D curve requires exactly one variable", 4)
            if scene.function_ref not in lesson.given_expression_refs or scene.x_min >= scene.x_max:
                raise ReelError(
                    "graph_definition",
                    "Graph requires a given function and an increasing x interval",
                    4,
                )
            if any(
                isinstance(c, Derivative) and c.expected_ref == scene.function_ref
                for c in claims.values()
            ):
                raise ReelError(
                    "derivative_graph",
                    "Slope lessons must plot the ORIGINAL function, not its derivative. Use an equation scene for the derivative rule/answer. A graph point needs evaluation of the ORIGINAL function.",
                    4,
                )
            for domain in lesson.domains.values():
                if not {
                    str(v) for v in expression(expressions[scene.function_ref]).free_symbols
                } & set(domain.symbols):
                    continue
                if domain.excluded and any(
                    scene.x_min <= ground_value(v) <= scene.x_max for v in domain.excluded
                ):
                    raise ReelError(
                        "graph_domain",
                        "This renderer cannot depict excluded points; use equations instead",
                        4,
                    )
                if domain.interval:
                    lo, hi = map(ground_value, domain.interval)
                    if (
                        scene.x_min < lo
                        or scene.x_max > hi
                        or (domain.left_open and scene.x_min == lo)
                        or (domain.right_open and scene.x_max == hi)
                    ):
                        raise ReelError("graph_domain", "Plot range leaves the declared domain", 4)
            for ref in scene.point_x_refs:
                if ref not in expressions or not any(
                    isinstance(c, Evaluation)
                    and c.expression_ref == scene.function_ref
                    and ref in c.substitutions.values()
                    and c.claim_id in scene.claim_ids
                    for c in claims.values()
                ):
                    raise ReelError(
                        "unverified_graph_point",
                        "Graph point needs its exact verified evaluation claim in scene bindings",
                        4,
                    )
                if not scene.x_min <= ground_value(expressions[ref]) <= scene.x_max:
                    raise ReelError(
                        "graph_point_range", "A highlighted point must lie within its plot range", 4
                    )
    checkpoint_scene = storyboard.scenes[checkpoints[0]]
    if checkpoint_scene.equations:
        raise ReelError(
            "checkpoint_layout",
            "The checkpoint scene displays its question only; move equations to the answer scene",
            4,
        )
    if checkpoint_scene.pause_after_ms < 2000:
        raise ReelError("checkpoint_pause", "Checkpoint needs at least two seconds to think", 4)
    before = {cid for scene in storyboard.scenes[: checkpoints[0]] for cid in scene.claim_ids}
    if before & set(lesson.checkpoint.claim_ids) or any(
        cid.startswith("checkpoint.") for cid in before
    ):
        raise ReelError(
            "checkpoint_leak", "The fresh checkpoint's result cannot appear before the question", 4
        )
    after = {cid for scene in storyboard.scenes[checkpoints[0] + 1 :] for cid in scene.claim_ids}
    if not set(lesson.checkpoint.claim_ids) <= after:
        raise ReelError(
            "checkpoint_reveal", "The answer scene must bind the checkpoint's verified claim", 4
        )
    quotient_ids = {
        c.claim_id
        for c in lesson.claims
        if isinstance(c, PolynomialDifferenceQuotient) and c.claim_id.startswith("worked.")
    }
    shown = {
        cid
        for scene in storyboard.scenes[: checkpoints[0]]
        for line in scene.equations
        for cid in line.claim_ids
    }
    if not quotient_ids <= shown:
        raise ReelError(
            "quotient_display_missing",
            "A first-principles reel must display the verified nonzero-increment quotient before its limit",
            4,
        )
    return True


def bind_storyboard(storyboard: Storyboard, lesson: LessonPlan):
    """Infer omitted bindings only when exact typed references prove the match."""
    for scene in storyboard.scenes:
        if scene.beats:
            _bind_narrative_scene(scene, lesson)
        editorial = {e.id for e in lesson.editorial_review_items}
        known_claims = {c.claim_id for c in lesson.claims}
        # A known editorial ID placed in the wrong array is still editorial,
        # never a proof. Keep the exact ID and its human-review requirement.
        misplaced = [cid for cid in scene.claim_ids if cid in editorial and cid not in known_claims]
        scene.claim_ids = [cid for cid in scene.claim_ids if cid not in misplaced]
        scene.editorial_item_ids = list(dict.fromkeys([*scene.editorial_item_ids, *misplaced]))
        for line in scene.equations:
            if line.right_ref is not None and line.relation == "=":
                reversed_claims = [
                    c
                    for c in lesson.claims
                    if isinstance(c, Evaluation | PolynomialLimit)
                    and c.expected_ref == line.left_ref
                    and c.expression_ref == line.right_ref
                ]
                if len(reversed_claims) == 1:
                    line.left_ref, line.right_ref = line.right_ref, line.left_ref
            matches = []
            for c in lesson.claims:
                if line.right_ref is None:
                    if isinstance(c, Derivative) and c.expected_ref == line.left_ref:
                        matches.append(c.claim_id)
                elif isinstance(c, Equality) and {c.lhs_ref, c.rhs_ref} == {
                    line.left_ref,
                    line.right_ref,
                }:
                    matches.append(c.claim_id)
                elif (
                    isinstance(c, Evaluation)
                    and c.expression_ref == line.left_ref
                    and c.expected_ref == line.right_ref
                    and line.relation == "="
                ):
                    matches.append(c.claim_id)
                elif (
                    isinstance(c, Derivative)
                    and c.expression_ref == line.left_ref
                    and c.expected_ref == line.right_ref
                    and line.relation == "→"
                ):
                    matches.append(c.claim_id)
                elif (
                    isinstance(c, PolynomialLimit | PolynomialDifferenceQuotient)
                    and c.expression_ref == line.left_ref
                    and c.expected_ref == line.right_ref
                    and line.relation == "="
                ):
                    matches.append(c.claim_id)
            line.claim_ids = matches
        inferred = [cid for line in scene.equations for cid in line.claim_ids]
        if scene.visual == "graph":
            inferred += [
                c.claim_id
                for c in lesson.claims
                if isinstance(c, Evaluation)
                and c.expression_ref == scene.function_ref
                and any(ref in c.substitutions.values() for ref in scene.point_x_refs)
            ]
        scene.claim_ids = list(dict.fromkeys([*scene.claim_ids, *inferred]))
    return storyboard


def _line_for_claim(claim):
    if isinstance(claim, Equality):
        return EquationLine(
            left_ref=claim.lhs_ref, right_ref=claim.rhs_ref, claim_ids=[claim.claim_id]
        )
    return EquationLine(
        left_ref=claim.expression_ref,
        right_ref=claim.expected_ref,
        relation="→" if isinstance(claim, Derivative) else "=",
        claim_ids=[claim.claim_id],
    )


def _bind_narrative_scene(scene, lesson):
    claims = {c.claim_id: c for c in lesson.claims}
    expressions = lesson.expression_table
    scene.claim_ids = []
    scene.editorial_item_ids = [e.id for e in lesson.editorial_review_items if e.id == "meaning"]
    scene.equations = []
    scene.point_x_refs = []
    scene.function_ref = "fx" if scene.visual == "graph" else None
    source_evals = [
        c for c in lesson.claims if isinstance(c, Evaluation) and c.expression_ref == "fx"
    ]
    available_points = [ref for c in source_evals for ref in c.substitutions.values()]
    if available_points:
        from math import ceil, floor

        vals = [float(ground_value(expressions[ref])) for ref in available_points]
        scene.x_min = max(-10, floor(min(vals)) - 1)
        scene.x_max = min(10, ceil(max(vals)) + 1)
    for beat in scene.beats:
        target = beat.target_ref
        if target not in expressions and target not in claims:
            raise ReelError(
                "narrative_reference",
                "A visual beat must use an existing expression or verified claim",
                4,
            )
        if target in claims:
            claim = claims[target]
            scene.claim_ids.append(target)
            if target == "power.single_factor" and "power.unit_factorization" in claims:
                scene.claim_ids.append("power.unit_factorization")
            if beat.action in {
                "formula",
                "substitute",
                "calculate",
                "result",
                "nonzero",
                "transform",
                "quotient_step",
                "quotient_divide",
                "quotient_simplify",
                "average_rate",
                "derivative_value",
            }:
                line = _line_for_claim(claim)
                if not any(
                    (e.left_ref, e.right_ref, e.relation)
                    == (line.left_ref, line.right_ref, line.relation)
                    for e in scene.equations
                ):
                    scene.equations.append(line)
            if isinstance(claim, Evaluation) and claim.substitutions:
                xref = next(iter(claim.substitutions.values()))
                matches = [
                    c
                    for c in source_evals
                    if any(
                        ground_value(expressions[r]) == ground_value(expressions[xref])
                        for r in c.substitutions.values()
                    )
                ]
                scene.claim_ids.extend(c.claim_id for c in matches)
        elif beat.action in {"point", "secant", "approach"}:
            if target not in available_points:
                raise ReelError(
                    "narrative_point", "Animated anchor needs an original-function evaluation", 4
                )
            scene.point_x_refs.append(target)
        elif beat.action not in {"trace", "points"}:
            raise ReelError("narrative_action", "This action needs a verified claim target", 4)
        if beat.action == "secant" and lesson.extensions.get("visual_math", {}).get("secant"):
            buddy = lesson.extensions["visual_math"]["secant"]
            scene.point_x_refs.append(buddy["buddy_ref"])
            scene.claim_ids.append(buddy["buddy_claim_id"])
        if beat.action == "question":
            # A new slope question may plot its verified input givens. Its
            # numerical answer still waits for the answer scene.
            scene.claim_ids.extend(c.claim_id for c in source_evals if c.claim_id.startswith("checkpoint."))
        if beat.action in {"points", "run", "rise"}:
            scene.point_x_refs.extend(
                ref
                for c in source_evals
                if c.claim_id.startswith("worked.")
                for ref in c.substitutions.values()
            )
        if beat.action in {"horizontal_step", "vertical_change", "average_rate", "approach"}:
            scene.claim_ids.extend(cid for sample in lesson.extensions.get("visual_math", {}).get("measurements", []) for cid in sample["claim_ids"])
    scene.claim_ids = list(dict.fromkeys(scene.claim_ids))
    scene.point_x_refs = list(dict.fromkeys(scene.point_x_refs))[:2]


def storyboard_schema(lesson: LessonPlan):
    from .narrative import schema

    return schema(lesson)


def _legacy_storyboard_schema(lesson: LessonPlan):
    """Offer only verified display operations, with reference fences per phase."""
    from copy import deepcopy

    from .symbolic import expression

    schema = Storyboard.model_json_schema()
    definitions = schema["$defs"]
    base = definitions["SceneDraft"]
    claims = {c.claim_id: c for c in lesson.claims}
    checkpoint_ids = set(lesson.checkpoint.claim_ids)
    checkpoint_claim = claims[lesson.checkpoint.claim_ids[0]]
    global_ids = [
        cid
        for cid in claims
        if not cid.startswith(("worked.", "checkpoint.")) and cid not in checkpoint_ids
    ]
    before_ids = [
        cid for cid in claims if not cid.startswith("checkpoint.") and cid not in checkpoint_ids
    ]
    after_ids = [
        cid
        for cid in claims
        if cid.startswith("checkpoint.") or cid in checkpoint_ids or cid in global_ids
    ]
    graph_functions = [
        ref
        for ref in lesson.given_expression_refs
        if len(expression(lesson.expression_table[ref]).free_symbols) == 1
        and not any(isinstance(c, Derivative) and c.expected_ref == ref for c in lesson.claims)
    ]

    def operation(left, right=None, relation="=", claim_id=None):
        return {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "left_ref": {"const": left},
                "relation": {"const": relation},
                "right_ref": {"const": right},
                "claim_ids": {
                    "type": "array",
                    "items": {"enum": [claim_id]} if claim_id else {"type": "string"},
                    "maxItems": 1 if claim_id else 0,
                },
            },
            "required": ["left_ref", "relation", "right_ref"],
        }

    def relation(c):
        if isinstance(c, Equality):
            return operation(c.lhs_ref, c.rhs_ref, claim_id=c.claim_id)
        if isinstance(c, Derivative):
            return operation(c.expression_ref, c.expected_ref, "→", c.claim_id)
        return operation(c.expression_ref, c.expected_ref, claim_id=c.claim_id)

    def same_answer_type(c):
        if type(c) is not type(checkpoint_claim):
            return False
        if isinstance(c, Evaluation):
            return c.expression_ref == checkpoint_claim.expression_ref
        if isinstance(c, Equality) and c.claim_id.startswith("worked."):
            return c.claim_id.endswith(".slope")
        return True

    worked_answers = [
        cid for cid in before_ids if cid.startswith("worked.") and same_answer_type(claims[cid])
    ]
    if not worked_answers:
        worked_answers = [cid for cid in before_ids if same_answer_type(claims[cid])]
    definitions["SceneHook"] = deepcopy(base)
    phases = ["SceneHook", "SceneMeaning", "SceneWorked", "SceneCheckpoint", "SceneAnswer"]
    for index, name in enumerate(phases):
        scene = deepcopy(base)
        props = scene["properties"]
        ids = before_ids if index < 3 else [] if index == 3 else after_ids
        props["scene_id"] = {"const": f"s{index + 1}"}
        props["heading"]["maxLength"] = 40
        props["visual"] = (
            {"const": "checkpoint"}
            if index == 3
            else {"enum": ["graph", "equation"] if graph_functions else ["equation"]}
        )
        props["claim_ids"]["items"] = {"enum": ids} if ids else {"type": "string"}
        if not ids:
            props["claim_ids"]["maxItems"] = 0
        props["editorial_item_ids"]["items"]["enum"] = [e.id for e in lesson.editorial_review_items]
        props["function_ref"]["enum"] = [*graph_functions, None] if index != 3 else [None]
        point_refs = list(
            dict.fromkeys(
                ref
                for cid in ids
                for c in [claims[cid]]
                if isinstance(c, Evaluation) and c.expression_ref in graph_functions
                for ref in c.substitutions.values()
            )
        )
        props["point_x_refs"]["items"] = {"enum": point_refs} if point_refs else {"type": "string"}
        if not point_refs:
            props["point_x_refs"]["maxItems"] = 0
        elif index != 3:
            from math import ceil, floor, isfinite

            from .symbolic import numerical

            values = [float(ground_value(lesson.expression_table[ref])) for ref in point_refs]
            lower, upper = floor(min(values)) - 1, ceil(max(values)) + 1
            props["x_min"] = {"const": lower}
            props["x_max"] = {"const": upper}
            if graph_functions:
                samples = [
                    numerical(
                        lesson.expression_table[graph_functions[0]],
                        lower + (upper - lower) * i / 32,
                    )
                    for i in range(33)
                ]
                if not all(isfinite(v) and abs(v) < 1e6 for v in samples):
                    props["visual"] = {"enum": ["equation"]}
                    props["function_ref"]["enum"] = [None]
                    props["point_x_refs"]["maxItems"] = 0
        if index < 2:
            options = [operation(ref) for ref in graph_functions]
            quotients = [
                c
                for c in claims.values()
                if isinstance(c, PolynomialDifferenceQuotient) and c.claim_id.startswith("worked.")
            ]
            if quotients:
                if index == 1:
                    options = [relation(c) for c in quotients]
            else:
                options += [
                    relation(claims[cid])
                    for cid in global_ids
                    if isinstance(claims[cid], (Derivative, Equality))
                ]
        elif index == 2:
            options = [relation(claims[cid]) for cid in worked_answers]
        elif index == 4:
            options = [relation(claims[cid]) for cid in lesson.checkpoint.claim_ids]
        else:
            options = []
        props["equations"] = {
            "type": "array",
            "items": {"anyOf": options} if options else {"type": "object"},
            "minItems": 1 if index in (2, 4) and options else 0,
            "maxItems": 1 if options else 0,
        }
        if index == 1 and any(isinstance(c, PolynomialDifferenceQuotient) for c in claims.values()):
            props["equations"]["minItems"] = 1
        if index == 3:
            props["pause_after_ms"] = {"const": 2000}
            scene["required"] = list(dict.fromkeys([*scene["required"], "pause_after_ms"]))
        definitions[name] = scene
    schema["properties"]["scenes"] = {
        "type": "array",
        "prefixItems": [{"$ref": f"#/$defs/{name}"} for name in phases],
        "items": False,
        "minItems": 5,
        "maxItems": 5,
    }
    return schema


def check_checkpoint(lesson: LessonPlan):
    try:
        answer = Fraction(lesson.checkpoint.answer.strip())
    except (ValueError, ZeroDivisionError) as exc:
        raise ReelError(
            "checkpoint_answer", "Initial checkpoint answers must be a ground number/fraction", 4
        ) from exc
    matched = False
    for c in lesson.claims:
        if c.claim_id not in lesson.checkpoint.claim_ids:
            continue
        ref = (
            c.expected_ref
            if isinstance(c, Evaluation | PolynomialLimit)
            else c.rhs_ref
            if isinstance(c, Equality)
            else None
        )
        if ref:
            node = lesson.expression_table[ref]
            try:
                matched |= answer == ground_value(node)
            except ValueError:
                pass
    if not matched:
        raise ReelError(
            "checkpoint_answer",
            "Checkpoint answer must match a referenced ground verified result",
            4,
        )
    return True


def ground_value(node):
    if isinstance(node, Integer):
        return Fraction(node.value)
    if isinstance(node, Rational):
        return Fraction(node.numerator, node.denominator)
    if isinstance(node, Add):
        return sum((ground_value(n) for n in node.args), Fraction())
    if isinstance(node, Mul):
        value = Fraction(1)
        for n in node.args:
            value *= ground_value(n)
        return value
    if isinstance(node, Pow):
        return ground_value(node.base) ** node.exponent
    raise ValueError("Expression is not a ground rational")
