/* ScamGuard Security Lab: khung 6 trang, hộp thoại, lịch sử, báo cáo,
   checklist và cài đặt. Kết quả lấy từ sự kiện của luồng kiểm tra thật
   (simulation-* trong index.html, static-* trong release.js).
   Dữ liệu từ API hoặc APK chỉ được ghi bằng textContent, không dùng innerHTML. */
(() => {
  "use strict";
  const $ = (selector) => document.querySelector(selector);
  const $$ = (selector) => [...document.querySelectorAll(selector)];
  const R = window.SGRelease;
  const body = document.body;
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

  /* ---------- Biểu tượng (chuỗi SVG cố định) ---------- */
  const paths = {
    grid: '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',
    shield: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10Z"/><path d="m9 12 2 2 4-4"/>',
    scan: '<path d="M4 9V5a1 1 0 0 1 1-1h4M20 9V5a1 1 0 0 0-1-1h-4M4 15v4a1 1 0 0 0 1 1h4M20 15v4a1 1 0 0 1-1 1h-4"/><path d="M4 12h16"/>',
    layers: '<rect x="3" y="4" width="18" height="5" rx="1"/><rect x="3" y="11" width="18" height="5" rx="1"/><path d="M5 18h14"/>',
    chart: '<path d="M3 3v18h18"/><path d="m7 15 4-4 3 2 6-7"/>',
    life: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4"/><path d="m5.5 5.5 3.5 3.5m6 6 3.5 3.5m0-13-3.5 3.5m-6 6-3.5 3.5"/>',
    settings: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .34 1.88l.06.06-2 2-.06-.06a1.7 1.7 0 0 0-1.88-.34l-.08.04a1.7 1.7 0 0 0-1 1.57V21h-2.8v-.85a1.7 1.7 0 0 0-1-1.57l-.08-.04a1.7 1.7 0 0 0-1.88.34l-.06.06-2-2 .06-.06A1.7 1.7 0 0 0 7.4 15l-.04-.08a1.7 1.7 0 0 0-1.57-1H5v-2.8h.79a1.7 1.7 0 0 0 1.57-1l.04-.08a1.7 1.7 0 0 0-.34-1.88L7 8.1l2-2 .06.06a1.7 1.7 0 0 0 1.88.34l.08-.04a1.7 1.7 0 0 0 1-1.57V4h2.8v.89a1.7 1.7 0 0 0 1 1.57l.08.04a1.7 1.7 0 0 0 1.88-.34l.06-.06 2 2-.06.06a1.7 1.7 0 0 0-.34 1.88l.04.08a1.7 1.7 0 0 0 1.57 1H21v2.8h-.85a1.7 1.7 0 0 0-1.57 1Z"/>',
    help: '<circle cx="12" cy="12" r="10"/><path d="M9.5 9a2.5 2.5 0 1 1 4.3 1.7C13 11.5 12 12 12 13.5M12 17h.01"/>',
    menu: '<path d="M4 6h16M4 12h16M4 18h16"/>',
    alert: '<path d="m10.3 3.8-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.7-3.2l-8-14a2 2 0 0 0-3.4 0Z"/><path d="M12 9v4m0 4h.01"/>',
    history: '<path d="M3 12a9 9 0 1 0 3-6.7M3 4v5h5"/><path d="M12 7v5l3 2"/>',
    play: '<path d="m8 5 12 7-12 7z"/>',
    chevron: '<path d="m9 18 6-6-6-6"/>',
    download: '<path d="M12 3v12m-4-4 4 4 4-4M4 17v3h16v-3"/>',
    wifi: '<path d="M2 8c6-5 14-5 20 0M5 12c4-3 10-3 14 0M8 16c2-2 6-2 8 0M12 20h.01"/>',
    info: '<circle cx="12" cy="12" r="10"/><path d="M12 11v6M12 7h.01"/>',
    lock: '<rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/>',
  };
  function icon(name, size) {
    return '<svg width="' + size + '" height="' + size + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + (paths[name] || paths.shield) + "</svg>";
  }
  $$("[data-icon]").forEach((node) => {
    node.innerHTML = icon(node.dataset.icon, node.classList.contains("orb") ? 100 : 20);
  });

  /* ---------- Tạo phần tử an toàn ---------- */
  function h(tag, props, ...children) {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(props || {})) {
      if (value === null || value === undefined || value === false) continue;
      if (key === "class") node.className = value;
      else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
      else node.setAttribute(key, value === true ? "" : String(value));
    }
    for (const child of children.flat()) {
      if (child === null || child === undefined || child === false) continue;
      node.append(child instanceof Node ? child : String(child));
    }
    return node;
  }

  /* ---------- Lưu trữ cục bộ ---------- */
  const store = {
    get(key, fallback) {
      try {
        const raw = localStorage.getItem("sg_" + key);
        return raw === null ? fallback : JSON.parse(raw);
      } catch {
        return fallback;
      }
    },
    set(key, value) {
      try {
        localStorage.setItem("sg_" + key, JSON.stringify(value));
      } catch {
        /* Trình duyệt chặn bộ nhớ cục bộ: bỏ qua, demo vẫn chạy. */
      }
    },
  };
  const DEFAULT_PREFS = Object.freeze({ autoReport: false });
  const KINDS = new Set(["SIMULATION", "STATIC"]);
  function cleanPrefs(value) {
    return { autoReport: Boolean(value && value.autoReport === true) };
  }
  function cleanHistory(value) {
    if (!Array.isArray(value)) return [];
    return value
      .filter((item) => item && typeof item === "object" && KINDS.has(item.kind))
      .map((item) => ({
        kind: item.kind,
        app: String(item.app ?? "Không rõ"),
        pkg: String(item.pkg ?? ""),
        outcome: String(item.outcome ?? ""),
        score: Number.isFinite(item.score) ? item.score : null,
        id: String(item.id ?? ""),
        at: String(item.at ?? ""),
      }))
      .slice(0, 30);
  }
  let prefs = cleanPrefs(store.get("prefs", DEFAULT_PREFS));
  let history = cleanHistory(store.get("history", []));

  /* ---------- Thông báo nhanh ---------- */
  let toastTimer = 0;
  function toast(message) {
    const node = $("#toast");
    node.textContent = message;
    node.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => node.classList.remove("show"), 3200);
  }

  /* ---------- Hộp thoại ---------- */
  let lastFocus = null;
  const modalBack = $("#modalback");
  function modal(title, content, buttons) {
    $("#modalTitle").textContent = title;
    $("#modalBody").replaceChildren(...[].concat(content));
    $("#modalActions").replaceChildren(
      ...(buttons || []).map((item) =>
        h("button", {
          class: "btn " + (item.kind || "outline"),
          type: "button",
          onclick: () => {
            closeModal();
            if (item.run) item.run();
          },
        }, item.label),
      ),
    );
    lastFocus = document.activeElement;
    modalBack.classList.add("show");
    ($("#modalActions button") || $("#modalClose")).focus();
  }
  function closeModal() {
    if (!modalBack.classList.contains("show")) return;
    modalBack.classList.remove("show");
    if (lastFocus && document.contains(lastFocus)) lastFocus.focus();
    lastFocus = null;
  }
  $("#modalClose").addEventListener("click", closeModal);
  modalBack.addEventListener("click", (event) => {
    if (event.target === modalBack) closeModal();
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      closeModal();
      closeSidebar();
      return;
    }
    if (event.key !== "Tab" || !modalBack.classList.contains("show")) return;
    const focusable = [...modalBack.querySelectorAll("button,textarea,[href]")].filter(
      (node) => !node.disabled,
    );
    if (!focusable.length) return;
    const first = focusable[0];
    const last = focusable[focusable.length - 1];
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  });

  /* ---------- Menu bên (màn hình hẹp) ---------- */
  function openSidebar() {
    $("#sidebar").classList.add("open");
    $("#sidebar-scrim").hidden = false;
    $("#mobilemenu").setAttribute("aria-expanded", "true");
  }
  function closeSidebar() {
    $("#sidebar").classList.remove("open");
    $("#sidebar-scrim").hidden = true;
    $("#mobilemenu").setAttribute("aria-expanded", "false");
  }
  $("#mobilemenu").addEventListener("click", () =>
    $("#sidebar").classList.contains("open") ? closeSidebar() : openSidebar(),
  );
  $("#sidebar-scrim").addEventListener("click", closeSidebar);

  /* ---------- Điều hướng 6 trang ---------- */
  const PAGES = {
    overview: "Tổng quan",
    scan: "Quét bảo mật",
    apps: "Phân tích ứng dụng",
    report: "Báo cáo & giải thích",
    about: "Giới thiệu dự án",
    guide: "Hướng dẫn xử lý",
    settings: "Cài đặt demo",
  };
  let currentPage = "overview";
  function go(page) {
    if (!PAGES[page] || R.isPending()) return false;
    if (page === "scan" && !R.setMode("simulation")) return false;
    if (page === "apps" && !R.setMode("static")) return false;
    if (page === "guide") R.setStage("remediation");
    else if (R.getStage() === "remediation") {
      R.setStage(R.hasResult() ? "results" : "launch");
    }
    currentPage = page;
    body.dataset.page = page;
    $$(".page").forEach((node) => node.classList.toggle("active", node.id === "page-" + page));
    $$(".nav[data-page]").forEach((node) => {
      const active = node.dataset.page === page;
      node.classList.toggle("active", active);
      if (active) node.setAttribute("aria-current", "page");
      else node.removeAttribute("aria-current");
    });
    $("#crumb").textContent = PAGES[page];
    closeSidebar();
    window.scrollTo({ top: 0, behavior: reduceMotion.matches ? "auto" : "smooth" });
    if (page === "report") renderReport();
    if (page === "guide") renderGuide();
    return true;
  }
  // Chỉ gắn vào nút: <body> cũng có data-page (trang hiện tại) cho CSS.
  $$("button[data-page]").forEach((node) => node.addEventListener("click", () => go(node.dataset.page)));
  $$("button[data-go]").forEach((node) => node.addEventListener("click", () => go(node.dataset.go)));
  $("#mode-simulation").addEventListener("click", () => go("scan"));
  $("#mode-static").addEventListener("click", () => go("apps"));
  $$(".remediation-link").forEach((node) => node.addEventListener("click", () => go("guide")));
  $("#back-results").addEventListener("click", () => go(R.getMode() === "static" ? "apps" : "scan"));
  $("#helpTop").addEventListener("click", () => go("guide"));
  $("#returnScan").addEventListener("click", () => go("scan"));

  /* ---------- Vòng tiến trình theo phản hồi thật ---------- */
  const ring = $("#scanring");
  let ringTimer = 0;
  function setSteps(tone, label) {
    ["#step1", "#step2", "#step3"].forEach((id) => {
      const node = $(id);
      node.className = "tag" + (tone ? " " + tone : "");
      node.textContent = label;
    });
  }
  const scanner = $("#scanner");
  function ringIdle() {
    clearInterval(ringTimer);
    delete scanner.dataset.level;
    ring.classList.remove("busy", "failed");
    ring.style.setProperty("--angle", "0deg");
    $("#percent").textContent = "0%";
    $("#scanStatus").textContent = "CHỜ KIỂM TRA";
    $("#scanTitle").textContent = "Sẵn sàng kiểm tra";
    $("#scanDesc").textContent = "Chọn một kịch bản để gửi tới API. Vòng tiến trình chạy theo phản hồi thật của máy chủ.";
    setSteps("neutral", "Đang chờ");
  }
  function ringBusy() {
    clearInterval(ringTimer);
    const started = performance.now();
    delete scanner.dataset.level;
    ring.classList.remove("failed");
    ring.classList.add("busy");
    ring.style.setProperty("--angle", "0deg");
    $("#percent").textContent = "0.0s";
    $("#scanStatus").textContent = "ĐANG CHỜ API";
    $("#scanTitle").textContent = "Đang kiểm tra trên máy chủ";
    $("#scanDesc").textContent = "Máy chủ trích xuất đặc trưng, chạy ONNX và tính SHAP. Thời gian bên dưới là thời gian chờ thật.";
    setSteps("warn", "Đang xử lý");
    ringTimer = setInterval(() => {
      $("#percent").textContent = ((performance.now() - started) / 1000).toFixed(1) + "s";
    }, 100);
  }
  const RESULT_TITLES = {
    SAFE: "ALLOW · Cho phép mở ví mô phỏng",
    WARNING: "VERIFY · Cần xác minh thêm",
    CRITICAL_BLOCK: "BLOCK · Phát hiện tín hiệu rủi ro cao",
  };
  function ringDone(result, roundtrip) {
    clearInterval(ringTimer);
    ring.classList.remove("busy", "failed");
    ring.style.setProperty("--angle", "360deg");
    $("#percent").textContent = "100%";
    $("#scanStatus").textContent = "HOÀN TẤT · " + roundtrip.toFixed(0) + " ms";
    $("#scanTitle").textContent = RESULT_TITLES[result.threat_level] || "Đã có kết quả";
    $("#scanDesc").textContent = "Kết quả từ mô hình " + result.model_name + " cho " + result.app_name + ". Điểm chỉ phản ánh dữ liệu tổng hợp.";
    // Màu vòng và tiêu đề theo kết luận (BLOCK đỏ, VERIFY cam, ALLOW xanh);
    // nhãn bước chỉ báo đã xử lý xong nên dùng màu trung tính.
    scanner.dataset.level = result.threat_level;
    setSteps("neutral", "Hoàn tất");
  }
  function ringFailed() {
    clearInterval(ringTimer);
    scanner.dataset.level = "FAILED";
    ring.classList.remove("busy");
    ring.classList.add("failed");
    ring.style.setProperty("--angle", "0deg");
    $("#percent").textContent = "!";
    $("#scanStatus").textContent = "CHƯA HOÀN TẤT";
    $("#scanTitle").textContent = "Kiểm tra chưa hoàn tất";
    $("#scanDesc").textContent = ($("#error").textContent || "Dịch vụ chưa trả kết quả.") + " Ví vẫn giữ khóa.";
    setSteps("bad", "Chưa xong");
  }
  function selectedScenario() {
    return $("[data-scenario].selected");
  }
  function updateScanButtons() {
    const selected = selectedScenario();
    $("#rescan").disabled = R.isPending() || !selected || selected.disabled;
    $("#reset-scan").disabled = R.isPending();
  }
  $("#rescan").addEventListener("click", () => {
    const selected = selectedScenario();
    if (selected && !selected.disabled) selected.click();
  });
  $("#reset-scan").addEventListener("click", () => {
    if (!R.resetSimulation()) return;
    $("#balance").textContent = "••••••••";
    $("#wallet-button").disabled = true;
    $("#app-name").textContent = "Chưa chọn ứng dụng";
    $("#app-meta").textContent = "Chọn kịch bản hoặc tải APK bên dưới";
    $("#phone-notice").className = "phone-notice";
    $("#phone-notice").textContent = "Ví đang chờ kiểm tra trước khi mở.";
    $("#error").style.display = "none";
    $("#scan-text").textContent = "Sẵn sàng tiếp nhận ứng dụng";
    $$("[data-scenario]").forEach((node) => node.classList.remove("selected"));
    ringIdle();
    updateScanButtons();
    toast("Đã làm mới màn hình kiểm tra");
  });

  /* ---------- Kết quả gần nhất và lịch sử ---------- */
  let lastSim = null;
  let lastStatic = null;
  let reportKind = "simulation";
  const OUTCOME = {
    SAFE: ["ALLOW · Cho phép", ""],
    WARNING: ["VERIFY · Cần xác minh", "warn"],
    CRITICAL_BLOCK: ["BLOCK · Rủi ro cao", "bad"],
    COMPLETE: ["Đã đọc đủ · chưa phân loại", "neutral"],
    ANALYSIS_INCOMPLETE: ["Chưa xác định", "warn"],
  };
  function addHistory(entry) {
    history = cleanHistory([entry, ...history]);
    store.set("history", history);
    updateCounts();
    if (currentPage === "report") renderHistory();
  }
  function updateCounts() {
    $("#scanCount").textContent = String(history.length).padStart(2, "0");
  }
  function formatTime(iso) {
    const date = new Date(iso);
    return Number.isNaN(date.getTime()) ? "-" : date.toLocaleString("vi-VN");
  }
  function staticName(data, fallback) {
    const meta = data.extraction.metadata || {};
    return meta.application_label?.value || meta.package_name?.value || fallback || "APK không rõ tên";
  }
  window.addEventListener("simulation-start", () => {
    ringBusy();
    updateScanButtons();
  });
  window.addEventListener("simulation-error", () => {
    ringFailed();
    updateScanButtons();
  });
  window.addEventListener("simulation-result", (event) => {
    const { result, roundtrip } = event.detail;
    ringDone(result, roundtrip);
    updateScanButtons();
    lastSim = { result, roundtrip, at: new Date().toISOString() };
    reportKind = "simulation";
    addHistory({
      kind: "SIMULATION",
      app: result.app_name,
      pkg: result.package_name,
      outcome: result.threat_level,
      score: result.risk_score,
      id: result.scan_id,
      at: lastSim.at,
    });
    afterResult();
  });
  window.addEventListener("static-result", (event) => {
    const { data, elapsed, fileName } = event.detail;
    lastStatic = { data, elapsed, fileName, at: new Date().toISOString() };
    reportKind = "static";
    addHistory({
      kind: "STATIC",
      app: staticName(data, fileName),
      pkg: data.extraction.metadata?.package_name?.value || fileName,
      outcome: data.inspection_status,
      score: null,
      id: data.inspection_id,
      at: lastStatic.at,
    });
    afterResult();
  });
  function afterResult() {
    if (currentPage === "report") renderReport();
    if (prefs.autoReport) setTimeout(() => go("report"), 600);
  }

  /* ---------- Trang Báo cáo ---------- */
  function fact(label, value) {
    return h("div", { class: "reportcell" }, h("span", null, label), h("b", null, value));
  }
  function emptyBox(message) {
    return h("div", { class: "empty" }, message);
  }
  function renderReport() {
    $$("[data-report]").forEach((node) => {
      const active = node.dataset.report === reportKind;
      node.classList.toggle("active", active);
      node.setAttribute("aria-pressed", String(active));
    });
    if (reportKind === "static") renderStaticReport();
    else renderSimulationReport();
    renderHistory();
  }
  function setReportButtons(enabled) {
    $("#downloadReport").disabled = !enabled;
    $("#copyReport").disabled = !enabled;
  }
  function renderSimulationReport() {
    $("#report-kind-tag").textContent = "MÔ PHỎNG AI";
    $("#report-kind-tag").className = "tag warn";
    if (!lastSim) {
      $("#signalBars").replaceChildren(emptyBox("Chưa có kết quả mô phỏng. Hãy chạy một kịch bản ở trang “Quét bảo mật”."));
      $("#reportFacts").replaceChildren();
      $("#reportConclusion").textContent = "";
      $("#report-note").textContent = "Sau khi quét, khu vực này hiển thị giá trị SHAP thật của mô hình synthetic_v1.";
      setReportButtons(false);
      return;
    }
    const { result, roundtrip } = lastSim;
    const top = result.explanation.all_attributions.slice(0, 6);
    const maximum = Math.max(...top.map((item) => Math.abs(item.shap_value)), 0.000001);
    $("#signalBars").replaceChildren(
      ...top.map((item) => {
        const positive = item.shap_value >= 0;
        const width = (Math.abs(item.shap_value) / maximum) * 100;
        return h(
          "div",
          { class: "barline" },
          h("strong", null, item.label),
          h("div", { class: "progress" }, h("div", {
            class: "bar",
            style: "width:" + width.toFixed(1) + "%;background:" + (positive ? "#ec5c66" : "#0cae92"),
          })),
          h("strong", { class: positive ? null : "neg" }, (positive ? "+" : "-") + Math.abs(item.shap_value).toFixed(4)),
        );
      }),
    );
    const [outcomeLabel] = OUTCOME[result.threat_level] || [result.threat_level];
    $("#reportFacts").replaceChildren(
      fact("Ứng dụng", result.app_name),
      fact("Gói", result.package_name),
      fact("Điểm mô hình", result.risk_score.toFixed(1) + "/100"),
      fact("Mức đánh giá", outcomeLabel),
      fact("Ví mô phỏng", result.wallet_allowed ? "Được mở (ALLOW)" : "Giữ khóa"),
      fact("Mô hình", result.model_name + " · synthetic_v1"),
      fact("Suy luận ONNX", result.inference_time_ms.toFixed(3) + " ms"),
      fact("Toàn yêu cầu", roundtrip.toFixed(1) + " ms"),
      fact("Giải thích", result.explanation.method + " · " + result.explanation.units),
      fact("Mã lượt quét", result.scan_id.slice(0, 8)),
    );
    $("#reportConclusion").textContent = result.action_recommended;
    $("#report-note").textContent = "Thanh đỏ làm tăng rủi ro, thanh xanh làm giảm rủi ro (6 đặc trưng ảnh hưởng nhất). Mô hình được đánh giá trên dữ liệu tổng hợp, không phải tỷ lệ phát hiện ngoài đời.";
    setReportButtons(true);
  }
  function renderStaticReport() {
    $("#report-kind-tag").textContent = "APK TĨNH";
    $("#report-kind-tag").className = "tag neutral";
    if (!lastStatic) {
      $("#signalBars").replaceChildren(emptyBox("Chưa có kết quả kiểm tra APK. Hãy tải APK ở trang “Phân tích ứng dụng”."));
      $("#reportFacts").replaceChildren();
      $("#reportConclusion").textContent = "";
      $("#report-note").textContent = "Kiểm tra tĩnh chỉ trích xuất bằng chứng và cảnh báo theo quy tắc, không có xác suất malware.";
      setReportButtons(false);
      return;
    }
    const { data, elapsed, fileName } = lastStatic;
    const features = data.extraction.features;
    const counts = { PRESENT: 0, ABSENT: 0, UNKNOWN: 0 };
    features.forEach((item) => {
      if (item.state in counts) counts[item.state] += 1;
    });
    const rows = [
      ["Có (PRESENT)", counts.PRESENT, "#0c4050"],
      ["Không có (ABSENT)", counts.ABSENT, "#9fb4b9"],
      ["Chưa biết (UNKNOWN)", counts.UNKNOWN, "#e0a03a"],
    ];
    $("#signalBars").replaceChildren(
      ...rows.map(([label, value, color]) =>
        h(
          "div",
          { class: "barline" },
          h("strong", null, label),
          h("div", { class: "progress" }, h("div", {
            class: "bar",
            style: "width:" + ((value / Math.max(features.length, 1)) * 100).toFixed(1) + "%;background:" + color,
          })),
          h("strong", null, value + "/" + features.length),
        ),
      ),
      h(
        "div",
        { class: "rule-list" },
        data.rule_findings.map((finding) =>
          h(
            "div",
            { class: "static-rule " + finding.severity.toLowerCase() },
            h("strong", null, finding.explanation_type + " · " + finding.severity),
            h("p", null, finding.message),
          ),
        ),
      ),
    );
    $("#reportFacts").replaceChildren(
      fact("Ứng dụng", staticName(data, fileName)),
      fact("Package", data.extraction.metadata?.package_name?.value || "Chưa xác định"),
      fact("Trạng thái", data.inspection_status),
      fact("Kết luận bảo mật", data.security_verdict),
      fact("Phân loại malware", "Không thực hiện"),
      fact("Mô hình", "Không dùng"),
      fact("Xử lý máy chủ", data.processing_time_ms.toFixed(1) + " ms"),
      fact("Toàn yêu cầu", elapsed.toFixed(1) + " ms"),
      fact("SHA-256", data.extraction.sha256.slice(0, 16) + "…"),
    );
    $("#reportConclusion").textContent = data.scope_note;
    $("#report-note").textContent = "Đây là bằng chứng trích xuất và cảnh báo RULE_BASED, không phải SHAP. UNKNOWN không được thay bằng 0.";
    setReportButtons(true);
  }
  $$("[data-report]").forEach((node) =>
    node.addEventListener("click", () => {
      reportKind = node.dataset.report;
      renderReport();
    }),
  );
  function renderHistory() {
    const box = $("#historyBox");
    if (!history.length) {
      box.replaceChildren(emptyBox("Chưa có lượt quét nào. Hãy chạy kịch bản ở trang “Quét bảo mật” hoặc tải APK ở trang “Phân tích ứng dụng”."));
      return;
    }
    const rows = history.map((item) => {
      const [label, tone] = OUTCOME[item.outcome] || [item.outcome || "-", "neutral"];
      return h(
        "tr",
        null,
        h("td", null, formatTime(item.at)),
        h("td", null, item.kind === "STATIC" ? "APK tĩnh" : "Mô phỏng AI"),
        h("td", null, h("b", null, item.app), h("br"), h("small", { class: "muted" }, item.pkg)),
        h("td", null, item.score === null ? "-" : item.score.toFixed(1) + "/100"),
        h("td", null, h("span", { class: "tag " + tone }, label)),
      );
    });
    box.replaceChildren(
      h(
        "div",
        { class: "tablewrap" },
        h(
          "table",
          { class: "table" },
          h("thead", null, h("tr", null, ["Thời điểm", "Chế độ", "Ứng dụng", "Điểm", "Kết quả"].map((title) => h("th", null, title)))),
          h("tbody", null, rows),
        ),
      ),
    );
  }
  function reportPayload() {
    const exportedAt = new Date().toISOString();
    if (reportKind === "simulation" && lastSim) {
      return {
        product: "ScamGuard Security Lab",
        mode: "SIMULATION",
        exported_at: exportedAt,
        browser_roundtrip_ms: Number(lastSim.roundtrip.toFixed(1)),
        disclaimer: "Điểm do mô hình synthetic_v1 huấn luyện trên dữ liệu tổng hợp; quyết định mở ví chỉ có hiệu lực trong mô phỏng.",
        result: lastSim.result,
      };
    }
    if (reportKind === "static" && lastStatic) {
      return {
        product: "ScamGuard Security Lab",
        mode: "STATIC_INSPECTION",
        exported_at: exportedAt,
        browser_roundtrip_ms: Number(lastStatic.elapsed.toFixed(1)),
        disclaimer: "Bằng chứng tĩnh static_v2; không có phân loại malware hay kết luận an toàn.",
        result: lastStatic.data,
      };
    }
    return null;
  }
  function summaryText() {
    if (reportKind === "simulation" && lastSim) {
      const r = lastSim.result;
      const [label] = OUTCOME[r.threat_level] || [r.threat_level];
      return "ScamGuard · Mô phỏng AI · " + r.app_name + " · Điểm " + r.risk_score.toFixed(1) + "/100 · " + label + " · Mô hình " + r.model_name + " (synthetic_v1, dữ liệu tổng hợp)";
    }
    if (reportKind === "static" && lastStatic) {
      const d = lastStatic.data;
      const unknown = d.extraction.features.filter((item) => item.state === "UNKNOWN").length;
      return "ScamGuard · Kiểm tra APK tĩnh · " + staticName(d, lastStatic.fileName) + " · " + d.inspection_status + " · " + (d.extraction.features.length - unknown) + "/" + d.extraction.features.length + " trường đã biết · Không phân loại malware";
    }
    return "";
  }
  $("#downloadReport").addEventListener("click", () => {
    const payload = reportPayload();
    if (!payload) {
      toast("Chưa có kết quả để xuất.");
      return;
    }
    const id = String(payload.result.scan_id || payload.result.inspection_id || "report").slice(0, 8);
    const url = URL.createObjectURL(new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" }));
    const link = h("a", { href: url, download: "scamguard-report-" + id + ".json" });
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 3000);
    toast("Đã xuất báo cáo JSON");
  });
  $("#copyReport").addEventListener("click", async () => {
    const text = summaryText();
    if (!text) {
      toast("Chưa có kết quả để sao chép.");
      return;
    }
    try {
      await navigator.clipboard.writeText(text);
      toast("Đã sao chép tóm tắt");
    } catch {
      const area = h("textarea", { class: "copybox", rows: 4, readonly: true });
      area.value = text;
      modal("Sao chép thủ công", [h("p", null, "Trình duyệt chặn quyền sao chép. Hãy chọn và sao chép đoạn dưới đây."), area], [{ label: "Đóng" }]);
      area.select();
    }
  });
  $("#clearHistory").addEventListener("click", () =>
    modal("Xóa lịch sử quét?", h("p", null, "Thao tác này chỉ xóa các lượt quét đã lưu trong trình duyệt này."), [
      { label: "Hủy" },
      {
        label: "Xóa lịch sử",
        kind: "danger",
        run: () => {
          history = [];
          store.set("history", history);
          updateCounts();
          renderHistory();
          toast("Đã xóa lịch sử");
        },
      },
    ]),
  );

  /* ---------- Trang Hướng dẫn: checklist ---------- */
  const GUIDES = [
    ["Dừng giao dịch và xác minh", "Tạm ngưng mở ví thật khi nghi có app chiếm quyền."],
    ["Mở Cài đặt > Trợ năng", "Vào danh sách dịch vụ đã cài đặt và tìm ứng dụng không nhận ra."],
    ["Tắt quyền Trợ năng đáng ngờ", "Tắt dịch vụ của ứng dụng khả nghi, chỉ thực hiện với ứng dụng đã xác minh."],
    ["Kiểm tra và gỡ ứng dụng", "Vào Cài đặt > Ứng dụng > Gỡ cài đặt; sau đó cập nhật Play Protect và kiểm tra lại."],
  ];
  let guideChecks = GUIDES.map(() => false);
  function renderGuide() {
    $("#guideItems").replaceChildren(
      ...GUIDES.map(([title, detail], index) => {
        const input = h("input", { type: "checkbox", "data-check": index });
        input.checked = guideChecks[index];
        const label = h(
          "label",
          { class: "guide" + (guideChecks[index] ? " checked" : "") },
          input,
          h("span", null, h("strong", null, index + 1 + ". " + title), h("p", null, detail)),
        );
        input.addEventListener("change", () => {
          guideChecks[index] = input.checked;
          label.classList.toggle("checked", input.checked);
          $("#guideDone").disabled = !guideChecks.every(Boolean);
        });
        return label;
      }),
    );
    $("#guideDone").disabled = !guideChecks.every(Boolean);
  }
  $("#guideReset").addEventListener("click", () => {
    guideChecks = GUIDES.map(() => false);
    renderGuide();
    toast("Đã làm lại checklist");
  });
  $("#guideDone").addEventListener("click", () =>
    modal(
      "Đã hoàn thành checklist",
      h("div", { class: "notice info" }, "Cảm ơn bạn đã đánh dấu các bước. Bản web không xác minh được quyền Trợ năng hoặc ứng dụng thật đã thay đổi. Hãy dùng công cụ bảo mật chính thức để kiểm tra thiết bị."),
      [{ label: "Đóng" }, { label: "Quét demo lại", kind: "dark", run: () => go("scan") }],
    ),
  );

  /* ---------- Trang Cài đặt ---------- */
  function setToggle(node, on) {
    node.classList.toggle("on", on);
    node.setAttribute("aria-pressed", String(on));
  }
  setToggle($("#autoReport"), prefs.autoReport);
  $("#autoReport").addEventListener("click", () =>
    setToggle($("#autoReport"), !$("#autoReport").classList.contains("on")),
  );
  $("#saveSettings").addEventListener("click", () => {
    prefs = cleanPrefs({ autoReport: $("#autoReport").classList.contains("on") });
    store.set("prefs", prefs);
    toast("Đã lưu tùy chọn trong trình duyệt");
  });
  $("#resetData").addEventListener("click", () =>
    modal("Xóa dữ liệu demo?", h("p", null, "Xóa lịch sử quét và khôi phục tùy chọn mặc định tại trình duyệt này. Kết quả đang hiển thị không bị ảnh hưởng."), [
      { label: "Hủy" },
      {
        label: "Xóa dữ liệu",
        kind: "danger",
        run: () => {
          history = [];
          prefs = { ...DEFAULT_PREFS };
          store.set("history", history);
          store.set("prefs", prefs);
          setToggle($("#autoReport"), false);
          updateCounts();
          renderHistory();
          toast("Đã khôi phục dữ liệu demo");
        },
      },
    ]),
  );

  /* ---------- Trang Tổng quan và thông tin hệ thống ---------- */
  function okJson(response) {
    if (!response.ok) throw new Error("HTTP " + response.status);
    return response.json();
  }
  async function loadSystemInfo() {
    $("#stat-scenarios").textContent = String($$("[data-scenario]").length).padStart(2, "0");
    try {
      const [health, schema] = await Promise.all([
        fetch("/api/health").then(okJson),
        fetch("/api/static/schema").then(okJson),
      ]);
      $("#stat-model").textContent = health.active_model;
      $("#stat-model-note").textContent = health.active_model_version + " · " + health.feature_count + " đặc trưng · dữ liệu tổng hợp";
      $("#stat-static").textContent = String(schema.features.length);
      $("#stat-static-note").textContent = schema.schema_id + " · không phân loại malware";
      $("#info-model").textContent = health.active_model + " · " + health.active_model_version;
      $("#info-runtime").textContent = health.runtime;
      $("#about-model").textContent = health.active_model + " · " + health.active_model_version;
      $("#info-static").textContent = schema.schema_id + " · " + schema.features.length + " trường · không phân loại";
      const research = health.model_versions && health.model_versions.real_v2;
      $("#info-real").textContent = research && !research.active ? "Chỉ nghiên cứu · không kích hoạt" : "Không có thông tin";
    } catch {
      ["#stat-model", "#stat-static"].forEach((id) => ($(id).textContent = "-"));
      ["#stat-model-note", "#stat-static-note", "#info-model"].forEach((id) => ($(id).textContent = "Chưa kết nối được API"));
    }
  }
  $("#watchFlow").addEventListener("click", () =>
    modal(
      "Luồng sử dụng ScamGuard AI",
      [
        ["1", "Chọn kịch bản", "Ví dụ một ứng dụng AI giả mạo xin quyền Trợ năng."],
        ["2", "Gửi tới API", "Máy chủ trích xuất 35 đặc trưng, chạy mô hình ONNX và tính SHAP."],
        ["3", "Xem kết quả", "Điểm rủi ro, ALLOW / VERIFY / BLOCK và lý do SHAP. Ví mô phỏng chỉ mở khi ALLOW."],
        ["4", "Xử lý và kiểm tra lại", "Làm checklist ở trang Hướng dẫn, sau đó quét lại."],
      ].map(([step, title, detail]) =>
        h("div", { class: "stepitem" }, h("div", { class: "num" }, step), h("div", null, h("strong", null, title), h("p", null, detail))),
      ),
      [{ label: "Đóng" }, { label: "Bắt đầu trải nghiệm", kind: "dark", run: () => go("scan") }],
    ),
  );
  $("#quickThreat").addEventListener("click", () => {
    if (!go("scan")) return;
    const target = $('[data-scenario="fake_ai_trojan_accessibility"]');
    if (target && !target.disabled) target.click();
    else toast("Hệ thống chưa sẵn sàng. Vui lòng thử lại sau giây lát.");
  });

  /* ---------- Khởi tạo ---------- */
  renderGuide();
  renderReport();
  updateCounts();
  ringIdle();
  updateScanButtons();
  loadSystemInfo();
})();
