/* All chart values come from the completed inference response. */
function featureLabel(name) {
  const labels = {TransactionAmt:"Số tiền giao dịch",log_TransactionAmt:"Log của số tiền",
    card4:"Mạng thẻ",card6:"Loại thẻ",P_emaildomain:"Miền email người trả",
    R_emaildomain:"Miền email người nhận",DeviceType:"Loại thiết bị",DeviceInfo:"Thông tin thiết bị",
    card_freq:"Tần suất nhóm thẻ trong dữ liệu",client_freq:"Tần suất nhóm khách trong dữ liệu",
    card1_amt_mean:"Số tiền trung bình theo nhóm card1",card1_amt_std:"Độ lệch số tiền theo nhóm card1",
    amt_to_mean_card1:"Tỷ lệ số tiền so với trung bình",amt_to_std_card1:"Độ lệch số tiền đã chuẩn hóa",
    hour_of_day:"Giờ trong dữ liệu",day_of_week:"Ngày trong tuần của dữ liệu"};
  return labels[name] || "Đặc trưng ẩn danh " + name;
}
function drawTree(panel, trace, features) {
  const byFeature = new Map((features || []).map(item => [item.feature,item]));
  const selectedPath = trace.steps.map(step=>"split-"+step.split).concat("leaf-"+trace.leaf_index);
  const selected = new Set(selectedPath);
  const steps = new Map(trace.steps.map(step=>["split-"+step.split,step]));
  const branches = new Map(Object.entries(trace.topology?.branches || {}));
  const metadata = trace.topology?.nodes || {};
  if (!branches.size && trace.steps.length) {
    trace.steps.forEach((step,i)=>branches.set(selectedPath[i],
      step.branch==="left" ? [selectedPath[i+1],"unknown-"+i] : ["unknown-"+i,selectedPath[i+1]]));
  }
  const root = d3.hierarchy(trace.topology?.root || selectedPath[0],key=>branches.get(key));
  d3.tree().nodeSize([88,272])(root);
  const nodes = root.descendants();
  const minX = d3.min(nodes,d=>d.x)-58;
  const maxX = d3.max(nodes,d=>d.x)+58;
  const width = d3.max(nodes,d=>d.y)+370;
  const chartHeight = maxX-minX;
  const height = chartHeight+180;
  const figure = panel.append("figure").attr("class","trace-figure complete-tree");
  figure.append("figcaption").text("Cây quyết định "+(trace.tree_index+1)+" / "+trace.tree_count);
  const tools = figure.append("div").attr("class","tree-tools");
  const viewport = figure.append("div").attr("class","complete-tree-frame");
  const svg = viewport.append("svg").attr("class","tree-path complete-tree-svg")
    .attr("xmlns","http://www.w3.org/2000/svg").attr("viewBox","0 0 "+width+" "+height)
    .attr("role","img").attr("aria-label","Toàn bộ cây "+(trace.tree_index+1)+", "+nodes.length+
      " nút. Đường xanh dẫn tới lá "+trace.leaf_index+".")
    .style("font-family",'Inter, "Segoe UI", sans-serif');
  svg.append("rect").attr("width",width).attr("height",height).attr("fill","#fff");
  svg.append("text").attr("x",30).attr("y",35).attr("font-size",24).attr("font-weight",650).attr("fill","#193b32")
    .text("Cây "+(trace.tree_index+1)+" · Giao dịch đi đến lá "+trace.leaf_index);
  svg.append("text").attr("x",30).attr("y",64).attr("font-size",16).attr("fill","#53665e")
    .text("Đường xanh: giao dịch đã đi qua   ·   Nhánh xám: các hướng khác   ·   Trái / Phải: hướng rẽ tại nút");
  const content = svg.append("g").attr("transform","translate(30,"+(100-minX)+")");
  const link = d3.linkHorizontal().x(d=>d.y).y(d=>d.x);
  content.selectAll("path.tree-edge").data(root.links()).join("path").attr("class","tree-edge")
    .attr("d",d=>link({source:{x:d.source.x,y:d.source.y+226},target:{x:d.target.x,y:d.target.y}}))
    .attr("fill","none").attr("stroke",d=>selected.has(d.target.data)?"#08775c":"#bdcac4")
    .attr("stroke-width",d=>selected.has(d.target.data)?4:1.5);
  content.selectAll("text.branch-direction").data(root.links().filter(d=>selected.has(d.target.data)))
    .join("text").attr("class","branch-direction")
    .attr("x",d=>d.source.y+236).attr("y",d=>(d.source.x+d.target.x)/2-6)
    .attr("font-size",12).attr("fill","#086048").text(d=>steps.get(d.source.data)?.branch==="left"?"Trái":"Phải");
  const groups = content.selectAll("g.tree-node").data(nodes).join("g")
    .attr("class",d=>"tree-node"+(selected.has(d.data)?" selected-node":""))
    .attr("transform",d=>"translate("+d.y+","+d.x+")");
  groups.append("rect").attr("x",0).attr("y",-34).attr("width",226).attr("height",68).attr("rx",7)
    .attr("fill",d=>d.data==="leaf-"+trace.leaf_index?"#08775c":selected.has(d.data)?"#e4f3ec":"#f7f9f8")
    .attr("stroke",d=>selected.has(d.data)?"#08775c":"#d6dfda")
    .attr("stroke-width",d=>selected.has(d.data)?2.5:1);
  const short = (text,length=30)=>text.length>length?text.slice(0,length-1)+"…":text;
  const number = value=>{
    if (typeof value!=="number") return String(value);
    if (value!==0 && (Math.abs(value)<.0001 || Math.abs(value)>=1e7)) return d3.format(".5~g")(value);
    return value.toLocaleString("vi-VN",{maximumSignificantDigits:6});
  };
  function info(d) {
    return metadata[d.data] || steps.get(d.data) ||
      (d.data==="leaf-"+trace.leaf_index?{leaf_index:trace.leaf_index,leaf_value:trace.leaf_value}:null);
  }
  function heading(d) {
    const node=info(d);
    if (node?.leaf_index != null) return "Lá "+node.leaf_index;
    if (node?.feature) {
      const op={"<=":"≤",">=":"≥","==":"="}[node.operator]||node.operator;
      return node.feature+" "+op+" "+number(node.threshold);
    }
    return d.data.startsWith("leaf-")?"Lá "+d.data.slice(5):"Nút "+d.data.replace("split-","");
  }
  groups.append("text").attr("x",12).attr("y",-11).attr("font-size",16).attr("font-weight",650)
    .attr("fill",d=>d.data==="leaf-"+trace.leaf_index?"#fff":"#203d32").text(d=>heading(d));
  groups.append("text").attr("x",12).attr("y",10).attr("font-size",12)
    .attr("fill",d=>d.data==="leaf-"+trace.leaf_index?"#fff":"#40554a")
    .text(d=>{
      const node=info(d);
      if (node?.leaf_index != null) return "Giá trị "+d3.format("+.4f")(node.leaf_value);
      return node?.feature ? short(featureLabel(node.feature),33) : "Hồ sơ cũ thiếu mô tả nút";
    });
  groups.append("text").attr("x",12).attr("y",27).attr("font-size",11)
    .attr("fill",d=>d.data==="leaf-"+trace.leaf_index?"#fff":"#53665e")
    .text(d=>{
      const node=info(d);
      if (!selected.has(d.data) || !node?.feature) return "";
      const item=byFeature.get(node.feature);
      return "Đầu vào "+short(item?.value == null?"thiếu dữ liệu":String(item.value),25);
    });
  groups.append("title").text(d=>{
    const node=info(d);
    return node?.feature ? featureLabel(node.feature)+"\nĐiều kiện gốc: "+node.feature+" "+node.operator+" "+node.threshold+
      "\nĐầu vào: "+(byFeature.get(node.feature)?.value??"thiếu") : heading(d);
  });
  groups.selectAll("text").each(function() {
    if (this.getBBox().width>202) {
      d3.select(this).attr("textLength",202).attr("lengthAdjust","spacingAndGlyphs");
    }
  });
  svg.append("text").attr("x",30).attr("y",height-38).attr("font-size",15).attr("fill","#53665e")
    .text(nodes.length+" nút · "+root.leaves().length+" lá · Cây đóng góp "+
      d3.format("+.5f")(trace.leaf_value)+" log-odds tại lá đã chọn");
  svg.append("text").attr("x",30).attr("y",height-12).attr("font-size",14).attr("fill","#53665e")
    .text("Điểm rủi ro và quyết định cuối cùng sử dụng toàn bộ "+trace.tree_count+" cây và chính sách ngưỡng.");
  const note = figure.append("p").attr("class","tree-image-note")
    .text(trace.topology?.nodes
      ? "Tất cả nhánh và lá nằm trong một hình. Nút xanh chứa đầu vào của giao dịch. Các mã V, C, D, id là đặc trưng ẩn danh."
      : "Hồ sơ cũ giữ đường đi và cấu trúc nhưng thiếu mô tả một số nút. Các nút thiếu mô tả được ghi rõ trên hình.");
  const zoomLayer = svg.append("g");
  zoomLayer.node().append(content.node());
  const zoom = d3.zoom().scaleExtent([1,6]).on("zoom",event=>zoomLayer.attr("transform",event.transform));
  svg.call(zoom).on("wheel.zoom",null).on("dblclick.zoom",null);
  const reset = tools.append("button").attr("type","button").text("Vừa khung");
  reset.on("click",()=>svg.call(zoom.transform,d3.zoomIdentity));
  tools.append("button").attr("type","button").text("Phóng to")
    .on("click",()=>svg.call(zoom.scaleBy,1.4));
  tools.append("button").attr("type","button").text("Thu nhỏ")
    .on("click",()=>svg.call(zoom.scaleBy,1/1.4));
  const expand = tools.append("button").attr("type","button").text("Xem toàn màn hình");
  expand.on("click",async()=>{
    try {
      if (document.fullscreenElement===figure.node()) await document.exitFullscreen();
      else await figure.node().requestFullscreen();
    } catch { note.text("Trình duyệt chưa mở được toàn màn hình. Bạn có thể tải ảnh để xem toàn bộ cây."); }
  });
  function imageSource() {
    const clone=svg.node().cloneNode(true);
    const exportedGroup=clone.lastElementChild;
    exportedGroup.removeAttribute("transform");
    clone.setAttribute("width",width);
    clone.setAttribute("height",height);
    return new Blob([new XMLSerializer().serializeToString(clone)],{type:"image/svg+xml;charset=utf-8"});
  }
  function download(blob,extension) {
    const url=URL.createObjectURL(blob);
    const anchor=document.createElement("a");
    anchor.href=url;anchor.download="lightgbm-tree-"+(trace.tree_index+1)+"."+extension;
    anchor.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  }
  tools.append("button").attr("type","button").text("Tải SVG").on("click",()=>download(imageSource(),"svg"));
  const png = tools.append("button").attr("type","button").text("Tải PNG");
  png.on("click",async()=>{
    png.property("disabled",true);
    const url=URL.createObjectURL(imageSource());
    try {
      const bitmap=new Image();
      await new Promise((resolve,reject)=>{
        bitmap.onload=resolve;
        bitmap.onerror=()=>reject(new Error("SVG image load failed"));
        bitmap.src=url;
      });
      const canvas=document.createElement("canvas");
      const scale=Math.min(2,6500/Math.max(width,height));
      canvas.width=Math.ceil(width*scale);canvas.height=Math.ceil(height*scale);
      canvas.getContext("2d").drawImage(bitmap,0,0,canvas.width,canvas.height);
      const blob=await new Promise(resolve=>canvas.toBlob(resolve,"image/png"));
      if (!blob) throw Error("PNG failed");
      download(blob,"png");
    } catch { note.text("Chưa xuất được PNG. Bạn có thể dùng Tải SVG để lấy toàn bộ cây."); }
    finally { URL.revokeObjectURL(url);png.property("disabled",false); }
  });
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
