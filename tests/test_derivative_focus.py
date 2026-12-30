"""Teaching-route checks and independent polynomial gold, not learner evidence."""

from copy import deepcopy

import pytest
import sympy as sp

from math_reels.contracts import PolynomialDifferenceQuotient
from math_reels.errors import ReelError
from math_reels.intent import MathIntent, compile_intent
from math_reels.narrative import blueprint
from math_reels.planning import make_lesson
from math_reels.request_math import requested_derivative_focus
from math_reels.symbolic import expression
from math_reels.teaching import uses_concrete_quotient
from math_reels.validation import validate_lesson
from math_reels.video_pipeline import curriculum_for


@pytest.mark.parametrize("prompt", [
    "Explain derivatives as slope, with a numerical example.",
    "Teach me what the derivative means for x squared.",
    "Explain the derivative as tangent slope for f(x)=x squared at x=3.",
    "Explain what a derivative means and calculate a tiny example.",
    "Introduce local slope without symbolic algebra or a quotient.",
])
def test_ordinary_explanations_choose_local_meaning_without_a_magic_why(prompt):
    assert requested_derivative_focus(prompt) == "local_meaning"


@pytest.mark.parametrize(("prompt", "focus"), [
    ("Explain the power rule on x cubed.", "rule_explanation"),
    ("Explain the derivative formula and how to apply it.", "rule_explanation"),
    ("Calculate the derivative of x squared at three.", "rule_application"),
    ("Just differentiate x cubed.", "rule_application"),
    ("Find the derivative of x squared.", "rule_application"),
])
def test_explicit_rule_and_calculation_requests_keep_their_own_focus(prompt, focus):
    assert requested_derivative_focus(prompt) == focus


def selected_intent(function=None, mode="derivative"):
    return MathIntent(
        mode=mode,
        function=function or {"op": "pow", "base": {"op": "symbol", "name": "x"}, "exponent": 2},
        worked_inputs=[3], checkpoint_inputs=[4], title="How steep here?",
        concept_id="derivative.meaning", objective="Understand steepness at one spot",
        summary="A numerical local slope example.", algebra_role="assumed_support",
    )


def test_meaning_route_preserves_requested_math_operation_and_verified_slope_references():
    intent = selected_intent()
    before = deepcopy(intent.model_dump())
    draft = compile_intent(intent, "concrete_beginner", "local_meaning")
    lesson = make_lesson(draft)
    assert intent.model_dump() == before and intent.mode == "derivative"
    assert uses_concrete_quotient(lesson)
    assert blueprint(lesson)["mode"] == "difference_quotient"
    assert len([b for p in blueprint(lesson)["phases"] for b in p]) == 12
    assert expression(lesson.expression_table["worked.slope.value"]) == 6
    assert expression(lesson.expression_table["checkpoint.slope.value"]) == 8
    assert lesson.extensions["teaching_plan"]["derivative_focus"] == "local_meaning"
    assert "Tangent line intuition" not in draft.prerequisite_titles
    assert "Secant slope" not in draft.prerequisite_titles
    assert draft.teaching_plan.assumption_basis == "curriculum_stage_proposal_not_student_assessment"
    report = validate_lesson(lesson, curriculum_for(draft), calculus=True)
    assert report.passed, report


@pytest.mark.parametrize("function", [
    {"op": "integer", "value": 5},
    {"op": "mul", "args": [{"op": "integer", "value": -2}, {"op": "symbol", "name": "x"}]},
    {"op": "pow", "base": {"op": "symbol", "name": "x"}, "exponent": 3},
    {"op": "add", "args": [
        {"op": "mul", "args": [{"op": "rational", "numerator": 1, "denominator": 2}, {"op": "pow", "base": {"op": "symbol", "name": "x"}, "exponent": 2}]},
        {"op": "integer", "value": -1},
    ]},
])
def test_internal_quotient_method_agrees_with_independent_derivative_gold(function):
    intent = selected_intent(function)
    draft = compile_intent(intent, "concrete_beginner", "local_meaning")
    x = sp.Symbol("x", real=True)
    gold = sp.diff(expression(intent.function), x)
    table = draft.expression_table
    for prefix, at in [("worked", 3), ("checkpoint", 4)]:
        expected = gold.subs(x, at)
        assert expression(table[prefix + ".slope.value"]) == expected
        assert expression(table[prefix + ".limit"]) == expected
    assert len(draft.domains["nonzero_h"].excluded) == 1
    assert expression(draft.domains["nonzero_h"].excluded[0]) == 0
    assert sum(isinstance(c, PolynomialDifferenceQuotient) for c in draft.claims) == 2
    if not gold.free_symbols:
        assert not uses_concrete_quotient(make_lesson(draft))


def test_legacy_calls_and_explicit_rules_keep_their_original_calculation_route():
    for focus in [None, "rule_application"]:
        draft = compile_intent(selected_intent(), "concrete_beginner", focus)
        lesson = make_lesson(draft)
        assert blueprint(lesson)["mode"] == "derivative"
        assert not any(isinstance(c, PolynomialDifferenceQuotient) for c in draft.claims)
        assert expression(draft.expression_table["worked.slope.value"]) == 6


def test_symbolic_definition_retains_its_required_quotient_even_with_rule_focus():
    focus = requested_derivative_focus("Show the nonzero-increment quotient for the derivative definition.")
    assert focus == "definition"
    draft = compile_intent(selected_intent(mode="difference_quotient"), "concept_first", "rule_application")
    assert draft.teaching_plan.derivative_focus == "definition"
    assert any(isinstance(c, PolynomialDifferenceQuotient) for c in draft.claims)


def test_non_derivative_topics_do_not_acquire_a_derivative_teaching_focus():
    draft = compile_intent(selected_intent(mode="polynomial_limit"), "concrete_beginner", "local_meaning")
    assert draft.teaching_plan.derivative_focus is None
    assert blueprint(make_lesson(draft))["mode"] == "polynomial_limit"


def test_unknown_focus_cannot_silently_choose_a_proof_method():
    with pytest.raises(ReelError, match="Unknown derivative teaching focus"):
        compile_intent(selected_intent(), "concrete_beginner", "unverified_shortcut")
