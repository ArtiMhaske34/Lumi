from uuid import uuid4
from pathlib import Path
from fastapi import HTTPException
from fastapi import APIRouter, UploadFile, File
import shutil
import os

from backend.file_utils import extract_text

from backend.gemini_service import (
    generate_summary,
    generate_subject,
    generate_tags
)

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

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(
            file.file,
            buffer
        )

    db = SessionLocal()

    # Extract text
    text = extract_text(file_path)

    # Generate AI metadata
    subject = generate_subject(text)

    tags = generate_tags(text)

    summary = generate_summary(text)

    # Save in DB
    new_file = FileModel(
        user_id=1,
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

    return {
        "message": "File uploaded and saved to database",
        "filename": file.filename,
        "subject": subject,
        "tags": tags
    }


@router.get("/files")
def get_files():

    db = SessionLocal()

    files = db.query(FileModel).all()

    result = []

    for file in files:

        result.append({
            "id": file.id,
            "title": file.title,
            "file_name": file.file_name,
            "file_type": file.file_type,
            "file_path": file.file_path,
            "subject": file.subject,
            "summary": file.summary,
            "tags": file.tags
        })

    return result