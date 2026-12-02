# Bản thử lịch sử giao dịch và Student

## Chạy và thử

Chạy `.venv/Scripts/python.exe -X utf8 scripts/run_stateful_poc.py` nếu chưa có `models/poc_student_labels.txt`. Sau đó chạy:

```powershell
.\.venv\Scripts\python.exe -m uvicorn src.entrypoint.api.app:app --host 127.0.0.1 --port 8000
```

Mở `http://127.0.0.1:8000/stateful`, hoặc chọn **Thử lịch sử Student** trên dashboard. Nhập email và thẻ giả lập, loại thẻ, số tiền, hạn và CVC giả lập. Không nhập thông tin thẻ thật.

Ví dụ, nhập email `demo@example.com`, thẻ `4242 4242 4242 4242`, Visa, Credit, hạn `12/29`, CVC `123`. Gửi $50, rồi gửi $100 với cùng email và thẻ. Trước giao dịch thứ hai, trang hiển thị một giao dịch theo thẻ, một giao dịch theo email và trung bình theo thẻ là $50. Tắt và khởi động lại backend, mở lại trang và gửi tiếp để kiểm tra lịch sử còn được lưu.

Trang trả điểm của Student PoC học từ nhãn, chưa hiệu chuẩn cho dữ liệu giả lập. Bản thử chưa ra quyết định duyệt, OTP hoặc chặn và không thực hiện thanh toán thật.

## Dữ liệu lưu và tính năng đang kiểm tra

Dữ liệu nằm trong `data/stateful/payments.sqlite3`, đã được loại khỏi Git. Có thể đổi nơi lưu bằng biến môi trường `STATEFUL_POC_DB` trước khi khởi động. Lịch sử hiển thị 50 yêu cầu gần nhất, lịch sử đầy đủ vẫn dùng để tính các giá trị trước giao dịch.

Mỗi yêu cầu được lưu cùng snapshot feature và điểm. Số thẻ, email đầy đủ, hạn thẻ và CVC không được lưu trực tiếp. Hệ thống lưu mã băm SHA-256 của số thẻ và email để gom nhóm. Đây là định danh giả lập cho môi trường thử, không dùng thông tin thanh toán thật. Mọi yêu cầu được ghi thành công đều được tính vào lịch sử, không phân biệt kết quả vì bản thử chưa xác minh thanh toán.

- `card_freq` là số yêu cầu trước đó có cùng số thẻ giả lập. Email được dùng để hiển thị thêm số yêu cầu trước theo khách hàng giả lập.
- Trung bình số tiền theo thẻ hiển thị trên trang để kiểm tra lịch sử. Giá trị này chưa được đưa vào Student.
- Số tiền, log số tiền, mạng thẻ, loại thẻ và miền email lấy từ form. Student được gửi thêm `card_freq`.
- `hour_of_day`, `day_of_week`, các thống kê và tỷ lệ theo `card1` được gửi dưới dạng thiếu. Chưa có ánh xạ được xác minh giữa giờ tương đối và `card1` IEEE-CIS với dữ liệu demo.
- `card_freq` online theo số thẻ giả lập chưa được chứng minh tương đương Card_ID ghép từ các trường IEEE-CIS. Điểm Student không được coi là dự báo đã xác thực cho dữ liệu mô phỏng.

Các yêu cầu đồng thời được ghi tuần tự trong một giao dịch SQLite. Cùng mã yêu cầu và cùng nội dung được trả lại kết quả trước, không ghi hai lần. Nếu gửi lại cùng mã với nội dung khác, API trả lỗi 409. Giao diện giữ mã khi lỗi kết nối để có thể thử lại, và tạo mã mới sau khi nhận được kết quả.

Kiểm thử `tests/test_stateful_store.py` kiểm tra khởi tạo lại ứng dụng, lịch sử, gửi trùng, gửi đồng thời và không lưu trực tiếp số thẻ. Các kiểm thử này chưa chứng minh dữ liệu mô phỏng có cùng phân phối hoặc feature online tương thích về ngữ nghĩa với dữ liệu huấn luyện.
