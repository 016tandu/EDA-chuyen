// ==============================================================================
// CHƯƠNG 1: GIỚI THIỆU & TỔNG QUAN ĐỀ TÀI
// ==============================================================================

= CHƯƠNG 1: GIỚI THIỆU & TỔNG QUAN ĐỀ TÀI

== 1.1. Bối cảnh nghiên cứu và Động lực thực tiễn
Sự phát triển vũ bão của thương mại điện tử (E-Commerce) và các dịch vụ tài chính công nghệ (FinTech) đã thúc đẩy khối lượng giao dịch thanh toán không tiền mặt trên toàn cầu tăng trưởng theo cấp số nhân. Trong hệ sinh thái này, hình thức thanh toán thẻ trực tuyến không xuất trình thẻ vật lý (*Card-Not-Present - CNP*) qua các cổng thanh toán điện tử (*Payment Gateway* như Stripe, CyberSource, VNPAY, Vesta) đóng vai trò huyết mạch kết nối giữa người mua hàng, đơn vị chấp nhận thanh toán (Merchant) và ngân hàng phát hành thẻ (Issuing Bank).

Tuy nhiên, đi đôi với sự thuận tiện là sự gia tăng đột biến của các hành vi gian lận thanh toán trực tuyến. Khác với giao dịch chuyển khoản liên ngân hàng truyền thống (yêu cầu lệnh ủy nhiệm chi và xác thực chủ tài khoản tại ứng dụng ngân hàng số), giao dịch thẻ CNP tại các cổng thanh toán thương mại điện tử chỉ yêu cầu các thông tin in trên thẻ (số thẻ PAN, ngày hết hạn và mã bảo mật CVV/CVC). Khi thông tin thẻ bị rò rỉ từ các vụ tấn công dữ liệu (Data Breach) hoặc bị đánh cắp qua các trang web giả mạo (Phishing), tội phạm mạng có thể dễ dàng thực hiện hàng loạt giao dịch gian lận tự động hóa. Theo báo cáo của tổ chức Nilson Report và Ủy ban Thương mại Liên bang Hoa Kỳ (FTC), thiệt hại tài chính toàn cầu do gian lận thẻ CNP gây ra đã vượt ngưỡng 35 tỷ USD mỗi năm và tiếp tục tăng trưởng phức tạp.

Trong các hệ thống thông tin thanh toán truyền thống, việc kiểm soát rủi ro chủ yếu dựa trên các tập luật tĩnh (rule-based expert systems) như chặn theo danh sách đen (Blacklist IP/Card), giới hạn số tiền tối đa hoặc kiểm tra khoảng cách địa lý. Khi tội phạm mạng sử dụng mạng lưới botnet phân tán, máy chủ proxy xoay vòng và danh tính tổng hợp (Synthetic Identity), hệ thống chuyên gia bộc lộ sự chậm chạp, cồng kềnh, chi phí nhân sự duy trì khổng lồ và không thể thích ứng kịp thời với các biến thể tấn công mới.

Nhằm giải quyết bài toán trên, các mô hình học máy (Machine Learning - ML) hiện đại như Cây quyết định tăng cường độ dốc (Gradient Boosting Decision Trees - GBDT như LightGBM, XGBoost) và Mạng nơ-ron sâu đã được tích hợp vào các cổng thanh toán. Dẫu vậy, việc triển khai học máy trong môi trường vận hành thực tế đang đối mặt với hai rào cản cốt lõi:
+ *Sự thiếu vắng độ bảo đảm toán học về độ bất định (Uncertainty Quantification):* Hầu hết các bộ phân loại nhị phân truyền thống chỉ đưa ra xác suất điểm đơn lẻ $hat(p) in [0, 1]$. Đối với các giao dịch nằm trong vùng ranh giới quyết định (ví dụ $hat(p) approx 0.48$ hoặc $0.52$), mô hình không thể phản ánh mức độ tự tin toán học của dự đoán. Việc cưỡng ép đưa ra quyết định nhị phân cứng nhắc (Duyệt hoặc Chặn) thường dẫn đến hai thái cực sai lầm tai hại: hoặc bỏ lọt gian lận (False Negative) gây thất thoát hàng nghìn USD, hoặc chặn nhầm khách hàng trung thành (False Positive) làm tổn thương nghiêm trọng uy tín thương hiệu.
+ *Tính bất đối xứng về chi phí tài chính (Asymmetric Financial Cost):* Trong nghiệp vụ thanh toán thương mại điện tử, giá trị thiệt hại khi để lọt một giao dịch gian lận (mất giá trị giao dịch $"TransactionAmt"$) lớn hơn rất nhiều so với chi phí phát sinh khi gửi một thử thách xác thực hai yếu tố (Step-Up 2FA/OTP, cấu hình trong `CostMatrix` là $0.20$ USD cho khách hợp lệ và $0.50$ USD cho gian lận). Các mô hình tối ưu theo hàm mất mát độ chính xác thuần túy (như Log-loss hay ROC-AUC) không thể tối ưu hóa trực tiếp dòng tiền thiệt hại thực tế của cổng thanh toán.

#pagebreak()

== 1.2. Mục tiêu nghiên cứu và Câu hỏi nghiên cứu (Research Questions)
Đề tài khóa luận của nhóm tác giả tập trung nghiên cứu, thiết kế kiến trúc và hiện thực hóa một hệ thống phòng thủ gian lận đa tầng với độ bảo đảm toán học Conformal (Conformal Prediction) kết hợp tối ưu hóa ma trận chi phí bất đối xứng để xây dựng cơ chế phân loại rủi ro 3 ngã rẽ (*3-Way Triage: Phê duyệt - Thử thách OTP - Chặn đứng*) trong hệ thống thông tin cổng thanh toán thương mại điện tử thời gian thực.

Công trình nghiên cứu của nhóm tác giả được dẫn dắt bởi bốn câu hỏi nghiên cứu khoa học chính:
- *$"RQ"_1$ (Về tính bảo đảm toán học):* Làm thế nào để mở rộng khung lý thuyết Mondrian Split Conformal Prediction nhằm cung cấp các tập nhãn dự đoán có bảo đảm độ phủ toán học nghiêm ngặt ($1 - alpha$) đối với bài toán dữ liệu gian lận có độ mất cân bằng lớp cực đoan (imbalanced fraud data)?
- *$"RQ"_2$ (Về tính tối ưu chi phí tài chính):* Làm thế nào để thiết lập một ma trận chi phí bất đối xứng nhằm tối ưu hóa các ngưỡng quyết định 3 ngã rẽ (Duyệt tự động - Thử thách OTP 2FA - Chặn đứng), giúp cực tiểu hóa tổng tổn thất tài chính thực tế so với các mô hình ngưỡng nhị phân truyền thống?
- *$"RQ"_3$ (Về hiệu năng thời gian thực trong kiến trúc phần mềm):* Làm thế nào để thiết kế một kiến trúc phần mềm phòng thủ nhiều tầng (Fast-Fail Architecture) đạt cam kết chất lượng dịch vụ (SLA) với độ trễ đuôi $p_99 < 40 "ms"$ khi phục vụ hàng triệu giao dịch thời gian thực?
- *$"RQ"_4$ (Về quản trị rủi ro & Trải nghiệm giao tiếp người dùng trong Hệ thống Thông tin):* Làm thế nào để xây dựng một khung phân loại rủi ro nghiệp vụ hoàn chỉnh (Risk Taxonomy) kết hợp cơ chế cảnh báo tương tác hai chiều (User Notification & Admin Oversight) nhằm cân bằng tối ưu giữa trải nghiệm khách hàng không ma sát và an toàn tài chính?

#pagebreak()

== 1.3. Đối tượng và Phạm vi nghiên cứu
- *Đối tượng nghiên cứu:* Các phương pháp định chuẩn bất định toán học phi tham số (Non-parametric Conformal Prediction), kỹ thuật hiệu chuẩn nhóm Mondrian (Mondrian Calibration), ma trận chi phí tối ưu trong học máy tài chính và kiến trúc phần mềm phân tán chịu tải cao (High-throughput Clean Architecture).
- *Dữ liệu thực nghiệm:* Bộ dữ liệu chuẩn quốc tế *IEEE-CIS Fraud Detection Benchmark* do tập đoàn thanh toán Vesta và Hiệp hội Trí tuệ Tính toán IEEE đồng bảo trợ, bao gồm 590,540 giao dịch thẻ tín dụng trực tuyến trong thế giới thực với 434 thuộc tính kỹ thuật.
- *Phạm vi kỹ thuật:* Khóa luận giới hạn phạm vi trong quy trình xử lý giao dịch thanh toán thẻ trực tuyến (Card-Not-Present Checkout), tập trung vào khâu phân luồng rủi ro trước khi ủy quyền giao dịch (Pre-authorization Triage Engine).

#pagebreak()

== 1.4. Đóng góp khoa học và Ý nghĩa thực tiễn của khóa luận
Công trình của nhóm tác giả mang lại những đóng góp nổi bật về cả mặt học thuật lẫn kỹ thuật ứng dụng trong chuyên ngành Hệ thống Thông tin:
+ *Về mặt học thuật:* Nhóm tác giả đề xuất quy trình tích hợp giữa Mondrian Split Conformal Prediction và giải thuật tối ưu ma trận chi phí trên tập hiệu chuẩn độc lập theo trục thời gian (Time-based Out-of-Time). Chứng minh bằng toán học và thực nghiệm khả năng kiểm soát tỷ lệ lỗi cục bộ theo từng lớp nhãn.
+ *Về mặt nghiệp vụ quản trị rủi ro HTTT:* Chuẩn hóa khung phân loại 5 cấp độ rủi ro thương mại điện tử (Risk Taxonomy) gắn liền với 4 tầng phòng thủ tương ứng, giải quyết triệt để sự xung đột giữa bài toán bảo vệ dòng tiền và duy trì trải nghiệm người dùng.
+ *Về mặt thực tiễn định lượng:* Đạt mức giảm thiểu *94.54%* tổn thất tài chính mô hình hóa trên 94,636 giao dịch kiểm thử ngoài thời gian (giảm từ 392,641.78 USD xuống còn 21,456.57 USD), chặn/bắt giữ *96.13%* số vụ gian lận (3,155 trên 3,282 giao dịch gian lận) so với mô hình baseline nhị phân $tau = 0.5$.
+ *Về mặt kiến trúc kỹ thuật:* Nhóm tác giả hiện thực hóa hoàn chỉnh hệ sinh thái phần mềm theo chuẩn Clean Architecture gồm 4 tầng phòng thủ (Schema #sym.arrow.r Rules #sym.arrow.r Cache #sym.arrow.r Conformal ML), đạt độ trễ đuôi $p_99 = 30.25 "ms"$ (trong kịch bản mô phỏng đa tầng Stage 4) và $35.89 "ms"$ (trong bài kiểm tải hỗn hợp Stage 3, đều dưới ngưỡng SLA $< 40 "ms"$), kèm giải trình TreeSHAP (`pred_contrib=True`), công cụ kiểm toán giao dịch OOT (`/test-transactions`) và bản thử nghiệm SQLite lưu vết nhân quả (`/stateful`).

#pagebreak()

== 1.5. Cấu trúc tổng thể của Khóa luận
Nội dung khóa luận được tổ chức thành 5 chương mạch lạc và nhất quán:
- *Chương 1: Giới thiệu & Tổng quan đề tài* – Trình bày bối cảnh thanh toán trực tuyến, động lực, 4 câu hỏi nghiên cứu và đóng góp của đề tài.
- *Chương 2: Cơ sở lý thuyết & Kiến trúc hệ thống nền tảng* – Hệ thống hóa lý thuyết cây quyết định GBDT, định chuẩn Conformal, ma trận chi phí, nguyên lý Clean Architecture và kiến trúc phòng thủ Fast-Fail.
- *Chương 3: Khung phân loại rủi ro & Phương pháp luận đề xuất* – Trình bày chi tiết khung phân loại rủi ro HTTT, cấu trúc không gian dữ liệu hiệu chuẩn, giải thuật Mondrian Conformal 2 phân vị, cơ chế phân loại 3 ngã rẽ, đường ống 4 tầng Fast-Fail và giao diện kiểm toán giải trình.
- *Chương 4: Hiện thực và Đánh giá* – Báo cáo toàn diện kết quả thực nghiệm OOT, đối chiếu thực nghiệm với các biến thể mô hình Student chưng cất và tương đồng đặc trưng trực tuyến (offline-online parity), kiểm chuẩn SLA độ trễ, đánh giá trung thực các đe dọa độ tin cậy (rò rỉ tổng hợp nhóm, ánh xạ đặc trưng trực tuyến) và hướng mở rộng sang ZaloPay/Blockchain.
- *Chương 5: Kết luận và Hướng phát triển* – Trả lời trực diện 4 câu hỏi nghiên cứu, đúc kết các đóng góp cho chuyên ngành Hệ thống Thông tin và định hướng tương lai.
