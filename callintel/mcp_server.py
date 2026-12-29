"""MCP server: lets Claude Desktop / Claude Code (or any MCP client) research the expert calls.

Run:  python -m callintel.mcp_server        (stdio transport)
"""
import os

from fastmcp import FastMCP

from . import core
from .core import ROLES, Library, claude, memo_to_dict, quote_to_dict

lib = Library.load()
mcp = FastMCP("expert-calls")


@mcp.tool
def list_calls() -> list[dict]:
    """List every expert call: id, speaker role (customer/churned/competitor/expert), title, quote count."""
    return list(lib.calls().values())


@mcp.tool
def search_calls(query: str, role: str | None = None, k: int = 6) -> list[dict]:
    """Search all calls for quotes about a topic. Optional role filter. Every result is an exact, timestamped quote."""
    if role is not None and role not in ROLES:
        raise ValueError(f"role must be one of {', '.join(ROLES)}")
    roles = (role,) if role else None
    return [{**quote_to_dict(h.quote), "score": h.score} for h in lib.search(query, max(1, min(k, 20)), roles)]  # type: ignore[arg-type]


@mcp.tool
def get_quote(call_id: str, t: str) -> dict:
    """Fetch the exact quote at a timestamp, e.g. call_id='C02', t='02:22'. Use this to verify a citation."""
    q = lib.get_quote(call_id, t)
    if q is None:
        raise ValueError(f"No quote at {call_id}@{t}")
    return quote_to_dict(q)


@mcp.tool
def compare_perspectives(topic: str) -> dict:
    """What customers, churned customers, competitors and outside experts each said about one topic."""
    return {role: [quote_to_dict(h.quote) for h in hits] for role, hits in lib.compare(topic).items()}


@mcp.tool
def draft_memo(topic: str) -> dict:
    """Draft memo findings on a topic. Each claim cites quotes; claims citing nothing real, or using a number
    that is not in the cited quotes, are cut and listed under 'cut'. Without ANTHROPIC_API_KEY it is extractive."""
    key = os.environ.get("ANTHROPIC_API_KEY")
    return memo_to_dict(core.draft_memo(lib, topic, claude(key) if key else None))


if __name__ == "__main__":
    mcp.run()
