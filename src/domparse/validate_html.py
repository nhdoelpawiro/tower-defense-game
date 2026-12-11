"""Warnings for HTML that domparse parses but can't show or act on."""
from __future__ import annotations

from .diagnostics import warn

# Elements whose end tag may be left out (browsers close them implicitly).
OPTIONAL_END = frozenset(
    "html head body p li dt dd option optgroup tr td th thead tbody tfoot "
    "colgroup caption rt rp".split()
)

# Content domparse doesn't draw (the UA sheet hides the containers).
NOT_DRAWN = {
    "svg": "inline SVG is not drawn, use a pygame image instead",
    "canvas": "<canvas> is not drawn",
    "video": "<video> is not played or drawn",
    "audio": "<audio> is not played",
    "iframe": "<iframe> is not loaded",
    "object": "<object> is not loaded",
    "embed": "<embed> is not loaded",
    "picture": "<picture> is not supported, use a plain <img>",
    "input": "form fields don't work, <input> is an empty box",
    "select": "form fields don't work, <select> is not interactive",
    "textarea": "form fields don't work, <textarea> is not interactive",
    "script": "scripts are not run: use onclick=\"name\" with a Python handler",
}

KNOWN_TAGS = frozenset("""
a abbr address area article aside audio b base bdi bdo blockquote body br
button canvas caption cite code col colgroup data datalist dd del details dfn
dialog div dl dt em embed fieldset figcaption figure footer form h1 h2 h3 h4
h5 h6 head header hgroup hr html i iframe img input ins kbd label legend li
link main map mark menu meta meter nav noscript object ol optgroup option
output p param picture pre progress q rp rt ruby s samp script search section
select slot small source span strong style sub summary sup svg table tbody td
template textarea tfoot th thead time title tr track u ul var video wbr
""".split())


def where(line: int | None) -> str:
    return f" (line {line})" if line else ""


def check_start_tag(tag: str, attrs: dict[str, str], line: int | None) -> None:
    """Warn about an element domparse won't render or whose attributes do nothing."""
    if tag == "img" and not attrs.get("src"):
        warn(f"<img>{where(line)} has no src")
    if tag in NOT_DRAWN:
        warn(f"<{tag}>{where(line)}: {NOT_DRAWN[tag]}")
    elif tag not in KNOWN_TAGS and "-" not in tag:
        warn(f"unknown tag <{tag}>{where(line)}, drawn like a <span> — is it a typo?")
    for name in attrs:
        if name.startswith("on") and name != "onclick":
            warn(f"<{tag} {name}=...>{where(line)}: only onclick is supported, "
                 f"`{name}` is ignored")


def check_end_tag(tag: str, open_tags: list[tuple[str, int | None]], line: int | None) -> None:
    """`open_tags` are the elements (innermost last) that this end tag closes."""
    if not open_tags:
        warn(f"</{tag}>{where(line)} has no matching <{tag}>, ignored")
        return
    for inner, inner_line in open_tags[1:]:
        if inner not in OPTIONAL_END:
            warn(f"<{inner}>{where(inner_line)} is never closed, "
                 f"</{tag}>{where(line)} closes it")


def check_unclosed_at_end(open_tags: list[tuple[str, int | None]]) -> None:
    for tag, line in open_tags:
        if tag not in OPTIONAL_END:
            warn(f"<{tag}>{where(line)} is never closed before the end of the file")

