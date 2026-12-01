/* Tách luồng giao diện; dữ liệu APK luôn được ghi bằng textContent. */
(() => {
  const el = (id) => document.getElementById(id);
  let mode = "simulation", stage = "launch", pending = false, staticResult = null;
  let simulationResult = null, featureFilter = "ALL";
  const names = ["Hiển thị đè: quyền khai báo", "Nhận SMS", "Đọc SMS", "Gửi SMS", "Yêu cầu cài gói", "Đọc danh bạ", "Thu âm", "Máy ảnh", "Xem tác vụ", "Thay đổi cài đặt", "Internet", "Đọc bộ nhớ ngoài", "Trạng thái điện thoại", "Nhận sự kiện khởi động", "Giữ thiết bị thức", "Service Trợ năng", "Service đọc thông báo", "Cấu hình đọc cửa sổ", "Số service explicit exported", "Cleartext explicit", "Tham chiếu đọc cửa sổ", "Tham chiếu thao tác toàn cục", "Tham chiếu SmsManager", "Tham chiếu DexClassLoader", "Tham chiếu HttpURLConnection", "Tham chiếu định danh thiết bị", "Tham chiếu đổi component", "Tham chiếu liệt kê ứng dụng", "Tham chiếu Runtime.exec", "Tham chiếu WebView.loadUrl", "Android tối thiểu (SDK)", "Android mục tiêu (SDK)"];
  function setPending(value) {
    pending = value;
    document.querySelectorAll(".mode-tabs button,.journey button").forEach(b => b.disabled = value);
    el("static-file").disabled = value;
  }
  function setStage(value, scroll = false) {
    stage = value; document.body.dataset.stage = value;
    document.querySelectorAll("[data-stage]").forEach(b => {
      if (b.tagName === "BUTTON") { if(b.dataset.stage === value) b.setAttribute("aria-current", "step"); else b.removeAttribute("aria-current"); }
    });
    el("remediation-screen").hidden = value !== "remediation";
    el("remediation-context").textContent = mode === "simulation" ? "Làm theo các bước xác minh dưới đây. ALLOW / VERIFY / BLOCK chỉ tác động nút mở ví trong trình mô phỏng; điểm AI được kiểm định trên dữ liệu tổng hợp." : "Kết quả kiểm tra APK là bằng chứng tĩnh, chưa phải phân loại malware. Nếu dữ liệu chưa đủ, giữ trạng thái không xác định và nhờ hỗ trợ.";
    if (scroll) { const target = value === "remediation" ? el("remediation-screen") : document.querySelector(".journey"); target.scrollIntoView({behavior: "smooth", block: "start"}); }
  }
  document.querySelectorAll("button[data-stage]").forEach(b => b.addEventListener("click", () => { if(!pending) setStage(b.dataset.stage, true); }));
  function setMode(value) {
    if(pending) return; mode = value;
    document.body.dataset.mode = value;
    el("simulation-layout").hidden = value !== "simulation";
    el("static-layout").hidden = value !== "static";
    ["simulation", "static"].forEach(m => { el("mode-"+m).classList.toggle("active", m===value); el("mode-"+m).setAttribute("aria-pressed", String(m===value)); });
    el("mode-disclosure").textContent = value === "simulation" ? "synthetic_v1 · Điểm AI và SHAP được đánh giá trên dữ liệu tổng hợp. Chỉ chặn trong ví mô phỏng." : "static_v2 · Bằng chứng trích xuất và quy tắc minh bạch. Không có xác suất malware, không cấp kết luận SAFE hoặc mở ví thật.";
    el("wallet-button").disabled = true; el("balance").textContent = "••••••••";
    if(typeof clearResult === "function") clearResult();
    setStage("launch");
  }
  el("mode-simulation").addEventListener("click", () => setMode("simulation"));
  el("mode-static").addEventListener("click", () => setMode("static"));
  window.addEventListener("simulation-start", () => { setPending(true); setStage("scan"); });
  window.addEventListener("simulation-error", () => { setPending(false); setStage("results"); });
  window.addEventListener("simulation-result", e => {
    setPending(false); simulationResult = e.detail.result; setStage("results");
    let node = el("simulation-roundtrip");
    if(!node) { node = document.createElement("p"); node.id="simulation-roundtrip"; node.className="e2e-measure"; el("scan-detail").after(node); }
    node.textContent = "Toàn yêu cầu (trình duyệt): " + e.detail.roundtrip.toFixed(1) + " ms · gồm mạng và API, tách khỏi ONNX.";
    if(!el("simulation-remediation")) { const b=document.createElement("button"); b.id="simulation-remediation"; b.className="secondary remediation-link"; b.textContent="Xem hướng xử lý"; b.addEventListener("click",()=>setStage("remediation",true)); el("action-banner").after(b); }
  });
  document.querySelectorAll(".remediation-link").forEach(b=>b.addEventListener("click",()=>setStage("remediation",true)));
  el("back-results").addEventListener("click",()=>setStage((mode==="static" ? staticResult : simulationResult) ? "results" : "launch",true));
  function text(tag, content, className) { const n=document.createElement(tag); n.textContent=content; if(className)n.className=className; return n; }
  function renderFeatures() {
    el("static-features").replaceChildren();
    if(!staticResult) return;
    staticResult.extraction.features.forEach((f,index)=>{
      if(featureFilter!=="ALL" && f.state!==featureFilter)return;
      const card=document.createElement("article"); card.className="feature";
      const header=document.createElement("header"), title=document.createElement("div");
      title.append(text("h3", names[index]),text("code",f.name));
      header.append(title,text("span", f.state + " · " + (f.value===null ? "chưa biết" : String(f.value)),"state "+f.state.toLowerCase()));
      card.append(header,text("p",f.detail),text("small","Nguồn: "+f.source));
      if(f.evidence.length)card.append(text("small","Bằng chứng: "+f.evidence.join("; ")));
      el("static-features").append(card);
    });
  }
  document.querySelectorAll("[data-feature-filter]").forEach(b=>b.addEventListener("click",()=>{
    featureFilter=b.dataset.featureFilter;
    document.querySelectorAll("[data-feature-filter]").forEach(n=>n.classList.toggle("active",n===b));
    renderFeatures();
  }));
  function staticError(message) {
    staticResult=null; el("static-error").textContent=message; el("static-error").style.display="block";
    el("static-status").className="banner warning"; el("static-status").replaceChildren(text("strong","ANALYSIS_INCOMPLETE · yêu cầu chưa hoàn tất"),text("p","Không kết luận an toàn. "+message));
    el("static-metadata").replaceChildren(); el("static-features").replaceChildren(); el("static-rules").replaceChildren();
    el("static-processing").textContent="Chưa có số đo xử lý"; el("static-roundtrip").textContent="Chưa có kết quả"; el("static-coverage").textContent="";
    setStage("results");
  }
  function renderInspection(data, elapsed) {
    staticResult=data;
    const complete=data.inspection_status==="COMPLETE";
    el("static-status").className="banner "+(complete?"":"warning");
    el("static-status").replaceChildren(text("strong",complete?"Đã đọc đủ 32 trường · CHƯA PHÂN LOẠI":"ANALYSIS_INCOMPLETE · Kết quả chưa xác định"),text("p",complete?"NOT_CLASSIFIED - không có xác suất malware hoặc kết luận ứng dụng an toàn.":"INDETERMINATE - dữ liệu thiếu hoặc không đọc được; không thay UNKNOWN bằng 0."));
    el("static-processing").textContent=data.processing_time_ms.toFixed(1)+" ms · server, gồm tiến trình parser";
    el("static-roundtrip").textContent=elapsed.toFixed(1)+" ms · toàn yêu cầu trình duyệt";
    const meta=data.extraction.metadata;
    el("static-metadata").replaceChildren();
    [["Package", "package_name"],["Tên ứng dụng","application_label"],["Phiên bản", "version_name"],["Version code", "version_code"]].forEach(([label,key])=>{
      const row=document.createElement("div"); row.append(text("dt",label),text("dd",meta[key]?.value ?? "Chưa xác định")); el("static-metadata").append(row);
    });
    const sha=document.createElement("div"); sha.append(text("dt","SHA-256"),text("dd",data.extraction.sha256)); el("static-metadata").append(sha);
    const unknown=data.extraction.features.filter(f=>f.state==="UNKNOWN").length;
    el("static-coverage").textContent=(32-unknown)+"/32 trường đã biết · "+unknown+" UNKNOWN. Quyền được cấp, Trợ năng đang bật và API đã thực thi: đều UNKNOWN.";
    el("static-rules").replaceChildren();
    data.rule_findings.forEach(f=>{ const box=document.createElement("article"); box.className="static-rule "+f.severity.toLowerCase(); box.append(text("strong",f.explanation_type+" · "+f.severity),text("p",f.message)); el("static-rules").append(box); });
    renderFeatures(); setStage("results");
  }
  async function inspect(file) {
    if(!file || pending)return;
    if(!file.name.toLowerCase().endsWith(".apk")){ staticError("Hãy chọn tệp .apk."); return; }
    if(!file.size){ staticError("Tệp APK trống."); return; }
    if(file.size>25*1024*1024){ staticError("Tệp vượt giới hạn 25 MiB."); return; }
    staticResult=null; el("static-error").style.display="none"; el("static-upload-name").textContent=file.name;
    setPending(true); setStage("scan"); const started=performance.now(), form=new FormData(); form.append("file",file);
    try { const response=await fetch("/api/static/inspect",{method:"POST",body:form}); const data=await response.json(); if(!response.ok)throw new Error(typeof data.detail==="string"?data.detail:"Dịch vụ kiểm tra chưa sẵn sàng."); renderInspection(data,performance.now()-started); }
    catch(error){staticError(error.message);} finally{setPending(false);el("static-file").value="";}
  }
  el("static-file").addEventListener("change",e=>inspect(e.target.files[0]));
  el("static-drop").addEventListener("keydown",e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();el("static-file").click();}});
  ["dragover","dragenter"].forEach(t=>el("static-drop").addEventListener(t,e=>{e.preventDefault();el("static-drop").classList.add("drag");}));
  el("static-drop").addEventListener("dragleave",()=>el("static-drop").classList.remove("drag"));
  el("static-drop").addEventListener("drop",e=>{e.preventDefault();el("static-drop").classList.remove("drag");inspect(e.dataTransfer.files[0]);});
  setStage(stage);
})();
