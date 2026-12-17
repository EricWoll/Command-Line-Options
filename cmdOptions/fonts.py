"""Text "fonts".

A terminal program cannot change the user's typeface. These fonts swap ASCII
letters for look-alike Unicode characters, which any capable terminal font
can show. `block_lines` draws large lettering out of block characters.
"""
from __future__ import annotations

import string

_UPPER, _LOWER, _DIGITS = string.ascii_uppercase, string.ascii_lowercase, string.digits


def _table(upper: int, lower: int, digits: int | None = None, fixes: str = ""):
    mapping = {c: chr(upper + i) for i, c in enumerate(_UPPER)}
    mapping.update({c: chr(lower + i) for i, c in enumerate(_LOWER)})
    if digits is not None:
        mapping.update({c: chr(digits + i) for i, c in enumerate(_DIGITS)})
    # Unicode leaves holes in some alphabets; `fixes` is "<letter><char>..."
    mapping.update({fixes[i]: fixes[i + 1] for i in range(0, len(fixes), 2)})
    return str.maketrans(mapping)


FONTS = {
    "normal": {},
    "bold": _table(0x1D400, 0x1D41A, 0x1D7CE),
    "italic": _table(0x1D434, 0x1D44E, fixes="h\u210E"),
    "bold_italic": _table(0x1D468, 0x1D482),
    "script": _table(0x1D4D0, 0x1D4EA),
    "fraktur": _table(0x1D56C, 0x1D586),
    "double": _table(
        0x1D538, 0x1D552, 0x1D7D8,
        "C\u2102H\u210DN\u2115P\u2119Q\u211AR\u211DZ\u2124"),
    "sans": _table(0x1D5A0, 0x1D5BA, 0x1D7E2),
    "sans_bold": _table(0x1D5D4, 0x1D5EE, 0x1D7EC),
    "mono": _table(0x1D670, 0x1D68A, 0x1D7F6),
    "fullwidth": _table(0xFF21, 0xFF41, 0xFF10),
}


def apply_font(text: str, font: str) -> str:
    try:
        return text.translate(FONTS[font])
    except KeyError:
        raise ValueError(
            f"Unknown font {font!r}. Choose from: {', '.join(FONTS)}") from None


# 5x6 bitmap letters; rows are separated by "/".
_GLYPHS = {
    "A": ".###./#...#/#...#/#####/#...#/#...#",
    "B": "####./#...#/####./#...#/#...#/####.",
    "C": ".####/#..../#..../#..../#..../.####",
    "D": "####./#...#/#...#/#...#/#...#/####.",
    "E": "#####/#..../####./#..../#..../#####",
    "F": "#####/#..../####./#..../#..../#....",
    "G": ".####/#..../#..../#..##/#...#/.####",
    "H": "#...#/#...#/#####/#...#/#...#/#...#",
    "I": "###/.#./.#./.#./.#./###",
    "J": "..###/...#./...#./...#./#..#./.##..",
    "K": "#...#/#..#./###../#..#./#...#/#...#",
    "L": "#..../#..../#..../#..../#..../#####",
    "M": "#...#/##.##/#.#.#/#...#/#...#/#...#",
    "N": "#...#/##..#/#.#.#/#..##/#...#/#...#",
    "O": ".###./#...#/#...#/#...#/#...#/.###.",
    "P": "####./#...#/####./#..../#..../#....",
    "Q": ".###./#...#/#...#/#.#.#/#..#./.##.#",
    "R": "####./#...#/####./#..#./#...#/#...#",
    "S": ".####/#..../.###./....#/....#/####.",
    "T": "#####/..#../..#../..#../..#../..#..",
    "U": "#...#/#...#/#...#/#...#/#...#/.###.",
    "V": "#...#/#...#/#...#/#...#/.#.#./..#..",
    "W": "#...#/#...#/#...#/#.#.#/##.##/#...#",
    "X": "#...#/.#.#./..#../..#../.#.#./#...#",
    "Y": "#...#/.#.#./..#../..#../..#../..#..",
    "Z": "#####/...#./..#../.#.../#..../#####",
    "0": ".###./#..##/#.#.#/##..#/#...#/.###.",
    "1": ".#./##./.#./.#./.#./###",
    "2": ".###./#...#/...#./..#../.#.../#####",
    "3": "####./....#/.###./....#/....#/####.",
    "4": "#..#./#..#./#..#./#####/...#./...#.",
    "5": "#####/#..../####./....#/....#/####.",
    "6": ".###./#..../####./#...#/#...#/.###.",
    "7": "#####/....#/...#./..#../..#../..#..",
    "8": ".###./#...#/.###./#...#/#...#/.###.",
    "9": ".###./#...#/.####/....#/....#/.###.",
    " ": ".../.../.../.../.../...",
    "!": "#/#/#/#/./#",
    "?": ".###./#...#/...#./..#../...../..#..",
    ".": "././././././#",
    ",": "../../../../.#/#.",
    "-": ".../.../###/.../.../...",
    "_": "...../...../...../...../...../#####",
    ":": "./#/././#/.",
    "'": "#/#/./././.",
}
_GLYPHS["."] = "./././././#"


def block_lines(text: str) -> list[str]:
    """Render text as three rows of half-block characters (A-Z, 0-9, some marks).

    Characters without a large glyph are drawn as "?".
    """
    glyphs = [_GLYPHS.get(c, _GLYPHS["?"]).split("/") for c in text.upper()]
    if not glyphs:
        return []
    rows = [".".join(g[i] for g in glyphs) for i in range(6)]
    pairs = {("#", "#"): "\u2588", ("#", "."): "\u2580",
             (".", "#"): "\u2584", (".", "."): " "}
    return ["".join(pairs[p] for p in zip(rows[i], rows[i + 1]))
            for i in (0, 2, 4)]
