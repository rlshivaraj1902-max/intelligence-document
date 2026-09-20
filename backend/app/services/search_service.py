from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.chunk_models import DocumentChunk
from app.models import Document
from app.services.embedding_service import generate_embedding


def search_similar_chunks(
    db: Session,
    query: str,
    top_k: int = 5,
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

        search_results.append(
            {
                "chunk_id": chunk.id,
                "document_id": chunk.document_id,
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
                "similarity": similarity,
            }
        )

    return search_results