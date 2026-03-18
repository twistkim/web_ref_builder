from __future__ import annotations

from collections import Counter
from dataclasses import asdict, dataclass
from typing import Any

from playwright.async_api import Page, async_playwright

from app.core.settings import settings


@dataclass
class StyleAnalyzeResult:
    primary_color: str
    background_color: str
    text_color: str
    page_tone: str
    radius_style: str
    shadow_style: str
    spacing_density: str
    button_style: str
    card_style: str
    container_hint: str


TRANSPARENT_VALUES = {
    "transparent",
    "rgba(0, 0, 0, 0)",
    "rgba(0,0,0,0)",
    "initial",
    "inherit",
}


def _normalize_color(value: str | None, fallback: str) -> str:
    if not value:
        return fallback

    cleaned = str(value).strip()
    if not cleaned:
        return fallback

    return cleaned


def _safe_px_to_float(value: str | None) -> float:
    if not value:
        return 0.0

    text = str(value).strip().replace("px", "")
    try:
        return float(text)
    except ValueError:
        return 0.0


def _is_transparent(value: str | None) -> bool:
    if not value:
        return True
    return str(value).strip().lower() in TRANSPARENT_VALUES


def _pick_most_common(items: list[str], fallback: str) -> str:
    cleaned = [str(item).strip() for item in items if str(item).strip()]
    if not cleaned:
        return fallback
    return Counter(cleaned).most_common(1)[0][0]


def _pick_first_non_transparent(items: list[str], fallback: str) -> str:
    for item in items:
        if not _is_transparent(item):
            return str(item).strip()
    return fallback


def _parse_rgb_components(color: str) -> tuple[int, int, int] | None:
    import re

    match = re.match(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", color.strip())
    if match:
        return int(match.group(1)), int(match.group(2)), int(match.group(3))
    return None


def _is_dark_color(color: str) -> bool:
    color = color.lower().strip()

    if color.startswith("#"):
        hex_val = color.lstrip("#")
        if len(hex_val) == 3:
            hex_val = "".join(c * 2 for c in hex_val)
        if len(hex_val) == 6:
            r, g, b = int(hex_val[:2], 16), int(hex_val[2:4], 16), int(hex_val[4:6], 16)
            luminance = 0.299 * r + 0.587 * g + 0.114 * b
            return luminance < 80
        return False

    components = _parse_rgb_components(color)
    if components:
        r, g, b = components
        luminance = 0.299 * r + 0.587 * g + 0.114 * b
        return luminance < 80

    return False


def _guess_page_tone(background_color: str, primary_color: str) -> str:
    bg = background_color.lower()
    primary = primary_color.lower()

    blue_keywords = [
        "37, 99, 235",
        "59, 130, 246",
        "29, 78, 216",
        "#2563eb",
        "#3b82f6",
        "#1d4ed8",
        "blue",
    ]

    if _is_dark_color(bg):
        return "dark"

    if any(keyword in primary for keyword in blue_keywords):
        return "saas"

    return "light"


def _guess_radius_style(radius_values: list[str]) -> str:
    px_values = [_safe_px_to_float(value) for value in radius_values if value]
    if not px_values:
        return "soft"

    if any(value >= 999 for value in px_values):
        return "pill"
    if any(value >= 20 for value in px_values):
        return "rounded"
    return "soft"


def _guess_shadow_style(shadow_values: list[str]) -> str:
    meaningful = [value for value in shadow_values if value and value != "none"]
    if not meaningful:
        return "none"
    return "soft"


def _guess_spacing_density(padding_values: list[float]) -> str:
    if not padding_values:
        return "comfortable"

    avg_padding = sum(padding_values) / len(padding_values)
    if avg_padding >= 32:
        return "airy"
    if avg_padding >= 18:
        return "comfortable"
    return "compact"


def _guess_button_style(buttons: list[dict[str, Any]]) -> str:
    if not buttons:
        return "solid"

    scores = Counter()

    for item in buttons:
        bg = item.get("backgroundColor", "")
        border_width = _safe_px_to_float(item.get("borderTopWidth"))
        border_style = str(item.get("borderStyle", "")).strip().lower()
        box_shadow = str(item.get("boxShadow", "")).strip().lower()
        radius = _safe_px_to_float(item.get("borderRadius"))

        if _is_transparent(bg) and border_width > 0 and border_style != "none":
            scores["outline"] += 2
        elif not _is_transparent(bg):
            scores["solid"] += 2
        else:
            scores["ghost"] += 1

        if box_shadow and box_shadow != "none":
            scores["elevated"] += 1

        if radius >= 999:
            scores["pill"] += 1

    if not scores:
        return "solid"

    ordered = scores.most_common()
    top_name = ordered[0][0]

    if top_name == "pill":
        return "solid-pill"
    if top_name == "elevated":
        return "solid-elevated"
    return top_name


def _guess_card_style(cards: list[dict[str, Any]]) -> str:
    if not cards:
        return "plain"

    scores = Counter()

    for item in cards:
        bg = item.get("backgroundColor", "")
        shadow = str(item.get("boxShadow", "")).strip().lower()
        border_width = _safe_px_to_float(item.get("borderTopWidth"))
        radius = _safe_px_to_float(item.get("borderRadius"))

        if not _is_transparent(bg):
            scores["filled"] += 1
        else:
            scores["plain"] += 1

        if shadow and shadow != "none":
            scores["elevated"] += 2

        if border_width > 0:
            scores["bordered"] += 1

        if radius >= 16:
            scores["rounded"] += 1

    if not scores:
        return "plain"

    for preferred in ["elevated", "filled", "bordered", "plain"]:
        if preferred in scores:
            return preferred

    return scores.most_common(1)[0][0]


def _guess_container_hint(container_widths: list[float], heading_sizes: list[float]) -> str:
    if container_widths:
        common_width = max(container_widths)
        if common_width >= 1400:
            return "max-w-7xl"
        if common_width >= 1200:
            return "max-w-6xl"
        if common_width >= 1024:
            return "max-w-5xl"

    if heading_sizes:
        largest_heading = max(heading_sizes)
        if largest_heading >= 56:
            return "max-w-7xl"
        if largest_heading >= 42:
            return "max-w-6xl"

    return "max-w-6xl"


# ---------------------------------------------------------------------------
# JS 코드 & 처리 함수 분리 (단일 세션에서 재사용 가능)
# ---------------------------------------------------------------------------

STYLE_EVALUATE_JS = """
() => {
    const bodyStyle = window.getComputedStyle(document.body);

    const buttonSelector = [
        'button', 'a[class]', 'input[type="button"]',
        'input[type="submit"]', '[role="button"]'
    ].join(',');

    const cardSelector = [
        'section', 'article', '.card', '[class*="card"]',
        '[class*="panel"]', '[class*="box"]', '[class*="item"]', '[class*="feature"]'
    ].join(',');

    const containerSelector = [
        'main', '[class*="container"]', '[class*="wrapper"]',
        '[class*="inner"]', '[class*="content"]'
    ].join(',');

    const bgSelector = [
        'header', 'main', 'section', 'footer',
        '[class*="hero"]', '[class*="banner"]'
    ].join(',');

    const pickVisible = (elements, limit = 12) => {
        const result = [];
        for (const el of elements) {
            const rect = el.getBoundingClientRect();
            const style = window.getComputedStyle(el);
            if (
                rect.width < 40 || rect.height < 20 ||
                style.display === 'none' ||
                style.visibility === 'hidden' ||
                style.opacity === '0'
            ) continue;
            result.push(el);
            if (result.length >= limit) break;
        }
        return result;
    };

    const getStyles = (el) => {
        const s = window.getComputedStyle(el);
        const rect = el.getBoundingClientRect();
        return {
            tagName: el.tagName.toLowerCase(),
            className: typeof el.className === 'string' ? el.className : '',
            backgroundColor: s.backgroundColor,
            color: s.color,
            borderRadius: s.borderRadius,
            boxShadow: s.boxShadow,
            borderStyle: s.borderStyle,
            borderTopWidth: s.borderTopWidth,
            paddingTop: s.paddingTop,
            paddingBottom: s.paddingBottom,
            paddingLeft: s.paddingLeft,
            paddingRight: s.paddingRight,
            maxWidth: s.maxWidth,
            width: rect.width,
            height: rect.height,
        };
    };

    const buttons = pickVisible(Array.from(document.querySelectorAll(buttonSelector)), 14).map(getStyles);
    const cards = pickVisible(Array.from(document.querySelectorAll(cardSelector)), 16)
        .filter(el => el.getBoundingClientRect().height >= 80)
        .map(getStyles);
    const bgBlocks = pickVisible(Array.from(document.querySelectorAll(bgSelector)), 14).map(getStyles);
    const containers = pickVisible(Array.from(document.querySelectorAll(containerSelector)), 14).map(getStyles);
    const headings = pickVisible(Array.from(document.querySelectorAll('h1, h2, h3')), 12)
        .map(el => parseFloat(window.getComputedStyle(el).fontSize || '0'));

    return {
        bodyBackground: bodyStyle.backgroundColor,
        bodyTextColor: bodyStyle.color,
        buttons, cards, bgBlocks, containers, headings,
    };
}
"""


def build_style_profile(raw: dict) -> dict:
    """page.evaluate(STYLE_EVALUATE_JS) 결과를 받아 스타일 프로필 dict로 변환한다."""
    buttons = raw.get("buttons", [])
    cards = raw.get("cards", [])
    bg_blocks = raw.get("bgBlocks", [])
    containers = raw.get("containers", [])
    heading_sizes = [float(x) for x in raw.get("headings", []) if x]

    button_backgrounds = [item.get("backgroundColor", "") for item in buttons]
    button_text_colors = [item.get("color", "") for item in buttons]
    card_backgrounds = [item.get("backgroundColor", "") for item in cards]
    bg_block_backgrounds = [item.get("backgroundColor", "") for item in bg_blocks]

    primary_color = _pick_first_non_transparent(
        button_backgrounds + card_backgrounds + button_text_colors,
        _normalize_color(raw.get("bodyTextColor"), "rgb(15, 23, 42)"),
    )

    background_color = _pick_first_non_transparent(
        [raw.get("bodyBackground", "")] + bg_block_backgrounds + card_backgrounds,
        "rgb(248, 250, 252)",
    )

    text_color = _normalize_color(raw.get("bodyTextColor"), "rgb(15, 23, 42)")

    radius_values = [
        item.get("borderRadius", "")
        for item in buttons + cards
        if item.get("borderRadius")
    ]
    shadow_values = [
        item.get("boxShadow", "")
        for item in buttons + cards
        if item.get("boxShadow")
    ]

    padding_values: list[float] = []
    for item in cards:
        pt = _safe_px_to_float(item.get("paddingTop"))
        pb = _safe_px_to_float(item.get("paddingBottom"))
        pl = _safe_px_to_float(item.get("paddingLeft"))
        pr = _safe_px_to_float(item.get("paddingRight"))
        avg_padding = (pt + pb + pl + pr) / 4
        if avg_padding > 0:
            padding_values.append(avg_padding)

    container_widths = []
    for item in containers:
        width = float(item.get("width") or 0)
        max_width = _safe_px_to_float(item.get("maxWidth"))
        if max_width > 0:
            container_widths.append(max_width)
        elif width > 0:
            container_widths.append(width)

    style_result = StyleAnalyzeResult(
        primary_color=_normalize_color(primary_color, "rgb(15, 23, 42)"),
        background_color=_normalize_color(background_color, "rgb(248, 250, 252)"),
        text_color=text_color,
        page_tone=_guess_page_tone(background_color, primary_color),
        radius_style=_guess_radius_style(radius_values),
        shadow_style=_guess_shadow_style(shadow_values),
        spacing_density=_guess_spacing_density(padding_values),
        button_style=_guess_button_style(buttons),
        card_style=_guess_card_style(cards),
        container_hint=_guess_container_hint(container_widths, heading_sizes),
    )

    return asdict(style_result)


async def analyze_style_from_page(page: Page) -> dict:
    """이미 열린 Playwright Page 객체에서 스타일 프로필을 추출한다."""
    raw = await page.evaluate(STYLE_EVALUATE_JS)
    return build_style_profile(raw)


async def analyze_style_profile(url: str) -> dict:
    """독립 실행용 (하위 호환). 자체 Playwright 세션을 연다."""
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
        await page.wait_for_timeout(1800)

        return await analyze_style_from_page(page)
    finally:
        await browser.close()
        await playwright.stop()
