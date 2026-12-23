"""Loans (EMI), SIP investments and compound interest, with text charts."""

import math
import re

from .errors import CalcError

TERMS_RE = re.compile(
    r"^(?P<amount>.+?)\s+at\s+(?P<rate>.+?)\s*%(?:\s*(?:per\s+year|a\s+year|p\.?a\.?|yearly))?"
    r"\s+(?:for|over)\s+(?P<time>.+?)\s*(?P<unit>years?|yrs?|y|months?|mos?|m)\s*$",
    re.IGNORECASE)
USAGE = "usage: {cmd} <amount> at <rate>% for <n> years   (or months)"
BAR = 24
MAX_ROWS = 12


def money(x):
    return f"{x:,.2f}"


def parse(match, value_of):
    """Turn a TERMS_RE match into (amount, yearly rate %, months)."""
    amount = float(value_of("amount"))
    rate = float(value_of("rate"))
    time = float(value_of("time"))
    months = time if match.group("unit").lower().startswith("m") else time * 12
    months = round(months)
    if amount <= 0:
        raise CalcError("the amount must be more than zero")
    if rate < 0 or rate > 1000:
        raise CalcError("the rate must be a percentage from 0 to 1000")
    if not 1 <= months <= 1200:
        raise CalcError("the time must be from 1 month to 100 years")
    return amount, rate, months


def _rows(items):
    """Keep at most MAX_ROWS rows of a yearly table, always including the last."""
    if len(items) <= MAX_ROWS:
        return items
    step = math.ceil(len(items) / MAX_ROWS)
    picked = items[step - 1::step]
    if picked[-1] is not items[-1]:
        picked.append(items[-1])
    return picked


def _years(months):
    years, rest = divmod(months, 12)
    parts = []
    if years:
        parts.append(f"{years} year" + ("s" if years != 1 else ""))
    if rest:
        parts.append(f"{rest} month" + ("s" if rest != 1 else ""))
    return " ".join(parts)


def split_bar(part, whole, left="principal", right="interest"):
    share = part / whole if whole else 1
    filled = round(share * BAR)
    return (f"[{'#' * filled}{'.' * (BAR - filled)}] "
            f"{share:.0%} {left}, {1 - share:.0%} {right}")


def _growth_chart(points):
    """points: list of (label, value). One bar per row, scaled to the largest value."""
    top = max(v for _, v in points) or 1
    width = max(len(money(v)) for _, v in points)
    return [f"  {label:>7}  {money(v):>{width}}  {'#' * max(1, round(v / top * BAR))}"
            for label, v in _rows(points)]


def emi(amount, rate, months):
    i = rate / 12 / 100
    if i == 0:
        payment = amount / months
    else:
        growth = (1 + i) ** months
        payment = amount * i * growth / (growth - 1)
    total = payment * months
    interest = total - amount

    lines = [f"Loan of {money(amount)} at {rate:g}% a year for {_years(months)}",
             f"  monthly EMI      {money(payment)}",
             f"  total interest   {money(interest)}",
             f"  total paid       {money(total)}",
             f"  split            {split_bar(amount, total)}",
             "",
             "  year    principal paid    interest paid     balance left"]
    balance, year_rows = amount, []
    paid_principal = paid_interest = 0.0
    for month in range(1, months + 1):
        month_interest = balance * i
        month_principal = payment - month_interest
        balance = max(0.0, balance - month_principal)
        paid_principal += month_principal
        paid_interest += month_interest
        if month % 12 == 0 or month == months:
            label = str(math.ceil(month / 12))
            year_rows.append((label, paid_principal, paid_interest, balance))
            paid_principal = paid_interest = 0.0
    for label, p, q, b in _rows(year_rows):
        lines.append(f"  {label:>4}  {money(p):>16}  {money(q):>15}  {money(b):>15}")
    return "\n".join(lines), payment


def sip(monthly, rate, months):
    """Monthly investment at the start of each month, compounded monthly."""
    i = rate / 12 / 100
    value, points = 0.0, []
    for month in range(1, months + 1):
        value = (value + monthly) * (1 + i)
        if month % 12 == 0 or month == months:
            points.append((f"year {math.ceil(month / 12)}", value))
    invested = monthly * months
    gains = value - invested
    lines = [f"Investing {money(monthly)} a month at {rate:g}% a year for {_years(months)}",
             f"  final value      {money(value)}",
             f"  you invest       {money(invested)}",
             f"  growth           {money(gains)}  ({gains / invested:.0%} on top)",
             f"  split            {split_bar(invested, value, 'invested', 'growth')}",
             ""] + _growth_chart(points)
    return "\n".join(lines), value


def compound(amount, rate, months):
    """Interest added once a year (and pro rata for a part year)."""
    r = rate / 100
    points = []
    for month in range(12, months + 1, 12):
        points.append((f"year {month // 12}", amount * (1 + r) ** (month / 12)))
    final = amount * (1 + r) ** (months / 12)
    if months % 12:
        points.append((_years(months), final))
    lines = [f"{money(amount)} at {rate:g}% a year, compounded yearly, for {_years(months)}",
             f"  final value      {money(final)}",
             f"  interest earned  {money(final - amount)}"]
    if r > 0:
        lines.append(f"  doubles in       {math.log(2) / math.log(1 + r):.1f} years")
    lines += [""] + _growth_chart(points)
    return "\n".join(lines), final


def percent_of(p, y):
    return p / 100 * y
