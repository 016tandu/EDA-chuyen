# Phase 1–2: Phân tích đặc trưng và thí nghiệm Student

Đây là Proof of Concept nghiên cứu trên IEEE-CIS. Chưa tích hợp Student vào API thanh toán, chưa có Digital Twin và chưa chứng minh phân phối mô phỏng giống dữ liệu thật.

## Nguyên tắc thời gian

Hàm `add_causal_features` tính thống kê từ những giao dịch có `TransactionDT` nhỏ hơn giao dịch hiện tại. Các giao dịch trùng thời gian được coi là đồng thời và không nhìn thấy nhau. Mã giao dịch chỉ dùng để sắp xếp ổn định, không làm thay đổi lịch sử tại cùng thời điểm.

| Đặc trưng Student | Offline IEEE-CIS | Điều kiện cần để xây dựng online |
| --- | --- | --- |
| TransactionAmt, log_TransactionAmt | Số tiền hiện tại và log1p | Số tiền tại thời điểm gửi |
| card4, card6 | Mạng thẻ và loại thẻ | Cổng thanh toán cung cấp cùng nhóm giá trị |
| P_emaildomain | Miền email | Miền email được thu thập và chuẩn hóa tương đương |
| hour_of_day, day_of_week | Tính từ TransactionDT tương đối | Cần định nghĩa lịch và múi giờ tương thích. IEEE-CIS không công bố thời điểm gốc thực tế |
| card_freq | Số giao dịch có Card_ID proxy trước thời điểm này | Cần định danh thẻ ổn định. Card_ID IEEE-CIS là tổ hợp ẩn danh, chưa chứng minh đại diện thẻ thật |
| card1_amt_mean, card1_amt_std | Trung bình và độ lệch chuẩn mẫu số tiền trước đó theo card1 | Cần một nhóm thẻ có cùng ý nghĩa với card1. Hiện chưa có ánh xạ được xác nhận |
| amt_to_mean_card1, amt_to_std_card1 | Tỷ lệ và độ lệch từ thống kê card1 trước đó | Cùng điều kiện như thống kê card1 |

Khi chưa có lịch sử, thống kê tương ứng được để thiếu. Giá trị thiếu của card1/Card_ID không được gộp thành lịch sử chung. Các đặc trưng proxy chỉ nhằm kiểm tra khả năng học trên dữ liệu nghiên cứu, không được coi là đã sẵn sàng triển khai online.

Không đưa vào Student các cột V/C/D ẩn danh, tọa độ, lần OTP thất bại, hay định danh IEEE-CIS dưới dạng giá trị trực tiếp. Chưa đủ bằng chứng để ánh xạ những cột đó với nguồn online.

## Thiết kế thí nghiệm

- Teacher được chọn số vòng bằng dữ liệu trước ngày 75 và kiểm tra ngày 75 đến dưới 90, sau đó huấn luyện lại trên toàn bộ dữ liệu trước ngày 90.
- Student được huấn luyện trên ngày 90 đến dưới 120. Điểm Teacher dùng để chưng cất được tạo cho giai đoạn này, sau toàn bộ dữ liệu Teacher đã học.
- Cả hai Student dùng cùng 12 đặc trưng. Student cơ sở học nhãn thực. Student distillation học mục tiêu `0.5 * nhãn + 0.5 * điểm Teacher`, bằng LightGBM cross-entropy.
- Hai Student chọn số vòng trên ngày 120 đến dưới 135, dựa vào log loss với nhãn thực. Test từ ngày 150 trở đi được giữ riêng. Ngày 135 đến dưới 150 chưa được dùng.
- Teacher được so sánh trên test nhưng có nhiều đặc trưng và giai đoạn huấn luyện khác Student. Đây là mốc tham khảo, không phải một so sánh năng lực công bằng hoàn toàn.
- ROC-AUC, average precision (PR-AUC) và Brier đánh giá điểm. Precision, recall, F1 và ma trận nhầm lẫn dùng ngưỡng minh họa 0,5, chưa phải chính sách thanh toán.

Chạy `.venv/Scripts/python.exe -X utf8 scripts/run_stateful_poc.py`. Kết quả lưu ở `reports/stateful_poc_metrics.json` và mô hình PoC ở `models/poc_*.txt`. Những tệp này không thay mô hình hiện đang phục vụ ứng dụng.

## Giới hạn cần kiểm chứng tiếp

Teacher vẫn sử dụng các đặc trưng gốc IEEE-CIS có ý nghĩa ẩn danh. Chưa có bằng chứng mọi cột này sẵn có trước khi quyết định thanh toán. Các proxy định danh có thể gộp nhiều người hoặc tách một người thành nhiều nhóm. Không coi hồ sơ IEEE-CIS là khách hàng thật được xác minh.

PoC chưa có feature engine online, kiểm thử tương đương offline/online, Digital Twin, hiệu chuẩn lại Mondrian hay đánh giá dịch chuyển phân phối. Không thể suy ra Student đã sẵn sàng triển khai hoặc tự động đạt ba kết quả demo từ kết quả test này. Trước khi đi tiếp cần chốt nguồn và định nghĩa feature khả dụng, đo chênh lệch train–inference, đánh giá vận hành và hiệu chuẩn lại trên dữ liệu phù hợp.

## Kết quả lần chạy hiện tại

Ngày 1/12/2026, tập test gồm 94.636 giao dịch, trong đó 3.282 có nhãn gian lận. Chỉ số được tính từ điểm dự đoán trên tập test.

| Mô hình | ROC-AUC | Average precision | Brier | Recall ở ngưỡng 0,5 |
| --- | ---: | ---: | ---: | ---: |
| Teacher | 0,8920 | 0,5036 | 0,02286 | 32,05% |
| Student học nhãn | 0,7447 | 0,1416 | 0,03179 | 1,61% |
| Student distillation | 0,7594 | 0,1476 | 0,03159 | 0,98% |

Ở lần chạy này, Student distillation tăng average precision khoảng 0,0061 so với Student học nhãn. Đồng thời recall tại ngưỡng 0,5 giảm từ 53 xuống 32 giao dịch gian lận được phát hiện trong 3.282 giao dịch gian lận. Ngưỡng 0,5 chỉ để đối chiếu, không đại diện cho chính sách duyệt/OTP/chặn. Không có ngưỡng Student nào đã được chọn hoặc hiệu chuẩn trong PoC.

Student còn cách xa Teacher, đặc biệt theo average precision. Cả hai Student có recall thấp ở ngưỡng minh họa. Chưa có tiêu chí chấp nhận định lượng được thỏa thuận và chưa đủ cơ sở kết luận chất lượng phù hợp để triển khai. Cần xem thêm precision/recall theo nhiều ngưỡng, chi phí và tỷ lệ OTP, cũng như kiểm tra feature online trước khi chọn hướng tiếp tục.
