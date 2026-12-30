"""Bounded local-AI edits of exact prose spans; never executable text."""

import re
from copy import deepcopy

from .errors import ReelError


def edit_schema(draft):
    branches = []
    for field in ["narration", "question", "answer"]:
        source = draft[field]
        sentences = re.split(r"(?<=[.!?])\s+", source)
        spans = list(
            dict.fromkeys(
                " ".join(sentences[i : i + n])
                for i in range(len(sentences))
                for n in [1, 2]
                if i + n <= len(sentences)
            )
        )
        if field != "narration":
            spans.append(source)
        spans = [span for span in spans if span and source.count(span) == 1]
        branches.append(
            {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "field": {"const": field},
                    "original": {"enum": spans},
                    "replacement": {
                        "type": "string",
                        "maxLength": 260,
                        "pattern": r"^[A-Za-z0-9 ,.!?'’;:]*$",
                    },
                },
                "required": ["field", "original", "replacement"],
            }
        )
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {"edits": {"type": "array", "minItems": 1, "maxItems": 8, "items": {"oneOf": branches}}},
        "required": ["edits"],
    }


def apply_edits(draft, document):
    if set(document) != {"edits"} or not isinstance(document["edits"], list) or not 1 <= len(document["edits"]) <= 8:
        raise ReelError("paragraph_edit_shape", "Return1–8exact prose edits only", 4)
    result = deepcopy(draft)
    by_field = {}
    allowed = edit_schema(draft)["properties"]["edits"]["items"]["oneOf"]
    choices = {branch["properties"]["field"]["const"]: branch["properties"]["original"]["enum"] for branch in allowed}
    for edit in document["edits"]:
        if set(edit) != {"field", "original", "replacement"}:
            raise ReelError("paragraph_edit_shape", "Only field, original and replacement are allowed", 4)
        field, original, replacement = edit["field"], edit["original"], edit["replacement"]
        if field not in choices or original not in choices[field] or not isinstance(replacement, str):
            raise ReelError("paragraph_edit_span", "The original must be an offered exact unique source span", 4)
        replacement = " ".join(replacement.split())
        if len(replacement) > 260 or not re.fullmatch(r"[A-Za-z0-9 ,.!?'’;:]*", replacement):
            raise ReelError("paragraph_edit_shape", "Replacement must be bounded plain speech", 4)
        if original == replacement:
            raise ReelError("paragraph_edit_noop", "Replace the faulty span; copying it unchanged is not a repair", 4)
        at = draft[field].index(original)
        by_field.setdefault(field, []).append((at, at + len(original), replacement))
    for field, edits in by_field.items():
        edits.sort()
        if any(a[1] > b[0] for a, b in zip(edits, edits[1:], strict=False)):
            raise ReelError("paragraph_edit_overlap", "Exact prose edits cannot overlap", 4)
        source = draft[field]
        for start, end, replacement in reversed(edits):
            source = source[:start] + replacement + source[end:]
        result[field] = " ".join(source.split())
    return result


def targeted_edit_schema(draft, corrections):
    """Assign disjoint repair targets; the model supplies only replacement prose."""
    messages = "\n".join(corrections)
    targets = []

    def choose(field, pattern, reason):
        source = draft[field]
        for sentence in re.split(r"(?<=[.!?])\s+", source):
            if source.count(sentence) == 1 and re.search(pattern, sentence, re.I):
                existing = next((t for t in targets if t["field"] == field and t["original"] == sentence), None)
                if existing:
                    existing["reason"] += " " + reason
                else:
                    targets.append({"field": field, "original": sentence, "reason": reason})
                return

    if "identical factors" in messages:
        choose("narration", r"\bsquar(?:e|ing)\b", "Explain squaring as multiplication of identical factors; do not repeat numeric expansion.")
    if "matching cross terms" in messages:
        choose("narration", r"cross|expand|distribut", "Explain adding matching cross terms.")
    if "factoring works" in messages:
        choose("narration", r"factor", "Explain that the remaining terms share the step as a common factor.")
    if "nonlinear curve" in messages:
        choose("narration", r"proportional", "Remove the unsupported proportionality claim; describe the actual height difference across the horizontal step.")
    if "scalar-line mismatch" in messages:
        choose("narration", r"(?:slope|rate)\s+(?:approach\w*|become\w*)", "The connecting line approaches the tangent line; the average rate approaches the tangent slope. Preserve that quantity distinction.")
    if "geometric tangent line" in messages:
        targets = [t for t in targets if t["field"] != "answer"]
        targets.append({"field": "answer", "original": draft["answer"], "reason": "Keep the simplified average rate before its limit; name that numerical value the derivative and local tangent SLOPE, never a tangent line. One short natural sentence."})
    if "Name the derivative explicitly" in messages:
        choose("narration", r"\brule\b|doubl|\btwice\b|differentiat|\bpower\b", "Name taking the derivative at the worked rule/calculation, explaining that its value gives local tangent slope. Keep the ordinary calculation brief.")
    if "ordinary words" in messages:
        for field in ["narration", "question", "answer"]:
            choose(field, r"\bf\s+(?:of|prime)\b|\bx\s+equals\b|[0-9][A-Za-z]|[A-Za-z][0-9]", "Use the supplied function/quantity facts in ordinary spoken words, such as position squared and height, instead of f of x, f prime, x equals or joined number-letter notation. Preserve all given values and the meaning; keep a question as a question. Leave formal notation on screen.")
    if "optional calculus labels" in messages:
        for field in ["narration", "answer"]:
            choose(field, r"secant|tangent|quotient|nonzero|polynomial extension", "Use concrete up/across, a smaller gap and steepness at one spot. Explain the purpose of the action instead of reciting a calculus label. Keep the verified values and name derivative after its meaning.")
    if "across step above zero" in messages:
        choose("narration", r"closer|smaller|shrink|tiny|gap", "Explain that the gap gets smaller while staying above zero; keep the reason that this focuses on one spot. Use ordinary words, not nonzero.")
    if "verified settled steepness" in messages:
        choose("narration", r"settle|closer|derivative", "State the supplied verified steepness reached by ever smaller measurements, interpret it as up/down for tiny across movements here, then name the derivative.")
    if "Name the derivative after" in messages:
        choose("narration", r"That.s how steep|exact steepness|called|settles|settle|steepness right here", "After the settled value's concrete meaning, name that exact steepness at one spot the derivative. Keep the verified value and meaning.")
    if "checkpoint answer out" in messages:
        choose("narration", r"same method|at across position|at four|at five|at six", "Remove this premature checkpoint answer; its reveal belongs only in the answer field. Use this space for the main example's derivative name or purpose if missing.")
    if "average-rate connection" in messages:
        choose("narration", r"average|ratio|rate|simplif", "Briefly recall height change divided by horizontal step as average slope, before simplifying it and taking its limit.")
    if "worked limiting-value clause" in messages:
        choose("narration", r"\blimit|limiting|derivative", "State the supplied verified limiting value after the shrinking-interval explanation, then name the derivative as local slope; do not repeat the algebra.")
    if "visible simplification" in messages:
        choose("narration", r"average|rise over run|ratio|rate", "After recalling average slope, briefly cue its visible simplification using familiar algebra, with a nonzero step. Keep this before the shrinking-interval explanation; do not reteach algebra rules.")
    if "NONZERO" in messages:
        choose("narration", r"divid|cancel|simplif|average|rise over run", "State the nonzero step condition that makes division valid, before the limiting-motion explanation.")
    if "short answer" in messages or "answer field" in messages:
        targets = [t for t in targets if t["field"] != "answer"]
        targets.append({"field": "answer", "original": draft["answer"], "reason": "Use the supplied checkpoint facts in order: simplified average rate, its limit, the derivative."})
    if "spoken words" in messages or re.search(r"\bShorten\s+(?:narration|question|answer)\b", messages, re.I):
        candidates = []
        for field in ["narration", "answer"]:
            for sentence in re.split(r"(?<=[.!?])\s+", draft[field]):
                if draft[field].count(sentence) == 1 and len(sentence.split()) >= 9:
                    candidates.append((len(sentence.split()), field, sentence))
        for _, field, sentence in sorted(candidates, reverse=True):
            if any(t["field"] == field and (t["original"] in sentence or sentence in t["original"]) for t in targets):
                continue
            targets.append({"field": field, "original": sentence, "reason": "Compress this sentence while preserving its facts and causal reason.", "compression": True})
            if len(targets) >= 4:
                break
    if not targets:
        return edit_schema(draft), []
    rate_repair = "average-rate connection" in messages or "visible simplification" in messages
    if rate_repair:
        for target in targets:
            if target["field"] == "narration" and re.search(r"rate|average|ratio|divid|simplif", target["original"], re.I):
                untouched = draft["narration"].replace(target["original"], "", 1)
                if re.search(r"\bsimplif\w*", untouched, re.I):
                    target["reason"] += " Retain the ratio and nonzero links: height change over horizontal step gives average slope, with a nonzero step for valid division. An unchanged sentence already supplies simplification; DO NOT repeat that simplification in this replacement."
                    target["minimum_suggested_words"] = 20
                else:
                    target["reason"] += " Retain ALL three brief connections in this passage: height change over horizontal step gives average slope; the step is nonzero during division; familiar algebra simplifies the rate. One or two natural sentences are enough. Preserve the verified rate if already present; do not reteach distribution/factoring."
                    target["minimum_suggested_words"] = 26
    items = []
    for index, target in enumerate(targets[:8]):
        target["edit_id"] = f"r{index + 1}"
        target["suggested_words"] = 15 if target["field"] == "answer" else max(target.get("minimum_suggested_words", 5), int(len(target["original"].split()) * 0.7))
        items.append({
            "type": "object", "additionalProperties": False,
            "properties": {
                "edit_id": {"const": target["edit_id"]},
                "replacement": {"type": "string", "minLength": 1, "maxLength": min(260, max(24, int(len(target['original']) * 0.75))) if target.get("compression") else 260, "pattern": r"^[A-Za-z0-9 ,.!?'’;:]+[.!?]$"},
            },
            "required": ["edit_id", "replacement"],
        })
    return {
        "type": "object", "additionalProperties": False,
        "properties": {"edits": {"type": "array", "prefixItems": items, "items": False, "minItems": len(items), "maxItems": len(items)}},
        "required": ["edits"],
    }, targets[:8]


def apply_targeted_edits(draft, document, targets):
    if not targets:
        return apply_edits(draft, document)
    edits = document.get("edits")
    if set(document) != {"edits"} or not isinstance(edits, list) or len(edits) != len(targets):
        raise ReelError("paragraph_edit_shape", "Return exactly the assigned replacement IDs", 4)
    translated = []
    for item, target in zip(edits, targets, strict=True):
        if set(item) != {"edit_id", "replacement"} or item["edit_id"] != target["edit_id"]:
            raise ReelError("paragraph_edit_span", "Only assigned replacement IDs in order are allowed", 4)
        translated.append({"field": target["field"], "original": target["original"], "replacement": item["replacement"]})
    return apply_edits(draft, {"edits": translated})
