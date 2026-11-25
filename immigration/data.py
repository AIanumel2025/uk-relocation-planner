from decimal import Decimal

# Immigration fees

home_office_fees_table = "https://www.gov.uk/government/publications/visa-regulations-revised-table/home-office-immigration-and-nationality-fees-8-october-2026"
skills_charge = "https://www.gov.uk/uk-visa-sponsorship-employers/immigration-skills-charge"
eta_ = "https://www.gov.uk/guidance/visiting-the-uk-as-an-eu-eea-or-swiss-citizen"
min_salary_ = "https://www.gov.uk/senior-specialist-worker-visa/eligibility"
max_stay = "https://www.gov.uk/senior-specialist-worker-visa"
apply_window = "https://www.gov.uk/senior-specialist-worker-visa"
surcharge = "https://www.gov.uk/senior-specialist-worker-visa/how-much-it-costs"


visa_fee_3yrs = {
    "value": Decimal("819"),
    "source": home_office_fees_table,
    }

visa_fee_over_3yrs = {
    "value": Decimal("1618"),
    "source": home_office_fees_table,
    }

health_surcharge_yr = {
    "value": Decimal("1035"),
    "source": surcharge,
    }

savings_requirement = {
    "value": Decimal("1270"),
    "source": surcharge,
    }

sponsor_licence_small = {
    "value": Decimal("611"),
    "source": home_office_fees_table,
    }

sponsor_licence_large = {
    "value": Decimal("1682"),
    "source": home_office_fees_table,
    }

cos = {
    "value": Decimal("525"),
    "source": home_office_fees_table,
    }

skills_charge_small_first_12m = {
    "value": Decimal("480"),
    "source": skills_charge,
    }

skills_charge_small_extra_6m = {
    "value": Decimal("240"),
    "source": skills_charge,
    }

skills_charge_large_first_12m = { # also applies for medium, because amounts are the same
    "value": Decimal("1320"),
    "source": skills_charge,
    }
skills_charge_large_extra_6m = { # also applies for medium, because amounts are the same
    "value": Decimal("660"),
    "source": skills_charge,
    }
eta = {
    "value": Decimal("20"),
    "source": eta_,
    }


# rules

rule_minimum_salary = {
    "unit": "pounds per year",
    "value": Decimal("52500"),
    "source": min_salary_,
    }
max_initial_stay = {
    "unit": "years",
    "value": Decimal("5"),
    "source": max_stay,
    }

apply_before_start_date = {
    "unit": "months",
    "value": Decimal("3"),
    "source": apply_window,
    }

decision_timing = {
    "unit": "weeks",
    "value": Decimal("3"),
    "source": apply_window,
    }

eta_limits = {
    "unit": "months",
    "value": Decimal("6"),
    "source": eta_,
    }

salary_threshold = {
    "unit": "pounds per year",
    "value": Decimal("73900"),
    "source": min_salary_,
    }

min_mths_employer = {
    "unit": "months",
    "value": Decimal("12"),
    "source": min_salary_,
    }
