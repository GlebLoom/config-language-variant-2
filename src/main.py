import argparse
import json
import sys
from pathlib import Path

from src.errors import ConfigError
from src.parser import parse_config


def parse_args(argv):
    parser = argparse.ArgumentParser(description="Преобразование конфигурации в JSON")
    parser.add_argument(
        "-i", "--input",
        required=True,
        help="путь к файлу с конфигурацией",
    )
    parser.add_argument(
        "-o", "--output",
        required=True,
        help="путь к выходному JSON-файлу",
    )
    return parser.parse_args(argv)


def write_json(path, value):
    text = json.dumps(value, ensure_ascii=False, indent=2)
    Path(path).write_text(text + "\n", encoding="utf-8")


def main(argv=None):
    args = parse_args(argv)
    try:
        text = Path(args.input).read_text(encoding="utf-8")
        value = parse_config(text)
        write_json(args.output, value)
    except (OSError, UnicodeError, ConfigError) as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
