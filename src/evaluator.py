import operator

from lark import Transformer, v_args

from src.errors import ConfigError


class Name:
    """Имя константы до подстановки."""

    def __init__(self, text):
        self.text = text


@v_args(inline=True)
class Evaluator(Transformer):
    """Вычисляет дерево разбора конфигурации."""

    def __init__(self):
        super().__init__()
        self.constants = {}

    def number(self, token):
        return float(token)

    def int_lit(self, token):
        return float(token)

    def NAME(self, token):
        return Name(str(token))

    def pair(self, name, value):
        return name.text, self.resolve(value)

    def array(self, *items):
        return [self.resolve(item) for item in items]

    def dict(self, *pairs):
        result = {}
        for name, value in pairs:
            if name in result:
                raise ConfigError(f"Повтор ключа '{name}' в словаре")
            result[name] = value
        return result

    def def_stmt(self, name, value):
        text = name.text
        if text in self.constants:
            raise ConfigError(f"Константа '{text}' уже объявлена")
        self.constants[text] = self.resolve(value)
        return None

    def add(self, left, right):
        return self._arith(left, right, operator.add)

    def sub(self, left, right):
        return self._arith(left, right, operator.sub)

    def mul(self, left, right):
        return self._arith(left, right, operator.mul)

    def _arith(self, left, right, op):
        a = self.resolve(left)
        b = self.resolve(right)
        if not isinstance(a, float) or not isinstance(b, float):
            raise ConfigError("Арифметика только для чисел")
        return op(a, b)

    def sort_call(self, value):
        items = self.resolve(value)
        if not isinstance(items, list):
            raise ConfigError("sort() принимает только массив")
        return sorted(items, key=self._sort_key)

    def _sort_key(self, item):
        if isinstance(item, float):
            return (0, item)
        return (1, str(item))

    def const_expr(self, value):
        return self.resolve(value)

    def resolve(self, value):
        if isinstance(value, Name):
            if value.text not in self.constants:
                raise ConfigError(f"Неизвестная константа '{value.text}'")
            return self.constants[value.text]
        return value

    def program(self, *items):
        values = [self.resolve(item) for item in items if item is not None]
        if not values:
            raise ConfigError("В файле нет значения конфигурации")
        if len(values) > 1:
            raise ConfigError("В файле должно быть одно значение")
        return values[0]
