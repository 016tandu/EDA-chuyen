# Đối chiếu feature Student và bản thử SQLite

## Mục đích và cách thử

Thí nghiệm lấy 1.000 giao dịch đủ các trường mạng thẻ, loại thẻ, miền email và Card_ID từ giai đoạn Day >= 150 của IEEE-CIS, theo thứ tự thời gian. Mỗi Card_ID trong mẫu được gán một số thẻ giả lập riêng. Hệ thống tính feature bằng hai đường:

1. Offline dùng `add_causal_features` trên chính 1.000 giao dịch đã chọn.
2. Online phát lại lần lượt các giao dịch đó qua `StatefulStore` với SQLite tạm.

Cả hai chỉ nhìn lịch sử trong mẫu được chọn, không nhìn các giao dịch bị lọc hay lịch sử trước mẫu. Đây là kiểm tra cơ chế, không phải tái hiện đầy đủ lịch sử thực. Tập Day >= 150 đã được xem ở PoC trước, không phải tập kiểm thử cuối độc lập. Phép gán Card_ID sang thẻ giả lập là quy ước phục vụ thí nghiệm, không chứng minh Card_ID IEEE-CIS là số thẻ thật.

## Kết quả trên 1.000 giao dịch

| Feature Student | Kết quả đối chiếu | Giải thích |
| --- | ---: | --- |
| TransactionAmt, log_TransactionAmt | Mỗi cột khớp 1.000/1.000 | Lấy từ số tiền nhập và log của số tiền |
| card4, card6, P_emaildomain | Mỗi cột khớp 1.000/1.000 | Mẫu đã được lọc để có dữ liệu hợp lệ cho bản thử |
| card_freq | Khớp 1.000/1.000 | Với ánh xạ một-một giả lập trên mẫu này. Trong hệ thống thật, Card_ID offline là tổ hợp nhiều trường ẩn danh, chưa chứng minh tương đương số thẻ |
| hour_of_day, day_of_week | Mỗi cột khác 1.000/1.000 | Offline tính từ thời gian tương đối. Online để thiếu vì không biết thời điểm lịch gốc |
| card1_amt_mean, amt_to_mean_card1 | Mỗi cột khác 530/1.000; cả hai thiếu ở 470 | Online để thiếu vì chưa có ánh xạ card1 |
| card1_amt_std, amt_to_std_card1 | Mỗi cột khác 356/1.000; cả hai thiếu ở 644 | Online để thiếu vì chưa có ánh xạ card1 |

Offline coi các giao dịch có cùng `TransactionDT` là đồng thời. Online xử lý các yêu cầu theo thứ tự ghi SQLite. Hai cách có thể khác khi cùng một nhóm có giao dịch cùng thời điểm, dù không xảy ra sai khác `card_freq` trong mẫu này.

Cùng một Student được chạy trên hai bộ giá trị. Chênh lệch tuyệt đối trung bình giữa hai điểm là **0,01232**, tương đương khoảng **1,23 điểm phần trăm**. Có **279/1.000** giao dịch chênh lệch điểm lớn hơn 0,01, tức hơn một điểm phần trăm. Đây là chênh lệch đầu vào và điểm, không phải tỷ lệ sai hay phép đánh giá độ chính xác.

## Chuỗi thanh toán giả lập

Gửi 6 yêu cầu $50 cùng thẻ, Visa, Credit và miền `gmail.com`. Mỗi yêu cầu được ghi nhận sau khi tính feature. Không nhập hay chọn trước quyết định:

| Lần | Số yêu cầu cùng thẻ trước đó | Điểm Student |
| --- | ---: | ---: |
| 1 | 0 | 8,2808% |
| 2 | 1 | 8,1433% |
| 3 | 2 | 8,1433% |
| 4 | 3 | 8,1433% |
| 5 | 4 | 8,1433% |
| 6 | 5 | 8,1433% |

Điểm thay đổi giữa lần đầu và lần thứ hai trong chuỗi này, sau đó giữ nguyên. Mô hình cây có thể trả cùng điểm cho nhiều giá trị feature. Trung bình $50 theo lịch sử thẻ được trang hiển thị nhưng Student hiện không nhận giá trị đó. Các yêu cầu này không có nhãn gian lận thực tế, vì vậy chuỗi chỉ minh họa luồng và phản ứng của mô hình.

## Kết luận và phần cần giải quyết

Bản thử ghi và đọc lịch sử theo thẻ giả lập được. Student hiện vẫn nhận 6 feature thời gian/thống kê ở dạng thiếu, khác với dữ liệu dùng khi huấn luyện. Chưa đủ cơ sở sử dụng điểm Student hiện tại để quyết định duyệt, OTP hoặc chặn.

Không thể khẳng định có thể loại bỏ nhóm card1 mà vẫn đạt yêu cầu nghiệp vụ. Thí nghiệm trước ghi nhận PR-AUC giảm khi bỏ các feature đó, nhưng chưa có ngưỡng chất lượng được thống nhất. Hướng kiểm tra tiếp là huấn luyện ứng viên từ đúng tập thông tin bản thử thực sự có, kiểm tra nhiều khoảng thời gian và đánh giá lại trên dữ liệu phù hợp. Không tự thay thời gian tương đối hoặc card1 bằng thông tin khác mà chưa chứng minh tương thích.

Chạy lại bằng `.venv/Scripts/python.exe -X utf8 scripts/compare_stateful_features.py`. File kết quả máy đọc được lưu tại `reports/stateful_feature_parity.json`. Script tạo SQLite tạm, không sửa lịch sử giao dịch người dùng.
