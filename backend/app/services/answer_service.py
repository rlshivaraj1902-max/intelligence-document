import os
from typing import Any

from dotenv import load_dotenv
from google import genai
from google.genai import types
from google.genai.errors import ClientError, ServerError
from sqlalchemy.orm import Session

from app.services.context_builder import build_retrieved_context
from app.services.embedding_service import get_gemini_client

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
ANSWER_MODEL = os.getenv("GEMINI_ANSWER_MODEL", "gemini-3.6-flash")

if GEMINI_API_KEY:
    _chat_client = genai.Client(api_key=GEMINI_API_KEY)
else:
    _chat_client = None


GEMINI_GENERATION_MODELS = tuple(
    dict.fromkeys(
        (
            ANSWER_MODEL,
            "gemini-3.6-flash",
            "gemini-3.6-flash-lite",
            "gemini-3.5-flash",
            "gemini-flash-latest",
        )
    )
)


SYSTEM_INSTRUCTION = """
You are a document question-answering assistant.

Your job is to answer the user's question using ONLY the document context supplied to you.

Rules:
1. Use only information contained in the supplied context.
2. Do not invent facts.
3. Do not use outside knowledge.
4. If the context does not contain enough information, clearly say that the uploaded documents do not contain enough information to answer the question.
5. Give a clear and useful answer.
6. Use the source numbers provided in the context when referring to evidence.
7. Do not create or invent page numbers, document names, chunk IDs, or citations.
8. If the question asks for an explanation, explain using the available document evidence.
9. If the question asks for a comparison, compare only information supported by the supplied context.
10. Keep the answer focused on the user's question.
"""


def generate_answer(
    question: str,
    context: str,
    conversation_history: str = "",
) -> str:
    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    if not context or not context.strip():
        return (
            "The uploaded documents do not contain enough information to answer this question."
        )

    history_section = ""
    if conversation_history.strip():
        history_section = f"""
PREVIOUS CONVERSATION:
{conversation_history}
END PREVIOUS CONVERSATION.
"""

    prompt = f"""
{SYSTEM_INSTRUCTION}

{history_section}

USER QUESTION:
{question.strip()}

DOCUMENT CONTEXT:
{context}

Use the previous conversation only to resolve references in the current question.
Answer factual questions using only the document context above.
"""

    client = _chat_client or get_gemini_client()
    response = None
    for model in GEMINI_GENERATION_MODELS:
        try:
            response = client.models.generate_content(
                model=model,
                contents=[
                    types.Content(
                        role="user",
                        parts=[types.Part.from_text(text=prompt)],
                    )
                ],
            )
            break
        except (ClientError, ServerError) as error:
            if model == GEMINI_GENERATION_MODELS[-1]:
                raise

    if response is None:
        raise RuntimeError("Gemini did not return an answer.")

    answer = getattr(response, "text", None)
    if not answer:
        raise RuntimeError("Gemini returned an empty answer.")

    return answer.strip()


def translate_for_speech(text: str, target_language: str) -> str:
    if not text or not text.strip():
        raise ValueError("Text cannot be empty.")

    if target_language == "en-US":
        return text.strip()

    language_name = "Kannada" if target_language == "kn-IN" else "English"
    prompt = f"""
Translate the following response into {language_name} for spoken narration.
Write the Kannada translation in Kannada script, not English transliteration.
Preserve the meaning, numbers, names, and source citations. Do not add commentary.

TEXT:
{text.strip()}
"""

    client = _chat_client or get_gemini_client()
    response = None
    for model in GEMINI_GENERATION_MODELS:
        try:
            response = client.models.generate_content(
                model=model,
                contents=[
                    types.Content(
                        role="user",
                        parts=[types.Part.from_text(text=prompt)],
                    )
                ],
            )
            break
        except (ClientError, ServerError):
            if model == GEMINI_GENERATION_MODELS[-1]:
                raise

    translated = getattr(response, "text", None) if response else None
    if not translated:
        raise RuntimeError("Gemini returned an empty translation.")

    return translated.strip()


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