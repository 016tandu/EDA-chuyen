# Yêu cầu chỉnh sửa gửi Agent tạo minh chứng

Trạng thái nghiệm thu: **NEEDS_REVISION**. Số liệu độc lập đều khớp; không có yêu cầu thay đổi kết quả nghiên cứu.

## A1, mức trung bình: bảo đảm đọc được hình trên trang khóa luận

Áp dụng cho 01, 03, 04_features_reviewed, 05, 06, 07a–07d; áp dụng thêm hình tổng hợp 07 nếu dùng. Giữ hình 02 hiện tại. Bản 04 cũ đã được đánh dấu thay thế, không cần xóa hay sửa để che lịch sử.

Với trang A4 và vùng nội dung rộng 16 cm của template hiện hành, chữ bảng chỉ còn khoảng 4,24–5,89 pt, một số legend/chú thích khoảng 3,81 pt. Xem `AUDIT_REPORT.md: mục 5`, `COMPARISON_RESULTS.json:visual_metadata` và các bản xem trong `visual/`. Mã liên quan: `reproduce_all.py:31`, `:43`, các figsize tại `:78`, `:105`, `:114`, `:133`, `:178`, `:197`, `:244`; `audit_exports.py:42`.

Đề nghị thực hiện:

1. Xuất bản mới ở chiều rộng dự định dùng trong luận văn; tăng chữ, thu gọn canvas hoặc tách bảng/biểu đồ. Có thể dùng bảng Typst cho các bảng số nhỏ. Không bắt buộc đổi màu hay thay phong cách.
2. Đặt ghi chú dài vào caption nếu cần, nhưng giữ rõ nguồn, giả định OTP, ý nghĩa Q0/Q1, ngưỡng chính sách và phạm vi timing.
3. Xem PDF ở 100% kích thước trang. Giá trị chính, trục và legend phải đọc được không cần zoom. Mốc 8 pt cho chữ quan trọng là gợi ý thực hành, không phải quy định trường đã được xác minh. Nếu dùng trang lớn hơn hoặc bố cục khác, cung cấp mẫu chèn chứng minh đủ đọc.
4. Bàn giao PNG/SVG mới cùng bản preview ở kích thước cuối. Giữ nguyên CSV/JSON và xác nhận số liệu, ba đường phân vị, màu heatmap, dấu cực tiểu không đổi.

Không đổi mô hình, preprocessing, hàm chi phí hay ngưỡng phục vụ để làm đẹp kết quả. Không sửa coverage lên 95%, không biến chuyển OTP thành outcome ngăn chặn, không thay latency lịch sử bằng timing tuyến khác. Không tự tạo thí nghiệm OTP 2% khi chưa có định nghĩa được cung cấp.

Các hạn chế B và đề xuất C trong báo cáo không phải yêu cầu sửa bắt buộc của lần nghiệm thu minh chứng này.
