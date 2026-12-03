/* All chart values come from the completed inference response. */
function drawTree(panel, trace, features) {
  const byFeature = new Map(features.map(item => [item.feature,item]));
  const path = trace.steps.map(step => "split-" + step.split).concat("leaf-" + trace.leaf_index);
  const selected = new Map(path.map((key,i) => [key,i]));
  const branches = new Map(Object.entries(trace.topology?.branches || {}));
  // Older saved responses contain the observed path only. Mark the other
  // branch as collapsed; its descendants cannot be recovered from that trace.
  if (!trace.topology) trace.steps.forEach((step,i) => {
    const other = "collapsed-" + i;
    branches.set(path[i],step.branch === "left" ? [path[i+1],other] : [other,path[i+1]]);
  });
  const root = d3.hierarchy(trace.topology?.root || path[0],key => branches.get(key));
  d3.tree().size([264,458])(root);
  const figure = panel.append("figure").attr("class","trace-figure");
  figure.append("figcaption").text("Cây quyết định 1 / " + trace.tree_count);
  figure.append("p").text(trace.topology
    ? "Đường xanh là các nhánh giao dịch đã đi qua. Chọn một nút xanh để xem điều kiện."
    : "Hồ sơ lưu đường đi đến lá. Các nhánh xám được thu gọn.");
  const svg = figure.append("svg").attr("class","tree-path").attr("viewBox","0 0 548 306")
    .attr("role","group").attr("aria-label","Cây quyết định. Lá được chọn: " + trace.leaf_index);
  const plot = svg.append("g").attr("transform","translate(26,25)");
  const curve = d3.linkHorizontal().x(d => d.y).y(d => d.x);
  plot.selectAll("path").data(root.links().sort((a,b) => Number(selected.has(a.target.data))-Number(selected.has(b.target.data))))
    .join("path").attr("d",curve).attr("fill","none")
    .attr("stroke",d => selected.has(d.target.data) ? "#00745e" : "#a7b9b4")
    .attr("stroke-width",d => selected.has(d.target.data) ? 3 : 1.15);
  plot.selectAll("circle.branch").data(root.descendants().filter(d => !selected.has(d.data)))
    .join("circle").attr("cx",d => d.y).attr("cy",d => d.x).attr("r",2.1).attr("fill","#8b9e98");
  const stops = plot.selectAll("g.stop").data(root.descendants().filter(d => selected.has(d.data)))
    .join("g").attr("class","stop").attr("transform",d => "translate("+d.y+","+d.x+")")
    .attr("role","button").attr("tabindex",0).attr("aria-label",d => {
      const step = trace.steps[selected.get(d.data)];
      return step ? "Xem nút " + step.split + " · " + step.feature : "Lá " + trace.leaf_index;
    });
  stops.append("circle").attr("r",10).attr("fill","transparent");
  stops.append("circle").attr("class","node").attr("r",4.5);
  const leaf = root.descendants().find(d => d.data === path.at(-1));
  plot.append("text").attr("x",leaf.y+10).attr("y",leaf.x+4).attr("font-size",13).attr("fill","#064d40")
    .text("Lá " + trace.leaf_index);
  const inspector = figure.append("div").attr("class","tree-inspector");
  const nav = inspector.append("div").attr("class","tree-nav");
  const previous = nav.append("button").attr("type","button").text("Nút trước");
  const position = nav.append("strong");
  const next = nav.append("button").attr("type","button").text("Nút tiếp");
  const explanation = inspector.append("p").attr("aria-live","polite");
  let index = 0;
  function inspect(value) {
    index = value;
    const step = trace.steps[index];
    position.text("Bước " + (index+1) + " / " + path.length);
    previous.property("disabled",index === 0);
    next.property("disabled",index === path.length-1);
    stops.attr("aria-pressed",d => d.data === path[index]);
    if (!step) {
      explanation.text("Lá " + trace.leaf_index + " · Giá trị của cây đầu tiên: " + d3.format("+.5f")(trace.leaf_value) + " log-odds.");
      return;
    }
    const valueAtNode = byFeature.get(step.feature);
    explanation.text(step.feature + " " + step.operator + " " + step.threshold + " · Đầu vào: " +
      (valueAtNode?.value ?? "thiếu") + (valueAtNode?.status === "unseen" ? " (chưa gặp)" : "") +
      " · LightGBM chọn nhánh " + (step.branch === "left" ? "trái." : "phải."));
  }
  previous.on("click",() => inspect(index-1));
  next.on("click",() => inspect(index+1));
  stops.on("click",(event,d) => inspect(selected.get(d.data))).on("keydown",(event,d) => {
    if (event.key === "Enter" || event.key === " ") { event.preventDefault(); inspect(selected.get(d.data)); }
  });
  inspect(0);
}
function drawPolicy(panel, result) {
  const t = result.decision_thresholds;
  const score = result.fraud_probability;
  if (!t || score == null) return;
  const pct = n => (100*n).toLocaleString("vi-VN",{maximumFractionDigits:3}) + "%";
  const actions = {APPROVE:"Duyệt",STEP_UP_2FA:"OTP",BLOCK:"Chặn"};
  const figure = panel.append("figure").attr("class","policy-figure");
  figure.append("figcaption").text("Quyết định của toàn mô hình");
  const bands = [[0,t.t_approve,"Duyệt","#1b7860"],[t.t_approve,t.t_block,"OTP","#a07731"],[t.t_block,1,"Chặn","#b9543e"]];
  const x = d3.scaleLinear([0,1],[8,332]);
  const svg = figure.append("svg").attr("viewBox","0 0 340 45").attr("role","img")
    .attr("aria-label","Điểm " + pct(score) + " · " + actions[result.decision]);
  svg.selectAll("rect").data(bands).join("rect").attr("x",d => x(d[0])).attr("y",24)
    .attr("width",d => x(d[1])-x(d[0])).attr("height",9).attr("fill",d => d[3]);
  svg.append("path").attr("d","M-5,0 L5,0 L0,7 Z").attr("transform","translate("+x(score)+",16)").attr("fill","#172e35");
  svg.append("text").attr("x",Math.max(5,Math.min(x(score),335))).attr("y",11)
    .attr("text-anchor",score < .14 ? "start" : score > .85 ? "end" : "middle").text(pct(score));
  figure.append("p").text(actions[result.decision] + " · Duyệt dưới " + pct(t.t_approve) +
    ". Chặn từ " + pct(t.t_block) + ". Các điểm ở giữa yêu cầu OTP.");
}
function renderDecisionCharts(target, analysis, result) {
  const panel = d3.select(target).append("section").attr("class", "decision-charts");
  const features = analysis.feature_effects;
  if (analysis.tree_trace && !document.querySelector("[data-tree-panel]")) drawTree(panel, analysis.tree_trace, features);
  if (result) drawPolicy(panel, result);
  const sourceNames = {ieee_row:"Dữ liệu phát lại", form:"Từ biểu mẫu", derived:"Suy ra từ biểu mẫu",
    estimated:"Ước lượng", default:"Mặc định", missing:"Thiếu"};
  const counts = d3.rollup(features, values => values.length, item => item.source);
  panel.append("h4").text("Đầu vào thực tế");
  panel.append("p").text(Array.from(counts, ([source, count]) =>
    (sourceNames[source] || "Chưa rõ nguồn") + " " + count).join(" · "));
  panel.append("h4").text("Tác động lớn nhất lên điểm");
  panel.append("p").text("Đóng góp TreeSHAP theo log-odds. Thanh bên trái kéo điểm xuống, bên phải đẩy điểm lên.");
  const top = features.slice(0, 6);
  const scale = d3.scaleLinear().domain([0, d3.max(top, d => Math.abs(d.effect)) || 1]).range([0, 98]);
  const svg = panel.append("svg").attr("viewBox", "0 0 370 153").attr("role", "img")
    .attr("aria-label", "Sáu đóng góp có độ lớn cao nhất. Giá trị chi tiết ở phần văn bản bên dưới.");
  svg.append("line").attr("x1",228).attr("x2",228).attr("y1",0).attr("y2",148).attr("stroke","#839599");
  top.forEach((item, index) => {
    const y = index * 25 + 13;
    const width = scale(Math.abs(item.effect));
    svg.append("text").attr("x",0).attr("y",y).text(item.feature);
    svg.append("rect").attr("x",item.effect < 0 ? 228 - width : 228).attr("y",y - 9)
      .attr("width",width).attr("height",9).attr("fill",item.effect < 0 ? "#167066" : "#a04b24");
    svg.append("text").attr("x",370).attr("y",y).attr("text-anchor","end").text(d3.format("+.2f")(item.effect));
  });
}
