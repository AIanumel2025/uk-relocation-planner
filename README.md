# UK Relocation Planner
A full stack application used by companies to estimate the cost and timelines needed to relocate employees to other countries

## Functionality
Tells a company how much an international assignment for its employee will cost each year, how long and how much the immigration process entails. The case is a Swiss employee sent from Switzerland to work in London for two years (which is two full UK tax years, 2026/27 and 2027/28). 

## Demo
[Watch the walkthrough on Loom](https://www.loom.com/share/82f73d419a624f46a85c97df5bddd737)

## Cost Estimate
---
The user enters their base salary, bonus(es), currency rates and the duration of the assignment. The application then outputs what that assignment is going to cost the company per year, and in total.

It utilises the following process:
1. Starts with the employee's typical home pay (including bonus) in Switzerland
2. It adds the assignment benefits (such as housing, relocation, moving costs and temporary housing). These cost the company money and some of these benefits count as taxable income in the UK.
3. It then calculates the UK income tax the employer pays on the assignment pay (typical home pay) plus the taxable benefits. That payment is in itself taxable, so the tool keeps recalculating until the figure settles.
4. It subtracts the hypothetical Swiss income tax and social security. This is because the employee would have paid Swiss tax at home, and so the company still takes that amount out of their pay. The company doesn't have to pay that out, so it ends up reducing the cost.

The output is a table divided into 5 sections, for each year, in the order listed above. It shows the total employer cost per year and over the entire assignment, as a figure and as a multiple of home pay, with the assumptions listed and the working shown. The tool also states which country’s social security applies during the assignment and explains the rule.

## Immigration
---
On this tab the move's itinerary details are outlined as follows:
1. The work permit the employee needs
2. Whether a business visit before the assignment needs a visa
3. Passport requirements
4. How long and how much it all takes

Across both tabs:
1. Every tax rule and immigration requirement carries a link to the official government, tax authority or regulator page for source verification.
2. Bad or missing input would return a readable error, not a crash.
3. The exchange rate (£1 = CHF 1.10) is an input, not a constant.

## Requirements
1. Python 3 (but tested with python 3.14.6)
2. Django 6.1.3
3. SQLite
4. Next.js
5. React (JavaScript) (installed by npm install in frontend/)
6. pip and venv
7. A web browser
8. Node.js 20.9 or newer (tested with v26.8.2)

## How to Install and Run
You need two terminals, one for the backend and the other for the frontend. Please keep both running.

### 1. Getting the code
```
git clone https://github.com/AIanumel2025/uk-relocation-planner.git
cd uk-relocation-planner
```
### 2. Run the Back end (terminal 1)
From the repo root:
On Mac:
```
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python3 manage.py migrate
python3 manage.py runserver
```

On Windows:
```
py -3.14 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```
API runs on http://127.0.0.1:8000. Django must stay on port 8000, because the front end forwards its requests there.

### 3. Front end (terminal 2)
```
cd uk-relocation-planner/frontend

npm install
npm run dev
```
Open http://localhost:3000 and run the application.

## Test
Utilise `python3 manage.py test` to run tests for the following:
1. Cost calculations
2. Swiss conversions and deductions
3. Immigration costs
4. Immigration views
5. Cost views

On Windows, utilise `python manage.py test`. Run from the repo root with the virtual environment active.

## AI Agent
The `agent/` folder turns the calculators into tools for an AI agent built with PydanticAI and Claude. You can then ask in plain English, for example: "A Zurich employee on CHF 180,000 plus a CHF 20,000 bonus moves to London for 2 years. What will it cost, and when should we apply?" The agent picks the inputs, calls the existing tested calculators, and never works out a figure itself.

How it is built:
- **Tools** (`tools.py`): thin wrappers around the calculators, plus the key visa dates for a start date.
- **Instructions** (`instructions.py`): what the agent covers, which inputs it must ask for, and what is out of scope.
- **Checked answers** (`guardrails.py`, `output.py`): every £ amount in an answer must match a tool result, or the agent is sent back to fix it. The figures shown in the app come straight from the tools, never from the model.
- **Proactive warnings** (`warnings.py`): code flags an apply-by date that has passed or is close, and a salary below the visa thresholds; the agent mentions them unprompted.
- **Conversation memory** (`conversations.py`): follow-up questions ("what if the bonus is CHF 10,000?") reuse earlier inputs, up to 20 questions per conversation.

1. Sign in to the Claude API with `ant auth login` (or set `ANTHROPIC_API_KEY`). Calls need credits on your Claude Console account.
2. Check the tools for free (no API calls): `python3 -m agent.try_tools`
3. Ask the agent a real question: `python3 -m agent.core`, or chat in the terminal with `python3 manage.py chat`
4. Or use the **Ask the agent** tab in the web app (run the back end and front end as above). The agent's written answer appears on the left; any warnings, the cost table, immigration fees and key dates beside it come straight from the calculators. A full plan can take up to a minute.

The agent tests in `agent/tests.py` use a stand-in model, so `python3 manage.py test` needs no credits.

### Eval
`agent/evals/` measures how well the agent answers: 32 conversations (`cases.md`) covering correct figures, asking for missing inputs, costly assumptions, honest timelines, warnings, refusing out-of-scope requests and follow-ups. Each reply is checked by code (status, tool inputs, £ figures, dates), and a judge model checks a few claims about the wording.

- Check the eval itself, for free: `python3 manage.py run_eval --fake oracle` (a scripted perfect agent: should score 100%) and `--fake null` (an agent that answers nothing: should score 0%).
- Run it for real (uses API credits): `python3 manage.py run_eval --reps 2 --approve-harness`. Results go to `.claude/hillclimb/agent-chat/baseline/`, with one trace per conversation; run the same command again to resume.

## Deployment (in progress)
The app is being prepared to run on one small AWS server, with Neon as the database. Locally nothing changes: with no settings, Django runs in development mode with SQLite. On the server, settings come from environment variables, listed in `.env.example`:
- `DJANGO_DEBUG=false`, `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`: production mode (Django refuses to start in production without a secret key).
- `DATABASE_URL`: the Neon Postgres connection string.
- `CLAUDE_PROVIDER`: `anthropic` (the Claude API, billed by your Claude Console account), `bedrock` (Claude in Amazon Bedrock, billed through your AWS account) or `aws` (Claude Platform on AWS). See `agent/claude_client.py`.

### Security
- **One password for the whole site.** Caddy asks every visitor for it, on every page, the API and the admin. `.env` holds only its hash (see `.env.example`).
- **Usage limits on the agent** (`agent/limits.py`): 20 questions an hour and 60 a day per connection, and the whole site stops answering once the day's estimated Claude usage reaches $3 (it resets at midnight UTC). Every limit is a setting in `.env`. IP addresses are stored only as one-way hashes.
- **Only JSON requests reach the agent**, so another website can't use a visitor's remembered password to spend your credits.
- Security headers, a 1 MB request limit, and a 20-question cap per conversation.

### Running it in Docker
The whole app runs in three containers (`docker-compose.yml`): Django served by gunicorn, Next.js, and Caddy in front (HTTPS with an automatic certificate, or plain http on your Mac). To try it on your Mac with Docker Desktop:
1. `cp .env.example .env`, then set `SITE_ADDRESS=:80`, `SITE_USER` and `SITE_PASSWORD_HASH`, `DJANGO_ALLOWED_HOSTS=localhost`, `DJANGO_CSRF_TRUSTED_ORIGINS=http://localhost`, a `DJANGO_SECRET_KEY`, and `DATABASE_URL` (your Neon connection string). `.env` is git-ignored: never commit it.
2. `docker compose up -d --build`, then open http://localhost
3. Logs: `docker compose logs -f`. Stop: `docker compose down`

## Assumptions
1. The brief can be cited
2. The cost and immigration tabs reset when you switch tabs; the agent tab keeps its conversation (saved in the browser) until you start a new one
3. The UK subsidiary already holds a sponsor licence

## Use of AI
Claude was used for the following research purposes:
1. Detailed research into the UK tax and immigration rules
2. To understand concepts such as tax equalisation, gross-up, tax-on-tax and the UK tax rates, and how to apply them to my code
3. To derive information from official sources, such as HMRC manuals, ESTV, Zurich tax office, BSV, gov.uk
4. Research on Hypothetical tax deductions, Swiss social security rates and contributions (AHV/IV/EO and ALV), Zurich and Swiss Federal Tax
5. Researched all elements of Swiss tax, including Swiss tax tables, social security rules and deductions, as related to the case.
6. Research on the UK Senior/Specialist Worker route, including the visa fee, healthcare surcharge, sponsor licence, certificate of sponsorship and immigration skills charge (source: gov.uk page)
7. Research on passport and entry rules for a Swiss national. That includes business-visit ETA and eligibility conditions.