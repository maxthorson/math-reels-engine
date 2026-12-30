"""Regression fixtures for connected storytelling; not model or host evidence."""

from copy import deepcopy

import numpy as np
import pytest

from math_reels.contracts import Integer
from math_reels.errors import ReelError
from math_reels.intent import MathIntent, compile_intent
from math_reels.narrative import assemble, blueprint, schema, voice_brief
from math_reels.narrative_timing import speech_request, timeline
from math_reels.planning import bind_storyboard, check_storyboard, make_lesson
from math_reels.validation import check_claim
from math_reels.visual_math import augment


@pytest.mark.parametrize("punctuation", [".", "?", "!"])
def test_caption_fitting_includes_untimed_final_punctuation(punctuation):
    import re

    from math_reels.media import wrap_caption
    from math_reels.narrative_timing import caption_word_groups

    # Actual failed native caption: the period made the last word wrap again.
    text = "The curve is continuous here, so nearby inputs give nearby heights" + punctuation
    words = [{"char_start": m.start(), "char_end": m.end()} for m in re.finditer(r"[A-Za-z]+", text)]
    groups = list(caption_word_groups(text, words, 0, len(text)))
    assert len(groups) > 1
    assert all(len(wrap_caption(text[start:end].strip())) <= 2 for _, start, end in groups)
    assert "".join(text[start:end] for _, start, end in groups) == text
    assert [word for group, _, _ in groups for word in group] == words
    assert groups[-1][2] == len(text)


def lesson(exponent=2, mode="derivative"):
    return make_lesson(
        compile_intent(
            MathIntent(
                mode=mode,
                function={"op": "pow", "base": {"op": "symbol", "name": "x"}, "exponent": exponent},
                worked_inputs=[3],
                checkpoint_inputs=[4],
                title="Slope",
                concept_id="slope",
                objective="Find steepness at one point",
                summary="Height and slope differ.",
                algebra_role="learning_target",
            )
        )
    )


def raw_story():
    # Deliberately handwritten UNIT FIXTURE, never an acceptance reel.
    clauses = [
        [
            "How steep is this curved hill right here?",
            "At three the height is nine, but height is not steepness.",
        ],
        [
            "Connect two points to see average climb,",
            "then slide them closer to see the local direction.",
        ],
        [
            "Taking the derivative gives double the position,",
            "so insert three,",
            "and the local slope is six.",
        ],
        ["What is the slope at four?"],
        [
            "Use four in the same rule,",
            "and doubling gives eight.",
            "That measures steepness rather than height.",
        ],
    ]
    return {
        "title": "A curved hill",
        "social_caption": "Discover tangent slope.",
        "next_concept": "Negative tangent slopes",
        "scenes": [
            {"heading": "A small discovery", "beats": [{"text": t} for t in c]} for c in clauses
        ],
    }


def test_writer_only_authors_words_and_compiler_binds_actions():
    plan = lesson()
    raw = raw_story()
    story = assemble(raw, plan)
    assert raw == raw_story()  # no mutation of the writer's evidence
    assert story.scenes[1].beats[1].action == "approach"
    assert all(
        set(item["properties"]) == {"visual_cue", "word_target", "text"}
        for phase in schema(plan)["$defs"].values()
        if phase.get("properties", {}).get("beats")
        for item in phase["properties"]["beats"]["prefixItems"]
    )
    bind_storyboard(story, plan)
    assert check_storyboard(
        story,
        make_lesson(
            compile_intent(
                MathIntent(
                    mode="derivative",
                    function={"op": "pow", "base": {"op": "symbol", "name": "x"}, "exponent": 2},
                    worked_inputs=[3],
                    checkpoint_inputs=[4],
                    title="Slope",
                    concept_id="slope",
                    objective="Find steepness at one point",
                    summary="Height and slope differ.",
                    algebra_role="learning_target",
                )
            ),
            story,
        ),
    )
    bad = deepcopy(raw)
    bad["scenes"][0]["beats"][0]["action"] = "result"
    with pytest.raises(ReelError, match="owned by the compiler"):
        assemble(bad, plan)
    story.scenes[0].beats[0].target_ref = "checkpoint.slope.eval"
    with pytest.raises(ReelError, match="trusted"):
        check_storyboard(story, plan)


def test_intermediate_calculations_are_independently_checked_and_idempotent():
    plan = augment(lesson(3))
    assert augment(plan).model_dump() == plan.model_dump()
    steps = plan.extensions["visual_math"]["calculation_steps"]["worked.slope.eval"]
    assert len(steps) == 1
    step = steps[0]
    # At three: 3*3^2 -> 3*9 -> 27. Nine has a visible beat.
    assert step["operation"]["after"] == {"op": "integer", "value": 9}
    assert any(b["action"] == "calculate" for b in blueprint(plan)["phases"][2])
    assert "becomes 9" in str(voice_brief(plan))
    claim = next(c for c in plan.claims if c.claim_id == step["proof_claim_id"])
    assert check_claim(plan, claim, calculus=True).verdict == "verified"
    plan.expression_table[step["expression_ref"]] = Integer(op="integer", value=999)
    assert check_claim(plan, claim, calculus=True).verdict == "false"


def test_connected_speech_uses_one_utterance_and_only_explicit_thinking_pause(tmp_path):
    import re
    import wave

    plan = augment(lesson())
    story = assemble(raw_story(), plan)
    requested = speech_request(story, tmp_path, plan)
    assert len(requested) == 1
    text = requested[0]["text"]
    words = []
    for i, m in enumerate(re.finditer(r"[A-Za-z0-9']+", text)):
        words.append(
            {
                "text": m.group(),
                "char_start": m.start(),
                "char_end": m.end(),
                "start_s": i * 0.25,
                "end_s": i * 0.25 + 0.18,
            }
        )
    source = tmp_path / "synthetic.wav"
    samples = np.zeros(round((words[-1]["end_s"] + 0.1) * 24000), dtype=np.int16)
    with wave.open(str(source), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(24000)
        w.writeframes(samples.tobytes())
    speech = {
        "segments": [
            {
                "text": text,
                "words": words,
                "duration_s": len(samples) / 24000,
                "output": str(source),
                "chunks": [{"sample_count": len(samples)}],
                "alignment": "synthetic_unit_fixture",
            }
        ]
    }
    t = timeline(story, requested, speech, tmp_path / "timed")
    assert t["intentional_pauses"][0]["frame_count"] == 60
    assert len(t["intentional_pauses"]) == 1 and len(t["events"]) == 11
    assert t["audio_sample_count"] == t["total_frames"] * 1600
    hold = t["final_reading_hold"]
    assert (hold["end_frame_exclusive"] - hold["start_frame"]) / t["frame_rate"] == 1.5
    assert t["captions"][-1]["end_frame_exclusive"] == hold["end_frame_exclusive"]
    assert hold["start_frame"] >= t["word_timings"][-1]["end_frame_exclusive"]
    with wave.open(t["narration"], "rb") as wav:
        assert wav.getnframes() == t["audio_sample_count"]
        # Retain the complete source audio plus lead, thinking pause and reading
        # time; permit only one frame of sample rounding, not silent truncation.
        expected = 2 * len(samples) + (0.1 + 2 + 1.5) * 48000
        assert expected <= wav.getnframes() < expected + 1600
    assert len(t["word_timings"]) == len(words)
    assert all(
        a["start_frame"] <= b["start_frame"]
        for a, b in zip(t["events"], t["events"][1:], strict=False)
    )
    # The final answer is cued to its actual answer word, not scene start.
    result = next(e for e in t["events"] if e["beat_id"] == "s5.b2")
    eight = next(w for w in t["word_timings"] if w["text"] == "eight")
    assert result["start_frame"] == eight["start_frame"]


def test_early_motion_and_missing_point_facts_are_rejected():
    raw = raw_story()
    raw["scenes"][0]["beats"][1]["text"] = "At three the height is nine, so slide closer."
    with pytest.raises(ReelError, match="stationary"):
        assemble(raw, lesson())
    raw = raw_story()
    raw["scenes"][0]["beats"][1]["text"] = "Height alone cannot tell us about steepness."
    with pytest.raises(ReelError, match="position and height"):
        assemble(raw, lesson())


def test_normal_function_removes_redundancy_with_independent_proof():
    from math_reels.contracts import Mul, Symbol

    plan = lesson()
    plan.expression_table["fx"] = Mul(
        op="mul",
        args=[
            Symbol(op="symbol", name="x"),
            Symbol(op="symbol", name="x"),
            Integer(op="integer", value=1),
        ],
    )
    normalized = augment(plan)
    meta = normalized.extensions["visual_math"]["normal_function"]
    from math_reels.symbolic import latex_node

    assert latex_node(normalized.expression_table[meta["expression_ref"]]) == r"x^{2}"
    claim = next(c for c in normalized.claims if c.claim_id == meta["proof_claim_id"])
    assert check_claim(normalized, claim, calculus=True).verdict == "verified"
    normalized.expression_table[meta["expression_ref"]] = Integer(op="integer", value=1)
    assert check_claim(normalized, claim, calculus=True).verdict == "false"


def test_each_square_quotient_presentation_is_an_exact_identity():
    from math_reels.symbolic import latex_node

    draft = compile_intent(
        MathIntent(
            mode="difference_quotient",
            function={"op": "pow", "base": {"op": "symbol", "name": "x"}, "exponent": 2},
            worked_inputs=[3],
            checkpoint_inputs=[4],
            title="Why slope",
            concept_id="why_slope",
            objective="Why derivative gives slope",
            summary="Use a shrinking step.",
        )
    )
    plan = augment(make_lesson(draft))
    assert augment(plan).model_dump() == plan.model_dump()
    steps = plan.extensions["visual_math"]["quotient_steps"]["worked.quotient"]["steps"]
    assert [s["kind"] for s in steps] == [
        "substitute",
        "product",
        "distribute",
        "combine",
        "cancel",
        "factor",
    ]
    # Independent gold presentation: the two cross terms both contribute 3h.
    assert (
        latex_node(plan.expression_table[steps[2]["expression_ref"]])
        == r"9+3\cdot h+3\cdot h+h^{2}-9"
    )
    for step in steps:
        if step["proof_claim_id"]:
            proof = next(c for c in plan.claims if c.claim_id == step["proof_claim_id"])
            assert check_claim(plan, proof, calculus=True).verdict == "verified"
    proof = next(c for c in plan.claims if c.claim_id == steps[2]["proof_claim_id"])
    plan.expression_table[steps[2]["expression_ref"]] = Integer(op="integer", value=99)
    assert check_claim(plan, proof, calculus=True).verdict == "false"


def test_paragraph_anchors_preserve_every_word_and_reject_reordering():
    from math_reels.paragraph_story import NarrationDraft, compose

    raw = raw_story()
    source = " ".join(b["text"] for s in raw["scenes"] for b in s["beats"])
    draft = NarrationDraft(
        title=raw["title"],
        narration=" ".join(b["text"] for s in raw["scenes"][:-2] for b in s["beats"]),
        question=raw["scenes"][-2]["beats"][0]["text"],
        answer=" ".join(b["text"] for b in raw["scenes"][-1]["beats"]),
        headings=[s["heading"] for s in raw["scenes"]],
        social_caption=raw["social_caption"],
        next_concept=raw["next_concept"],
    )
    from math_reels.narrative import voice_brief

    brief = voice_brief(lesson())
    mapping = {
        "scenes": [
            {
                "beats": [
                    {
                        "visual_cue": brief["steps_in_order"][i]["spoken_clauses_in_order"][j][
                            "visible_step"
                        ],
                        "anchor": " ".join(b["text"].split()[:2]),
                    }
                    for j, b in enumerate(s["beats"])
                ]
            }
            for i, s in enumerate(raw["scenes"])
        ]
    }
    story = compose(draft, mapping, lesson())
    assert " ".join(s.narration for s in story.scenes) == source
    bad = deepcopy(mapping)
    bad["scenes"][1]["beats"][1]["anchor"] = mapping["scenes"][0]["beats"][0]["anchor"]
    with pytest.raises(ReelError, match="later boundary"):
        compose(draft, bad, lesson())


@pytest.mark.parametrize("mode", ["evaluation", "polynomial_limit", "secant"])
def test_paragraph_writer_does_not_inject_derivatives_into_other_subjects(mode):
    import json

    from math_reels.paragraph_story import writer_schema, writing_brief

    plan = make_lesson(
        compile_intent(
            MathIntent(
                mode=mode,
                function={"op": "pow", "base": {"op": "symbol", "name": "x"}, "exponent": 2},
                worked_inputs=[1, 3] if mode == "secant" else [3],
                checkpoint_inputs=[2, 4] if mode == "secant" else [4],
                title="A focused example",
                concept_id="focused.example",
                objective="Explain this example",
                summary="Use the stated rule and values.",
            )
        )
    )
    brief = json.dumps(writing_brief(plan)).lower()
    assert "derivative" not in brief
    assert "nonzero" not in writer_schema(plan)["properties"]["narration"]["pattern"].lower()
    assert "suggested_spoken_words" not in brief


def test_causal_writer_preserves_specific_facts_without_forcing_joined_keywords():
    import re

    from math_reels.paragraph_story import checkpoint_brief, writer_schema, writing_brief

    plan = lesson(mode="difference_quotient")
    brief = writing_brief(plan)
    facts = brief["facts_in_order"]
    assert facts[0]["worked_position"] == "3"
    assert facts[0]["worked_height"] == "9"
    assert facts[2]["simplified_average_slope"] == "6 plus the step"
    assert facts[3]["limiting_slope"] == "6"
    spec = writer_schema(plan)["properties"]["narration"]
    assert "nonzero" not in spec["pattern"] and "derivative" not in spec["pattern"]
    assert spec["maxLength"] == 760
    assert re.fullmatch(spec["pattern"], "A complete explanation.")
    assert not re.fullmatch(spec["pattern"], "The slope becomes ")
    checkpoint = checkpoint_brief(plan)
    assert checkpoint["question"]["position"] == "4"
    assert checkpoint["answer"]["order"][0]["simplified_average_rate"] == "8 plus the step"
    assert checkpoint["answer"]["order"][1]["limiting_value"] == "8"


def causal_raw_story():
    # Handwritten regression fixture only, never a native acceptance script.
    clauses = [
        ["Why slope?", "Position three has height nine, but height isn't steepness."],
        ["Connect two points:", "a nonzero horizontal step,", "a height difference.", "Their ratio measures average slope."],
        [
            "Square the whole new position,",
            "multiplying two identical factors.",
            "Each part multiplies both opposite parts;",
            "add the matching cross terms.",
            "Subtract nine to retain height change.",
            "Each term contains step, so factor it out.",
            "Dividing by that nonzero step leaves six plus step.",
        ],
        ["Shrinking the step turns the connecting line toward the tangent:", "the limiting slope is six,", "the derivative."],
        ["What slope at four?"],
        ["Its rate is eight plus step;", "the limit is eight,", "the derivative there."],
    ]
    return {
        "title": "Why slope?",
        "social_caption": "Discover local slope through a limiting rate.",
        "next_concept": "Another tangent example",
        "scenes": [{"heading": "A discovery", "beats": [{"text": t} for t in phase]} for phase in clauses],
    }


def test_causal_source_guard_and_action_alignment_reject_observed_skips():
    from math_reels.narrative_language import causal_source_issues

    plan = lesson(mode="difference_quotient")
    raw = causal_raw_story()
    narration = " ".join(b["text"] for s in raw["scenes"][:-2] for b in s["beats"])
    answer = " ".join(b["text"] for b in raw["scenes"][-1]["beats"])
    assert causal_source_issues(plan, narration, answer) == []
    assert causal_source_issues(plan, narration.replace("multiplying two identical factors.", "multiplying the entire new position by itself."), answer) == []
    assemble(raw, plan)
    from math_reels.narrative_language import check_action_cues

    valid = assemble(raw, plan)
    valid.scenes[2].beats[5].text = "All remaining terms have step, so"
    check_action_cues(valid, plan)
    skipped = narration.replace("multiplying two identical factors.", "Squaring gives cross terms.").replace("add the matching cross terms.", "then continue.")
    issues = causal_source_issues(plan, skipped, answer)
    assert any("identical factors" in issue for issue in issues)
    assert any("matching cross terms" in issue for issue in issues)
    misplaced = deepcopy(raw)
    misplaced["scenes"][2]["beats"][3]["text"] = "Subtract original height, nine."
    with pytest.raises(ReelError) as error:
        assemble(misplaced, plan)
    assert error.value.code == "anchor_semantics"
    assert "combine" in str(error.value)
    premature = deepcopy(raw)
    premature["scenes"][3]["beats"][1]["text"] = "approaches the tangent."
    with pytest.raises(ReelError, match="verified value"):
        assemble(premature, plan)


def test_action_alignment_retry_preserves_the_authored_paragraph(tmp_path):
    from math_reels.paragraph_story import author

    plan = lesson(mode="difference_quotient")
    raw = causal_raw_story()
    paragraph = {
        "title": raw["title"],
        "narration": " ".join(b["text"] for s in raw["scenes"][:-2] for b in s["beats"]),
        "question": raw["scenes"][-2]["beats"][0]["text"],
        "answer": " ".join(b["text"] for b in raw["scenes"][-1]["beats"]),
        "social_caption": raw["social_caption"],
        "next_concept": raw["next_concept"],
    }
    brief = voice_brief(plan)
    mapping = {
        "scenes": [
            {"beats": [{"visual_cue": brief["steps_in_order"][i]["spoken_clauses_in_order"][j]["visible_step"], "anchor": " ".join(b["text"].split()[:2])} for j, b in enumerate(s["beats"])]}
            for i, s in enumerate(raw["scenes"])
        ]
    }
    bad = deepcopy(mapping)
    bad["scenes"][2]["beats"][3]["anchor"] = "Subtract nine"
    bad["scenes"][2]["beats"][4]["anchor"] = "to retain"
    calls = []

    def fixture_ask(system, user, where, schema):
        # Test adapter only; not local-model evidence or an acceptance script.
        calls.append(where.name)
        if where.name == "anchors":
            assert sum(len(p["beats"]) for p in user["visual_sequence"]) == 20
        value = paragraph if where.name == "paragraph" else bad if calls.count("anchors") == 1 else mapping
        return deepcopy(value), {"fixture": True}

    state = {}
    with pytest.raises(ReelError) as error:
        author(fixture_ask, plan, tmp_path / "1", [], state)
    assert error.value.code == "anchor_semantics"
    assert state["rewrite"] is False
    story, stats = author(fixture_ask, plan, tmp_path / "2", [str(error.value)], state)
    assert calls == ["paragraph", "anchors", "anchors"]
    assert " ".join(s.narration for s in story.scenes) == " ".join(paragraph[k] for k in ["narration", "question", "answer"])
    assert stats["source_text_preserved"] is True


@pytest.mark.parametrize("redundancy", ["zero", "one", "cancelled_terms"])
def test_equivalent_square_inputs_keep_every_causal_algebra_step(redundancy):
    square = {"op": "pow", "base": {"op": "symbol", "name": "x"}, "exponent": 2}
    function = {
        "zero": {"op": "add", "args": [square, {"op": "integer", "value": 0}]},
        "one": {"op": "mul", "args": [{"op": "integer", "value": 1}, square]},
        "cancelled_terms": {"op": "add", "args": [square, {"op": "symbol", "name": "x"}, {"op": "mul", "args": [{"op": "integer", "value": -1}, {"op": "symbol", "name": "x"}]}]},
    }[redundancy]
    plan = augment(make_lesson(compile_intent(MathIntent(mode="difference_quotient", function=function, worked_inputs=[3], checkpoint_inputs=[4], title="Why slope", concept_id="why.slope", objective="Explain slope", summary="A limiting rate."))))
    steps = plan.extensions["visual_math"]["quotient_steps"]["worked.quotient"]["steps"]
    assert [s["kind"] for s in steps] == ["substitute", "product", "distribute", "combine", "cancel", "factor"]
    distribution = next(c for c in plan.claims if c.claim_id == steps[2]["proof_claim_id"])
    assert check_claim(plan, distribution, calculus=True).verdict == "verified"


def test_factor_reason_cannot_be_borrowed_from_the_distribution_sentence():
    from math_reels.narrative_language import causal_source_issues

    raw = causal_raw_story()
    narration = " ".join(b["text"] for s in raw["scenes"][:-2] for b in s["beats"])
    narration = narration.replace("Each term contains step, so factor it out.", "Factor out step.")
    assert any("factoring works" in issue for issue in causal_source_issues(lesson(mode="difference_quotient"), narration, "Its limiting rate is eight."))


def test_prose_editor_does_not_receive_already_fixed_feedback(tmp_path):
    from math_reels.narrative import phase_headings
    from math_reels.paragraph_story import author

    raw = causal_raw_story()
    plan = lesson(mode="difference_quotient")
    state = {"draft": {
        "title": raw["title"],
        "narration": " ".join(b["text"] for s in raw["scenes"][:-2] for b in s["beats"]),
        "question": raw["scenes"][-2]["beats"][0]["text"],
        "answer": " ".join(b["text"] for b in raw["scenes"][-1]["beats"]),
        "headings": phase_headings(plan),
        "social_caption": raw["social_caption"],
        "next_concept": raw["next_concept"],
    }, "rewrite": True, "writer_stats": {"fixture": True}}

    def observe_request(system, user, where, schema):
        assert user["corrections"] == ["Only shorten current excess wording"]
        assert where.name == "paragraph-edit"
        raise ReelError("fixture_stop", "Observed bounded edit request", 4)

    with pytest.raises(ReelError, match="Observed"):
        author(observe_request, plan, tmp_path, ["Old missing reason already fixed", "Only shorten current excess wording"], state)


def test_point_mapper_cannot_reuse_the_opening_or_start_after_its_position():
    from math_reels.narrative import phase_headings
    from math_reels.paragraph_story import NarrationDraft, anchor_schema

    plan = lesson(mode="difference_quotient")
    draft = NarrationDraft(title="Why slope", narration="At position 3, height is 9. Connect two points, then compare their height change. The nonzero step divides it. Squaring multiplies identical factors. Shrink the step toward zero. The limiting slope is 6, the derivative.", question="What slope at four?", answer="Its average rate is eight plus step; the limit is eight, the derivative.", headings=phase_headings(plan), social_caption="A limiting rate.", next_concept="Another example")
    spec = anchor_schema(draft, plan)
    point = spec["properties"]["scenes"]["prefixItems"][0]["properties"]["beats"]["prefixItems"][1]["properties"]["anchor"]["enum"]
    assert point
    assert "At position 3, height is" not in point
    assert all(0 < draft.narration.find(p) <= draft.narration.index("3") for p in point)
    approach = spec["properties"]["scenes"]["prefixItems"][3]["properties"]["beats"]["prefixItems"][0]["properties"]["anchor"]["enum"]
    assert all("Shrink" in p for p in approach)
