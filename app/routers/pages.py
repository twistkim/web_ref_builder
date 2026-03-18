from fastapi import APIRouter, Request
from fastapi.templating import Jinja2Templates

from app.core.settings import settings


router = APIRouter()
templates = Jinja2Templates(directory=settings.TEMPLATE_DIR)


@router.get("/")
async def index_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "page_title": "레퍼런스 웹 분석기",
        },
    )


@router.get("/result")
async def result_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="result.html",
        context={
            "page_title": "분석 결과",
        },
    )