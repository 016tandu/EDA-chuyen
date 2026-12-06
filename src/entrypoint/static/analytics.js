(() => {
  const el = id => document.getElementById(id);
  const monitor = location.pathname.endsWith("/transactions");
  const params = new URLSearchParams(location.search);
  const form = el("filters");
  const labels = {APPROVE:"Duyệt", STEP_UP_2FA:"Yêu cầu OTP", BLOCK:"Chặn bởi mô hình",
    RULE_BLOCK:"Chặn bởi luật", PENDING_OTP:"Chờ OTP", AUTHORIZED:"Đã xác thực"};
  const money = new Intl.NumberFormat("vi-VN",{style:"currency",currency:"USD"});
  const number = new Intl.NumberFormat("vi-VN",{maximumFractionDigits:2});
  const percent = n => number.format(n * 100) + "%";
  const limit = monitor ? 25 : 8;
  let offset = Math.max(0, Number(params.get("offset")) || 0);
  let refreshing = false;
  let paused = false;
  let lastUpdated = null;
  function link(path, overrides={}) {
    const q = new URLSearchParams(params);
    q.delete("offset");
    for (const [key,value] of Object.entries(overrides)) {
      if (value == null) q.delete(key);
      else q.set(key,value);
    }
    return path + (q.size ? "?" + q : "");
  }
  const list = "/analytics/transactions";
  for (const [key,value] of params) if (form.elements.namedItem(key)) form.elements.namedItem(key).value = value;
  document.querySelector('nav a[href="'+location.pathname+'"]')?.setAttribute("aria-current","page");
  el("monitor-filters").hidden = !monitor;
  el("monitor-filters").disabled = !monitor;
  el("overview").hidden = monitor;
  el("clear").href = location.pathname;
  document.body.classList.add(monitor ? "monitor-page" : "overview-page");
  if (["batch_id","device","min_score","max_score"].some(key=>params.has(key)) ||
      (params.has("order") && params.get("order")!=="recent")) {
    el("advanced-filters").open = true;
  }
  const advancedCount = ["batch_id","device","min_score","max_score"].filter(key=>params.has(key)).length;
  el("advanced-count").textContent = advancedCount ? "("+advancedCount+" đang dùng)" : "";
  if (monitor) {
    el("heading").textContent = "Giám sát giao dịch";
    el("list-title").textContent = "Danh sách giao dịch";
    el("all").hidden = true;
  }
  const sourceLabels = {sandbox:"Sandbox IEEE-CIS",manual:"Mô phỏng thủ công",checkout:"Trang thanh toán"};
  el("data-scope").textContent = [
    sourceLabels[params.get("source")] || "Tất cả nguồn",
    params.get("batch_id") ? "Lô " + params.get("batch_id") : "Tất cả lô",
    params.get("start") || params.get("end")
      ? (params.get("start") || "Từ đầu") + " → " + (params.get("end") || "Hiện tại") + " · UTC"
      : "Toàn bộ lịch sử"
  ].join(" · ");
  el("csv").href = link("/api/v1/analytics/transactions.csv");
  el("all").href = link(list);
  form.onsubmit = event => {
    event.preventDefault();
    const start = form.elements.start.value, end = form.elements.end.value;
    const min = form.elements.min_score.value, max = form.elements.max_score.value;
    let error = "";
    if (start && end && start > end) error = "Ngày bắt đầu cần trước hoặc bằng ngày kết thúc.";
    if (min !== "" && max !== "" && Number(min) > Number(max)) error = "Điểm bắt đầu cần nhỏ hơn hoặc bằng điểm kết thúc.";
    el("filter-validation").textContent = error;
    el("filter-validation").hidden = !error;
    if (error) return;
    const selected = new URLSearchParams();
    for (const [key,value] of new FormData(form)) {
      if (value && !(key==="order" && value==="recent")) selected.set(key,value);
    }
    location.assign(location.pathname + "?" + selected);
  };
  function priorPeriod() {
    if (!params.get("start") || !params.get("end")) return null;
    const start = new Date(params.get("start")+"T00:00:00Z"), end = new Date(params.get("end")+"T00:00:00Z");
    const day = 86400000;
    if (!Number.isFinite(+start) || !Number.isFinite(+end) || end < start) return null;
    const iso = t => new Date(t).toISOString().slice(0,10);
    return {start:iso(+start-(end-start+day)),end:iso(+start-day)};
  }
  function metrics(data, previous) {
    const group = key => data.decisions[key] || {count:0,amount:0};
    const rejected = group("BLOCK").count + group("RULE_BLOCK").count;
    const share = n => data.total ? percent(n / data.total) : "—";
    const metrics = [
      ["Giao dịch",number.format(data.total),"Mã duy nhất",null],
      ["Tổng giá trị",number.format(data.amount),"USD",null],
      ["Duyệt",share(group("APPROVE").count),group("APPROVE").count+" giao dịch","APPROVE"],
      ["Yêu cầu OTP",share(group("STEP_UP_2FA").count),group("STEP_UP_2FA").count+" giao dịch","STEP_UP_2FA"],
      ["Bị chặn",share(rejected),rejected+" giao dịch","REJECT"],
      ["Giá trị bị chặn",number.format(group("BLOCK").amount+group("RULE_BLOCK").amount),"USD · Luật và mô hình","REJECT"]
    ];
    el("metrics").replaceChildren();
    for (const [label,value,note,decision] of metrics) {
      const a = document.createElement("a");
      a.href = link(list,{decision});
      a.dataset.decision = decision || "ALL";
      a.textContent = label;
      const strong = document.createElement("strong"), small = document.createElement("small");
      strong.textContent = value; small.textContent = note;
      a.append(strong,small); el("metrics").append(a);
    }
    el("attention").hidden = !data.pending_otp;
    el("attention-text").textContent = number.format(data.pending_otp || 0)+" giao dịch đang chờ xác thực OTP";
    el("attention-link").href = link(list,{payment_status:"PENDING_OTP",decision:null});
    if (previous) {
      const delta = data.total-previous.total;
      el("metrics").firstChild.lastChild.textContent = (delta>0?"+":"")+number.format(delta)+" so với kỳ trước";
    }
    const keys = ["APPROVE","STEP_UP_2FA","BLOCK","RULE_BLOCK"];
    const palette = ["var(--approve)","var(--otp)","var(--reject)","var(--muted)"];
    const distribution = d3.select("#distribution");
    distribution.selectAll("*").remove();
    if (data.total) {
      const donut = distribution.append("svg").attr("viewBox","-60 -60 120 120").attr("width",160)
        .attr("aria-label","Phân bố quyết định").attr("role","img");
      const slices = d3.pie().sort(null).value(k=>group(k).count)(keys);
      donut.selectAll("path").data(slices).join("path").attr("d",d3.arc().innerRadius(29).outerRadius(46))
        .attr("fill",(_,i)=>palette[i]).append("title").text(d=>labels[d.data]+": "+group(d.data).count);
      donut.append("text").attr("text-anchor","middle").attr("y",1).attr("class","donut-total").text(number.format(data.total));
      donut.append("text").attr("text-anchor","middle").attr("y",15).attr("class","donut-label").text("giao dịch");
      const legend = distribution.append("div").attr("class","decision-legend");
      for (const [i,k] of keys.entries()) {
        const a = legend.append("a").attr("href",link(list,{decision:k}));
        a.append("span").attr("class","decision-dot").style("background",palette[i]);
        a.append("span").text(labels[k]);
        const value = a.append("strong").text(number.format(group(k).count));
        value.append("small").text(share(group(k).count));
      }
    } else distribution.text("Chưa có quyết định.");
    const hourPanel = d3.select("#hours");
    hourPanel.selectAll("*").remove();
    if (!data.total) hourPanel.text("Chưa có giao dịch.");
    else {
      const hours = Array.from({length:24},(_,h)=>({h,n:d3.sum(data.hours.filter(v=>v.hour===h && v.decision!=="APPROVE"),v=>v.count)}));
      const peak = d3.max(hours,d=>d.n);
      hourPanel.selectAll("div").data(hours).join("div").attr("title",d=>d.h+" giờ UTC · "+d.n+" giao dịch OTP hoặc chặn")
        .style("background",d=>d3.interpolateRgb("#f5f7f6","#ecd29d")(peak ? d.n/peak : 0))
        .text(d=>String(d.h).padStart(2,"0")+"h").append("b").text(d=>d.n);
    }
    const scored = d3.sum(data.histogram);
    el("scored").textContent = scored + " giao dịch có điểm · " + (data.total-scored) + " chưa chấm";
    const bars = d3.select("#hist").selectAll("div").data(data.histogram).join("div").attr("class","hist-bin");
    bars.selectAll("*").remove();
    bars.append("span").text((_,i) => i*10+"–"+(i+1)*10+"%");
    bars.append("i").style("width",d=> (100*d/(d3.max(data.histogram)||1))+"%");
    bars.append("b").text(d=>number.format(d));
    const panel = d3.select("#trend");
    panel.selectAll("*").remove();
    if (!data.days.length) { panel.append("p").text("Chưa có giao dịch trong khoảng đã chọn."); return; }
    const svg = panel.append("svg").attr("viewBox","0 0 840 242").attr("role","img")
      .attr("aria-label","Số giao dịch theo ngày UTC, tổng cộng " + data.total);
    const dates = data.days.map(d => new Date(d.date+"T00:00:00Z"));
    const extent = d3.extent(dates);
    const x = d3.scaleUtc([d3.utcDay.offset(extent[0],-1),d3.utcDay.offset(extent[1],1)],[52,815]);
    const y = d3.scaleLinear([0,d3.max(data.days,d=>d.count) || 1],[204,15]).nice();
    const ticks = Math.min(4,d3.max(data.days,d=>d.count) || 1);
    svg.append("g").attr("class","chart-grid").attr("transform","translate(52,0)")
      .call(d3.axisLeft(y).ticks(ticks).tickSize(-763).tickFormat("")).call(g=>g.select(".domain").remove());
    svg.append("g").attr("transform","translate(52,0)").call(d3.axisLeft(y).ticks(ticks).tickFormat(d3.format("~g")))
      .call(g=>g.select(".domain").remove());
    const every = Math.max(1,Math.ceil(dates.length/7));
    svg.append("g").attr("transform","translate(0,204)").call(d3.axisBottom(x)
      .tickValues(dates.filter((_,i)=>i%every===0)).tickFormat(d3.utcFormat("%d/%m/%y")));
    const width = Math.min(45,(x(d3.utcDay.offset(extent[0],1))-x(extent[0]))*.8);
    const dayBars = svg.selectAll("g.day-bar").data(data.days).join("g").attr("class","day-bar");
    dayBars.append("rect").attr("x",(_,i)=>x(dates[i])-width/2)
      .attr("width",width).attr("y",d=>y(d.count)).attr("height",d=>204-y(d.count)).attr("fill","var(--accent)")
      .attr("rx",2).append("title").text(d=>d.date+" · "+d.count+" giao dịch");
    dayBars.append("rect").attr("x",(_,i)=>x(dates[i])+width/2+3)
      .attr("width",Math.max(3,width*.22)).attr("y",d=>y(d.blocked || 0)).attr("height",d=>204-y(d.blocked || 0))
      .attr("fill","var(--reject)").attr("rx",1).append("title").text(d=>d.date+" · "+(d.blocked || 0)+" bị chặn");
  }
  function rows(data) {
    el("rows").replaceChildren();
    for (const item of data.items) {
      const tr = el("rows").insertRow();
      const a = document.createElement("a");
      a.href = "/transactions/"+item.transaction_id; a.textContent = "#"+item.transaction_id;
      a.addEventListener("click",()=>{
        try { sessionStorage.setItem("transaction-return",location.pathname+location.search); } catch {}
      });
      tr.insertCell().append(a);
      const date = new Date(item.created_at);
      const timeCell = tr.insertCell();
      timeCell.textContent = date.toLocaleDateString("vi-VN");
      const time = document.createElement("small");
      time.textContent = date.toLocaleTimeString("vi-VN");
      timeCell.append(time);
      tr.insertCell().textContent = money.format(item.amount);
      const scoreCell = tr.insertCell();
      scoreCell.textContent = item.score == null ? "Chưa chấm" : percent(item.score);
      if (item.score != null) {
        const meter = document.createElement("span"), fill = document.createElement("i");
        meter.className = "score-meter";
        meter.setAttribute("aria-hidden","true");
        fill.style.width = item.score*100+"%";
        meter.append(fill); scoreCell.append(meter);
      }
      const decisionCell = tr.insertCell(), tag = document.createElement("span");
      tag.className = "decision-tag "+item.decision;
      tag.textContent = labels[item.decision] || item.decision;
      decisionCell.append(tag);
      tr.insertCell().textContent = labels[item.status] || item.status;
      tr.insertCell().textContent = item.latency_ms == null ? "—" : number.format(item.latency_ms)+" ms";
    }
    el("empty").hidden = !!data.items.length;
    el("range").textContent = data.items.length ? number.format(offset+1)+"–"+number.format(offset+data.items.length)+
      " / "+number.format(data.total) : "0 / "+number.format(data.total);
    el("prev").hidden = !monitor || !offset;
    el("next").hidden = !monitor || offset + limit >= data.total;
  }
  el("prev").onclick = () => location.assign(link(list,{offset:Math.max(0,offset-limit)}));
  el("next").onclick = () => location.assign(link(list,{offset:offset+limit}));
  async function get(url) {
    const response = await fetch(url,{cache:"no-store"});
    if (!response.ok) throw Error(response.status === 422 ? "Kiểm tra khoảng lọc và định dạng mã lô." : "Không thể đọc dữ liệu.");
    return response.json();
  }
  async function refresh() {
    if (refreshing) return;
    refreshing = true;
    el("refresh-now").disabled = true;
    try {
      const previous = priorPeriod();
      const [data,overview,comparison] = await Promise.all([get(link("/api/v1/analytics/transactions",{offset,limit})),
        monitor ? null : get(link("/api/v1/analytics/overview")),
        !monitor && previous ? get(link("/api/v1/analytics/overview",previous)) : null]);
      if (overview) metrics(overview,comparison);
      rows(data);
      lastUpdated = new Date().toLocaleTimeString("vi-VN");
      el("updated").textContent = "Cập nhật "+lastUpdated+" · "+(paused ? "Đã tạm dừng tự cập nhật" : "Tự cập nhật mỗi 5 giây");
      el("refresh-error").hidden = true;
      el("loading-state").hidden = true;
      el("results").hidden = false;
      el("results").removeAttribute("aria-busy");
    } catch (error) {
      el("refresh-error").hidden = false;
      el("error-message").textContent = error.message;
      el("updated").textContent = "Cập nhật bị gián đoạn"+(lastUpdated ? " · Dữ liệu gần nhất lúc "+lastUpdated : "");
      el("loading-state").hidden = true;
      el("results").removeAttribute("aria-busy");
    }
    finally { refreshing = false; el("refresh-now").disabled = false; }
  }
  el("retry").addEventListener("click",refresh);
  el("refresh-now").addEventListener("click",refresh);
  el("pause-updates").addEventListener("click",()=>{
    paused = !paused;
    el("pause-updates").textContent = paused ? "Tiếp tục tự cập nhật" : "Tạm dừng tự cập nhật";
    el("pause-updates").setAttribute("aria-pressed",String(paused));
    el("updated").textContent = (lastUpdated ? "Cập nhật "+lastUpdated+" · " : "")+
      (paused ? "Đã tạm dừng tự cập nhật" : "Tự cập nhật mỗi 5 giây");
    if (!paused) refresh();
  });
  refresh(); setInterval(()=>{ if (!paused) refresh(); },5000);
})();
