from anthropic import AsyncAnthropic
from pydantic_ai import Agent
from pydantic_ai.models.anthropic import AnthropicModel
from pydantic_ai.providers.anthropic import AnthropicProvider
from .tools import all_tools

model = AnthropicModel(
    "claude-opus-5-5",
    provider = AnthropicProvider(anthropic_client = AsyncAnthropic()),
    )

relocation_agent = Agent(
    model,
    tools = all_tools,
    instructions = (
        "You are going to help HR teams plan Swiss-to-UK employee relocation assignments."
        "You have no tools yet, so mention you cannot calculate figures."
        ),
    )

if __name__ == "__main__":
    result = relocation_agent.run_sync(
        "Let's say a Zurich employee on CHF 180000 plus a CHF 20000 bonus is moving to "
        "London for 2 years. We are a small sponsor without a licence. "
        "Use 1.10 CHF per GBP. What will it cost, and when should we apply?"
        )
    print(result.output)
