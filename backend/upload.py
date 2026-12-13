from uuid import uuid4
from pathlib import Path
from backend.session import uid
from fastapi import HTTPException
from fastapi import APIRouter, UploadFile, File
import shutil
import os

from backend.file_utils import extract_text

from backend.ai_engine.rag.retriever import sections, PERSIST_DIR
import zipfile

from database.db import SessionLocal
from database.models import File as FileModel

router = APIRouter()


@router.post("/upload-file")
async def upload_file(file: UploadFile = File(...)):

    upload_dir = "uploads"

    os.makedirs(upload_dir, exist_ok=True)

    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in {".pdf", ".docx", ".pptx", ".md", ".txt"}:
        raise HTTPException(status_code=415, detail="Unsupported document format")
    file_path = os.path.join(upload_dir, uuid4().hex + suffix)

    data = await file.read(5 * 1024 * 1024 + 1)
    if len(data) > 5 * 1024 * 1024:
        raise HTTPException(413, "Maximum upload size is 5 MB")
    target = Path(file_path)
    try:
        if suffix in {".txt", ".md"} and "\x00" in data.decode("utf8"):
            raise ValueError
        if suffix == ".pdf" and not data.startswith(b"%PDF-"):
            raise ValueError
        target.write_bytes(data)
        if suffix in {".docx", ".pptx"}:
            with zipfile.ZipFile(target) as archive:
                if sum(i.file_size for i in archive.infolist()) > 32 * 1024 * 1024:
                    raise ValueError
        if not any(text.strip() for _, text in sections(file_path)):
            raise ValueError
    except Exception:
        target.unlink(missing_ok=True)
        raise HTTPException(422, "Use a readable document with extractable text.")
    db = SessionLocal()
    subject = Path(file.filename).stem.replace("_", " ")[:100]
    tags = suffix[1:].upper()
    summary = "Not Generated Yet"

    # Save in DB
    new_file = FileModel(
        user_id=uid(),
        title=file.filename,
        file_name=file.filename,
        file_path=file_path,
        file_type=file.content_type,
        summary=summary,
        subject=subject,
        tags=tags
    )

    db.add(new_file)
    db.commit()
    (PERSIST_DIR / str(uid()) / "current").unlink(missing_ok=True)

    return {
        "message": "File uploaded and saved to database",
        "filename": file.filename,
        "subject": subject,
        "tags": tags
    }


@router.get("/files")
def get_files():

    db = SessionLocal()

    files = db.query(FileModel).filter(FileModel.user_id == uid()).all()

    result = []

    for file in files:

        result.append({
            "id": file.id,
            "title": file.title,
            "file_name": file.file_name,
            "file_type": file.file_type,
            "subject": file.subject,
            "summary": file.summary,
            "tags": file.tags
        })

    return result