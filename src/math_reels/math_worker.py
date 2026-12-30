"""A bounded, killable trusted math process; never parses expression strings."""

import sys

from .contracts import (
    Add,
    Derivative,
    Equality,
    Evaluation,
    Integer,
    LessonPlan,
    Mul,
    PolynomialDifferenceQuotient,
    PolynomialLimit,
    Pow,
    Rational,
    Symbol,
)
from .io import canonical, parse_json


def evaluate(request):
    import sympy as sp

    lesson = LessonPlan.model_validate(request["lesson"])
    claim = next(c for c in lesson.claims if c.claim_id == request["claim_id"])
    domain = lesson.domains[claim.domain_ref]
    symbols = {s.name: sp.Symbol(s.name, real=True) for s in lesson.symbols}

    def build(node):
        if isinstance(node, Integer):
            return sp.Integer(node.value)
        if isinstance(node, Rational):
            return sp.Rational(node.numerator, node.denominator)
        if isinstance(node, Symbol):
            return symbols[node.name]
        if isinstance(node, Add):
            return sp.Add(*(build(x) for x in node.args))
        if isinstance(node, Mul):
            return sp.Mul(*(build(x) for x in node.args))
        if isinstance(node, Pow):
            return sp.Pow(build(node.base), node.exponent)
        raise ValueError("Unsupported AST")

    expressions = {key: build(node) for key, node in lesson.expression_table.items()}
    allowed = {symbols[x] for x in domain.symbols}

    def result(verdict, method, evidence, checked=True):
        return {"verdict": verdict, "method": method, "domain_checked": checked, "evidence": evidence}

    if domain.interval:
        low, high = map(build, domain.interval)
        if low >= high:
            return result("error", "domain", "Domain interval must have positive width", False)
    else:
        low = high = None

    if isinstance(claim, Equality):
        if lesson.expression_table[claim.lhs_ref].model_dump() == lesson.expression_table[claim.rhs_ref].model_dump():
            return result("unsupported", "tautology_not_computation", "An identical expression on both sides does not verify a computed result", False)
        lhs, rhs = expressions[claim.lhs_ref], expressions[claim.rhs_ref]
        method = "exact_polynomial_identity"
    elif isinstance(claim, Evaluation):
        source, rhs = expressions[claim.expression_ref], expressions[claim.expected_ref]
        substitutions = {symbols[k]: expressions[v] for k, v in claim.substitutions.items()}
        if any(v.free_symbols or v.is_Rational is not True for v in substitutions.values()):
            return result("unsupported", "evaluation", "Substitutions must be ground rationals", False)
        if not source.free_symbols <= set(substitutions) or rhs.free_symbols:
            return result("unsupported", "evaluation", "Evaluation must produce a ground exact answer", False)
        if not source.free_symbols <= allowed or not set(substitutions) <= allowed:
            return result("error", "domain", "Claim uses symbols outside its domain", False)
        for value in substitutions.values():
            if low is not None and (value < low or value > high or (value == low and domain.left_open) or (value == high and domain.right_open)):
                return result("false", "domain_membership", "Substitution outside interval")
            if value in [build(x) for x in domain.excluded]:
                return result("false", "domain_membership", "Substitution at excluded value")
        lhs = source.subs(substitutions)
        method = "exact_substitution"
    elif isinstance(claim, PolynomialDifferenceQuotient):
        if not request.get("calculus"):
            return result("unsupported", "capability", "Calculus validator not enabled", False)
        variable = symbols[claim.variable]
        increment = symbols[claim.increment]
        source, quotient = expressions[claim.expression_ref], expressions[claim.expected_ref]
        at = expressions[claim.at_ref]
        if at.free_symbols or at.is_Rational is not True or not source.free_symbols <= {variable} or not quotient.free_symbols <= {increment}:
            return result("unsupported", "difference_quotient", "A fixed rational point and single-variable polynomial quotient are required", False)
        if domain.symbols != [claim.increment] or domain.interval is not None or [build(x) for x in domain.excluded] != [sp.Integer(0)]:
            return result("error", "domain", "Difference quotient requires the real increment domain with exactly zero excluded", False)
        numerator = source.subs(variable, at + increment) - source.subs(variable, at)
        exact = sp.Poly(increment * quotient - numerator, increment).is_zero
        return result("verified" if exact else "false", "exact_nonzero_increment_identity", f"{increment} != 0; exact identity {increment}*({quotient}) = ({source}).subs({variable},{at}+{increment}) - ({source}).subs({variable},{at}); polynomial comparison={exact}; quotient not defined at zero")
    elif isinstance(claim, Derivative | PolynomialLimit):
        if not request.get("calculus"):
            return result("unsupported", "capability", "Calculus validator not enabled", False)
        source, rhs = expressions[claim.expression_ref], expressions[claim.expected_ref]
        variable = symbols[claim.variable]
        if variable not in allowed or not source.free_symbols <= allowed:
            return result("error", "domain", "Calculus variable/domain mismatch", False)
        if isinstance(claim, Derivative):
            lhs = sp.diff(source, variable)
            method = "polynomial_differentiation"
        else:
            approach = expressions[claim.approach]
            if approach.free_symbols or approach.is_Rational is not True:
                return result("unsupported", "polynomial_limit", "Approach must be ground rational", False)
            if low is not None and not low <= approach <= high:
                return result("false", "domain_membership", "Approach outside domain closure")
            lhs = source.subs(variable, approach)
            method = "polynomial_continuity"
    else:
        return result("unsupported", "claim_type", "Unsupported claim", False)
    if not (lhs.free_symbols | rhs.free_symbols) <= allowed:
        return result("error", "domain", "Expression uses symbols outside its domain", False)
    difference = sp.Poly(lhs - rhs, *sorted(allowed, key=str)).is_zero if allowed else lhs == rhs
    return result("verified" if difference else "false", method, f"lhs={lhs}; rhs={rhs}; exact polynomial comparison={difference}")


def main():
    try:
        response = evaluate(parse_json(sys.stdin.buffer.read(1024 * 1024 + 1)))
    except Exception as exc:
        response = {"verdict": "error", "method": "bounded_worker", "domain_checked": False, "evidence": str(exc)[:1000]}
    sys.stdout.buffer.write(canonical(response))


if __name__ == "__main__":
    main()
