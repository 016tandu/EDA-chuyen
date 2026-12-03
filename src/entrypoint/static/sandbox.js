const seedCatalog = fetch("/api/v1/simulation/seeds").then(response => {
  if (!response.ok) throw new Error();
  return response.json();
});
seedCatalog.then(seeds => {
  const select = $("seed-choice");
  select.replaceChildren(new Option("Chọn bản ghi…",""));
  for (const [action,label] of [["APPROVE","Duyệt"],["STEP_UP_2FA","OTP"],["BLOCK","Chặn"]]) {
    const group = document.createElement("optgroup");
    const cases = seeds.filter(seed => seed.expected_decision === action);
    group.label = label + " (" + cases.length + ")";
    for (const seed of cases) group.append(new Option("#"+seed.source_id+" · "+seed.transaction_amt+" USD",seed.source_id));
    if (cases.length) select.append(group);
  }
  // A running backend from before the catalog upgrade can still serve the three legacy cases.
  for (const seed of seeds.filter(s => !s.expected_decision)) select.add(new Option("#"+seed.source_id+" · "+seed.transaction_amt+" USD",seed.source_id));
  $("seed-data").disabled = false;
  const locked = ["card_number","card_network","card_type","email","address","device_type","device_info","billing_country"];
  function resetResult() {
    lastPayload = null;
    pendingId = null;
    for (const id of ["replay","open-otp","dashboard-graph","pin","thresholds","risk-details","explanation-panel","device-explanation"]) $(id).hidden = true;
    for (const id of ["score","labels","latency"]) $(id).textContent = "—";
    $("result-id").textContent = "Chưa gửi giao dịch";
    for (const step of $("pipeline").children) { step.className = ""; step.removeAttribute("aria-current"); }
    showOutcome("Chờ phân tích", "Gửi biểu mẫu để xem kết quả cho dữ liệu đang chọn.");
  }
  function loadSeed() {
    const seed = seeds.find(item => item.source_id === Number(select.value)) || seeds[0];
    select.value = String(seed.source_id);
    resetResult();
    form.dataset.sourceId = String(seed.source_id);
    for (const key of ["transaction_amt","card_number","card_network","card_type","device_info","device_type"]) {
      form.elements[key].value = seed[key] ?? "";
    }
    form.elements.email.value = "";
    form.elements.email.placeholder = seed.email_domain || "Thiếu trong bản ghi";
    form.elements.address.value = "";
    form.elements.address.placeholder = "Dùng mã địa chỉ trong bản ghi";
    form.elements.client_ip.value = "";
    form.elements.postal_code.disabled = true;
    form.elements.billing_country.value = form.elements.postal_code.value = "";
    for (const key of locked) form.elements[key].disabled = true;
    $("clear-seed").hidden = false;
    $("seed-note").textContent = "Đã nạp #" + seed.source_id + ". Giữ nguyên số tiền để tái lập. Có thể đổi số tiền hoặc nhập IP để thử luật.";
  }
  function clearSeed() {
    resetResult();
    delete form.dataset.sourceId;
    for (const key of locked) form.elements[key].disabled = false;
    form.reset();
    for (const input of form.querySelectorAll("input")) input.setCustomValidity("");
    form.elements.postal_code.disabled = true;
    form.elements.email.placeholder = form.elements.address.placeholder = "";
    $("clear-seed").hidden = true;
    $("seed-note").textContent = "Đang nhập thủ công.";
  }
  select.addEventListener("change", () => select.value ? loadSeed() : clearSeed());
  $("seed-data").addEventListener("click", loadSeed);
  $("clear-seed").addEventListener("click", clearSeed);
}).catch(() => { $("seed-note").textContent = "Không tải được danh sách mẫu. Vẫn có thể nhập thủ công."; });

form.addEventListener("input", event => event.target.setCustomValidity?.(""));
form.elements.billing_country.addEventListener("change", event => {
  const code = form.elements.postal_code;
  code.disabled = !event.target.value;
  code.required = !code.disabled;
  code.pattern = event.target.value === "US" ? "[0-9]{5}(-[0-9]{4})?" : "[0-9]{5}";
  code.placeholder = event.target.value === "US" ? "10001 hoặc 10001-1234" : "5 chữ số";
  code.setCustomValidity("");
});
async function validateOptionalFields(form, payload) {
  const address = form.elements.address;
  if (!address.disabled && (address.value.trim().length < 3 || !/[\p{L}\p{N}]/u.test(address.value) || /[\p{Cc}\p{Cf}]/u.test(address.value))) {
    address.setCustomValidity("Nhập địa chỉ có ít nhất 3 ký tự, gồm chữ hoặc số.");
    address.reportValidity();
    return false;
  }
  const bank = {};
  for (const name of ["iban","bic"]) {
    const value = form.elements[name].value.trim().toUpperCase();
    if (value) bank[name] = value;
  }
  Object.assign(payload,bank);
  if (!form.elements.billing_country.disabled && form.elements.billing_country.value) {
    payload.billing_country = form.elements.billing_country.value;
    payload.postal_code = form.elements.postal_code.value.trim();
  }
  {
    try {
      const [status,result] = await json("simulation/validate",payload);
      if (status !== 200) {
        $("card-details").open = true;
        const field = form.elements[result.field];
        if (!field || field.disabled) { $("simulation-error").textContent = result.message || "Đầu vào chưa hợp lệ."; return false; }
        field.setCustomValidity(result.message || "Mã ngân hàng chưa hợp lệ.");
        field.reportValidity();
        return false;
      }
    } catch { $("simulation-error").textContent = "Không kết nối được dịch vụ kiểm tra đầu vào."; return false; }
  }
  return true;
}

async function streamPayment(payload) {
  const response = await fetch("/api/v1/simulation/stream",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
  if (!response.ok) return [response.status,await response.json()];
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  const stages = ["validated","rules","cache","model"];
  let buffer = "";
  while (true) {
    const {value,done} = await reader.read();
    if (done) throw new Error("Thiếu kết quả phân luồng");
    buffer += value;
    let newline;
    while ((newline = buffer.indexOf("\n")) >= 0) {
      const event = JSON.parse(buffer.slice(0,newline));
      buffer = buffer.slice(newline+1);
      if (event.result) return [event.status,event.result];
      if (event.stage === "trace") {
        $("explanation-panel").hidden = false;
        $("transaction-detail-link").hidden = true;
        $("model-analysis").replaceChildren();
        $("transaction-explanation").textContent = event.cached ? "Đang giải thích kết quả từ bộ nhớ đệm." : "Đã xác định lá. Đang tính đóng góp của toàn mô hình.";
        updateDashboardGraph(event.tree,event.features,"Đang vẽ cây…");
      } else {
        const index = stages.indexOf(event.stage);
        if (index >= 0) {
          Array.from($("pipeline").children).forEach((step,i) => { step.className = i === index ? "active" : i < index ? "passed" : ""; });
          $("reason").textContent = layerNames[index];
        }
      }
    }
  }
}
