"""
What a Claude call costs, worked out from the tokens it used.

Used by the daily spending cap (limits.py) and by the eval (run_eval). These
are estimates: Anthropic and AWS bill from their own records, which are the
ones to trust. The cap only needs to be about right.
"""

from decimal import Decimal

from .claude_client import plain_model_name

# US$ per million tokens: input, output, cache read, cache write (5 minutes).
# From the Claude API model table; Claude on Bedrock is listed at the same
# prices. Check https://www.anthropic.com/pricing (and the Bedrock pricing page)
# before relying on the totals, and update these if they change.
PRICES = {
    "claude-opus-5-5": (Decimal("4"), Decimal("20"), Decimal("0.20"), Decimal("5")),
    "claude-sonnet-5-5": (Decimal("2"), Decimal("10"), Decimal("0.10"), Decimal("2.50")),
}


def cost_usd(model_name, usage):
    """
    The cost of usage = {"uncached_input_tokens", "output_tokens",
    "cache_read_tokens", "cache_write_tokens"} on model_name, or None if the
    model's price isn't known.
    """
    model_name = plain_model_name(model_name)
    prices = next((p for name, p in PRICES.items() if model_name and model_name.startswith(name)), None)
    if prices is None:
        return None
    per_input, per_output, per_read, per_write = prices
    return float(
        (
            usage["uncached_input_tokens"] * per_input
            + usage["output_tokens"] * per_output
            + usage["cache_read_tokens"] * per_read
            + usage["cache_write_tokens"] * per_write
        )
        / Decimal(1_000_000)
    )


def usage_of_run(run_usage):
    """The token counts of a PydanticAI run, in the shape cost_usd() takes."""
    # PydanticAI's input_tokens includes the cached tokens, which cost less
    cache_read = run_usage.cache_read_tokens or 0
    cache_write = run_usage.cache_write_tokens or 0
    return {
        "uncached_input_tokens": max(0, (run_usage.input_tokens or 0) - cache_read - cache_write),
        "output_tokens": run_usage.output_tokens or 0,
        "cache_read_tokens": cache_read,
        "cache_write_tokens": cache_write,
    }
