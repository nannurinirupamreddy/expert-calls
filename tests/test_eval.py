import json
from pathlib import Path

from callintel.core import Library

ROOT = Path(__file__).resolve().parent.parent


def test_retrieval_eval_20_investor_questions():
    lib = Library.load()
    qs = json.loads((ROOT / "data" / "questions.json").read_text())
    at1 = at3 = 0
    misses = []
    for x in qs:
        ranked = list(dict.fromkeys(h.quote.call_id for h in lib.search(x["q"], 10)))
        at1 += bool(ranked) and ranked[0] in x["expect"]
        hit3 = any(i in x["expect"] for i in ranked[:3])
        at3 += hit3
        if not hit3:
            misses.append(x["q"])
    (ROOT / "eval-results.json").write_text(json.dumps({"questions": len(qs), "hitAt1": at1, "hitAt3": at3, "missesAt3": misses}, indent=2))
    assert at3 / len(qs) >= 0.9
