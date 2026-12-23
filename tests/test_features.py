import math
import unittest

from calculator.errors import CalcError
from calculator.evaluator import Calculator
from calculator.exact import describe, repeating_decimal
from calculator.session import Session
from calculator.words import from_roman, indian, indian_grouping, international, to_roman


class ImplicitMultiplicationTest(unittest.TestCase):
    def setUp(self):
        self.calc = Calculator()

    def test_number_against_name_or_bracket(self):
        self.calc.evaluate("x = 3")
        self.assertEqual(self.calc.evaluate("2x"), 6)
        self.assertEqual(self.calc.evaluate("2x^2"), 18)  # 2 * (x^2)
        self.assertEqual(self.calc.evaluate("3(x + 1)"), 12)
        self.assertEqual(self.calc.evaluate("(1 + 1)(2 + 3)"), 10)
        self.assertAlmostEqual(self.calc.evaluate("2pi"), 2 * math.pi)
        self.assertEqual(self.calc.evaluate("2e3"), 2000)  # still scientific notation

    def test_needs_no_space(self):
        with self.assertRaises(CalcError):
            self.calc.evaluate("2 x")
        with self.assertRaises(CalcError):
            self.calc.evaluate("2 3")


class UserFunctionTest(unittest.TestCase):
    def setUp(self):
        self.s = Session()

    def test_define_and_call(self):
        self.assertEqual(self.s.handle("f(x) = x^2 + 1"), "defined f(x) = x^2 + 1")
        self.assertEqual(self.s.handle("f(3)"), "10")
        self.s.handle("hyp(a, b) = sqrt(a^2 + b^2)")
        self.assertEqual(self.s.handle("hyp(3, 4)"), "5")
        self.assertEqual(self.s.handle("f(hyp(3, 4))"), "26")
        self.assertIn("f(x) = x^2 + 1", self.s.handle("vars"))

    def test_functions_see_current_variables(self):
        self.s.handle("k = 2")
        self.s.handle("g(x) = k * x")
        self.assertEqual(self.s.handle("g(5)"), "10")
        self.s.handle("k = 10")
        self.assertEqual(self.s.handle("g(5)"), "50")

    def test_bad_definitions(self):
        for line in ("sin(x) = 2", "f() = 2", "f(x, x) = x", "f(pi) = 1",
                     "f(x) = x + nope", "f(x) = f(x)", "f(x) ="):
            with self.subTest(line=line), self.assertRaises(CalcError):
                self.s.handle(line)

    def test_wrong_argument_count_and_mutual_recursion(self):
        self.s.handle("f(x) = x")
        with self.assertRaises(CalcError):
            self.s.handle("f(1, 2)")
        self.s.handle("g(x) = f(x)")
        self.s.handle("f(x) = g(x)")
        with self.assertRaises(CalcError):
            self.s.handle("f(1)")


class SolveTest(unittest.TestCase):
    def setUp(self):
        self.s = Session()

    def test_quadratic(self):
        self.assertEqual(self.s.handle("solve x^2 - 5x + 6 = 0"), "x = 2\nx = 3")

    def test_irrational_roots_show_exact_form(self):
        self.assertEqual(self.s.handle("solve x^2 = 2"),
                         "x = -1.414213562  (= -sqrt(2))\nx = 1.414213562  (= sqrt(2))")

    def test_double_root(self):
        self.assertEqual(self.s.handle("solve (x - 1/3)^2 = 0"), "x = 0.3333333333  (= 1/3)")

    def test_expression_without_equals_means_zero(self):
        self.assertEqual(self.s.handle("solve 2t - 8"), "t = 4")

    def test_poles_are_not_roots(self):
        self.assertEqual(self.s.handle("solve tan(x) = 1 from 0 to 3"), "x = 0.7853981634  (= pi/4)")
        self.assertIn("No real solution", self.s.handle("solve 1/x = 0"))

    def test_many_roots(self):
        result = self.s.handle("solve sin(x) = 0")
        self.assertTrue(result.startswith("637 solutions"))
        self.assertIn("x = 3.141592654  (= pi)", result)

    def test_single_root_becomes_ans(self):
        self.s.handle("solve 2^x = 8")
        self.assertEqual(self.s.handle("ans"), "3")

    def test_errors(self):
        for line in ("solve x + y = 3", "solve 3 = 3", "solve sinn(x) = 0", "solve x = 1 = 2"):
            with self.subTest(line=line), self.assertRaises(CalcError):
                self.s.handle(line)


class CalculusTest(unittest.TestCase):
    def setUp(self):
        self.s = Session()

    def test_derivative(self):
        self.assertEqual(self.s.handle("derive x^3 at 2"), "d/dx [x^3] at x = 2  is  12")
        self.assertTrue(self.s.handle("derive sin(x) at pi/3").endswith("is  0.5"))
        self.s.handle("f(t) = t^2")
        self.assertTrue(self.s.handle("derive f at 5").endswith("is  10"))

    def test_integrals(self):
        cases = {
            "integrate x^2 from 0 to 3": "=  9",
            "integrate sin(x) from 0 to pi": "=  2",
            "integrate x^2 from 3 to 0": "=  -9",
            "integrate 1/sqrt(x) from 0 to 1": "=  2",
            "integrate exp(-x^2) from -inf to inf": "(= sqrt(pi))",
            "integrate 1/(1 + x^2) from -inf to inf": "(= pi)",
        }
        for line, ending in cases.items():
            with self.subTest(line=line):
                self.assertTrue(self.s.handle(line).endswith(ending))

    def test_divergent_integral(self):
        self.assertIn("does not settle", self.s.handle("integrate 1/x from 1 to inf"))
        with self.assertRaises(CalcError):
            self.s.handle("integrate 1/x from -1 to 1")


class ExplainTest(unittest.TestCase):
    def setUp(self):
        self.s = Session()

    def test_order_of_operations(self):
        self.assertEqual(self.s.handle("explain 2 + 3 * (4 - 1)^2").splitlines(), [
            "  2 + 3 * (4 - 1)^2",
            "= 2 + 3 * 3^2         subtract: 4 - 1 = 3",
            "= 2 + 3 * 9           power: 3^2 = 9",
            "= 2 + 27              multiply: 3 * 9 = 27",
            "= 29                  add: 2 + 27 = 29",
        ])
        self.assertEqual(self.s.handle("ans"), "29")

    def test_names_and_user_functions(self):
        self.s.handle("r = 3")
        self.assertIn("values: r = 3", self.s.handle("explain r^2"))
        self.s.handle("f(x) = x^2 - 4")
        lines = self.s.handle("explain f(3) + 1").splitlines()
        self.assertIn("use f(x) = x^2 - 4", lines[1])
        self.assertTrue(lines[-1].startswith("= 6"))

    def test_negative_numbers_get_brackets(self):
        self.assertIn("3 - (-2) = 5", self.s.handle("explain 3 - -2"))


class PlotTest(unittest.TestCase):
    def test_draws_axes_and_curve(self):
        drawing = Session().handle("plot sin(x), cos(x) from -pi to pi")
        lines = drawing.splitlines()
        self.assertIn("* y = sin(x)", lines[0])
        self.assertIn("o y = cos(x)", lines[0])
        self.assertTrue(lines[1].lstrip().startswith("1 |"))
        self.assertTrue(lines[-3].lstrip().startswith("-1 |"))
        self.assertIn("+", drawing)
        self.assertGreater(drawing.count("*"), 60)

    def test_errors(self):
        s = Session()
        with self.assertRaises(CalcError):
            s.handle("plot sqrt(x) from -5 to -1")  # no real values
        with self.assertRaises(CalcError):
            s.handle("plot x + y")


class ExactTest(unittest.TestCase):
    def test_forms(self):
        cases = {
            0.75: "0.75 = 3/4",
            1 / 7: "0.142857142857 = 1/7 = 0.(142857)",
            22 / 7: "3.14285714286 = 22/7 = 3 1/7 = 3.(142857)",
            math.sqrt(2) / 2: "0.707106781187 = sqrt(2)/2",
            math.pi / 3: "1.0471975512 = pi/3",
            -3 * math.pi / 4: "-2.35619449019 = -3pi/4",
            (1 + math.sqrt(5)) / 2: "1.61803398875 = (1 + sqrt(5))/2",
            math.sqrt(math.pi): "1.77245385091 = sqrt(pi)",
        }
        for value, text in cases.items():
            with self.subTest(value=value):
                self.assertEqual(describe(value), text)
        self.assertIn("no simple exact form", describe(1.23456789123))

    def test_repeating_decimal(self):
        from fractions import Fraction
        self.assertEqual(repeating_decimal(Fraction(1, 6)), "0.1(6)")
        self.assertIsNone(repeating_decimal(Fraction(1, 4)))


class WordsTest(unittest.TestCase):
    def test_international_and_indian(self):
        self.assertEqual(international(1234567),
                         "one million two hundred thirty-four thousand five hundred sixty-seven")
        self.assertEqual(indian(1234567),
                         "twelve lakh thirty-four thousand five hundred sixty-seven")
        self.assertEqual(indian(150000000), "fifteen crore")
        self.assertEqual(indian_grouping(1234567), "12,34,567")
        self.assertEqual(indian_grouping(999), "999")

    def test_command(self):
        s = Session()
        self.assertEqual(s.handle("words 42"), "forty-two")
        self.assertEqual(s.handle("words -12.5"), "minus twelve point five")
        self.assertIn("Indian (12,34,567)", s.handle("words 1234567"))

    def test_roman(self):
        self.assertEqual(to_roman(2024), "MMXXIV")
        self.assertEqual(to_roman(3999), "MMMCMXCIX")
        self.assertEqual(from_roman("mcmxciv"), 1994)
        self.assertIsNone(from_roman("IIII"))
        s = Session()
        self.assertEqual(s.handle("roman 2024"), "2024 = MMXXIV")
        self.assertEqual(s.handle("roman MMXXIV"), "MMXXIV = 2024")
        with self.assertRaises(CalcError):
            s.handle("roman 0")


if __name__ == "__main__":
    unittest.main()
