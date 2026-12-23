"""Built-in constants and functions."""

import math
import statistics

from .errors import CalcError

CONSTANTS = {
    "pi": math.pi,
    "e": math.e,
    "tau": math.tau,
    "inf": math.inf,
}

MAX_FACTORIAL = 1000


def factorial(x):
    if isinstance(x, float) and x.is_integer():
        x = int(x)
    if not isinstance(x, int) or x < 0:
        raise CalcError("factorial needs a non-negative whole number")
    if x > MAX_FACTORIAL:
        raise CalcError(f"factorial is limited to {MAX_FACTORIAL}!")
    return math.factorial(x)


def _round(x, digits=0):
    if isinstance(digits, float) and digits.is_integer():
        digits = int(digits)
    if not isinstance(digits, int):
        raise CalcError("round: number of digits must be a whole number")
    result = round(x, digits)
    return int(result) if digits == 0 else result


def _log(x, base=10):
    # log10/log2 are exact for powers of their base; math.log(1000, 10) is not.
    if base == 10:
        return math.log10(x)
    if base == 2:
        return math.log2(x)
    return math.log(x, base)


def _cbrt(x):
    return math.copysign(abs(x) ** (1 / 3), x)


def _sum(*args):
    return sum(args) if all(isinstance(a, int) for a in args) else math.fsum(args)


def _int_args(name, fn):
    def wrapper(*args):
        ints = []
        for a in args:
            if isinstance(a, float) and a.is_integer():
                a = int(a)
            if not isinstance(a, int):
                raise CalcError(f"{name} needs whole numbers")
            ints.append(a)
        return fn(*ints)
    return wrapper


def make_functions(angle_mode):
    """Return the function table. `angle_mode()` returns "deg" or "rad"."""

    def to_rad(x):
        return math.radians(x) if angle_mode() == "deg" else x

    def from_rad(x):
        return math.degrees(x) if angle_mode() == "deg" else x

    return {
        # name: (callable, min_args, max_args)
        "sqrt": (math.sqrt, 1, 1),
        "cbrt": (_cbrt, 1, 1),
        "abs": (abs, 1, 1),
        "round": (_round, 1, 2),
        "floor": (math.floor, 1, 1),
        "ceil": (math.ceil, 1, 1),
        "exp": (math.exp, 1, 1),
        "ln": (math.log, 1, 1),
        "log": (_log, 1, 2),
        "log2": (math.log2, 1, 1),
        "log10": (math.log10, 1, 1),
        "sin": (lambda x: math.sin(to_rad(x)), 1, 1),
        "cos": (lambda x: math.cos(to_rad(x)), 1, 1),
        "tan": (lambda x: math.tan(to_rad(x)), 1, 1),
        "asin": (lambda x: from_rad(math.asin(x)), 1, 1),
        "acos": (lambda x: from_rad(math.acos(x)), 1, 1),
        "atan": (lambda x: from_rad(math.atan(x)), 1, 1),
        "sinh": (math.sinh, 1, 1),
        "cosh": (math.cosh, 1, 1),
        "tanh": (math.tanh, 1, 1),
        "fact": (factorial, 1, 1),
        "min": (min, 1, None),
        "max": (max, 1, None),
        "gcd": (_int_args("gcd", math.gcd), 1, None),
        "lcm": (_int_args("lcm", math.lcm), 1, None),
        "sum": (_sum, 1, None),
        "mean": (lambda *a: _sum(*a) / len(a), 1, None),
        "median": (lambda *a: statistics.median(a), 1, None),
        "stdev": (lambda *a: statistics.stdev(a), 2, None),
    }
