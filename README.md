# UK Relocation Planner
A full stack application used by companies to estimate the cost and timelines needed to relocate employees to other countries

## Functionality
Tells a company how much an international assignment for its employee will cost each year, how long and how much the immigration process entails. The case is a Swiss employee sent from Switzerland to work in London for two years (which is two full UK tax years, 2026/27 and 2027/28). 

## Demo
Demonstration linked here

### Cost Estimate
---
The user enters their home, host country details, together with their salary, bonus(es) and assignment benefits. The application then outputs what that assignment is going to cost the company per year, and in total.

It utilises the following process:
1. Starts with the employee's typical home pay (including bonus) in Switzerland
2. It adds the assignment benefits (such as housing, relocation, moving costs and temporary housing). These cost the company money and some of these benefits count as taxable income in the UK.
3. It then calculates the UK income tax the employer pays on the assignment pay (typical home pay) plus the taxable benefits. That payment is in itself taxable, so the tool keeps recalculating until the figure settles.
4. It subtracts the hypothetical Swiss income tax and social security. THis is because the employee would have paid Swiss tax at home, and so the company still takes that amount out of their pay. The company doesnt have to pay that out, so it ends up reducing the cost.

The output is a table divided into 4 sections, for each year, in the order listed above. It shows the total employer cost per year and over the entire assignment, as a figure and as a multiple of home pay, with the assumptions listed and the working shown. The tool also states which country’s social security applies during the assignment and explains the rule.

### Immigration
---
On this tab the move's itenerary details are outlined as follows:
1. The work permit the employee needs
2. Whether a business visit before the assignment needs a visa
3. Passport requirements
4. How long and how much it all takes

Across both tabs:
1. Every tax rule and immigration requirement carries a link to the official government, tax authority or regulator page for source verification.
2. Bad or missing input would return a readable error, not a crash.
3. The exchange rate (£1 = CHF 1.10) is an input, not a constant.

## Requirements
1. Python 3.14 (but tested with python 3.14.6)
2. Django 6.1.3
3. SQLite
4. Next.js
5. React and TypeScript (installed by npm install in frontend/)
6. pip and venv
7. A web browser
8. Node.js

## How to Install
```
git clone https://github.com/AIanumel2025/uk-relocation-planner.git
cd uk-relocation-planner

python3.14 -m venv venv
source venv/bin/activate

pip install -r requirements.txt

python3 manage.py migrate
python3 manage.py runserver
```

## Test
Utilise python3 `manage.py test` to run tests on the uk income tax function. Also, run from the repo root with the virtual environment active.

## Use of AI
Claude was used for the following research purposes:
1. Detailed research into the UK tax and immigration rules
2. To understand concepts such as tax equalisation, gross-up, tax-on-tax and the UK tax rates, and how to apply them correctly
3. To derive information from official sources, such as HMRC manuals, ESTV, Zurich tax office, BSV, gov.uk
4. Research on Hypothetical tax deductions, Swiss social security rates and contributions (AHV/IV/EO and ALV), Zurich and Swiss Federal Tax
4. Researched all elements of Swiss tax, including Swiss tax tables, social security rules and deductions, as related to the case.
5. Research on the UK Senior/Specialist Worker route, including the visa fee, healthcare surcharge, sponsor licence, certificate of sponsorship and immigration skills charge (source: gov.uk page)
6. Research on passport and entry rules for a Swiss national. That includes business-visit ETA and eligibility conditions.