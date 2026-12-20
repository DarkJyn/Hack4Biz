# Thiết kế: "Mỗi đồng có địa chỉ" (Money Map), Lịch tiền về, Hỏi TrueNet, Phát hiện đổi biểu phí

Ngày: 21/12/2026 · Hạn nộp: 23:59 23/12/2026 · Người quyết định phạm vi: chủ dự án đã ủy quyền chấm, xếp hạng và tự thực thi (A = tự động hóa quy trình làm việc của Claude, không phải tự động hóa hành động tiền của sản phẩm).

## 1. Vì sao
- Tiêu chí chấm "Meaningful AI: value beyond … rephrasing a mismatch report" và "Good UX". Lớp AI hiện tại chỉ làm việc trên từng đơn.
- Người dùng (chủ hộ, không có kế toán) cần thấy ngay: **bán được bao nhiêu → đáng nhận bao nhiêu → đã về bao nhiêu → phần còn lại đang ở đâu, ai phải làm gì**.
- Đối thủ (research 21/12/2026):
  - MISA AMIS HKD (16/10/2026) đã làm trục tiền ↔ hóa đơn ↔ thuế.
  - Sapo chỉ gắn cờ quá hạn cho Shopee.
  - SePay/Casso chỉ khớp chuyển khoản.
  - MoMo Sổ thu chi chỉ là sổ thống kê.
  - Chưa ai chứng minh **mỗi đồng** từ đơn đến sao kê theo hợp đồng.

## 2. Chấm điểm USP (dễ nhận ra / dễ làm, rẻ / chính xác, thang 5)
| # | USP | Điểm | Quyết định |
|---|---|---|---|
| 1 | Cầu tiền, mỗi đồng có địa chỉ, cân đến 0đ với sao kê | 5/5/5 | Làm |
| 2 | Lịch tiền về theo ngày và mốc kiểm tra lại | 5/5/5 | Làm |
| 3 | Hỏi TrueNet: hỏi đáp và bản tin trên số đã kiểm chứng | 5/3/4 | Làm |
| 4 | Phát hiện điểm đổi biểu phí từ dòng quyết toán | 3/4/4 | Làm nếu kịp |
| – | Theo dõi khiếu nại bằng phản hồi đối tác giả lập; chấm điểm rủi ro hãng | ≤ 3/2/2 | Bỏ: dữ liệu mỏng, dễ thành bịa |

## 3. Mục tiêu / không mục tiêu / phản mục tiêu
- **Mục tiêu**:
  - Mọi con số trên Money Map là tổng cộng của kết quả engine, có phép kiểm tổng bằng code.
  - Mỗi dòng bấm được để xem các đơn tạo nên nó.
- **Không mục tiêu**:
  - Không thêm biểu đồ thống kê chung chung.
  - Không dự báo doanh số.
  - Không chấm điểm tín dụng.
- **Phản mục tiêu**:
  - AI tự tính số.
  - Gọi tiền đang về là mất.
  - Lộ số liệu cửa hàng này cho cửa hàng khác.
  - RM thấy doanh số khi chưa có đồng ý.
  - AI tuyên bố đã thực thi.

## 4. Thiết kế
### 4.1 Money Map (engine `money_map`)
Phía đơn, với các đơn có net theo hợp đồng:
```
Khách đã trả                    Σ customer_payable
− Phí/khấu trừ đúng hợp đồng   Σ (payable − net_ref)
= Đáng nhận theo hợp đồng       Σ net_ref
  − Đang về, còn trong hạn      IN_TRANSIT
  − Còn thiếu, cần đòi          Σ (net_ref − actual), exposure > 0
  − Đã hoàn khách / điều chỉnh  REFUND_NOT_SYNCED, CANCEL_NOT_REFUNDED, CASH_DRAWER_SHORT … (theo mã)
  + Đang giữ thừa (tiền khách)  DUPLICATE_CAPTURE …
= Đã về, quy về đơn             Σ actual
```
Phía sao kê:
- Tiền bán hàng qua ngân hàng = Σ actual (trừ tiền mặt) + điều chỉnh không gắn đơn − chargeback.
- Thêm các khoản ngoài doanh thu: góp vốn (tín hiệu AML), lãi, phí tài khoản, chuyển khoản chưa gắn đơn.
- Kết quả phải bằng tổng các dòng sao kê của cửa hàng.

Các dòng phụ hiển thị riêng:
- Sổ ghi đã thu nhưng không có giao dịch: FALSE_PAYMENT_SUCCESS, ORDER_MAPPING_ERROR phía chưa thu.
- Tiền mặt trong két.

Kiểm tổng:
- `check.orders`: tổng các nhánh = Σ net_ref.
- `check.bank`: phía đơn + ngoài doanh thu = Σ sao kê.
- Kỳ vọng chênh = 0đ ở mọi cửa hàng; test trên đủ 40 cửa hàng.

### 4.2 Lịch tiền về
- Nhóm IN_TRANSIT theo `internal` (hạn payout) và `grace` (mốc kiểm tra lại), kèm nguồn (rail / nhà cung cấp).
- Khoản trễ hiện "đã trễ N ngày LV" kèm đội nhận.
- Không có khoản nào bị gọi là mất trước khi qua `grace`.

### 4.3 Hỏi TrueNet (agent `ask`)
- Đầu vào là **bảng sự thật của một cửa hàng**: Money Map, lịch, KPI kênh, các khoản cần làm (mã đơn, mã nguyên nhân, số tiền, đội). Không có tên, SĐT hay địa chỉ người mua. Server dựng bảng theo phạm vi người dùng nên AI không thể thấy cửa hàng khác.
- LLM (Claude/Gemini, temperature 0) trả về JSON `{answer, amounts_vnd, order_ids, refs, abstain}`.
- Bộ kiểm chứng `verify_ask`:
  - Mọi số tiền phải có trong bảng sự thật.
  - Mọi mã đơn phải thuộc cửa hàng.
  - Không tuyên bố đã thực thi; không có PII.
  - Không gọi khoản đang về là mất.
- Câu hỏi được quét injection. Câu hỏi đòi thực thi (hoàn tiền, gửi khiếu nại) nhận câu trả lời "chỉ đề xuất, cần người duyệt".
- Không có key LLM thì dùng router ý định tất định (8 ý định) và vẫn qua cùng verifier.
- Ghi rõ "Bạn đang trao đổi với AI" (Luật AI 134/2025, Điều 11).
- Có nhật ký `ai_calls` và audit.

### 4.4 Phát hiện đổi biểu phí (thuật toán)
- Với mỗi (nhà cung cấp, tuyến), tính bps thực trừ trên từng dòng `payment_fee` theo ngày.
- Tìm điểm gãy: ngày mà trung vị bps trước và sau khác nhau và ổn định.
- So với `effective_from` trong hợp đồng:
  - Trùng: hợp đồng đổi, sổ phải cập nhật (STALE_FEE_SCHEDULE).
  - Không trùng hợp đồng: nghi thu vượt.
- Chỉ hiển thị kèm bằng chứng (số dòng trước/sau, mã hợp đồng).

## 5. Ràng buộc
- Hợp đồng và Phụ lục A là ràng buộc.
- Không dùng chữ mô tả hay tiền tố mã làm luật.
- Che PII trước khi gọi LLM (Luật BVDLCN 91/2025, NĐ 356/2025).
- Agent không có đường ghi.
- RM chỉ thấy Money Map khi có đồng ý.

## 6. Sửa lỗi phát hiện khi làm
- `t2o` ánh xạ `provider_txn_id` rỗng nên 24 dòng điều chỉnh "phí quảng cáo không gắn đơn" bị gán vào ORD-01985 (MCH-038).
- Sửa: bỏ khóa rỗng.
- Test `test_provider_selection` hỏng vì bộ nạp `.env`. Thêm `TRUENET_DOTENV=off` cho test.

## 7. Kiểm chứng
- Unit: kiểm tổng 40/40 cửa hàng; số MCH-018/MCH-011 khớp README; verifier Ask chặn số bịa, mã đơn lạ, PII, tuyên bố thực thi, injection; RM không có đồng ý thì 403.
- Sub-agent độc lập:
  - (a) tính lại Money Map từ CSV không đọc code;
  - (b) QA tấn công endpoint mới;
  - (c) giám khảo chấm theo Part C.
- Sửa hết phát hiện, chạy lại toàn bộ test.

## 8. Việc để lại cho người
- Quay lại video từ commit mới.
- Cập nhật BRD/PPTX (Claude cập nhật nội dung nếu kịp, người kiểm lại).
- Push GitHub.
