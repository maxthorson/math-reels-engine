"""Regressions from ordinary native prompts, not synthetic success claims."""

from copy import deepcopy

import pytest

from math_reels.errors import ReelError
from math_reels.intent import MathIntent
from math_reels.request_math import check_intent, constraints


def intent(function, mode="difference_quotient"):
    return MathIntent(mode=mode, function=function, worked_inputs=[3], checkpoint_inputs=[4], title="Local slope", concept_id="local.slope", objective="Explain local slope", summary="A limiting rate.")


def test_actual_changed_function_and_rule_shortcut_are_rejected_without_mutation():
    prompt = "Explain why the derivative of x squared gives its local slope. Include one small worked example and a fresh checkpoint."
    required = constraints(prompt)
    square = {"op": "pow", "base": {"op": "symbol", "name": "x"}, "exponent": 2}
    changed = intent({"op": "add", "args": [square, {"op": "integer", "value": 1}]})
    before = deepcopy(changed.model_dump())
    with pytest.raises(ReelError, match="selected function differs"):
        check_intent(changed, required)
    assert changed.model_dump() == before
    with pytest.raises(ReelError, match="WHY"):
        check_intent(intent(square, "derivative"), required)
    # Equivalent, redundant input presentation is allowed and later normalized.
    check_intent(intent({"op": "mul", "args": [{"op": "symbol", "name": "x"}, {"op": "symbol", "name": "x"}, {"op": "integer", "value": 1}]}), required)


def test_explicit_offset_and_negative_polynomials_are_preserved():
    square = {"op": "pow", "base": {"op": "symbol", "name": "x"}, "exponent": 2}
    required = constraints("Explain the limit of x squared plus one as x approaches two.")
    check_intent(intent({"op": "add", "args": [square, {"op": "integer", "value": 1}]}, "polynomial_limit"), required)
    with pytest.raises(ReelError):
        check_intent(intent(square, "polynomial_limit"), required)
    negative = constraints("Use f(x) = -2x^3 + x - 1, at position two.")
    assert negative["function"]
    assert constraints("Explain why the slope is negative for the derivative of x squared at negative two.").get("mode") is None


@pytest.mark.parametrize("prompt", [
    "Explain the derivative of sine x.",
    "Use f(x)=x/unknown(x).",
    "Use f(x)=__import__('os').system('echo forbidden').",
    "Compare f(x)=x squared with the function x cubed.",
    "Use f(x)=" + "(" * 60 + "x" + ")" * 60,
])
def test_unsupported_or_ambiguous_notation_is_never_partially_claimed(prompt):
    assert "function" not in constraints(prompt)


def test_repair_retains_the_connections_it_previously_fixed():
    from math_reels.prose_edits import targeted_edit_schema

    draft = {"narration": "At three, height is nine. With a nonzero step, familiar algebra simplifies the average slope to six plus the step. The limit is six, the derivative.", "question": "What slope at four?", "answer": "The average rate eight plus step approaches eight, its derivative."}
    _, targets = targeted_edit_schema(draft, ["Before the limit, recall the average-rate connection."])
    repair = next(t for t in targets if t["field"] == "narration")
    assert "ALL three" in repair["reason"]
    assert "nonzero" in repair["reason"] and "height change" in repair["reason"]
    assert repair["suggested_words"] >= 26
    # Preserve existing downstream simplification instead of appending it twice.
    draft["narration"] = "At three, height is nine. Height change over step gives average slope. Algebra simplifies this rate to six plus step. Shrinking gives a limit of six, the derivative."
    _, targets = targeted_edit_schema(draft, ["Recall the average-rate connection and say NONZERO."])
    assert "DO NOT repeat" in targets[0]["reason"]


def test_missing_spoken_limit_value_is_a_source_repair_not_a_mapper_loop():
    from math_reels.intent import compile_intent
    from math_reels.narrative_language import causal_source_issues
    from math_reels.planning import make_lesson
    from math_reels.prose_edits import targeted_edit_schema

    lesson = make_lesson(compile_intent(intent({"op": "pow", "base": {"op": "symbol", "name": "x"}, "exponent": 2})))
    prose = "At position three, height is nine. Height change over nonzero step gives average slope. Algebra simplifies it to six plus step. Shrink the interval: the line approaches the tangent. The limit is the derivative, giving local slope."
    answer = "The average rate eight plus step has limit eight, the derivative."
    issues = causal_source_issues(lesson, prose, answer)
    assert any("worked limiting-value clause" in item for item in issues)
    _, targets = targeted_edit_schema({"narration": prose, "question": "What slope at four?", "answer": answer}, issues)
    assert targets[0]["original"].startswith("The limit")
    assert not causal_source_issues(lesson, prose.replace("The limit is the derivative", "The limit is six, the derivative"), answer)


def test_scalar_rate_is_not_a_tangent_line_and_repair_targets_the_actual_error():
    from math_reels.intent import compile_intent
    from math_reels.narrative_language import causal_source_issues
    from math_reels.planning import make_lesson
    from math_reels.prose_edits import targeted_edit_schema

    lesson = make_lesson(compile_intent(intent({"op": "pow", "base": {"op": "symbol", "name": "x"}, "exponent": 2})))
    prose = "Height change over a nonzero step gives average slope. Algebra simplifies it to six plus step. As the step shrinks, the average slope approaches the tangent line. Its limit is six, the derivative."
    answer = "The average rate eight plus step has limit eight, the derivative and the local tangent."
    issues = causal_source_issues(lesson, prose, answer)
    assert any("scalar-line mismatch" in issue for issue in issues)
    assert any("geometric tangent line" in issue for issue in issues)
    _, targets = targeted_edit_schema({"narration": prose, "question": "What slope at four?", "answer": answer}, issues)
    assert len(targets) == 2
    assert targets[0]["original"].startswith("As the step")
    corrected = prose.replace("average slope approaches the tangent line", "connecting line approaches the tangent line")
    assert not causal_source_issues(lesson, corrected, answer.replace("local tangent.", "local tangent slope."))


def test_missing_derivative_name_repairs_the_rule_instead_of_the_opening_question():
    from math_reels.prose_edits import targeted_edit_schema

    draft = {"narration": "Why does taking the derivative find slope? Connect two points. The rule is double the position.", "question": "What slope at four?", "answer": "Double four gives eight."}
    _, targets = targeted_edit_schema(draft, ["Name the derivative explicitly and explain its local slope meaning."])
    assert targets[0]["original"] == "The rule is double the position."


def test_spoken_notation_error_repairs_only_the_source_passage_containing_it():
    from math_reels.prose_edits import targeted_edit_schema

    draft = {"narration": "Compute the secant slope of f of x equals x squared. At position one the height is one. The average rate is four.", "question": "What slope at four?", "answer": "The average slope is six."}
    _, targets = targeted_edit_schema(draft, ["Describe quantities in ordinary words; never x equals or f of x."])
    assert len(targets) == 1
    assert targets[0]["original"] == "Compute the secant slope of f of x equals x squared."
    assert targets[0]["field"] == "narration"
