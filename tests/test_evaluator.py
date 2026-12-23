import math
import unittest

from calculator.errors import CalcError
from calculator.evaluator import Calculator, format_number


class EvaluatorTest(unittest.TestCase):
    def setUp(self):
        self.calc = Calculator()

    def ev(self, text):
        return self.calc.evaluate(text)

    def test_basic_arithmetic(self):
        self.assertEqual(self.ev("2 + 3"), 5)
        self.assertEqual(self.ev("10 - 4 - 3"), 3)
        self.assertEqual(self.ev("2 * 3 + 4"), 10)
        self.assertEqual(self.ev("2 + 3 * 4"), 14)
        self.assertEqual(self.ev("(2 + 3) * 4"), 20)

    def test_division(self):
        self.assertEqual(self.ev("6 / 3"), 2)
        self.assertIsInstance(self.ev("6 / 3"), int)
        self.assertEqual(self.ev("7 / 2"), 3.5)
        self.assertEqual(self.ev("7 // 2"), 3)
        self.assertEqual(self.ev("7 % 3"), 1)

    def test_division_by_zero(self):
        for expr in ("1 / 0", "1 // 0", "5 % 0", "1 / (2 - 2)"):
            with self.subTest(expr=expr), self.assertRaises(CalcError):
                self.ev(expr)

    def test_power_precedence_and_associativity(self):
        self.assertEqual(self.ev("2 ^ 10"), 1024)
        self.assertEqual(self.ev("2 ** 3"), 8)
        self.assertEqual(self.ev("2 ^ 3 ^ 2"), 512)  # right-associative
        self.assertEqual(self.ev("-2 ^ 2"), -4)  # unary minus binds looser than ^
        self.assertEqual(self.ev("(-2) ^ 2"), 4)
        self.assertEqual(self.ev("2 ^ -1"), 0.5)

    def test_unary(self):
        self.assertEqual(self.ev("-5"), -5)
        self.assertEqual(self.ev("--5"), 5)
        self.assertEqual(self.ev("+5"), 5)
        self.assertEqual(self.ev("3 - -2"), 5)

    def test_factorial(self):
        self.assertEqual(self.ev("5!"), 120)
        self.assertEqual(self.ev("0!"), 1)
        self.assertEqual(self.ev("3!!"), 720)
        self.assertEqual(self.ev("fact(4)"), 24)
        with self.assertRaises(CalcError):
            self.ev("(-1)!")
        with self.assertRaises(CalcError):
            self.ev("2.5!")

    def test_number_formats(self):
        self.assertEqual(self.ev("0xFF"), 255)
        self.assertEqual(self.ev("0b1010"), 10)
        self.assertEqual(self.ev("0o17"), 15)
        self.assertEqual(self.ev("1_000_000"), 1000000)
        self.assertEqual(self.ev("1.5e3"), 1500.0)
        self.assertEqual(self.ev(".5 * 2"), 1.0)

    def test_constants_and_functions(self):
        self.assertAlmostEqual(self.ev("pi"), math.pi)
        self.assertEqual(self.ev("sqrt(16)"), 4)
        self.assertAlmostEqual(self.ev("cbrt(-27)"), -3)
        self.assertEqual(self.ev("abs(-3)"), 3)
        self.assertEqual(self.ev("round(2.567, 2)"), 2.57)
        self.assertEqual(self.ev("round(2.5)"), 2)  # banker's rounding, as in Python
        self.assertEqual(self.ev("log(1000)"), 3)
        self.assertEqual(self.ev("log(8, 2)"), 3)
        self.assertAlmostEqual(self.ev("ln(e)"), 1)
        self.assertEqual(self.ev("max(3, 9, 2)"), 9)
        self.assertEqual(self.ev("gcd(12, 18)"), 6)
        self.assertEqual(self.ev("lcm(4, 6)"), 12)

    def test_trig_angle_modes(self):
        self.assertAlmostEqual(self.ev("sin(pi / 2)"), 1)
        self.calc.angle_mode = "deg"
        self.assertAlmostEqual(self.ev("sin(90)"), 1)
        self.assertAlmostEqual(self.ev("cos(60)"), 0.5)
        self.assertAlmostEqual(self.ev("atan(1)"), 45)

    def test_variables_and_ans(self):
        self.assertEqual(self.ev("x = 5"), 5)
        self.assertEqual(self.ev("x * 2"), 10)
        self.assertEqual(self.ev("ans + 1"), 11)
        self.ev("y = x ^ 2")
        self.assertEqual(self.calc.variables["y"], 25)

    def test_reserved_names(self):
        for expr in ("pi = 3", "sqrt = 2", "ans = 1"):
            with self.subTest(expr=expr), self.assertRaises(CalcError):
                self.ev(expr)

    def test_errors_have_positions(self):
        with self.assertRaises(CalcError) as ctx:
            self.ev("2 + foo")
        self.assertEqual(ctx.exception.pos, 4)
        with self.assertRaises(CalcError) as ctx:
            self.ev("(1 + 2")
        self.assertIn("expected ')'", ctx.exception.message)

    def test_syntax_errors(self):
        for expr in ("", "2 +", "* 3", "2 3", "sqrt", "sqrt(1, 2)", "nope(1)", "2 $ 3", "0xZZ"):
            with self.subTest(expr=expr), self.assertRaises(CalcError):
                self.ev(expr)

    def test_domain_errors(self):
        for expr in ("sqrt(-1)", "ln(0)", "asin(2)", "(-8) ^ 0.5", "0 ^ -1"):
            with self.subTest(expr=expr), self.assertRaises(CalcError):
                self.ev(expr)

    def test_huge_results_are_refused(self):
        for expr in ("9 ^ 9 ^ 9", "10.0 ^ 400", "2000!"):
            with self.subTest(expr=expr), self.assertRaises(CalcError):
                self.ev(expr)
        self.assertEqual(self.ev("2 ^ 100"), 2 ** 100)  # big but fine

    def test_format_number(self):
        self.assertEqual(format_number(5), "5")
        self.assertEqual(format_number(5.0), "5")
        self.assertEqual(format_number(0.1 + 0.2), "0.3")
        self.assertEqual(format_number(1 / 3), "0.333333333333")
        self.assertEqual(format_number(1e20), "1e+20")
        self.assertEqual(format_number(float("inf")), "inf")


if __name__ == "__main__":
    unittest.main()
