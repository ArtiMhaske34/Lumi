from backend.session import uid
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from .orchestrator import run_lumi

router = APIRouter(prefix="/ai", tags=["Real AI"])

class LumiRequest(BaseModel):
    message: str
    use_memory: bool = False

@router.post("/lumi")
def lumi(data: LumiRequest):
    if not data.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")
    try:
        return run_lumi(data.message, uid(), data.use_memory)
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Service unavailable. Please retry later.") from exc

@router.post("/rag/reindex")
def rag_reindex():
    from .rag.retriever import build_index
    try:
        return {"chunks_indexed": build_index(uid())}
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Service unavailable. Please retry later.") from exc
