# Independent verification of the TrueNet reconciliation numbers

Verifier: independent data check. I did not open or import `app/engine/`. Every number below comes from my own Python reading the raw CSVs in `dataset_raw/ai-merchant-revenue-assurance/`. The team's results were taken from a fresh server run (`TRUENET_DB=/tmp/verify.db TRUENET_LLM=off`, port 8103, 2,400 rows in `cases.data`), saved to `team.json`. I stopped the server when I finished.

## Method

| File | Purpose |
|---|---|
| `core.py` | My own implementation of Appendix A. It covers the business-day calendar (Mon–Fri, excluding 02/09/2026), choosing the contract in force on the transaction date, fee rounding `(a*bps+5000)//10000`, the net formula, card-rail selection by matching the fee actually charged (payment `fee_vnd` or the payout `payment_fee` line), the cut-off rule, SLA business days, and COD dates counted from order time with SLA 7. It maps each payment to its true order by `provider_order_ref` (with `strip()`), and maps settlement lines to orders by stripped `channel_order_ref`, falling back to `provider_txn_id`. |
| `t1_practice.py` | Compares my output with `practice_set/practice_t2_payouts.csv`. |
| `t1_all.py` | Compares my net and expected payout date with the team's `net` and `expected` for all 2,400 orders. |
| `t2_detect.py` | 21 independent detectors built from raw evidence (rules below). It compares my sets and exposures with the team's codes. Output is in `t2_out.txt`. |
| `t34.py` | Checks exposure sign and amount conventions, the grace field, and the boundary between IN_TRANSIT and overdue. |

Detector rules I wrote myself:
- **Duplicate capture**: at least 2 `success` payments for the same true order. Exposure = −net.
- **Cancelled but captured**: order `cancelled`, has a success payment, and no row in `refunds`. Exposure = −(payout lines).
- **Chargeback**: negative bank line `CHARGEBACK <ref>`, mapped to an order through its channel ref. Exposure = |line|.
- **COD not remitted**: shipment `pending` and payment `collected_by_carrier`. It counts as overdue when cut-off > expected + 1 business day. Exposure = cod − carrier fee.
- **Settlement late**: a non-COD, non-cash `success` with no `sale` line, not cancelled or refunded, and overdue. Exposure = net.
- **Held**: status `held`. Overdue is judged against the internal (unofficial) date.
- **Partial**: status `partial`. Exposure = payable − amount paid.
- **Fee overcharge**: one `payment_fee` line larger than the contract fee. Exposure = the difference.
- **Shipping omitted**: customer shipping > 0 and the sale line equals payable − shipping. Exposure = shipping.
- **Payout netting**: `penalty` line where `delivered_at` ≤ `promise_deliver_by`.
- **Refund not synced**: completed refund while revenue 511 is still booked.
- **Books checks**, made only once payout lines exist:
  - fee, commission or withholding booked in `ar_subledger` < the settlement line, checked per capture;
  - MoMo on or after 15/10 where `fee_booked` equals the old 110 bps fee → stale fee schedule;
  - `liability_3387` > 0 → platform subsidy missing.
- **Cash drawer**: variance < 0, assigned to the cash order with the largest payable that day; on a tie, the larger `order_id`.
- **Unmatched transfer**: pending BANK_TRANSFER payment matched by merchant and amount to a bank credit that has no order code and is not interest, account fee or capital injection.
- **Mapping error**: `payments.order_id` ≠ the order from `provider_order_ref`. Both orders are flagged.
- **False payment success**: OMS shows `paid`, but the order has no success, held, partial or collected payment, is not a mapping-error victim, and is not a pending transfer.

## Results

### 1. Practice set and contractual net / expected date

| Check | Agreement |
|---|---|
| My implementation vs `practice_t2_payouts.csv` (net and date, 50 orders) | **50 / 50** |
| Team `net` vs mine (2,400 orders, null where Appendix A says blank) | **2,400 / 2,400** |
| Team `expected` vs mine (2,400 orders) | **2,400 / 2,400** |
| Team `grace` = expected + 1 business day | **all rows** |

There are no mismatches. The team leaves `net` blank in exactly the right places: no success capture or carrier-confirmed COD, plus the 4 card orders where the rail cannot be identified (ORD-00223, ORD-01267, ORD-01475, ORD-02156). Their date and `net_ref` (domestic-rail assumption) are still filled.

### 2. Exception sets (mine vs team code)

| Code | Mine | Team | Both | Exposure equal |
|---|---|---|---|---|
| DUPLICATE_CAPTURE | 15 | 15 | 15 | 15/15 |
| CANCEL_NOT_REFUNDED | 15 | 15 | 15 | 15/15 |
| CHARGEBACK | 15 | 15 | 15 | 15/15 |
| COD_NOT_REMITTED (overdue) | 25 | 25 | 25 | 25/25 |
| COD in window → IN_TRANSIT | 12 | ⊂ IN_TRANSIT | 12 | 0 |
| SETTLEMENT_LATE | 25 | 25 | 25 | 25/25 |
| No settlement line, in window → IN_TRANSIT | 207 | ⊂ IN_TRANSIT | 207 | 0 |
| PROVIDER_HOLD | 15 | 15 | 15 | 15/15 |
| PARTIAL_PAYMENT | 18 | 18 | 18 | 18/18 |
| FEE_OVERCHARGE | 15 | 15 | 15 | 15/15 |
| SHIPPING_OMITTED | 15 | 15 | 15 | 15/15 |
| PAYOUT_NETTING | 15 | 15 | 15 | 15/15 |
| REFUND_NOT_SYNCED | 20 | 20 | 20 | 0 |
| FEE_NOT_ACCRUED | 30 | 30 | 30 | 0 |
| COMMISSION_NOT_ACCRUED | 25 | 25 | 25 | 0 |
| WITHHOLDING_NOT_ACCRUED | 15 | 15 | 15 | 0 |
| STALE_FEE_SCHEDULE | 15 | 15 | 15 | 0 |
| PLATFORM_SUBSIDY_MISSING | 18 | 18 | 18 | 0 |
| CASH_DRAWER_SHORT | 15 | 15 | 15 | 15/15 |
| TRANSFER_UNMATCHED | 25 | 25 | 25 | 0 |
| ORDER_MAPPING_ERROR | 16 | 16 | 16 | see §3 |
| FALSE_PAYMENT_SUCCESS | 15 | 15 | 15 | 15/15 |

- The IN_TRANSIT total is 12 + 207 = 219, the same as the team's 219.
- My flagged union is 586 orders, the same as the team's non-NONE count of 586. The difference is 0 in both directions, and no order lands in two of my sets.
- **Set agreement is 100% for every code, and exposure agreement is 100% wherever I computed an amount.**

Two discrepancies came up during development. Both were bugs in my own checker, not in the team's code:
- On the 9 duplicate-capture orders, my first version summed both captures' `payment_fee` lines, so it flagged FEE_OVERCHARGE and FEE_NOT_ACCRUED by mistake. Comparing per capture removes them. The team's DUPLICATE_CAPTURE label is right.

Every cash shortage (15 negative drawer rows) lands on an order. Every unmatched-transfer bank credit is used exactly once. No penalty line falls on a late delivery.

### 3. Exposure sign and amount conventions

- **Positive (merchant is short)**: COD_NOT_REMITTED, SETTLEMENT_LATE, PROVIDER_HOLD, PARTIAL, FEE_OVERCHARGE, SHIPPING_OMITTED, PAYOUT_NETTING, CHARGEBACK, CASH_DRAWER_SHORT, FALSE_PAYMENT_SUCCESS. Every row is > 0 and has the expected amount:
  - COD = cod − carrier fee, which equals the contract fee for all 146 shipments;
  - chargeback = |bank debit|;
  - false success = customer payable.
- **Negative (merchant holds excess)**: DUPLICATE_CAPTURE (−net per extra capture) and CANCEL_NOT_REFUNDED (−payout received). Every row is < 0.
- **Zero**: every accounting-only code, TRANSFER_UNMATCHED, IN_TRANSIT and NONE. Every row is 0.
- **ORDER_MAPPING_ERROR**: the 8 orders OMS tagged wrongly carry +customer payable, because the money for them was never collected. The 8 true orders that actually received the money carry 0, because they were paid in full. This matches the root-cause definition ("one order was charged by mistake, the other order is still unpaid") and keeps totals from being counted twice. It is a defensible convention, not a bug.

### 4. IN_TRANSIT boundary

- All 219 IN_TRANSIT orders have an official expected date between 2026-12-01 and 2026-12-14. Cut-off 02/12 is not later than expected + 1 business day for any of them, so **no overdue order is labelled IN_TRANSIT**.
- Loss codes (SETTLEMENT_LATE and COD_NOT_REMITTED, with expected dates up to 2026-11-11, plus PROVIDER_HOLD on its internal date, latest 2026-11-03) are all past grace. **No in-window order is labelled as a loss.**
- 129 IN_TRANSIT orders fall on the boundary (expected 30/11–02/12) and are handled correctly. For example, ORD-02186 has expected 02/12 and grace 03/12, so it is IN_TRANSIT. Expected 30/11 gives grace 01/12 < 02/12, which counts as overdue, and the team has none of those as IN_TRANSIT.

## Minor observations (not bugs)

1. **ORD-02400**: COD shipment still `in_transit`, payment `pending`, not yet collected by the carrier. Appendix A gives no expected date, and the team labels it NONE (exposure 0, null net and date). IN_TRANSIT would also be defensible. Both are non-exceptions, so the money result is the same.
2. **Card rail unknown** (ORD-00223, 01267, 01475, 02156): all are FEE_OVERCHARGE. Exposure is measured against the domestic rail, as the rules require when the charged fee matches neither rate. The assumption is recorded in `net = null` and `net_ref`.
3. The mapping-error exposure convention is described in §3.

## Confidence statement

I rebuilt everything from raw CSVs without reading the team's engine. My implementation reproduces the official practice set exactly (50/50) and matches the team on:
- contractual net and expected payout date for all 2,400 orders;
- the membership of every one of 21 exception codes plus IN_TRANSIT (586 flagged orders, no difference either way);
- every exposure amount I could compute independently.

Sign conventions hold for every row, and the IN_TRANSIT/overdue boundary is clean. **I found no genuine team bugs.** Confidence in the team's numbers is high. The remaining risk is only a shared misreading of an ambiguous rule; the two candidates are the ORD-02400 NONE vs IN_TRANSIT choice and the mapping-error exposure split, and neither changes money totals.
