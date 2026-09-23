import os

from dotenv import load_dotenv
from google.genai import types

from app.services.embedding_service import get_gemini_client

load_dotenv()

QUERY_REFORMULATION_MODEL = os.getenv(
    "GEMINI_QUERY_REFORMULATION_MODEL",
    "gemini-3.6-flash",
)


REFORMULATION_INSTRUCTION = """
Rewrite the user's latest question as one standalone search query for retrieving
relevant passages from documents.

Rules:
1. Resolve pronouns and references using the conversation history.
2. Preserve the user's intent and important technical terms.
3. Do not answer the question.
4. Return only the rewritten query, with no quotes, labels, or explanation.
"""


def reformulate_query(
    question: str,
    conversation_history: str = "",
) -> str:
    """Turn a follow-up question into a standalone retrieval query."""

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    cleaned_question = question.strip()
    cleaned_history = conversation_history.strip()

    if not cleaned_history:
        return cleaned_question

    prompt = f"""
{REFORMULATION_INSTRUCTION}

CONVERSATION HISTORY:
{cleaned_history}
END CONVERSATION HISTORY.

LATEST USER QUESTION:
{cleaned_question}

STANDALONE SEARCH QUERY:
"""

    try:
        response = get_gemini_client().models.generate_content(
            model=QUERY_REFORMULATION_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.0,
            ),
        )
    except Exception:
        return cleaned_question

    reformulated = getattr(response, "text", None)
    if not reformulated or not reformulated.strip():
        return cleaned_question

    return reformulated.strip().strip('"')