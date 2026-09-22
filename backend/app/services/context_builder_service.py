from typing import Any

DEFAULT_MAX_SOURCES = 5
DEFAULT_MAX_CONTEXT_CHARACTERS = 12000


def _source_key(chunk: dict[str, Any]) -> tuple:
    return (
        chunk.get("document_id"),
        chunk.get("page_number"),
        chunk.get("section_title"),
        chunk.get("chunk_text", "").strip(),
    )


def _format_source(
    source_number: int,
    chunk: dict[str, Any],
) -> str:
    filename = chunk.get("filename") or "Unknown document"
    page_number = chunk.get("page_number")
    section_title = chunk.get("section_title")
    chunk_level = chunk.get("chunk_level")
    chunk_id = chunk.get("chunk_id")

    lines = [
        f"[Source {source_number}]",
        f"Document: {filename}",
    ]

    if page_number is not None:
        lines.append(f"Page: {page_number}")

    if section_title:
        lines.append(f"Section: {section_title}")

    if chunk_level:
        lines.append(f"Chunk type: {chunk_level}")

    if chunk_id is not None:
        lines.append(f"Chunk ID: {chunk_id}")

    lines.extend(["", chunk.get("chunk_text", "").strip()])

    return "\n".join(lines).strip()


def build_context(
    chunks: list[dict[str, Any]],
    max_sources: int = DEFAULT_MAX_SOURCES,
    max_context_characters: int = DEFAULT_MAX_CONTEXT_CHARACTERS,
) -> dict[str, Any]:
    if max_sources <= 0:
        raise ValueError("max_sources must be greater than zero.")

    if max_context_characters <= 0:
        raise ValueError("max_context_characters must be greater than zero.")

    if not chunks:
        return {
            "context": "",
            "sources": [],
            "source_count": 0,
        }

    selected_chunks: list[dict[str, Any]] = []
    seen_keys: set[tuple] = set()

    for chunk in chunks:
        chunk_text = chunk.get("chunk_text", "").strip()
        if not chunk_text:
            continue

        key = _source_key(chunk)
        if key in seen_keys:
            continue

        seen_keys.add(key)
        selected_chunks.append(chunk)

        if len(selected_chunks) >= max_sources:
            break

    context_parts: list[str] = []
    sources: list[dict[str, Any]] = []
    current_length = 0

    for source_number, chunk in enumerate(selected_chunks, start=1):
        formatted_source = _format_source(
            source_number=source_number,
            chunk=chunk,
        )

        additional_length = len(formatted_source)
        if current_length + additional_length > max_context_characters:
            break

        context_parts.append(formatted_source)
        sources.append(
            {
                "source_number": source_number,
                "chunk_id": chunk.get("chunk_id"),
                "document_id": chunk.get("document_id"),
                "file_id": chunk.get("file_id"),
                "filename": chunk.get("filename"),
                "page_number": chunk.get("page_number"),
                "section_title": chunk.get("section_title"),
                "chunk_level": chunk.get("chunk_level"),
                "parent_chunk_id": chunk.get("parent_chunk_id"),
                "similarity": chunk.get("similarity"),
                "reranker_score": chunk.get("reranker_score"),
            }
        )
        current_length += additional_length

    context = "\n\n".join(context_parts).strip()

    return {
        "context": context,
        "sources": sources,
        "source_count": len(sources),
    }
