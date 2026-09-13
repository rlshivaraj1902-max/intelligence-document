from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, File, UploadFile

from app.services.document_processor import extract_text
from app.services.text_cleaner import clean_text
from app.services.text_chunker import chunk_text


router = APIRouter()

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


@router.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    file_id = str(uuid4())

    file_extension = Path(file.filename).suffix

    saved_filename = f"{file_id}{file_extension}"

    file_path = UPLOAD_DIR / saved_filename

    # 1. Save uploaded file
    with open(file_path, "wb") as buffer:
        while chunk := await file.read(1024 * 1024):
            buffer.write(chunk)

    # 2. Extract text
    extracted_text = extract_text(file_path)

    # 3. Clean text
    cleaned_text = clean_text(extracted_text)

    # 4. Split text into chunks
    chunks = chunk_text(cleaned_text)

    return {
        "message": "Document uploaded and processed successfully",
        "file_id": file_id,
        "filename": file.filename,
        "saved_filename": saved_filename,
        "raw_text_length": len(extracted_text),
        "cleaned_text_length": len(cleaned_text),
        "chunk_count": len(chunks),
        "chunks": chunks,
    }