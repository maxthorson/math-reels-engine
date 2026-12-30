"""Verified quantities and a meaning-first brief, never a per-reel spoken script."""

import re
from fractions import Fraction

from .contracts import Evaluation, PolynomialLimit
from .narrative_timing import SMALL, TENS, aliases
from .visual_math import ground


def number_text(node):
    value = ground(node)
    denominator = value.denominator
    for factor in [2, 5]:
        while denominator % factor == 0:
            denominator //= factor
    if denominator != 1:
        return str(value)
    sign = "-" if value < 0 else ""
    numerator = abs(value.numerator)
    integer, remainder = divmod(numerator, value.denominator)
    digits = []
    while remainder:
        digit, remainder = divmod(remainder * 10, value.denominator)
        digits.append(str(digit))
    return sign + str(integer) + ("." + "".join(digits) if digits else "")


def contains_number(text, value):
    # Match complete numeric phrases, not an integer prefix of a decimal or
    # fraction, nor a positive magnitude inside a negative value. This remains
    # an occurrence check, not a proof of the sentence's mathematical role.
    numeral = r"(?:\d+|" + "|".join(SMALL + [s for s in TENS if s] + ["hundred", "thousand"]) + ")"
    left = r"(?<![\w./\-−])(?<!minus )(?<!negative )(?<!divided by )"
    right = (r"(?!\w|\.\d|/\d|[ -]+point[ -]+(?:zero|one|two|three|four|five|six|seven|eight|nine|\d)\b"
             r"|[ -]+(?:over|divided by)[ -]+" + numeral + r"\b|[ -]+(?:half|halves|thirds?|quarters?|fifths?|eighths?)\b)")
    for word in aliases(Fraction(value)):
        for match in re.finditer(left + re.escape(word) + right, text, re.I):
            prefix = text[:match.start()]
            if re.search(numeral + r"[ -]+over[ -]*$", prefix, re.I):
                continue
            if re.search(numeral + r"[ -]+point[ -]+(?:(?:zero|one|two|three|four|five|six|seven|eight|nine|\d)[ -]+)*$", prefix, re.I):
                continue
            return True
    return False


def brief(lesson):
    table = lesson.expression_table
    point = next(
        c for c in lesson.claims if isinstance(c, Evaluation) and c.claim_id == "worked.eval"
    )
    limit = next(
        c for c in lesson.claims if isinstance(c, PolynomialLimit) and c.claim_id == "worked.limit"
    )
    samples = lesson.extensions["visual_math"]["measurements"]
    facts = [
        {name: number_text(table[s[name + "_ref"]]) for name in ["across", "up", "rate"]}
        for s in samples
    ]
    return {
        "subject": "Why a derivative tells how steep a curve is right at one spot",
        "audience": "A beginner who can read coordinates and do basic arithmetic; do not assume formal calculus vocabulary.",
        "story_context": "Use a curved hill or path as an explicit analogy for the graph. Open with a concrete reason to care about how steep it is where you stand. Be clear and respectful, not babyish.",
        "facts_in_order": [
            {
                "where_we_stand": {
                    "across": number_text(table[next(iter(point.substitutions.values()))]),
                    "height": number_text(table[point.expected_ref]),
                }
            },
            {"choose_a_second_spot_then_describe_across_then_up": facts[0]},
            "Explain what dividing up by across means: how much height change for each one across. The result describes the entire stretch between the two spots.",
            "A curve bends over that stretch. We want just our first spot, so bring the second spot closer. Make the gap smaller while keeping it above zero, not dividing by zero.",
            {
                "smaller_measurements_shown_on_screen": facts[1],
                "purpose": "Show the steepness number getting closer to its settled value; do not recite all the decimals.",
            },
            {
                "settled_steepness": number_text(table[limit.expected_ref]),
                "meaning": "Near this spot, a tiny across-movement produces approximately this many times as much signed height change. Do NOT say a whole unit step on this curved graph has exactly that rise.",
            },
            "Only after explaining that meaning, name the exact steepness at one spot: the derivative. Do not introduce secant, quotient, tangent or nonzero as unexplained labels.",
        ],
        "writing_rule": "Link each sentence to why the next step helps answer the opening question. Describe things the learner can picture, not Manim actions or mathematical labels. Familiar algebra stays behind the scenes unless it is the lesson target.",
    }


def issues(lesson, narration, question, answer):
    problems = []
    if re.search(
        r"\b(?:secant|tangent|quotient|nonzero)\b|\bpolynomial extension\b",
        narration + " " + answer,
        re.I,
    ):
        problems.append(
            "For this beginner explanation, replace optional calculus labels with their concrete meaning: up/across measurements, a smaller gap and steepness right at one spot. Keep derivative as the new name after its meaning."
        )
    if not re.search(r"\b(?:across|sideways)\b", narration, re.I) or not re.search(
        r"\b(?:up|down|height|higher|lower)\b", narration, re.I
    ):
        problems.append(
            "Explain the across distance and the up/down height change as visible quantities before naming steepness."
        )
    if not re.search(r"\b(?:divid\w*|for each|for every|per one)\b", narration, re.I):
        problems.append(
            "Explain what dividing up by across tells us: height change for each one across; do not merely say average rate."
        )
    if not re.search(r"\b(?:spot|right here|right there|under your|one place)\b", narration, re.I):
        problems.append(
            "Connect smaller steps to the purpose: finding steepness at one spot instead of across a whole stretch."
        )
    if not re.search(r"\b(?:smaller|closer|tiny|tinier|shrink\w*)\b", narration, re.I):
        problems.append(
            "Explain why making the across gap smaller focuses the measurement on the chosen spot."
        )
    if not re.search(
        r"\b(?:not zero|never zero|above zero|positive|different points)\b|isn.t zero",
        narration,
        re.I,
    ):
        problems.append(
            "Keep the across step above zero during division. Say that simply, without the technical word nonzero."
        )
    limit = next(
        c for c in lesson.claims if isinstance(c, PolynomialLimit) and c.claim_id == "worked.limit"
    )
    if not contains_number(narration, ground(lesson.expression_table[limit.expected_ref])):
        problems.append(
            "State the verified settled steepness in the main explanation before naming the derivative."
        )
    for sentence in re.split(r"(?<=[.!?])\s+", narration):
        if (re.search(r"\btiny\b", sentence, re.I)
                and re.search(r"\b(?:gives?|produces?|changes?|rises?)\b", sentence, re.I)
                and contains_number(sentence, ground(lesson.expression_table[limit.expected_ref]))
                and re.search(r"\b(?:up|down|height)\b", sentence, re.I)
                and not re.search(r"\btimes\b|\bper\b|\bfor (?:each|every)\b", sentence, re.I)):
            problems.append("Interpret the derivative as a RATIO: about that many TIMES as much height change as across movement near this spot. A tiny step does not give a fixed height jump of that number. Repair that misleading sentence.")
            break
    if re.search(r"\b[A-Za-z]{24,}\b", narration + " " + question + " " + answer):
        problems.append("Restore real word spaces; an extremely long joined token is not concise speech. Rewrite the idea naturally instead of merging words.")
    sample = lesson.extensions["visual_math"]["measurements"][0]
    buddy = lesson.extensions["visual_math"]["secant"]["buddy_claim_id"]
    buddy_height = next(c.expected_ref for c in lesson.claims if c.claim_id == buddy)
    for sentence in re.split(r"(?<=[.!?])\s+", narration):
        if (ground(lesson.expression_table[sample["up_ref"]]) != ground(lesson.expression_table[buddy_height])
                and re.search(r"\bheight\s+(?:there\s+)?(?:is|equals)\b", sentence, re.I)
                and contains_number(sentence, ground(lesson.expression_table[sample["up_ref"]]))
                and not re.search(r"\b(?:chang\w*|difference|higher|lower|rose|rises?)\b", sentence, re.I)):
            problems.append("Describe how much HIGHER or LOWER the second spot is than our first spot. The supplied up amount is a height DIFFERENCE, not the absolute height there.")
            break
    if not re.search(r"\bderivative\b", narration, re.I):
        problems.append("Name the derivative after explaining the settled steepness at one spot in the main narration.")
    point = next(
        c for c in lesson.claims if isinstance(c, Evaluation) and c.claim_id == "checkpoint.eval"
    )
    if not contains_number(
        question, ground(lesson.expression_table[next(iter(point.substitutions.values()))])
    ):
        problems.append(
            "Ask the actual fresh checkpoint position using ordinary across/height words."
        )
    checkpoint = next(c for c in lesson.claims if c.claim_id == "checkpoint.limit")
    cp_value = ground(lesson.expression_table[checkpoint.expected_ref])
    cp_input = ground(lesson.expression_table[next(iter(point.substitutions.values()))])
    if cp_value != ground(lesson.expression_table[limit.expected_ref]):
        for sentence in re.split(r"(?<=[.!?])\s+", narration):
            if (contains_number(sentence, cp_value) and contains_number(sentence, cp_input)
                    and re.search(r"method|gives|steepness|derivative|settle", sentence, re.I)):
                problems.append("Keep the fresh checkpoint answer out of the main narration; reveal it only in the answer field after the question.")
                break
    return problems
