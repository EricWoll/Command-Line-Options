"""Things you can put above a menu: styled text and images."""
from __future__ import annotations

from .emoji import emojize
from .fonts import apply_font, block_lines
from .image import load_image, render_image
from .style import Style
from .textwidth import clean, clip, width as text_width

SIZES = ("normal", "wide", "double", "large")


def _pad(used: int, total: int, align: str) -> str:
    if align == "center":
        return " " * max((total - used) // 2, 0)
    if align == "right":
        return " " * max(total - used, 0)
    return ""


class Text:
    """A line (or several, split on newlines) of styled text.

    size:
      "normal"  the terminal's text size
      "wide"    double width   (terminal support varies)
      "double"  double width and height (terminal support varies)
      "large"   3-row block letters; works everywhere, ASCII only
    """

    def __init__(self, text: str, style: Style | None = None,
                 size: str = "normal", align: str = "left", **style_fields):
        if size not in SIZES:
            raise ValueError(f"size must be one of {SIZES}")
        if align not in ("left", "center", "right"):
            raise ValueError("align must be left, center or right")
        self.text, self.size, self.align = str(text), size, align
        self.style = (style or Style()).but(**style_fields)

    def render(self, columns: int, depth: int) -> list[str]:
        out = []
        for raw in self.text.split("\n"):
            line = clean(emojize(raw))
            if self.size == "large":
                if text_width(line) and all(len(r) <= columns for r in block_lines(line)):
                    for row in block_lines(line):
                        out.append(_pad(len(row), columns, self.align)
                                   + self.style.apply(row, depth))
                    continue
                # Too wide for block letters: fall back to bold normal text.
                style = self.style.but(bold=True)
            else:
                style = self.style
            room = columns // 2 if self.size in ("wide", "double") else columns
            line = clip(apply_font(line, style.font), room)
            body = _pad(text_width(line), room, self.align) + style.apply(line, depth)
            if self.size == "double":
                out += ["\x1b#3" + body, "\x1b#4" + body]
            elif self.size == "wide":
                out.append("\x1b#6" + body)
            else:
                out.append(body)
        return out


class Image:
    """A picture drawn with colored half-block characters.

    PNG and PPM work out of the box. Other formats (JPEG, GIF, ...) need
    Pillow: pip install "cmdOptions[images]"
    """

    def __init__(self, path, width: int = 40, height: int | None = None,
                 align: str = "left"):
        if width < 1 or (height is not None and height < 1):
            raise ValueError("width and height must be positive")
        self.width, self.height, self.align = width, height, align
        self._pixels = load_image(path)  # fail early on a bad path or file
        self._cache: dict = {}

    def render(self, columns: int, depth: int) -> list[str]:
        key = (min(self.width, columns), depth)
        if key not in self._cache:
            self._cache[key] = render_image(self._pixels, key[0], self.height, depth)
        lines, used = self._cache[key]
        return [_pad(used, columns, self.align) + line for line in lines]
