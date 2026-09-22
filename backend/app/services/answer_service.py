from typing import Any

from google.genai import types
from google.genai.errors import ServerError
from sqlalchemy.orm import Session

from app.services.context_builder import build_retrieved_context
from app.services.embedding_service import get_gemini_client


GEMINI_GENERATION_MODELS = (
    "gemini-3.6-flash",
    "gemini-3.6-flash-lite",
)


def _is_comparison_question(question: str) -> bool:
    comparison_terms = (
        "compare",
        "comparison",
        "versus",
        " vs ",
        "difference",
        "different",
        "similarities",
    )
    normalised_question = f" {question.casefold().strip()} "
    return any(term in normalised_question for term in comparison_terms)


def generate_grounded_answer(
    question: str,
    results: list[dict[str, Any]],
    db: Session | None = None,
    comparison: bool | None = None,
) -> tuple[str, list[dict[str, Any]]]:
    """Generate an answer using only retrieved document context."""

    if not results:
        return (
            "I could not find relevant information in the uploaded documents.",
            [],
        )

    context, sources = build_retrieved_context(results, db=db)
    is_comparison = (
        _is_comparison_question(question)
        if comparison is None
        else comparison
    )
    task_instruction = (
        "Compare the documents explicitly. State each document's position "
        "separately before explaining similarities or differences, and never "
        "attribute a claim to a different document."
        if is_comparison
        else "Answer the question directly and keep every claim tied to its source document."
    )
    prompt = "\n\n".join(
        [
            "You answer questions about a document collection.",
            "Use only the retrieved context below. If the context does not contain the answer, say that the documents do not provide enough information.",
            task_instruction,
            "Write a concise answer and cite supporting sources inline using [Source 1], [Source 2], and so on.",
            f"Question:\n{question.strip()}",
            f"Retrieved context:\n{context}",
        ]
    )

    response = None
    for model in GEMINI_GENERATION_MODELS:
        try:
            response = get_gemini_client().models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.2,
                ),
            )
            break
        except ServerError as error:
            if error.code != 503 or model == GEMINI_GENERATION_MODELS[-1]:
                raise

    if response is None:
        raise ValueError("Gemini did not return an answer.")

    answer = response.text
    if not answer or not answer.strip():
        raise ValueError("Gemini returned an empty answer.")

    return answer.strip(), sources