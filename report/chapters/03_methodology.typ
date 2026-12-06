// ==============================================================================
// CHƯƠNG 3: KHUNG PHÂN LOẠI RỦI RO & PHƯƠNG PHÁP LUẬN ĐỀ XUẤT
// ==============================================================================

= CHƯƠNG 3: KHUNG PHÂN LOẠI RỦI RO & PHƯƠNG PHÁP LUẬN ĐỀ XUẤT

== 3.1. Khung phân loại rủi ro trong Thương mại điện tử (E-Commerce Risk Taxonomy)
Trong chuyên ngành Hệ thống Thông tin, việc kiểm soát an toàn giao dịch không thể quy về bài toán phân loại nhị phân đơn giản ($0$ hoặc $1$). Để bảo vệ hệ thống trước nhiều hình thái tấn công và sự cố kỹ thuật đa dạng, chúng tôi xây dựng một Khung phân loại rủi ro nghiệp vụ hoàn chỉnh gồm năm cấp độ rủi ro chính, gắn liền với các cơ chế phòng vệ tương ứng trong kiến trúc:

#v(0.2cm)

#figure(
  table(
    columns: (1.5fr, 2.2fr, 1.8fr, 1.5fr),
    align: (left + horizon, left + horizon, left + horizon, center + horizon),
    table.header(
      [*Cấp độ rủi ro*],
      [*Đặc trưng hình thái rủi ro thực tế*],
      [*Cơ chế phòng vệ tương ứng*],
      [*Hành động hệ thống*]
    ),
    [*Cấp 1: Rủi ro cú pháp*], [Payload dị dạng, số tiền âm, thiếu mã ngành hàng, injection.], [Layer 1: Schema Validation (Pydantic)], [HTTP 422 ($< 2.0 "ms"$)],
    [*Cấp 2: Rủi ro an ninh*], [Thẻ/IP trong danh sách đen, botnet quét thẻ tần suất cao (Velocity).], [Layer 2: Blocking Rule Engine], [HTTP 403 ($< 3.0 "ms"$)],
    [*Cấp 3: Rủi ro mạng*], [Người dùng bấm thanh toán lặp lại do nghẽn mạng, tấn công phát lại.], [Layer 3: Idempotency SHA-256 Cache], [Replay ($< 2.0 "ms"$)],
    [*Cấp 4: Rủi ro bất định*], [Giao dịch nghi vấn, số tiền lệch chuẩn, hành vi mới chưa rõ ràng.], [Layer 4: Conformal Uncertainty Triage], [Thử thách OTP (2FA)],
    [*Cấp 5: Rủi ro gian lận*], [Mẫu hình gian lận rõ rệt với độ tự tin thống kê vượt trội ($>= 90\%$).], [Layer 4: High-Confidence Block], [Chặn đứng (Block)]
  ),
  caption: [Khung phân loại 5 cấp độ rủi ro thanh toán điện tử và cơ chế xử lý tương ứng],
) <tab:risk_taxonomy>

#v(0.3cm)

Khung phân loại rủi ro này thiết lập một ranh giới rõ ràng giữa các biện pháp phòng thủ kỹ thuật ngoài cùng (Layer 1, Layer 2, Layer 3) và tầng ra quyết định học máy định chuẩn Conformal (Layer 4).

#pagebreak()

== 3.2. Định nghĩa bài toán hình thức và Không gian dữ liệu hiệu chuẩn
Xét không gian đặc trưng của giao dịch thanh toán $cal(X) subset.eq RR^d$ và không gian nhãn nhị phân $cal(Y) = {0, 1}$, trong đó $Y = 0$ biểu thị giao dịch hợp lệ và $Y = 1$ biểu thị giao dịch gian lận. Mỗi giao dịch là một bộ dữ liệu $(X_i, Y_i, A_i)$ với $X_i in cal(X)$ là vector đặc trưng giao dịch, $Y_i in cal(Y)$ là nhãn thực tế, và $A_i in RR^+$ là giá trị số tiền giao dịch ($"TransactionAmt"$).

Để bảo đảm đánh giá theo trình tự thời gian vận hành thực tế, tập dữ liệu gồm $590,540$ giao dịch ($20,663$ gian lận, chiếm $3.50\%$) được phân hoạch theo trục thời gian tuyến tính `TransactionDT` (`Day = TransactionDT / 86400`, tổng thời gian 182 ngày liên tục) qua hàm `prepare_time_splits`:
- *Tập huấn luyện ($cal(D)_("train")$):* Ngày $< 120$ ($410,601$ giao dịch, $14,419$ gian lận, tỷ lệ $3.51\%$), dùng để huấn luyện mô hình LightGBM $hat(f)$.
- *Tập hiệu chuẩn ($cal(D)_("calib")$):* Ngày $120$ đến $< 150$ ($85,303$ giao dịch, $2,962$ gian lận, tỷ lệ $3.47\%$), dùng để dừng sớm LightGBM, hiệu chuẩn các phân vị Conformal và tối ưu hóa ngưỡng chi phí.
- *Tập kiểm thử ngoài thời gian ($cal(D)_("test")$):* Ngày $>= 150$ ($94,636$ giao dịch, $3,282$ gian lận, tỷ lệ $3.47\%$), dùng để đánh giá độc lập.

=== 3.2.1. Cấu trúc không gian con $cal(D)_("calib")^((0))$ và $cal(D)_("calib")^((1))$
Tập hiệu chuẩn $cal(D)_("calib")$ được phân hoạch thành hai không gian con rời rạc theo nhãn thực tế:
$ cal(D)_("calib")^((0)) = {(x_i, y_i, A_i) in cal(D)_("calib") : y_i = 0}, quad n_0 = |cal(D)_("calib")^((0))| = 82,341 \
cal(D)_("calib")^((1)) = {(x_i, y_i, A_i) in cal(D)_("calib") : y_i = 1}, quad n_1 = |cal(D)_("calib")^((1))| = 2,962 $

Hàm `get_feature_columns` trong `src/usecase/baseline_model.py` tuyển chọn toàn bộ $440$ cột đặc trưng số và danh mục ($31$ cột phân loại `categorical_features`), loại trừ $7$ trường định danh/phân chia (`TransactionID`, `isFraud`, `TransactionDT`, `Day`, `Card_ID`, `Client_UID`, `Card_Birth_Day`):
+ *Nhóm đặc trưng giao dịch gốc giữ lại ($431$ cột):* Bao gồm `TransactionAmt`, `ProductCD`, `card1`–`card6`, `addr1`, `addr2`, `dist1`, `dist2`, `P_emaildomain`, `R_emaildomain`, `C1`–`C14` (tần suất), `D1`–`D15` (khoảng thời gian), `M1`–`M9` (đối chiếu), `V1`–`V339` (đặc trưng ẩn Vesta), cùng thông tin định danh/thiết bị `id_01`–`id_38`, `DeviceType`, `DeviceInfo`.
+ *Nhóm đặc trưng dẫn xuất thời gian & hành vi ($9$ cột):* Gồm `hour_of_day`, `day_of_week`, `log_TransactionAmt`, `card_freq`, `client_freq`, `card1_amt_mean`, `card1_amt_std`, `amt_to_mean_card1`, `amt_to_std_card1` được tạo từ các định danh tổng hợp `Card_ID` và `Client_UID` (`Card_Birth_Day = round(Day - D1, 1)`).

*Lưu ý kỹ thuật về đường ống đặc trưng:* Trong pipeline baseline (`engineer_group_aggregations` thuộc `src/usecase/feature_engineering.py`), các cột thống kê nhóm (`card_freq`, `client_freq`, `card1_amt_mean`, `card1_amt_std`) được tính toán trên toàn bộ bảng dữ liệu trước khi gọi `prepare_time_splits`. Nhằm loại bỏ rủi ro rò rỉ dữ liệu tương lai trong các thử nghiệm kế tiếp, nhóm tác giả đã bổ sung mô-đun `add_causal_features` (`src/usecase/causal_features.py`) chỉ sử dụng các giao dịch có `TransactionDT` nhỏ hơn nghiêm ngặt thời điểm hiện tại.

#pagebreak()

== 3.3. Thuật toán Mondrian Conformal Prediction và Ý nghĩa hai phân vị
Với mô hình LightGBM đã huấn luyện $hat(f) : cal(X) arrow.r [0, 1]$, ta định nghĩa hàm điểm bất thường (Nonconformity Score) đối xứng cho từng giả thuyết nhãn $y in {0, 1}$:
$ s(x, y) = cases(
  hat(f)(x) &"nếu " y = 0,
  1 - hat(f)(x) &"nếu " y = 1
) $

=== 3.3.1. Bản chất toán học của Phân vị hiệu chuẩn mẫu hữu hạn
Với mức ý nghĩa danh nghĩa $alpha = 0.05$ (độ tin cậy $95\%$), thuật toán tính toán hai giá trị phân vị hiệu chuẩn trên từng không gian con:
$ hat(q)_0 = "Quantile"(frac(ceil((n_0 + 1)(1 - alpha)), n_0), {s(x_i, 0) : (x_i, y_i) in cal(D)_("calib")^((0))}) $
$ hat(q)_1 = "Quantile"(frac(ceil((n_1 + 1)(1 - alpha)), n_1), {s(x_i, 1) : (x_i, y_i) in cal(D)_("calib")^((1))}) $

Khác với tứ phân vị (Quartiles) vốn chỉ chia dữ liệu thành các phần $25\%, 50\%, 75\%$ mà không có bảo đảm xác suất, phân vị Conformal sử dụng bậc phân vị hiệu chỉnh $frac(ceil((n + 1)(1 - alpha)), n)$. Phân vị này được chứng minh bằng định lý toán học bảo đảm rằng trên bất kỳ giao dịch mới nào trong tương lai, xác suất sai số không vượt quá mức $alpha = 5\%$.

#pagebreak()

=== 3.3.2. Tại sao bắt buộc phải sử dụng HAI phân vị (Mondrian)?
Trong dữ liệu hiệu chuẩn, tỷ lệ mất cân bằng cực kỳ lớn ($96.53\%$ hợp lệ vs $3.47\%$ gian lận). Nếu sử dụng phương pháp Split Conformal thông thường (chỉ tính duy nhất một phân vị chung $hat(q)$ trên toàn bộ tập hiệu chuẩn), ngưỡng $hat(q)$ sẽ bị chi phối mạnh bởi lớp đa số hợp lệ, khiến độ phủ trên lớp thiểu số gian lận suy giảm nghiêm trọng.

Bằng cách phân tách thành hai phân vị độc lập $hat(q)_0$ và $hat(q)_1$:
- $hat(q)_0 = 0.0545$: Thiết lập rào chắn dung sai cho các giao dịch hợp lệ.
- $hat(q)_1 = 0.9926$: Thiết lập rào chắn dung sai riêng cho các giao dịch gian lận.

Thuật toán Mondrian bảo đảm tính hợp lệ có điều kiện theo từng lớp (Class-conditional Coverage Guarantee):
$ bb(P)(Y_(n+1) in C(X_(n+1)) | Y_(n+1) = k) >= 1 - alpha, quad forall k in {0, 1} $
Nhờ đó, kẻ gian hoàn toàn không thể "núp bóng" lớp đa số để trốn tránh sự phát hiện của hệ thống.

#pagebreak()

== 3.4. Vùng bất định Conformal và Cơ chế Tầng giữa (Khi nào gửi OTP?)
Tập dự đoán Conformal $C(x_(n+1)) subset.eq {0, 1}$ được xác định bởi:
$ C(x_(n+1)) = {y in {0, 1} : s(x_(n+1), y) <= hat(q)_y} $

Tập $C(x)$ rơi vào 4 trạng thái toán học đặc trưng:
+ *$C(x) = {0}$ (Khẳng định hợp lệ):* Mô hình tự tin khẳng định an toàn ở mức tin cậy $95\%$, duyệt tự động.
+ *$C(x) = {1}$ (Khẳng định gian lận):* Mô hình tự tin khẳng định gian lận ở mức tin cậy $95\%$, chặn tức thì.
+ *$C(x) = emptyset$ (Tập rỗng):* Giao dịch dị thường hoàn toàn so với lịch sử, chuyển luồng kiểm toán an ninh.
+ *$C(x) = {0, 1}$ (Vùng bất định Conformal):* Cả hai giả thuyết hợp lệ và gian lận đều không thể bị bác bỏ tại mức tin cậy $95\%$. 

*Cơ chế xử lý tầng giữa (Khi nào gửi OTP?):*
Khi một giao dịch rơi vào vùng bất định $C(x) = {0, 1}$, nếu hệ thống áp dụng cơ chế nhị phân truyền thống, kỹ sư chỉ có thể chọn Duyệt hoặc Chặn:
- Nếu Chặn thẳng tay: Sẽ chặn nhầm khách hàng VIP, làm mất doanh thu và gây tổn hại lớn đến uy tín ngân hàng (chi phí ma sát $5.00$ USD).
- Nếu Duyệt thẳng tay: Nếu đó là một kẻ gian tinh vi, cổng thanh toán sẽ mất trắng toàn bộ số tiền hàng hóa cùng phí phạt bồi hoàn quốc tế (hàng trăm USD).

Vì vậy, giải pháp tối ưu nhất là kích hoạt luồng *Xác thực tăng cường hai bước (Step-Up 2FA / OTP)*:
- Nếu là khách hàng chân chính: Họ sở hữu thiết bị di động đã đăng ký, họ chỉ mất 10 giây để nhập mã OTP nhận qua tin nhắn SMS hoặc ứng dụng ngân hàng số, giao dịch được phê duyệt an toàn.
- Nếu là tội phạm sử dụng thông tin thẻ đánh cắp trên mạng (Dark Web): Chúng không thể kiểm soát thiết bị di động của chủ thẻ thật nên không thể vượt qua bước nhập mã OTP, giao dịch tự động hết hạn và bị vô hiệu hóa mà không gây thất thoát tài chính.

#pagebreak()

== 3.5. Tối ưu hóa ma trận chi phí (Cost Matrix Grid Optimization)
Để tìm các ngưỡng quyết định tối ưu kinh tế, ta thiết lập ma trận chi phí tài chính `CostMatrix` (`src/domain/cost_matrix.py`):

#v(0.2cm)

#figure(
  table(
    columns: (1.8fr, 2.5fr, 2.5fr),
    align: (left + horizon, center + horizon, center + horizon),
    table.header(
      [*Quyết định của hệ thống ($d$)*],
      [*Giao dịch hợp lệ ($Y = 0$)*],
      [*Giao dịch gian lận ($Y = 1$)*]
    ),
    [*APPROVE (Duyệt)*], [$0.0$ USD (`cost_tn`)], [$A$ USD (`TransactionAmt`, bỏ lọt hoàn toàn)],
    [*STEP_UP_2FA (Thử thách OTP)*], [$0.20$ USD (`cost_step_up_legit`)], [$0.50$ USD (`cost_step_up_fraud`, giả định chặn được qua OTP)],
    [*BLOCK (Chặn tức thì)*], [$5.00$ USD (`cost_fp`)], [$1.00$ USD (`cost_tp`, phí xử lý an ninh)]
  ),
  caption: [Ma trận chi phí tài chính được hiện thực trong `CostMatrix`],
) <tab:cost_matrix>

#v(0.3cm)

Hàm `_find_optimal_cost_thresholds` trong `ConformalEngine` quét lưới hai chiều $30 times 30$ với ứng viên $tau_1 in [0.005, 0.15]$ và $tau_2 in [0.30, 0.90]$ ($tau_1 < tau_2$) nhằm cực tiểu hóa tổng chi phí trên $85,303$ giao dịch hiệu chuẩn $cal(D)_("calib")$:
$ (tau_1^*, tau_2^*) = op("argmin")_(tau_1 < tau_2) sum_(i in cal(D)_("calib")) C("Triage"(hat(f)(x_i); tau_1, tau_2), y_i, A_i) $

Kết quả tìm kiếm lưới trên tập hiệu chuẩn đạt chi phí cực tiểu `$19,334.38` USD tại cặp ngưỡng:
$ tau_1^* = 0.0050, quad tau_2^* = 0.9000 $

Khi suy luận thời gian thực (`ConformalEngine.predict_triage`), hệ thống đồng thời xuất tập nhãn Conformal $C(x)$ từ $(hat(q)_0, hat(q)_1)$ cùng p-values (`p_value_legit`, `p_value_fraud`) để định lượng bất định, và dùng trực tiếp cặp ngưỡng chi phí $(tau_1^*, tau_2^*)$ để phân luồng quyết định (`APPROVE` khi $hat(p) < 0.0050$, `BLOCK` khi $hat(p) >= 0.9000$, và `STEP_UP_2FA` cho vùng giữa).

#pagebreak()

== 3.6. Giải thuật tổng thể Mondrian Cost-Sensitive Conformal Calibration
Toàn bộ quy trình hiệu chuẩn và phân luồng rủi ro được tổng hợp trong Thuật toán 1:

#v(0.2cm)
#rect(width: 100%, stroke: 0.8pt + rgb("#94a3b8"), fill: rgb("#f8fafc"), inset: 10pt, radius: 4pt)[
#set text(size: 9.5pt, font: "Courier New")
*Thuật toán 1: Mondrian Conformal & Cost-Sensitive Calibration*
\--------------------------------------------------------------------------------
*Đầu vào:* Mô hình $hat(f)$, Tập hiệu chuẩn $cal(D)_("calib") = {(x_i, y_i, A_i)}_(i=1)^n$, Mức ý nghĩa $alpha = 0.05$.
*Đầu ra:* Phân vị hiệu chuẩn $(hat(q)_0, hat(q)_1)$, Ngưỡng chi phí tối ưu $(tau_1^*, tau_2^*)$.
1.  Khởi tạo $cal(D)_0 = emptyset, cal(D)_1 = emptyset$
2.  *For each* $(x_i, y_i) in cal(D)_("calib")$ *do:*
3.      $s_i = cases(hat(f)(x_i) "nếu " y_i = 0, 1 - hat(f)(x_i) "nếu " y_i = 1)$
4.      Thêm $s_i$ vào $cal(D)_(y_i)$
5.  *End For*
6.  $hat(q)_0 = "Quantile"(frac(ceil((|cal(D)_0| + 1)(1 - alpha)), |cal(D)_0|), cal(D)_0)$
7.  $hat(q)_1 = "Quantile"(frac(ceil((|cal(D)_1| + 1)(1 - alpha)), |cal(D)_1|), cal(D)_1)$
8.  $(tau_1^*, tau_2^*) = op("argmin")_(tau_1 <= tau_2) sum_(i=1)^n C("Triage"(hat(f)(x_i); tau_1, tau_2), y_i, A_i)$
9.  *Return* $(hat(q)_0, hat(q)_1, tau_1^*, tau_2^*)$
]

#pagebreak()

== 3.7. Hiện thực đường ống phòng thủ 4 tầng và Kỹ thuật tối ưu hóa 1-row
Hệ thống hiện thực hóa đường ống phòng vệ 4 tầng tuân thủ nguyên lý Fast-Fail (`src/usecase/triage_service.py`):
- *Layer 1 (Schema Validator - Pydantic):* Kiểm tra tính toàn vẹn kiểu dữ liệu, mã ngành hàng (`W, C, R, H, S`) và biên số tiền ($0 < A <= 10^6$), ngắt lỗi HTTP 422.
- *Layer 2 (Blocking Rule Engine):* Kiểm tra danh sách đen (Blacklist Card/IP) và giới hạn tần suất (`RuleEngine`: tối đa $5$ giao dịch trong cửa sổ trượt $10.0$ giây theo `card_id` hoặc mã băm SHA-256 số thẻ ở luồng mô phỏng dashboard), ngắt lỗi HTTP 403 trong $< 3.0 "ms"$.
- *Layer 3 (Idempotency Cache SHA-256):* Băm nội dung payload giao dịch thành chuỗi mã hóa SHA-256 (`IdempotencyCache` với TTL $300$ giây), tái sử dụng kết quả cũ nhằm chống lỗi gửi trùng khi mạng chập chờn, phản hồi trong $< 3.0 "ms"$.
- *Layer 4 (Conformal ML Inference):* Thực thi suy luận LightGBM, định chuẩn Mondrian Conformal 3 ngã rẽ và tùy chọn trích xuất đóng góp đặc trưng TreeSHAP (`pred_contrib=True`) khi `explain=True`.

*Kỹ thuật chuẩn bị hàng đặc trưng 1-row (`self._template`):*
Để tránh chi phí khởi tạo cấu trúc $440$ cột lặp đi lặp lại trong thời gian thực, `PaymentTriageService.__init__` dựng sẵn mẫu từ điển tĩnh `self._template` gồm các mảng NumPy `float32` (`NaN`) cho biến số và `pd.Categorical([None])` cho $31$ biến phân loại. Khi xử lý một yêu cầu API trực tuyến mới không kèm bối cảnh lịch sử đầy đủ, `_prepare_feature_row` sao chép nông template này và điền các biến có sẵn từ request (cùng giá trị mặc định cho biến thống kê vắng mặt như `card_freq=1.0`, `amt_to_mean_card1 = A / 135.0`, `hour_of_day=12.0`, `day_of_week=3.0`). Trong luồng kiểm toán/demo mẫu kiểm thử thực tế (`/api/v1/demo/payments` và `/api/v1/test-transactions/{id}`), toàn bộ vector đặc trưng được nạp trực tiếp từ bản ghi Parquet hoặc file JSON trích xuất trước.

#pagebreak()

== 3.8. Quy trình tương tác người dùng và Hệ sinh thái giao diện kiểm toán
Trong giao diện kiểm toán, hệ thống lưu chỉ số lá mà LightGBM trả về cho từng cây của giao dịch. D3 dựng sơ đồ phân nhánh từ quan hệ cha–con và tô đậm đường dẫn tới lá đã lưu. Cây đầu tiên được lưu cùng hồ sơ. Người xem có thể chọn cây khác khi mã băm của mô hình đang nạp khớp phiên bản đã ghi. Người xem chọn từng nút để đối chiếu điều kiện chia với giá trị đầu vào. Biểu đồ chính sách thể hiện điểm của toàn bộ tổ hợp cây và hai ngưỡng quyết định. Hai giao dịch đi cùng một đường trong cây minh họa vẫn có thể nhận quyết định khác nhau.

Để kiểm tra tính trung thực của mô phỏng trong RQ4, cổng quản trị cung cấp 48 bản ghi từ tập kiểm thử theo thời gian của IEEE-CIS. Ngoài ba bản ghi minh họa ban đầu, bộ tạo mẫu dùng seed cố định để lấy ngẫu nhiên 800 ứng viên từ mỗi lớp nhãn, chấm điểm bằng mô hình rồi chọn thêm 15 giao dịch cho mỗi quyết định. Bảng CSV lưu 440 đầu vào của mỗi bản ghi, kể cả giá trị thiếu. Ở số tiền gốc, khi giao dịch vượt qua tầng luật, phép kiểm tra đối chiếu điểm, quyết định và đường đi của cây đầu tiên với tuyến phát lại theo cùng mã nguồn. Khi thay số tiền, hệ thống tính lại các đặc trưng phụ thuộc. Tỷ lệ ba quyết định bằng nhau là lựa chọn thiết kế để kiểm tra giao diện. Chương 4 đánh giá hiệu quả phát hiện trên tập kiểm thử.

Trong lúc phân luồng một giao dịch, máy chủ phát sự kiện NDJSON tại các bước đã chạy. Sau khi xác định lá, D3 vẽ các nút chia và nhánh được chọn, rồi bổ sung đóng góp TreeSHAP khi có kết quả. Đối với RQ4, kho dữ liệu lưu theo mã giao dịch, nguồn, mã lô, thời điểm UTC, quyết định ban đầu, trạng thái xác thực và bằng chứng suy luận. Tổng quan, danh sách và CSV dùng cùng điều kiện lọc. Hồ sơ cho phép kiểm tra lại dữ liệu và đường đi sau khi khởi động lại backend. Tỷ lệ phân luồng dùng số giao dịch riêng biệt, còn số lượt nhập sai OTP tính theo lần thử. Các trường kiểm tra cú pháp thanh toán như IBAN, BIC hoặc mã bưu chính không tham gia tính điểm LightGBM.

Dashboard đếm giao dịch đang chờ OTP từ trạng thái hiện tại `PENDING_OTP`. Hồ sơ đã xác thực thành công được lưu với trạng thái `AUTHORIZED`, đồng thời giữ quyết định yêu cầu OTP ban đầu. Biểu đồ theo ngày UTC đếm các quyết định `BLOCK` và `RULE_BLOCK` vào nhóm bị chặn. Bộ lọc trạng thái dùng chung cho danh sách và CSV để đối chiếu số liệu. Chức năng tạm dừng cập nhật điều khiển việc đọc dữ liệu của trình duyệt.

Để phục vụ cả vận hành mô phỏng thanh toán lẫn kiểm toán minh bạch mô hình học máy, lớp Entrypoint (`src/entrypoint/api/app.py`) cung cấp bộ giao diện đa phân hệ:
+ *Bảng điều khiển & Mô phỏng trực tiếp (`/dashboard`):* Kết hợp giữa luồng gửi giao dịch mô phỏng (`/api/v1/simulation/triage` dùng `DashboardSimulationRequest`), hiển thị trạng thái nhận diện biến phân loại (`recognized`, `unseen`, `not_provided`), biểu đồ đóng góp SHAP (`feature_effects`), hộp thoại xác thực OTP (`123456`) và tháp giám sát telemetry thời gian thực (`/api/v1/telemetry/stats`).
+ *Trang thanh toán giải trình (`/checkout` & `/evidence`):* Mô phỏng giỏ hàng với 3 thẻ thử nghiệm ánh xạ tới các giao dịch IEEE-CIS mẫu (`models/demo_ieee_{low,medium,high}.json`), kèm bảng đối chiếu kết quả thực nghiệm Offline và phân tích đóng góp từng đặc trưng.
+ *Trình kiểm tra tập kiểm thử OOT (`/test-transactions`):* Cho phép tìm kiếm, xem $434$ trường dữ liệu thô (`/raw`) và phát lại bất kỳ giao dịch nào từ ngày $>= 150$ trong tập Parquet để đối chiếu xác suất LightGBM, tập nhãn Conformal và giá trị SHAP theo từng trường (`src/usecase/test_transaction.py`).
+ *Bản thử nghiệm lưu trạng thái SQLite (`/stateful`):* Giao diện thử nghiệm độc lập (`StatefulStore` trên `data/stateful/payments.sqlite3`) dùng mã băm SHA-256 cho số thẻ/email, bảo đảm giao dịch đồng thời `BEGIN IMMEDIATE` và lũy đẳng `request_id` (HTTP 409 nếu xung đột nội dung) để kiểm chứng mô hình Student 12 đặc trưng.
  - Bảng nhật ký kiểm toán giao dịch (Audit Stream) lưu vết chi tiết từng quyết định, điểm bất thường và tầng phòng thủ đã xử lý.

Để khảo sát khả năng giám sát trong RQ4, quản trị viên có thể gửi một yêu cầu hoặc gửi tuần tự một lô từ 1 đến 100 yêu cầu qua cùng tuyến phân luồng. Chế độ sandbox mặc định xáo từng nhóm quyết định theo seed rồi lấy luân phiên giữa các nhóm. Trong mỗi chu kỳ 48 yêu cầu, mỗi bản ghi xuất hiện một lần và giữ định danh thẻ gắn với nguồn. Các kịch bản sinh giao dịch theo thủ tục tạo nhóm thẻ thử riêng cho mỗi lô để khảo sát luật tần suất. Giao diện D3 tổng hợp số lượng, giá trị theo quyết định và phân bố điểm của các yêu cầu được chấm. Mỗi giao dịch có trang hồ sơ riêng với vùng đồ thị để xem lại đường đi đã lưu. Thời gian phản hồi đo ở trình duyệt bao gồm truyền dữ liệu và đọc kết quả, khác phạm vi phép đo SLA của RQ3.

Sau khi có kết quả mô hình, API trả nguồn từng đầu vào, đóng góp TreeSHAP và chỉ số lá của cây tăng cường đầu tiên do LightGBM chọn qua `pred_leaf=True`. Đối chiếu chỉ số lá với cấu trúc cây cho phép hiển thị đúng chuỗi nút chia. Giá trị của lá thuộc một cây; điểm dùng cho chính sách là kết quả của toàn bộ tổ hợp cây. Trường hợp dừng tại luật chỉ hiển thị lý do chặn. Các giao dịch sinh theo thủ tục không có nhãn đối chứng và chỉ phục vụ kiểm tra vận hành; thực nghiệm độ phủ và chi phí dùng tập dữ liệu có nhãn đã mô tả ở Chương 4.
