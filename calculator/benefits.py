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
