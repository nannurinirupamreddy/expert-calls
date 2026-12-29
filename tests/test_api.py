from fastapi.testclient import TestClient

from callintel.web import app, get_llm

client = TestClient(app)


def test_search_and_role_validation():
    r = client.get("/api/search", params={"q": "Sage Intacct sync"})
    assert r.status_code == 200 and r.json()[0]["call_id"] in {"C03", "CH2", "E05"}
    assert client.get("/api/search", params={"q": "price", "role": "vc"}).status_code == 422
    assert client.get("/api/search", params={"q": "x"}).status_code == 422


def test_call_transcript_and_404():
    body = client.get("/api/calls/CH1").json()
    assert body["role"] == "churned" and len(body["turns"]) == 4
    assert client.get("/api/calls/ZZ9").status_code == 404


def test_memo_uses_the_model_and_reports_cut_claims():
    app.dependency_overrides[get_llm] = lambda: (lambda s, u: "- Paywise wins about 40 percent of deals [Q1]\n- Paywise wins 90 percent [Q1]")
    try:
        body = client.post("/api/memo", json={"topic": "Paywise win rate"}).json()
    finally:
        app.dependency_overrides.clear()
    assert [c["text"] for c in body["claims"]] == ["Paywise wins about 40 percent of deals"]
    assert "90" in body["cut"][0]["reason"]
