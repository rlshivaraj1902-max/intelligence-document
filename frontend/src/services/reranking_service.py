from typing import Any

from sentence_transformers import CrossEncoder


MODEL_NAME = "BAAI/bge-reranker-base"


# Load the reranker model once when the service starts.
# This prevents loading the model for every request.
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
        Candidate chunks returned by hybrid search.

    top_k:
        Number of highest-ranked chunks to return.

    Returns
    -------
    list[dict]
        Reranked chunks with reranker scores.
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
    #
    # Each pair is:
    #
    #     [user query, document chunk]
    #
    pairs = [
        [
            query.strip(),
            chunk["chunk_text"],
        ]
        for chunk in chunks
    ]

    # Ask the cross-encoder to calculate
    # relevance scores for every query/chunk pair.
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

    # Return only the requested number of
    # highest-ranked chunks.
    return reranked_chunks[:top_k]