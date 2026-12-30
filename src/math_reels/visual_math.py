"""Typed, independently validated intermediate calculations for animated steps."""

from fractions import Fraction

from pydantic import TypeAdapter

from .contracts import (
    Add,
    Equality,
    Evaluation,
    Expr,
    Integer,
    LessonPlan,
    Mul,
    PolynomialDifferenceQuotient,
    PolynomialLimit,
    Pow,
    Rational,
    Symbol,
)
from .io import digest


def substitute(node, replacements):
    if isinstance(node, Symbol):
        return replacements.get(node.name, node).model_copy(deep=True)
    if isinstance(node, Add | Mul):
        return type(node)(op=node.op, args=[substitute(n, replacements) for n in node.args])
    if isinstance(node, Pow):
        return Pow(op="pow", base=substitute(node.base, replacements), exponent=node.exponent)
    return node.model_copy(deep=True)


def number(value):
    value = Fraction(value)
    return (
        Integer(op="integer", value=value.numerator)
        if value.denominator == 1
        else Rational(op="rational", numerator=value.numerator, denominator=value.denominator)
    )


def ground(node):
    if isinstance(node, Integer):
        return Fraction(node.value)
    if isinstance(node, Rational):
        return Fraction(node.numerator, node.denominator)
    if isinstance(node, Add):
        return sum((ground(n) for n in node.args), Fraction())
    if isinstance(node, Mul):
        value = Fraction(1)
        for n in node.args:
            value *= ground(n)
        return value
    if isinstance(node, Pow):
        return ground(node.base) ** node.exponent
    raise ValueError("Not a ground exact expression")


def fold_one(node):
    if isinstance(node, Add | Mul):
        for i, child in enumerate(node.args):
            if isinstance(child, Add | Mul | Pow):
                new = fold_one(child)
                return type(node)(op=node.op, args=[*node.args[:i], new, *node.args[i + 1 :]])
        return number(ground(node))
    if isinstance(node, Pow):
        if isinstance(node.base, Add | Mul | Pow):
            return Pow(op="pow", base=fold_one(node.base), exponent=node.exponent)
        return number(ground(node))
    return node


def changed_term(before, after):
    if isinstance(before, Add | Mul) and isinstance(after, type(before)):
        for old, new in zip(before.args, after.args, strict=True):
            if digest(old) != digest(new):
                return changed_term(old, new)
    if isinstance(before, Pow) and isinstance(after, Pow):
        return changed_term(before.base, after.base)
    return before, after


def augment(lesson):
    lesson = lesson.model_copy(deep=True)
    lesson.claims = [c for c in lesson.claims if not c.claim_id.startswith("visual.")]
    lesson.expression_table = {
        k: v for k, v in lesson.expression_table.items() if not k.startswith("visual.")
    }
    lesson.given_expression_refs = [
        r for r in lesson.given_expression_refs if not r.startswith("visual.")
    ]
    substitutions, arithmetic, calculations, final_operations = {}, {}, {}, {}
    original = list(lesson.claims)
    derivative = next((c for c in original if c.claim_type == "derivative"), None)
    has_limit = any(isinstance(c, PolynomialLimit) for c in original)
    has_secant = any(c.claim_id == "worked.slope" for c in original)
    from .teaching import uses_concrete_quotient

    concrete_quotient = uses_concrete_quotient(lesson)

    def add_expression(cid, suffix, node, expected, domain):
        ref = "visual." + cid + "." + suffix
        proof = "visual." + cid + "." + suffix + ".proof"
        lesson.expression_table[ref] = node
        if digest(node) != digest(lesson.expression_table[expected]):
            lesson.claims.append(
                Equality(
                    claim_id=proof,
                    claim_type="equality",
                    lhs_ref=ref,
                    rhs_ref=expected,
                    domain_ref=domain,
                )
            )
        else:
            proof = None
        return {"expression_ref": ref, "proof_claim_id": proof}

    normal_function = None
    secant = None
    if "fx" in lesson.expression_table:
        from .intent import _coefficients, _polynomial

        normal = TypeAdapter(Expr).validate_python(
            _polynomial(_coefficients(lesson.expression_table["fx"]))
        )
        normal_function = add_expression("function", "normal", normal, "fx", "real_x")
        anchor = next(
            (
                c
                for c in original
                if isinstance(c, Evaluation)
                and c.expression_ref == "fx"
                and c.claim_id.startswith("worked.")
            ),
            None,
        )
        if anchor is not None and derivative and not lesson.extensions.get("teaching_plan", {}).get("power_rule_reason"):
            at = ground(lesson.expression_table[next(iter(anchor.substitutions.values()))])
            checkpoint_inputs = {
                ground(lesson.expression_table[r])
                for c in original
                if isinstance(c, Evaluation) and c.claim_id.startswith("checkpoint.")
                for r in c.substitutions.values()
            }
            buddy = (
                at + 1
                if concrete_quotient
                else next(
                    x
                    for x in [at + Fraction(3, 4), at + Fraction(1, 2), at - Fraction(1, 2)]
                    if x not in checkpoint_inputs and -9 <= x <= 9
                )
            )
            xr, yr, cid = "visual.buddy.x", "visual.buddy.height", "visual.buddy.eval"
            lesson.expression_table[xr] = number(buddy)
            lesson.expression_table[yr] = number(
                sum(c * buddy**d for d, c in _coefficients(lesson.expression_table["fx"]).items())
            )
            # Keep the illustrative point independent from the fresh quiz's
            # bindings, even when their coordinates happen to coincide.
            lesson.claims.append(
                Evaluation(
                    claim_id=cid,
                    claim_type="evaluation",
                    expression_ref="fx",
                    substitutions={"x": xr},
                    expected_ref=yr,
                    domain_ref="real_x",
                )
            )
            secant = {"buddy_ref": xr, "buddy_claim_id": cid}

    for c in original:
        current = None
        selected = False
        if isinstance(c, Evaluation):
            if concrete_quotient and c.expression_ref == "fx":
                # The source evaluation already proves the plotted point.
                # This template never displays its expanded substitution;
                # retain all source claims without manufacturing unused
                # display-only algebra proofs for these coordinates.
                continue
            current = substitute(
                lesson.expression_table[c.expression_ref],
                {k: lesson.expression_table[v] for k, v in c.substitutions.items()},
            )
            substitutions[c.claim_id] = add_expression(
                c.claim_id, "substitution", current, c.expected_ref, c.domain_ref
            )
            selected = (
                c.expression_ref == derivative.expected_ref
                if derivative
                else not has_limit and not has_secant
            )
            expected = c.expected_ref
        elif isinstance(c, PolynomialLimit):
            current = substitute(
                lesson.expression_table[c.expression_ref],
                {c.variable: lesson.expression_table[c.approach]},
            )
            substitutions[c.claim_id] = add_expression(
                c.claim_id, "substitution", current, c.expected_ref, c.domain_ref
            )
            selected = True
            expected = c.expected_ref
        elif isinstance(c, Equality):
            current = lesson.expression_table[c.lhs_ref]
            expected = c.rhs_ref
            selected = c.claim_id in {"worked.slope", "checkpoint.slope"}
        if current is None or not selected:
            continue
        try:
            ground(current)
        except ValueError:
            continue
        steps = []
        for i in range(8):
            new = fold_one(current)
            if digest(new) == digest(current):
                break
            before_term, after_term = changed_term(current, new)
            operation = {
                "before": before_term.model_dump(mode="json"),
                "after": after_term.model_dump(mode="json"),
            }
            if digest(new) == digest(lesson.expression_table[expected]):
                final_operations[c.claim_id] = operation
                break
            if i == 7:
                raise ValueError("Calculation needs too many visible steps for a micro-reel")
            entry = add_expression(c.claim_id, f"step{i + 1}", new, expected, c.domain_ref)
            entry["operation"] = operation
            steps.append(entry)
            current = new
        calculations[c.claim_id] = steps
        if isinstance(c, Equality):
            arithmetic[c.claim_id] = steps
    from .quotient_steps import presentations

    quotients = presentations(lesson, add_expression, number, ground)
    measurements = []
    if concrete_quotient:
        claim = next(
            c
            for c in original
            if isinstance(c, PolynomialDifferenceQuotient) and c.claim_id.startswith("worked.")
        )
        rate_ref = quotients[claim.claim_id]["rate"]["expression_ref"]
        up_ref = "visual." + claim.claim_id + ".step_times_rate"
        for i, step in enumerate([Fraction(1), Fraction(1, 10)], 1):
            prefix = f"visual.measurement.{i}"
            h_ref = prefix + ".across"
            lesson.expression_table[h_ref] = number(step)
            lesson.given_expression_refs.append(h_ref)
            sample = {"across_ref": h_ref, "claim_ids": []}
            for name, source in [("up", up_ref), ("rate", rate_ref)]:
                expected = prefix + "." + name
                value = ground(
                    substitute(lesson.expression_table[source], {claim.increment: number(step)})
                )
                lesson.expression_table[expected] = number(value)
                cid = prefix + "." + name + ".eval"
                lesson.claims.append(
                    Evaluation(
                        claim_id=cid,
                        claim_type="evaluation",
                        expression_ref=source,
                        substitutions={claim.increment: h_ref},
                        expected_ref=expected,
                        domain_ref=claim.domain_ref,
                    )
                )
                sample[name + "_ref"] = expected
                sample["claim_ids"].append(cid)
            measurements.append(sample)
    lesson.extensions["visual_math"] = {
        "normal_function": normal_function,
        "secant": secant,
        "quotient_steps": quotients,
        "substitutions": substitutions,
        "arithmetic_steps": arithmetic,
        "calculation_steps": calculations,
        "final_operations": final_operations,
        "measurements": measurements,
    }
    return LessonPlan.model_validate(lesson.model_dump(mode="json"))
