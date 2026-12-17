"""`:shortcode:` emoji support. Plain emoji characters also work everywhere."""
from __future__ import annotations

import re

EMOJI = {
    "rocket": "\U0001F680", "fire": "\U0001F525", "star": "\u2B50",
    "sparkles": "\u2728", "check": "\u2705", "x": "\u274C",
    "warning": "\u26A0\uFE0F", "info": "\u2139\uFE0F", "question": "\u2753",
    "gear": "\u2699\uFE0F", "wrench": "\U0001F527", "hammer": "\U0001F528",
    "folder": "\U0001F4C1", "file": "\U0001F4C4", "floppy": "\U0001F4BE",
    "trash": "\U0001F5D1\uFE0F", "search": "\U0001F50D", "lock": "\U0001F512",
    "key": "\U0001F511", "bell": "\U0001F514", "mail": "\U0001F4E7",
    "package": "\U0001F4E6", "cart": "\U0001F6D2", "money": "\U0001F4B0",
    "chart": "\U0001F4CA", "calendar": "\U0001F4C5", "clock": "\U0001F552",
    "home": "\U0001F3E0", "user": "\U0001F464", "users": "\U0001F465",
    "heart": "\u2764\uFE0F", "thumbsup": "\U0001F44D", "wave": "\U0001F44B",
    "smile": "\U0001F604", "party": "\U0001F389", "bulb": "\U0001F4A1",
    "bug": "\U0001F41B", "snake": "\U0001F40D", "art": "\U0001F3A8",
    "game": "\U0001F3AE", "music": "\U0001F3B5", "book": "\U0001F4D6",
    "globe": "\U0001F30D", "door": "\U0001F6AA", "back": "\u2B05\uFE0F",
    "play": "\u25B6\uFE0F", "stop": "\U0001F6D1", "plus": "\u2795",
    "minus": "\u2796", "pencil": "\U0001F4DD",
}

_CODE = re.compile(r":([a-z0-9_+-]+):")


def emojize(text: str) -> str:
    """Replace known `:name:` codes. Unknown codes are left as written."""
    return _CODE.sub(lambda m: EMOJI.get(m.group(1), m.group(0)), text)


def add_emoji(name: str, character: str) -> None:
    """Register your own shortcode."""
    EMOJI[name] = character
