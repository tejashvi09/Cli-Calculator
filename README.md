# CLI Calculator

A command-line calculator written in Python, with no third-party dependencies. Beyond ordinary arithmetic, it solves equations, draws graphs in the terminal, shows its working step by step, does calculus, and recognises the exact value behind a decimal.

```
calc> solve x^2 = 2
x = -1.414213562  (= -sqrt(2))
x = 1.414213562  (= sqrt(2))
calc> integrate exp(-x^2) from -inf to inf
integral of exp(-x^2) dx from -inf to inf  =  1.772453851  (= sqrt(pi))
calc> exact 1.618033988749895
1.61803398875 = (1 + sqrt(5))/2
calc> words 1234567
International (1,234,567):
  one million two hundred thirty-four thousand five hundred sixty-seven
Indian (12,34,567):
  twelve lakh thirty-four thousand five hundred sixty-seven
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

Output is coloured in a terminal: results in green, exact forms in magenta, errors in red, and each curve of a graph in its own colour. Colour switches off by itself when output goes to a file or another program; to turn it off yourself, set the `NO_COLOR` environment variable or pass `--no-color`.

The command is `pycalc` rather than `calc` because on Windows `calc` is the built-in Calculator app, and a command with that name fails silently.

## Superpowers

### Solve equations

`solve` finds every real solution, and names the exact value when it recognises one.

```
calc> solve x^2 - 5x + 6 = 0
x = 2
x = 3
calc> solve x^3 = 2x
x = -1.414213562  (= -sqrt(2))
x = 0
x = 1.414213562  (= sqrt(2))
```

It searches from -1000 to 1000 unless you give a range (`solve tan(x) = 1 from 0 to 4`). Without an `=`, the expression is set to zero. Points where the function jumps, such as `tan` at pi/2, are not reported as solutions. A single solution becomes `ans`.

### Draw graphs

`plot` draws one or more functions with plain characters, so it works in any terminal. The default range is -10 to 10.

```
calc> plot sin(x), cos(x) from -pi to pi
    * y = sin(x)   o y = cos(x)
 1 |                             oooooo          ******
   |                          ooo   |  ooo    ***      **
   |                         o      |     o  *           **
   |                       oo       |      oo              *
   |                      o         |     *  o              **
   |                     o          |    *    o               *
   |                    o           |   *      o               *
   |                   o            |  *        o               *
   |                  o             | *          o               *
   |                 o              |*            o               *
 0 |*---------------o--------------**--------------o---------------*
   | *             o              * |               o
   |  *           o              *  |                o
   |   *         o              *   |                 o
   |    *       o              *    |                  o
   |     *    oo              *     |                   oo
   |      ** o               *      |                     o
   |        o              **       |                      o
   |      oo **           *         |                       oo
   |    oo     **      ***          |                         oo
-1 |oooo         ******             |                           oooo
   +----------------------------------------------------------------
    -3.142                          0                          3.142
```

### Show the working

`explain` evaluates one operation at a time, in the order of operations, and says what each step did.

```
calc> explain 2 + 3 * (4 - 1)^2
  2 + 3 * (4 - 1)^2
= 2 + 3 * 3^2         subtract: 4 - 1 = 3
= 2 + 3 * 9           power: 3^2 = 9
= 2 + 27              multiply: 3 * 9 = 27
= 29                  add: 2 + 27 = 29
```

### Your own functions

```
calc> f(x) = x^2 - 4
defined f(x) = x^2 - 4
calc> f(3)
5
calc> explain f(3) + 1
  f(3) + 1
= (3^2 - 4) + 1   use f(x) = x^2 - 4
= (9 - 4) + 1     power: 3^2 = 9
= 5 + 1           subtract: 9 - 4 = 5
= 6               add: 5 + 1 = 6
```

Functions can take several parameters (`hyp(a, b) = sqrt(a^2 + b^2)`) and use your variables. A bare function name works in the other commands: `plot f`, `solve f = 0`, `derive f at 2`.

### Calculus

```
calc> derive x^3 at 2
d/dx [x^3] at x = 2  is  12
calc> integrate 1/(1 + x^2) from -inf to inf
integral of 1/(1 + x^2) dx from -inf to inf  =  3.141592654  (= pi)
```

Integrals accept infinite limits and functions that spike at an end (`1/sqrt(x)` from 0 to 1 gives 2). If an integral is infinite, the calculator says so instead of printing a wrong number.

### Exact values

`exact` (or `frac`) finds the number behind a decimal: fractions, repeating decimals, multiples of pi and e, square roots, and sums such as the golden ratio.

```
calc> exact 0.7071067811865476
0.707106781187 = sqrt(2)/2
calc> exact 22/7
3.14285714286 = 22/7 = 3 1/7 = 3.(142857)
```

Solutions, derivatives and integrals show the exact form automatically when they find one.

### Numbers in words and Roman numerals

`words` writes a number out in both the international and the Indian (lakh, crore) systems. `roman` converts both ways.

```
calc> roman 1994
1994 = MCMXCIV
calc> roman MMXXIV
MMXXIV = 2024
```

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

A number written directly against a name or a bracket multiplies, as on paper: with `x = 4`, `3x^2 + 2(x - 1)` is `54`, and `2pi` is `6.28318530718`. There must be no space (`2 x` is an error), so mistakes are not silently multiplied.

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

`ans` always holds the last result. Type `vars` to list variables and functions, and `clear` to delete them.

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
| `solve`, `plot`, `explain` | Solve, draw, show the working |
| `derive ... at`, `integrate ... from ... to` | Calculus |
| `exact`, `words`, `roman` | Exact form, words, Roman numerals |
| `history` | Show past calculations |
| `vars` / `clear` | List / delete variables and functions |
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

Input is never passed to Python's `eval`. The calculator has its own tokenizer and recursive-descent parser that builds a syntax tree, so typed input can only do maths. Very large results (for example `9^9^9` or `2000!`) are refused instead of freezing the program.

## Project structure

```
calculator/
  lexer.py       splits input into tokens
  evaluator.py   parser, syntax tree and evaluator (precedence, variables, functions)
  functions.py   built-in functions and constants
  analysis.py    equation solving, derivatives and integrals
  plot.py        text graphs
  explain.py     step-by-step working
  exact.py       exact forms of decimals
  words.py       numbers in words and Roman numerals
  units.py       unit conversion tables
  bases.py       binary, octal and hex formatting
  session.py     handles commands, conversions and history
  colors.py      terminal colours (applied just before printing)
  cli.py         interactive mode and one-shot mode
tests/           unit tests
```

## Running the tests

```bash
python -m unittest -v
```
