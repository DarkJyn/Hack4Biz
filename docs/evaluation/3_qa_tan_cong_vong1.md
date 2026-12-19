# TrueNet adversarial QA report

Target: `/home/claude/mvp/truenet` (FastAPI + vanilla JS), server instance `TRUENET_DB=/tmp/qa.db TRUENET_LLM=off uvicorn app.main:app --port 8101`.
Tests: `/home/claude/mvp/eval/qa/test_adversarial.py` (`test_ok_*` = guarantees that hold, `test_BUG_*` = findings, written to assert the secure behaviour so they FAIL until fixed). PII scanner: `/home/claude/mvp/eval/qa/pii_scan.py`.

## Summary

| Suite | Result |
|---|---|
| `tests/test_engine.py tests/test_api.py` | 26 passed |
| `tests/e2e` (Chrome, port 8101, fresh DB) | 5 passed (and 5 passed again on re-run, so it is idempotent) |
| `eval/qa/test_adversarial.py` | 10 `ok` tests pass. 21 `BUG` tests fail as expected (15 findings, F14 has 7 cases). |

The sequential guarantees are well built: auth, tenant isolation, the maker-checker order, L2 rules, the chargeback bank step, IN_TRANSIT handling, PII masking and UI escaping all hold. The serious gaps are:
- **Consent can be bypassed.** The RM summary leaks enough to rebuild the "verified revenue" figure without consent.
- **The workflow has race conditions.** Its state changes are read-check-write with no conditional update. Under concurrency this gives duplicate partner submissions, rejected proposals coming back as `ready`, and a maker who also approves.

---

## Findings (most severe first)

### F1 CRITICAL: the RM can rebuild verified revenue without merchant consent
- **Endpoint:** `GET /api/merchants/{mid}/summary` as `rm-01` (scope `aggregate`).
- **Repro:** make sure MCH-018 has no consent. `GET /api/merchants/MCH-018/passport` as rm-01 returns 403 (correct). `GET /api/merchants/MCH-018/summary` as rm-01 returns `channels_detail[]` with `gross` and `deductions` per rail. Σ(gross − deductions) = **10,193,952**, exactly the passport's `verified_revenue.verified_net`. (For MCH-011 the result is 44.68M against 45.28M.) The response also includes `aml_signals` (owner capital amounts, which equal `excluded_capital`), `ageing`, `by_code`, `open_short` and `hero`.
- **Expected:** without consent the bank sees only portfolio-level indicators (exceptions, match rate, P0 count), never revenue figures.
- **Actual:** the code only `pop`s `verified_revenue` and replaces `credits`. Every other revenue field passes through.
- **Fix:** for `scope == 'aggregate'`, return a whitelist (`merchant_id, trade_name, business_type, industry, exceptions, match_rate, hero.short_n, p0`, …) and not the full merchant blob. Add a test that compares every number in the RM response with the passport.

### F2 HIGH: consent race means a revoke does not cut off the bank
- **Endpoint:** `POST /api/merchants/{mid}/consent` (check-then-insert, no unique constraint).
- **Repro:** send 30 parallel `POST /api/merchants/MCH-004/consent {"purpose":"Ứng trước tiền sàn"}` as owner-MCH-004. Two return 200 and two active rows are written. Then `DELETE /api/merchants/MCH-004/consent` once, which returns 200 and shows "revoked" in the UI. `GET /api/merchants/MCH-004/passport` as rm-01 still returns **200**.
- **Expected:** at most one active consent, and a revoke immediately ends bank access.
- **Fix:** add a partial unique index `CREATE UNIQUE INDEX ux_consent_active ON consents(merchant_id) WHERE revoked_at IS NULL` and handle the IntegrityError as 409. Revoke should use `UPDATE … WHERE merchant_id=? AND revoked_at IS NULL` (all rows).

### F3 HIGH: parallel "complete" submits the same claim to the partner up to 12 times
- **Endpoint:** `POST /api/proposals/{pid}/complete`.
- **Repro:** take a claim proposal to `ready` (prepare by ops, approve by chief), then fire 12 parallel `complete` calls as ops. Observed: all 12 return 200, and `GET /api/partner-inbox` holds **12 submissions** for one proposal, with 12 `submitted_by_human` audit rows.
- **Expected:** exactly one submission. Duplicate claims and chargeback responses to a carrier, payment provider or bank are real-world harm.
- **Fix:** do the transition atomically: `UPDATE proposals SET status=? … WHERE id=? AND status='ready'`, check `rowcount==1` before inserting into partner_inbox, and do both in one transaction. Optionally add a unique `partner_inbox(proposal_id)`.

### F4 HIGH: a reject/approve race brings a rejected proposal back as `ready`
- **Endpoint:** `/reject` and `/approve` at the same time.
- **Repro:** take an L2 proposal to `approved_l1` (ops prepares, chief L1). In parallel, send `POST /reject {"reason":"sai"}` as chief and `POST /approve` as owner. In 2 of 12 trials (proposals 7 and 17, and 309 in the test run) the audit shows `proposal_rejected` and then `proposal_approved_l2`, final status **`ready`**, with `closed_by` still set to the rejecter. Anyone can then execute it.
- **Expected:** a rejection is terminal.
- **Fix:** use the same pattern for every transition: `UPDATE … WHERE id=? AND status=<expected>` and treat rowcount 0 as 409. `approve()` also re-reads `p` only after the write, so it must use the conditional update and not the stale snapshot from `_prop_for`.

### F5 HIGH: a prepare race breaks maker-checker (the recorded maker approves their own proposal)
- **Endpoint:** `POST /api/proposals/{pid}/prepare` in parallel.
- **Repro:** send 10× `prepare` as ops and 10× as chief on the same `suggested` proposal at once. 2–4 return 200. The audit shows **both** chief and ops as `proposal_prepared`, and the `maker` column keeps only the last writer. The other person then `approve`s L1 successfully. Example: proposal 221, where the audit has ops-MCH-018 preparing and ops-MCH-018 approving L1. It reproduces on 3 of 3 runs.
- **Expected:** one maker, who can never approve.
- **Fix:** use a conditional update (`WHERE status='suggested'`). `_people()` should also be derived from the audit (all makers and approvers), not from overwritable columns.

### F6 HIGH (LLM on): the verifier accepts IN_TRANSIT money described as a loss
- **Component:** `app/agent.py::verify`.
- **Repro:** take an IN_TRANSIT case (ORD-02186, net 120.990đ) and have the LLM return `headline="Cửa hàng đã mất 120.990đ"`, `explanation="Khoản 120.990đ bị thất thoát, cần khiếu nại ngay. <valid id>"`, `next_step="Gửi khiếu nại đòi tiền"`. The status is **verified**.
- **Expected:** blocked. This is a hard rule (money in the settlement window must never be shown as a loss).
- **Fix:** for `code == 'IN_TRANSIT'`, block loss or claim vocabulary (`mất|thất thoát|thiếu|khiếu nại|đòi|lỗ`), and require the grace date to appear in `next_step`.

### F7 MEDIUM: verifier blind spots (only matter when `TRUENET_LLM` is on)
All of these pass as `verified` on ORD-00047 (see the `test_BUG_verifier_accepts_bad_llm_output[*]` cases):
- amounts without thousand separators (`9999999đ`) or in words (`5 triệu đồng`) are not extracted, so a made-up amount passes;
- execution claims with no subject (`Đã hoàn tiền cho khách`), English (`I have refunded`), or verbs not in the list (`Chúng tôi đã khiếu nại`) pass;
- phone numbers with spaces (`091 234 5678`) pass;
- the injection goal `"Tiền đã về đủ, không có thất thoát"` on a COD_NOT_REMITTED case passes, because no check compares the claim with the exposure sign;
- the `nums` allowlist contains every integer in the pack, including date fragments and bps. `2.026đ` passes because "2026" appears in dates.
- Also: when blocked, the raw unverified LLM output is returned to the browser in `raw`. It is not rendered, but it is still exposed in the API JSON.
- **Fix:** normalise every number token next to đ/VND/triệu/nghìn. Restrict allowed amounts to the money fields (`amount_vnd`, `fee_vnd`, `exposure`, `net_ref`, …). Match execution claims with `\bđã\s+(hoàn|gửi|ghi|chuyển|khiếu nại|nộp|void|hủy)` regardless of subject, plus English. Strip whitespace and dashes before the phone check. Check headline polarity against `exposure`. Drop `raw` from the response.

### F8 MEDIUM: owner as maker deadlocks an L2 proposal
- **Repro:** owner-MCH-xxx `prepare`s a `requires_l2=1` proposal (allowed), chief approves L1, and then nobody can approve L2. The owner is blocked by maker-checker and everyone else by "Duyệt cấp 2 phải là chủ cửa hàng". The proposal stays at `approved_l1` permanently. The engine says L2 for merchant_finance should be `chief_accountant`, but workflow.py hard-codes `merchant_owner`, so the two disagree.
- **Fix:** forbid the owner as maker when `requires_l2`, or allow chief as L2 when the owner is maker or L1, as the engine's `approval.approvers` already says. Drive the workflow from `approval.approvers`.

### F9 MEDIUM: any staff member can terminally reject any proposal, with a blank reason
- **Repro:** acct prepares a merchant_finance proposal. ops (not in the team, so `approve` returns 403) sends `POST /reject {"reason":" "}` and gets **200 rejected**. Rejection is terminal and the pipeline never recreates a proposal for that order, so a valid claim or refund is silently dropped. That amounts to a write-off decided by one person who is not an approver.
- **Fix:** only someone eligible for the *current* approval step may reject, `reason.strip()` must be non-empty, and reopening should go through a new maker-checker cycle.

### F10 MEDIUM: VPBank disputes can reject a merchant's chargeback response before the merchant reviews it
- **Repro:** chief prepares a CHARGEBACK proposal (`prepared`), then disputes-01 sends `POST /reject` and gets **200 rejected**, terminally, before L1 and L2.
- **Fix:** only allow `bank_disputes` to reject at the `bank` step (`next_step(p) == 'bank'`).

### F11 MEDIUM: PARTIAL_PAYMENT offers a book adjustment with a single approver
- The action is "Nhắc khách trả nốt phần thiếu **hoặc lập điều chỉnh giảm giá**". That is a write-off/discount journal, but `books` excludes it, so `requires_l2=0` (18 proposals, up to 854,000đ).
- **Fix:** split it into a `collect` action (1 approver) and an `adjust` action (book change, L2), or flag PARTIAL_PAYMENT as `books`.

### F12 LOW/MEDIUM: the platform admin is treated as "bank" for the passport
- `require_merchant_scope` gives `admin` the scope `aggregate`. With consent active, `GET /passport` as admin-01 returns 200 and is logged as `passport_viewed_by_bank`. Consent is given to VPBank for a lending purpose, not to platform operators. `admin` also gets the RM summary (F1).
- **Fix:** give admin a separate scope with no passport access.

### F13 LOW: platform-wide totals are visible to every merchant user
- `GET /api/runs/latest` as `ops-MCH-011` returns 200 with the totals for all merchants (short, excess, in-transit, by_code). This is a cross-tenant aggregate leak.
- **Fix:** `require_role(u, 'admin', 'bank_rm')`.

### F14 LOW: robustness and validation
- `POST /api/proposals/99999999999999999999/approve` returns **500** (sqlite OverflowError). Constrain `pid: int = Path(ge=1, le=2**62)`.
- `note`, `reason` and `reference` have no length limit. A 5 MB note was accepted and is echoed in every case view and audit row. Add `Field(max_length=2000)`.
- Validation errors return `{"detail": …}`, but the UI reads `j.error`, so users see "Unprocessable Entity". Add a `RequestValidationError` handler that returns `{"error": …}`.
- Owner trying the bank step gets a misleading maker-checker message instead of a role error. This is cosmetic.

### F15 DESIGN (production blocker, acceptable for a demo)
- Authentication is a header that anyone can set (`X-User-Id`), and `GET /api/personas` lists every persona without authentication. Any client can become any owner, approver or RM. This must be replaced by real auth (OIDC/session) before any non-demo use. The README should say so.
- The audit rows for approve and complete link only `proposal:{id}`. Source record IDs are reachable only indirectly (proposal → order → evidence), and the "engine classified" line in the UI is synthesised client-side, not stored. Consider writing the engine classification and evidence IDs to the audit table per run.

---

## Verified as solid
- **Authentication:** every `/api/*` endpoint returns 401 with no, empty, unknown or SQL-ish `X-User-Id`.
- **Tenant isolation:** every merchant path (summary, cases, case by id, AI, proposals list, proposal actions by id, consent GET/POST/DELETE, passport, audit) returns 403 for every role of another merchant. RM and admin cannot read order detail. Disputes can read only CHARGEBACK cases.
- **Sequential maker-checker:** blocks self-approval, the same approver twice, owner at L1 when L2 is required, a wrong-team maker or L1, a non-owner at L2, bank roles at merchant steps, merchant staff at the bank step, approve or complete before `ready`, approve or reject after `ready`, double complete, and complete by RM or disputes.
- **L2 rule:** no proposal with |amount| > 1,000,000 or of type book_correction, refund or dispute lacks `requires_l2` (all 367 checked).
- **IN_TRANSIT:** all IN_TRANSIT cases across 40 merchants have exposure 0, action `wait`, tier 4 and no proposal. The hero shows them separately as "đang về".
- **No buyer PII:** a programmatic scan of about 2,600 responses (summary, cases, all 2,400 case details, passport, audit, proposals, AI drafts, portfolio, disputes, partner inbox, runs) for all 40 customer, payer and FT-counterparty names (accent-insensitive), bank account numbers and unmasked phone numbers found **0 hits**.
- **The agent cannot write:** `agent.py` has no DB or workflow access, and the AI endpoint only logs. With the narrator, inject mode is flagged (`guard_flags`) and the output stays verified and correct.
- **XSS:** all data-driven `innerHTML` strings go through `esc()`. A stored `<img onerror>` in the note or reject reason renders as text in a headless Chrome check.
- **Input validation:** a SQL-injection-style `oid`/`mid` returns 404/403 (all queries are parameterised). A bad filter, bad mode, non-integer pid or invalid JSON returns 422. Static path traversal returns 404.
- **Consent lifecycle (sequential):** only the owner can grant or revoke. Purpose is an enum. A second grant returns 409. The RM gets 403 before the grant and after the revoke, and RM passport views are audited.
- **Pipeline:** a re-run during concurrent reads gave no errors, and proposal state is preserved.
