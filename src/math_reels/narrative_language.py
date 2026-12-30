"""Partial language guards for observable omissions and action mismatches.

These are conservative editorial checks, not a proof of natural-language truth.
"""

import re
from fractions import Fraction

from .contracts import (
    Derivative,
    Equality,
    Evaluation,
    PolynomialDifferenceQuotient,
    PolynomialLimit,
)
from .errors import ReelError
from .teaching import uses_assumed_algebra, uses_concrete_quotient
from .visual_math import augment

NONZERO_CONDITION_PATTERN = (
    r"(?i:nonzero|(?:not|cannot|can't|isn't|isn’t|mustn't|mustn’t)(?: be| equal(?: to)?)? zero"
    r"|other than zero|zero (?:is excluded|is not allowed))"
)
DOMAIN_REMINDERS = (
    "Use a step that is not zero.",
    "The across step cannot be zero.",
    "The step must not be zero.",
)


def has_nonzero_condition(text):
    return bool(re.search(r"\b" + NONZERO_CONDITION_PATTERN + r"\b", text))


def causal_source_issues(lesson, narration, answer):
    issues = []
    if any(isinstance(c, Derivative) for c in lesson.claims):
        if re.search(r"\b(?:slope|rate)\s+(?:approach\w*|become\w*)\s+(?:(?:the|a)\s+)?tangent(?:\s+line)?[.!?]", narration, re.I):
            issues.append("Keep scalar and geometric quantities distinct: the connecting line approaches the tangent line; the average rate approaches the tangent SLOPE. Repair the scalar-line mismatch without adding an algebra lesson.")
        if re.search(r"\b(?:derivative|value)[^.!?]{0,40}\b(?:the|a) local tangent[.!?]", answer, re.I):
            issues.append("The answer value is a local tangent SLOPE, not a geometric tangent line. Shorten redundant wording if needed; do not drop slope from the explanation.")
    if not any(isinstance(c, PolynomialDifferenceQuotient) for c in lesson.claims):
        return issues
    if uses_concrete_quotient(lesson):
        return issues  # Concrete meaning/quantity checks live in beginner_story.
    lesson = augment(lesson)
    facts = lesson.extensions["visual_math"]["quotient_steps"]["worked.quotient"]
    square = any(s["kind"] == "product" for s in facts["steps"])
    supporting = uses_assumed_algebra(lesson)
    if supporting:
        from .intent import _coefficients

        nonlinear = any(d > 1 and c for d, c in _coefficients(lesson.expression_table["fx"]).items())
        if nonlinear and re.search(r"\bproportional\b", narration, re.I):
            issues.append("Do not call height change proportional to the horizontal step on this nonlinear curve. Describe a height difference; the average rate varies with the interval.")
        motion = re.search(r"\b(?:shrink\w*|slid\w*|approach\w*|closer)\b", narration, re.I)
        before_motion = narration[:motion.start()] if motion else narration
        if not re.search(r"\baverage\b", before_motion, re.I) or not re.search(r"rise over run|height (?:change|difference) over|divid\w*|ratio|per\s+(?:\w+\s+){0,2}step", before_motion, re.I):
            issues.append("Before the limit, briefly recall that height change divided by horizontal step is average slope. The new concept needs this average-rate connection, not a reteaching of arithmetic.")
        if not re.search(r"\bsimplif\w*\b|\bfamiliar algebra\b", before_motion, re.I):
            issues.append("Before shrinking the interval, briefly cue the visible simplification of the average rate using familiar algebra. Do not reteach distribution or factoring.")
        from .narrative_timing import aliases
        from .planning import ground_value

        limit = next(c for c in lesson.claims if isinstance(c, PolynomialLimit) and c.claim_id.startswith("worked."))
        limiting_text = narration[motion.start():] if motion else ""
        expected = Fraction(ground_value(lesson.expression_table[limit.expected_ref]))
        if not any(re.search(r"(?<!\w)" + re.escape(word) + r"(?!\w)", limiting_text, re.I) for word in aliases(expected)):
            issues.append(f"The worked limiting-value clause must state its verified value {expected} after describing the shrinking interval, before naming the derivative. A mapper cannot invent missing source words.")
    if square and not supporting:
        if not re.search(r"(?:identical|equal|same|two|both)\s+(?:\w+\s+){0,3}factors?|(?:multipl\w*|times)\s+(?:\w+\s+){0,8}itself", narration, re.I):
            issues.append("Explain that squaring multiplies two identical factors, not just that it creates cross terms.")
        if not re.search(r"\b(?:add|adding|sum|double|doubles|doubling|combine|combining|collect)\b", narration, re.I):
            issues.append("Explain adding the two matching cross terms; do not jump from their appearance to the simplified rate.")
    sentences = re.split(r"(?<=[.!?])\s+", narration)
    factoring_context = " ".join(
        " ".join(sentences[max(0, i - 1) : i + 1])
        for i, sentence in enumerate(sentences)
        if re.search(r"\bfactor", sentence, re.I)
    )
    if not supporting and not re.search(r"\b(?:common|contains?|containing)\b|\b(?:each|every|all)\b[^.!?]{0,60}\bterms?\b", factoring_context, re.I):
        issues.append("Explain why factoring works: every remaining term contains the step as a common factor.")
    rate = re.search(r"\b(?:rate|average|divid\w*|simplif\w*)\b", answer, re.I)
    limiting = re.search(r"\b(?:limit\w*|derivative)\b", answer, re.I)
    if not rate or (limiting and limiting.start() < rate.start()):
        issues.append("The short answer must describe its simplified average rate before the limit and named derivative, following the supplied checkpoint facts.")
    return issues


def check_action_cues(storyboard, lesson):
    from .beginner_story import contains_number
    from .planning import ground_value

    lesson = augment(lesson)
    table = lesson.expression_table
    claims = {c.claim_id: c for c in lesson.claims}
    quotients = lesson.extensions["visual_math"]["quotient_steps"]
    patterns = {
        "product": r"multipl|identical|itself|same|factors",
        "distribute": r"cross|each|both|every|distribut|terms?|contribution",
        "combine": r"\badd|doubl|combin|collect|\bsum",
        "cancel": r"cancel|subtract|start|initial|height",
        "factor": r"factor|common|contain|every|each|\ball\b|remaining",
    }
    issues = []
    for scene in storyboard.scenes:
        for beat in scene.beats:
            claim = claims.get(beat.target_ref)
            if beat.action in {"run", "rise"} and isinstance(claim, Equality):
                expected = ground_value(table[claim.rhs_ref])
                if not contains_number(beat.text, expected):
                    quantity = "across distance" if beat.action == "run" else "height DIFFERENCE, not the endpoint height"
                    issues.append(f"{beat.beat_id}: state the verified {quantity} {expected} in its own clause; preserve its quantity role.")
            if beat.action == "result" and isinstance(claim, Equality | Evaluation | PolynomialLimit):
                ref = claim.rhs_ref if isinstance(claim, Equality) else claim.expected_ref
                try:
                    expected = ground_value(table[ref])
                except ValueError:
                    expected = None  # Symbolic identities need their formal proof, not a fake scalar.
                if expected is not None and not contains_number(beat.text, expected):
                    issues.append(f"{beat.beat_id}: the result clause must state its exact verified value {expected}, not a different quantity or a decimal prefix.")
            if beat.action == "quotient_step":
                kind = quotients[beat.target_ref]["steps"][beat.step_index]["kind"]
                if kind in patterns and not re.search(patterns[kind], beat.text, re.I):
                    issues.append(f"{beat.beat_id}: anchor the {kind} visual to its own explanation, not a later operation: {beat.text!r}")
            elif beat.action in {"quotient_divide", "quotient_simplify"} and not re.search(
                r"divid|cancel|simplif|step|rate|ratio|average", beat.text, re.I
            ):
                issues.append(f"{beat.beat_id}: division/simplified-rate visual needs the corresponding rate or division words.")
    if issues:
        raise ReelError("anchor_semantics", "\n".join(issues), 4)
