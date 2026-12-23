"""Handles one line of user input: commands, conversions and expressions."""

import difflib
import re
from contextlib import contextmanager
from datetime import date
from fractions import Fraction

from . import analysis, dates, exact, finance, numfacts, sequences, stats, words
from .bases import NAMES as BASE_NAMES
from .bases import to_base
from .errors import CalcError
from .evaluator import Calculator, Call, Name, Num, UserFunction, format_number
from .explain import explain
from .plot import plot
from .units import convert, describe_units

HELP = """\
Type an expression and press Enter. Examples:
  2 + 3 * (4 - 1)^2        operators: + - * / // % ^ (or **) and ! (factorial)
  2x + 3(x - 1)            a number written against a name or bracket multiplies
  sqrt(16) + sin(pi/2)     functions: sqrt cbrt abs round floor ceil exp ln log log2
                           log10 sin cos tan asin acos atan sinh cosh tanh fact
                           min max gcd lcm sum mean median stdev
  x = 5                    store a variable; 'ans' holds the last result
  f(x) = x^2 + 1           define your own function, then use f(3)
  0xFF + 0b101             hex, binary and octal numbers

Superpowers:
  solve x^2 - 5x + 6 = 0           find every real solution
  plot sin(x), cos(x)              draw graphs (add: from -pi to pi)
  explain 2 + 3 * (4 - 1)^2        show the working, step by step
  derive x^3 at 2                  slope (derivative) at a point
  integrate x^2 from 0 to 3        area under a curve (limits can be inf)
  exact 0.7071067811865476         find the exact value: sqrt(2)/2
  words 1234567                    in words, with Indian lakh/crore too
  roman 2024                       Roman numerals (and back: roman MMXXIV)
  next 2, 6, 18, 54                find the pattern and continue it
  about 28                         primes, factors and what makes a number special
  stats 4, 8, 15, 16, 23, 42       mean, median, std dev and a box plot
  hex 255                          convert to another base: bin, oct, hex, dec
  convert 5 km to mi               unit conversion (also: 100 F to C, 1 GiB to MB)

Everyday maths:
  18% of 2500                      percentages (also: 2500 + 18%, 2950 without 18%,
                                   45 is what % of 180, change from 80 to 100)
  emi 500000 at 8.5% for 5 years   loan instalment, with a year-by-year table
  sip 5000 at 12% for 10 years     monthly investment growth
  compound 100000 at 7% for 10 years   compound interest
  age 2003-05-14                   exact age (also: days until 2027-01-01, today,
                                   weekday 2026-12-25, 2026-12-23 + 100 days)

Commands:
  help        show this help          units     list units
  vars        list variables and functions
  clear       delete all variables and functions
  history     show past calculations  deg/rad   set the angle mode
  today       today's date
  quit        exit (or Ctrl+D / Ctrl+Z then Enter)"""

CONVERT_RE = re.compile(r"^(?P<left>.+?)\s+(?:to|in)\s+(?P<to>[A-Za-z][A-Za-z0-9/]*)\s*$")
VALUE_UNIT_RE = re.compile(r"^(?P<expr>.*?)\s*(?P<unit>[A-Za-z][A-Za-z0-9/]*)\s*$")
ASSIGN_RE = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=(?!=)")
RANGE_RE = re.compile(r"^(?P<body>.+?)\s+from\s+(?P<lo>.+?)\s+to\s+(?P<hi>.+?)\s*$")
AT_RE = re.compile(r"^(?P<body>.+?)\s+at\s+(?:(?P<var>[A-Za-z_]\w*)\s*=\s*)?(?P<at>.+?)\s*$")

PASTED_PROMPT_RE = re.compile(r"\s*(?:calc>\s*)*")

NUMBER_TEXT = r"\d+(?:\.\d+)?"
PCT_OF_RE = re.compile(r"^(?P<p>.+?)\s*%\s*of\s+(?P<y>.+)$", re.I)
PCT_ADD_RE = re.compile(rf"^(?P<y>.+?)\s*(?P<op>[+-])\s*(?P<p>{NUMBER_TEXT})\s*%$")
PCT_WITHOUT_RE = re.compile(
    rf"^(?P<y>.+?)\s+(?:without|excluding|excl\.?)\s+(?P<p>{NUMBER_TEXT})\s*%$", re.I)
PCT_WHAT_RE = re.compile(
    r"^(?P<x>.+?)\s+(?:is\s+what\s*%\s*of|as\s+(?:a\s+)?%\s*of)\s+(?P<y>.+)$", re.I)
CHANGE_RE = re.compile(r"^%?\s*change\s+from\s+(?P<a>.+?)\s+to\s+(?P<b>.+)$", re.I)

MAX_HISTORY = 100
MAX_ROOTS_SHOWN = 12


@contextmanager
def _shifted(offset):
    """Move error positions from a piece of the line to the full line."""
    try:
        yield
    except CalcError as err:
        raise CalcError(err.message, None if err.pos is None else err.pos + offset) from None


def _split_top_level(text):
    """Split 'sin(x), max(x, 0)' at commas outside brackets. Yields (piece, start)."""
    depth, start = 0, 0
    for i, ch in enumerate(text):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif ch == "," and depth == 0:
            yield text[start:i], start
            start = i + 1
    yield text[start:], start


def _with_hint(value):
    text = format_number(value)
    form = exact.hint(value)
    return f"{text}  (= {form})" if form else text


class Session:
    def __init__(self, today=date.today):
        self.calc = Calculator()
        self.history = []
        self.today = today  # a function, so tests can fix the date
        self.commands = {
            "plot": self._plot, "graph": self._plot,
            "solve": self._solve,
            "derive": self._derive, "diff": self._derive,
            "integrate": self._integrate,
            "explain": self._explain,
            "exact": self._exact, "frac": self._exact,
            "words": self._words,
            "roman": self._roman,
            "about": self._about, "facts": self._about,
            "next": self._sequence, "sequence": self._sequence,
            "stats": self._stats,
            "emi": self._emi, "loan": self._emi,
            "sip": self._sip,
            "compound": self._compound,
            "weekday": self._weekday,
            "days": self._days,
            "age": self._age,
        }

    def handle(self, line):
        """Process one input line. Returns the text to print (may be empty).

        Raises CalcError for user mistakes and SystemExit for 'quit'.
        """
        # Ignore a pasted prompt, so examples copied from the README work as is.
        start = PASTED_PROMPT_RE.match(line).end()
        try:
            with _shifted(start):
                return self._handle(line[start:])
        except RecursionError:
            raise CalcError("expression is nested too deeply") from None

    def _handle(self, line):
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
            self.calc.user_functions.clear()
            return "All variables and functions deleted."
        if word_l == "history" and not rest:
            return self._history()
        if word_l in ("deg", "rad") and not rest:
            self.calc.angle_mode = word_l
            return f"Angle mode: {'degrees' if word_l == 'deg' else 'radians'}"
        if word_l == "today" and not rest and "today" not in self.calc.variables:
            return dates.today_text(self.today())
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
        elif word_l in self.commands and (is_command or not rest):
            if not rest:
                raise CalcError(f"'{word_l}' needs something to work on; type 'help' for examples")
            result = self.commands[word_l](rest, rest_offset)
        else:
            result = self._natural(line)
            if result is None:
                result = self._expression_or_hint(line, word)

        first_line = result.splitlines()[0].strip() if result else ""
        if "\n" in result:
            first_line += " ..."
        self.history.append((line, first_line))
        del self.history[:-MAX_HISTORY]
        return result

    # ---- plain expressions ------------------------------------------
    def _expression(self, line):
        value = self.calc.evaluate(line)
        if isinstance(value, UserFunction):
            return f"defined {value}"
        assigned = ASSIGN_RE.match(line)
        if assigned:
            return f"{assigned.group(1)} = {format_number(value)}"
        return format_number(value)

    def _expression_or_hint(self, line, word):
        """Evaluate, but if the first word looks like a misspelt command, say so."""
        try:
            return self._expression(line)
        except CalcError as err:
            known = (word in self.calc.variables or word in self.calc.functions
                     or word in self.calc.user_functions)
            if " " in line and word.isidentifier() and not known:
                commands = list(self.commands) + list(BASE_NAMES) + ["convert"]
                close = difflib.get_close_matches(word.lower(), commands, n=1, cutoff=0.7)
                if close:
                    raise CalcError(f"unknown command '{word}' (did you mean '{close[0]}'?)",
                                    0) from None
            raise

    def _natural(self, line):
        """Percentages and date arithmetic written as plain English, or None."""
        match = dates.DATE_MATH_RE.match(line)
        if match:
            return dates.date_math(match, self.today())

        if "%" not in line and not CHANGE_RE.match(line):
            return None

        def value(m, group):
            return self._value_at(m.group(group), m.start(group))

        fmt = format_number
        match = PCT_WHAT_RE.match(line)
        if match:
            x, y = value(match, "x"), value(match, "y")
            if y == 0:
                raise CalcError("division by zero", match.start("y"))
            pct = x / y * 100
            self.calc.variables["ans"] = pct
            return f"{fmt(x)} is {fmt(pct)}% of {fmt(y)}"
        match = PCT_OF_RE.match(line)
        if match:
            p, y = value(match, "p"), value(match, "y")
            result = p / 100 * y
            self.calc.variables["ans"] = result
            return f"{fmt(p)}% of {fmt(y)} = {fmt(result)}"
        match = PCT_ADD_RE.match(line)
        if match:
            y, p = value(match, "y"), value(match, "p")
            delta = p / 100 * y
            result = y + delta if match.group("op") == "+" else y - delta
            self.calc.variables["ans"] = result
            return (f"{fmt(y)} {match.group('op')} {fmt(p)}% = {fmt(result)}"
                    f"   ({fmt(p)}% of {fmt(y)} is {fmt(delta)})")
        match = PCT_WITHOUT_RE.match(line)
        if match:
            y, p = value(match, "y"), value(match, "p")
            base = y / (1 + p / 100)
            self.calc.variables["ans"] = base
            return (f"{fmt(y)} without {fmt(p)}% = {fmt(base)}"
                    f"   (the {fmt(p)}% added was {fmt(y - base)})")
        match = CHANGE_RE.match(line)
        if match:
            a, b = value(match, "a"), value(match, "b")
            if a == 0:
                raise CalcError("can't work out a percentage change from zero", match.start("a"))
            pct = (b - a) / abs(a) * 100
            self.calc.variables["ans"] = pct
            word = "increase" if pct > 0 else "decrease" if pct < 0 else "no change"
            return f"from {fmt(a)} to {fmt(b)} is {'+' if pct > 0 else ''}{fmt(pct)}% ({word})"
        return None

    def _list_at(self, text, offset):
        """Evaluate 'a, b, c' into a list of numbers."""
        return [self._value_at(piece, offset + start)
                for piece, start in _split_top_level(text)]

    def _evaluate_at(self, text, offset):
        """Evaluate a sub-expression, shifting error positions to match the full line."""
        with _shifted(offset):
            return self.calc.evaluate(text)

    def _value_at(self, text, offset):
        """Like _evaluate_at, but leaves 'ans' alone (for ranges and points)."""
        with _shifted(offset):
            return self.calc.eval_node(self.calc.compile(text))

    def _function_at(self, text, offset):
        """Compile an expression to plot or solve. A bare function name f means f(x)."""
        with _shifted(offset):
            node = self.calc.compile(text)
        if isinstance(node, Name) and node.name in self.calc.user_functions:
            fn = self.calc.user_functions[node.name]
            if len(fn.params) == 1:
                node = Call(node.name, [Name("x", node.pos)], node.pos)
                text = f"{node.name}(x)"
        return node, text.strip()

    # ---- superpowers ------------------------------------------------
    def _plot(self, text, offset):
        body, body_offset, lo, hi = text, offset, -10.0, 10.0
        ranged = RANGE_RE.match(text)
        if ranged:
            body = ranged.group("body")
            lo = self._value_at(ranged.group("lo"), offset + ranged.start("lo"))
            hi = self._value_at(ranged.group("hi"), offset + ranged.start("hi"))

        pieces = [self._function_at(piece, body_offset + start)
                  for piece, start in _split_top_level(body)]
        var = analysis.pick_variable(self.calc, [node for node, _ in pieces])
        series = []
        for (node, label), (_, start) in zip(pieces, _split_top_level(body)):
            with _shifted(body_offset + start):
                f = analysis.make_function(self.calc, node, var)
            series.append((label, analysis.safe(f)))
        return plot(series, float(lo), float(hi))

    def _solve(self, text, offset):
        lo = hi = None
        ranged = RANGE_RE.match(text)
        if ranged:
            text = ranged.group("body")
            lo = self._value_at(ranged.group("lo"), offset + ranged.start("lo"))
            hi = self._value_at(ranged.group("hi"), offset + ranged.start("hi"))

        sides = text.split("=")
        if len(sides) > 2:
            raise CalcError("an equation can have only one '='", offset + text.rfind("="))
        lhs, lhs_text = self._function_at(sides[0], offset)
        if len(sides) == 2:
            rhs_offset = offset + len(sides[0]) + 1
            with _shifted(rhs_offset):
                rhs = self.calc.compile(sides[1])
        else:
            rhs = Num(0, 0)

        var = analysis.pick_variable(self.calc, [lhs, rhs], required=True)
        with _shifted(offset):
            roots, lo, hi = analysis.solve(self.calc, lhs, rhs, var, lo, hi)

        where = f"between {format_number(analysis.tidy(lo))} and {format_number(analysis.tidy(hi))}"
        if not roots:
            return f"No real solution {where}."
        lines = []
        shown = roots
        if len(roots) > MAX_ROOTS_SHOWN:
            shown = sorted(sorted(roots, key=abs)[:MAX_ROOTS_SHOWN])
            lines.append(f"{len(roots)} solutions {where}; the {MAX_ROOTS_SHOWN} nearest 0:")
        lines += [f"{var} = {_with_hint(r)}" for r in shown]
        if len(roots) == 1:
            self.calc.variables["ans"] = roots[0]
        return "\n".join(lines)

    def _derive(self, text, offset):
        match = AT_RE.match(text)
        if not match:
            raise CalcError("usage: derive <expression> at <value>, e.g. derive x^3 at 2")
        node, label = self._function_at(match.group("body"), offset)
        var = match.group("var") or analysis.pick_variable(self.calc, [node])
        point = self._value_at(match.group("at"), offset + match.start("at"))
        with _shifted(offset):
            f = analysis.make_function(self.calc, node, var)
            value = analysis.tidy(analysis.derivative(f, float(point)))
        self.calc.variables["ans"] = value
        return f"d/d{var} [{label}] at {var} = {match.group('at')}  is  {_with_hint(value)}"

    def _integrate(self, text, offset):
        match = RANGE_RE.match(text)
        if not match:
            raise CalcError("usage: integrate <expression> from <a> to <b>")
        node, label = self._function_at(match.group("body"), offset)
        var = analysis.pick_variable(self.calc, [node])
        lo = self._value_at(match.group("lo"), offset + match.start("lo"))
        hi = self._value_at(match.group("hi"), offset + match.start("hi"))
        with _shifted(offset):
            f = analysis.make_function(self.calc, node, var)
        with _shifted(offset):
            value, converged = analysis.integral(f, float(lo), float(hi))
        described = f"integral of {label} d{var} from {match.group('lo')} to {match.group('hi')}"
        if not converged:
            return f"The {described} does not settle to a value (it is infinite, or oscillates too much to pin down)."
        value = analysis.tidy(value)
        self.calc.variables["ans"] = value
        return f"{described}  =  {_with_hint(value)}"

    def _explain(self, text, offset):
        with _shifted(offset):
            node = self.calc.compile(text)
            self.calc.check_names(node)
        lines, value = explain(self.calc, node)
        self.calc.variables["ans"] = value
        return "\n".join(lines)

    def _exact(self, text, offset):
        value = self._evaluate_at(text, offset)
        return exact.describe(value)

    def _words(self, text, offset):
        return words.in_words(self._evaluate_at(text, offset))

    def _roman(self, text, offset):
        if text not in self.calc.variables:
            number = words.from_roman(text)
            if number is not None:
                self.calc.variables["ans"] = number
                return f"{text.upper()} = {number}"
        value = self._evaluate_at(text, offset)
        return f"{format_number(value)} = {words.to_roman(value)}"

    def _about(self, text, offset):
        return numfacts.about(self._evaluate_at(text, offset))

    def _sequence(self, text, offset):
        values = []
        for v in self._list_at(text, offset):
            values.append(Fraction(v) if isinstance(v, int) else Fraction(str(v)))
        return sequences.describe(values)

    def _stats(self, text, offset):
        return stats.describe(self._list_at(text, offset))

    def _money(self, text, offset, cmd, fn):
        match = finance.TERMS_RE.match(text)
        if not match:
            raise CalcError(finance.USAGE.format(cmd=cmd))
        terms = finance.parse(
            match, lambda g: self._value_at(match.group(g), offset + match.start(g)))
        result, value = fn(*terms)
        self.calc.variables["ans"] = value
        return result

    def _emi(self, text, offset):
        return self._money(text, offset, "emi", finance.emi)

    def _sip(self, text, offset):
        return self._money(text, offset, "sip", finance.sip)

    def _compound(self, text, offset):
        return self._money(text, offset, "compound", finance.compound)

    def _weekday(self, text, offset):
        return dates.weekday(text, self.today())

    def _days(self, text, offset):
        return dates.days(text, self.today())

    def _age(self, text, offset):
        return dates.age(text, self.today())

    # ---- conversions ------------------------------------------------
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

    # ---- listings ---------------------------------------------------
    def _vars(self):
        variables, functions = self.calc.variables, self.calc.user_functions
        if not variables and not functions:
            return "No variables yet. Try: x = 5  or  f(x) = x^2"
        lines = []
        if variables:
            width = max(len(name) for name in variables)
            lines += [f"  {name:<{width}} = {format_number(value)}"
                      for name, value in sorted(variables.items())]
        if functions:
            lines.append("Functions:")
            lines += [f"  {fn}" for _, fn in sorted(functions.items())]
        return "\n".join(lines)

    def _history(self):
        if not self.history:
            return "No calculations yet."
        return "\n".join(
            f"  {i:>3}  {expr}  =>  {result}"
            for i, (expr, result) in enumerate(self.history, start=1)
        )

