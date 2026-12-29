"""Drives the real MCP server through an in-memory MCP client, the same way Claude Desktop would call it."""
import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError

from callintel.mcp_server import mcp


async def call(name, **args):
    async with Client(mcp) as c:
        return (await c.call_tool(name, args)).data


async def test_lists_the_5_tools():
    async with Client(mcp) as c:
        names = {t.name for t in await c.list_tools()}
    assert names == {"list_calls", "search_calls", "get_quote", "compare_perspectives", "draft_memo"}


async def test_search_then_verify_citation_round_trip():
    hits = await call("search_calls", query="net revenue retention", k=3)
    assert hits[0]["call_id"] in {"CP3", "E04"}
    q = await call("get_quote", call_id=hits[0]["call_id"], t=hits[0]["t"])
    assert q["text"] == hits[0]["text"]


async def test_bad_role_and_missing_quote_are_clear_errors():
    with pytest.raises(ToolError, match="role must be one of"):
        await call("search_calls", query="price", role="investor")
    with pytest.raises(ToolError, match="No quote at C01@99:99"):
        await call("get_quote", call_id="C01", t="99:99")


async def test_compare_and_memo_without_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    out = await call("compare_perspectives", topic="multi-entity")
    assert set(out) == {"customer", "churned", "competitor", "expert"}
    memo = await call("draft_memo", topic="multi-entity")
    assert memo["mode"] == "extractive" and memo["claims"]
