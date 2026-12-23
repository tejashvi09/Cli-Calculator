"""Numerical maths on expressions: solving equations, derivatives and integrals."""

import heapq
import math
from fractions import Fraction

from .errors import CalcError
from .evaluator import Name, walk
from .functions import CONSTANTS


# ---- choosing the variable --------------------------------------------
def pick_variable(calc, nodes, required=False):
    """Find the one unknown in the expressions, e.g. the x in 'x^2 - 4'.

    Undefined names come first. If every name already has a value, 'x' is used
    when it appears (so a stored x doesn't stop 'plot sin(x)'), then a lone name.
    """
    names = []
    for node in nodes:
        for n in walk(node):
            if isinstance(n, Name) and n.name not in CONSTANTS and n.name != "ans" \
                    and n.name not in names:
                names.append(n.name)
    unknown = [n for n in names if n not in calc.variables
               and n not in calc.functions and n not in calc.user_functions]
    if len(unknown) > 1:
        raise CalcError(f"more than one unknown ({', '.join(unknown)}); "
                        "give all but one of them a value first")
    if unknown:
        return unknown[0]
    if "x" in names:
        return "x"
    if len(names) == 1:
        return names[0]
    if required:
        raise CalcError("nothing to solve for: the equation has no unknown")
    return "x"


def make_function(calc, node, var):
    """A Python function of one number, raising CalcError where undefined."""
    calc.check_names(node, bound={var})

    def f(x):
        value = calc.eval_node(node, {var: x})
        if isinstance(value, complex) or (isinstance(value, float) and math.isnan(value)):
            raise CalcError("undefined")
        return value
    return f


def safe(f):
    """Wrap f so it returns None instead of failing."""
    def g(x):
        try:
            value = float(f(x))
        except (CalcError, OverflowError, ValueError, ZeroDivisionError):
            return None
        return value if math.isfinite(value) else None
    return g


def tidy(value):
    """Remove numerical noise: 11.999999999998 -> 12, keep 10 significant digits."""
    if not math.isfinite(value):
        return value
    nearest = round(value)
    if abs(value - nearest) <= 1e-9 * max(1.0, abs(value)):
        return int(nearest)
    return float(f"{value:.10g}")


# ---- solving ----------------------------------------------------------
def _linspace(lo, hi, n):
    return [lo + (hi - lo) * i / (n - 1) for i in range(n)]


def _bisect(f, a, b, fa):
    for _ in range(200):
        mid = (a + b) / 2
        if mid in (a, b):
            break
        fm = f(mid)
        if fm is None:
            return None
        if fm == 0:
            return mid
        if (fm < 0) == (fa < 0):
            a, fa = mid, fm
        else:
            b = mid
    return (a + b) / 2


def _golden_min(f, a, b):
    """Minimise f on [a, b] (used for roots that touch zero without crossing it)."""
    ratio = (math.sqrt(5) - 1) / 2
    c, d = b - ratio * (b - a), a + ratio * (b - a)
    fc, fd = f(c), f(d)
    for _ in range(200):
        if fc is None or fd is None:
            return None
        if fc < fd:
            b, d, fd = d, c, fc
            c = b - ratio * (b - a)
            fc = f(c)
        else:
            a, c, fc = c, d, fd
            d = a + ratio * (b - a)
            fd = f(d)
        if abs(b - a) <= 1e-15 * max(1.0, abs(a)):
            break
    return (a + b) / 2


def _polish(f, root):
    """Prefer a simpler number that is at least as good a root: 1.9999999 -> 2, 0.33333 -> 1/3."""
    best = f(root)
    if best is None:
        return root
    best = abs(best)
    candidates = [float(Fraction(root).limit_denominator(d)) for d in (1, 2, 3, 4, 6, 8, 12, 100, 1000)]
    candidates += [round(root, k) for k in range(13)]
    for c in candidates:
        if abs(c - root) > 1e-6 * max(1.0, abs(root)):
            continue
        fc = f(c)
        if fc is not None and abs(fc) <= max(best, 1e-15):
            return c
    return root


def solve(calc, lhs, rhs, var, lo=None, hi=None):
    """Real roots of lhs = rhs. Returns (sorted roots, low end, high end)."""
    f_lhs, f_rhs = make_function(calc, lhs, var), make_function(calc, rhs, var)
    f = safe(lambda x: f_lhs(x) - f_rhs(x))

    if lo is None:
        lo, hi = -1000.0, 1000.0
        xs = sorted(set(_linspace(-10, 10, 4001) + _linspace(-1000, -10, 2000)
                        + _linspace(10, 1000, 2000)))
    else:
        lo, hi = float(min(lo, hi)), float(max(lo, hi))
        if lo == hi or not (math.isfinite(lo) and math.isfinite(hi)):
            raise CalcError("solve needs a finite range, e.g. from -10 to 10")
        xs = _linspace(lo, hi, 8001)

    fs = [f(x) for x in xs]
    found = []
    for i, (x, fx) in enumerate(zip(xs, fs)):
        if fx is None:
            continue
        if fx == 0:
            found.append(x)
            continue
        nxt = fs[i + 1] if i + 1 < len(xs) else None
        if nxt is not None and nxt != 0 and (fx < 0) != (nxt < 0):
            root = _bisect(f, x, xs[i + 1], fx)
            if root is not None:
                froot = f(root)
                # A sign change across a pole (like tan at pi/2) is not a root.
                if froot is not None and abs(froot) <= 1e-6 * max(1.0, abs(fx), abs(nxt)):
                    found.append(root)
        prev = fs[i - 1] if i > 0 else None
        if prev is not None and nxt is not None and abs(fx) <= abs(prev) \
                and abs(fx) <= abs(nxt) and (prev < 0) == (fx < 0) == (nxt < 0):
            absf = lambda t: None if f(t) is None else abs(f(t))  # noqa: E731
            root = _golden_min(absf, xs[i - 1], xs[i + 1])
            if root is not None:
                froot = f(root)
                if froot is not None and abs(froot) <= 1e-10:
                    found.append(root)

    roots = []
    for root in sorted(_polish(f, r) for r in found):
        if not roots or abs(root - roots[-1]) > 1e-7 * max(1.0, abs(root)):
            roots.append(root)
    return [tidy(r) for r in roots], lo, hi


# ---- derivatives ------------------------------------------------------
def derivative(f, x):
    """Central differences with Richardson extrapolation (error about h^6)."""
    def central(h):
        return (f(x + h) - f(x - h)) / (2 * h)

    h = 1e-3 * max(1.0, abs(x))
    try:
        d1, d2, d3 = central(h), central(h / 2), central(h / 4)
    except CalcError:
        raise CalcError("the function is not defined on both sides of that point")
    r1 = (4 * d2 - d1) / 3
    r2 = (4 * d3 - d2) / 3
    return (16 * r2 - r1) / 15


# ---- integrals --------------------------------------------------------
# 15-point Gauss-Kronrod rule (QUADPACK constants). Nodes are strictly inside
# the interval, so endpoint singularities such as 1/sqrt(x) at 0 are fine.
XGK = (0.991455371120812639206854697526329, 0.949107912342758524526189684047851,
       0.864864423359769072789712788640926, 0.741531185599394439863864773280788,
       0.586087235467691130294144845693013, 0.405845151377397166906606412076961,
       0.207784955007898467600689403773245, 0.0)
WGK = (0.022935322010529224963732008058970, 0.063092092629978553290700663189204,
       0.104790010322250183839876322541518, 0.140653259715525918745189590510238,
       0.169004726639267902826583426598550, 0.190350578064785409913256402421014,
       0.204432940075298892414161999234649, 0.209482141084727828012999174891714)
WG = (0.129484966168869693270611432679082, 0.279705391489276667901467771423780,
      0.381830050505118944950369775488975, 0.417959183673469387755102040816327)


def _gauss_kronrod(f, a, b):
    centre, half = (a + b) / 2, (b - a) / 2
    fc = f(centre)
    kronrod, gauss = fc * WGK[7], fc * WG[3]
    for j in range(7):
        dx = half * XGK[j]
        pair = f(centre - dx) + f(centre + dx)
        kronrod += WGK[j] * pair
        if j % 2 == 1:
            gauss += WG[j // 2] * pair
    return kronrod * half, abs((kronrod - gauss) * half)


def _adaptive(f, a, b, max_intervals=2000):
    value, error = _gauss_kronrod(f, a, b)
    heap = [(-error, a, b, value)]
    total, total_err = value, error
    while total_err > max(1e-11, 1e-11 * abs(total)):
        if len(heap) >= max_intervals:
            return total, False
        neg_err, lo, hi, val = heapq.heappop(heap)
        mid = (lo + hi) / 2
        if mid in (lo, hi):
            return total, False  # can't split any finer: the error won't go away
        left, left_err = _gauss_kronrod(f, lo, mid)
        right, right_err = _gauss_kronrod(f, mid, hi)
        total += left + right - val
        total_err += left_err + right_err + neg_err
        heapq.heappush(heap, (-left_err, lo, mid, left))
        heapq.heappush(heap, (-right_err, mid, hi, right))
    return total, True


def integral(f, a, b):
    """Integrate f from a to b; either end may be +-inf. Returns (value, converged)."""
    if a == b:
        return 0, True
    if a > b:
        value, ok = integral(f, b, a)
        return -value, ok

    def where(x):
        return "0" if abs(x) < 1e-9 else format(x, ".6g")

    def at(x):
        try:
            value = float(f(x))
        except CalcError as err:
            raise CalcError(f"the function is undefined at {where(x)} ({err.message})")
        except OverflowError:
            value = math.inf
        if not math.isfinite(value):
            raise CalcError(f"the function blows up near {where(x)}, "
                            "so the integral does not exist")
        return value

    try:
        return _transformed(at, a, b)
    except ZeroDivisionError:
        return math.nan, False


def _transformed(at, a, b):
    """Map infinite ranges onto finite ones, then integrate."""
    if math.isinf(a) and math.isinf(b):
        g = lambda t: at(t / (1 - t * t)) * (1 + t * t) / (1 - t * t) ** 2  # noqa: E731
        return _adaptive(g, -1.0, 1.0)
    if math.isinf(b):
        g = lambda t: at(a + t / (1 - t)) / (1 - t) ** 2  # noqa: E731
        return _adaptive(g, 0.0, 1.0)
    if math.isinf(a):
        g = lambda t: at(b - (1 - t) / t) / (t * t)  # noqa: E731
        return _adaptive(g, 0.0, 1.0)
    return _adaptive(at, float(a), float(b))

