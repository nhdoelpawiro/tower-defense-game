"""Parse CSS colors into (r, g, b, a) tuples with 0-255 channels."""
from __future__ import annotations

import colorsys
import re

RGBA = tuple[int, int, int, int]

NAMED: dict[str, tuple[int, int, int]] = {
    "black": (0, 0, 0), "white": (255, 255, 255), "red": (255, 0, 0),
    "green": (0, 128, 0), "lime": (0, 255, 0), "blue": (0, 0, 255),
    "yellow": (255, 255, 0), "cyan": (0, 255, 255), "aqua": (0, 255, 255),
    "magenta": (255, 0, 255), "fuchsia": (255, 0, 255), "gray": (128, 128, 128),
    "grey": (128, 128, 128), "silver": (192, 192, 192), "maroon": (128, 0, 0),
    "olive": (128, 128, 0), "purple": (128, 0, 128), "teal": (0, 128, 128),
    "navy": (0, 0, 128), "orange": (255, 165, 0), "pink": (255, 192, 203),
    "brown": (165, 42, 42), "gold": (255, 215, 0), "indigo": (75, 0, 130),
    "violet": (238, 130, 238), "coral": (255, 127, 80), "salmon": (250, 128, 114),
    "crimson": (220, 20, 60), "tomato": (255, 99, 71), "skyblue": (135, 206, 235),
    "steelblue": (70, 130, 180), "darkgray": (169, 169, 169),
    "darkgrey": (169, 169, 169), "lightgray": (211, 211, 211),
    "lightgrey": (211, 211, 211), "dimgray": (105, 105, 105),
    "darkblue": (0, 0, 139), "darkgreen": (0, 100, 0), "darkred": (139, 0, 0),
    "beige": (245, 245, 220), "khaki": (240, 230, 140), "turquoise": (64, 224, 208),
}
_FUNC = re.compile(r"(rgba?|hsla?)\((.*)\)")


def _clamp(v: float) -> int:
    return max(0, min(255, round(v)))


def _alpha(token: str) -> int:
    if token.endswith("%"):
        return _clamp(float(token[:-1]) / 100 * 255)
    return _clamp(float(token) * 255)


def _hex(digits: str) -> RGBA | None:
    if len(digits) in (3, 4):
        digits = "".join(c * 2 for c in digits)
    if len(digits) == 6:
        digits += "ff"
    if len(digits) != 8:
        return None
    try:
        r, g, b, a = (int(digits[i : i + 2], 16) for i in range(0, 8, 2))
    except ValueError:
        return None
    return r, g, b, a


def _function(kind: str, args: list[str]) -> RGBA | None:
    if len(args) not in (3, 4):
        return None
    a = _alpha(args[3]) if len(args) == 4 else 255
    if kind.startswith("rgb"):
        chans = [
            float(t[:-1]) / 100 * 255 if t.endswith("%") else float(t) for t in args[:3]
        ]
        return _clamp(chans[0]), _clamp(chans[1]), _clamp(chans[2]), a
    h = float(args[0].removesuffix("deg")) / 360 % 1
    s = float(args[1].removesuffix("%")) / 100
    l = float(args[2].removesuffix("%")) / 100
    r, g, b = colorsys.hls_to_rgb(h, l, s)
    return _clamp(r * 255), _clamp(g * 255), _clamp(b * 255), a


def parse_color(value: str | None, current: RGBA | None = None) -> RGBA | None:
    """Return (r, g, b, a) or None if `value` is not a color we understand.

    `current` is what `currentcolor` resolves to.
    """
    if not value:
        return None
    v = value.strip().lower()
    if v == "transparent":
        return 0, 0, 0, 0
    if v == "currentcolor":
        return current
    if v in NAMED:
        return (*NAMED[v], 255)
    if v.startswith("#"):
        return _hex(v[1:])
    m = _FUNC.fullmatch(v)
    if not m:
        return None
    args = [t for t in re.split(r"[\s,/]+", m.group(2).strip()) if t]
    try:
        return _function(m.group(1), args)
    except ValueError:
        return None
