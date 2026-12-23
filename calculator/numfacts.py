"""Everything interesting about a whole number: primes, factors and special properties."""

import math
import random

from .errors import CalcError
from .words import international, to_roman

LIMIT = 10**18
SMALL_PRIMES = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)
PRIME_INDEX_LIMIT = 2_000_000  # count primes below this to say "the 25th prime"
MAX_DIVISORS_SHOWN = 24


# ---- primes and factors -----------------------------------------------
def is_prime(n):
    """Miller-Rabin with fixed bases: exact for every n below 3.3 * 10^24."""
    if n < 2:
        return False
    for p in SMALL_PRIMES:
        if n % p == 0:
            return n == p
    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for a in SMALL_PRIMES:
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def _pollard_rho(n):
    """Find some factor of a composite n (Pollard's rho, Floyd cycle finding)."""
    if n % 2 == 0:
        return 2
    rng = random.Random(n)
    while True:
        c = rng.randrange(1, n)
        x = y = rng.randrange(2, n)
        d = 1
        while d == 1:
            x = (x * x + c) % n
            y = (y * y + c) % n
            y = (y * y + c) % n
            d = math.gcd(abs(x - y), n)
        if d != n:
            return d


def factorize(n):
    """{prime: exponent} for n >= 1."""
    factors = {}
    for p in SMALL_PRIMES:
        while n % p == 0:
            factors[p] = factors.get(p, 0) + 1
            n //= p
    stack = [n] if n > 1 else []
    while stack:
        m = stack.pop()
        if is_prime(m):
            factors[m] = factors.get(m, 0) + 1
        else:
            d = _pollard_rho(m)
            stack += [d, m // d]
    return dict(sorted(factors.items()))


def divisors(factors):
    divs = [1]
    for p, e in factors.items():
        divs = [d * p**k for d in divs for k in range(e + 1)]
    return sorted(divs)


def prime_index(p):
    """1-based position of prime p (2 is the 1st), or None if p is too large to count."""
    if p >= PRIME_INDEX_LIMIT:
        return None
    sieve = bytearray([1]) * (p + 1)
    sieve[0:2] = b"\x00\x00"
    for i in range(2, math.isqrt(p) + 1):
        if sieve[i]:
            sieve[i * i::i] = bytearray(len(range(i * i, p + 1, i)))
    return sum(sieve)


def next_prime(n):
    n = max(n + 1, 2)
    while not is_prime(n):
        n += 1
    return n


def previous_prime(n):
    n -= 1
    while n >= 2 and not is_prime(n):
        n -= 1
    return n if n >= 2 else None


def ordinal(n):
    if 10 <= n % 100 <= 20:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n:,}{suffix}"


# ---- special properties -----------------------------------------------
def _is_square(n):
    return n >= 0 and math.isqrt(n) ** 2 == n


def _cube_root(n):
    root = round(n ** (1 / 3))
    for r in (root - 1, root, root + 1):
        if r ** 3 == n:
            return r
    return None


def _factorial_of(n):
    k, f = 1, 1
    while f < n:
        k += 1
        f *= k
    return k if f == n else None


def properties(n, factors):
    """Short descriptions of what makes n special."""
    found = ["even" if n % 2 == 0 else "odd"]
    if n >= 2 and sum(divisors(factors)) == 2 * n:
        found.append("perfect number (equals the sum of its other divisors)")
    if n > 1 and _is_square(n):
        found.append(f"square ({math.isqrt(n)}^2)")
    root = _cube_root(n)
    if n > 1 and root is not None:
        found.append(f"cube ({root}^3)")
    if n > 2 and n & (n - 1) == 0:
        found.append(f"power of 2 (2^{n.bit_length() - 1})")
    if n > 1 and (_is_square(5 * n * n + 4) or _is_square(5 * n * n - 4)):
        found.append("Fibonacci number")
    if n > 1 and _is_square(8 * n + 1):
        k = (math.isqrt(8 * n + 1) - 1) // 2
        found.append(f"triangular (1 + 2 + ... + {k})")
    fact = _factorial_of(n) if n > 2 else None
    if fact:
        found.append(f"factorial ({fact}!)")
    digits = str(n)
    if len(digits) > 1 and digits == digits[::-1]:
        found.append("palindrome")
    if len(digits) > 1 and sum(int(d) ** len(digits) for d in digits) == n:
        found.append(f"Armstrong number (the sum of its digits to the power {len(digits)})")
    if n > 9 and n % sum(int(d) for d in digits) == 0:
        found.append("Harshad number (divisible by the sum of its digits)")
    return found


def _factor_text(factors):
    return " * ".join(f"{p}^{e}" if e > 1 else str(p) for p, e in factors.items())


def about(value):
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    if not isinstance(value, int) or not 0 <= value < LIMIT:
        raise CalcError("'about' works on whole numbers from 0 up to 10^18")
    n = value
    rows = []

    if n < 2:
        rows.append(("prime", "no (primes start at 2)"))
    elif is_prime(n):
        index = prime_index(n)
        text = f"yes, the {ordinal(index)} prime" if index else "yes"
        twins = [str(t) for t in (n - 2, n + 2) if is_prime(t)]
        if twins:
            text += f"; twin prime with {' and '.join(twins)}"
        if (n + 1) & n == 0:
            text += f"; Mersenne prime (2^{(n + 1).bit_length() - 1} - 1)"
        rows.append(("prime", text))
    else:
        below = previous_prime(n)
        nearest = f"{below} and {next_prime(n)}" if below else str(next_prime(n))
        rows.append(("prime", f"no; nearest primes {nearest}"))

    factors = factorize(n) if n >= 2 else {}
    if n >= 2:
        rows.append(("factors", _factor_text(factors)))
        count = math.prod(e + 1 for e in factors.values())
        if count <= MAX_DIVISORS_SHOWN:
            divs = divisors(factors)
            listed = ", ".join(map(str, divs))
            rows.append(("divisors", f"{listed}  ({count} of them, sum {sum(divs)})"))
        else:
            rows.append(("divisors", f"{count:,} of them"))

    rows.append(("special", ", ".join(properties(n, factors)) if n else "zero"))
    rows.append(("bases", f"{bin(n)}  {oct(n)}  {hex(n).upper().replace('0X', '0x')}"))
    if 1 <= n <= 3999:
        rows.append(("roman", to_roman(n)))
    rows.append(("words", international(n)))

    width = max(len(label) for label, _ in rows)
    return "\n".join([f"{n:,}"] + [f"  {label:<{width}}  {text}" for label, text in rows])
