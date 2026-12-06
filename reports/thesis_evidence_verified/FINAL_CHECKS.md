# Kiểm tra bàn giao

Đã tính lại các minh chứng chính 1–7, với hình 7 tách thành 7a–7d. Khảo sát phụ OTP 2% dừng vì thiếu định nghĩa tỷ lệ và chi phí tương ứng. Chưa xác nhận toàn bộ phạm vi yêu cầu, do phần khảo sát này còn thiếu.

## Hình sử dụng

| Minh chứng | Tệp PNG | Dữ liệu |
| --- | --- | --- |
| 1 | 01_du_lieu_goc.png | 01_shapes.json và 01_*_head_all_columns.csv |
| 2 | 02_phan_bo_nhan.png | 02_label_counts.csv |
| 3 | 03_chia_tap.png | 03_splits.csv |
| 4 | 04_features_reviewed.png | 04_features_head_440.csv |
| 5 | 05_phan_vi_hieu_chuan.png | 05_calibration_predictions.csv |
| 6 | 06_luoi_mo_rong.png | grid_costs.csv, computed_results.json |
| 7a | 07a_confusion.png | 07a_confusion.csv, 07_test_predictions.csv |
| 7b | 07b_coverage.png | 07b_coverage.csv, 07_test_predictions.csv |
| 7c | 07c_decisions.png | 07c_decisions.csv, 07_test_predictions.csv |
| 7d | 07d_latency.png | 07d_latency.csv, 07d_latency_requests.csv |

Mỗi PNG có SVG cùng tên. Các script figure_1.py đến figure_7d.py gọi trình dựng hình từ dữ liệu số xuất ra. reproduce_all.py chứa toàn bộ bước tính lại từ dữ liệu gốc và mô hình. audit_exports.py đối chiếu kết quả với artifact trước đó và sửa riêng cách trình bày hình 4.

## Kiểm tra đã thực hiện

- Đối chiếu ma trận nhầm lẫn, phân vị, phân bố quyết định và coverage làm tròn với báo cáo đã lưu. Tất cả khớp. Kết quả chi tiết trong artifact_comparison.json.
- Kiểm tra lại SHA-256 nguồn sau khi chạy. Tất cả nguồn trong manifest giữ nguyên.
- Đọc metadata DPI và parse SVG. Cả 12 PNG chính và phụ có 300 DPI, SVG tương ứng đọc được. Xem file_validation.json.
- Kiểm tra trực quan toàn bộ PNG, gồm các bảng và biểu đồ, qua bản ghép visual_review_01_05.jpg, visual_review_04_07.jpg và mở riêng hình tổng hợp. Hình 4 ban đầu có tiêu đề cột sát nhau; hình 04_features_reviewed có ngắt dòng và khoảng cách phù hợp. Giữ lại hình cũ để truy vết. Dùng bản reviewed khi đưa vào khóa luận.
- Thử chạy render_figure.py với mã 7b thành công. Bản dựng lại nằm trong rerendered.

## Sự cố và giới hạn

Tiến trình tính toán đã ghi đủ dữ liệu, hình và dòng Run finished vào execution.log, sau đó thoát mã 1 do Windows không in được tiếng Việt ở lệnh print cuối cùng (UnicodeEncodeError, cp1252). Đã sửa script tái lập để dùng UTF-8 cho stdout. Không chạy lại toàn bộ phép đo chỉ để thay trạng thái console. Các tệp được kiểm tra độc lập sau sự cố; script dựng lại và kiểm tra tệp đều thoát mã 0.

Pandas cảnh báo biểu diễn thiếu NaN/None khi so CSV với Parquet. FastAPI phát cảnh báo deprecated về TestClient. Đây là cảnh báo thư viện, chưa làm thất bại kiểm tra số liệu.

Coverage thực nghiệm OOT là 94,2663% cho hợp lệ và 93,9366% cho gian lận, đều dưới mục tiêu danh định 95%. Hình mô tả đúng kết quả quan sát. Pipeline có thống kê nhóm trước chia tập và dùng tập hiệu chuẩn cho early stopping, nên cần nêu giới hạn khi trình bày bảo đảm thống kê.

Cực tiểu lưới mở rộng vẫn tại biên t2=1. Không có bằng chứng thực nghiệm hỗ trợ phát biểu cực tiểu đã vào nội miền.

Độ trễ mới trên 60 yêu cầu gồm wall mean 197,612 ms, p99 275,993 ms; core mean 44,8675 ms, p99 80,3753 ms. Với phạm vi đo này, kết quả chưa đạt mốc p99 40 ms của kiểm thử Stage 3 cũ. Hai phép đo khác tuyến, công việc xử lý và thời điểm đo; không thay thế số liệu cũ bằng số mới trong luận văn.
