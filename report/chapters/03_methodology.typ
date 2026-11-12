// ==============================================================================
// CHƯƠNG 3: KHUNG PHÂN LOẠI RỦI RO & PHƯƠNG PHÁP LUẬN ĐỀ XUẤT
// ==============================================================================

= CHƯƠNG 3: KHUNG PHÂN LOẠI RỦI RO & PHƯƠNG PHÁP LUẬN ĐỀ XUẤT

== 3.1. Khung phân loại rủi ro trong Thương mại điện tử (E-Commerce Risk Taxonomy)
Trong chuyên ngành Hệ thống Thông tin, việc kiểm soát an toàn giao dịch không thể quy về bài toán phân loại nhị phân đơn giản ($0$ hoặc $1$). Để bảo vệ hệ thống trước nhiều hình thái tấn công và sự cố kỹ thuật đa dạng, chúng tôi xây dựng một Khung phân loại rủi ro nghiệp vụ hoàn chỉnh gồm bốn cấp độ rủi ro chính, gắn liền với các cơ chế phòng vệ tương ứng trong kiến trúc:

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

Để bảo đảm tính khách quan và chống rò rỉ dữ liệu tương lai (Data Leakage), tập dữ liệu gồm $590,540$ giao dịch được phân hoạch theo trục thời gian tuyến tính `TransactionDT` (tổng thời gian 182 ngày liên tục):
- *Tập huấn luyện ($cal(D)_("train")$):* Ngày $< 120$ ($396,493$ giao dịch, tỷ lệ gian lận $3.49\%$), dùng để huấn luyện mô hình LightGBM $hat(f)$.
- *Tập hiệu chuẩn ($cal(D)_("calib")$):* Ngày $120$ đến $150$ ($99,411$ giao dịch, tỷ lệ gian lận $3.48\%$), hoàn toàn độc lập với tập huấn luyện, dùng để hiệu chuẩn các phân vị Conformal và tối ưu hóa ngưỡng chi phí.
- *Tập kiểm thử ngoài thời gian ($cal(D)_("test")$):* Ngày $>= 150$ ($94,636$ giao dịch, tỷ lệ gian lận $3.56\%$), dùng để đo lường độc lập.

=== 3.2.1. Cấu trúc không gian con $cal(D)_("calib")^((0))$ và $cal(D)_("calib")^((1))$
Tập hiệu chuẩn $cal(D)_("calib")$ được phân hoạch thành hai không gian con rời rạc theo nhãn thực tế:
$ cal(D)_("calib")^((0)) = {(x_i, y_i, A_i) in cal(D)_("calib") : y_i = 0}, quad n_0 = |cal(D)_("calib")^((0))| = 95,948 \
cal(D)_("calib")^((1)) = {(x_i, y_i, A_i) in cal(D)_("calib") : y_i = 1}, quad n_1 = |cal(D)_("calib")^((1))| = 3,463 $

Mỗi điểm dữ liệu $x_i$ trong không gian này là một vector $440$ chiều được tuyển chọn nghiêm ngặt qua 4 nhóm thuộc tính nghiệp vụ:
+ *Nhóm số tiền và chuẩn hóa chi tiêu ($4$ cột):* `TransactionAmt`, `log_TransactionAmt`, `amt_to_mean_card1` (tỷ lệ số tiền so với mức chi tiêu trung bình của thẻ), và `amt_to_std_card1`.
+ *Nhóm định danh thẻ và khách hàng Magic UID ($10$ cột):* `card1` đến `card6`, `addr1`, `addr2`, `P_emaildomain`, `ProductCD`. Đặc biệt là biến dẫn xuất Magic UID kết hợp ngày sinh của thẻ: $"Card_Birth_Day" = "TransactionDay" - D_1$, cho phép theo dõi chính xác từng khách hàng duy nhất dù họ đổi địa chỉ IP.
+ *Nhóm lịch sử chuỗi thời gian ($29$ cột):* `C1` đến `C14` (tần suất các giao dịch liên quan trong quá khứ), `D1` đến `D15` (khoảng cách thời gian so với các lần xuất hiện trước).
+ *Nhóm tương tác thiết bị và đặc trưng V-features ($397$ cột):* Các đặc trưng ẩn do Vesta tổng hợp từ giao thức mạng và dấu vân tay trình duyệt.

*Lý do lựa chọn $440$ cột đặc trưng này:* Toàn bộ các cột có tỷ lệ khuyết thiếu $> 85\%$ không mang thông tin phân tách đã bị loại bỏ. Đồng thời, chúng tôi áp dụng kỹ thuật *Kiểm định đối kháng (Adversarial Validation)*: Huấn luyện một mô hình phân loại để phân biệt giữa tập Train và tập Test. Các cột có sự thay đổi phân phối đột biến theo thời gian (Concept Drift cao) đều bị loại bỏ nhằm bảo đảm tính khả hoán (Exchangeability) cho giải thuật Conformal.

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
Trong dữ liệu gian lận, tỷ lệ mất cân bằng cực kỳ lớn ($96.52\%$ hợp lệ vs $3.48\%$ gian lận). Nếu sử dụng phương pháp Split Conformal thông thường (chỉ tính duy nhất một phân vị chung $hat(q)$ trên toàn bộ tập hiệu chuẩn), ngưỡng $hat(q)$ sẽ hoàn toàn bị chi phối bởi lớp đa số hợp lệ. Khi đó, mô hình vẫn đạt độ phủ biên tổng thể $95\%$, nhưng độ phủ thực tế trên lớp gian lận bị sụp đổ xuống dưới $70\%$.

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
Để tìm các ngưỡng quyết định tối ưu kinh tế, ta thiết lập ma trận chi phí tài chính thực tế $C(d, y, A)$:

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
    [*APPROVE (Duyệt)*], [$0$ USD], [$A + 15.00$ USD (Mất tiền + Phạt Chargeback)],
    [*STEP_UP_2FA (Thử thách OTP)*], [$0.05$ USD (Phí gửi SMS Gateway)], [$0.05$ USD (Chặn thành công gian lận)],
    [*BLOCK (Chặn tức thì)*], [$5.00$ USD (Chi phí mất thiện cảm khách VIP)], [$1.00$ USD (Phí vận hành an ninh)]
  ),
  caption: [Ma trận chi phí tài chính thực tế trong cổng thanh toán thương mại điện tử],
) <tab:cost_matrix>

#v(0.3cm)

Ta tìm cặp ngưỡng $(tau_1, tau_2)$ thỏa mãn $0 < tau_1 <= tau_2 < 1$ sao cho tổng chi phí trên tập hiệu chuẩn $cal(D)_("calib")$ là cực tiểu:
$ (tau_1^*, tau_2^*) = op("argmin")_(tau_1 <= tau_2) sum_(i in cal(D)_("calib")) C("Triage"(hat(f)(x_i); tau_1, tau_2), y_i, A_i) $

Bằng thuật toán tìm kiếm lưới (Grid Search) hai chiều trên $99,411$ giao dịch hiệu chuẩn, hệ thống xác định được cặp ngưỡng tối ưu toán học:
$ tau_1^* = 0.0050, quad tau_2^* = 0.9000 $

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
Hệ thống hiện thực hóa đường ống phòng vệ 4 tầng tuân thủ nguyên lý Fast-Fail:
- *Layer 1 (Schema Validator - Pydantic):* Kiểm tra tính toàn vẹn kiểu dữ liệu và biên số tiền ($0 < A <= 10^6$), ngắt lỗi HTTP 422 trong $< 2.0 "ms"$.
- *Layer 2 (Blocking Rule Engine):* Kiểm tra danh sách đen (Blacklist Card/IP) và giới hạn tần suất (Sliding Window Velocity Limiter: tối đa 2 giao dịch trong 30 giây), ngắt lỗi HTTP 403 trong $< 3.0 "ms"$.
- *Layer 3 (Idempotency Cache SHA-256):* Băm nội dung payload giao dịch thành chuỗi mã hóa SHA-256, tái sử dụng kết quả trong 300 giây nhằm chống lại các sự cố người dùng bấm liên tiếp nút thanh toán khi mạng chập chờn, phản hồi trong $< 2.0 "ms"$.
- *Layer 4 (Conformal ML Inference):* Thực thi suy luận LightGBM và định chuẩn Conformal 3 ngã rẽ.

*Kỹ thuật tối ưu hóa độ trễ 1-row (Template Caching & In-place Injection):*
Trong quá trình xử lý thời gian thực, việc khởi tạo một đối tượng DataFrame mới gồm 440 cột cho từng giao dịch mất tới xấp xỉ $80 "ms"$. Chúng tôi giải quyết triệt để nút thắt cổ chai này bằng cách tạo sẵn một mẫu mảng tĩnh trong bộ nhớ (`self._template`). Khi có giao dịch mới đến, hệ thống chỉ sao chép con trỏ tham chiếu và ghi đè trực tiếp các giá trị số vào vùng nhớ tương ứng. Kỹ thuật này giúp hạ thời gian tạo hàng dữ liệu đặc trưng từ $80 "ms"$ xuống chỉ còn *$2.2 "ms"$*, giúp độ trễ đuôi $p_99$ của toàn hệ thống duy trì ổn định ở mức *$27.57 "ms"$*.

#pagebreak()

== 3.8. Quy trình tương tác người dùng và Giao diện hai phân hệ
Để khép kín vòng đời quản trị rủi ro trong Hệ thống Thông tin, hệ thống cung cấp giao diện tương tác hai phân hệ:
+ *Phân hệ Khách hàng (Customer Checkout Simulator):*
  - Hỗ trợ mô phỏng giao dịch mua hàng qua nhập thẻ hoặc quét mã thanh toán.
  - Khi giao dịch rơi vào vùng an toàn ($P < 0.5\%$): Hệ thống thông báo phê duyệt tức thì không ma sát.
  - Khi giao dịch rơi vào vùng bất định ($0.5\% <= P < 90\%$): Hệ thống tự động kích hoạt hộp thoại Modal yêu cầu người dùng nhập mã xác thực OTP gửi qua tin nhắn SMS.
  - Khi giao dịch có nguy cơ gian lận cao ($P >= 90\%$): Hệ thống hiển thị cảnh báo từ chối thanh toán với lý do an ninh minh bạch.
+ *Phân hệ Quản trị viên Ngân hàng (Risk Control Tower):*
  - Bảng điều khiển giám sát thời gian thực hiển thị tỷ lệ phân phối 3 ngã rẽ qua biểu đồ động Chart.js.
  - Theo dõi tỷ lệ ngắt lỗi sớm ở các tầng ngoài cùng (Early Fast-Fail Exit Rate) nhằm đánh giá mức độ tiết kiệm tải CPU.
  - Bảng nhật ký kiểm toán giao dịch (Audit Stream) lưu vết chi tiết từng quyết định, điểm bất thường và tầng phòng thủ đã xử lý.
