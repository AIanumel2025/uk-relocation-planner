from decimal import Decimal
from .swiss_rates import (
    AHV_IV_EO_source,
    AHV_IV_EO,
    ALV_rate,
    ALV_cap,
    estv_figures_2026,
    prof_expense_zurc,
    insurance_deductions,
    estv_multipliers,
    prof_expenses_federal,
    prof_expenses_zurich,
    insurance_deduction_federal,
    insurance_deduction_zurich,
    zurich_tax_rates,
    federal_tariff,
    cantonal_multiplier,
    municipal_multiplier,
    )

# we define a function to calculate social security deductions for switzerland income

def social_security(gross):
    if gross <= ALV_cap["value"]:
        tax = gross * AHV_IV_EO["value"] + gross * ALV_rate["value"]
    elif gross > ALV_cap["value"]:
        tax = gross * AHV_IV_EO["value"] + ALV_cap["value"] * ALV_rate["value"]
    elif gross < 0:
        raise ValueError("Gross income cannot be negative")
    return tax

# professional expenses function
"""Applies to both authorities, zurich and federal"""

def prof_expenses(gross, sos_amount, record):
    if gross < 0:
        raise ValueError("Gross income cannot be negative")
    if sos_amount < 0 or sos_amount > gross:
        raise ValueError("Social security invalid: cannot exeed gross income")
    net = gross - sos_amount
    net_expenses = net * record["value"]

    if net_expenses < record["minimum"]:
        net_expenses = record["minimum"]
    elif net_expenses > record["maximum"]:
        net_expenses = record["maximum"]
    return net_expenses

# function for zurich simple tax

def zurich_simple_tax(taxable):
    if taxable < 0:
        raise ValueError("taxable amount cannot be negative")
    remaining = Decimal(taxable)
    tax = Decimal("0")

    for b, r in zurich_tax_rates["bands"]:
        slic = min(remaining, b)
        tax += slic * r
        remaining -= slic

    if remaining:
        tax += remaining * zurich_tax_rates["highest_band"]
    return tax

# function for zurich tax itself

def zurich_tax(taxable):
    simple = zurich_simple_tax(taxable)
    cantonal = simple * cantonal_multiplier["value"]
    municipal = simple * municipal_multiplier["value"]
    total = cantonal + municipal
    return total, simple, cantonal, municipal

# function for federal tax

def federal_tax(taxable):
    if taxable < 0:
        raise ValueError("taxable amount cannot be negative")
    taxable = taxable//100 * 100 # remainders under 100 are disregarded
    if taxable < federal_tariff["bands"][0][0]:
        return Decimal("0")

    chosen_band = None
    for start, base, rate in federal_tariff["bands"]:
        if start <= taxable:
            chosen_band = (start, base, rate)
        else:
            break

    start, base, rate = chosen_band
    tax = base + (taxable - start)/100 * rate
    
    return tax
