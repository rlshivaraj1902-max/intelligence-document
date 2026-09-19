from dotenv import load_dotenv
from openai import OpenAI


load_dotenv()


client = OpenAI()


EMBEDDING_MODEL = "text-embedding-3-small"


def generate_embedding(text: str) -> list[float]:
    """
    Generate an embedding vector for a single piece of text.
    """

    if not text or not text.strip():
        raise ValueError("Text cannot be empty")

    response = client.embeddings.create(
        model=EMBEDDING_MODEL,
        input=text,
    )

    return response.data[0].embedding


def generate_embeddings(texts: list[str]) -> list[list[float]]:
    """
    Generate embedding vectors for multiple pieces of text.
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

    response = client.embeddings.create(
        model=EMBEDDING_MODEL,
        input=cleaned_texts,
    )

    return [
        item.embedding
        for item in response.data
    ]