"""Turns an input string into a list of tokens."""

from dataclasses import dataclass

from .errors import CalcError

NUMBER = "NUMBER"
IDENT = "IDENT"
OP = "OP"
END = "END"

# Longest operators first, so "**" wins over "*" and "//" over "/".
OPERATORS = ("**", "//", "+", "-", "*", "/", "%", "^", "(", ")", ",", "=", "!")


@dataclass
class Token:
    kind: str
    value: object
    pos: int
    end: int = -1  # index just past the token, used to spot '2x'


def tokenize(text):
    tokens = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch.isspace():
            i += 1
            continue

        # Base-prefixed integers: 0x1F, 0b1010, 0o17
        if ch == "0" and i + 1 < n and text[i + 1] in "xXbBoO":
            base = {"x": 16, "b": 2, "o": 8}[text[i + 1].lower()]
            j = i + 2
            while j < n and (text[j].isalnum() or text[j] == "_"):
                j += 1
            digits = text[i + 2:j].replace("_", "")
            try:
                value = int(digits, base)
            except ValueError:
                raise CalcError(f"invalid base-{base} number '{text[i:j]}'", i)
            tokens.append(Token(NUMBER, value, i, j))
            i = j
            continue

        # Decimal numbers: 42, 3.14, .5, 1e-3, 1_000
        if ch.isdigit() or (ch == "." and i + 1 < n and text[i + 1].isdigit()):
            j = i
            while j < n and (text[j].isdigit() or text[j] in "._"):
                j += 1
            if j < n and text[j] in "eE":
                k = j + 1
                if k < n and text[k] in "+-":
                    k += 1
                if k < n and text[k].isdigit():
                    j = k
                    while j < n and text[j].isdigit():
                        j += 1
            raw = text[i:j].replace("_", "")
            try:
                is_int = raw.isdigit()
                value = int(raw) if is_int else float(raw)
            except ValueError:
                raise CalcError(f"invalid number '{text[i:j]}'", i)
            tokens.append(Token(NUMBER, value, i, j))
            i = j
            continue

        if ch.isalpha() or ch == "_":
            j = i
            while j < n and (text[j].isalnum() or text[j] == "_"):
                j += 1
            tokens.append(Token(IDENT, text[i:j], i, j))
            i = j
            continue

        for op in OPERATORS:
            if text.startswith(op, i):
                tokens.append(Token(OP, op, i, i + len(op)))
                i += len(op)
                break
        else:
            raise CalcError(f"unexpected character '{ch}'", i)

    tokens.append(Token(END, None, n, n))
    return tokens
