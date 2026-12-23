import unittest
from datetime import date
from fractions import Fraction

from calculator.errors import CalcError
from calculator.numfacts import factorize, is_prime, prime_index
from calculator.sequences import analyse
from calculator.session import Session

TODAY = date(2026, 12, 23)


class AboutTest(unittest.TestCase):
    def setUp(self):
        self.s = Session()

    def test_perfect_number(self):
        text = self.s.handle("about 28")
        self.assertIn("factors   2^2 * 7", text)
        self.assertIn("perfect number", text)
        self.assertIn("triangular (1 + 2 + ... + 7)", text)
        self.assertIn("XXVIII", text)

    def test_primes(self):
        self.assertIn("yes, the 25th prime", self.s.handle("about 97"))
        self.assertIn("twin prime with 1000000009", self.s.handle("about 1000000007"))
        self.assertIn("Mersenne prime (2^7 - 1)", self.s.handle("about 127"))

    def test_big_number_factors(self):
        self.assertIn("71 * 839 * 1471 * 6857", self.s.handle("about 600851475143"))

    def test_helpers(self):
        self.assertTrue(is_prime(2_147_483_647))
        self.assertFalse(is_prime(561))  # a Carmichael number
        self.assertEqual(factorize(360), {2: 3, 3: 2, 5: 1})
        self.assertEqual(prime_index(2), 1)

    def test_errors(self):
        for line in ("about -5", "about 2.5", "about 10^19"):
            with self.subTest(line=line), self.assertRaises(CalcError):
                self.s.handle(line)


class SequenceTest(unittest.TestCase):
    def check(self, values, pattern, formula, nxt):
        got = analyse([Fraction(v) for v in values])
        self.assertIn(pattern, got[0])
        self.assertEqual(got[1], formula)
        self.assertEqual([str(v) for v in got[2]], nxt)

    def test_patterns(self):
        self.check([5, 8, 11], "add 3", "a(n) = 3n + 2", ["14", "17", "20", "23"])
        self.check([2, 6, 18, 54], "multiply by 3", "a(n) = 2 * 3^(n-1)",
                   ["162", "486", "1458", "4374"])
        self.check([1, 4, 9, 16], "quadratic", "a(n) = n^2", ["25", "36", "49", "64"])
        self.check([1, 3, 6, 10], "quadratic", "a(n) = (n^2 + n)/2", ["15", "21", "28", "36"])
        self.check([1, 8, 27, 64, 125], "cubic", "a(n) = n^3", ["216", "343", "512", "729"])
        self.check([1, 1, 2, 3, 5], "Fibonacci", None, ["8", "13", "21", "34"])
        self.check([2, 3, 5, 7], "prime", None, ["11", "13", "17", "19"])
        self.check([1, 2, 6, 24], "factorials", "a(n) = n!", ["120", "720", "5040", "40320"])
        self.check([1, Fraction(1, 2), Fraction(1, 4)], "multiply by 1/2", "a(n) = (1/2)^(n-1)",
                   ["1/8", "1/16", "1/32", "1/64"])

    def test_no_pattern(self):
        with self.assertRaises(CalcError):
            Session().handle("next 3, 1, 4, 1, 5")
        with self.assertRaises(CalcError):
            Session().handle("next 1, 2")


class StatsTest(unittest.TestCase):
    def test_summary(self):
        text = Session().handle("stats 2, 4, 4, 4, 5, 5, 7, 9")
        self.assertIn("mean       5", text)
        self.assertIn("median     4.5", text)
        self.assertIn("mode       4  (appears 3 times)", text)
        self.assertIn("2 (population)", text)
        self.assertIn("box plot   2 |", text)

    def test_functions(self):
        s = Session()
        self.assertEqual(s.handle("mean(1, 2, 3, 4)"), "2.5")
        self.assertEqual(s.handle("median(5, 1, 3)"), "3")
        self.assertEqual(s.handle("sum(1, 2, 3)"), "6")
        self.assertEqual(s.handle("stdev(2, 4, 4, 4, 5, 5, 7, 9)"), "2.1380899353")


class PercentTest(unittest.TestCase):
    def setUp(self):
        self.s = Session()

    def test_phrases(self):
        self.assertEqual(self.s.handle("18% of 2500"), "18% of 2500 = 450")
        self.assertEqual(self.s.handle("2500 + 18%"), "2500 + 18% = 2950   (18% of 2500 is 450)")
        self.assertEqual(self.s.handle("1000 - 10%"), "1000 - 10% = 900   (10% of 1000 is 100)")
        self.assertEqual(self.s.handle("2950 without 18%"),
                         "2950 without 18% = 2500   (the 18% added was 450)")
        self.assertEqual(self.s.handle("45 is what % of 180"), "45 is 25% of 180")
        self.assertEqual(self.s.handle("change from 80 to 100"), "from 80 to 100 is +25% (increase)")
        self.assertEqual(self.s.handle("ans"), "25")

    def test_modulo_still_works(self):
        self.assertEqual(self.s.handle("7 % 3"), "1")


class MoneyTest(unittest.TestCase):
    def setUp(self):
        self.s = Session()

    def test_emi(self):
        text = self.s.handle("emi 500000 at 8.5% for 5 years")
        self.assertIn("monthly EMI      10,258.27", text)
        self.assertIn("     5        117,613.98         5,485.21             0.00", text)
        self.assertEqual(self.s.handle("round(ans, 2)"), "10258.27")
        self.assertIn("monthly EMI      10,258.27", self.s.handle("emi 500000 at 8.5% for 60 months"))
        self.assertIn("monthly EMI      1,000.00", self.s.handle("emi 12000 at 0% for 1 year"))

    def test_sip_and_compound(self):
        self.assertIn("final value      1,161,695.38", self.s.handle("sip 5000 at 12% for 10 years"))
        text = self.s.handle("compound 100000 at 7% for 10 years")
        self.assertIn("final value      196,715.14", text)
        self.assertIn("doubles in       10.2 years", text)

    def test_errors(self):
        for line in ("emi 500000 for 5 years", "emi -5 at 8% for 5 years",
                     "sip 5000 at 12% for 0 years"):
            with self.subTest(line=line), self.assertRaises(CalcError):
                self.s.handle(line)


class DateTest(unittest.TestCase):
    def setUp(self):
        self.s = Session(today=lambda: TODAY)

    def test_today_and_weekday(self):
        self.assertTrue(self.s.handle("today").startswith("Wednesday 23 December 2026"))
        self.assertEqual(self.s.handle("weekday 2026-12-25"), "25 December 2026 is a Friday")
        self.assertEqual(self.s.handle("weekday 2000-01-01"), "1 January 2000 was a Saturday")

    def test_counting_days(self):
        self.assertEqual(self.s.handle("days until 2027-01-01"), "9 days until Friday 1 January 2027")
        self.assertEqual(self.s.handle("days since 2026-12-20"), "3 days since Sunday 20 December 2026")
        self.assertEqual(self.s.handle("days between 2026-01-01 and 2026-12-31"),
                         "364 days (52 weeks and 0 days)")

    def test_age(self):
        text = self.s.handle("age 2003-05-14")
        self.assertTrue(text.startswith("23 years, 7 months and 9 days old"))
        self.assertIn("8,624 days", text)
        self.assertIn("next birthday in 142 days, on a Friday", text)

    def test_date_arithmetic(self):
        self.assertEqual(self.s.handle("2026-12-23 + 100 days"), "Friday 2 April 2027")
        self.assertEqual(self.s.handle("2026-01-31 + 1 month"), "Saturday 28 February 2026")
        self.assertEqual(self.s.handle("today - 1 week"), "Wednesday 16 December 2026")

    def test_bad_dates(self):
        for line in ("weekday 2026-02-30", "age 2030-01-01", "days until next week"):
            with self.subTest(line=line), self.assertRaises(CalcError):
                self.s.handle(line)


class SuggestionTest(unittest.TestCase):
    def test_did_you_mean(self):
        s = Session()
        for line, hint in (("sinn(2)", "'sin'"), ("pie * 2", "'pi'"), ("slove x^2 = 4", "'solve'")):
            with self.subTest(line=line), self.assertRaises(CalcError) as ctx:
                s.handle(line)
            self.assertIn(f"did you mean {hint}", ctx.exception.message)


if __name__ == "__main__":
    unittest.main()
