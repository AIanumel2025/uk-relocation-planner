"""
Checks on the agent's answer before it reaches the user.

The instructions tell the model to take every figure from a tool, but an
instruction is not a guarantee. check_amounts() makes sure of it: every £
amount in the written answer must match a figure from a tool result (or one
the user gave). If one does not, the model is sent back to fix its answer.
"""

import re
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from pydantic_ai.messages import ToolReturnPart, UserPromptPart

# £583,650.56   £ 52,500   £20   £1.2k   £3m
POUND_AMOUNT = re.compile(r"£\s?(\d+(?:,\d{3})*(?:\.\d+)?)(\s?(?:k|m|bn|million|thousand)\b)?", re.IGNORECASE)
NUMBER = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")


def to_decimal(text):
    try:
        return Decimal(text.replace(",", ""))
    except InvalidOperation:
        return None


def known_figures(value, found):
    # every number in a tool result: Decimals were turned into strings like "583650.56"
    if isinstance(value, dict):
        for item in value.values():
            known_figures(item, found)
    elif isinstance(value, list):
        for item in value:
            known_figures(item, found)
    elif isinstance(value, bool):
        pass
    elif isinstance(value, (int, float)):
        found.add(Decimal(str(value)))
    elif isinstance(value, str):
        number = to_decimal(value)
        if number is not None:
            found.add(number)
    return found


def figures_from_messages(messages):
    found = set()
    for message in messages:
        for part in message.parts:
            if isinstance(part, ToolReturnPart):
                known_figures(part.content, found)
            elif isinstance(part, UserPromptPart) and isinstance(part.content, str):
                for match in NUMBER.findall(part.content):
                    number = to_decimal(match)
                    if number is not None:
                        found.add(number)
    return found


def matches(amount, figures):
    # an amount may be written exactly (£583,650.56) or to the nearest pound (£583,651)
    for figure in figures:
        if amount == figure.quantize(Decimal("0.01"), rounding = ROUND_HALF_UP):
            return True
        if amount == figure.quantize(Decimal("1"), rounding = ROUND_HALF_UP):
            return True
    return False


def check_amounts(answer, messages):
    """Returns the £ amounts in the answer that no tool result or user message contains."""
    figures = figures_from_messages(messages)
    unknown = []
    for match in POUND_AMOUNT.finditer(answer):
        amount = to_decimal(match.group(1))
        abbreviated = match.group(2) is not None # "£1.2k" cannot be checked
        if abbreviated or amount is None or not matches(amount, figures):
            unknown.append(match.group(0).strip())
    return unknown
