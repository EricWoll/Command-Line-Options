"""The real terminal: raw key input, screen switching and size."""
from __future__ import annotations

import os
import shutil
import sys
import time
from contextlib import contextmanager

from .keys import WINDOWS_CODES, parse_key
from .style import detect_color_depth


class Terminal:
    """Use as a context manager; the terminal is always restored on exit."""

    def __init__(self):
        if not (sys.stdin and sys.stdin.isatty() and sys.stdout and sys.stdout.isatty()):
            raise RuntimeError(
                "Menus need an interactive terminal; input or output is "
                "redirected (some IDE consoles do this too).")
        self.color_depth = detect_color_depth()
        self._buffer = ""
        self._saved = None

    def __enter__(self):
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(errors="replace")
            if os.name == "nt":
                sys.stdout.reconfigure(encoding="utf-8")
        self._start()
        return self

    def __exit__(self, *exc):
        self._stop()
        return False

    @contextmanager
    def suspended(self):
        """Return the terminal to normal while user code runs."""
        self._stop()
        self.clear()
        try:
            yield
        finally:
            sys.stdout.flush()
            self._start()

    def _start(self):
        self._buffer = ""
        if os.name == "nt":
            self._saved = _enable_windows_ansi()
        else:
            import termios
            import tty
            fd = sys.stdin.fileno()
            self._saved = termios.tcgetattr(fd)
            tty.setcbreak(fd)
        self.write("\x1b[?1049h\x1b[?25l")

    def _stop(self):
        self.write("\x1b[?25h\x1b[?1049l")
        if os.name == "nt":
            _restore_windows_mode(self._saved)
        else:
            import termios
            termios.tcsetattr(sys.stdin.fileno(), termios.TCSADRAIN, self._saved)

    def write(self, text: str):
        sys.stdout.write(text)
        sys.stdout.flush()

    def clear(self):
        self.write("\x1b[2J\x1b[H")

    def size(self) -> tuple[int, int]:
        """(columns, rows)"""
        size = shutil.get_terminal_size()
        return size.columns, size.lines

    def read_key(self) -> str:
        """Block until a key is pressed, or return "resize" if the window changed."""
        before = self.size()
        if os.name == "nt":
            return self._read_windows(before)
        return self._read_posix(before)

    def _read_posix(self, before):
        import select
        fd = sys.stdin.fileno()

        def fill(timeout):
            if not select.select([fd], [], [], timeout)[0]:
                return False
            data = os.read(fd, 1024)
            if not data:
                raise EOFError("terminal input closed")
            self._buffer += data.decode("utf-8", errors="ignore")
            return True

        while not self._buffer:
            if not fill(0.2) and self.size() != before:
                return "resize"
        # An escape sequence may arrive in pieces; wait briefly for the rest.
        while self._buffer in ("\x1b", "\x1b[", "\x1bO") or (
                self._buffer.startswith("\x1b[") and self._buffer[-1] in "0123456789;"):
            if not fill(0.05):
                break
        key, self._buffer = parse_key(self._buffer)
        return key

    def _read_windows(self, before):
        import msvcrt
        while not msvcrt.kbhit():
            if self.size() != before:
                return "resize"
            time.sleep(0.03)
        char = msvcrt.getwch()
        if char in ("\x00", "\xe0"):
            return WINDOWS_CODES.get(msvcrt.getwch(), "unknown")
        if char == "\x03":
            raise KeyboardInterrupt
        return parse_key(char)[0]


def _enable_windows_ansi():
    import ctypes
    kernel32 = ctypes.windll.kernel32
    handle = kernel32.GetStdHandle(-11)
    mode = ctypes.c_uint32()
    if not kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
        return None
    kernel32.SetConsoleMode(handle, mode.value | 0x0004)  # virtual terminal
    return mode.value


def _restore_windows_mode(mode):
    if mode is not None:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        kernel32.SetConsoleMode(kernel32.GetStdHandle(-11), mode)
