// ==============================================================================
// CHƯƠNG 5: KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN
// ==============================================================================

= CHƯƠNG 5: KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

== 5.1. Trả lời tường minh các câu hỏi nghiên cứu
Dựa trên nền tảng lý thuyết vững chắc và toàn bộ chuỗi thực nghiệm định lượng trên 590,540 giao dịch thực tế từ cổng thanh toán thương mại điện tử, nhóm nghiên cứu xin đưa ra câu trả lời trực tiếp cho bốn câu hỏi nghiên cứu khoa học đã đặt ra:

+ *Trả lời $"RQ"_1$ (Về bảo đảm độ phủ toán học trong dữ liệu mất cân bằng):*
  - Nhóm tác giả đã chứng minh rằng việc áp dụng kỹ thuật Mondrian Split Conformal Prediction cho phép phân hoạch không gian hiệu chuẩn theo từng lớp nhãn riêng biệt, qua đó tính toán độc lập hai giá trị phân vị hiệu chuẩn mẫu hữu hạn $hat(q)_0 = 0.0545$ và $hat(q)_1 = 0.9926$.
  - Trên tập kiểm thử ngoài thời gian OOT gồm $94,636$ giao dịch, mô hình đạt độ phủ thực nghiệm $94.27\%$ trên lớp hợp lệ và $93.94\%$ trên lớp gian lận, thỏa mãn nghiêm ngặt bảo đảm toán học lý thuyết ($1 - alpha = 95.0\%$) mà không hề bị hiện tượng mất cân bằng dữ liệu cực đoan làm suy giảm chất lượng.
+ *Trả lời $"RQ"_2$ (Về tối ưu hóa chi phí tài chính qua cơ chế 3 ngã rẽ):*
  - Bằng việc tích hợp ma trận chi phí bất đối xứng phản ánh đúng nghiệp vụ kinh doanh cổng thanh toán thẻ, thuật toán tìm kiếm lưới trên tập hiệu chuẩn đã xác định được cặp ngưỡng tối ưu toán học $(tau_1^* = 0.0050, tau_2^* = 0.9000)$.
  - So với cách tiếp cận nhị phân truyền thống ($tau = 0.5$), khung giải pháp đề xuất đã cắt giảm tổng thiệt hại tài chính từ $392,641.78$ USD xuống còn *$21,456.57$ USD* (đạt mức giảm *$94.54\%$*, tiết kiệm được *$371,185.21$ USD*), đồng thời chặn đứng *$96.13\%$* số vụ gian lận nhờ cơ chế định tuyến vùng bất định vào luồng thử thách xác thực 2 bước (Step-Up 2FA).
+ *Trả lời $"RQ"_3$ (Về kiến trúc phần mềm và hiệu năng thời gian thực):*
  - Nhóm tác giả đã hiện thực hóa thành công kiến trúc phòng thủ 4 tầng Fast-Fail (Schema #sym.arrow.r Rules #sym.arrow.r Cache #sym.arrow.r Conformal ML) tuân thủ triệt để nguyên lý Clean Architecture.
  - Kết hợp với kỹ thuật tối ưu hóa tạo hàng dữ liệu đặc trưng $1$-row dưới $2.2 "ms"$, toàn bộ hệ thống đạt độ trễ đuôi $p_99 = 27.57 "ms"$ (vượt xa cam kết SLA $< 40 "ms"$), đồng thời tầng phòng thủ sớm đã ngắt lọc thành công *$60.0\%$* các yêu cầu vi phạm hoặc trùng lặp trước khi chạm vào mô hình học máy.
+ *Trả lời $"RQ"_4$ (Về quản trị rủi ro & Trải nghiệm giao tiếp người dùng trong HTTT):*
  - Nhóm tác giả đã thiết lập hoàn chỉnh Khung phân loại 5 cấp độ rủi ro thương mại điện tử (Risk Taxonomy) gắn kết chặt chẽ với các hành động xử lý trong hệ thống thông tin.
  - Xây dựng hoàn chỉnh giao diện hai phân hệ (Dual-View Dashboard): cung cấp trải nghiệm thanh toán minh bạch kèm cảnh báo và hộp thoại OTP cho khách hàng, đồng thời cung cấp tháp điều khiển giám sát rủi ro thời gian thực cho quản trị viên cổng thanh toán.

#pagebreak()

== 5.2. Tóm tắt các đóng góp chính của đề tài
Tựu trung lại, công trình của nhóm nghiên cứu đã đóng góp cho chuyên ngành Hệ thống Thông tin các giá trị cốt lõi:
- *Đóng góp phương pháp luận:* Cầu nối vững chắc giữa lý thuyết xác suất thống kê hiện đại (Conformal Prediction) và bài toán kinh tế học máy ứng dụng (Cost-Sensitive Learning), giải quyết sự đánh đổi muôn thuở giữa rủi ro gian lận và ma sát khách hàng.
- *Đóng góp quản trị HTTT:* Khung phân loại rủi ro nghiệp vụ đa tầng (Risk Taxonomy) giúp các tổ chức tài chính chuyển đổi từ tư duy "chặn bừa - duyệt vội" sang tư duy "phòng thủ chiều sâu có bảo chứng toán học".
- *Đóng góp thực tiễn:* Một hệ sinh thái phần mềm hoàn chỉnh từ đường ống tiền xử lý dữ liệu (Parquet nén 89%), dịch vụ API FastAPI hiệu năng cao, cho tới bảng điều khiển viễn trắc rủi ro sẵn sàng chuyển giao ứng dụng.

#pagebreak()

== 5.3. Định hướng nghiên cứu trong tương lai
Trong các giai đoạn tiếp theo, nghiên cứu có thể được mở rộng theo các hướng triển vọng:
+ *Định chuẩn Conformal động trực tuyến (Online Adaptive Conformal Prediction):* Ứng dụng kỹ thuật cửa sổ trượt (Rolling Calibration Window) để tự động cập nhật các phân vị $hat(q)_0, hat(q)_1$ theo từng giờ, giúp hệ thống thích ứng tức thì với các đợt bùng phát gian lận mới mà không cần huấn luyện lại toàn bộ mô hình.
+ *Tích hợp Cổng thanh toán Ví điện tử (ZaloPay/MoMo) và Xác thực Sinh trắc học FIDO2:* Thay thế hoàn toàn mã OTP SMS bằng khóa bảo mật Passkey sinh trắc học (vân tay, khuôn mặt FaceID) nhằm triệt tiêu hoàn toàn chi phí viễn thông SMS OTP ($c_("otp")$) và loại bỏ hoàn toàn ma sát của khách hàng.
+ *Ứng dụng vào Cổng thanh toán Web3 Blockchain:* Mở rộng sang không gian tài chính phi tập trung (DeFi) để sàng lọc rủi ro địa chỉ ví độc hại trước khi ký giao dịch trên Smart Contract.
