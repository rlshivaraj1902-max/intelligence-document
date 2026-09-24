import json
from typing import Any, Literal

from google.genai import types
from google.genai.errors import ClientError, ServerError
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.services.answer_service import GEMINI_GENERATION_MODELS
from app.services.context_builder import build_retrieved_context
from app.services.embedding_service import get_gemini_client
from app.services.reranking_service import rerank_chunks
from app.services.search_service import search_hybrid_chunks


InsightType = Literal[
    "summary",
    "key_points",
    "faq",
    "step_by_step",
    "timeline",
]


class InsightRequest(BaseModel):
    type: InsightType = "summary"
    top_k: int = Field(default=12, ge=1, le=50)


class InsightResult(BaseModel):
    type: InsightType
    content: str
    data: Any | None = None
    sources: list[dict[str, Any]]
    source_count: int


_INSIGHT_INSTRUCTIONS: dict[str, str] = {
    "summary": (
        "Write a concise, faithful summary with a short overview followed by "
        "the most important supporting details."
    ),
    "key_points": (
        "Extract the most important key points. Return JSON in this exact shape: "
        '{"points": [{"point": "...", "source_numbers": [1]}]}'
    ),
    "faq": (
        "Generate useful questions and answers grounded in the context. Return "
        'JSON in this exact shape: {"items": [{"question": "...", '
        '"answer": "...", "source_numbers": [1]}]}'
    ),
    "step_by_step": (
        "Explain the process or procedure step by step. If the document does not "
        "describe a process, say so instead of inventing steps."
    ),
    "timeline": (
        "Extract chronological events. Return JSON in this exact shape: "
        '{"events": [{"date": "...", "event": "...", '
        '"source_numbers": [1]}]}'
    ),
}

_STRUCTURED_TYPES = {"key_points", "faq", "timeline"}


def _parse_structured_content(content: str, insight_type: str) -> dict[str, Any]:
    try:
        parsed = json.loads(content)
    except json.JSONDecodeError as error:
        raise ValueError(
            f"Gemini returned invalid JSON for {insight_type}."
        ) from error

    expected_key = {
        "key_points": "points",
        "faq": "items",
        "timeline": "events",
    }[insight_type]
    if not isinstance(parsed, dict) or not isinstance(parsed.get(expected_key), list):
        raise ValueError(f"Gemini returned an invalid {insight_type} payload.")
    return parsed


def generate_document_insight(
    db: Session,
    document_id: int,
    insight_type: InsightType,
    top_k: int = 12,
) -> InsightResult:
    retrieval_query = {
        "summary": "main purpose, findings, conclusions, and important details",
        "key_points": "most important facts, findings, decisions, and conclusions",
        "faq": "questions and answers covering the document's important information",
        "step_by_step": "procedures, methods, instructions, and ordered steps",
        "timeline": "dates, milestones, events, and chronological sequence",
    }[insight_type]

    results = search_hybrid_chunks(
        db=db,
        query=retrieval_query,
        top_k=top_k * 2,
        document_ids=[document_id],
    )
    if not results:
        raise ValueError("The document does not contain searchable information.")

    reranked = rerank_chunks(
        query=retrieval_query,
        chunks=results,
        top_k=top_k,
    )
    context, sources = build_retrieved_context(reranked, db=db)
    if not context:
        raise ValueError("The document does not contain enough information.")

    prompt = "\n\n".join(
        [
            "You are a document knowledge extraction assistant.",
            "Use only the supplied document context. Do not add outside knowledge or invent details.",
            "Cite evidence with the supplied source numbers when the output format allows it.",
            _INSIGHT_INSTRUCTIONS[insight_type],
            f"Document context:\n{context}",
        ]
    )
    config_kwargs: dict[str, Any] = {"temperature": 0.2}
    if insight_type in _STRUCTURED_TYPES:
        config_kwargs["response_mime_type"] = "application/json"

    response = None
    for model in GEMINI_GENERATION_MODELS:
        try:
            response = get_gemini_client().models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(**config_kwargs),
            )
            if getattr(response, "text", None):
                break
        except (ClientError, ServerError):
            if model == GEMINI_GENERATION_MODELS[-1]:
                raise

    content = getattr(response, "text", "") if response else ""
    if not content or not content.strip():
        raise ValueError("Gemini returned an empty insight.")
    content = content.strip()
    data = (
        _parse_structured_content(content, insight_type)
        if insight_type in _STRUCTURED_TYPES
        else None
    )

    return InsightResult(
        type=insight_type,
        content=content,
        data=data,
        sources=sources,
        source_count=len(sources),
    )