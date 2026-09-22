from typing import Any
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.chunk_models import DocumentChunk


DEFAULT_MAX_CONTEXT_CHARS = 12_000


def _normalise_text(text: str) -> str:
    return " ".join(text.split()).casefold()


def _has_substantial_overlap(first: str, second: str) -> bool:
    first_words = _normalise_text(first).split()
    second_words = _normalise_text(second).split()

    if not first_words or not second_words:
        return False

    shorter, longer = sorted(
        (first_words, second_words),
        key=len,
    )
    if len(shorter) < 8:
        return False

    window_size = min(len(shorter), 32)
    shorter_start = " ".join(shorter[:window_size])
    shorter_end = " ".join(shorter[-window_size:])
    longer_text = " ".join(longer)

    return (
        shorter_start in longer_text
        or shorter_end in longer_text
    )


def _remove_overlap(
    candidate: str,
    included_texts: list[str],
) -> str:
    cleaned_candidate = " ".join(candidate.split())

    for included_text in included_texts:
        cleaned_included = " ".join(included_text.split())
        if not _has_substantial_overlap(
            cleaned_candidate,
            cleaned_included,
        ):
            continue

        pattern = re.compile(
            re.escape(cleaned_included),
            re.IGNORECASE,
        )
        cleaned_candidate = pattern.sub(
            " ",
            cleaned_candidate,
        )

    return " ".join(cleaned_candidate.split())


def _parent_results(
    results: list[dict[str, Any]],
    db: Session | None,
) -> dict[int, dict[str, Any]]:
    if db is None:
        return {}

    parent_ids = {
        result["parent_chunk_id"]
        for result in results
        if result.get("parent_chunk_id") is not None
    }
    if not parent_ids:
        return {}

    parents = db.execute(
        select(DocumentChunk).where(
            DocumentChunk.id.in_(parent_ids)
        )
    ).scalars().all()

    return {
        parent.id: {
            "chunk_id": parent.id,
            "document_id": parent.document_id,
            "filename": next(
                (
                    result.get("filename")
                    for result in results
                    if result.get("document_id") == parent.document_id
                ),
                None,
            ),
            "parent_chunk_id": parent.parent_chunk_id,
            "section_title": parent.section_title,
            "page_number": parent.page_number,
            "chunk_text": parent.chunk_text,
            "similarity": None,
            "context_role": "parent",
        }
        for parent in parents
    }


def build_retrieved_context(
    results: list[dict[str, Any]],
    db: Session | None = None,
    max_context_chars: int = DEFAULT_MAX_CONTEXT_CHARS,
) -> tuple[str, list[dict[str, Any]]]:
    """Build bounded, deduplicated context and expose citation metadata."""

    if max_context_chars <= 0:
        raise ValueError("max_context_chars must be greater than zero.")

    parents = _parent_results(results, db)
    candidates: list[dict[str, Any]] = []

    for result in results:
        candidates.append({**result, "context_role": "child"})
        parent = parents.get(result.get("parent_chunk_id"))
        if parent is not None:
            candidates.append(parent)

    context_parts: list[str] = []
    sources: list[dict[str, Any]] = []
    included_texts: list[str] = []
    context_length = 0
    current_document_id: int | None = None

    for result in candidates:
        chunk_text = result.get("chunk_text", "").strip()
        if not chunk_text:
            continue

        document_id = result.get("document_id")
        document_name = result.get("filename") or "Unknown document"
        document_header = ""
        if document_id != current_document_id:
            document_header = f"\n=== Document: {document_name} ===\n"
            current_document_id = document_id
        chunk_text = _remove_overlap(
            chunk_text,
            included_texts,
        )
        if not chunk_text:
            continue

        source_index = len(sources) + 1
        source = {
            "citation": source_index,
            "document_id": result.get("document_id"),
            "filename": result.get("filename"),
            "page_number": result.get("page_number"),
            "section_title": result.get("section_title"),
            "chunk_id": result.get("chunk_id"),
            "similarity": result.get("similarity"),
            "context_role": result.get("context_role", "child"),
        }

        prefix = "\n".join(
            [
                f"[Source {source_index}]",
                f"Document: {source['filename'] or 'Unknown document'}",
                f"Page: {source['page_number'] or 'Not specified'}",
                f"Section: {source['section_title'] or 'Untitled section'}",
                "Chunk text: ",
            ]
        )
        remaining = max_context_chars - context_length
        separator_length = 2 if context_parts else 0
        available_text = (
            remaining
            - separator_length
            - len(document_header)
            - len(prefix)
        )
        if available_text <= 0:
            break

        chunk_text = chunk_text[:available_text].rstrip()
        if not chunk_text:
            break

        context_parts.append(document_header + prefix + chunk_text)
        sources.append(source)
        included_texts.append(chunk_text)
        context_length += (
            separator_length
            + len(document_header)
            + len(prefix)
            + len(chunk_text)
        )

    return "\n\n".join(context_parts), sources