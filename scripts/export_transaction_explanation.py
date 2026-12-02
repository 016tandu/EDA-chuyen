"""Export every original value and model contribution for one test transaction."""
import sys
from pathlib import Path
import re

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.entrypoint.api.app import app

transaction_id = int(sys.argv[1]) if len(sys.argv) > 1 else 3530133
with TestClient(app) as client:
    raw_response = client.get(f"/api/v1/test-transactions/{transaction_id}/raw")
    model_response = client.get(f"/api/v1/test-transactions/{transaction_id}")
    raw_response.raise_for_status()
    model_response.raise_for_status()
    raw, model = raw_response.json(), model_response.json()

fields = {field["name"]: field for field in raw["fields"]}
effects = {effect["feature"]: effect for effect in model["model_analysis"]["feature_effects"]}

def value(item):
    return "Thiếu (null)" if item is None else str(item).replace("|", r"\|").replace("\n", " ")

def explanation(name):
    known = {
        "TransactionID": "Mã bản ghi, dùng để tìm và nối bảng; không đưa vào mô hình.",
        "isFraud": "Nhãn gốc: 0 hợp lệ, 1 gian lận; không đưa vào mô hình khi dự đoán.",
        "TransactionDT": "Số giây tương đối tính từ mốc không công khai.",
        "TransactionAmt": "Số tiền giao dịch, đơn vị USD.",
        "ProductCD": "Mã loại sản phẩm/giao dịch; ý nghĩa cụ thể của mã không công khai.",
        "card4": "Mạng thanh toán thẻ.", "card6": "Loại thẻ credit/debit.",
        "addr1": "Thuộc tính địa chỉ đã mã hóa; không phải địa chỉ đầy đủ.",
        "addr2": "Thuộc tính địa chỉ đã mã hóa; không thể xác định chính xác địa điểm.",
        "dist1": "Đặc trưng khoảng cách; không xác nhận cách tính và đơn vị.",
        "dist2": "Đặc trưng khoảng cách; không xác nhận cách tính và đơn vị.",
        "P_emaildomain": "Miền email người mua, không phải toàn bộ địa chỉ email.",
        "R_emaildomain": "Miền email người nhận, không phải toàn bộ địa chỉ email.",
        "DeviceType": "Loại thiết bị do nguồn dữ liệu ghi nhận.",
        "DeviceInfo": "Chuỗi thông tin thiết bị do nguồn dữ liệu ghi nhận.",
        "id_30": "Chuỗi thể hiện thông tin hệ điều hành.",
        "id_31": "Chuỗi thể hiện thông tin trình duyệt.",
        "id_33": "Chuỗi có dạng độ phân giải màn hình.",
    }
    if name in known:
        return known[name]
    groups = [
        (r"card[1235]", "Thuộc tính thẻ mã hóa; không xác định chính xác ý nghĩa hoặc khôi phục số thẻ."),
        (r"C\d+", "Đặc trưng đếm ẩn danh; không biết đang đếm đối tượng hoặc sự kiện nào."),
        (r"D\d+", "Đặc trưng thời gian ẩn danh; chưa xác nhận mốc hay đơn vị riêng."),
        (r"M\d+", "Đặc trưng đối chiếu ẩn danh; không biết chính xác thông tin được đối chiếu."),
        (r"V\d+", "Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng."),
        (r"id_\d+", "Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng."),
    ]
    return next((description for pattern, description in groups if re.fullmatch(pattern, name)), "Trường dữ liệu gốc.")

def shap(name):
    return f"{effects[name]['effect']:+.6f}" if name in effects else "Không là đầu vào"

lines = [
    f"# Phân tích giao dịch kiểm thử #{transaction_id}", "",
    f"Có {len(fields)} trường gốc duy nhất; {sum(x['value'] is not None for x in fields.values())} trường có giá trị. TransactionID xuất hiện trong cả hai bảng và chỉ tính một lần ở đây.",
    f"Nhãn gốc: {model['label']}; số tiền: {model['amount_usd']} USD; điểm: {model['fraud_probability'] * 100:.6f}%; quyết định: {model['decision']}.", "",
    "## Hướng dẫn đọc", "",
    "- Thiếu (null) nghĩa là không có dữ liệu, khác với giá trị số 0.",
    "- SHAP dương/âm góp phần đẩy điểm lên/xuống trên thang log-odds; không phải phần trăm và không chứng minh quan hệ nhân quả.",
    "- Với cột ẩn danh, bảng giữ nguyên giá trị, nhưng không thể suy ra ý nghĩa nghiệp vụ riêng, đơn vị hoặc kết luận gian lận.",
    "- Tập nhãn Conformal được tính riêng; quyết định trong phiên bản này dựa trên ngưỡng điểm.",
    "- Thống kê nhóm được tính trên toàn bộ dữ liệu trước khi chia thời gian, có nguy cơ dùng thông tin tương lai.", "",
    "## Toàn bộ trường gốc", "",
    "| Trường | Giá trị | Nguồn | Ý nghĩa có thể xác nhận | SHAP |",
    "|---|---|---|---|---:|",
]
for name, field in fields.items():
    lines.append(f"| `{name}` | {value(field['value'])} | {field['source']} | {explanation(name)} | {shap(name)} |")

derived = {
    "hour_of_day": "Giờ tương đối: (TransactionDT mod 86400) chia lấy phần nguyên cho 3600.",
    "day_of_week": "Ngày tương đối chia lấy dư cho 7; không xác định thứ trong tuần thực.",
    "card_freq": "Số dòng cùng Card_ID ghép từ các thuộc tính thẻ và địa chỉ.",
    "client_freq": "Số dòng cùng Client_UID, một khóa ghép gần đúng do dự án tạo.",
    "card1_amt_mean": "Trung bình số tiền trong nhóm cùng card1, không nhất thiết cùng một người.",
    "card1_amt_std": "Độ lệch chuẩn mẫu số tiền trong nhóm cùng card1.",
    "amt_to_mean_card1": "TransactionAmt / (card1_amt_mean + 0,00001).",
    "amt_to_std_card1": "(TransactionAmt − card1_amt_mean) / (card1_amt_std + 0,00001).",
    "log_TransactionAmt": "Log tự nhiên của 1 + TransactionAmt.",
}
lines += ["", "## Đặc trưng do dự án tự tạo", "", "| Trường | Giá trị đầu vào | Cách hiểu | SHAP |", "|---|---|---|---:|"]
for name, description in derived.items():
    lines.append(f"| `{name}` | {value(effects[name]['value'])} | {description} | {shap(name)} |")
analysis = model["model_analysis"]
lines += ["", "## Cách mô hình tạo điểm", "",
          f"Giá trị nền log-odds {analysis['baseline_log_odds']:.6f} + tổng đóng góp {analysis['total_effect_log_odds']:+.6f} = {analysis['final_log_odds']:.6f}. Qua hàm sigmoid, điểm là {model['fraud_probability'] * 100:.6f}%.",
          "Ngưỡng hiện tại: dưới 0,5% duyệt; từ 0,5% đến dưới 90% OTP; từ 90% chặn.", ""]
output = Path(f"docs/phan_tich_giao_dich_{transaction_id}.md")
output.write_text("\n".join(lines), encoding="utf-8")
print(f"Saved {output}; {len(fields)} fields, {len(effects)} model features")
