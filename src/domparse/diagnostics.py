"""Warnings and errors for input domparse can't handle.

- DomParseError (raised): the input is broken and the result would be
  garbage, e.g. a CSS block that is never closed, or an onclick that
  names no registered handler.
- DomParseWarning (warnings module): valid HTML/CSS that domparse does not
  support and skips, e.g. `display: grid`, `:hover`, `var()`, `<svg>`.
  Each distinct message is printed once per run.

Make every warning an error while writing a page:

    domparse.parse_file("ui/title.html", strict=True)

or silence them:

    warnings.simplefilter("ignore", domparse.DomParseWarning)
"""
from __future__ import annotations

import contextlib
import warnings
from typing import Iterator


class DomParseWarning(UserWarning):
    """Valid input that domparse ignores or only partly supports."""


class DomParseError(ValueError):
    """Input so broken that domparse can't produce a sensible result."""


_default_format = warnings.formatwarning


def _format(message, category, filename, lineno, line=None) -> str:
    """Show DomParseWarnings as one plain line: where in domparse's own code
    the problem was noticed is no use to someone fixing their HTML/CSS."""
    if issubclass(category, DomParseWarning):
        return f"{message}\n"
    return _default_format(message, category, filename, lineno, line)


warnings.formatwarning = _format  # other warning categories print as before


def warn(message: str) -> None:
    # stacklevel=2 points at the domparse function that found the problem
    warnings.warn(f"domparse: {message}", DomParseWarning, stacklevel=2)


@contextlib.contextmanager
def strict_mode(strict: bool) -> Iterator[None]:
    """Turn DomParseWarnings into raised exceptions inside the block."""
    if not strict:
        yield
        return
    with warnings.catch_warnings():
        warnings.simplefilter("error", DomParseWarning)
        yield


def short(text: str, limit: int = 60) -> str:
    """Collapse whitespace and cut long CSS/HTML snippets for messages."""
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1] + "…"
