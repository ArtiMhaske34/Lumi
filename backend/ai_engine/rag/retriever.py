"""Local evidence search and optional account-scoped vector retrieval."""
from pathlib import Path
import os
import re
from uuid import uuid4
from backend.file_utils import extract_text
from database.db import SessionLocal
from database.models import File

PERSIST_DIR = Path("database/chroma_starlore")


def sections(path):
    path = Path(path)
    if path.suffix == ".pdf":
        from pypdf import PdfReader
        for n, page in enumerate(PdfReader(path).pages, 1):
            yield f"Page {n}", page.extract_text() or ""
    elif path.suffix == ".pptx":
        from pptx import Presentation
        for n, slide in enumerate(Presentation(path).slides, 1):
            yield f"Slide {n}", "\n".join(getattr(x, "text", "") for x in slide.shapes)
    else:
        for n, line in enumerate(extract_text(str(path)).splitlines(), 1):
            yield f"Paragraph {n}", line


def passages(user_id):
    from langchain_text_splitters import RecursiveCharacterTextSplitter
    splitter = RecursiveCharacterTextSplitter(chunk_size=900, chunk_overlap=150)
    with SessionLocal() as db:
        for file in db.query(File).filter_by(user_id=user_id):
            for location, text in sections(file.file_path):
                for idx, chunk in enumerate(splitter.split_text(text)):
                    yield {"content": chunk, "source": dict(title=file.title, location=location,
                           file_id=file.id, user_id=user_id, chunk=idx)}


def tokens(text):
    ignore = set("what is does a an do in at of it the tell me how why about my according to from say notes explain describe and for are can please which i should you this with on".split())
    return set(re.findall(r"[\w-]+", text.casefold())) - ignore


def rank(question, candidates, k=5):
    terms = tokens(question)
    scored = []
    for hit in candidates:
        words = tokens(hit["content"])
        overlap = terms & words
        if overlap and len(overlap) >= 0.75 * len(terms):
            scored.append((len(overlap), -len(words), hit))
    return [r[2] for r in sorted(scored, key=lambda r: r[:2], reverse=True)[:k]]


def vector_store(user_id, name):
    from langchain_community.vectorstores import Chroma
    from langchain_google_genai import GoogleGenerativeAIEmbeddings
    model = os.getenv("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001")
    return Chroma(persist_directory=str(PERSIST_DIR / str(user_id)), collection_name=name,
                  embedding_function=GoogleGenerativeAIEmbeddings(model=model, google_api_key=os.environ["GEMINI_API_KEY"]))


def build_index(user_id):
    rows = list(passages(user_id))
    if not rows:
        return 0
    directory = PERSIST_DIR / str(user_id)
    directory.mkdir(parents=True, exist_ok=True)
    name = "notes_" + uuid4().hex
    store = vector_store(user_id, name)
    store.add_texts([r["content"] for r in rows], metadatas=[r["source"] for r in rows])
    tmp = directory / name
    tmp.write_text(name)
    tmp.replace(directory / "current")
    return len(rows)


def retrieve(query, *, user_id, k=5):
    pointer = PERSIST_DIR / str(user_id) / "current"
    if pointer.exists():
        try:
            store = vector_store(user_id, pointer.read_text())
            docs = store.similarity_search(query, k=k, filter={"user_id": user_id})
            hits = rank(query, [{"content": d.page_content, "source": d.metadata} for d in docs], k)
            if hits:
                return hits
        except Exception:
            import logging
            logging.warning("Vector search unavailable, using local passages")
    return rank(query, passages(user_id), k)
