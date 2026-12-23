"""Adds terminal colours to the calculator's plain-text output.

The calculator itself only ever produces plain text; this module paints it
just before printing. Colour is used only when writing to a real terminal,
and is turned off by the NO_COLOR environment variable (https://no-color.org)
or the --no-color option.
"""

import os
import re
import sys

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[90m"
RED = "\033[91m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
MAGENTA = "\033[95m"
CYAN = "\033[96m"

RESULT = BOLD + GREEN
NAME = CYAN
HINT = MAGENTA
NOTE = YELLOW
ERROR = BOLD + RED
SERIES = {"*": YELLOW, "o": CYAN, "x": MAGENTA, "#": GREEN, "@": BLUE}

PLOT_WORDS = ("plot", "graph")
ASSIGN_LINE = re.compile(r"^(\s*)([A-Za-z_]\w*)(\s*= )(.*)$")
KEY_VALUE_LINE = re.compile(r"^(  )([a-z][a-zA-Z' ]*?[a-zA-Z])(\s{2,})(\S.*)$")
BAR_RUN = re.compile(r"#+")
HEADED_COMMANDS = ("about", "facts", "emi", "loan", "sip", "compound", "today", "age")
FUNCTION_LINE = re.compile(r"^\s*[A-Za-z_]\w*\([^)]*\) = ")
HINT_PART = re.compile(r"^(.*?)(  \(= .*\))$")
HISTORY_LINE = re.compile(r"^(\s*\d+  )(.*?)(  =>  )(.*)$")
EXPLAIN_LINE = re.compile(r"^(= |  )(.*?)(?:(\s{3,})([a-z -]+:|use|nothing|\(remaining)(.*))?$")
HELP_ROW = re.compile(r"\S(?:.*?\S)?(?=\s{2,}|$)")


def paint(text, style):
    return f"{style}{text}{RESET}" if text else text


def supports_color(stream):
    if os.environ.get("NO_COLOR") or os.environ.get("TERM") == "dumb":
        return False
    if not hasattr(stream, "isatty") or not stream.isatty():
        return False
    if sys.platform == "win32":
        return _enable_windows_ansi(stream)
    return True


def _enable_windows_ansi(stream):
    """Switch on escape-code support in the Windows console (Windows 10 and later)."""
    try:
        import ctypes
        import msvcrt

        kernel32 = ctypes.windll.kernel32
        handle = msvcrt.get_osfhandle(stream.fileno())
        mode = ctypes.c_uint32()
        if not kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            return False
        enable_virtual_terminal_processing = 0x0004
        return bool(kernel32.SetConsoleMode(handle, mode.value | enable_virtual_terminal_processing))
    except Exception:
        return False


# ---- per-kind painters ------------------------------------------------
def _value(text):
    """A result, with any '(= exact form)' hint in a softer colour."""
    match = HINT_PART.match(text)
    if match:
        return paint(match.group(1), RESULT) + paint(match.group(2), HINT)
    return paint(text, RESULT)


def _general_line(line):
    if not line.strip():
        return line
    history = HISTORY_LINE.match(line)
    if history:
        index, expr, arrow, result = history.groups()
        return paint(index, DIM) + expr + paint(arrow, DIM) + _general_line(result)
    if line.startswith(("No real solution", "The integral", "All variables")) \
            or " solutions between " in line:
        return paint(line, NOTE)
    if line.endswith(":") and not line.startswith(" "):
        return paint(line, BOLD)  # 'Functions:', 'Indian (12,34,567):'
    if FUNCTION_LINE.match(line):
        return paint(line, NAME)
    if line.startswith("defined "):
        return paint("defined ", DIM) + paint(line[8:], NAME)
    for joiner in ("  is  ", "  =  "):  # derive / integrate
        if joiner in line:
            head, _, tail = line.rpartition(joiner)
            return head + paint(joiner, DIM) + _value(tail)
    assign = ASSIGN_LINE.match(line)
    if assign:
        indent, name, eq, value = assign.groups()
        return indent + paint(name, NAME) + paint(eq, DIM) + _value(value)
    if " = " in line:  # '5 km = 3.1 mi', '0.75 = 3/4', 'MMXXIV = 2024'
        first, *rest = line.split(" = ")
        tail = [paint(part, RESULT if i == len(rest) - 1 else HINT) for i, part in enumerate(rest)]
        return first + paint(" = ", DIM) + paint(" = ", DIM).join(tail)
    if line.startswith("  year ") and "paid" in line:
        return paint(line, DIM)  # EMI table header
    key_value = KEY_VALUE_LINE.match(line)
    if key_value:
        indent, key, gap, value = key_value.groups()
        return indent + paint(key, NAME) + gap + _bars(value, RESULT)
    if line.startswith("  "):
        return _bars(line, GREEN)  # words written out, tables, charts
    return _value(line)


def _bars(text, style):
    """Paint text, with any '####' bars in their own colour."""
    out, last = [], 0
    for match in BAR_RUN.finditer(text):
        out.append(paint(text[last:match.start()], style))
        out.append(paint(match.group(), BOLD + CYAN))
        last = match.end()
    out.append(paint(text[last:], style))
    return "".join(out)


def _plot(output):
    lines = output.splitlines()
    out = []
    for i, line in enumerate(lines):
        if i == 0:  # legend: '* y = sin(x)   o y = cos(x)'
            out.append(re.sub(r"([*ox#@]) (y = .*?)(?=   [*ox#@] |$)",
                              lambda m: paint(m.group(1), BOLD + SERIES[m.group(1)])
                              + " " + m.group(2), line))
            continue
        head, bar, body = line.partition(" |")
        if not bar:  # bottom border and x-axis labels
            out.append(paint(line, DIM))
            continue
        out.append(paint(head + bar, DIM) + "".join(
            paint(run, style) if style else run for run, style in _runs(body)))
    return "\n".join(out)


def _cell_style(ch):
    if ch in SERIES:
        return SERIES[ch]
    return DIM if ch in "-|+" else ""


def _runs(text):
    """Split text into (run, style) pieces so each colour code covers a whole run."""
    runs = []
    for ch in text:
        style = _cell_style(ch)
        if runs and runs[-1][1] == style:
            runs[-1][0] += ch
        else:
            runs.append([ch, style])
    return runs


def _explain(output):
    lines = output.splitlines()
    out = []
    for i, line in enumerate(lines):
        match = EXPLAIN_LINE.match(line)
        if not match:
            out.append(line)
            continue
        prefix, expr, gap, label, rest = match.groups()
        style = RESULT if i == len(lines) - 1 else (BOLD if i == 0 else "")
        text = paint(prefix, DIM) + (paint(expr, style) if style else expr)
        if gap:
            text += gap + paint(label, NOTE) + paint(rest or "", DIM)
        out.append(text)
    return "\n".join(out)


def _help(output):
    out = []
    for line in output.splitlines():
        if line.endswith(":") and not line.startswith(" "):
            out.append(paint(line, BOLD))
        elif line.startswith("     "):  # continuation of a description
            out.append(paint(line, DIM))
        elif line.startswith("  "):
            pieces, last = [], 0
            for n, match in enumerate(HELP_ROW.finditer(line)):
                pieces.append(line[last:match.start()])
                pieces.append(paint(match.group(), CYAN if n % 2 == 0 else DIM))
                last = match.end()
            out.append("".join(pieces))
        else:
            out.append(line)
    return "\n".join(out)


def colorize(line, output):
    """Paint `output`, the reply to the input `line`."""
    word = re.sub(r"^\s*(?:calc>\s*)*", "", line).split(" ", 1)[0].lower()
    if word in PLOT_WORDS and "|" in output:
        return _plot(output)
    if word == "explain":
        return _explain(output)
    if word in ("help", "?"):
        return _help(output)
    if word == "units":
        return "\n".join(paint(l, BOLD) if l.endswith(":") else l for l in output.splitlines())
    lines = output.splitlines()
    if word in HEADED_COMMANDS and lines and not lines[0].startswith(" "):
        return "\n".join([paint(lines[0], BOLD)] + [_general_line(l) for l in lines[1:]])
    return "\n".join(_general_line(l) for l in lines)


def error(text):
    """Colour a formatted error: the caret line and 'Error: ...'."""
    out = []
    for l in text.splitlines():
        if l.startswith("Error:"):
            out.append(paint("Error:", ERROR) + paint(l[6:], RED))
        elif l.strip() == "^":
            out.append(paint(l, ERROR))
        else:
            out.append(l)
    return "\n".join(out)
