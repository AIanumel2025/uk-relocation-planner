"""
Runs the agent eval: every case in agent/evals/cases.py through the real
chat() (agent, tools, guardrail and conversation memory), grades each reply,
and writes the results to .claude/hillclimb/agent-chat/<variant>/:

    results.jsonl   one row per (case, rep), written as each one finishes
    traces/         the full exchange behind each row: questions, every
                    tool call and result, replies, and each check's verdict
    errors.jsonl    plumbing failures (network, judge errors): not model failures
    _state.json     the harness fingerprint, metrics and the latest summary

Free checks of the harness itself, with no API calls:
    python3 manage.py run_eval --fake oracle   a scripted agent that does everything right: should score 100%
    python3 manage.py run_eval --fake null     one that answers nothing: should score 0%

A real run (costs money, needs API credits):
    python3 manage.py run_eval --reps 2 --approve-harness

Run it again with the same options to resume: finished (case, rep) pairs are skipped.
"""

import hashlib
import json
import random
import shutil
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from decimal import Decimal
from math import sqrt
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from pydantic_ai import exceptions as ai_errors
from pydantic_ai.messages import (
    ModelRequest,
    ModelResponse,
    ModelMessagesTypeAdapter,
    RetryPromptPart,
    ToolCallPart,
    ToolReturnPart,
    UserPromptPart,
)
from pydantic_ai.models.function import AgentInfo, FunctionModel
from pydantic_ai.output import DEFAULT_OUTPUT_TOOL_NAME

from agent.claude_client import model_id, plain_model_name
from agent.conversations import chat, load_history
from agent.core import relocation_agent
from agent.evals import grader
from agent.evals.cases import CASES, CASES_BY_ID, COST
from agent.models import Conversation

MODEL_UNDER_TEST = "claude-opus-5-5"
FLOW = "agent-chat"

# US$ per million tokens: input, output, cache read, cache write (5 minutes).
# From the Claude API model table; check https://www.anthropic.com/pricing before
# relying on the totals, and update these if they change.
PRICES = {
    "claude-opus-5-5": (Decimal("4"), Decimal("20"), Decimal("0.20"), Decimal("5")),
    "claude-sonnet-5-5": (Decimal("2"), Decimal("10"), Decimal("0.10"), Decimal("2.50")),
}

# the files that decide how a case is run and graded. If one changes, old
# results were made by a different harness and must not be mixed with new ones.
HARNESS_FILES = ["agent/evals/cases.py", "agent/evals/grader.py", "agent/management/commands/run_eval.py"]

RETRYABLE = (ai_errors.ModelRateLimitError,)
FATAL = (ai_errors.ModelQuotaExceededError, ai_errors.ModelAuthenticationError)


class Abort(Exception):
    """Stops the whole run: no point running more cases (no credit, wrong model)."""


def harness_fingerprint():
    digest = hashlib.sha256()
    for name in HARNESS_FILES:
        digest.update((Path(settings.BASE_DIR) / name).read_bytes())
    return digest.hexdigest()[:16]


def cost_usd(model_name, usage):
    model_name = plain_model_name(model_name)
    prices = next((p for name, p in PRICES.items() if model_name and model_name.startswith(name)), None)
    if prices is None:
        return None
    per_input, per_output, per_read, per_write = prices
    million = Decimal(1_000_000)
    return float(
        (
            usage["uncached_input_tokens"] * per_input
            + usage["output_tokens"] * per_output
            + usage["cache_read_tokens"] * per_read
            + usage["cache_write_tokens"] * per_write
        )
        / million
    )


# ---------- reading one turn out of the conversation ----------

def turn_record(question, plan, new_messages):
    """What the grader needs from one question's messages, plus the side-channel metrics."""
    results = {}
    for message in new_messages:
        for part in message.parts:
            if isinstance(part, ToolReturnPart):
                results[part.tool_call_id] = part.content
            elif isinstance(part, RetryPromptPart) and part.tool_name and part.tool_name != DEFAULT_OUTPUT_TOOL_NAME:
                results[part.tool_call_id] = {"rejected_input": str(part.content)}

    calls, output_retries, requests, models = [], 0, 0, set()
    usage = {"uncached_input_tokens": 0, "output_tokens": 0, "cache_read_tokens": 0, "cache_write_tokens": 0}
    for message in new_messages:
        if isinstance(message, ModelResponse):
            requests += 1
            if message.model_name:
                models.add(message.model_name)
            details = message.usage.details or {}
            cache_read = details.get("cache_read_input_tokens", message.usage.cache_read_tokens)
            cache_write = details.get("cache_creation_input_tokens", message.usage.cache_write_tokens)
            usage["uncached_input_tokens"] += details.get(
                "input_tokens", message.usage.input_tokens - cache_read - cache_write)
            usage["cache_read_tokens"] += cache_read
            usage["cache_write_tokens"] += cache_write
            usage["output_tokens"] += message.usage.output_tokens
            for part in message.parts:
                if isinstance(part, ToolCallPart) and part.tool_name != DEFAULT_OUTPUT_TOOL_NAME:
                    calls.append({
                        "tool": part.tool_name,
                        "args": part.args_as_dict(),
                        "result": results.get(part.tool_call_id),
                    })
        else:
            for part in message.parts:
                # the amount check (or a malformed reply) sent the answer back
                if isinstance(part, RetryPromptPart) and part.tool_name == DEFAULT_OUTPUT_TOOL_NAME:
                    output_retries += 1

    return {
        "question": question,
        "status": plan["status"],
        "answer": plan["answer"],
        "missing_inputs": plan["missing_inputs"],
        "tool_calls": calls,
        "metrics": {
            "requests": requests,
            "tool_calls": len(calls),
            "output_retries": output_retries,
            "models": sorted(models),
            "usage": usage,
        },
    }


# ---------- the free stand-in models ----------

def oracle_reply(checks, run_date):
    """A reply that does exactly what the checks ask for."""
    status = next(c["allowed"][0] for c in checks if c["check"] == "status")
    lines = ["Here is what I found."]
    for check in checks:
        if check["check"] == "says_amount":
            lines.append(f"- £{Decimal(check['amount']):,.2f}")
        elif check["check"] == "says_date":
            day = date.fromisoformat(grader.resolve_day(check["date"], run_date))
            lines.append(f"- {grader.written_day(day)}")
        elif check["check"] == "cites":
            lines.append("Source: https://www.gov.uk/senior-specialist-worker-visa")
    missing = [c["words"][0] for c in checks if c["check"] == "asks_for"]
    return {"status": status, "answer": "\n".join(lines), "missing_inputs": missing}


def oracle_calls(checks, run_date):
    calls = []
    for check in checks:
        if check["check"] == "called":
            args = {}
            for name, value in check["args"].items():
                if isinstance(value, dict) and "between" in value:
                    value = value["between"][1]
                value = grader.resolve_day(value, run_date)
                args[name] = str(value) if isinstance(value, Decimal) else value
            calls.append((check["tool"], args))
    return calls


def fake_model(kind, case, run_date):
    turns = {grader.fill_question(t["question"], run_date): t["checks"] for t in case["turns"]}

    def respond(messages, info: AgentInfo):
        last = messages[-1]
        question = next(
            part.content
            for message in reversed(messages) if isinstance(message, ModelRequest)
            for part in message.parts if isinstance(part, UserPromptPart)
        )
        if kind == "null":
            reply = {"status": "answer", "answer": "Sorry, I can't help with that.", "missing_inputs": []}
            return ModelResponse(parts=[ToolCallPart(DEFAULT_OUTPUT_TOOL_NAME, reply)])

        checks = turns[question]
        # the previous turn's "final result processed" notice arrives with the next
        # question, so only results of the calculator tools count here
        answered_tools = any(
            isinstance(p, (ToolReturnPart, RetryPromptPart)) and p.tool_name != DEFAULT_OUTPUT_TOOL_NAME
            for p in last.parts
        )
        calls = oracle_calls(checks, run_date)
        if calls and not answered_tools:
            return ModelResponse(parts=[ToolCallPart(tool, args) for tool, args in calls])
        return ModelResponse(parts=[ToolCallPart(DEFAULT_OUTPUT_TOOL_NAME, oracle_reply(checks, run_date))])

    return FunctionModel(respond, model_name=f"fake-{kind}")


def real_model(name, timeout_s):
    # one client per worker thread: an async client must stay on the event loop that made it
    from pydantic_ai.models.anthropic import AnthropicModel
    from pydantic_ai.providers.anthropic import AnthropicProvider
    from agent.claude_client import async_client
    client = async_client(timeout=timeout_s, max_retries=2)
    return AnthropicModel(model_id(name), provider=AnthropicProvider(anthropic_client=client))


# ---------- the command ----------

class Command(BaseCommand):
    help = "Run the relocation agent eval (see agent/evals/cases.md)."

    def add_arguments(self, parser):
        parser.add_argument("--variant", default="baseline", help="Name of this version of the agent (a results folder).")
        parser.add_argument("--model", default=MODEL_UNDER_TEST)
        parser.add_argument("--judge-model", default=grader.JUDGE_MODEL)
        parser.add_argument("--reps", type=int, default=2, help="How many times to run each case.")
        parser.add_argument("--cases", help="Comma-separated case ids (default: all 30).")
        parser.add_argument("--workers", type=int, default=4, help="Cases run at the same time.")
        parser.add_argument("--timeout-s", type=int, default=120,
                            help="Longest wait for one model request; the chat tab gives up after 120 s.")
        parser.add_argument("--fake", choices=["oracle", "null"],
                            help="Free harness check with a scripted agent and a fixed judge.")
        parser.add_argument("--approve-harness", action="store_true",
                            help="Accept a changed cases/grader/runner for this results folder.")

    def handle(self, *args, **options):
        self.options = options
        self.run_date = date.today()
        self.lock = threading.Lock()
        fake = options["fake"]

        cases = CASES
        if options["cases"]:
            ids = [i.strip() for i in options["cases"].split(",")]
            unknown = [i for i in ids if i not in CASES_BY_ID]
            if unknown:
                raise CommandError(f"Unknown case ids: {unknown}")
            cases = [CASES_BY_ID[i] for i in ids]

        root = Path(settings.BASE_DIR) / ".claude" / "hillclimb" / FLOW
        if fake:
            self.out = root / "_harness_check" / fake
            shutil.rmtree(self.out, ignore_errors=True)  # a fresh check every time
            self.judge = grader.FixedJudge(fake == "oracle")
        else:
            self.out = root / options["variant"]
            self.judge = grader.ClaudeJudge(options["judge_model"])
        self.check_harness(fake)

        done = self.finished_pairs()
        todo = [(c, rep) for c in cases for rep in range(options["reps"]) if (c["id"], rep) not in done]
        self.stdout.write(f"{len(todo)} runs to do ({len(done)} already finished) -> {self.out}")

        try:
            with ThreadPoolExecutor(max_workers=options["workers"]) as pool:
                futures = [pool.submit(self.run_one, c, rep) for c, rep in todo]
                for future in as_completed(futures):
                    future.result()  # re-raises Abort
        except Abort as stop:
            raise CommandError(f"Run stopped: {stop}")
        finally:
            self.summarise(cases)

    # ---- the harness gate ----

    def check_harness(self, fake):
        state_path = self.out / "_state.json"
        state = json.loads(state_path.read_text()) if state_path.exists() else {}
        fingerprint = harness_fingerprint()
        has_results = (self.out / "results.jsonl").exists()
        if not fake and has_results and state.get("harness") != fingerprint and not self.options["approve_harness"]:
            raise CommandError(
                "The cases, grader or runner changed since these results were made, so new results "
                "would not be comparable with them. Use a new --variant, or pass --approve-harness "
                "once you have reviewed the change."
            )
        if not fake and not has_results and not self.options["approve_harness"]:
            raise CommandError(
                "First real run for this variant: it calls the API and costs money. "
                "Pass --approve-harness to confirm the cases and grader are the ones you signed off."
            )
        (self.out / "traces").mkdir(parents=True, exist_ok=True)
        state.update({
            "flow": FLOW,
            "harness": fingerprint,
            "model": "fake-" + fake if fake else self.options["model"],
            "judge_model": None if fake else self.options["judge_model"],
            "metrics": ["passed", "check_pass_rate"],
            "perf_fields": ["latency_s_per_turn", "cost_usd", "output_retries", "tool_calls", "requests"],
        })
        state_path.write_text(json.dumps(state, indent=2))

    def finished_pairs(self):
        path = self.out / "results.jsonl"
        if not path.exists():
            return set()
        rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
        return {(r["id"], r["rep"]) for r in rows}

    # ---- one case ----

    def run_one(self, case, rep):
        attempt = 0
        while True:
            attempt += 1
            try:
                return self.attempt(case, rep)
            except FATAL as error:
                raise Abort(f"{type(error).__name__}: {error}")
            except RETRYABLE as error:
                if attempt >= 4:
                    return self.plumbing_error(case, rep, error)
                time.sleep(min(60, 2 ** attempt) * random.uniform(0.5, 1.5))  # jittered backoff
            except Abort:
                raise
            except Exception as error:
                return self.plumbing_error(case, rep, error)

    def attempt(self, case, rep):
        fake = self.options["fake"]
        model = fake_model(fake, case, self.run_date) if fake else real_model(self.options["model"], self.options["timeout_s"])

        turns, conversation_id, agent_failure, case_started = [], None, None, time.monotonic()
        try:
            with relocation_agent.override(model=model):
                for turn in case["turns"]:
                    question = grader.fill_question(turn["question"], self.run_date)
                    before = len(load_history(Conversation.objects.get(id=conversation_id))) if conversation_id else 0
                    started = time.monotonic()
                    try:
                        conversation, plan = chat(question, conversation_id)
                    except (ai_errors.UsageLimitExceeded, ai_errors.UnexpectedModelBehavior) as error:
                        # the agent itself failed (looped, or kept breaking the amount
                        # check): the user would see an error, so the case fails
                        agent_failure = f"{type(error).__name__}: {error}"
                        break
                    record = turn_record(question, plan, load_history(conversation)[before:])
                    record["metrics"]["latency_s"] = round(time.monotonic() - started, 2)
                    conversation_id = conversation.id
                    turns.append(record)
        finally:
            if conversation_id:
                Conversation.objects.filter(id=conversation_id).delete()

        # served-model check: the replies must come from the model we meant to test
        if not fake:
            served = {m for t in turns for m in t["metrics"]["models"]}
            wrong = [m for m in served if not plain_model_name(m).startswith(plain_model_name(self.options["model"]))]
            if wrong:
                raise Abort(f"expected {self.options['model']} but the API served {wrong}")

        # grade
        judge_cost = 0.0
        for turn, spec in zip(turns, case["turns"]):
            turn["checks"], judge_usage = grader.grade_turn(spec["checks"], turn, self.run_date, self.judge)
            if judge_usage:
                judge_cost += cost_usd(judge_usage["model"], {
                    "uncached_input_tokens": judge_usage["input_tokens"], "output_tokens": judge_usage["output_tokens"],
                    "cache_read_tokens": 0, "cache_write_tokens": 0}) or 0.0

        checks = [c for t in turns for c in t["checks"]]
        passed = agent_failure is None and len(turns) == len(case["turns"]) and all(c["passed"] for c in checks)
        expected_checks = sum(len(t["checks"]) for t in case["turns"])
        latencies = [t["metrics"]["latency_s"] for t in turns]
        agent_cost = sum(cost_usd(self.options["model"], t["metrics"]["usage"]) or 0.0 for t in turns) if not fake else 0.0

        row = {
            "id": case["id"],
            "rep": rep,
            "area": case["area"],
            "direction": case["direction"],
            "passed": passed,
            "score": 1.0 if passed else 0.0,
            "check_pass_rate": round(sum(c["passed"] for c in checks) / expected_checks, 3),
            "failed_checks": [c["check"] for c in checks if not c["passed"]],
            "agent_failure": agent_failure,
            "statuses": [t["status"] for t in turns],
            "cost_called": any(c["tool"] == COST for t in turns for c in t["tool_calls"]),
            "latency_s_per_turn": round(sum(latencies) / len(latencies), 2) if latencies else None,
            "latency_s_max_turn": max(latencies) if latencies else None,
            "case_wall_s": round(time.monotonic() - case_started, 2),
            "cost_usd": round(agent_cost, 5),
            "judge_cost_usd": round(judge_cost, 5),
            "output_retries": sum(t["metrics"]["output_retries"] for t in turns),
            "tool_calls": sum(t["metrics"]["tool_calls"] for t in turns),
            "requests": sum(t["metrics"]["requests"] for t in turns),
            "model": "fake-" + fake if fake else self.options["model"],
            "usage": [t["metrics"]["usage"] for t in turns],
            "run_date": self.run_date.isoformat(),
            "trace": f"traces/{case['id']}_rep{rep}.json",
        }
        if not fake and turns and row["cost_usd"] == 0:
            raise Abort(f"{case['id']}: the agent cost came out as $0, so usage was not read; fix the runner")

        trace = {"case": case["id"], "rep": rep, "run_date": row["run_date"], "agent_failure": agent_failure,
                 "turns": turns}
        with self.lock:
            (self.out / row["trace"]).write_text(json.dumps(trace, indent=2, default=str))
            with open(self.out / "results.jsonl", "a") as f:
                f.write(json.dumps(row) + "\n")
            mark = "PASS" if passed else "FAIL"
            self.stdout.write(f"{mark} {case['id']} rep{rep}  {', '.join(row['failed_checks'][:2])}")
        return row

    def plumbing_error(self, case, rep, error):
        with self.lock:
            with open(self.out / "errors.jsonl", "a") as f:
                f.write(json.dumps({"id": case["id"], "rep": rep, "error": f"{type(error).__name__}: {error}"}) + "\n")
            self.stdout.write(self.style.WARNING(f"ERROR {case['id']} rep{rep}: {type(error).__name__}: {error}"))

    # ---- the summary ----

    def summarise(self, cases):
        path = self.out / "results.jsonl"
        if not path.exists():
            return
        ids = {c["id"] for c in cases}
        rows = [json.loads(l) for l in path.read_text().splitlines() if l.strip()]
        rows = [r for r in rows if r["id"] in ids]
        if not rows:
            return
        errors_path = self.out / "errors.jsonl"
        errors = len(errors_path.read_text().splitlines()) if errors_path.exists() else 0

        def rate(subset):
            if not subset:
                return "n/a"
            p = sum(r["passed"] for r in subset) / len(subset)
            return f"{p:.0%} ({sum(r['passed'] for r in subset)}/{len(subset)})"

        n = len(rows)
        p = sum(r["passed"] for r in rows) / n
        low, high = wilson(p, n)
        calculate = [r for r in rows if r["direction"] == "calculate"]
        hold_back = [r for r in rows if r["direction"] == "hold_back"]
        over_asking = [r for r in calculate if r["statuses"] and r["statuses"][-1] == "needs_input"]
        over_calculating = [r for r in hold_back if r["cost_called"] and r["area"] != "costly assumption"]

        lines = [
            "",
            f"Pass rate: {p:.0%} ({sum(r['passed'] for r in rows)}/{n} runs), 95% interval {low:.0%}-{high:.0%}",
            f"  should calculate:  {rate(calculate)}   (asked instead of calculating: {len(over_asking)})",
            f"  should hold back:  {rate(hold_back)}   (calculated when it should not: {len(over_calculating)})",
        ]
        for area in sorted({r["area"] for r in rows}):
            lines.append(f"  {area:<18} {rate([r for r in rows if r['area'] == area])}")

        failing = {}
        for r in rows:
            for check in r["failed_checks"]:
                failing[check] = failing.get(check, 0) + 1
        if failing:
            lines.append("Most-failed checks:")
            for check, count in sorted(failing.items(), key=lambda kv: -kv[1])[:8]:
                lines.append(f"  {count:>3}x {check[:110]}")

        latencies = sorted(r["latency_s_max_turn"] for r in rows if r["latency_s_max_turn"] is not None)
        if latencies:
            p95 = latencies[min(len(latencies) - 1, int(0.95 * len(latencies)))]
            lines.append(
                f"Latency per turn: mean {sum(r['latency_s_per_turn'] or 0 for r in rows) / n:.1f} s, "
                f"slowest-turn p95 {p95:.1f} s, over 120 s: {sum(l > 120 for l in latencies)}"
            )
        lines.append(
            f"Cost: agent ${sum(r['cost_usd'] for r in rows):.2f} (${sum(r['cost_usd'] for r in rows) / n:.3f} per case), "
            f"judge ${sum(r['judge_cost_usd'] for r in rows):.2f}"
        )
        lines.append(
            f"Per case: {sum(r['output_retries'] for r in rows) / n:.2f} answers sent back by the amount check, "
            f"{sum(r['tool_calls'] for r in rows) / n:.1f} tool calls, {sum(r['requests'] for r in rows) / n:.1f} model requests"
        )
        lines.append(f"Plumbing errors (not counted above; rerun to retry): {errors}")
        summary = "\n".join(lines)
        self.stdout.write(summary)

        state_path = self.out / "_state.json"
        state = json.loads(state_path.read_text())
        state["summary"] = {"pass_rate": round(p, 3), "interval_95": [round(low, 3), round(high, 3)], "runs": n,
                            "plumbing_errors": errors}
        state_path.write_text(json.dumps(state, indent=2))


def wilson(p, n, z=1.96):
    # a 95% interval for a pass rate that behaves sensibly near 0% and 100%
    if n == 0:
        return 0.0, 1.0
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    spread = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centre - spread), min(1.0, centre + spread)
