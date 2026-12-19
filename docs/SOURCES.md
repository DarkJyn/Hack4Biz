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
