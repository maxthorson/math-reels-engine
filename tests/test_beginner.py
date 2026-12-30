"""Handwritten regression fixtures, never claimed as AI acceptance videos."""

from fractions import Fraction

import pytest

from math_reels.beginner_story import contains_number, issues, number_text
from math_reels.contracts import Integer, Rational
from math_reels.errors import ReelError
from math_reels.intent import MathIntent, compile_intent
from math_reels.layout_checks import check_text_boxes
from math_reels.narrative import assemble, blueprint
from math_reels.planning import bind_storyboard, check_storyboard, make_lesson
from math_reels.validation import check_claim
from math_reels.visual_math import augment, ground


def lesson():
    draft = compile_intent(MathIntent(mode="difference_quotient", function={"op": "pow", "base": {"op": "symbol", "name": "x"}, "exponent": 2}, worked_inputs=[3], checkpoint_inputs=[4], title="Steepness here", concept_id="steepness.here", objective="Explain why the derivative gives steepness at one spot", summary="Compare across and up over smaller gaps."), explanation_style="concrete_beginner")
    return augment(make_lesson(draft))


def raw_story():
    phases = [
        ["How steep is this curved hill right here?", "At three across, we are nine up."],
        ["Pick a second point.", "This gap is one across,", "and seven up.", "Dividing up by across gives seven for that whole stretch."],
        ["But the hill bends, so bring the other point closer to focus on our first spot. Keep the gap above zero.", "The number gets closer to six. Tiny movements here give about six times as much up as across.", "That exact steepness at one spot is called the derivative."],
        ["How steep is it at four across?"],
        ["The same smaller steps settle on eight here.", "That is the derivative at this new spot."],
    ]
    return {"title": "How steep here?", "social_caption": "Smaller steps isolate steepness at one spot.", "next_concept": "Places where a curve flattens", "scenes": [{"heading": "A small discovery", "beats": [{"text": text} for text in phase]} for phase in phases]}


def test_finite_measurements_are_independent_claims_and_reject_false_values():
    plan = lesson()
    assert len(plan.claims) <= 32
    assert augment(plan).model_dump() == plan.model_dump()
    samples = plan.extensions["visual_math"]["measurements"]
    for item, expected in zip(samples, [(1, 7, 7), (Fraction(1, 10), Fraction(61, 100), Fraction(61, 10))], strict=True):
        assert tuple(ground(plan.expression_table[item[k + "_ref"]]) for k in ["across", "up", "rate"]) == expected
        for cid in item["claim_ids"]:
            assert check_claim(plan, next(c for c in plan.claims if c.claim_id == cid), calculus=True).verdict == "verified"
    item = samples[1]
    plan.expression_table[item["up_ref"]] = Integer(op="integer", value=99)
    assert check_claim(plan, next(c for c in plan.claims if c.claim_id == item["claim_ids"][0]), calculus=True).verdict == "false"


def test_concrete_story_teaches_meaning_without_the_old_label_recital():
    plan = lesson()
    assert "Secant slope" not in plan.extensions["teaching_plan"]["assumed_skills"]
    assert [len(p) for p in blueprint(plan)["phases"]] == [2, 4, 3, 1, 2]
    raw = raw_story()
    story = assemble(raw, plan)
    bind_storyboard(story, plan)
    assert check_storyboard(story, plan)
    narration = " ".join(s.narration for s in story.scenes[:-2])
    assert issues(plan, narration, story.scenes[-2].narration, story.scenes[-1].narration) == []
    old = "At position three, height is nine. Height change over horizontal step gives average slope, with step nonzero for valid division. Algebra simplifies this to six plus the step. As the step shrinks, the line approaches the tangent. The limiting value six is the derivative: local slope."
    assert any("optional calculus labels" in message for message in issues(plan, old, "What at four?", "The local tangent slope is eight."))
    assert all(c.claim_id in story.scenes[1].claim_ids for c in plan.claims if c.claim_id.startswith("visual.measurement."))


def test_text_inside_the_screen_can_still_collide_and_replacements_can_be_clear():
    first = {"slot": "graph.label", "bbox_final_px": [100, 500, 500, 600]}
    second = {"slot": "equation", "bbox_final_px": [400, 550, 700, 650]}
    with pytest.raises(ReelError, match="collides"):
        check_text_boxes([first, second])
    second["bbox_final_px"] = [100, 800, 700, 900]
    assert check_text_boxes([first, second])["pairs_checked"] == 1
    # Replacing a slot means only its new object is simultaneously visible.
    assert check_text_boxes([second])["passed"]


def test_decimal_labels_are_exact_and_a_decimal_prefix_is_not_the_settled_value():
    assert number_text(Rational(op="rational", numerator=61, denominator=100)) == "0.61"
    assert number_text(Rational(op="rational", numerator=-13, denominator=2)) == "-6.5"
    assert number_text(Rational(op="rational", numerator=1, denominator=3)) == "1/3"
    assert contains_number("The steepness settles toward6.1.", 6) is False
    assert contains_number("The steepness settles toward 6.1.", 6) is False
    assert contains_number("The steepness settles toward six.", 6)


def test_native_writer_omissions_and_early_answer_are_caught_before_mapping():
    plan = lesson()
    text = "One across and seven up gives seven per one across. The hill bends, so take smaller steps, keeping the gap above zero to focus on one spot. The rate settles to six. The same method gives eight at across position four."
    problems = issues(plan, text, "How steep at four across?", "Smaller steps settle on eight, the derivative there.")
    assert any("Name the derivative after" in p for p in problems)
    assert any("checkpoint answer out" in p for p in problems)


def test_connected_story_author_keeps_visual_order_and_one_speech_request(tmp_path):
    from math_reels.beginner_author import author
    from math_reels.narrative_timing import speech_request
    calls = []
    def ask(system, user, work, spec):
        calls.append((user, spec))
        assert 'previous_story' not in user
        assert len(spec['$defs']) == 5
        assert all(set(cell['properties']) == {'text', 'visual_cue', 'word_target'} for phase in spec['$defs'].values() for cell in phase['properties']['beats']['prefixItems'])
        return raw_story(), {'backend': 'fixture'}
    plan = lesson()
    story, stats = author(ask, plan, tmp_path, [], {})
    bind_storyboard(story, plan)
    check_storyboard(story, plan)
    assert len(calls) == 1 and stats['authoring'] == 'connected_story_cells'
    requests = speech_request(story, tmp_path, plan)
    assert len(requests) == 1
    assert requests[0]['text'] == ' '.join(s.narration for s in story.scenes)
    assert len(requests[0]['beats']) == 12


def test_tiny_step_is_not_a_fixed_height_jump_and_joined_words_are_rejected():
    plan = lesson()
    text = 'We stand at three across, nine up. Divide up by across for each one across. Bring the point closer to focus on one spot, keeping the gap above zero. The steepness is six, meaning a tiny across step gives about six up. That is the derivative.'
    problems = issues(plan, text, 'How steep at four across?', 'Smaller steps give eight, the derivative there.')
    assert any('RATIO' in p for p in problems)
    fixed = text.replace('a tiny across step gives about six up', 'tiny movements give about six times as much up as across')
    assert not issues(plan, fixed, 'How steep at four across?', 'Smaller steps give eight, the derivative there.')
    problems = issues(plan, fixed + ' knowhowsteepitisrightunderyourfeet.', 'How steep at four across?', 'The derivative is eight.')
    assert any('real word spaces' in p for p in problems)


def test_height_difference_cannot_be_named_as_the_second_points_height():
    plan = lesson()
    text = 'At three across, height is nine. Pick another spot, one across. The height there is seven up. Divide up by across for each one across. Keep the gap above zero and bring the point closer to focus on one spot. The steepness settles at six, the derivative.'
    assert any('height DIFFERENCE' in p for p in issues(plan, text, 'How steep at four across?', 'Smaller steps give eight, the derivative there.'))
    fixed = text.replace('The height there is seven up.', 'The second spot is seven higher than our spot.')
    assert not issues(plan, fixed, 'How steep at four across?', 'Smaller steps give eight, the derivative there.')


def test_straight_line_keeps_supported_route_without_a_bending_hill_story():
    from math_reels.teaching import uses_concrete_quotient
    draft = compile_intent(MathIntent(mode='difference_quotient', function={'op': 'symbol', 'name': 'x'}, worked_inputs=[3], checkpoint_inputs=[4], title='Same steepness', concept_id='linear.steepness', objective='Explain why this line has constant steepness', summary='Compare equal up and across movements.'), explanation_style='concrete_beginner')
    plan = augment(make_lesson(draft))
    assert not uses_concrete_quotient(plan)
    assert blueprint(plan)['mode'] == 'difference_quotient'
    assert all(check_claim(plan, c, calculus=True).verdict == 'verified' for c in plan.claims)
