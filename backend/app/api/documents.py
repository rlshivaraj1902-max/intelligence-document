from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Document
from app.chunk_models import DocumentChunk
from app.services.document_processor import extract_text
from app.services.chunking_service import create_hierarchical_chunks


router = APIRouter()

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


# =========================================================
# UPLOAD DOCUMENT
# =========================================================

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

    saved_filename = (
        f"{file_id}{file_extension}"
    )

    file_path = UPLOAD_DIR / saved_filename

    try:
        # -------------------------------------------------
        # 1. Save uploaded file
        # -------------------------------------------------

        with open(file_path, "wb") as buffer:

            while chunk := await file.read(
                1024 * 1024
            ):
                buffer.write(chunk)

        # -------------------------------------------------
        # 2. Extract text
        # -------------------------------------------------

        extracted_text = extract_text(
            file_path
        )

        file_size = file_path.stat().st_size

        # -------------------------------------------------
        # 3. Create document record
        # -------------------------------------------------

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

        # Generate document.id
        db.flush()

        # -------------------------------------------------
        # 4. Create hierarchical chunks
        # -------------------------------------------------

        hierarchical_chunks = (
            create_hierarchical_chunks(
                extracted_text
            )
        )

        # -------------------------------------------------
        # 5. Create parent chunks
        # -------------------------------------------------

        parent_chunk_id_map = {}

        parent_count = 0
        child_count = 0

        for chunk in hierarchical_chunks:

            if chunk["chunk_level"] != "parent":
                continue

            document_chunk = DocumentChunk(
                document_id=document.id,
                parent_chunk_id=None,
                chunk_index=chunk["chunk_index"],
                chunk_level="parent",
                section_index=chunk["section_index"],
                section_title=chunk["section_title"],
                chunk_text=chunk["chunk_text"],
                page_number=None,
            )

            db.add(document_chunk)

            # Generate database ID
            db.flush()

            # Map generated chunk index
            # to actual database ID.
            parent_chunk_id_map[
                chunk["chunk_index"]
            ] = document_chunk.id

            parent_count += 1

        # -------------------------------------------------
        # 6. Create child chunks
        # -------------------------------------------------

        for chunk in hierarchical_chunks:

            if chunk["chunk_level"] != "child":
                continue

            parent_chunk_index = (
                chunk["parent_chunk_index"]
            )

            parent_database_id = (
                parent_chunk_id_map.get(
                    parent_chunk_index
                )
            )

            if parent_database_id is None:
                raise ValueError(
                    "Parent chunk not found for "
                    f"child chunk "
                    f"{chunk['chunk_index']}"
                )

            document_chunk = DocumentChunk(
                document_id=document.id,
                parent_chunk_id=parent_database_id,
                chunk_index=chunk["chunk_index"],
                chunk_level="child",
                section_index=chunk["section_index"],
                section_title=chunk["section_title"],
                chunk_text=chunk["chunk_text"],
                page_number=None,
            )

            db.add(document_chunk)

            child_count += 1

        # -------------------------------------------------
        # 7. Commit everything
        # -------------------------------------------------

        db.commit()

        db.refresh(document)

        # -------------------------------------------------
        # 8. Return upload result
        # -------------------------------------------------

        return {
            "message": (
                "Document uploaded, processed, "
                "and hierarchically chunked "
                "successfully"
            ),
            "file_id": file_id,
            "filename": file.filename,
            "saved_filename": saved_filename,
            "file_type": file_extension,
            "file_size": file_size,
            "status": document.status,
            "text_length": len(extracted_text),
            "parent_chunk_count": parent_count,
            "child_chunk_count": child_count,
            "total_chunk_count": (
                parent_count + child_count
            ),
        }

    except Exception as error:

        db.rollback()

        if file_path.exists():
            file_path.unlink()

        raise HTTPException(
            status_code=500,
            detail=(
                "Document processing failed: "
                f"{str(error)}"
            ),
        )


# =========================================================
# GET ALL DOCUMENTS
# =========================================================

@router.get("/")
def get_documents(
    db: Session = Depends(get_db),
):
    documents = (
        db.query(Document)
        .order_by(
            Document.created_at.desc()
        )
        .all()
    )

    return {
        "count": len(documents),
        "documents": [
            {
                "id": document.id,
                "file_id": document.file_id,
                "filename": document.filename,
                "saved_filename": (
                    document.saved_filename
                ),
                "file_type": document.file_type,
                "file_size": document.file_size,
                "status": document.status,
                "created_at": document.created_at,
                "updated_at": document.updated_at,
            }
            for document in documents
        ],
    }


# =========================================================
# GET DOCUMENT CHUNKS
# IMPORTANT:
# This route must come BEFORE /{file_id}
# =========================================================

@router.get("/{file_id}/chunks")
def get_document_chunks(
    file_id: str,
    db: Session = Depends(get_db),
):
    document = (
        db.query(Document)
        .filter(
            Document.file_id == file_id
        )
        .first()
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found",
        )

    chunks = (
        db.query(DocumentChunk)
        .filter(
            DocumentChunk.document_id
            == document.id
        )
        .order_by(
            DocumentChunk.id
        )
        .all()
    )

    return {
        "document_id": document.id,
        "file_id": document.file_id,
        "filename": document.filename,
        "total_chunks": len(chunks),
        "chunks": [
            {
                "id": chunk.id,
                "chunk_index": chunk.chunk_index,
                "chunk_level": chunk.chunk_level,
                "parent_chunk_id": (
                    chunk.parent_chunk_id
                ),
                "section_index": (
                    chunk.section_index
                ),
                "section_title": (
                    chunk.section_title
                ),
                "page_number": (
                    chunk.page_number
                ),
                "chunk_text": chunk.chunk_text,
                "created_at": chunk.created_at,
            }
            for chunk in chunks
        ],
    }


# =========================================================
# GET SINGLE DOCUMENT
# =========================================================

@router.get("/{file_id}")
def get_document(
    file_id: str,
    db: Session = Depends(get_db),
):
    document = (
        db.query(Document)
        .filter(
            Document.file_id == file_id
        )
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
        "saved_filename": (
            document.saved_filename
        ),
        "file_path": document.file_path,
        "file_type": document.file_type,
        "file_size": document.file_size,
        "status": document.status,
        "extracted_text": (
            document.extracted_text
        ),
        "created_at": document.created_at,
        "updated_at": document.updated_at,
    }