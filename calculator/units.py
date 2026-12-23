"""Unit conversion. Each unit is stored as a factor relative to its category's base unit."""

from .errors import CalcError

# category -> {unit: factor to the base unit}
LINEAR_UNITS = {
    "length": {  # base: metre
        "mm": 0.001, "cm": 0.01, "m": 1.0, "km": 1000.0,
        "in": 0.0254, "ft": 0.3048, "yd": 0.9144, "mi": 1609.344,
    },
    "mass": {  # base: kilogram
        "mg": 1e-6, "g": 0.001, "kg": 1.0, "t": 1000.0,
        "oz": 0.028349523125, "lb": 0.45359237,
    },
    "time": {  # base: second
        "ms": 0.001, "s": 1.0, "min": 60.0, "h": 3600.0,
        "day": 86400.0, "week": 604800.0,
    },
    "data": {  # base: byte
        "bit": 0.125, "B": 1.0,
        "KB": 1e3, "MB": 1e6, "GB": 1e9, "TB": 1e12,
        "KiB": 1024.0, "MiB": 1024.0 ** 2, "GiB": 1024.0 ** 3, "TiB": 1024.0 ** 4,
    },
    "speed": {  # base: metre per second
        "m/s": 1.0, "km/h": 1000 / 3600, "mph": 1609.344 / 3600, "knot": 1852 / 3600,
    },
    "area": {  # base: square metre
        "m2": 1.0, "km2": 1e6, "ft2": 0.09290304, "acre": 4046.8564224, "hectare": 1e4,
    },
}

ALIASES = {
    "inch": "in", "inches": "in", "feet": "ft", "foot": "ft", "mile": "mi", "miles": "mi",
    "meter": "m", "metre": "m", "meters": "m", "metres": "m",
    "kilometer": "km", "kilometre": "km", "kilometers": "km", "kilometres": "km",
    "gram": "g", "grams": "g", "kilogram": "kg", "kilograms": "kg",
    "pound": "lb", "pounds": "lb", "lbs": "lb", "ounce": "oz", "ounces": "oz", "tonne": "t",
    "sec": "s", "second": "s", "seconds": "s", "minute": "min", "minutes": "min",
    "hr": "h", "hour": "h", "hours": "h", "days": "day", "weeks": "week",
    "byte": "B", "bytes": "B", "bits": "bit", "kph": "km/h", "knots": "knot",
    "celsius": "C", "fahrenheit": "F", "kelvin": "K",
}

TEMPERATURE = ("C", "F", "K")


def _canonical(unit):
    if unit in ALIASES:
        return ALIASES[unit]
    lowered = unit.lower()
    if lowered in ALIASES:
        return ALIASES[lowered]
    for name in TEMPERATURE:
        if unit.upper() == name:
            return name
    for table in LINEAR_UNITS.values():
        if unit in table:
            return unit
    # Case-insensitive fallback (but "B" vs "bit" stays exact above).
    for table in LINEAR_UNITS.values():
        for name in table:
            if name.lower() == lowered:
                return name
    raise CalcError(f"unknown unit '{unit}' (type 'units' to see all units)")


def _category(unit):
    if unit in TEMPERATURE:
        return "temperature"
    for category, table in LINEAR_UNITS.items():
        if unit in table:
            return category
    raise CalcError(f"unknown unit '{unit}'")


def _to_kelvin(value, unit):
    if unit == "C":
        return value + 273.15
    if unit == "F":
        return (value - 32) * 5 / 9 + 273.15
    return value


def _from_kelvin(value, unit):
    if unit == "C":
        return value - 273.15
    if unit == "F":
        return (value - 273.15) * 9 / 5 + 32
    return value


def convert(value, from_unit, to_unit):
    """Convert `value` between units. Returns (result, canonical_from, canonical_to)."""
    src = _canonical(from_unit)
    dst = _canonical(to_unit)
    src_cat, dst_cat = _category(src), _category(dst)
    if src_cat != dst_cat:
        raise CalcError(f"cannot convert {src_cat} ({src}) to {dst_cat} ({dst})")
    if src_cat == "temperature":
        kelvin = _to_kelvin(value, src)
        if kelvin < 0:
            raise CalcError("temperature is below absolute zero")
        return _from_kelvin(kelvin, dst), src, dst
    table = LINEAR_UNITS[src_cat]
    return value * table[src] / table[dst], src, dst


def describe_units():
    lines = []
    for category, table in LINEAR_UNITS.items():
        lines.append(f"  {category:<12}{', '.join(table)}")
    lines.append(f"  {'temperature':<12}{', '.join(TEMPERATURE)}")
    return "\n".join(lines)
