"""
Tests for the agent's tools. None of them call the Claude API: TestModel is
PydanticAI's stand-in model, so these run for free and without credits.
"""

import os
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
