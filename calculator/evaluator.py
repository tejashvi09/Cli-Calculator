"""Parses expressions into a small syntax tree, then evaluates the tree.

Grammar (lowest to highest precedence):
    statement := NAME '(' NAME (',' NAME)* ')' '=' expr   define a function
               | NAME '=' expr                          assign a variable
               | expr
    expr      := term (('+' | '-') term)*
    term      := unary (('*' | '/' | '//' | '%') unary | implicit)*
    implicit  := power, written right after a number, ')' or '!' with no space,
                 which multiplies:  2x  3(x + 1)  2pi  (a + b)(a - b)
    unary     := ('+' | '-') unary | power
    power     := postfix (('^' | '**') unary)?      right-associative
    postfix   := primary '!'*
    primary   := NUMBER | NAME '(' args ')' | NAME | '(' expr ')'

So -2^2 = -4, 2^3^2 = 512 and 2^-1 = 0.5, as in standard maths notation.

Keeping the tree (instead of computing while parsing) lets the same
expression be evaluated many times for plotting, solving and calculus, and
lets 'explain' show the working one step at a time.
"""

import difflib
import math
from dataclasses import dataclass

from .errors import CalcError
from .functions import CONSTANTS, factorial, make_functions
from .lexer import END, IDENT, NUMBER, OP, tokenize

MAX_INT_DIGITS = 5000  # refuse exact integer results larger than this
MAX_CALL_DEPTH = 100  # user functions calling user functions


# ---- syntax tree ------------------------------------------------------
@dataclass
class Num:
    value: object
    pos: int


@dataclass
class Name:
    name: str
    pos: int


@dataclass
class Unary:
    op: str
    operand: object
    pos: int


@dataclass
class Binary:
    op: str
    left: object
    right: object
    pos: int


@dataclass
class Factorial:
    operand: object
    pos: int


@dataclass
class Call:
    name: str
    args: list
    pos: int


@dataclass
class Group:
    inner: object
    pos: int


@dataclass
class UserFunction:
    name: str
    params: tuple
    body: object
    text: str

    def __str__(self):
        return f"{self.name}({', '.join(self.params)}) = {self.text}"


def children(node):
    if isinstance(node, (Unary, Factorial)):
        return [node.operand]
    if isinstance(node, Binary):
        return [node.left, node.right]
    if isinstance(node, Call):
        return list(node.args)
    if isinstance(node, Group):
        return [node.inner]
    return []


def walk(node):
    """Yield every node of the tree, parents before children, left to right."""
    yield node
    for child in children(node):
        yield from walk(child)


# ---- arithmetic -------------------------------------------------------
def _check_size(value):
    if isinstance(value, int) and value.bit_length() > MAX_INT_DIGITS * 3.33:
        raise CalcError("result is too large")
    if isinstance(value, float) and math.isnan(value):
        raise CalcError("result is not a number")
    return value


def _pow(base, exponent, pos):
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


def apply_binary(op, a, b, pos):
    try:
        if op == "+":
            return _check_size(a + b)
        if op == "-":
            return _check_size(a - b)
        if op == "*":
            return _check_size(a * b)
        if op in ("^", "**"):
            return _pow(a, b, pos)
    except CalcError as err:
        raise CalcError(err.message, pos if err.pos is None else err.pos)
    if b == 0:
        raise CalcError("division by zero", pos)
    if op == "/":
        value = a / b
        if isinstance(value, float) and value.is_integer() and abs(value) < 2**53:
            value = int(value)
        return value
    if op == "//":
        return a // b
    return a % b


# ---- parser -----------------------------------------------------------
class Parser:
    def __init__(self, tokens, start=0):
        self.tokens = tokens
        self.i = start

    def parse(self):
        node = self.expr()
        tok = self.peek()
        if tok.kind != END:
            raise CalcError(f"unexpected '{tok.value}'", tok.pos)
        return node

    def peek(self, offset=0):
        return self.tokens[min(self.i + offset, len(self.tokens) - 1)]

    def advance(self):
        tok = self.tokens[self.i]
        self.i += 1
        return tok

    def match(self, *ops):
        tok = self.peek()
        if tok.kind == OP and tok.value in ops:
            self.i += 1
            return tok.value
        return None

    def expect(self, op):
        if not self.match(op):
            tok = self.peek()
            found = "end of input" if tok.kind == END else f"'{tok.value}'"
            raise CalcError(f"expected '{op}' but found {found}", tok.pos)

    def expr(self):
        node = self.term()
        while True:
            tok = self.peek()
            op = self.match("+", "-")
            if op is None:
                return node
            node = Binary(op, node, self.term(), tok.pos)

    def term(self):
        node = self.unary()
        while True:
            tok = self.peek()
            op = self.match("*", "/", "//", "%")
            if op is not None:
                node = Binary(op, node, self.unary(), tok.pos)
            elif self._implicit_multiplication():
                node = Binary("*", node, self.power(), tok.pos)
            else:
                return node

    def _implicit_multiplication(self):
        """True for 2x, 2(...), (...)(...), 3!x: a value written right against a name or '('."""
        if self.i == 0:
            return False
        prev, tok = self.tokens[self.i - 1], self.peek()
        prev_ends_value = prev.kind == NUMBER or (prev.kind == OP and prev.value in (")", "!"))
        starts_value = tok.kind == IDENT or (tok.kind == OP and tok.value == "(")
        return prev_ends_value and starts_value and prev.end == tok.pos

    def unary(self):
        tok = self.peek()
        op = self.match("+", "-")
        if op is not None:
            return Unary(op, self.unary(), tok.pos)
        return self.power()

    def power(self):
        base = self.postfix()
        tok = self.peek()
        if self.match("^", "**"):
            return Binary("^", base, self.unary(), tok.pos)
        return base

    def postfix(self):
        node = self.primary()
        while True:
            tok = self.peek()
            if not self.match("!"):
                return node
            node = Factorial(node, tok.pos)

    def primary(self):
        tok = self.peek()
        if tok.kind == NUMBER:
            self.advance()
            return Num(tok.value, tok.pos)
        if tok.kind == IDENT:
            self.advance()
            if self.match("("):
                args = []
                if not self.match(")"):
                    args.append(self.expr())
                    while self.match(","):
                        args.append(self.expr())
                    self.expect(")")
                return Call(tok.value, args, tok.pos)
            return Name(tok.value, tok.pos)
        if self.match("("):
            inner = self.expr()
            self.expect(")")
            return Group(inner, tok.pos)
        if tok.kind == END:
            raise CalcError("expression ends too early", tok.pos)
        raise CalcError(f"unexpected '{tok.value}'", tok.pos)


def _plural(n, word="argument"):
    return f"{n} {word}" + ("s" if n != 1 else "")


# ---- calculator -------------------------------------------------------
class Calculator:
    def __init__(self):
        self.variables = {}
        self.user_functions = {}
        self.angle_mode = "rad"
        self.functions = make_functions(lambda: self.angle_mode)
        self._depth = 0

    # ---- public API -------------------------------------------------
    def evaluate(self, text):
        """Run one statement.

        Expressions and assignments return their value and set 'ans'.
        A function definition returns the UserFunction and leaves 'ans' alone.
        """
        tokens = tokenize(text)
        if tokens[0].kind == END:
            raise CalcError("empty expression")

        header = self._function_header(tokens)
        if header:
            return self._define(text, tokens, *header)

        target, start = None, 0
        if tokens[0].kind == IDENT and tokens[1].kind == OP and tokens[1].value == "=":
            target, start = tokens[0].value, 2
            if self.is_reserved(target):
                raise CalcError(f"'{target}' is a reserved name", 0)
            if target in self.user_functions:
                raise CalcError(f"'{target}' is already a function", 0)

        value = self.eval_node(Parser(tokens, start).parse())
        if target is not None:
            self.variables[target] = value
        self.variables["ans"] = value
        return value

    def compile(self, text):
        """Parse an expression (no assignment) into a tree without evaluating it."""
        tokens = tokenize(text)
        if tokens[0].kind == END:
            raise CalcError("empty expression")
        return Parser(tokens).parse()

    def is_reserved(self, name):
        return name in CONSTANTS or name in self.functions or name == "ans"

    def check_names(self, node, bound=(), defining=None):
        """Raise for unknown names and functions, and wrong argument counts.

        `bound` holds names that will be given values later, such as the x of a plot.
        """
        for n in walk(node):
            if isinstance(n, Name):
                if n.name in bound or n.name in self.variables or n.name in CONSTANTS:
                    continue
                if n.name in self.functions or n.name in self.user_functions:
                    raise CalcError(f"'{n.name}' is a function; use {n.name}(...)", n.pos)
                raise CalcError(f"unknown name '{n.name}'{self.suggest(n.name)}", n.pos)
            if isinstance(n, Call):
                if defining is not None and n.name == defining:
                    raise CalcError(f"{defining}() can't call itself", n.pos)
                self._check_arg_count(n.name, len(n.args), n.pos)

    # ---- evaluation -------------------------------------------------
    def eval_node(self, node, scope=None):
        kind = type(node)
        if kind is Num:
            return node.value
        if kind is Name:
            name = node.name
            if scope and name in scope:
                return scope[name]
            if name in self.variables:
                return self.variables[name]
            if name in CONSTANTS:
                return CONSTANTS[name]
            if name in self.functions or name in self.user_functions:
                raise CalcError(f"'{name}' is a function; use {name}(...)", node.pos)
            raise CalcError(f"unknown name '{name}'{self.suggest(name)}", node.pos)
        if kind is Group:
            return self.eval_node(node.inner, scope)
        if kind is Binary:
            left = self.eval_node(node.left, scope)
            right = self.eval_node(node.right, scope)
            return apply_binary(node.op, left, right, node.pos)
        if kind is Unary:
            value = self.eval_node(node.operand, scope)
            return -value if node.op == "-" else value
        if kind is Factorial:
            value = self.eval_node(node.operand, scope)
            try:
                return factorial(value)
            except CalcError as err:
                raise CalcError(err.message, node.pos)
        if kind is Call:
            args = [self.eval_node(arg, scope) for arg in node.args]
            return self.call(node.name, args, node.pos)
        raise TypeError(f"unknown node {node!r}")

    def call(self, name, args, pos=None):
        self._check_arg_count(name, len(args), pos)

        if name in self.user_functions:
            fn = self.user_functions[name]
            if self._depth >= MAX_CALL_DEPTH:
                raise CalcError("functions call each other too deeply", pos)
            self._depth += 1
            try:
                return self.eval_node(fn.body, dict(zip(fn.params, args)))
            except CalcError as err:
                message = err.message
                if not message.startswith(("in ", "functions call")):
                    message = f"in {name}(): {message}"
                raise CalcError(message, pos)
            finally:
                self._depth -= 1

        fn = self.functions[name][0]
        try:
            return _check_size(fn(*args))
        except CalcError as err:
            raise CalcError(err.message, pos)
        except (ValueError, ZeroDivisionError):
            raise CalcError(f"{name}(): value out of range", pos)
        except OverflowError:
            raise CalcError(f"{name}(): result is too large", pos)

    # ---- helpers ----------------------------------------------------
    def suggest(self, name, functions=False):
        """' (did you mean 'sin'?)' for a near miss, or ''."""
        if functions:
            known = list(self.functions) + list(self.user_functions)
        else:
            known = list(self.variables) + list(CONSTANTS)
        close = difflib.get_close_matches(name, known, n=1, cutoff=0.6)
        return f" (did you mean '{close[0]}'?)" if close else ""

    def _check_arg_count(self, name, count, pos):
        if name in self.user_functions:
            params = self.user_functions[name].params
            if count != len(params):
                raise CalcError(f"{name}() takes {_plural(len(params))}, got {count}", pos)
            return
        if name not in self.functions:
            raise CalcError(f"unknown function '{name}'{self.suggest(name, functions=True)}", pos)
        _, min_args, max_args = self.functions[name]
        if count < min_args or (max_args is not None and count > max_args):
            if min_args == max_args:
                expected = _plural(min_args)
            elif max_args is None:
                expected = "at least " + _plural(min_args)
            else:
                expected = f"{min_args} to {max_args} arguments"
            raise CalcError(f"{name}() takes {expected}, got {count}", pos)

    @staticmethod
    def _function_header(tokens):
        """Recognise 'name(a, b) =' and return (name_token, param_tokens, body_start)."""
        if not (tokens[0].kind == IDENT and tokens[1].kind == OP and tokens[1].value == "("):
            return None
        i, params = 2, []
        if tokens[i].kind == OP and tokens[i].value == ")":
            i += 1
        else:
            while True:
                if tokens[i].kind != IDENT:
                    return None
                params.append(tokens[i])
                i += 1
                if tokens[i].kind == OP and tokens[i].value == ",":
                    i += 1
                elif tokens[i].kind == OP and tokens[i].value == ")":
                    i += 1
                    break
                else:
                    return None
        if tokens[i].kind == OP and tokens[i].value == "=":
            return tokens[0], params, i + 1
        return None

    def _define(self, text, tokens, name_tok, param_toks, body_start):
        name = name_tok.value
        if self.is_reserved(name):
            raise CalcError(f"'{name}' is a reserved name", name_tok.pos)
        if name in self.variables:
            raise CalcError(f"'{name}' is already a variable", name_tok.pos)
        if not param_toks:
            raise CalcError("a function needs at least one parameter, e.g. f(x) = x^2",
                            name_tok.pos)
        params = []
        for tok in param_toks:
            if self.is_reserved(tok.value) or tok.value in self.user_functions:
                raise CalcError(f"'{tok.value}' can't be a parameter name", tok.pos)
            if tok.value in params:
                raise CalcError(f"parameter '{tok.value}' is listed twice", tok.pos)
            params.append(tok.value)

        body = Parser(tokens, body_start).parse()
        self.check_names(body, bound=params, defining=name)
        fn = UserFunction(name, tuple(params), body, text[tokens[body_start].pos:].strip())
        self.user_functions[name] = fn
        return fn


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
