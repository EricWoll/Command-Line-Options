import struct
import zlib
from contextlib import contextmanager

import pytest

from cmdOptions import (BACK, EXIT, FONTS, Image, Menu, Style, Text, apply_font,
                        ask, emojize)
from cmdOptions.fonts import block_lines
from cmdOptions.image import load_image
from cmdOptions.keys import parse_key
from cmdOptions.OptionsHandler import OptionsHandler
from cmdOptions.style import color_code, parse_color
from cmdOptions.textwidth import clean, clip, width


class FakeTerminal:
    color_depth = 0

    def __init__(self, *keys, columns=60, rows=20):
        self.keys, self.screens = list(keys), []
        self._size = (columns, rows)

    def size(self):
        return self._size

    def read_key(self):
        return self.keys.pop(0)

    def write(self, text):
        self.screens.append(text)

    def clear(self):
        pass

    def wait_key(self):
        pass

    @contextmanager
    def suspended(self):
        yield


def picker(*labels, **options):
    menu = Menu(**options)
    for label in labels:
        menu.add(label)
    return menu


@pytest.mark.parametrize("keys, expected", [
    (["enter"], "a"),
    (["down", "enter"], "b"),
    (["up", "enter"], "c"),       # wraps
    (["j", "j", "k", "space"], "b"),
    (["end", "enter"], "c"),
    (["end", "home", "enter"], "a"),
    (["escape"], None),
    (["q"], None),
])
def test_navigation(keys, expected):
    assert picker("a", "b", "c").run(FakeTerminal(*keys)) == expected


def test_ctrl_c_quits_quietly():
    class Interrupted(FakeTerminal):
        def read_key(self):
            raise KeyboardInterrupt

    assert picker("a").run(Interrupted()) is None


def test_small_window_uses_plain_title():
    menu = picker("a", "b", "c", title=Text("Demo", size="large"))
    assert menu._frame(40, 9, 0).split("\r\n")[0] == "Demo"


def test_no_wrap():
    assert picker("a", "b", wrap=False).run(FakeTerminal("up", "enter")) == "a"


def test_disabled_items_are_skipped():
    menu = picker("a")
    menu.add("locked", enabled=False)
    menu.add("c", value=3)
    assert menu.run(FakeTerminal("down", "enter")) == 3


def test_empty_menu_can_still_be_closed():
    assert Menu().run(FakeTerminal("down", "enter", "end", "escape")) is None


def test_action_runs_and_menu_stays_open(capsys):
    calls = []
    menu = Menu()
    menu.add("go", lambda: calls.append(1))
    menu.run(FakeTerminal("enter", "enter", "escape"))
    assert calls == [1, 1]
    assert "Press any key" in capsys.readouterr().out


@pytest.mark.parametrize("signal", [BACK, EXIT])
def test_action_can_close_menu(signal):
    menu = Menu()
    menu.add("stop", lambda: signal)
    terminal = FakeTerminal("enter")
    assert menu.run(terminal) is None
    assert not terminal.keys


def test_submenu_back_and_select():
    child = picker("x", "y")
    parent = Menu()
    parent.add("open", child)
    keys = ["right", "left", "enter", "down", "enter"]
    assert parent.run(FakeTerminal(*keys)) == "y"


def test_items_changed_by_action():
    menu = picker("a")
    menu.add("delete a", lambda: menu.remove("a") and None, pause=False)
    menu.add("c")
    assert menu.run(FakeTerminal("down", "enter", "enter")) is not None


def test_back_item_returns_to_parent():
    child = Menu()
    child.add("Back", BACK)
    parent = Menu()
    parent.add("open", child)
    parent.add("done")
    assert parent.run(FakeTerminal("enter", "enter", "down", "enter")) == "done"


def test_bad_action_rejected():
    with pytest.raises(TypeError):
        Menu().add("x", "not a function")


@pytest.mark.parametrize("columns, rows", [(80, 24), (30, 10), (12, 4), (10, 1)])
def test_frame_fits_window(columns, rows):
    menu = Menu("Title", header=[Text("Big", size="large")])
    for i in range(40):
        menu.add(f"option number {i} " + "\U0001F680" * 20, description="d" * 100)
    menu._index = 25
    lines = menu._frame(columns, rows, 0).split("\r\n")
    assert len(lines) <= rows
    assert all(width(line) <= columns for line in lines if "\x1b" not in line)
    assert any("option" in line or "opt" in line or "\u276f" in line for line in lines)


def test_selected_option_is_visible_when_scrolling():
    menu = picker(*[f"item{i}" for i in range(50)])
    terminal = FakeTerminal(*["down"] * 30, "enter", rows=8)
    assert menu.run(terminal) == "item30"
    assert "item30" in terminal.screens[-1]
    assert "more" in terminal.screens[-1]


@pytest.mark.parametrize("raw, key", [
    ("\x1b[A", "up"), ("\x1bOB", "down"), ("\x1b[1;5A", "up"), ("\x1b[6~", "pagedown"),
    ("\x1b", "escape"), ("\r", "enter"), ("j", "j"), ("\x1b[99~", "unknown"),
])
def test_parse_key(raw, key):
    assert parse_key(raw) == (key, "")


def test_parse_key_leaves_the_rest():
    assert parse_key("\x1b[B\x1b[B") == ("down", "\x1b[B")


def test_colors():
    assert parse_color("#ff8800") == parse_color((255, 136, 0))
    assert color_code((255, 0, 0), 24) == "38;2;255;0;0"
    assert color_code((255, 0, 0), 8) == "38;5;196"
    assert color_code((205, 49, 49), 4, background=True) == "41"
    assert "\x1b[" not in Style(color="red").apply("hi", depth=0)


@pytest.mark.parametrize("bad", ["nope", "#12", "#gggggg", (1, 2), (300, 0, 0)])
def test_bad_color_fails_early(bad):
    with pytest.raises(ValueError):
        Style(color=bad)


def test_bad_font_and_size_fail_early():
    with pytest.raises(ValueError):
        Style(font="comic")
    with pytest.raises(ValueError):
        Text("x", size="72pt")


def test_every_font_keeps_length():
    sample = "".join(chr(c) for c in range(32, 127))
    for font in FONTS:
        assert len(apply_font(sample, font)) == len(sample)


def test_block_letters():
    rows = block_lines("ABC 123 xyz!?")
    assert len(rows) == 3 and len({len(r) for r in rows}) == 1


def test_emoji_and_width():
    assert emojize(":rocket: :unknown:") == "\U0001F680 :unknown:"
    assert width("\U0001F468\u200d\U0001F469\u200d\U0001F467") == 2
    assert width("\U0001F1FA\U0001F1F8") == 2
    assert width("e\u0301") == 1
    assert clip("abcdef", 4) == "abc\u2026"
    assert clean("a\x1b[2J\nb") == "a[2J b"


def make_png(path, pixels, color_type=6, palette=b""):
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data)))
    raw = b"".join(b"\0" + bytes(v for px in row for v in px) for row in pixels)
    header = struct.pack(">IIBBBBB", len(pixels[0]), len(pixels), 8, color_type, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
                     + (chunk(b"PLTE", palette) if palette else b"")
                     + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def test_png_and_rendering(tmp_path):
    path = tmp_path / "p.png"
    make_png(path, [[(255, 0, 0, 255)] * 2, [(0, 0, 255, 255)] * 2])
    line, = Image(path, width=2).render(80, 24)
    assert line.count("\u2580") == 2
    assert "38;2;255;0;0;48;2;0;0;255" in line


def test_palette_png_and_transparency(tmp_path):
    path = tmp_path / "p.png"
    make_png(path, [[(0,), (0,)]], color_type=3, palette=bytes((9, 8, 7)))
    assert load_image(path)[2][0][0] == (9, 8, 7, 255)
    clear = tmp_path / "c.png"
    make_png(clear, [[(1, 1, 1, 0)] * 2] * 2)
    assert Image(clear, width=2).render(80, 24) == ["  "]


def test_broken_image(tmp_path):
    path = tmp_path / "bad.png"
    path.write_bytes(b"\x89PNG\r\n\x1a\nxx")
    with pytest.raises(ValueError):
        Image(path)


def test_ask_retries(monkeypatch):
    answers = iter(["abc", "7"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    assert ask("n? ", int) == 7


def test_legacy_handler():
    handler = OptionsHandler("Linux")
    handler.addOption("one", lambda: None)
    handler.addOption("two", lambda: None)
    handler.removeOption("missing")
    assert handler.get_optionListLength() == 2  # 0.x wrongly reported 1
    handler.removeOption("one")
    assert handler.get_options() == ["two"]
    handler.clearOptions()
    assert handler.get_optionListLength() == 0
