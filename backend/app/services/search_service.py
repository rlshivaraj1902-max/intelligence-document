from typing import Any, Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.chunk_models import DocumentChunk
from app.models import Document
from app.services.embedding_service import generate_embedding


RERANK_CANDIDATE_MULTIPLIER = 4


def _chunk_result(
    chunk: DocumentChunk,
    filename: str,
) -> dict[str, Any]:
    return {
        "chunk_id": chunk.id,
        "document_id": chunk.document_id,
        "filename": filename,
        "parent_chunk_id": chunk.parent_chunk_id,
        "chunk_index": chunk.chunk_index,
        "chunk_level": chunk.chunk_level,
        "section_index": chunk.section_index,
        "section_title": chunk.section_title,
        "page_number": chunk.page_number,
        "chunk_text": chunk.chunk_text,
        "modality": chunk.modality,
        "table_data": chunk.table_data,
    }


def search_similar_chunks(
    db: Session,
    query: str,
    top_k: int = 5,
    document_ids: Sequence[int] | None = None,
    user_id: int | None = None,
) -> list[dict[str, Any]]:
    """
    Perform semantic similarity search using pgvector.

    Steps:
    1. Convert the user's query into an embedding.
    2. Compare it with stored chunk embeddings.
    3. Return the most similar chunks.
    """

    if not query or not query.strip():
        raise ValueError(
            "Search query cannot be empty."
        )

    if top_k <= 0:
        raise ValueError(
            "top_k must be greater than zero."
        )

    if document_ids is not None and not document_ids:
        raise ValueError("document_ids cannot be empty.")

    query_embedding = generate_embedding(
        query.strip()
    )

    distance = (
        DocumentChunk.embedding.cosine_distance(
            query_embedding
        )
    )

    statement = (
        select(
            DocumentChunk,
            Document.filename,
            distance.label("distance"),
        )
        .join(Document, Document.id == DocumentChunk.document_id)
        .where(
            DocumentChunk.embedding.is_not(None)
        )
        .where(
            DocumentChunk.chunk_level == "child"
        )
        .where(Document.user_id == user_id if user_id is not None else True)
        .where(
            DocumentChunk.document_id.in_(document_ids)
            if document_ids is not None
            else True
        )
        .order_by(distance)
        .limit(top_k)
    )

    results = db.execute(
        statement
    ).all()

    search_results = []

    for chunk, filename, distance_value in results:

        similarity = 1 - float(
            distance_value
        )

        result = _chunk_result(chunk, filename)
        result["similarity"] = similarity
        search_results.append(result)

    return search_results


def search_keyword_chunks(
    db: Session,
    query: str,
    top_k: int = 5,
    document_ids: Sequence[int] | None = None,
    user_id: int | None = None,
) -> list[dict[str, Any]]:
    """Search child chunks using PostgreSQL full-text search."""

    if not query or not query.strip():
        raise ValueError("Search query cannot be empty.")

    if top_k <= 0:
        raise ValueError("top_k must be greater than zero.")

    if document_ids is not None and not document_ids:
        raise ValueError("document_ids cannot be empty.")

    search_vector = func.to_tsvector(
        "english",
        DocumentChunk.chunk_text,
    )
    search_query = func.plainto_tsquery(
        "english",
        query.strip(),
    )
    rank = func.ts_rank_cd(search_vector, search_query)

    statement = (
        select(DocumentChunk, Document.filename, rank.label("rank"))
        .join(Document, Document.id == DocumentChunk.document_id)
        .where(DocumentChunk.chunk_level == "child")
        .where(Document.user_id == user_id if user_id is not None else True)
        .where(search_vector.op("@@")(search_query))
        .where(
            DocumentChunk.document_id.in_(document_ids)
            if document_ids is not None
            else True
        )
        .order_by(rank.desc(), DocumentChunk.id)
        .limit(top_k)
    )

    results = db.execute(statement).all()
    search_results = []

    for chunk, filename, rank_value in results:
        result = _chunk_result(chunk, filename)
        result["keyword_score"] = float(rank_value)
        search_results.append(result)

    return search_results


def search_hybrid_chunks(
    db: Session,
    query: str,
    top_k: int = 5,
    document_ids: Sequence[int] | None = None,
    user_id: int | None = None,
) -> list[dict[str, Any]]:
    """Fuse semantic and PostgreSQL keyword results with reciprocal rank."""

    if not query or not query.strip():
        raise ValueError("Search query cannot be empty.")

    if top_k <= 0:
        raise ValueError("top_k must be greater than zero.")

    if document_ids is not None and not document_ids:
        raise ValueError("document_ids cannot be empty.")

    candidate_k = top_k * RERANK_CANDIDATE_MULTIPLIER
    semantic_results = search_similar_chunks(
        db,
        query,
        candidate_k,
        document_ids=document_ids,
        user_id=user_id,
    )
    keyword_results = search_keyword_chunks(
        db,
        query,
        candidate_k,
        document_ids=document_ids,
        user_id=user_id,
    )
    fused: dict[int, dict[str, Any]] = {}
    reciprocal_rank_constant = 60

    for rank, result in enumerate(semantic_results, start=1):
        chunk_id = result["chunk_id"]
        fused[chunk_id] = {
            **result,
            "semantic_score": result["similarity"],
            "keyword_score": 0.0,
            "hybrid_score": 1 / (reciprocal_rank_constant + rank),
        }

    for rank, result in enumerate(keyword_results, start=1):
        chunk_id = result["chunk_id"]
        reciprocal_score = 1 / (reciprocal_rank_constant + rank)
        if chunk_id in fused:
            fused[chunk_id]["keyword_score"] = result["keyword_score"]
            fused[chunk_id]["hybrid_score"] += reciprocal_score
        else:
            fused[chunk_id] = {
                **result,
                "similarity": 0.0,
                "semantic_score": 0.0,
                "hybrid_score": reciprocal_score,
            }

    fused_results = sorted(
        fused.values(),
        key=lambda result: result["hybrid_score"],
        reverse=True,
    )

    return fused_results[:top_k]
