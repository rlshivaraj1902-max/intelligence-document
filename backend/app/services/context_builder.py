from typing import Any


def build_retrieved_context(
    results: list[dict[str, Any]],
) -> tuple[str, list[dict[str, Any]]]:
    """Format retrieved chunks for the LLM and expose citation metadata."""

    context_parts: list[str] = []
    sources: list[dict[str, Any]] = []

    for index, result in enumerate(results, start=1):
        source = {
            "citation": index,
            "document_id": result["document_id"],
            "filename": result.get("filename"),
            "page_number": result.get("page_number"),
            "section_title": result.get("section_title"),
            "chunk_id": result["chunk_id"],
            "similarity": result["similarity"],
        }
        sources.append(source)

        context_parts.append(
            "\n".join(
                [
                    f"[Source {index}]",
                    f"Document: {source['filename'] or 'Unknown document'}",
                    f"Page: {source['page_number'] or 'Not specified'}",
                    f"Section: {source['section_title'] or 'Untitled section'}",
                    f"Chunk text: {result['chunk_text']}",
                ]
            )
        )

    return "\n\n".join(context_parts), sources