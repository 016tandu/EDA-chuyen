# STAGE 4: ACCEPTANCE CRITERIA (TIÊU CHÍ NGHIỆM THU TỰ ĐỘNG)
> **Chặng 4: Interactive Web Demo & Dual-View Risk Control Dashboard**  
> Hệ thống phòng thủ gian lận thanh toán thời gian thực theo kiến trúc Fast-Fail 4 tầng kết hợp Mondrian Conformal Prediction.

---

### Bảng Tiêu Chí Nghiệm Thu (Acceptance Criteria Matrix)

Kiểm chứng sandbox và truy vết RQ4 bằng `uv run pytest tests/test_sandbox_portal.py`. Mỗi mẫu CSV phải tái lập điểm, quyết định và lá của bản ghi OOT tương ứng. Khi luật IP chặn, luồng sự kiện phải kết thúc trước bước mô hình. Dữ liệu sai cú pháp phải bị từ chối ở cả bước kiểm tra biểu mẫu và API thực thi.

Phần mở rộng AC-1/3/5 dùng D3 7.9.0 cục bộ. Kiểm tra bằng `node scripts/check_batch_portal.cjs http://127.0.0.1:8000` với máy chủ đang chạy, Chrome và puppeteer-core. Kịch bản kiểm tra lô sandbox 48 mã khác nhau (16 duyệt, 16 OTP, 16 chặn bởi mô hình), kịch bản chặn bởi luật và bố cục ở hai độ rộng. Trang hồ sơ phải hiển thị SVG từ đường đi thật, vẽ lại được bằng nút **Hiển thị đồ thị** sau khi mất SVG và phục hồi khi lần tải D3 đầu tiên bị gián đoạn. Bộ pytest đối chiếu đường đi với cấu trúc LightGBM và giá trị lá với dự đoán thô của cây đầu tiên.

| Mã AC | Tên tiêu chí | Điều kiện CẦN & ĐỦ để tự động kết luận PASS |
| :--- | :--- | :--- |
| **AC-1** | **Web UI Serving & Static Delivery** | Tuyến đường `/` và `/dashboard` của FastAPI phải phản hồi mã HTTP 200, trả về trang HTML hoàn chỉnh chứa đầy đủ các thành phần UI, không phụ thuộc vào Node.js build tools. |
| **AC-2** | **Real-Time Telemetry Endpoint** | Tuyến đường `/api/v1/telemetry/stats` phải phản hồi mã HTTP 200 và cấu trúc JSON chứa: tổng giao dịch, phân bổ tầng chặn (Layer 1, 2, 3, 4), tỷ lệ thoát sớm (Early Fast-Fail Rate), phân bổ quyết định (Approve, 2FA, Block), và ước tính chi phí tài chính tiết kiệm ($ USD). |
| **AC-3** | **Dual-View UI Components** | Giao diện HTML phải tích hợp đầy đủ 2 phân hệ:<br>1. *Checkout Simulator*: Bộ chọn kịch bản mẫu, form thẻ thanh toán, nút giả lập quẹt thẻ, modal OTP 2FA.<br>2. *Risk Control Tower*: Thẻ KPI đo lường, biểu đồ phân phối triage thời gian thực, bảng nhật ký kiểm toán giao dịch (Audit Stream). |
| **AC-4** | **Interactive 2FA Challenge Workflow** | API và giao diện phải hỗ trợ luồng giải quyết nghi vấn (Step-up 2FA): Khi giao dịch rơi vào vùng bất định (conformal uncertainty zone), hệ thống yêu cầu xác thực OTP và ghi nhận kết quả xác thực thành công. |
| **AC-5** | **Automated QA & Telemetry Verification** | Script kiểm thử tự động `scripts/run_stage4_verification.py` mô phỏng toàn bộ các kịch bản thực tế qua API, kiểm tra số liệu telemetry lũy kế, đo đạc độ trễ và xuất báo cáo tự động vào thư mục `test_script_log/`. |
