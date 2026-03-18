document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("capture-form");
  const urlInput = document.getElementById("target-url");

  if (!form || !urlInput) return;

  const viewResultBtn = document.getElementById("view-result-btn");
  if (viewResultBtn) {
    viewResultBtn.addEventListener("click", () => {
      const lastResult = sessionStorage.getItem("lastCaptureParams");
      if (lastResult) {
        window.location.href = `/result?${lastResult}`;
      } else {
        alert("아직 캡처된 결과가 없어. URL을 입력하고 분석을 먼저 시작해줘.");
      }
    });
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();

    const rawUrl = urlInput.value.trim();

    if (!rawUrl) {
      alert("URL을 입력해줘.");
      urlInput.focus();
      return;
    }

    try {
      new URL(rawUrl);
    } catch (_error) {
      alert("올바른 URL 형식이 아니야. 예: https://example.com");
      urlInput.focus();
      return;
    }

    const submitButton = form.querySelector('button[type="submit"]');
    const originalButtonText = submitButton ? submitButton.textContent : "";

    if (submitButton) {
      submitButton.disabled = true;
      submitButton.textContent = "캡처 중...";
    }

    try {
      const response = await fetch("/api/capture", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          url: rawUrl,
        }),
      });

      const result = await response.json();

      if (!response.ok || !result.ok) {
        const errorMessage =
          result?.detail || result?.message || "캡처 요청에 실패했어.";
        throw new Error(errorMessage);
      }

      const data = result.data || {};

      const params = new URLSearchParams({
        url: rawUrl,
        screenshot_url: data.screenshot_url || "",
        page_title: data.page_title || "",
        file_name: data.file_name || "",
        width: String(data.width || ""),
        height: String(data.height || ""),
      });

      sessionStorage.setItem("lastCaptureParams", params.toString());
      window.location.href = `/result?${params.toString()}`;
    } catch (error) {
      console.error(error);
      alert(error.message || "요청 중 오류가 발생했어.");
    } finally {
      if (submitButton) {
        submitButton.disabled = false;
        submitButton.textContent = originalButtonText || "분석 시작";
      }
    }
  });
});