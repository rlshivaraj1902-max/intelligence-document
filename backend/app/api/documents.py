from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, File, UploadFile

from app.services.document_processor import extract_text
from app.services.text_cleaner import clean_text


router = APIRouter()

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


@router.post("/upload")
async def upload_document(file: UploadFile = File(...)):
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

    # Clean extracted text
    cleaned_text = clean_text(extracted_text)

    return {
        "message": "Document uploaded and processed successfully",
        "file_id": file_id,
        "filename": file.filename,
        "saved_filename": saved_filename,
        "raw_text_length": len(extracted_text),
        "cleaned_text_length": len(cleaned_text),
        "text": cleaned_text,
    }