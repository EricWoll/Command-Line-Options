"""cmdOptions: keyboard-driven, styleable command-line menus."""
from .elements import Image, Text
from .emoji import EMOJI, add_emoji, emojize
from .fonts import FONTS, apply_font
from .menu import BACK, EXIT, Item, Menu, Theme
from .prompts import ask
from .style import NAMED, Style

# 0.x submodules, so `cmdOptions.OptionsHandler` and friends still resolve.
from . import CmdInput, OptionsHandler, Tools

__version__ = "1.0.0"
__all__ = [
    "BACK", "EMOJI", "EXIT", "FONTS", "NAMED", "Image", "Item", "Menu", "Style",
    "Text", "Theme", "add_emoji", "apply_font", "ask", "emojize",
]
