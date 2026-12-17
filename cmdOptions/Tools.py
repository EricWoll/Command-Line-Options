"""Kept for programs written for cmdOptions 0.x."""
from platform import system


class Tools:
    @staticmethod
    def get_system_type() -> str:
        return system()

    @staticmethod
    def clearScreen(os_name: str = None) -> None:
        print("\x1b[2J\x1b[H", end="", flush=True)

    @staticmethod
    def waitForEnter(message: str = "Press Enter to Continue...") -> None:
        input(message)
