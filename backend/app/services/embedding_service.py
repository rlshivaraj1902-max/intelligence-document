import time
from typing import Any

from google import genai
from google.genai import types
from google.genai.errors import ClientError

from sqlalchemy.orm import Session

from app.chunk_models import DocumentChunk


GEMINI_EMBEDDING_MODEL = "gemini-embedding-2"

EMBEDDING_DIMENSION = 768

# Keep this small because your current Gemini free tier
# has a request-per-minute limit.
EMBEDDING_BATCH_SIZE = 5

# Maximum number of retries for one failed batch.
MAX_RETRIES = 5

# Default wait time when Gemini does not provide a
# retry delay that we can extract.
DEFAULT_RETRY_SECONDS = 10

_gemini_client: genai.Client | None = None


def get_gemini_client() -> genai.Client:
    """
    Create and return a Gemini API client.

    The client reads GEMINI_API_KEY
    from the environment.
    """

    global _gemini_client

    if _gemini_client is None:
        _gemini_client = genai.Client()

    return _gemini_client


def generate_embedding(
    text: str,
) -> list[float]:
    """
    Generate one embedding for one text.
    """

    if not text or not text.strip():
        raise ValueError(
            "Cannot generate embedding for empty text."
        )

    client = get_gemini_client()

    response = client.models.embed_content(
        model=GEMINI_EMBEDDING_MODEL,
        contents=text.strip(),
        config=types.EmbedContentConfig(
            output_dimensionality=EMBEDDING_DIMENSION,
        ),
    )

    if not response.embeddings:
        raise ValueError(
            "Gemini returned no embedding."
        )

    embedding = response.embeddings[0].values

    if embedding is None:
        raise ValueError(
            "Gemini returned an embedding "
            "with no values."
        )

    embedding = list(embedding)

    if len(embedding) != EMBEDDING_DIMENSION:
        raise ValueError(
            f"Expected embedding dimension "
            f"{EMBEDDING_DIMENSION}, "
            f"received {len(embedding)}."
        )

    return embedding


def generate_embeddings(
    texts: list[str],
) -> list[list[float]]:
    """
    Generate one embedding for each input text.

    Gemini Embedding 2 receives each text as a separate
    Content object so that one embedding is returned
    for each input.
    """

    if not texts:
        return []

    cleaned_texts: list[str] = []

    for text in texts:

        if not text or not text.strip():
            raise ValueError(
                "One or more input texts are empty."
            )

        cleaned_texts.append(
            text.strip()
        )

    client = get_gemini_client()

    contents = [
        types.Content(
            parts=[
                types.Part.from_text(
                    text=text
                )
            ]
        )
        for text in cleaned_texts
    ]

    response = client.models.embed_content(
        model=GEMINI_EMBEDDING_MODEL,
        contents=contents,
        config=types.EmbedContentConfig(
            output_dimensionality=EMBEDDING_DIMENSION,
        ),
    )

    if not response.embeddings:
        raise ValueError(
            "Gemini returned no embeddings."
        )

    embeddings: list[list[float]] = []

    for embedding in response.embeddings:

        if embedding.values is None:
            raise ValueError(
                "Gemini returned an embedding "
                "with no values."
            )

        vector = list(
            embedding.values
        )

        if len(vector) != EMBEDDING_DIMENSION:
            raise ValueError(
                f"Expected embedding dimension "
                f"{EMBEDDING_DIMENSION}, "
                f"received {len(vector)}."
            )

        embeddings.append(vector)

    if len(embeddings) != len(cleaned_texts):
        raise ValueError(
            f"Expected {len(cleaned_texts)} "
            f"embeddings but received "
            f"{len(embeddings)}."
        )

    return embeddings


def get_retry_seconds(
    error: Exception,
) -> int:
    """
    Try to extract Gemini's suggested retry delay
    from a 429 error.

    If extraction fails, use a safe default.
    """

    error_text = str(error)

    marker = "retry in "

    if marker in error_text:

        try:
            remaining = error_text.split(
                marker,
                1
            )[1]

            number_text = (
                remaining
                .split("s", 1)[0]
                .strip()
            )

            seconds = float(
                number_text
            )

            return max(
                1,
                int(seconds) + 1,
            )

        except (
            ValueError,
            IndexError,
        ):
            pass

    return DEFAULT_RETRY_SECONDS


def generate_embeddings_with_retry(
    texts: list[str],
) -> list[list[float]]:
    """
    Generate embeddings with retry handling for
    Gemini RESOURCE_EXHAUSTED / 429 responses.

    The function retries only quota/rate-limit errors.
    Other errors are raised immediately.
    """

    attempt = 0

    while True:

        try:

            return generate_embeddings(
                texts
            )

        except ClientError as error:

            if error.code != 429:
                raise

            attempt += 1

            if attempt > MAX_RETRIES:
                raise

            wait_seconds = (
                get_retry_seconds(error)
            )

            print()
            print(
                "Gemini quota/rate limit reached."
            )

            print(
                f"Waiting {wait_seconds} seconds "
                f"before retry "
                f"{attempt}/{MAX_RETRIES}..."
            )

            time.sleep(
                wait_seconds
            )


def embed_missing_chunks(
    db: Session,
    batch_size: int = EMBEDDING_BATCH_SIZE,
    document_id: int | None = None,
) -> dict[str, Any]:
    """
    Generate and save embeddings for all chunks
    that currently have no embedding.

    Already-embedded chunks are skipped.
    """

    if batch_size <= 0:
        raise ValueError(
            "batch_size must be greater than zero."
        )

    missing_chunks_query = db.query(
        DocumentChunk
    ).filter(
        DocumentChunk.embedding.is_(None)
    )

    if document_id is not None:
        missing_chunks_query = missing_chunks_query.filter(
            DocumentChunk.document_id == document_id
        )

    total_chunks = missing_chunks_query.count()

    print(
        f"Chunks without embeddings: "
        f"{total_chunks}"
    )

    if total_chunks == 0:

        print(
            "All chunks already have embeddings."
        )

        return {
            "processed": 0,
            "failed": 0,
            "remaining": 0,
        }

    total_processed = 0
    total_failed = 0

    while True:

        chunks_query = db.query(DocumentChunk).filter(
            DocumentChunk.embedding.is_(None)
        )

        if document_id is not None:
            chunks_query = chunks_query.filter(
                DocumentChunk.document_id == document_id
            )

        chunks = (
            chunks_query
            .order_by(DocumentChunk.id)
            .limit(batch_size)
            .all()
        )

        if not chunks:
            break

        chunk_ids = [
            chunk.id
            for chunk in chunks
        ]

        print()
        print(
            "Processing chunk IDs:",
            chunk_ids,
        )

        try:

            texts = [
                chunk.embedding_text
                for chunk in chunks
            ]

            embeddings = (
                generate_embeddings_with_retry(
                    texts
                )
            )

            if len(embeddings) != len(chunks):
                raise ValueError(
                    f"Expected {len(chunks)} "
                    f"embeddings but received "
                    f"{len(embeddings)}."
                )

            for chunk, embedding in zip(
                chunks,
                embeddings,
            ):
                chunk.embedding = embedding

            db.commit()

            total_processed += len(
                chunks
            )

            remaining_query = db.query(DocumentChunk).filter(
                DocumentChunk.embedding.is_(None)
            )

            if document_id is not None:
                remaining_query = remaining_query.filter(
                    DocumentChunk.document_id == document_id
                )

            remaining = remaining_query.count()

            print(
                f"Saved {len(chunks)} embeddings."
            )

            print(
                f"Processed: "
                f"{total_processed}"
            )

            print(
                f"Remaining: "
                f"{remaining}"
            )

        except Exception as error:

            db.rollback()

            total_failed += len(
                chunks
            )

            print()
            print(
                "Embedding batch failed."
            )

            print(
                f"Chunk IDs: {chunk_ids}"
            )

            print(
                f"Error: {error}"
            )

            break

    remaining_query = db.query(DocumentChunk).filter(
        DocumentChunk.embedding.is_(None)
    )

    if document_id is not None:
        remaining_query = remaining_query.filter(
            DocumentChunk.document_id == document_id
        )

    remaining = remaining_query.count()

    print()
    print(
        "Embedding process finished."
    )

    print(
        f"Processed: "
        f"{total_processed}"
    )

    print(
        f"Failed: "
        f"{total_failed}"
    )

    print(
        f"Remaining: "
        f"{remaining}"
    )

    return {
        "processed": total_processed,
        "failed": total_failed,
        "remaining": remaining,
    }