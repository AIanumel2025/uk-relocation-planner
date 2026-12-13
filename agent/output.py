"""
What the agent returns.

The model writes the words; our code supplies the figures. The model fills in
AgentAnswer (what kind of reply it is, the written answer, and any inputs it
still needs). build_plan() then adds the figures straight from the tool results
of the run, and works out the combined total in code, so no figure the frontend
shows has passed through the model.
"""

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field
from pydantic_ai.messages import ToolReturnPart


class AgentAnswer(BaseModel):
    """The agent's reply to the user."""

    status: Literal["plan", "needs_input", "out_of_scope", "answer"] = Field(
        description=(
            "plan: you ran the calculators and are presenting a cost and/or immigration plan. "
            "needs_input: you are asking the user for inputs before you can calculate. "
            "out_of_scope: the request is outside what the planner covers. "
            "answer: any other reply, such as explaining an assumption or a rule."
        )
    )
    answer: str = Field(
        description="Your reply to the user in Markdown, following the instructions on how to answer."
    )
    missing_inputs: list[str] = Field(
        default_factory=list,
        description="When status is needs_input: each input you still need, as a short phrase.",
    )


def latest_tool_result(messages, tool_name):
    # the most recent successful result of a tool in the conversation, or None.
    # Follow-up questions ("what if the bonus is 40k?") replace earlier results.
    for message in reversed(messages):
        for part in reversed(message.parts):
            if (
                isinstance(part, ToolReturnPart)
                and part.tool_name == tool_name
                and isinstance(part.content, dict)
            ):
                return part.content
    return None


def collect_sources(value, found):
    # every "source" link anywhere in a tool result, in the order first seen
    if isinstance(value, dict):
        for key, item in value.items():
            if key == "source" and isinstance(item, str) and item not in found:
                found.append(item)
            else:
                collect_sources(item, found)
    elif isinstance(value, list):
        for item in value:
            collect_sources(item, found)
    return found


def build_plan(result):
    """Turns a finished agent run into the JSON the frontend receives."""
    reply = result.output
    messages = result.all_messages()

    cost = latest_tool_result(messages, "calculate_assignment_cost")
    immigration = latest_tool_result(messages, "calculate_immigration_costs")
    key_dates = latest_tool_result(messages, "get_key_dates")

    combined = None
    if cost and immigration:
        # worked out here, not by the model
        combined = {
            "assignment_cost": cost["total"]["total_employer_cost"],
            "immigration_fees_paid_by_employer": immigration["totals"]["employer"],
            "total": str(
                Decimal(cost["total"]["total_employer_cost"])
                + Decimal(immigration["totals"]["employer"])
            ),
        }

    sources = []
    for part in (cost, immigration, key_dates):
        collect_sources(part, sources)

    return {
        "status": reply.status,
        "answer": reply.answer,
        "missing_inputs": reply.missing_inputs,
        "cost": cost,
        "immigration": immigration,
        "key_dates": key_dates,
        "combined_employer_cost": combined,
        "sources": sources,
    }
