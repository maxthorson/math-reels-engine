import pytest

from math_reels.contracts import Integer, Pow
from math_reels.errors import ReelError
from math_reels.fixtures import secant_fixture
from math_reels.planning import check_checkpoint
from math_reels.symbolic import latex_node


def test_checkpoint_accepts_verified_composite_constant():
    lesson, _ = secant_fixture()
    lesson.expression_table["three"] = lesson.expression_table["checkpoint_slope"]
    assert check_checkpoint(lesson)
    lesson.checkpoint.answer = "5"
    with pytest.raises(ReelError, match="Checkpoint answer"):
        check_checkpoint(lesson)


def test_negative_power_and_arithmetic_display_are_not_simplified_away():
    node = Pow(op="pow", base=Integer(op="integer", value=-3), exponent=2)
    assert latex_node(node) == r"\left(-3\right)^{2}"
    lesson, _ = secant_fixture()
    assert latex_node(lesson.expression_table["slope"]) == r"\frac{9-1}{2}"


def test_calculus_gold_cases_and_limit_display():
    from math_reels.contracts import Derivative, LessonPlan, PolynomialLimit
    from math_reels.creative import EquationLine
    from math_reels.symbolic import equation_tex
    from math_reels.validation import check_claim

    lesson, _ = secant_fixture()
    data = lesson.model_dump(mode="json")
    data["expression_table"]["df"] = {
        "op": "mul",
        "args": [{"op": "integer", "value": 2}, {"op": "symbol", "name": "x"}],
    }
    data["expression_table"]["two"] = {"op": "integer", "value": 2}
    derivative = Derivative(
        claim_id="gold.derivative",
        claim_type="derivative",
        expression_ref="fx",
        variable="x",
        expected_ref="df",
        domain_ref="real_x",
    )
    limit = PolynomialLimit(
        claim_id="gold.limit",
        claim_type="polynomial_limit",
        expression_ref="fx",
        variable="x",
        approach="two",
        expected_ref="four",
        domain_ref="real_x",
    )
    data["claims"] += [derivative.model_dump(), limit.model_dump()]
    lesson = LessonPlan.model_validate(data)
    assert check_claim(lesson, derivative, calculus=True).verdict == "verified"
    wrong = lesson.model_copy(deep=True)
    wrong.claims[-2] = derivative.model_copy(update={"expected_ref": "four"})
    assert check_claim(wrong, wrong.claims[-2], calculus=True).verdict == "false"
    assert check_claim(lesson, limit, calculus=True).verdict == "verified"
    line = EquationLine(left_ref="fx", right_ref="four", claim_ids=["gold.limit"])
    assert r"\lim_{x\to 2}" in equation_tex(line, lesson)


def test_validation_checkpoint_never_accepts_unknown_false_or_missing_claims(tmp_path):
    from math_reels.contracts import ClaimResult, Ref, ValidationReport
    from math_reels.io import read_json
    from math_reels.validation import stage_report

    unknown = ClaimResult(
        claim_id="c1",
        verdict="unknown",
        method="timeout",
        domain_checked=False,
        evidence="A real worker deadline is unresolved, never a pass",
        elapsed_ms=10000.0,
    )
    report = ValidationReport(
        id="validation.test",
        lesson_ref=Ref(id="lesson.test"),
        passed=False,
        claim_results=[unknown],
        errors=["c1:unknown"],
        warnings=[],
    )
    with pytest.raises(ReelError) as error:
        stage_report(report, tmp_path / "unknown", {"c1"})
    assert error.value.code == "math_validation_unknown"
    assert read_json(tmp_path / "unknown/validation-report.json")["passed"] is False
    wrong = unknown.model_copy(update={"verdict": "false", "method": "exact_polynomial_identity"})
    report = report.model_copy(update={"claim_results": [wrong], "errors": ["c1:false"]})
    with pytest.raises(ReelError) as error:
        stage_report(report, tmp_path / "false", {"c1"})
    assert error.value.code == "math_validation_failed"
    verified = wrong.model_copy(update={"verdict": "verified", "domain_checked": True})
    report = report.model_copy(update={"passed": True, "claim_results": [verified], "errors": []})
    with pytest.raises(ReelError) as error:
        stage_report(report, tmp_path / "missing", {"c1", "c2"})
    assert error.value.code == "math_validation_failed"
