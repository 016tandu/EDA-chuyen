// ==============================================================================
// CHƯƠNG 4: HIỆN THỰC VÀ ĐÁNH GIÁ
// ==============================================================================

= CHƯƠNG 4: HIỆN THỰC VÀ ĐÁNH GIÁ

== 4.1. Thiết lập môi trường thực nghiệm và Tiền xử lý dữ liệu
Toàn bộ các thực nghiệm trong đề tài được tiến hành trên môi trường máy tính Windows 11 với bộ xử lý đa nhân, trình quản lý môi trường `uv` và các thư viện tính toán khoa học hiệu năng cao: Polars, LightGBM, Scikit-Learn, PyArrow và FastAPI.

Bộ dữ liệu chuẩn IEEE-CIS Fraud Detection gồm $590,540$ dòng ($20,663$ giao dịch gian lận, chiếm $3.50\%$) và $434$ thuộc tính ban đầu. Để giảm dung lượng lưu trữ và tăng tốc độ nạp dữ liệu, pipeline tiền xử lý nén dữ liệu sang định dạng Apache Parquet với thuật toán nén `zstd` (`data/processed/train_transaction.parquet` và `train_identity.parquet`).

Để kiểm thử theo trình tự thời gian vận hành, `prepare_time_splits` phân chia dữ liệu theo `Day = TransactionDT / 86400` (182 ngày liên tục):
- *Tập huấn luyện (Training Set - $cal(D)_("train")$):* Ngày $< 120$ ($410,601$ giao dịch, $14,419$ gian lận, chiếm $3.51\%$).
- *Tập hiệu chuẩn (Calibration Set - $cal(D)_("calib")$):* Ngày $120$ đến $< 150$ ($85,303$ giao dịch, $2,962$ gian lận, chiếm $3.47\%$).
- *Tập kiểm thử độc lập (OOT Test Set - $cal(D)_("test")$):* Ngày $>= 150$ ($94,636$ giao dịch, $3,282$ gian lận, chiếm $3.47\%$).

Hệ thống kết hợp định danh Magic UID (`Card_ID` và `Client_UID` với `Card_Birth_Day = round(Day - D1, 1)`), các biến thời gian (`hour_of_day`, `day_of_week`) và các đặc trưng tổng hợp số tiền (`card_freq`, `client_freq`, `card1_amt_mean`, `card1_amt_std`, `amt_to_mean_card1`, `amt_to_std_card1`, `log_TransactionAmt`), hình thành vector gồm $440$ đặc trưng ($31$ cột phân loại) trong mô hình baseline (`models/baseline_lightgbm`). Song song đó, nhánh thử nghiệm PoC bổ sung mô-đun `src/usecase/causal_features.py` (`add_causal_features`) để tính đặc trưng nhân quả chỉ nhìn quá khứ và kho lưu trữ SQLite `src/adapter/stateful_store.py`.

#pagebreak()

== 4.2. Kết quả mô hình học máy cơ sở (Baseline LightGBM)
Mô hình đường cơ sở (`baseline_lightgbm` trong `src/usecase/baseline_model.py` và `scripts/train_baseline.py`) được huấn luyện với `num_leaves = 63`, `max_depth = -1`, `learning_rate = 0.05`, `feature_fraction = 0.8`, `bagging_fraction = 0.8`, `num_boost_round = 400` và `early_stopping_rounds = 30` (dừng sớm ở *$339$ cây quyết định*). Khi đánh giá trên tập kiểm thử ngoài thời gian OOT ($94,636$ giao dịch, trong đó có $3,282$ gian lận), mô hình đạt các chỉ số phân tách tổng thể:
- Diện tích dưới đường cong ROC (ROC-AUC): *$0.9108$*.
- Diện tích dưới đường cong Precision-Recall (PR-AUC): *$0.5454$*.
- Brier Score: *$0.022$*.

Tuy nhiên, nếu áp dụng quy tắc phân loại nhị phân truyền thống với ngưỡng chuẩn $tau = 0.5$ (`reports/metrics_baseline.json`), mô hình bộc lộ ma trận nhầm lẫn ($"TN" = 91,101$, $"FP" = 253$, $"FN" = 2,184$, $"TP" = 1,098$) kèm sự tổn thất tài chính nặng nề:
- Số vụ gian lận bị bỏ lọt (False Negatives): *2,184 giao dịch* (chỉ bắt được $1,098 / 3,282 = 33.46\%$ số vụ gian lận).
- Tổng thiệt hại tài chính theo `CostMatrix`: *392,641.78 USD*.

Điều này chứng minh rõ nét rằng một chỉ số ROC-AUC cao (trên 0.91) không đồng nghĩa với việc bảo vệ an toàn dòng tiền cho cổng thanh toán nếu thiếu cơ chế phân luồng chi phí bất đối xứng.

#pagebreak()

== 4.3. Kết quả định chuẩn Mondrian Conformal Prediction
Áp dụng thuật toán Mondrian Conformal Prediction tại mức ý nghĩa danh nghĩa $alpha = 0.05$ (độ tin cậy toán học mong đợi $1 - alpha = 95.0\%$) trên $85,303$ giao dịch hiệu chuẩn ($82,341$ hợp lệ, $2,962$ gian lận), hệ thống tính toán được các giá trị phân vị thực nghiệm (`models/conformal_artifacts.json`):
$ hat(q)_0 = 0.0545, quad hat(q)_1 = 0.9926 $

Khi kiểm chứng độc lập trên $94,636$ giao dịch của tập kiểm thử OOT (`reports/metrics_conformal.json`), tỷ lệ bao phủ thực nghiệm (Empirical Coverage) thu được như sau:
- *Độ phủ trên lớp giao dịch hợp lệ ($Y = 0$):* *94.27%* (sai số $0.73\%$ so với mức danh nghĩa $95.0\%$).
- *Độ phủ trên lớp giao dịch gian lận ($Y = 1$):* *93.94%* (sai số $1.06\%$ so với mức danh nghĩa $95.0\%$).

Kết quả này khẳng định khung Mondrian đã bảo vệ hiệu quả độ phủ cục bộ của lớp thiểu số (gian lận), không bị lấn át bởi lớp đa số hợp lệ.

#pagebreak()

== 4.4. Đánh giá hiệu quả kinh tế của cơ chế phân loại 3 ngã rẽ (3-Way Triage)
Với cặp ngưỡng tối ưu chi phí $tau_1^* = 0.0050$ và $tau_2^* = 0.9000$ tìm được từ thuật toán Grid Search trên tập hiệu chuẩn, cơ chế phân loại 3 ngã rẽ ghi nhận kết quả định lượng trên tập kiểm thử OOT (`reports/metrics_conformal.json` và `reports/metrics_baseline.json`):

#v(0.2cm)

#figure(
  table(
    columns: (2.2fr, 2.0fr, 2.0fr, 1.8fr),
    align: (left + horizon, center + horizon, center + horizon, center + horizon),
    table.header(
      [*Tiêu chí đánh giá*],
      [*Baseline ($tau=0.5$)*],
      [*Conformal 3-Way Triage*],
      [*Mức độ cải thiện*]
    ),
    [Tổng tổn thất tài chính], [392,641.78 USD], [*21,456.57 USD*], [*Giảm 94.54%*],
    [Số vụ gian lận bị bỏ lọt], [2,184 giao dịch], [*127 giao dịch*], [*Giảm 94.18% FN*],
    [Tỷ lệ phát hiện/bắt giữ gian lận], [33.46% (1,098/3,282)], [*96.13% (3,155/3,282)*], [*+62.67 điểm %*],
    [Tỷ lệ duyệt tự động (Approve)], [98.57% (93,285 GD)], [44.22% (41,846 GD)], [45.67% khách thật mượt],
    [Tỷ lệ yêu cầu OTP (Step-Up 2FA)], [0.00% (Không hỗ trợ)], [55.13% (52,169 GD)], [49,587 thật / 2,582 gian lận],
    [Tỷ lệ chặn trực tiếp (Block)], [1.43% (1,351 GD)], [0.66% (621 GD)], [Chặn nhầm khách thật chỉ 0.05% (48 GD)]
  ),
  caption: [Bảng đối chiếu thực nghiệm trên 94,636 giao dịch OOT (`metrics_baseline.json` vs `metrics_conformal.json`)],
) <tab:financial_comparison>

#v(0.3cm)

Nhờ cơ chế định tuyến vùng bất định vào luồng xác thực 2 bước (Step-Up 2FA), tổng số giao dịch gian lận bị phát hiện/bắt giữ đạt *3,155 trên tổng số 3,282 giao dịch gian lận* (gồm $573$ ca chặn trực tiếp và $2,582$ ca điều hướng sang OTP 2FA, đạt tỷ lệ phát hiện *96.13%*), giảm tổn thất mô hình hóa từ `392,641.78` USD xuống `21,456.57` USD (tiết kiệm `371,185.21` USD) trong khi tỷ lệ chặn nhầm khách hàng hợp lệ giảm từ `253` ca xuống còn *`48` ca* ($0.05\%$ tổng khách hợp lệ).

#pagebreak()

== 4.5. Đánh giá hiệu năng và Cam kết độ trễ dịch vụ (Latency SLA Benchmark)
Các bộ kiểm thử tự động trong dự án xác nhận hệ thống đạt ngưỡng SLA vận hành ($p_99 < 40 "ms"$) cùng độ bao phủ kiểm thử đơn vị/tích hợp *34/34 bài test `pytest` PASS*:

#v(0.2cm)

#figure(
  table(
    columns: (2.2fr, 1.6fr, 1.5fr, 1.8fr),
    align: (left + horizon, center + horizon, center + horizon, center + horizon),
    table.header(
      [*Kịch bản & Chỉ số đo đạc*],
      [*Kết quả ghi nhận*],
      [*Mục tiêu SLA*],
      [*Nguồn log xác thực*]
    ),
    [Độ trễ trung bình (Mean, 60 req hỗn hợp)], [*$4.18 "ms"$*], [$< 25.0 "ms"$], [`stage3_summary.json` (PASS)],
    [Độ trễ phân vị 50 ($p_50$, 60 req hỗn hợp)], [*$1.92 "ms"$*], [$< 10.0 "ms"$], [`stage3_summary.json` (PASS)],
    [Độ trễ phân vị 90 ($p_90$, 60 req hỗn hợp)], [*$3.27 "ms"$*], [$< 20.0 "ms"$], [`stage3_summary.json` (PASS)],
    [Độ trễ đuôi $p_99$ (60 req hỗn hợp)], [*$35.89 "ms"$*], [$< 40.0 "ms"$], [`stage3_summary.json` (PASS)],
    [Độ trễ đuôi $p_99$ (25 GD kịch bản Dashboard)], [*$30.25 "ms"$*], [$< 40.0 "ms"$], [`stage4_summary.json` (PASS)],
    [Tỷ lệ ngắt sớm (Early Fast-Fail, Stage 4)], [*60.0%*], [Trên 20.0%], [`stage4_summary.json` (PASS)]
  ),
  caption: [Bảng số liệu kiểm chuẩn độ trễ thực tế ghi nhận từ Stage 3 và Stage 4 verification logs],
) <tab:latency_benchmarks>

#v(0.2cm)

*Ghi nhận minh bạch từ nhật ký kiểm thử:* Trong lần chạy `stage3_summary.json`, 5/7 tiêu chí đạt chuẩn (bao gồm `AC-6` SLA $p_99 = 35.89 "ms"$, Layer 2 Rule `2.49 ms`, Layer 3 Cache `2.61 ms`); riêng tiêu chí `AC-2` (kiểm tra request đầu tiên sai schema) ghi nhận độ trễ `18.18 ms`, vượt ngưỡng giới hạn $10.0 "ms"$ đặt trong `run_stage3_verification.py` do chi phí khởi tạo nóng lần đầu của router, dẫn đến `AC-7` đánh dấu chưa đạt toàn phần. Bộ kiểm thử tự động Stage 4 đạt trọn vẹn 5/5 tiêu chí (`early_exit_rate_pct = 60.0%`, `fraud_loss_prevented_usd = $6,300.00`, xác thực 2FA `3.50 ms`), và toàn bộ 34 test tích hợp hiện tại qua `pytest` đều đạt `PASS`.

#pagebreak()

== 4.6. Thực nghiệm mở rộng: Đặc trưng nhân quả, Mô hình Student và Tương đồng Trực tuyến
Nhằm đánh giá khả năng triển khai thực tế khi loại bỏ các biến ẩn danh không có nguồn trực tuyến, nhóm tác giả đã thực hiện chuỗi thí nghiệm PoC độc lập (`scripts/run_stateful_poc.py`, `scripts/explore_student_tradeoffs.py`, `scripts/compare_stateful_features.py`). Các mô hình PoC này chỉ phục vụ nghiên cứu và *chưa* thay thế mô hình đang phục vụ trên luồng thanh toán chính.

#v(0.2cm)

#figure(
  table(
    columns: (2.0fr, 1.1fr, 1.1fr, 1.1fr, 1.5fr),
    align: (left + horizon, center + horizon, center + horizon, center + horizon, center + horizon),
    table.header(
      [*Cấu hình mô hình (`add_causal_features`)*],
      [*Số đặc trưng*],
      [*ROC-AUC*],
      [*PR-AUC*],
      [*Brier Score / Ghi chú*]
    ),
    [Teacher PoC (`Day < 90`) trên Test `Day >= 150`], [440], [0.8920], [0.5036], [`0.02286` (Recall tại 0.5: 32.05%)],
    [Student học nhãn (`90 <= Day < 120`) trên Test], [12], [0.7447], [0.1416], [`0.03179` (Recall tại 0.5: 1.61%)],
    [Student chưng cất ($w = 0.5$) trên Test], [12], [0.7594], [0.1476], [`0.03159` (Recall tại 0.5: 0.98%)],
    [Student học nhãn trên `135 <= Day < 150` (12 feat)], [12], [0.7511], [0.1603], [Đủ nhóm lịch sử `card1`],
    [Bỏ 4 biến thống kê/tỷ lệ `card1` (`135..150`)], [8], [0.7188], [0.1231], [Giảm mạnh xếp hạng],
    [Chỉ giữ biến giao dịch hiện tại (`135..150`)], [5], [0.7168], [0.1215], [Không có lịch sử thẻ]
  ),
  caption: [Kết quả so sánh năng lực Teacher 440 đặc trưng với các biến thể Student dùng đặc trưng nhân quả (`reports/stateful_*.json`)],
) <tab:student_poc_experiments>

#v(0.2cm)

Ba kết quả quan trọng rút ra từ chuỗi thực nghiệm PoC (`reports/stateful_poc_metrics.json`, `reports/stateful_student_tradeoffs.json`, `reports/stateful_feature_parity.json`):
- *Khoảng cách năng lực Teacher–Student:* Dù kỹ thuật chưng cất ($w = 0.5$) tăng nhẹ ROC-AUC từ `0.7447` lên `0.7594` và PR-AUC từ `0.1416` lên `0.1476` trên tập test, mô hình Student 12 đặc trưng vẫn thấp hơn đáng kể so với Teacher 440 đặc trưng (`PR-AUC = 0.5036`). Trong thử nghiệm 12 cấu hình trên `Day 135..150` ($39,533$ giao dịch, $1,299$ gian lận), các trọng số chưng cất $0.25, 0.50, 0.75$ đạt PR-AUC `0.1530, 0.1532, 0.1492`, không vượt qua Student học nhãn thuần (`0.1603`).
- *Tác động của lịch sử `card1`:* Loại bỏ 4 biến thống kê `card1` làm PR-AUC giảm từ `0.1603` xuống `0.1231`, cho thấy biến lịch sử thẻ đóng vai trò đáng kể nhưng hiện chưa có ánh xạ thực tế được xác minh sang định danh thẻ trực tuyến.
- *Kiểm định tương đồng Offline–Online (1,000 mẫu `Day >= 150` qua `StatefulStore`):* Khi phát lại 1,000 giao dịch qua SQLite, $6/12$ đặc trưng (`TransactionAmt`, `log_TransactionAmt`, `card4`, `card6`, `P_emaildomain`, `card_freq`) khớp `1,000/1,000`; nhưng $6/12$ đặc trưng còn lại (`hour_of_day`, `day_of_week`, và 4 biến `card1`) bị thiếu ở luồng online vì không có mốc lịch gốc và ánh xạ `card1`. Sai lệch này gây ra độ chênh lệch điểm tuyệt đối trung bình `0.0123` (với `279/1,000` giao dịch lệch quá `0.01`).

#pagebreak()

== 4.7. Đánh giá độ tin cậy khoa học (Threats to Validity)
Để bảo đảm tính trung thực học thuật theo chuẩn nghiên cứu khoa học chuyên ngành Hệ thống Thông tin, nhóm tác giả báo cáo thẳng thắn ba nhóm nguy cơ đe dọa độ tin cậy của công trình:

+ *Độ tin cậy nội tại (Internal Validity):*
  - *Rò rỉ tổng hợp nhóm trong pipeline baseline (`feature_engineering.py`):* Mặc dù dữ liệu được phân chia theo trục thời gian tuyến tính (`prepare_time_splits`), hàm `engineer_group_aggregations` hiện tính `card_freq`, `client_freq`, `card1_amt_mean`, `card1_amt_std` trên toàn bộ tập dữ liệu *trước* khi cắt mốc thời gian `Day`, tạo nguy cơ rò rỉ thông tin phân phối tương lai về quá khứ (như nhóm đã ghi nhận trong `docs/huong_dan_demo_thanh_toan.md`). Để khắc phục triệt để trong hướng kế tiếp, mô-đun `src/usecase/causal_features.py` (`add_causal_features`) đã được hiện thực hóa chỉ dùng lịch sử có `TransactionDT` nhỏ hơn nghiêm ngặt.
  - *Khoảng trống đặc trưng khi suy luận trực tuyến:* Với các giao dịch API stateless (`/api/v1/checkout/triage` hoặc `/api/v1/simulation/triage`) không kèm bộ feature tái dựng từ Parquet, `_prepare_feature_row` sử dụng giá trị mặc định cho các biến lịch sử (`card_freq = 1.0`, `mean = 135.0`, `std = 230.0`, `hour_of_day = 12.0`, `day_of_week = 3.0`), dẫn tới sai khác phân phối so với dữ liệu đánh giá OOT.
+ *Độ tin cậy bên ngoài (External Validity):*
  - Bộ dữ liệu IEEE-CIS đại diện cho giao dịch thẻ trực tuyến CNP với nhiều trường Vesta và mã thẻ/định danh (`card1`, `Card_ID`, `Client_UID`) đã ẩn danh hóa, kèm mốc thời gian tương đối `TransactionDT`. Thử nghiệm `compare_stateful_features.py` cho thấy chưa thể ánh xạ trực tiếp `card1` hay giờ lịch thực cho người dùng cổng thanh toán thật nếu thiếu feature engine đồng bộ và tái hiệu chuẩn phân vị Mondrian $hat(q)_0, hat(q)_1$ trên dữ liệu nội bộ.
+ *Độ tin cậy khái niệm (Construct Validity):*
  - Ma trận chi phí trong `CostMatrix` (`cost_step_up_legit = $0.20`, `cost_step_up_fraud = $0.50`, `cost_fp = $5.00`, `cost_tp = $1.00`) giả định rằng *100% các giao dịch gian lận khi đi vào tầng `STEP_UP_2FA` đều bị lớp xác thực OTP ngăn chặn thành công*. Trong vận hành thực tế, các cuộc tấn công chiếm quyền điều khiển SIM (SIM-swap) hoặc đánh cắp mã OTP qua kỹ nghệ xã hội có thể làm giảm tỷ lệ chặn thực tế của tầng giữa này.

#pagebreak()

== 4.8. Các đánh đổi kỹ thuật và nghiệp vụ (Trade-offs)
+ *Đánh đổi giữa Trải nghiệm người dùng (Friction) và An toàn tài chính (Security):*
  - Chính sách tối ưu chi phí đưa $55.13\%$ tổng giao dịch (tương ứng $54.28\%$ khách hàng hợp lệ) vào vùng thử thách OTP (`STEP_UP_2FA`). Đánh đổi này giúp tỷ lệ phát hiện gian lận đạt $96.13\%$ (giảm $94.54\%$ tổn thất mô hình hóa), nhưng làm tăng ma sát nhập OTP cho nhóm khách hàng có xác suất rủi ro từ $0.0050$ đến dưới $0.9000$.
  - Khi muốn giảm ma sát khách hàng, cổng thanh toán có thể điều chỉnh ma trận chi phí (`cost_step_up_legit`) hoặc tham số tìm kiếm lưới `t_low` trong `ConformalEngine`.
+ *Đánh đổi giữa Hiệu năng Bộ nhớ trong (In-Memory) và Triển khai phân cụm (Cluster):*
  - Việc hiện thực `IdempotencyCache`, `RuleEngine` và `TelemetryCollector` ngay trong bộ nhớ ứng dụng giúp đạt độ trễ dưới $3.0 "ms"$, nhưng chỉ phù hợp cho một tiến trình đơn lẻ. Trong khi đó, bản thử nghiệm `StatefulStore` cho thấy việc dùng giao dịch SQLite (`BEGIN IMMEDIATE`) bảo đảm tính toàn vẹn đồng thời và lưu vết bền vững qua khởi động lại, nhưng sẽ cần chuyển sang cơ sở dữ liệu phân tán (Redis / PostgreSQL) khi mở rộng nhiều node cụm.

#pagebreak()

== 4.9. Hướng mở rộng sang Ví điện tử quốc nội và Cổng thanh toán Blockchain Web3
Theo định hướng phát triển của các hệ thống thanh toán hiện đại, kiến trúc hệ thống phòng thủ gian lận đa tầng với cơ chế phân loại rủi ro Conformal 3 ngã rẽ hoàn toàn có thể được mở rộng sang hai hệ sinh thái thanh toán mới nổi:

=== 4.9.1. Tích hợp Ví điện tử quốc nội (ZaloPay, MoMo) qua mã VietQR
Tại thị trường Việt Nam, xu hướng thanh toán không dùng tiền mặt đang dịch chuyển mạnh mẽ từ quẹt thẻ quốc tế sang các ví điện tử (ZaloPay, MoMo) và quét mã VietQR động:
- Khi người dùng quét mã VietQR trên cổng thương mại điện tử, ứng dụng thanh toán sẽ gửi yêu cầu thẩm định trước (Pre-checkout Risk Query) đến Fraud Engine.
- Thay vì gửi mã SMS OTP tốn kém chi phí viễn thông (cấu hình trong `CostMatrix` ở mức $0.20$–$0.50$ USD mỗi lượt thử thách), tầng giữa (Step-Up Challenge) có thể được thay thế bằng *Xác thực Sinh trắc học Không ma sát (Biometric FaceID / Vân tay)* tích hợp ngay trên ứng dụng ZaloPay. Điều này vừa giúp triệt tiêu chi phí gửi tin nhắn SMS, vừa loại bỏ hoàn toàn ma sát nhập liệu của người dùng.

#pagebreak()

=== 4.9.2. Cổng thanh toán tiền mã hóa và Hợp đồng thông minh (Web3 Blockchain Gateway)
Trong các giao dịch tài chính phi tập trung (Decentralized Finance - DeFi) hoặc cổng thanh toán bằng tiền mã hóa (Crypto / Stablecoin USDT / USDC), giao dịch một khi đã được xác nhận trên sổ cái chuỗi khối (On-Chain Finality) thì *hoàn toàn không thể đảo ngược (Irreversible)*:
- Tội phạm mạng thường sử dụng các công cụ trộn tiền (như Tornado Cash) hoặc tấn công rút cạn thanh khoản (Flash Loan Attack).
- Khung Conformal 3-Way Triage có thể được đặt tại cổng tiếp nhận giao dịch (Pre-signing Mempool Triage): Trước khi giao dịch được ký số (Cryptographic Signing), động cơ sẽ đánh giá điểm bất thường của địa chỉ ví gửi, khối lượng tiền và chữ ký thiết bị.
- Nếu giao dịch rơi vào vùng an toàn #sym.arrow.r Cho phép ký gửi tức thì; nếu rơi vào vùng bất định #sym.arrow.r Kích hoạt thử thách đa chữ ký (Multi-Signature Co-sign) hoặc yêu cầu xác minh danh tính phi tập trung (Decentralized Identity - DID), từ đó ngăn chặn hữu hiệu nguy cơ thất thoát tài sản số.
