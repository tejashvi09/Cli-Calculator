"""Finds the pattern in a list of numbers and continues it.

Tried in order: constant and arithmetic, geometric, Fibonacci-like, primes,
factorials, then polynomials (squares, cubes, triangular numbers, ...).
"""

import math
from fractions import Fraction

from .errors import CalcError
from .numfacts import is_prime, next_prime

NEXT_TERMS = 4


def _fmt(x):
    return str(x.numerator) if x.denominator == 1 else f"{x.numerator}/{x.denominator}"


def _differences(values):
    return [b - a for a, b in zip(values, values[1:])]


def _polynomial_degree(values):
    """Smallest k whose k-th differences are constant (seen at least twice), or None."""
    row = list(values)
    for k in range(len(values) - 1):
        if len(row) >= 2 and all(v == row[0] for v in row):
            return k
        row = _differences(row)
    return None


def _extend_polynomial(values, degree, count):
    table = [list(values)]
    for _ in range(degree):
        table.append(_differences(table[-1]))
    out = []
    for _ in range(count):
        table[-1].append(table[-1][-1])
        for level in range(degree - 1, -1, -1):
            table[level].append(table[level][-1] + table[level + 1][-1])
        out.append(table[0][-1])
    return out


def _poly_coefficients(values, degree):
    """Coefficients c[j] of a(n) = sum c[j] * n^j, with n starting at 1 (exact fractions)."""
    size = degree + 1
    rows = [[Fraction(n) ** j for j in range(size)] + [values[n - 1]] for n in range(1, size + 1)]
    for col in range(size):
        pivot = next(r for r in range(col, size) if rows[r][col] != 0)
        rows[col], rows[pivot] = rows[pivot], rows[col]
        for r in range(size):
            if r != col and rows[r][col] != 0:
                factor = rows[r][col] / rows[col][col]
                rows[r] = [a - factor * b for a, b in zip(rows[r], rows[col])]
    return [rows[j][size] / rows[j][j] for j in range(size)]


def _poly_text(coeffs):
    den = math.lcm(*(c.denominator for c in coeffs))
    terms = []
    for power in range(len(coeffs) - 1, -1, -1):
        c = coeffs[power] * den
        if c == 0:
            continue
        c = int(c)
        var = "" if power == 0 else ("n" if power == 1 else f"n^{power}")
        size = abs(c)
        body = str(size) if not var else (var if size == 1 else f"{size}{var}")
        if not terms:
            terms.append(("-" if c < 0 else "") + body)
        else:
            terms.append((" - " if c < 0 else " + ") + body)
    text = "".join(terms) or "0"
    if den == 1:
        return text
    return f"({text})/{den}" if len(terms) > 1 else f"{text}/{den}"


def _power_text(base):
    text = _fmt(base)
    return f"({text})" if base < 0 or base.denominator != 1 else text


def analyse(values):
    """Return (pattern description, formula or None, next terms)."""
    if len(values) < 3:
        raise CalcError("give at least 3 numbers, e.g. next 2, 4, 6")
    n = len(values)

    degree = _polynomial_degree(values)
    if degree == 0:
        return "every term is the same", f"a(n) = {_fmt(values[0])}", [values[0]] * NEXT_TERMS
    if degree == 1:
        step = values[1] - values[0]
        verb = f"add {_fmt(step)}" if step > 0 else f"subtract {_fmt(-step)}"
        formula = _poly_text(_poly_coefficients(values, 1))
        return (f"{verb} each time (arithmetic)", f"a(n) = {formula}",
                _extend_polynomial(values, 1, NEXT_TERMS))

    if all(v != 0 for v in values):
        ratio = values[1] / values[0]
        if all(b / a == ratio for a, b in zip(values, values[1:])):
            first = values[0]
            if first == 1:
                formula = f"{_power_text(ratio)}^(n-1)"
            elif first == ratio:
                formula = f"{_power_text(ratio)}^n"
            else:
                formula = f"{_fmt(first)} * {_power_text(ratio)}^(n-1)"
            nxt, last = [], values[-1]
            for _ in range(NEXT_TERMS):
                last *= ratio
                nxt.append(last)
            return f"multiply by {_fmt(ratio)} each time (geometric)", f"a(n) = {formula}", nxt

    if n >= 4 and all(values[i] == values[i - 1] + values[i - 2] for i in range(2, n)):
        nxt, a, b = [], values[-2], values[-1]
        for _ in range(NEXT_TERMS):
            a, b = b, a + b
            nxt.append(b)
        return "each term is the sum of the two before it (like Fibonacci)", None, nxt

    whole = all(v.denominator == 1 for v in values)
    if whole and all(is_prime(int(v)) for v in values) \
            and all(next_prime(int(a)) == int(b) for a, b in zip(values, values[1:])):
        nxt, last = [], int(values[-1])
        for _ in range(NEXT_TERMS):
            last = next_prime(last)
            nxt.append(Fraction(last))
        return "consecutive prime numbers", None, nxt

    if whole and values[0] >= 1:
        start = next((k for k in range(1, 20) if math.factorial(k) == values[0]), None)
        if start and all(math.factorial(start + i) == v for i, v in enumerate(values)):
            nxt = [Fraction(math.factorial(start + n + i)) for i in range(NEXT_TERMS)]
            return "factorials", f"a(n) = (n + {start - 1})!" if start > 1 else "a(n) = n!", nxt

    if degree is not None:
        names = {2: "quadratic", 3: "cubic"}
        kind = names.get(degree, f"degree-{degree} polynomial")
        formula = _poly_text(_poly_coefficients(values, degree))
        return (f"{kind}: the {ordinal_word(degree)} differences are constant",
                f"a(n) = {formula}", _extend_polynomial(values, degree, NEXT_TERMS))

    hint = "; giving more terms may help" if n < 5 else ""
    raise CalcError("no simple pattern found (tried arithmetic, geometric, Fibonacci, "
                    f"primes, factorials and polynomials){hint}")


def ordinal_word(k):
    return {1: "first", 2: "second", 3: "third", 4: "fourth", 5: "fifth"}.get(k, f"{k}th")


def describe(values):
    pattern, formula, nxt = analyse(values)
    lines = [f"  pattern  {pattern}"]
    if formula:
        lines.append(f"  formula  {formula}   (n = 1 for the first term)")
    lines.append(f"  next     {', '.join(_fmt(v) for v in nxt)}")
    return "\n".join(lines)
