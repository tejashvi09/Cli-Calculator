"""Recursive-descent parser that evaluates expressions as it parses them.

Grammar (lowest to highest precedence):
    statement := IDENT '=' expr | expr
    expr      := term (('+' | '-') term)*
    term      := unary (('*' | '/' | '//' | '%') unary)*
    unary     := ('+' | '-') unary | power
    power     := postfix (('^' | '**') unary)?      right-associative
    postfix   := primary '!'*
    primary   := NUMBER | IDENT '(' args ')' | IDENT | '(' expr ')'

So -2^2 = -4, 2^3^2 = 512 and 2^-1 = 0.5, as in standard maths notation.
"""

import math

from .errors import CalcError
from .functions import CONSTANTS, factorial, make_functions
from .lexer import END, IDENT, NUMBER, OP, tokenize

MAX_INT_DIGITS = 5000  # refuse exact integer results larger than this


def _check_size(value):
    if isinstance(value, int) and value.bit_length() > MAX_INT_DIGITS * 3.33:
        raise CalcError("result is too large")
    if isinstance(value, float) and math.isnan(value):
        raise CalcError("result is not a number")
    return value


class Calculator:
    def __init__(self):
        self.variables = {}
        self.angle_mode = "rad"
        self.functions = make_functions(lambda: self.angle_mode)

    # ---- public API -------------------------------------------------
    def evaluate(self, text):
        """Evaluate one statement. Assignments store the variable and return its value."""
        self._tokens = tokenize(text)
        self._i = 0
        if self._peek().kind == END:
            raise CalcError("empty expression")

        target = None
        if (self._peek().kind == IDENT and self._peek(1).kind == OP
                and self._peek(1).value == "="):
            target = self._advance().value
            self._advance()  # '='
            if target in CONSTANTS or target in self.functions or target == "ans":
                raise CalcError(f"'{target}' is a reserved name", 0)

        value = self._expr()
        if self._peek().kind != END:
            tok = self._peek()
            raise CalcError(f"unexpected '{tok.value}'", tok.pos)

        if target is not None:
            self.variables[target] = value
        self.variables["ans"] = value
        return value

    # ---- token helpers ----------------------------------------------
    def _peek(self, offset=0):
        return self._tokens[min(self._i + offset, len(self._tokens) - 1)]

    def _advance(self):
        tok = self._tokens[self._i]
        self._i += 1
        return tok

    def _match(self, *ops):
        tok = self._peek()
        if tok.kind == OP and tok.value in ops:
            self._i += 1
            return tok.value
        return None

    def _expect(self, op):
        if not self._match(op):
            tok = self._peek()
            found = "end of input" if tok.kind == END else f"'{tok.value}'"
            raise CalcError(f"expected '{op}' but found {found}", tok.pos)

    # ---- grammar ----------------------------------------------------
    def _expr(self):
        value = self._term()
        while True:
            op = self._match("+", "-")
            if op is None:
                return value
            rhs = self._term()
            value = _check_size(value + rhs if op == "+" else value - rhs)

    def _term(self):
        value = self._unary()
        while True:
            tok = self._peek()
            op = self._match("*", "/", "//", "%")
            if op is None:
                return value
            rhs = self._unary()
            if op == "*":
                value = _check_size(value * rhs)
            elif rhs == 0:
                raise CalcError("division by zero", tok.pos)
            elif op == "/":
                value = value / rhs
                if isinstance(value, float) and value.is_integer() and abs(value) < 2**53:
                    value = int(value)
            elif op == "//":
                value = value // rhs
            else:
                value = value % rhs

    def _unary(self):
        op = self._match("+", "-")
        if op == "-":
            return -self._unary()
        if op == "+":
            return self._unary()
        return self._power()

    def _power(self):
        base = self._postfix()
        tok = self._peek()
        if self._match("^", "**"):
            exponent = self._unary()
            return self._pow(base, exponent, tok.pos)
        return base

    def _pow(self, base, exponent, pos):
        if base == 0 and exponent < 0:
            raise CalcError("zero cannot be raised to a negative power", pos)
        if isinstance(base, int) and isinstance(exponent, int) and exponent >= 0:
            # Estimate the size before computing, so 9^9^9 fails fast.
            if abs(base) > 1 and exponent * math.log2(abs(base)) > MAX_INT_DIGITS * 3.33:
                raise CalcError("result is too large", pos)
            return base ** exponent
        try:
            result = float(base) ** float(exponent)
        except OverflowError:
            raise CalcError("result is too large", pos)
        if isinstance(result, complex):
            raise CalcError("result is a complex number", pos)
        return _check_size(result)

    def _postfix(self):
        value = self._primary()
        while self._match("!"):
            value = factorial(value)
        return value

    def _primary(self):
        tok = self._peek()

        if tok.kind == NUMBER:
            self._advance()
            return tok.value

        if tok.kind == IDENT:
            self._advance()
            name = tok.value
            if self._match("("):
                return self._call(name, tok.pos)
            if name in self.variables:
                return self.variables[name]
            if name in CONSTANTS:
                return CONSTANTS[name]
            if name in self.functions:
                raise CalcError(f"'{name}' is a function; use {name}(...)", tok.pos)
            raise CalcError(f"unknown name '{name}'", tok.pos)

        if self._match("("):
            value = self._expr()
            self._expect(")")
            return value

        if tok.kind == END:
            raise CalcError("expression ends too early", tok.pos)
        raise CalcError(f"unexpected '{tok.value}'", tok.pos)

    def _call(self, name, pos):
        if name not in self.functions:
            raise CalcError(f"unknown function '{name}'", pos)
        fn, min_args, max_args = self.functions[name]

        args = []
        if not self._match(")"):
            args.append(self._expr())
            while self._match(","):
                args.append(self._expr())
            self._expect(")")

        if len(args) < min_args or (max_args is not None and len(args) > max_args):
            if min_args == max_args:
                expected = f"{min_args} argument" + ("s" if min_args != 1 else "")
            elif max_args is None:
                expected = f"at least {min_args} argument" + ("s" if min_args != 1 else "")
            else:
                expected = f"{min_args} to {max_args} arguments"
            raise CalcError(f"{name}() takes {expected}, got {len(args)}", pos)

        try:
            return _check_size(fn(*args))
        except CalcError as err:
            raise CalcError(err.message, pos)
        except (ValueError, ZeroDivisionError):
            raise CalcError(f"{name}(): value out of range", pos)
        except OverflowError:
            raise CalcError(f"{name}(): result is too large", pos)


def format_number(value):
    """Show whole-number floats without '.0' and limit float noise."""
    if isinstance(value, bool):
        value = int(value)
    if isinstance(value, int):
        return str(value)
    if math.isinf(value):
        return "-inf" if value < 0 else "inf"
    if value.is_integer() and abs(value) < 1e15:
        return str(int(value))
    return format(value, ".12g")
