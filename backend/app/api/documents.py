from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Document
from app.chunk_models import DocumentChunk
from app.services.document_processor import extract_text


router = APIRouter()


UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


def split_into_chunks(text: str, chunk_size: int = 1000) -> list[str]:
    """Split extracted text into non-empty chunks."""
    return [
        text[index:index + chunk_size].strip()
        for index in range(0, len(text), chunk_size)
        if text[index:index + chunk_size].strip()
    ]


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is required",
        )

    file_extension = Path(file.filename).suffix.lower()

    allowed_extensions = {
        ".pdf",
        ".docx",
        ".pptx",
        ".txt",
    }

    if file_extension not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Unsupported file type: {file_extension}. "
                f"Allowed types: PDF, DOCX, PPTX, TXT."
            ),
        )

    file_id = str(uuid4())

    saved_filename = f"{file_id}{file_extension}"

    file_path = UPLOAD_DIR / saved_filename

    try:
        # --------------------------------------------------
        # 1. Save uploaded file
        # --------------------------------------------------

        with open(file_path, "wb") as buffer:
            while chunk := await file.read(1024 * 1024):
                buffer.write(chunk)

        # --------------------------------------------------
        # 2. Extract text
        # --------------------------------------------------

        extracted_text = extract_text(file_path)

        # --------------------------------------------------
        # 3. Get file size
        # --------------------------------------------------

        file_size = file_path.stat().st_size

        # --------------------------------------------------
        # 4. Create document database record
        # --------------------------------------------------

        document = Document(
            file_id=file_id,
            filename=file.filename,
            saved_filename=saved_filename,
            file_path=str(file_path),
            file_type=file_extension,
            file_size=file_size,
            extracted_text=extracted_text,
            status="processed",
        )

        db.add(document)

        # Flush sends the INSERT to PostgreSQL and gives us
        # document.id without committing yet.
        db.flush()

        # --------------------------------------------------
        # 5. Split document into chunks
        # --------------------------------------------------

        chunks = split_into_chunks(extracted_text)

        # --------------------------------------------------
        # 6. Save chunks
        # --------------------------------------------------

        for index, chunk_text in enumerate(chunks):

            document_chunk = DocumentChunk(
                document_id=document.id,
                chunk_index=index,
                chunk_text=chunk_text,
                page_number=None,
            )

            db.add(document_chunk)

        # --------------------------------------------------
        # 7. Commit document + chunks together
        # --------------------------------------------------

        db.commit()

        # Refresh document after commit
        db.refresh(document)

        return {
            "message": (
                "Document uploaded, processed, and "
                "chunked successfully"
            ),
            "file_id": file_id,
            "filename": file.filename,
            "saved_filename": saved_filename,
            "file_type": file_extension,
            "file_size": file_size,
            "status": document.status,
            "text_length": len(extracted_text),
            "chunk_count": len(chunks),
        }

    except Exception as error:

        # Roll back database transaction
        db.rollback()

        # Delete uploaded file if processing failed
        if file_path.exists():
            file_path.unlink()

        raise HTTPException(
            status_code=500,
            detail=f"Document processing failed: {str(error)}",
        )


@router.get("/")
def get_documents(
    db: Session = Depends(get_db),
):
    documents = (
        db.query(Document)
        .order_by(Document.created_at.desc())
        .all()
    )

    return {
        "count": len(documents),
        "documents": [
            {
                "id": document.id,
                "file_id": document.file_id,
                "filename": document.filename,
                "saved_filename": document.saved_filename,
                "file_type": document.file_type,
                "file_size": document.file_size,
                "status": document.status,
                "created_at": document.created_at,
                "updated_at": document.updated_at,
            }
            for document in documents
        ],
    }


@router.get("/{file_id}")
def get_document(
    file_id: str,
    db: Session = Depends(get_db),
):
    document = (
        db.query(Document)
        .filter(Document.file_id == file_id)
        .first()
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found",
        )

    return {
        "id": document.id,
        "file_id": document.file_id,
        "filename": document.filename,
        "saved_filename": document.saved_filename,
        "file_path": document.file_path,
        "file_type": document.file_type,
        "file_size": document.file_size,
        "status": document.status,
        "extracted_text": document.extracted_text,
        "created_at": document.created_at,
        "updated_at": document.updated_at,
    }