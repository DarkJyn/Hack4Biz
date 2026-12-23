# TrueNet API (v1.0.0)

- **Base URL**: `http://127.0.0.1:8000`. Swagger chạy thử tại `/docs`; bản OpenAPI đầy đủ ở `docs/openapi.json`.
- **Xác thực (giả lập)**: header `X-User-Id: <persona>`, ví dụ `owner-MCH-018`, `chief-MCH-018`, `acct-MCH-018`, `ops-MCH-018`, `rm-01`, `disputes-01`, `admin-01`. Danh sách lấy ở `GET /api/personas`.
- **Định dạng lỗi**: `{"error": "<thông điệp tiếng Việt>"}`.

| Mã lỗi | Ý nghĩa |
|---|---|
| 401 | Thiếu persona hoặc persona không tồn tại |
| 403 | Sai vai trò hoặc sai phạm vi cửa hàng (cô lập tenant), vi phạm maker-checker, chưa có đồng ý |
| 404 | Không có tài nguyên |
| 409 | Sai trạng thái (ví dụ duyệt khi chưa lập) |
| 422 | Thiếu hoặc sai dữ liệu vào (ví dụ từ chối mà không có lý do) |

| Method | Đường dẫn | Ai gọi | Đầu vào | Đầu ra |
|---|---|---|---|---|
| GET | `/api/health` | công khai | — | `status, as_of, engine_version, llm, last_run` |
| GET | `/api/personas` | công khai | `?merchant_id=` | danh sách persona |
| GET | `/api/me` | mọi persona | — | `id, name, role, merchant_id, teams` |
| POST | `/api/runs` | admin | — | chạy lại pipeline trên 2.400 đơn: `run_id, summary` |
| GET | `/api/runs/latest` | admin, RM | — | lần chạy gần nhất kèm tóm tắt theo mã |
| GET | `/api/codes` | mọi persona | — | 22 mã nguyên nhân (`root_causes.csv`) |
| GET | `/api/merchants/{mid}/summary` | nhân sự cửa hàng (đầy đủ). RM: **dữ liệu tối thiểu** khi chưa có đồng ý (không có doanh số hay khấu trừ theo kênh, không có so sánh chi phí, không có tín hiệu AML); có đồng ý thì thêm `channels_detail` và so sánh chi phí. Admin: tối thiểu | — | chỉ số, `hero`, `channels_detail`, `channel_advice` (có phương án VPBank), `ageing`, `by_code`, `money_map` (cầu tiền, `check.ok` = cân 0đ; `by_rail[]` tổng theo kênh; `flows[]` Sổ dòng tiền, mỗi đơn một dòng: `order_id, date, rail, state, due, paid, fee, entitled, received, open`; `bank_other[]` dòng sao kê ngoài bán hàng), `cash_calendar` (`upcoming`, `overdue`), `fee_changes` (điểm đổi biểu phí), `fee_ledger` (sổ phí theo tháng: `lines[]` có mã dòng quyết toán, đơn, số trừ, số theo hợp đồng, dòng sao kê; `sales[]` doanh số đã quyết toán theo tháng và bên thu; RM không bao giờ nhận). RM chỉ nhận `money_map`/`cash_calendar` khi có đồng ý, và không bao giờ nhận `flows`, `bank_other` |
| GET | `/api/merchants/{mid}/cases` | nhân sự cửa hàng | `filter=act\|books\|wait\|all\|everything` | hàng đợi đã xếp ưu tiên: `order_id, code, tier, exposure, owner, grace, proposal_status, rule` |
| GET | `/api/cases/{oid}` | nhân sự cửa hàng; disputes (chỉ CHARGEBACK) | — | toàn bộ hồ sơ: net, ngày, `facts`, `evidence`, `pack` (bản ghi gốc, PII đã che), `proposal`, `audit` |
| POST | `/api/cases/{oid}/ai` | nhân sự cửa hàng | `{"mode":"explain\|draft\|inject"}` | `status (verified\|blocked\|llm_unavailable), provider, checks[8], guard_flags, shown` |
| POST | `/api/cases/{oid}/second-opinion` | nhân sự cửa hàng | — | AI phân loại độc lập (cần API key): `agree` / `disagree` / `invalid` / `unavailable`; không bao giờ ghi đè engine |
| POST | `/api/merchants/{mid}/ask` | nhân sự **của chính cửa hàng** (RM, admin, disputes: 403) | `{"question":""}` (≤ 500 ký tự; rỗng = bản tin) | `status (verified\|blocked\|llm_unavailable), provider, intent, checks[8], guard_flags, ai_disclosure, shown.answer, blocks, receipt` (phiếu minh bạch: `provider`, đúng khối dữ liệu đã gửi, `sha256`). `blocks`: khối số liệu cho giao diện vẽ thẻ (`bar, stats, orders, days, fees, channels, refuse, open_order, open_list`), lấy thẳng từ engine, không qua AI |
| GET | `/api/ai/stats` | admin, chủ, kế toán trưởng | — | số lần gọi AI, số được kiểm chứng, số bị chặn |
| GET | `/api/merchants/{mid}/proposals` | nhân sự cửa hàng | — | danh sách đề xuất |
| POST | `/api/proposals/{pid}/prepare` | người lập thuộc đội phụ trách, kế toán trưởng hoặc chủ | `{"note":"", "use_ai_draft":bool}` | đề xuất ở trạng thái `prepared` |
| POST | `/api/proposals/{pid}/approve` | cấp 1: kế toán trưởng hoặc đội phụ trách; cấp 2: chủ cửa hàng; bước bank: disputes | `{"note":""}` | trạng thái kế tiếp (`approved_l1`, `approved_l2`, `bank_reviewed`, `ready`) |
| POST | `/api/proposals/{pid}/reject` | người duyệt | `{"reason":"..."}` (bắt buộc) | `rejected` |
| POST | `/api/proposals/{pid}/complete` | nhân sự cửa hàng, chỉ khi `ready` | `{"reference":""}` | `submitted_by_human` (claim, dispute, collect: gửi vào hộp thư đối tác giả lập) hoặc `done_by_human` |
| GET | `/api/disputes` | disputes | — | hồ sơ CHARGEBACK |
| GET / POST / DELETE | `/api/merchants/{mid}/consent` | đọc: nhân sự hoặc RM; cấp và thu hồi: **chỉ chủ cửa hàng** | POST `{"purpose":"Xét hạn mức vay theo dòng tiền\|Ứng trước tiền sàn\|Thấu chi hộ kinh doanh"}` | đồng ý đang hiệu lực |
| GET | `/api/merchants/{mid}/passport` | nhân sự cửa hàng; **chỉ RM** và chỉ khi có đồng ý (mỗi lần xem được ghi nhật ký); admin luôn bị chặn (403) | — | doanh thu đã xác minh, các khoản không phải doanh thu, tín hiệu AML |
| GET | `/api/portfolio` | RM, admin | — | 40 cửa hàng, chỉ số tổng hợp, không có dữ liệu người mua |
| GET | `/api/merchants/{mid}/audit` | chủ cửa hàng, kế toán trưởng | — | nhật ký kiểm toán |
| GET | `/api/merchants/{mid}/sources` | nhân sự cửa hàng | — | số bản ghi theo nguồn, kênh, mã nhúng đang hiệu lực (không có mã gốc) |
| GET | `/api/merchants/{mid}/scan-samples` | nhân sự cửa hàng | — | 3 file CSV mẫu từ dữ liệu của chính cửa hàng, người mua đã che |
| POST | `/api/merchants/{mid}/scan` | nhân sự cửa hàng | `{"files":[{"name","data"}]}`, `data` là base64 của CSV hoặc .xlsx; tối đa 6 file, 2 MB và 20.000 dòng mỗi file | `states` (đã về, đang về, quá hạn, thiếu, thừa...), `need`, `rows[]`, `files[]` (cột nhận được, cột đã bỏ), `skipped[]`. Không lưu file, không tạo đề xuất, không gửi tới AI |
| POST / DELETE | `/api/merchants/{mid}/links`, `/links/{id}` | **chỉ chủ cửa hàng** | POST `{"host":"pos\|bank"}` | mã nhúng, chỉ trả về một lần; máy chủ giữ mã băm SHA-256; hạn 90 ngày; cấp mã mới thì mã cũ khóa |
| GET | `/api/widget` | ô nhúng `/nhung#<mã>` | `Authorization: Bearer <mã nhúng>` | chỉ số tổng: `short, in_transit, refund_due, todo`; không có mã đơn, không có người mua |
| GET | `/api/partner-inbox` | admin | — | gói chứng từ con người đã nộp cho đối tác (giả lập) |

**State machine của đề xuất:** `suggested → prepared → approved_l1 → [approved_l2] → [bank_reviewed] → ready → submitted_by_human | done_by_human`. Có thể chuyển sang `rejected` ở các bước duyệt.

- Cần cấp 2 khi |số tiền| > 1.000.000đ **hoặc** hành động thay đổi sổ (`book_correction`, `refund`, CHARGEBACK, FALSE_PAYMENT_SUCCESS, CASH_DRAWER_SHORT).
- Bước VPBank chỉ áp dụng cho CHARGEBACK.
- Người duyệt phải khác người lập và khác những người đã duyệt trước đó.
- Khi khoản cần duyệt cấp 2, chủ cửa hàng không được lập đề xuất.
- Chỉ người đủ quyền duyệt bước đang chờ mới được từ chối, và lý do phải có ít nhất 5 ký tự.
- Mọi chuyển trạng thái là **compare-and-set**: nhiều yêu cầu đồng thời thì chỉ một yêu cầu thành công, các yêu cầu còn lại nhận 409.
- Mỗi đề xuất chỉ được nộp cho đối tác đúng một lần.
- Đồng ý: mỗi cửa hàng có tối đa 1 đồng ý đang hiệu lực (ràng buộc unique ở cơ sở dữ liệu).
- Lỗi kiểu dữ liệu trả 422 với `{"error": ...}`. Id đề xuất hợp lệ trong khoảng 1..2·10⁹; ghi chú dài tối đa 2.000 ký tự.

**Không có endpoint nào cho agent thực thi tiền hay sổ.** Test `test_agent_has_no_write_path` kiểm tra điều này.
