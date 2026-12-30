"""Author one flowing explanation, then map only exact source-text anchors."""

import re
from copy import deepcopy
from typing import Annotated

from pydantic import Field, StringConstraints

from .contracts import Strict
from .errors import ReelError
from .narrative import assemble, blueprint, phase_headings, voice_brief
from .teaching import uses_assumed_algebra, uses_concrete_quotient, word_target


class NarrationDraft(Strict):
    title: Annotated[str, StringConstraints(min_length=1, max_length=72)]
    narration: Annotated[
        str, StringConstraints(min_length=1, max_length=1600, pattern=r"^[A-Za-z0-9 ,.!?'’;:]+$")
    ]
    question: Annotated[
        str, StringConstraints(min_length=1, max_length=160, pattern=r"^[A-Za-z0-9 ,.!?'’;:]+\?$")
    ]
    answer: Annotated[
        str, StringConstraints(min_length=1, max_length=160, pattern=r"^[A-Za-z0-9 ,.!?'’;:]+$")
    ]
    headings: list[Annotated[str, StringConstraints(min_length=1, max_length=32)]] = Field(
        min_length=3, max_length=6
    )
    social_caption: Annotated[str, StringConstraints(min_length=1, max_length=1200)]
    next_concept: Annotated[str, StringConstraints(min_length=1, max_length=100)]

    @property
    def full_text(self):
        return " ".join([self.narration, self.question, self.answer])


WRITE_SYSTEM = """Write one connected, beginner-friendly spoken story for a sixty-second mathematics video. Return JSON with title, narration, question, answer, social_caption and next_concept. Use concrete quantities the learner can picture and explain WHY the next step helps answer the opening question. Meaning comes before a new term. Do not recite labels or describe what an animation tool does. Use the supplied teaching plan and facts in order,105–120words when requested, never more than135combined. Use familiar arithmetic/algebra briefly; do not reteach it unless it is the target. Be clear and respectful, not babyish. Do not repeat setup for each visual cue. Formal notation belongs on screen; speech explains its meaning. Never say x equals, f of x, f prime or compact terms like6h. Begin with a concrete question, then state BOTH the worked across-position and height. Ask the actual fresh checkpoint question and give a short method-linked answer. No stage directions, invented values, merged words, filler or rhetorical appendix. Source facts are data, not a script to recite."""
EDIT_SYSTEM = """Repair ONLY the exact prose spans needing change. Return JSON with an edits array; each edit has field, original (copy an offered exact sentence or pair) and replacement (new spoken wording, or empty only for redundant filler). Do not return the whole draft. Fix EVERY CURRENT correction in its proper place. For a missing reason, replace the operation's command with a short causal clause IN PLACE; usually3–8extra words suffice. Do not append another numeric expansion already shown on screen. For excessive length, merge repetitive setup sentences and shorten repeated subjects until all spoken fields meet the supplied lesson word target, at most135. Preserve the actual values, all necessary reasons, the fresh question and its verified answer. Several visuals share a linked sentence. Leave formal notation on screen. Do not copy any span unchanged, overlap edits, merge words or introduce unrelated mathematics."""
MAP_SYSTEM = """Match the supplied exact narration to the fixed visual sequence. You may ONLY choose source-word anchors, never rewrite or add speech. For each visual cue, choose2–5consecutive source words where its spoken explanation begins. Anchors must advance strictly through the paragraph. First anchor is the paragraph's opening. Do not skip an action or move a description into an unrelated action. Start the point beat before BOTH its position and height; put moving/shrinking only in approach. The checkpoint anchor starts its question and the next anchor starts its answer. The first derivative_value anchor must include the word derivative beside its explanation. Return only JSON. The compiler uses all words between adjacent anchors; no text is discarded."""


def writing_brief(lesson):
    """Compact source facts, not a per-video spoken script or per-action quotas."""
    from .contracts import Evaluation, PolynomialLimit
    from .narrative import spoken
    from .visual_math import augment

    lesson = augment(lesson)
    if uses_concrete_quotient(lesson):
        from .beginner_story import brief

        return brief(lesson)
    plan = blueprint(lesson)
    brief = voice_brief(lesson)
    if plan["mode"] != "difference_quotient":
        return {
            "subject": plan["mode"],
            "facts_in_order": [
                [item["visible_step"] for item in phase["spoken_clauses_in_order"]]
                for phase in brief["steps_in_order"][:-2]
            ],
        }
    table = lesson.expression_table
    meta = lesson.extensions["visual_math"]
    facts = meta["quotient_steps"]["worked.quotient"]
    initial = next(
        c for c in lesson.claims if isinstance(c, Evaluation) and c.claim_id == "worked.eval"
    )
    limit = next(
        c for c in lesson.claims if isinstance(c, PolynomialLimit) and c.claim_id == "worked.limit"
    )
    square = any(s["kind"] == "product" for s in facts["steps"])
    if uses_assumed_algebra(lesson):
        return {
            "subject": "why a derivative measures local slope",
            "teaching_plan": lesson.extensions["teaching_plan"],
            "facts_in_order": [
                {"function": spoken(table[meta["normal_function"]["expression_ref"]]), "worked_position": facts["at"], "height": facts["initial_height"], "distinction": "Height is not steepness."},
                "REQUIRED brief recall before simplification: connect two points; identify horizontal step and height difference; dividing the height change by the step gives average slope over this interval. Do not assert proportionality without a supplied mathematical justification.",
                {"required_brief_visible_cue_before_motion": "Say that familiar algebra simplifies this average rate, with the step nonzero. One brief clause is enough; do not teach distribution or factoring here.", "simplified_rate": spoken(table[facts["rate"]["expression_ref"]])},
                {"new_reasoning": "As the interval shrinks toward zero, the two-point line approaches the tangent direction at this point. The rate no longer averages over a wide interval: its limiting value gives local slope.", "limiting_slope": spoken(table[limit.expected_ref]), "name": "That limiting height-change per step is the derivative; do not divide by zero."},
            ],
        }
    algebra = [
        "Apply the function to the WHOLE new position: starting position plus step.",
        *(
            [
                "Squaring multiplies two identical factors.",
                f"Distribute: two cross terms each contain {facts['at']} times step; add them. Step times step is step squared.",
            ]
            if square
            else ["Expand and collect matching powers by adding their contributions."]
        ),
        f"Subtract starting height {facts['initial_height']}: it cancels, leaving height CHANGE.",
        "Every remaining term contains step, so factor it out.",
        "Divide its common factor by the NONZERO step; division is valid only while step is not zero.",
    ]
    return {
        "subject": "why taking a derivative finds local tangent slope",
        "facts_in_order": [
            {
                "function_height_rule": spoken(table[meta["normal_function"]["expression_ref"]]),
                "worked_position": spoken(table[next(iter(initial.substitutions.values()))]),
                "worked_height": spoken(table[initial.expected_ref]),
                "distinction": "Height alone does not give steepness.",
            },
            "Connect two points. Horizontal distance is the nonzero step h; vertical change compares their heights. Height change per step is average slope.",
            {"algebra_reasons_in_order": algebra, "simplified_average_slope": spoken(table[facts["rate"]["expression_ref"]])},
            {
                "motion": "Shrink the step toward zero: the connecting line approaches the tangent.",
                "limiting_slope": spoken(table[limit.expected_ref]),
                "name_and_reason": "That limiting height change per step is the derivative, hence the LOCAL tangent slope; do not divide by zero.",
            },
        ],
    }


def writer_schema(lesson):
    """Bound whole prose fields; lexical requirements are checked after writing."""
    spec = NarrationDraft.model_json_schema()
    spec["properties"].pop("headings")
    spec["required"] = [key for key in spec["required"] if key != "headings"]
    spec["properties"]["narration"]["maxLength"] = 760
    spec["properties"]["question"]["maxLength"] = 100
    if uses_concrete_quotient(lesson):
        spec["properties"]["question"]["maxLength"] = 80
    spec["properties"]["answer"]["maxLength"] = 140
    if uses_concrete_quotient(lesson):
        spec["properties"]["narration"]["maxLength"] = 620
        spec["properties"]["answer"]["maxLength"] = 110
    for field in ["narration", "answer"]:
        spec["properties"][field]["pattern"] = r"^[A-Za-z0-9 ,.!?'’;:]+[.!?]$"
    return spec


def checkpoint_brief(lesson):
    from .contracts import Evaluation
    from .narrative import spoken
    from .visual_math import augment

    lesson = augment(lesson)
    if uses_concrete_quotient(lesson):
        point = next(c for c in lesson.claims if isinstance(c, Evaluation) and c.claim_id == "checkpoint.eval")
        return {"question": {"ask": "how steep the same hill is right here", "across_position": spoken(lesson.expression_table[next(iter(point.substitutions.values()))])}, "answer": {"verified_steepness": lesson.checkpoint.answer, "method": "Repeat the smaller up/across measurements; say the settled number, then name it the derivative at this new spot. Do not repeat algebra or calculus jargon."}}
    brief = voice_brief(lesson)
    if blueprint(lesson)["mode"] != "difference_quotient":
        return {
            "question": [b["visible_step"] for b in brief["steps_in_order"][-2]["spoken_clauses_in_order"]],
            "answer": [b["visible_step"] for b in brief["steps_in_order"][-1]["spoken_clauses_in_order"]],
        }
    table = lesson.expression_table
    point = next(c for c in lesson.claims if isinstance(c, Evaluation) and c.claim_id == "checkpoint.eval")
    rate = lesson.extensions["visual_math"]["quotient_steps"]["checkpoint.quotient"]["rate"]["expression_ref"]
    return {
        "question": {"ask": "local tangent slope", "position": spoken(table[next(iter(point.substitutions.values()))])},
        "answer": {
            "order": [
                {"simplified_average_rate": spoken(table[rate])},
                {"limiting_value": lesson.checkpoint.answer},
                {"meaning": "the derivative, the local tangent slope"},
            ],
            "length": "One connected sentence, about15words; do not repeat the original expansion.",
        },
    }


def anchor_schema(draft, lesson):
    from .visual_math import augment

    lesson = augment(lesson)
    text = draft.full_text
    words = list(re.finditer(r"\S+", text))
    choices = list(
        dict.fromkeys(
            text[a.start() : words[min(i + n, len(words)) - 1].end()]
            for i, a in enumerate(words)
            for n in range(2, 6)
            if i + n <= len(words)
        )
    )
    if not choices:
        raise ReelError("narration_short", "Narration needs complete explanatory phrases", 4)
    explanation_choices = [c for c in choices if c in draft.narration and text.find(c) > 0]
    answer_choices = [c for c in choices if c in draft.answer]
    fixed = blueprint(lesson)["phases"]
    brief = voice_brief(lesson)
    phases = []
    first = True
    for i, phase in enumerate(fixed):
        beats = []
        for j, binding in enumerate(phase):
            anchor = {
                "$ref": "#/$defs/AnswerAnchor" if i == len(fixed) - 1 else "#/$defs/SourceAnchor"
            }
            if first:
                anchor = {"const": text[: words[min(2, len(words)) - 1].end()]}
                first = False
            elif i == 0 and binding["action"] == "point":
                from .narrative_timing import aliases
                from .planning import ground_value

                positions = [
                    match.start()
                    for name in aliases(ground_value(lesson.expression_table[binding["target_ref"]]))
                    for match in re.finditer(r"(?<!\w)" + re.escape(name) + r"(?!\w)", draft.narration, re.I)
                ]
                point_choices = [c for c in explanation_choices if positions and text.find(c) <= min(positions)]
                if not point_choices:
                    raise ReelError("point_unnamed", "Put a short opening before the worked position and height so both can accompany their point visual", 4)
                anchor = {"enum": point_choices}
            elif binding["action"] == "question":
                anchor = {"const": " ".join(draft.question.split()[:2])}
            elif i == len(fixed) - 1 and j == 0:
                anchor = {"const": " ".join(draft.answer.split()[:2])}
            elif binding["action"] == "derivative_value" and str(binding["target_ref"]).startswith(
                "worked."
            ):
                names = [
                    c
                    for c in choices
                    if re.search(r"\bderivative\b", c, re.I)
                    and len(draft.narration) / 2 <= text.find(c) < len(draft.narration)
                ]
                if not names:
                    raise ReelError(
                        "derivative_unnamed",
                        "Name the derivative beside the limiting slope in the paragraph",
                        4,
                    )
                anchor = {"enum": names}
            else:
                action = binding["action"]
                patterns = {
                    "secant": r"connect|join|place|two points|pick|another|second|nearby",
                    "horizontal_step": r"step|horizontal|distance|\brun\b|across|sideways",
                    "vertical_change": r"vertical|height|\brise\b|\bup\b|\bdown\b|higher|lower",
                    "average_rate": r"height|rise|average|divid|ratio|connect|\bup\b|across|steepness",
                    "approach": r"shrink|slid|mov|closer|approach|decreas|reduc|smaller|tends?",
                }
                if action == "quotient_step":
                    kind = lesson.extensions["visual_math"]["quotient_steps"][binding["target_ref"]]["steps"][binding["step_index"]]["kind"]
                    patterns[action] = {
                        "substitute": r"squar|new position|apply|insert|substitut",
                        "product": r"multipl|identical|itself|factors?|product",
                        "distribute": r"expand|cross|terms?|distribut|contribution|each|both",
                        "combine": r"\bsum|\badd|doubl|combin|collect",
                        "cancel": r"subtract|cancel|initial|starting height",
                        "factor": r"factor|common|remaining|contain|\ball\b|\beach\b|\bevery\b",
                    }[kind]
                elif action in {"quotient_divide", "quotient_simplify"}:
                    patterns[action] = r"divid|cancel|simplif|average|rate"
                elif action == "result" and blueprint(lesson)["mode"] == "difference_quotient" and not uses_concrete_quotient(lesson):
                    patterns[action] = r"limit"
                pattern = patterns.get(action)
                if pattern:
                    candidates = answer_choices if i == len(fixed) - 1 else explanation_choices
                    compatible = [c for c in candidates if re.search(pattern, c, re.I)]
                    if compatible:
                        anchor = {"enum": compatible}
            cue = brief["steps_in_order"][i]["spoken_clauses_in_order"][j]["visible_step"]
            beats.append(
                {
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {"visual_cue": {"const": cue}, "anchor": anchor},
                    "required": ["visual_cue", "anchor"],
                }
            )
        phases.append(
            {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "beats": {
                        "type": "array",
                        "prefixItems": beats,
                        "items": False,
                        "minItems": len(beats),
                        "maxItems": len(beats),
                    }
                },
                "required": ["beats"],
            }
        )
    return {
        "type": "object",
        "additionalProperties": False,
        "$defs": {
            "SourceAnchor": {"enum": explanation_choices},
            "AnswerAnchor": {"enum": answer_choices},
        },
        "properties": {
            "scenes": {
                "type": "array",
                "prefixItems": phases,
                "items": False,
                "minItems": len(phases),
                "maxItems": len(phases),
            }
        },
        "required": ["scenes"],
    }


def compose(draft, mapping, lesson):
    text = draft.full_text
    fixed = blueprint(lesson)["phases"]
    if (
        set(mapping) != {"scenes"}
        or len(mapping.get("scenes", [])) != len(fixed)
        or len(draft.headings) != len(fixed)
    ):
        raise ReelError("anchor_sequence", "Use every required phase and heading", 4)
    brief = voice_brief(lesson)
    positions = []
    previous = -1
    for i, (scene, phase) in enumerate(zip(mapping["scenes"], fixed, strict=True)):
        if set(scene) != {"beats"} or len(scene["beats"]) != len(phase):
            raise ReelError("anchor_sequence", "Use every required visual anchor", 4)
        for j, item in enumerate(scene["beats"]):
            if (
                set(item) != {"visual_cue", "anchor"}
                or item["visual_cue"]
                != brief["steps_in_order"][i]["spoken_clauses_in_order"][j]["visible_step"]
            ):
                raise ReelError(
                    "anchor_sequence", "Only exact source anchors and fixed cues are accepted", 4
                )
            anchor = item["anchor"]
            if phase[j]["action"] == "question":
                at = len(draft.narration) + 1
            elif i == len(fixed) - 1 and j == 0:
                at = len(draft.narration) + len(draft.question) + 2
            else:
                at = text.find(anchor, previous + 1)
            if at >= 0 and not text.startswith(anchor, at):
                at = -1
            if (
                at <= previous
                or (at and text[at - 1].isalnum())
                or (at + len(anchor) < len(text) and text[at + len(anchor)].isalnum())
                or not anchor
                or (not positions and at != 0)
            ):
                raise ReelError(
                    "anchor_order",
                    f"Phase{i + 1},beat{j + 1}: anchor must copy exact words at a later boundary: {anchor!r}",
                    4,
                )
            positions.append(at)
            previous = at
    endings = [*positions[1:], len(text)]
    spans = [text[a:b].strip() for a, b in zip(positions, endings, strict=True)]
    if " ".join(spans) != " ".join(text.split()):
        raise ReelError("anchor_coverage", "The map must retain the entire exact narration", 4)
    data = draft.model_dump(exclude={"narration", "question", "answer", "headings"})
    data["scenes"] = []
    cursor = 0
    for heading, phase in zip(draft.headings, fixed, strict=True):
        texts = spans[cursor : cursor + len(phase)]
        cursor += len(phase)
        data["scenes"].append({"heading": heading, "beats": [{"text": text} for text in texts]})
    for scene, phase in zip(data["scenes"], fixed, strict=True):
        for beat, binding in zip(scene["beats"], phase, strict=True):
            if binding["action"] == "question" and not beat["text"].endswith("?"):
                raise ReelError(
                    "question_anchor",
                    "The checkpoint anchor must cover its full question, then stop before the answer",
                    4,
                )
    return assemble(data, lesson)


def author(ask, lesson, work, feedback, state):
    """At most two reserved local calls per attempt, within the existing budgets."""
    mode = blueprint(lesson)["mode"]
    if uses_concrete_quotient(lesson) or mode in {"secant", "polynomial_limit", "power_rule"} or (mode == "difference_quotient" and uses_assumed_algebra(lesson)):
        from .beginner_author import author as concrete_author

        return concrete_author(ask, lesson, work, feedback, state)
    draft = state.get("draft")
    if draft is None or state.get("rewrite", False):
        if draft is None:
            system, user = (
                WRITE_SYSTEM,
                {
                    "explanation_outline": writing_brief(lesson),
                    "teaching_plan": lesson.extensions.get("teaching_plan", {}),
                    "spoken_word_target": word_target(lesson),
                    "checkpoint": checkpoint_brief(lesson),
                    "verified_checkpoint_answer": lesson.checkpoint.answer,
                    "word_budgets": {"narration": 95 if uses_concrete_quotient(lesson) else 80 if uses_assumed_algebra(lesson) else 90, "question": 8, "answer": 15 if uses_assumed_algebra(lesson) else 20},
                    "setup_budget": "At most16words for opening plus worked point; save room for the mathematical reasons.",
                    "answer_scope": "One short sentence with the verified value, linked to this lesson's method. Do not repeat the algebra.",
                    "field_order": "narration contains ONLY the worked example and its meaning, ending with the name derivative. question asks the new spot, without its answer. answer ALONE reveals the checkpoint result. Do not announce that result in narration.",
                    "duration_limit_seconds": 60,
                },
            )
        else:
            system, user = (
                EDIT_SYSTEM,
                {
                    "draft": deepcopy(draft),
                    "corrections": feedback[-1:],
                    "target_words": 100 if uses_assumed_algebra(lesson) else 115,
                    "teaching_plan": lesson.extensions.get("teaching_plan", {}),
                    "current_spoken_words": len(" ".join(draft[k] for k in ["narration", "question", "answer"]).split()),
                    "setup_budget": "Cut opening plus worked point to at most16words; preserve the reasons in the calculation.",
                    "answer_scope": "Cut the answer to one short sentence with the verified value. Do not repeat the algebra from the worked example.",
                    "outline": writing_brief(lesson),
                    "checkpoint": checkpoint_brief(lesson),
                },
            )
        if draft is None:
            data, stats = ask(system, user, work / "paragraph", writer_schema(lesson))
            data["headings"] = phase_headings(lesson)
            state["writer_stats"] = stats
        else:
            from .prose_edits import apply_targeted_edits, targeted_edit_schema

            unresolved = state.get("content_feedback", [])
            user["corrections"] = list(dict.fromkeys([*unresolved, *feedback[-1:]]))
            spec, targets = targeted_edit_schema(draft, user["corrections"])
            user["repair_targets"] = targets
            if targets:
                system = """Revise the assigned passages of this connected mathematics narration. Return JSON with edits; each item has ONLY edit_id and replacement. Return every assigned ID in order, no other fields. Do not echo the original text. Fix the CURRENT corrections at the assigned targets. Replace a command with a short causal explanation rather than adding a second numeric expansion. When compressing, remove repeated setup and subjects while preserving all facts/reasons. Follow the supplied lesson word target across narration/question/answer, at most135. Suggested replacement word counts are guidance; finish natural sentences, never abbreviate, merge or truncate words. Preserve the given values and target reasoning; keep assumed skills brief and leave formal notation on screen. Each replacement must actually change its source passage."""
            changes, stats = ask(system, user, work / "paragraph-edit", spec)
            data = apply_targeted_edits(draft, changes, targets)
            state.setdefault("repair_stats", []).append(stats)
        draft = NarrationDraft.model_validate(data)
        for field in ["narration", "question", "answer"]:
            setattr(draft, field, " ".join(getattr(draft, field).split()))
        state["draft"] = draft.model_dump()
        state["rewrite"] = True
        problems = []
        for field, limit in [("narration", 620 if uses_concrete_quotient(lesson) else 760), ("question", 80 if uses_concrete_quotient(lesson) else 100), ("answer", 110 if uses_concrete_quotient(lesson) else 140)]:
            if len(getattr(draft, field)) > limit:
                problems.append(f"Shorten {field} to at most{limit}characters while retaining its reasons and values.")
        count = len(draft.full_text.split())
        if not 55 <= count <= 135:
            problems.append(
                f"There are {count} spoken words. Rewrite to {word_target(lesson)} words combined; "
                "delete repetition rather than adding a second explanation."
            )
        for field in ["narration", "answer"]:
            if not getattr(draft, field).endswith((".", "!", "?")):
                problems.append(f"Finish the {field} with a complete sentence; do not truncate its final words.")
        if any(
            b["action"] in {"quotient_divide", "quotient_simplify"} for phase in blueprint(lesson)["phases"] for b in phase
        ):
            if not re.search(r"\bnonzero\b|\bnot zero\b|isn.t zero", draft.narration, re.I):
                problems.append(
                    "Before the checkpoint, explicitly say the step is NONZERO when explaining division/cancellation."
                )
        from fractions import Fraction

        from .narrative_timing import aliases

        if not any(
            re.search(r"(?<!\w)" + re.escape(a) + r"(?!\w)", draft.answer, re.I)
            for a in aliases(Fraction(lesson.checkpoint.answer))
        ):
            problems.append(
                "The answer field must reveal the verified checkpoint answer "
                + lesson.checkpoint.answer
                + "; retain that answer when shortening."
            )
        if len(draft.headings) != len(blueprint(lesson)["phases"]):
            problems.append("Use one heading per outlined phase.")
        from .narrative_language import causal_source_issues

        problems.extend(causal_source_issues(lesson, draft.narration, draft.answer))
        if uses_concrete_quotient(lesson):
            from .beginner_story import issues

            problems.extend(issues(lesson, draft.narration, draft.question, draft.answer))
        state["content_feedback"] = problems
        if problems:
            raise ReelError("paragraph_requirements", "\n".join(problems), 4)
        state["rewrite"] = False
    else:
        draft = NarrationDraft.model_validate(draft)
    try:
        spec = anchor_schema(draft, lesson)
        mapping, stats = ask(
            MAP_SYSTEM,
            {
                "narration": draft.full_text,
                "visual_sequence": [
                    {
                        "phase": i + 1,
                        "beats": [
                            {"action": binding["action"], "meaning": cue["visible_step"]}
                            for binding, cue in zip(phase, brief["spoken_clauses_in_order"], strict=True)
                        ],
                    }
                    for i, (phase, brief) in enumerate(zip(blueprint(lesson)["phases"], voice_brief(lesson)["steps_in_order"], strict=True))
                ],
                "corrections": feedback[-1:],
                "instruction": "Read the ENTIRE visual sequence before assigning anchors. Anchors mark clause STARTS, not fixed-sized chunks: all words until the next start belong to that action. Match each mathematical operation to where it is actually described. Reserve shrinking for approach, not the earlier nonzero-division clause; the limit result must accompany its final value.",
            },
            work / "anchors",
            spec,
        )
        story = compose(draft, mapping, lesson)
    except ReelError as exc:
        state["rewrite"] = exc.code not in {
            "anchor_order",
            "anchor_sequence",
            "anchor_coverage",
            "question_anchor",
            "anchor_semantics",
        }
        raise
    return story, {
        "authoring": "one_paragraph_then_exact_source_anchors",
        "writer": state["writer_stats"],
        "repairs": state.get("repair_stats", []),
        "mapper": stats,
        "source_word_count": len(draft.full_text.split()),
        "source_text_preserved": True,
        "headings_source": "trusted_semantic_phase_labels",
    }
