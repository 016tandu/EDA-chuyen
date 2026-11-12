// ==============================================================================
// CHƯƠNG 5: THẢO LUẬN, ĐÁNH GIÁ ĐỘ TIN CẬY & HƯỚNG MỞ RỘNG
// ==============================================================================

= CHƯƠNG 5: THẢO LUẬN, ĐÁNH GIÁ ĐỘ TIN CẬY & HƯỚNG MỞ RỘNG

== 5.1. Đánh giá độ tin cậy khoa học (Threats to Validity)
Để bảo đảm tính nghiêm ngặt học thuật theo chuẩn nghiên cứu khoa học chuyên ngành Hệ thống Thông tin, chúng tôi tiến hành phân tích ba khía cạnh đe dọa độ tin cậy của công trình:

+ *Độ tin cậy nội tại (Internal Validity):*
  - Nguy cơ rò rỉ dữ liệu (Data Leakage): Việc phân chia tập dữ liệu ngẫu nhiên (Random K-Fold Cross-Validation) thường dẫn đến rò rỉ thông tin tương lai về quá khứ do tính chất phụ thuộc thời gian của các giao dịch thẻ. Chúng tôi triệt tiêu nguy cơ này bằng cách áp dụng phân chia nghiêm ngặt theo trục thời gian (Time-based Split) với ba tập Train, Calib và OOT Test hoàn toàn cách biệt.
  - Tính ổn định của kỹ nghệ đặc trưng: Toàn bộ các đặc trưng thống kê lũy kế (`amt_to_mean_card1`, `card_freq`) đều chỉ được tính toán dựa trên dữ liệu lịch sử đã xuất hiện trước thời điểm giao dịch phát sinh.
+ *Độ tin cậy bên ngoài (External Validity):*
  - Bộ dữ liệu thực nghiệm IEEE-CIS đại diện cho các giao dịch thương mại điện tử qua thẻ trực tuyến (Card-Not-Present). Khi chuyển giao sang các môi trường thanh toán khác như quẹt thẻ vật lý tại điểm bán (Point-of-Sale - POS) hoặc thanh toán xuyên biên giới, phân phối thời gian và hành vi gian lận có thể có sự khác biệt. Do đó, ngân hàng tiếp nhận cần tái hiệu chuẩn (Re-calibrate) các phân vị $hat(q)_0, hat(q)_1$ trên dữ liệu nội bộ trước khi áp dụng.
+ *Độ tin cậy khái niệm (Construct Validity):*
  - Các tham số trong ma trận chi phí ($c_("otp") = 0.05$ USD, $c_("fric") = 5.00$ USD, $c_("chargeback") = 15.00$ USD) được xây dựng dựa trên thông lệ trung bình của các cổng thanh toán quốc tế (Stripe, Adyen). Tuy nhiên, đối với các thị trường có chi phí SMS OTP cao hoặc tỷ lệ hủy đơn hàng lớn khi gặp thử thách xác thực, ngân hàng hoàn toàn có thể điều chỉnh lại trọng số ma trận để phù hợp với chiến lược kinh doanh cụ thể.

== 5.2. Các đánh đổi kỹ thuật và nghiệp vụ (Trade-offs)
+ *Đánh đổi giữa Trải nghiệm người dùng (Friction) và An toàn tài chính (Security):*
  - Khung đề xuất đưa $55.13\%$ giao dịch vào vùng thử thách OTP (Step-Up 2FA). Đánh đổi này cho phép hệ thống chặn đứng tới $96.13\%$ các vụ gian lận (giảm $94.54\%$ thiệt hại tài chính), nhưng đồng thời yêu cầu một tỷ lệ đáng kể khách hàng thực hiện thêm một thao tác nhập mã OTP.
  - Trong thực tế, các cổng thanh toán có thể kiểm soát mức độ ma sát này bằng cách nới lỏng mức ý nghĩa $alpha$ (ví dụ từ $0.05$ sang $0.01$ hoặc $0.10$) để thu hẹp vùng bất định tùy theo khẩu vị rủi ro trong từng giai đoạn kinh doanh.
+ *Đánh đổi giữa Bộ nhớ trong (In-Memory) và Hệ thống phân tán (Distributed Cache):*
  - Việc hiện thực bộ đệm Idempotency Cache và Rule Engine ngay trong bộ nhớ ứng dụng (In-memory) giúp đạt tốc độ siêu tốc ($< 2.0 "ms"$). Tuy nhiên, khi mở rộng quy mô hệ thống ra nhiều nút cụm (Multi-node Cluster), bộ nhớ đệm cần được đồng bộ qua các giải pháp như Redis Sentinel hoặc Dragonfly để tránh hiện tượng phân mảnh trạng thái giữa các phiên bản.

== 5.3. Hướng mở rộng sang Ví điện tử quốc nội và Cổng thanh toán Blockchain Web3
Theo định hướng phát triển của các hệ thống thanh toán hiện đại, khung định chuẩn phân loại rủi ro Conformal 3 ngã rẽ hoàn toàn có thể được mở rộng sang hai hệ sinh thái thanh toán mới nổi:

=== 5.3.1. Tích hợp Ví điện tử quốc nội (ZaloPay, MoMo) qua mã VietQR
Tại thị trường Việt Nam, xu hướng thanh toán không dùng tiền mặt đang dịch chuyển mạnh mẽ từ quẹt thẻ quốc tế sang các ví điện tử (ZaloPay, MoMo) và quét mã VietQR động:
- Khi người dùng quét mã VietQR trên cổng thương mại điện tử, ứng dụng thanh toán sẽ gửi yêu cầu thẩm định trước (Pre-checkout Risk Query) đến Fraud Engine.
- Thay vì gửi mã SMS OTP tốn kém chi phí viễn thông ($0.05$ USD), tầng giữa (Step-Up Challenge) có thể được thay thế bằng *Xác thực Sinh trắc học Không ma sát (Biometric FaceID / Vân tay)* tích hợp ngay trên ứng dụng ZaloPay. Điều này vừa giúp triệt tiêu chi phí gửi tin nhắn SMS, vừa loại bỏ hoàn toàn ma sát nhập liệu của người dùng.

=== 5.3.2. Cổng thanh toán tiền mã hóa và Hợp đồng thông minh (Web3 Blockchain Gateway)
Trong các giao dịch tài chính phi tập trung (Decentralized Finance - DeFi) hoặc cổng thanh toán bằng tiền mã hóa (Crypto / Stablecoin USDT / USDC), giao dịch một khi đã được xác nhận trên sổ cái chuỗi khối (On-Chain Finality) thì *hoàn toàn không thể đảo ngược (Irreversible)*:
- Tội phạm mạng thường sử dụng các công cụ trộn tiền (như Tornado Cash) hoặc tấn công rút cạn thanh khoản (Flash Loan Attack).
- Khung Conformal 3-Way Triage có thể được đặt tại cổng tiếp nhận giao dịch (Pre-signing Mempool Triage): Trước khi giao dịch được ký số (Cryptographic Signing), động cơ sẽ đánh giá điểm bất thường của địa chỉ ví gửi, khối lượng tiền và chữ ký thiết bị.
- Nếu giao dịch rơi vào vùng an toàn #sym.arrow.r Cho phép ký gửi tức thì; nếu rơi vào vùng bất định #sym.arrow.r Kích hoạt thử thách đa chữ ký (Multi-Signature Co-sign) hoặc yêu cầu xác minh danh tính phi tập trung (Decentralized Identity - DID), từ đó ngăn chặn hữu hiệu nguy cơ thất thoát tài sản số.
