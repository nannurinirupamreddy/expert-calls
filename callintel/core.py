"""Expert-call research core: load transcripts, search quotes, compare perspectives, draft a cited memo.

Everything returned to a user or an AI tool is an exact quote with a (call id, timestamp) address,
so any claim can be traced back to who said it and when.
"""
from __future__ import annotations

import json
import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Literal

Role = Literal["customer", "churned", "competitor", "expert"]
ROLES: tuple[Role, ...] = ("customer", "churned", "competitor", "expert")
DATA = Path(__file__).resolve().parent.parent / "data" / "calls"

STOP = set("a an and are as at be by for from how i in is it of on or that the this to was what when where which who why with "
           "you your do does did they their we our us about any has have had there than then them its into "
           # question filler that every call matches; added once after the first eval run (see README)
           "think say said work product ledgerly".split())


@dataclass(frozen=True)
class Quote:
    call_id: str
    t: str
    role: Role
    title: str
    text: str

    @property
    def ref(self) -> str:
        return f"{self.call_id}@{self.t}"


@dataclass(frozen=True)
class Hit:
    quote: Quote
    score: float


# Research questions use different words than speakers do ("why did they leave" vs "we switched to").
SYNONYMS = {
    "leave": ["left", "churn", "switch", "moved"], "left": ["leave", "switch", "moved"], "churn": ["left", "switch"],
    "implementation": ["onboard", "live", "migration"], "implement": ["onboard", "live"], "onboard": ["implementation", "live"],
    "price": ["pric", "cost", "pay", "cheaper", "discount"], "pric": ["price", "cost", "pay", "cheaper"], "cost": ["price", "pay"],
    "competitor": ["paywise", "billflow", "compet"], "integration": ["sync", "connector", "api"], "sync": ["integration", "connector"],
    "retention": ["renew", "churn", "expansion"], "renew": ["retention", "churn"],
}


def expand(tokens: list[str]) -> set[str]:
    out = set(tokens)
    for t in tokens:
        out.update(SYNONYMS.get(t, []))
    return out


def tokenize(s: str) -> list[str]:
    # Hyphenated terms ("multi-entity") also count as one word, so "multi-year" isn't a near match.
    out = [w.replace("-", "") for w in re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)+", s.lower())]
    for w in re.findall(r"[a-z0-9$]+", s.lower()):
        if w in STOP:
            continue
        for suf in ("ing", "ed", "es", "s"):
            if len(w) > len(suf) + 2 and w.endswith(suf):
                w = w[: -len(suf)]
                break
        out.append(w)
    return out


class Library:
    def __init__(self, quotes: list[Quote]):
        self.quotes = quotes
        self.by_ref = {q.ref: q for q in quotes}
        self._toks = [tokenize(q.text) for q in quotes]
        self._avg = sum(map(len, self._toks)) / max(1, len(self._toks))
        self._df: Counter[str] = Counter(t for toks in self._toks for t in set(toks))

    @classmethod
    def load(cls, folder: Path = DATA) -> "Library":
        quotes = []
        for f in sorted(folder.glob("*.json")):
            call = json.loads(f.read_text())
            for turn in call["turns"]:
                quotes.append(Quote(call["id"], turn["t"], call["role"], call["title"], turn["text"]))
        return cls(quotes)

    def calls(self) -> dict[str, dict]:
        out: dict[str, dict] = {}
        for q in self.quotes:
            out.setdefault(q.call_id, {"id": q.call_id, "role": q.role, "title": q.title, "quotes": 0})["quotes"] += 1
        return out

    def search(self, query: str, k: int = 8, roles: tuple[Role, ...] | None = None) -> list[Hit]:
        q = expand(tokenize(query))
        n = len(self.quotes)
        hits = []
        for quote, toks in zip(self.quotes, self._toks):
            if roles and quote.role not in roles:
                continue
            tf = Counter(toks)
            score = 0.0
            for t in q:
                f = tf.get(t, 0)
                if not f:
                    continue
                idf = math.log(1 + (n - self._df[t] + 0.5) / (self._df[t] + 0.5))
                score += idf * f * 2.2 / (f + 1.2 * (0.25 + 0.75 * len(toks) / self._avg))
            if score > 0:
                hits.append(Hit(quote, round(score, 3)))
        hits.sort(key=lambda h: -h.score)
        return hits[:k]

    def get_quote(self, call_id: str, t: str) -> Quote | None:
        return self.by_ref.get(f"{call_id}@{t}")

    def compare(self, topic: str, per_role: int = 2, min_ratio: float = 0.5) -> dict[Role, list[Hit]]:
        """Same question, grouped by who is speaking: customers vs churned vs competitors vs experts.
        Within each role, weak matches (under half the best score) are dropped rather than padding the column."""
        out: dict[Role, list[Hit]] = {}
        for r in ROLES:
            hits = self.search(topic, per_role, roles=(r,))
            out[r] = [h for h in hits if h.score >= min_ratio * hits[0].score] if hits else []
        return out


# ---------------------------------------------------------------- memo

Llm = Callable[[str, str], str]

MEMO_SYSTEM = """You draft investment-memo findings from expert-call quotes.
Write 3 to 6 claims, one per line, each starting with "- ".
End every claim with the quote numbers that support it, like [Q2] or [Q1][Q4].
Use only facts stated in the quotes. Do not add numbers that are not in the cited quotes."""

NUM = re.compile(r"\$?\d[\d,.]*\s*(?:k|percent|%|weeks?|days?|months?|years?)?", re.I)


@dataclass
class Claim:
    text: str
    refs: list[str]


@dataclass
class Memo:
    topic: str
    claims: list[Claim]
    sources: list[Quote]
    cut: list[dict] = field(default_factory=list)   # claims removed, with the reason
    mode: str = "llm"


def _numbers(s: str) -> set[str]:
    return {re.sub(r"[\s,]", "", m.group(0)).lower().rstrip(".") for m in NUM.finditer(s)}


def _bare(n: str) -> str:
    return re.sub(r"[^\d.]", "", n)


def draft_memo(lib: Library, topic: str, llm: Llm | None, k: int = 8) -> Memo:
    hits = lib.search(topic, k)
    sources = [h.quote for h in hits]
    if not sources:
        return Memo(topic, [], [], mode="empty")
    if llm is None:  # no model: an extractive memo, every line is a verbatim quote
        return Memo(topic, [Claim(f'{q.title}: "{q.text}"', [q.ref]) for q in sources[:5]], sources, mode="extractive")

    listing = "\n".join(f"[Q{i + 1}] ({q.role}, {q.title}, {q.ref}) {q.text}" for i, q in enumerate(sources))
    raw = llm(MEMO_SYSTEM, f"Topic: {topic}\n\nQuotes:\n{listing}")
    claims, cut = [], []
    for line in raw.splitlines():
        line = line.strip()
        if not line.startswith("- "):
            continue
        nums = [int(n) for n in re.findall(r"\[Q(\d+)\]", line)]
        text = re.sub(r"\s*\[Q\d+\]", "", line[2:]).strip()
        valid = [sources[n - 1] for n in nums if 1 <= n <= len(sources)]
        if not valid:
            cut.append({"claim": text, "reason": "no valid quote cited"})
            continue
        cited_text = " ".join(q.text for q in valid)
        cited_nums = {_bare(n) for n in _numbers(cited_text)}
        unsupported = [n for n in _numbers(text) if _bare(n) and _bare(n) not in cited_nums]
        if unsupported:
            cut.append({"claim": text, "reason": f"number not in cited quotes: {', '.join(sorted(unsupported))}"})
            continue
        claims.append(Claim(text, [q.ref for q in valid]))
    return Memo(topic, claims, sources, cut)


def claude(api_key: str, model: str = "claude-sonnet-4-5") -> Llm:
    import httpx

    def call(system: str, user: str) -> str:
        r = httpx.post("https://api.anthropic.com/v1/messages", timeout=60, headers={
            "x-api-key": api_key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
            json={"model": model, "max_tokens": 700, "system": system, "messages": [{"role": "user", "content": user}]})
        r.raise_for_status()
        return "".join(b.get("text", "") for b in r.json()["content"])
    return call


def memo_to_dict(m: Memo) -> dict:
    return {"topic": m.topic, "mode": m.mode,
            "claims": [{"text": c.text, "refs": c.refs} for c in m.claims],
            "cut": m.cut,
            "sources": [quote_to_dict(q) for q in m.sources]}


def quote_to_dict(q: Quote) -> dict:
    return {"call_id": q.call_id, "t": q.t, "ref": q.ref, "role": q.role, "title": q.title, "text": q.text}
