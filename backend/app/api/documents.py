from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Document
from app.services.document_processor import extract_text


router = APIRouter()

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    file_id = str(uuid4())

    file_extension = Path(file.filename).suffix

    saved_filename = f"{file_id}{file_extension}"

    file_path = UPLOAD_DIR / saved_filename

    # Save uploaded file
    with open(file_path, "wb") as buffer:
        while chunk := await file.read(1024 * 1024):
            buffer.write(chunk)

    # Extract text
    extracted_text = extract_text(file_path)

    document = Document(
        file_id=file_id,
        filename=file.filename,
        saved_filename=saved_filename,
        file_path=str(file_path),
        file_type=file.content_type or "application/octet-stream",
        file_size=file_path.stat().st_size,
        extracted_text=extracted_text,
    )
    db.add(document)
    db.commit()
    db.refresh(document)

    return {
        "message": "Document uploaded and processed successfully",
        "document_id": document.id,
        "file_id": file_id,
        "filename": file.filename,
        "saved_filename": saved_filename,
        "text_length": len(extracted_text),
        "text": extracted_text,
    }