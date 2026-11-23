# benefits

from decimal import Decimal

london_housing = {
    "value": Decimal("3000"),
    "currency": "GBP",
    "frequency": "monthly",
    "years": [1, 2],
    "source": "https://www.gov.uk/hmrc-internal-manuals/employment-income-manual/eim31618",
    "tag": "taxable_bik",
}

relocation_allowance = {
    "value": Decimal("5000"),
    "currency": "CHF",
    "frequency": "one-time",
    "years": [1],
    "source": "https://www.gov.uk/hmrc-internal-manuals/employment-income-manual/eim03139",
    "tag": "taxable_cash",
}

moving_costs = {
    "value": Decimal("6000"),
    "currency": "GBP",
    "frequency": "one-time",
    "years": [1],
    "source": "https://www.gov.uk/hmrc-internal-manuals/employment-income-manual/eim03103",
    "tag": "qualified_expense",
}

temporary_housing = {
    "value": Decimal("4000"),
    "currency": "GBP",
    "frequency": "one-time",
    "years": [1],
    "source": "https://www.gov.uk/hmrc-internal-manuals/employment-income-manual/eim03117",
    "tag": "qualified_expense",
}

benefits = [
    london_housing,
    relocation_allowance,
    moving_costs,
    temporary_housing
]

# we define a function which converts currencies to GBP

def currency_convert_gbp(amount, currency, rate):
    if rate <=0:
        raise ValueError("rate must be greater than 0")
    if currency == "GBP":
        return amount
    if currency == "CHF":
        return amount / rate
    else:
        raise ValueError(f"{currency} not supported")

"""
We then define a function which takes the list of benefits,
a year (or 2) and the exchange rate. Returns the total taxable benefits in GBP
for that year (or 2) and the qualified expenses that will be exempt 
from the total taxable benefits
"""

def benefits_for_year(benefits, year, rate):
    total_cost = Decimal("0")
    total_benefits_taxable = Decimal("0")
    total_qualified_expenses = Decimal("0")

    for b in benefits:
        if year not in b["years"]:
            continue
        currency_converted = currency_convert_gbp(b["value"], b["currency"], rate)

        if b["frequency"] == "monthly":
            currency_converted = currency_converted * 12
        total_cost += currency_converted

        if b["tag"] == "taxable_bik" or b["tag"] == "taxable_cash":
            total_benefits_taxable += currency_converted
        elif b["tag"] == "qualified_expense":
            total_qualified_expenses += currency_converted
        else:
            raise ValueError(f"{b[tag]} is an unknown tag")

    # applying the cap
    cap = {
        "value": Decimal("8000"),
        "source": "https://www.gov.uk/hmrc-internal-manuals/employment-income-manual/eim03103",
        }

    exempt = min(total_qualified_expenses, cap["value"]) # select the smallest value
    excess = total_qualified_expenses - exempt
    total_benefits_taxable += excess

    return total_cost, total_benefits_taxable, exempt
