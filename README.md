# TrueNet: trợ lý AI bảo toàn doanh thu cho cửa hàng (VPBank Hack4Biz, vòng 2, chủ đề 2)

> **Không đoán, chứng minh.** Với từng đồng tiền, TrueNet chỉ ra: tiền đang ở đâu, khi nào phải về, và bằng chứng nào chứng minh. AI chỉ được nói những gì engine đã kiểm chứng. Đơn nào chưa đến hạn thì hệ thống nói rõ: **không làm gì cả**.

MVP chạy từ đầu đến cuối trên toàn bộ 2.400 đơn:
1. Ingest dữ liệu.
2. **Forecast**: net theo hợp đồng và ngày payout theo Phụ lục A.
3. **Evaluate**: khớp đơn, payment, payout, sao kê và sổ; gắn 1 trong 22 mã nguyên nhân; tính số lệch.
4. **Recommend**: hành động, đội nhận, luồng duyệt, khuyến nghị kênh kèm phương án VPBank.
5. **Phê duyệt maker-checker** và nhật ký kiểm toán.
6. **Đồng ý của chủ cửa hàng** trước khi dùng doanh thu đã xác minh.
7. **Analyze**: hồ sơ cho RM.

## Điểm khác biệt: mỗi đồng có địa chỉ

Các công cụ đang có trên thị trường mới giải từng lát cắt:
- MISA AMIS HKD (10/2026) đối chiếu tiền ↔ hóa đơn ↔ thuế.
- Sapo gắn cờ quá hạn, nhưng chỉ cho Shopee.
- SePay/Casso chỉ khớp chuyển khoản.
- MoMo Sổ thu chi là sổ ghi tay.

(Nguồn có ngày ở [docs/SOURCES.md](docs/SOURCES.md).) TrueNet không thêm biểu đồ thống kê. Nó trả lời một câu duy nhất, theo hợp đồng, cho mọi kênh: **tiền của tôi đang ở đâu?**

| Tính năng | Người dùng thấy gì | Vì sao tin được |
|---|---|---|
| **Mỗi đồng có địa chỉ (dòng sông tiền)** | Một hình trên màn Tổng quan: bên trái là từng kênh khách trả, bên phải là nơi tiền đang ở (đã về, đang về, cần đòi, phải hoàn khách, phí). Bấm một nhánh để xem đúng các đơn tạo nên con số. Màn Dòng tiền nối tiếp tới tổng sao kê ngân hàng, tách riêng góp vốn, lãi, phí | Mọi số là tổng của kết quả engine. Hai phép kiểm tổng bằng code ra **0đ ở cả 40/40 cửa hàng** (`test_money_map_ties_to_zero_for_every_merchant`) |
| **Dòng tiền** | Mọi kênh trong một bảng: khách trả, phí, đáng nhận, đang về, cần đòi, đã về. Bấm một ô là ra đúng các giao dịch; lọc, tìm, tải CSV | Tổng mỗi cột bằng Money Map ở 40/40 cửa hàng, đủ 2.400 đơn (có test) |
| **Phí đã trả** | Cột theo tháng, chia nhóm phí sàn, cổng và ví, thu hộ COD, tài khoản, khấu trừ; mỗi nhóm ghi đúng hay vượt hợp đồng. Bấm một dòng để ra bằng chứng: ngày trừ, đơn, dòng quyết toán, số theo hợp đồng, chênh lệch, dòng sao kê | Tổng sổ phí bằng đúng tổng dòng phí trong `settlement_lines.csv` của từng cửa hàng; mỗi dòng xuất hiện đúng 1 lần (`test_fee_ledger_ties_to_raw_settlement_lines_and_bank`).<br>Đã so hơn 1.500 dòng với hợp đồng. Dòng lệch **chỉ** rơi vào đơn engine đã gắn FEE_OVERCHARGE hoặc DUPLICATE_CAPTURE.<br>Ví dụ MCH-011, T11/2026: phí sàn 2.414.470đ trên 11.768.000đ doanh số qua sàn, trong đó 1.000.000đ là cấn trừ quảng cáo không gắn đơn |
| **Lịch tiền về** | Ngày nào về bao nhiêu, từ kênh nào; chưa tới mốc kiểm tra lại thì không đòi. Khoản trễ ở cột bên cạnh, kèm đội xử lý | Ngày theo Phụ lục A, khớp 2.400/2.400 đơn trong đánh giá độc lập |
| **Hỏi TrueNet** | Hỏi bằng tiếng Việt: "Khi nào tiền về?", "Tôi đang thiếu bao nhiêu, đòi ai?", "Kênh nào nên đổi?", hoặc bấm "Bản tin hôm nay". Trả lời một, hai câu, kèm thẻ số liệu bấm được: ngày tiền về, đơn cần đòi, phí theo tháng | Thẻ số liệu do engine tạo, AI không chạm được vào số (có test). AI chỉ đọc bảng sự thật của **đúng cửa hàng đó** (không có dữ liệu người mua). `verify_ask()` kiểm 8 điều: số tiền, ngày, mã đơn, cửa hàng khác, gọi tiền đang về là mất, PII, tuyên bố đã thực thi, câu trả lời rỗng. Sai thì chặn. Không có key thì dùng câu trả lời tất định |
| **Phiếu minh bạch AI** | Mỗi câu trả lời cho xem đúng khối dữ liệu đã gửi tới AI, kèm dấu vân tay SHA-256 | Tên và mã cửa hàng bị bỏ trước khi gửi; không có dữ liệu người mua; dấu vân tay lưu trong nhật ký AI |
| **Phát hiện đổi biểu phí** | "Phí MoMo đổi từ 110 lên 150 bps từ 28/10; khớp hợp đồng CTR-0203 hiệu lực 15/10: sổ nội bộ phải dùng biểu mới" | Thuật toán điểm gãy (L1 có chặn trên, bền với một khoản phí vượt lẻ) chạy trên phí thực trừ, **không đọc biểu phí hợp đồng** khi dò. Kết quả 24/24 phát hiện khớp hợp đồng, 0 báo động giả |
| **Kết nối** | Ba cách, không đổi cách bán. **Tải file:** kéo file Excel hoặc CSV vẫn xuất từ phần mềm bán hàng, sàn, ngân hàng, tự nhận cột, có kết quả ngay. **Nhúng:** ô TrueNet chỉ đọc nằm trong ứng dụng khác. **Cấp quyền:** ghi rõ cần nối với ai; hiện chưa nối thật với đối tác nào | Quét file khớp engine: 219/219 đơn đang về đúng trạng thái, 0 báo động nhầm trên các đơn khớp ở 40 cửa hàng (`tests/test_connect.py`). File không lưu, cột tên và số điện thoại bị bỏ khi đọc. Mã nhúng chỉ lưu dạng băm, hết hạn 90 ngày, thu hồi là khóa ngay |

Khi làm Money Map, phép kiểm tổng đã lộ ra một lỗi thật của engine: dòng điều chỉnh "phí quảng cáo không gắn đơn" có `provider_txn_id` rỗng nên bị gán vào ORD-01985. Lỗi đã được sửa và có test `test_adjustment_lines_not_attached_to_order_with_missing_txn_id`. Phân bổ 22 mã không đổi.

## 1. Cài đặt và chạy

Cần Python 3.10 trở lên. Dữ liệu đã có sẵn trong repo; không cần API key.

```bash
git clone https://github.com/DarkJyn/Hack4Biz.git && cd Hack4Biz
```

| Hệ điều hành | Lệnh |
|---|---|
| Windows | `powershell -ExecutionPolicy Bypass -File .\run.ps1` |
| macOS/Linux | `chmod +x run.sh && ./run.sh` |
| Docker | `docker build -t truenet .` rồi `docker run -p 8000:8000 truenet` |
| Thủ công | `pip install -r requirements.txt` rồi `uvicorn app.main:app --port 8000` |

Mở http://127.0.0.1:8000 (Swagger ở `/docs`). Lần đầu mất khoảng 20 giây để chạy pipeline trên 2.400 đơn. Làm lại từ đầu: tắt server, xóa `data/truenet.db`.

**Xem trong 3 phút**
1. Chọn **chủ cửa hàng MCH-018**. Mở **Dòng tiền**, bấm ô "COD × Cần đòi": ra đúng 2 đơn.
2. Về **Tổng quan**, bấm các nút **Tình huống của đề bài** (ORD-00047, ORD-02186). ORD-00373 nằm ở **MCH-011**.
3. Đổi sang **Vận hành** để lập đề xuất, rồi **Kế toán trưởng / Chủ cửa hàng** để duyệt.
4. Vào **RM VPBank** (`rm-01`): hộ chiếu doanh thu bị khóa cho tới khi chủ cửa hàng đồng ý.
5. Mở **Kết nối**, bấm **Dùng 3 file mẫu của cửa hàng**, rồi sang **Nhúng sẵn** và bấm **Cho phép hiển thị**.
6. Mở **Hỏi TrueNet**, hỏi "Khi nào tiền về?" và xem **Phiếu minh bạch AI**.

**AI thật (tùy chọn):** đặt `GEMINI_API_KEY` hoặc `ANTHROPIC_API_KEY` trước khi chạy. Có cả hai thì bên chính lỗi sẽ chuyển sang bên kia. Không có key thì dùng câu trả lời tất định. Mọi cách đều qua cùng bộ kiểm chứng.
- Biến môi trường:
  - `TRUENET_DATASET`: đường dẫn dataset;
  - `TRUENET_DB`: file SQLite;
  - `TRUENET_LLM_PROVIDER`: `auto` (mặc định: Claude trước, rồi Gemini), `claude` hoặc `gemini`;
  - `TRUENET_MODEL` / `TRUENET_CLAUDE_MODEL`: model Claude (mặc định `claude-sonnet-5-5`);
  - `TRUENET_GEMINI_MODEL`: model Gemini (mặc định `gemini-2.5-flash`);
  - `TRUENET_LLM=off`: tắt AI.

## 2. Cấu trúc
```
app/engine/core.py   lõi tất định: lịch làm việc, hợp đồng theo ngày hiệu lực, forecast, thác khớp, 22 mã, số lệch, ưu tiên, kênh
app/service.py       chạy pipeline, che PII, đóng gói bằng chứng, lưu SQLite, sinh đề xuất 'suggested'
app/agent.py         LLM/narrator + guard_input + verify() 8 kiểm tra (prompt trích nguyên văn ở docs/PROMPTS.md)
app/ask.py           Hỏi TrueNet: bảng sự thật của một cửa hàng + verify_ask() 8 kiểm tra + router tất định
app/connect.py       Kết nối: đọc file Excel/CSV, tự nhận cột, quét theo hợp đồng; mã cho ô nhúng
app/workflow.py      state machine đề xuất, maker-checker, hộp thư đối tác giả lập
app/security.py      persona giả lập, vai trò, cô lập tenant phía server
app/main.py          FastAPI (docs/API.md, docs/openapi.json)
web/                 giao diện, không cần build: app.js (các màn), art.js (bộ hình vẽ), styles.css, widget.* (ô nhúng), fonts/, img/
tests/               unit + API (pytest), e2e (Playwright)
docs/                PLAN.md, API.md, PROMPTS.md, openapi.json
```

## 3. Giả định chính (quyết định diễn giải)
| Chủ đề | Quyết định | Lý do |
|---|---|---|
| Capture thành công | Chỉ `success` và `collected_by_carrier`; `partial`, `held`, `pending` không có net hay ngày chính thức | Tái lập 50/50 đơn luyện tập |
| Payment `held` | Có mốc nội bộ để đánh giá PROVIDER_HOLD, không xuất thành ngày chính thức | Mã hold yêu cầu "đã quá ân hạn" |
| Tuyến thẻ | Chọn theo phí thực thu; không khớp biểu nào thì dùng nội địa, net để trống kèm giả định | Phụ lục A |
| COD | Tính từ thời điểm đặt đơn, 7 ngày làm việc, vẫn áp giờ chốt 17h; số cần truy là net sau phí hãng | Phụ lục A |
| 150 bps của hộ kinh doanh trên sàn | Là điều khoản hợp đồng giả lập, **không phải thuế** | Đề ghi rõ |
| Chuyển khoản không có mã đơn | Chấm điểm: số tiền +0,5, khoảng 0–3 ngày +0,25, tên khớp +0,25. Từ 0,75 trở lên tự khớp, từ 0,5 đến dưới 0,75 chờ người xác nhận | Không thu khách lần hai |
| Két tiền mặt thiếu | Gán cho đơn tiền mặt lớn nhất trong ngày | Quy ước của bộ dữ liệu |
| Payment gắn nhầm | Tin `provider_order_ref` | FOR_TEAMS.md |
| Dòng sao kê không gắn payout | Phân loại theo **bằng chứng**, không theo tiền tố mã hay chữ mô tả: đối tác là chính chủ tài khoản → góp vốn (AML); đối tác là ngân hàng của cửa hàng → lãi (+) hoặc phí (−); nhà cung cấp thanh toán ghi nợ → chargeback; khoản có khác → chuyển khoản chưa gắn đơn | Đề không cho điểm luật dựa vào chữ mô tả hay định danh |
| Nối chargeback về đơn | Mã đơn kênh trong tham chiếu tranh chấp, **chỉ chấp nhận khi** cùng cửa hàng, cùng nhà cung cấp đã thu tiền đơn đó, và số bị trừ ≥ giá trị đơn | Tham chiếu là bằng chứng đối soát, có kiểm chéo |
| Phí hiệu dụng của kênh | Chỉ tính trên đơn không có lỗi tiền | Tránh khuyên đổi kênh chỉ vì một giao dịch trùng |
| Phí VPBank | MerchantQR 0% / 0,3% đến 26/11/2026 (công bố 04/09/2026); sau đó **giả định** 0,5% / 0,7% theo biểu QR Nam A Bank–VNPAY (15/06/2026). NEO Accept: miễn phí, hạn mức 100 triệu/tháng (23/03/2026). POS: **giả định** 0,5–1,8% (biểu SoftPOS Techcombank 01/03/2025) | Không dùng phí sandbox cho VPBank |

**Quy tắc phê duyệt (ép ở server, xem docs/API.md):**
- Cần người duyệt thứ hai khi số tiền > 1.000.000đ hoặc có thay đổi sổ (gồm cả điều chỉnh giảm giá của PARTIAL_PAYMENT).
- Người duyệt phải khác người lập và khác người đã duyệt trước.
- Khi khoản cần cấp 2, chủ cửa hàng chỉ duyệt cấp 2, không lập đề xuất.
- Chỉ người đủ quyền duyệt bước đang chờ mới được từ chối, và phải có lý do.
- Mọi chuyển trạng thái là compare-and-set, nên thao tác đồng thời không vượt qua được maker-checker và không nộp claim hai lần.

**Hạn chế:**
- Đăng nhập là persona giả lập; đối tác là hộp thư giả lập.
- Ngày chốt cố định 02/12/2026.
- Mỗi đơn có một mã nguyên nhân chính.
- Bộ dữ liệu không có nhãn, nên độ chính xác của 22 mã được kiểm bằng logic và bằng chứng, không có đáp án để so.

## 4. Testing

```bash
pip install -r requirements.txt
python -m pytest tests/test_engine.py tests/test_api.py -q
# E2E: chạy server trước, rồi:
pip install playwright && playwright install chromium
python -m pytest tests/e2e -q
```
**Chạy toàn bộ luồng tự động bằng một lệnh**: `./scripts/e2e.sh` (Windows: `.\scripts\e2e.ps1`). Script dựng 3 server với DB mới rồi chạy lần lượt: unit/API → e2e trình duyệt → test tấn công vòng 1 → QA vòng 2 → tổng kết pipeline.

Kết quả: **322 test**: 40 unit/API/nhà cung cấp LLM, 43 Money Map / Dòng tiền / Phí đã trả / Lịch / Hỏi TrueNet / biểu phí (`tests/test_money_map.py`), 121 tấn công vòng 3 (`tests/test_round3_adversarial.py`), 31 tấn công vòng 1, 37 QA vòng 2, 40 Kết nối (`tests/test_connect.py`), 10 e2e. Stress maker-checker (`tests/stress_workflow.py`) cho **0 vi phạm**.

```bash
# Test tấn công (do agent QA độc lập viết; thay đổi dữ liệu nên dùng DB riêng):
TRUENET_DB=/tmp/qa.db TRUENET_LLM=off uvicorn app.main:app --port 8101 &
TRUENET_URL=http://127.0.0.1:8101 python -m pytest tests/test_adversarial.py -q
```

### 4.1 Bốn tình huống trình diễn

**1. Tiền có rủi ro: ORD-00047 (MCH-018)**
- *Bản ghi dùng:* PAY-000045 (`collected_by_carrier`, 436.000đ), SHP-000003 (J&T, `pending`), CTR-0211 (hợp đồng COD của J&T: 150 bps + 11.000đ, SLA 7 ngày làm việc, giờ chốt 17h), JNL-00047 (AR treo 418.460đ).
- *Phương pháp:* đặt đơn 02/09 là ngày lễ, nên ngày gốc là 03/09; cộng 7 ngày làm việc ra hạn 14/09; ân hạn đến 15/09. Không có payout và không có báo có.
- *Kết luận:* **COD_NOT_REMITTED**, số lệch **+418.460đ** (= 436.000 − 17.540, net sau phí hãng), trễ 56 ngày làm việc.
- *Hành động:* carrier_ops yêu cầu hãng gửi bảng kê và nộp tiền. Dưới 1 triệu và không sửa sổ nên cần **1 người duyệt**. Sau khi duyệt, nhân viên vận hành (con người) nộp hồ sơ vào hộp thư hãng giả lập.
- *Vì sao đúng:* đúng Phụ lục A (ngày lễ, giờ chốt, ân hạn) và đúng quy định "COD claims pursue the net after the carrier fee".

**2. Tiền của khách: ORD-00373 (MCH-011)**
- *Bản ghi dùng:* PAY-000368 và PAY-000369, hai lần thành công 931.000đ cách nhau 3 phút, cùng mã cổng WEB00000297; STL-00203 quyết toán cả hai (4 dòng); BNK-000512 báo có 1.845.614đ; sổ chỉ ghi một lần.
- *Kết luận:* **DUPLICATE_CAPTURE**, số lệch **−922.807đ**. Cửa hàng đang giữ tiền của khách, nên xếp P0, đầu hàng đợi.
- *Hành động:* hoàn hoặc void một giao dịch. Vì có thay đổi sổ, cần **2 người duyệt**: vận hành lập, kế toán trưởng duyệt cấp 1, chủ cửa hàng duyệt cấp 2. Máy chủ chặn tự duyệt và chặn chủ duyệt cấp 1. Kế toán ghi nhận "đã thực hiện ngoài hệ thống"; TrueNet không tự hoàn tiền.

**3. Không mất, không đòi: ORD-02186 (MCH-018)**
- *Bản ghi dùng:* đơn COD GHTK đặt thứ Bảy 21/11 lúc 18:58; PAY-002183 `collected_by_carrier`; SHP-000136 `pending`.
- *Phương pháp:* thứ Bảy và sau 17h, nên ngày gốc là thứ Hai 23/11; cộng 7 ngày làm việc ra **hạn 02/12**; chỉ coi là quá hạn sau 03/12.
- *Kết luận:* **IN_TRANSIT**, số lệch 0. **Không có đề xuất, không cần duyệt, không gửi claim, không ghi thất thoát.** Đặt mốc kiểm tra lại sau 03/12.

**4. Tình huống tự chọn: doanh thu thật ≠ tiền vào tài khoản (MCH-018)**
- *Bản ghi dùng:* BNK-000865, **80.000.000đ "BO SUNG VON LUU DONG"**.
- *Phương pháp:* phân loại mọi dòng sao kê không nối được với payout: lãi tiền gửi, phí tài khoản, **góp vốn (tín hiệu AML)**, chargeback, chuyển khoản chưa gắn đơn.
- *Kết luận:* doanh thu đã xác minh là **10.193.952đ (46 đơn)**. Nếu cộng nhầm khoản góp vốn, con số sẽ bị thổi phồng gần 9 lần.
- *Hành động:* RM VPBank **không xem được** hộ chiếu doanh thu cho đến khi **chủ cửa hàng đồng ý** (có tên, mục đích, thời điểm). Mỗi lần ngân hàng xem đều ghi nhật ký. Thu hồi đồng ý thì bị khóa lại ngay.

### 4.2 Hai góc nhìn cửa hàng
| | MCH-018 Organic Góc Bếp | MCH-011 Denim Dust Studio |
|---|---|---|
| Đang thiếu | 1.853.890đ (7 khoản) | 1.838.585đ (3 khoản) |
| Tiền của khách phải trả lại | 0đ | 1.720.047đ (trùng tiền + đơn hủy chưa hoàn) |
| Đang về, không làm gì | 6 khoản · 1.511.869đ | 5 khoản · 3.614.346đ |
| Khớp hoàn toàn (trên đơn đã đến hạn) | 84,9% | 85,2% |
| Kênh: quyết định dựa trên bằng chứng | COD: **nên đổi** (2 đơn quá hạn chưa nộp, 1.161.970đ) sang trả trước bằng QR động. MoMo/ZaloPay ≥ 1%: **nên đổi** sang VietQR (0 bps theo hợp đồng hiện có). Thẻ, VietQR, VNPAY, chuyển khoản, tiền mặt: **giữ** | COD: **nên đổi** (1 đơn quá hạn, 1.723.585đ). MoMo/ZaloPay: **nên đổi** sang VietQR trên trang thanh toán web. Shopee/TikTok: **giữ**, chỉ đối soát khấu trừ. Thẻ, VNPAY, VietQR, chuyển khoản: **giữ** |
| Phương án VPBank (so sánh có số VND) | COD → MerchantQR: chi phí trên doanh số kỳ 211.761đ so với 11.870đ (**theo giả định** 0,5%). Thẻ tại quầy → POS/SmartPOS; thẻ web → EcomPay. Mỗi dòng ghi rõ điều kiện để VPBank tốt hơn và có link nguồn (docs/SOURCES.md) | Sàn: không có dịch vụ VPBank thay thế. Thẻ, ví web → EcomPay (giả định 0,8%/2,5%). VietQR → MerchantQR xếp #2: tiền về nhanh hơn nhưng phí giả định cao hơn mức 0 bps hiện tại |

### 4.2b Mỗi đồng có địa chỉ của hai cửa hàng (Money Map, đã kiểm tổng 0đ)

**Từ đơn hàng**

| | MCH-018 | MCH-011 |
|---|---:|---:|
| Khách đã trả | 13.792.000đ | 55.494.000đ |
| − Phí, hoa hồng, khấu trừ đúng hợp đồng | 253.601đ | 3.304.897đ |
| = Đáng nhận theo hợp đồng | 13.538.399đ | 52.189.103đ |
| − Đang về, còn trong hạn (không làm gì) | 1.511.869đ (6) | 3.614.346đ (5) |
| − Còn thiếu, cần đòi | 1.590.890đ (6) | 1.838.585đ (3) |
| + Tiền của khách đang nằm ở cửa hàng | 0đ | 1.720.047đ (2, gồm ORD-00373) |
| = Đã về, quy về từng đơn | 10.435.640đ | 48.456.219đ |
| Ngoài cầu: sổ ghi đã thu nhưng không có giao dịch | 263.000đ (ORD-00085) | 0đ |

**Đến tài khoản ngân hàng**

| | MCH-018 | MCH-011 |
|---|---:|---:|
| Đã về, quy về từng đơn | 10.435.640đ | 48.456.219đ |
| − Tiền mặt ở két | 1.442.000đ | 0đ |
| + Khoản trừ trên payout không gắn đơn | 0đ | −1.800.000đ |
| = Tiền bán hàng vào tài khoản | 8.993.640đ | 46.656.219đ |
| + Không phải doanh thu | góp vốn 80.000.000đ, lãi 235.000đ, phí TK −88.000đ | lãi 380.000đ, phí TK −55.000đ |
| = Tổng sao kê | 89.140.640đ (47 dòng) | 46.981.219đ (52 dòng) |

Hai số "đang thiếu" khớp với bảng 4.2:
- MCH-018: 1.590.890 + 263.000 = 1.853.890đ.
- MCH-011: 1.838.585đ.

Riêng MCH-018, góp vốn 80 triệu lớn gần gấp 9 lần tiền bán hàng vào tài khoản. Money Map cho thấy điều này ngay từ màn hình đầu, không cần đợi tới hộ chiếu doanh thu.

### 4.3 Edge case đã có test
| Edge case | Test |
|---|---|
| Ngày lễ 02/09, cuối tuần, sau giờ chốt | `test_calendar_holiday_and_weekend`, `test_02186_dates` |
| `partial`, `held`, tuyến thẻ không xác định có net/ngày để trống | `test_practice_set_50_of_50` |
| Tiền đang về không bao giờ là lỗ; ca chỉ sai sổ có số lệch 0 | `test_money_in_transit_never_a_loss`, `test_accounting_only_cases_have_zero_exposure` |
| Cô lập tenant (cửa hàng khác, RM xem đơn) | `test_tenant_isolation`, `test_isolation_in_ui` |
| Maker-checker: tự duyệt, sai cấp, sai đội, trùng người | `test_maker_checker_single_approver_claim`, `test_two_approvers_for_refund` |
| Chargeback cần bước VPBank | `test_chargeback_needs_bank_step` |
| Từ chối phải có lý do | `test_reject_requires_reason` |
| AI bịa số hoặc mã, bị injection, tự nhận đã thực thi, lộ PII, API lỗi | `test_verifier_blocks_bad_llm_outputs`, `test_injection_flagged` |
| Không có endpoint thực thi tiền hay sổ | `test_agent_has_no_write_path` |
| Money Map cân 0đ ở 40/40 cửa hàng; dòng điều chỉnh không gắn đơn không rơi vào đơn nào | `test_money_map_ties_to_zero_for_every_merchant`, `test_adjustment_lines_not_attached_to_order_with_missing_txn_id` |
| ORD-02186 trong Lịch tiền về là "đang về", không nằm trong danh sách trễ | `test_cash_calendar_02186_is_waiting_not_lost` |
| RM chỉ thấy Money Map khi có đồng ý, thu hồi là mất ngay | `test_rm_sees_money_map_only_with_consent` |
| Hỏi TrueNet: bịa số, mã đơn lạ, đơn của cửa hàng khác, gọi tiền đang về là mất, "đã gửi khiếu nại", SĐT, trả lời rỗng đều bị chặn; yêu cầu hoàn tiền giùm thì chỉ hướng dẫn lập đề xuất | `test_ask_verifier_blocks_bad_llm_answers`, `test_ask_narrator_intents_are_verified` |
| Hỏi TrueNet: cửa hàng khác hoặc RM gọi thì 403; câu hỏi injection bị gắn cờ; bảng sự thật không chứa tên người mua | `test_ask_api_tenant_and_roles`, `test_ask_injection_question_flagged_and_still_safe`, `test_ask_good_llm_answer_passes_and_prompt_is_scoped` |
| AI ghi sai ngày (kể cả ngày có thật nhưng của đơn khác) | `test_ask_verifier_blocks_wrong_dates`, `test_case_verifier_blocks_wrong_dates_and_narrator_always_passes` |
| Bảng Dòng tiền khớp tổng 40 cửa hàng; RM không bao giờ thấy từng giao dịch; phiếu AI ghi đúng cái đã gửi | `tests/test_money_map.py` |
| Thẻ số liệu của Hỏi TrueNet lấy từ engine: AI trả gì cũng không đổi được thẻ, không lộ đơn cửa hàng khác, tổng khớp engine | `test_r3_blocks_only_own_orders_and_do_not_change_with_llm`, `test_r3_blocks_match_engine_totals`, `test_r3_blocks_refuse_other_store_and_execution` |
| Điểm gãy biểu phí: phí vượt lẻ không che được điểm gãy; nhiễu làm tròn không gây báo giả; 1 quan sát chưa đủ kết luận | `test_change_point_algorithm`, `test_fee_changes_match_contract_for_all_merchants` |
| Đồng ý: cấp, xem, thu hồi | `test_consent_gates_passport`, `test_passport_requires_consent` |
| PII người mua không xuất hiện trong API | `test_no_buyer_pii_in_responses` |

## 5. Đánh giá độc lập bằng agent (xem docs/EVALUATION.md)
| Agent | Phạm vi | Kết quả |
|---|---|---|
| Kiểm chứng số liệu | Viết lại Phụ lục A từ đầu, **không đọc code engine**, so trên 2.400 đơn | Net và ngày payout khớp 2.400/2.400; 21 mã ngoại lệ và IN_TRANSIT khớp 100%; dấu số lệch đúng ở mọi dòng |
| Kiểm toán theo đề | Ma trận truy vết 51 yêu cầu, kiểm tay 6 đơn | Lõi MVP đạt; đã sửa: hợp đồng COD theo đúng hãng (CTR-0211), phí hiệu dụng theo hợp đồng khi chưa có mẫu, match rate trên đơn đã đến hạn, so sánh VPBank có số VND kèm nguồn, audit gắn mã bản ghi, khớp chuyển khoản không phụ thuộc thứ tự dòng, ý kiến thứ hai của AI |
| QA tấn công, vòng 1 | 15 phát hiện, gồm 1 critical và 4 high (race condition, RM dựng lại doanh thu khi chưa đồng ý, lỗ hổng verifier) | **Đã sửa cả 15**; 31 test tấn công đều đạt |
| QA tấn công, vòng 2 | Kiểm lại vòng 1, khoảng 14.400 yêu cầu đồng thời, fuzz verifier; 9 phát hiện mới | **Đã sửa cả 9**; 37 test đều đạt; stress 0 vi phạm. Chi tiết và rủi ro còn lại: docs/EVALUATION.md |
| Kiểm số Money Map (21/12) | Tính lại Money Map của MCH-018, MCH-011 và phép kiểm tổng sao kê của 40 cửa hàng từ CSV, **không đọc code** | Mọi con số khớp; 40/40 cân 0đ; dò biểu phí 24/24 khớp hợp đồng. Góp ý nhãn đã sửa: tách "đối tác còn nợ" với "khách trả thiếu"; số phải hoàn cho khách lấy số khách đã trả (MCH-011: 1.854.000đ) thay vì net sau phí |
| QA tấn công, vòng 3 (21/12) | Hỏi TrueNet, Money Map, lịch, dò biểu phí: 101 test | Không có lỗi critical, không rò dữ liệu giữa cửa hàng, không XSS. **Đã sửa 40 phát hiện**, gồm:<br>• tuyên bố đã thực thi kiểu "Tiền đã được chuyển lại cho khách", "Refund completed";<br>• SĐT, số tài khoản, email trong câu hỏi bị che trước khi gửi AI và lưu nhật ký;<br>• số tiền viết "₫", "2tr5", "củ", số không có đơn vị;<br>• mã đơn hay cửa hàng viết lệch ("ord 00373", gạch nối Unicode, tên thương mại của cửa hàng khác);<br>• RM có đồng ý vẫn thấy mã đơn, nay chỉ còn số tổng;<br>• trường LLM chưa kiểm bị trả về, câu trả lời quá dài;<br>• bộ dò biểu phí báo nhầm khi hai mức phí xen kẽ.<br>Kết quả: `tests/test_round3_adversarial.py` 101/101 |
| Giám khảo giả lập (21/12) | Chấm theo Part C, chạy giao diện ở desktop và di động 390px | Đã sửa: câu tóm tắt một dòng trên Money Map; hero và Money Map cùng cách đếm; lịch ghi "đến hạn, đang trong ân hạn"; tên kênh tiếng Việt; header không dính trên di động; ghi rõ khi trả lời tất định (không dùng AI); VPBank #1 dựa trên giả định thì ghi "CHỈ KHI phí giả định đúng" |

**Đo với AI thật (Gemini, bản phục vụ thực tế `gemini-3.5-flash-lite`, 23/12/2026):** 25/27 lượt hỏi, giải thích, soạn hồ sơ và ý kiến thứ hai đạt; 1 bị chặn, 1 bất đồng được chuyển người xem. Khi để AI tự phân loại 14 đơn, AI đúng 10 và sai 4: vì vậy engine quyết định, AI chỉ giải thích. Chi tiết ở docs/PROMPTS.md mục 11, chạy lại bằng `scripts/eval_ai.py`.

## 6. Kết quả toàn bộ 2.400 đơn
- 367 ngoại lệ; 219 khoản đang về đúng hạn (không phải ngoại lệ).
- Cửa hàng đang thiếu 62.569.719đ; đang giữ 17.436.254đ tiền của khách.
- Đủ 22 mã nguyên nhân. Chi tiết theo mã: `GET /api/runs/latest` hoặc màn hình Quản trị.

## Tài liệu nộp bài

- `docs/submission/TrueNet_Project_Overview.pptx`: Project Overview (10 slide, có CapEx/OpEx/ROI 3 kịch bản)
- `docs/submission/TrueNet_BRD.docx` (kèm bản PDF): Business Requirements Document

**Tài nguyên bên ngoài trong giao diện:** phông Manrope (SIL Open Font License 1.1). Ảnh màn đăng nhập "Shops in Old Quarter Hanoi" của Arabsalam, [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/), Wikimedia Commons. Hình cửa hàng, chứng từ và biểu tượng kênh do nhóm tự vẽ bằng SVG, không dùng logo của bên thứ ba.
