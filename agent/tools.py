"""
The tools the relocation agent can call.

Each tool is a thin wrapper around the main calculator functions that already exist in
calculator/ and immigration/. These functions are responsible for the math.
The agent decides which tool to call and with which inputs, and our tested code does the work.

Each tool's docstring is what the model reads to decide when to call it and
what each input means, so keep the docstrings (including the Args: lines).

tools:
1. calculate_assignment_cost - built from build_cost_table()
2. calculate_immigration_costs - built from immigration_costs()
3. get_immigration_rules - from immigration/data.py
4. get_cost_assumptions - from calculator/assumptions.py
"""

import json
from decimal import Decimal
from typing import Annotated, Literal

from django.core.serializers.json import DjangoJSONEncoder
from pydantic import Field
from pydantic_ai import ModelRetry

from calculator.assumptions import assumptions
from calculator.benefits import benefits
from calculator.cost_tab import build_cost_table
from calculator.views import rounder
from immigration import data as imm
from immigration.costs import immigration_costs


def to_json_ready(result):
    # turns the decimals into strings so the result can be sent to the model as JSON
    return json.loads(json.dumps(rounder(result), cls=DjangoJSONEncoder))

def calculate_assignment_cost(
    base_salary_chf: Annotated[Decimal, Field(gt=0)],
    bonus_chf: Annotated[Decimal, Field(ge=0)],
    chf_per_gbp: Annotated[Decimal, Field(gt=0)],
    years: Annotated[int, Field(ge=1, le=2)],
):
    """Work out what a Swiss-to-London assignment costs the employer, per UK tax year and in total.

    Covers home pay, assignment benefits, UK income tax grossed up, and the
    hypothetical Swiss tax and social security deducted from the employee.
    All results are in GBP.

    Args:
        base_salary_chf: The employee's annual Swiss base salary in CHF.
        bonus_chf: The employee's annual bonus in CHF. Use 0 if there is none.
        chf_per_gbp: Exchange rate, as CHF per 1 GBP (for example 1.10).
        years: Length of the assignment in whole UK tax years: 1 or 2.
    """
    try:
        result = build_cost_table(
            base_salary=base_salary_chf,
            bonus=bonus_chf,
            rate=chf_per_gbp,
            benefits=benefits,
            years=years,
            )
    except ValueError as exc: # sends readable error back to the model so its inputs could be fixed
        raise ModelRetry(str(exc))
    return to_json_ready(result)


def calculate_immigration_costs(
    months: Annotated[int, Field(ge=1, le=60)],
    sponsor_size: Literal["small", "large"],
    needs_sponsor_licence: bool,
):
    """Work out the UK immigration fees for the assignment and who pays each one.

    Returns each fee (visa, health surcharge, certificate of sponsorship,
    skills charge, and the sponsor licence if needed) with its payer, its
    gov.uk source, and the employee, employer and combined totals in GBP.

    Args:
        months: Length of the assignment in months, from 1 to 60.
        sponsor_size: "small" or "large". Medium-sized sponsors use "large".
        needs_sponsor_licence: True if the UK company does not hold a sponsor licence yet.
    """
    try:
        result = immigration_costs(months, sponsor_size, needs_sponsor_licence)
    except ValueError as exc:
        raise ModelRetry(str(exc))
    return to_json_ready(result)


def get_immigration_rules():
    """Return the UK immigration rules for a Swiss national on a Senior or Specialist Worker visa.

    Use this for eligibility (minimum salary, time with the employer), timing
    (when to apply, how long a decision takes) and business visits before the
    assignment (ETA). Each rule comes with its gov.uk source.
    """
    rules = {
        "visa_route": {
            "value": "Senior or Specialist Worker visa, applied for from outside the UK",
            "source": imm.max_stay,
        },
        "minimum_salary": imm.rule_minimum_salary,
        "salary_above_which_12_months_with_employer_not_needed": imm.salary_threshold,
        "months_with_employer_outside_uk_if_paid_below_that": imm.min_mths_employer,
        "maximum_initial_stay": imm.max_initial_stay,
        "earliest_application_before_start_date": imm.apply_before_start_date,
        "typical_decision_time_from_outside_uk": imm.decision_timing,
        "business_visit_eta_fee_gbp": imm.eta,
        "longest_visit_on_eta": imm.eta_limits,
        "savings_requirement_gbp": imm.savings_requirement,
    }
    return to_json_ready(rules)

def get_cost_assumptions():
    """Return the assumptions behind the cost calculation, each with its source.

    Use this when the user asks why a figure is what it is, which tax year
    rates apply, or which social security system covers the employee.
    """
    return to_json_ready(assumptions)

all_tools = [
    calculate_assignment_cost,
    calculate_immigration_costs,
    get_immigration_rules,
    get_cost_assumptions,
]
    
