"""Allowlisted construction/printing for trusted render templates."""

from .contracts import Add, Integer, Mul, Pow, Rational, Symbol


def expression(node):
    import sympy as sp
    if isinstance(node, Integer):
        return sp.Integer(node.value)
    if isinstance(node, Rational):
        return sp.Rational(node.numerator, node.denominator)
    if isinstance(node, Symbol):
        return sp.Symbol(node.name, real=True)
    if isinstance(node, Add):
        return sp.Add(*(expression(x) for x in node.args))
    if isinstance(node, Mul):
        return sp.Mul(*(expression(x) for x in node.args))
    if isinstance(node, Pow):
        return sp.Pow(expression(node.base), node.exponent)
    raise ValueError("Unsupported typed expression")


def numerical(node, x):
    if isinstance(node, Integer):
        return float(node.value)
    if isinstance(node, Rational):
        return node.numerator / node.denominator
    if isinstance(node, Symbol):
        return float(x)
    if isinstance(node, Add):
        return sum(numerical(n, x) for n in node.args)
    if isinstance(node, Mul):
        result = 1.0
        for n in node.args:
            result *= numerical(n, x)
        return result
    if isinstance(node, Pow):
        return numerical(node.base, x)**node.exponent
    raise ValueError("Unsupported plot expression")


def equation_tex(line, lesson):
    import sympy as sp

    from .contracts import Derivative, Evaluation, PolynomialDifferenceQuotient, PolynomialLimit
    left = latex_node(lesson.expression_table[line.left_ref])
    if line.right_ref is None:
        free = sorted(expression(lesson.expression_table[line.left_ref]).free_symbols, key=str)
        prime = "'" if any(isinstance(c, Derivative) and c.expected_ref == line.left_ref for c in lesson.claims) else ""
        prefix = rf"f{prime}({sp.latex(free[0])})=" if (line.left_ref in lesson.given_expression_refs or prime) and len(free) == 1 else ""
        return prefix + left
    right = latex_node(lesson.expression_table[line.right_ref])
    for claim in lesson.claims:
        if claim.claim_id not in line.claim_ids:
            continue
        if isinstance(claim, Evaluation):
            if not expression(lesson.expression_table[line.left_ref]).free_symbols:
                return left + "=" + right
            point = next(iter(claim.substitutions.values()))
            at = sp.latex(expression(lesson.expression_table[point]))
            prime = "'" if any(isinstance(c, Derivative) and c.expected_ref == line.left_ref for c in lesson.claims) else ""
            return rf"f{prime}({at})={right}"
        if isinstance(claim, Derivative):
            return rf"\frac{{d}}{{d{sp.latex(sp.Symbol(claim.variable))}}}\left({left}\right)={right}"
        if isinstance(claim, PolynomialDifferenceQuotient):
            at = latex_node(lesson.expression_table[claim.at_ref])
            increment = sp.latex(sp.Symbol(claim.increment))
            return rf"\frac{{f({at}+{increment})-f({at})}}{{{increment}}}={right},\quad {increment}\ne 0"
        if isinstance(claim, PolynomialLimit):
            at = latex_node(lesson.expression_table[claim.approach])
            variable = sp.latex(sp.Symbol(claim.variable))
            return rf"\lim_{{{variable}\to {at}}}\left({left}\right)={right}"
    return left + (r"\;\longrightarrow\;" if line.relation == "→" else "=") + right


def latex_node(node):
    """Preserve pedagogical arithmetic structure instead of displaying 4=4."""
    if isinstance(node, Integer):
        return str(node.value)
    if isinstance(node, Rational):
        sign = "-" if node.numerator < 0 else ""
        return sign + rf"\frac{{{abs(node.numerator)}}}{{{node.denominator}}}"
    if isinstance(node, Symbol):
        import sympy as sp
        return sp.latex(expression(node))
    if isinstance(node, Add):
        parts = []
        for item in node.args:
            tex = latex_node(item)
            parts.append(("" if not parts or tex.startswith("-") else "+") + tex)
        return "".join(parts)
    if isinstance(node, Mul):
        denominator = next((n for n in node.args if isinstance(n, Rational) and n.numerator == 1), None)
        if denominator is not None and len(node.args) == 2:
            other = next(n for n in node.args if n is not denominator)
            return rf"\frac{{{latex_node(other)}}}{{{denominator.denominator}}}"
        parts = [rf"\left({latex_node(n)}\right)" if isinstance(n, Add) else latex_node(n) for n in node.args]
        return r"\cdot ".join(parts)
    if isinstance(node, Pow):
        base = latex_node(node.base)
        if not isinstance(node.base, Symbol) and not (isinstance(node.base, Integer) and node.base.value >= 0):
            base = rf"\left({base}\right)"
        return rf"{base}^{{{node.exponent}}}"
    raise ValueError("Unsupported math rendering input")
