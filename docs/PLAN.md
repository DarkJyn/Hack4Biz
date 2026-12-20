# TrueNet MVP: kế hoạch triển khai (brainstorm → quyết định)

## 1. Mục tiêu MVP
Một sản phẩm chạy được từ đầu đến cuối trên toàn bộ 2.400 đơn:

1. **Ingest**: đọc dữ liệu sandbox.
2. **Forecast**: tính net theo hợp đồng và ngày payout.
3. **Evaluate**: khớp chứng từ, gắn 1 trong 22 mã nguyên nhân, tính số lệch.
4. **Recommend**: đề xuất hành động, đội nhận, luồng phê duyệt, khuyến nghị kênh kèm phương án VPBank.
5. **Phê duyệt và nhật ký**: con người duyệt, hệ thống ghi nhật ký kiểm toán.
6. **Đồng ý**: chủ cửa hàng đồng ý thì mới mở "Hộ chiếu doanh thu".

## 2. Các phương án đã cân nhắc
| Quyết định | Phương án | Chọn | Lý do |
|---|---|---|---|
| Lõi tính toán | LLM tự đối soát / luật tất định / ML | **Luật tất định** (`app/engine`) | Đề chấm số học hợp đồng; cần tái lập 50/50; LLM không được tự tính tiền |
| Vai trò AI | Chatbot hỏi đáp / agent tự hành động / **giải thích + soạn hồ sơ có kiểm chứng** | Cái thứ ba | "AI có ý nghĩa" nhưng không vượt quyền; verifier chặn ảo giác và injection |
| Backend | Flask / **FastAPI** / Node | FastAPI | OpenAPI tự sinh, chính là tài liệu API spec |
| Lưu trữ | File JSON / **SQLite** / Postgres | SQLite | Không cần cài đặt; audit và phê duyệt phải lưu bền |
| Đăng nhập | OAuth thật / **persona giả lập qua header `X-User-Id`** | Persona | Đề cho phép giả lập tích hợp; quyền vẫn kiểm ở server |
| Frontend | React build / **SPA thuần (HTML + JS)** | SPA thuần | Không cần build, chạy được ngay trên Windows |
| LLM | Bắt buộc có key / **Claude hoặc Gemini nếu có key (bên kia làm dự phòng), không có thì dùng narrator tất định** | Có fallback | Giám khảo chạy được khi không có key; mọi đầu ra đều qua cùng một verifier |
| Đối tác (cổng, sàn, hãng) | Gọi thật / **mock "partner inbox"** | Mock | Chỉ con người, sau khi đủ duyệt, mới bấm "nộp"; agent không có quyền ghi |

## 3. Kiến trúc
```
web/ (SPA) ──HTTP──> app/main.py (FastAPI)
                        ├─ security.py   persona, vai trò, phạm vi merchant (cô lập tenant)
                        ├─ engine/       forecast, khớp, 22 mã, số lệch, ưu tiên, kênh
                        ├─ service.py    chạy pipeline, lưu kết quả, gói bằng chứng
                        ├─ agent.py      LLM/narrator + verifier 6 điều
                        ├─ workflow.py   state machine đề xuất, maker-checker
                        ├─ pii.py        che PII người mua
                        └─ db.py         SQLite: runs, cases, proposals, approvals, audit, consents, partner_inbox
```

## 4. State machine của đề xuất
`suggested` (engine) → `prepared` (người lập có tên) → `approved_l1` → [`approved_l2` nếu > 1.000.000đ hoặc có sửa sổ] → [`bank_reviewed` nếu là CHARGEBACK] → `ready` → `submitted_by_human` hoặc `done_by_human`; có thể `rejected` ở bất kỳ bước duyệt nào.

Các luật được ép ở server:
- Người duyệt phải khác người lập và khác người đã duyệt trước đó.
- Duyệt cấp 2 phải là chủ cửa hàng.
- Bước của ngân hàng phải do VPBank disputes thực hiện.
- Agent không có endpoint ghi nào.

## 5. Kiểm thử
- **Unit**: 50/50 đơn luyện tập, 3 đơn bắt buộc, bất biến an toàn, verifier.
- **API**: cô lập tenant (403), ép maker-checker, chặn tự duyệt, khóa theo đồng ý, không lộ PII, injection bị chặn, audit đầy đủ.
- **E2E (Playwright)**: đăng nhập, 4 tình huống, duyệt 2 người, đồng ý, góc nhìn RM.
- **Đánh giá độc lập bằng sub-agent**:
  - QA tấn công;
  - kiểm toán đối chiếu yêu cầu đề;
  - kiểm chứng số liệu độc lập.
