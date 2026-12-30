"""Narrow, non-evaluating fidelity checks for explicit polynomial requests.

Unrecognized/ambiguous language stays with the planner and human review. This
is not a general natural-language math parser or evidence of prose correctness.
"""

import re
from fractions import Fraction

from pydantic import TypeAdapter

from .contracts import Expr, ast_properties
from .errors import ReelError

NUMBERS = dict(zip("zero one two three four five six seven eight nine ten eleven twelve".split(), range(13), strict=True))
PREFIX = re.compile(r"f\s*\(\s*x\s*\)\s*=\s*|(?:derivative|slope|limit|value)\s+of\s+|(?:function|polynomial)\s+|\bevaluate\s+", re.I)
TOKENS = re.compile(r"\d+(?:\.\d+)?|[a-z]+|\*\*|[^\s]", re.I)
ENDS = {"at", "as", "from", "between", "for", "gives", "give", "with", "using", "and", "is", "has", ".", ",", ";", "?", "!", ":"}


def requested_explanation_style(prompt):
    """Honor a narrow explicit symbolic-display request; default to meaning first.

    A request for an intuitive definition alone does not imply detailed algebra.
    Unrecognized presentation language remains a planner/human-review question.
    """
    if re.search(r"\b(?:without|avoid|do not show|don't show)\b[^.!?]{0,40}\b(?:symbolic|algebra|quotient)\b", prompt, re.I):
        return "concrete_beginner"
    if re.search(r"\b(?:show|write|derive)\b[^.!?]{0,100}\b(?:difference quotient|nonzero.increment quotient|symbolic (?:difference )?quotient|algebraic (?:difference )?quotient|quotient in h)\b", prompt, re.I):
        return "concept_first"
    return "concrete_beginner"


def number(value):
    value = Fraction(value)
    return ({"op": "integer", "value": value.numerator} if value.denominator == 1 else
            {"op": "rational", "numerator": value.numerator, "denominator": value.denominator})


def requested_derivative_focus(prompt):
    """Choose an editorial focus without changing the requested math operation."""
    if requested_explanation_style(prompt) == "concept_first":
        return "definition"
    if re.search(r"\bpower[ -]rule\b|\b(?:derivative|differentiation) (?:rule|formula)\b", prompt, re.I):
        return "rule_explanation" if re.search(r"\b(?:explain|teach|understand|why)\b", prompt, re.I) else "rule_application"
    if re.match(r"\s*(?:(?:just|only)\s+)?(?:calculate|compute|differentiate|find\s+(?:the\s+)?derivative)\b", prompt, re.I):
        return "rule_application"
    if re.search(r"\b(?:explain|teach|understand|meaning|means?|intuit\w*|introduce)\b|\bwhat\s+(?:is|are)\b", prompt, re.I):
        return "local_meaning"
    return "rule_application"


class PolynomialWords:
    def __init__(self, text):
        self.tokens = TOKENS.findall(text.lower())[:130]
        self.i = 0
        self.depth = 0

    def peek(self):
        return self.tokens[self.i] if self.i < len(self.tokens) else None

    def take(self):
        value = self.peek()
        self.i += 1
        if self.i > 128:
            raise ValueError("bounded polynomial request")
        return value

    def atom(self):
        self.depth += 1
        if self.depth > 16:
            raise ValueError("bounded grouping")
        try:
            token = self.take()
            if token in {"-", "negative"}:
                return {"op": "mul", "args": [number(-1), self.power()]}
            if token == "(":
                node = self.add()
                if self.take() != ")":
                    raise ValueError("unclosed grouping")
                return node
            if token == "x":
                return {"op": "symbol", "name": "x"}
            if token in NUMBERS:
                return number(NUMBERS[token])
            if token and re.fullmatch(r"\d+(?:\.\d+)?", token) and len(token) <= 16:
                return number(Fraction(token))
            raise ValueError("unrecognized polynomial atom")
        finally:
            self.depth -= 1

    def power(self):
        node = self.atom()
        if self.peek() in {"squared", "cubed", "^", "**"}:
            token = self.take()
            if token in {"squared", "cubed"}:
                exponent = 2 if token == "squared" else 3
            else:
                token = self.take()
                exponent = NUMBERS[token] if token in NUMBERS else int(token)
            if not 0 <= exponent <= 16:
                raise ValueError("bounded exponent")
            node = {"op": "pow", "base": node, "exponent": exponent}
        return node

    def multiply(self):
        node = self.power()
        while self.peek() in {"*", "times", "x", "("}:
            if self.peek() in {"*", "times"}:
                self.take()
            node = {"op": "mul", "args": [node, self.power()]}
        return node

    def add(self):
        node = self.multiply()
        while self.peek() in {"+", "plus", "-", "minus"}:
            sign = self.take()
            right = self.multiply()
            if sign in {"-", "minus"}:
                right = {"op": "mul", "args": [number(-1), right]}
            node = {"op": "add", "args": [node, right]}
        return node


def constraints(prompt):
    from .intent import _coefficients

    text = prompt.replace("²", " squared").replace("³", " cubed").replace("−", "-")
    candidates = {}
    for match in PREFIX.finditer(text):
        try:
            parser = PolynomialWords(text[match.end():])
            value = TypeAdapter(Expr).validate_python(parser.add())
            ast_properties(value, {"x"})
            if parser.peek() is not None and parser.peek() not in ENDS:
                continue  # Never accept a recognized prefix of unsupported notation.
            signature = tuple(sorted((d, c) for d, c in _coefficients(value).items() if c))
            candidates[signature] = value.model_dump(mode="json")
        except (ValueError, TypeError, RecursionError):
            continue
    result = {"function": next(iter(candidates.values()))} if len(candidates) == 1 else {}
    # Restrict only the explicit why-derivative-finds-slope request, not every
    # calculus question containing "why" (e.g. why a particular slope is negative).
    if re.search(r"\bwhy\b[^.!?]{0,100}\bderivative\b[^.!?]{0,100}\b(?:gives?|finds?|measures?|describes?)\b[^.!?]{0,60}\bslope\b", text, re.I):
        result["mode"] = "difference_quotient"
    return result


def check_intent(intent, required):
    from .intent import _coefficients

    if "mode" in required and intent.mode != required["mode"]:
        raise ReelError("intent_fidelity", "This request asks WHY the derivative gives local slope. Use the specific-polynomial difference quotient and its limiting tangent connection; familiar algebra can remain brief.", 4)
    if "function" in required:
        expected = TypeAdapter(Expr).validate_python(required["function"])
        def normal(value):
            return {d: c for d, c in _coefficients(value).items() if c}

        if normal(intent.function) != normal(expected):
            raise ReelError("intent_fidelity", "The selected function differs from the explicit requested polynomial. Preserve this typed function exactly up to polynomial equality: " + str(required["function"]), 4)
