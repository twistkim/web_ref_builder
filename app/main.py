from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.core.settings import settings
from app.routers import api_analyze, api_capture, api_generate, pages


def ensure_output_dirs() -> None:
    """
    출력물 저장 폴더가 없으면 생성한다.
    DB를 쓰지 않는 대신 파일 기반으로 관리하므로,
    앱 시작 시 필요한 폴더를 먼저 보장한다.
    """
    output_dirs = [
        settings.OUTPUT_DIR,
        settings.SCREENSHOT_DIR,
        settings.ANALYSIS_DIR,
        settings.GENERATED_DIR,
    ]

    for directory in output_dirs:
        Path(directory).mkdir(parents=True, exist_ok=True)


ensure_output_dirs()

app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.APP_DEBUG,
)

app.mount("/static", StaticFiles(directory=settings.STATIC_DIR), name="static")

app.include_router(pages.router)
app.include_router(api_capture.router, prefix="/api")
app.include_router(api_analyze.router, prefix="/api")
app.include_router(api_generate.router, prefix="/api")