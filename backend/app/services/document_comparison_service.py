from typing import Any

from app.services.comparison_context_service import (
    build_comparison_context,
)
from app.services.multi_document_search_service import (
    search_multiple_documents,
)


def build_document_comparison_prompt(
    question: str,
    context: str,
) -> str:
    """
    Create a grounded prompt specifically for
    multi-document Q&A and comparison.
    """

    return f"""
You are a document intelligence assistant.

Answer the user's question using ONLY the
information contained in the supplied documents.

The documents may contain different or
conflicting information.

IMPORTANT RULES:

1. Keep every fact associated with the
   correct document.

2. Never mix information from different
   documents.

3. Do not invent information that is not
   present in the supplied context.

4. When comparing documents, clearly explain
   similarities and differences.

5. If a fact appears in only one document,
   explicitly identify that document.

6. If the documents disagree, report the
   disagreement instead of choosing a side.

7. Use document names and page numbers when
   available.

8. If the supplied documents do not contain
   enough information to answer the question,
   clearly state that the information is
   insufficient.

USER QUESTION:

{question}

DOCUMENT CONTEXT:

{context}

ANSWER:
""".strip()


def prepare_document_comparison(
    db,
    question: str,
    document_ids: list[int],
    top_k: int = 10,
) -> dict[str, Any]:
    """
    Retrieve and prepare evidence for
    multi-document Q&A/comparison.
    """

    results = search_multiple_documents(
        db=db,
        query=question,
        document_ids=document_ids,
        top_k=top_k,
    )

    if not results:
        return {
            "question": question,
            "answer": (
                "No relevant information was "
                "found in the selected documents."
            ),
            "context": "",
            "sources": [],
            "documents": [],
            "results": [],
        }

    context_data = (
        build_comparison_context(
            results
        )
    )

    prompt = build_document_comparison_prompt(
        question=question,
        context=context_data["context"],
    )

    return {
        "question": question,
        "prompt": prompt,
        "context": context_data[
            "context"
        ],
        "sources": context_data[
            "sources"
        ],
        "documents": context_data[
            "documents"
        ],
        "results": results,
    }
