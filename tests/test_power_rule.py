"""Power-rule reasoning: independent identities, domain binding and story scope."""

from copy import deepcopy
from fractions import Fraction

import pytest
import sympy as sp

from math_reels.beginner_author import author
from math_reels.contracts import Integer
from math_reels.creative import Storyboard
from math_reels.errors import ReelError
from math_reels.intent import MathIntent, compile_intent
from math_reels.narrative import blueprint, phase_headings
from math_reels.planning import bind_storyboard, check_storyboard, make_lesson
from math_reels.power_rule import check_proof, uses_power_reason
from math_reels.symbolic import expression
from math_reels.validation import check_claim, validate_lesson
from math_reels.video_pipeline import curriculum_for
from math_reels.visual_math import augment


def draft(degree=3, coefficient=Fraction(1), role="assumed_support"):
    coefficient = Fraction(coefficient)
    function = {"op": "pow", "base": {"op": "symbol", "name": "x"}, "exponent": degree}
    if coefficient != 1:
        number = (
            {
                "op": "rational",
                "numerator": coefficient.numerator,
                "denominator": coefficient.denominator,
            }
            if coefficient.denominator != 1
            else {"op": "integer", "value": coefficient.numerator}
        )
        function = {"op": "mul", "args": [number, function]}
    intent = MathIntent(
        mode="derivative",
        function=function,
        worked_inputs=[2],
        checkpoint_inputs=[3],
        title="Why this power rule?",
        concept_id="power.rule",
        objective="Explain why the power rule works",
        summary="Equal factors give equal contributions.",
        algebra_role=role,
    )
    return compile_intent(intent, "concrete_beginner", "rule_explanation")


def raw_story(lesson):
    n, _ = check_proof(lesson)
    data = {
        "title": "Where does the coefficient come from?",
        "social_caption": "Equal factor contributions explain this power rule.",
        "next_concept": "Constant multiples",
        "scenes": [],
    }
    for heading, phase in zip(phase_headings(lesson), blueprint(lesson)["phases"], strict=True):
        beats = []
        for b in phase:
            ref, action = b["target_ref"], b["action"]
            if ref == "power.factorization":
                text = (
                    f"Why does this power bring down {n}?"
                    if action == "formula"
                    else f"It multiplies {n} equal position factors."
                )
            elif ref == "power.shifted_factorization":
                text = "Add a tiny step; every factor gains it."
            elif ref == "power.single_factor":
                text = f"Choose this factor's step, keeping the other {n - 1} factors."
            elif ref == "power.contributions":
                text = f"Those {n} contributions each keep the other factors."
            elif ref == "power.expansion":
                text = "Mixed terms also contain extra step factors."
            elif action == "nonzero":
                beats.append(
                    {
                        "domain_reminder": "The step must not be zero.",
                        "text": "Divide height change by the step.",
                    }
                )
                continue
            elif action == "quotient_simplify":
                text = "Extra terms still contain a step."
            elif ref == "power.limit":
                text = "As the step shrinks, extra terms vanish."
            elif ref == "derivative":
                text = "The derivative keeps those equal contributions."
            elif action == "question":
                text = "What is the derivative at position 3?"
            elif action == "substitute":
                text = "Use this position in the same rule."
            else:
                prefix = "checkpoint" if ref.startswith("checkpoint") else "worked"
                text = (
                    "The local slope is "
                    + str(expression(lesson.expression_table[prefix + ".slope.value"]))
                    + "."
                )
            beats.append({"text": text})
        data["scenes"].append({"heading": heading, "beats": beats})
    from math_reels.narrative import voice_brief
    from math_reels.power_rule import phases, spoken_scaffolding

    plan = voice_brief(lesson)
    for scene, phase, bindings in zip(
        data["scenes"], plan["steps_in_order"], phases(lesson), strict=True
    ):
        for beat, cue, binding in zip(
            scene["beats"], phase["spoken_clauses_in_order"], bindings, strict=True
        ):
            choices = spoken_scaffolding(lesson, binding)
            if choices:
                beat["text"] = choices[0]
            beat.update(visual_cue=cue["visible_step"], word_target=cue["suggested_spoken_words"])
    return data


@pytest.mark.parametrize(
    ("degree", "coefficient"), [(2, 1), (3, 1), (4, 1), (3, -2), (4, Fraction(1, 2))]
)
def test_equal_factor_identities_and_limit_match_independent_binomial_gold(degree, coefficient):
    d = draft(degree, coefficient)
    lesson = augment(make_lesson(d))
    assert len(d.claims) <= 16 and len(lesson.claims) <= 32
    assert uses_power_reason(lesson) and blueprint(lesson)["mode"] == "power_rule"
    x, h = sp.symbols("x h", real=True)
    a = sp.Rational(coefficient)
    gold = a * ((x + h) ** degree - x**degree)
    assert sp.expand(expression(lesson.expression_table["power.expanded"]) - gold) == 0
    assert sp.expand(expression(lesson.expression_table["power.rate"]) * h - gold) == 0
    assert (
        sp.expand(
            expression(lesson.expression_table["power.rate"]).subs(h, 0)
            - a * degree * x ** (degree - 1)
        )
        == 0
    )
    for prefix, at in [("worked", 2), ("checkpoint", 3)]:
        assert expression(lesson.expression_table["power." + prefix + ".unit"]) == a * at ** (
            degree - 1
        )
    for claim in [c for c in lesson.claims if c.claim_id.startswith("power.")]:
        assert check_claim(lesson, claim, calculus=True).verdict == "verified", claim.claim_id


def test_complete_cubic_lesson_passes_independent_validation_and_stays_within_bounds():
    d = draft()
    lesson = augment(make_lesson(d))
    report = validate_lesson(lesson, curriculum_for(d), calculus=True)
    assert report.passed, report
    assert d.teaching_plan.derivative_focus == "rule_explanation"
    assert "Derivative as local change per step" in d.prerequisite_titles
    assert d.checkpoint.answer == "27"


@pytest.mark.parametrize(
    "change", ["zero_allowed", "missing_unit_proof", "wrong_limit_reference", "missing_identity"]
)
def test_true_identities_cannot_waive_domain_or_proof_dependencies(change):
    lesson = augment(make_lesson(draft()))
    if change == "zero_allowed":
        lesson.domains["power.step"].excluded = []
    elif change == "missing_unit_proof":
        lesson.claims = [c for c in lesson.claims if c.claim_id != "power.worked.unit.eval"]
    elif change == "wrong_limit_reference":
        next(c for c in lesson.claims if c.claim_id == "power.limit").expected_ref = "fx"
    else:
        lesson.claims = [c for c in lesson.claims if c.claim_id != "power.expansion"]
    with pytest.raises(ReelError, match="Power-rule|Dividing|Per-factor"):
        check_proof(lesson)


def test_incorrect_extra_term_fails_independent_math_and_template_binding():
    lesson = augment(make_lesson(draft()))
    lesson.expression_table["power.expanded"] = Integer(op="integer", value=999)
    claim = next(c for c in lesson.claims if c.claim_id == "power.expansion")
    assert check_claim(lesson, claim, calculus=True).verdict == "false"
    with pytest.raises(ReelError, match="expressions changed"):
        check_proof(lesson)


def test_writer_words_bind_to_all_factor_steps_without_new_actions_or_raw_tex(tmp_path):
    d = draft()
    lesson = augment(make_lesson(d))
    raw = raw_story(lesson)

    def ask(system, user, work, schema):
        assert user["facts_and_purpose"]["subject"] == "power_rule"
        assert "Every factor gains" in user["power_reason_precision"]
        return deepcopy(raw), {"backend": "unit_fixture"}

    story, stats = author(ask, lesson, tmp_path, [], {})
    bind_storyboard(story, lesson)
    story = Storyboard.model_validate(story.model_dump(mode="json"))
    assert check_storyboard(story, lesson)
    assert stats["output_transport"] == "fact_cue_echo_with_domain_choice"
    factors = [
        b for scene in story.scenes for b in scene.beats if b.target_ref == "power.single_factor"
    ]
    assert [b.step_index for b in factors] == [0, 1, 2]
    assert len(story.scenes) == 6 and max(len(s.equations) for s in story.scenes) <= 3


@pytest.mark.parametrize("degree", [0, 1, 5])
def test_unsupported_explanation_scope_is_reported_without_substituting_a_function(degree):
    with pytest.raises(ReelError, match="monomial of degree two through four"):
        draft(degree)


def test_explicit_detailed_algebra_is_not_silently_treated_as_familiar_support():
    with pytest.raises(ReelError, match="detailed algebra objective"):
        draft(role="learning_target")


def test_power_cells_share_a_small_connected_budget_and_bound_input_meaning(tmp_path):
    from math_reels.narrative import voice_brief
    from math_reels.power_rule import speech_issues

    lesson = augment(make_lesson(draft()))
    plan = voice_brief(lesson)
    quotas = [
        cell["suggested_spoken_words"]
        for phase in plan["steps_in_order"]
        for cell in phase["spoken_clauses_in_order"]
    ]
    assert sum(quotas) == 116
    assert [
        cell["suggested_spoken_words"]
        for cell in plan["steps_in_order"][1]["spoken_clauses_in_order"][:3]
    ] == [10, 4, 4]

    def ask(system, user, work, spec):
        domain = spec["$defs"]["NarrativeScene3"]["properties"]["beats"]["prefixItems"][0]
        assert domain["properties"]["text"]["maxLength"] > 0
        assert "domain_reminder" in domain["required"]
        assert "3–4 words" in user["cell_instruction"]
        return raw_story(lesson), {"backend": "handwritten_unit_fixture"}

    story, _ = author(ask, lesson, tmp_path, [], {})
    changed = story.model_copy(deep=True)
    beat = next(
        b
        for scene in changed.scenes
        for b in scene.beats
        if b.target_ref == "power.shifted_factorization"
    )
    beat.text = "Position plus a tiny step becomes the new height."
    problems = speech_issues(changed, lesson)
    assert any("new input" in p for p in problems)
    assert any("every factor" in p for p in problems)


def test_overlength_power_repair_reports_meaning_errors_together(tmp_path):
    lesson = augment(make_lesson(draft()))
    raw = raw_story(lesson)
    raw["scenes"][0]["beats"][2]["text"] = "The new input is x plus a step."
    raw["scenes"][1]["beats"][0]["text"] += " " + "Long explanatory words " * 70

    def ask(*_):
        return raw, {"backend": "handwritten_unit_fixture"}

    with pytest.raises(ReelError) as caught:
        author(ask, lesson, tmp_path, [], {})
    message = str(caught.value)
    assert "spoken words" in message
    assert "every factor" in message
    assert "x/h letters" in message


@pytest.mark.parametrize("field", ["visual_cue", "word_target"])
def test_power_echo_cannot_change_compiler_facts_or_guidance(tmp_path, field):
    lesson = augment(make_lesson(draft()))
    raw = raw_story(lesson)
    beat = raw["scenes"][1]["beats"][0]
    beat[field] = {"other_factors": 99} if field == "visual_cue" else 99

    def ask(*_):
        return raw, {"backend": "handwritten_unit_fixture"}

    with pytest.raises(ReelError, match="fixed power-rule facts or word guidance changed"):
        author(ask, lesson, tmp_path, [], {})


@pytest.mark.parametrize(
    ("phrase", "accepted"),
    [
        ("The others stay as the original position.", True),
        ("The other two retain the original position.", True),
        ("Two position copies remain.", True),
        ("Keep the other position factors.", True),
        ("The other copies all gain the step.", False),
    ],
)
def test_retained_factor_reason_accepts_meaningful_wording(phrase, accepted):
    from math_reels.power_rule import raw_speech_issues

    lesson = augment(make_lesson(draft()))
    raw = raw_story(lesson)
    for beat in raw["scenes"][1]["beats"][:-1]:
        beat["text"] = "An equal contribution."
    raw["scenes"][1]["beats"][0]["text"] = phrase
    problems = raw_speech_issues(raw, lesson)
    assert (not any("other factors remain" in p for p in problems)) is accepted


def test_step_factor_belongs_to_the_extra_part_after_division():
    from math_reels.power_rule import raw_speech_issues

    lesson = augment(make_lesson(draft()))
    raw = raw_story(lesson)
    raw["scenes"][2]["beats"][1]["text"] = "The average change includes a step factor."
    assert any("EXTRA terms" in p for p in raw_speech_issues(raw, lesson))


@pytest.mark.parametrize(("scene", "beat"), [(0, 0), (1, 1), (2, 0), (2, 3)])
def test_compiler_spoken_scaffolds_are_enforced_without_decoder(tmp_path, scene, beat):
    lesson = augment(make_lesson(draft()))
    raw = raw_story(lesson)
    raw["scenes"][scene]["beats"][beat]["text"] = "A replacement not owned by the compiler."
    with pytest.raises(ReelError, match="compiler-owned spoken scaffold changed"):
        author(lambda *_: (raw, {"backend": "unit_fixture"}), lesson, tmp_path, [], {})


@pytest.mark.parametrize(
    ("phrase", "wrong"),
    [
        ("Three equal contributions from each copy.", True),
        ("Three contributions, one from each copy.", False),
        ("Each of the three copies gives one contribution.", False),
    ],
)
def test_factor_count_is_the_total_not_the_amount_from_each_copy(phrase, wrong):
    from math_reels.power_rule import raw_speech_issues

    lesson = augment(make_lesson(draft()))
    raw = raw_story(lesson)
    raw["scenes"][1]["beats"][3]["text"] = phrase
    problems = raw_speech_issues(raw, lesson)
    assert any("ONE one-step contribution" in p for p in problems) is wrong


@pytest.mark.parametrize("degree", [2, 3, 4])
def test_each_power_cell_owns_only_the_fact_it_must_speak(degree):
    from math_reels.narrative import voice_brief

    phases = voice_brief(augment(make_lesson(draft(degree))))["steps_in_order"]
    cells = [phase["spoken_clauses_in_order"] for phase in phases]
    # Asking for the height comparison or the average rate in these cells made
    # real cube and fourth-power drafts run long or omit the required reason.
    assert set(cells[0][2]["visible_step"]) == {"every_copy_gains"}
    assert cells[2][1]["visible_step"] == {
        "after_division": "the extra terms still contain a step factor"
    }
    assert "height_change" in cells[1][-1]["visible_step"]
    assert "average change per step" in cells[2][0]["visible_step"]["purpose"]
    assert sum(c["suggested_spoken_words"] for phase in cells for c in phase) == 104 + 4 * degree


def test_fourth_power_highlights_continue_without_repeating_the_same_line():
    from math_reels.power_rule import phases, spoken_scaffolding

    lesson = augment(make_lesson(draft(4)))
    choices = [spoken_scaffolding(lesson, b) for b in phases(lesson)[1][:4]]
    assert choices[0] is None
    assert len(choices[1]) == 2
    assert choices[2:] == [["So does the third."], ["So does the fourth."]]
