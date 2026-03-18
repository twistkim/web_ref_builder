from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from app.core.settings import settings


@dataclass
class GenerateResult:
    url: str
    page_title: str
    section_count: int
    generated_html: str
    file_name: str
    file_path: str
    file_url: str


def _slugify_text(value: str) -> str:
    cleaned = "".join(ch.lower() if ch.isalnum() else "-" for ch in value)
    while "--" in cleaned:
        cleaned = cleaned.replace("--", "-")
    return cleaned.strip("-") or "page"


def _build_file_name(page_title: str) -> str:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    slug = _slugify_text(page_title)[:50]
    return f"{timestamp}_{slug}.html"


def _to_public_static_url(file_path: Path) -> str:
    static_dir = Path(settings.STATIC_DIR).resolve()
    file_path = file_path.resolve()

    relative_path = file_path.relative_to(static_dir)
    return f"/static/{relative_path.as_posix()}"


def _escape_html(value: str) -> str:
    return (
        str(value)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


# --- New helper functions for style and layout ---
def _text_classes(style_profile: dict[str, Any]) -> dict[str, str]:
    tone = style_profile.get("page_tone", "light")

    if tone == "dark":
        return {
            "title": "text-slate-100",
            "body": "text-slate-300",
            "muted": "text-slate-400",
            "chip": "bg-slate-800 text-slate-300",
            "header_bg": "bg-slate-950/90 border-slate-800",
        }

    if tone == "saas":
        return {
            "title": "text-slate-900",
            "body": "text-slate-600",
            "muted": "text-slate-500",
            "chip": "bg-blue-50 text-blue-700",
            "header_bg": "bg-white/90 border-blue-100",
        }

    return {
        "title": "text-slate-900",
        "body": "text-slate-600",
        "muted": "text-slate-500",
        "chip": "bg-slate-100 text-slate-600",
        "header_bg": "bg-white/90 border-slate-200",
    }


def _button_classes(theme: dict[str, str], style_profile: dict[str, Any]) -> dict[str, str]:
    button_style = style_profile.get("button_style", "solid")
    radius_class = theme["radius_class"]

    primary = f'{radius_class} inline-flex items-center justify-center px-5 py-3 text-sm font-semibold transition {theme["button_primary_class"]}'
    secondary = f'{radius_class} inline-flex items-center justify-center px-5 py-3 text-sm font-semibold transition {theme["button_secondary_class"]}'

    if button_style == "outline":
        primary = f'{radius_class} inline-flex items-center justify-center border px-5 py-3 text-sm font-semibold transition {theme["button_secondary_class"]}'
        secondary = f'{radius_class} inline-flex items-center justify-center px-5 py-3 text-sm font-semibold transition {theme["button_primary_class"]}'
    elif button_style == "ghost":
        primary = f'{radius_class} inline-flex items-center justify-center px-5 py-3 text-sm font-semibold transition text-slate-700 hover:bg-slate-100'
        secondary = f'{radius_class} inline-flex items-center justify-center px-5 py-3 text-sm font-semibold transition text-slate-500 hover:text-slate-700 hover:bg-slate-50'
    elif button_style == "solid-pill":
        primary = f'rounded-full inline-flex items-center justify-center px-6 py-3 text-sm font-semibold transition {theme["button_primary_class"]}'
        secondary = f'rounded-full inline-flex items-center justify-center px-6 py-3 text-sm font-semibold transition {theme["button_secondary_class"]}'
    elif button_style == "solid-elevated":
        primary = f'{radius_class} inline-flex items-center justify-center px-5 py-3 text-sm font-semibold shadow-md transition {theme["button_primary_class"]}'
        secondary = f'{radius_class} inline-flex items-center justify-center px-5 py-3 text-sm font-semibold transition {theme["button_secondary_class"]}'

    return {
        "primary": primary,
        "secondary": secondary,
    }


def _card_shell_classes(theme: dict[str, str], style_profile: dict[str, Any]) -> str:
    card_style = style_profile.get("card_style", "elevated")
    base = f'{theme["radius_class"]} {theme["section_bg_class"]} {theme["section_padding_class"]}'

    if card_style == "elevated":
        return f'{base} shadow-lg'
    if card_style == "filled":
        return f'{base} {theme["card_extra_class"]} shadow-sm'
    if card_style == "bordered":
        return f'{base} shadow-none'
    if card_style == "plain":
        return f'{theme["radius_class"]} {theme["section_padding_class"]} bg-transparent border-0 shadow-none'

    return f'{base} {theme["shadow_class"]} {theme["card_extra_class"]}'


def _section_layout_classes(section_type: str, page_tone: str) -> dict[str, str]:
    if section_type == "hero":
        if page_tone == "dark":
            return {
                "wrapper": "grid gap-8 lg:grid-cols-[1.15fr_0.85fr] lg:items-center",
                "content": "max-w-2xl",
                "title": "text-4xl md:text-5xl font-bold tracking-tight",
                "summary": "mt-5 text-lg leading-8",
                "actions": "mt-8 flex flex-wrap gap-3",
                "aside": "min-h-[220px] rounded-[28px] border border-slate-800 bg-slate-950/80 p-6",
            }
        return {
            "wrapper": "grid gap-8 lg:grid-cols-[1.15fr_0.85fr] lg:items-center",
            "content": "max-w-2xl",
            "title": "text-4xl md:text-5xl font-bold tracking-tight",
            "summary": "mt-5 text-lg leading-8",
            "actions": "mt-8 flex flex-wrap gap-3",
            "aside": "min-h-[220px] rounded-[28px] border border-slate-200 bg-gradient-to-br from-white to-slate-50 p-6",
        }

    if section_type in {"feature", "service", "pricing"}:
        return {
            "wrapper": "space-y-5",
            "content": "max-w-3xl",
            "title": "text-3xl font-bold tracking-tight",
            "summary": "mt-3 text-base leading-7",
            "actions": "mt-6 flex flex-wrap gap-3",
            "aside": "grid gap-3 sm:grid-cols-2 mt-6",
        }

    if section_type in {"faq", "testimonial"}:
        return {
            "wrapper": "space-y-4",
            "content": "max-w-4xl",
            "title": "text-2xl font-bold tracking-tight",
            "summary": "mt-3 text-base leading-7",
            "actions": "mt-5 flex flex-wrap gap-3",
            "aside": "mt-6 space-y-3",
        }

    if section_type == "footer":
        return {
            "wrapper": "space-y-4",
            "content": "max-w-5xl",
            "title": "text-xl font-bold tracking-tight",
            "summary": "mt-2 text-sm leading-6",
            "actions": "mt-4 flex flex-wrap gap-3",
            "aside": "mt-5 grid gap-2 sm:grid-cols-3",
        }

    return {
        "wrapper": "space-y-5",
        "content": "max-w-3xl",
        "title": "text-3xl font-bold tracking-tight",
        "summary": "mt-3 text-base leading-7",
        "actions": "mt-6 flex flex-wrap gap-3",
        "aside": "mt-6",
    }


def _theme_classes(style_profile: dict[str, Any]) -> dict[str, str]:
    tone = style_profile.get("page_tone", "light")
    radius_style = style_profile.get("radius_style", "rounded")
    shadow_style = style_profile.get("shadow_style", "soft")
    card_style = style_profile.get("card_style", "elevated")
    button_style = style_profile.get("button_style", "solid")
    container_hint = style_profile.get("container_hint", "max-w-6xl")
    spacing_density = style_profile.get("spacing_density", "comfortable")

    body_class = "min-h-screen bg-slate-50 text-slate-900"
    section_bg_class = "bg-white border border-slate-200"
    badge_class = "bg-slate-900 text-white"
    button_primary_class = "bg-slate-900 text-white hover:bg-slate-800"
    button_secondary_class = "border border-slate-300 bg-white text-slate-700 hover:bg-slate-50"

    if tone == "dark":
        body_class = "min-h-screen bg-slate-950 text-slate-100"
        section_bg_class = "bg-slate-900/95 border border-slate-800"
        badge_class = "bg-white text-slate-900"
        button_primary_class = "bg-white text-slate-900 hover:bg-slate-200"
        button_secondary_class = "border border-slate-700 bg-slate-950 text-slate-100 hover:bg-slate-900"
    elif tone == "saas":
        body_class = "min-h-screen bg-slate-50 text-slate-900"
        section_bg_class = "bg-white border border-blue-100"
        badge_class = "bg-blue-600 text-white"
        button_primary_class = "bg-blue-600 text-white hover:bg-blue-700"
        button_secondary_class = "border border-blue-200 bg-white text-blue-700 hover:bg-blue-50"

    radius_class = "rounded-2xl"
    if radius_style == "pill":
        radius_class = "rounded-[28px]"
    elif radius_style == "soft":
        radius_class = "rounded-xl"

    shadow_class = ""
    if shadow_style == "soft":
        shadow_class = "shadow-sm"

    card_extra_class = ""
    if card_style == "filled":
        card_extra_class = "bg-slate-50"
    elif card_style == "bordered":
        shadow_class = ""
    elif card_style == "plain":
        shadow_class = ""
        section_bg_class = "bg-transparent border-0"

    section_padding_class = "p-8"
    if spacing_density == "airy":
        section_padding_class = "p-10"
    elif spacing_density == "compact":
        section_padding_class = "p-6"

    return {
        "body_class": body_class,
        "section_bg_class": section_bg_class,
        "badge_class": badge_class,
        "button_primary_class": button_primary_class,
        "button_secondary_class": button_secondary_class,
        "radius_class": radius_class,
        "shadow_class": shadow_class,
        "card_extra_class": card_extra_class,
        "container_hint": container_hint,
        "section_padding_class": section_padding_class,
    }



def _section_block(section: dict[str, Any], theme: dict[str, str], style_profile: dict[str, Any]) -> str:
    section_type = _escape_html(section.get("section_type", "section"))
    title = _escape_html(section.get("title", "제목 없음"))
    summary = _escape_html(section.get("summary", "요약 없음"))
    selector_hint = _escape_html(section.get("selector_hint", "unknown"))

    page_tone = style_profile.get("page_tone", "light")
    text_theme = _text_classes(style_profile)
    buttons = _button_classes(theme, style_profile)
    card_shell = _card_shell_classes(theme, style_profile)
    layout = _section_layout_classes(section_type, page_tone)

    hero_preview = ""
    if section_type == "hero":
        hero_preview = f'''
            <div class="{layout["aside"]}">
                <div class="h-full rounded-[24px] border border-dashed border-slate-300/60 bg-white/40 p-5">
                    <p class="text-xs font-semibold uppercase tracking-[0.18em] {text_theme["muted"]}">Visual Preview</p>
                    <div class="mt-5 space-y-3">
                        <div class="h-3 w-24 rounded-full bg-slate-200"></div>
                        <div class="h-4 w-3/4 rounded-full bg-slate-300"></div>
                        <div class="h-4 w-2/3 rounded-full bg-slate-200"></div>
                    </div>
                    <div class="mt-8 grid grid-cols-2 gap-3">
                        <div class="h-24 rounded-2xl bg-slate-200/80"></div>
                        <div class="h-24 rounded-2xl bg-slate-300/80"></div>
                    </div>
                </div>
            </div>
        '''

    feature_preview = ""
    if section_type in {"feature", "service", "pricing"}:
        feature_preview = f'''
            <div class="{layout["aside"]}">
                <div class="rounded-2xl border border-slate-200/80 bg-white/80 p-4">
                    <p class="text-sm font-semibold {text_theme["title"]}">핵심 포인트 01</p>
                    <p class="mt-2 text-sm {text_theme["body"]}">레이아웃, 카드, CTA 스타일을 재구성한 예시 블록</p>
                </div>
                <div class="rounded-2xl border border-slate-200/80 bg-white/80 p-4">
                    <p class="text-sm font-semibold {text_theme["title"]}">핵심 포인트 02</p>
                    <p class="mt-2 text-sm {text_theme["body"]}">섹션 타입에 따라 정보 카드 형태를 다르게 출력</p>
                </div>
            </div>
        '''

    faq_preview = ""
    if section_type in {"faq", "testimonial"}:
        faq_preview = f'''
            <div class="{layout["aside"]}">
                <div class="rounded-2xl border border-slate-200/80 bg-white/80 p-4">
                    <p class="text-sm font-semibold {text_theme["title"]}">Q. 이 섹션은 어떻게 활용하나요?</p>
                    <p class="mt-2 text-sm {text_theme["body"]}">요약 텍스트와 구조를 바탕으로 FAQ 또는 후기 톤으로 재구성합니다.</p>
                </div>
                <div class="rounded-2xl border border-slate-200/80 bg-white/80 p-4">
                    <p class="text-sm font-semibold {text_theme["title"]}">Q. 디자인 톤도 반영되나요?</p>
                    <p class="mt-2 text-sm {text_theme["body"]}">버튼, 카드, 색상 톤을 기준으로 함께 반영됩니다.</p>
                </div>
            </div>
        '''

    footer_preview = ""
    if section_type == "footer":
        footer_preview = f'''
            <div class="{layout["aside"]}">
                <div class="rounded-2xl border border-slate-200/80 bg-white/70 p-3 text-sm {text_theme["body"]}">회사 소개</div>
                <div class="rounded-2xl border border-slate-200/80 bg-white/70 p-3 text-sm {text_theme["body"]}">이용 안내</div>
                <div class="rounded-2xl border border-slate-200/80 bg-white/70 p-3 text-sm {text_theme["body"]}">문의하기</div>
            </div>
        '''

    preview_block = hero_preview or feature_preview or faq_preview or footer_preview

    return f"""
        <section class="{card_shell}">
            <div class="mb-4 flex flex-wrap items-center gap-2">
                <span class="{theme["radius_class"]} {theme["badge_class"]} px-3 py-1 text-xs font-semibold uppercase tracking-wide">
                    {section_type}
                </span>
                <span class="{theme["radius_class"]} {text_theme["chip"]} px-3 py-1 text-xs font-medium">
                    {selector_hint}
                </span>
            </div>

            <div class="{layout["wrapper"]}">
                <div class="{layout["content"]}">
                    <h2 class="{layout["title"]} {text_theme["title"]}">{title}</h2>
                    <p class="{layout["summary"]} {text_theme["body"]}">{summary}</p>
                    <div class="{layout["actions"]}">
                        <a href="#" class="{buttons["primary"]}">
                            Primary Action
                        </a>
                        <a href="#" class="{buttons["secondary"]}">
                            Secondary Action
                        </a>
                    </div>
                </div>
                {preview_block}
            </div>
        </section>
    """.strip()


def _build_html_document(
    url: str,
    page_title: str,
    sections: list[dict[str, Any]],
    style_profile: dict[str, Any],
) -> str:
    theme = _theme_classes(style_profile)
    section_html = "\n\n".join(_section_block(section, theme, style_profile) for section in sections)
    primary_color = _escape_html(style_profile.get("primary_color", "rgb(15, 23, 42)"))
    background_color = _escape_html(style_profile.get("background_color", "rgb(248, 250, 252)"))
    text_color = _escape_html(style_profile.get("text_color", "rgb(15, 23, 42)"))
    text_theme = _text_classes(style_profile)

    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>{_escape_html(page_title)} - Generated</title>
    <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="{theme["body_class"]}" style="background-color:{background_color}; color:{text_color};">
    <header class="border-b {text_theme['header_bg']}">
        <div class="mx-auto {theme["container_hint"]} px-6 py-6">
            <div class="inline-flex items-center gap-2 rounded-full px-3 py-1 text-xs font-semibold text-white" style="background-color:{primary_color};">
                Generated Reference HTML
            </div>
            <h1 class="mt-4 text-4xl font-bold tracking-tight {text_theme['title']}">
                {_escape_html(page_title)}
            </h1>
            <p class="mt-3 max-w-3xl text-base leading-7 {text_theme['body']}">
                이 결과물은 레퍼런스 페이지 구조와 스타일 톤을 참고해서 생성된 MVP용 HTML이다.
            </p>
            <p class="mt-3 text-sm {text_theme['muted']}">
                Source URL: {_escape_html(url)}
            </p>
        </div>
    </header>

    <main class="mx-auto {theme["container_hint"]} space-y-6 px-6 py-10 md:space-y-8">
        {section_html}
    </main>
</body>
</html>
"""


def generate_reference_html(
    *,
    url: str,
    page_title: str,
    sections: list[dict[str, Any]],
    style_profile: dict[str, Any] | None = None,
) -> GenerateResult:
    generated_dir = Path(settings.GENERATED_DIR)
    generated_dir.mkdir(parents=True, exist_ok=True)

    file_name = _build_file_name(page_title)
    file_path = generated_dir / file_name

    generated_html = _build_html_document(
        url=url,
        page_title=page_title,
        sections=sections,
        style_profile=style_profile or {},
    )

    file_path.write_text(generated_html, encoding="utf-8")

    return GenerateResult(
        url=url,
        page_title=page_title,
        section_count=len(sections),
        generated_html=generated_html,
        file_name=file_name,
        file_path=str(file_path),
        file_url=_to_public_static_url(file_path),
    )