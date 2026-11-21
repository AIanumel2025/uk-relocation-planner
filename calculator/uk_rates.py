from decimal import Decimal

personal_allowance = {
    "value": Decimal('12570'),
    "source": "https://www.gov.uk/income-tax-rates",
}

# Taper start and rate for high earners
taper_start = {
    "value": Decimal('100000'),
    "source": "https://www.gov.uk/income-tax-rates",
}
taper_rate = {
    "value": Decimal('0.50'),
    "source": "https://www.gov.uk/income-tax-rates",
}

# Band limits for income tax
# These are limits on taxable income, income after personal allowance has been deducted
limit_source = "https://www.gov.uk/government/publications/budget-2025-overview-of-tax-legislation-and-rates-ootlar/annex-a-rates-and-allowances"

basic_limit = {
    "value": Decimal('37700'),
    "source": limit_source,
}
higher_limit = {
    "value": Decimal('125140'),
    "source": limit_source,
}

# Band rates for income tax
rates_url= "https://www.gov.uk/income-tax-rates"
basic_rate_percentage = {
    "value": Decimal('0.20'),
    "source": rates_url,
}
higher_rate_percentage = {
    "value": Decimal('0.40'),
    "source": rates_url,
}
additional_rate_percentage = {
    "value": Decimal('0.45'),
    "source": rates_url,
}
