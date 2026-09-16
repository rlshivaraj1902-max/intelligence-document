import re


DEFAULT_CHUNK_SIZE = 3000
DEFAULT_CHUNK_OVERLAP = 500


def clean_text(text: str) -> str:
    """
    Clean extracted document text while preserving
    meaningful paragraph and line boundaries.
    """

    if not text:
        return ""

    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    # Remove excessive spaces
    text = re.sub(r"[ \t]+", " ", text)

    # Reduce excessive blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def split_into_chunks(
    text: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[str]:
    """
    Split document text into overlapping chunks.

    chunk_size:
        Approximate maximum number of characters per chunk.

    chunk_overlap:
        Number of characters repeated between neighboring chunks.
    """

    if not text:
        return []

    if chunk_size <= 0:
        raise ValueError(
            "chunk_size must be greater than 0"
        )

    if chunk_overlap < 0:
        raise ValueError(
            "chunk_overlap cannot be negative"
        )

    if chunk_overlap >= chunk_size:
        raise ValueError(
            "chunk_overlap must be smaller than chunk_size"
        )

    cleaned_text = clean_text(text)

    if not cleaned_text:
        return []

    chunks = []

    start = 0
    text_length = len(cleaned_text)

    while start < text_length:

        end = min(
            start + chunk_size,
            text_length,
        )

        # Try to end the chunk at a natural boundary
        if end < text_length:

            paragraph_break = cleaned_text.rfind(
                "\n\n",
                start,
                end,
            )

            sentence_break = max(
                cleaned_text.rfind(
                    ". ",
                    start,
                    end,
                ),
                cleaned_text.rfind(
                    "? ",
                    start,
                    end,
                ),
                cleaned_text.rfind(
                    "! ",
                    start,
                    end,
                ),
            )

            space_break = cleaned_text.rfind(
                " ",
                start,
                end,
            )

            if paragraph_break > start + (chunk_size // 2):
                end = paragraph_break

            elif sentence_break > start + (chunk_size // 2):
                end = sentence_break + 1

            elif space_break > start + (chunk_size // 2):
                end = space_break

        chunk = cleaned_text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= text_length:
            break

        next_start = end - chunk_overlap

        if next_start <= start:
            next_start = end

        start = next_start

    return chunks