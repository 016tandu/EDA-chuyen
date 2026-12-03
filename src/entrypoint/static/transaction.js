function transactionPayload(form) {
  const fields = form.elements;
  return {
    transaction_amt: fields.transaction_amt.valueAsNumber,
    card_number: fields.card_number.value.replace(/[ -]/g, ""),
    email: fields.email.value.trim(),
    address: fields.address.value.trim(),
    card_network: fields.card_network.value,
    card_type: fields.card_type.value,
    client_ip: fields.client_ip.value.trim() || null,
    device_info: fields.device_info.value.trim() || null,
    device_type: fields.device_type?.value || null,
  };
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

function renderTransactionExplanation(target, result, inputs) {
  target.replaceChildren();
  const add = text => {
    const paragraph = document.createElement("p");
    paragraph.textContent = text;
    target.append(paragraph);
  };
  if (result.layer === "LAYER_2_RULE" || result.error_code?.startsWith("RULE_")) {
    add("Giao dịch dừng ở bước kiểm tra quy tắc. " + (result.message || "Dữ liệu không hợp lệ."));
    add("Mô hình chưa chạy cho lần này, vì vậy không có điểm rủi ro để so sánh với ngưỡng.");
    return;
  }
  if (result.fraud_probability == null || !result.decision_thresholds) {
    add("Yêu cầu dừng ở bước kiểm tra dữ liệu, trước khi mô hình có thể chấm điểm.");
    return;
  }
  const percent = value => (value * 100).toLocaleString("vi-VN", {maximumFractionDigits: 4}) + "%";
  const score = percent(result.fraud_probability);
  const approve = percent(result.decision_thresholds.t_approve);
  const block = percent(result.decision_thresholds.t_block);
  const decisionText = {
    APPROVE: "nhỏ hơn ngưỡng duyệt " + approve + ", nên giao dịch được duyệt tự động.",
    STEP_UP_2FA: "từ ngưỡng duyệt " + approve + " đến dưới ngưỡng chặn " + block + ", nên giao dịch cần xác thực OTP.",
    BLOCK: "bằng hoặc cao hơn ngưỡng chặn " + block + ", nên giao dịch bị chặn.",
  };
  add("LightGBM tính điểm " + score + ". Điểm này " + (decisionText[result.decision] || "được hệ thống trả về."));
  if (result.cache_hit) add("Đây là kết quả được lấy lại từ bộ nhớ đệm của cùng yêu cầu.");
  if (!inputs) return;
  if (inputs.source_id) {
    add("Nguồn IEEE-CIS #" + inputs.source_id + (inputs.edited ? " · đã thay số tiền và tính lại các đặc trưng liên quan." : " · giữ nguyên toàn bộ hàng đặc trưng gốc."));
    return;
  }
  const categories = inputs.categories;
  const explainCategory = (label, field) => {
    const item = categories[field];
    if (!item || item.status === "not_provided") return label + ": chưa nhập.";
    if (item.status === "unseen") return label + " “" + item.value + "”: mô hình chưa nhận diện giá trị này, nên xử lý như dữ liệu thiếu.";
    if (item.status === "unavailable") return label + " “" + item.value + "”: chưa kiểm tra được khả năng nhận diện.";
    return label + " “" + item.value + "”: được cung cấp cho mô hình.";
  };
  add("Số tiền $" + Number(inputs.amount_usd).toLocaleString("en-US", {maximumFractionDigits: 2}) +
    " được đưa vào mô hình. " + explainCategory("Mạng thẻ", "card4") + " " +
    explainCategory("Loại thẻ", "card6") + " " + explainCategory("Miền email", "P_emaildomain"));
  add(explainCategory("Loại thiết bị", "DeviceType") + " " + explainCategory("Thông tin thiết bị", "DeviceInfo"));
  add((inputs.client_ip ? "IP " + inputs.client_ip + " đã qua kiểm tra danh sách chặn. " : "Không có IP để kiểm tra. ") +
    "IP không được dùng làm đầu vào LightGBM. Số thẻ dùng cho quy tắc tần suất. Địa chỉ nhập chưa được chuyển thành đặc trưng mô hình.");
  add("Các đặc trưng lịch sử và mã thẻ IEEE-CIS chưa lấy từ lịch sử thật: hệ thống dùng giá trị mặc định, ước lượng hoặc để thiếu. Vì vậy điểm này chưa phản ánh đầy đủ hành vi của thẻ.");
}

function renderModelAnalysis(target, analysis, probability, result) {
  target.replaceChildren();
  if (!analysis) return;
  if (window.d3 && typeof renderDecisionCharts === "function") renderDecisionCharts(target, analysis, result);
  const percent = value => (value * 100).toLocaleString("vi-VN", {maximumFractionDigits: 4}) + "%";
  const signed = value => (value >= 0 ? "+" : "") + value.toLocaleString("vi-VN", {
    minimumFractionDigits: 4, maximumFractionDigits: 4
  });
  const names = {
    TransactionAmt: "Số tiền giao dịch", log_TransactionAmt: "Log của số tiền",
    amt_to_mean_card1: "Tỷ lệ tiền so với mức tham chiếu",
    amt_to_std_card1: "Độ lệch tiền so với mức tham chiếu",
    card1: "Mã nhóm thẻ IEEE-CIS", card4: "Mạng thẻ", card6: "Loại thẻ",
    P_emaildomain: "Miền email", DeviceType: "Loại thiết bị", DeviceInfo: "Thông tin thiết bị",
    ProductCD: "Nhóm sản phẩm", card_freq: "Tần suất thẻ",
    client_freq: "Tần suất khách hàng",
    hour_of_day: "Giờ theo dữ liệu", day_of_week: "Thứ theo dữ liệu",
  };
  const addText = (parent, tag, text, className) => {
    const node = document.createElement(tag);
    node.textContent = text;
    if (className) node.className = className;
    parent.append(node);
    return node;
  };
  addText(target, "p", "Mốc nền của mô hình là " + percent(analysis.baseline_probability) +
    ". Các đặc trưng của giao dịch cùng đóng góp " + signed(analysis.total_effect_log_odds) +
    " đơn vị log-odds, đưa điểm cuối đến " + percent(probability) + ".");
  addText(target, "p", "Chi tiết phép tính: log-odds nền " + signed(analysis.baseline_log_odds) +
    " + tổng đóng góp " + signed(analysis.total_effect_log_odds) + " = " +
    signed(analysis.final_log_odds) + ". Đổi log-odds cuối sang xác suất bằng hàm sigmoid thu được " +
    percent(probability) + ".", "hint");
  addText(target, "p", "Đây là phép phân rã đóng góp của mô hình cho giao dịch này. Mốc nền là giá trị toán học của mô hình; tác động được cộng trên thang log-odds, không phải cộng trực tiếp các phần trăm.", "hint");

  const describe = item => {
    let value = item.value == null ? "thiếu dữ liệu" : "giá trị " + item.value;
    const sources = {default:"mặc định", estimated:"ước lượng", derived:"suy ra từ biểu mẫu",
      form:"từ biểu mẫu", ieee_row:"từ dữ liệu phát lại"};
    if (sources[item.source]) value += " (" + sources[item.source] + ")";
    if (item.status === "unseen") value += " · giá trị lạ, được mô hình xử lý là thiếu";
    if (item.status === "unverified") value += " · chưa xác minh được mã danh mục";
    const label = names[item.feature] || item.feature;
    return label + " [" + item.feature + "] · " + value + " · " +
      (item.effect > 0 ? "đẩy điểm lên " : item.effect < 0 ? "kéo điểm xuống " : "không đóng góp ") +
      signed(item.effect) + " log-odds";
  };
  for (const [title, items] of [
    ["Yếu tố đẩy điểm lên mạnh nhất", analysis.feature_effects.filter(item => item.effect > 0).slice(0, 5)],
    ["Yếu tố kéo điểm xuống mạnh nhất", analysis.feature_effects.filter(item => item.effect < 0).slice(0, 5)],
  ]) {
    addText(target, "h4", title);
    const list = document.createElement("ul");
    list.className = "risk-factors";
    if (!items.length) addText(list, "li", "Không có đóng góp theo chiều này.");
    for (const item of items) addText(list, "li", describe(item));
    target.append(list);
  }
  const detail = document.createElement("details");
  addText(detail, "summary", "Xem đóng góp của toàn bộ " + analysis.feature_effects.length + " đặc trưng");
  const list = document.createElement("ul");
  list.className = "risk-factors";
  for (const item of analysis.feature_effects) addText(list, "li", describe(item));
  detail.append(list);
  target.append(detail);
  addText(target, "p", "Các cột V, C, D và id có tên ẩn danh; không thể gán nguyên nhân nghiệp vụ cụ thể chỉ dựa vào mã cột. Dữ liệu thiếu hoặc mặc định vẫn có thể có đóng góp. Phân rã này giải thích mô hình, không xác định nguyên nhân gian lận.", "hint");
}
