"""Colors and text attributes."""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass, replace

NAMED = {
    "black": (0, 0, 0), "red": (205, 49, 49), "green": (13, 188, 121),
    "yellow": (229, 229, 16), "blue": (36, 114, 200), "magenta": (188, 63, 188),
    "cyan": (17, 168, 205), "white": (229, 229, 229), "gray": (128, 128, 128),
    "orange": (255, 140, 0), "purple": (138, 43, 226), "pink": (255, 105, 180),
}
_BASIC = ["black", "red", "green", "yellow", "blue", "magenta", "cyan", "white"]


def parse_color(color) -> tuple[int, int, int] | None:
    """Accept a name ("cyan"), a hex string ("#ff8800") or an (r, g, b) tuple."""
    if color is None:
        return None
    if isinstance(color, str):
        if color.lower() in NAMED:
            return NAMED[color.lower()]
        digits = color.lstrip("#")
        if color.startswith("#") and len(digits) == 6:
            try:
                return tuple(int(digits[i:i + 2], 16) for i in (0, 2, 4))
            except ValueError:
                pass
    elif (isinstance(color, (tuple, list)) and len(color) == 3
          and all(isinstance(v, int) and 0 <= v <= 255 for v in color)):
        return tuple(color)
    raise ValueError(f"Invalid color: {color!r}")


def detect_color_depth(stream=None) -> int:
    """Return 24, 8 (256 colors), 4 (16 colors) or 0 (no color)."""
    stream = stream or sys.stdout
    if "NO_COLOR" in os.environ or not getattr(stream, "isatty", lambda: False)():
        return 0
    if os.environ.get("COLORTERM", "").lower() in ("truecolor", "24bit"):
        return 24
    if os.name == "nt":
        return 24
    return 8 if "256color" in os.environ.get("TERM", "") else 4


def color_code(rgb, depth: int, background: bool = False) -> str:
    """The SGR parameters for a color at the given depth."""
    r, g, b = rgb
    if depth >= 24:
        return f"{48 if background else 38};2;{r};{g};{b}"
    if depth >= 8:
        cube = [round(v / 255 * 5) for v in rgb]
        if r == g == b:
            index = 16 if r < 8 else 231 if r > 238 else 232 + (r - 8) // 10
        else:
            index = 16 + 36 * cube[0] + 6 * cube[1] + cube[2]
        return f"{48 if background else 38};5;{index}"
    best = min(range(8), key=lambda i: sum(
        (a - c) ** 2 for a, c in zip(rgb, NAMED[_BASIC[i]])))
    return str((40 if background else 30) + best)


@dataclass(frozen=True)
class Style:
    """How a piece of text looks.

    color / background: name, "#rrggbb" or (r, g, b)
    gradient: (start_color, end_color), blended left to right
    font: a key of `cmdOptions.FONTS`
    """
    color: object = None
    background: object = None
    gradient: tuple | None = None
    font: str = "normal"
    bold: bool = False
    dim: bool = False
    italic: bool = False
    underline: bool = False
    reverse: bool = False

    def __post_init__(self):
        from .fonts import apply_font
        parse_color(self.color)
        parse_color(self.background)
        if self.gradient is not None:
            if len(self.gradient) != 2 or None in self.gradient:
                raise ValueError("gradient needs exactly two colors")
            for color in self.gradient:
                parse_color(color)
        apply_font("", self.font)

    def but(self, **changes) -> "Style":
        """A copy of this style with some fields changed."""
        return replace(self, **changes)

    def apply(self, text: str, depth: int = 24) -> str:
        """Wrap already-laid-out text in escape codes (font is applied earlier)."""
        if not text:
            return ""
        codes = [code for on, code in (
            (self.bold, "1"), (self.dim, "2"), (self.italic, "3"),
            (self.underline, "4"), (self.reverse, "7")) if on]
        if depth and self.background is not None:
            codes.append(color_code(parse_color(self.background), depth, True))
        if depth and self.gradient:
            return self._apply_gradient(text, depth, codes)
        if depth and self.color is not None:
            codes.append(color_code(parse_color(self.color), depth))
        return f"\x1b[{';'.join(codes)}m{text}\x1b[0m" if codes else text

    def _apply_gradient(self, text, depth, codes):
        from .textwidth import clusters
        start, end = (parse_color(c) for c in self.gradient)
        parts = list(clusters(text))
        out = ["\x1b[" + ";".join(codes) + "m"] if codes else []
        for i, part in enumerate(parts):
            t = i / max(len(parts) - 1, 1)
            rgb = tuple(round(a + (b - a) * t) for a, b in zip(start, end))
            out.append(f"\x1b[{color_code(rgb, depth)}m{part}")
        return "".join(out) + "\x1b[0m"
