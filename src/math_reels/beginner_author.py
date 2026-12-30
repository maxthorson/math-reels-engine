"""AI-authored connected story cells with trusted visual bindings.

Cells are authoring boundaries only. Speech still uses one continuous request;
there are no synthesized pauses at cell or caption boundaries.
"""

import re
from copy import deepcopy

from .beginner_story import brief, issues
from .errors import ReelError
from .narrative import assemble, blueprint, check_language, phase_headings, schema, voice_brief
from .narrative_language import DOMAIN_REMINDERS
from .story_facts import brief as fact_brief
from .story_facts import cell_fact, connected_speech_issues, planning_speech_issues
from .teaching import uses_concrete_quotient, word_target
from .visual_math import augment

SYSTEM = """Write a clear, concrete spoken discovery story for a beginner, in about 105 to 120 words TOTAL. Return only the required JSON. The text cells join into ONE flowing paragraph, not twelve separate speeches. Read the full story plan first. Use commas and connected sentences across cells; do not restart with 'Now' or 'Next' at each cell. Cells only indicate when a matching picture changes. Write the meaning of the step, never animation instructions or mathematical jargon. No stage directions, invented values, f of x, x equals, secant, tangent, quotient or nonzero. Keep the verified facts in order. Shorten ideas before writing; finish natural clauses, never truncate or join words to fit. Do not recite every small decimal. Introduce an imaginary curved hill and a question. Give our across position and height. Pick another spot, state its across gap, THEN its up change, THEN explain the division and what its result means over the whole stretch. Bring the spot closer BECAUSE we want steepness at just our first spot. Keep the across gap above zero. Interpret the settled value for tiny movements, THEN name derivative. Ask the fresh checkpoint without revealing its answer; answer with its verified number and the smaller-step method. The final short cell can simply name that result the derivative there. The voice engine reads every cell together, so write it as a coherent story, with at most 135 words combined. Title/social copy must be accurate, specific and free of mastery promises."""

GENERAL_SYSTEM = """Write ONE coherent spoken discovery story divided into the supplied ordered text cells only so the right picture changes at the right words. Return the required JSON. Read the complete plan before writing. Begin with a short concrete question that the example answers. For a secant, explain its number as height change for each one across, averaged over the whole stretch. Use the supplied word target, never over 135 words total. Cells join into one continuous voice request; use connected sentences across cells, not separate mini lectures or repeated 'Now/Next'. Explain the NEW lesson idea and why each new step helps answer the opening question. Familiar arithmetic/algebra stays brief. Explain quantities before introducing a new term, using ordinary words rather than reciting notation or animation instructions. The first cell poses the unknown as a question; its function rule is already visible. The checkpoint needs only the new across positions; heights remain visible in the picture. Do not recite every fact field. Preserve the roles of numbers you mention: height, height DIFFERENCE, across distance, average rate and local slope are different quantities. Read each ordered input fact and suggested word count, then return only its spoken clause. Do not return the input JSON objects or word-count fields. Keep the needed mathematical values in the spoken sentence. A short clause may continue the preceding sentence. Keep each result's exact verified number in its result cell. When a cell offers domain_reminder, select one approved short sentence; it is spoken before your text in the same voice request. Your text explains the comparison without repeating that reminder or reteaching division by zero. A derivative-name cell names the local meaning without repeating the result value. Ask a complete fresh question in at most 80 characters, using the already-visible givens instead of reciting them again. Never end an unfinished list or conjunction with a question mark; its following cells reveal the answer with a brief method connection. No invented numbers, f of x, x equals, compact number-letter terms, filler, stage directions, chopped sentences or joined words. Formal notation belongs on screen. Do not introduce derivative/hill/limit terminology in an unrelated lesson. If a symbolic quotient is explicitly requested, explain its given meaning and nonzero condition while its trusted formula is shown; do not replace it with a different lesson. Titles/social copy are accurate and make no mastery promises."""


POWER_SYSTEM = """Write one short spoken explanation of WHY the supplied power rule works. The student already understands multiplication and a derivative as local change per step. Return the required JSON. The ordered cells are parts of ONE flowing paragraph of 105–120 words TOTAL, including the domain reminder, question and answer. Never exceed 135 words. Plan the whole short explanation before filling its cells.
Begin with a concrete question about the given power. Explain that it multiplies equal copies of the position. Every copy gains the same tiny step together. Select the step from one copy and the original position from the other copies; those remaining copies explain the lower power. The first highlighted contribution gets the explanation. The next highlights need only short continuation clauses, about three or four words each. Collect the equal contributions to explain the coefficient. The full height change also has extra terms containing multiple step factors. Divide height change by a nonzero step; the extra part still contains step factors, which vanish as the step shrinks. Name the surviving local rate the derivative. Apply it briefly at the worked position, ask the fresh checkpoint, and reveal its verified answer with the same method.
Use ordinary spoken words: position, step, copies, height change. Say numbers naturally. Never speak the letters x or h, compact formulas, 'x equals', production instructions or advanced jargon. Formal notation is already on screen. Position plus step is an input, not a height. Do not say only one copy physically changes. Do not repeat the rule, setup or calculation. A short cell may continue the preceding sentence; finish complete thoughts across the paragraph without fillers, chopped sentences or joined words. Results belong in result cells, never the preceding substitution or question. Select the required short nonzero reminder and do not repeat it in your clause. Write accurate title/social metadata without mastery promises."""


def author(ask, lesson, work, feedback, state):
    lesson = augment(lesson)
    plan = voice_brief(lesson)
    fixed = blueprint(lesson)["phases"]
    domain_cells = {
        (i, j)
        for i, phase in enumerate(fixed)
        for j, binding in enumerate(phase)
        if binding["action"] in {"average_rate", "nonzero"}
    }
    concrete = uses_concrete_quotient(lesson)
    if concrete:
        facts, checkpoint = brief(lesson), None
    else:
        facts, checkpoint = fact_brief(lesson), None
        # Send data about the quantities, rather than imperative production
        # notes that the writer previously copied into the spoken track.
        for phase, bindings in zip(plan["steps_in_order"], fixed, strict=True):
            for cell, binding in zip(phase["spoken_clauses_in_order"], bindings, strict=True):
                cell["visible_step"] = cell_fact(lesson, binding)
    # Generic routes receive complete compiler-owned facts in their input.
    # Returning only text avoids spending the worker budget copying those
    # immutable objects. The established concrete route retains its transport.
    power = plan["story_kind"] == "power_rule"
    spec = schema(lesson, include_cues=concrete or power)
    spec["properties"]["title"]["pattern"] = r"^[A-Za-z][A-Za-z0-9 ,.!?'’;:()-]*$"
    if not concrete:
        # This affects JSON syntax only; spaces inside speech remain ordinary
        # text. The installed LLGuidance compiler supports this schema option.
        spec["x-guidance"] = {"whitespace_flexible": False}
    headings = phase_headings(lesson)
    for i, phase in enumerate(spec["$defs"].values()):
        phase["properties"]["heading"] = {"const": headings[i]}
        if not concrete:
            for j, cell in enumerate(phase["properties"]["beats"]["prefixItems"]):
                if power:
                    from .power_rule import spoken_scaffolding

                    choices = spoken_scaffolding(lesson, fixed[i][j])
                    if choices:
                        cell["properties"]["text"]["enum"] = choices
                if i == 0 and j == 0:
                    cell["properties"]["text"]["pattern"] = r"^[A-Za-z0-9 ,.!?'’;:]+\?$"
                if (i, j) in domain_cells:
                    if plan["story_kind"] == "power_rule":
                        cell["properties"]["text"]["maxLength"] -= (
                            max(map(len, DOMAIN_REMINDERS)) + 1
                        )
                    # A small validated choice avoids an expensive bounded
                    # substring regex. The explanation remains AI-authored.
                    cell["properties"] = {
                        "domain_reminder": {"enum": list(DOMAIN_REMINDERS)},
                        **cell["properties"],
                    }
                    cell["required"] = ["domain_reminder", *cell["required"]]
                if i == len(spec["$defs"]) - 2:
                    plan["steps_in_order"][i]["spoken_clauses_in_order"][j][
                        "suggested_spoken_words"
                    ] = 7
    user = {
        "facts_and_purpose": facts,
        "checkpoint_facts": checkpoint,
        "teaching_plan": lesson.extensions.get("teaching_plan", {}),
        "spoken_word_target": word_target(lesson),
        "metadata_instruction": "Write an informative ordinary-word title for the cover, an accurate social caption and a named next concept. Punctuation or numbers alone are invalid metadata.",
        "connected_story_plan": plan,
        "word_guidance": "Around 95 words before the checkpoint, 7 for its question, 14 for its answer. Short cells may continue a sentence; do not repeat subjects.",
        "cell_instruction": (
            "For EACH cell, first read its fixed visual_cue and word_target, then write ONLY that clause in text, roughly 5–12 words."
            if concrete
            else "For EACH cell, read its ordered input facts and suggested word count, then return ONLY the spoken clause in text, roughly 5–12 words. Keep needed values in speech; omit the input JSON objects and quota fields."
        )
        + " Do not put the whole explanation in the first cell. No other step's words belong in that cell. All cells together make the one story.",
        "corrections": feedback[-1:],
    }
    if plan["story_kind"] == "power_rule":
        user["cell_instruction"] = (
            "Repeat each compiler-owned visual_cue and word_target EXACTLY before its text. "
            "Some short opening/connective/domain/naming clauses have fixed choices: select one. The conceptual explanations and examples are your own connected prose. "
            "Use each cell's suggested_spoken_words as its small share of ONE 105–120-word paragraph. Several cells need only 3–4 words continuing the same sentence. Explain the first factor contribution once; the next highlighted factors need only short continuation clauses. Do not repeat the setup, calculation or entire rule in every cell. Result cells give the verified answer; substitution cells must not reveal it early. No joined words or chopped sentences."
        )
        user["word_guidance"] = (
            "The complete paragraph has about 115 words INCLUDING the domain reminder and checkpoint. Short visual steps do not each need a full explanatory sentence. Follow the differentiated quotas, especially the repeated highlights and brief arithmetic."
        )
        user["power_reason_precision"] = (
            "Every factor gains the step together. Position plus step is the NEW INPUT, not the new height; the function's product gives its height. The highlighted contributions CHOOSE the step from one factor and the original position from the others in the product expansion; do not claim only one factor physically changes. Mixed terms also exist. After division by a nonzero step they still contain a step, so they vanish in the limit. Explain why the number of factors gives the coefficient and why the other factors give the lower power. Keep familiar expansion brief; do not replace this rule explanation with an introductory hill/slope lesson."
        )
    if state.get("cell_draft"):
        user["revision_task"] = (
            "Write a fresh concise story from the supplied verified facts, fixing the current corrections. Do not repeat the prior lengthy setup. Keep the same cell order and natural sentences; never chop or join words."
        )
    system = (
        SYSTEM
        if concrete
        else POWER_SYSTEM
        if plan["story_kind"] == "power_rule"
        else GENERAL_SYSTEM
    )
    data, stats = ask(system, user, work / "connected-story", spec)
    state["cell_draft"] = deepcopy(data)
    for field in ("title", "social_caption", "next_concept"):
        if not re.search(r"[A-Za-z]{2,}", data.get(field, "")):
            raise ReelError(
                "beginner_story_requirements",
                f"Give {field} informative ordinary words about this lesson; punctuation or numbers alone are not meaningful social metadata.",
                4,
            )
    data = deepcopy(data)
    if not concrete:
        scenes = data.get("scenes", [])
        if len(scenes) != len(spec["$defs"]):
            raise ReelError("narrative_sequence", "The fixed story phases changed", 4)
        for i, (scene, phase) in enumerate(zip(scenes, spec["$defs"].values(), strict=True)):
            cells = phase["properties"]["beats"]["prefixItems"]
            if len(scene.get("beats", [])) != len(cells):
                raise ReelError("narrative_sequence", "The fixed story cells changed", 4)
            for j, beat in enumerate(scene["beats"]):
                domain_cell = (i, j) in domain_cells
                expected_fields = {"domain_reminder", "text"} if domain_cell else {"text"}
                if power:
                    expected_fields |= {"visual_cue", "word_target"}
                    cue = plan["steps_in_order"][i]["spoken_clauses_in_order"][j]
                    if (
                        beat.get("visual_cue") != cue["visible_step"]
                        or beat.get("word_target") != cue["suggested_spoken_words"]
                    ):
                        raise ReelError(
                            "narrative_sequence",
                            "The fixed power-rule facts or word guidance changed",
                            4,
                        )
                if set(beat) != expected_fields:
                    raise ReelError(
                        "narrative_sequence",
                        "Return only spoken text; mathematical facts and visual bindings belong to the compiler",
                        4,
                    )
                choices = cells[j]["properties"]["text"].get("enum")
                if choices and beat["text"] not in choices:
                    raise ReelError(
                        "narrative_sequence", "A compiler-owned spoken scaffold changed", 4
                    )
                if domain_cell:
                    reminder = beat.pop("domain_reminder")
                    if reminder not in DOMAIN_REMINDERS:
                        raise ReelError(
                            "narrative_sequence", "The required domain reminder changed", 4
                        )
                    beat["text"] = reminder + " " + beat["text"]
    paragraphs = [" ".join(b["text"] for b in s["beats"]) for s in data["scenes"]]
    narration = " ".join(paragraphs[:-2])
    question, answer = paragraphs[-2:]
    if concrete:
        problems = issues(lesson, narration, question, answer)
    else:
        from .narrative_language import causal_source_issues

        problems = causal_source_issues(lesson, narration, answer)
        problems.extend(connected_speech_issues(lesson, narration, question, answer))
    problems.extend(planning_speech_issues(" ".join(paragraphs)))
    if plan["story_kind"] == "power_rule":
        from .power_rule import raw_speech_issues

        problems.extend(raw_speech_issues(data, lesson))
    words = len(" ".join(paragraphs).split())
    if not 55 <= words <= 135:
        problems.append(
            f"There are {words} spoken words; rewrite the whole story to 105–120 without dropping the reasons or truncating sentences."
        )
    if re.search(r"[,;:]\s*[.!?]", narration + " " + answer):
        problems.append(
            "Repair the broken sentence ending; punctuation alone cannot complete a thought."
        )
    if problems:
        raise ReelError("beginner_story_requirements", "\n".join(problems), 4)
    story = assemble(data, lesson)
    check_language(story, lesson)
    return story, {
        "authoring": "connected_story_cells",
        "writer": stats,
        "spoken_words": words,
        "compiler_scaffold_cells": sum(
            bool(cell["properties"]["text"].get("enum"))
            for phase in spec["$defs"].values()
            for cell in phase["properties"]["beats"]["prefixItems"]
        ),
        "speech": "one_continuous_request",
        "output_transport": "fact_cue_echo_with_domain_choice"
        if power
        else "fixed_cue_echo"
        if concrete
        else "spoken_text_cells_with_domain_choice"
        if domain_cells
        else "spoken_text_cells_only",
    }
