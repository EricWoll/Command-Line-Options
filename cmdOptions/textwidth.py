"""Measuring and clipping text by the number of terminal columns it uses."""
from __future__ import annotations

import unicodedata

_ZWJ = "\u200d"


def clean(text: str) -> str:
    """Remove control characters so a label cannot break the screen layout."""
    text = str(text).replace("\t", "    ").replace("\n", " ")
    return "".join(c for c in text if unicodedata.category(c) != "Cc")


def clusters(text: str):
    """Yield user-visible characters, keeping emoji sequences together."""
    current = ""
    for char in text:
        code = ord(char)
        joins = bool(current) and (
            char == _ZWJ
            or current.endswith(_ZWJ)
            or unicodedata.category(char) in ("Mn", "Me")
            or 0x1F3FB <= code <= 0x1F3FF  # skin tones
            or 0xE0020 <= code <= 0xE007F  # flag tag characters
            or (0x1F1E6 <= code <= 0x1F1FF  # second half of a country flag
                and len(current) == 1 and 0x1F1E6 <= ord(current) <= 0x1F1FF)
        )
        if joins:
            current += char
        else:
            if current:
                yield current
            current = char
    if current:
        yield current


def cluster_width(cluster: str) -> int:
    first = cluster[0]
    if unicodedata.category(first) in ("Mn", "Me", "Cf"):
        return 0
    if "\ufe0f" in cluster or 0x1F1E6 <= ord(first) <= 0x1F1FF:
        return 2
    return 2 if unicodedata.east_asian_width(first) in ("W", "F") else 1


def width(text: str) -> int:
    return sum(cluster_width(c) for c in clusters(text))


def clip(text: str, limit: int) -> str:
    """Shorten text to at most `limit` columns, ending in an ellipsis if cut."""
    if width(text) <= limit:
        return text
    if limit <= 0:
        return ""
    out, used = "", 0
    for cluster in clusters(text):
        used += cluster_width(cluster)
        if used > limit - 1:
            break
        out += cluster
    return out + "\u2026"
