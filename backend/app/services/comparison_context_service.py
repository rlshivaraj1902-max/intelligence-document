from collections import OrderedDict
from typing import Any


def build_comparison_context(
    results: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Build document-aware context for the LLM.

    Chunks from different documents remain clearly separated.
    """

    if not results:
        return {
            "context": "",
            "sources": [],
            "documents": [],
        }

    grouped_documents: OrderedDict[
        int,
        dict[str, Any],
    ] = OrderedDict()

    sources: list[dict[str, Any]] = []

    # --------------------------------------------------------
    # Group retrieved chunks by document
    # --------------------------------------------------------

    for result in results:

        document_id = result[
            "document_id"
        ]

        if document_id not in grouped_documents:

            grouped_documents[
                document_id
            ] = {
                "document_id": document_id,
                "file_id": result.get(
                    "file_id",
                    "",
                ),
                "filename": result.get(
                    "filename",
                    f"Document {document_id}",
                ),
                "chunks": [],
            }

        grouped_documents[
            document_id
        ]["chunks"].append(result)

        sources.append(
            {
                "document_id": document_id,
                "file_id": result.get(
                    "file_id"
                ),
                "filename": result.get(
                    "filename"
                ),
                "chunk_id": result.get(
                    "chunk_id"
                ),
                "page_number": result.get(
                    "page_number"
                ),
                "section_title": result.get(
                    "section_title"
                ),
                "chunk_level": result.get(
                    "chunk_level"
                ),
                "reranker_score": result.get(
                    "reranker_score"
                ),
            }
        )

    # --------------------------------------------------------
    # Build LLM context
    # --------------------------------------------------------

    context_parts: list[str] = []

    for document in grouped_documents.values():

        context_parts.append(
            "=================================================="
        )

        context_parts.append(
            f"DOCUMENT: {document['filename']}"
        )

        context_parts.append(
            f"DOCUMENT ID: {document['document_id']}"
        )

        context_parts.append(
            f"FILE ID: {document['file_id']}"
        )

        context_parts.append(
            "=================================================="
        )

        for chunk in document["chunks"]:

            context_parts.append(
                f"Chunk ID: {chunk.get('chunk_id')}"
            )

            if chunk.get("page_number") is not None:
                context_parts.append(
                    f"Page: {chunk['page_number']}"
                )

            if chunk.get("section_title"):
                context_parts.append(
                    f"Section: {chunk['section_title']}"
                )

            if chunk.get("reranker_score") is not None:
                context_parts.append(
                    "Relevance Score: "
                    f"{chunk['reranker_score']:.4f}"
                )

            context_parts.append(
                chunk["chunk_text"]
            )

            context_parts.append(
                ""
            )

        context_parts.append(
            ""
        )

    context = "\n".join(
        context_parts
    )

    documents = [
        {
            "document_id": document[
                "document_id"
            ],
            "file_id": document[
                "file_id"
            ],
            "filename": document[
                "filename"
            ],
            "chunk_count": len(
                document["chunks"]
            ),
        }
        for document
        in grouped_documents.values()
    ]

    return {
        "context": context,
        "sources": sources,
        "documents": documents,
    }
