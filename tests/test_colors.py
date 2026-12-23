import io
import os
import re
import unittest
from unittest import mock

from calculator import colors
from calculator.session import Session

ANSI = re.compile(r"\033\[[0-9;]*m")


class ColorTest(unittest.TestCase):
    def setUp(self):
        self.s = Session()

    def paint(self, line):
        return colors.colorize(line, self.s.handle(line))

    def test_colour_never_changes_the_text(self):
        for line in ("2 + 3", "x = 4", "solve x^2 = 2", "explain 2 + 3 * 4", "help",
                     "plot sin(x), cos(x)", "exact 22/7", "words 1234567", "history",
                     "convert 5 km to mi", "f(t) = t^2", "vars", "units", "about 28",
                     "next 1, 4, 9, 16", "stats 1, 2, 3", "emi 100000 at 9% for 2 years",
                     "sip 1000 at 10% for 3 years", "18% of 50", "age 2000-01-01"):
            with self.subTest(line=line):
                plain = self.s.handle(line)
                self.assertEqual(ANSI.sub("", colors.colorize(line, plain)), plain)

    def test_results_are_green_and_errors_red(self):
        self.assertEqual(self.paint("2 + 3"), colors.RESULT + "5" + colors.RESET)
        self.assertIn(colors.RESULT + "12", self.paint("x = 12"))
        self.assertIn(colors.HINT, self.paint("solve x^2 = 2"))
        self.assertIn(colors.ERROR + "Error:", colors.error("  ^\nError: oops"))

    def test_plot_series_have_their_own_colours(self):
        drawing = self.paint("plot sin(x), cos(x) from -pi to pi")
        self.assertIn(colors.SERIES["*"] + "*", drawing)
        self.assertIn(colors.SERIES["o"] + "o", drawing)

    def test_colour_is_off_for_pipes_and_no_color(self):
        self.assertFalse(colors.supports_color(io.StringIO()))
        with mock.patch.dict(os.environ, {"NO_COLOR": "1"}):
            fake_tty = mock.Mock(isatty=lambda: True)
            self.assertFalse(colors.supports_color(fake_tty))


if __name__ == "__main__":
    unittest.main()
