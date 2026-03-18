from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, HttpUrl

from app.services.capture_service import capture_full_page


router = APIRouter(tags=["capture"])


class CaptureRequest(BaseModel):
    url: HttpUrl


@router.post("/capture")
async def capture_page(payload: CaptureRequest):
    try:
        result = await capture_full_page(str(payload.url))
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"캡처 중 오류가 발생했어: {str(exc)}",
        ) from exc

    return {
        "ok": True,
        "message": "capture completed",
        "data": {
            "url": result.url,
            "page_title": result.page_title,
            "screenshot_path": result.screenshot_path,
            "screenshot_url": result.screenshot_url,
            "file_name": result.file_name,
            "width": result.width,
            "height": result.height,
        },
    }