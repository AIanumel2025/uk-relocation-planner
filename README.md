# UK Relocation Planner
A full stack application used by companies to estimate the cost and timelines needed to relocate employees to other countries

## Functionality
Tells a company how much an international assignment for its employee will cost each year, how long and how much the immigration process entails. The case is a Swiss employee sent from Switzerland to work in London for two years (which is two full UK tax years, 2026/27 and 2027/28). 

### Cost Estimate
---
The user enters their home, host country details, together with their salary, bonus(es) and assignment benefits. The application then outputs what that assignment is going to cost the company per year, and in total.

It utilises the following process:
1. Starts with the employee's typical home pay (including bonus) in Switzerland
2. It adds the assignment benefits (such as housing, relocation, moving costs and temporary housing). These cost the company money and some of these benefits count as taxable income in the UK.
3. It then calculates the UK income tax the employer pays on the assignment pay (typical home pay + benefits). That payment is in itself taxable, so the tool keeps recalculating until the figure settles.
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
2. Django
3. SQLite
4. Next.js
5. React and TypeScript (installed by npm install in frontend/)
6. pip and venv
7. A web browser

## Use of AI
Utilised Claude for a detailed research into the UK tax and immigration rules. Aside this, all code used in this repo is my own