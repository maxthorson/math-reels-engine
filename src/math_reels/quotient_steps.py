"""Exact numerator presentations for the known-polynomial derivative definition."""

from fractions import Fraction
from math import comb

from pydantic import TypeAdapter

from .contracts import Add, Expr, Mul, PolynomialDifferenceQuotient, Pow, Symbol


def presentations(lesson, add_expression, number, ground):
    from .intent import _coefficients

    adapter = TypeAdapter(Expr)
    result = {}
    for claim in list(lesson.claims):
        if not isinstance(claim, PolynomialDifferenceQuotient):
            continue
        table = lesson.expression_table
        at = ground(table[claim.at_ref])
        coefficients = {
            degree: value
            for degree, value in _coefficients(table[claim.expression_ref]).items()
            if value
        } or {0: Fraction(0)}
        h = Symbol(op="symbol", name=claim.increment)
        degree = max(coefficients)
        shifted = {
            k: sum(
                (c * comb(d, k) * at ** (d - k) for d, c in coefficients.items() if d >= k),
                Fraction(),
            )
            for k in range(degree + 1)
        }
        value = shifted.get(0, Fraction())

        def term(coefficient, power, h=h):
            if not power:
                return number(coefficient)
            node = h if power == 1 else Pow(op="pow", base=h, exponent=power)
            return node if coefficient == 1 else Mul(op="mul", args=[number(coefficient), node])

        def sum_nodes(items):
            return items[0] if len(items) == 1 else Add(op="add", args=items)

        rate_coefficients = {k - 1: c for k, c in shifted.items() if k and c}
        rate = (
            sum_nodes([term(c, k) for k, c in sorted(rate_coefficients.items())])
            if rate_coefficients
            else number(0)
        )
        rate_record = add_expression(
            claim.claim_id, "rate", rate, claim.expected_ref, claim.domain_ref
        )
        qh_ref = "visual." + claim.claim_id + ".step_times_rate"
        table[qh_ref] = Mul(op="mul", args=[h, rate])
        # The dedicated quotient claim proves h*rate is the height difference.
        shifted_input = Add(op="add", args=[number(at), h])
        from .visual_math import substitute

        function = substitute(table[claim.expression_ref], {claim.variable: shifted_input})
        if coefficients == {2: Fraction(1)}:
            function = Pow(op="pow", base=shifted_input, exponent=2)
        initial = Add(op="add", args=[function, number(-value)])
        phases = [("substitute", initial)]
        if coefficients == {2: Fraction(1)}:
            phases.extend(
                [
                    (
                        "product",
                        Add(
                            op="add",
                            args=[
                                Mul(op="mul", args=[shifted_input, shifted_input]),
                                number(-value),
                            ],
                        ),
                    ),
                    (
                        "distribute",
                        Add(
                            op="add",
                            args=[
                                number(at * at),
                                Mul(op="mul", args=[number(at), h]),
                                Mul(op="mul", args=[number(at), h]),
                                Pow(op="pow", base=h, exponent=2),
                                number(-value),
                            ],
                        ),
                    ),
                ]
            )
        expanded = Add(
            op="add",
            args=[
                number(value),
                *[term(c, k) for k, c in sorted(shifted.items()) if k and c],
                number(-value),
            ],
        )
        phases.append(("combine", expanded))
        remaining = [term(c, k) for k, c in sorted(shifted.items()) if k and c]
        phases.append(("cancel", sum_nodes(remaining) if remaining else number(0)))
        phases.append(("factor", table[qh_ref]))
        steps = []
        for i, (kind, numerator) in enumerate(phases):
            item = add_expression(
                claim.claim_id,
                f"numerator{i}",
                adapter.validate_python(numerator),
                qh_ref,
                claim.domain_ref,
            )
            item["kind"] = kind
            steps.append(item)
        result[claim.claim_id] = {
            "steps": steps,
            "rate": rate_record,
            "at": str(at),
            "initial_height": str(value),
            "increment": claim.increment,
        }
    return result
