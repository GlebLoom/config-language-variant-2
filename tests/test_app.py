import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from src.errors import ConfigError
from src.main import main, parse_args
from src.parser import parse_config

ROOT = Path(__file__).resolve().parent.parent


class ParserTests(unittest.TestCase):
    def test_numbers(self):
        self.assertEqual(parse_config("12.5"), 12.5)
        self.assertEqual(parse_config("-3.0"), -3.0)
        self.assertEqual(parse_config("+0.25"), 0.25)
        with self.assertRaises(ConfigError):
            parse_config("5")

    def test_array(self):
        self.assertEqual(parse_config("{1.0, 2.5, -3.0}"), [1.0, 2.5, -3.0])
        self.assertEqual(parse_config("{}"), [])
        self.assertEqual(parse_config("{1.0, {2.0}}"), [1.0, [2.0]])

    def test_dict(self):
        text = "([price : 10.5, extra : ([ok : 1.0])])"
        self.assertEqual(
            parse_config(text),
            {"price": 10.5, "extra": {"ok": 1.0}},
        )

    def test_comment(self):
        text = """
=begin
многострочный
комментарий
=cut
4.0
"""
        self.assertEqual(parse_config(text), 4.0)

    def test_def(self):
        text = """
(def width 10.0);
(def height 2.5);
([w : width, h : height])
"""
        self.assertEqual(parse_config(text), {"w": 10.0, "h": 2.5})

    def test_expr(self):
        text = """
(def a 10.0);
(def b 2.0);
!(a + b * 3.0 - 1)
"""
        self.assertEqual(parse_config(text), 15.0)
        text = """
(def x 3.0);
!((x + 1.0) * 2.0)
"""
        self.assertEqual(parse_config(text), 8.0)

    def test_sort(self):
        self.assertEqual(
            parse_config("!(sort({3.0, 1.0, 2.0}))"),
            [1.0, 2.0, 3.0],
        )
        text = """
(def nums {9.0, 1.5, 4.0});
!(sort(nums))
"""
        self.assertEqual(parse_config(text), [1.5, 4.0, 9.0])

    def test_errors(self):
        with self.assertRaises(ConfigError):
            parse_config("!(foo + 1.0)")
        with self.assertRaises(ConfigError):
            parse_config("(def a 1.0);\n(def a 2.0);\na")
        with self.assertRaises(ConfigError):
            parse_config("([ 1.0 ])")
        with self.assertRaises(ConfigError):
            parse_config("!({1.0} + 2.0)")
        with self.assertRaises(ConfigError):
            parse_config("!(sort(1.0))")


class ExampleTests(unittest.TestCase):
    def test_game(self):
        text = (ROOT / "examples/game.conf").read_text(encoding="utf-8")
        game = parse_config(text)
        self.assertEqual(game["hero"]["power"], 137.5)
        self.assertEqual(game["levels"], [1, 2, 3, 5])
        self.assertEqual(game["spawn"][1], [8, 3.5])


class CliTests(unittest.TestCase):
    def test_args(self):
        ns = parse_args(["-i", "a.conf", "-o", "b.json"])
        self.assertEqual(ns.input, "a.conf")
        self.assertEqual(ns.output, "b.json")

    def test_run_example(self):
        src = str(ROOT / "examples" / "shop.conf")
        with tempfile.TemporaryDirectory() as directory:
            dst = Path(directory) / "shop.json"
            self.assertEqual(main(["-i", src, "-o", str(dst)]), 0)
            shop = json.loads(dst.read_text(encoding="utf-8"))
            self.assertEqual(shop["sortedPrices"], [48.0, 90.0])
            self.assertEqual(shop["catalog"][0], {"id": 1, "price": 48, "sale": 43.2})
            self.assertEqual(shop["catalog"][1]["sale"], 81)

    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as directory:
            src = Path(directory) / "missing.conf"
            dst = Path(directory) / "out.json"
            with contextlib.redirect_stderr(io.StringIO()) as errors:
                code = main(["-i", str(src), "-o", str(dst)])
            self.assertEqual(code, 1)
            self.assertIn(str(src), errors.getvalue())
            self.assertFalse(dst.exists())
