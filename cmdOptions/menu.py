"""The keyboard-driven menu."""
from __future__ import annotations

from dataclasses import dataclass, field

from .elements import Text
from .emoji import emojize
from .fonts import apply_font
from .style import Style
from .terminal import Terminal
from .textwidth import clean, clip, width as text_width


class _Signal:
    def __init__(self, name):
        self.name = name

    def __repr__(self):
        return self.name


BACK = _Signal("BACK")  # return from an action to close the current menu
EXIT = _Signal("EXIT")  # return from an action to close every menu


@dataclass
class Theme:
    pointer: str = "\u276F"
    title: Style = field(default_factory=lambda: Style(color="cyan", bold=True))
    item: Style = field(default_factory=Style)
    selected: Style = field(default_factory=lambda: Style(color="cyan", bold=True))
    description: Style = field(default_factory=lambda: Style(color="gray"))
    disabled: Style = field(default_factory=lambda: Style(color="gray", dim=True))
    footer: Style = field(default_factory=lambda: Style(dim=True))


@dataclass
class Item:
    label: str
    action: object = None  # a function, a Menu (submenu), BACK, EXIT or None
    value: object = None
    icon: str = ""
    style: Style | None = None
    description: str = ""
    enabled: bool = True
    pause: bool = True  # wait for a key after the action, so output can be read


class Menu:
    """A list of options navigated with the keyboard.

    title:  text (or a `Text` element) shown at the top
    header: elements (`Text`, `Image`) shown under the title
    footer: the key hint; pass "" to hide it
    wrap:   moving past the last option returns to the first
    """

    def __init__(self, title=None, header=(), theme: Theme | None = None,
                 footer: str | None = None, wrap: bool = True):
        self.theme = theme or Theme()
        self.title = title
        self.header = list(header)
        self.footer = footer
        self.wrap = wrap
        self.items: list[Item] = []
        self._index = 0
        self._offset = 0

    # -- building ---------------------------------------------------------

    def add(self, label: str, action=None, **options) -> Item:
        """Add an option. See `Item` for the keyword options."""
        if not (action in (None, BACK, EXIT) or isinstance(action, Menu) or callable(action)):
            raise TypeError("action must be a function, a Menu, BACK, EXIT or None")
        item = Item(label, action, **options)
        self.items.append(item)
        return item

    def remove(self, label: str) -> bool:
        """Remove every option with this label; return True if any was found."""
        kept = [item for item in self.items if item.label != label]
        found = len(kept) != len(self.items)
        self.items = kept
        return found

    def clear(self) -> None:
        self.items = []

    # -- running ----------------------------------------------------------

    def run(self, terminal=None):
        """Show the menu until the user quits or an option ends it.

        Selecting an option with no action returns its `value` (or its label).
        Quitting with Esc or q returns None. An action may return BACK or EXIT.
        """
        if terminal is not None:
            return self._loop(terminal, nested=False)[1]
        with Terminal() as real:
            return self._loop(real, nested=False)[1]

    def _loop(self, term, nested: bool):
        """Return (signal, value); signal is BACK or EXIT."""
        self._index = self._offset = 0
        while True:
            term.clear()
            term.write(self._frame(*term.size(), term.color_depth, nested))
            try:
                key = term.read_key()
            except KeyboardInterrupt:  # Ctrl+C in a menu quits quietly
                return EXIT, None

            if key in ("up", "k"):
                self._move(-1)
            elif key in ("down", "j", "tab"):
                self._move(1)
            elif key in ("home", "pageup", "end", "pagedown"):
                self._jump(key, term.size()[1])
            elif key in ("escape", "q") or (nested and key in ("left", "backspace")):
                return BACK, None
            elif key in ("enter", "space", "right"):
                item = self._current()
                if item is None:
                    continue
                if key == "right" and not isinstance(item.action, Menu):
                    continue
                result = self._activate(item, term, nested)
                if result is not None:
                    return result

    def _activate(self, item: Item, term, nested: bool):
        if item.action is None:
            return EXIT, item.label if item.value is None else item.value
        if item.action is BACK or item.action is EXIT:
            return item.action, None
        if isinstance(item.action, Menu):
            signal, value = item.action._loop(term, nested=True)
            return (signal, value) if signal is EXIT else None
        with term.suspended():
            result = item.action()
            if result is not BACK and result is not EXIT and item.pause:
                _pause(term)
        if result is BACK or result is EXIT:
            return result, None
        return None

    # -- selection --------------------------------------------------------

    def _enabled(self) -> list[int]:
        return [i for i, item in enumerate(self.items) if item.enabled]

    def _current(self) -> Item | None:
        enabled = self._enabled()
        if not enabled:
            return None
        if self._index not in enabled:  # options changed since the last key
            self._index = next((i for i in enabled if i > self._index), enabled[-1])
        return self.items[self._index]

    def _move(self, step: int) -> None:
        if self._current() is None:
            return
        enabled = self._enabled()
        position = enabled.index(self._index) + step
        if self.wrap:
            position %= len(enabled)
        self._index = enabled[max(0, min(position, len(enabled) - 1))]

    def _jump(self, key: str, rows: int) -> None:
        if self._current() is None:
            return
        enabled = self._enabled()
        position = enabled.index(self._index)
        page = max(rows // 2, 1)
        position = {"home": 0, "end": len(enabled) - 1,
                    "pageup": position - page, "pagedown": position + page}[key]
        self._index = enabled[max(0, min(position, len(enabled) - 1))]

    # -- drawing ----------------------------------------------------------

    def _frame(self, columns: int, rows: int, depth: int, nested: bool = False) -> str:
        """The whole screen as one string, never taller or wider than the window."""
        columns = max(columns - 1, 10)  # writing the last column can wrap
        current = self._current()
        theme = self.theme

        title = self.title
        if isinstance(title, str):
            title = Text(title, theme.title)
        blocks = [] if title is None else [title.render(columns, depth)]
        for element in self.header:
            if isinstance(element, str):
                element = Text(element)
            blocks.append(element.render(columns, depth))
        head = [line for block in blocks for line in block]
        if head:
            head.append("")

        tail = []
        if current is not None and any(item.description for item in self.items):
            tail += ["", self._line("  ", current.description, theme.description,
                                    columns, depth)]
        hint = self.footer
        if hint is None:
            hint = ("\u2191/\u2193 move   Enter select   "
                    + ("\u2190/Esc back" if nested else "Esc quit"))
        if hint:
            tail += ["", self._line("", hint, theme.footer, columns, depth)]

        # Keep room for a few options; cut the header, then the tail, to fit.
        wanted = min(len(self.items), 3) + 2  # plus two scroll markers
        space = rows - len(tail) - wanted
        if len(head) > space:
            # Use a one-line title, then keep only whole header elements that fit.
            head = []
            if title is not None:
                small = Text(title.text, title.style, align=title.align)
                blocks[0] = small.render(columns, depth)
            for block in blocks:
                if len(head) + len(block) + 1 > space:
                    break
                head += block
            if head:
                head.append("")
        if rows - len(head) - len(tail) < wanted:
            tail = []

        room = max(rows - len(head) - len(tail), 1)
        scrolling = len(self.items) > room
        visible = max(room - 2, 1) if scrolling else room
        if current is not None:
            self._offset = min(self._offset, self._index)
            self._offset = max(self._offset, self._index - visible + 1)
        self._offset = max(0, min(self._offset, len(self.items) - visible))

        body = []
        marks = scrolling and room >= 3
        if marks:
            above = self._offset
            body.append(theme.footer.apply(f"  \u2191 {above} more", depth) if above else "")
        pointer = clean(theme.pointer)
        blank = " " * text_width(pointer)
        for i in range(self._offset, min(self._offset + visible, len(self.items))):
            item = self.items[i]
            chosen = current is not None and i == self._index
            if not item.enabled:
                style = theme.disabled
            elif chosen:
                style = item.style.but(bold=True, underline=True) if item.style else theme.selected
            else:
                style = item.style or theme.item
            marker = theme.selected.apply(pointer, depth) if chosen else blank
            icon = clean(emojize(item.icon))
            prefix = icon + " " if icon else ""
            label = self._line(prefix, item.label, style, columns - len(blank) - 1, depth)
            body.append(f"{marker} {label}")
        if marks:
            below = len(self.items) - self._offset - visible
            body.append(theme.footer.apply(f"  \u2193 {below} more", depth) if below > 0 else "")

        return "\r\n".join((head + body + tail)[:rows])

    @staticmethod
    def _line(prefix: str, text: str, style: Style, columns: int, depth: int) -> str:
        """Style one line; the prefix (icon or indent) keeps the default font."""
        prefix = clip(prefix, columns)
        text = apply_font(clean(emojize(text)), style.font)
        return prefix + style.apply(clip(text, columns - text_width(prefix)), depth)


def _pause(term, message: str = "Press any key to continue...") -> None:
    """Wait for a single key while the terminal is in its normal mode."""
    print(f"\n{message}", end="", flush=True)
    wait = getattr(term, "wait_key", None)
    if wait:
        wait()
    else:
        read_single_key()
    print()


def read_single_key() -> str:
    """Read one key press without requiring Enter."""
    import os
    import sys
    if not sys.stdin.isatty():
        return sys.stdin.readline().rstrip("\n")
    if os.name == "nt":
        import msvcrt
        char = msvcrt.getwch()
        if char in ("\x00", "\xe0"):
            msvcrt.getwch()
        return char
    import termios
    import tty
    fd = sys.stdin.fileno()
    saved = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd)  # also discards keys typed while the action ran
        return os.read(fd, 1024).decode("utf-8", errors="ignore")
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, saved)
