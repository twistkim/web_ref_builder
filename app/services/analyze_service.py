from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import List
from urllib.parse import urlparse

from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

from app.core.settings import settings
from app.services.section_service import extract_layout_from_page
from app.services.style_analyze_service import analyze_style_from_page


SECTION_TAGS = ["header", "section", "article", "main", "footer"]
MAX_TEXT_LENGTH = 220
MAX_SECTIONS = 20


@dataclass
class SectionItem:
    index: int
    section_type: str
    tag_name: str
    selector_hint: str
    title: str
    summary: str


@dataclass
class FullAnalyzeResult:
    url: str
    page_title: str
    final_url: str
    total_sections: int
    sections: List[dict]
    style: dict
    layout_file_url: str
    layout_file_name: str


# ---------------------------------------------------------------------------
# 섹션 파싱 헬퍼 (BeautifulSoup 기반, 기존과 동일)
# ---------------------------------------------------------------------------

def _clean_text(text: str) -> str:
    return " ".join(text.split()).strip()


def _truncate_text(text: str, limit: int = MAX_TEXT_LENGTH) -> str:
    if len(text) <= limit:
        return text
    return text[: limit - 3].rstrip() + "..."


def _build_selector_hint(element) -> str:
    tag_name = element.name or "div"
    element_id = element.get("id")
    classes = element.get("class", [])

    if element_id:
        return f"{tag_name}#{element_id}"

    if classes:
        short_classes = ".".join(classes[:3])
        return f"{tag_name}.{short_classes}"

    return tag_name


def _guess_section_type(element) -> str:
    tag_name = (element.name or "").lower()
    attr_text = " ".join(
        [
            tag_name,
            element.get("id", ""),
            " ".join(element.get("class", [])),
            element.get("aria-label", ""),
        ]
    ).lower()

    if tag_name == "header" or "hero" in attr_text or "banner" in attr_text:
        return "hero"
    if "feature" in attr_text or "benefit" in attr_text:
        return "feature"
    if "service" in attr_text:
        return "service"
    if "about" in attr_text:
        return "about"
    if "pricing" in attr_text or "price" in attr_text:
        return "pricing"
    if "faq" in attr_text or "question" in attr_text:
        return "faq"
    if "testimonial" in attr_text or "review" in attr_text:
        return "testimonial"
    if "contact" in attr_text:
        return "contact"
    if tag_name == "footer":
        return "footer"
    if tag_name == "main":
        return "main"
    return "section"


def _extract_title(element) -> str:
    for heading_tag in ["h1", "h2", "h3", "h4"]:
        heading = element.find(heading_tag)
        if heading:
            text = _clean_text(heading.get_text(" ", strip=True))
            if text:
                return text

    text = _clean_text(element.get_text(" ", strip=True))
    if not text:
        return "제목 없음"

    return _truncate_text(text, 60)


def _extract_summary(element) -> str:
    text = _clean_text(element.get_text(" ", strip=True))
    if not text:
        return "내용 없음"
    return _truncate_text(text)


def _collect_sections(html: str) -> list[SectionItem]:
    soup = BeautifulSoup(html, "lxml")
    elements = soup.find_all(SECTION_TAGS)

    results: list[SectionItem] = []
    seen_keys: set[str] = set()

    for element in elements:
        text = _clean_text(element.get_text(" ", strip=True))
        if len(text) < 30:
            continue

        selector_hint = _build_selector_hint(element)
        section_key = f"{element.name}:{selector_hint}:{text[:80]}"
        if section_key in seen_keys:
            continue
        seen_keys.add(section_key)

        results.append(
            SectionItem(
                index=len(results) + 1,
                section_type=_guess_section_type(element),
                tag_name=element.name or "div",
                selector_hint=selector_hint,
                title=_extract_title(element),
                summary=_extract_summary(element),
            )
        )

        if len(results) >= MAX_SECTIONS:
            break

    return results


def _fallback_sections_from_body(html: str) -> list[SectionItem]:
    soup = BeautifulSoup(html, "lxml")
    body = soup.body
    if not body:
        return []

    blocks = body.find_all(["div"], recursive=True)
    results: list[SectionItem] = []

    for element in blocks:
        text = _clean_text(element.get_text(" ", strip=True))
        if len(text) < 80:
            continue

        results.append(
            SectionItem(
                index=len(results) + 1,
                section_type="block",
                tag_name=element.name or "div",
                selector_hint=_build_selector_hint(element),
                title=_extract_title(element),
                summary=_extract_summary(element),
            )
        )

        if len(results) >= 8:
            break

    return results


# ---------------------------------------------------------------------------
# 페이지 스크롤 (lazy-load 대응)
# ---------------------------------------------------------------------------

async def _scroll_to_page_end(page) -> None:
    previous_height = -1
    for _ in range(20):
        current_height = await page.evaluate("document.body.scrollHeight")
        if current_height == previous_height:
            break
        previous_height = current_height
        await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        await page.wait_for_timeout(700)


# ---------------------------------------------------------------------------
# 통합 분석: 단일 Playwright 세션으로 섹션 + 스타일 + 레이아웃 추출
# ---------------------------------------------------------------------------

async def analyze_page_full(url: str) -> FullAnalyzeResult:
    """
    하나의 Playwright 세션에서 모든 분석을 수행한다.
    - 섹션 구조 분석 (BeautifulSoup)
    - 스타일 프로필 추출 (page.evaluate)
    - 레이아웃 HTML 추출 및 파일 저장
    """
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

        # lazy-load 이미지 로딩을 위해 스크롤
        await _scroll_to_page_end(page)
        await page.wait_for_timeout(500)
        await page.evaluate("window.scrollTo(0, 0)")
        await page.wait_for_timeout(300)

        # 1. 페이지 기본 정보
        html = await page.content()
        page_title = await page.title() or "Untitled"
        final_url = page.url

        # 2. 섹션 분석 (BeautifulSoup, CPU 작업)
        sections = _collect_sections(html)
        if not sections:
            sections = _fallback_sections_from_body(html)

        # 3. 스타일 프로필 (같은 page 객체 재사용)
        style = await analyze_style_from_page(page)

        # 4. 레이아웃 HTML 추출 (같은 page 객체 재사용)
        layout = await extract_layout_from_page(page, final_url, page_title)

        return FullAnalyzeResult(
            url=url,
            page_title=page_title,
            final_url=final_url,
            total_sections=len(sections),
            sections=[asdict(section) for section in sections],
            style=style,
            layout_file_url=layout["layout_file_url"],
            layout_file_name=layout["layout_file_name"],
        )
    finally:
        await browser.close()
        await playwright.stop()
