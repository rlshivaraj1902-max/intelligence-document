from typing import Any

from sentence_transformers import CrossEncoder


MODEL_NAME = "BAAI/bge-reranker-base"


# Load the reranker model once when the service starts.
reranker = CrossEncoder(
    MODEL_NAME
)


def rerank_chunks(
    query: str,
    chunks: list[dict[str, Any]],
    top_k: int = 5,
) -> list[dict[str, Any]]:
    """
    Rerank retrieved document chunks using
    a cross-encoder reranker.

    Parameters
    ----------
    query:
        User's search question.

    chunks:
        Candidate chunks returned by semantic
        or hybrid search.

    top_k:
        Number of final chunks to return.
    """

    if not query or not query.strip():
        raise ValueError(
            "Reranking query cannot be empty."
        )

    if not chunks:
        return []

    if top_k <= 0:
        raise ValueError(
            "top_k must be greater than zero."
        )

    # Create query-document pairs.
    pairs = [
        [
            query.strip(),
            chunk["chunk_text"],
        ]
        for chunk in chunks
    ]

    # Calculate cross-encoder relevance scores.
    scores = reranker.predict(
        pairs
    )

    reranked_chunks: list[dict[str, Any]] = []

    for chunk, score in zip(
        chunks,
        scores,
    ):
        result = dict(chunk)

        result["reranker_score"] = float(
            score
        )

        reranked_chunks.append(
            result
        )

    # Highest relevance score first.
    reranked_chunks.sort(
        key=lambda item: item["reranker_score"],
        reverse=True,
    )

    return reranked_chunks[:top_k]