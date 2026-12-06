(async () => {
  const el = id => document.getElementById(id);
  const id = location.pathname.split("/").pop();
  try {
    const returnPath = sessionStorage.getItem("transaction-return");
    if (returnPath && /^\/analytics(?:\/transactions)?(?:\?|$)/.test(returnPath)) {
      document.querySelector(".back-link").href = returnPath;
      document.querySelector(".back-link").textContent = returnPath.startsWith("/analytics/transactions")
        ? "← Danh sách đã lọc" : "← Tổng quan đã lọc";
    }
  } catch {}
  try {
    const response = await fetch("/api/v1/demo/transactions/" + encodeURIComponent(id), {cache:"no-store"});
    if (!response.ok) throw new Error();
    const record = await response.json(), result = record.result;
    const sourceNames = {sandbox:"Sandbox IEEE-CIS",manual:"Mô phỏng thủ công",checkout:"Trang thanh toán"};
    const timestamp = new Date(record.created_at);
    el("detail-context").textContent = (sourceNames[record.source] || "Hồ sơ giao dịch")+" · "+
      (Number.isNaN(timestamp.valueOf()) ? record.created_at : timestamp.toLocaleString("vi-VN"))+
      (record.source_transaction_id ? " · Nguồn #"+record.source_transaction_id : "");
    el("reference").textContent = "#" + id;
    document.title = "Giao dịch #" + id + " · Payment Shield";
    const outcomes = {APPROVE:"Duyệt giao dịch",STEP_UP_2FA:"Yêu cầu OTP",BLOCK:"Chặn bởi mô hình",RULE_BLOCK:"Chặn bởi luật"};
    const decision = result.decision || record.status;
    const statusLabels = {...outcomes,PENDING_OTP:"Chờ xác thực OTP",AUTHORIZED:"Đã xác thực"};
    el("summary-amount").textContent = new Intl.NumberFormat("vi-VN",{style:"currency",currency:"USD"}).format(record.input.transaction_amt);
    el("summary-score").textContent = result.fraud_probability == null ? "Chưa chấm" :
      (result.fraud_probability*100).toLocaleString("vi-VN",{maximumFractionDigits:3})+"%";
    el("summary-decision").textContent = outcomes[decision] || decision;
    el("summary-decision").className = decision;
    el("summary-status").textContent = statusLabels[record.status] || record.status;
    el("outcome").textContent = outcomes[result.decision || record.status];
    el("metadata").textContent = record.created_at + " · " + record.input.transaction_amt + " USD · " + record.status;
    const stages = {validated:"Đã kiểm tra đầu vào", rules:"Kiểm tra luật",cache:"Tra bộ nhớ đệm",
      model:"Bắt đầu chấm LightGBM",decision:"Ghi quyết định",rule_block:"Chặn tại tầng luật",
      model_scored:"Đã có điểm LightGBM",policy_evaluated:"Đã áp dụng chính sách"};
    const events = [...(record.timeline || []), ...(record.otp_attempts || []).map(item =>
      ({at:item.at, stage:item.verified ? "Xác thực OTP thành công" : "Nhập sai OTP"}))];
    for (const item of events) {
      const entry = document.createElement("li");
      entry.textContent = item.at + " · " + (stages[item.stage] || item.stage);
      el("timeline").append(entry);
    }
    if (!events.length) el("timeline").textContent = "Nguồn này chưa ghi thời điểm từng bước.";
    if (record.versions) el("versions").textContent = "SHA-256 mô hình: "+record.versions.model+
      " · Chính sách: "+record.versions.policy;
    el("route").textContent = [result.layer_reached || result.layer,result.error_code,...(result.reason_codes || []),
      result.latency_ms != null ? result.latency_ms + " ms" : null].filter(Boolean).join(" · ");
    if (result.fraud_probability != null) {
      const pct = value => (value*100).toLocaleString("vi-VN",{maximumFractionDigits:5})+"%";
      const t = result.decision_thresholds;
      el("policy").textContent = "Điểm " + pct(result.fraud_probability) + " · Duyệt dưới " + pct(t.t_approve) +
        " · Chặn từ " + pct(t.t_block) + " · Tập Conformal {" + result.conformal_set.join(", ") + "}";
      const band = result.decision === "APPROVE" ? "dưới ngưỡng duyệt "+pct(t.t_approve) :
        result.decision === "BLOCK" ? "đạt ngưỡng chặn "+pct(t.t_block) :
        "trong vùng xác thực từ "+pct(t.t_approve)+" đến dưới "+pct(t.t_block);
      el("outcome").textContent += " · Điểm "+pct(result.fraud_probability)+", "+band+".";
      if (record.calibration) el("policy").textContent += " · Alpha hợp lệ "+record.calibration.alpha_legit+
        ", alpha gian lận "+record.calibration.alpha_fraud+".";
    }
    if (record.source_transaction_id) el("source").textContent = "Bản ghi gốc #" + record.source_transaction_id +
      (record.original_label != null ? " · nhãn gốc " + record.original_label : "") +
      (record.input_unchanged === false ? " · đầu vào đã chỉnh sửa" : "")+
      (record.source_seconds != null ? " · thời gian gốc IEEE-CIS: "+record.source_seconds+" giây từ mốc dữ liệu" : "");
    renderTransactionExplanation(el("story"),result,record.explanation_inputs);
    const analysis = record.model_analysis;
    if (analysis?.tree_trace && !analysis.tree_trace.topology?.nodes) {
      try {
        const response = await fetch("/api/v1/demo/transactions/"+id+"/trees/0");
        if (response.ok) analysis.tree_trace = await response.json();
      } catch {}
    }
    el("analysis-panel").hidden = !analysis;
    if (analysis) {
      const factors = analysis.feature_effects.filter(item=>item.effect !== 0).slice(0,3);
      el("factor-panel").hidden = !factors.length;
      for (const item of factors) {
        const row = document.createElement("div");
        row.className = "factor-row";
        const name = document.createElement("span");
        name.textContent = featureLabel(item.feature);
        const input = document.createElement("small");
        input.textContent = item.feature+" · "+(item.value == null ? "giá trị thiếu" : "giá trị "+item.value);
        const effect = document.createElement("strong");
        effect.className = item.effect > 0 ? "risk-up" : "risk-down";
        effect.textContent = (item.effect>0?"+":"")+item.effect.toLocaleString("vi-VN",{maximumFractionDigits:4});
        name.append(input);
        row.append(name,effect);
        el("decision-factors").append(row);
      }
    } else {
      el("outcome").textContent = result.message || "Giao dịch dừng tại tầng luật trước khi chấm điểm.";
      el("decision-graph").hidden = true;
      el("policy").textContent = "Xem chi tiết phân luồng để đối chiếu lý do chặn.";
      document.querySelector(".decision-jump").hidden = true;
    }
    el("record").hidden = false;
    const graph = createGraphPanel(el("decision-graph"));
    graph.update(analysis?.tree_trace,analysis?.feature_effects, analysis?.tree_trace ? "Đang vẽ cây…" :
      (result.layer === "LAYER_2_RULE" ? "Giao dịch dừng ở tầng luật trước khi mô hình chạy." : "Hồ sơ này không có đường truy vết cây."));
    if (analysis?.leaf_indices?.length) {
      const choice = el("tree-choice");
      el("tree-choice-label").hidden = false;
      analysis.leaf_indices.forEach((_,i)=>choice.add(new Option(String(i+1),String(i))));
      choice.onchange = async () => {
        const index = choice.value;
        graph.update(null,null,"Đang tải cây " + (Number(index)+1) + "…");
        try {
          const res = await fetch("/api/v1/demo/transactions/"+id+"/trees/"+index);
          if (!res.ok) throw Error();
          const tree = await res.json();
          if (index === choice.value) graph.update(tree,analysis.feature_effects);
        } catch {
          if (index === choice.value) graph.update(null,null,"Không tải được cây của phiên bản mô hình này.");
        }
      };
    }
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
  } catch { el("loading").textContent = "Không thể tải hồ sơ giao dịch."; }
})();
