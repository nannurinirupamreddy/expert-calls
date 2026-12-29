"""HTTP API + the built TypeScript reader (web/dist). Run: uvicorn callintel.web:app"""
import os
from pathlib import Path
from typing import Callable

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel

from .core import ROLES, Library, claude, draft_memo, memo_to_dict, quote_to_dict

lib = Library.load()
app = FastAPI(title="Expert Call Research")
DIST = Path(__file__).resolve().parent.parent / "web" / "dist"


def get_llm() -> Callable[[str, str], str] | None:
    key = os.environ.get("ANTHROPIC_API_KEY")
    return claude(key) if key else None


@app.get("/api/calls")
def calls():
    return list(lib.calls().values())


@app.get("/api/calls/{call_id}")
def call(call_id: str):
    quotes = [quote_to_dict(q) for q in lib.quotes if q.call_id == call_id]
    if not quotes:
        raise HTTPException(404, f"No call {call_id}")
    return {**lib.calls()[call_id], "turns": quotes}


@app.get("/api/search")
def search(q: str = Query(min_length=2, max_length=200), role: str | None = None, k: int = Query(8, ge=1, le=20)):
    if role and role not in ROLES:
        raise HTTPException(422, f"role must be one of {', '.join(ROLES)}")
    return [{**quote_to_dict(h.quote), "score": h.score} for h in lib.search(q, k, (role,) if role else None)]  # type: ignore[arg-type]


@app.get("/api/compare")
def compare(topic: str = Query(min_length=2, max_length=200)):
    return {r: [quote_to_dict(h.quote) for h in hits] for r, hits in lib.compare(topic).items()}


class MemoIn(BaseModel):
    topic: str


@app.post("/api/memo")
def memo(body: MemoIn, llm=Depends(get_llm)):
    if not 2 <= len(body.topic.strip()) <= 200:
        raise HTTPException(422, "topic must be 2-200 characters")
    return memo_to_dict(draft_memo(lib, body.topic.strip(), llm))


@app.get("/{path:path}")
def spa(path: str):
    f = (DIST / path).resolve()
    if path and f.is_file() and DIST in f.parents:
        return FileResponse(f)
    if not (DIST / "index.html").exists():
        raise HTTPException(404, "Build the web app first: cd web && npm run build")
    return FileResponse(DIST / "index.html")
