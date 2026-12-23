"""Summary statistics for a list of numbers, with a text box plot."""

import math
import statistics

from .errors import CalcError
from .evaluator import format_number

BOX_WIDTH = 41


def _num(x):
    return format_number(float(f"{x:.10g}") if isinstance(x, float) else x)


def box_plot(low, q1, median, q3, high):
    """'4 |-----[====|=====]------------| 42'"""
    if high == low:
        return f"{_num(low)} | {_num(high)}"

    def col(v):
        return round((v - low) / (high - low) * (BOX_WIDTH - 1))

    cells = [" "] * BOX_WIDTH
    a, m, b = col(q1), col(median), col(q3)
    for i in range(BOX_WIDTH):
        cells[i] = "=" if a < i < b else "-"
    cells[0] = cells[-1] = "|"
    cells[a], cells[b] = "[", "]"
    cells[m] = "|" if a < m < b else cells[m]
    return f"{_num(low)} {''.join(cells)} {_num(high)}"


def describe(values):
    if not values:
        raise CalcError("give some numbers, e.g. stats 4, 8, 15, 16, 23, 42")
    n = len(values)
    data = sorted(values)
    total = sum(data) if all(isinstance(v, int) for v in data) else math.fsum(data)
    mean = total / n
    median = statistics.median(data)
    rows = [("count", str(n)), ("sum", _num(total)), ("mean", _num(mean)),
            ("median", _num(median))]

    modes = statistics.multimode(data)
    if len(modes) == n:
        rows.append(("mode", "none (no value repeats)"))
    else:
        times = data.count(modes[0])
        rows.append(("mode", f"{', '.join(map(_num, modes))}  (appears {times} times)"))

    if n > 1:
        rows.append(("std dev", f"{_num(statistics.stdev(data))} (sample), "
                                f"{_num(statistics.pstdev(data))} (population)"))
        rows.append(("range", f"{_num(data[0])} to {_num(data[-1])}  "
                              f"(spread {_num(data[-1] - data[0])})"))
        q1, _, q3 = statistics.quantiles(data, n=4, method="inclusive")
        rows.append(("quartiles", f"Q1 {_num(q1)}, Q3 {_num(q3)}"))
        rows.append(("box plot", box_plot(data[0], q1, median, q3, data[-1])))

    width = max(len(label) for label, _ in rows)
    return "\n".join(f"  {label:<{width}}  {text}" for label, text in rows)
