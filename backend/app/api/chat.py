from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.answer_service import generate_answer
from app.services.context_builder_service import build_context
from app.services.reranking_service import rerank_chunks
from app.services.search_service import search_hybrid_chunks

router = APIRouter()


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    top_k: int = Field(default=5, ge=1, le=20)


class ChatResponse(BaseModel):
    question: str
    answer: str
    sources: list[dict[str, Any]]
    source_count: int


@router.post("/", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    db: Session = Depends(get_db),
):
    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty.",
        )

    try:
        retrieved_chunks = search_hybrid_chunks(
            db=db,
            query=question,
            top_k=request.top_k,
        )

        if not retrieved_chunks:
            return ChatResponse(
                question=question,
                answer=(
                    "I could not find relevant information in the uploaded documents."
                ),
                sources=[],
                source_count=0,
            )

        reranked_chunks = rerank_chunks(
            query=question,
            chunks=retrieved_chunks,
            top_k=request.top_k,
        )

        context_result = build_context(
            chunks=reranked_chunks,
            max_sources=request.top_k,
        )

        context = context_result["context"]
        sources = context_result["sources"]

        if not context:
            return ChatResponse(
                question=question,
                answer=(
                    "I could not find enough relevant information in the uploaded documents."
                ),
                sources=[],
                source_count=0,
            )

        answer = generate_answer(
            question=question,
            context=context,
        )

        return ChatResponse(
            question=question,
            answer=answer,
            sources=sources,
            source_count=len(sources),
        )

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Chat processing failed: {str(exc)}",
        ) from exc
