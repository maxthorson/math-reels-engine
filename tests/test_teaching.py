"""Curriculum-stage behavior; these fixtures do not assert learner mastery."""

from copy import deepcopy

import pytest

from math_reels.contracts import Integer
from math_reels.errors import ReelError
from math_reels.intent import MathIntent, compile_intent
from math_reels.narrative import assemble, blueprint, voice_brief
from math_reels.narrative_language import causal_source_issues
from math_reels.paragraph_story import writing_brief
from math_reels.planning import bind_storyboard, check_storyboard, make_lesson
from math_reels.validation import check_claim
from math_reels.visual_math import augment


def intent(role="assumed_support", mode="difference_quotient", exponent=2):
    return MathIntent(
        mode=mode,
        function={"op": "pow", "base": {"op": "symbol", "name": "x"}, "exponent": exponent},
        worked_inputs=[3], checkpoint_inputs=[4], title="Why slope", concept_id="why.slope",
        objective="Explain why the derivative gives local slope", summary="A limiting rate.",
        algebra_role=role,
    )


def test_entry_assumptions_are_portable_proposals_and_change_teaching_focus():
    draft = compile_intent(intent())
    lesson = make_lesson(draft)
    plan = lesson.extensions["teaching_plan"]
    assert plan == draft.teaching_plan.model_dump()
    assert plan["assumption_basis"] == "curriculum_stage_proposal_not_student_assessment"
    assert "Basic polynomial algebra" in draft.prerequisite_titles
    assert any("simplification" in skill for skill in plan["assumed_skills"])
    assert any("local tangent slope" in target for target in plan["teach_in_depth"])
    assert "90–110" in voice_brief(lesson)["word_budget"]
    assert "do not teach distribution or factoring" in str(writing_brief(lesson))
    detailed = make_lesson(compile_intent(intent("learning_target")))
    assert any("algebra transformations" in target for target in detailed.extensions["teaching_plan"]["teach_in_depth"])
    assert "105–120" in voice_brief(detailed)["word_budget"]


def test_brief_algebra_changes_choreography_without_dropping_formal_proofs():
    supporting = augment(make_lesson(compile_intent(intent())))
    detailed = augment(make_lesson(compile_intent(intent("learning_target"))))
    actions = [b["action"] for p in blueprint(supporting)["phases"] for b in p]
    assert len(actions) == 11
    assert actions.count("average_rate") == 1
    assert actions.count("quotient_simplify") == 2
    assert "quotient_step" not in actions
    assert len([b for p in blueprint(detailed)["phases"] for b in p]) == 20
    assert [c.model_dump() for c in supporting.claims] == [c.model_dump() for c in detailed.claims]
    steps = supporting.extensions["visual_math"]["quotient_steps"]["worked.quotient"]["steps"]
    # Algebra remains independently checked even when its six teaching beats are omitted.
    step = next(s for s in steps if s["kind"] == "distribute")
    proof = next(c for c in supporting.claims if c.claim_id == step["proof_claim_id"])
    assert check_claim(supporting, proof, calculus=True).verdict == "verified"
    supporting.expression_table[step["expression_ref"]] = Integer(op="integer", value=99)
    assert check_claim(supporting, proof, calculus=True).verdict == "false"


def test_new_concept_keeps_reasons_and_domain_without_reteaching_known_algebra():
    lesson = make_lesson(compile_intent(intent()))
    clauses = [
        ["Why local slope?", "At position three the height is nine, but height is not steepness."],
        ["Connect two points: their horizontal step and height change give average slope as rise over run."],
        ["For a nonzero step, familiar algebra simplifies that rate to six plus step."],
        ["Shrink the interval toward zero so the connecting line approaches the tangent:", "the limiting rate is six,", "the derivative, measuring local rather than average slope."],
        ["What is the local slope at four?"],
        ["Its simplified average rate is eight plus step;", "the limit is eight,", "the derivative there."],
    ]
    raw = {"title": "Local slope", "social_caption": "A limiting rate", "next_concept": "Negative slopes",
           "scenes": [{"heading": "Discovery", "beats": [{"text": t} for t in phase]} for phase in clauses]}
    narration = " ".join(t for phase in clauses[:-2] for t in phase)
    answer = " ".join(clauses[-1])
    assert causal_source_issues(lesson, narration, answer) == []
    assert causal_source_issues(lesson, narration.replace("give average slope as rise over run.", "give average slope as height change over horizontal step."), answer) == []
    skipped = narration.replace("For a nonzero step, familiar algebra simplifies that rate to six plus step.", "The average rate is six plus step.")
    issues = causal_source_issues(lesson, skipped, answer)
    assert any("visible simplification" in issue for issue in issues)
    from math_reels.prose_edits import targeted_edit_schema

    _, targets = targeted_edit_schema({"narration": skipped, "question": clauses[-2][0], "answer": answer}, [*issues, "Say NONZERO before division."])
    assert any(t["field"] == "narration" for t in targets)
    misleading = narration.replace("give average slope as rise over run.", "are proportional.")
    issues = causal_source_issues(lesson, misleading, answer)
    assert any("nonlinear curve" in issue for issue in issues)
    assert any("average-rate connection" in issue for issue in issues)
    assert any("identical factors" in issue for issue in causal_source_issues(make_lesson(compile_intent(intent("learning_target"))), narration, answer))
    story = assemble(raw, lesson)
    bind_storyboard(story, lesson)
    assert check_storyboard(story, make_lesson(compile_intent(intent()), story))
    assert "worked.quotient" in story.scenes[1].claim_ids
    assert story.scenes[2].beats[0].action == "quotient_simplify"
    bad = deepcopy(raw)
    bad["scenes"][2]["beats"][0]["text"] = clauses[2][0].replace("nonzero", "small")
    with pytest.raises(ReelError, match="NONZERO"):
        assemble(bad, lesson)


def test_routine_arithmetic_is_condensed_only_when_it_supports_the_objective():
    for role, expected in [("assumed_support", False), ("learning_target", True)]:
        lesson = make_lesson(compile_intent(intent(role, "derivative", 3)))
        actions = [b["action"] for p in blueprint(lesson)["phases"] for b in p]
        assert ("calculate" in actions) is expected
        assert "substitute" in actions and "result" in actions
        assert ("highlight" in actions) is expected


def test_polynomial_limit_explains_continuity_before_motion_and_can_end_on_answer():
    lesson = make_lesson(compile_intent(intent(mode="polynomial_limit")))
    phases = blueprint(lesson)["phases"]
    assert [b["action"] for b in phases[1]] == ["formula", "approach"]
    assert phases[-1][-1]["action"] == "result"
    assert all(b["action"] != "highlight" for b in phases[-1])
