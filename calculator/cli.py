"""Command-line entry point: interactive mode, or one calculation from the arguments."""

import sys

from . import __version__, colors
from .errors import CalcError
from .session import Session

PROMPT = "calc> "
USAGE = """\
usage: pycalc               start the interactive calculator
       pycalc <expression>  calculate once and exit, e.g.  pycalc "2 + 3 * 4"
       pycalc --help | --version
options:
       --no-color           plain output (colour is also off when NO_COLOR is set
                            or the output is not a terminal)"""


def format_error(err, line, indent=0):
    text = f"Error: {err.message}"
    if err.pos is not None and line:
        text = f"{' ' * indent}{'^':>{err.pos + 1}}\n{text}"
    return text


def run_once(expression, color=False):
    session = Session()
    try:
        output = session.handle(expression)
    except CalcError as err:
        error_color = color and colors.supports_color(sys.stderr)
        message = format_error(err, expression, indent=2)
        print(f"  {expression}", file=sys.stderr)
        print(colors.error(message) if error_color else message, file=sys.stderr)
        return 1
    except SystemExit:
        return 0
    if output:
        print(colors.colorize(expression, output) if color else output)
    return 0


def repl(color=False):
    try:
        import readline  # noqa: F401  (arrow-key history where available)
    except ImportError:
        pass

    session = Session()
    prompt = colors.paint(PROMPT, colors.BOLD + colors.CYAN) if color else PROMPT
    banner = f"CLI Calculator {__version__}. Type 'help' for examples, 'quit' to exit."
    print(colors.paint(banner, colors.DIM) if color else banner)
    while True:
        try:
            line = input(prompt)
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        try:
            output = session.handle(line)
        except CalcError as err:
            message = format_error(err, line, indent=len(PROMPT))
            print(colors.error(message) if color else message)
            continue
        except SystemExit:
            return 0
        if output:
            print(colors.colorize(line, output) if color else output)


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    color = "--no-color" not in args
    args = [a for a in args if a != "--no-color"]
    color = color and colors.supports_color(sys.stdout)
    if not args:
        return repl(color)
    if args[0] in ("-h", "--help"):
        print(USAGE)
        return 0
    if args[0] in ("-V", "--version"):
        print(f"pycalc {__version__}")
        return 0
    return run_once(" ".join(args), color)


if __name__ == "__main__":
    sys.exit(main())
