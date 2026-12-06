# Báo cáo kiểm định độc lập

Ngày 03/12/2026. Đối tượng: `reports/thesis_evidence_verified/`.

**Kết luận: NEEDS_REVISION về khả năng đọc hình khi đưa vào trang khóa luận. Phần tái lập số liệu: PASS. Không phát hiện sai sót nghiêm trọng đã được xác minh để phân loại FAIL.**

Chỉ có một yêu cầu chỉnh sửa bắt buộc, thuộc cách xuất hình. Không yêu cầu sửa dữ liệu, huấn luyện lại mô hình, thay hàm chi phí hoặc ép kết quả về một kết luận mong muốn. Những giới hạn phương pháp đã được Agent trước công khai được ghi riêng, không quy thành lỗi thực hiện minh chứng.

## 1. Phạm vi và tính độc lập

Trước khi mở `VERIFICATION_REPORT.md`, `FINAL_CHECKS.md` hoặc kết quả trong bộ bàn giao, kiểm định viên đọc năm chương Typst, đường ống đặc trưng, mã huấn luyện, động cơ Conformal, chi phí, metadata và mô hình gốc. `blind_verify.py` được viết độc lập; không nhập hàm tạo hình, hàm tạo đặc trưng hay hàm tính kết quả của Agent trước. Script đọc CSV bằng Polars, đối chiếu toàn bộ giá trị với Parquet, dựng lại đặc trưng bằng biểu thức cửa sổ, suy luận từ mô hình đã lưu và tự tính chỉ số bằng NumPy/sklearn.

`BLIND_RESULTS.json` và `blind_execution.log` đã tồn tại, tiến trình hoàn tất, trước lần đầu đọc thư mục bàn giao. Bản ghi này không được cập nhật bằng kết quả kỳ vọng trong giai đoạn đối chiếu. Các ngưỡng, hệ số chi phí và mức alpha là cấu hình của thí nghiệm gốc; kết quả khóa luận không được dùng làm đầu vào phép tính.

Sau đó, `compare.py` đối chiếu theo TransactionID toàn bộ 85.303 dự đoán hiệu chuẩn và 94.636 dự đoán kiểm thử. Lưới mở rộng được tính lại bằng tổng tiền tố trên xác suất đã sắp thứ tự, khác cách quét mask của Agent trước. `vector_geometry.py` kiểm tra hình học histogram, vị trí phân vị, màu từng ô heatmap và tọa độ dấu cực tiểu trong SVG đã bàn giao. Không chạy lại script dựng hình của Agent trước để thay thế bằng chứng độc lập.

Các lần đo API sử dụng SQLite riêng trong thư mục kiểm định. Không chạy script Stage 3/4 cũ vì chúng ghi đè nhật ký gốc. Không sửa mã nguồn, dữ liệu, mô hình, khóa luận hoặc bộ minh chứng. Hash các tệp dữ liệu/mô hình/mã nguồn/chương luận văn được chụp trong giai đoạn blind và kiểm lại cuối quy trình; kết quả nằm trong `AUDIT_RESULTS.json`. Thư mục dự án đã có thay đổi chưa commit trước kiểm định; không coi chúng là thay đổi do kiểm định viên hay là bằng chứng Agent trước can thiệp phương pháp.

## 2. Kết quả tính độc lập

| Nội dung | Kết quả độc lập | Đối chiếu |
| --- | --- | --- |
| CSV giao dịch | 590.540 × 394; 683.351.067 byte | Khớp |
| CSV định danh | 144.233 × 41; 26.529.680 byte | Khớp |
| Giá trị CSV và Parquet | Không có cột sai khác, dung sai số 1e-12, chuỗi/thiếu được đối chiếu | Khớp |
| Nhãn | Hợp lệ 569.877; gian lận 20.663 | Khớp |
| Train, Day < 120 | 410.601 mẫu; 14.419 gian lận | Khớp |
| Calibration, 120 ≤ Day < 150 | 85.303 mẫu; 2.962 gian lận | Khớp |
| Test, Day ≥ 150 | 94.636 mẫu; 3.282 gian lận | Khớp |
| Đặc trưng | 440; 31 danh mục; bảng sau tạo đặc trưng 447 cột | Đúng thứ tự metadata; 5 × 440 ô mẫu khớp |
| Q0 | 0,05451282717588382 | Khớp |
| Q1 | 0,992580767571713 | Khớp |
| Lưới gốc 30 × 30 | t1=0,005; t2=0,9; chi phí 19.334,379 USD | Khớp |
| Lưới mở rộng 301 × 142 | t1=0,003; t2=1; chi phí 15.498,864 USD | Khớp; cực tiểu ở biên trên |
| Baseline, hàng nhãn thật 0/1, cột dự đoán 0/1 | `[[91101,253],[2184,1098]]` | Khớp |
| ROC-AUC / AP / Brier | 0,9108085899 / 0,5454061350 / 0,02200423979 | Khớp sau làm tròn |
| Chi phí baseline / chính sách đã lưu | 392.641,779 / 21.456,571 USD | Khớp |
| Coverage hợp lệ / gian lận | 94,2662609191% / 93,9366240098% | Khớp; đều dưới danh định 95% |
| Duyệt / chuyển OTP / chặn | 41.846 / 52.169 / 621 | Khớp |
| Gian lận theo ba quyết định | 127 / 2.582 / 573 | Khớp; chuyển OTP chưa phải kết quả xác thực |
| Hợp lệ theo ba quyết định | 41.719 / 49.587 / 48 | Khớp |

Mẫu đầu tiên có TransactionID=2987000, TransactionAmt=68,5, card_freq=2, card1_amt_mean≈351,93, amt_to_mean_card1≈0,19464 và log_TransactionAmt≈4,2413. Bản đầy đủ 440 giá trị và 10 dòng đầu nằm trong `independent_feature_head.csv`. Năm dòng đầu của hai CSV gốc được lưu đầy đủ trong `BLIND_RESULTS.json` và được đối chiếu toàn bộ cột với hai CSV mẫu bàn giao.

Sai số xác suất lớn nhất giữa suy luận độc lập và CSV bàn giao chỉ ở mức lưu/đọc số thực, dưới 1e-14. Tất cả 42.742 ô lưới mở rộng khớp; sai số tuyệt đối lớn nhất khoảng 2,995e-8 USD do thứ tự cộng tổng tiền tố. Đây không phải sai lệch nghiên cứu. CSV có 142 cột ngưỡng chặn vì giữ riêng biểu diễn số thực gần 0,9 của linspace và số 0,9 được bổ sung; không làm đổi cực tiểu trong dữ liệu này.

Chiều cao 80+80 cột histogram xác suất khớp log10 số đếm; 70 cột histogram điểm gian lận khớp số đếm tuyến tính, sai số tọa độ dưới 1e-5 pt. Cả ba đường Q0, 1−Q1 và Q1 nằm đúng vị trí. 42.742 màu ô heatmap khớp `Greys(LogNorm(cost))`, không có ô màu sai. Dấu sao nằm đúng tâm ô cực tiểu `(0,003;1)`, sai số khoảng 5e-7 pt. Kết quả chi tiết: `VECTOR_GEOMETRY_RESULTS.json`.

## 3. Độ trễ: tính đúng của minh chứng và giới hạn suy luận

Các phân vị/mean trong `07d_latency.csv` được tính lại trực tiếp từ 60 dòng `07d_latency_requests.csv`; khớp ở dung sai 1e-12. Nhật ký bàn giao chứa các phản hồi HTTP 200 và dòng `Run finished`. Agent đã công khai lỗi console sau khi xuất đủ kết quả, đồng thời phân biệt script sửa UTF-8 với lần chạy thực tế; không có căn cứ xem lỗi in console đó là làm sai số liệu.

Đo độc lập cùng endpoint `/api/v1/simulation/triage`, cùng source_id=3482916, TestClient, 5 lần làm nóng và 60 lần đo cách nhau 2,1 giây, giữ nguyên luật velocity. Tất cả 65 yêu cầu nhận 200, không cache hit; nhật ký giữ ID và quyết định từng yêu cầu. Có SHAP và lưu hồ sơ, không có truyền mạng thật.

| Phạm vi | Mean bàn giao (ms) | Mean độc lập (ms) | p99 bàn giao (ms) | p99 độc lập (ms) |
| --- | ---: | ---: | ---: | ---: |
| wall | 197,61153 | 211,454705 | 275,993325 | 306,988804 |
| core | 44,8675 | 51,696 | 80,3753 | 119,2302 |

Chênh lệch lần đo không phải phép kiểm tra số học thất bại: thời điểm, scheduling và tải máy khác nhau; công việc kiểm định khác cũng chạy trong thời gian lấy mẫu. Cả hai lần đo cùng chưa đạt mốc p99 40 ms trên tuyến này. Không thay số liệu bàn giao bằng số độc lập như một “giá trị đúng duy nhất”. Đo riêng warm model.predict trên 200 hàng đủ đặc trưng, một thread, có p99≈17,705 ms; phạm vi này nhỏ hơn API và không dùng để chứng minh SLA API.

Hình tổng hợp `07_ket_qua_cuoi` ghi rõ độ trễ lấy từ log Stage 3 cũ. Các giá trị mean=4,18 và p99=35,89 khớp `test_script_log/stage3_summary.json:59` và `:62`; trường `overall_passed=false` được báo cáo trung thực. Thời gian lịch sử chưa được tái tạo độc lập; chỉ nghiệm thu việc trích đúng artifact, không nghiệm thu lại SLA cũ. Stage 3 là workload hỗn hợp schema/rules/cache, khác 60 lượt suy luận đầy đủ của hình 7d (`scripts/run_stage3_verification.py:284`).

## 4. Kiểm tra trực quan và phân loại từng minh chứng

Đã mở trực tiếp 13 PNG, gồm 12 hình chính/phụ ở thư mục gốc và `rerendered/7b.png`; đồng thời render Chrome rồi mở từng SVG tương ứng. Hai JPG tổng hợp của Agent cũng đã được mở. Bản xem riêng nằm trong `visual/`, thông tin render nằm trong `SVG_RENDER_RESULTS.json`.

Khóa luận hiện dùng A4 với lề trái 3 cm, phải 2 cm (`report/template.typ:34`), nên vùng nội dung ngang là 16 cm. Chưa có lệnh chèn những hình này trong mã Typst, vì vậy kiểm định dùng **kịch bản chèn rộng 16 cm**, không khẳng định đã thấy vị trí chèn thực tế trong PDF. Bản xem 605 CSS pixel ở 96 dpi mô phỏng chiều rộng đó; kích thước chữ được tính từ tọa độ SVG, không suy ra từ cảm giác hay từ metadata 300 dpi. Chưa kiểm tra bản in giấy thực tế.

| Minh chứng | Số liệu | Trực quan ở 16 cm | Phân loại nghiệm thu | Nhận xét |
| --- | --- | --- | --- | --- |
| 1: dữ liệu gốc | PASS | NEEDS_REVISION | NEEDS_REVISION | Bảng đúng; chữ ô khoảng 4,24 pt, chú thích khoảng 3,81 pt |
| 2: nhãn | PASS | PASS | PASS | Trục gốc 0, tỷ lệ cột đúng, số và nhãn chính đọc được; nên giữ bố cục |
| 3: chia tập | PASS | NEEDS_REVISION | NEEDS_REVISION | Chữ ô khoảng 5,44 pt; nhiều khoảng trống khiến bảng bị thu nhỏ |
| 4: features_reviewed | PASS | NEEDS_REVISION | NEEDS_REVISION | Đã sửa chồng tiêu đề ở bản cũ; chữ ô còn khoảng 4,41 pt |
| 5: phân vị | PASS | NEEDS_REVISION | NEEDS_REVISION | Trục/đường/nhãn đúng; legend và chú thích chỉ khoảng 3,82 pt |
| 6: lưới mở rộng | PASS | NEEDS_REVISION | NEEDS_REVISION | Dấu sao và thang log đúng; bảng kết quả khoảng 4,24 pt |
| 7a: confusion | PASS | NEEDS_REVISION | NEEDS_REVISION | Ô số khoảng 5,89 pt; đọc được khi phóng nhưng nhỏ khi chèn trang |
| 7b: coverage | PASS | NEEDS_REVISION | NEEDS_REVISION | Giá trị 0–1 hợp lệ, không bị gắn nhầm đơn vị %; chữ ô khoảng 5,89 pt |
| 7c: decisions | PASS | NEEDS_REVISION | NEEDS_REVISION | Tách nhãn thật đúng, không tuyên bố OTP thành công; chữ ô khoảng 5,89 pt |
| 7d: latency | PASS | NEEDS_REVISION | NEEDS_REVISION | ms và phạm vi đo đúng; chữ ô khoảng 5,89 pt |

Hình phụ `07_ket_qua_cuoi` cũng có chữ khoảng 3,81–4,24 pt ở 16 cm và cần cùng điều chỉnh nếu sử dụng. Hình cũ `04_sau_tien_xu_ly` có tiêu đề cột chạm nhau, nhưng Agent đã đánh dấu dùng bản reviewed; không tính đây là lỗi mới chưa được nhận diện và không yêu cầu xóa bản truy vết. Bản `rerendered/7b` là hình phụ có số đúng, chữ cũng nhỏ; không thay thế hình 7b chính trong bảng nghiệm thu.

Không thấy cắt mất dữ liệu quan trọng ở bản reviewed, biểu đồ đảo tỷ lệ, trục sai đơn vị hay trang trí vô nghĩa. Màu sắc tiết chế và nhất quán; không yêu cầu đổi bảng màu/font theo sở thích cá nhân. SVG heatmap có các đường sọc mảnh do render ranh giới ô ở mức thu nhỏ, trong khi PNG mượt hơn; đây là ghi chú lựa chọn định dạng, không phải bằng chứng chi phí sai.

## 5. Phát hiện A1: cỡ chữ sau thu nhỏ

- **Loại:** A, lỗi thực hiện hình; **mức ảnh hưởng:** trung bình; **trạng thái:** NEEDS_REVISION.
- **Kỳ vọng:** giảng viên đọc được giá trị chính, tên cột, trục, chú giải và điều kiện diễn giải ở kích thước đặt hình thực tế, không cần phóng lớn PDF.
- **Quan sát:** các hình liệt kê ở bảng trên xuất trên canvas 12–16 inch rồi thu về 16 cm; chữ bảng 10 pt trở thành khoảng 4,24–5,89 pt. Ghi chú nhỏ nhất còn khoảng 3,81 pt. Chú giải phân vị và giả định chi phí cũng bị thu nhỏ.
- **Bằng chứng:** `COMPARISON_RESULTS.json:visual_metadata`, ảnh PNG/SVG đã xem trong `visual/`, kích thước SVG. Công thức: cỡ chữ cuối = cỡ chữ gốc × (160/25,4×72) / chiều rộng SVG tính theo pt.
- **Vị trí nguồn:** `reports/thesis_evidence_verified/reproduce_all.py:31` (ghi chú 9 pt), `:43` (ô bảng 10 pt), `:78`, `:105`, `:114`, `:133`, `:178`, `:197`, `:244` (canvas lớn); `audit_exports.py:42` (bản reviewed 16 inch); `report/template.typ:34` (khổ/lề trang).
- **Xử lý cụ thể:** bố trí lại/tách bảng hoặc dựng theo chiều rộng cuối; đưa ghi chú dài sang caption; tăng cỡ chữ thực dùng, có thể dùng bảng Typst thay ảnh. Đề xuất mốc kiểm tra 8 pt trở lên cho số liệu/nhãn quan trọng, nhưng tiêu chí quyết định là khả năng đọc trong PDF ở 100%, không phải một quy chuẩn bắt buộc được suy diễn. Có thể giữ thiết kế hiện tại nếu bàn giao vị trí lớn hơn được kiểm chứng đủ đọc. Giữ nguyên toàn bộ dữ liệu và kết quả tính.

## 6. Hạn chế B: phương pháp gốc, không quy lỗi cho Agent

**B1: độc lập hiệu chuẩn.** `src/usecase/feature_engineering.py:68` dùng dữ liệu toàn kỳ cho thống kê; `scripts/train_baseline.py:78` dùng calibration làm validation early stopping. Bộ bàn giao đã nêu ở `VERIFICATION_REPORT.md:35`. Kết quả kỳ vọng khi tái lập pipeline hiện hành chính là kết quả quan sát; không kỳ vọng kiểm định viên đổi pipeline để đạt 95%. Ảnh hưởng: không thể lấy việc khớp số làm bằng chứng bảo đảm Conformal nghiêm ngặt dưới drift. Xử lý nghiên cứu tương lai: tách validation/calibration và đặc trưng nhân quả, như một thí nghiệm mới.

**B2: nội suy phân vị.** `src/usecase/conformal_engine.py:66`–`:67` gọi np.quantile mặc định tuyến tính. Quan sát độc lập Q0/Q1 khớp hoàn toàn, còn thống kê thứ tự hạng ceil((n+1)×0,95) là khoảng 0,05451278755477775 và 0,9925799374465338. Không ép Agent thay số cho khớp một triển khai khác. Khi phát biểu bảo đảm mẫu hữu hạn cần xác định quy ước quantile rời rạc và các điều kiện lý thuyết; đây không phải lỗi sao chép minh chứng. [Angelopoulos và Bates, mục 1.1 và 4.2](https://arxiv.org/html/2107.07511v6) trình bày dữ liệu hiệu chuẩn chưa dùng trong huấn luyện và lựa chọn quantile `higher`. Phép đối chiếu lý thuyết không thay đổi kết quả thực nghiệm đã lưu.

**B3: OTP và cấu trúc chi phí.** `src/domain/cost_matrix.py:23`–`:27` đặt OTP rẻ hơn chặn ở cả hai lớp; với ngưỡng duyệt cố định, tăng ngưỡng chặn chỉ thay block bằng OTP, nên chi phí không tăng. Nghiệm biên là phù hợp hàm chi phí, không phải lỗi lưới. Kết quả kỳ vọng là chi phí mô hình hóa theo giả định; quan sát đúng như vậy. OTP routing không xác minh outcome, và Agent đã nói rõ (`VERIFICATION_REPORT.md:49`, `:55`). Không nghiệm thu phát biểu đã ngăn chặn thật 96,13% gian lận từ bộ minh chứng này. Xử lý nghiên cứu: đo outcome OTP hoặc định nghĩa kịch bản escape riêng.

**B4: SLA.** Một chuỗi 60 yêu cầu cùng source không xác lập tail latency vận hành đa nguồn, mạng thật hoặc tải đồng thời. Các số hiện có chỉ có giá trị trong phạm vi ghi nhận; quan sát không đủ để xác minh SLA sản xuất. Xử lý tương lai: định nghĩa workload và môi trường benchmark riêng. Không coi latency mới cao hơn mốc luận văn là lỗi tính hình của Agent khi Agent đã công khai kết quả đó.

## 7. Phần UNVERIFIED và đề xuất C

Khảo sát OTP 2%: **UNVERIFIED**, vì chưa định nghĩa sự kiện, mẫu số và chi phí khi xảy ra. Agent đã dừng công khai thay vì tự chế kết quả; nên giữ cách xử lý này. Kiểm định hiện tại không suy diễn 2% là tỷ lệ vượt OTP, cũng không yêu cầu Agent tự chọn nghĩa để hoàn thành hình thức.

SLA Stage 3 lịch sử, tính xác thực ngoài dự án của CSV cục bộ, toàn bộ lịch sử huấn luyện mô hình, và vị trí chèn hình cuối cùng: **UNVERIFIED** trong nghĩa đã nêu. Không huấn luyện lại mô hình; không kiểm chứng mọi tuyên bố của năm chương hoặc PoC ngoài bộ minh chứng được giao nghiệm thu. Hash hiện tại chứng minh phù hợp với manifest, không chứng minh tuyệt đối không từng sửa logic trước lần chụp manifest. Không thấy căn cứ cho cáo buộc đổi logic nhằm ép kết luận.

**C, tùy chọn:** các wrapper `figure_*.py` dựng một biến thể đơn giản từ CSV, không tái tạo hoàn toàn hình chính. Chẳng hạn `render_figure.py:59` dùng scale tuyến tính và không có dấu cực tiểu của hình 6; bản chính có LogNorm và dấu sao. Trục/colorbar của biến thể được ghi đúng nên không xem là sai số liệu. Có thể thống nhất renderer nếu cần tái lập cả hình thức. Không bắt buộc sửa việc này để giải quyết A1.

## 8. Những điểm làm tốt cần giữ nguyên

- CSV/JSON chứa dữ liệu gốc theo từng dòng, không chỉ ảnh hoặc số tóm tắt; đầy đủ nguồn, hash và môi trường.
- Phân biệt Q0/Q1 với ngưỡng chi phí; dùng đúng 1−Q1 trên trục xác suất.
- Công khai cực tiểu ở biên; không dựng một nghiệm nội miền theo kỳ vọng.
- Giữ cấu hình phục vụ cũ khi khảo sát lưới mở rộng, và không tự định nghĩa khảo sát OTP 2%.
- Coverage dưới danh định và latency mới cao được công bố; không che bằng tuyên bố PASS cũ.
- Tách chuyển OTP với ngăn chặn gian lận thành công, tách đo mới với artifact cũ.
- Có bản reviewed sửa tiêu đề cột và giữ bản cũ để truy vết; trình bày học thuật tiết chế.

## 9. Hồ sơ và lệnh tái kiểm tra

`AUDIT_RESULTS.json` chứa phân loại, phát hiện và các kết quả máy đọc được. `comparison.csv` là bảng đối chiếu; tất cả kiểm tra số học đạt, còn chênh lệch timing được giải thích riêng ở mục 3. `REVISION_REQUEST.md` chỉ yêu cầu xử lý A1. `EXECUTION_LOG.md` ghi thứ tự thực hiện, lỗi công cụ của kiểm định viên và giới hạn.

Chạy từ gốc dự án bằng Python trong `.venv`: `reports/independent_audit/blind_verify.py`, `compare.py`, `vector_geometry.py`, `api_latency.py`, rồi `finalize_audit.py`. `inspect_svg.cjs` dùng Chrome/puppeteer-core có sẵn. Các script độc lập không gọi script tạo minh chứng để xác nhận đúng. Script có thể ghi đè **kết quả kiểm định riêng** khi chạy lại; nếu cần giữ lần kiểm định này, sao lưu `reports/independent_audit/` trước. Tuyệt đối không chạy lại script bàn giao có OUT trỏ vào thư mục minh chứng hiện có.
