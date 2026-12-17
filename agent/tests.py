"""
Tests for the agent's tools. None of them call the Claude API: TestModel is
PydanticAI's stand-in model, so these run for free and without credits.
"""

import os
from datetime import date, timedelta
from decimal import Decimal

from django.test import SimpleTestCase, TestCase
from pydantic_ai import ModelRetry
from pydantic_ai.models.test import TestModel

os.environ.setdefault("ANTHROPIC_API_KEY", "not-used-in-tests")

from .core import relocation_agent  # noqa: E402
from .tools import (  # noqa: E402
    calculate_assignment_cost,
    calculate_immigration_costs,
    get_cost_assumptions,
    get_immigration_rules,
)


class AgentToolTests(SimpleTestCase):
    def test_cost_matches_cost_table_api(self):
        # same inputs and expected totals as CostTableViewTests.test_full
        result = calculate_assignment_cost(Decimal("150000"), Decimal("20000"), Decimal("1.10"), 2)
        self.assertEqual(result["total"]["uk_tax"], "203781.88")
        self.assertEqual(result["total"]["total_employer_cost"], "522168.63")

    def test_cost_error_goes_back_to_model(self):
        with self.assertRaises(ModelRetry):
            calculate_assignment_cost(Decimal("150000"), Decimal("20000"), Decimal("1.10"), 3)

    def test_immigration_costs(self):
        result = calculate_immigration_costs(24, "small", True)
        self.assertEqual(result["totals"]["total"], "4985.00")

    def test_immigration_error_goes_back_to_model(self):
        with self.assertRaises(ModelRetry):
            calculate_immigration_costs(24, "medium", True)

    def test_rules_and_assumptions_have_sources(self):
        for rule in get_immigration_rules().values():
            self.assertTrue(rule["source"])
        for assumption in get_cost_assumptions():
            self.assertTrue(assumption["source"])

    def test_agent_can_call_every_tool(self):
        with relocation_agent.override(model=TestModel()):
            result = relocation_agent.run_sync("Plan a 2-year assignment.")
        called = {
            part.tool_name
            for message in result.all_messages()
            for part in message.parts
            if part.part_kind == "tool-call"
        }
        self.assertEqual(called, {
            "calculate_assignment_cost",
            "calculate_immigration_costs",
            "get_immigration_rules",
            "get_cost_assumptions",
            "get_key_dates",
            "final_result",  # the tool the model replies with (AgentAnswer)
        })


class AgentInstructionTests(SimpleTestCase):
    def setUp(self):
        self.model = TestModel(call_tools=[])  # sees the request, calls no tool
        with relocation_agent.override(model=self.model):
            self.result = relocation_agent.run_sync("Hello")

    def test_every_tool_has_a_description(self):
        # the model only knows what a tool does from its docstring
        for tool in self.model.last_model_request_parameters.function_tools:
            self.assertTrue(tool.description, f"{tool.name} has no docstring")

    def test_rate_direction_is_explained(self):
        tools = {t.name: t for t in self.model.last_model_request_parameters.function_tools}
        schema = tools["calculate_assignment_cost"].parameters_json_schema
        self.assertIn("CHF per 1 GBP", schema["properties"]["chf_per_gbp"]["description"])

    def test_instructions_include_todays_date(self):
        from datetime import date
        instructions = self.result.all_messages()[0].instructions
        self.assertIn(date.today().isoformat(), instructions)
        self.assertIn("Where figures come from", instructions)


class KeyDateTests(SimpleTestCase):
    def test_dates_for_a_march_start(self):
        from datetime import date
        from .tools import get_key_dates
        dates = get_key_dates(date(2027, 3, 1))
        self.assertEqual(dates["earliest_visa_application"]["date"], "2026-12-01")
        self.assertEqual(dates["apply_by_for_typical_decision"]["date"], "2027-02-08")

    def test_shorter_month(self):
        from datetime import date
        from .tools import months_before
        self.assertEqual(months_before(date(2027, 5, 31), 3), date(2027, 2, 28))
        self.assertEqual(months_before(date(2028, 5, 31), 3), date(2028, 2, 29))


class WarningTests(SimpleTestCase):
    """The proactive warnings. today is passed in, so these never go stale."""

    def timeline(self, start, today):
        from datetime import date, timedelta
        from .tools import months_before
        from .warnings import timeline_warnings
        start, today = date.fromisoformat(start), date.fromisoformat(today)
        codes = timeline_warnings(start, months_before(start, 3), start - timedelta(weeks=3), today)
        return [w["code"] for w in codes]

    def test_apply_by_passed(self):
        # your seed 5: a start tomorrow
        self.assertEqual(self.timeline("2026-12-17", "2026-12-16"), ["apply_by_passed"])

    def test_apply_by_soon(self):
        # apply by 2027-01-04, which is 9 days after 2026-12-26
        self.assertEqual(self.timeline("2027-01-25", "2026-12-26"), ["apply_by_soon"])

    def test_apply_by_today_is_soon_not_passed(self):
        self.assertEqual(self.timeline("2027-01-06", "2026-12-16"), ["apply_by_soon"])

    def test_in_good_time(self):
        # window open, apply-by 39 days away: nothing to warn about
        self.assertEqual(self.timeline("2027-02-14", "2026-12-16"), [])

    def test_window_not_open_yet(self):
        self.assertEqual(self.timeline("2027-06-12", "2026-12-16"), ["window_not_open"])

    def test_start_date_passed(self):
        self.assertEqual(self.timeline("2026-12-01", "2026-12-16"), ["start_date_passed"])

    def test_salary_rules(self):
        from .warnings import salary_check
        self.assertEqual(salary_check(120000, "1.11")["warnings"], [])
        between = salary_check(60000, "1.10")
        self.assertEqual(between["base_salary_gbp"], Decimal("54545.45"))
        self.assertEqual([w["code"] for w in between["warnings"]], ["employer_service_needed"])
        below = salary_check(50000, "1.10")
        self.assertEqual([w["code"] for w in below["warnings"]], ["below_minimum_salary"])

    def test_tools_return_the_warnings(self):
        from .tools import calculate_assignment_cost, get_key_dates
        cost = calculate_assignment_cost(Decimal(50000), Decimal(0), Decimal("1.10"), 1)
        self.assertEqual(cost["visa_salary_check"]["warnings"][0]["code"], "below_minimum_salary")
        self.assertEqual(cost["visa_salary_check"]["base_salary_gbp"], "45454.55")
        self.assertIn("warnings", get_key_dates(date.today() + timedelta(days=1)))

    def test_amounts_in_a_warning_pass_the_amount_check(self):
        # the agent repeats the warning's £ figures, so the guardrail must accept them
        from pydantic_ai.messages import ModelRequest, ToolReturnPart
        from .guardrails import check_amounts
        from .tools import calculate_assignment_cost
        cost = calculate_assignment_cost(Decimal(60000), Decimal(0), Decimal("1.10"), 1)
        messages = [ModelRequest(parts=[ToolReturnPart(tool_name="calculate_assignment_cost", content=cost)])]
        message = cost["visa_salary_check"]["warnings"][0]["message"]
        self.assertEqual(check_amounts(message, messages), [])


class ClaudeClientTests(SimpleTestCase):
    """CLAUDE_PROVIDER picks who serves and bills the Claude calls. No request is sent."""

    def test_anthropic_is_the_default(self):
        from unittest import mock
        from anthropic import AsyncAnthropic
        from .claude_client import async_client
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test"}, clear=False):
            os.environ.pop("CLAUDE_PROVIDER", None)
            self.assertIsInstance(async_client(), AsyncAnthropic)

    def test_aws(self):
        from unittest import mock
        from anthropic import AnthropicAWS, AsyncAnthropicAWS
        from .claude_client import async_client, sync_client
        aws = {"CLAUDE_PROVIDER": "aws", "AWS_REGION": "eu-west-2", "ANTHROPIC_AWS_WORKSPACE_ID": "test",
               "AWS_ACCESS_KEY_ID": "test", "AWS_SECRET_ACCESS_KEY": "test"}
        with mock.patch.dict(os.environ, aws):
            client = async_client()
            self.assertIsInstance(client, AsyncAnthropicAWS)
            self.assertIn("eu-west-2", str(client.base_url))
            self.assertIsInstance(sync_client(), AnthropicAWS)

    def test_bedrock(self):
        from unittest import mock
        from anthropic import AnthropicBedrockMantle, AsyncAnthropicBedrockMantle
        from .claude_client import async_client, model_id, plain_model_name, sync_client
        bedrock = {"CLAUDE_PROVIDER": "bedrock", "AWS_REGION": "eu-west-2",
                   "AWS_ACCESS_KEY_ID": "test", "AWS_SECRET_ACCESS_KEY": "test"}
        with mock.patch.dict(os.environ, bedrock):
            client = async_client()
            self.assertIsInstance(client, AsyncAnthropicBedrockMantle)
            self.assertIn("bedrock-mantle.eu-west-2", str(client.base_url))
            self.assertIsInstance(sync_client(), AnthropicBedrockMantle)
            self.assertEqual(model_id("claude-opus-5-5"), "anthropic.claude-opus-5-5")
            self.assertEqual(model_id("anthropic.claude-opus-5-5"), "anthropic.claude-opus-5-5")
        self.assertEqual(plain_model_name("anthropic.claude-opus-5-5"), "claude-opus-5-5")

    def test_model_names_unchanged_elsewhere(self):
        from unittest import mock
        from .claude_client import model_id
        with mock.patch.dict(os.environ, {"CLAUDE_PROVIDER": "aws"}):
            self.assertEqual(model_id("claude-opus-5-5"), "claude-opus-5-5")

    def test_unknown_provider_is_refused(self):
        from unittest import mock
        from .claude_client import provider
        with mock.patch.dict(os.environ, {"CLAUDE_PROVIDER": "vertex"}):
            with self.assertRaises(ValueError):
                provider()


class AmountCheckTests(SimpleTestCase):
    def setUp(self):
        from pydantic_ai.messages import ModelRequest, ToolReturnPart
        self.messages = [ModelRequest(parts=[ToolReturnPart(
            tool_name="calculate_assignment_cost",
            content={"total": {"total_employer_cost": "522168.63"}},
        )])]

    def test_exact_and_rounded_amounts_pass(self):
        from .guardrails import check_amounts
        text = "It costs £522,168.63 (about £522,169)."
        self.assertEqual(check_amounts(text, self.messages), [])

    def test_made_up_and_abbreviated_amounts_fail(self):
        from .guardrails import check_amounts
        text = "It costs £530,000, or roughly £0.5m."
        self.assertEqual(check_amounts(text, self.messages), ["£530,000", "£0.5m"])


class StructuredOutputTests(SimpleTestCase):
    """A scripted conversation: FunctionModel plays the model, so nothing is billed."""

    def scripted_model(self):
        from pydantic_ai.messages import ModelResponse, ToolCallPart
        from pydantic_ai.models.function import FunctionModel

        turn = {"n": 0}

        def respond(messages, info):
            turn["n"] += 1
            output_tool = info.output_tools[0].name
            if turn["n"] == 1:  # call the calculators
                return ModelResponse(parts=[
                    ToolCallPart("calculate_assignment_cost", {
                        "base_salary_chf": 150000, "bonus_chf": 20000,
                        "chf_per_gbp": 1.10, "years": 2}),
                    ToolCallPart("calculate_immigration_costs", {
                        "months": 24, "sponsor_size": "small",
                        "needs_sponsor_licence": True}),
                ])
            if turn["n"] == 2:  # a reply with a made-up figure
                return ModelResponse(parts=[ToolCallPart(output_tool, {
                    "status": "plan", "answer": "About £520,000 in total."})])
            return ModelResponse(parts=[ToolCallPart(output_tool, {  # corrected
                "status": "plan", "answer": "The assignment costs £522,168.63."})])

        return FunctionModel(respond), turn

    def test_made_up_figure_is_sent_back_and_plan_is_built(self):
        from .output import build_plan
        model, turn = self.scripted_model()
        with relocation_agent.override(model=model):
            result = relocation_agent.run_sync("Plan it")
        self.assertEqual(turn["n"], 3)  # the £520,000 reply was rejected once
        plan = build_plan(result)
        self.assertEqual(plan["status"], "plan")
        self.assertEqual(plan["answer"], "The assignment costs £522,168.63.")
        self.assertEqual(plan["cost"]["total"]["total_employer_cost"], "522168.63")
        self.assertEqual(plan["immigration"]["totals"]["employer"], "2096.00")
        # 522168.63 + 2096.00, added in code
        self.assertEqual(plan["combined_employer_cost"]["total"], "524264.63")
        self.assertTrue(plan["sources"])


class ConversationMemoryTests(TestCase):
    """Two questions in one conversation, with FunctionModel playing the model."""

    def scripted_model(self):
        from pydantic_ai.messages import ModelResponse, ToolCallPart, ToolReturnPart, UserPromptPart
        from pydantic_ai.models.function import FunctionModel

        self.seen = []  # what the model was sent on each request

        def respond(messages, info):
            self.seen.append(messages)
            last = messages[-1]
            output_tool = info.output_tools[0].name
            question = [p.content for p in last.parts if isinstance(p, UserPromptPart)]

            if question:  # a new question: call the cost calculator
                bonus = 40000 if "40" in question[0] else 20000
                return ModelResponse(parts=[ToolCallPart("calculate_assignment_cost", {
                    "base_salary_chf": 150000, "bonus_chf": bonus,
                    "chf_per_gbp": 1.10, "years": 2})])

            # the tool has answered: reply with its total
            result = next(p.content for p in last.parts if isinstance(p, ToolReturnPart))
            total = Decimal(result["total"]["total_employer_cost"])
            return ModelResponse(parts=[ToolCallPart(output_tool, {
                "status": "plan", "answer": f"It costs £{total:,}."})])

        return FunctionModel(respond)

    def test_follow_up_question_sees_the_first(self):
        from .conversations import chat
        with relocation_agent.override(model=self.scripted_model()):
            first, plan1 = chat("Cost it with a CHF 20000 bonus")
            second, plan2 = chat("What if the bonus is CHF 40000?", first.id)

        self.assertEqual(first.id, second.id)
        self.assertEqual(second.turns, 2)
        self.assertEqual(plan1["answer"], "It costs £522,168.63.")

        # the second question was sent along with the whole first exchange
        first_request_of_q2 = self.seen[2]
        sent_text = str(first_request_of_q2)
        self.assertIn("Cost it with a CHF 20000 bonus", sent_text)
        self.assertIn("522168.63", sent_text)

        # and the plan now shows the recalculated cost
        expected = calculate_assignment_cost(Decimal("150000"), Decimal("40000"), Decimal("1.10"), 2)
        self.assertEqual(plan2["cost"], expected)
        self.assertNotEqual(plan2["cost"]["total"]["total_employer_cost"], "522168.63")

    def test_conversation_is_saved_and_reloaded(self):
        from .conversations import chat, load_history
        from .models import Conversation
        with relocation_agent.override(model=self.scripted_model()):
            conversation, _ = chat("Cost it with a CHF 20000 bonus")
        saved = Conversation.objects.get(id=conversation.id)
        history = load_history(saved)
        # question, tool call, tool result, reply, and the reply's acknowledgement
        self.assertGreaterEqual(len(history), 4)
        self.assertEqual(history[0].parts[-1].content, "Cost it with a CHF 20000 bonus")

    def test_full_conversation_is_refused_without_calling_the_model(self):
        from .conversations import max_turns, ConversationFull, chat
        from .models import Conversation
        full = Conversation.objects.create(turns=max_turns)
        with relocation_agent.override(model=self.scripted_model()):
            with self.assertRaises(ConversationFull):
                chat("One more question", full.id)
        self.assertEqual(self.seen, [])

    def test_unknown_conversation(self):
        import uuid
        from .conversations import chat
        from .models import Conversation
        with self.assertRaises(Conversation.DoesNotExist):
            chat("Hello", uuid.uuid4())
        with self.assertRaises(Conversation.DoesNotExist):
            chat("Hello", "not-an-id")

    def test_prompt_caching_is_on(self):
        self.assertTrue(relocation_agent.model_settings["anthropic_cache"])


def immigration_script():
    """A FunctionModel that answers every question with the immigration calculator."""
    from pydantic_ai.messages import ModelResponse, ToolCallPart, ToolReturnPart, UserPromptPart
    from pydantic_ai.models.function import FunctionModel

    def respond(messages, info):
        last = messages[-1]
        if any(isinstance(p, UserPromptPart) for p in last.parts):
            return ModelResponse(parts=[ToolCallPart("calculate_immigration_costs", {
                "months": 24, "sponsor_size": "small", "needs_sponsor_licence": True})])
        result = next(p.content for p in last.parts if isinstance(p, ToolReturnPart))
        return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, {
            "status": "plan",
            "answer": f"The employer pays £{result['totals']['employer']} in fees."})])

    return FunctionModel(respond)


class ChatEndpointTests(TestCase):
    url = "/api/agent/chat/"

    def post(self, body):
        import json
        raw = body if isinstance(body, str) else json.dumps(body)
        return self.client.post(self.url, raw, content_type="application/json")

    def test_new_conversation_then_follow_up(self):
        with relocation_agent.override(model=immigration_script()):
            first = self.post({"message": "What are the visa fees?"})
            self.assertEqual(first.status_code, 200)
            body = first.json()
            self.assertEqual(body["status"], "plan")
            self.assertEqual(body["answer"], "The employer pays £2096.00 in fees.")
            self.assertEqual(body["immigration"]["totals"]["employer"], "2096.00")
            self.assertEqual(body["turns"], 1)

            second = self.post({"message": "And again?", "conversation_id": body["conversation_id"]})
        self.assertEqual(second.status_code, 200)
        self.assertEqual(second.json()["conversation_id"], body["conversation_id"])
        self.assertEqual(second.json()["turns"], 2)

    def test_reload_conversation(self):
        with relocation_agent.override(model=immigration_script()):
            conversation_id = self.post({"message": "What are the visa fees?"}).json()["conversation_id"]
        response = self.client.get(f"/api/agent/conversations/{conversation_id}/")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["messages"], [
            {"role": "user", "text": "What are the visa fees?"},
            {"role": "agent", "text": "The employer pays £2096.00 in fees.", "status": "plan"},
        ])
        self.assertEqual(body["plan"]["immigration"]["totals"]["total"], "4985.00")

    def test_bad_requests(self):
        cases = [
            ("not json", "the request body must be JSON"),
            ([1, 2], "the request body must be a JSON object"),
            ({}, "message is required"),
            ({"message": "   "}, "message is required"),
            ({"message": 42}, "message is required"),
            ({"message": "x" * 4001}, "message must be at most 4000 characters"),
            ({"message": "hi", "conversation_id": 7}, "conversation_id must be a string"),
        ]
        for body, error in cases:
            with self.subTest(body=body):
                response = self.post(body)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()["error"], error)

    def test_unknown_conversation(self):
        for conversation_id in ("not-an-id", "00000000-0000-0000-0000-000000000000"):
            response = self.post({"message": "hi", "conversation_id": conversation_id})
            self.assertEqual(response.status_code, 404)
            response = self.client.get(f"/api/agent/conversations/{conversation_id}/")
            self.assertEqual(response.status_code, 404)

    def test_full_conversation(self):
        from .conversations import max_turns
        from .models import Conversation
        full = Conversation.objects.create(turns=max_turns)
        response = self.post({"message": "hi", "conversation_id": str(full.id)})
        self.assertEqual(response.status_code, 409)

    def test_get_is_not_allowed(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)

    def test_api_failures_give_readable_errors(self):
        from unittest import mock
        from pydantic_ai.exceptions import (
            ModelAPIError, ModelAuthenticationError, ModelQuotaExceededError,
            ModelRateLimitError, UnexpectedModelBehavior, UsageLimitExceeded)
        cases = [
            (ModelQuotaExceededError("claude-opus-5-5", "low balance"), 503, "run out of credits"),
            (ModelAuthenticationError("claude-opus-5-5", "no key"), 503, "not signed in"),
            (ModelRateLimitError("claude-opus-5-5", "slow down"), 429, "Too many requests"),
            (UsageLimitExceeded("request_limit of 8"), 502, "too many steps"),
            (ModelAPIError("claude-opus-5-5", "server error"), 502, "could not answer"),
            (UnexpectedModelBehavior("output validation failed"), 502, "checked answer"),
        ]
        for exc, status, words in cases:
            with self.subTest(error=type(exc).__name__):
                with mock.patch("agent.views.chat", side_effect=exc), \
                        self.assertLogs("agent.views", level="ERROR"):
                    response = self.post({"message": "hi"})
                self.assertEqual(response.status_code, status)
                self.assertIn(words, response.json()["error"])

    def test_credential_errors_name_the_provider(self):
        # on AWS, "run ant auth login" would send the user the wrong way
        from unittest import mock
        from pydantic_ai.exceptions import ModelAuthenticationError, ModelQuotaExceededError
        with mock.patch.dict(os.environ, {"CLAUDE_PROVIDER": "bedrock"}):
            for exc, words in [
                (ModelAuthenticationError("anthropic.claude-opus-5-5", "bad token"), "AWS keys"),
                (ModelQuotaExceededError("anthropic.claude-opus-5-5", "no credit"), "AWS account"),
            ]:
                with self.subTest(error=type(exc).__name__):
                    with mock.patch("agent.views.chat", side_effect=exc), \
                            self.assertLogs("agent.views", level="ERROR"):
                        response = self.post({"message": "hi"})
                    self.assertEqual(response.status_code, 503)
                    self.assertIn(words, response.json()["error"])


class LimitTests(TestCase):
    """The usage limits and the JSON-only rule. A scripted model answers, so nothing is billed."""
    url = "/api/agent/chat/"

    def post(self, message="What are the visa fees?", address="203.0.113.7", content_type="application/json"):
        import json
        return self.client.post(
            self.url, json.dumps({"message": message}), content_type=content_type,
            HTTP_X_FORWARDED_FOR=f"{address}, 172.18.0.4",  # as Caddy and Next.js send it
        )

    def test_only_json_is_accepted(self):
        # what a form on another website could send without the browser asking first
        response = self.post(content_type="text/plain")
        self.assertEqual(response.status_code, 415)

    def test_questions_per_hour_per_connection(self):
        from unittest import mock
        from .models import Question
        with mock.patch.dict(os.environ, {"AGENT_QUESTIONS_PER_HOUR": "2"}), \
                relocation_agent.override(model=immigration_script()):
            self.assertEqual(self.post().status_code, 200)
            self.assertEqual(self.post().status_code, 200)
            third = self.post()
            self.assertEqual(third.status_code, 429)
            self.assertIn("in the last hour", third.json()["error"])
            # someone on another connection is not affected
            self.assertEqual(self.post(address="198.51.100.20").status_code, 200)
        self.assertEqual(Question.objects.count(), 3)  # the refused one isn't counted

    def test_questions_per_day(self):
        from unittest import mock
        from django.utils import timezone
        from .limits import client_of
        from .models import Question
        request = mock.Mock(META={"HTTP_X_FORWARDED_FOR": "203.0.113.7, 172.18.0.4"})
        client = client_of(request)
        three_hours_ago = timezone.now() - timedelta(hours=3)
        for _ in range(3):
            Question.objects.create(client=client)
        Question.objects.update(created_at=three_hours_ago)  # outside the hour, inside the day
        with mock.patch.dict(os.environ, {"AGENT_QUESTIONS_PER_DAY": "3"}):
            response = self.post()
        self.assertEqual(response.status_code, 429)
        self.assertIn("24 hours", response.json()["error"])

    def test_daily_budget_for_the_whole_site(self):
        from .models import Question
        Question.objects.create(client="someone-else", cost_usd=Decimal("3.000001"))
        response = self.post()
        self.assertEqual(response.status_code, 503)
        self.assertIn("spending limit", response.json()["error"])

    def test_yesterdays_spending_does_not_count(self):
        from django.utils import timezone
        from .models import Question
        Question.objects.create(client="someone-else", cost_usd=Decimal("50"))
        Question.objects.update(created_at=timezone.now() - timedelta(days=1, hours=1))
        with relocation_agent.override(model=immigration_script()):
            self.assertEqual(self.post().status_code, 200)

    def test_the_cost_of_an_answer_is_recorded(self):
        from unittest import mock
        from .models import Question
        with relocation_agent.override(model=immigration_script()), \
                mock.patch("agent.views.cost_usd", return_value=0.0425):
            self.assertEqual(self.post().status_code, 200)
        self.assertEqual(Question.objects.get().cost_usd, Decimal("0.042500"))

    def test_a_failed_answer_still_counts(self):
        from unittest import mock
        from pydantic_ai.exceptions import ModelAPIError
        from .models import Question
        with mock.patch("agent.views.chat", side_effect=ModelAPIError("claude-opus-5-5", "down")), \
                self.assertLogs("agent.views", level="ERROR"):
            self.assertEqual(self.post().status_code, 502)
        self.assertEqual(Question.objects.count(), 1)

    def test_ip_addresses_are_not_stored(self):
        from .models import Question
        with relocation_agent.override(model=immigration_script()):
            self.post()
        self.assertNotIn("203.0.113", Question.objects.get().client)


class UsageTests(SimpleTestCase):
    def test_cost_of_a_run(self):
        from pydantic_ai.usage import RunUsage
        from .usage import cost_usd, usage_of_run
        # 10,000 input tokens of which 8,000 read from the cache, 1,000 output
        usage = usage_of_run(RunUsage(input_tokens=10_000, cache_read_tokens=8_000, output_tokens=1_000))
        self.assertEqual(usage["uncached_input_tokens"], 2_000)
        # 2,000 x $4 + 8,000 x $0.20 + 1,000 x $20, per million tokens
        self.assertAlmostEqual(cost_usd("claude-opus-5-5", usage), 0.0296)
        self.assertAlmostEqual(cost_usd("anthropic.claude-opus-5-5", usage), 0.0296)
        self.assertIsNone(cost_usd("function:respond", usage))
