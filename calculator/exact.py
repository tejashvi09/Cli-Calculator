"""Recognises the exact value behind a decimal: 0.7071067811865476 is sqrt(2)/2.

The forms tried, simplest first:
    p/q            fractions                       0.75 -> 3/4
    p/q * pi       multiples of pi                 1.0471975512 -> pi/3
    p/q * e        multiples of e
    p/q * sqrt(m)  square roots                    0.866025403784 -> sqrt(3)/2
    p/q * sqrt(pi)                                 1.77245385091 -> sqrt(pi)
    a + b * sqrt(m)                                1.61803398875 -> (1 + sqrt(5))/2
Every form is printed so it can be typed back into the calculator.
"""

import math
from fractions import Fraction

from .errors import CalcError
from .evaluator import format_number

REL_TOL = 1e-9


def _rational(value, max_den, tol=REL_TOL):
    """The fraction with denominator <= max_den that equals value, or None."""
    if not math.isfinite(value) or abs(value) > 1e12:
        return None
    fr = Fraction(value).limit_denominator(max_den)
    if abs(float(fr) - value) <= tol * max(1.0, abs(value)):
        return fr
    return None


def _split_square(n):
    """n = k^2 * m with m square-free. Returns (k, m)."""
    k, m, d = 1, n, 2
    while d * d <= m:
        while m % (d * d) == 0:
            m //= d * d
            k *= d
        d += 1
    return k, m


def times(coeff, name):
    """Render coeff * name compactly: 'pi', '-pi', '3pi/4', 'sqrt(2)/2'."""
    sign = "-" if coeff < 0 else ""
    p, q = abs(coeff.numerator), coeff.denominator
    head = "" if p == 1 else str(p)
    tail = "" if q == 1 else f"/{q}"
    return f"{sign}{head}{name}{tail}"


def _root_form(value, divisor, max_den, name_for):
    """value = c * sqrt(m * divisor) for rational c and square-free m."""
    square = _rational(value * value / divisor, max_den)
    if square is None or square <= 0:
        return None
    k, m = _split_square(square.numerator * square.denominator)
    if divisor == 1 and m == 1:
        return None  # value itself is rational, handled elsewhere
    coeff = Fraction(k, square.denominator) * (1 if value > 0 else -1)
    return times(coeff, name_for(m))


SURD_BASES = (2, 3, 5, 6, 7, 10, 11, 13)


def _surd_sum(value):
    """value = a + b*sqrt(m) with small rationals a and b, e.g. the golden ratio."""
    for m in SURD_BASES:
        root = math.sqrt(m)
        for q in (1, 2, 3, 4):
            for p in range(1, 9):
                for b in (Fraction(p, q), Fraction(-p, q)):
                    if b.denominator != q:
                        continue
                    a = _rational(value - float(b) * root, 12, tol=1e-11)
                    if a is None or a == 0:
                        continue
                    den = math.lcm(a.denominator, b.denominator)
                    big_a, big_b = a * den, b * den
                    coeff = "" if abs(big_b) == 1 else str(abs(big_b.numerator))
                    sign = "-" if big_b < 0 else "+"
                    text = f"{big_a.numerator} {sign} {coeff}sqrt({m})"
                    return text if den == 1 else f"({text})/{den}"
    return None


def find_form(value):
    """Return ('rational', Fraction) or ('form', text), or None if nothing fits."""
    if isinstance(value, int):
        return "rational", Fraction(value)
    if not math.isfinite(value):
        return None
    fr = _rational(value, 1000)
    if fr is not None:
        return "rational", fr
    for name, constant in (("pi", math.pi), ("e", math.e)):
        fr = _rational(value / constant, 100)
        if fr is not None:
            return "form", times(fr, name)
    form = _root_form(value, 1, 1000, lambda m: f"sqrt({m})")
    if form:
        return "form", form
    form = _root_form(value, math.pi, 100,
                      lambda m: "sqrt(pi)" if m == 1 else f"sqrt({m}pi)")
    if form:
        return "form", form
    form = _surd_sum(value)
    if form:
        return "form", form
    # Exact decimals such as 0.123456 have large denominators but no float noise.
    fr = _rational(value, 10**6, tol=1e-14)
    if fr is not None:
        return "rational", fr
    return None


def fraction_text(fr):
    return str(fr.numerator) if fr.denominator == 1 else f"{fr.numerator}/{fr.denominator}"


def mixed_number(fr):
    """7/4 -> '1 3/4'; None when the fraction is proper or whole."""
    if fr.denominator == 1 or abs(fr) < 1:
        return None
    whole, rest = divmod(abs(fr.numerator), fr.denominator)
    sign = "-" if fr < 0 else ""
    return f"{sign}{whole} {rest}/{fr.denominator}"


def repeating_decimal(fr, max_digits=120):
    """1/7 -> '0.(142857)', 1/6 -> '0.1(6)'. None if it terminates or repeats too slowly."""
    sign = "-" if fr < 0 else ""
    num, den = abs(fr.numerator), fr.denominator
    whole, rem = divmod(num, den)
    digits, seen = [], {}
    while rem and rem not in seen and len(digits) < max_digits:
        seen[rem] = len(digits)
        rem *= 10
        digit, rem = divmod(rem, den)
        digits.append(str(digit))
    if rem == 0 or rem not in seen:
        return None
    start = seen[rem]
    return f"{sign}{whole}.{''.join(digits[:start])}({''.join(digits[start:])})"


def hint(value):
    """A short exact form to show next to a long decimal, or None."""
    if isinstance(value, int) or not math.isfinite(value) or value.is_integer():
        return None
    if abs(value * 10**6 - round(value * 10**6)) < 1e-6:
        return None  # a short decimal like 0.25 says it all
    found = find_form(value)
    if found is None:
        return None
    kind, form = found
    return fraction_text(form) if kind == "rational" else form


def describe(value):
    """The 'exact' command: every exact way of writing value."""
    text = format_number(value)
    if isinstance(value, float) and not math.isfinite(value):
        raise CalcError(f"{text} has no exact form")
    if isinstance(value, int) or value.is_integer():
        return f"{text} is a whole number"

    found = find_form(value)
    if found is None:
        approx = Fraction(value).limit_denominator(1000)
        return (f"{text} has no simple exact form; the nearest fraction with a small "
                f"denominator is {fraction_text(approx)} = {format_number(float(approx))}")
    kind, form = found
    if kind == "form":
        return f"{text} = {form}"
    parts = [text, fraction_text(form)]
    mixed = mixed_number(form)
    if mixed:
        parts.append(mixed)
    repeating = repeating_decimal(form)
    if repeating:
        parts.append(repeating)
    return " = ".join(parts)
