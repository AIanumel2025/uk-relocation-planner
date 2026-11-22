"""We define a function which takes the annual income (in decimal)
and returns the total UK income tax on it
"""
from decimal import Decimal
from .uk_rates import (
    personal_allowance,
    taper_start,
    taper_rate,
    basic_limit,
    higher_limit,
    basic_rate_percentage,
    higher_rate_percentage,
    additional_rate_percentage
)    


def allowance(income):
    excess = max(Decimal('0'), income - taper_start["value"])
    reduction = excess * taper_rate["value"]
    rem_allowance = max(Decimal('0'), personal_allowance["value"] - reduction)
    
    return rem_allowance


def tax_on_taxable_income(income):
    basic = income 
    if basic >= basic_limit["value"]:
        basic = basic_limit["value"]
    higher = income - basic
    higher = max(Decimal('0'), higher)
    if higher >= higher_limit["value"] - basic_limit["value"]:
        higher = higher_limit["value"] - basic_limit["value"]
    additional = income - higher_limit["value"]
    additional = max(Decimal('0'), additional)    
    tax = (basic * basic_rate_percentage["value"]) + (higher * higher_rate_percentage["value"]) + (additional * additional_rate_percentage["value"])
    return tax

# we write another function which calculates the allowance
# It then subtracts the allowance from the income to get the taxable income
# we pass the income to the tax_on_taxable_income function to get the tax on the taxable income

def uk_income_tax(income):
    rem_allowance = allowance(income)
    taxable_income = max(Decimal('0'), income - rem_allowance)
    tax = tax_on_taxable_income(taxable_income)
    return tax
