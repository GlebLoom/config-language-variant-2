from pathlib import Path

from lark import Lark, LarkError
from lark.exceptions import VisitError

from src.errors import ConfigError
from src.evaluator import Evaluator

GRAMMAR_PATH = Path(__file__).parent / "grammar.lark"


def make_parser():
    grammar = GRAMMAR_PATH.read_text(encoding="utf-8")
    return Lark(grammar, parser="lalr", maybe_placeholders=False)


_parser = make_parser()


def parse_config(text):
    try:
        tree = _parser.parse(text)
    except LarkError as exc:
        raise ConfigError(f"Синтаксическая ошибка: {exc}") from exc
    try:
        return Evaluator().transform(tree)
    except VisitError as exc:
        err = exc.orig_exc
        if isinstance(err, ConfigError):
            raise err from exc
        raise ConfigError(str(err)) from exc
