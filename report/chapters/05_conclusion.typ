// ==============================================================================
// CHƯƠNG 5: KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN
// ==============================================================================

= CHƯƠNG 5: KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

== 5.1. Trả lời tường minh các câu hỏi nghiên cứu
Dựa trên nền tảng lý thuyết vững chắc và toàn bộ chuỗi thực nghiệm định lượng trên 590,540 giao dịch thực tế từ cổng thanh toán thương mại điện tử, nhóm nghiên cứu xin đưa ra câu trả lời trực tiếp cho bốn câu hỏi nghiên cứu khoa học đã đặt ra:

+ *Trả lời $"RQ"_1$ (Về bảo đảm độ phủ toán học trong dữ liệu mất cân bằng):*
  - Nhóm tác giả đã chứng minh rằng việc áp dụng kỹ thuật Mondrian Split Conformal Prediction trên $85,303$ giao dịch hiệu chuẩn ($n_0 = 82,341$, $n_1 = 2,962$) cho phép tính toán độc lập hai giá trị phân vị hiệu chuẩn mẫu hữu hạn $hat(q)_0 = 0.0545$ và $hat(q)_1 = 0.9926$.
  - Trên tập kiểm thử ngoài thời gian OOT gồm $94,636$ giao dịch ($3,282$ gian lận, $91,354$ hợp lệ), mô hình đạt độ phủ thực nghiệm $94.27\%$ trên lớp hợp lệ và $93.94\%$ trên lớp gian lận (xấp xỉ mức danh nghĩa $1 - alpha = 95.0\%$) mà không bị lớp đa số lấn át lớp thiểu số.
+ *Trả lời $"RQ"_2$ (Về tối ưu hóa chi phí tài chính qua cơ chế 3 ngã rẽ):*
  - Bằng việc tích hợp ma trận chi phí bất đối xứng (`CostMatrix`: `cost_fp = $5.0`, `cost_tp = $1.0`, `cost_step_up_legit = $0.2`, `cost_step_up_fraud = $0.5`), thuật toán tìm kiếm lưới $30 times 30$ trên tập hiệu chuẩn đã xác định cặp ngưỡng tối ưu $(tau_1^* = 0.0050, tau_2^* = 0.9000)$.
  - So với ngưỡng nhị phân truyền thống ($tau = 0.5$, tổn thất `$392,641.78` USD), chính sách 3 ngã rẽ cắt giảm tổng thiệt hại mô hình hóa xuống còn *`$21,456.57` USD* (giảm *$94.54\%$*, tiết kiệm *`$371,185.21` USD*, với giả định xác thực 2FA chặn được gian lận ở tầng giữa) và bắt giữ/chặn được *$96.13\%$* số vụ gian lận ($3,155/3,282$ giao dịch, giảm số vụ bỏ lọt từ $2,184$ xuống còn $127$).
+ *Trả lời $"RQ"_3$ (Về kiến trúc phần mềm và hiệu năng thời gian thực):*
  - Nhóm tác giả đã hiện thực hóa kiến trúc phòng thủ 4 tầng Fast-Fail (`Schema` #sym.arrow.r `RuleEngine`: $5$ req/$10$s #sym.arrow.r `IdempotencyCache`: SHA-256 TTL $300$s #sym.arrow.r `Conformal ML` với template `self._template`) tuân thủ Clean Architecture.
  - Trên các kịch bản kiểm chứng tự động (34 bài test `pytest` đạt 100%, Stage 3 load test $60$ request và Stage 4 mô phỏng $25$ giao dịch), hệ thống đạt độ trễ $p_99 = 30.25 "ms"$ (Stage 4, với tỷ lệ ngắt sớm `Early Fast-Fail = 60.0%`) và $p_99 = 35.89 "ms"$ (Stage 3, `mean = 4.18 ms`, `p50 = 1.92 ms`), đáp ứng mục tiêu SLA $< 40 "ms"$.
+ *Trả lời $"RQ"_4$ (Về quản trị rủi ro, giải trình mô hình & Hệ thống Thông tin):*
  - Nhóm tác giả thiết lập Khung phân loại 5 cấp độ rủi ro (Risk Taxonomy) gắn kết trực tiếp với 4 tầng phòng thủ và giao diện đa phân hệ: bảng điều khiển mô phỏng & tháp giám sát (`/dashboard`), trang thanh toán giải trình (`/checkout`, `/evidence`), trình kiểm tra tập OOT (`/test-transactions` với TreeSHAP `pred_contrib=True`) và bản thử nghiệm SQLite lưu trạng thái (`/stateful`).
  - Qua kiểm chứng thực nghiệm PoC trên mô hình Student $12$ đặc trưng (`causal_features.py` + `StatefulStore`), nhóm nghiên cứu cũng chỉ ra khoảng cách thực tế khi chuyển từ mô hình nghiên cứu $440$ đặc trưng sang trực tuyến ($"PR-AUC" = 0.5036$ của Teacher vs $0.1416$–$0.1476$ của Student, và sai lệch $6/12$ đặc trưng khi đối chiếu offline-online), tạo cơ sở khoa học minh bạch cho bước hoàn thiện tiếp theo.

#pagebreak()

== 5.2. Tóm tắt các đóng góp chính của đề tài
Tựu trung lại, công trình của nhóm nghiên cứu đã đóng góp cho chuyên ngành Hệ thống Thông tin các giá trị cốt lõi:
- *Đóng góp phương pháp luận:* Kết hợp định lượng bất định phi tham số (Mondrian Conformal Prediction) với tối ưu hóa ma trận chi phí (`CostMatrix`), lượng hóa đồng thời tập nhãn tin cậy $C(x)$ và ngưỡng định tuyến 3 ngã rẽ.
- *Đóng góp minh bạch hóa & kiểm toán rủi ro:* Bổ sung cơ chế giải trình TreeSHAP (`pred_contrib=True`), kiểm định rò rỉ dữ liệu tổng hợp nhóm trong pipeline baseline và phát triển mô-đun trích xuất đặc trưng nhân quả `add_causal_features` cùng đối chiếu tương đồng offline–online qua SQLite (`StatefulStore`).
- *Đóng góp thực tiễn:* Hệ sinh thái phần mềm hoàn chỉnh gồm pipeline Parquet (`zstd`), dịch vụ FastAPI 4 tầng Fast-Fail đạt 34/34 unit & integration tests, bộ giao diện tương tác mô phỏng và tháp giám sát rủi ro thời gian thực.

#pagebreak()

== 5.3. Định hướng nghiên cứu trong tương lai
Dựa trên các giới hạn thực nghiệm đã định lượng ở Chương 4, nhóm nghiên cứu xác định các hướng phát triển trọng tâm:
+ *Thu hẹp khoảng cách đặc trưng trực tuyến–ngoại tuyến (Train-Inference Feature Parity):* Đồng bộ nguồn thời gian thực, xây dựng engine tính toán thống kê lũy kế thời gian thực không rò rỉ tương lai cho toàn bộ đặc trưng trọng yếu (đặc biệt thay thế các proxy ẩn danh như `card1`, `Card_ID` bằng định danh thẻ/tài khoản thực đã xác minh) và tái hiệu chuẩn phân vị Mondrian trên mô hình Student trước khi đưa vào vận hành.
+ *Định chuẩn Conformal động trực tuyến (Online Adaptive Conformal Prediction):* Ứng dụng cửa sổ trượt (Rolling Calibration Window) để tự động cập nhật phân vị $hat(q)_0, hat(q)_1$ khi phân phối giao dịch dịch chuyển theo thời gian.
+ *Tích hợp Ví điện tử quốc nội (ZaloPay/MoMo) & Cổng thanh toán Web3:* Áp dụng xác thực sinh trắc học không ma sát (FaceID/Vân tay/Passkey) cho tầng Step-Up và mở rộng sàng lọc rủi ro đa chữ ký trên hợp đồng thông minh Blockchain.
