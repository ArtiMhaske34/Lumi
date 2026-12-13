"""Starlore API coordination: document-grounded study answers and indexing."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.ai_engine.agents.base import ask
from backend.ai_engine.rag.retriever import build_index, retrieve


router = APIRouter(prefix="/starlore", tags=["Starlore"])


class VaultQuestion(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    user_id: int = Field(default=1, ge=1)


class ReindexRequest(BaseModel):
    user_id: int = Field(default=1, ge=1)


@router.post("/reindex")
def reindex_documents(data: ReindexRequest):
    try:
        return {"chunks_indexed": build_index(data.user_id)}
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/query")
def query_documents(data: VaultQuestion):
    try:
        hits = retrieve(data.question, user_id=data.user_id)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    if not hits:
        raise HTTPException(
            status_code=404,
            detail="No relevant indexed material was found in your knowledge vault.",
        )

    evidence = "\n\n".join(
        f"[Source: {hit['source'].get('title', 'Untitled document')}]\n{hit['content']}"
        for hit in hits
    )
    prompt = f"""You are Starlore, the document-grounded study assistant.
Answer the student's question using only the retrieved knowledge-vault excerpts.
If the excerpts do not support a point, state that the uploaded material does not provide it.
Do not invent facts. Explain clearly with headings or examples when useful.

Question: {data.question}

Retrieved excerpts:
{evidence}
"""
    response = ask(prompt, complex_request=True)
    sources = list(dict.fromkeys(hit["source"].get("title", "Untitled document") for hit in hits))
    return {"response": response, "sources": sources}
