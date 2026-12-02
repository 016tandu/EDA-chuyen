# Phân tích giao dịch kiểm thử #3530133

Có 434 trường gốc duy nhất; 407 trường có giá trị. TransactionID xuất hiện trong cả hai bảng và chỉ tính một lần ở đây.
Nhãn gốc: 0; số tiền: 200.0 USD; điểm: 0.235339%; quyết định: APPROVE.

## Hướng dẫn đọc

- Thiếu (null) nghĩa là không có dữ liệu, khác với giá trị số 0.
- SHAP dương/âm góp phần đẩy điểm lên/xuống trên thang log-odds; không phải phần trăm và không chứng minh quan hệ nhân quả.
- Với cột ẩn danh, bảng giữ nguyên giá trị, nhưng không thể suy ra ý nghĩa nghiệp vụ riêng, đơn vị hoặc kết luận gian lận.
- Tập nhãn Conformal được tính riêng; quyết định trong phiên bản này dựa trên ngưỡng điểm.
- Thống kê nhóm được tính trên toàn bộ dữ liệu trước khi chia thời gian, có nguy cơ dùng thông tin tương lai.

## Toàn bộ trường gốc

| Trường | Giá trị | Nguồn | Ý nghĩa có thể xác nhận | SHAP |
|---|---|---|---|---:|
| `TransactionID` | 3530133 | Định danh | Mã bản ghi, dùng để tìm và nối bảng; không đưa vào mô hình. | Không là đầu vào |
| `isFraud` | 0 | Giao dịch | Nhãn gốc: 0 hợp lệ, 1 gian lận; không đưa vào mô hình khi dự đoán. | Không là đầu vào |
| `TransactionDT` | 14327564 | Giao dịch | Số giây tương đối tính từ mốc không công khai. | Không là đầu vào |
| `TransactionAmt` | 200.0 | Giao dịch | Số tiền giao dịch, đơn vị USD. | +0.113443 |
| `ProductCD` | R | Giao dịch | Mã loại sản phẩm/giao dịch; ý nghĩa cụ thể của mã không công khai. | -0.468202 |
| `card1` | 15063 | Giao dịch | Thuộc tính thẻ mã hóa; không xác định chính xác ý nghĩa hoặc khôi phục số thẻ. | -0.003049 |
| `card2` | 514.0 | Giao dịch | Thuộc tính thẻ mã hóa; không xác định chính xác ý nghĩa hoặc khôi phục số thẻ. | -0.018234 |
| `card3` | 150.0 | Giao dịch | Thuộc tính thẻ mã hóa; không xác định chính xác ý nghĩa hoặc khôi phục số thẻ. | -0.015593 |
| `card4` | visa | Giao dịch | Mạng thanh toán thẻ. | +0.011538 |
| `card5` | 226.0 | Giao dịch | Thuộc tính thẻ mã hóa; không xác định chính xác ý nghĩa hoặc khôi phục số thẻ. | -0.005622 |
| `card6` | credit | Giao dịch | Loại thẻ credit/debit. | +0.137587 |
| `addr1` | 204.0 | Giao dịch | Thuộc tính địa chỉ đã mã hóa; không phải địa chỉ đầy đủ. | +0.055697 |
| `addr2` | 87.0 | Giao dịch | Thuộc tính địa chỉ đã mã hóa; không thể xác định chính xác địa điểm. | -0.004982 |
| `dist1` | Thiếu (null) | Giao dịch | Đặc trưng khoảng cách; không xác nhận cách tính và đơn vị. | -0.008131 |
| `dist2` | 402.0 | Giao dịch | Đặc trưng khoảng cách; không xác nhận cách tính và đơn vị. | +0.029876 |
| `P_emaildomain` | anonymous.com | Giao dịch | Miền email người mua, không phải toàn bộ địa chỉ email. | -0.149036 |
| `R_emaildomain` | bellsouth.net | Giao dịch | Miền email người nhận, không phải toàn bộ địa chỉ email. | -0.591010 |
| `C1` | 2.0 | Giao dịch | Đặc trưng đếm ẩn danh; không biết đang đếm đối tượng hoặc sự kiện nào. | -0.181555 |
| `C2` | 1.0 | Giao dịch | Đặc trưng đếm ẩn danh; không biết đang đếm đối tượng hoặc sự kiện nào. | -0.066661 |
| `C3` | 0.0 | Giao dịch | Đặc trưng đếm ẩn danh; không biết đang đếm đối tượng hoặc sự kiện nào. | +0.005166 |
| `C4` | 4.0 | Giao dịch | Đặc trưng đếm ẩn danh; không biết đang đếm đối tượng hoặc sự kiện nào. | +0.135712 |
| `C5` | 0.0 | Giao dịch | Đặc trưng đếm ẩn danh; không biết đang đếm đối tượng hoặc sự kiện nào. | +0.043998 |
| `C6` | 1.0 | Giao dịch | Đặc trưng đếm ẩn danh; không biết đang đếm đối tượng hoặc sự kiện nào. | -0.011762 |
| `C7` | 0.0 | Giao dịch | Đặc trưng đếm ẩn danh; không biết đang đếm đối tượng hoặc sự kiện nào. | -0.001192 |
| `C8` | 1.0 | Giao dịch | Đặc trưng đếm ẩn danh; không biết đang đếm đối tượng hoặc sự kiện nào. | -0.009161 |
| `C9` | 0.0 | Giao dịch | Đặc trưng đếm ẩn danh; không biết đang đếm đối tượng hoặc sự kiện nào. | -0.000146 |
| `C10` | 3.0 | Giao dịch | Đặc trưng đếm ẩn danh; không biết đang đếm đối tượng hoặc sự kiện nào. | +0.007876 |
| `C11` | 1.0 | Giao dịch | Đặc trưng đếm ẩn danh; không biết đang đếm đối tượng hoặc sự kiện nào. | -0.015366 |
| `C12` | 0.0 | Giao dịch | Đặc trưng đếm ẩn danh; không biết đang đếm đối tượng hoặc sự kiện nào. | -0.007062 |
| `C13` | 5.0 | Giao dịch | Đặc trưng đếm ẩn danh; không biết đang đếm đối tượng hoặc sự kiện nào. | -0.051190 |
| `C14` | 2.0 | Giao dịch | Đặc trưng đếm ẩn danh; không biết đang đếm đối tượng hoặc sự kiện nào. | -0.172627 |
| `D1` | 410.0 | Giao dịch | Đặc trưng thời gian ẩn danh; chưa xác nhận mốc hay đơn vị riêng. | -0.117122 |
| `D2` | 410.0 | Giao dịch | Đặc trưng thời gian ẩn danh; chưa xác nhận mốc hay đơn vị riêng. | -0.272845 |
| `D3` | 41.0 | Giao dịch | Đặc trưng thời gian ẩn danh; chưa xác nhận mốc hay đơn vị riêng. | -0.050576 |
| `D4` | 410.0 | Giao dịch | Đặc trưng thời gian ẩn danh; chưa xác nhận mốc hay đơn vị riêng. | -0.087237 |
| `D5` | 0.0 | Giao dịch | Đặc trưng thời gian ẩn danh; chưa xác nhận mốc hay đơn vị riêng. | +0.046328 |
| `D6` | Thiếu (null) | Giao dịch | Đặc trưng thời gian ẩn danh; chưa xác nhận mốc hay đơn vị riêng. | +0.001706 |
| `D7` | Thiếu (null) | Giao dịch | Đặc trưng thời gian ẩn danh; chưa xác nhận mốc hay đơn vị riêng. | +0.000297 |
| `D8` | 963.7916870117188 | Giao dịch | Đặc trưng thời gian ẩn danh; chưa xác nhận mốc hay đơn vị riêng. | +0.040949 |
| `D9` | 0.7916659712791443 | Giao dịch | Đặc trưng thời gian ẩn danh; chưa xác nhận mốc hay đơn vị riêng. | -0.006826 |
| `D10` | 410.0 | Giao dịch | Đặc trưng thời gian ẩn danh; chưa xác nhận mốc hay đơn vị riêng. | -0.024883 |
| `D11` | Thiếu (null) | Giao dịch | Đặc trưng thời gian ẩn danh; chưa xác nhận mốc hay đơn vị riêng. | +0.001777 |
| `D12` | Thiếu (null) | Giao dịch | Đặc trưng thời gian ẩn danh; chưa xác nhận mốc hay đơn vị riêng. | -0.002431 |
| `D13` | Thiếu (null) | Giao dịch | Đặc trưng thời gian ẩn danh; chưa xác nhận mốc hay đơn vị riêng. | +0.005943 |
| `D14` | 41.0 | Giao dịch | Đặc trưng thời gian ẩn danh; chưa xác nhận mốc hay đơn vị riêng. | +0.148262 |
| `D15` | 410.0 | Giao dịch | Đặc trưng thời gian ẩn danh; chưa xác nhận mốc hay đơn vị riêng. | -0.066202 |
| `M1` | Thiếu (null) | Giao dịch | Đặc trưng đối chiếu ẩn danh; không biết chính xác thông tin được đối chiếu. | +0.000000 |
| `M2` | Thiếu (null) | Giao dịch | Đặc trưng đối chiếu ẩn danh; không biết chính xác thông tin được đối chiếu. | -0.001307 |
| `M3` | Thiếu (null) | Giao dịch | Đặc trưng đối chiếu ẩn danh; không biết chính xác thông tin được đối chiếu. | -0.005606 |
| `M4` | Thiếu (null) | Giao dịch | Đặc trưng đối chiếu ẩn danh; không biết chính xác thông tin được đối chiếu. | -0.005248 |
| `M5` | Thiếu (null) | Giao dịch | Đặc trưng đối chiếu ẩn danh; không biết chính xác thông tin được đối chiếu. | -0.026334 |
| `M6` | Thiếu (null) | Giao dịch | Đặc trưng đối chiếu ẩn danh; không biết chính xác thông tin được đối chiếu. | -0.043280 |
| `M7` | Thiếu (null) | Giao dịch | Đặc trưng đối chiếu ẩn danh; không biết chính xác thông tin được đối chiếu. | -0.000845 |
| `M8` | Thiếu (null) | Giao dịch | Đặc trưng đối chiếu ẩn danh; không biết chính xác thông tin được đối chiếu. | -0.000074 |
| `M9` | Thiếu (null) | Giao dịch | Đặc trưng đối chiếu ẩn danh; không biết chính xác thông tin được đối chiếu. | -0.000077 |
| `V1` | Thiếu (null) | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V2` | Thiếu (null) | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.002259 |
| `V3` | Thiếu (null) | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000030 |
| `V4` | Thiếu (null) | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000222 |
| `V5` | Thiếu (null) | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000881 |
| `V6` | Thiếu (null) | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.001107 |
| `V7` | Thiếu (null) | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.002258 |
| `V8` | Thiếu (null) | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000004 |
| `V9` | Thiếu (null) | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000004 |
| `V10` | Thiếu (null) | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000437 |
| `V11` | Thiếu (null) | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000431 |
| `V12` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000624 |
| `V13` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.002530 |
| `V14` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V15` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.001031 |
| `V16` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000090 |
| `V17` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000178 |
| `V18` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.002335 |
| `V19` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000625 |
| `V20` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000390 |
| `V21` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000001 |
| `V22` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.001671 |
| `V23` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.001365 |
| `V24` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000533 |
| `V25` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000348 |
| `V26` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000186 |
| `V27` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V28` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V29` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.005680 |
| `V30` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.039467 |
| `V31` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V32` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000019 |
| `V33` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.002261 |
| `V34` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.001176 |
| `V35` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.003101 |
| `V36` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000656 |
| `V37` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000406 |
| `V38` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000085 |
| `V39` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000009 |
| `V40` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000022 |
| `V41` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V42` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.023251 |
| `V43` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.002355 |
| `V44` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.001249 |
| `V45` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.007144 |
| `V46` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000134 |
| `V47` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000109 |
| `V48` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.004577 |
| `V49` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.002370 |
| `V50` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V51` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000955 |
| `V52` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000570 |
| `V53` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.003304 |
| `V54` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000736 |
| `V55` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.002896 |
| `V56` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000686 |
| `V57` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000057 |
| `V58` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.003837 |
| `V59` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.001979 |
| `V60` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000448 |
| `V61` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.006335 |
| `V62` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.003861 |
| `V63` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000072 |
| `V64` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.003159 |
| `V65` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V66` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000986 |
| `V67` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.002285 |
| `V68` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V69` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.005995 |
| `V70` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.096918 |
| `V71` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000037 |
| `V72` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.023442 |
| `V73` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.002178 |
| `V74` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000484 |
| `V75` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.001275 |
| `V76` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000352 |
| `V77` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.005384 |
| `V78` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.001880 |
| `V79` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.004892 |
| `V80` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.007906 |
| `V81` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.016662 |
| `V82` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.005310 |
| `V83` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.001457 |
| `V84` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.002701 |
| `V85` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.004824 |
| `V86` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.001598 |
| `V87` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.001093 |
| `V88` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V89` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V90` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.004004 |
| `V91` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.015615 |
| `V92` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000217 |
| `V93` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.001228 |
| `V94` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.004328 |
| `V95` | 5.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V96` | 5.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000547 |
| `V97` | 5.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000356 |
| `V98` | 2.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V99` | 2.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.026966 |
| `V100` | 2.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000415 |
| `V101` | 2.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.001216 |
| `V102` | 2.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.033795 |
| `V103` | 2.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000008 |
| `V104` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000018 |
| `V105` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.001025 |
| `V106` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V107` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V108` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000324 |
| `V109` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000058 |
| `V110` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V111` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000020 |
| `V112` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000015 |
| `V113` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000001 |
| `V114` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000008 |
| `V115` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000086 |
| `V116` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000006 |
| `V117` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V118` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000047 |
| `V119` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V120` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V121` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V122` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V123` | 2.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.006460 |
| `V124` | 2.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.038804 |
| `V125` | 2.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.004040 |
| `V126` | 1100.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.009362 |
| `V127` | 1100.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.005202 |
| `V128` | 1100.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.001382 |
| `V129` | 500.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000673 |
| `V130` | 500.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.006014 |
| `V131` | 500.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.013219 |
| `V132` | 400.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.007037 |
| `V133` | 400.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.006914 |
| `V134` | 400.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000383 |
| `V135` | 200.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.007700 |
| `V136` | 200.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.095238 |
| `V137` | 200.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.011183 |
| `V138` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V139` | 4.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.054227 |
| `V140` | 4.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000918 |
| `V141` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.001745 |
| `V142` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000081 |
| `V143` | 2.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.014302 |
| `V144` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000020 |
| `V145` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000237 |
| `V146` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.002983 |
| `V147` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.006784 |
| `V148` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V149` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.004013 |
| `V150` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.006608 |
| `V151` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000535 |
| `V152` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.004844 |
| `V153` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V154` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000017 |
| `V155` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V156` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.030510 |
| `V157` | 2.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000509 |
| `V158` | 2.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.002220 |
| `V159` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000525 |
| `V160` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.002631 |
| `V161` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.008343 |
| `V162` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000231 |
| `V163` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000349 |
| `V164` | 400.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.029539 |
| `V165` | 400.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.001482 |
| `V166` | 200.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.008031 |
| `V167` | 5.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000008 |
| `V168` | 5.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000005 |
| `V169` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000361 |
| `V170` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000045 |
| `V171` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000493 |
| `V172` | 2.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.032267 |
| `V173` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000074 |
| `V174` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000010 |
| `V175` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000002 |
| `V176` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.001488 |
| `V177` | 2.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000603 |
| `V178` | 2.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.003294 |
| `V179` | 2.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000211 |
| `V180` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.001581 |
| `V181` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000040 |
| `V182` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000486 |
| `V183` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000160 |
| `V184` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V185` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V186` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000130 |
| `V187` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.006545 |
| `V188` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000321 |
| `V189` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.002685 |
| `V190` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000006 |
| `V191` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V192` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000072 |
| `V193` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V194` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V195` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V196` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V197` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000014 |
| `V198` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000188 |
| `V199` | 2.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.002886 |
| `V200` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000280 |
| `V201` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.001632 |
| `V202` | 1100.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000625 |
| `V203` | 1100.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000102 |
| `V204` | 1100.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000230 |
| `V205` | 500.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.047579 |
| `V206` | 300.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.070846 |
| `V207` | 500.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.035433 |
| `V208` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000292 |
| `V209` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000361 |
| `V210` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000067 |
| `V211` | 400.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.001224 |
| `V212` | 400.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000160 |
| `V213` | 400.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.005551 |
| `V214` | 200.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.003280 |
| `V215` | 200.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.004701 |
| `V216` | 200.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.007557 |
| `V217` | 4.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.003810 |
| `V218` | 4.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000156 |
| `V219` | 4.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.006959 |
| `V220` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000190 |
| `V221` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000140 |
| `V222` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000188 |
| `V223` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.008647 |
| `V224` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.014791 |
| `V225` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.016595 |
| `V226` | 4.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.002716 |
| `V227` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.002913 |
| `V228` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000007 |
| `V229` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000117 |
| `V230` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.002772 |
| `V231` | 2.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000145 |
| `V232` | 2.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000046 |
| `V233` | 2.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000223 |
| `V234` | 2.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.001139 |
| `V235` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000048 |
| `V236` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.010028 |
| `V237` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000037 |
| `V238` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000155 |
| `V239` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.001389 |
| `V240` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000014 |
| `V241` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V242` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000090 |
| `V243` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.004033 |
| `V244` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.003835 |
| `V245` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000141 |
| `V246` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000005 |
| `V247` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000002 |
| `V248` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000372 |
| `V249` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000700 |
| `V250` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000227 |
| `V251` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000206 |
| `V252` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V253` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.001442 |
| `V254` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000244 |
| `V255` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000057 |
| `V256` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.001098 |
| `V257` | 2.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.040629 |
| `V258` | 2.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.377554 |
| `V259` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000047 |
| `V260` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000997 |
| `V261` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000603 |
| `V262` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000394 |
| `V263` | 900.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000867 |
| `V264` | 900.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000708 |
| `V265` | 900.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.002506 |
| `V266` | 300.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.177171 |
| `V267` | 300.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.013828 |
| `V268` | 300.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.029146 |
| `V269` | 300.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.016451 |
| `V270` | 200.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.030678 |
| `V271` | 200.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.003362 |
| `V272` | 200.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.066374 |
| `V273` | 400.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000137 |
| `V274` | 400.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.040700 |
| `V275` | 400.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000184 |
| `V276` | 200.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.012410 |
| `V277` | 200.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.004547 |
| `V278` | 200.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.010909 |
| `V279` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.001585 |
| `V280` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000602 |
| `V281` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.003187 |
| `V282` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.001153 |
| `V283` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.006844 |
| `V284` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000073 |
| `V285` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.003577 |
| `V286` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000340 |
| `V287` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.001451 |
| `V288` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.001072 |
| `V289` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000818 |
| `V290` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000068 |
| `V291` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.001701 |
| `V292` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000093 |
| `V293` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.001338 |
| `V294` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.020563 |
| `V295` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000316 |
| `V296` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.001913 |
| `V297` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000138 |
| `V298` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000073 |
| `V299` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000015 |
| `V300` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000977 |
| `V301` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000143 |
| `V302` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000209 |
| `V303` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000745 |
| `V304` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000269 |
| `V305` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V306` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000202 |
| `V307` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.002392 |
| `V308` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.012709 |
| `V309` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000791 |
| `V310` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000009 |
| `V311` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.003803 |
| `V312` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.004959 |
| `V313` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.001986 |
| `V314` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.003159 |
| `V315` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000728 |
| `V316` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.004174 |
| `V317` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.014869 |
| `V318` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.002228 |
| `V319` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000059 |
| `V320` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.001086 |
| `V321` | 0.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000039 |
| `V322` | 5.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000748 |
| `V323` | 5.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.020788 |
| `V324` | 5.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.007756 |
| `V325` | 2.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V326` | 2.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.003318 |
| `V327` | 2.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V328` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.000094 |
| `V329` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.016371 |
| `V330` | 1.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.013232 |
| `V331` | 1100.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.104614 |
| `V332` | 1100.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.005746 |
| `V333` | 1100.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.003934 |
| `V334` | 500.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.098641 |
| `V335` | 500.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.035590 |
| `V336` | 500.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.069531 |
| `V337` | 200.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.000000 |
| `V338` | 200.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | -0.016265 |
| `V339` | 200.0 | Giao dịch | Đặc trưng Vesta ẩn danh; chưa công bố ý nghĩa và đơn vị riêng. | +0.006568 |
| `id_01` | -65.0 | Định danh | Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng. | +0.392618 |
| `id_02` | 99597.0 | Định danh | Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng. | +0.026052 |
| `id_03` | 0.0 | Định danh | Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng. | -0.008481 |
| `id_04` | 0.0 | Định danh | Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng. | -0.000470 |
| `id_05` | 42.0 | Định danh | Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng. | -0.024673 |
| `id_06` | -30.0 | Định danh | Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng. | -0.094317 |
| `id_07` | 0.0 | Định danh | Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng. | +0.025133 |
| `id_08` | 0.0 | Định danh | Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng. | +0.007024 |
| `id_09` | 1.0 | Định danh | Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng. | +0.200038 |
| `id_10` | 0.0 | Định danh | Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng. | -0.000081 |
| `id_11` | 100.0 | Định danh | Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng. | -0.001013 |
| `id_12` | Found | Định danh | Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng. | +0.000852 |
| `id_13` | 52.0 | Định danh | Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng. | +0.005636 |
| `id_14` | -300.0 | Định danh | Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng. | +0.018116 |
| `id_15` | Found | Định danh | Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng. | +0.006353 |
| `id_16` | Found | Định danh | Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng. | +0.000115 |
| `id_17` | 166.0 | Định danh | Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng. | -0.051575 |
| `id_18` | 15.0 | Định danh | Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng. | +0.066121 |
| `id_19` | 373.0 | Định danh | Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng. | +0.015388 |
| `id_20` | 597.0 | Định danh | Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng. | +0.236052 |
| `id_21` | 249.0 | Định danh | Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng. | -0.019111 |
| `id_22` | 14.0 | Định danh | Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng. | -0.000005 |
| `id_23` | IP_PROXY:TRANSPARENT | Định danh | Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng. | +0.000001 |
| `id_24` | Thiếu (null) | Định danh | Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng. | +0.002124 |
| `id_25` | 194.0 | Định danh | Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng. | -0.036743 |
| `id_26` | 147.0 | Định danh | Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng. | -0.000212 |
| `id_27` | Found | Định danh | Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng. | +0.000000 |
| `id_28` | Found | Định danh | Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng. | -0.000052 |
| `id_29` | Found | Định danh | Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng. | -0.000056 |
| `id_30` | Windows 7 | Định danh | Chuỗi thể hiện thông tin hệ điều hành. | -0.066825 |
| `id_31` | chrome 66.0 | Định danh | Chuỗi thể hiện thông tin trình duyệt. | -0.023497 |
| `id_32` | 24.0 | Định danh | Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng. | -0.000066 |
| `id_33` | 1680x1050 | Định danh | Chuỗi có dạng độ phân giải màn hình. | -0.080225 |
| `id_34` | match_status:2 | Định danh | Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng. | -0.015610 |
| `id_35` | T | Định danh | Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng. | -0.000005 |
| `id_36` | F | Định danh | Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng. | -0.000019 |
| `id_37` | T | Định danh | Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng. | -0.000357 |
| `id_38` | F | Định danh | Đặc trưng định danh/thiết bị ẩn danh; chưa xác nhận ý nghĩa riêng. | -0.016065 |
| `DeviceType` | desktop | Định danh | Loại thiết bị do nguồn dữ liệu ghi nhận. | -0.000358 |
| `DeviceInfo` | Windows | Định danh | Chuỗi thông tin thiết bị do nguồn dữ liệu ghi nhận. | -0.133224 |

## Đặc trưng do dự án tự tạo

| Trường | Giá trị đầu vào | Cách hiểu | SHAP |
|---|---|---|---:|
| `hour_of_day` | 19 | Giờ tương đối: (TransactionDT mod 86400) chia lấy phần nguyên cho 3600. | -0.056446 |
| `day_of_week` | 4 | Ngày tương đối chia lấy dư cho 7; không xác định thứ trong tuần thực. | +0.012091 |
| `card_freq` | 126 | Số dòng cùng Card_ID ghép từ các thuộc tính thẻ và địa chỉ. | -0.026465 |
| `client_freq` | 1 | Số dòng cùng Client_UID, một khóa ghép gần đúng do dự án tạo. | -0.021899 |
| `card1_amt_mean` | 206.21294845360828 | Trung bình số tiền trong nhóm cùng card1, không nhất thiết cùng một người. | +0.041817 |
| `card1_amt_std` | 334.24355819061935 | Độ lệch chuẩn mẫu số tiền trong nhóm cùng card1. | +0.027222 |
| `amt_to_mean_card1` | 0.9698711540719881 | TransactionAmt / (card1_amt_mean + 0,00001). | +0.008946 |
| `amt_to_std_card1` | -0.018588086787252787 | (TransactionAmt − card1_amt_mean) / (card1_amt_std + 0,00001). | +0.019092 |
| `log_TransactionAmt` | 5.303304908059076 | Log tự nhiên của 1 + TransactionAmt. | +0.024665 |

## Cách mô hình tạo điểm

Giá trị nền log-odds -4.912587 + tổng đóng góp -1.136955 = -6.049542. Qua hàm sigmoid, điểm là 0.235339%.
Ngưỡng hiện tại: dưới 0,5% duyệt; từ 0,5% đến dưới 90% OTP; từ 90% chặn.
