"""
Checks the agent's tools without calling the Claude API, so it costs nothing.

TestModel is a stand-in model from PydanticAI: it calls every tool once with
made-up arguments that match the tool's schema, then returns a summary.
"""

from pydantic_ai.models.test import TestModel

from .core import relocation_agent
from .tools import calculate_assignment_cost, calculate_immigration_costs

# Im calling the tools directly with realistic inputs
cost = calculate_assignment_cost(180000, 20000, 1.10, 2)
print("Total employer cost (GBP):", cost["total"]["total_employer_cost"])
print("Multiple of home pay:", cost["total"]["multiple_home_pay"])

imm = calculate_immigration_costs(24, "small", True)
print("Immigration totals (GBP):", imm["totals"])


# run the whole agent with the fake model to check the tools are wired in
with relocation_agent.override(model=TestModel()):
    result = relocation_agent.run_sync("Plan a 2-year assignment.")
print("Tools the fake model called:")
for message in result.all_messages():
    for part in message.parts:
        if part.part_kind == "tool-call":
            print(" -", part.tool_name, part.args)
