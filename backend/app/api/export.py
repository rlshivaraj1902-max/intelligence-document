from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field

from app.services.export_service import render_export
from app.auth import get_current_user
from app.user_models import User


router = APIRouter()


class ExportRequest(BaseModel):
    title: str = Field(default="Document export", min_length=1, max_length=200)
    content: str = Field(..., min_length=1, max_length=500_000)
    format: Literal["pdf", "docx", "txt", "md"]


@router.post("")
def export_document(
    request: ExportRequest,
    user: User = Depends(get_current_user),
) -> Response:
    try:
        payload, media_type, filename = render_export(
            title=request.title,
            content=request.content,
            file_format=request.format,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error

    return Response(
        content=payload,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )