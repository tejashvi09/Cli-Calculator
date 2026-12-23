"""Date arithmetic: ages, countdowns, weekdays and adding days to a date."""

import calendar
import re
from datetime import date, timedelta

from .errors import CalcError

DATE_TEXT = r"\d{4}-\d{1,2}-\d{1,2}|today|tomorrow|yesterday"
DATE_MATH_RE = re.compile(
    rf"^(?P<d>{DATE_TEXT})\s*(?P<op>[+-])\s*(?P<n>\d+)\s*(?P<u>days?|weeks?|months?|years?)$",
    re.IGNORECASE)
BETWEEN_RE = re.compile(rf"^between\s+(?P<a>{DATE_TEXT})\s+and\s+(?P<b>{DATE_TEXT})$", re.I)
UNTIL_RE = re.compile(rf"^(?P<kind>until|since|to|from)\s+(?P<d>{DATE_TEXT})$", re.I)


def parse(text, today):
    text = text.strip().lower()
    if text == "today":
        return today
    if text == "tomorrow":
        return today + timedelta(days=1)
    if text == "yesterday":
        return today - timedelta(days=1)
    match = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", text)
    if not match:
        raise CalcError(f"'{text}' is not a date; write dates as YYYY-MM-DD, e.g. 2026-12-25")
    try:
        return date(*map(int, match.groups()))
    except ValueError as err:
        raise CalcError(f"'{text}' is not a real date ({err})")


def long_date(d):
    return f"{d:%A} {d.day} {d:%B} {d.year}"


def _plural(n, word):
    return f"{n:,} {word}" + ("" if n == 1 else "s")


def add_months(d, months):
    index = d.year * 12 + d.month - 1 + months
    year, month = divmod(index, 12)
    if not 1 <= year <= 9999:
        raise CalcError("that date is out of range")
    day = min(d.day, calendar.monthrange(year, month + 1)[1])
    return date(year, month + 1, day)


def date_math(match, today):
    d = parse(match.group("d"), today)
    n = int(match.group("n")) * (1 if match.group("op") == "+" else -1)
    unit = match.group("u").lower().rstrip("s")
    try:
        if unit == "day":
            result = d + timedelta(days=n)
        elif unit == "week":
            result = d + timedelta(weeks=n)
        elif unit == "month":
            result = add_months(d, n)
        else:
            result = add_months(d, 12 * n)
    except OverflowError:
        raise CalcError("that date is out of range")
    return long_date(result)


def today_text(today):
    days_in_year = 366 if calendar.isleap(today.year) else 365
    day_of_year = today.timetuple().tm_yday
    week = today.isocalendar()[1]
    left = days_in_year - day_of_year
    return (f"{long_date(today)}\n"
            f"  day {day_of_year} of {days_in_year}, week {week}; "
            f"{_plural(left, 'day')} left this year")


def weekday(text, today):
    d = parse(text, today)
    tense = "is" if d >= today else "was"
    return f"{d.day} {d:%B} {d.year} {tense} a {d:%A}"


def _span(start, end):
    """Whole years, months and days from start to end (end >= start)."""
    years = end.year - start.year
    months = end.month - start.month
    days = end.day - start.day
    if days < 0:
        months -= 1
        previous_month = end.month - 1 or 12
        previous_year = end.year if end.month > 1 else end.year - 1
        days += calendar.monthrange(previous_year, previous_month)[1]
    if months < 0:
        years -= 1
        months += 12
    return years, months, days


def days(text, today):
    between = BETWEEN_RE.match(text)
    if between:
        a, b = parse(between.group("a"), today), parse(between.group("b"), today)
        count = abs((b - a).days)
        weeks, rest = divmod(count, 7)
        return f"{_plural(count, 'day')} ({_plural(weeks, 'week')} and {_plural(rest, 'day')})"
    match = UNTIL_RE.match(text)
    if not match:
        raise CalcError("usage: days until <date>, days since <date>, "
                        "or days between <date> and <date>")
    d = parse(match.group("d"), today)
    count = (d - today).days
    if count > 0:
        return f"{_plural(count, 'day')} until {long_date(d)}"
    if count < 0:
        return f"{_plural(-count, 'day')} since {long_date(d)}"
    return f"{long_date(d)} is today"


def age(text, today):
    born = parse(text, today)
    if born > today:
        raise CalcError("that date is in the future")
    years, months, day_count = _span(born, today)
    total = (today - born).days
    try:
        birthday = born.replace(year=today.year)
    except ValueError:  # born on 29 February
        birthday = date(today.year, 3, 1)
    if birthday < today:
        try:
            birthday = born.replace(year=today.year + 1)
        except ValueError:
            birthday = date(today.year + 1, 3, 1)
    until = (birthday - today).days
    next_text = "today! Happy birthday" if until == 0 else \
        f"in {_plural(until, 'day')}, on a {birthday:%A}"
    return (f"{_plural(years, 'year')}, {_plural(months, 'month')} and "
            f"{_plural(day_count, 'day')} old\n"
            f"  that is {_plural(total, 'day')}, or about {total * 24:,} hours\n"
            f"  next birthday {next_text}")
