"""
레이아웃 추출: 원본 페이지의 HTML/CSS를 추출하여
자기 완결형(self-contained) HTML 파일을 생성한다.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from playwright.async_api import Page

from app.core.settings import settings


LAYOUT_EXTRACT_JS = """
() => {
    const cssTexts = [];
    const externalUrls = [];

    for (const sheet of document.styleSheets) {
        try {
            const rules = Array.from(sheet.cssRules);
            cssTexts.push(rules.map(r => r.cssText).join('\\n'));
        } catch (e) {
            if (sheet.href) {
                externalUrls.push(sheet.href);
            }
        }
    }

    document.querySelectorAll('style').forEach(el => {
        cssTexts.push(el.textContent);
    });

    const clone = document.body.cloneNode(true);

    clone.querySelectorAll('script, noscript').forEach(el => el.remove());

    clone.querySelectorAll('img[src]').forEach(img => {
        try {
            img.setAttribute('src', new URL(img.getAttribute('src'), location.href).href);
        } catch (e) {}
    });

    clone.querySelectorAll('source[srcset], img[srcset]').forEach(el => {
        const srcset = el.getAttribute('srcset');
        if (!srcset) return;
        const fixed = srcset.split(',').map(s => {
            const parts = s.trim().split(/\\s+/);
            try { parts[0] = new URL(parts[0], location.href).href; } catch (e) {}
            return parts.join(' ');
        }).join(', ');
        el.setAttribute('srcset', fixed);
    });

    clone.querySelectorAll('a[href]').forEach(a => {
        try {
            a.setAttribute('href', new URL(a.getAttribute('href'), location.href).href);
        } catch (e) {}
    });

    clone.querySelectorAll('video[src], source[src], audio[src]').forEach(el => {
        try {
            el.setAttribute('src', new URL(el.getAttribute('src'), location.href).href);
        } catch (e) {}
    });

    clone.querySelectorAll('[style]').forEach(el => {
        const style = el.getAttribute('style') || '';
        const fixed = style.replace(/url\\(["']?([^)"']+)["']?\\)/g, (match, url) => {
            try {
                return 'url("' + new URL(url, location.href).href + '")';
            } catch (e) {
                return match;
            }
        });
        el.setAttribute('style', fixed);
    });

    clone.querySelectorAll('*').forEach(el => {
        Array.from(el.attributes).forEach(attr => {
            if (attr.name.startsWith('on')) {
                el.removeAttribute(attr.name);
            }
        });
    });

    return {
        css: cssTexts.join('\\n\\n'),
        bodyHtml: clone.innerHTML,
        bodyClass: document.body.className || '',
        bodyStyle: document.body.getAttribute('style') || '',
        htmlLang: document.documentElement.lang || 'ko',
        externalUrls: externalUrls,
    };
}
"""

FETCH_EXTERNAL_CSS_JS = """
async (urls) => {
    const results = [];
    for (const url of urls) {
        try {
            const resp = await fetch(url, { mode: 'cors' });
            if (resp.ok) {
                results.push(await resp.text());
            }
        } catch (e) {}
    }
    return results;
}
"""


def _escape_html_attr(value: str) -> str:
    return value.replace("&", "&amp;").replace('"', "&quot;")


def build_layout_document(data: dict, title: str, source_url: str) -> str:
    css = data.get("css", "")
    body_html = data.get("bodyHtml", "")
    body_class = data.get("bodyClass", "")
    body_style = data.get("bodyStyle", "")
    html_lang = data.get("htmlLang", "ko")
    external_css_list = data.get("fetchedExternalCss", [])

    external_css = "\n\n".join(external_css_list)
    all_css = f"{css}\n\n{external_css}".strip()

    body_attrs = ""
    if body_class:
        body_attrs += f' class="{_escape_html_attr(body_class)}"'
    if body_style:
        body_attrs += f' style="{_escape_html_attr(body_style)}"'

    return f"""<!DOCTYPE html>
<html lang="{html_lang}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{title} - Layout Reference</title>
    <base href="{source_url}">
    <style>
{all_css}
    </style>
</head>
<body{body_attrs}>
{body_html}
</body>
</html>"""


def _build_layout_file_name(page_title: str) -> str:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    cleaned = "".join(ch if ch.isalnum() or ch in " _-" else "" for ch in page_title)
    slug = cleaned.strip().replace(" ", "_")[:40] or "layout"
    return f"layout_{timestamp}_{slug}.html"


def _to_public_static_url(file_path: Path) -> str:
    static_dir = Path(settings.STATIC_DIR).resolve()
    file_path = file_path.resolve()
    relative_path = file_path.relative_to(static_dir)
    return f"/static/{relative_path.as_posix()}"


async def extract_layout_from_page(page: Page, final_url: str, page_title: str) -> dict:
    """
    이미 열려있는 Playwright Page에서 레이아웃 HTML을 추출하고 파일로 저장한다.
    """
    raw = await page.evaluate(LAYOUT_EXTRACT_JS)

    external_urls = raw.get("externalUrls", [])
    fetched_css = []
    if external_urls:
        fetched_css = await page.evaluate(FETCH_EXTERNAL_CSS_JS, external_urls)

    raw["fetchedExternalCss"] = fetched_css or []

    layout_html = build_layout_document(raw, page_title, final_url)

    generated_dir = Path(settings.GENERATED_DIR)
    generated_dir.mkdir(parents=True, exist_ok=True)

    file_name = _build_layout_file_name(page_title)
    file_path = generated_dir / file_name
    file_path.write_text(layout_html, encoding="utf-8")

    return {
        "layout_html": layout_html,
        "layout_file_url": _to_public_static_url(file_path),
        "layout_file_name": file_name,
    }
