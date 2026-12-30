"""Exact-span repair fixtures; no generated-video acceptance scripts."""

from copy import deepcopy

import pytest

from math_reels.errors import ReelError
from math_reels.prose_edits import apply_edits, apply_targeted_edits, targeted_edit_schema


def test_exact_local_edit_repairs_a_reason_without_rewriting_other_prose():
    draft = {"narration": "At three the height is nine. Factor out the step. Divide by the nonzero step.", "question": "What happens at four?", "answer": "Its limiting rate is eight."}
    before = deepcopy(draft)
    original = "Factor out the step."
    replacement = "Every remaining term contains step, so factor it out."
    result = apply_edits(draft, {"edits": [{"field": "narration", "original": original, "replacement": replacement}]})
    assert draft == before
    assert result["narration"] == before["narration"].replace(original, replacement)
    assert result["question"] == before["question"] and result["answer"] == before["answer"]
    with pytest.raises(ReelError, match="unchanged"):
        apply_edits(draft, {"edits": [{"field": "narration", "original": original, "replacement": original}]})
    with pytest.raises(ReelError, match="overlap"):
        apply_edits(draft, {"edits": [
            {"field": "narration", "original": "At three the height is nine. Factor out the step.", "replacement": "At three, height nine; factor its common step."},
            {"field": "narration", "original": original, "replacement": replacement},
        ]})


def test_repairs_target_only_the_missing_reason_and_checkpoint_method():
    draft = {"narration": "At three, height is nine. Square the full new position. Subtract the original height.", "question": "What slope at four?", "answer": "The limit is eight, the derivative."}
    schema, targets = targeted_edit_schema(draft, ["Explain squaring as multiplication of identical factors.", "The short answer needs the rate before its limit."])
    assert [(t["field"], t["original"]) for t in targets] == [("narration", "Square the full new position."), ("answer", draft["answer"])]
    items = schema["properties"]["edits"]
    assert items["minItems"] == items["maxItems"] == 2
    assert items["items"] is False
    assert items["prefixItems"][0]["properties"]["replacement"]["maxLength"] == 260
    assert set(items["prefixItems"][0]["properties"]) == {"edit_id", "replacement"}
    changed = apply_targeted_edits(draft, {"edits": [
        {"edit_id": "r1", "replacement": "Square the new position by multiplying identical factors."},
        {"edit_id": "r2", "replacement": "Its average rate is eight plus step; its limit is eight, the derivative."},
    ]}, targets)
    assert changed["question"] == draft["question"]
    assert "identical factors" in changed["narration"]


def test_compression_repairs_cannot_copy_the_unchanged_native_failure():
    draft = {"narration": "The hill bends between those points, so this rate covers a whole stretch instead of one spot.", "question": "How steep at four across?", "answer": "The steepness settles to eight, meaning height changes by about eight times as much for every tiny step forward."}
    spec, targets = targeted_edit_schema(draft, ["There are 160 spoken words. Rewrite to 105–120 words combined."])
    for target, branch in zip(targets, spec['properties']['edits']['prefixItems'], strict=True):
        assert branch['properties']['replacement']['maxLength'] < len(target['original'])
