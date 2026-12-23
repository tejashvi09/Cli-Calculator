"""Numbers in words (international and Indian systems) and Roman numerals."""

import math

from .errors import CalcError
from .evaluator import format_number

ONES = ("zero one two three four five six seven eight nine ten eleven twelve thirteen "
        "fourteen fifteen sixteen seventeen eighteen nineteen").split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()

INTERNATIONAL_SCALES = (
    (10**18, "quintillion"), (10**15, "quadrillion"), (10**12, "trillion"),
    (10**9, "billion"), (10**6, "million"), (10**3, "thousand"),
)
WORDS_LIMIT = 10**21


def _below_100(n):
    if n < 20:
        return ONES[n]
    tens, ones = divmod(n, 10)
    return TENS[tens] + (f"-{ONES[ones]}" if ones else "")


def _below_1000(n):
    hundreds, rest = divmod(n, 100)
    parts = []
    if hundreds:
        parts.append(f"{ONES[hundreds]} hundred")
    if rest:
        parts.append(_below_100(rest))
    return " ".join(parts)


def international(n):
    """1234567 -> 'one million two hundred thirty-four thousand five hundred sixty-seven'."""
    if n == 0:
        return "zero"
    parts = []
    for size, name in INTERNATIONAL_SCALES:
        if n >= size:
            count, n = divmod(n, size)
            parts.append(f"{international(count)} {name}")
    if n:
        parts.append(_below_1000(n))
    return " ".join(parts)


def indian(n):
    """1234567 -> 'twelve lakh thirty-four thousand five hundred sixty-seven'."""
    if n == 0:
        return "zero"
    parts = []
    crore, n = divmod(n, 10**7)
    if crore:
        parts.append(f"{indian(crore)} crore")
    lakh, n = divmod(n, 10**5)
    if lakh:
        parts.append(f"{_below_100(lakh)} lakh")
    thousand, n = divmod(n, 1000)
    if thousand:
        parts.append(f"{_below_100(thousand)} thousand")
    if n:
        parts.append(_below_1000(n))
    return " ".join(parts)


def indian_grouping(n):
    """1234567 -> '12,34,567' (last three digits, then pairs)."""
    digits = str(n)
    if len(digits) <= 3:
        return digits
    head, tail = digits[:-3], digits[-3:]
    pairs = []
    while len(head) > 2:
        pairs.insert(0, head[-2:])
        head = head[:-2]
    return ",".join([head] + pairs + [tail])


def _split(value):
    """Return (sign, whole number, digits after the point) as the calculator shows them."""
    if isinstance(value, float) and not math.isfinite(value):
        raise CalcError("can't write infinity in words")
    text = format_number(value)
    if "e" in text:
        if isinstance(value, float) and value.is_integer():
            text = str(int(value))
        else:
            raise CalcError("number is too small to write in words")
    sign = "minus " if text.startswith("-") else ""
    whole, _, fraction = text.lstrip("-").partition(".")
    whole = int(whole)
    if whole >= WORDS_LIMIT:
        raise CalcError("number is too large to write in words (limit is 10^21)")
    return sign, whole, fraction


def in_words(value):
    sign, whole, fraction = _split(value)
    tail = ""
    if fraction:
        tail = " point " + " ".join(ONES[int(d)] for d in fraction)

    intl = sign + international(whole) + tail
    ind = sign + indian(whole) + tail
    if intl == ind and whole < 10**5:
        return intl
    minus = "-" if sign else ""
    point = f".{fraction}" if fraction else ""
    return (f"International ({minus}{whole:,}{point}):\n  {intl}\n"
            f"Indian ({minus}{indian_grouping(whole)}{point}):\n  {ind}")


# ---- Roman numerals ---------------------------------------------------
ROMAN = (
    (1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
    (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"),
)


def to_roman(value):
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    if not isinstance(value, int) or not 1 <= value <= 3999:
        raise CalcError("Roman numerals need a whole number from 1 to 3999")
    out = []
    for size, letters in ROMAN:
        count, value = divmod(value, size)
        out.append(letters * count)
    return "".join(out)


def from_roman(text):
    """'MMXXIV' -> 2024, or None if text isn't a correctly written numeral."""
    text = text.upper()
    if not text or any(ch not in "MDCLXVI" for ch in text):
        return None
    total, i = 0, 0
    for size, letters in ROMAN:
        while text.startswith(letters, i):
            total += size
            i += len(letters)
    if i != len(text) or not 1 <= total <= 3999 or to_roman(total) != text:
        return None
    return total
