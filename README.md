# cmdOptions (Command-Line Options)
Keyboard-driven, styleable command-line menus in pure Python.

See on [PyPI](https://pypi.org/project/cmdOptions/) and [GitHub](https://github.com/EricWoll/Command-Line-Options).

## Installation
```
pip install cmdOptions              # no dependencies
pip install "cmdOptions[images]"    # adds Pillow for JPEG, GIF, etc.
```
Requires Python 3.8+.

## Quick start
```python
from cmdOptions import Menu, Text

def build():
    print("Building...")

menu = Menu(Text("My Tool", size="large", color="cyan"))
menu.add("Build", build, icon=":hammer:", description="Compile the project")
menu.add("Quit", value="quit", icon=":door:")
menu.run()
```
Try the tour: `python examples/demo.py`

## Keys
| Key | Does |
|---|---|
| Up / Down, `k` / `j`, Tab | Move |
| Home / End, Page Up / Down | Jump |
| Enter / Space | Select |
| Right | Open a submenu |
| Left / Backspace | Leave a submenu |
| Esc / `q` | Back, or quit at the top level |
| Ctrl+C | Quit all menus |

## Options
`menu.add(label, action, ...)`: `action` can be

- a **function**: it runs on the normal screen (so `print` and `input` work), then waits for a key. Pass `pause=False` to skip the wait.
- a **Menu**: opens as a submenu.
- **BACK** or **EXIT**: closes this menu, or all menus.
- **None**: `menu.run()` returns the option's `value`, or its label. Quitting returns `None`.

A function may return `BACK` (close this menu) or `EXIT` (close all menus).

Other keywords: `value`, `icon`, `style`, `description`, `enabled`, `pause`.
Use `menu.remove(label)` and `menu.clear()` to change options.

## Styling
```python
from cmdOptions import Image, Menu, Style, Text, Theme

Style(color="orange")                  # name
Style(color="#ff8800")                 # hex
Style(color=(255, 136, 0))             # RGB
Style(background="blue", bold=True, underline=True, italic=True)
Style(gradient=("cyan", "magenta"))
Style(font="script")

theme = Theme(pointer="->", selected=Style(color="green", reverse=True))
menu = Menu("Title", header=[Image("logo.png", width=40)], theme=theme)
```
`Theme` fields: `pointer`, `title`, `item`, `selected`, `description`, `disabled`, `footer`.
An option with its own `style` keeps it when selected, and gains bold and underline.

### Fonts
`normal bold italic bold_italic script fraktur double sans sans_bold mono fullwidth`

A terminal program **cannot change the user's typeface**. These swap letters for Unicode
look-alikes. They depend on the user's font having the characters, and screen readers
read them poorly, so use them for decoration.

### Text size
A program also **cannot set a point size**. `Text(..., size=...)` offers:

| size | Result | Works in |
|---|---|---|
| `normal` | Regular text | Everywhere |
| `large` | 3-row block letters (A-Z, 0-9, `! ? . , - _ : '`) | Everywhere |
| `wide` | Double width | Some terminals |
| `double` | Double width and height | Some terminals |

Terminals without `wide` / `double` support show normal-size text (`double` shows it twice).
There is no reliable way to detect support. Block letters that do not fit the window fall back to bold.

### Emojis
Type them directly or use shortcodes such as `:rocket:`. Add your own with
`add_emoji("tea", "\U0001F375")`. The full list is in `cmdOptions.EMOJI`.
Terminals disagree on the width of some emojis (such as the warning and gear signs), which can
shift the text after them by one column.

### Images
`Image(path, width=40, height=None)` draws with colored half-block characters.
`width` is in columns and `height` is the maximum number of rows. PNG (non-interlaced) and
binary PPM work without dependencies. Detail is low, so logos and simple art look best.

Color is reduced automatically on 256 and 16 color terminals, and turned off when
`NO_COLOR` is set.

## Upgrading from 0.x
`OptionsHandler`, `Tools` and `CmdInput.typeInput` still import and work, but
`OptionsHandler` now uses arrow keys instead of typed numbers. Differences:

- Python 3.8 or newer is required (was 3.7).
- A real terminal is required. Piped input no longer works.
- `OptionsHandler.userInput` and other private attributes are gone.

## Development
```
pip install pytest
pytest
```
