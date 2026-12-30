"""AI selects typed mathematical intent; trusted exact arithmetic builds claims.

The independent validator uses SymPy; this compiler uses Fraction polynomial
arithmetic. No expression strings are evaluated by either component.
"""

from fractions import Fraction
from math import comb
from typing import Annotated, Literal

from pydantic import Field, StringConstraints, model_validator

from .contracts import ID, Expr, Strict, ast_properties
from .creative import MathDraft
from .errors import ReelError
from .io import digest


class MathIntent(Strict):
    mode: Literal["derivative", "secant", "evaluation", "polynomial_limit", "identity", "difference_quotient"]
    function: Expr
    alternate: Expr | None = None
    worked_inputs: list[int] = Field(min_length=1, max_length=2)
    checkpoint_inputs: list[int] = Field(min_length=1, max_length=2)
    title: Annotated[str, StringConstraints(min_length=1, max_length=72)]
    concept_id: ID
    objective: Annotated[str, StringConstraints(min_length=1, max_length=500)]
    summary: Annotated[str, StringConstraints(min_length=1, max_length=600)]
    algebra_role: Literal["assumed_support", "learning_target"] = "assumed_support"

    @model_validator(mode="after")
    def bounded(self):
        ast_properties(self.function, {"x"})
        if self.alternate is not None:
            ast_properties(self.alternate, {"x"})
        count = 2 if self.mode == "secant" else 1
        if len(self.worked_inputs) != count or len(self.checkpoint_inputs) != count:
            raise ValueError(f"{self.mode} needs exactly {count} inputs for each example")
        if any(abs(x) > 5 for x in self.worked_inputs + self.checkpoint_inputs):
            raise ValueError("Use inputs from -5 to 5")
        if set(self.worked_inputs) == set(self.checkpoint_inputs):
            raise ValueError("The checkpoint must use a fresh input/example")
        if self.mode == "secant" and (
            len(set(self.worked_inputs)) != 2 or len(set(self.checkpoint_inputs)) != 2
        ):
            raise ValueError("A secant needs two distinct x coordinates")
        if self.mode == "identity" and (
            self.alternate is None or digest(self.function) == digest(self.alternate)
        ):
            raise ValueError("An identity needs a different typed expression presentation")
        return self


INTENT_SYSTEM = """Design ONE tiny math explanation matching the user's exact request. Return only JSON. Choose the mathematical function and example INPUT coordinates; trusted code will compute function values, derivatives, differences, quotients, answers and verification claims. Never supply computed output values as input coordinates. Preserve requested function and worked coordinates. Use derivative for local tangent intuition, slope examples and power-rule calculation. Points sliding closer are visual intuition and do not by themselves request difference_quotient. Use difference_quotient for an explicitly requested first-principles/definition/algebraic quotient derivation OR a request asking WHY the derivative gives local slope. That why-request should teach height change divided by step, and its limiting value, rather than jumping to a rule.
Choose algebra_role based on the curriculum stage and stated audience: assumed_support normally for calculus/rate/limit lessons whose students already know basic algebra; learning_target only when algebra techniques themselves are being taught or the brief explicitly requests their detailed explanation. Asking WHY a derivative works does not mean reteaching distribution, factoring or arithmetic. Explain the NEW conceptual connection in depth; routine simplification can be a brief visible step. These are proposed entry assumptions, never assessed student mastery.
Fields: mode ('derivative','secant','evaluation','polynomial_limit','identity','difference_quotient'), function (typed polynomial AST), alternate (null except an identity's alternative expression), worked_inputs (one integer, or TWO for secant endpoints), checkpoint_inputs (fresh one integer or two different secant endpoints), title,concept_id,objective,summary (one brief explanation). Only variable x, real numbers, small coefficients, degree at most 4 preferred. Inputs between -5 and 5. Default derivative example for x squared is input 3; checkpoint 4. A request about x cubed means the function x to power 3, not 3 times x. Secant endpoints 1 and 3 mean worked_inputs=[1,3], NOT the function values 1 and 9. Never calculate or encode y values here. For a polynomial limit the inputs are the approach values. For the first-principles derivative definition of a SPECIFIC polynomial at a point, use difference_quotient; trusted code constructs the quotient for a nonzero increment and its polynomial-extension limit. Do not use this for an arbitrary unknown function or a general theorem. Broad supported topics must be narrowed honestly; never substitute another subject.
AST types: {"op":"integer","value":3}; reduced {"op":"rational","numerator":1,"denominator":2}; {"op":"symbol","name":"x"}; {"op":"add","args":[AST,AST]}; {"op":"mul","args":[AST,AST]}; {"op":"pow","base":AST,"exponent":2}. Subtraction uses add and a negative term. Nonnegative integer powers only; no strings, roots, trig, symbolic division or executable code. For example x squared plus one is an add of pow(symbol x,2) and integer1. The summary explains only this objective; final narration/storyboard will be authored separately from the verified plan."""


def _coefficients(node):
    from .contracts import Add, Integer, Mul, Pow, Rational, Symbol

    if isinstance(node, Integer):
        return {0: Fraction(node.value)}
    if isinstance(node, Rational):
        return {0: Fraction(node.numerator, node.denominator)}
    if isinstance(node, Symbol):
        return {1: Fraction(1)}
    if isinstance(node, Add):
        out = {}
        for arg in node.args:
            for degree, value in _coefficients(arg).items():
                out[degree] = out.get(degree, Fraction()) + value
        return out
    if isinstance(node, Mul):
        out = {0: Fraction(1)}
        for arg in node.args:
            out = _multiply(out, _coefficients(arg))
        return out
    if isinstance(node, Pow):
        out = {0: Fraction(1)}
        base = _coefficients(node.base)
        for _ in range(node.exponent):
            out = _multiply(out, base)
        return out
    raise ValueError("Unsupported typed polynomial")


def _multiply(left, right):
    out = {}
    for a, x in left.items():
        for b, y in right.items():
            if a + b > 16:
                raise ValueError("Polynomial degree exceeded")
            out[a + b] = out.get(a + b, Fraction()) + x * y
    return out


def _number(value):
    value = Fraction(value)
    if max(abs(value.numerator), value.denominator) > 10**12:
        raise ValueError(
            "Exact result exceeds the bounded numeric vocabulary; choose smaller coefficients/inputs"
        )
    return (
        {"op": "integer", "value": value.numerator}
        if value.denominator == 1
        else {"op": "rational", "numerator": value.numerator, "denominator": value.denominator}
    )


def _polynomial(coeffs):
    terms = []
    for degree, c in sorted(coeffs.items(), reverse=True):
        if not c:
            continue
        if not degree:
            terms.append(_number(c))
            continue
        power = (
            {"op": "symbol", "name": "x"}
            if degree == 1
            else {"op": "pow", "base": {"op": "symbol", "name": "x"}, "exponent": degree}
        )
        terms.append(power if c == 1 else {"op": "mul", "args": [_number(c), power]})
    if not terms:
        return _number(0)
    return terms[0] if len(terms) == 1 else {"op": "add", "args": terms}


def compile_intent(intent: MathIntent, explanation_style="concept_first", derivative_focus=None):
    if derivative_focus not in {None, "local_meaning", "rule_application", "rule_explanation", "definition"}:
        raise ReelError("teaching_focus", "Unknown derivative teaching focus", 4)
    if intent.mode not in {"derivative", "difference_quotient"}:
        derivative_focus = None
    if intent.mode == "difference_quotient" and derivative_focus in {"rule_application", "rule_explanation"}:
        derivative_focus = "definition" if explanation_style == "concept_first" else "local_meaning"
    proof_mode = (
        "difference_quotient"
        if intent.mode == "derivative" and derivative_focus in {"local_meaning", "definition"}
        else intent.mode
    )
    coeffs = _coefficients(intent.function)
    derivative = {d - 1: c * d for d, c in coeffs.items() if d}

    def evaluate(cs, x):
        return sum((c * Fraction(x) ** d for d, c in cs.items()), Fraction())

    table = {"fx": intent.function.model_dump(mode="json")}
    given = ["fx"]
    claims = []

    def define(ref, node):
        table[ref] = node
        return ref

    def number(ref, value, is_given=False):
        define(ref, _number(value))
        if is_given:
            given.append(ref)
        return ref

    def claim(cid, kind, **fields):
        claims.append({"claim_id": cid, "claim_type": kind, "domain_ref": "real_x", **fields})
        return cid

    def value(prefix, x, source="fx", cs=None):
        xr = number(prefix + ".x", x, True)
        result = evaluate(coeffs if cs is None else cs, x)
        yr = number(prefix + ".value", result)
        cid = claim(
            prefix + ".eval",
            "evaluation",
            expression_ref=source,
            substitutions={"x": xr},
            expected_ref=yr,
        )
        return xr, yr, cid, result

    if proof_mode == "identity":
        define("alternate", intent.alternate.model_dump(mode="json"))
        claim("identity", "equality", lhs_ref="fx", rhs_ref="alternate")
    if proof_mode in {"derivative", "difference_quotient"}:
        define("df", _polynomial(derivative))
        claim("derivative", "derivative", expression_ref="fx", variable="x", expected_ref="df")
    checkpoint_claims = []
    for prefix, inputs in [
        ("worked", intent.worked_inputs),
        ("checkpoint", intent.checkpoint_inputs),
    ]:
        if proof_mode == "secant":
            a, b = inputs
            ax, ay, ac, va = value(prefix + ".a", a)
            bx, by, bc, vb = value(prefix + ".b", b)
            rise = vb - va
            run = Fraction(b - a)
            slope = rise / run
            rise_ast = {
                "op": "add",
                "args": [table[by], _number(-va)],
            }
            run_ast = {
                "op": "add",
                "args": [table[bx], _number(-a)],
            }
            for name, ast, result in [
                ("rise", rise_ast, rise),
                ("run", run_ast, run),
                ("slope", {"op": "mul", "args": [rise_ast, _number(1 / run)]}, slope),
            ]:
                left = define(prefix + "." + name + ".calculation", ast)
                right = number(prefix + "." + name, result)
                cid = claim(prefix + "." + name, "equality", lhs_ref=left, rhs_ref=right)
            answer = slope
            checkpoint_claims = [cid]  # new computed slope, not a tautological assertion
        elif proof_mode == "difference_quotient":
            x, _, _, _ = value(prefix, inputs[0])
            value(prefix + ".slope", inputs[0], "df", derivative)
            quotient = {}
            at = Fraction(inputs[0])
            for degree, coefficient in coeffs.items():
                for k in range(1, degree + 1):
                    quotient[k - 1] = quotient.get(k - 1, Fraction()) + coefficient * comb(degree, k) * at ** (degree - k)
            quotient_node = _polynomial(quotient)
            def increment_node(node):
                if isinstance(node, dict):
                    return {key: ("h" if key == "name" and item == "x" else increment_node(item)) for key, item in node.items()}
                if isinstance(node, list):
                    return [increment_node(item) for item in node]
                return node
            qr = define(prefix + ".quotient", increment_node(quotient_node))
            claims.append({"claim_id": prefix + ".quotient", "claim_type": "polynomial_difference_quotient", "expression_ref": "fx", "variable": "x", "at_ref": x, "increment": "h", "expected_ref": qr, "domain_ref": "nonzero_h"})
            answer = quotient.get(0, Fraction())
            zero = number("zero", 0, True)
            expected = number(prefix + ".limit", answer)
            claims.append({"claim_id": prefix + ".limit", "claim_type": "polynomial_limit", "expression_ref": qr, "variable": "h", "approach": zero, "expected_ref": expected, "domain_ref": "extension_h"})
            checkpoint_claims = [prefix + ".limit"]
        elif proof_mode == "derivative":
            x, y, c, v = value(prefix, inputs[0])
            _, _, cid, answer = value(prefix + ".slope", inputs[0], "df", derivative)
            checkpoint_claims = [cid]
        elif proof_mode == "polynomial_limit":
            xr, _, _, _ = value(prefix, inputs[0])
            answer = evaluate(coeffs, inputs[0])
            yr = number(prefix + ".limit", answer)
            cid = claim(
                prefix + ".limit",
                "polynomial_limit",
                expression_ref="fx",
                variable="x",
                approach=xr,
                expected_ref=yr,
            )
            checkpoint_claims = [cid]
        else:
            _, _, cid, answer = value(prefix, inputs[0])
            checkpoint_claims = [cid]
    cp = intent.checkpoint_inputs
    if proof_mode == "secant":
        question = f"For the same function, find the secant slope from x = {cp[0]} to x = {cp[1]}."
        explanation = (
            f"Divide the change in function value by the change in x. The exact slope is {answer}."
        )
    elif proof_mode == "difference_quotient":
        question = f"At x = {cp[0]}, what tangent slope does the difference quotient approach as h tends to zero?"
        explanation = f"The quotient is defined only for h not equal to zero. Its polynomial extension has limit {answer}."
    elif proof_mode == "derivative":
        question = f"For the same function, what is the tangent slope at x = {cp[0]}?"
        explanation = f"Evaluate the derivative at x = {cp[0]}. The slope is {answer}."
    elif proof_mode == "polynomial_limit":
        question = f"For the same polynomial, what is its limit as x approaches {cp[0]}?"
        explanation = f"Polynomials are continuous. Substitution gives {answer}."
    else:
        question = f"For the same expression, find its value at x = {cp[0]}."
        explanation = f"Exact substitution gives {answer}."
    try:
        prerequisites = {
            "secant": ["Function evaluation", "Slope as rise over run"],
            "derivative": ["Secant slope", "Tangent line intuition"],
            "difference_quotient": ["Secant slope", "Limits of polynomials"],
            "polynomial_limit": ["Function evaluation"],
            "evaluation": ["Arithmetic order of operations"],
            "identity": ["Polynomial arithmetic"],
        }[proof_mode]
        misconception = {
            "secant": "A secant slope is average change between two inputs, not necessarily the tangent slope at either endpoint.",
            "derivative": "The function value is a height; the derivative value is a tangent slope.",
            "difference_quotient": "Zero is excluded from the original quotient; taking the extension's limit is not substituting zero into a zero denominator.",
            "polynomial_limit": "Polynomial continuity justifies substitution here; this is not a rule for every possible function.",
            "evaluation": "Substitution must preserve grouping and the order of operations.",
            "identity": "Agreement at a single input is not a proof of a polynomial identity.",
        }[proof_mode]
        from .teaching import plan_for

        teaching_plan = plan_for(proof_mode, intent.algebra_role, prerequisites, explanation_style, derivative_focus)
        if explanation_style == "concrete_beginner" and proof_mode == "difference_quotient" and intent.algebra_role == "assumed_support":
            prerequisites = ["Reading coordinates", "Division as a per-one comparison"]
        if intent.algebra_role == "assumed_support":
            prerequisites = list(dict.fromkeys([*prerequisites, "Basic polynomial algebra"]))
        draft = MathDraft.model_validate(
            {
                "title": intent.title,
                "concept_id": intent.concept_id,
                "objective": intent.objective,
                "summary": intent.summary,
                "prerequisite_titles": prerequisites,
                "misconceptions": [misconception],
                "teaching_plan": teaching_plan.model_dump(),
                "symbols": [{"name": name, "domain": "real", "unit": "dimensionless"} for name in (["x", "h"] if proof_mode == "difference_quotient" else ["x"])],
                "domains": {"real_x": {"symbols": ["x"]}, **({"nonzero_h": {"symbols": ["h"], "excluded": [_number(0)]}, "extension_h": {"symbols": ["h"]}} if proof_mode == "difference_quotient" else {})},
                "expression_table": table,
                "given_expression_refs": list(dict.fromkeys(given)),
                "claims": claims,
                "checkpoint": {
                    "item_id": "checkpoint",
                    "objective_ref": intent.concept_id,
                    "prompt": question,
                    "expression_refs": ["fx"],
                    "answer": str(answer),
                    "explanation": explanation,
                    "claim_ids": checkpoint_claims,
                    "reveal_policy": "after_pause",
                    "pause_ms": 2000,
                },
                "editorial_review_items": [
                    {
                        "id": "meaning",
                        "text": intent.summary,
                        "justification": "Conceptual semantics and fidelity to the brief require human review; exact computed claims are checked independently.",
                    }
                ],
            }
        )
        if derivative_focus == "rule_explanation":
            from .power_rule import add_proof
            draft = add_proof(draft)
        return draft
    except ValueError as exc:
        raise ReelError("math_compile", str(exc), 4) from exc
