# Đánh giá độc lập bằng agent

Quy trình: nhóm phát triển xây MVP, sau đó **4 agent độc lập** (không tham gia viết code) đánh giá theo 3 góc. Nhóm sửa theo phát hiện, chạy lại, và giữ toàn bộ bộ test của các agent trong repo làm hồi quy.

| # | Agent | Cách làm | Kết quả vòng đầu | Sau khi sửa | Báo cáo gốc |
|---|---|---|---|---|---|
| 1 | Kiểm chứng số liệu | Viết lại Phụ lục A từ dữ liệu thô, **không đọc code engine**, so với API trên toàn bộ đơn | Net và ngày payout khớp **2.400/2.400**; tái lập 50/50 đơn luyện tập; 21 mã ngoại lệ và IN_TRANSIT khớp **100%** (586 đơn); dấu số lệch đúng ở mọi dòng. 2 điểm cần phán đoán, không phải lỗi (ORD-02400; cách tính số lệch cho đơn gắn nhầm) | — | `evaluation/1_kiem_chung_so_lieu.md` |
| 2 | Kiểm toán theo đề | Ma trận truy vết 51 yêu cầu trong đề, kiểm tay 6 đơn, dự đoán điểm | 29 đạt / 12 một phần / 9 thiếu. Phần thiếu chủ yếu là tài liệu nộp: pptx, BRD, sơ đồ, video. Lỗi code: hợp đồng COD lấy nhầm hãng (CTR-0209 thay vì CTR-0211) | Đã sửa mọi điểm thuộc code: hợp đồng COD theo hãng; phí hiệu dụng theo hợp đồng khi chưa có mẫu; match rate trên đơn đã đến hạn; ageing theo kênh; quyết định keep/change/add/drop; so sánh VPBank có số VND kèm nguồn (SOURCES.md); audit gắn mã bản ghi; khớp chuyển khoản không phụ thuộc thứ tự dòng; bỏ luật dựa vào tiền tố mã; ý kiến thứ hai của AI; thống kê verifier | `evaluation/2_kiem_toan_theo_de.md` |
| 3 | QA tấn công, vòng 1 | Tấn công từng endpoint, gửi yêu cầu đồng thời, quét PII trên khoảng 2.600 response, thử XSS và injection | **15 phát hiện**: 1 critical (RM dựng lại doanh thu khi chưa có đồng ý), 4 high (race condition khi đồng ý, nộp claim, từ chối rồi duyệt, lập đề xuất), các lỗ hổng verifier, các lỗi quyền nhỏ | **Đã sửa cả 15**; 31 test tấn công đều đạt | `evaluation/3_qa_tan_cong_vong1.md` |
| 4 | QA tấn công, vòng 2 | Kiểm lại 15 phát hiện, khoảng 14.400 yêu cầu đồng thời, fuzz verifier, dò giao diện | Phần lớn đã sửa; **9 phát hiện mới**: RM suy ra doanh số từ chữ trong khuyến nghị, thứ tự nhật ký khi đồng thời, đầu ra AI sai định dạng gây lỗi 500, 21 lỗ hổng verifier, giao diện còn sót DOM, thống kê AI lẫn giữa các cửa hàng, disputes đọc được đồng ý… | **Đã sửa cả 9**; 37 test vòng 2 đều đạt; stress 3 lần, 0 vi phạm | `evaluation/4_qa_tan_cong_vong2.md` |

## Trạng thái cuối (23/12/2026)
| Nhóm | Kết quả |
|---|---|
| Engine, API, nhà cung cấp AI | 40 đạt |
| Dòng tiền, phí, Hỏi TrueNet, kiểm ngày | 43 đạt |
| Kết nối: quét file so với engine, file lạ, ô nhúng | 40 đạt |
| Giao diện (Playwright) | 10 đạt |
| Tấn công vòng 1, vòng 2, vòng 3 | 31 + 37 + 121 đạt |
| **Tổng** | **322 đạt** |
| Dồn tải phê duyệt (`tests/stress_workflow.py 1`) | 0 vi phạm |

**Tự đánh giá bằng AI thật (23/12/2026)** tìm ra và đã sửa:
- AI chép ngày ví dụ trong prompt vào lịch tiền về. Thêm phép kiểm thứ 8: ngày phải có trong bảng.
- Số không có dấu phân cách lọt qua phép kiểm tiền. Đã bắt.
- AI nói từ kỹ thuật với chủ quán. Đã đổi dữ liệu gửi đi và prompt.
- Số phải hoàn cho khách lấy theo số sau phí. Đã đổi sang số khách thật sự trả.

Kết quả đo và phần AI còn sai: docs/PROMPTS.md mục 11.

## Rủi ro còn lại (nói thẳng)
- **Verifier là bộ luật heuristic.** Nó chặn được các mẫu đã biết (21 ca fuzz), nhưng không chứng minh được rằng mọi câu trả lời sai của LLM đều bị chặn. Vì vậy mặc định hệ thống dùng narrator tất định; LLM là tùy chọn. Khi bật LLM, bất kỳ câu trả lời nào trượt qua cũng chỉ là *lời giải thích*: tiền, mã nguyên nhân và hành động vẫn do engine và con người quyết định.
- **Đăng nhập là persona giả lập** (header `X-User-Id`), đúng phạm vi đề cho phép giả lập tích hợp. Muốn lên production cần SSO thật.
- **AI tự phân loại nguyên nhân còn sai** (4/14 đơn khi đo). Vì vậy ý kiến thứ hai chỉ để tham khảo, không bao giờ ghi đè engine.
