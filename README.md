# Expert Call Research

A small research tool for the way investment research teams work: many expert calls (customers,
churned customers, competitors, industry experts) about one company, and a question like
*"why do customers churn?"* that needs an answer with evidence.

- **MCP server** so Claude Desktop, Claude Code or any MCP client can search the calls directly.
- **Web reader** (React, strict TypeScript) for search, side-by-side perspectives, memo drafts, and transcripts.
- **Memo drafts with guardrails:** every claim must cite a real quote, and **any number in a claim must
  appear in the quote it cites**. Claims that fail are cut and shown as cut, not silently dropped.

All 20 calls are **synthetic**, about a fictional AP-automation company called *Ledgerly*
(`scripts/make_calls.py`). No real people, companies or figures.

![Compare view: customers, churned customers, competitors and experts on multi-entity support](docs/compare.png)

## MCP tools

| Tool | What it returns |
|---|---|
| `list_calls` | Every call: id, speaker role, title |
| `search_calls(query, role?, k?)` | Exact, timestamped quotes (`C02@02:22`), optional role filter |
| `get_quote(call_id, t)` | The verbatim quote at a timestamp, for checking a citation |
| `compare_perspectives(topic)` | The same topic, grouped by customer / churned / competitor / expert |
| `draft_memo(topic)` | Cited findings, plus the claims that were cut and why |

Add to Claude Desktop (`claude_desktop_config.json`):
```json
{ "mcpServers": { "expert-calls": { "command": "python", "args": ["-m", "callintel.mcp_server"], "cwd": "/path/to/expert-calls" } } }
```

## How the memo stays honest

1. Retrieve the 8 most relevant quotes and number them `[Q1]…[Q8]`.
2. Ask Claude for 3–6 claims, each ending in the quote numbers that support it.
3. Check every claim:
   - cites no quote, or a number outside 1–8 → **cut** ("no valid quote cited")
   - contains a number (`40 percent`, `$48k`, `6 weeks`) not found in its cited quotes → **cut** ("number not in cited quotes: 65percent")
4. Without `ANTHROPIC_API_KEY`, the memo is extractive: the top quotes, verbatim.

## Results

| Check | Result |
|---|---|
| Python tests (core, guardrails, MCP via a real MCP client, HTTP API) | 21 passing |
| Retrieval eval: 20 investor questions over 20 calls | right call **1st for 15/20**, **top 3 for 20/20** |
| Strict TypeScript (`strict`, `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`) | 0 errors |
| Playwright: search + role filter, citation → transcript, compare, memo | 4/4, 3 runs in a row |

Honest notes on the eval: the questions (`data/questions.json`) and calls were both written for this
project, so they measure regressions, not real-world quality. On the first run it was 14/20 and 18/20;
the two misses ranked filler words ("think", "work", "product") above the topic, so those went into the
stop list once. Separately, a compare view showed "multi-year discount" for "multi-entity"; hyphenated
terms now also count as one word, and weak matches are dropped instead of padding a column. A test covers it.

## Run it

```bash
pip install -r requirements.txt
python -m pytest                                  # all Python tests + eval
cd web && npm ci && npm run build && cd ..
uvicorn callintel.web:app                         # http://127.0.0.1:8000
python -m callintel.mcp_server                    # MCP over stdio
```
Set `ANTHROPIC_API_KEY` for Claude-written memos; otherwise memos are extractive.

## Limits

- Keyword retrieval (BM25 with a small synonym map), not embeddings; paraphrases with no shared words can miss.
- The number check matches numbers and units in text; it would not catch a wrong claim that has no number in it.
