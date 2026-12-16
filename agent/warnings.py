"""
Proactive warnings: problems the user didn't ask about but needs to know.

Code decides when a warning applies, the same way code supplies the figures:
a rule like "the apply-by date has passed" is a date comparison, and a
comparison in code is always right and can be tested for free. The tools add
these warnings to their results, the agent mentions them in its answer, and
the app shows them in a box above the figures.

Each warning is a dict: {"code", "level" ("warning" or "info"), "message", "source"}.
"""

from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal

from immigration import data as imm

# how close an apply-by date has to be before the agent warns about it
APPLY_SOON_DAYS = 14


def written(day):
    # 26 November 2026
    return f"{day.day} {day:%B %Y}"


def warning(code, message, source, level="warning"):
    return {"code": code, "level": level, "message": message, "source": source}


def timeline_warnings(start_date, earliest, apply_by, today):
    """Warnings about the visa timeline for an assignment starting on start_date."""
    window_source = imm.apply_before_start_date["source"]
    decision_source = imm.decision_timing["source"]
    decision_weeks = int(imm.decision_timing["value"])

    if start_date <= today:
        return [warning(
            "start_date_passed",
            f"The start date of {written(start_date)} is not in the future. Give a future "
            "start date to plan the visa timeline.",
            window_source,
        )]

    found = []
    if apply_by < today:
        found.append(warning(
            "apply_by_passed",
            f"The date to apply by for a typical decision, {written(apply_by)}, has already "
            f"passed. A decision from outside the UK takes about {decision_weeks} weeks, so the "
            f"visa may not be granted by the start date of {written(start_date)}. Apply as soon "
            "as possible, or plan a later start date.",
            decision_source,
        ))
    elif apply_by <= today + timedelta(days=APPLY_SOON_DAYS):
        days = (apply_by - today).days
        when = "today" if days == 0 else "tomorrow" if days == 1 else f"in {days} days"
        found.append(warning(
            "apply_by_soon",
            f"Apply by {written(apply_by)} ({when}) for a typical decision to arrive before "
            f"the start date of {written(start_date)}.",
            decision_source,
        ))

    if earliest > today:
        found.append(warning(
            "window_not_open",
            f"The visa application can't be made before {written(earliest)}, "
            f"{int(imm.apply_before_start_date['value'])} months before the start date.",
            window_source,
            level="info",
        ))
    return found


def salary_check(base_salary_chf, chf_per_gbp):
    """
    Compares the base salary, in GBP at the user's rate, with the visa salary rules.

    Only the base salary counts: bonuses are not part of the salary for the
    visa. Returns the figures used and any warnings.
    """
    base_gbp = (Decimal(base_salary_chf) / Decimal(chf_per_gbp)).quantize(Decimal("0.01"), ROUND_HALF_UP)
    minimum = imm.rule_minimum_salary["value"]
    threshold = imm.salary_threshold["value"]
    months = int(imm.min_mths_employer["value"])
    source = imm.rule_minimum_salary["source"]

    found = []
    if base_gbp < minimum:
        found.append(warning(
            "below_minimum_salary",
            f"The base salary is £{base_gbp:,.2f} at the exchange rate given, below the visa's "
            f"minimum salary of £{minimum:,.0f}. On this salary the employee would not qualify "
            "for the Senior or Specialist Worker visa.",
            source,
        ))
    elif base_gbp < threshold:
        found.append(warning(
            "employer_service_needed",
            f"The base salary is £{base_gbp:,.2f} at the exchange rate given, below "
            f"£{threshold:,.0f}. At this salary the employee must have worked for the employer "
            f"outside the UK for at least {months} months before applying.",
            source,
        ))

    return {
        "base_salary_gbp": base_gbp,
        "minimum_salary_gbp": minimum,
        "salary_needing_no_time_with_employer_gbp": threshold,
        "note": "Only the base salary counts for the visa; bonuses do not.",
        "warnings": found,
    }
