"""Handles one line of user input: commands, conversions and expressions."""

import re

from .bases import NAMES as BASE_NAMES
from .bases import to_base
from .errors import CalcError
from .evaluator import Calculator, format_number
from .units import convert, describe_units

HELP = """\
Type an expression and press Enter. Examples:
  2 + 3 * (4 - 1)^2        operators: + - * / // % ^ (or **) and ! (factorial)
  sqrt(16) + sin(pi/2)     functions: sqrt cbrt abs round floor ceil exp ln log log2
                           log10 sin cos tan asin acos atan sinh cosh tanh fact
                           min max gcd lcm
  x = 5                    store a variable; 'ans' holds the last result
  0xFF + 0b101             hex, binary and octal numbers
  hex 255                  convert to another base: bin, oct, hex, dec
  convert 5 km to mi       unit conversion (also: 100 F to C, 1 GiB to MB)

Commands:
  help        show this help          units     list units
  vars        list variables          clear     delete all variables
  history     show past calculations  deg/rad   set the angle mode
  quit        exit (or Ctrl+D / Ctrl+Z then Enter)"""

CONVERT_RE = re.compile(r"^(?P<left>.+?)\s+(?:to|in)\s+(?P<to>[A-Za-z][A-Za-z0-9/]*)\s*$")
VALUE_UNIT_RE = re.compile(r"^(?P<expr>.*?)\s*(?P<unit>[A-Za-z][A-Za-z0-9/]*)\s*$")
ASSIGN_RE = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=(?!=)")

MAX_HISTORY = 100


class Session:
    def __init__(self):
        self.calc = Calculator()
        self.history = []

    def handle(self, line):
        """Process one input line. Returns the text to print (may be empty).

        Raises CalcError for user mistakes and SystemExit for 'quit'.
        """
        line = line.strip()
        if not line:
            return ""
        word, _, rest = line.partition(" ")
        word_l = word.lower()
        rest = rest.strip()

        if word_l in ("quit", "exit", "q") and not rest:
            raise SystemExit(0)
        if word_l in ("help", "?") and not rest:
            return HELP
        if word_l == "units" and not rest:
            return "Units by category:\n" + describe_units()
        if word_l == "vars" and not rest:
            return self._vars()
        if word_l == "clear" and not rest:
            self.calc.variables.clear()
            return "All variables deleted."
        if word_l == "history" and not rest:
            return self._history()
        if word_l in ("deg", "rad") and not rest:
            self.calc.angle_mode = word_l
            return f"Angle mode: {'degrees' if word_l == 'deg' else 'radians'}"
        if word_l == "mode" and not rest:
            return f"Angle mode: {'degrees' if self.calc.angle_mode == 'deg' else 'radians'}"

        # A command word that is also a variable name ("hex = 5", then "hex + 1")
        # is treated as the variable.
        is_command = (rest and not rest.startswith("=")
                      and word not in self.calc.variables)
        rest_offset = line.find(rest, len(word)) if rest else 0

        if word_l in BASE_NAMES and is_command:
            value = self._evaluate_at(rest, rest_offset)
            result = to_base(value, BASE_NAMES[word_l])
        elif word_l == "convert" and (is_command or not rest):
            if not rest:
                raise CalcError("usage: convert <value> <unit> to <unit>")
            result = self._convert(rest, rest_offset)
        else:
            result = self._expression(line)

        self.history.append((line, result))
        del self.history[:-MAX_HISTORY]
        return result

    # ------------------------------------------------------------------
    def _expression(self, line):
        value = self.calc.evaluate(line)
        assigned = ASSIGN_RE.match(line)
        if assigned:
            return f"{assigned.group(1)} = {format_number(value)}"
        return format_number(value)

    def _evaluate_at(self, text, offset):
        """Evaluate a sub-expression, shifting error positions to match the full line."""
        try:
            return self.calc.evaluate(text)
        except CalcError as err:
            pos = None if err.pos is None else err.pos + offset
            raise CalcError(err.message, pos)

    def _convert(self, text, offset):
        match = CONVERT_RE.match(text)
        if not match:
            raise CalcError("usage: convert <value> <unit> to <unit>")
        left = VALUE_UNIT_RE.match(match.group("left"))
        if not left or not left.group("expr"):
            raise CalcError("usage: convert <value> <unit> to <unit>")
        value = self._evaluate_at(left.group("expr"), offset)
        result, src, dst = convert(value, left.group("unit"), match.group("to"))
        self.calc.variables["ans"] = result
        return f"{format_number(value)} {src} = {format_number(result)} {dst}"

    def _vars(self):
        if not self.calc.variables:
            return "No variables yet. Try: x = 5"
        width = max(len(name) for name in self.calc.variables)
        return "\n".join(
            f"  {name:<{width}} = {format_number(value)}"
            for name, value in sorted(self.calc.variables.items())
        )

    def _history(self):
        if not self.history:
            return "No calculations yet."
        return "\n".join(
            f"  {i:>3}  {expr}  =>  {result}"
            for i, (expr, result) in enumerate(self.history, start=1)
        )
