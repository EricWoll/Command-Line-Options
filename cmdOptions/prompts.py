"""Small helpers for use inside menu actions."""
from __future__ import annotations


def ask(prompt: str, input_type: type = str, error: str = "Invalid input, try again."):
    """Ask until the answer converts to `input_type`, then return it."""
    while True:
        answer = input(prompt)
        try:
            return input_type(answer)
        except (ValueError, TypeError, ArithmeticError):
            print(error)
