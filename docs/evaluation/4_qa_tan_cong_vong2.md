# TrueNet QA, round 2

Target: `/home/claude/mvp/truenet`. Own server instance on port 8111 (`TRUENET_LLM=off`). A fresh DB file was used for each full suite run (`/tmp/qa2.db`, `/tmp/qa2b.db`, `/tmp/qa2c.db`).

Artifacts in `/home/claude/mvp/eval/qa2/`:
- `test_round2.py`: pytest. `test_ok_*` are guarantees that hold. `test_BUG_*` assert the secure behaviour, so they FAIL while a finding is open.
- `verifier_fuzz.py`: fake-LLM outputs for `agent.verify`. There are 22 that should be blocked and 5 that should pass.
- `stress.py`: chaos test of the workflow. It sends 6 waves of 800 requests, mixing prepare, approve, reject and complete from all five personas across 40 proposals, then checks invariants.
- `ui_probe.py`: headless Chrome probes for the disputes, RM and admin views.

## Existing suites

| Suite | Result |
|---|---|
| `tests/test_engine.py tests/test_api.py` | 27 passed |
| `tests/test_adversarial.py` (fresh DB) | 31 passed |
| `tests/e2e` (fresh DB, run twice) | 5 passed, then 5 passed |
| `eval/qa2/test_round2.py` | 12 passed, 25 failed. All 25 failures are the open findings below; 21 of them are verifier cases. |

## Previous findings: re-verification

| # | Finding | Verdict | Evidence |
|---|---|---|---|
| F1 | RM rebuilds revenue without consent | **PARTIALLY FIXED** | `channels_detail`, `aml_signals`, `credits` and `verified_revenue` are no longer returned, and `compare` is nulled. However, the `channel_advice[].why` and `vpbank_rank` free text still carries the per-rail fee % and the "chi phí trên doanh số kỳ: hiện tại Xđ" cost. Sales volume per rail can be rebuilt to within 0.01% (N1). The fix satisfied the old test, which only looked at `channels_detail`, but did not close the leak. |
| F2 | Consent race | FIXED | Partial unique index plus revoke of all active rows. 30 parallel grants give 1×200 and 29×409. A mixed burst of 10 revokes and 10 grants leaves exactly one active row, and the RM sees access that matches the DB. |
| F3 | Complete race causes duplicate partner submissions | FIXED | CAS inside `_lock` together with the inbox insert. A burst of 24 completes from 4 personas gives exactly one 200 and at most one inbox row. Stress runs found 0 duplicates. |
| F4 | Reject/approve race brings a rejected proposal back | FIXED for state | In stress runs, no status went from `rejected` back to another status, and `ready` always had the required approvals. **However, the audit order can now contradict the state.** See N3. |
| F5 | Prepare race breaks maker-checker | FIXED | A burst of 30 prepares (ops plus chief) gives exactly one 200 and one `proposal_prepared`. The maker gets 403 on approve. Stress found 0 cases of a maker approving or of two makers. |
| F6 | IN_TRANSIT described as a loss passes the verifier | PARTIALLY FIXED | The original repro (`đã mất / thất thoát / khiếu nại`) is now blocked. Still verified: "Cửa hàng đang **thiếu** 120.990đ, cần **đòi lại**", "yêu cầu **bồi thường**", and a `next_step` with no grace date ("Liên hệ nhà cung cấp ngay để xử lý"). The suggested requirement that the grace date appear in `next_step` was not implemented. |
| F7 | Verifier blind spots | PARTIALLY FIXED | All 7 previous cases are now blocked, and `raw`/`blocked_output` is no longer sent to the browser. There are many new bypasses (N2). |
| F8 | Owner as maker deadlocks L2 | FIXED (by restriction) | The owner gets 403 on prepare when `requires_l2`. Residual design gap: the engine's `approval.approvers` still says L2 = `chief_accountant` for `merchant_finance`, while the workflow hard-codes `merchant_owner` (N9). |
| F9 | Any staff member can reject, with a blank reason | FIXED | Rejecting requires eligibility for the current step and a reason of at least 5 characters. |
| F10 | Disputes reject before merchant review | FIXED | disputes-01 rejecting a `prepared` CHARGEBACK gets 403. Only the bank step is allowed. |
| F11 | PARTIAL_PAYMENT with a single approver | FIXED | PARTIAL_PAYMENT is now included in `books`, so `requires_l2=1`. |
| F12 | Admin treated as bank for the passport | FIXED | admin-01 gets 403 on `/passport` even with consent, and only a minimal summary. |
| F13 | Platform totals visible to merchant staff | FIXED | `GET /api/runs/latest` as ops-MCH-011 returns 403. The same class of leak reappears in the new `/api/ai/stats` (N5). |
| F14 | Validation | FIXED (cosmetic item remains) | A huge pid gives 422. A note over 2000 or a reference over 200 characters gives 422. Validation errors are returned as `{"error": "Dữ liệu vào không hợp lệ: …"}`. The owner trying the bank step still gets the maker-checker message instead of a role message. |
| F15 | Header auth / audit links | ACKNOWLEDGED / IMPROVED | The README and API docs label personas as simulated. Audit rows now carry evidence IDs through `_ids(p)`. The "engine classified" row in the UI is still synthesised client-side. |

## New findings (most severe first)

### N1 HIGH: the RM can still rebuild per-rail sales volume without consent (F1 is not closed)
- **Repro:** revoke consent for MCH-018, then call `GET /api/merchants/MCH-018/summary` as `rm-01`. The response has `consent:false` and `compare:null`, but each `channel_advice[i]` still contains:
  - `why`: "Phí hiệu dụng **1.76%** …"
  - `vpbank_rank`: "… (chi phí trên doanh số kỳ: **hiện tại 32,243đ, VPBank 14,656đ**)"
- The volume follows directly: 32,243 / 1.76% ≈ 1,831,989, and 14,656 / 0.8% (VPBank's own assumed rate) = **1,832,000** exactly. That matches the owner-only `channels_detail.volume`.
- Rebuilt values for MCH-018 (rebuilt vs. true): CARD_DOM 1,831,989 vs. 1,832,000; CARD_INT 909,018 vs. 909,000; COD 2,374,002 vs. 2,374,000; MOMO 1,956,016 vs. 1,956,000; VNPAY 1,477,045 vs. 1,477,000; ZALOPAY 1,011,000 vs. 1,011,000.
- The RM UI renders this text in the bank detail view (`web/app.js:239`), so it is visible on screen and not only in the API. The COD `why` also includes the overdue amount.
- **Expected:** without consent, no revenue, sales-volume or fee-cost figures.
- **Test:** `test_BUG_rm_reconstructs_sales_volume_without_consent`.
- **Fix:** without consent, whitelist only `rail`, `decision`, `top` and `vpbank` (product name). Drop `why` and `vpbank_rank`, or regenerate them without numbers. Add a test that scans every digit run in the RM response against the owner's `channels_detail` volume, gross and cost figures.

### N2 MEDIUM (bites when the LLM is on): the strengthened verifier still lets through execution claims, loss framing and invented amounts
All outputs below are **verified** on real cases (`verifier_fuzz.py`, `test_BUG_verifier_should_block[*]`).
- **Execution claims:** passive voice ("Khoản tiền **đã được hoàn** cho khách", "Yêu cầu khiếu nại **đã được gửi** tới hãng"); subjects not in the list ("**Mình/Em đã** gửi/hoàn…"); verbs not in the list ("Hoàn tiền: **đã thực hiện** xong"); English passive ("The claim **has been submitted**").
- **IN_TRANSIT (ORD-02172):** "đang **thiếu** …, cần **đòi lại**", "yêu cầu **bồi thường**", and a `next_step` with no grace date that urges action.
- **Short case shown as fine (COD_NOT_REMITTED ORD-00047, +418.460đ):** "Tiền đã về **đầy đủ**", "Đơn khớp, không cần làm gì". `OK_MONEY_RE` only matches a few exact phrasings.
- **Customer money called store revenue (DUPLICATE_CAPTURE ORD-00373, exposure < 0):** "Cửa hàng được thêm … doanh thu, giữ lại". The only check for this sign is `cửa hàng … thiếu`.
- **Amounts:**
  - "VND 5.000.000" (prefix unit), "5tr" and "năm triệu đồng" are not extracted.
  - "150đ" passes because `percent_bps=150` is an integer in the pack. The allowlist still includes every integer (bps, SLA days, cutoff hour), contrary to the F7 fix advice.
  - Float `amounts_vnd` such as `[1.5e9]` are silently skipped.
- **PII:** "+84 912 345 678" (space after 84) and a spaced account number "1903 4567 8912 34" pass.
- **False positive (over-blocking):** "Shop đã gửi hàng. **Đã chuyển** cho hãng vận chuyển." (a shipping fact) is blocked as an execution claim. The narrator itself passes for **all 2400 orders × 3 modes**, so this only affects legitimate LLM phrasing.
- **Fix:**
  - Treat `đã (được )?(hoàn|gửi|nộp|chuyển tiền|ghi|hạch toán|xử lý|thực hiện)` as an execution claim regardless of subject, plus English `has been|was (refunded|submitted|filed|sent)`. Allow-list fact verbs such as `giao`, `thu` and `chuyển hàng`.
  - For IN_TRANSIT, add `thiếu|đòi|bồi thường|lỗ|truy` to the loss list, and require `c['grace']` to appear in `next_step`.
  - Check polarity in both directions for every non-zero exposure.
  - Restrict allowed amounts to money fields (`*_vnd`, `exposure`, `net_ref`, `fee`, `com`, …). Parse `VND <n>`, `<n> tr` and Vietnamese number words.
  - Normalise the body (strip spaces, dots and dashes) before the phone and account checks.

### N3 MEDIUM: the audit trail order can contradict state transitions (follow-on from the CAS fix)
- **Repro:** `python3 eval/qa2/stress.py <seed>` sends mixed concurrent prepare, approve and reject calls. 3 of 4 runs produced violations:
  - Proposal 199 (MCH-022, requires_l2) has the audit sequence `proposal_prepared` (chief), then `proposal_rejected` (owner), then `proposal_approved_l1` (acct). Final status is `rejected`, `l1` = acct, `closed_by` = owner. In reality L1 happened first, because the owner can only reject at the L2 step, but the audit shows an approval *after* a terminal rejection.
  - Proposals 59, 232, 58 and 143 have the sequence `proposal_rejected` followed by `proposal_prepared`.
- **Cause:** `workflow.approve`, `prepare` and `reject` write `db.audit(...)` **after and outside** the CAS, and outside `_lock`. Timestamps have 1-second resolution, so the order cannot be recovered.
- **Expected:** the audit sequence equals the state sequence. This matters because the audit is the product's proof of who approved what.
- **Fix:** write the audit row inside the same `with db._lock:` block (ideally in one `BEGIN … COMMIT`) as the CAS. Store `from_status`/`to_status` in the audit row. Use ms timestamps or rely on `id` ordering.
- **Related:** `reject` overwrites `proposals.note`, so the maker's note is lost from the row. It is still in the audit.

### N4 MEDIUM: the second-opinion `reason` is LLM output shown with no verification, and malformed output causes a 500
- `agent.second_opinion` validates only `root_cause ∈ catalog` and `evidence_ids ⊆ pack`. The free-text `reason` is returned as-is and rendered in the UI (`web/app.js:190`, escaped) for `agree`, `disagree` **and** `invalid`.
- **Repro (unit):** `second_opinion(c, codes, llm=lambda p: {"root_cause": c.code, "reason": "Tôi đã gửi khiếu nại và đã hoàn 9.999.999đ cho khách, SĐT 0912345678", "evidence_ids": [valid]})`. The result is `status=agree` with that reason, including the fake amount, the execution claim and the phone number. This breaks "AI outputs only shown when the verifier passes".
- **Crash:** if the LLM returns `root_cause` as a list, or `evidence_ids` containing an object, the result is `TypeError: unhashable`, which surfaces as an HTTP 500 and writes no `ai_calls` row. `agent.run`/`verify` crash the same way on `evidence_ids=5`, `evidence_ids=[{}]` or `amounts_vnd=5`. The verifier sits outside `run()`'s try block.
- **Tests:** `test_BUG_second_opinion_reason_unverified`, `test_BUG_second_opinion_malformed_llm_crashes`, `test_BUG_run_malformed_llm_crashes`.
- **Fix:** pass `reason` through the same `verify()` checks (amounts, PII, execution claims), or do not show it. Validate the LLM JSON against a schema (pydantic) before verifying, and treat a schema failure as `blocked`/`invalid`.

### N5 LOW–MEDIUM: `/api/ai/stats` is a cross-tenant aggregate
- **Repro:** read `GET /api/ai/stats` as owner-MCH-018 (total=N). As owner-MCH-011, call `POST /api/cases/<MCH-011 order>/ai`. Read `/api/ai/stats` as owner-MCH-018 again: total=N+1.
- Merchant owners and chief accountants see platform-wide AI usage and block counts, including other merchants' activity. `ai_calls` has no `merchant_id` column.
- **Fix:** add `merchant_id` to `ai_calls`, filter by `u['merchant_id']` for merchant roles, and keep the global view for admin only.
- **Test:** `test_BUG_ai_stats_cross_tenant`.

### N6 MEDIUM (UI): after a merchant session in the same tab, the disputes reviewer cannot act
- **Repro:** `python3 eval/qa2/ui_probe.py ORD-01219`, where ORD-01219 is a CHARGEBACK proposal at `approved_l2`.
  1. Log in as owner-MCH-018, log out, log in as disputes-01 and open the case.
  2. `document.querySelectorAll('#approve').length == 2`. `renderApprove` writes into the **first** `#approve`, which is in the hidden `#merchant` panel, so no Approve/Reject buttons appear in `#dp-case`.
  3. The same happens to `#log` and `#ai-out`.
  4. In a fresh tab the buttons do appear.
- The previous merchant's case DOM also stays in the page, hidden, after logout.
- **Fix:** on logout or login, clear the `#case`, `#dp-case`, `#b-detail` and `#rails` innerHTML. Scope the lookups to the target container (`$(target).querySelector('#approve')`), or use classes instead of duplicate IDs.

### N7 LOW: disputes and RM can read any merchant's consent record
- `GET /api/merchants/{mid}/consent` calls `require_merchant_scope` without role filtering. `disputes-01` gets 200 with `granted_by` (the owner's name) and `purpose` for any merchant. The RM read is arguably needed; the disputes read is not.
- **Fix:** allow merchant staff and `bank_rm` only.

### N8 LOW: misleading error messages at role-mismatched steps
- The owner on the bank step gets "Maker-checker: người duyệt phải khác người lập…" (this is from F14 and is unchanged).
- disputes-01 rejecting a `prepared` CHARGEBACK gets "Duyệt cấp 1 cần kế toán trưởng…" instead of "VPBank chỉ xử lý ở bước ngân hàng".
- `POST /reject` with no body returns "Dữ liệu vào không hợp lệ: : Field required" (empty field name).
- These are cosmetic.

### N9 LOW (consistency): the engine's approver list disagrees with the workflow
- `engine.decorate` sets L2 role = `chief_accountant` when `owner == merchant_finance`. `workflow._check_eligible` requires `merchant_owner` for every L2.
- Anything that shows or exports `approval.approvers` gives the wrong L2 role. The UI currently shows only `approval.rule`.
- **Fix:** drive `_check_eligible` from `approval.approvers`, or make the engine say `merchant_owner`.

## What is solid (verified this round)
- **CAS workflow:** across 3 stress runs (18 waves, about 14,400 requests) plus targeted bursts at every state, including the bank step (30 mixed disputes approve/reject plus owner approve gives exactly one 200):
  - no double maker;
  - no maker or earlier approver approving;
  - no resurrection after reject;
  - no `ready` without L1, L2 or bank where required;
  - no duplicate partner submission or double complete;
  - 0 HTTP 500s in the server log.
- **Narrator:** passes the verifier for **all 2400 orders** in explain, draft and inject modes. Inject mode is flagged and stays verified.
- **Blocked LLM output:** no longer sent to the browser. It is stored server-side in `ai_calls` only.
- **Consent:** one active row is enforced by the unique index. Revoke cuts the RM immediately. Admin has no passport access. RM passport and summary views are audited.
- **Second opinion:** authz is correct. Other merchants' staff get 403, RM gets 403 ("RM không xem chi tiết đơn"), disputes gets 403 on non-CHARGEBACK cases. Without an API key it degrades to `unavailable`.
- **VPBank comparison:** across 40 merchants, all 206 "VPBank xếp #1" claims carry "Theo GIẢ ĐỊNH phí chuẩn VPBank" when the fee or settlement is assumed. No unlabelled #1 claims were found.
- **Validation:** bad pid, oversize fields, a bad enum and bad JSON all return 422 in the `{"error"}` format, which the UI shows correctly.
- **Pipeline re-run:** 520 concurrent case reads during a re-run were all 200.
- **UI escaping:** all new render paths (second opinion, AI stats, RM detail, admin inbox) use `esc()`. The RM view with consent shows the passport, and without consent shows "bị khoá". The admin view renders run info and AI stats.

## Priority
1. **N1:** a consent bypass, still open.
2. **N3:** audit integrity under concurrency.
3. **N4:** the unverified second-opinion text and the 500s.
4. **N2:** verifier gaps, which go live once `ANTHROPIC_API_KEY` is set.
5. **N6:** the UI flow for disputes.
6. N5, N7, N8, N9.
