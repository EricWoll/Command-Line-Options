"""The 0.x interface, now drawn with the keyboard-driven menu."""
from .menu import Menu


class OptionsHandler:
    def __init__(self, os_name: str = None) -> None:
        self.menu = Menu()

    def addOption(self, option: str, funcLink) -> None:
        # 0.x did not pause after an action; programs call waitForEnter themselves.
        self.menu.add(option, _ignore_result(funcLink), pause=False)

    def removeOption(self, option: str) -> None:
        self.menu.remove(option)

    def get_optionListLength(self) -> int:
        return len(self.menu.items)

    def get_options(self) -> list:
        return [item.label for item in self.menu.items]

    def clearOptions(self) -> None:
        self.menu.clear()

    def printOptions(self) -> None:
        for index, item in enumerate(self.menu.items):
            print(f"{index + 1}. {item.label}")

    def runLoop(self) -> None:
        quit_item = self.menu.add("Quit")
        try:
            self.menu.run()
        finally:
            self.menu.items.remove(quit_item)


def _ignore_result(function):
    def action():
        function()
    return action
