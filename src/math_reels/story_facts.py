"""Trusted mathematical facts for story cells; never spoken production directions."""

import re

from .contracts import Equality, Evaluation, PolynomialDifferenceQuotient, PolynomialLimit
from .errors import ReelError
from .narrative import EXPR_ADAPTER, blueprint, spoken


def quantity(lesson):
    return {
        "secant": "average height change per one across over a whole interval",
        "polynomial_limit": "height approached near the chosen position",
        "difference_quotient": "local height-change per across-change ratio",
    }[blueprint(lesson)["mode"]]


def endpoints(lesson, prefix):
    table = lesson.expression_table
    return [
        {
            "across": spoken(table[next(iter(c.substitutions.values()))]),
            "height": spoken(table[c.expected_ref]),
        }
        for c in lesson.claims
        if isinstance(c, Evaluation)
        and c.expression_ref == "fx"
        and c.claim_id.startswith(prefix + ".")
    ]


def cell_fact(lesson, binding):
    from .power_rule import cell_fact as power_fact
    from .power_rule import uses_power_reason
    if uses_power_reason(lesson):
        return power_fact(lesson, binding)
    table = lesson.expression_table
    claims = {c.claim_id: c for c in lesson.claims}
    mode = blueprint(lesson)["mode"]
    action, ref = binding["action"], binding["target_ref"]
    claim = claims.get(ref)
    prefix = "checkpoint" if ref.startswith("checkpoint.") else "worked"
    if action == "trace":
        return {
            "unknown_to_explore": quantity(lesson),
            "setting": "a curve showing a path's height at each across position",
        }
    if action == "point":
        c = next(
            c
            for c in lesson.claims
            if isinstance(c, Evaluation)
            and c.expression_ref == "fx"
            and ref in c.substitutions.values()
        )
        return {"across_position": spoken(table[ref]), "height": spoken(table[c.expected_ref])}
    if action == "points":
        return {"endpoints": endpoints(lesson, "worked")}
    if action in {"run", "rise"}:
        return {
            "across_change" if action == "run" else "height_difference": spoken(
                table[claim.rhs_ref]
            )
        }
    if action == "question":
        return {
            "quantity": quantity(lesson),
            "new_across_positions": [row["across"] for row in endpoints(lesson, "checkpoint")],
        }
    if action == "average_rate":
        return {
            "comparison": "height change divided by across step",
            "meaning": "average steepness over the interval",
            "step_domain": "not zero",
            "reason_for_exclusion": "division by zero is undefined",
        }
    if action == "nonzero":
        return {"step_domain": "not zero", "reason_for_exclusion": "division by zero is undefined"}
    if action == "formula" and isinstance(claim, PolynomialDifferenceQuotient):
        return {
            "height_rule": spoken(table[claim.expression_ref]),
            "starting_position": spoken(table[claim.at_ref]),
            "comparison": "height change divided by across step",
            "meaning": "average steepness over the interval",
        }
    if action in {"quotient_simplify", "quotient_divide"}:
        meta = lesson.extensions["visual_math"]["quotient_steps"][ref]
        return {
            "comparison": "height change divided by across step",
            "simplified_average_rate": spoken(table[meta["rate"]["expression_ref"]]),
            "algebra_role": "familiar supporting simplification",
        }
    if action == "approach":
        if mode == "difference_quotient":
            return {
                "purpose": "isolate one spot instead of a whole interval",
                "step_tends_toward": "zero",
                "each_quotient_uses_a_nonzero_step": True,
                "geometric_object": "connecting line",
                "geometric_target": "tangent direction at the chosen spot",
            }
        return {
            "across_position_approaches": spoken(table[ref]),
            "polynomial_continuity": "nearby positions give nearby heights",
        }
    if action == "derivative_value":
        return {
            "name": "derivative",
            "meaning": "local slope from the limiting height-change per step",
        }
    if action == "result":
        result = claim.rhs_ref if isinstance(claim, Equality) else claim.expected_ref
        return {
            "value": spoken(table[result]),
            "meaning": quantity(lesson),
            **({"new_name": "secant slope"} if mode == "secant" and prefix == "worked" else {}),
            **(
                {"interpretation": "up for each one across, averaged over this whole stretch"}
                if mode == "secant"
                else {}
            ),
        }
    if action in {"formula", "substitute"} and mode == "secant":
        return {
            "height_difference": spoken(table[claims[prefix + ".rise"].rhs_ref]),
            "across_change": spoken(table[claims[prefix + ".run"].rhs_ref]),
            "division_meaning": "height change for each one across, averaged over the whole interval",
            "reason_for_division": "scale both changes to one across so different stretches can be compared fairly",
        }
    if action in {"formula", "substitute"} and isinstance(claim, PolynomialLimit):
        return {
            "height_rule": spoken(table[claim.expression_ref]),
            "input": spoken(table[claim.approach]),
            "polynomial_continuity": "the curve has no gap here, so nearby inputs give nearby heights",
            "method": "substitution into this continuous rule",
            "limiting_height": "equals the height at the exact approached position",
            "nearby_heights": "can differ from that height; they get closer to it as positions get closer",
        }
    if action == "calculate":
        step = lesson.extensions["visual_math"]["calculation_steps"][ref][binding["step_index"]][
            "operation"
        ]
        return {
            "before": spoken(EXPR_ADAPTER.validate_python(step["before"])),
            "after": spoken(EXPR_ADAPTER.validate_python(step["after"])),
        }
    raise ReelError(
        "story_fact_unsupported", "No trusted mathematical fact for this story action", 4
    )


def brief(lesson):
    mode = blueprint(lesson)["mode"]
    if mode == "power_rule":
        from .power_rule import check_proof
        n, coefficient = check_proof(lesson)
        return {"subject": mode, "power": n, "coefficient": str(coefficient), "story_flow": "Ask where the rule coefficient comes from; identify equal factors; choose one step factor in turn while the others remain; collect those contributions; include mixed terms; divide by a nonzero step; shrink it so the extra step factors vanish; name the derivative rule and apply it at the worked and fresh positions.", "assumed_entry": "Derivative as local change per step and familiar polynomial multiplication; explain the NEW equal-factor reason, not an introductory slope lesson."}
    flows = {
        "secant": "A concrete question about the climb across a stretch; two known points; across and up changes; division as a per-one comparison; its average over the whole stretch, then the name secant slope; a new pair and short method-linked answer.",
        "polynomial_limit": "A question about the height a curve is heading toward; the worked position and height; why polynomial continuity connects nearby inputs and heights; movement toward the input; substitution and the limiting value; a new input and short answer.",
        "difference_quotient": "A question about steepness at one spot; position and height; height change divided by a nonzero across step gives an interval average; familiar algebra simplifies it; smaller steps isolate one spot; the limiting value is local slope, named derivative; a new spot repeats the method briefly.",
    }
    return {
        "subject": mode,
        **(
            {"concrete_setting": "an imaginary path: across location and height"}
            if mode == "secant"
            else {}
        ),
        "story_flow": flows[mode],
        **(
            {"continuity_distinction": "Exact equality applies to the LIMITING height: the height being approached equals the height at the exact input. Nearby heights may differ and get closer; do not describe them as equal to the point height."}
            if mode == "polynomial_limit"
            else {}
        ),
        "assumptions": lesson.extensions.get("teaching_plan", {}),
        "worked_points": endpoints(lesson, "worked"),
        "checkpoint_points": endpoints(lesson, "checkpoint"),
    }


def planning_speech_issues(text):
    if re.search(
        r"\b(?:opening question|answer revealed|final arithmetic|verified calculation|word target|visual cue|algebra is assumed support)\b|\bdo not give\b|\bkeep\b[^.!?]{0,45}\bvisible\b|\bthis is a fresh question\b|(?:^|[.!?]\s+)(?:Curve|Point|Result|Formula|Question|Answer):",
        text,
        re.I,
    ):
        return [
            "Write learner-facing speech, not planning notes. Remove labels such as Opening question/Answer revealed and instructions such as keep the calculation visible or do not give the answer. Explain the actual quantities and purpose in your own connected words."
        ]
    return []


def connected_speech_issues(lesson, narration, question, answer=""):
    issues = []
    if "?" not in narration:
        issues.append(
            "Begin with a short concrete question that the worked example answers, rather than only naming the topic."
        )
    if len(question) > 80:
        issues.append(
            "Ask the fresh checkpoint in at most 80 characters. Omit already-visible givens or repeated definitions; keep a complete natural question."
        )
    if re.search(r"\b(?:and|or|with|from|between|where|is|are)\s*\?$", question, re.I):
        issues.append(
            "Finish the checkpoint question coherently; never leave a hanging conjunction or an incomplete list to fit a length bound."
        )
    # An opening question about a rate does not explain the answer's meaning.
    # Bind the interpretation to the actual division/result passage.
    comparison = re.search(r"\bdivid\w*\b", narration, re.I)
    explained = narration[comparison.start() :] if comparison else ""
    if blueprint(lesson)["mode"] == "secant" and (
        not re.search(
            r"\b(?:each|every)\s+(?:one|unit)\s+across\b|\bper\s+(?:one|unit)\s+(?:across|horizontally)\b|\bper\s+(?:across|horizontal)\s+unit\b",
            explained,
            re.I,
        )
        or not re.search(r"\baverag\w*\b|\bwhole\s+(?:stretch|interval)\b", explained, re.I)
    ):
        issues.append(
            "In the DIVISION/RESULT passage, explain why dividing gives a fair per-one comparison and interpret the worked number as height change for each one across, averaged over the whole stretch. Putting per-one words only in the opening question does not explain the answer. Merely naming an average rate or secant slope gives no concrete meaning."
        )
    if blueprint(lesson)["mode"] == "polynomial_limit":
        from .intent import _coefficients

        varying = any(d > 0 and c for d, c in _coefficients(lesson.expression_table["fx"]).items())
        if varying:
            for sentence in re.split(r"(?<=[.!?])\s+", narration + " " + answer):
                match = re.search(
                    r"\b(?:heights?\s+(?:near|around)\b|nearby\s+heights?\b)[^.!?;,]{0,70}"
                    r"\b(?:(?:is|are|stays?|remains?)\s+(?:exactly\s+)?(?:the\s+)?(?:same|equal|identical)|equals?|matches?)\b",
                    sentence,
                    re.I,
                )
                if match and not re.search(r"\b(?:approaching|limiting)\s+$", sentence[:match.start()], re.I):
                    issues.append(
                        "Distinguish nearby heights from the LIMITING height. On this nonconstant polynomial, nearby heights need not equal the height at the exact position; they get closer to it as positions get closer. Substitution gives the limiting height, not an identical height throughout a nearby region."
                    )
                    break
    return issues
