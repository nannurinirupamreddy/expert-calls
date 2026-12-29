from callintel.core import ROLES, Library, draft_memo

lib = Library.load()


def test_loads_20_calls_across_4_roles():
    calls = lib.calls()
    assert len(calls) == 20
    assert {c["role"] for c in calls.values()} == set(ROLES)


def test_every_result_is_an_exact_addressable_quote():
    for h in lib.search("multi-entity", 10):
        assert lib.get_quote(h.quote.call_id, h.quote.t) == h.quote


def test_role_filter_only_returns_that_role():
    assert {h.quote.role for h in lib.search("price", 10, roles=("competitor",))} == {"competitor"}


def test_synonyms_bridge_question_and_speaker_wording():
    ids = [h.quote.call_id for h in lib.search("why did customers churn", 5)]
    assert {"CH1", "CH2", "CH3"} & set(ids)


def test_compare_groups_by_role():
    out = lib.compare("pricing")
    assert set(out) == set(ROLES)
    assert all(h.quote.role == r for r, hits in out.items() for h in hits)


def test_unknown_quote_is_none():
    assert lib.get_quote("C01", "99:99") is None


# --- memo guardrails, with a fake model so the checks are deterministic

def fake(text):
    return lambda system, user: text


def test_extractive_memo_without_a_model_is_all_verbatim_quotes():
    m = draft_memo(lib, "multi-entity support", None)
    assert m.mode == "extractive" and m.claims
    for c in m.claims:
        q = lib.by_ref[c.refs[0]]
        assert q.text in c.text


def test_grounded_claims_survive():
    m = draft_memo(lib, "Paywise win rate", fake("- Paywise says it wins about 40 percent of deals against Ledgerly [Q1]"))
    assert len(m.claims) == 1 and m.cut == []
    assert m.claims[0].refs == [m.sources[0].ref]


def test_claim_citing_a_quote_that_does_not_exist_is_cut():
    m = draft_memo(lib, "Paywise win rate", fake("- Ledgerly dominates the market [Q42]"))
    assert m.claims == [] and m.cut[0]["reason"] == "no valid quote cited"


def test_uncited_claim_is_cut():
    m = draft_memo(lib, "Paywise win rate", fake("- Everyone loves Ledgerly"))
    assert m.claims == []


def test_claim_with_a_number_not_in_its_quote_is_cut():
    m = draft_memo(lib, "Paywise win rate", fake(
        "- Paywise wins about 40 percent of deals [Q1]\n- Paywise wins 65 percent of deals [Q1]"))
    assert [c.text for c in m.claims] == ["Paywise wins about 40 percent of deals"]
    assert "65" in m.cut[0]["reason"]


def test_prompt_only_contains_retrieved_quotes():
    seen = {}

    def spy(system, user):
        seen["user"] = user
        return ""
    m = draft_memo(lib, "Sage Intacct sync", spy)
    for i, q in enumerate(m.sources, 1):
        assert f"[Q{i}] ({q.role}, {q.title}, {q.ref}) {q.text}" in seen["user"]


def test_hyphenated_terms_do_not_match_lookalikes():
    churned = [h.quote.text for h in lib.compare("multi-entity")["churned"]]
    assert churned and all("multi-year" not in t for t in churned)
