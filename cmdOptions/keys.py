"""Turning raw keyboard input into key names."""
from __future__ import annotations

import re

_SEQUENCES = {
    "A": "up", "B": "down", "C": "right", "D": "left", "H": "home", "F": "end",
    "1~": "home", "7~": "home", "4~": "end", "8~": "end",
    "5~": "pageup", "6~": "pagedown",
}
_SINGLE = {
    "\r": "enter", "\n": "enter", " ": "space", "\x7f": "backspace",
    "\x08": "backspace", "\t": "tab",
}
_ESCAPE = re.compile(r"\x1b[\[O]([0-9;]*)([A-Za-z~])")

WINDOWS_CODES = {
    "H": "up", "P": "down", "K": "left", "M": "right", "G": "home", "O": "end",
    "I": "pageup", "Q": "pagedown",
}


def parse_key(buffer: str) -> tuple[str, str]:
    """Split the first key off `buffer`; return (key_name, remaining_input)."""
    match = _ESCAPE.match(buffer)
    if match:
        params, final = match.groups()
        # Ignore modifiers: "1;5A" (ctrl+up) counts as "up".
        code = params.split(";")[0] + "~" if final == "~" else final
        return _SEQUENCES.get(code, "unknown"), buffer[match.end():]
    if buffer.startswith("\x1b"):
        return "escape", buffer[1:]
    char = buffer[0]
    return _SINGLE.get(char, char), buffer[1:]
