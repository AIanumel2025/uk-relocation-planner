# Swiss rates and data, with its sources

from decimal import Decimal

# social security
AHV_IV_EO_source = "https://sozialversicherungen.admin.ch/de/d/6877/download"

AHV_IV_EO = {
    "value": Decimal("0.053"), # gross pay
    "source": AHV_IV_EO_source,
    }

ALV_rate = {
    "value": Decimal("0.011"), # for pay up to CHF148200
    "source": AHV_IV_EO_source,
    }

ALV_cap = {
    "value": Decimal("148200"),
    "source": AHV_IV_EO_source,
    }

# deductions
estv_figures_2026 = "https://www.estv.admin.ch/dam/de/sd-web/vFK3ntWLQ4s4/2-215-D-2025-d.pdf"
prof_expense_zurc = "https://www.estv2.admin.ch/stp/kb/zh-de.pdf"
insurance_deductions = "https://www.estv2.admin.ch/stp/sm/versicherungspraemien-zinsen-de-fr.pdf"
estv_multipliers = "https://www.estv2.admin.ch/stp/ds/e-steuersatz-steuerfuss-de.pdf"

prof_expenses_federal = { # for federal
    "value": Decimal("0.03"),
    "minimum": Decimal("2000"),
    "maximum": Decimal("4000"),
    "source": estv_figures_2026,
    }

prof_expenses_zurich = { # for zurich
    "value": Decimal("0.03"),
    "minimum": Decimal("2000"),
    "maximum": Decimal("4000"),
    "source": prof_expense_zurc,
    }

insurance_deduction_federal = {
    "value": Decimal("1800"),
    "source": insurance_deductions,
    }

insurance_deduction_zurich = {
    "value": Decimal("2900"),
    "source": insurance_deductions,
    }

zurich_tax_rates = {
    "bands": [
        (Decimal("7000"), Decimal("0")),
        (Decimal("5000"), Decimal("0.02")),
        (Decimal("4800"), Decimal("0.03")),
        (Decimal("8000"), Decimal("0.04")),
        (Decimal("9700"), Decimal("0.05")),
        (Decimal("11200"), Decimal("0.06")),
        (Decimal("13100"), Decimal("0.07")),
        (Decimal("17600"), Decimal("0.08")),
        (Decimal("34000"), Decimal("0.09")),
        (Decimal("33700"), Decimal("0.10")),
        (Decimal("53300"), Decimal("0.11")),
        (Decimal("69300"), Decimal("0.12")),
    ],
    "highest_band": Decimal("0.13"),
    "source": prof_expense_zurc,
    }

federal_tariff = { # for a single person
    "bands": [
        (Decimal("15200"), Decimal("0"),  Decimal("0.77")),
        (Decimal("33200"), Decimal("138.6"),  Decimal("0.88")),
        (Decimal("43500"), Decimal("229.2"),  Decimal("2.64")),
        (Decimal("58000"), Decimal("612"),  Decimal("2.97")),
        (Decimal("76200"), Decimal("1152.5"),  Decimal("5.94")),
        (Decimal("82100"), Decimal("1502.95"),  Decimal("6.60")),
        (Decimal("108900"), Decimal("3271.75"),  Decimal("8.80")),
        (Decimal("141500"), Decimal("6140.55"),  Decimal("11.00")),
        (Decimal("185100"), Decimal("10936.55"),  Decimal("13.20")),
        (Decimal("794000"), Decimal("91310"),  Decimal("11.50")),
        ],
    "source": estv_figures_2026,
    }

cantonal_multiplier = {
    "value": Decimal("0.95"), # 95% of state tax
    "source": estv_multipliers,
    }

municipal_multiplier = {
    "value": Decimal("1.19"), # 119% of state tax
    "source": estv_multipliers,
    }
