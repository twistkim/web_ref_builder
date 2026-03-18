from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, HttpUrl

from app.services.generate_service import generate_reference_html


router = APIRouter(tags=["generate"])


class GenerateRequest(BaseModel):
    url: HttpUrl
    page_title: str = "Generated Page"
    sections: list[dict[str, Any]] = []
    style_profile: dict[str, Any] = {}


@router.post("/generate")
async def generate_html(payload: GenerateRequest):
    try:
        result = generate_reference_html(
            url=str(payload.url),
            page_title=payload.page_title,
            sections=payload.sections,
            style_profile=payload.style_profile,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"HTML 생성 중 오류가 발생했어: {str(exc)}",
        ) from exc

    return {
        "ok": True,
        "message": "generate completed",
        "data": {
            "url": result.url,
            "page_title": result.page_title,
            "section_count": result.section_count,
            "generated_html": result.generated_html,
            "file_name": result.file_name,
            "file_path": result.file_path,
            "file_url": result.file_url,
        },
    }