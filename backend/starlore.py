"""Starlore API coordination: document-grounded study answers and indexing."""

from backend.session import uid
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.ai_engine.agents.base import ask
from backend.ai_engine.rag.retriever import build_index, retrieve


router = APIRouter(prefix="/starlore", tags=["Starlore"])


class VaultQuestion(BaseModel):
    question: str = Field(min_length=3, max_length=2000)


class ReindexRequest(BaseModel):
    pass


@router.post("/reindex")
def reindex_documents(data: ReindexRequest):
    try:
        return {"chunks_indexed": build_index(uid())}
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail="Service unavailable. Please retry later.") from exc


@router.post("/query")
def query_documents(data: VaultQuestion):
    from backend.ai_engine.rag.retriever import passages, rank
    hits = rank(data.question, passages(uid()))
    if not hits:
        return {"response": "I could not find a matching passage in your notes.", "sources": []}
    return {"response": hits[0]["content"],
            "sources": [h["source"]["title"] + " · " + h["source"]["location"] for h in hits[:1]]}
