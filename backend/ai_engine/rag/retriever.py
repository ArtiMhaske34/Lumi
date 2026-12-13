"""Persistent Chroma retrieval for the user-owned Starlore knowledge vault."""

from __future__ import annotations

import logging
import os
import shutil
from pathlib import Path

from backend.file_utils import extract_text
from database.db import SessionLocal
from database.models import File as FileModel


LOGGER = logging.getLogger(__name__)
BASE_DIR = Path(__file__).resolve().parents[3]
PERSIST_DIR = BASE_DIR / "database" / "chroma_starlore"


def _rag_dependencies():
    """Load optional RAG dependencies only when a RAG operation is requested."""
    try:
        from langchain_community.vectorstores import Chroma
        from langchain_google_genai import GoogleGenerativeAIEmbeddings
        from langchain_text_splitters import RecursiveCharacterTextSplitter
    except ImportError as exc:
        raise RuntimeError(
            "RAG dependencies are missing. Install requirements.txt."
        ) from exc
    return Chroma, GoogleGenerativeAIEmbeddings, RecursiveCharacterTextSplitter


def _embeddings(embeddings_class):
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is required for document embeddings.")
    return embeddings_class(
        model=os.getenv("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001"),
        google_api_key=api_key,
    )


def build_index(user_id: int | None = None) -> int:
    """Rebuild the derived vector index from stored documents.

    Source files and SQLite records are never removed. Rebuilding only replaces
    Chroma's derived embeddings, avoiding duplicate chunks after re-indexing.
    """
    chroma_class, embeddings_class, splitter_class = _rag_dependencies()
    splitter = splitter_class(chunk_size=900, chunk_overlap=150)
    texts: list[str] = []
    metadata: list[dict] = []

    with SessionLocal() as db:
        query = db.query(FileModel)
        if user_id is not None:
            query = query.filter(FileModel.user_id == user_id)
        for file in query.all():
            try:
                text = extract_text(file.file_path)
            except (OSError, ValueError) as exc:
                LOGGER.warning("Skipping unreadable Starlore file %s: %s", file.id, exc)
                continue
            if not text.strip():
                LOGGER.warning("Skipping empty Starlore file %s", file.id)
                continue
            for chunk_number, chunk in enumerate(splitter.split_text(text)):
                texts.append(chunk)
                metadata.append(
                    {
                        "file_id": file.id,
                        "user_id": file.user_id,
                        "title": file.title or file.file_name or "Untitled document",
                        "chunk": chunk_number,
                    }
                )

    if not texts:
        return 0

    # Vector data is derived and reproducible from the source documents. Clear
    # it before rebuilding so document re-indexing cannot duplicate chunks.
    if PERSIST_DIR.exists():
        shutil.rmtree(PERSIST_DIR)
    PERSIST_DIR.mkdir(parents=True, exist_ok=True)
    chroma_class.from_texts(
        texts=texts,
        embedding=_embeddings(embeddings_class),
        metadatas=metadata,
        persist_directory=str(PERSIST_DIR),
        collection_name="starlore",
    )
    return len(texts)


def retrieve(query: str, *, user_id: int, k: int = 4) -> list[dict]:
    """Retrieve user-owned document chunks for a grounded Starlore answer."""
    if not query.strip():
        return []
    if not PERSIST_DIR.exists():
        build_index(user_id)

    chroma_class, embeddings_class, _ = _rag_dependencies()
    vector_store = chroma_class(
        persist_directory=str(PERSIST_DIR),
        embedding_function=_embeddings(embeddings_class),
        collection_name="starlore",
    )
    documents = vector_store.similarity_search(query, k=k, filter={"user_id": user_id})
    return [{"content": document.page_content, "source": document.metadata} for document in documents]
