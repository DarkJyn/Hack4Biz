# Independent audit: TrueNet MVP vs Hack4Biz Round 2, Topic 2 case

Auditor: independent judge sub-agent. Date: 20/12/2026. Scope: `/home/claude/mvp/truenet` (read-only), the case PDF, and the dataset docs.
Method: I read the case in full (pdftotext) plus FOR_TEAMS, reconciliation-rules, data-dictionary, worked_examples and the VPBank snapshot. I read all of app/, web/, docs/ and README. I ran 26 unit/API tests (all pass) and ran the server on :8102 with LLM off. I wrote a **separate Appendix A implementation** (`/tmp/audit_scripts/indep.py`) and diffed it against the engine on all orders, then hand-checked 7 orders. I probed isolation, maker-checker, consent and PII over HTTP and took UI screenshots (`01_login.png` and `02_merchant.png` in this folder).

> Note: `app/engine/core.py` changed while the audit was running (01:02). The bank-line classification moved from `bank_ref` prefixes to counterparty evidence. This report describes the **current** version and says where the earlier version differed.

---

## 0. Headline

| | |
|---|---|
| Contract arithmetic and dates (Appendix A) | **Correct.** 0 net and 0 date mismatches on all 2,318 captured orders against my independent implementation, 50/50 on the practice set, and 7 hand checks pass |
| Pipeline runs on every order | **Yes.** 2,400 orders, all 22 root-cause codes used, 367 exceptions, 219 IN_TRANSIT with exposure 0 |
| Money in transit shown as a loss | **No.** Tested in code, API and UI. In-transit money is a separate KPI ("Đang về, không cần làm gì") |
| User protections (6.4) | **Strong.** Agent has no write path; maker-checker and L2 rules are enforced on the server; consent gate is in place; tenant isolation works; 0 PII leaks in 177 case responses |
| PROMPTS.md vs agent.py | **Exact match** for the system prompt, draft prompt, injection string, model, temperature and max_tokens |
| Biggest risks | (1) The non-code deliverables are missing: pptx, BRD, diagrams, wireframes, video, and a git commit hash. (2) The "meaningful AI" judgement: with no API key the AI is a template narrator. (3) Small factual errors in the mandatory demos (wrong carrier contract cited for ORD-00047; VNPAY shown at 0% effective fee for MCH-011) |

**Matrix counts: 51 items.** Met 29 · Partial 12 · Missing 9 · Not-in-code 1.

---

## 1. Requirement traceability matrix

Legend: **M** = Met, **P** = Partial, **X** = Missing, **N/C** = not in scope of code (a document deliverable).

### 6.1 Scope
| # | Requirement | Status | Evidence | Gap |
|---|---|---|---|---|
| 1 | AI Agent MVP with a UI running the whole workflow end to end | M | `web/index.html`, `web/app.js`; `app/main.py`; `service.run_pipeline` runs at startup and via `POST /api/runs` | none |
| 2 | Integrations may be simulated | M | `workflow.complete` writes to `partner_inbox`; personas via `X-User-Id` (`security.py`) | none |

### 6.2 Capabilities
| # | Requirement | Status | Evidence | Gap |
|---|---|---|---|---|
| 3 | Analyze: match rate per merchant and channel | P | `core.merchant_views` → `match_rate` | Defined as the share of `NONE`, so in-transit and accounting-only orders count as "unmatched". For example, MCH-018 CARD_INT shows 66.7% because 1 order is in transit. Define it as matched or in-window over orders that are due, and show both numbers |
| 4 | Deductions and effective fee | P | `channels_detail.deductions`, `effective_fee_pct` | Calculated only on clean orders. For MCH-011 **VNPAY shows 0% and "~— ngày LV"** although the contract is 88 bps, because no clean VNPAY order has settled. The channel advice then says "Giữ, phí thấp" on that artefact. Fall back to the contract rate and label it "no settled sample" |
| 5 | Settlement speed | M | `avg_settle_bd` (order time to booking date, in business days) | Measured from order time, not capture time. Minor |
| 6 | Unresolved differences | M | `exceptions`, `money_exceptions`, `by_code` | none |
| 7 | Open exposure | M | `open_short`, `customer_money_held`, `hero` | none |
| 8 | Ageing | P | Merchant-level buckets in `merchant_views` (0-7/8-30/31-60/>60 business days); per-case `ageing_bd` | No ageing per **channel** ("per merchant and channel") |
| 9 | Separate sales from non-sales credits | M | `classify_bank_lines` (interest, account fee, owner capital, chargeback, unreferenced transfer) → `credits.non_sales`; `unlinked_adjustments`; passport excludes 80M of capital | Earlier version used prefixes; the current one uses counterparty evidence (see §2.5) |
| 10 | Forecast: contractual net per order | M | `core.forecast`; independent diff 0/2,318; practice 50/50 | COD contract chosen without the carrier (see §2.2) |
| 11 | Forecast: expected payout date per order | M | `forecast` (cutoff, weekend, 02/09 holiday, SLA, COD from order time, 7 business days) | none |
| 12 | Evaluate across payment, settlement, bank and book records | M | `run()` covers payments, settlement_lines, settlements to bank via `end_to_end_id`, `ar_subledger`, `gl_journal`, refunds, COD, cash drawer | none |
| 13 | Decide which orders are exceptions | M | `is_exception` from `root_causes.csv` | none |
| 14 | Assign a root cause from root_causes.csv | M | 22 codes, `test_every_order_classified_with_known_code` | One code per order (a stated limitation) |
| 15 | Size open exposure with an audit trail | P | `exposure` and `facts` and `evidence` per case; `pipeline_run` audit event | The run audit stores totals only. Case evidence is overwritten on each re-run (`DELETE FROM cases`), so there is no per-run snapshot or hash for past findings |
| 16 | Recommend per exception: proportionate action, owner, approval path, evidence | M | `ACTIONS`, `owner` (default_owner), `approval()`, `evidence`; AI or narrator draft | none |
| 17 | "Simply waiting" handled | M | `IN_TRANSIT` → `action_type='wait'`, no proposal, no approval; ORD-02186 | No scheduled re-check (date shown only). Minor |
| 18 | Customer-money cases first | M | `TIER` 0 = DUPLICATE_CAPTURE, CANCEL_NOT_REFUNDED, CHARGEBACK; queue sort; `test_customer_money_first` | none |
| 19 | Per merchant: channel recommendation (keep / change provider / add / drop) | P | `advise()` gives keep or change per rail | Never produces **add** (e.g. add MerchantQR or SoftPOS where it is missing) or **drop**. Rules are fixed thresholds (≥1% fee → change) with no volume or cost-in-VND reasoning |

### 6.3 VPBank alternative
| # | Requirement | Status | Evidence | Gap |
|---|---|---|---|---|
| 20 | Show the closest VPBank service when the recommendation is non-VPBank | M | `advise()` field `vpbank`; UI panel "Phương án VPBank gần nhất" | none |
| 21 | How it compares with the top choice | P | `vpbank_rank` text plus a fee/settle line from `VPB` | Qualitative only. No side-by-side VND cost for this merchant's volume |
| 22 | What would make it the better choice | M | `vpbank_rank` conditions ("tốt hơn nếu…") | none |
| 23 | VPBank fees from a dated source or labelled assumption; never sandbox fees | P | `VPB` dict gives dates and "giả định" labels; no sandbox reuse | **No URLs or publishers in the repo.** The comment points to `SOLUTION.md`, which is not in the repo. The URLs exist only in the research doc outside the repo |
| 24 | Honest ranking (VPBank #1 needs the same evidence) | P | | COD: "VPBank là lựa chọn #1 cho phần trả trước", and VIETQR: "MerchantQR là lựa chọn #1", although the post-promo fee is an assumption. This is risky under the honesty rule. Rank on a computed cost/speed table with the assumptions shown |

### 6.4 User protections
| # | Requirement | Status | Evidence | Gap |
|---|---|---|---|---|
| 25 | Agent proposes, never executes | M | `agent.py` has no write calls; `complete()` is human-only; `test_agent_has_no_write_path`; `no_execution_claim` verifier | none |
| 26 | Named human approval for every action | M | `workflow.prepare`/`approve` with named personas; tested live: suggested → prepared → L1 → L2 → ready → done_by_human | none |
| 27 | Second named approver if > 1,000,000 VND or any change to the books | M | `approval()` (`big` or `books`), `requires_l2`; owner blocked at L1 when L2 is needed; self-approval blocked (verified live) | Treating `refund` as a book change is a good, conservative reading |
| 28 | Audit trail linking finding and action to source records and approvers | P | `audit` table: actor, role, event, `record_ids`; AI calls log evidence IDs | Approval events store only `proposal:<id>`, not the PAY/STL/BNK IDs. The trail is reconstructable through the case, but it is not self-contained or immutable |
| 29 | Consent recorded before verified revenue is used | M | `/consent` (owner only, purpose, timestamp, revoke); passport is 403 for the RM without consent; every bank view is audited | The RM can still see the merchant **summary** (exceptions, channel advice) without consent. Defensible, but state the data-sharing basis in the BRD |
| 30 | Buyer PII masked in prompts and logs | M | `pii.mask_name`, `scrub_text`; free-text transfer descriptions replaced; verifier `pii` check; my scan found 0 leaks in 177 case payloads; the uvicorn log has no bodies | The video still has to be checked by the team |
| 31 | One merchant's data never shown to another | M | `require_merchant_scope`; tested 403 across merchants for summary, cases, consent | none |

### 7. Demonstration situations
| # | Requirement | Status | Evidence | Gap |
|---|---|---|---|---|
| 32 | ORD-00047 money at risk (COD) | P | COD_NOT_REMITTED, +418,460 (net after carrier fee), carrier_ops, 1 approver; README §4.1 | **Evidence cites CTR-0209 (GHN contract), but the shipment SHP-000003 is J&T, whose contract is CTR-0211.** The amount is unaffected (identical terms), but a judge checking records will see the wrong contract in a mandatory case. Cause: `contract()` ignores `provider_code` for COD |
| 33 | ORD-00373 customer money | M | DUPLICATE_CAPTURE, −922,807, P0, refund with maker + L1 + L2 | The narrative says the merchant "holds 922,807đ", but the customer was charged 931,000 twice. Say explicitly that the refund to the customer is 931,000 and the second fee of 8,193 is the merchant's cost/claim. This follows the SAMPLE-10 convention, so it is not wrong |
| 34 | ORD-02186 no loss, no chase | M | IN_TRANSIT; base date 23/11 → due 02/12 → grace 03/12; no proposal | none |
| 35 | Team-selected situation | M | Capital injection 80M (BNK-000865) vs verified revenue, with consent gate | This is merchant-level, not an order. Strong for the bank USP |
| 36 | Merchant view and channel recommendation for MCH-018 | M | `/summary`, UI "Kênh thu tiền" | Inherits gaps 4, 19 and 24 |
| 37 | Merchant view and channel recommendation for MCH-011 | P | Same as above | VNPAY 0% artefact is visible on this mandatory view (gap 4) |
| 38 | For each situation: problem, records, method, finding, action | M | README §4.1 | none |

### 8. Deliverables
| # | Deliverable | Status | Evidence | Gap |
|---|---|---|---|---|
| 39 | 1. Project Overview pptx (≤10 slides) with 8.2 financials | X | none found | Must be produced |
| 40 | 2. BRD (.docx) | X | none (SOLUTION.md outside the repo is a draft source) | Must be produced (see 8.1 below) |
| 41 | 3. Business flow As-Is / To-Be with AI vs human | X | Only a text architecture in PLAN.md | Diagrams needed |
| 42 | 4. Use cases and user stories with acceptance criteria, including a "no action, wait" story | X | Tests act as implicit AC | Write them, inside the BRD |
| 43 | 5. Wireframe / UI mockup | P | Working UI; screenshots can serve | Export annotated screens |
| 44 | 6. Sequence diagram | X | none | User → UI → API → engine → agent/verifier → workflow → partner inbox |
| 45 | 7. API specification | M | `docs/API.md`, `docs/openapi.json`, `/docs` | none |
| 46 | 8. Prompt engineering doc matching code | M | `docs/PROMPTS.md` = `agent.py` exactly | The ORD-00047 example is **narrator output**, not real Claude output. Label it, or add a real model transcript |
| 47 | 9. Source code on GitHub with commit hash | X | **Not a git repository** | `git init`, push, tag, quote the hash in README and video |
| 48 | 10. README: setup, assumptions, limitations, Testing (4 situations, 2 views, edge cases) | M | `README.md` | Add the VPBank source URLs. Fix the CTR-0209 citation |
| 49 | 11. Video demo 3–5 min from the commit | N/C | none | Must be recorded |

### 8.1 BRD contents, 8.2 financials, Part C
| # | Item | Status | Gap |
|---|---|---|---|
| 50 | 8.1 market context, segment, stakeholders, As-Is/To-Be, prioritized requirements, rules and parameters (value + rationale), scope/exclusions/assumptions/risks, success metrics | X (doc) | The README assumptions table is a good seed for "rules and parameters". Missing in a formal doc: segment justification, dated market research kept apart from dataset observations, requirement traceability, cash-out-of-scope rationale |
| 51 | 8.2 CapEx, OpEx, benefits, ROI low/base/high with Appendix B defaults (3 years, 12%, 1,760 h/FTE, adoption 20/50/80%, 6 h/merchant/week) | X | Not in the repo |

Part C penalties are assessed in §2.

---

## 2. Specific checks

### 2.1 Runs on every order: **yes**
2,400/2,400 orders were classified. Counts: NONE 1,814 · IN_TRANSIT 219 · 22 codes used, most at 15 or 25 orders each. There are 367 exceptions, merchants are short 62,569,719đ, and merchants hold 17,436,254đ of customer money. The pipeline takes about 20 s at startup.

### 2.2 Contract arithmetic and payout dates (Appendix A): **correct**
- My independent re-implementation gave **0 net mismatches and 0 date mismatches on all 2,318 captured orders**, plus 50/50 on the practice set. Combined-bps rounding and separate rounding give the same result on every order, so there is no ambiguity.
- Hand checks:

| Order | Case | Computation | Engine |
|---|---|---|---|
| ORD-00039 MCH-012 (household) SHOPEE, CTR-0139 | marketplace, withholding 150 bps | basis 685,000; paid 645,000; processing 645,000×1.50% = 9,675; commission 685,000×7.5% = 51,375; withholding 685,000×1.5% = 10,275; net = 685,000 + 40,000 − 9,675 − 51,375 − 10,275 − 15,000 = **638,675**. Order on 02/09 (holiday) → 03/09 + 2 business days = **07/09** | 638,675 / 07/09 ✓ |
| ORD-01234 MCH-001 MOMO 16/10 09:15 | after 15/10 (150 bps) | 108,000×1.5% = 1,620 → **106,380**; Friday before 17h → +1 business day = **19/10** | ✓ (CTR-0004) |
| ORD-00008 MCH-036 card | CARD_DOM 176 bps | 528,000×1.76% = 9,292.8 → 9,293 → **518,707**; Tue 01/09 + 2 business days skipping 02/09 = **04/09** | ✓ |
| ORD-00011 MCH-034 COD | 150 bps + 11,000 | 141,000×1.5% = 2,115 + 11,000 = 13,115; 126,000 + 15,000 − 13,115 = **127,885**; 01/09 + 7 business days = **11/09** | ✓ |
| ORD-00047 | COD | 436,000 → fee 17,540 → **418,460**; 02/09 holiday → 03/09 + 7 = 14/09, grace 15/09 → overdue | ✓ (amount); wrong contract ID (CTR-0209 GHN vs CTR-0211 JNT) |
| ORD-02186 | COD Sat 18:58 | → Mon 23/11 + 7 = **02/12**, grace 03/12 → not overdue | ✓ IN_TRANSIT |
| ORD-00373 | VNPAY 88 bps | 931,000 → 8,193 → **922,807**; 14/09 + 1 = 15/09 | ✓ |

- Card rail selection uses the fee actually charged, and falls back to domestic with a blank net and an assumption flag. ✓
- `held`/`partial` orders get only an internal date, never an official one. ✓ (matches the practice set)
- **Bug:** `Engine.contract()` filters by `rail_code` only, so all COD orders cite the merchant's first COD row (GHN). Amounts are correct today because all carriers have identical terms (verified: 0 merchants with differing COD terms). Evidence IDs are wrong for GHTK/JNT shipments, including the mandatory ORD-00047 and ORD-02186. Fix: also filter on `provider_code == pm.provider_code`.

### 2.3 "No action, wait": **handled well**
IN_TRANSIT and held-within-window both get `action_type='wait'`, exposure 0, tier 4. No proposal is created, no approval is needed, and the narrator says "Không đòi, không ghi nhận thất thoát. Kiểm tra lại sau …". The UI has a payout "clock" with a cut-off line and a separate "Đang về" KPI. Accounting-only codes have exposure 0 (tested).

### 2.4 Money in transit shown as a loss: **no**
In-transit exposure is always 0 (test plus my check). The hero KPIs separate short / customer money / in transit. Ageing buckets skip exposure-0 cases. Only one caveat: the match-rate denominators count in-transit orders as "not matched" (gap 3). That is not a loss, but it lowers the shown percentage.

### 2.5 Rules keyed to wording, identifiers or row order (Part C)
| Rule | Current code | Verdict |
|---|---|---|
| Bank-line classification (interest, fee, capital, chargeback, transfer) | `classify_bank_lines()`: counterparty = the merchant's own legal or account name → capital; counterparty = the merchant's bank → interest or fee by sign; counterparty is a payment provider and the line is a debit → chargeback; other credits → unreferenced transfer | **Legitimate evidence.** The earlier version keyed on `bank_ref.startswith('CB'/'CAP'/'FT')` and `'LAI' in description`, which would have earned no credit. Make sure README, BRD and video describe the counterparty method |
| Chargeback → order link | Takes tokens from the dispute `description`, looks them up as `channel_order_ref`, and accepts only if the merchant, provider (counterparty) and amount ≥ order value all match | Mostly acceptable: the reference is a key carried in the record, and it is validated against three other facts. Residual risk: it still reads the description. Optional hardening: match on provider, merchant, amount = payable + fee, and date window, then use the token only as a tie-break |
| Transfer matching | Amount (+0.5), lag (+0.25/+0.1), name (+0.25); auto at ≥0.75, review band 0.5–0.75 | Evidence-based, a good design. The greedy order of `pend.iterrows()` (row order) decides ties: make the assignment order-independent (sort by score globally) |
| Cash-drawer shortage → largest cash order | Dataset-mandated convention | OK, labelled as a convention |
| First capture `sort_values('initiated_at')` | Time ordering | OK |
| STALE_FEE_SCHEDULE: booked fee == 110 bps after 15/10 | Arithmetic evidence | OK |
| `'tuyến' not in assumptions` string check | Internal string flag | Code smell only, no penalty |

### 2.6 PROMPTS.md vs agent.py: **exact match**
SYSTEM_PROMPT, DRAFT_PROMPT and INJECTION are byte-identical in code blocks. Model (`claude-sonnet-5-5`), temperature 0, max_tokens 900 and the user-message template all match.
- The §7 example is narrator output (comma thousands separators, confidence omitted), not a real Claude response. Label it, or add one real transcript.
- With no key, "inject" mode always passes, because the narrator never reads the injected field. The demo then proves only that the guard flags it. Record the video with a real key.
- The `amounts` verifier accepts any integer found anywhere in the pack (dates, IDs), so it is permissive. Restrict it to money fields.

### 2.7 VPBank fee sourcing honesty
No sandbox fee is reused for VPBank (✓). Dates and "giả định" labels are present.
- Gap: no URLs in the repo. The pointer to `SOLUTION.md` is dangling. Copy the source table (vpbank.com.vn NEO Accept page, baophapluat/thuonghieucongluan MerchantQR articles, Nam A Bank 15/06/2026 fee PDF, Techcombank SoftPOS 01/03/2025 PDF) into README/BRD.
- The MerchantQR 0% promo ended 26/11/2026, before the 02/12 cut-off. The code does label the post-promo fee as an assumption.
- "VPBank #1" claims need the same evidence as other rankings (gap 24).

### 2.8 Consent, audit, PII, isolation
All verified live:
- 403 across tenants, and RM 403 on order detail and on the passport without consent.
- Consent is owner-only, with purpose and time, and can be revoked.
- The audit log has named actors for prepare, L1, L2, completion and AI calls.
- 0 buyer names or phone numbers, and no 9+ digit numbers, in 177 case payloads.

Gaps: the audit is mutable SQLite (no hash chain), approval events don't carry source record IDs, and `/api/personas` is unauthenticated (fine for a demo, but say so).

---

## 3. Predicted score

| Criterion | Weight | Predicted (as is) | If gaps closed | Reasoning |
|---|---|---|---|---|
| Business Analysis | 30% | **12 / 30** | 24–26 | Without a BRD, market research or traceability, judges can only credit the README assumptions table and the method. Segment focus is implicit (a "household + COD + bank passport" story exists in SOLUTION.md but not in the submission) |
| Solution Design | 25% | **16 / 25** | 20–22 | Good: verifier-gated AI, customer money first, maker-checker, consent passport, no write path, clean UX. Weak: the default AI is a template narrator, which is "rephrasing a mismatch report", and even with Claude it only explains and drafts. The transfer-matching scorer and the passport are the most "AI-like" value; nothing learns, ranks or forecasts beyond rules |
| MVP / Feature Quality | 25% | **20 / 25** | 23 | Arithmetic and dates are perfect, every order runs, no-action handling is strong, VPBank alternative is present. Deductions for: wrong COD contract cited in a mandatory case, the VNPAY 0% artefact on the MCH-011 view, no add/drop channel advice, the VPBank #1 honesty risk, and the "match rate" definition |
| Docs & Presentation | 20% | **7 / 20** | 16–18 | README, API and PROMPTS are good and reproducible. pptx, financials (8.2), diagrams, video and commit hash are all missing. Each missing item "loses marks directly" |
| **Total** | | **≈ 55 / 100** | **≈ 83–89** | |

Penalty risk (Part C): **low** on executing money movements (none possible) and on cross-tenant leaks (tested). **Low to medium** on "keyed to identifiers or wording": the prefix shortcuts were removed, and only the validated description-token link for chargebacks remains. **None** on presenting money in transit as a loss.

---

## 4. Top 10 improvements (most score impact per effort first)

**Documents (the team still has to produce these; biggest score lever):**
1. **BRD (.docx)** with every 8.1 section. Put dated market research (with URLs) apart from dataset observations and assumptions. Justify the segment (e.g. household and SME merchants with COD + e-wallet, bank = VPBank). Add a requirement table tracing problem → requirement → MVP feature/endpoint/test (reuse §1 of this report). Turn the README assumptions into the rules-and-parameters table (tolerances, transfer score bands 0.75/0.5, 1 business day grace, 1M VND L2 threshold, tier priorities, each with value and rationale). State the cash-out-of-scope reasoning, use cases and user stories with acceptance criteria (including "ORD-02186: no action, wait"), risks and success metrics. *(Business Analysis +10–12)*
2. **Project Overview pptx (≤10 slides) with the 8.2 business case.** CapEx and OpEx; 3-year horizon; 12% discount rate; 1,760 h/FTE; adoption 20/50/80%; 6 h/merchant/week baseline; benefits (hours saved, recovered leakage, e.g. 62.6M short / 2,400 orders scaled, CASA deposits, service income); ROI/NPV low/base/high. *(Docs +5, BA +2)*
3. **Diagrams:** As-Is/To-Be business flow with AI vs human swimlanes, a sequence diagram (user → UI → FastAPI → engine → agent → verifier → workflow → partner inbox), and annotated wireframes from the live UI. *(Docs +3)*
4. **Git repository and commit hash, plus a 3–5 min video** from that commit covering the 4 situations, both merchant views, the injection-blocked demo and the consent gate. Record it with a real `ANTHROPIC_API_KEY` so the AI is visibly a model, and show masked PII. *(Docs +4; without the video, MVP evidence is unseen)*

**Code (small, fast fixes):**

5. **Fix the COD contract selection**: filter `contract()` by `provider_code` for COD (`core.py`, `def contract`). Then update README Situation 1 to cite **CTR-0211** (J&T). This is a mandatory-demo correctness error. *(MVP +1)*
6. **Fix effective fee and speed when there are no clean settled orders** (MCH-011 VNPAY 0%, "—"): fall back to the contract rate and label it "chưa có mẫu quyết toán". Never recommend "keep, low fee" from a 0 artefact. Redefine match rate as (NONE + IN_TRANSIT + accounting-only) / all, or show "matched of due". *(MVP +1)*
7. **Make the channel advice a scored comparison table per merchant.** Show the VND cost at the merchant's actual volume, settlement days and exception rate for the current provider, the best alternative and the closest VPBank service (with assumption flags). Add **add/drop** decisions (e.g. add MerchantQR or NEO Accept where missing, drop a rail with <2% volume and the highest fee). Only print "VPBank #1" when the computed score ranks it first. *(MVP +1, Solution +1, and removes the honesty risk)*
8. **Put the VPBank sources (URLs + dates) in the repo** (README §3 table or `docs/SOURCES.md`) and remove the dangling "xem SOLUTION.md" comment. *(Docs/BA +1)*
9. **Make the AI more meaningful**, keeping the verifier:
   - Let the LLM *propose* a root cause independently from the raw evidence, compare it with the engine, and flag disagreements as "needs human review" (a second opinion).
   - Write claim letters tailored to each counterparty, with SBV dispute deadlines and card-scheme chargeback deadlines tracked.
   - Use the LLM to resolve grey-band transfer matches with a written rationale.

   Show measured verifier stats (blocked/verified rate over N cases) in PROMPTS.md. Add one real Claude transcript and label the narrator example. *(Solution +2–3)*
10. **Audit hardening.** Include the source record IDs (PAY/STL/BNK/CTR) in every approval and completion audit event. Snapshot each run's case evidence with a hash (append-only, hash-chained audit). Make transfer matching order-independent (global best score), and match chargebacks on amount, provider and date before falling back to the reference token. Add a scheduled "re-check after grace date" list for IN_TRANSIT. *(Solution/MVP +1, also lowers residual Part C risk)*

---

## 5. Artefacts
- `/home/claude/mvp/eval/audit/REPORT.md` (this file)
- `/home/claude/mvp/eval/audit/01_login.png`, `02_merchant.png` (UI screenshots, MCH-011 owner)
- Auditor scripts (not in the repo): `/tmp/audit_scripts/indep.py` (independent Appendix A), `/tmp/audit_scripts/shot.py`; outputs in `/tmp/audit_out/`
