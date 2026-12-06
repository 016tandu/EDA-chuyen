(() => {
  const modes = ["mo-phong", "theo-lo", "giam-sat"];
  function switchMode() {
    const hash = location.hash.slice(1);
    const active = modes.includes(hash) ? hash : modes[0];
    for (const id of modes) document.getElementById(id).hidden = id !== active;
    for (const link of document.querySelectorAll(".views a")) {
      if (link.hash === "#" + active) link.setAttribute("aria-current","location");
      else link.removeAttribute("aria-current");
    }
  }
  window.addEventListener("hashchange", switchMode);
  switchMode();

  const form = document.getElementById("batch-form");
  const status = document.getElementById("batch-status");
  const stop = document.getElementById("stop-batch");
  const labels = {APPROVE:"Duyệt", STEP_UP_2FA:"Yêu cầu OTP", BLOCK:"Chặn bởi mô hình",
    RULE_BLOCK:"Chặn bởi luật", SCHEMA_ERROR:"Sai đầu vào"};
  let stopping = false;
  stop.addEventListener("click", () => { stopping = true; stop.disabled = true; });

  function payment(random, index, scenario, cardPrefix) {
    const card = scenario === "burst" ? 0 : Math.floor(random() * 24);
    const network = ["visa","mastercard","discover"][card % 3];
    return {
      card_number: cardPrefix + String(card).padStart(3,"0"), card_network: network,
      card_type: card % 2 ? "credit" : "debit", email: "demo" + card + "@" + ["gmail.com","yahoo.com"][card % 2],
      transaction_amt: Math.round((5 + Math.pow(random(), 2) * 995) * 100) / 100,
      address: "Địa chỉ giả lập", client_ip: scenario === "ip" && index % 3 === 0 ? "192.168.1.99" : "192.0.2.1",
      device_type: random() < .5 ? "mobile" : "desktop"
    };
  }

  function summarize(rows) {
    const panel = d3.select("#batch-analysis");
    panel.selectAll("*").remove();
    if (!rows.length) return;
    const totals = panel.append("div").attr("class","batch-totals");
    const currency = new Intl.NumberFormat("vi-VN",{style:"currency",currency:"USD"});
    for (const [key, group] of d3.group(rows, d => d.decision)) {
      const entry = totals.append("div");
      entry.append("strong").text(group.length + " · " + labels[key]);
      entry.append("span").text(currency.format(d3.sum(group, d => d.amount)));
    }
    const timings = rows.map(d => d.elapsed);
    panel.append("p").text("Thời gian từ lúc gửi đến khi trình duyệt đọc xong phản hồi: p50 " +
      Math.round(d3.quantile(timings,.5)) + " ms · p95 " + Math.round(d3.quantile(timings,.95)) + " ms.");
    const scored = rows.filter(row => row.score != null);
    if (!scored.length) return;
    panel.append("h3").text("Phân bố điểm của " + scored.length + " yêu cầu đã chấm");
    const bins = d3.bin().domain([0,1]).thresholds([.01,.05,.1,.25,.5,.9])(scored.map(d => d.score));
    const length = d3.scaleLinear([0,d3.max(bins, d => d.length)],[0,220]);
    const svg = panel.append("svg").attr("viewBox","0 0 365 155").attr("role","img")
      .attr("aria-label",bins.map(bin => bin.x0*100 + " đến " + bin.x1*100 + "%: " + bin.length).join(", "));
    bins.forEach((bin,index) => {
      const y = index*21 + 14;
      svg.append("text").attr("x",0).attr("y",y).text(bin.x0*100 + "–" + bin.x1*100 + "%");
      svg.append("rect").attr("x",85).attr("y",y-10).attr("height",10).attr("width",length(bin.length)).attr("fill","#187467");
      svg.append("text").attr("x",92+length(bin.length)).attr("y",y).text(bin.length);
    });
  }

  function sandboxBatch(seeds, count, random) {
    if (!seeds.length) throw new Error("Không có bản ghi sandbox");
    const shuffle = d3.shuffler(random);
    const strata = Array.from(d3.group(seeds,s => s.expected_decision).values());
    const output = [];
    while (output.length < count) {
      const groups = shuffle(strata.map(group => shuffle(group.slice())));
      for (let i = 0; i < Math.max(...groups.map(g => g.length)); i++) {
        for (const group of groups) if (group[i]) output.push(group[i]);
      }
    }
    return output.slice(0,count);
  }

  form.addEventListener("submit", async event => {
    event.preventDefault();
    const count = form.elements.count.valueAsNumber;
    const random = d3.randomLcg(form.elements.seed.valueAsNumber / 4294967296);
    const scenario = form.elements.scenario.value;
    // Isolate the simulated card identities of each run from earlier velocity windows.
    const cardPrefix = "8" + String(crypto.getRandomValues(new Uint32Array(1))[0]).padStart(10,"0");
    const rows = [];
    const batchId = crypto.randomUUID();
    const overviewLink = document.getElementById("batch-overview");
    overviewLink.hidden = true;
    overviewLink.href = "/analytics?batch_id=" + batchId;
    const body = d3.select("#batch-rows");
    body.selectAll("*").remove();
    summarize(rows);
    for (const control of form.elements) control.disabled = control !== stop;
    stopping = false;
    try {
      const seeds = scenario === "sandbox" ? sandboxBatch(await seedCatalog,count,random) : [];
      for (let i = 0; i < count && !stopping; i++) {
        status.textContent = "Đã nhận " + rows.length + "/" + count + " · đang gửi yêu cầu " + (i+1);
        const seed = seeds[i];
        const request = seed ? {source_id:seed.source_id, transaction_amt:seed.transaction_amt} : payment(random,i,scenario,cardPrefix);
        const start = performance.now();
        const [http, result] = await json("simulation/triage",{...request,batch_id:batchId});
        if (![200,403,422].includes(http)) throw new Error("HTTP " + http);
        const decision = http === 403 ? "RULE_BLOCK" : http === 422 ? "SCHEMA_ERROR" : result.decision;
        const row = {decision, amount:request.transaction_amt, score:result.fraud_probability,
          elapsed:performance.now() - start};
        rows.push(row);
        overviewLink.hidden = false;
        const tr = body.append("tr");
        for (const value of [i+1,usd.format(row.amount),labels[decision],row.score == null ? "Chưa chấm" : d3.format(".2%")(row.score),
          result.layer_reached || result.layer]) tr.append("td").text(value);
        const cell = tr.append("td");
        if (seed) cell.append("span").text("Mẫu #" + seed.source_id + " · ");
        if (result.transaction_id) cell.append("a").attr("href","/transactions/"+result.transaction_id+(row.score == null ? "" : "#decision-graph"))
          .text((row.score == null ? "Xem lý do" : "Xem cây") + " · #" + result.transaction_id);
        summarize(rows);
      }
      status.textContent = (rows.length < count ? "Đã dừng" : "Hoàn tất") + " · " + rows.length + "/" + count + " yêu cầu.";
    } catch (error) {
      status.textContent = "Gián đoạn sau " + rows.length + "/" + count + " phản hồi. " + error.message + ". Kiểm tra nhật ký phiên trước khi chạy lô mới.";
    } finally {
      for (const control of form.elements) control.disabled = control === stop;
      refresh();
    }
  });
})();
