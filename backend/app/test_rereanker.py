from app.services.reranking_service import (
    rerank_chunks,
)


def main():
    query = (
        "How does PostgreSQL store "
        "document embeddings?"
    )

    chunks = [
        {
            "chunk_id": 1,
            "chunk_text": (
                "PostgreSQL with pgvector "
                "stores document embeddings "
                "as vector data."
            ),
        },
        {
            "chunk_id": 2,
            "chunk_text": (
                "The application provides "
                "authentication using JWT."
            ),
        },
        {
            "chunk_id": 3,
            "chunk_text": (
                "The document processing pipeline "
                "extracts text from PDF files."
            ),
        },
        {
            "chunk_id": 4,
            "chunk_text": (
                "pgvector supports similarity "
                "search over embedding vectors "
                "inside PostgreSQL."
            ),
        },
    ]

    results = rerank_chunks(
        query=query,
        chunks=chunks,
        top_k=4,
    )

    print()
    print("===================================")
    print("Reranking Results")
    print("===================================")

    for rank, result in enumerate(
        results,
        start=1,
    ):
        print()
        print(f"Rank       : {rank}")
        print(
            f"Chunk ID   : {result['chunk_id']}"
        )
        print(
            f"Score      : "
            f"{result['reranker_score']:.4f}"
        )
        print(
            f"Text       : "
            f"{result['chunk_text']}"
        )

    print()
    print("===================================")


if __name__ == "__main__":
    main()