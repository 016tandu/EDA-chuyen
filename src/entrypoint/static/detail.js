(async () => {
  const el = id => document.getElementById(id);
  const id = location.pathname.split("/").pop();
  try {
    const response = await fetch("/api/v1/demo/transactions/" + encodeURIComponent(id), {cache:"no-store"});
    if (!response.ok) throw new Error();
    const record = await response.json(), result = record.result;
    el("title").textContent = "Giao dịch #" + id;
    document.title = el("title").textContent + " · Payment Shield";
    const outcomes = {APPROVE:"Duyệt giao dịch",STEP_UP_2FA:"Yêu cầu OTP",BLOCK:"Chặn bởi mô hình",RULE_BLOCK:"Chặn bởi luật"};
    el("outcome").textContent = outcomes[result.decision || record.status];
    el("metadata").textContent = record.created_at + " · " + record.input.transaction_amt + " USD · " + record.status;
    el("route").textContent = [result.layer_reached || result.layer,result.error_code,...(result.reason_codes || []),
      result.latency_ms != null ? result.latency_ms + " ms" : null].filter(Boolean).join(" · ");
    if (result.fraud_probability != null) {
      const pct = value => (value*100).toLocaleString("vi-VN",{maximumFractionDigits:5})+"%";
      const t = result.decision_thresholds;
      el("policy").textContent = "Điểm " + pct(result.fraud_probability) + " · Duyệt dưới " + pct(t.t_approve) +
        " · Chặn từ " + pct(t.t_block) + " · Tập Conformal {" + result.conformal_set.join(", ") + "}";
    }
    if (record.source_transaction_id) el("source").textContent = "Bản ghi gốc #" + record.source_transaction_id +
      (record.original_label != null ? " · nhãn gốc " + record.original_label : "") +
      (record.input_unchanged === false ? " · đầu vào đã chỉnh sửa" : "");
    renderTransactionExplanation(el("story"),result,record.explanation_inputs);
    const analysis = record.model_analysis;
    el("record").hidden = false;
    const graph = createGraphPanel(el("decision-graph"));
    graph.update(analysis?.tree_trace,analysis?.feature_effects, analysis?.tree_trace ? "Đang vẽ cây…" :
      (result.layer === "LAYER_2_RULE" ? "Giao dịch dừng ở tầng luật trước khi mô hình chạy." : "Hồ sơ này không có đường truy vết cây."));
    el("analysis").hidden = el("inputs").hidden = !analysis;
    if (analysis) {
      renderModelAnalysis(el("analysis"),analysis,result.fraud_probability,result);
      const sources = {ieee_row:"Bản ghi gốc", form:"Biểu mẫu", derived:"Tính lại", missing:"Thiếu", estimated:"Ước lượng", default:"Mặc định"};
      for (const item of analysis.feature_effects) {
        const row = el("values").insertRow();
        for (const value of [item.feature,item.value ?? "Thiếu", sources[item.source] || item.source,item.status]) row.insertCell().textContent = value;
      }
    }
    el("loading").hidden = true;
    el("record").hidden = false;
    if (["#analysis","#decision-graph"].includes(location.hash) && analysis) el("decision-graph").scrollIntoView();
  } catch { el("loading").textContent = "Không thể tải hồ sơ giao dịch trong phiên này."; }
})();
