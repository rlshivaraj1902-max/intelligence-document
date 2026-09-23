from pathlib import Path
from uuid import uuid4

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Query,
    UploadFile,
)
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.auth import get_current_user, get_owned_document
from app.models import Document
from app.user_models import User
from app.chunk_models import DocumentChunk

from app.services.search_service import (
    search_hybrid_chunks,
    search_similar_chunks,
)

from app.services.reranking_service import (
    rerank_chunks,
)

from app.services.document_processor import (
    extract_document_units,
)

from app.services.chunking_service import (
    create_hierarchical_chunks_from_units,
)

from app.services.embedding_service import (
    embed_missing_chunks,
)

from app.services.answer_service import (
    generate_grounded_answer,
)

from app.services.document_comparison_service import (
    prepare_document_comparison,
)

from app.services.document_insight_service import (
    InsightRequest,
    generate_document_insight,
)


router = APIRouter()

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


class DocumentComparisonRequest(BaseModel):
    question: str = Field(
        ...,
        min_length=1,
        description="Question or comparison request",
    )

    document_ids: list[int] = Field(
        ...,
        min_length=1,
        description="Database IDs of the documents to search",
    )

    top_k: int = Field(
        default=10,
        ge=1,
        le=50,
    )


# =========================================================
# UPLOAD DOCUMENT
# =========================================================

@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is required",
        )

    file_extension = Path(
        file.filename
    ).suffix.lower()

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
                f"Unsupported file type: "
                f"{file_extension}. "
                f"Allowed types: PDF, DOCX, PPTX, TXT."
            ),
        )

    storage_id = str(uuid4())

    saved_filename = (
        f"{storage_id}{file_extension}"
    )

    file_path = (
        UPLOAD_DIR / saved_filename
    )

    try:

        # =================================================
        # 1. SAVE ORIGINAL FILE
        # =================================================

        with open(
            file_path,
            "wb",
        ) as buffer:

            while chunk := await file.read(
                1024 * 1024
            ):
                buffer.write(chunk)

        file_size = file_path.stat().st_size

        # =================================================
        # 2. EXTRACT NORMALIZED DOCUMENT UNITS
        # =================================================

        document_units = (
            extract_document_units(
                file_path
            )
        )

        if not document_units:
            raise ValueError(
                "No text could be extracted "
                "from the document."
            )

        # =================================================
        # 3. CREATE COMBINED EXTRACTED TEXT
        # =================================================

        extracted_text = "\n\n".join(
            unit["text"]
            for unit in document_units
            if unit["text"]
        )

        # =================================================
        # 4. CREATE DOCUMENT RECORD
        # =================================================

        document = Document(
            user_id=user.id,
            file_id=f"pending-{storage_id}",
            filename=file.filename,
            saved_filename=saved_filename,
            file_path=str(file_path),
            file_type=file_extension,
            file_size=file_size,
            extracted_text=extracted_text,
            status="processed",
        )

        db.add(document)

        db.flush()

        document.file_id = f"FD{document.id:06d}"

        db.flush()

        # =================================================
        # 5. CREATE HIERARCHICAL CHUNKS
        # =================================================

        hierarchical_chunks = (
            create_hierarchical_chunks_from_units(
                document_units
            )
        )

        if not hierarchical_chunks:
            raise ValueError(
                "No chunks could be created "
                "from the document."
            )

        # =================================================
        # 6. INSERT PARENT CHUNKS FIRST
        # =================================================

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
                section_index=chunk[
                    "section_index"
                ],
                section_title=chunk[
                    "section_title"
                ],
                chunk_text=chunk["chunk_text"],
                embedding_text=chunk["embedding_text"],
                chunking_strategy=chunk["chunking_strategy"],
                modality=chunk["modality"],
                table_data=chunk.get("table_data"),
                page_number=(
                    chunk["unit_number"]
                    if chunk["unit_type"]
                    in {"page", "slide"}
                    else None
                ),
            )

            db.add(document_chunk)

            db.flush()

            parent_chunk_id_map[
                chunk["chunk_index"]
            ] = document_chunk.id

            parent_count += 1

        # =================================================
        # 7. INSERT CHILD CHUNKS
        # =================================================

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
                    "Parent chunk not found "
                    f"for child chunk "
                    f"{chunk['chunk_index']}"
                )

            document_chunk = DocumentChunk(
                document_id=document.id,
                parent_chunk_id=(
                    parent_database_id
                ),
                chunk_index=chunk["chunk_index"],
                chunk_level="child",
                section_index=chunk[
                    "section_index"
                ],
                section_title=chunk[
                    "section_title"
                ],
                chunk_text=chunk["chunk_text"],
                embedding_text=chunk["embedding_text"],
                chunking_strategy=chunk["chunking_strategy"],
                modality=chunk["modality"],
                table_data=chunk.get("table_data"),
                page_number=(
                    chunk["unit_number"]
                    if chunk["unit_type"]
                    in {"page", "slide"}
                    else None
                ),
            )

            db.add(document_chunk)

            child_count += 1

        # =================================================
        # 8. COMMIT CHUNKS BEFORE CALLING GEMINI
        # =================================================

        db.commit()

        embedding_result = embed_missing_chunks(
            db=db,
            document_id=document.id,
        )

        document.status = (
            "embedded"
            if embedding_result["remaining"] == 0
            else "embedding_failed"
        )

        db.commit()

        db.refresh(document)

        # =================================================
        # 9. RESPONSE
        # =================================================

        return {
            "message": (
                "Document uploaded, processed, "
                "and hierarchically chunked "
                "successfully"
            ),
            "file_id": document.file_id,
            "filename": file.filename,
            "saved_filename": saved_filename,
            "file_type": file_extension,
            "file_size": file_size,
            "status": document.status,
            "embedding_processed": (
                embedding_result["processed"]
            ),
            "embedding_failed": (
                embedding_result["failed"]
            ),
            "embedding_remaining": (
                embedding_result["remaining"]
            ),
            "document_unit_count": len(
                document_units
            ),
            "text_length": len(
                extracted_text
            ),
            "parent_chunk_count": (
                parent_count
            ),
            "child_chunk_count": (
                child_count
            ),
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
    user: User = Depends(get_current_user),
):
    documents = (
        db.query(Document)
        .filter(Document.user_id == user.id)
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
# SEMANTIC SEARCH + RERANKING
# =========================================================

@router.get("/search")
def search_documents(
    query: str = Query(
        ...,
        min_length=1,
        description="Natural-language search query",
    ),
    top_k: int = Query(
        5,
        ge=1,
        le=50,
        description="Number of final reranked chunks",
    ),
    document_ids: list[int] | None = Query(
        None,
        description="Optional document IDs to search",
    ),
    compare: bool | None = Query(
        None,
        description="Force comparison-oriented answer generation",
    ),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:

        # Retrieve more candidates than the final
        # number we want.
        candidate_k = min(
            max(top_k * 4, 20),
            50,
        )

        # =================================================
        # 1. SEMANTIC RETRIEVAL
        # =================================================

        retrieved_results = search_similar_chunks(
            db=db,
            query=query,
            top_k=candidate_k,
            document_ids=document_ids,
            user_id=user.id,
        )

        # =================================================
        # 2. CROSS-ENCODER RERANKING
        # =================================================

        results = rerank_chunks(
            query=query,
            chunks=retrieved_results,
            top_k=top_k,
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=(
                "Search and reranking failed: "
                f"{str(error)}"
            ),
        ) from error

    # =====================================================
    # 3. GROUNDED ANSWER GENERATION
    # =====================================================

    try:

        answer, sources = generate_grounded_answer(
            question=query,
            results=results,
            db=db,
            comparison=compare,
        )

    except ValueError as error:

        raise HTTPException(
            status_code=502,
            detail=str(error),
        ) from error

    return {
        "query": query.strip(),
        "count": len(results),
        "answer": answer,
        "sources": sources,
        "results": results,
    }


# =========================================================
# HYBRID SEARCH + RERANKING
# =========================================================

@router.get("/hybrid-search")
def hybrid_search_documents(
    query: str = Query(
        ...,
        min_length=1,
        description="Natural-language search query",
    ),
    top_k: int = Query(
        5,
        ge=1,
        le=50,
        description="Number of final reranked chunks",
    ),
    document_ids: list[int] | None = Query(
        None,
        description="Optional document IDs to search",
    ),
    compare: bool | None = Query(
        None,
        description="Force comparison-oriented answer generation",
    ),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:

        # Retrieve a larger candidate set first.
        candidate_k = min(
            max(top_k * 4, 20),
            50,
        )

        # =================================================
        # 1. HYBRID RETRIEVAL
        # =================================================

        retrieved_results = search_hybrid_chunks(
            db=db,
            query=query,
            top_k=candidate_k,
            document_ids=document_ids,
            user_id=user.id,
        )

        # =================================================
        # 2. CROSS-ENCODER RERANKING
        # =================================================

        results = rerank_chunks(
            query=query,
            chunks=retrieved_results,
            top_k=top_k,
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=(
                "Hybrid search and reranking failed: "
                f"{str(error)}"
            ),
        ) from error

    # =====================================================
    # 3. GROUNDED ANSWER GENERATION
    # =====================================================

    try:

        answer, sources = generate_grounded_answer(
            question=query,
            results=results,
            db=db,
            comparison=compare,
        )

    except ValueError as error:

        raise HTTPException(
            status_code=502,
            detail=str(error),
        ) from error

    return {
        "query": query.strip(),
        "count": len(results),
        "answer": answer,
        "sources": sources,
        "results": results,
    }


# =========================================================
# GET DOCUMENT CHUNKS
# IMPORTANT:
# These routes must come BEFORE /{file_id}
# =========================================================

@router.post("/{file_id}/insights")
def document_insights(
    file_id: str,
    request: InsightRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    document = get_owned_document(db, file_id, user)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")

    try:
        return generate_document_insight(
            db=db,
            document_id=document.id,
            insight_type=request.type,
            top_k=request.top_k,
        ).model_dump()
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail=f"Document insight generation failed: {str(error)}",
        ) from error

# =========================================================
# MULTI-DOCUMENT Q&A / COMPARISON
# =========================================================

@router.post("/compare")
def compare_documents(
    request: DocumentComparisonRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    owned_document_ids = set(
        db.query(Document.id)
        .filter(Document.id.in_(request.document_ids), Document.user_id == user.id)
        .all()
    )
    owned_document_ids = {document_id for (document_id,) in owned_document_ids}
    if set(request.document_ids) != owned_document_ids:
        raise HTTPException(status_code=404, detail="One or more documents were not found.")

    try:
        comparison = prepare_document_comparison(
            db=db,
            question=request.question,
            document_ids=request.document_ids,
            top_k=request.top_k,
        )

        if not comparison["results"]:
            return comparison

        answer, sources = generate_grounded_answer(
            question=request.question,
            results=comparison["results"],
        )

        return {
            "query": request.question,
            "document_ids": request.document_ids,
            "count": len(comparison["results"]),
            "answer": answer,
            "documents": comparison["documents"],
            "sources": sources,
            "results": comparison["results"],
            "context": comparison["context"],
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=(
                "Multi-document comparison failed: "
                f"{str(error)}"
            ),
        ) from error


@router.get("/{file_id}/chunks")
def get_document_chunks(
    file_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    document = get_owned_document(db, file_id, user)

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
                "embedding_text": chunk.embedding_text,
                "chunking_strategy": (
                    chunk.chunking_strategy
                ),
                "modality": chunk.modality,
                "table_data": chunk.table_data,
                "created_at": chunk.created_at,
            }
            for chunk in chunks
        ],
    }


@router.get("/{file_id}/chunks/{chunk_id}")
def get_document_chunk(
    file_id: str,
    chunk_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    document = get_owned_document(db, file_id, user)

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found",
        )

    chunk = (
        db.query(DocumentChunk)
        .filter(
            DocumentChunk.id == chunk_id,
            DocumentChunk.document_id == document.id,
        )
        .first()
    )

    if chunk is None:
        raise HTTPException(
            status_code=404,
            detail="Chunk not found for this document",
        )

    return {
        "document_id": document.id,
        "file_id": document.file_id,
        "filename": document.filename,
        "chunk": {
            "id": chunk.id,
            "chunk_index": chunk.chunk_index,
            "chunk_level": chunk.chunk_level,
            "parent_chunk_id": chunk.parent_chunk_id,
            "section_index": chunk.section_index,
            "section_title": chunk.section_title,
            "page_number": chunk.page_number,
            "chunk_text": chunk.chunk_text,
            "embedding_text": chunk.embedding_text,
            "chunking_strategy": chunk.chunking_strategy,
            "modality": chunk.modality,
            "table_data": chunk.table_data,
            "created_at": chunk.created_at,
        },
    }


@router.delete("/{file_id}/chunks/{chunk_id}")
def delete_document_chunk(
    file_id: str,
    chunk_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    document = get_owned_document(db, file_id, user)

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found",
        )

    chunk = (
        db.query(DocumentChunk)
        .filter(
            DocumentChunk.id == chunk_id,
            DocumentChunk.document_id == document.id,
        )
        .first()
    )

    if chunk is None:
        raise HTTPException(
            status_code=404,
            detail="Chunk not found for this document",
        )

    try:

        db.delete(chunk)
        db.commit()

    except Exception as error:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Chunk deletion failed: {str(error)}",
        )

    return {
        "message": "Chunk deleted successfully",
        "file_id": file_id,
        "chunk_id": chunk_id,
    }


@router.delete("/{file_id}")
def delete_document(
    file_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    document = get_owned_document(db, file_id, user)

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found",
        )

    stored_file_path = Path(
        document.file_path
    )

    try:

        if stored_file_path.exists():
            stored_file_path.unlink()

        db.delete(document)
        db.commit()

    except Exception as error:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Document deletion failed: {str(error)}",
        )

    return {
        "message": (
            "Document and its chunks "
            "deleted successfully"
        ),
        "file_id": file_id,
    }


# =========================================================
# GET SINGLE DOCUMENT
# =========================================================

@router.get("/{file_id}")
def get_document(
    file_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    document = get_owned_document(db, file_id, user)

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