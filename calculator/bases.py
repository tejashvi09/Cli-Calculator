"""Number base conversion."""

from .errors import CalcError

PREFIX = {2: "0b", 8: "0o", 16: "0x"}
NAMES = {"bin": 2, "oct": 8, "hex": 16, "dec": 10}


def to_base(value, base):
    if isinstance(value, float):
        if not value.is_integer():
            raise CalcError("base conversion needs a whole number")
        value = int(value)
    if base == 10:
        return str(value)
    sign = "-" if value < 0 else ""
    digits = format(abs(value), {2: "b", 8: "o", 16: "X"}[base])
    return f"{sign}{PREFIX[base]}{digits}"
