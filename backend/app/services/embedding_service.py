import ollama


EMBEDDING_MODEL = "nomic-embed-text:latest"


def generate_embedding(
    text: str,
) -> list[float]:
    """
    Generate an embedding vector for one text.
    """

    if not text or not text.strip():
        raise ValueError(
            "Text cannot be empty."
        )

    response = ollama.embed(
        model=EMBEDDING_MODEL,
        input=text.strip(),
    )

    embeddings = response["embeddings"]

    if not embeddings:
        raise ValueError(
            "Embedding model returned no embedding."
        )

    return embeddings[0]


def generate_embeddings(
    texts: list[str],
) -> list[list[float]]:
    """
    Generate embeddings for multiple texts.
    """

    if not texts:
        return []

    cleaned_texts = [
        text.strip()
        for text in texts
        if text and text.strip()
    ]

    if not cleaned_texts:
        return []

    response = ollama.embed(
        model=EMBEDDING_MODEL,
        input=cleaned_texts,
    )

    return response["embeddings"]