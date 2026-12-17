"""
Where the agent's Claude calls go, and who bills for them.

CLAUDE_PROVIDER chooses:

    anthropic (the default)  the Claude API, billed by your Claude Console account.
                             Uses ANTHROPIC_API_KEY, or your `ant auth login` profile.
    bedrock                  Claude in Amazon Bedrock, run by AWS and billed through
                             your AWS account. Model names get an "anthropic." prefix.
    aws                      Claude Platform on AWS: run by Anthropic, billed through
                             AWS Marketplace. Also needs ANTHROPIC_AWS_WORKSPACE_ID.

bedrock and aws need AWS_REGION and AWS credentials (an AWS profile, keys, or
the server's role). Everything else (tools, prompt caching, thinking) works the
same on all three, so switching is just this setting. Check in the AWS Console
(Billing, Credits) which of these your credits pay for before relying on them.
"""

import os

PROVIDERS = ("anthropic", "bedrock", "aws")
BEDROCK_PREFIX = "anthropic."


def provider():
    name = os.environ.get("CLAUDE_PROVIDER", "anthropic").strip().lower()
    if name not in PROVIDERS:
        raise ValueError(f"CLAUDE_PROVIDER must be one of {PROVIDERS}, not {name!r}")
    return name


def model_id(name):
    """The model's name as the chosen provider spells it: Bedrock adds a prefix."""
    if provider() == "bedrock" and not name.startswith(BEDROCK_PREFIX):
        return BEDROCK_PREFIX + name
    return name


def plain_model_name(name):
    """claude-opus-5-5 from either spelling, for comparing and pricing."""
    return name.removeprefix(BEDROCK_PREFIX) if name else name


def async_client(**options):
    """The client the agent uses (PydanticAI runs it asynchronously)."""
    chosen = provider()
    if chosen == "bedrock":
        from anthropic import AsyncAnthropicBedrockMantle
        return AsyncAnthropicBedrockMantle(**options)
    if chosen == "aws":
        from anthropic import AsyncAnthropicAWS
        return AsyncAnthropicAWS(**options)
    from anthropic import AsyncAnthropic
    return AsyncAnthropic(**options)


def sync_client(**options):
    """A plain client, for the eval's judge."""
    chosen = provider()
    if chosen == "bedrock":
        from anthropic import AnthropicBedrockMantle
        return AnthropicBedrockMantle(**options)
    if chosen == "aws":
        from anthropic import AnthropicAWS
        return AnthropicAWS(**options)
    from anthropic import Anthropic
    return Anthropic(**options)
