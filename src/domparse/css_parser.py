"""Parse CSS text into rules and declarations."""
from __future__ import annotations

import re
from dataclasses import dataclass

from .diagnostics import DomParseError, short, warn
from .selectors import Selector, parse_selector_list
from .shorthands import expand
from .validate_css import check_at_rule, check_declaration, check_shorthand

_COMMENT = re.compile(r"/\*.*?\*/", re.S)
_IMPORTANT = re.compile(r"!\s*important\s*$", re.I)


@dataclass(frozen=True)
class Declaration:
    name: str
    value: str
    important: bool = False
    context: str = ""  # where it came from (selector or element), for messages

    @property
    def deferred(self) -> bool:
        """Custom properties and var() values are expanded per element, once
        the element's variables are known (see variables.py and cascade.py)."""
        return self.name.startswith("--") or "var(" in self.value.lower()


@dataclass
class Rule:
    selectors: list[Selector]
    declarations: list[Declaration]


def split_top_level(text: str, sep: str) -> list[str]:
    """Split on `sep`, ignoring separators inside quotes or brackets."""
    parts, depth, quote, start = [], 0, None, 0
    for i, ch in enumerate(text):
        if quote:
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch in "([":
            depth += 1
        elif ch in ")]":
            depth = max(0, depth - 1)
        elif ch == sep and depth == 0:
            parts.append(text[start:i])
            start = i + 1
    parts.append(text[start:])
    return parts


def parse_declarations(
    text: str, context: str = "style attribute", check: bool = True
) -> list[Declaration]:
    """Parse `a: b; c: d !important` (a rule body or a style attribute).

    With `check`, declarations domparse can't use are reported (see
    validate_css) and dropped; `context` says where they came from.
    """
    out: list[Declaration] = []
    for chunk in split_top_level(_COMMENT.sub("", text), ";"):
        if not chunk.strip():
            continue
        name, colon, value = chunk.partition(":")
        name, value = name.strip(), value.strip()
        if not name.startswith("--"):  # custom property names are case-sensitive
            name = name.lower()
        if not colon or not name or not value:
            if check:
                problem = "missing `:`" if not colon else "missing property name or value"
                warn(f"not a declaration ({problem}), ignored: `{short(chunk)}`  (in {short(context)})")
            continue
        important = False
        m = _IMPORTANT.search(value)
        if m:
            important, value = True, value[: m.start()].strip()
        decl = Declaration(name, value, important, context)
        out.extend([decl] if decl.deferred else expand_declaration(decl, check))
    return out


def expand_declaration(decl: Declaration, check: bool = True) -> list[Declaration]:
    """Shorthand -> longhands; with `check`, drop (and report) what domparse can't use."""
    if check and not check_shorthand(decl.name, decl.value, decl.context):
        return []
    return [
        Declaration(n, v, decl.important, decl.context)
        for n, v in expand(decl.name, decl.value)
        if not check or check_declaration(n, v, decl.context)
    ]


def _matching_brace(css: str, open_idx: int) -> int:
    depth, quote = 0, None
    for i in range(open_idx, len(css)):
        ch = css[i]
        if quote:
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return i
    return len(css)


def _check_between(text: str) -> None:
    """Text between rules may only hold `@statement;`s; a `}` there is stray."""
    if "}" in text:
        raise DomParseError(f"CSS has a `}}` without a matching `{{` near: `{short(text)}`")


def parse_stylesheet(css: str, check: bool = True) -> list[Rule]:
    """Parse a stylesheet. At-rules (@media, @keyframes, ...) and rules with
    unsupported selectors are skipped, with a DomParseWarning when `check`.

    Raises DomParseError for a `{` that is never closed or a stray `}`.
    """
    css = _COMMENT.sub("", css)
    rules: list[Rule] = []
    pos = 0
    while True:
        brace = css.find("{", pos)
        if brace == -1:
            if check:
                _check_between(css[pos:])
            break
        end = _matching_brace(css, brace)
        # drop statement at-rules like `@import "x.css";` before the selector
        prelude = split_top_level(css[pos:brace], ";")[-1].strip()
        if check:
            _check_between(css[pos:brace])
            if end == len(css):
                raise DomParseError(
                    f"CSS block is never closed (missing `}}`): `{short(prelude)} {{ ...`"
                )
        body = css[brace + 1 : end]
        pos = end + 1
        if not prelude or prelude.startswith("@"):
            if check and prelude:
                check_at_rule(prelude)
            continue
        try:
            selectors = parse_selector_list(prelude)
        except ValueError as exc:
            if check:
                warn(f"{exc}, rule skipped: `{short(prelude)} {{ ... }}`")
            continue
        rules.append(Rule(selectors, parse_declarations(body, prelude, check)))
    return rules
