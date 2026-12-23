import io
import unittest
from contextlib import redirect_stderr, redirect_stdout

from calculator.cli import main
from calculator.errors import CalcError
from calculator.session import Session


class SessionTest(unittest.TestCase):
    def setUp(self):
        self.s = Session()

    def test_expression_and_assignment_output(self):
        self.assertEqual(self.s.handle("1 + 1"), "2")
        self.assertEqual(self.s.handle("x = 3 * 4"), "x = 12")
        self.assertEqual(self.s.handle("  "), "")

    def test_base_conversion(self):
        self.assertEqual(self.s.handle("hex 255"), "0xFF")
        self.assertEqual(self.s.handle("bin 10"), "0b1010")
        self.assertEqual(self.s.handle("oct 8"), "0o10")
        self.assertEqual(self.s.handle("dec 0xFF"), "255")
        self.assertEqual(self.s.handle("bin -5"), "-0b101")
        self.assertEqual(self.s.handle("hex 16 * 16"), "0x100")
        with self.assertRaises(CalcError):
            self.s.handle("hex 2.5")

    def test_command_names_can_be_variables(self):
        self.assertEqual(self.s.handle("hex = 5"), "hex = 5")
        self.assertEqual(self.s.handle("hex + 1"), "6")

    def test_unit_conversion(self):
        self.assertEqual(self.s.handle("convert 1 km to m"), "1 km = 1000 m")
        self.assertEqual(self.s.handle("convert 100 C to F"), "100 C = 212 F")
        self.assertEqual(self.s.handle("convert 32 fahrenheit to celsius"), "32 F = 0 C")
        self.assertEqual(self.s.handle("convert 1 GiB in MB"), "1 GiB = 1073.741824 MB")
        self.assertEqual(self.s.handle("convert 2 * 30 min to h"), "60 min = 1 h")
        self.assertEqual(self.s.handle("convert 5km to m"), "5 km = 5000 m")
        self.assertEqual(self.s.handle("convert 36 km/h to m/s"), "36 km/h = 10 m/s")
        result = self.s.handle("convert 1 mi to km")
        self.assertTrue(result.startswith("1 mi = 1.609344"))

    def test_conversion_result_becomes_ans(self):
        self.s.handle("convert 1 km to m")
        self.assertEqual(self.s.handle("ans / 10"), "100")

    def test_unit_errors(self):
        for line in ("convert 5 km to kg", "convert 5 parsecs to m",
                     "convert -300 C to K", "convert 5 km", "convert"):
            with self.subTest(line=line), self.assertRaises(CalcError):
                self.s.handle(line)

    def test_error_position_in_commands_matches_full_line(self):
        with self.assertRaises(CalcError) as ctx:
            self.s.handle("hex 2 + foo")
        self.assertEqual(ctx.exception.pos, 8)

    def test_commands(self):
        self.assertIn("Commands", self.s.handle("help"))
        self.assertIn("length", self.s.handle("units"))
        self.assertIn("No variables", self.s.handle("vars"))
        self.s.handle("a = 1")
        self.assertRegex(self.s.handle("vars"), r"a\s+= 1")
        self.s.handle("clear")
        self.assertIn("No variables", self.s.handle("vars"))
        self.assertEqual(self.s.handle("deg"), "Angle mode: degrees")
        self.assertEqual(self.s.handle("sin(30)"), "0.5")
        self.s.handle("rad")
        self.assertEqual(self.s.handle("mode"), "Angle mode: radians")

    def test_history(self):
        self.assertEqual(self.s.handle("history"), "No calculations yet.")
        self.s.handle("2 + 2")
        self.s.handle("hex 255")
        history = self.s.handle("history")
        self.assertIn("2 + 2  =>  4", history)
        self.assertIn("hex 255  =>  0xFF", history)

    def test_pasted_prompt_is_ignored(self):
        self.assertEqual(self.s.handle("calc> 2 + 3 * 4"), "14")
        self.assertEqual(self.s.handle("calc> calc>hex 255"), "0xFF")
        with self.assertRaises(CalcError) as ctx:
            self.s.handle("calc> 2 + foo")
        self.assertEqual(ctx.exception.pos, 10)  # caret still under 'foo'
        with self.assertRaises(SystemExit):
            self.s.handle("calc> quit")

    def test_quit(self):
        for word in ("quit", "exit", "q"):
            with self.subTest(word=word), self.assertRaises(SystemExit):
                self.s.handle(word)


class CliTest(unittest.TestCase):
    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_one_shot(self):
        self.assertEqual(self.run_cli("2", "+", "3"), (0, "5\n", ""))
        self.assertEqual(self.run_cli("hex 255")[1], "0xFF\n")

    def test_one_shot_error(self):
        code, out, err = self.run_cli("2 +")
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("Error:", err)
        self.assertIn("^", err)

    def test_help_and_version(self):
        self.assertIn("usage", self.run_cli("--help")[1])
        self.assertTrue(self.run_cli("--version")[1].startswith("pycalc "))


if __name__ == "__main__":
    unittest.main()
