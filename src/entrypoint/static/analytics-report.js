(async () => {
  const view = location.pathname.split("/").at(-1);
  const titles = {risk:"Phân tích rủi ro",devices:"Rủi ro theo loại thiết bị",otp:"Xác thực OTP",
    model:"Hiệu quả mô hình",policy:"Thử chính sách quyết định",explanations:"Đóng góp đặc trưng",health:"Tình trạng hệ thống"};
  const fmt = new Intl.NumberFormat("vi-VN",{maximumFractionDigits:5});
  const actions = {APPROVE:"Duyệt",STEP_UP_2FA:"OTP",BLOCK:"Chặn bởi mô hình",RULE_BLOCK:"Chặn bởi luật"};
  const scope = document.getElementById("scope"), root = d3.select("#report");
  document.title = document.getElementById("heading").textContent = titles[view];
  async function get(path) {
    const res = await fetch("/api/v1/"+path,{cache:"no-store"});
    if (!res.ok) throw Error("Không tải được dữ liệu (HTTP "+res.status+").");
    return res.json();
  }
  function section(title) {
    const panel = root.append("section").attr("class","surface");
    panel.append("h2").text(title); return panel;
  }
  function table(panel, headers, data) {
    if (!data.length) { panel.append("p").text("Chưa có giao dịch trong kho dữ liệu."); return; }
    const table = panel.append("div").attr("class","tablewrap").append("table");
    table.append("thead").append("tr").selectAll("th").data(headers).join("th").text(v=>v);
    table.append("tbody").selectAll("tr").data(data).join("tr").selectAll("td").data(row=>row)
      .join("td").text(value=>typeof value==="number" ? fmt.format(value) : value);
  }
  function bars(panel, data) {
    const max = d3.max(data,d=>d[1]) || 1;
    const lines = panel.selectAll(".report-bar").data(data).join("div").attr("class","report-bar");
    lines.selectAll("*").remove();
    lines.append("span").text(d=>d[0]);
    lines.append("i").style("width",d=>100*d[1]/max+"%");
    lines.append("b").text(d=>fmt.format(d[1]));
  }
  try {
    if (view==="risk" || view==="devices") {
      const data = await get("analytics/risk");
      scope.textContent = "Giao dịch đã lưu · tất cả các nguồn và lô";
      if (view==="devices") {
        table(section("Quyết định theo loại thiết bị"),["Loại thiết bị","Quyết định","Giao dịch"],
          data.devices.map(d=>[d.device || "Thiếu dữ liệu",actions[d.decision],d.count]));
        scope.textContent += " · Thiết bị được nhóm theo loại do nguồn giao dịch cung cấp.";
      } else {
        const bands = ["Dưới 100","100 đến dưới 500","500 đến dưới 1.000","1.000 đến dưới 5.000","Từ 5.000"];
        table(section("Quyết định theo giá trị"),["Khoảng USD","Quyết định","Giao dịch"],
          data.amounts.map(d=>[bands[d.band],actions[d.decision],d.count]));
        const top = section("Giao dịch có điểm cao nhất");
        for (const row of data.highest) top.append("p").append("a").attr("href","/transactions/"+row.transaction_id)
          .text("#"+row.transaction_id+" · "+fmt.format(100*row.score)+"% · "+actions[row.decision]);
        if (!data.highest.length) top.append("p").text("Chưa có giao dịch được chấm.");
      }
    } else if (view==="otp") {
      const d = await get("analytics/authentication");
      scope.textContent = "Các giao dịch có quyết định ban đầu là OTP trong kho hồ sơ.";
      bars(section("Tiến trình xác thực"),[["Yêu cầu OTP",d.requested],["Đã nhập ít nhất một lần",d.submitted],["Đã xác thực",d.verified]]);
      table(section("Trạng thái"),["Chỉ số","Số lượng"],[["Giao dịch đang chờ",d.pending],["Tổng lượt nhập sai",d.wrong_attempts]]);
    } else if (view==="model") {
      const [{baseline:b,conformal:c},poc] = await Promise.all([get("demo/evaluation"),get("analytics/experiments")]);
      scope.textContent = "Báo cáo offline · "+fmt.format(b.total_transactions)+" giao dịch OOT có nhãn IEEE-CIS.";
      table(section("Baseline và các mô hình PoC"),["Mô hình","ROC-AUC","PR-AUC / AP","Brier"],[
        ["Baseline LightGBM",b.roc_auc,b.pr_auc,b.brier_score],
        ...Object.entries(poc.models).map(([key,v])=>[key,v.roc_auc,v.average_precision,v.brier_score])]);
      const m = b.confusion_matrix;
      table(section("Ma trận nhầm lẫn · ngưỡng "+b.threshold),["Nhãn thực","Dự đoán hợp lệ","Dự đoán gian lận"],
        [["Hợp lệ",m.TN,m.FP],["Gian lận",m.FN,m.TP]]);
      table(section("Coverage Mondrian"),["Lớp","Mục tiêu","Quan sát OOT"],[
        ["Hợp lệ",c.calibration.nominal_coverage_legit,c.calibration.empirical_coverage_legit],
        ["Gian lận",c.calibration.nominal_coverage_fraud,c.calibration.empirical_coverage_fraud]]);
    } else if (view==="explanations" || view==="policy") {
      const d = await get("analytics/sandbox-experiment");
      scope.textContent = d.cases.length+" mẫu sandbox có nhãn, cân bằng theo quyết định gốc. Kết quả chỉ mô tả tập mẫu này.";
      if (view==="explanations") {
        bars(section("Trung bình |SHAP| · log-odds · 20 đặc trưng đứng đầu"),d.importance.map(f=>[f.name,f.mean_abs_shap]));
      } else {
        const panel = section("Ngưỡng giả định trên điểm đã chấm");
        const controls = [["Duyệt dưới",d.thresholds.t_approve],["Chặn từ",d.thresholds.t_block]].map(([name,value])=>{
          const label = panel.append("label").text(name+" ");
          const out = label.append("output");
          const slider = label.append("input").attr("type","range").attr("min",0).attr("max",1).attr("step",.001).property("value",value);
          return {out,slider,value};
        });
        const reset = panel.append("button").text("Khôi phục ngưỡng gốc");
        const result = section("Phân luồng theo ngưỡng thử");
        const chart = result.append("div"), note = result.append("p");
        function update() {
          const [a,b] = controls.map(c=>{const v=+c.slider.property("value");c.out.text(fmt.format(v));return v;});
          chart.selectAll("*").remove();
          if (a>=b) { note.text("Ngưỡng duyệt phải thấp hơn ngưỡng chặn.");return; }
          const decisions = d.cases.map(c=>({...c,action:c.score<a?"APPROVE":c.score>=b?"BLOCK":"STEP_UP_2FA"}));
          bars(chart,Object.entries(actions).filter(([k])=>k!=="RULE_BLOCK")
            .map(([k,label])=>[label,decisions.filter(c=>c.action===k).length]));
          note.text("Gian lận được duyệt: "+decisions.filter(c=>c.label===1 && c.action==="APPROVE").length+
            " · Giao dịch hợp lệ bị chặn: "+decisions.filter(c=>c.label===0 && c.action==="BLOCK").length+
            " · Chi phí giả định theo ma trận của nghiên cứu: "+fmt.format(d3.sum(decisions,c=>c.costs[c.action]))+
            " USD (giả định OTP chặn được gian lận). Thay đổi chỉ áp dụng trong phép thử.");
        }
        controls.forEach(c=>c.slider.on("input",update));
        reset.on("click",()=>{controls.forEach(c=>c.slider.property("value",c.value));update();}); update();
      }
    } else {
      const [h,db,stats] = await Promise.all([get("health"),get("analytics/storage"),get("telemetry/stats")]);
      scope.textContent = "Trạng thái tại thời điểm mở trang · độ trễ tính trên các yêu cầu trong phiên backend.";
      table(section("Dịch vụ"),["Thành phần","Trạng thái"],[["Mô hình",h.model_loaded?"Đã nạp":"Chưa nạp"],
        ["Hiệu chuẩn",h.conformal_calibrated?"Đã nạp":"Chưa nạp"],["Kho dữ liệu",db.database],
        ["Hồ sơ đã lưu",db.saved],["Uptime (giây)",h.uptime_seconds],["Bộ nhớ đệm",h.cache_entries]]);
      if (stats.total_transactions) table(section("Độ trễ xử lý"),["Phân vị","Mili giây"],
        Object.entries(stats.latency_benchmarks).map(([k,v])=>[k,v]));
      table(section("Chất lượng đầu vào · tối đa 100 hồ sơ được chấm gần nhất"),["Nguồn","Hồ sơ","Số giá trị thiếu","Tỷ lệ thiếu"],
        Object.entries(db.recent_quality).map(([source,v])=>[source,v.records,v.missing,fmt.format(100*v.missing/v.fields)+"%"]));
    }
  } catch (error) { scope.textContent = error.message; }
})();
