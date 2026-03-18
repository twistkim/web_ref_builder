let currentPageData = null;
let currentAnalysisData = null;

document.addEventListener("DOMContentLoaded", () => {
  const params = new URLSearchParams(window.location.search);

  const url = params.get("url") || "";
  const screenshotUrl = params.get("screenshot_url") || "";
  const pageTitle = params.get("page_title") || "";
  const fileName = params.get("file_name") || "";
  const width = params.get("width") || "";
  const height = params.get("height") || "";

  if (!url) {
    showEmptyState();
    return;
  }

  currentPageData = {
    url,
    screenshotUrl,
    pageTitle,
    fileName,
    width,
    height,
  };

  applyResultPagePreview(currentPageData);
  bindGenerateButton();
  runAnalyze(currentPageData);
});

function showEmptyState() {
  const screenshotBox = document.querySelector("[data-screenshot-placeholder]");
  if (screenshotBox) {
    screenshotBox.innerHTML = `
      <div class="text-center py-8">
        <p class="text-sm font-semibold text-slate-700">캡처 데이터가 없습니다</p>
        <p class="mt-2 text-sm text-slate-500">
          홈에서 URL을 입력하고 분석을 시작해주세요.
        </p>
        <a
          href="/"
          class="mt-4 inline-flex items-center justify-center rounded-2xl bg-slate-900 px-5 py-3 text-sm font-semibold text-white transition hover:bg-slate-800"
        >
          홈으로 이동
        </a>
      </div>
    `;
  }
}

function applyResultPagePreview(data) {
  updateIntroText(data);
  updateScreenshotArea(data);
  updateGeneratedCodePlaceholder(data);
}

function updateIntroText(data) {
  const introText = document.querySelector("[data-result-intro]");
  if (!introText) return;

  const titleText = data.pageTitle ? ` · ${data.pageTitle}` : "";
  introText.textContent = `현재 선택된 URL: ${data.url}${titleText}`;
}

function updateScreenshotArea(data) {
  const screenshotBox = document.querySelector("[data-screenshot-placeholder]");
  if (!screenshotBox) return;

  if (data.screenshotUrl) {
    screenshotBox.innerHTML = `
      <div class="w-full space-y-4">
        <div class="rounded-2xl border border-slate-200 bg-white p-4">
          <div class="grid gap-3 md:grid-cols-2">
            <div>
              <p class="text-xs font-semibold uppercase tracking-wide text-slate-500">Page Title</p>
              <p class="mt-1 text-sm font-medium text-slate-900">${escapeHtml(data.pageTitle || "제목 없음")}</p>
            </div>
            <div>
              <p class="text-xs font-semibold uppercase tracking-wide text-slate-500">File Name</p>
              <p class="mt-1 break-all text-sm font-medium text-slate-900">${escapeHtml(data.fileName || "-")}</p>
            </div>
            <div class="md:col-span-2">
              <p class="text-xs font-semibold uppercase tracking-wide text-slate-500">Target URL</p>
              <p class="mt-1 break-all text-sm font-medium text-slate-900">${escapeHtml(data.url)}</p>
            </div>
            <div>
              <p class="text-xs font-semibold uppercase tracking-wide text-slate-500">Viewport Width</p>
              <p class="mt-1 text-sm font-medium text-slate-900">${escapeHtml(data.width || "-")} px</p>
            </div>
            <div>
              <p class="text-xs font-semibold uppercase tracking-wide text-slate-500">Page Height</p>
              <p class="mt-1 text-sm font-medium text-slate-900">${escapeHtml(data.height || "-")} px</p>
            </div>
          </div>
        </div>

        <div class="overflow-auto rounded-2xl border border-slate-200 bg-slate-100 mx-auto" style="max-height:600px; max-width:720px;">
          <img
            src="${escapeAttribute(data.screenshotUrl)}"
            alt="캡처된 웹페이지 스크린샷"
            class="block w-full h-auto"
          />
        </div>
      </div>
    `;
    return;
  }

  screenshotBox.innerHTML = `
    <div class="w-full rounded-2xl border border-slate-200 bg-white p-6 text-left">
      <p class="text-xs font-semibold uppercase tracking-wide text-slate-500">Target URL</p>
      <p class="mt-2 break-all text-sm font-medium text-slate-900">${escapeHtml(data.url)}</p>
      <p class="mt-4 text-sm text-slate-500">
        스크린샷 경로를 전달받지 못했어. 캡처 API 응답을 다시 확인해줘.
      </p>
    </div>
  `;
}

function updateGeneratedCodePlaceholder(data) {
  const codeBlock = document.querySelector("[data-generated-code]");
  if (!codeBlock) return;

  codeBlock.textContent = `<!-- 분석 완료 후 "레이아웃 추출" 또는 "커스텀 생성" 버튼으로 HTML을 생성하세요 -->`;
}

// ---------------------------------------------------------------------------
// 분석 실행
// ---------------------------------------------------------------------------

async function runAnalyze(data) {
  renderSectionLoading();
  renderStyleLoading();

  try {
    const response = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: data.url }),
    });

    const result = await response.json();

    if (!response.ok || !result.ok) {
      const errorMessage =
        result?.detail || result?.message || "분석 요청에 실패했어.";
      throw new Error(errorMessage);
    }

    const analysisData = result.data || {};
    currentAnalysisData = analysisData;

    renderSectionList(analysisData.sections || []);
    renderStyleProfile(analysisData.style || {});
    updateAnalysisMeta(analysisData);
    setGenerateButtonState(false);

    // 레이아웃 추출 결과가 있으면 바로 미리보기에 표시
    if (analysisData.layout_file_url) {
      applyLayoutPreview(analysisData.layout_file_url, analysisData.layout_file_name);
    }
  } catch (error) {
    console.error(error);
    renderSectionError(error.message || "분석 중 오류가 발생했어.");
    renderStyleError(error.message || "스타일 분석 중 오류가 발생했어.");
    setGenerateButtonState(true);
  }
}

// ---------------------------------------------------------------------------
// 레이아웃 미리보기 적용 (분석 완료 시 자동 호출)
// ---------------------------------------------------------------------------

function applyLayoutPreview(layoutFileUrl, layoutFileName) {
  // iframe 미리보기
  const previewIframe = document.querySelector("[data-generated-preview]");
  if (previewIframe) {
    previewIframe.removeAttribute("srcdoc");
    previewIframe.src = layoutFileUrl;
  }

  // 링크
  const linkBox = document.querySelector("[data-generated-link]");
  if (linkBox) {
    linkBox.innerHTML = `
      <a
        href="${escapeAttribute(layoutFileUrl)}"
        target="_blank"
        rel="noopener noreferrer"
        class="inline-flex items-center justify-center rounded-2xl border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-700 transition hover:bg-slate-50"
      >
        추출된 레이아웃 열기
      </a>
      <p class="mt-2 text-xs text-slate-500">${escapeHtml(layoutFileName || "")}</p>
    `;
  }

  // 코드 블록: 레이아웃 파일 URL 안내
  const codeBlock = document.querySelector("[data-generated-code]");
  if (codeBlock) {
    fetch(layoutFileUrl)
      .then((r) => r.text())
      .then((html) => {
        codeBlock.textContent = html;
      })
      .catch(() => {
        codeBlock.textContent = `<!-- 레이아웃 추출 완료: ${layoutFileUrl} -->`;
      });
  }

  setGeneratedStatus("레이아웃 추출 완료 (원본 구조 복제)");
}

// ---------------------------------------------------------------------------
// 섹션 / 스타일 렌더링 (기존 유지)
// ---------------------------------------------------------------------------

function renderSectionLoading() {
  const sectionList = document.querySelector("[data-section-list]");
  if (!sectionList) return;
  sectionList.innerHTML = `
    <div class="rounded-2xl border border-slate-200 bg-slate-50 p-4">
      <p class="text-sm font-semibold text-slate-900">분석 중...</p>
      <p class="mt-1 text-sm text-slate-600">섹션 구조를 추출하고 있어.</p>
    </div>
  `;
}

function renderStyleLoading() {
  const styleBox = document.querySelector("[data-style-profile]");
  if (!styleBox) return;
  styleBox.innerHTML = `
    <div class="rounded-2xl border border-slate-200 bg-slate-50 p-4">
      <p class="text-sm font-semibold text-slate-900">스타일 분석 중...</p>
      <p class="mt-1 text-sm text-slate-600">색상, 버튼, 카드 스타일을 읽고 있어.</p>
    </div>
  `;
}

function renderSectionError(message) {
  const sectionList = document.querySelector("[data-section-list]");
  const metaBox = document.querySelector("[data-analysis-meta]");
  if (metaBox) metaBox.textContent = "분석 실패";
  if (!sectionList) return;
  sectionList.innerHTML = `
    <div class="rounded-2xl border border-rose-200 bg-rose-50 p-4">
      <p class="text-sm font-semibold text-rose-700">분석 실패</p>
      <p class="mt-1 text-sm text-rose-600">${escapeHtml(message)}</p>
    </div>
  `;
}

function renderStyleError(message) {
  const styleBox = document.querySelector("[data-style-profile]");
  if (!styleBox) return;
  styleBox.innerHTML = `
    <div class="rounded-2xl border border-rose-200 bg-rose-50 p-4">
      <p class="text-sm font-semibold text-rose-700">스타일 분석 실패</p>
      <p class="mt-1 text-sm text-rose-600">${escapeHtml(message)}</p>
    </div>
  `;
}

function renderSectionList(sections) {
  const sectionList = document.querySelector("[data-section-list]");
  if (!sectionList) return;

  if (!sections.length) {
    sectionList.innerHTML = `
      <div class="rounded-2xl border border-slate-200 bg-slate-50 p-4">
        <p class="text-sm font-semibold text-slate-900">섹션이 감지되지 않았어</p>
        <p class="mt-1 text-sm text-slate-600">다음 단계에서 fallback 분석을 더 보강하면 돼.</p>
      </div>
    `;
    return;
  }

  sectionList.innerHTML = sections
    .map((section) => {
      return `
        <label class="block cursor-pointer rounded-2xl border border-slate-200 bg-slate-50 p-4 transition hover:border-slate-300 hover:bg-white">
          <div class="flex items-start gap-3">
            <input
              type="checkbox"
              class="mt-1 h-4 w-4 rounded border-slate-300 text-slate-900 focus:ring-slate-400"
              data-section-checkbox
              value="${escapeAttribute(String(section.index || ""))}"
              checked
            />
            <div class="min-w-0 flex-1 overflow-hidden">
              <div class="flex flex-wrap items-center gap-2">
                <p class="text-sm font-semibold text-slate-900 break-words">
                  ${escapeHtml(section.title || "제목 없음")}
                </p>
                <span class="shrink-0 rounded-full bg-slate-200 px-2.5 py-1 text-[11px] font-semibold uppercase tracking-wide text-slate-700">
                  ${escapeHtml(section.section_type || "section")}
                </span>
              </div>
              <p class="mt-2 text-xs font-medium text-slate-500 truncate">
                ${escapeHtml(section.selector_hint || section.tag_name || "unknown")}
              </p>
              <p class="mt-2 text-sm leading-6 text-slate-600 break-words line-clamp-3">
                ${escapeHtml(section.summary || "요약 없음")}
              </p>
            </div>
          </div>
        </label>
      `;
    })
    .join("");
}

function renderStyleProfile(style) {
  const styleBox = document.querySelector("[data-style-profile]");
  if (!styleBox) return;

  const primaryColor = style.primary_color || "rgb(15, 23, 42)";
  const backgroundColor = style.background_color || "rgb(248, 250, 252)";
  const textColor = style.text_color || "rgb(15, 23, 42)";
  const pageTone = style.page_tone || "-";
  const radiusStyle = style.radius_style || "-";
  const shadowStyle = style.shadow_style || "-";
  const spacingDensity = style.spacing_density || "-";
  const buttonStyle = style.button_style || "-";
  const cardStyle = style.card_style || "-";
  const containerHint = style.container_hint || "-";

  styleBox.innerHTML = `
    <div class="space-y-4">
      <div class="grid gap-3 sm:grid-cols-3">
        <div class="rounded-2xl border border-slate-200 bg-white p-4">
          <p class="text-xs font-semibold uppercase tracking-wide text-slate-500">Primary</p>
          <div class="mt-3 flex items-center gap-3">
            <span class="inline-block h-8 w-8 rounded-xl border border-slate-200" style="background:${escapeAttribute(primaryColor)};"></span>
            <span class="text-xs font-medium text-slate-700">${escapeHtml(primaryColor)}</span>
          </div>
        </div>
        <div class="rounded-2xl border border-slate-200 bg-white p-4">
          <p class="text-xs font-semibold uppercase tracking-wide text-slate-500">Background</p>
          <div class="mt-3 flex items-center gap-3">
            <span class="inline-block h-8 w-8 rounded-xl border border-slate-200" style="background:${escapeAttribute(backgroundColor)};"></span>
            <span class="text-xs font-medium text-slate-700">${escapeHtml(backgroundColor)}</span>
          </div>
        </div>
        <div class="rounded-2xl border border-slate-200 bg-white p-4">
          <p class="text-xs font-semibold uppercase tracking-wide text-slate-500">Text</p>
          <div class="mt-3 flex items-center gap-3">
            <span class="inline-block h-8 w-8 rounded-xl border border-slate-200" style="background:${escapeAttribute(textColor)};"></span>
            <span class="text-xs font-medium text-slate-700">${escapeHtml(textColor)}</span>
          </div>
        </div>
      </div>
      <div class="grid gap-3 sm:grid-cols-2">
        ${buildMetaChip("Tone", pageTone)}
        ${buildMetaChip("Radius", radiusStyle)}
        ${buildMetaChip("Shadow", shadowStyle)}
        ${buildMetaChip("Spacing", spacingDensity)}
        ${buildMetaChip("Button", buttonStyle)}
        ${buildMetaChip("Card", cardStyle)}
        ${buildMetaChip("Container", containerHint, true)}
      </div>
    </div>
  `;
}

function buildMetaChip(label, value, full = false) {
  return `
    <div class="${full ? "sm:col-span-2 " : ""}rounded-2xl border border-slate-200 bg-slate-50 p-4">
      <p class="text-xs font-semibold uppercase tracking-wide text-slate-500">${escapeHtml(label)}</p>
      <p class="mt-2 text-sm font-semibold text-slate-900">${escapeHtml(value)}</p>
    </div>
  `;
}

function updateAnalysisMeta(data) {
  const metaBox = document.querySelector("[data-analysis-meta]");
  if (!metaBox) return;

  const totalSections = data.total_sections ?? 0;
  const finalUrl = data.final_url || "-";
  metaBox.textContent = `총 ${totalSections}개 섹션 · 최종 URL: ${finalUrl}`;
}

// ---------------------------------------------------------------------------
// 생성 버튼: 레이아웃 추출(기본) + 커스텀 생성(폴백)
// ---------------------------------------------------------------------------

function bindGenerateButton() {
  const button = document.querySelector("[data-generate-button]");
  if (!button) return;

  button.addEventListener("click", async () => {
    if (!currentPageData || !currentAnalysisData) {
      alert("아직 분석 결과가 준비되지 않았어.");
      return;
    }

    // 레이아웃 파일이 있으면 바로 적용
    if (currentAnalysisData.layout_file_url) {
      applyLayoutPreview(
        currentAnalysisData.layout_file_url,
        currentAnalysisData.layout_file_name
      );
      return;
    }

    // 폴백: 섹션 기반 커스텀 생성
    const selectedSections = getSelectedSections(currentAnalysisData.sections || []);
    if (!selectedSections.length) {
      alert("최소 1개 이상의 섹션을 선택해줘.");
      return;
    }

    await generateHtmlFallback({
      url: currentPageData.url,
      pageTitle: currentAnalysisData.page_title || currentPageData.pageTitle || "Generated Page",
      sections: selectedSections,
      styleProfile: currentAnalysisData.style || {},
    });
  });
}

function getSelectedSections(allSections) {
  const checkedValues = Array.from(
    document.querySelectorAll("[data-section-checkbox]:checked")
  ).map((input) => Number(input.value));

  return allSections.filter((section) => checkedValues.includes(Number(section.index)));
}

// ---------------------------------------------------------------------------
// 폴백: 섹션 기반 커스텀 HTML 생성 (/api/generate)
// ---------------------------------------------------------------------------

async function generateHtmlFallback(payload) {
  const button = document.querySelector("[data-generate-button]");
  const originalText = button ? button.textContent : "";

  setGeneratedStatus("생성 중...");
  setGenerateButtonState(true, "HTML 생성 중...");

  try {
    const response = await fetch("/api/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        url: payload.url,
        page_title: payload.pageTitle,
        sections: payload.sections,
        style_profile: payload.styleProfile,
      }),
    });

    const result = await response.json();

    if (!response.ok || !result.ok) {
      const errorMessage =
        result?.detail || result?.message || "HTML 생성 요청에 실패했어.";
      throw new Error(errorMessage);
    }

    const data = result.data || {};
    renderGeneratedResult(data);
  } catch (error) {
    console.error(error);
    setGeneratedStatus(`생성 실패: ${error.message || "알 수 없는 오류"}`, true);
  } finally {
    setGenerateButtonState(false, originalText || "HTML 생성하기");
  }
}

function renderGeneratedResult(data) {
  const codeBlock = document.querySelector("[data-generated-code]");
  if (codeBlock) {
    codeBlock.textContent = data.generated_html || "<!-- 생성 결과 없음 -->";
  }

  const linkBox = document.querySelector("[data-generated-link]");
  if (linkBox) {
    if (data.file_url) {
      linkBox.innerHTML = `
        <a
          href="${escapeAttribute(data.file_url)}"
          target="_blank"
          rel="noopener noreferrer"
          class="inline-flex items-center justify-center rounded-2xl border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-700 transition hover:bg-slate-50"
        >
          생성된 HTML 열기
        </a>
        <p class="mt-2 text-xs text-slate-500">${escapeHtml(data.file_name || "")}</p>
      `;
    } else {
      linkBox.innerHTML = "";
    }
  }

  const previewIframe = document.querySelector("[data-generated-preview]");
  if (previewIframe && data.generated_html) {
    previewIframe.srcdoc = data.generated_html;
  }

  const selectedCount = Array.from(
    document.querySelectorAll("[data-section-checkbox]:checked")
  ).length;

  setGeneratedStatus(`생성 완료 · 선택 섹션 ${selectedCount}개`);
}

// ---------------------------------------------------------------------------
// UI 유틸
// ---------------------------------------------------------------------------

function setGeneratedStatus(message, isError = false) {
  const statusBox = document.querySelector("[data-generated-status]");
  if (!statusBox) return;

  statusBox.textContent = message;
  statusBox.className = isError
    ? "mt-1 text-sm text-rose-600"
    : "mt-1 text-sm text-slate-500";
}

function setGenerateButtonState(disabled, label) {
  const button = document.querySelector("[data-generate-button]");
  if (!button) return;

  button.disabled = disabled;
  button.classList.toggle("opacity-60", disabled);
  button.classList.toggle("cursor-not-allowed", disabled);

  if (label) {
    button.textContent = label;
  } else if (!disabled) {
    button.textContent = "HTML 생성하기";
  }
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;")
    .replaceAll("`", "&#96;")
    .replaceAll("${", "&#36;{");
}

function escapeAttribute(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll('"', "&quot;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll("`", "&#96;")
    .replaceAll("${", "&#36;{");
}

function escapeForCode(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
}
