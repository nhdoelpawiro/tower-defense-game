"""Evaluate CSS math functions: calc(), min(), max(), clamp() and round().

    evaluate("min(100% - 72px, 1440px)", resolve)  ->  float | None

`resolve(token)` turns one length token such as "72px", "6vw" or "50%" into
pixels (or None if it can't, e.g. a % with no reference size). Plain numbers
are kept as numbers so `calc(2 * 8px)` and `calc(100% / 3)` work.

round(<strategy>, value, step) snaps to a multiple of step; the strategy is
nearest (the default), up, down or to-zero: round(down, 80%, 32px).
"""
from __future__ import annotations

import re
import math
from typing import Callable

_TOKEN = re.compile(
    r"\s*(?:(?P<num>(?:\d+\.?\d*|\.\d+)(?:[a-z%]+)?)|(?P<func>calc|min|max|clamp|round)\("
    r"|(?P<ident>nearest|up|down|to-zero)\b|(?P<op>[-+*/(),]))",
    re.I,
)
FUNCTIONS = ("calc", "min", "max", "clamp", "round")
_ROUNDING = {
    "nearest": lambda q: math.floor(q + 0.5),
    "up": math.ceil,
    "down": math.floor,
    "to-zero": math.trunc,
}


class _Unresolvable(Exception):
    """A length in the expression can't be turned into pixels."""


def _tokenize(text: str) -> list[tuple[str, str]] | None:
    tokens, pos, text = [], 0, text.strip()
    while pos < len(text):
        m = _TOKEN.match(text, pos)
        if not m or m.end() == pos:
            return None
        kind = m.lastgroup
        tokens.append((kind, m.group(kind).lower()))
        pos = m.end()
    return tokens


class _Parser:
    def __init__(self, tokens, resolve: Callable[[str], float | None]) -> None:
        self.tokens, self.i, self.resolve = tokens, 0, resolve

    def peek(self) -> tuple[str, str] | None:
        return self.tokens[self.i] if self.i < len(self.tokens) else None

    def take(self, value: str | None = None) -> tuple[str, str]:
        tok = self.peek()
        if tok is None or (value is not None and tok[1] != value):
            raise SyntaxError(f"expected {value!r}")
        self.i += 1
        return tok

    def expr(self) -> float:
        value = self.term()
        while self.peek() and self.peek()[1] in "+-":
            op = self.take()[1]
            rhs = self.term()
            value = value + rhs if op == "+" else value - rhs
        return value

    def term(self) -> float:
        value = self.factor()
        while self.peek() and self.peek()[1] in "*/":
            op = self.take()[1]
            rhs = self.factor()
            if op == "/" and rhs == 0:
                raise SyntaxError("division by zero")
            value = value * rhs if op == "*" else value / rhs
        return value

    def factor(self) -> float:
        kind, value = self.take()
        if value == "-":
            return -self.factor()
        if value == "(":
            inner = self.expr()
            self.take(")")
            return inner
        if kind == "func":
            strategy = "nearest"
            nxt = self.peek()
            if value == "round" and nxt is not None and nxt[0] == "ident":
                strategy = self.take()[1]
                self.take(",")
            args = [self.expr()]
            while self.peek() and self.peek()[1] == ",":
                self.take()
                args.append(self.expr())
            self.take(")")
            return _apply(value, args, strategy)
        if kind == "num":
            if re.fullmatch(r"[\d.]+", value):
                return float(value)  # unitless number
            px = self.resolve(value)
            if px is None:
                raise _Unresolvable(value)
            return px
        raise SyntaxError(f"unexpected {value!r}")


def _apply(func: str, args: list[float], strategy: str = "nearest") -> float:
    if func == "calc" and len(args) == 1:
        return args[0]
    if func == "min":
        return min(args)
    if func == "max":
        return max(args)
    if func == "clamp" and len(args) == 3:
        return max(args[0], min(args[1], args[2]))
    if func == "round" and len(args) == 2:
        value, step = args
        return value if step == 0 else _ROUNDING[strategy](value / step) * step
    raise SyntaxError(f"wrong number of arguments for {func}()")


def evaluate(text: str, resolve: Callable[[str], float | None]) -> float | None:
    """Pixels for a math expression, or None if it is invalid or unresolvable."""
    tokens = _tokenize(text)
    if not tokens or tokens[0][0] != "func":
        return None
    parser = _Parser(tokens, resolve)
    try:
        value = parser.expr()
    except (SyntaxError, _Unresolvable):
        return None
    return value if parser.peek() is None else None


_UNIT = re.compile(r"[\d.]+(px|%|em|rem|vw|vh|vmin|vmax|pt)")


def is_valid(text: str) -> bool:
    """True if `text` is a well-formed math expression with known units."""
    return evaluate(text, lambda tok: 1.0 if _UNIT.fullmatch(tok) else None) is not None
