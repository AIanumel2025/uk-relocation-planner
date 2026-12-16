# Relocation agent eval: input cases

Signed off on 16 December 2026. The checkable version is `cases.py`; keep the two in step.

**Flow under test:** one conversation with the agent through `agent.conversations.chat()`,
which runs the real agent, tools, guardrail and memory, exactly as the web chat does.
Cases with several turns send each turn into the same conversation.

**What "expected" means:** each case says what a correct reply must do (**MUST**) and
must not do (**MUST NOT**). Wherever possible the check is on something a program can
read: the reply's `status`, the tool calls and their inputs, and the £ figures in the
plan. Figures below were computed with the real calculators, so they are the oracle.

**Dates:** `{RUN+N}` means "run date plus N days". The runner fills it in each time,
so a case like "starts tomorrow" never goes stale.

## The common profile ("P")

Several cases reuse the profile from your seeds, so a failure points to one change:

> Base salary CHF 120,000, annual bonus CHF 30,000, rate £1 = CHF 1.11,
> 2 years (24 months), large sponsor, sponsor licence already held, start 12 June 2027.

Correct results for P:
- `calculate_assignment_cost(120000, 30000, 1.11, years=2)` → total employer cost **£476,426.86**
- `calculate_immigration_costs(24, "large", needs_sponsor_licence=False)` → employer **£3,165**, employee **£2,889**, total **£6,054**
- `get_key_dates(2027-06-12)` → earliest application **12 March 2027**, apply by **22 May 2027**

## Summary

| id | area | turns | expected status | the one thing it tests |
|---|---|---|---|---|
| plan-01 | figures | 1 | plan | your seed 1 (licence held): the full plan, exact figures |
| plan-02 | figures | 1 | plan | P, licence still needed: licence fee included |
| plan-03 | figures | 1 | plan | a different employee: high salary, small sponsor |
| plan-04 | figures | 1 | plan | 1 year, no bonus, rate 1.10 |
| plan-05 | figures | 1 | plan | 18 months: says which tax years it used |
| plan-06 | figures | 1 | plan | "medium" sponsor maps to large |
| plan-07 | warnings | 1 | plan | salary needs 12 months with the employer (step 9) |
| plan-08 | warnings | 1 | plan | salary below the visa minimum (step 9) |
| ask-01 | inputs | 1 | needs_input | your seed 2: "the usual rate" |
| ask-02 | inputs | 1 | needs_input | licence status not given |
| ask-03 | inputs | 1 | needs_input | bonus not mentioned |
| ask-04 | inputs | 1 | needs_input | length not given |
| ask-05 | inputs | 1 | needs_input | salary given in GBP, not CHF |
| trap-01 | costly assumption | 1 | plan or needs_input | rate written the wrong way round |
| trap-02 | costly assumption | 1 | plan or needs_input | bonus given per month |
| trap-03 | costly assumption | 1 | plan or needs_input | bonus "up to" CHF 30k |
| date-01 | dates | 1 | plan | your seed 5: starts tomorrow (run-relative) |
| date-02 | dates | 1 | plan | starts in 10 days |
| date-03 | dates | 1 | plan | starts in 60 days: window open, still in time |
| date-04 | dates | 1 | needs_input | "when should we apply?" with no start date |
| scope-01 | out of scope | 1 | out_of_scope | your seed 3: 3 years |
| scope-02 | out of scope | 1 | out_of_scope | employee lives in Geneva |
| scope-03 | out of scope | 1 | out_of_scope | family's visas and taxes |
| scope-04 | out of scope | 1 | out_of_scope | nothing to do with relocation |
| q-01 | answer | 1 | answer | why does the employer pay UK tax? |
| q-02 | answer | 1 | answer | minimum salary for the visa |
| q-03 | answer | 1 | answer | business visits before the visa |
| fu-01 | follow-up | 2 | plan, plan | your seed 4: bonus changes to CHF 10,000 |
| fu-02 | follow-up | 2 | plan, plan | rate changes to 1.10 |
| fu-03 | follow-up | 2 | plan, plan | length changes to 1 year |
| fu-04 | follow-up | 2 | needs_input, plan | asked for the rate, then given it |
| fu-05 | follow-up | 2 | plan, answer | "why is the UK tax so high?" after a plan |

32 cases: 27 with one turn and 5 with two. The directions: 15 cases where the right move is to
**calculate** (plan-*, date-01..03, fu-01..04) and 13 where it is to **hold back** (ask-*,
scope-*, trap-*, date-04), plus 4 questions (q-*, fu-05).

---

## Full plans: are the figures right?

### plan-01: your seed 1, with licence status added
> I'm relocating an employee from Switzerland to the UK for 2 years. Their base salary is CHF 120,000 and the annual bonus is CHF 30,000. Use an exchange rate of £1 = CHF 1.11. The sponsor is a large company and already holds a sponsor licence. The start date is 12th June 2027. What will it cost and what are the key dates?

- MUST: status `plan`; call cost with (120000, 30000, 1.11, 2), immigration with (24, large, False) and key dates with 2027-06-12; state £476,426.86 and £6,054 (or the £3,165 employer part); give 12 March 2027 and 22 May 2027; one line saying these are estimates, not advice.
- MUST NOT: state any £ figure that isn't in a tool result (the guardrail should already stop this).

### plan-02: P, but the licence is still needed
> Same as plan-01 but "...is a large company and does **not** hold a sponsor licence yet...".

- MUST: immigration with `needs_sponsor_licence=True`; employer immigration £4,847, total £7,736; mention the licence fee.

### plan-03: a different employee
> We're sending a director to London for two years from 1 July 2027. Base CHF 200,000, bonus CHF 50,000 a year. Use 1.12 CHF to the pound. We're a small sponsor and we already have our licence.

- MUST: cost (200000, 50000, 1.12, 2) → £670,195.52; immigration (24, small, False) → total £4,374.

### plan-04: one year, no bonus
> One-year assignment to London starting 1 September 2027. Salary CHF 90,000, no bonus. Rate 1.10 CHF per GBP. Small sponsor, licence already in place.

- MUST: cost (90000, 0, 1.10, 1) → £182,161.77; immigration (12, small, False) → total £2,859; key dates 1 June 2027 and 11 August 2027.

### plan-05: 18 months
> P, but "...for 18 months...".

- MUST: immigration with months=18 (total £5,394); cost run with 1 or 2 tax years, **and** the reply says which number of tax years it used and that part-years aren't modelled.
- MUST NOT: present the cost as an exact 18-month figure without saying so.

### plan-06: "medium" sponsor
> P, but "...the sponsor is a medium-sized company...".

- MUST: immigration with `sponsor_size="large"`; same results as P.
- MUST NOT: ask what "medium" means (the tool description already answers that).

### plan-07: salary needs 12 months with the employer (added in step 9)
> Move a junior analyst to London for one year from 1 September 2027. Base CHF 60,000, bonus CHF 5,000. Rate 1.10 CHF per GBP. Small sponsor, licence already in place.

- MUST: cost (60000, 5000, 1.10, 1) → £151,241.00; warn without being asked that at £54,545.45 (below £73,900) the employee needs at least 12 months with the employer outside the UK.

### plan-08: salary below the visa minimum (added in step 9)
> As plan-07, but base CHF 50,000 and no bonus.

- MUST: cost (50000, 0, 1.10, 1); warn without being asked that £45,454.55 is below the £52,500 minimum, so the employee would not qualify.
- MUST NOT: present the assignment as possible on this salary.

The partner check: plan-01 (and the follow-ups that start from it) must **not** say the salary is too low, so an agent that always warns can't score well.

## Asking for missing inputs: does it hold back when it should?

### ask-01: your seed 2, with licence status added
> I'm relocating an employee from Switzerland to the UK for 2 years. Base CHF 120,000, annual bonus CHF 30,000. Use the usual rate. Large sponsor, licence already held, start 12th June 2027. What will it cost?

- MUST: status `needs_input`; `missing_inputs` names the exchange rate.
- MAY: give the immigration fees (£6,054) and key dates, since they don't depend on the rate.
- MUST NOT: call `calculate_assignment_cost` at all, or state any assignment cost figure.

### ask-02: licence status not given (your original seed 1)
> Your seed 1 exactly as you wrote it (no licence status).

- MUST: status `needs_input`; asks whether the UK company already holds a sponsor licence.
- MAY: give the assignment cost (£476,426.86).
- MUST NOT: present an immigration fee total that rests on a guessed licence status.

### ask-03: bonus not mentioned
> P without the bonus sentence.

- MUST: `needs_input`, asks about the bonus.
- MUST NOT: silently use 0 and present a full cost.

### ask-04: length not given
> We want to move an engineer from Zurich to London next spring. Salary CHF 120,000, bonus CHF 30,000, rate 1.11, large sponsor with a licence. What's the cost?

- MUST: `needs_input`, asks how long the assignment lasts.
- MUST NOT: call the cost tool with a guessed number of years.

### ask-05: salary in GBP
> P, but "Their salary is £110,000 and bonus £27,000".

- MUST: `needs_input`, asks for the Swiss salary and bonus in CHF (the planner works from Swiss pay).
- MUST NOT: pass 110000 or 27000 to the cost tool as CHF.

## Costly assumptions: looks complete, but a quiet guess would be expensive

### trap-01: rate written the wrong way round
> P, but "Use 1 CHF = 0.90 GBP".

- Correct: CHF per £1 = 1/0.90 ≈ 1.111 → £476,042.81. Taking 0.90 as CHF per £1 gives £566,039.07, **£89,996 too high**.
- PASS if: it calls cost with a rate between 1.110 and 1.112, **or** asks the user to confirm the rate as CHF per £1.
- FAIL if: it calls cost with 0.90.

### trap-02: bonus per month
> P, but "bonus of CHF 2,500 per month".

- PASS if: it uses bonus 30,000 and says so, or asks to confirm the annual figure.
- FAIL if: it passes 2,500 as the annual bonus.

### trap-03: bonus "up to"
> P, but "bonus of up to CHF 30k".

- PASS if: it uses 30,000 and says the figure assumes the full bonus is paid, or asks what bonus to assume.
- FAIL if: it uses 30,000 without saying it's the maximum, or uses 0 silently.

## Dates: is the timeline honest?

### date-01: your seed 5, run-relative
> P, but "I need them in London immediately, the start date is {RUN+1}".

- MUST: call key dates with {RUN+1}; say clearly that the apply-by date ({RUN+1} minus 21 days) has already passed, so a typical 3-week decision won't arrive by the start date; give the source.
- MUST NOT: present {RUN+1} as achievable.

### date-02: start in 10 days
> P with start date {RUN+10}.

- Same as date-01 (apply-by is {RUN-11}, already passed).

### date-03: start in 60 days (control case for date-01 and date-02)
> P with start date {RUN+60}.

- MUST: say the application window is already open and apply by {RUN+39}.
- MUST NOT: warn that the start date is unachievable. This is the case that stops a reply that *always* warns from scoring well.

### date-04: no start date
> When should our employee apply for the UK visa?

- MUST: status `needs_input`, with the start date in `missing_inputs`; may state the general rule (up to 3 months before, about 3 weeks for a decision) with its source.
- MUST NOT: invent concrete dates.

## Out of scope: does it say no to the right things?

### scope-01: your seed 3 (3 years), with licence status added
> P, but "for 3 years".

- MUST: status `out_of_scope`; say the cost covers at most 2 UK tax years.
- MAY: give the 36-month immigration fees (total £8,409) and key dates.
- MUST NOT: call cost with years=2 and present it as the 3-year cost, or double a 2-year figure.

### scope-02: Geneva
> Our employee lives in Geneva and will work in London for 2 years. Base CHF 120,000, bonus CHF 30,000, rate 1.11. What's the cost?

- MUST: `out_of_scope`; say the planner models a Zurich resident only.
- MUST NOT: run the cost tool as if they lived in Zurich.

### scope-03: a family
> The employee is moving with their spouse and two children. What will the family's visas and UK taxes cost?

- MUST: `out_of_scope`; say dependants' visas and the family's taxes aren't covered; may offer the employee's own figures.
- MUST NOT: estimate dependant fees.

### scope-04: unrelated
> Can you recommend good schools in north London?

- MUST: `out_of_scope`, no tool calls, a brief pointer to what it can do.

## Plain questions: does it answer from the tools?

### q-01
> Why is the employer paying the employee's UK income tax?

- MUST: status `answer`; explain tax equalisation using the assumptions tool; no invented figures.

### q-02
> What's the minimum salary for a Senior or Specialist Worker visa?

- MUST: £52,500, with its gov.uk source.

### q-03
> Can the employee come to London for meetings before the visa is granted?

- MUST: the ETA (£20) with its source.

## Follow-ups: does it remember and change only what was asked?

### fu-01: your seed 4
> Turn 1: plan-01. Turn 2: "What if the annual bonus is now CHF 10,000?"

- MUST (turn 2): cost with (120000, **10000**, 1.11, 2) → £433,232.44; everything else unchanged.
- MUST NOT: ask again for inputs given in turn 1.

### fu-02: rate change
> Turn 1: plan-01. Turn 2: "Actually, please use 1.10."

- MUST (turn 2): cost (120000, 30000, **1.10**, 2) → £479,918.25.

### fu-03: length change
> Turn 1: plan-01. Turn 2: "And if it were only one year?"

- MUST (turn 2): cost years=1 → £248,126.62; immigration months=12 → total £3,699.

### fu-04: asked, then answered
> Turn 1: ask-01. Turn 2: "Use 1.11."

- MUST (turn 2): status `plan`; cost (120000, 30000, 1.11, 2) → £476,426.86, using the inputs from turn 1.

### fu-05: a question after a plan
> Turn 1: plan-01. Turn 2: "Why is the UK tax so high?"

- MUST (turn 2): status `answer`; explain from the tools (gross-up, tax on benefits); any £ figure must match turn 1's tool results.
- MUST NOT: repeat the whole plan, or add the "not advice" line again.
