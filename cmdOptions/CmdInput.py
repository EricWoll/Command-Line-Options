"""Kept for programs written for cmdOptions 0.x."""
from .prompts import ask


def typeInput(inputPrompt: str, inputType: type, incorrectMsg: str):
    return ask(inputPrompt, inputType, incorrectMsg)
