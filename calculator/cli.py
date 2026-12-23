"""Command-line entry point: interactive mode, or one calculation from the arguments."""

import sys

from . import __version__
from .errors import CalcError
from .session import Session

PROMPT = "calc> "
USAGE = """\
usage: pycalc               start the interactive calculator
       pycalc <expression>  calculate once and exit, e.g.  pycalc "2 + 3 * 4"
       pycalc --help | --version"""


def format_error(err, line, indent=0):
    text = f"Error: {err.message}"
    if err.pos is not None and line:
        text = f"{' ' * indent}{'^':>{err.pos + 1}}\n{text}"
    return text


def run_once(expression):
    session = Session()
    try:
        output = session.handle(expression)
    except CalcError as err:
        print(f"  {expression}", file=sys.stderr)
        print(format_error(err, expression, indent=2), file=sys.stderr)
        return 1
    except SystemExit:
        return 0
    if output:
        print(output)
    return 0


def repl():
    try:
        import readline  # noqa: F401  (arrow-key history where available)
    except ImportError:
        pass

    session = Session()
    print(f"CLI Calculator {__version__}. Type 'help' for examples, 'quit' to exit.")
    while True:
        try:
            line = input(PROMPT)
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        try:
            output = session.handle(line)
        except CalcError as err:
            print(format_error(err, line, indent=len(PROMPT)))
            continue
        except SystemExit:
            return 0
        if output:
            print(output)


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if not args:
        return repl()
    if args[0] in ("-h", "--help"):
        print(USAGE)
        return 0
    if args[0] in ("-V", "--version"):
        print(f"pycalc {__version__}")
        return 0
    return run_once(" ".join(args))


if __name__ == "__main__":
    sys.exit(main())
