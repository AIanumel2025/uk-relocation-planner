"""
Where the agent's Claude calls go, and who bills for them.

CLAUDE_PROVIDER chooses:

    anthropic (the default)  the Claude API, billed by your Claude Console account.
                             Uses ANTHROPIC_API_KEY, or your `ant auth login` profile.
    aws                      Claude Platform on AWS: the same API, run by Anthropic,
                             billed through your AWS account (AWS Marketplace).
                             Needs AWS_REGION, ANTHROPIC_AWS_WORKSPACE_ID and AWS
                             credentials (an AWS profile, keys, or the server's role).

Everything else (model names, prompt caching, tools) is the same on both, so
switching is just this setting. Check in the AWS Console (Billing, Credits) that
your credits apply to Claude before relying on them to pay for it.
"""

import os

PROVIDERS = ("anthropic", "aws")


def provider():
    name = os.environ.get("CLAUDE_PROVIDER", "anthropic").strip().lower()
    if name not in PROVIDERS:
        raise ValueError(f"CLAUDE_PROVIDER must be one of {PROVIDERS}, not {name!r}")
    return name


def async_client(**options):
    """The client the agent uses (PydanticAI runs it asynchronously)."""
    if provider() == "aws":
        from anthropic import AsyncAnthropicAWS
        return AsyncAnthropicAWS(**options)
    from anthropic import AsyncAnthropic
    return AsyncAnthropic(**options)


def sync_client(**options):
    """A plain client, for the eval's judge."""
    if provider() == "aws":
        from anthropic import AnthropicAWS
        return AnthropicAWS(**options)
    from anthropic import Anthropic
    return Anthropic(**options)
