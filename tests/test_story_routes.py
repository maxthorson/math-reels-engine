"""Observed narration/layout routing regressions; fixtures are not AI evidence."""

from copy import deepcopy
from fractions import Fraction

import pytest

from math_reels.beginner_story import contains_number
from math_reels.errors import ReelError
from math_reels.intent import MathIntent, compile_intent
from math_reels.narrative import assemble, blueprint
from math_reels.paragraph_story import author
from math_reels.planning import bind_storyboard, check_storyboard, make_lesson
from math_reels.request_math import requested_explanation_style
from math_reels.teaching import uses_concrete_quotient
from math_reels.visual_math import augment


def plan(mode, function=None, worked=None, checkpoint=None, style="concrete_beginner"):
    intent = MathIntent(
        mode=mode,
        function=function or {"op": "pow", "base": {"op": "symbol", "name": "x"}, "exponent": 2},
        worked_inputs=worked or [1, 3],
        checkpoint_inputs=checkpoint or [2, 4],
        title="Compare changes",
        concept_id="compare.changes",
        objective="Understand the new quantity and its purpose",
        summary="Use known inputs and a fresh question.",
        algebra_role="assumed_support",
    )
    return augment(make_lesson(compile_intent(intent, explanation_style=style)))


def raw(phases):
    return {
        "title": "Compare a whole stretch",
        "social_caption": "Compare changes over an interval.",
        "next_concept": "Steepness at one spot",
        "scenes": [
            {"heading": "Compare changes", "beats": [{"text": text} for text in phase]}
            for phase in phases
        ],
    }


def secant_raw():
    return raw(
        [
            [
                "How much does this curve climb across a whole stretch?",
                "Compare the marked points.",
            ],
            ["They are two across,", "and eight higher."],
            [
                "Dividing eight by two compares the climb for each one across.",
                "That gives four over this whole stretch, called the secant slope.",
            ],
            ["What is the average climb between two and four across?"],
            [
                "Use twelve up over two across for the same comparison,",
                "giving six, the average over this new stretch.",
            ],
        ]
    )


def test_explicit_symbolic_quotient_stays_visible_without_reteaching_all_algebra():
    prompt = "Explain the derivative definition from first principles. Show the nonzero-increment quotient, keep h not equal to zero during cancellation, then take its limit."
    style = requested_explanation_style(prompt)
    lesson = plan("difference_quotient", worked=[1], checkpoint=[2], style=style)
    assert style == "concept_first" and not uses_concrete_quotient(lesson)
    assert lesson.extensions["teaching_plan"]["algebra_role"] == "assumed_support"
    assert "quotient_simplify" in [b["action"] for p in blueprint(lesson)["phases"] for b in p]
    assert (
        requested_explanation_style("Show the difference quotient for this polynomial.")
        == "concept_first"
    )
    assert (
        requested_explanation_style(
            "Explain why the derivative gives slope with a concrete example."
        )
        == "concrete_beginner"
    )
    assert (
        requested_explanation_style(
            "Show why derivatives give slope without symbolic algebra or a quotient."
        )
        == "concrete_beginner"
    )


def test_secant_author_binds_speech_directly_to_visual_cells(tmp_path):
    lesson = plan("secant")
    calls = []

    def ask(system, user, work, schema):
        calls.append(work.name)
        assert "imaginary curved hill" not in system
        assert user["facts_and_purpose"]["subject"] == "secant"
        assert isinstance(
            user["connected_story_plan"]["steps_in_order"][0]["spoken_clauses_in_order"][0][
                "visible_step"
            ],
            dict,
        )
        assert schema["x-guidance"]["whitespace_flexible"] is False
        first = next(iter(schema["$defs"].values()))["properties"]["beats"]["prefixItems"][0]
        assert first["properties"]["text"]["pattern"].endswith(r"\?$")
        question = list(schema["$defs"].values())[-2]["properties"]["beats"]["prefixItems"][0]
        assert set(question["properties"]) == {"text"}
        question_input = user["connected_story_plan"]["steps_in_order"][-2][
            "spoken_clauses_in_order"
        ][0]
        assert "given_points" not in question_input["visible_step"]
        assert question_input["suggested_spoken_words"] == 7
        return secant_raw(), {"backend": "fixture"}

    story, stats = author(ask, lesson, tmp_path, [], {})
    bind_storyboard(story, lesson)
    assert check_storyboard(story, lesson)
    assert calls == ["connected-story"] and stats["authoring"] == "connected_story_cells"
    assert any(c.startswith("checkpoint.") for c in story.scenes[-2].claim_ids)


def test_observed_endpoint_height_cannot_replace_the_vertical_difference():
    lesson = plan("secant")
    data = secant_raw()
    data["scenes"][1]["beats"][1]["text"] = "The vertical change is nine."
    with pytest.raises(ReelError, match="height DIFFERENCE"):
        assemble(data, lesson)
    data = secant_raw()
    data["scenes"][2]["beats"][1]["text"] = "The average is 4.1 over this stretch."
    with pytest.raises(ReelError, match="exact verified value"):
        assemble(data, lesson)


def test_limit_story_cells_preserve_continuity_then_movement_and_exact_answers(tmp_path):
    fx = {
        "op": "add",
        "args": [
            {"op": "pow", "base": {"op": "symbol", "name": "x"}, "exponent": 2},
            {"op": "integer", "value": 1},
        ],
    }
    lesson = plan("polynomial_limit", function=fx, worked=[2], checkpoint=[3])
    data = raw(
        [
            ["Which height is this curve heading toward?", "At two across, its height is five."],
            [
                "This polynomial curve is continuous, so nearby positions give nearby heights.",
                "Follow the curve as the position approaches two.",
            ],
            [
                "That lets us substitute two into the rule to find the approaching height.",
                "The height approaches five.",
            ],
            ["Where does the height approach at three across?"],
            ["Use the same continuous rule at three.", "It approaches ten."],
        ]
    )

    def ask(system, user, work, schema):
        return deepcopy(data), {"backend": "fixture"}

    story, stats = author(ask, lesson, tmp_path, [], {})
    bind_storyboard(story, lesson)
    assert check_storyboard(story, lesson) and stats["authoring"] == "connected_story_cells"
    assert [b.action for b in story.scenes[1].beats] == ["formula", "approach"]


def test_exact_decimal_word_aliases_do_not_accept_a_nearby_value():
    assert contains_number("It is one point five.", Fraction(3, 2))
    assert contains_number("It is minus zero point five.", Fraction(-1, 2))
    assert not contains_number("It is one point five.", Fraction(1))
    assert not contains_number("It is 1.5.", Fraction(1))
    assert not contains_number("It is minus six.", 6)
    assert not contains_number("It is -6.", 6)
    assert contains_number("It is minus six.", -6)
    assert not contains_number("It is one over two.", 1)
    assert not contains_number("It is one over two.", 2)
    assert contains_number("It is one over two.", Fraction(1, 2))
    assert contains_number("Four over this whole stretch.", 4)
    assert not contains_number("One point five.", 5)
    assert contains_number("At point five across.", 5)


def test_writer_cannot_change_input_facts_through_output_fields(tmp_path):
    def ask(system, user, work, schema):
        data = secant_raw()
        data["scenes"][1]["beats"][1]["visual_cue"] = {"height_difference": "9"}
        return data, {"backend": "fixture"}

    with pytest.raises(ReelError, match="Return only spoken text"):
        author(ask, plan("secant"), tmp_path, [], {})


def test_planning_directions_are_blocked_before_speech(tmp_path):
    def ask(system, user, work, schema):
        data = secant_raw()
        data["scenes"][0]["beats"][0]["text"] = "Opening question: how much does this curve climb?"
        return data, {"backend": "fixture"}

    with pytest.raises(ReelError, match="learner-facing speech"):
        author(ask, plan("secant"), tmp_path, [], {})


@pytest.mark.parametrize(
    ("field", "value"),
    [("title", ", "), ("title", "123"), ("social_caption", "..."), ("next_concept", " ! ")],
)
def test_observed_punctuation_only_cover_and_social_metadata_are_rejected(tmp_path, field, value):
    def ask(system, user, work, schema):
        data = secant_raw()
        data[field] = value
        return data, {"backend": "fixture"}

    with pytest.raises(ReelError, match=f"Give {field} informative ordinary words"):
        author(ask, plan("secant"), tmp_path, [], {})


@pytest.mark.parametrize(
    "sentence",
    [
        "The rule is continuous, so the height near 2 is the same as at 2.",
        "Because the curve has no gap, the height near 2 equals the height at 2.",
        "Nearby heights are exactly equal to the marked height.",
        "The height around two stays identical to its value there.",
    ],
)
@pytest.mark.parametrize("in_answer", [False, True])
def test_limit_does_not_equate_nearby_heights_with_the_point_height(sentence, in_answer):
    from math_reels.story_facts import connected_speech_issues

    lesson = plan("polynomial_limit", worked=[2], checkpoint=[3])
    issues = connected_speech_issues(
        lesson,
        "Which height do we approach? " + ("" if in_answer else sentence),
        "What height do we approach near three?",
        sentence if in_answer else "",
    )
    assert any("LIMITING height" in issue for issue in issues)


@pytest.mark.parametrize(
    "sentence",
    [
        "Nearby heights get closer to five as positions get closer to two.",
        "The limiting height equals the height at two because this polynomial is continuous.",
        "The approaching height near two is the same as the height at two.",
        "Heights near two are not identical to five; they approach five.",
    ],
)
def test_correct_continuity_explanations_keep_nearness_and_equality_distinct(sentence):
    from math_reels.story_facts import connected_speech_issues

    lesson = plan("polynomial_limit", worked=[2], checkpoint=[3])
    assert not connected_speech_issues(
        lesson, "Which height do we approach? " + sentence, "What happens near three?"
    )


def test_a_constant_polynomial_can_have_identical_nearby_heights():
    from math_reels.story_facts import connected_speech_issues

    lesson = plan("polynomial_limit", function={"op": "integer", "value": 5}, worked=[2], checkpoint=[3])
    assert not connected_speech_issues(
        lesson, "Which height? Nearby heights are the same because the rule is constant.", "What happens near three?"
    )


@pytest.mark.parametrize("function", [None, {"op": "integer", "value": 5}])
def test_formal_quotient_facts_cover_all_required_cells(function):
    from math_reels.story_facts import cell_fact, planning_speech_issues

    lesson = plan(
        "difference_quotient", function=function, worked=[1], checkpoint=[2], style="concept_first"
    )
    facts = [cell_fact(lesson, b) for p in blueprint(lesson)["phases"] for b in p]
    assert all(isinstance(fact, dict) and fact for fact in facts)
    assert any(
        fact.get("each_quotient_uses_a_nonzero_step") or fact.get("step_domain") == "not zero"
        for fact in facts
    )
    if function is not None:
        from math_reels.planning import ground_value

        assert ground_value(lesson.expression_table["worked.limit"]) == 0
    assert planning_speech_issues("Keep the verified calculation visible.")
    assert not planning_speech_issues(
        "Compare eight up with two across. Each one across gains four on average."
    )


def formal_raw():
    return raw(
        [
            ["How can we measure the steepness at one spot?", "At one across, the height is one."],
            [
                "With a step that is not zero, height change divided by step gives average steepness."
            ],
            ["Familiar algebra simplifies that average rate to two plus the step."],
            [
                "Shrinking the step toward zero focuses on one spot.",
                "The rate approaches two.",
                "That limiting local slope is called the derivative.",
            ],
            ["What is the derivative at two across?"],
            [
                "Simplify the average rate in the same way, giving four plus the step.",
                "Taking its limit gives four.",
                "Four is the derivative here.",
            ],
        ]
    )


def test_symbolic_story_requires_the_domain_reminder_before_cancellation(tmp_path):
    lesson = plan("difference_quotient", worked=[1], checkpoint=[2], style="concept_first")
    data = formal_raw()

    def ask(system, user, work, schema):
        cell = list(schema["$defs"].values())[1]["properties"]["beats"]["prefixItems"][0]
        assert set(cell["properties"]) == {"domain_reminder", "text"}
        assert "domain_reminder" in cell["required"]
        from math_reels.narrative_language import DOMAIN_REMINDERS

        assert cell["properties"]["domain_reminder"]["enum"] == list(DOMAIN_REMINDERS)
        data["scenes"][1]["beats"][0]["domain_reminder"] = DOMAIN_REMINDERS[0]
        fact = user["connected_story_plan"]["steps_in_order"][1]["spoken_clauses_in_order"][0][
            "visible_step"
        ]
        assert fact["step_domain"] == "not zero" and "undefined" in fact["reason_for_exclusion"]
        return deepcopy(data), {"backend": "fixture"}

    story, _ = author(ask, lesson, tmp_path, [], {})
    bind_storyboard(story, lesson)
    assert check_storyboard(story, lesson)


def test_observed_empty_rate_label_and_unfinished_question_are_rejected():
    from math_reels.story_facts import connected_speech_issues

    failures = connected_speech_issues(
        plan("secant"),
        "Imagine climbing a hill. Dividing height change by distance gives the average rate. The secant slope is four.",
        "Now compute the secant slope between positions 2 and 4, where heights are 4 and?",
    )
    assert any("concrete question" in p for p in failures)
    assert any("hanging conjunction" in p for p in failures)
    assert any("each one across" in p for p in failures)
    assert any(
        "80 characters" in p
        for p in connected_speech_issues(
            plan("secant"),
            "How much does this climb? Eight up over two across gives four for each one across, averaged over the stretch.",
            "What is the average height change per one across over this whole interval between the two new marked positions?",
        )
    )


def test_per_one_words_in_opening_question_do_not_explain_the_worked_answer():
    from math_reels.story_facts import connected_speech_issues

    text = "How much does the height change per one across over this stretch? From one to three, height goes from one to nine. Divide height difference by across change. The secant slope is four."
    failures = connected_speech_issues(
        plan("secant"), text, "What is the average climb between two and four across?"
    )
    assert any("DIVISION/RESULT" in p for p in failures)
    fixed = text.replace(
        "The secant slope is four.",
        "That gives four up for each one across, averaged over the whole stretch. This is the secant slope.",
    )
    assert not connected_speech_issues(
        plan("secant"), fixed, "What is the average climb between two and four across?"
    )


@pytest.mark.parametrize(
    "text",
    [
        "The step must not be zero.",
        "The step cannot be zero.",
        "The step is not equal to zero.",
        "The step is not equal zero.",
        "The step isn't zero.",
        "The step isn’t zero.",
        "Use a nonzero step.",
        "Use a step other than zero.",
        "Zero is excluded.",
    ],
)
def test_natural_nonzero_reminders_are_recognized(text):
    from math_reels.narrative_language import has_nonzero_condition

    assert has_nonzero_condition(text)


@pytest.mark.parametrize(
    "text",
    [
        "The step approaches zero.",
        "Divide by zero.",
        "The height is zero.",
        "Use nonzeroish values.",
    ],
)
def test_reaching_or_using_zero_is_not_a_domain_reminder(text):
    from math_reels.narrative_language import has_nonzero_condition

    assert not has_nonzero_condition(text)


def test_invalid_domain_choice_cannot_change_the_proved_condition(tmp_path):
    lesson = plan("difference_quotient", worked=[1], checkpoint=[2], style="concept_first")

    def ask(system, user, work, schema):
        data = formal_raw()
        data["scenes"][1]["beats"][0]["domain_reminder"] = "The step may be zero."
        return data, {"backend": "fixture"}

    with pytest.raises(ReelError, match="required domain reminder changed"):
        author(ask, lesson, tmp_path, [], {})
