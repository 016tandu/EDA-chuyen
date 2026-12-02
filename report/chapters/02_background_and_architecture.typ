// ==============================================================================
// CHƯƠNG 2: CƠ SỞ LÝ THUYẾT & KIẾN TRÚC HỆ THỐNG NỀN TẢNG
// ==============================================================================

= CHƯƠNG 2: CƠ SỞ LÝ THUYẾT & KIẾN TRÚC HỆ THỐNG NỀN TẢNG

== 2.1. Bài toán phát hiện gian lận trong Cổng thanh toán Thương mại điện tử
Cổng thanh toán thương mại điện tử (*E-Commerce Payment Gateway*) hoạt động như một thành phần trung gian trọng yếu trong hệ thống thông tin tài chính phân tán. Một giao dịch thẻ trực tuyến không xuất trình thẻ vật lý (*Card-Not-Present - CNP*) khi được người mua khởi tạo trên website bán hàng phải đi qua chuỗi quy trình xác thực đa bên: Cổng thanh toán tiếp nhận yêu cầu, chuyển qua Động cơ phân tích rủi ro (Fraud Risk Engine), gửi đến Mạng lưới chuyển mạch thẻ quốc tế (Card Schemes như Visa, Mastercard) và kết nối tới Ngân hàng phát hành thẻ (Issuing Bank) để ủy quyền trừ tiền.

Trong quy trình này, toàn bộ thời gian cho phép dành cho phân hệ phân tích rủi ro chỉ được dao động từ $30 "ms"$ đến $50 "ms"$ nhằm tránh gây nghẽn hàng đợi hoặc làm đứt gãy trải nghiệm thanh toán của khách hàng. Đồng thời, dữ liệu giao dịch thẻ CNP mang ba đặc thù kỹ thuật phức tạp:
+ *Tỷ lệ mất cân bằng dữ liệu cực đoan (Extreme Class Imbalance):* Trong hầu hết các hệ thống thực tế, tỷ lệ giao dịch gian lận chỉ chiếm từ $1\%$ đến $4\%$ tổng số giao dịch. Trong bộ dữ liệu chuẩn quốc tế IEEE-CIS, tỷ lệ gian lận được ghi nhận là $3.50\%$ ($20,663$ giao dịch gian lận trên tổng số $590,540$ giao dịch).
+ *Hiện tượng trôi dạt phân phối dữ liệu (Data Drift / Concept Drift):* Hành vi tiêu dùng của khách hàng hợp lệ biến đổi liên tục theo mùa vụ, ngày lễ và chu kỳ chi tiêu. Ngược lại, tội phạm mạng liên tục thay đổi địa chỉ IP, thay đổi dấu vân tay thiết bị và hoán đổi dải số định danh ngân hàng (BIN) nhằm né tránh các thuật toán phát hiện.
+ *Hệ quả tài chính bất đối xứng:* Sai lầm loại II (False Negative - bỏ lọt kẻ gian) gây mất mát trực tiếp toàn bộ số tiền hàng hóa cùng phí phạt bồi hoàn quốc tế (Chargeback Fee), trong khi sai lầm loại I (False Positive - từ chối nhầm khách VIP) làm tổn thương uy tín thương hiệu và mất doanh thu tiềm năng.

#pagebreak()

== 2.2. Nền tảng Cây quyết định (Decision Trees) và Gradient Boosted Trees (GBDT / LightGBM)
Trong bài toán phát hiện gian lận trên dữ liệu dạng bảng (Tabular Data), các mô hình học máy dựa trên họ thuật toán cây quyết định đóng vai trò là phương pháp tiếp cận chủ đạo nhờ khả năng xử lý xuất sắc các thuộc tính hỗn hợp (số và danh mục), chống chịu tốt với giá trị khuyết thiếu và có tốc độ suy luận nhanh.

=== 2.2.1. Cây quyết định đơn lẻ (Decision Tree)
Một cây quyết định đơn lẻ phân chia không gian đặc trưng $cal(X)$ thành các vùng hình chữ nhật rời rạc thông qua một chuỗi các câu hỏi nhị phân dạng If-Else. Tại mỗi nút phân chia (Split Node), thuật toán lựa chọn đặc trưng $j$ và ngưỡng giá trị $theta$ sao cho độ thuần nhất (Impurity) của các nút con là lớn nhất. Đối với bài toán phân loại, độ thuần nhất thường được định lượng bằng chỉ số tạp chất Gini:
$ "Gini"(D) = 1 - sum_(k=0)^1 p_k^2 $
trong đó $p_k$ là tỷ lệ mẫu thuộc lớp $k$ trong tập dữ liệu tại nút $D$. Tuy nhiên, một cây quyết định đơn lẻ thường có phương sai rất cao (High Variance) và dễ rơi vào tình trạng quá khớp (Overfitting) trên dữ liệu nhiễu.

#pagebreak()

=== 2.2.2. Kỹ thuật tập hợp Gradient Boosted Decision Trees (GBDT)
Để khắc phục hạn chế của cây đơn lẻ, giải thuật *Gradient Boosting Decision Trees (GBDT)* kết hợp một tập hợp gồm $M$ cây quyết định nối tiếp nhau theo nguyên lý học tăng cường (Boosting). Tại mỗi vòng lặp $m in {1, 2, dots, M}$, một cây quyết định mới $h_m(x)$ được huấn luyện để xấp xỉ phần dư (Residual), tức đạo hàm bậc một (Gradient) và đạo hàm bậc hai (Hessian) của hàm mất mát $L(y, hat(y))$:
$ g_i = frac(partial L(y_i, hat(y)_i^(m-1)), partial hat(y)_i^(m-1)), quad h_i = frac(partial^2 L(y_i, hat(y)_i^(m-1)), partial (hat(y)_i^(m-1))^2) $

Hàm dự đoán cuối cùng là tổng tuyến tính có trọng số của toàn bộ $M$ cây:
$ hat(f)(x) = sum_(m=1)^M eta h_m(x) $
với $eta in (0, 1]$ là tốc độ học (Learning Rate).

#pagebreak()

=== 2.2.3. Tối ưu hóa hiệu năng với LightGBM
Thuật toán *LightGBM (Light Gradient Boosting Machine)* do Microsoft Research phát triển đã đưa GBDT lên tầm cao mới về hiệu năng tính toán thông qua hai cải tiến đột phá:
+ *Lấy mẫu một phía dựa trên Gradient (GOSS - Gradient-based One-Side Sampling):* Thay vì duyệt qua toàn bộ mẫu dữ liệu, GOSS giữ lại toàn bộ các mẫu có độ lớn gradient lớn (các mẫu khó dự đoán) và chỉ lấy mẫu ngẫu nhiên một tỷ lệ nhỏ các mẫu có gradient nhỏ. Kỹ thuật này giúp giảm mạnh số phép tính mà vẫn duy trì độ chính xác của ước lượng thông tin.
+ *Gộp đặc trưng loại trừ lẫn nhau (EFB - Exclusive Feature Bundling):* Trong dữ liệu gian lận có nhiều biến thưa (Sparse Features) hiếm khi cùng nhận giá trị khác 0, EFB gộp các đặc trưng này thành một đặc trưng đơn lẻ, giúp giảm số chiều đặc trưng mà không làm mất mát thông tin.

Nhờ GOSS và EFB, LightGBM đạt tốc độ huấn luyện nhanh gấp $5$ đến $10$ lần và tốc độ suy luận nhanh gấp hàng chục lần so với XGBoost truyền thống, đáp ứng hoàn hảo yêu cầu tính toán trong các cổng thanh toán thời gian thực.

#pagebreak()

== 2.3. Khung lý thuyết Dự đoán Conformal (Conformal Prediction)
Mặc dù LightGBM xuất ra giá trị xác suất điểm $hat(p)(x) = P(Y = 1 | X = x)$, xác suất này không phản ánh mức độ tự tin thống kê của mô hình đối với từng giao dịch cụ thể. 

Lý thuyết Dự đoán Conformal (Conformal Prediction - CP) do Vladimir Vovk và các cộng sự khởi xướng là một khung toán học thống kê phi tham số (distribution-free, non-parametric framework) cho phép chuyển đổi bất kỳ mô hình học máy điểm nào thành một bộ dự đoán tập hợp (set-valued predictor) có bảo đảm toán học vững chắc trong mẫu hữu hạn (finite-sample statistical guarantee).

Giả định duy nhất của Conformal Prediction là tính khả hoán (Exchangeability) của dữ liệu: tức là phân phối xác suất đồng thời của chuỗi dữ liệu không thay đổi khi hoán vị thứ tự các quan sát.

Cho một mức ý nghĩa danh nghĩa $alpha in (0, 1)$ (thường chọn $alpha = 0.05$, tương ứng với độ tin cậy $1 - alpha = 95\%$), với mỗi mẫu mới $x_(n+1)$, bộ dự đoán Conformal sẽ xuất ra một tập hợp các nhãn khả dĩ $C(x_(n+1)) subset.eq {0, 1}$ sao cho:
$ bb(P)(Y_(n+1) in C(X_(n+1))) >= 1 - alpha $

=== 2.3.1. Phân biệt Phân vị hiệu chuẩn mẫu hữu hạn vs Tứ phân vị cổ điển
Trong thống kê mô tả cổ điển, người ta thường sử dụng *Tứ phân vị (Quartiles)* gồm ba điểm cắt $Q_1 = 25\%$, $Q_2 = 50\%$ (Trung vị), và $Q_3 = 75\%$ để chia tập dữ liệu thành 4 phần bằng nhau. Tuy nhiên, tứ phân vị hoàn toàn mang tính chất mô tả hình học phân phối của một mẫu quan sát đã biết trong quá khứ và *không đi kèm bất kỳ một chứng minh toán học nào về bảo đảm xác suất bao phủ cho các mẫu chưa nhìn thấy trong tương lai*.

Ngược lại, trong Conformal Prediction, thuật toán bắt buộc phải tính toán giá trị *Phân vị hiệu chuẩn mẫu hữu hạn (Finite-Sample Conformal Quantile)*:
$ hat(q) = "Quantile"(frac(ceil((n + 1)(1 - alpha)), n), {s_1, s_2, dots, s_n}) $
Điểm khác biệt cốt tử nằm ở hệ số hiệu chỉnh mẫu hữu hạn $frac(ceil((n + 1)(1 - alpha)), n)$: Hệ số này bù đắp chính xác phần sai số ngẫu nhiên phát sinh do tập hiệu chuẩn có kích thước hữu hạn $n$. Bằng định lý Vovk, đại lượng phân vị này bảo đảm tính hợp lệ xác suất nghiêm ngặt mà không đòi hỏi bất kỳ giả định nào về phân phối của dữ liệu (như phân phối chuẩn hay Poisson).

#pagebreak()

== 2.4. Lý thuyết Tối ưu hóa chi phí bất đối xứng (Cost-Sensitive Learning)
Học máy tối ưu chi phí (Cost-Sensitive Learning) nghiên cứu việc kết hợp ma trận tổn thất tài chính vào quá trình ra quyết định. Thay vì coi mọi sai số đều có giá trị ngang nhau, định lý của Charles Elkan chỉ ra rằng quyết định tối ưu phải là quyết định cực tiểu hóa kỳ vọng tổn thất tài chính (Conditional Expected Loss).

Trong đề tài này, ma trận chi phí (`CostMatrix` trong `src/domain/cost_matrix.py`) được thiết lập với các tham số cụ thể sau:
- Chi phí chấp thuận đúng giao dịch hợp lệ (`cost_tn`): $C("Approve", Y=0) = 0.0$ USD.
- Chi phí thử thách xác thực OTP 2FA trên khách hàng hợp lệ (`cost_step_up_legit`): $C("2FA", Y=0) = 0.20$ USD; trên giao dịch gian lận (`cost_step_up_fraud`): $C("2FA", Y=1) = 0.50$ USD (với giả định mô hình hóa rằng lớp 2FA ngăn chặn được giao dịch gian lận chuyển vào tầng giữa).
- Chi phí chặn nhầm khách hàng hợp lệ (`cost_fp`): $C("Block", Y=0) = 5.00$ USD; chi phí xử lý khi chặn đúng gian lận (`cost_tp`): $C("Block", Y=1) = 1.00$ USD.
- Chi phí bỏ lọt gian lận (Fraud Loss): $C("Approve", Y=1) = "TransactionAmt"$.

#pagebreak()

== 2.5. Nguyên lý Kiến trúc sạch (Clean Architecture) trong HTTT Tài chính
Để đảm bảo tính độc lập giữa nghiệp vụ cốt lõi và các công nghệ bên ngoài (frameworks, databases, web servers), hệ thống được xây dựng tuân thủ nghiêm ngặt nguyên lý *Clean Architecture* (Kiến trúc sạch) gồm 4 lớp tương ứng với cấu trúc thư mục `src/`:
+ *Lớp Thực thể Doanh nghiệp (`src/domain`):* Chứa đựng các quy tắc nghiệp vụ bất biến, độc lập hoàn toàn với framework bên ngoài. Bao gồm ma trận chi phí (`CostMatrix`), phân loại quyết định (`TriageDecision`), thực thể giao dịch (`TransactionRecord`, `TriageResult`) và cấu trúc định chuẩn (`ConformalPredictionSet`, `ConformalCalibrationConfig`, `CalibrationArtifacts`).
+ *Lớp Trường hợp Sử dụng (`src/usecase`):* Điều phối luồng xử lý và huấn luyện. Bao gồm động cơ Conformal (`ConformalEngine`), kỹ nghệ đặc trưng (`feature_engineering.py`, `causal_features.py`), huấn luyện mô hình cơ sở (`baseline_model.py`), truy xuất kiểm thử (`test_transaction.py`) và bộ điều phối 4 tầng (`PaymentTriageService`).
+ *Lớp Tiếp hợp (`src/adapter`):* Chuyển đổi dữ liệu và quản lý trạng thái ngoại vi. Bao gồm kho nạp mô hình (`ModelRepository`), bộ đệm lũy đẳng SHA-256 (`IdempotencyCache`), động cơ quy tắc an ninh (`RuleEngine`), bộ thu thập viễn trắc (`TelemetryCollector`) và kho lưu trữ SQLite thử nghiệm (`StatefulStore`).
+ *Lớp Cổng vào (`src/entrypoint`):* Điểm tiếp nhận tương tác API và giao diện web. Bao gồm ứng dụng FastAPI (`app.py`), bộ lọc kiểm tra cú pháp Pydantic (`schemas.py`) cùng các giao diện HTML (`dashboard.html`, `checkout.html`, `evidence.html`, `test-transactions.html`, `stateful.html`).

#pagebreak()

== 2.6. Triết lý Thiết kế Thất bại nhanh (Fast-Fail Defense Architecture)
Trong các đợt cao điểm mua sắm (Flash Sale hoặc Black Friday), cổng thanh toán phải xử lý hàng chục nghìn yêu cầu mỗi giây. Nếu mọi yêu cầu đều được chuyển thẳng đến mô hình học máy 440 đặc trưng, hệ thống sẽ nhanh chóng rơi vào tình trạng quá tải CPU (CPU saturation) và làm nghẽn hàng đợi giao dịch. Do đó, hệ thống ứng dụng nguyên lý *Thất bại nhanh (Fast-Fail)*: Các yêu cầu vi phạm cú pháp hoặc nằm trong danh sách đen bị ngắt lỗi ngay lập tức ở các tầng ngoài cùng với độ trễ dưới $3 "ms"$, chỉ các giao dịch hợp thức mới được chuyển tiếp vào tầng suy luận học máy.

#pagebreak()

== 2.7. Tổng hợp các nghiên cứu liên quan và Định vị đóng góp
Bảng sau đây tổng hợp và so sánh giải pháp của khóa luận với các công trình nghiên cứu tiêu biểu trong lĩnh vực:

#v(0.2cm)

#figure(
  table(
    columns: (1.8fr, 1.3fr, 1.4fr, 1.3fr, 1.2fr),
    align: (left + horizon, center + horizon, center + horizon, center + horizon, center + horizon),
    table.header(
      [*Công trình nghiên cứu*],
      [*Mô hình cơ sở*],
      [*Định lượng bất định*],
      [*Cơ chế 3-Way Triage*],
      [*Độ trễ thời gian thực*]
    ),
    [Dal Pozzolo et al. (2015)], [Random Forest], [Không (Point $hat(p)$)], [Không (2-way)], [Trung bình],
    [Lebichot et al. (2020)], [XGBoost / DNN], [Ensemble (Chậm)], [Không (2-way)], [Kém ($>200 "ms"$)],
    [Angelopoulos et al. (2021)], [Neural Net], [Split Conformal], [Không (Chỉ xuất tập)], [N/A (Offline)],
    [Guan & Tibshirani (2022)], [Gradient Boost], [Conformal Prediction], [Không (2-way)], [N/A (Lý thuyết)],
    [*Đề tài Khóa luận này*], [*LightGBM GBDT*], [*Mondrian CP ($95\%$)*], [*Có (Cost Matrix)*], [*Siêu tốc ($<30 "ms"$)*]
  ),
  caption: [Bảng so sánh tổng quan các công trình nghiên cứu liên quan và định vị đóng góp],
) <tab:related_work>
