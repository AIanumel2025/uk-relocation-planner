from .swiss_rates import (
    AHV_IV_EO_source,
    insurance_deductions,
    )

assumptions = [
        {
            "value": "Hypothetical tax is the federal, cantonal and communal tax a single person in the city of Zurich would pay on the same salary and bonus, with no church tax.",
            "source": "assignment brief",
        },
        {
            "value": "Hypothetical social security is the employee's AHV/IV/EO and unemployment insurance only. The occupational pension (BVG) is omitted.",
            "source": AHV_IV_EO_source,
        },
        {
            "value": "The employee is UK tax resident in both years and leaves Swiss tax residence. 2026/27 UK rates apply to both years.",
            "source": "https://www.gov.uk/income-tax-rates",
        },
        {
            "value": "Swiss social security continues for a posting of up to 24 months under a certificate of coverage, so no UK National Insurance or Class 1A is due.",
            "source": "https://sozialversicherungen.admin.ch/de/d/6877/download",
        },
        {
            "value": "The employer bears the UK tax and the employee only the hypothetical tax. Tax on tax is solved by repeating the calculation until it settles.",
            "source": "assignment brief",
        },
        {
            "value": "The exchange rate is fixed at £1 = CHF 1.10 for both years",
            "source": "assignment brief.",
        },
        {
            "value": "Swiss deductions use the 'with pillar 2/3a' insurance level and the standard professional-expenses rule. Pillar 3a and Swiss employer contributions are excluded.",
            "source": insurance_deductions,
        },
        {
            "value": "The first £8,000 of qualifying relocation costs is exempt.",
            "source": "https://www.gov.uk/hmrc-internal-manuals/employment-income-manual/eim03103",
        },
        {
            "value": "Housing is taxed at the rent paid, and the cash allowance is taxable.",
            "source": "https://www.gov.uk/hmrc-internal-manuals/employment-income-manual/eim11307",
        },
    ]
