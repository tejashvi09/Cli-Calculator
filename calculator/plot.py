"""Draws graphs of functions as text, so they work in any terminal."""

import math

from .errors import CalcError

WIDTH = 64
HEIGHT = 21
MARKS = "*ox#@"


def _label(value):
    if abs(value) < 1e-12:
        return "0"
    return format(value, ".4g")


def _y_range(values):
    """Pick the vertical range, ignoring the spikes next to poles (tan, 1/x)."""
    ys = sorted(values)
    low, high = ys[0], ys[-1]
    q_low = ys[int(0.05 * (len(ys) - 1))]
    q_high = ys[int(0.95 * (len(ys) - 1))]
    if q_high > q_low and (high - low) > 3 * (q_high - q_low):
        span = q_high - q_low
        low, high = max(low, q_low - 0.25 * span), min(high, q_high + 0.25 * span)
    if high == low:
        pad = max(1.0, abs(high) * 0.1)
        low, high = low - pad, high + pad
    return low, high


def _nice(value, up):
    """Round to 2 significant figures, outward, so labels read 1 instead of 0.9997."""
    if value == 0 or not math.isfinite(value):
        return value
    scale = 10 ** (math.floor(math.log10(abs(value))) - 1)
    rounded = (math.ceil if up else math.floor)(value / scale) * scale
    return float(f"{rounded:.12g}")


def plot(series, lo, hi):
    """series: list of (label, f) where f(x) returns a float or None. Returns the drawing."""
    if not (math.isfinite(lo) and math.isfinite(hi)) or lo == hi:
        raise CalcError("plot needs a finite range, e.g. from -10 to 10")
    if lo > hi:
        lo, hi = hi, lo
    xs = [lo + (hi - lo) * c / (WIDTH - 1) for c in range(WIDTH)]
    columns = [[f(x) for x in xs] for _, f in series]
    finite = [y for ys in columns for y in ys if y is not None]
    if not finite:
        raise CalcError(f"nothing to draw: no real values between {_label(lo)} and {_label(hi)}")
    bottom, top = _y_range(finite)
    bottom, top = _nice(bottom, up=False), _nice(top, up=True)

    def row_of(y):
        return round((top - y) / (top - bottom) * (HEIGHT - 1))

    grid = [[" "] * WIDTH for _ in range(HEIGHT)]
    axis_row = row_of(0) if bottom <= 0 <= top else None
    axis_col = round(-lo / (hi - lo) * (WIDTH - 1)) if lo <= 0 <= hi else None
    if axis_row is not None:
        grid[axis_row] = ["-"] * WIDTH
    if axis_col is not None:
        for row in grid:
            row[axis_col] = "|"
        if axis_row is not None:
            grid[axis_row][axis_col] = "+"

    for mark, ys in zip(MARKS, columns):
        prev = None
        for col, y in enumerate(ys):
            row = row_of(y) if y is not None and bottom <= y <= top else None
            if row is None:
                prev = None
                continue
            # Join steep parts with a vertical run, but not across a pole.
            if prev is not None and 1 < abs(row - prev) < HEIGHT * 0.75:
                step = 1 if row > prev else -1
                for r in range(prev + step, row, step):
                    grid[r][col] = mark
            grid[row][col] = mark
            prev = row

    labels = {0: _label(top), HEIGHT - 1: _label(bottom)}
    if axis_row is not None and axis_row not in labels:
        labels[axis_row] = "0"
    gutter = max(len(text) for text in labels.values())

    legend = "   ".join(f"{mark} y = {label}" for mark, (label, _) in zip(MARKS, series))
    lines = [" " * (gutter + 2) + legend]
    for r, row in enumerate(grid):
        lines.append(f"{labels.get(r, ''):>{gutter}} |{''.join(row).rstrip()}")
    lines.append(" " * gutter + " +" + "-" * WIDTH)

    axis = [" "] * WIDTH
    left, right = _label(lo), _label(hi)
    axis[:len(left)] = left
    axis[WIDTH - len(right):] = right
    if axis_col is not None and len(left) + 1 < axis_col < WIDTH - len(right) - 1:
        axis[axis_col] = "0"
    lines.append(" " * (gutter + 2) + "".join(axis).rstrip())
    return "\n".join(lines)
