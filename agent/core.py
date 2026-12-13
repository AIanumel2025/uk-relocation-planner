from anthropic import AsyncAnthropic
from pydantic_ai import Agent
from pydantic_ai.models.anthropic import AnthropicModel
from pydantic_ai.providers.anthropic import AnthropicProvider
from pydantic_ai.usage import UsageLimits

from .instructions import INSTRUCTIONS, todays_date
from .tools import all_tools

# AsyncAnthropic() with no arguments uses your `ant auth login` profile
# (or ANTHROPIC_API_KEY if that is set, which comes first).
model = AnthropicModel(
    "claude-opus-5-5",
    provider = AnthropicProvider(anthropic_client = AsyncAnthropic()),
    )

relocation_agent = Agent(
    model,
    tools = all_tools,
    instructions = INSTRUCTIONS,
    retries = 2, # how many times the model may fix a tool input after a ModelRetry
    )

# dynamic instructions: run on every request and added after INSTRUCTIONS
relocation_agent.instructions(todays_date)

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
        "Use 1.10 CHF per GBP. What will it cost, and when should we apply?"
        )
    print(result.output)
