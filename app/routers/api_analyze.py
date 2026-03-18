from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, HttpUrl

from app.services.analyze_service import analyze_page_full


router = APIRouter(tags=["analyze"])


class AnalyzeRequest(BaseModel):
    url: HttpUrl


@router.post("/analyze")
async def analyze_page(payload: AnalyzeRequest):
    try:
        result = await analyze_page_full(str(payload.url))
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"분석 중 오류가 발생했어: {str(exc)}",
        ) from exc

    return {
        "ok": True,
        "message": "analyze completed",
        "data": {
            "url": result.url,
            "page_title": result.page_title,
            "final_url": result.final_url,
            "total_sections": result.total_sections,
            "sections": result.sections,
            "style": result.style,
            "layout_file_url": result.layout_file_url,
            "layout_file_name": result.layout_file_name,
        },
    }
