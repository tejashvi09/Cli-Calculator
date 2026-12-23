# CLI Calculator

A command-line calculator written in Python, with no third-party dependencies. It supports full expressions, variables, scientific functions, unit conversion and number-base conversion.

```
calc> 2 + 3 * (4 - 1)^2
29
calc> x = 5
x = 5
calc> sqrt(x^2 + 12^2)
13
calc> hex 255
0xFF
calc> convert 100 F to C
100 F = 37.7777777778 C
```

## Requirements

Python 3.9 or newer.

## Running it

From the project folder:

```bash
python -m calculator              # interactive mode
python -m calculator "2 + 3 * 4"  # calculate once and exit
```

To install it as a `pycalc` command:

```bash
pip install -e .
pycalc
pycalc "sqrt(2)"
```

The command is `pycalc` rather than `calc` because on Windows `calc` is the built-in Calculator app, and a command with that name fails silently.

## Features

### Expressions

| Operator | Meaning | Example | Result |
| --- | --- | --- | --- |
| `+ - * /` | Arithmetic | `7 / 2` | `3.5` |
| `//` | Integer division | `7 // 2` | `3` |
| `%` | Remainder | `7 % 3` | `1` |
| `^` or `**` | Power (right-associative) | `2 ^ 3 ^ 2` | `512` |
| `!` | Factorial | `5!` | `120` |
| `( )` | Grouping | `(2 + 3) * 4` | `20` |

Precedence follows standard maths notation, so `-2^2` is `-4`.

Numbers can be written as `42`, `3.14`, `.5`, `1.5e3`, `1_000_000`, or in other bases as `0xFF`, `0b1010` and `0o17`.

### Functions and constants

- **Functions:** `sqrt`, `cbrt`, `abs`, `round(x, digits)`, `floor`, `ceil`, `exp`, `ln`, `log(x, base)` (base 10 by default), `log2`, `log10`, `sin`, `cos`, `tan`, `asin`, `acos`, `atan`, `sinh`, `cosh`, `tanh`, `fact`, `min`, `max`, `gcd`, `lcm`
- **Constants:** `pi`, `e`, `tau`, `inf`
- **Angles:** radians by default. Type `deg` or `rad` to switch.

### Variables

```
calc> rate = 0.08
rate = 0.08
calc> 1000 * (1 + rate)^5
1469.3280768
calc> ans - 1000
469.3280768
```

`ans` always holds the last result. Type `vars` to list variables and `clear` to delete them.

### Base conversion

```
calc> bin 10
0b1010
calc> hex 0b11111111
0xFF
calc> dec 0x1F
31
```

### Unit conversion

```
calc> convert 5 km to mi
5 km = 3.10685596119 mi
calc> convert 1 GiB in MB
1 GiB = 1073.741824 MB
calc> convert 36 km/h to m/s
36 km/h = 10 m/s
```

| Category | Units |
| --- | --- |
| Length | mm, cm, m, km, in, ft, yd, mi |
| Mass | mg, g, kg, t, oz, lb |
| Time | ms, s, min, h, day, week |
| Data | bit, B, KB, MB, GB, TB, KiB, MiB, GiB, TiB |
| Speed | m/s, km/h, mph, knot |
| Area | m2, km2, ft2, acre, hectare |
| Temperature | C, F, K |

Common names such as `miles`, `pounds` or `celsius` also work. Type `units` in the calculator to see the list.

### Commands

| Command | What it does |
| --- | --- |
| `help` | Show examples |
| `history` | Show past calculations |
| `vars` / `clear` | List / delete variables |
| `deg` / `rad` / `mode` | Set or show the angle mode |
| `units` | List units |
| `quit` | Exit (also `exit`, `q`, Ctrl+D, or Ctrl+Z then Enter on Windows) |

## Errors

Errors point to where the problem is:

```
calc> 2 + foo
          ^
Error: unknown name 'foo'
```

In one-shot mode, errors go to stderr and the exit code is `1`.

## Safety

Input is never passed to Python's `eval`. The calculator has its own tokenizer and recursive-descent parser, so typed input can only do maths. Very large results (for example `9^9^9` or `2000!`) are refused instead of freezing the program.

## Project structure

```
calculator/
  lexer.py       splits input into tokens
  evaluator.py   parser and evaluator (operator precedence, variables, functions)
  functions.py   built-in functions and constants
  units.py       unit conversion tables
  bases.py       binary, octal and hex formatting
  session.py     handles commands, conversions and history
  cli.py         interactive mode and one-shot mode
tests/           unit tests
```

## Running the tests

```bash
python -m unittest -v
```
