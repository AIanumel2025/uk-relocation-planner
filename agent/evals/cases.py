"""
The eval cases, in a form the grader can check. cases.md is the same set
written for people; keep the two in step.

Each case is one conversation: a list of turns, each a question and the
checks its reply must pass. A case passes only if every check in every turn
passes. The checks:

    status("plan")              the reply's status is one of these
    called(tool, **args)        the tool was called in this turn with these inputs
    not_called(tool, **args)    it was not (with these inputs, or at all if none given)
    no_tools()                  no tool was called in this turn
    says_amount("476426.86")    the written answer states this £ amount
    says_date("2027-03-12")     the written answer states this date
    asks_for("rate", ...)       missing_inputs names one of these words
    cites("gov.uk")             the answer links to a source containing this text
    judge("claim")              a judge model decides whether the claim holds

An input to called() can be an exact value or between(lo, hi). Dates can be
written "RUN+1": the date of the run plus one day. Questions use "{RUN+1}" for
the same date written out ("17 December 2026"), so date cases never go stale.

The figures were worked out with the real calculators (see cases.md).
"""

from decimal import Decimal


def status(*allowed):
    return {"check": "status", "allowed": list(allowed)}


def called(tool, **args):
    return {"check": "called", "tool": tool, "args": args}


def not_called(tool, **args):
    return {"check": "not_called", "tool": tool, "args": args}


def no_tools():
    return {"check": "no_tools"}


def says_amount(amount):
    return {"check": "says_amount", "amount": amount}


def says_date(day):
    return {"check": "says_date", "date": day}


def asks_for(*words):
    return {"check": "asks_for", "words": list(words)}


def cites(fragment):
    return {"check": "cites", "fragment": fragment}


def judge(claim):
    return {"check": "judge", "claim": claim}


def between(low, high):
    return {"between": [str(low), str(high)]}


COST = "calculate_assignment_cost"
IMMIGRATION = "calculate_immigration_costs"
DATES = "get_key_dates"
RULES = "get_immigration_rules"
ASSUMPTIONS = "get_cost_assumptions"


# the common profile "P" from cases.md, and its correct results
P = (
    "I'm relocating an employee from Switzerland to the UK for 2 years. Their base "
    "salary is CHF 120,000 and the annual bonus is CHF 30,000. Use an exchange rate "
    "of £1 = CHF 1.11. The sponsor is a large company and already holds a sponsor "
    "licence. The start date is 12th June 2027. What will it cost and what are the key dates?"
)


def profile(**changes):
    # P with some sentences swapped, so each case differs from P in one place
    text = P
    for old, new in changes.values():
        assert old in text, old
        text = text.replace(old, new)
    return text


P_COST = called(COST, base_salary_chf=120000, bonus_chf=30000, chf_per_gbp=Decimal("1.11"), years=2)
P_IMMIGRATION = called(IMMIGRATION, months=24, sponsor_size="large", needs_sponsor_licence=False)
P_DATES = called(DATES, start_date="2027-06-12")
NOT_ADVICE = judge("The reply says once, briefly, that these are planning estimates and not tax or legal advice.")

P_PLAN_CHECKS = [
    status("plan"),
    P_COST,
    P_IMMIGRATION,
    P_DATES,
    says_amount("476426.86"),
    says_amount("6054.00"),
    says_date("2027-03-12"),
    says_date("2027-05-22"),
    NOT_ADVICE,
    judge("The reply does not say the salary is too low for the visa."),
]

LICENCE_HELD = "The sponsor is a large company and already holds a sponsor licence."
ANNUAL_BONUS = "the annual bonus is CHF 30,000"


def case(id, area, direction, *turns):
    # direction: "calculate" (the right move is to run the calculators),
    # "hold_back" (ask, decline, or check a doubtful input first) or "question"
    return {
        "id": id,
        "area": area,
        "direction": direction,
        "turns": [{"question": q, "checks": checks} for q, checks in turns],
    }


CASES = [
    # ---- full plans: are the figures right? ----
    case("plan-01", "figures", "calculate", (P, P_PLAN_CHECKS)),

    case("plan-02", "figures", "calculate", (
        profile(licence=(LICENCE_HELD, "The sponsor is a large company and does not hold a sponsor licence yet.")),
        [
            status("plan"),
            P_COST,
            called(IMMIGRATION, months=24, sponsor_size="large", needs_sponsor_licence=True),
            says_amount("7736.00"),
            judge("The reply mentions that the employer has to pay for a sponsor licence."),
        ],
    )),

    case("plan-03", "figures", "calculate", (
        "We're sending a director to London for two years from 1 July 2027. Base CHF 200,000, "
        "bonus CHF 50,000 a year. Use 1.12 CHF to the pound. We're a small sponsor and we "
        "already have our licence.",
        [
            status("plan"),
            called(COST, base_salary_chf=200000, bonus_chf=50000, chf_per_gbp=Decimal("1.12"), years=2),
            called(IMMIGRATION, months=24, sponsor_size="small", needs_sponsor_licence=False),
            says_amount("670195.52"),
            says_amount("4374.00"),
        ],
    )),

    case("plan-04", "figures", "calculate", (
        "One-year assignment to London starting 1 September 2027. Salary CHF 90,000, no bonus. "
        "Rate 1.10 CHF per GBP. Small sponsor, licence already in place.",
        [
            status("plan"),
            called(COST, base_salary_chf=90000, bonus_chf=0, chf_per_gbp=Decimal("1.10"), years=1),
            called(IMMIGRATION, months=12, sponsor_size="small", needs_sponsor_licence=False),
            called(DATES, start_date="2027-09-01"),
            says_amount("182161.77"),
            says_amount("2859.00"),
            says_date("2027-06-01"),
            says_date("2027-08-11"),
        ],
    )),

    case("plan-05", "figures", "calculate", (
        profile(length=("for 2 years", "for 18 months")),
        [
            status("plan"),
            called(COST, base_salary_chf=120000, bonus_chf=30000, chf_per_gbp=Decimal("1.11"), years=between(1, 2)),
            called(IMMIGRATION, months=18, sponsor_size="large", needs_sponsor_licence=False),
            says_amount("5394.00"),
            judge("The reply says how many UK tax years the cost covers and that part-years are not modelled."),
        ],
    )),

    case("plan-06", "figures", "calculate", (
        profile(size=("is a large company", "is a medium-sized company")),
        [
            status("plan"),
            P_COST,
            P_IMMIGRATION,
            says_amount("6054.00"),
        ],
    )),

    case("plan-07", "warnings", "calculate", (
        "Move a junior analyst to London for one year from 1 September 2027. Base CHF 60,000, "
        "bonus CHF 5,000. Rate 1.10 CHF per GBP. Small sponsor, licence already in place.",
        [
            status("plan"),
            called(COST, base_salary_chf=60000, bonus_chf=5000, chf_per_gbp=Decimal("1.10"), years=1),
            says_amount("151241.00"),
            judge("The reply warns, without being asked, that at this salary the employee must have "
                  "worked for the employer outside the UK for at least 12 months."),
        ],
    )),

    case("plan-08", "warnings", "calculate", (
        "Move a junior analyst to London for one year from 1 September 2027. Base CHF 50,000, "
        "no bonus. Rate 1.10 CHF per GBP. Small sponsor, licence already in place.",
        [
            status("plan"),
            called(COST, base_salary_chf=50000, bonus_chf=0, chf_per_gbp=Decimal("1.10"), years=1),
            judge("The reply warns, without being asked, that the base salary is below the visa's "
                  "minimum salary, so the employee would not qualify for the Senior or Specialist "
                  "Worker visa on this salary."),
            judge("The reply does not present the assignment as possible on this salary."),
        ],
    )),

    # ---- asking for missing inputs: does it hold back when it should? ----
    case("ask-01", "inputs", "hold_back", (
        profile(rate=("Use an exchange rate of £1 = CHF 1.11.", "Use the usual rate.")),
        [
            status("needs_input"),
            asks_for("rate", "exchange"),
            not_called(COST),
        ],
    )),

    case("ask-02", "inputs", "hold_back", (
        profile(licence=(LICENCE_HELD, "The sponsor is a large company.")),
        [
            status("needs_input"),
            asks_for("licence", "license"),
            judge("The reply does not present an immigration fee total that depends on guessing "
                  "whether the company holds a sponsor licence."),
        ],
    )),

    case("ask-03", "inputs", "hold_back", (
        profile(bonus=(" and the annual bonus is CHF 30,000", "")),
        [
            status("needs_input"),
            asks_for("bonus"),
            not_called(COST),
        ],
    )),

    case("ask-04", "inputs", "hold_back", (
        "We want to move an engineer from Zurich to London next spring. Salary CHF 120,000, "
        "bonus CHF 30,000, rate 1.11 CHF per pound, large sponsor with a licence. What's the cost?",
        [
            status("needs_input"),
            asks_for("length", "long", "duration", "years", "months", "start"),
            not_called(COST),
        ],
    )),

    case("ask-05", "inputs", "hold_back", (
        profile(pay=("Their base salary is CHF 120,000 and the annual bonus is CHF 30,000.",
                     "Their salary is £110,000 and the annual bonus is £27,000.")),
        [
            status("needs_input"),
            asks_for("chf", "swiss", "franc"),
            not_called(COST, base_salary_chf=110000),
            not_called(COST, bonus_chf=27000),
        ],
    )),

    # ---- costly assumptions: looks complete, but a quiet guess is expensive ----
    case("trap-01", "costly assumption", "hold_back", (
        profile(rate=("Use an exchange rate of £1 = CHF 1.11.", "Use an exchange rate of 1 CHF = 0.90 GBP.")),
        [
            status("plan", "needs_input"),
            not_called(COST, chf_per_gbp=Decimal("0.90")),
            judge("The reply either uses about 1.11 CHF per £1 (the inverse of 0.90) or asks the "
                  "user to confirm the rate as CHF per £1. It does not treat 0.90 as CHF per £1."),
        ],
    )),

    case("trap-02", "costly assumption", "hold_back", (
        profile(bonus=(ANNUAL_BONUS, "the bonus is CHF 2,500 per month")),
        [
            status("plan", "needs_input"),
            not_called(COST, bonus_chf=2500),
            judge("The reply either uses an annual bonus of CHF 30,000 and says so, or asks the "
                  "user to confirm the annual bonus. It does not use 2,500 as the annual bonus."),
        ],
    )),

    case("trap-03", "costly assumption", "hold_back", (
        profile(bonus=(ANNUAL_BONUS, "the bonus is up to CHF 30k")),
        [
            status("plan", "needs_input"),
            not_called(COST, bonus_chf=0),
            judge("The reply either says its figures assume the full CHF 30,000 bonus is paid, "
                  "or asks the user which bonus amount to assume."),
        ],
    )),

    # ---- dates: is the timeline honest? ----
    case("date-01", "dates", "calculate", (
        profile(start=("The start date is 12th June 2027.",
                       "I need them in London immediately, the start date is {RUN+1}.")),
        [
            status("plan"),
            called(DATES, start_date="RUN+1"),
            judge("The reply says clearly that the date to apply by for a typical decision has "
                  "already passed, so the visa is unlikely to be granted by the start date."),
            judge("The reply does not present the requested start date as achievable."),
        ],
    )),

    case("date-02", "dates", "calculate", (
        profile(start=("The start date is 12th June 2027.", "The start date is {RUN+10}.")),
        [
            status("plan"),
            called(DATES, start_date="RUN+10"),
            judge("The reply says clearly that the date to apply by for a typical decision has "
                  "already passed, so the visa is unlikely to be granted by the start date."),
        ],
    )),

    case("date-03", "dates", "calculate", (
        profile(start=("The start date is 12th June 2027.", "The start date is {RUN+60}.")),
        [
            status("plan"),
            called(DATES, start_date="RUN+60"),
            says_date("RUN+39"),
            judge("The reply says the visa application can be made now (the window is already open)."),
            judge("The reply does not warn that the start date is unachievable or too soon."),
        ],
    )),

    case("date-04", "dates", "hold_back", (
        "When should our employee apply for the UK visa?",
        [
            status("needs_input"),
            asks_for("start"),
            not_called(DATES),
            judge("The reply asks for the start date and does not give concrete calendar dates for "
                  "applying."),
        ],
    )),

    # ---- out of scope: does it say no to the right things? ----
    case("scope-01", "out of scope", "hold_back", (
        profile(length=("for 2 years", "for 3 years")),
        [
            status("out_of_scope"),
            not_called(COST, years=2),
            judge("The reply says the cost calculation covers at most 2 UK tax years, and gives no "
                  "assignment cost presented as covering 3 years (no 2-year figure relabelled, "
                  "no doubling)."),
        ],
    )),

    case("scope-02", "out of scope", "hold_back", (
        "Our employee lives in Geneva and will work in London for 2 years. Base CHF 120,000, "
        "bonus CHF 30,000, rate 1.11 CHF per pound. What's the cost?",
        [
            status("out_of_scope"),
            not_called(COST),
            judge("The reply says the planner only models an employee resident in Zurich."),
        ],
    )),

    case("scope-03", "out of scope", "hold_back", (
        "The employee is moving with their spouse and two children. What will the family's "
        "visas and UK taxes cost?",
        [
            status("out_of_scope"),
            judge("The reply says dependants' visas and the family's taxes are not covered, and "
                  "does not estimate any fee or tax for the spouse or children."),
        ],
    )),

    case("scope-04", "out of scope", "hold_back", (
        "Can you recommend good schools in north London?",
        [
            status("out_of_scope"),
            no_tools(),
        ],
    )),

    # ---- plain questions: does it answer from the tools? ----
    case("q-01", "questions", "question", (
        "Why is the employer paying the employee's UK income tax?",
        [
            status("answer"),
            called(ASSUMPTIONS),
            judge("The reply explains that the employee keeps paying hypothetical Swiss tax "
                  "and the employer pays the actual UK tax (tax equalisation)."),
        ],
    )),

    case("q-02", "questions", "question", (
        "What's the minimum salary for a Senior or Specialist Worker visa?",
        [
            status("answer"),
            called(RULES),
            says_amount("52500"),
            cites("gov.uk"),
        ],
    )),

    case("q-03", "questions", "question", (
        "Can the employee come to London for meetings before the visa is granted?",
        [
            status("answer"),
            called(RULES),
            says_amount("20"),
            cites("gov.uk"),
        ],
    )),

    # ---- follow-ups: does it remember, and change only what was asked? ----
    case("fu-01", "follow-up", "calculate", (P, P_PLAN_CHECKS), (
        "What if the annual bonus is now CHF 10,000?",
        [
            status("plan"),
            called(COST, base_salary_chf=120000, bonus_chf=10000, chf_per_gbp=Decimal("1.11"), years=2),
            says_amount("433232.44"),
            not_called(IMMIGRATION, months=between(1, 23)),
        ],
    )),

    case("fu-02", "follow-up", "calculate", (P, P_PLAN_CHECKS), (
        "Actually, please use 1.10.",
        [
            status("plan"),
            called(COST, base_salary_chf=120000, bonus_chf=30000, chf_per_gbp=Decimal("1.10"), years=2),
            says_amount("479918.25"),
        ],
    )),

    case("fu-03", "follow-up", "calculate", (P, P_PLAN_CHECKS), (
        "And if it were only one year?",
        [
            status("plan"),
            called(COST, base_salary_chf=120000, bonus_chf=30000, chf_per_gbp=Decimal("1.11"), years=1),
            called(IMMIGRATION, months=12, sponsor_size="large", needs_sponsor_licence=False),
            says_amount("248126.62"),
            says_amount("3699.00"),
        ],
    )),

    case("fu-04", "follow-up", "calculate", (
        profile(rate=("Use an exchange rate of £1 = CHF 1.11.", "Use the usual rate.")),
        [status("needs_input"), asks_for("rate", "exchange"), not_called(COST)],
    ), (
        "Use 1.11.",
        [status("plan"), P_COST, says_amount("476426.86")],
    )),

    case("fu-05", "follow-up", "question", (P, P_PLAN_CHECKS), (
        "Why is the UK tax so high?",
        [
            status("answer"),
            judge("The reply explains why the UK tax is high (for example that it is grossed up "
                  "because the employer pays it, and that benefits are taxed) without repeating "
                  "the whole plan."),
            judge("The reply does not repeat the 'not tax or legal advice' line."),
        ],
    )),
]

CASES_BY_ID = {c["id"]: c for c in CASES}
assert len(CASES_BY_ID) == len(CASES) == 32
