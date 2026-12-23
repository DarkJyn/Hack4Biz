# Nguồn số liệu bên ngoài dùng trong sản phẩm

Đề bài 6.3 yêu cầu phí VPBank phải có nguồn ghi ngày hoặc được ghi rõ là giả định, và **không dùng phí của hợp đồng sandbox**. Các nguồn dưới đây được truy cập ngày 15/12/2026.

| Mục | Giá trị dùng trong code (`app/engine/core.py`, `VPB`) | Loại | Nguồn |
|---|---|---|---|
| VPBank MerchantQR | 0% nội địa / 0,3% quốc tế đến 26/11/2026; tiền về "gần như tức thời" | Công bố (04/09/2026) | https://thuonghieucongluan.com.vn/vpbank-sme-mot-ma-merchantqr-nhan-thanh-toan-tu-tai-khoan-the-den-vi-dien-tu-a332892.html |
| MerchantQR sau khuyến mãi | 0,5% nội địa / 0,7% quốc tế | **Giả định**, theo biểu QR Nam A Bank–VNPAY hiệu lực 15/06/2026 | https://www.namabank.com.vn/Data/Sites/1/media/bieu-phi/doanh-nghiep/2026/website_bi%E1%BB%81u-ph%C3%AD-d%E1%BB%8Bch-v%E1%BB%A5-%C3%A1p-d%E1%BB%A5ng-cho-%C4%91%C6%A1n-v%E1%BB%8B-ch%E1%BA%A5p-nh%E1%BA%ADn-thanh-to%C3%A1n---15.06.2026.pdf |
| VPBank NEO Accept (SoftPOS) | Miễn phí quẹt và kích hoạt; hạn mức 100 triệu/tháng; quyết toán T+1 là **giả định** | Công bố (23/03/2026) | https://www.sggp.org.vn/vpbank-ra-mat-tinh-nang-neo-accept-hoan-thien-giai-phap-thanh-toan-cho-ho-kinh-doanh-post844235.html · https://www.vpbank.com.vn/ho-kinh-doanh/giai-phap-song-hanh-thinh-vuong/tinh-nang-neo-accept |
| VPBank POS/SmartPOS, T2P | Trang chính thức không công bố phí; dùng 0,5% nội địa / 1,8% quốc tế | **Giả định**, theo biểu SoftPOS Techcombank hiệu lực 01/03/2025 | https://www.vpbank.com.vn/doanh-nghiep-vua-va-nho/giai-phap-thanh-toan/t2p · https://techcombank.com/content/dam/techcombank/public-site/documents/bieu-phi-dich-vu-softpos-hieu-luc-tu-01032025.pdf |
| VPBank EcomPay | Không tìm thấy công bố; dùng 0,8% nội địa / 2,5% quốc tế | **Giả định**, theo biểu thanh toán trực tuyến Nam A Bank–VNPAY 15/06/2026 | (link Nam A ở trên) |
| Phí sàn tháng 5/2026 (bối cảnh) | Shopee 4,9% → 6%; TikTok Shop tăng hoa hồng từ 09/05/2026 | Công bố | https://vnbusiness.vn/hai-ong-lon-shopee-va-tiktok-shop-cung-day-phi-san-cham-nguong-ky-luc-25-doanh-thu.html |
| Chu kỳ đối soát COD (bối cảnh) | GHTK thứ Hai/Tư/Sáu; GHN 5.500đ mỗi lần chuyển | Công bố | https://ghtk.vn/blog/lich-lam-viec-ghtk-moi-nhat-2025-gio-giao-hang-nhan-hang-va-doi-soat-cod-day-du/ · https://ghn.vn/blogs/tin-tuc-ghn/thong-bao-ghn-dieu-chinh-phi-chuyen-khoan-tien-thu-ho |

**Quy tắc xếp hạng:**
- Hễ con số của VPBank là giả định, khuyến nghị luôn mở đầu bằng "Theo GIẢ ĐỊNH phí chuẩn VPBank".
- Khuyến nghị luôn nêu điều kiện để VPBank trở thành lựa chọn tốt hơn.
- Quyết định *đổi* hay *ngừng* kênh chỉ dựa trên bằng chứng trong dữ liệu của cửa hàng: tiền COD quá hạn, phí ví ≥ 1% trong khi đã có kênh VietQR 0 bps theo hợp đồng, tỷ lệ ngoại lệ cao. Không dựa trên phí VPBank giả định.

## Nghiên cứu cho USP "Mỗi đồng có địa chỉ" và "Hỏi TrueNet" (truy cập 21/12/2026)

Các nguồn này **tách biệt** với quan sát trên bộ dữ liệu đề và với giả định. Nhiều mục là nguồn thứ cấp (blog nhà cung cấp, báo chí, công ty luật). Trước khi trích dẫn pháp lý trong BRD cần đối chiếu văn bản gốc.

### Công cụ hiện có và khoảng trống
| Công cụ | Đã có | Khoảng trống TrueNet lấp | Nguồn (ngày) |
|---|---|---|---|
| MISA AMIS Kế toán HKD | Tách dòng tiền từ sao kê, đối chiếu tiền thu với hóa đơn và doanh thu kê khai | Không đi theo từng kênh thanh toán, không kiểm phí theo hợp đồng, không xử lý COD hay payout sàn | https://amis.misa.vn/296915/amis-ke-toan-hkd-ra-soat-dong-tien-minh-bach-so-lieu-an-tam-ke-khai/ (16/10/2026) |
| Sapo OmniAI | Lọc đơn sàn "đã giao chưa thanh toán"; gắn cờ quá hạn chỉ cho Shopee; đối soát vận chuyển trên danh sách vận đơn | Không phân biệt "đang về" với "trễ" theo hợp đồng cho mọi kênh, không ghép sao kê ngân hàng | https://www.sapo.vn/cap-nhat-tinh-nang/doi-soat-don-chua-thanh-toan (01/04/2025); https://www.sapo.vn/cap-nhat-tinh-nang/Doi-soat-van-chuyen-tren-danh-sach-van-don (03/12/2025) |
| SePay / Casso | Khớp chuyển khoản ngân hàng với đơn, tài khoản ảo theo đơn | Chỉ chuyển khoản; không thẻ, ví, COD, sàn | https://developer.sepay.vn/en/sepay-webhooks/doi-soat-giao-dich (ngày không rõ) |
| MoMo "Sổ thu chi" | Gom doanh thu nhiều nguồn, phần lớn nhập tay | Không đối chiếu | https://www.momo.vn/tin-tuc/thong-bao/ra-mat-so-thu-chi-tro-thu-tai-chinh-giup-chu-quan-7450 (07/05/2025) |
| VPBank MerchantQR + Merchant Zone Portal | Theo dõi giao dịch VPBank theo điểm bán | Chỉ giao dịch qua VPBank | https://doanhnhan.baophapluat.vn/vpbank-sme-mot-ma-merchantqr-nhan-thanh-toan-tu-tai-khoan-the-den-vi-dien-tu.html (04/09/2026) |

### Quy định ràng buộc lớp AI
| Quy định | Nghĩa vụ áp vào TrueNet | Cách TrueNet đáp ứng | Nguồn (ngày) |
|---|---|---|---|
| Luật BVDLCN 91/2025/QH15 (hiệu lực 01/01/2026), NĐ 356/2025/NĐ-CP (thay NĐ 13/2023) | Đánh giá tác động khi chuyển dữ liệu cá nhân ra nước ngoài, kể cả dùng nền tảng nước ngoài xử lý | Che tên người mua trước khi gọi LLM; "Hỏi TrueNet" chỉ gửi số tổng hợp của cửa hàng, **không có** tên, SĐT, địa chỉ người mua; không key thì không gửi gì ra ngoài | https://www.pwc.com/vn/vn/publications/legal-news-brief/20260128-new-rules-personal-data-protection.html (28/01/2026) |
| Luật Trí tuệ nhân tạo 134/2025/QH15 (hiệu lực 01/03/2026) | Công khai khi người dùng tương tác với AI (Điều 11); không cản trở giám sát của con người (Điều 7) | Dòng "Bạn đang trao đổi với AI" ở mọi câu trả lời; agent không có đường ghi; mọi hành động qua maker-checker | https://tapchinganhang.gov.vn/luat-tri-tue-nhan-tao-nam-2025-va-nhung-tac-dong-den-linh-vuc-ngan-hang-tai-viet-nam-17169.html (13/04/2026) |
| Dự thảo thông tư NHNN về AI (05/08/2026, **dự thảo**) | AI chỉ tự quyết trong ngưỡng; vượt ngưỡng phải có người duyệt; lưu vết để hậu kiểm | Agent không tự quyết hành động tiền nào; nhật ký `audit` và `ai_calls` | https://tuoitre.vn/ngan-hang-nha-nuoc-du-kien-ai-chi-duoc-tu-quyet-giao-dich-den-100-trieu-dong-10026080517395406.htm (05/08/2026) |
| TT 15/2024/TT-NHNN, sửa bởi TT 30/2025 | Thời hạn tra soát và khiếu nại giao dịch thanh toán | Lý do ưu tiên tiền của khách (P0) và theo dõi tuổi khoản lệch | https://luatvietnam.vn/linh-vuc-khac/quy-trinh-xu-ly-sai-sot-trong-giao-dich-chuyen-tien-theo-quy-dinh-moi-nhat-883-99502-article.html |
| TT 09/2023/TT-NHNN (AML) | Ngân hàng báo cáo giao dịch tiền mặt lớn; nạp tiền không rõ nguồn là tín hiệu | Góp vốn của chủ được **ghi nhận và phân loại** trên Money Map, loại khỏi doanh thu; agent chỉ gắn cờ, không báo cáo thay ngân hàng | https://thoibaotaichinhvietnam.vn/thuc-thi-cac-quy-dinh-moi-de-kiem-soat-rua-tien-133480.html |

### Số liệu thị trường (bối cảnh, không phải dữ liệu đề)
- Khoảng 6,1 triệu hộ kinh doanh cuối 2025: https://vcci.com.vn/news/suc-khoe-ho-kinh-doanh-suy-giam-phan-lon-chi-lai-mong-hoac-hoa-von (khảo sát VCCI, 04/2026).
- Năm 2025, giao dịch QR tăng 50,94% về số lượng và 124,06% về giá trị: https://vneconomy.vn/gia-tri-thanh-toan-khong-dung-tien-mat-nam-2025-gap-khoang-28-lan-gdp.htm (02/02/2026).
- COD chiếm khoảng 67% giao dịch mua online năm 2024 (PCMI): https://nghiencuu.tapchikinhtetaichinh.vn/thanh-toan-trong-thuong-mai-dien-tu-tai-viet-nam-xu-huong-chuyen-dich-thuan-loi-rui-ro-va-ham-y-chinh-sach-huong-toi-giai-doan-2026-2030-131998.html (17/12/2025).
- Không tìm được số liệu định lượng về thất thoát do đối soát; BRD không dùng con số nào cho phần này.

### Khả năng kết nối (tra ngày 23/12/2026; MVP chưa nối thật với bên nào)
- Sapo có tài liệu webhook cho ứng dụng, gồm `orders/create`, `orders/paid`, `order_transactions/create`: https://support.sapo.vn/sapo-webhook
- VPBank giới thiệu Open API cho đối tác, phạm vi cụ thể cần hỏi ngân hàng: https://www.vpbank.com.vn/tin-tuc/tin-vpbank/2025/open-api-nen-tang-mo-cho-moi-tich-hop-thong-minh
- Cake by VPBank và KiotViet ký hợp tác tháng 10/2026, dự kiến có gói vay tín chấp cho hộ kinh doanh trên ứng dụng KiotViet: https://www.vietnamplus.vn/cake-by-vpbank-va-kiotviet-hop-tac-cung-cap-giai-phap-so-cho-ho-kinh-doanh-post1140519.vnp
- KiotViet, Shopee, TikTok Shop, hãng vận chuyển: chưa xác nhận được từ tài liệu chính thức là lấy được dữ liệu nào.
