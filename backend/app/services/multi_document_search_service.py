from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.chunk_models import DocumentChunk
from app.models import Document
from app.services.embedding_service import generate_embedding
from app.services.reranking_service import rerank_chunks


def search_multiple_documents(
    db: Session,
    query: str,
    document_ids: list[int],
    top_k: int = 10,
) -> list[dict[str, Any]]:
    """
    Multi-document hybrid retrieval.

    Pipeline:

        Query
          ↓
        Gemini Embedding
          ↓
        Vector Search
          +
        PostgreSQL Keyword Search
          ↓
        Reciprocal Rank Fusion
          ↓
        Cross-Encoder Reranking
          ↓
        Final Results
    """

    if not query or not query.strip():
        raise ValueError(
            "Search query cannot be empty."
        )

    if not document_ids:
        raise ValueError(
            "At least one document must be selected."
        )

    if top_k <= 0:
        raise ValueError(
            "top_k must be greater than zero."
        )

    document_ids = list(
        dict.fromkeys(document_ids)
    )

    existing_document_ids = set(
        db.execute(
            select(Document.id).where(
                Document.id.in_(document_ids)
            )
        ).scalars().all()
    )

    missing_document_ids = [
        document_id
        for document_id in document_ids
        if document_id not in existing_document_ids
    ]

    if missing_document_ids:
        raise ValueError(
            "The following document IDs do not exist: "
            f"{missing_document_ids}"
        )

    candidate_k = min(
        max(top_k * 5, 30),
        100,
    )

    query_embedding = generate_embedding(
        query.strip()
    )

    vector_distance = (
        DocumentChunk.embedding.cosine_distance(
            query_embedding
        )
    )

    vector_statement = (
        select(
            DocumentChunk.id,
            DocumentChunk.document_id,
            vector_distance.label(
                "distance"
            ),
        )
        .where(
            DocumentChunk.document_id.in_(
                document_ids
            ),
            DocumentChunk.embedding.is_not(None),
            DocumentChunk.chunk_level == "child",
        )
        .order_by(
            vector_distance
        )
        .limit(candidate_k)
    )

    vector_rows = (
        db.execute(
            vector_statement
        )
        .all()
    )

    vector_rank: dict[int, int] = {}

    for rank, row in enumerate(
        vector_rows,
        start=1,
    ):
        vector_rank[row.id] = rank

    ts_query = func.plainto_tsquery(
        "english",
        query.strip(),
    )

    ts_vector = func.to_tsvector(
        "english",
        DocumentChunk.chunk_text,
    )

    keyword_rank_expression = func.ts_rank_cd(
        ts_vector,
        ts_query,
    )

    keyword_statement = (
        select(
            DocumentChunk.id,
            DocumentChunk.document_id,
            keyword_rank_expression.label(
                "keyword_rank"
            ),
        )
        .where(
            DocumentChunk.document_id.in_(
                document_ids
            ),
            DocumentChunk.chunk_level == "child",
            ts_vector.op("@@")(ts_query),
        )
        .order_by(
            keyword_rank_expression.desc()
        )
        .limit(candidate_k)
    )

    keyword_rows = (
        db.execute(
            keyword_statement
        )
        .all()
    )

    keyword_rank: dict[int, int] = {}

    for rank, row in enumerate(
        keyword_rows,
        start=1,
    ):
        keyword_rank[row.id] = rank

    rrf_constant = 60

    all_chunk_ids = set(
        vector_rank.keys()
    ).union(
        keyword_rank.keys()
    )

    fused_scores: dict[int, float] = {}

    for chunk_id in all_chunk_ids:

        score = 0.0

        if chunk_id in vector_rank:
            score += 1.0 / (
                rrf_constant
                + vector_rank[chunk_id]
            )

        if chunk_id in keyword_rank:
            score += 1.0 / (
                rrf_constant
                + keyword_rank[chunk_id]
            )

        fused_scores[chunk_id] = score

    if not fused_scores:
        return []

    chunks_statement = (
        select(
            DocumentChunk,
            Document.file_id,
            Document.filename,
        )
        .join(
            Document,
            Document.id
            == DocumentChunk.document_id,
        )
        .where(
            DocumentChunk.id.in_(
                list(fused_scores.keys())
            )
        )
    )

    rows = (
        db.execute(
            chunks_statement
        )
        .all()
    )

    results: list[dict[str, Any]] = []

    for chunk, file_id, filename in rows:

        vector_similarity = None

        if chunk.id in vector_rank:

            distance = db.execute(
                select(
                    DocumentChunk.embedding.cosine_distance(
                        query_embedding
                    )
                ).where(
                    DocumentChunk.id == chunk.id
                )
            ).scalar_one_or_none()

            if distance is not None:
                vector_similarity = (
                    1 - float(distance)
                )

        results.append(
            {
                "chunk_id": chunk.id,
                "document_id": chunk.document_id,
                "file_id": file_id,
                "filename": filename,
                "parent_chunk_id": (
                    chunk.parent_chunk_id
                ),
                "chunk_index": (
                    chunk.chunk_index
                ),
                "chunk_level": (
                    chunk.chunk_level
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
                "chunk_text": (
                    chunk.chunk_text
                ),
                "similarity": vector_similarity,
                "vector_rank": vector_rank.get(
                    chunk.id
                ),
                "keyword_rank": keyword_rank.get(
                    chunk.id
                ),
                "hybrid_score": fused_scores[
                    chunk.id
                ],
            }
        )

    results.sort(
        key=lambda item: item["hybrid_score"],
        reverse=True,
    )

    rerank_candidates = results[
        :candidate_k
    ]

    reranked_results = rerank_chunks(
        query=query.strip(),
        chunks=rerank_candidates,
        top_k=top_k,
    )

    return reranked_results
