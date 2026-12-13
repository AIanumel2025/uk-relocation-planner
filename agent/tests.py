"""
Tests for the agent's tools. None of them call the Claude API: TestModel is
PydanticAI's stand-in model, so these run for free and without credits.
"""

import os
from decimal import Decimal

from django.test import SimpleTestCase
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
