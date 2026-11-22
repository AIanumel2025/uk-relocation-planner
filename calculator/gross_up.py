""" In this file we calculate the gross up using the formula T = UKTax(I + T).
We keep calculating/iterate the tax on I + T, applying a guess value for T
on the right side of the equation. We then continually feed the result
(T on the left side) back into the formula until T on both sides match.
We apply uk_income_tax(), since it calculates allowance and the taper.
"""

from decimal import Decimal
from .uk_tax import uk_income_tax


def gross_up(income):
    tolerance = Decimal("0.01")
    attempts = 50

    T = Decimal("0")
    rounds = [] # houses a list of the taxes calculated in each round

    for _ in range(attempts):
        new_T = uk_income_tax(income + T)
        rounds.append(new_T)

        if abs(new_T - T) < tolerance:
            break
        T = new_T
    else:
        raise ValueError("gross up does not settle after 50 attempts")

    return (new_T, rounds)
