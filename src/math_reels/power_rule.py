"""Exact equal-factor proof data for known monomial power-rule explanations."""

import re
from math import comb

from pydantic import TypeAdapter

from .contracts import Domain, Expr, SymbolDeclaration
from .errors import ReelError
from .io import digest
from .visual_math import ground, substitute


def uses_power_reason(lesson):
    return (
        lesson.extensions.get("teaching_plan", {}).get("power_rule_reason")
        == "equal_factor_contributions"
    )


def parameters(function):
    from .intent import _coefficients

    terms = {d: c for d, c in _coefficients(function).items() if c}
    if len(terms) != 1 or not 2 <= next(iter(terms)) <= 4:
        raise ReelError(
            "power_reason_unsupported",
            "The equal-factor explanation currently needs one monomial of degree two through four; the requested function is preserved, not replaced.",
            3,
        )
    degree, coefficient = next(iter(terms.items()))
    return degree, coefficient


def build_nodes(function):
    from .intent import _number

    n, coefficient = parameters(function)
    x, h = {"op": "symbol", "name": "x"}, {"op": "symbol", "name": "h"}

    def mul(*items):
        items = [v for v in items if v != _number(1)]
        return (
            items[0] if len(items) == 1 else {"op": "mul", "args": items} if items else _number(1)
        )

    def power(base, exponent):
        return (
            _number(1)
            if exponent == 0
            else base
            if exponent == 1
            else {"op": "pow", "base": base, "exponent": exponent}
        )

    def add(items):
        return items[0] if len(items) == 1 else {"op": "add", "args": items}

    factors = mul(_number(coefficient), *([x] * n))
    normal = mul(_number(coefficient), power(x, n))
    alternate = normal if digest(factors) == digest(function) else factors
    unit = mul(_number(coefficient), power(x, n - 1))
    first = mul(unit, h)
    leading = mul(_number(coefficient * n), power(x, n - 1), h)
    remainder = add(
        [
            mul(_number(coefficient * comb(n, k)), power(x, n - k), power(h, k - 2))
            for k in range(2, n + 1)
        ]
    )
    extra = mul(power(h, 2), remainder)
    rate_leading = mul(_number(coefficient * n), power(x, n - 1))
    rate_extra = mul(h, remainder)
    adapter = TypeAdapter(Expr)
    shifted = substitute(function, {"x": adapter.validate_python(add([x, h]))}).model_dump(
        mode="json"
    )
    single_shifted = mul(_number(coefficient), add([x, h]), power(x, n - 1))
    shifted_factors = mul(_number(coefficient), *([add([x, h])] * n))
    if digest(shifted_factors) == digest(shifted):
        shifted_factors = mul(_number(coefficient), power(add([x, h]), n))
    nodes = {
        "power.factors": alternate,
        "power.shifted": shifted,
        "power.shifted_factors": shifted_factors,
        "power.unit": unit,
        "power.unit_factors": mul(_number(coefficient), h, *([x] * (n - 1))),
        "power.first": first,
        "power.single_change": add([single_shifted, mul(_number(-1), normal)]),
        "power.repeated": add([first] * n),
        "power.leading": leading,
        "power.extra": extra,
        "power.change": add([shifted, mul(_number(-1), function.model_dump(mode="json"))]),
        "power.expanded": add([leading, extra]),
        "power.rate_leading": rate_leading,
        "power.rate_extra": rate_extra,
        "power.rate": add([rate_leading, rate_extra]),
        "power.factored": mul(h, add([rate_leading, rate_extra])),
        "power.zero": _number(0),
    }
    return {name: adapter.validate_python(value) for name, value in nodes.items()}


def proof_claims():
    from .contracts import Equality, PolynomialLimit

    records = [
        ("power.factorization", "fx", "power.factors", "real_x"),
        ("power.shifted_factorization", "power.shifted", "power.shifted_factors", "power.all"),
        ("power.single_factor", "power.single_change", "power.first", "power.all"),
        ("power.unit_factorization", "power.unit_factors", "power.first", "power.all"),
        ("power.contributions", "power.repeated", "power.leading", "power.all"),
        ("power.expansion", "power.change", "power.expanded", "power.all"),
        ("power.factor_step", "power.expanded", "power.factored", "power.all"),
    ]
    return [
        Equality(
            claim_id=cid, claim_type="equality", lhs_ref=left, rhs_ref=right, domain_ref=domain
        )
        for cid, left, right, domain in records
    ] + [
        PolynomialLimit(
            claim_id="power.limit",
            claim_type="polynomial_limit",
            expression_ref="power.rate",
            variable="h",
            approach="power.zero",
            expected_ref="df",
            domain_ref="power.all",
        )
    ]


def add_proof(draft):
    from .contracts import Evaluation
    from .intent import _number

    draft = draft.model_copy(deep=True)
    if draft.teaching_plan.algebra_role != "assumed_support":
        raise ReelError(
            "power_reason_scope",
            "This compact power-rule story assumes polynomial multiplication; a detailed algebra objective needs its own smaller lesson instead of being silently condensed.",
            3,
        )
    draft.expression_table.update(build_nodes(draft.expression_table["fx"]))
    draft.symbols.append(SymbolDeclaration(name="h"))
    draft.domains["power.all"] = Domain(symbols=["x", "h"])
    draft.domains["power.step"] = Domain(
        symbols=["h"], excluded=[TypeAdapter(Expr).validate_python(_number(0))]
    )
    draft.given_expression_refs.append("power.zero")
    draft.claims.extend(proof_claims())
    for prefix in ["worked", "checkpoint"]:
        at_ref = prefix + ".x"
        result_ref = "power." + prefix + ".unit"
        draft.expression_table[result_ref] = TypeAdapter(Expr).validate_python(
            _number(
                ground(
                    substitute(
                        draft.expression_table["power.unit"], {"x": draft.expression_table[at_ref]}
                    )
                )
            )
        )
        draft.claims.append(
            Evaluation(
                claim_id="power." + prefix + ".unit.eval",
                claim_type="evaluation",
                expression_ref="power.unit",
                substitutions={"x": at_ref},
                expected_ref=result_ref,
                domain_ref="real_x",
            )
        )
    # Revalidation enforces the same expression, node and source-claim budgets.
    draft.teaching_plan.power_rule_reason = "equal_factor_contributions"
    draft.teaching_plan.assumed_skills = [
        "Derivative as local height change per across step",
        "Polynomial multiplication and familiar simplification",
    ]
    draft.prerequisite_titles = ["Derivative as local change per step", "Polynomial multiplication"]
    draft.teaching_plan.teach_in_depth = [
        "Why each equal factor supplies one first-order contribution",
        "Why the other factors remain, lowering the power by one",
        "Why extra step factors vanish after division and taking the limit",
    ]
    draft.teaching_plan.brief_reminders = [
        "Keep the step nonzero during division; the polynomial extension supplies the limit.",
        "Show the compact expansion without reteaching every multiplication.",
    ]
    # Importing the model here keeps this helper independent of its caller.
    from .creative import MathDraft

    return MathDraft.model_validate(draft.model_dump(mode="json"))


def check_proof(lesson):
    """Bind every diagram identity and the division condition to checked data."""
    nodes = build_nodes(lesson.expression_table["fx"])
    claims = {c.claim_id: c for c in lesson.claims}
    for name, value in nodes.items():
        if name not in lesson.expression_table or digest(value) != digest(
            lesson.expression_table[name]
        ):
            raise ReelError("power_proof_binding", "Power-rule proof expressions changed", 4)
    for expected in proof_claims():
        if expected.claim_id not in claims or claims[expected.claim_id] != expected:
            raise ReelError("power_proof_binding", "Power-rule proof references changed", 4)
    from .contracts import Evaluation

    for prefix in ["worked", "checkpoint"]:
        expected = Evaluation(
            claim_id="power." + prefix + ".unit.eval",
            claim_type="evaluation",
            expression_ref="power.unit",
            substitutions={"x": prefix + ".x"},
            expected_ref="power." + prefix + ".unit",
            domain_ref="real_x",
        )
        if claims.get(expected.claim_id) != expected:
            raise ReelError(
                "power_proof_binding",
                "Per-factor numerical contributions need their own exact evaluation",
                4,
            )
    all_domain = lesson.domains.get("power.all")
    step = lesson.domains.get("power.step")
    if (
        not all_domain
        or all_domain.symbols != ["x", "h"]
        or all_domain.excluded
        or all_domain.interval is not None
    ):
        raise ReelError(
            "power_proof_domain",
            "Power-rule polynomial extension needs all real positions and steps",
            4,
        )
    if (
        not step
        or step.symbols != ["h"]
        or step.interval is not None
        or [ground(v) for v in step.excluded] != [0]
    ):
        raise ReelError(
            "power_proof_domain", "Dividing by the step requires exactly zero to be excluded", 4
        )
    return parameters(lesson.expression_table["fx"])


def phases(lesson):
    n, _ = check_proof(lesson)

    def a(action, target, index=None):
        return {"action": action, "target_ref": target, "step_index": index}

    return [
        [
            a("formula", "power.factorization"),
            a("transform", "power.factorization"),
            a("transform", "power.shifted_factorization"),
        ],
        [
            *[a("transform", "power.single_factor", j) for j in range(n)],
            a("transform", "power.contributions"),
            a("transform", "power.expansion"),
        ],
        [
            a("nonzero", "power.factor_step"),
            a("quotient_simplify", "power.factor_step"),
            a("transform", "power.limit"),
            a("formula", "derivative"),
        ],
        [a("substitute", "worked.slope.eval"), a("result", "worked.slope.eval")],
        [a("question", "checkpoint.slope.eval")],
        [a("substitute", "checkpoint.slope.eval"), a("result", "checkpoint.slope.eval")],
    ]


def cell_fact(lesson, binding):
    from .narrative import spoken

    n, coefficient = check_proof(lesson)
    action, ref = binding["action"], binding["target_ref"]
    table = lesson.expression_table

    def ordinary(name):
        return re.sub(r"\bx\b", "the position", spoken(table[name]))

    if ref == "power.factorization":
        if action != "formula":
            return {
                "multiplied_copies": n,
                "each_copy": "position",
                "constant_multiple": str(coefficient),
            }
        return {
            "unknown": "why this power gives this many derivative contributions",
            "power": n,
            "coefficient": str(coefficient),
        }
    if ref == "power.shifted_factorization":
        # The next phase introduces the height change; asking for it here too
        # spent the spare words of the longer fourth-power story.
        return {"every_copy_gains": "the same tiny step, all together"}
    if ref == "power.single_factor":
        if binding["step_index"]:
            return {
                "selected_factor": binding["step_index"] + 1,
                "same_contribution_as_previous": True,
            }
        return {
            "selected_factor": binding["step_index"] + 1,
            "step_source": "choose the tiny step from this one factor",
            "other_factors": n - 1,
            "other_factors_retain": "the original position",
            "contribution": ordinary("power.unit") + " times the step",
        }
    if ref == "power.contributions":
        return {
            "equal_contributions": n,
            "source": "one choice in each multiplied copy",
            "other_position_copies_remaining": n - 1,
        }
    if ref == "power.expansion":
        return {
            "height_change": "the equal one-step contributions plus extra mixed terms",
            "extra_terms": "contain at least two step factors",
        }
    if action == "nonzero":
        return {
            "step_domain": "not zero",
            "purpose": "divide height change by the step to measure average change per step",
        }
    if action == "quotient_simplify":
        # The division cell already names the average change. This cell owns
        # only the reason that the extra terms can later vanish.
        return {"after_division": "the extra terms still contain a step factor"}
    if ref == "power.limit":
        return {
            "extra_step_terms": "vanish as the step tends to zero",
            "what_is_left": ordinary("df"),
            "condition": "a limit of the polynomial extension, not division by zero",
        }
    if ref == "derivative":
        return {
            "name": "derivative",
            "rule": ordinary("df"),
            "why_coefficient": f"{n} equal places for a step",
            "why_exponent": f"the other {n - 1} position factors remain",
        }
    prefix = "checkpoint" if ref.startswith("checkpoint.") else "worked"
    if action == "question":
        return {"ask": "derivative at the new position", "new_position": ordinary("checkpoint.x")}
    if action == "substitute":
        return {"position": ordinary(prefix + ".x"), "method": "apply the same rule"}
    return {
        "value": ordinary(prefix + ".slope.value"),
        "meaning": "derivative, the local slope",
    }


def spoken_scaffolding(lesson, binding):
    """Small truthful connectors; the new-concept explanations stay AI-authored."""
    from .contracts import Integer
    from .narrative import spoken

    n, _ = check_proof(lesson)
    action, ref = binding["action"], binding["target_ref"]
    if ref == "power.factorization" and action == "formula":
        name = spoken(Integer(op="integer", value=n))
        return [f"Where does the extra factor of {name} come from?"]
    if ref == "power.single_factor" and binding["step_index"] > 1:
        # Continue the previous highlight instead of repeating it verbatim.
        return [f"So does the {('third', 'fourth')[binding['step_index'] - 2]}."]
    if ref == "power.single_factor" and binding["step_index"]:
        return ["The next copy contributes too.", "Another copy gives the same."]
    if action == "nonzero":
        return ["Compare height change per step.", "Divide height change by that step."]
    if ref == "derivative":
        return ["That local rate is the derivative.", "We call that local rate the derivative."]
    return None


def speech_issues(storyboard, lesson):
    from .beginner_story import contains_number

    n, _ = check_proof(lesson)
    text = " ".join(s.narration for s in storyboard.scenes[:-2])
    issues = []
    full_text = " ".join(s.narration for s in storyboard.scenes)
    if re.search(r"\b[xh]\b|\d[a-zA-Z]", full_text, re.I):
        issues.append(
            "Use position/step and ordinary spoken numbers, not x/h letters, x equals or compact formulas."
        )
    if re.search(
        r"\b(?:two|three|four|2|3|4)\s+(?:equal\s+)?contributions\s+(?:from|per|for)\s+(?:each|every)\b",
        full_text,
        re.I,
    ):
        issues.append(
            "There is ONE one-step contribution per copy, not several contributions from each copy; the factor count gives the total."
        )
    if not contains_number(text, n) or not re.search(r"\b(?:factors?|cop(?:y|ies))\b", text, re.I):
        issues.append(
            "Explain the verified number of equal factors; do not simply recite the power rule."
        )
    retained_copies = (
        r"\b(?:other|remaining)\b[^.!?]{0,50}\b(?:factors?|cop(?:y|ies))\b[^.!?]{0,40}\b(?:remain|stay|left|retain|kept)\b"
        r"|\b(?:keep|keeping|retain|retaining|leave|leaving)\b[^.!?]{0,40}\b(?:other|remaining)\b[^.!?]{0,30}\b(?:factors?|cop(?:y|ies))\b"
        r"|\b(?:factors?|cop(?:y|ies))\b[^.!?]{0,25}\b(?:remain|are left|remaining)\b"
        r"|\bothers?\b[^.!?]{0,25}\b(?:stay|remain|retain|keep)\b[^.!?]{0,25}\bposition\b"
    )
    if not re.search(retained_copies, text, re.I):
        issues.append(
            "Explain that the other factors remain, which is why the power decreases by one."
        )
    if not re.search(r"\b(?:extra|mixed|more than one|two or more)\b", text, re.I) or not re.search(
        r"vanish|disappear|tend|shrink|tiny|smaller", text, re.I
    ):
        issues.append(
            "Explain why extra step factors vanish as the step becomes tiny, after division."
        )
    if re.search(r"\b(?:taylor|first order|binomial coefficients?)\b", text, re.I):
        issues.append("Use ordinary factor/step language instead of unexplained advanced labels.")
    shifted = next(
        b.text
        for scene in storyboard.scenes
        for b in scene.beats
        if b.target_ref == "power.shifted_factorization"
    )
    quotient = next(
        b.text
        for scene in storyboard.scenes
        for b in scene.beats
        if b.action == "quotient_simplify"
    )
    if not re.search(r"\b(?:extra|mixed)\b", quotient, re.I):
        issues.append(
            "After division, say the EXTRA terms still contain a step factor; do not imply the whole average rate has that common factor."
        )
    if not re.search(
        r"\b(?:every|each|all)\b[^.!?]{0,25}\b(?:factors?|cop(?:y|ies))\b", shifted, re.I
    ):
        issues.append(
            "Say that every factor gains the step together before selecting contributions."
        )
    if re.search(
        r"\b(?:position|input)\b[^.!?]{0,60}\bstep\b[^.!?]{0,25}\b(?:becomes?|is|gives?)\s+(?:the\s+)?(?:new\s+)?height\b",
        shifted,
        re.I,
    ):
        issues.append(
            "Position plus step is the new input, not its height; the product gives the height."
        )
    return issues


def raw_speech_issues(data, lesson):
    """Report source meaning omissions alongside length errors, before synthesis."""
    from types import SimpleNamespace

    scenes = [
        SimpleNamespace(
            narration=" ".join(b["text"] for b in scene["beats"]),
            beats=[
                SimpleNamespace(
                    text=b["text"], target_ref=binding["target_ref"], action=binding["action"]
                )
                for b, binding in zip(scene["beats"], phase, strict=True)
            ],
        )
        for scene, phase in zip(data["scenes"], phases(lesson), strict=True)
    ]
    return speech_issues(SimpleNamespace(scenes=scenes), lesson)
