# Hướng dẫn demo thanh toán

Xem tài liệu Word `Huong_dan_demo_thanh_toan.docx` tại thư mục gốc để có hướng dẫn đầy đủ và giới hạn của kết quả.

Chạy `.\.venv\Scripts\python.exe -m uvicorn src.entrypoint.api.app:app --host 127.0.0.1 --port 8000`, mở http://127.0.0.1:8000/dashboard và chọn Giao dịch mới.

Cả ba ví dụ dùng email demo@gmail.com, hạn 12/29 và CVC 123. Đây là thẻ giả lập, không dùng thẻ thật.

| Thẻ giả lập | USD | Mạng | Kết quả kiểm thử |
| --- | ---: | --- | --- |
| 4242 4242 4242 4242 | 39.00 | Visa | Duyệt |
| 5555 5555 5555 4444 | 445.00 | Mastercard | OTP |
| 5555 5555 5555 2222 | 47.22 | Mastercard | Chặn |

Thẻ giả lập liên kết với bản ghi kiểm thử tương ứng 3482916, 3482910 và 3484630. Hệ thống lấy đặc trưng từ bản ghi, thay số tiền, miền email và mạng thẻ theo form và tính lại các đặc trưng số tiền. Nhãn gốc chỉ mô tả giao dịch gốc. Với số thẻ khác, hệ thống dùng dữ liệu mặc định và nhiều trường thiếu.

Kết quả được mô hình tính khi thanh toán. Chọn **Xem kết quả trên dashboard** để xem điểm, ngưỡng, giải thích và nguồn dữ liệu. Với OTP, mã đúng là 123456. Đợi 10 giây nếu quy tắc tần suất chặn do gửi quá nhanh.

Số liệu đánh giá trong báo cáo giả định OTP chặn được gian lận. Pipeline hiện tính một số thống kê nhóm trước khi chia tập theo thời gian, có thể gây rò rỉ thông tin tương lai. Không dùng ba mẫu chọn trước làm bằng chứng về độ chính xác tổng thể.
