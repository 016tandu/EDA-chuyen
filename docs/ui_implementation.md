# Theo dõi triển khai giao diện

## Cập nhật thứ bậc nội dung và tương tác dashboard

Tổng quan đặt nguồn và phạm vi dữ liệu cạnh tiêu đề, tiếp theo là bộ lọc và sáu KPI. Biểu đồ chính so sánh số giao dịch và số bị chặn theo ngày. Phân bố quyết định có tổng số ở tâm và chú giải gồm số lượng/tỷ lệ, liên kết đến danh sách. Histogram và thống kê giờ là các biểu đồ hỗ trợ.

API overview bổ sung trường blocked trong mỗi phần tử days và pending_otp ở cấp tổng quan. Các trường cũ giữ nguyên. blocked đếm quyết định BLOCK hoặc RULE_BLOCK; pending_otp đếm trạng thái hiện tại PENDING_OTP. API lọc bổ sung payment_status, dùng chung cho tổng quan, danh sách và CSV.

Giám sát có bộ lọc thường dùng và bộ lọc nâng cao mở theo nhu cầu. Bảng phân biệt quyết định ban đầu với trạng thái hiện tại, căn phải cột số, hiển thị ngày/giờ thành hai dòng và dùng nhãn quyết định có màu. Vạch dưới điểm rủi ro biểu diễn chính giá trị score trên thang 0–1. Các trường hợp chưa chấm giữ nhãn Chưa chấm.

Thêm làm mới thủ công, tạm dừng/tiếp tục tự cập nhật, trạng thái tải lần đầu, thông báo kết quả rỗng và kiểm tra khoảng ngày/điểm. Lỗi cập nhật giữ bảng cũ và ghi lại thời điểm dữ liệu thành công gần nhất. Chuyển từ danh sách sang hồ sơ giữ đường quay lại danh sách cùng bộ lọc trong sessionStorage của tab.

Hồ sơ hiển thị nguồn và thời gian địa phương dưới tiêu đề. Lý do quyết định nằm trước đồ thị. Thông tin ngưỡng, prediction set và alpha chuyển vào phần mở rộng để người đọc chọn xem. Toàn bộ cây vẫn nằm trong một SVG và hỗ trợ xuất ảnh.

Kiểm chứng gồm 17 kiểm thử backend liên quan, sau đó chạy lại kiểm thử analytics với các đối chiếu mới về blocked, pending_otp và payment_status. Luồng Chrome kiểm tra lô 48 giao dịch, danh sách OTP 16 dòng và CSV, đổi cây, quay lại đúng danh sách đã lọc, tạm dừng không gọi API trong một chu kỳ nền, tiếp tục nhận giao dịch mới, cùng khôi phục sau lỗi kết nối. Kiểm tra riêng xác nhận trạng thái tải lần đầu, kết quả rỗng và chặn khoảng ngày đảo ngược. Ảnh của ba màn hình trên desktop 1440px và mobile 390px đã được xem trực quan; không tràn ngang toàn trang. Bảng trên mobile cuộn trong khung riêng.

## Cập nhật toàn cảnh cây và giao diện sáng

Theo yêu cầu mới, toàn bộ UI cố định giao diện sáng. Nút đổi theme, CSS chế độ tối và cơ chế theo theme hệ điều hành đã được gỡ. Portal xóa tùy chọn analytics-theme cũ để người đã dùng giao diện tối mở lại đúng giao diện sáng.

Phần cây hiển thị đầy đủ một cây LightGBM trong một SVG ngay khi mở hồ sơ. Cây đầu tiên của mô hình hiện có 125 nút, 124 cạnh và 63 lá. Các nút có điều kiện, tên đặc trưng và giá trị lá; đường đi của giao dịch tô xanh và có đầu vào. Toàn bộ nhánh được lấy từ model dump. Backend bổ sung metadata cho tất cả các nút, giữ nguyên cấu trúc và dự đoán. Với hồ sơ cũ, API dựng bổ sung metadata khi mã băm mô hình khớp; khi phiên bản không khớp, hình ghi rõ phần mô tả còn thiếu.

Tải SVG hoặc PNG xuất toàn bộ hình ở kích thước lớn, có chú giải, số cây, số nút/lá và giá trị cây tại lá đã chọn. Hình xuất luôn ở toàn cảnh, độc lập với mức phóng to hiện tại. Phóng to, kéo ảnh và toàn màn hình hỗ trợ đọc các nhãn trên UI. Cách xem theo từng bước trước đây đã được thay thế.

Ảnh mẫu xuất trực tiếp từ UI được lưu tại [ui_tree_full.png](ui_tree_full.png) và [ui_tree_full.svg](ui_tree_full.svg). PNG có kích thước 4820 × 6500 pixel. Ví dụ dùng hồ sơ 4002442932304484, cây 1, đường đi tới lá 39.

Đã kiểm tra số lượng 125 nút, 124 cạnh, số nút xanh khớp trace; xuất PNG và SVG sau khi phóng to vẫn giữ toàn bộ cây. Kiểm tra Chrome với prefers-color-scheme tối và localStorage cũ trên chín route analytics xác nhận UI sáng và không còn nút đổi theme. Kiểm thử lô 48 giao dịch, vẽ lại và phục hồi tải D3 đạt. Mười kiểm thử sandbox/analytics đạt; kiểm thử analytics được chạy lại sau khi bổ sung các đối chiếu metadata nút. Tài liệu Word giới thiệu UI đã cập nhật cách xem toàn cảnh và giao diện sáng cố định, xuất kiểm tra bằng Word và xem lại cả bốn trang.

Các phần lịch sử bên dưới ghi lại thiết kế ở thời điểm trước thay đổi này.

## Cập nhật ngày 06/12/2026 về cách đọc quyết định

Trang hồ sơ đưa lý do quyết định theo điểm và ngưỡng lên trước sơ đồ. Ba đặc trưng có trị tuyệt đối SHAP lớn nhất được hiển thị với dấu cộng hoặc trừ theo log-odds. Dữ liệu nguồn, nhật ký và SHAP chi tiết được mở theo nhu cầu.

Cây D3 mặc định hiển thị đường đi thực tế thành các nút có nhãn, theo thứ tự gốc tới lá. Mỗi nút nêu tên đặc trưng, giá trị đầu vào và hướng đi. Bảng giải thích bên cạnh cho biết điều kiện chính xác của nút. Nút Bước trước và Bước tiếp đồng bộ nút được chọn và vị trí cuộn. Toàn bộ các nhánh được xem trong mục mở rộng. Cách vẽ này dùng cùng trace và leaf index mà API đã lưu.

Các trường ẩn danh được ghi đúng mã và tình trạng thiếu. Giá trị lá luôn gắn với số thứ tự cây đang chọn. Tổng điểm của tổ hợp và quyết định chính sách được trình bày riêng ở đầu hồ sơ.

Ngưỡng số trong bảng giải thích được định dạng để dễ đọc. Mục Xem điều kiện gốc của mô hình giữ nguyên toán tử và giá trị đầy đủ trong API để đối chiếu. Việc định dạng chữ không tham gia tính toán hay lựa chọn nhánh.

Tiêu đề hồ sơ được rút gọn để mã giao dịch không chiếm dòng tiêu đề chính. Màu của KPI, tóm tắt quyết định và đóng góp tăng/giảm được dùng nhất quán. Các phần mở rộng giúp người xem đọc lý do và đường đi trước khi xem dữ liệu kỹ thuật.

Kiểm chứng lượt thay đổi này trên cổng 8814 gồm 10 kiểm thử backend cho sandbox và analytics. Kiểm tra Chrome xác nhận lô 48 bản ghi, ba ví dụ có điểm khác nhau, phục hồi D3 và vẽ lại đồ thị. Đường đi mặc định có số nút bằng số điều kiện trong trace cộng một nút lá. Kiểm tra bổ sung đi qua từng bước đến đúng lá, đối chiếu nguyên văn điều kiện gốc, mở toàn cảnh để đếm nhánh theo topology và xác nhận diễn giải đổi đúng số thứ tự khi chọn cây thứ hai. Nút chuyển bước được giữ dưới thanh đầu trang khi cuộn. Desktop và mobile ở chế độ sáng/tối đã được xem qua ảnh chụp. JavaScript qua node --check.

## Tài liệu giới thiệu ngày 06/12/2026

[Giới thiệu chức năng UI Payment Shield](Gioi_thieu_chuc_nang_UI_Payment_Shield.docx) là tài liệu Word dùng để giới thiệu sản phẩm và chuẩn bị demo. Tài liệu mô tả 12 nhóm chức năng đang có, các tiện ích hỗ trợ, công cụ triển khai và một kịch bản từ chạy lô đến xem hồ sơ cùng cây D3. Cách đếm 12 nhóm trong tài liệu gồm 3 nhóm vận hành, 2 nhóm tạo/phát lại giao dịch và 7 báo cáo. Nội dung được đối chiếu với template, JavaScript, API và package.json hiện hành.

Tài liệu ghi rõ nguồn dữ liệu của từng báo cáo, phạm vi 48 mẫu sandbox, sự khác nhau giữa quyết định ban đầu và trạng thái OTP, cùng vai trò riêng của PoC lịch sử Student.

File Word gồm 4 trang. Đã xuất PDF kiểm tra bằng Microsoft Word và xem trực quan cả bốn trang, xác nhận bảng và tiếng Việt hiển thị đầy đủ. PDF và ảnh kiểm tra được giữ trong thư mục tạm phục vụ kiểm tra bố cục.

## Cập nhật ngày 05/12/2026

Mỗi thay đổi giao diện cần cập nhật hướng dẫn sử dụng hoặc tiêu chí nghiệm thu liên quan, ghi rõ bước kiểm tra và kết quả. Những thay đổi cách tính chỉ số, dữ liệu, mô hình hoặc phương pháp đánh giá cần được đối chiếu với luận văn.

### Điều hướng và bố cục

Tổng quan, giám sát, hồ sơ và các báo cáo dùng chung thanh điều hướng bên trái. Các nhóm gồm vận hành, rủi ro, mô hình và hệ thống. Tệp mẫu portal-navigation.html được chèn ở tầng phục vụ HTML để các trang có cùng danh sách. Mục đang mở có aria-current. Bố cục desktop cho phép thu gọn điều hướng; ở độ rộng tối đa 1050px, thanh điều hướng mở bằng nút, có thể đóng bằng Escape hoặc thao tác bên ngoài. Khi mở trên mobile, focus chuyển đến liên kết đầu tiên.

Sáng/tối được điều khiển bằng portal-shell.js và dùng chung lựa chọn lưu trong trình duyệt. Đồ thị cây, chính sách và SHAP có nền sáng riêng để giữ độ tương phản của các nhãn và đường vẽ.

### Các màn hình đã chỉnh

| Route | Nội dung |
| --- | --- |
| / và /analytics | KPI, bộ lọc, phạm vi nguồn/lô, biểu đồ và giao dịch gần nhất |
| /analytics/transactions | Bộ lọc nâng cao, bảng, phân trang và xuất CSV |
| /transactions/{id} | Tóm tắt tiền/điểm/quyết định/trạng thái trước cây; truy vết, SHAP và nhật ký |
| /analytics/reports/{view} | Điều hướng và sáng/tối đồng nhất giữa các báo cáo |

Trang mô phỏng /dashboard tiếp tục dùng bố cục bàn vận hành. Liên kết từ tổng quan mở trực tiếp chế độ chạy lô. Trang /stateful là PoC lịch sử Student với dữ liệu và mô hình riêng, được ghi rõ trên liên kết.

Khi truy vấn tổng quan hoặc danh sách lỗi, giao diện hiển thị thông báo và nút Thử lại. Dữ liệu đã nhận được giữ để tra cứu, đồng thời dòng trạng thái thông báo cập nhật bị gián đoạn. Phạm vi dữ liệu ghi nguồn, mã lô, ngày UTC. Bảng giao dịch hiển thị giờ địa phương theo trình duyệt.

### Kiểm chứng

Chạy bằng uv và uvicorn theo hướng dẫn demo. Dùng node scripts/check_analytics_portal.cjs với URL máy chủ đang chạy. Script kiểm tra lô 48 nguồn, KPI OTP 16 dòng, CSV 16 bản ghi, chuyển sang cây thứ hai, cập nhật từ cửa sổ khác, lựa chọn theme giữ khi chuyển trang, điều hướng mobile mở/đóng bằng Escape và không tràn ngang ở 390px.

Lượt kiểm tra ngày 05/12/2026 trên cổng 8813 đạt các kiểm tra trên. Pytest với tests/test_stage4_dashboard.py và tests/test_analytics_portal.py đạt 17 kiểm thử. JavaScript đã qua node --check. Ảnh desktop/mobile của tổng quan, báo cáo và hồ sơ đã được xem trực quan; phần chú thích biểu đồ ở chế độ tối được chỉnh sau lần xem đầu tiên.

Kiểm tra bổ sung đã đi qua cả bảy trang báo cáo; mô phỏng lỗi kết nối khi bảng đã có dữ liệu, xác nhận các dòng còn giữ và nút Thử lại khôi phục cập nhật. Hồ sơ mobile được kiểm tra không tràn ngang, focus chuyển vào thanh điều hướng khi mở và Escape trả về nút điều hướng. Màu chú thích D3 ở chế độ tối đã được đối chiếu qua computed style và ảnh chụp sau chỉnh sửa.

Các thay đổi lượt này tập trung vào cách sử dụng và trình bày. Mốc Git version-a vẫn trỏ tới commit 2ac46b7. Phần triển khai mới đang để trong working tree để người dùng kiểm tra.
