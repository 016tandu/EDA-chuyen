function loadSample(form, sample) {
  for (const field of form.elements) {
    if (Object.hasOwn(sample, field.name)) field.value = sample[field.name];
  }
  form.elements.features.value = JSON.stringify(sample.extra_features || {});
}

function transactionPayload(form, transactionId) {
  const fields = form.elements;
  const extraFeatures = JSON.parse(fields.features.value.trim() || "{}");
  if (!extraFeatures || Array.isArray(extraFeatures) || typeof extraFeatures !== "object" ||
      Object.values(extraFeatures).some(value =>
        value !== null && typeof value !== "string" && !Number.isFinite(value))) {
    throw new Error("Đặc trưng phải là đối tượng JSON chứa số, chuỗi hoặc null.");
  }
  for (const key of ["TransactionAmt", "log_TransactionAmt", "card1", "card2", "card3",
    "card4", "card6", "addr1", "addr2", "ProductCD"]) {
    delete extraFeatures[key];
  }
  const payload = {transaction_id: transactionId, explain: true, extra_features: extraFeatures};
  for (const name of ["transaction_amt", "card1", "card2", "card3", "addr1", "addr2"]) {
    payload[name] = Number.isFinite(fields[name].valueAsNumber) ? fields[name].valueAsNumber : null;
  }
  for (const name of ["card4", "card6", "product_cd", "client_ip", "device_info"]) {
    payload[name] = fields[name]?.value.trim() || null;
  }
  return payload;
}

function renderRiskFactors(target, contributions) {
  const names = {TransactionAmt: "Số tiền", log_TransactionAmt: "Số tiền (log)",
    card1: "Mã nhóm thẻ", card2: "Mã phụ thẻ", ProductCD: "Nhóm sản phẩm", addr1: "Mã vùng"};
  target.replaceChildren(...(contributions || []).map(item => {
    const row = document.createElement("li");
    const effect = document.createElement("span");
    effect.className = item.effect > 0 ? "effect up" : "effect down";
    effect.textContent = item.effect > 0 ? "↑ Tăng điểm" : "↓ Giảm điểm";
    row.append((names[item.feature] || item.feature) + " · " + (item.value ?? "thiếu dữ liệu"), effect);
    return row;
  }));
}
