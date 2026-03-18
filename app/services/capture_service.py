from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

from playwright.async_api import Browser, Page, async_playwright

from app.core.settings import settings


@dataclass
class CaptureResult:
    url: str
    page_title: str
    screenshot_path: str
    screenshot_url: str
    file_name: str
    width: int
    height: int


def _safe_domain_from_url(url: str) -> str:
    parsed = urlparse(url)
    domain = parsed.netloc or "unknown"
    domain = domain.replace(":", "_").replace(".", "_")
    return domain


def _build_file_name(url: str) -> str:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    domain = _safe_domain_from_url(url)
    return f"{timestamp}_{domain}.png"


def _to_public_static_url(file_path: Path) -> str:
    static_dir = Path(settings.STATIC_DIR).resolve()
    file_path = file_path.resolve()

    relative_path = file_path.relative_to(static_dir)
    return f"/static/{relative_path.as_posix()}"


async def _scroll_to_page_end(page: Page) -> None:
    """
    lazy load 대응용으로 페이지를 아래까지 천천히 스크롤한다.
    """
    previous_height = -1

    for _ in range(20):
        current_height = await page.evaluate("document.body.scrollHeight")
        if current_height == previous_height:
            break

        previous_height = current_height
        await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        await page.wait_for_timeout(700)


async def _open_browser() -> Browser:
    playwright = await async_playwright().start()
    browser = await playwright.chromium.launch(headless=settings.PLAYWRIGHT_HEADLESS)
    return browser


async def capture_full_page(url: str) -> CaptureResult:
    """
    URL을 렌더링하고 전체 페이지 스크린샷을 저장한다.
    """
    screenshot_dir = Path(settings.SCREENSHOT_DIR)
    screenshot_dir.mkdir(parents=True, exist_ok=True)

    file_name = _build_file_name(url)
    screenshot_path = screenshot_dir / file_name

    playwright = await async_playwright().start()
    browser = await playwright.chromium.launch(headless=settings.PLAYWRIGHT_HEADLESS)

    try:
        page = await browser.new_page(
            viewport={"width": 1440, "height": 2200},
            device_scale_factor=1,
        )

        await page.goto(
            url,
            wait_until="domcontentloaded",
            timeout=settings.DEFAULT_TIMEOUT_MS,
        )

        await page.wait_for_timeout(1500)
        await _scroll_to_page_end(page)
        await page.wait_for_timeout(1000)
        await page.evaluate("window.scrollTo(0, 0)")
        await page.wait_for_timeout(500)

        page_title = await page.title()

        page_height = await page.evaluate(
            """
            () => {
                return Math.max(
                    document.body.scrollHeight,
                    document.documentElement.scrollHeight,
                    document.body.offsetHeight,
                    document.documentElement.offsetHeight,
                    document.body.clientHeight,
                    document.documentElement.clientHeight
                );
            }
            """
        )

        await page.screenshot(
            path=str(screenshot_path),
            full_page=True,
        )

        return CaptureResult(
            url=url,
            page_title=page_title or "Untitled",
            screenshot_path=str(screenshot_path),
            screenshot_url=_to_public_static_url(screenshot_path),
            file_name=file_name,
            width=1440,
            height=int(page_height),
        )
    finally:
        await browser.close()
        await playwright.stop()