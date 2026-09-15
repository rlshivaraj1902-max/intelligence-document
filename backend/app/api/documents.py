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

    file_extension = Path(
        file.filename
    ).suffix.lower()

    saved_filename = (
        f"{file_id}{file_extension}"
    )

    file_path = (
        UPLOAD_DIR / saved_filename
    )


    # Save uploaded file

    with open(
        file_path,
        "wb"
    ) as buffer:

        while chunk := await file.read(
            1024 * 1024
        ):

            buffer.write(chunk)


    # Extract text

    extracted_text = extract_text(
        file_path
    )


    # Get file size

    file_size = file_path.stat().st_size


    # Create database record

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


    # Save database record

    db.add(document)

    db.commit()

    db.refresh(document)


    return {

        "message":
            "Document uploaded and processed successfully",

        "file_id":
            file_id,

        "filename":
            file.filename,

        "saved_filename":
            saved_filename,

        "file_type":
            file_extension,

        "file_size":
            file_size,

        "status":
            document.status,

        "text_length":
            len(extracted_text),

    }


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

        "count":
            len(documents),

        "documents": [

            {

                "id":
                    document.id,

                "file_id":
                    document.file_id,

                "filename":
                    document.filename,

                "saved_filename":
                    document.saved_filename,

                "file_type":
                    document.file_type,

                "file_size":
                    document.file_size,

                "status":
                    document.status,

                "created_at":
                    document.created_at,

                "updated_at":
                    document.updated_at,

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
        .filter(
            Document.file_id == file_id
        )
        .first()
    )


    if document is None:

        return {

            "message":
                "Document not found"

        }


    return {

        "id":
            document.id,

        "file_id":
            document.file_id,

        "filename":
            document.filename,

        "saved_filename":
            document.saved_filename,

        "file_path":
            document.file_path,

        "file_type":
            document.file_type,

        "file_size":
            document.file_size,

        "status":
            document.status,

        "extracted_text":
            document.extracted_text,

        "created_at":
            document.created_at,

        "updated_at":
            document.updated_at,

    }