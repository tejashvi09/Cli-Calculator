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

### Everything about a number

`about` (or `facts`) tells you whether a number is prime (and which prime it is), its prime factors and divisors, and what makes it special. It factors numbers up to 10^18 in an instant.

```
calc> about 28
28
  prime     no; nearest primes 23 and 29
  factors   2^2 * 7
  divisors  1, 2, 4, 7, 14, 28  (6 of them, sum 56)
  special   even, perfect number (equals the sum of its other divisors), triangular (1 + 2 + ... + 7)
  bases     0b11100  0o34  0x1C
  roman     XXVIII
  words     twenty-eight
```

It recognises perfect, square, cube, Fibonacci, triangular, factorial, palindrome, Armstrong and Harshad numbers, twin and Mersenne primes, and powers of 2.

### Continue a sequence

`next` (or `sequence`) finds the pattern, gives a formula and predicts what comes next. It knows arithmetic and geometric sequences, Fibonacci-style sums, primes, factorials and polynomials (squares, cubes, triangular numbers and so on).

```
calc> next 2, 6, 18, 54
  pattern  multiply by 3 each time (geometric)
  formula  a(n) = 2 * 3^(n-1)   (n = 1 for the first term)
  next     162, 486, 1458, 4374
calc> next 1, 3, 6, 10, 15
  pattern  quadratic: the second differences are constant
  formula  a(n) = (n^2 + n)/2   (n = 1 for the first term)
  next     21, 28, 36, 45
```

### Statistics

```
calc> stats 4, 8, 15, 16, 23, 42
  count      6
  sum        108
  mean       18
  median     15.5
  mode       none (no value repeats)
  std dev    13.49073756 (sample), 12.31530213 (population)
  range      4 to 42  (spread 38)
  quartiles  Q1 9.75, Q3 21.25
  box plot   4 |-----[=====|=====]---------------------| 42
```

`sum`, `mean`, `median` and `stdev` also work as functions inside expressions: `mean(1, 2, 3, 4)` is `2.5`.

### Percentages in plain English

| Type | Result |
| --- | --- |
| `18% of 2500` | `18% of 2500 = 450` |
| `2500 + 18%` | `2500 + 18% = 2950   (18% of 2500 is 450)` |
| `2950 without 18%` | `2950 without 18% = 2500   (the 18% added was 450)` |
| `45 is what % of 180` | `45 is 25% of 180` |
| `change from 80 to 100` | `from 80 to 100 is +25% (increase)` |

`2950 without 18%` removes a percentage that was added, which is how you take GST out of a price. `%` between two numbers (`7 % 3`) is still the remainder.

### Loans, savings and interest

```
calc> emi 500000 at 8.5% for 5 years
Loan of 500,000.00 at 8.5% a year for 5 years
  monthly EMI      10,258.27
  total interest   115,495.94
  total paid       615,495.94
  split            [###################.....] 81% principal, 19% interest

  year    principal paid    interest paid     balance left
     1         83,814.53        39,284.66       416,185.47
     2         91,222.97        31,876.21       324,962.49
     3         99,286.26        23,812.93       225,676.24
     4        108,062.26        15,036.93       117,613.98
     5        117,613.98         5,485.21             0.00
```

`sip 5000 at 12% for 10 years` shows how a monthly investment grows, with a bar for each year. `compound 100000 at 7% for 10 years` shows compound interest and how long the money takes to double. Times can be in years or months (`for 60 months`).

### Dates

| Type | Result |
| --- | --- |
| `today` | the date, day of the year, week number and days left in the year |
| `age 2003-05-14` | exact age in years, months and days, and the next birthday |
| `days until 2027-01-01` | a countdown (also `days since`, `days between ... and ...`) |
| `weekday 2026-12-25` | `25 December 2026 is a Friday` |
| `2026-12-23 + 100 days` | `Friday 2 April 2027` (also weeks, months and years) |

Dates are written as `YYYY-MM-DD`. `today`, `tomorrow` and `yesterday` work too.

### Did you mean?

Near misses get a suggestion: `sinn(2)` says `did you mean 'sin'?`, `pie * 2` suggests `pi`, and `slove x^2 = 4` suggests `solve`.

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

- **Functions:** `sqrt`, `cbrt`, `abs`, `round(x, digits)`, `floor`, `ceil`, `exp`, `ln`, `log(x, base)` (base 10 by default), `log2`, `log10`, `sin`, `cos`, `tan`, `asin`, `acos`, `atan`, `sinh`, `cosh`, `tanh`, `fact`, `min`, `max`, `gcd`, `lcm`, `sum`, `mean`, `median`, `stdev`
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
| `about`, `next`, `stats` | Number facts, sequence patterns, statistics |
| `emi`, `sip`, `compound` | Loans, investments, interest |
| `today`, `age`, `days`, `weekday` | Dates |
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
  numfacts.py    primes, factors and number properties
  sequences.py   sequence pattern finder
  stats.py       statistics and box plots
  finance.py     EMI, SIP and compound interest
  dates.py       date arithmetic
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
