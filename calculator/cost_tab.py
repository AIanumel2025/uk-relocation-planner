from decimal import Decimal, InvalidOperation
from .benefits import currency_convert_gbp, benefits_for_year, benefits
from .gross_up import gross_up
from .uk_tax import uk_income_tax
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
from .swiss_tax import (
    social_security,
    prof_expenses,
    zurich_simple_tax,
    zurich_tax,
    federal_tax,
    hypothetical_tax,
    )
from .assumptions import assumptions

# we define a per year function, because the benefits differ between years
# some benefits are one-off, applying just for a year, while others span for 2
# the UK income tax and gross up are worked out per tax year

def per_year(base_salary, bonus, rate, benefits, year):
    # year is the only input that makes calling this function twice differ.
    # It decides which benefits are included
    amount = base_salary + bonus
    home_pay = currency_convert_gbp(amount, "CHF", rate)
    total_cost, total_taxable_benefits, exempt = benefits_for_year(benefits, year, rate)
    
    hypo_deduc = hypothetical_tax(base_salary, bonus)
    hypo_deduc_gbp = currency_convert_gbp(hypo_deduc["total"], "CHF", rate)
    net_home_pay = home_pay - hypo_deduc_gbp

    taxable_income = net_home_pay + total_taxable_benefits
    T, rounds = gross_up(taxable_income)

    employer_charges = Decimal("0") 

    cost_to_employer_total = home_pay + total_cost + T + employer_charges - hypo_deduc_gbp
    multiple_home_pay = cost_to_employer_total / home_pay

    return {
        "home_pay": home_pay,
        "benefits": total_cost,
        "exempt": exempt, # derived from benefits_for_year()
        "taxable_income": taxable_income,
        "net_home_pay": net_home_pay,
        "taxable_benefits": total_taxable_benefits,
        "hypothetical_deductions": hypo_deduc_gbp,
        "uk_tax": T,
        "gross_rounds": len(rounds),
        "employer_charges": employer_charges,
        "multiple_home_pay": multiple_home_pay,
        "total_employer_cost": cost_to_employer_total,
        }
    
# we define a function to combine the table derived from per_year() above in total
# since per_year() produces one year at a time, the function combines the totals per year
# into a single total, so that every column of the table can be displayed the same way.

def totals(yearly_results): # yearly_results is a list of per-year dictionaries (1 and 2)
    if yearly_results == []:
        raise ValueError("empty table")
    
    keys = [
    "home_pay",
    "benefits",
    "exempt",
    "taxable_income",
    "net_home_pay",
    "taxable_benefits",
    "hypothetical_deductions",
    "uk_tax",
    "employer_charges",
    "total_employer_cost",
    ]

    total = {}
    for key in keys:
        for d in yearly_results:
            total[key] = total.get(key, Decimal("0")) + d[key]
    if total["home_pay"] == 0:
        raise ValueError("multiple of home pay cannot be calculated, since total home pay is 0")
    else:
        multiple = total["total_employer_cost"] / total["home_pay"]
        total["multiple_home_pay"] = multiple
    return total
                
# we can now define a function which builds the entire cost table

def c_to_decimal(value, name): # function takes a value and the name of the field and returns a decimal
    try:
        number = Decimal(str(value))
    except (InvalidOperation, TypeError):
        raise ValueError(f"{name} must be a number")
    if not number.is_finite():
        raise ValueError(f"{name} must be a number")
    return number

def build_cost_table(base_salary, bonus, rate, benefits, years):
    base_salary = c_to_decimal(base_salary, "base_salary")
    bonus = c_to_decimal(bonus, "bonus")
    rate = c_to_decimal(rate, "rate")

    if base_salary < Decimal("0"):
        raise ValueError("base salary cannot be negative")
    if bonus < Decimal("0"):
        raise ValueError("bonus cannot be negative")
    if rate <= Decimal("0"):
        raise ValueError("rate must be above 0")
    if base_salary + bonus == Decimal("0"):
        raise ValueError("base salary and bonus cannot both be 0") # per_year() divides by home pay

    
    if isinstance(years, bool) or not isinstance(years, int):
        raise ValueError(f"Invalid years: {years} must be a whole number")
    if years < 1:
        raise ValueError(f"Invalid years: {years} must be at least 1")
    if years > 2:
        raise ValueError(f"Invalid years: {years} cannot be more than 2")

    yearly_results = []
    for year in range(1, years + 1):
        yearly_results.append(per_year(base_salary, bonus, rate, benefits, year))

    summary = totals(yearly_results)

    return {
        "yearly_results": yearly_results,
        "total": summary,
        "assumptions": assumptions
        }
        
        
            

    
    
