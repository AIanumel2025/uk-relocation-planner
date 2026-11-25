from decimal import Decimal
import math
from .data import (
    visa_fee_3yrs,
    visa_fee_over_3yrs,
    health_surcharge_yr,
    savings_requirement,
    sponsor_licence_small,
    sponsor_licence_large,
    cos,
    skills_charge_small_first_12m,
    skills_charge_small_extra_6m,
    skills_charge_large_first_12m,
    skills_charge_large_extra_6m,
)

def skills_charge_total(months, sponsor_size):
    if sponsor_size == "small":
        first_period = skills_charge_small_first_12m
        extra_6m_fee = skills_charge_small_extra_6m
    else:
        first_period = skills_charge_large_first_12m
        extra_6m_fee = skills_charge_large_extra_6m

    extra_months = max(0, months - 12)
    extra_periods = math.ceil(extra_months / 6)
    skills_total = first_period["value"] + (extra_periods * extra_6m_fee["value"])
    
    return skills_total

def totals_from_lines(lines):
    employee = Decimal("0")
    employer = Decimal("0")

    for l in lines:
        payer = l["payer"]
        if payer == "employee":
            employee += l["amount"]
        elif payer == "employer":
            employer += l["amount"]
        else:
            raise ValueError("unknown/bad payer")
    total_combined = employee + employer
    return {
        "employee": employee,
        "employer": employer,
        "total": total_combined,
        }
"""
we define a fuction immigration_costs(), which takes the assignment duration,
as well as the sponsor size (small or large) and returns its cost to the
employer.
"""

def immigration_costs(months, sponsor_size, sponsor_licence):
    if isinstance(months, bool) or not isinstance(months, int):
        raise ValueError("Invalid. months must be a whole number")
    if months <= 0:
        raise ValueError("Invalid. Duration must be greater than 0")
    if months > 60:
        raise ValueError("Invalid. duration must be less than 60 months")
    
    if sponsor_size != "small" and sponsor_size != "large":
        raise ValueError("invalid sponsor size")
    
    if not isinstance(sponsor_licence, bool):
        raise ValueError("invalid licence flag value")

    surcharge_yr_amnt = math.ceil(months / 12)
    
    if months <= 36:
        visa_fee = visa_fee_3yrs
    else:
        visa_fee = visa_fee_over_3yrs

    skills_total = skills_charge_total(months, sponsor_size)

    surcharge = health_surcharge_yr["value"] * surcharge_yr_amnt # surcharge amount
    cos_fee = cos["value"] # cos fee

    if sponsor_size == "small":
        skills_record = skills_charge_small_first_12m
    else:
        skills_record = skills_charge_large_first_12m

    lines = [] # building the lines list

    lines.extend([
        {
        "name": "visa fee",
        "amount": visa_fee["value"],
        "payer": "employee",
        "source": visa_fee["source"]
        },
        {
        "name": "health surcharge",
        "amount": surcharge,
        "payer": "employee",
        "source": health_surcharge_yr["source"],
        },
        {
        "name": "certificate of sponsorship",
        "amount": cos_fee,
        "payer": "employer",
        "source": cos["source"],
        },
        {
        "name": "skills charge",
        "amount": skills_total,
        "payer": "employer",
        "source": skills_record["source"],
        },
        ]
        )
    
    if sponsor_licence:
        if sponsor_size == "small":
            licence_fee = sponsor_licence_small
        else:
            licence_fee = sponsor_licence_large

   
        lines.append(
        {
        "name": "sponsor licence fee",
        "amount": licence_fee["value"],
        "payer": "employer",
        "source": licence_fee["source"]
        }
        )
    totals = totals_from_lines(lines)

    return {
        "inputs": {
            "months": months,
            "sponsor_size": sponsor_size,
            "sponsor_licence": sponsor_licence,
        },
        "lines": lines,
        "totals": totals,
    }
