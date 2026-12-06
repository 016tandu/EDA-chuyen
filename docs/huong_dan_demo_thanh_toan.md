# Hướng dẫn demo thanh toán

### Tổng quan, giám sát và hồ sơ giao dịch

Tổng quan bố trí sáu KPI ở đầu trang, dùng nhất quán màu xanh cho duyệt, vàng cam cho OTP và đỏ cho chặn. Biểu đồ **Hoạt động giao dịch** đặt tổng số giao dịch và số bị chặn cạnh nhau theo ngày UTC. Số bị chặn gộp chặn bởi mô hình và luật. Tiền trên KPI dùng USD, điểm rủi ro trong bảng hiển thị phần trăm. Khoảng điểm trong bộ lọc nhập theo thang 0–1.

Nguồn và ngày nằm trong bộ lọc thường dùng. **Bộ lọc nâng cao** chứa mã lô, thiết bị, khoảng điểm và cách sắp xếp. Khi URL có điều kiện nâng cao, phần này tự mở và điền điều kiện đang dùng. Khoảng ngày và điểm bị đảo ngược được báo ngay trên biểu mẫu.

**Làm mới** đọc dữ liệu ngay. **Tạm dừng tự cập nhật** giữ nguyên bảng để tra cứu; **Tiếp tục tự cập nhật** đọc lại và khôi phục chu kỳ 5 giây. Nếu mất kết nối, bảng đã tải được giữ lại và giao diện ghi thời điểm dữ liệu thành công gần nhất, kèm **Thử lại**. Khi đọc dữ liệu lần đầu, trạng thái đang tải xuất hiện trước kết quả. Nếu không có bản ghi khớp, trang hiển thị trạng thái rỗng.

Thông báo **giao dịch đang chờ xác thực OTP** đếm trạng thái hiện tại PENDING_OTP trong phạm vi đã lọc. Chọn liên kết để mở đúng nhóm đang chờ. Trên giám sát, có thể lọc đồng thời quyết định ban đầu và trạng thái hiện tại. Sau khi mở hồ sơ từ một danh sách, liên kết quay lại giữ bộ lọc của danh sách trong cùng tab.

Thanh điều hướng bên trái dùng chung trên tổng quan, giám sát, hồ sơ giao dịch và các báo cáo. Nút **Ẩn điều hướng / Mở điều hướng** thu gọn thanh này. Trên điện thoại, thanh điều hướng đóng khi mở trang; bấm **Mở điều hướng** để xem các mục, nhấn Escape để đóng. Mục đang mở được đánh dấu. Toàn bộ UI cố định giao diện sáng. Lựa chọn chế độ tối từng lưu trên trình duyệt được xóa khi mở portal.

Phần phía trên tổng quan và giám sát hiển thị nguồn, mã lô và khoảng thời gian đang lọc. Ngày lọc dùng UTC; giờ trong bảng dùng múi giờ của trình duyệt. Khi cập nhật thất bại, thông báo lỗi và nút **Thử lại** xuất hiện. Những hàng đã tải vẫn giữ trên màn hình để tra cứu, với trạng thái cập nhật bị gián đoạn.

Hồ sơ giao dịch có bốn thông tin tóm tắt trước đồ thị — giá trị, điểm, quyết định ban đầu và trạng thái hiện tại. Sau khi xác thực OTP thành công, quyết định ban đầu vẫn thể hiện yêu cầu OTP, còn trạng thái hiện tại thể hiện đã xác thực. Mã băm mô hình và chính sách nằm trong mục mở rộng **Phiên bản mô hình và chính sách**.

Mở `/analytics` để xem các giao dịch từ mô phỏng thủ công, sandbox và trang thanh toán có lưu hồ sơ. `/dashboard` vẫn là nơi tạo giao dịch. Sau một lô, chọn **Xem tổng quan của lô này**. Chọn **Yêu cầu OTP** trên tổng quan để mở danh sách đã lọc. CSV xuất toàn bộ giao dịch khớp bộ lọc. Nhấn mã giao dịch để đọc quyết định ban đầu, trạng thái thanh toán, nhật ký OTP, phiên bản mô hình và cây. Có thể chọn một cây khác của cùng mô hình. Thời gian lọc là ngày UTC lúc mô phỏng. `source_seconds` trong CSV là đồng hồ tương đối của giao dịch IEEE-CIS gốc.

Từ **Phân tích chuyên sâu**, có thể xem nhóm giá trị, loại thiết bị đã ghi nhận, tiến trình OTP, báo cáo baseline và Teacher/Student OOT, thử ngưỡng và SHAP. Hai trang thử ngưỡng và SHAP dùng 48 bản ghi sandbox. Tập mẫu cân bằng này chỉ dùng để minh họa. Trang hệ thống đọc trạng thái dịch vụ và kiểm tra kết nối kho dữ liệu.

Chạy `uv run --locked python -m uvicorn src.entrypoint.api.app:app --host 127.0.0.1 --port 8000` từ thư mục dự án. Mặc định máy chủ ghi hồ sơ vào `data/analytics/portal.sqlite3`. Để dùng PostgreSQL, tạo một database trống và đặt `$env:FRAUD_DATABASE_URL = "postgresql+psycopg://USER:PASSWORD@localhost:5432/DATABASE"` trong PowerShell trước khi chạy. Tài khoản cần quyền tạo bảng trong database đó. Giữ cùng cấu hình khi khởi động lại để mở lại hồ sơ. Các hồ sơ chỉ tồn tại trong RAM của phiên bản A thuộc về tiến trình cũ.

Mốc mã nguồn trước khi triển khai analytics là Git tag `version-a`, commit `2ac46b7`. Kiểm tra bằng `git rev-list -n 1 version-a`. Dữ liệu Parquet cục bộ và kho giao dịch được lưu riêng với Git.

### Sandbox và bộ dữ liệu tái sử dụng

Đổi lựa chọn trong danh sách sẽ nạp ngay mã nguồn và số tiền tương ứng, đồng thời xóa kết quả cũ. Nút **Nạp dữ liệu kiểm thử** nạp lại giá trị gốc nếu đã sửa biểu mẫu. Sau khi phân tích, đối chiếu **Bản ghi #** cạnh mã giao dịch với mã nguồn đã chọn.

Khi có kết quả mô hình, D3 dựng toàn bộ cây đang chọn trong một SVG. Tất cả nút và lá hiển thị ngay, đường giao dịch được tô xanh, các nhánh khác màu xám. Mỗi nút chia có điều kiện và tên đặc trưng; nút trên đường giao dịch ghi thêm đầu vào. Mỗi lá ghi mã và giá trị. Di chuột vào nút để đọc điều kiện gốc đầy đủ. Biểu diễn số trên hình được rút gọn để dễ đọc.

**Vừa khung** khôi phục toàn cảnh. **Phóng to / Thu nhỏ** và kéo hình giúp đọc chữ trên màn hình nhỏ. **Xem toàn màn hình** mở rộng khung vẽ. **Tải SVG / Tải PNG** xuất toàn bộ cây, gồm chú giải và số nút, vào một ảnh dù màn hình đang phóng to. SVG giữ nhãn vector; PNG được xuất ở độ phân giải cao. Ví dụ cây đầu tiên của mô hình hiện có 125 nút, 124 nhánh và 63 lá nên ảnh đầy đủ cần kích thước lớn để đọc được nhãn. Bấm **Hiển thị đồ thị** để vẽ lại.

Trong hồ sơ `/transactions/{id}`, đọc **Vì sao giao dịch nhận quyết định này** trước để biết điểm nằm ở đâu so với ngưỡng. Ba đóng góp SHAP lớn nhất cho biết những đặc trưng tác động nhiều nhất lên điểm của toàn mô hình. Sau đó chọn **Theo dõi đường đi trong cây** để xem từng bước trong một cây. Mã V, C, D và id chưa có ý nghĩa nghiệp vụ được công bố sẽ được ghi là đặc trưng ẩn danh. Giá trị thiếu được hiển thị rõ.

Hai giao dịch có thể tới cùng một lá trong cây đầu tiên nhưng có điểm khác nhau trên toàn bộ tổ hợp cây. Nhật ký, dữ liệu nguồn và phân tích SHAP đầy đủ nằm trong các phần mở rộng phía dưới. Khi luật chặn trước khi chấm điểm, phần kết quả hiển thị lý do dừng.

Trong **Giao dịch đơn**, chọn mã nguồn, bấm **Nạp dữ liệu kiểm thử**, rồi **Phân tích giao dịch**. Nút nạp điền biểu mẫu, máy chủ dựng hàng đặc trưng khi gửi yêu cầu. [Tải CSV mẫu gồm 440 đầu vào](../src/entrypoint/static/sandbox-transactions.csv). Có thể gửi nguyên cột `request_json` đến `POST /api/v1/simulation/triage`. Ô trống trong cột đặc trưng biểu thị dữ liệu thiếu.

| Mã nguồn | USD gốc | Điểm khi giữ nguyên | Quyết định khi tới mô hình |
| --- | ---: | ---: | --- |
| 3482916 | 39 | 0,28575% | Duyệt |
| 3482910 | 445 | 26,00324% | OTP |
| 3484630 | 47,217 | 98,79502% | Chặn |

CSV giữ ba mẫu trên và bổ sung 45 giao dịch từ tập kiểm thử theo thời gian. Mỗi nhóm quyết định có 16 mẫu. Trong **Chạy theo lô**, chế độ sandbox mặc định dùng cùng danh mục với **Giao dịch đơn**. Nhập 45 để gửi 15 giao dịch mỗi nhóm, hoặc 48 để gửi mọi mã nguồn đúng một lần. Cùng seed cho cùng thứ tự khi danh mục giữ nguyên. Nếu lô dài hơn 48, lượt lấy mẫu tiếp theo xáo lại danh mục. Nhãn nhóm mô tả kết quả dự kiến ở số tiền gốc. Mỗi lần gửi vẫn chạy qua luật và mô hình đang phục vụ.

Để tái lập, chỉ cần gửi `source_id`. Mã thẻ, lịch sử và các trường ẩn danh được cố định theo nguồn. Đổi số tiền sẽ tính lại log số tiền và hai tỷ lệ theo lịch sử. Để thử chặn trước khi chấm, nhập IP `192.168.1.99`. Để thử tần suất, gửi quá năm yêu cầu cùng thẻ trong 10 giây. Trong **Chạy theo lô**, chọn **Lấy mẫu từ bản ghi sandbox** để lấy nguyên từng bản ghi theo seed. Thẻ sandbox có định danh cố định qua các lô.

Khi nhập thủ công, trình duyệt kiểm tra biểu mẫu và gọi bước kiểm tra phía máy chủ trước khi gửi chấm điểm. Email và IP cần đúng cú pháp. IBAN và BIC là thông tin tham chiếu tùy chọn, được kiểm tra định dạng (IBAN gồm cấu trúc theo nước và checksum). Địa chỉ hỗ trợ văn bản Unicode. Khi chọn quốc gia, mã bưu chính bắt buộc theo định dạng Việt Nam (5 chữ số) hoặc Hoa Kỳ (ZIP hoặc ZIP+4). Các kiểm tra này không xác nhận địa chỉ, hộp thư hay tài khoản tồn tại.

Luồng `/api/v1/simulation/stream` phát các sự kiện khi xử lý. D3 vẽ cây khi máy chủ trả về lá, rồi bổ sung đóng góp của toàn mô hình khi có kết quả cuối. Chọn mã giao dịch để mở hồ sơ đã lưu tại `/transactions/{id}`. Khi luật chặn sớm, hồ sơ hiển thị lý do và tầng dừng.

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
