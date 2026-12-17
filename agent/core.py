from pydantic_ai import Agent, ModelRetry, RunContext
from pydantic_ai.models.anthropic import AnthropicModel, AnthropicModelSettings
from pydantic_ai.providers.anthropic import AnthropicProvider
from pydantic_ai.usage import UsageLimits

from .claude_client import async_client, model_id
from .guardrails import check_amounts
from .instructions import instructions, todays_date
from .output import AgentAnswer, build_plan
from .tools import all_tools

# async_client() sends the calls to the Claude API (your `ant auth login`
# profile, or ANTHROPIC_API_KEY if that is set), or through your AWS account
# when CLAUDE_PROVIDER is bedrock or aws. See claude_client.py.

model = AnthropicModel(
    model_id("claude-opus-5-5"), # anthropic.claude-opus-5-5 on Bedrock
    provider = AnthropicProvider(anthropic_client = async_client()),
    )

relocation_agent = Agent(
    model,
    tools = all_tools,
    output_type = AgentAnswer, # the model replies by filling in AgentAnswer
    instructions = instructions,
    retries = 2, # how many times the model may fix a tool input after a ModelRetry
    # prompt caching: when the start of a request (instructions, tools and the
    # conversation so far) matches the previous request, Anthropic charges about
    # a tenth of the usual input price for it. This makes follow-up questions cheap.
    model_settings = AnthropicModelSettings(anthropic_cache = True),
    )

# dynamic instructions: run on every request and added after the static instructions
relocation_agent.instructions(todays_date)


@relocation_agent.output_validator
def every_amount_comes_from_a_tool(ctx: RunContext, reply: AgentAnswer) -> AgentAnswer:
    # runs on every reply before it is returned; ModelRetry sends the model
    # back to fix the answer (up to `retries` times)
    unknown = check_amounts(reply.answer, ctx.messages)
    if unknown:
        raise ModelRetry(
            "These amounts do not match any tool result: " + ", ".join(unknown) + ". "
            "Use the exact figures the tools returned, written in full (no k or m), "
            "or call a tool to get the figure."
            )
    return reply

# a guardrail on cost: stops a run that loops instead of answering.
# A normal question needs 2 to 4 model requests.
usage_limits = UsageLimits(request_limit = 8)


def ask(question, message_history = None):
    return relocation_agent.run_sync(
        question,
        message_history = message_history,
        usage_limits = usage_limits,
        )


if __name__ == "__main__":
    result = ask(
        "Let's say a Zurich employee on CHF 180000 plus a CHF 20000 bonus is moving to "
        "London for 2 years. We are a small sponsor without a licence. "
        "Use 1.10 CHF per GBP. They start on 1 March 2027. "
        "What will it cost, and when should we apply?"
        )
    plan = build_plan(result)
    print(plan["answer"])
    print()
    print("Status:", plan["status"])
    print("Combined employer cost:", plan["combined_employer_cost"])
    print("Key dates:", plan["key_dates"])
