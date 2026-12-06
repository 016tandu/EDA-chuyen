# Kiểm định minh chứng khóa luận

Ngày 03/12/2026. Các CSV gốc, mô hình, cấu hình, hàm chi phí và kết quả thực nghiệm trước đó được giữ nguyên. Số liệu mới được lưu riêng trong thư mục này.

## Truy xuất và tái lập

sources.json ghi kích thước và SHA-256 của dữ liệu, mô hình, cấu hình và mã nguồn. environment.json ghi phiên bản thư viện, Git và lệnh chạy. execution.log ghi quá trình chạy. reproduce_all.py chứa quy trình tính lại. Đổi biến OUT sang thư mục mới để chạy lại mà giữ kết quả lần này. Script từ chối chạy khi đã tồn tại execution.log. render_figure.py nhận mã 1–6 hoặc 7a–7d để dựng lại từ CSV, ghi vào rerendered và từ chối ghi đè.

## 1. CSV gốc — xác minh

Đọc bằng pandas.read_csv từ data/raw/train_transaction.csv và train_identity.csv. Bảng giao dịch có 590.540 dòng × 394 cột; bảng định danh có 144.233 dòng × 41 cột. Hai CSV 01_*_head_all_columns giữ toàn bộ cột của năm dòng đầu. Hình chọn một số cột để đọc được.

Đối chiếu toàn bộ CSV và Parquet bằng pandas.testing.assert_frame_equal, bỏ khác biệt dtype, dung sai số 1e-12. Phép kiểm tra thành công. Pandas phát cảnh báo vì giá trị thiếu có biểu diễn NaN và None. Kết quả xác minh tính tương đương của hai bản dữ liệu cục bộ.

## 2. Nhãn — xác minh

Đếm trực tiếp CSV. Hợp lệ 569.877, gian lận 20.663; tổng 590.540. Tỷ lệ gian lận xấp xỉ 3,499%. Dữ liệu vẽ nằm trong 02_label_counts.csv.

## 3. Chia tập — xác minh

Gọi prepare_time_splits trong src/usecase/feature_engineering.py. Day = TransactionDT / 86400.

| Tập | Khoảng | Giao dịch | Gian lận |
| --- | --- | ---: | ---: |
| Huấn luyện | Day < 120 | 410.601 | 14.419 |
| Hiệu chuẩn | 120 ≤ Day < 150 | 85.303 | 2.962 |
| Kiểm thử OOT | Day ≥ 150 | 94.636 | 3.282 |

Khớp số liệu mục 3.2 trong report/chapters/03_methodology.typ. CSV 03_splits giữ kết quả chưa làm tròn.

## 4. Tiền xử lý — tái lập với giới hạn phương pháp

Gọi load_raw_parquet, engineer_magic_uid, engineer_group_aggregations của pipeline hiện hành. Kiểm tra get_feature_columns bằng đúng danh sách có thứ tự của metadata. Kết quả có 440 đầu vào. 04_features_head_440.csv lưu năm dòng đủ 440 cột, 04_feature_names.json lưu danh sách tên.

Pipeline tính thống kê nhóm trên toàn dữ liệu trước khi chia tập, có nguy cơ dùng thông tin tương lai. Tập hiệu chuẩn cũng được dùng cho early stopping theo luận văn. Tái lập được các con số chưa chứng minh tính độc lập cần thiết cho bảo đảm conformal. Lần kiểm định giữ nguyên phương pháp hiện hành.

## 5. Hiệu chuẩn — tái lập

Nạp models/baseline_lightgbm/model.joblib, dùng thứ tự cột và categorical metadata để dự đoán 85.303 dòng hiệu chuẩn. Tính s0=p(x), s1=1-p(x), alpha mỗi lớp 0,05. Dùng phân vị ceil((n+1)*(1-alpha))/n và np.quantile như mã gốc.

Q0 = 0,05451282717588382; Q1 = 0,992580767571713, khớp artifact đã lưu. 05_calibration_predictions.csv lưu ID, nhãn, số tiền, xác suất và điểm bất tương thích từng mẫu. Trên trục p(x), ranh giới của lớp gian lận là 1−Q1. Hình biểu diễn Q1 riêng trên trục s1.

## 6. Lưới — tái lập; OTP 2% chưa đủ định nghĩa

Gọi nguyên ConformalEngine._find_optimal_cost_thresholds. Lưới gốc 30×30, t1 trong [0,005; 0,15], t2 trong [0,30; 0,90]. Kết quả t1=0,005, t2=0,90, chi phí 19.334,379 USD.

Chạy cùng thân hàm, chỉ thay mảng ứng viên bằng lưới mở rộng t1 trong [0; 0,15] và t2 trong [0,30; 1]. Ma trận chi phí được tính và đối chiếu độc lập. Kết quả t1=0,003, t2=1,0, chi phí 15.498,864 USD. **Cực tiểu vẫn ở biên trên.** Đây là cực tiểu trên lưới khảo sát. grid_costs.csv và computed_results.json lưu chi phí và kết quả. Mô hình đang phục vụ giữ cấu hình cũ.

Hàm chi phí giả định OTP chặn gian lận thành công. OTP gian lận tốn 0,5 USD, chặn trực tiếp tốn 1 USD; OTP hợp lệ tốn 0,2 USD, chặn nhầm tốn 5 USD. Chuyển từ chặn sang OTP giảm chi phí của cả hai lớp theo giả định này, nên nghiệm ở biên trên phù hợp cấu trúc hàm chi phí.

**Dừng riêng khảo sát OTP 2%.** Chưa có nguồn định nghĩa 2% là tỷ lệ gian lận vượt OTP, thất bại xác thực, bỏ cuộc hay tỷ lệ chuyển OTP. Cần xác định sự kiện và tổn thất của sự kiện trước khi tạo thí nghiệm riêng.

## 7. Kết quả OOT và độ trễ

Các hình 7a–7c tính lại từ 94.636 dòng kiểm thử, dùng ngưỡng đã lưu t1=0,005 và t2=0,9. 07_test_predictions.csv giữ đầu ra từng dòng. Ma trận baseline dùng ngưỡng 0,5. Coverage là tỷ lệ prediction set chứa nhãn thật từng lớp. Bảng quyết định tách duyệt, chuyển OTP, chặn trực tiếp theo nhãn thực. Chuyển OTP chưa chứng minh kết quả xác thực hay gian lận đã ngăn chặn.

Hình tổng hợp 07_ket_qua_cuoi dùng độ trễ cũ từ test_script_log/stage3_summary.json, trường criteria.AC-6. Đây là artifact cũ. Stage 3 có overall_passed=false dù riêng AC-6 báo đạt.

Hình 7d đo mới qua FastAPI TestClient. Bỏ năm yêu cầu làm nóng, giữ 60 yêu cầu được chấm, cách nhau 2,1 giây để tuân thủ luật tần suất. 07d_latency_requests.csv giữ từng phép đo. wall_ms gồm ASGI, suy luận, SHAP, ghi hồ sơ và tuần tự hóa; core_ms là latency_ms API ghi. Phép đo chưa gồm đường truyền mạng hay trình duyệt.

## Hoàn tất kiểm tra

FINAL_CHECKS.md ghi đối chiếu số liệu, tình trạng tiến trình và kiểm tra trực quan sau khi chạy xong. Khảo sát OTP 2% còn thiếu định nghĩa.
