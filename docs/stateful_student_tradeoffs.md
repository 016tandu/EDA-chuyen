# Thí nghiệm tiếp theo cho Student

Thí nghiệm so sánh 12 cấu hình Student trên dữ liệu IEEE-CIS. Mục tiêu là kiểm tra tác động của Distillation và của các nhóm đặc trưng, không chọn mô hình triển khai.

## Cách thực hiện

- Teacher đã được huấn luyện trước ngày 90. Student học trên ngày 90 đến dưới 120. Điểm Teacher dùng để dạy Student là dự đoán trên giai đoạn Teacher chưa dùng để huấn luyện.
- Ngày 120 đến dưới 135 dùng để dừng huấn luyện. Ngày 135 đến dưới 150 dùng để so sánh cấu hình và khảo sát ngưỡng, gồm 39.533 giao dịch với 1.299 nhãn gian lận.
- Thử bốn trọng số điểm Teacher: 0, 0,25, 0,5, 0,75. Mục tiêu huấn luyện là `(1 - w) * nhãn thật + w * điểm Teacher`. Giá trị 0 là Student chỉ học nhãn.
- So sánh ba nhóm feature: toàn bộ 12 feature của PoC, bỏ bốn thống kê/tỷ lệ theo card1, và chỉ giữ số tiền, mạng thẻ, loại thẻ, miền email.
- Ngày từ 150 trở đi đã được xem trong PoC trước. Thí nghiệm này không dùng khoảng đó và không coi nó là tập test cuối chưa từng xem.

## Kết quả theo nhóm feature

Bảng ghi Student chỉ học nhãn, cùng điều kiện huấn luyện và cùng khoảng thời gian so sánh:

| Feature | PR-AUC / average precision | ROC-AUC |
| --- | ---: | ---: |
| 12 feature PoC | 0,1603 | 0,7511 |
| Bỏ thống kê/tỷ lệ theo card1 | 0,1231 | 0,7188 |
| Chỉ thông tin giao dịch hiện tại | 0,1215 | 0,7168 |

Thống kê card1 giúp xếp hạng trên dữ liệu nghiên cứu trong lần thử này. Ý nghĩa và nguồn dữ liệu online của card1 chưa được xác nhận, nên kết quả không chứng minh có thể tái tạo lợi ích đó trong Payment UI. Ngay cả Card_ID là proxy ẩn danh, không phải định danh thẻ thật đã xác minh. Mã thời gian là tương đối, chưa thể xem giờ/thứ là giờ lịch thực.

## Kết quả Distillation

Với đủ 12 feature PoC, Student học nhãn đạt PR-AUC 0,1603. Bốn cấu hình với trọng số Teacher 0,25, 0,5, 0,75 lần lượt đạt 0,1530, 0,1532, 0,1492. Đây là một lần thử với một Teacher, seed và một khoảng thời gian so sánh. Kết quả chưa chứng minh Distillation làm tăng PR-AUC. Bảng này không phủ định khả năng Distillation hữu ích ở ngưỡng hoặc phép đo khác.

Ví dụ tại ngưỡng đánh dấu khoảng 10% giao dịch có điểm cao nhất, Student học nhãn đánh dấu 537/1.299 giao dịch gian lận và 3.417/38.234 giao dịch hợp lệ. Student trọng số Teacher 0,5 đánh dấu 547/1.299 giao dịch gian lận và 3.407/38.234 giao dịch hợp lệ. Đây là chênh lệch nhỏ trong một khoảng dữ liệu, chưa kiểm định độ ổn định.

## Đánh đổi ngưỡng của Student học nhãn với 12 feature

| Tỷ lệ giao dịch được đánh dấu | Gian lận được đánh dấu | Giao dịch hợp lệ bị đánh dấu |
| --- | ---: | ---: |
| Khoảng 5% | 377/1.299 (29,02%) | 1.600/38.234 (4,18%) |
| Khoảng 10% | 537/1.299 (41,34%) | 3.417/38.234 (8,94%) |
| Khoảng 20% | 722/1.299 (55,58%) | 7.185/38.234 (18,79%) |

Ngưỡng được lấy theo phân vị điểm trên chính khoảng so sánh. Do đó đây là khảo sát và có thể lạc quan, không phải ngưỡng đã xác nhận để vận hành. Giá trị điểm trùng nhau có thể khiến tỷ lệ thực tế hơi khác tỷ lệ mục tiêu. “Đánh dấu” chỉ là vượt một ngưỡng, không đồng nghĩa giao dịch đã bị chặn hay được xử lý OTP, và không giả định OTP luôn ngăn gian lận.

## Kiểm tra khả năng tính feature

Kiểm thử so sánh công thức offline với một phép tính tham chiếu độc lập duyệt lịch sử trước thời điểm hiện tại, bao gồm giao dịch cùng thời điểm. Các giá trị đếm, trung bình, độ lệch chuẩn và tỷ lệ khớp trên bộ dữ liệu kiểm thử nhỏ. Đây chưa phải kiểm thử với một feature engine online thực tế, chưa xác minh định danh proxy và chưa đo phân phối mô phỏng so với IEEE-CIS.

Thời gian tạo feature, lưu sự kiện, xử lý giao dịch đồng thời và khôi phục trạng thái chưa được triển khai. Teacher vẫn chứa đặc trưng ẩn danh chưa xác minh khả dụng. Cần lặp thí nghiệm ở các khoảng thời gian khác, giữ một tập đánh giá cuối phù hợp, xác lập tiêu chí nghiệp vụ và kiểm tra tính tương thích feature trước khi quyết định mô hình. Nếu thực hiện Phase 3, cần dành dữ liệu hiệu chuẩn riêng và đánh giá lại coverage khi phân phối thay đổi.

Chạy lại: `.venv/Scripts/python.exe -X utf8 scripts/explore_student_tradeoffs.py`. Script dùng `models/poc_teacher.txt`, tạo bởi `scripts/run_stateful_poc.py`, và lưu toàn bộ ngưỡng cùng 12 cấu hình vào `reports/stateful_student_tradeoffs.json`. Không thay mô hình đang chạy.
