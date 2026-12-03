# Hướng dẫn demo thanh toán

### Sandbox và bộ dữ liệu tái sử dụng

Đổi lựa chọn trong danh sách sẽ nạp ngay mã nguồn và số tiền tương ứng, đồng thời xóa kết quả cũ. Nút **Nạp dữ liệu kiểm thử** nạp lại giá trị gốc nếu đã sửa biểu mẫu. Sau khi phân tích, đối chiếu **Bản ghi #** cạnh mã giao dịch với mã nguồn đã chọn.

Khi có đường đi do mô hình trả về, cây D3 xuất hiện dưới kết quả giao dịch. Bấm **Hiển thị đồ thị** để vẽ lại. Trong hồ sơ `/transactions/{id}#decision-graph`, cây nằm ở phần đầu trang. Các nút và cạnh màu xanh nối từ gốc tới lá do LightGBM trả về. Chọn một nút hoặc bấm **Nút tiếp** để xem giá trị đầu vào, điều kiện chia và nhánh đã đi. Ví dụ, trong [ảnh giao dịch 3484630](sandbox-tree-example.png), V45 nhận giá trị 4 và đi sang phải tại ngưỡng xấp xỉ 3,5. Hai giao dịch có thể kết thúc tại cùng một lá trong cây đầu tiên nhưng có điểm tổng hợp khác nhau ở toàn bộ 339 cây của mô hình hiện tại. Biểu đồ chính sách bên dưới dùng điểm cuối cùng và ngưỡng do API trả về.

Trong **Giao dịch đơn**, chọn mã nguồn, bấm **Nạp dữ liệu kiểm thử**, rồi **Phân tích giao dịch**. Nút nạp điền biểu mẫu, máy chủ dựng hàng đặc trưng khi gửi yêu cầu. [Tải CSV mẫu gồm 440 đầu vào](../src/entrypoint/static/sandbox-transactions.csv). Có thể gửi nguyên cột `request_json` đến `POST /api/v1/simulation/triage`. Ô trống trong cột đặc trưng biểu thị dữ liệu thiếu.

| Mã nguồn | USD gốc | Điểm khi giữ nguyên | Quyết định khi tới mô hình |
| --- | ---: | ---: | --- |
| 3482916 | 39 | 0,28575% | Duyệt |
| 3482910 | 445 | 26,00324% | OTP |
| 3484630 | 47,217 | 98,79502% | Chặn |

CSV giữ ba mẫu trên và bổ sung 45 giao dịch từ tập kiểm thử theo thời gian. Mỗi nhóm quyết định có 16 mẫu. Trong **Chạy theo lô**, chế độ sandbox mặc định dùng cùng danh mục với **Giao dịch đơn**. Nhập 45 để gửi 15 giao dịch mỗi nhóm, hoặc 48 để gửi mọi mã nguồn đúng một lần. Cùng seed cho cùng thứ tự khi danh mục giữ nguyên. Nếu lô dài hơn 48, lượt lấy mẫu tiếp theo xáo lại danh mục. Nhãn nhóm mô tả kết quả dự kiến ở số tiền gốc. Mỗi lần gửi vẫn chạy qua luật và mô hình đang phục vụ.

Để tái lập, chỉ cần gửi `source_id`. Mã thẻ, lịch sử và các trường ẩn danh được cố định theo nguồn. Đổi số tiền sẽ tính lại log số tiền và hai tỷ lệ theo lịch sử. Để thử chặn trước khi chấm, nhập IP `192.168.1.99`. Để thử tần suất, gửi quá năm yêu cầu cùng thẻ trong 10 giây. Trong **Chạy theo lô**, chọn **Lấy mẫu từ bản ghi sandbox** để lấy nguyên từng bản ghi theo seed. Thẻ sandbox có định danh cố định qua các lô.

Khi nhập thủ công, trình duyệt kiểm tra biểu mẫu và gọi bước kiểm tra phía máy chủ trước khi gửi chấm điểm. Email và IP cần đúng cú pháp. IBAN và BIC là thông tin tham chiếu tùy chọn, được kiểm tra định dạng (IBAN gồm cấu trúc theo nước và checksum). Địa chỉ hỗ trợ văn bản Unicode. Khi chọn quốc gia, mã bưu chính bắt buộc theo định dạng Việt Nam (5 chữ số) hoặc Hoa Kỳ (ZIP hoặc ZIP+4). Các kiểm tra này không xác nhận địa chỉ, hộp thư hay tài khoản tồn tại.

Luồng `/api/v1/simulation/stream` phát các sự kiện khi xử lý. D3 vẽ cây khi máy chủ trả về lá, rồi bổ sung đóng góp của toàn mô hình khi có kết quả cuối. Chọn mã giao dịch để mở `/transactions/{id}` trong phiên máy chủ hiện tại. Khi luật chặn sớm, hồ sơ hiển thị lý do và tầng dừng.

Từ thư mục dự án chạy `uv run python -m uvicorn src.entrypoint.api.app:app --host 127.0.0.1 --port 8000`. FastAPI phục vụ cả API, HTML và D3 7.9.0. Kiểm tra `/api/v1/health` để xác nhận mô hình và bộ hiệu chuẩn đã nạp.

Để cài lại thư viện và đồng bộ bản D3 mà FastAPI phục vụ, chạy `npm ci` rồi `npm run build:charts`. Để tạo lại CSV từ các tệp Parquet và mô hình của dự án, chạy `uv run --locked python scripts/build_sandbox_catalog.py` rồi khởi động lại máy chủ để đọc danh mục mới.

Trên `/dashboard`, **Giao dịch đơn** dùng số tiền, mạng thẻ, loại thẻ, miền email và thiết bị để chấm. Số thẻ giả lập phục vụ luật tần suất, IP phục vụ danh sách chặn, địa chỉ chỉ được kiểm tra định dạng nhập. Các nguồn trong phần giải thích cho biết trường nào được nhập, suy ra, ước lượng, gán mặc định hoặc thiếu. Đối chiếu điểm với hai ngưỡng ra quyết định, rồi mở *Đường đi trong cây* để xem các nhánh của cây đầu tiên. Đóng góp SHAP dùng toàn bộ mô hình.

Trong **Chạy theo lô**, chọn 1–100 yêu cầu, seed và kịch bản. Các kịch bản ngoài sandbox sinh nhóm thẻ giả riêng cho mỗi lô. Với 4 yêu cầu ở chế độ xen kẽ IP thuộc danh sách chặn, yêu cầu 1 và 4 dừng tại luật IP. Với chế độ liên tiếp cùng thẻ, luật tần suất phụ thuộc số lần gửi trong cửa sổ 10 giây. Có thể dừng sau yêu cầu đang chạy. Chọn mã giao dịch để mở hồ sơ từng lần. OTP chờ người dùng xác thực.

Phân bố điểm chỉ tính những phản hồi có điểm. Tổng số và giá trị USD theo quyết định tính trên phản hồi đã nhận. P50/p95 đo từ lúc gửi đến khi trình duyệt đọc xong phản hồi. **Giám sát phiên** gồm toàn bộ yêu cầu mà máy chủ đã ghi nhận. Lô mô phỏng không có nhãn thực để tính precision, recall hoặc tổn thất tránh được. Mở **Phát lại dữ liệu có nhãn** để so kết quả mô hình với nhãn IEEE-CIS trên bản ghi OOT.

Xem tài liệu Word `Huong_dan_demo_thanh_toan.docx` tại thư mục gốc để có hướng dẫn đầy đủ và giới hạn của kết quả.

Chạy `.\.venv\Scripts\python.exe -m uvicorn src.entrypoint.api.app:app --host 127.0.0.1 --port 8000`, mở http://127.0.0.1:8000/dashboard và chọn Giao dịch mới.

Cả ba ví dụ dùng email demo@gmail.com, hạn 12/29 và CVC 123. Đây là thẻ giả lập, không dùng thẻ thật.

| Thẻ giả lập | USD | Mạng | Kết quả kiểm thử |
| --- | ---: | --- | --- |
| 4242 4242 4242 4242 | 39.00 | Visa | Duyệt |
| 5555 5555 5555 4444 | 445.00 | Mastercard | OTP |
| 5555 5555 5555 2222 | 47.22 | Mastercard | Chặn |

Thẻ giả lập liên kết với bản ghi kiểm thử tương ứng 3482916, 3482910 và 3484630. Hệ thống lấy đặc trưng từ bản ghi, thay số tiền, miền email và mạng thẻ theo form và tính lại các đặc trưng số tiền. Nhãn gốc chỉ mô tả giao dịch gốc. Với số thẻ khác, hệ thống dùng dữ liệu mặc định và nhiều trường thiếu.

Kết quả được mô hình tính khi thanh toán. Chọn **Xem kết quả trên dashboard** để xem điểm, ngưỡng, giải thích và nguồn dữ liệu. Với OTP, mã đúng là 123456. Đợi 10 giây nếu quy tắc tần suất chặn do gửi quá nhanh.

Số liệu đánh giá trong báo cáo giả định OTP chặn được gian lận. Pipeline hiện tính một số thống kê nhóm trước khi chia tập theo thời gian, có thể gây rò rỉ thông tin tương lai. Không dùng ba mẫu chọn trước làm bằng chứng về độ chính xác tổng thể.
