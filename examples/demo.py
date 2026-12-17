"""A tour of cmdOptions. Run from the project root:  python examples/demo.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cmdOptions import BACK, FONTS, Image, Menu, Text, Theme, Style, ask  # noqa: E402

PICTURE = Path(__file__).with_name("landscape.png")


def greet():
    name = ask("What is your name? ")
    print(f"Hello, {name}!")


def fonts_menu():
    menu = Menu("Fonts")
    for name in FONTS:
        menu.add(f"The quick brown fox ({name})", style=Style(font=name), value=name)
    return menu


def colors_menu():
    menu = Menu("Colors", header=[
        Text("A gradient from orange to pink", gradient=("orange", "pink")),
        Text("White on a custom hex background", color="white", background="#5b2a86"),
    ])
    for color in ("red", "green", "yellow", "blue", "magenta", "orange"):
        menu.add(color.title(), style=Style(color=color), value=color)
    return menu


def main():
    images = Menu("Images", header=[Image(PICTURE, width=48)])
    images.add("Back", BACK)

    sizes = Menu("Sizes", header=[
        Text("Large", size="large", color="green"),
        Text("Double size*", size="double"),
        Text("Wide*", size="wide"),
        Text("Normal   (* only in terminals that support it)"),
    ])
    sizes.add("Back", BACK)

    menu = Menu(
        Text("Demo", size="large", gradient=("cyan", "magenta")),
        header=[Text("Use the arrow keys :sparkles:", color="gray")],
        theme=Theme(pointer="\u25B6"),
    )
    menu.add("Fonts", fonts_menu(), icon=":pencil:", description="Unicode letter styles")
    menu.add("Colors", colors_menu(), icon=":art:", description="Names, hex, RGB, gradients")
    menu.add("Text size", sizes, icon=":search:", description="Large and double-size text")
    menu.add("Images", images, icon=":globe:", description="A PNG drawn in the terminal")
    menu.add("Say hello", greet, icon=":wave:", description="Run a function that asks for input")
    menu.add("Locked option", icon=":lock:", enabled=False)
    menu.add("Quit", value="quit", icon=":door:")
    menu.run()


if __name__ == "__main__":
    main()
