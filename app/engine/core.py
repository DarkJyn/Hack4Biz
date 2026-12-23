"""
Revenue Assurance Engine (deterministic core)
=============================================
Mọi con số tiền & ngày trong hệ thống do module này tính. LLM KHÔNG BAO GIỜ tự tính tiền.
Pipeline:  load -> forecast (Phụ lục A) -> evidence graph -> classify (22 mã) -> exposure
           -> priority/owner/approval -> merchant analytics -> channel advice
Chạy:  python rae_engine.py <dataset_dir> <out_dir>
"""
import sys, json, math, datetime as dt
import pandas as pd

CUTOFF = dt.date(2026, 12, 2)                      # ngày chốt (Phụ lục A)
HOLIDAYS = {dt.date(2026, 9, 2)}                   # lịch sandbox
GRACE_BD = 1
SECOND_APPROVER_VND = 1_000_000                    # đề bài 6.4
MOMO_CHANGE = '2026-10-15'

RAIL_OF = {'VIETQR': 'VIETQR', 'MOMO': 'MOMO', 'ZALOPAY': 'ZALOPAY', 'VNPAY': 'VNPAY',
           'BANK_TRANSFER': 'TRANSFER', 'CASH': 'CASH', 'GHN': 'COD', 'GHTK': 'COD', 'JNT': 'COD',
           'SHOPEE': 'SHOPEE', 'TIKTOK': 'TIKTOK', 'LAZADA': 'LAZADA', 'GRABFOOD': 'GRAB', 'SHOPEEFOOD': 'SFOOD'}
CAPTURED = {'success', 'collected_by_carrier'}

# ---------- lịch làm việc ----------
def is_bd(d): return d.weekday() < 5 and d not in HOLIDAYS
def next_bd(d):
    d += dt.timedelta(1)
    while not is_bd(d): d += dt.timedelta(1)
    return d
def add_bd(d, n):
    for _ in range(n): d = next_bd(d)
    return d
def bd_between(a, b):
    """số ngày làm việc từ a (không tính) đến b (tính); âm nếu b<a"""
    if b <= a: return -sum(1 for i in range((a - b).days) if is_bd(b + dt.timedelta(i + 1))) if b < a else 0
    return sum(1 for i in range((b - a).days) if is_bd(a + dt.timedelta(i + 1)))
def fee(amount, bps): return (int(amount) * int(bps) + 5000) // 10000

def _norm(s):
    import unicodedata
    return ''.join(c for c in unicodedata.normalize('NFD', str(s)) if unicodedata.category(c) != 'Mn').upper().replace('Đ', 'D').strip()

class Engine:
    def __init__(self, D):
        r = lambda f: pd.read_csv(f'{D}/{f}')
        self.m = r('data/merchants.csv'); self.o = r('data/sales_orders.csv'); self.p = r('data/payments.csv')
        self.rf = r('data/refunds.csv'); self.cod = r('data/cod_shipments.csv'); self.st = r('data/settlements.csv')
        self.sl = r('data/settlement_lines.csv'); self.bs = r('data/bank_statement.csv'); self.ar = r('data/ar_subledger.csv')
        self.gl = r('data/gl_journal.csv'); self.cd = r('data/cash_drawer_daily.csv')
        self.c = r('reference/merchant_provider_contracts.csv'); self.rc = r('reference/root_causes.csv').set_index('root_cause_code')
        self.o['ref'] = self.o.channel_order_ref.str.strip()           # bẫy: khoảng trắng thừa
        self.ref2oid = dict(zip(self.o.ref, self.o.order_id))
        # tin mã phía cổng khi OMS gắn nhầm
        self.p['true_oid'] = self.p.provider_order_ref.map(self.ref2oid).fillna(self.p.order_id)
        t2o = {k: v for k, v in zip(self.p.provider_txn_id, self.p.true_oid) if pd.notna(k)}   # bỏ mã rỗng: dòng điều chỉnh không gắn đơn không được rơi vào đơn có payment thiếu mã
        self.sl['oid'] = self.sl.channel_order_ref.map(self.ref2oid).fillna(self.sl.provider_txn_id.map(t2o))
        self.st_bank = self.st.merge(self.bs[['end_to_end_id', 'statement_line_id', 'booking_date', 'amount_vnd']],
                                     left_on='bank_reference', right_on='end_to_end_id', how='left', suffixes=('', '_bank'))
        self.sl = self.sl.merge(self.st_bank[['settlement_id', 'statement_line_id', 'booking_date', 'settlement_date']], on='settlement_id', how='left')
        self.ar = self.ar.set_index('order_id')
        self.bs_kind = self.classify_bank_lines()

    def contract(self, mid, rail, day, provider=None):
        k = self.c[(self.c.merchant_id == mid) & (self.c.rail_code == rail) & (self.c.effective_from <= day)
                   & (self.c.effective_to.isna() | (self.c.effective_to >= day))]
        if provider is not None and (k.provider_code == provider).any(): k = k[k.provider_code == provider]   # COD: đúng hãng vận chuyển
        return k.iloc[0] if len(k) else None

    # ---------- FORECAST (Phụ lục A) ----------
    def forecast(self, od, pays, lines):
        ok = pays[pays.status.isin(CAPTURED)].sort_values('initiated_at')
        anyp = pays.sort_values('initiated_at')
        res = dict(captured=len(ok) > 0, n_captures=len(ok), rail=None, contract_id=None, net=None, proc=None, com=None, wh=None,
                   expected_date=None, overdue=False, assumptions=[], basis_payment=None)
        pm = ok.iloc[0] if len(ok) else (anyp[anyp.status.isin(['held', 'partial'])].iloc[0] if len(anyp[anyp.status.isin(['held', 'partial'])]) else None)
        if pm is None: return res
        res['basis_payment'] = pm.payment_id
        if pm.method_code == 'COD': ts = pd.Timestamp(od.order_time)
        else: ts = pd.Timestamp(pm.completed_at if isinstance(pm.completed_at, str) else pm.initiated_at)
        day = ts.date().isoformat()
        if pm.provider_code == 'ONEPAY':
            fees = set(pays.fee_vnd.dropna().astype(int)) | set((-lines[lines.line_type == 'payment_fee'].amount_vnd).astype(int))
            rail = None
            for rl in ['CARD_DOM', 'CARD_INT']:
                k = self.contract(od.merchant_id, rl, day)
                if fee(pm.amount_vnd, k.percent_bps) + k.fixed_fee_vnd in fees: rail = rl; break
            if rail is None:
                rail = 'CARD_DOM'; res['assumptions'].append('Không xác định được tuyến thẻ từ phí thực thu → dùng tuyến nội địa (Phụ lục A); net chỉ mang tính tham chiếu')
        else: rail = RAIL_OF[pm.provider_code]
        k = self.contract(od.merchant_id, rail, day, pm.provider_code)
        paid = int(pm.amount_vnd)
        proc = fee(paid, k.percent_bps) + int(k.fixed_fee_vnd) + fee(paid, k.payment_fee_bps)
        com = fee(od.seller_basis_vnd, k.commission_bps); wh = fee(od.seller_basis_vnd, k.withholding_bps)
        net = int(od.seller_basis_vnd + od.discount_platform_vnd + od.shipping_customer_vnd - proc - com - wh - od.shipping_merchant_vnd)
        sla = 7 if pm.method_code == 'COD' else int(k.sla_business_days)
        d0 = ts.date()
        if ts.hour >= int(k.cutoff_hour) or not is_bd(d0): d0 = next_bd(d0)
        exp = add_bd(d0, sla)
        res.update(rail=rail, contract_id=k.contract_id, net=net, proc=proc, com=com, wh=wh, paid=paid, base_day=d0.isoformat(),
                   sla=sla, cutoff_hour=int(k.cutoff_hour), expected_date=exp.isoformat(), grace_until=add_bd(exp, GRACE_BD).isoformat(),
                   overdue=CUTOFF > add_bd(exp, GRACE_BD), official=bool(len(ok)))
        if not len(ok): res['assumptions'].append(f'Giao dịch {pm.status}: không có ngày payout chính thức (Phụ lục A); ngày nội bộ chỉ để đánh giá hold')
        return res

    # ---------- unmatched transfers: chấm điểm xác suất ----------
    def match_transfers(self):
        settled_refs = set(self.st.bank_reference)
        cand = self.bs[self.bs.statement_line_id.map(self.bs_kind) == 'customer_transfer_unreferenced']
        pend = self.p[(self.p.method_code == 'TRANSFER') & (self.p.status == 'pending')]
        import unicodedata
        def norm(s): return ''.join(c for c in unicodedata.normalize('NFD', str(s)) if unicodedata.category(c) != 'Mn').upper().replace('Đ', 'D')
        pairs = []
        for _, pm in pend.iterrows():
            od = self.o[self.o.order_id == pm.true_oid].iloc[0]
            for _, b in cand[cand.merchant_id == pm.merchant_id].iterrows():
                score, why = 0, []
                if int(b.amount_vnd) == int(od.customer_payable_vnd): score += 0.5; why.append('số tiền khớp đúng')
                lag = (pd.Timestamp(b.booking_date).date() - pd.Timestamp(od.order_time).date()).days
                if 0 <= lag <= 3: score += 0.25; why.append(f'báo có sau {lag} ngày')
                elif 0 <= lag <= 7: score += 0.1; why.append(f'báo có sau {lag} ngày')
                if norm(od.customer_name) and (norm(od.customer_name) in norm(b.counterparty) or (norm(pm.payer_name) and norm(pm.payer_name) in norm(b.counterparty))):
                    score += 0.25; why.append('tên người chuyển khớp tên khách')
                if score >= 0.5: pairs.append((score, abs(lag), abs(int(b.amount_vnd) - int(od.customer_payable_vnd)), pm.true_oid, b.statement_line_id, why, int(b.amount_vnd), b.booking_date))
        pairs.sort(key=lambda t: (-t[0], t[1], t[2], t[3], t[4]))      # điểm cao trước; hòa thì gần ngày hơn, lệch tiền ít hơn
        out, used = {}, set()
        for score, _, _, oid, line, why, amt, bdate in pairs:
            if oid in out or line in used: continue
            used.add(line); out[oid] = dict(score=round(score, 2), statement_line_id=line, reasons=why, amount=amt, booking_date=bdate, band='auto' if score >= 0.75 else 'review')
        return out

    # ---------- CLASSIFY ----------
    def run(self):
        o, p, sl = self.o, self.p, self.sl
        transfer_match = self.match_transfers()
        cb = self.bs[self.bs.statement_line_id.map(self.bs_kind) == 'chargeback'].copy()
        oinfo = self.o.set_index('order_id')
        def link(r):
            # tham chiếu giao dịch tranh chấp chứa mã đơn kênh; chỉ chấp nhận khi cùng cửa hàng, cùng nhà cung cấp và số bị trừ >= giá trị đơn
            for tok in str(r.description).replace(',', ' ').split():
                oid = self.ref2oid.get(tok.strip())
                if not oid: continue
                od = oinfo.loc[oid]; pays = self.p[(self.p.true_oid == oid) & (self.p.status == 'success')]
                if od.merchant_id == r.merchant_id and (pays.provider_code == r.counterparty).any() and -r.amount_vnd >= od.customer_payable_vnd:
                    return oid
            return None
        cb['oid'] = cb.apply(link, axis=1)
        refunds = self.rf.set_index('order_id')
        cod = self.cod.set_index('order_id')
        mis = p[p.true_oid != p.order_id]
        mis_oms_side = dict(zip(mis.order_id, mis.payment_id)); mis_true_side = dict(zip(mis.true_oid, mis.payment_id))
        # tiền mặt: gán thiếu quỹ cho đơn tiền mặt lớn nhất trong ngày (quy ước của bộ dữ liệu)
        cash = p[p.method_code == 'CASH'].merge(o[['order_id', 'customer_payable_vnd', 'order_time']], left_on='true_oid', right_on='order_id', suffixes=('', '_o'))
        cash['bday'] = cash.order_time.str[:10]
        cash_short = {}
        for _, r in self.cd[self.cd.variance_vnd < 0].iterrows():
            g = cash[(cash.merchant_id == r.merchant_id) & (cash.bday == r.business_date)].sort_values(['customer_payable_vnd', 'true_oid'])
            if len(g): cash_short[g.iloc[-1].true_oid] = (int(-r.variance_vnd), r.business_date, int(r.expected_cash_vnd), int(r.counted_cash_vnd))
        rows = []
        for _, od in o.iterrows():
            oid = od.order_id
            pays = p[p.true_oid == oid]; lines = sl[sl.oid == oid]; a = self.ar.loc[oid]
            fc = self.forecast(od, pays, lines)
            lt = lambda t: int(lines[lines.line_type == t].amount_vnd.sum())
            received = int(lines.amount_vnd.sum())
            cb_rows = cb[cb.oid == oid]; cb_amt = int(cb_rows.amount_vnd.sum())
            if fc['rail'] == 'CASH' and fc['captured']: received = fc['net']
            actual = received + cb_amt
            ev = dict(payments=pays.payment_id.tolist(), settlement_lines=lines.line_id.tolist(),
                      settlements=sorted(set(lines.settlement_id)), bank_lines=sorted(set(lines.statement_line_id.dropna())) + cb_rows.statement_line_id.tolist(),
                      journal=self.gl[self.gl.order_id == oid].journal_id.iloc[0] if (self.gl.order_id == oid).any() else None,
                      contract=fc['contract_id'], shipment=cod.loc[oid].shipment_id if oid in cod.index else None,
                      refund=refunds.loc[oid].refund_id if oid in refunds.index else None)
            code, exposure, facts, flags = None, 0, [], []
            net = fc['net']; captured = fc['captured']; statuses = set(pays.status)
            # ---- nhóm 1: tiền của khách (ưu tiên P0) ----
            if fc['n_captures'] >= 2:
                code = 'DUPLICATE_CAPTURE'; exposure = (net or 0) - actual
                facts.append(f"{fc['n_captures']} giao dịch thành công cho cùng mã đơn cổng {od.ref}: " + ', '.join(f"{r.payment_id} {int(r.amount_vnd):,}đ lúc {str(r.completed_at)[11:16]}" for _, r in pays[pays.status == 'success'].iterrows()))
                facts.append(f"Tiền đã về {actual:,}đ, quyền lợi theo hợp đồng chỉ {net:,}đ")
            elif od.fulfillment_status == 'cancelled' and captured and oid not in refunds.index:
                code = 'CANCEL_NOT_REFUNDED'; exposure = -(actual if actual > 0 else net)
                facts.append(f"Đơn hủy lúc {str(od.cancelled_at)[:16]} nhưng khách đã trả {fc['paid']:,}đ và không có lệnh hoàn")
            elif len(cb_rows):
                code = 'CHARGEBACK'; exposure = (net or 0) - actual
                r0 = cb_rows.iloc[0]
                facts.append(f"Sao kê {r0.statement_line_id} ngày {r0.booking_date} ghi nợ tranh chấp {int(r0.amount_vnd):,}đ (= giá trị đơn {int(od.customer_payable_vnd):,}đ + phí xử lý {int(-r0.amount_vnd - od.customer_payable_vnd):,}đ)")
            # ---- nhóm 2: gắn đơn / thu tiền ----
            elif oid in mis_oms_side and oid not in set(p[p.true_oid == oid].order_id):
                code = 'ORDER_MAPPING_ERROR'; exposure = int(od.customer_payable_vnd)
                pid = mis_oms_side[oid]; tr = p[p.payment_id == pid].iloc[0]
                facts.append(f"OMS gắn {pid} vào đơn này, nhưng mã đơn phía cổng là {tr.provider_order_ref} = {tr.true_oid}. Đơn này thực chưa được thanh toán")
                fc['net'] = None
            elif oid in mis_true_side:
                code = 'ORDER_MAPPING_ERROR'; exposure = 0
                pid = mis_true_side[oid]; tr = p[p.payment_id == pid].iloc[0]
                facts.append(f"Tiền của đơn này đã về qua {pid} nhưng OMS gắn nhầm sang {tr.order_id}; sổ còn treo phải thu {int(a.open_ar_vnd):,}đ")
            elif oid in refunds.index:
                rr = refunds.loc[oid]
                ent = (net or 0) - int(rr.amount_vnd) if net else 0
                if a.revenue_511_vnd > 0:
                    code = 'REFUND_NOT_SYNCED'; exposure = 0
                    facts.append(f"Cổng đã hoàn {int(rr.amount_vnd):,}đ ({rr.refund_id}, {str(rr.completed_at)[:10]}) và trừ trên payout; sổ vẫn ghi doanh thu {int(a.revenue_511_vnd):,}đ")
            elif oid in transfer_match:
                tm = transfer_match[oid]; code = 'TRANSFER_UNMATCHED'; exposure = 0
                facts.append(f"Báo có {tm['statement_line_id']} {tm['amount']:,}đ ngày {tm['booking_date']} không có mã đơn; điểm khớp {tm['score']} ({', '.join(tm['reasons'])})")
                if tm['band'] == 'review': flags.append('Điểm khớp vùng xám: cần người xác nhận trước khi cấn trừ')
                ev['bank_lines'].append(tm['statement_line_id'])
            elif 'partial' in statuses:
                pp = pays[pays.status == 'partial'].iloc[0]
                code = 'PARTIAL_PAYMENT'; exposure = int(od.customer_payable_vnd) - int(pp.amount_vnd)
                facts.append(f"Khách mới trả {int(pp.amount_vnd):,}/{int(od.customer_payable_vnd):,}đ ({pp.payment_id}); hàng đã {od.fulfillment_status}")
            elif not captured and 'held' not in statuses and (od.oms_payment_status == 'paid' or a.bank_booked_vnd > 0 or a.cash_booked_vnd > 0):
                code = 'FALSE_PAYMENT_SUCCESS'; exposure = int(od.customer_payable_vnd)
                facts.append(f"OMS ghi '{od.oms_payment_status}', sổ ghi tiền về {int(a.bank_booked_vnd + a.cash_booked_vnd):,}đ, nhưng cổng: " + (', '.join(f"{r.payment_id}={r.status} ({r.failure_reason})" for _, r in pays.iterrows()) or 'không có giao dịch') + "; không có báo có tương ứng")
            elif 'held' in statuses and not captured:
                if fc['overdue']:
                    code = 'PROVIDER_HOLD'; exposure = net
                    facts.append(f"Giao dịch bị giữ ({pays[pays.status=='held'].failure_reason.iloc[0]}); mốc nội bộ {fc['expected_date']} + 1 ngày ân hạn đã qua")
                else:
                    code = 'IN_TRANSIT'; exposure = 0; facts.append('Đang bị giữ nhưng chưa qua mốc nội bộ + ân hạn')
            elif not captured:
                code = 'NONE' if od.fulfillment_status in ('cancelled',) or od.oms_payment_status in ('unpaid', 'pending_transfer') else 'NONE'
                facts.append(f"Chưa có thu tiền thành công; OMS '{od.oms_payment_status}', không phát sinh quyền nhận tiền")
            # ---- nhóm 3: tiền chưa về ----
            elif fc['rail'] == 'COD' and not len(lines):
                c0 = cod.loc[oid] if oid in cod.index else None
                if fc['overdue']:
                    code = 'COD_NOT_REMITTED'; exposure = net
                    facts.append(f"{c0.carrier} giao {str(c0.delivered_at)[:10]}, đã thu {int(c0.cod_amount_vnd):,}đ, phí {int(c0.carrier_fee_vnd):,}đ đúng hợp đồng; hạn nộp {fc['expected_date']} (+1 ngày ân hạn = {fc['grace_until']}); trạng thái '{c0.remittance_status}'")
                else:
                    code = 'IN_TRANSIT'; facts.append(f"COD đang trong hạn: hạn {fc['expected_date']}, chỉ coi là quá hạn sau {fc['grace_until']}")
            elif fc['rail'] != 'CASH' and not len(lines):
                if fc['overdue']:
                    code = 'SETTLEMENT_LATE'; exposure = net
                    facts.append(f"Thu thành công qua {fc['rail']}; payout kỳ vọng {fc['expected_date']}, ân hạn đến {fc['grace_until']}; chưa có dòng quyết toán hay báo có")
                else:
                    code = 'IN_TRANSIT'; facts.append(f"Chưa đến hạn: payout kỳ vọng {fc['expected_date']}, ân hạn đến {fc['grace_until']}")
            if code is None and captured:
                # ---- nhóm 4: đã về nhưng thiếu ----
                fee_charged = -lt('payment_fee'); pen = -lt('penalty'); sale = lt('sale')
                ship_gap = fc['paid'] - (sale - lt('platform_subsidy')) if fc['rail'] not in ('CASH',) else 0
                if fc['rail'] != 'CASH' and fee_charged > fc['proc'] and not fc['assumptions']:
                    code = 'FEE_OVERCHARGE'; exposure = net - actual
                    facts.append(f"Phí thực trừ {fee_charged:,}đ > phí hợp đồng {fc['proc']:,}đ ({fc['contract_id']}); phần vượt {fee_charged - fc['proc']:,}đ")
                elif fc['rail'] != 'CASH' and fee_charged > fc['proc']:
                    code = 'FEE_OVERCHARGE'; exposure = net - actual
                    facts.append(f"Phí thẻ thực trừ {fee_charged:,}đ không khớp biểu nội địa hay quốc tế; theo tuyến nội địa (giả định) phần vượt {fee_charged - fc['proc']:,}đ")
                    flags.append('Tuyến thẻ không xác định: số tiền khiếu nại là giả định, cần người xác nhận')
                elif ship_gap > 0 and ship_gap == od.shipping_customer_vnd:
                    code = 'SHIPPING_OMITTED'; exposure = net - actual
                    facts.append(f"Khách trả {fc['paid']:,}đ gồm ship {int(od.shipping_customer_vnd):,}đ; dòng sale chỉ {sale:,}đ")
                elif pen > 0:
                    late = str(od.delivered_at) > str(od.promise_deliver_by)
                    if not late:
                        code = 'PAYOUT_NETTING'; exposure = net - actual
                        facts.append(f"Payout trừ phạt {pen:,}đ dù giao lúc {str(od.delivered_at)[:16]} trước cam kết {str(od.promise_deliver_by)[:16]}")
            if code is None and captured:
                # ---- nhóm 5: chỉ sai sổ (exposure = 0) ----
                fee_charged = -lt('payment_fee')
                if fc['rail'] == 'MOMO' and fc['base_day'] >= MOMO_CHANGE and a.fee_booked_vnd == fee(fc['paid'], 110) and fee_charged == fc['proc']:
                    code = 'STALE_FEE_SCHEDULE'; facts.append(f"Sổ ghi phí MoMo {int(a.fee_booked_vnd):,}đ (110 bps cũ) trong khi hợp đồng từ 15/10/2026 là 150 bps = {fc['proc']:,}đ; công nợ treo {int(a.open_ar_vnd):,}đ")
                elif fee_charged > 0 and a.fee_booked_vnd < fee_charged:
                    code = 'FEE_NOT_ACCRUED'; facts.append(f"Phí {fee_charged:,}đ trên quyết toán đúng hợp đồng, sổ mới ghi {int(a.fee_booked_vnd):,}đ; công nợ treo {int(a.open_ar_vnd):,}đ")
                elif -lt('commission') > a.commission_booked_vnd:
                    code = 'COMMISSION_NOT_ACCRUED'; facts.append(f"Hoa hồng sàn {-lt('commission'):,}đ đã trừ đúng hợp đồng, sổ chưa ghi; công nợ treo {int(a.open_ar_vnd):,}đ")
                elif -lt('withholding') > a.withholding_booked_vnd:
                    code = 'WITHHOLDING_NOT_ACCRUED'; facts.append(f"Khoản khấu trừ {-lt('withholding'):,}đ (withholding_bps hợp đồng giả lập, không phải thuế suất) chưa ghi sổ")
                elif a.liability_3387_vnd > 0 and lt('platform_subsidy') > 0:
                    code = 'PLATFORM_SUBSIDY_MISSING'; facts.append(f"Payout có trợ giá sàn {lt('platform_subsidy'):,}đ, sổ treo 3387 {int(a.liability_3387_vnd):,}đ, chưa ghi doanh thu")
            if code is None and oid in cash_short:
                v, d, e, c_ = cash_short[oid]
                code = 'CASH_DRAWER_SHORT'; exposure = v
                facts.append(f"Kiểm quỹ {d}: POS {e:,}đ, đếm {c_:,}đ, thiếu {v:,}đ (gán cho đơn tiền mặt lớn nhất trong ngày theo quy ước)")
            if code is None:
                code = 'NONE'
                if net is not None and actual != net: flags.append(f'Lệch nhỏ chưa giải thích: thực nhận {actual:,} vs net {net:,}')
            rc = self.rc.loc[code]
            rows.append(dict(order_id=oid, merchant_id=od.merchant_id, channel=od.channel_code, order_time=od.order_time,
                             fulfillment=od.fulfillment_status, customer_payable=int(od.customer_payable_vnd),
                             rail=fc['rail'], contract_id=fc['contract_id'], contractual_net=fc['net'] if fc['captured'] and 'tuyến' not in ' '.join(fc['assumptions']) else None,
                             net_reference=fc['net'], processing_fee=fc['proc'], commission=fc['com'], withholding=fc['wh'],
                             expected_payout_date=fc['expected_date'] if fc.get('official', True) and fc['captured'] else None,
                             internal_date=fc['expected_date'], grace_until=fc.get('grace_until'), actual_received=actual,
                             root_cause=code, is_exception=int(rc.is_exception), loss_stage=rc.loss_stage,
                             owner=rc.default_owner if isinstance(rc.default_owner, str) else '', exposure=int(exposure or 0),
                             facts=facts, flags=flags, assumptions=fc['assumptions'], evidence=ev))
        df = pd.DataFrame(rows)
        return self.decorate(df)

    # ---------- ưu tiên, hành động, phê duyệt ----------
    ACTIONS = {
        'DUPLICATE_CAPTURE': ('refund', 'Đề xuất hoàn/void 1 giao dịch trùng cho khách; ghi phải trả đến khi tiền bị trừ lại'),
        'CANCEL_NOT_REFUNDED': ('refund', 'Đề xuất khởi tạo hoàn tiền cho khách (phí cổng có thể không được trả lại)'),
        'CHARGEBACK': ('dispute', 'Lập hồ sơ phản hồi tranh chấp (bằng chứng giao hàng, hóa đơn) trong hạn; dự phòng số đã bị trừ'),
        'COD_NOT_REMITTED': ('claim', 'Gửi hãng vận chuyển yêu cầu bảng kê & nộp tiền COD (net sau phí hãng)'),
        'SETTLEMENT_LATE': ('claim', 'Mở tra soát với nhà cung cấp, theo dõi đến khi tiền về'),
        'PROVIDER_HOLD': ('claim', 'Bổ sung chứng từ theo lý do hold, yêu cầu ngày nhả tiền'),
        'FEE_OVERCHARGE': ('claim', 'Khiếu nại phần phí vượt hợp đồng'),
        'SHIPPING_OMITTED': ('claim', 'Yêu cầu nhà cung cấp trả bổ sung phí ship khách đã trả'),
        'PAYOUT_NETTING': ('claim', 'Khiếu nại sàn hoàn khoản phạt kèm mốc giao hàng'),
        'PARTIAL_PAYMENT': ('collect', 'Nhắc khách trả nốt phần thiếu hoặc lập điều chỉnh giảm giá'),
        'FALSE_PAYMENT_SUCCESS': ('investigate', 'Đối chiếu log máy POS với cổng; thu lại khách hoặc ghi nhận thất thoát; mở lại công nợ'),
        'ORDER_MAPPING_ERROR': ('book_correction', 'Sửa liên kết giao dịch theo mã cổng, mở lại công nợ đúng đơn'),
        'TRANSFER_UNMATCHED': ('book_correction', 'Cấn trừ báo có vào đơn sau khi xác nhận; không thu khách lần hai'),
        'REFUND_NOT_SYNCED': ('book_correction', 'Ghi nhận hoàn tiền: giảm doanh thu & VAT, phần phí không được hoàn'),
        'FEE_NOT_ACCRUED': ('book_correction', 'Hạch toán phí theo dòng quyết toán, cấn công nợ. Không khiếu nại'),
        'STALE_FEE_SCHEDULE': ('book_correction', 'Cập nhật biểu phí MoMo từ 15/10/2026, hạch toán phần chênh. Không khiếu nại'),
        'COMMISSION_NOT_ACCRUED': ('book_correction', 'Hạch toán hoa hồng theo dòng quyết toán'),
        'WITHHOLDING_NOT_ACCRUED': ('book_correction', 'Hạch toán khoản khấu trừ theo dòng quyết toán'),
        'PLATFORM_SUBSIDY_MISSING': ('book_correction', 'Ghi nhận doanh thu trợ giá sàn, kết chuyển 3387'),
        'CASH_DRAWER_SHORT': ('investigate', 'Truy ca thu ngân; bồi hoàn hoặc ghi nhận thiếu quỹ'),
        'IN_TRANSIT': ('wait', 'Không làm gì. Theo dõi; kiểm tra lại sau ngày ân hạn'),
        'NONE': ('none', 'Không xử lý'),
    }
    TIER = {'DUPLICATE_CAPTURE': 0, 'CANCEL_NOT_REFUNDED': 0, 'CHARGEBACK': 0,
            'COD_NOT_REMITTED': 1, 'SETTLEMENT_LATE': 1, 'PROVIDER_HOLD': 1, 'FEE_OVERCHARGE': 1, 'SHIPPING_OMITTED': 1,
            'PAYOUT_NETTING': 1, 'FALSE_PAYMENT_SUCCESS': 1, 'PARTIAL_PAYMENT': 1, 'CASH_DRAWER_SHORT': 1, 'ORDER_MAPPING_ERROR': 1,
            'TRANSFER_UNMATCHED': 2, 'REFUND_NOT_SYNCED': 3, 'FEE_NOT_ACCRUED': 3, 'STALE_FEE_SCHEDULE': 3, 'COMMISSION_NOT_ACCRUED': 3,
            'WITHHOLDING_NOT_ACCRUED': 3, 'PLATFORM_SUBSIDY_MISSING': 3, 'IN_TRANSIT': 4, 'NONE': 5}

    def decorate(self, df):
        df['action_type'] = df.root_cause.map(lambda c: self.ACTIONS[c][0]); df['action'] = df.root_cause.map(lambda c: self.ACTIONS[c][1])
        df['tier'] = df.root_cause.map(self.TIER)
        def age(r):
            g = r.grace_until
            return max(0, bd_between(dt.date.fromisoformat(g), CUTOFF)) if isinstance(g, str) and r.tier in (0, 1) else 0
        df['ageing_bd'] = df.apply(age, axis=1)
        df['priority_score'] = df.apply(lambda r: round((5 - r.tier) * 100 + math.log10(abs(r.exposure) + 1) * 10 + min(r.ageing_bd, 60) * 0.5, 1) if r.tier < 4 else 0, axis=1)
        def approval(r):
            if r.action_type in ('none', 'wait'): return dict(required=False, approvers=[], rule='Không cần phê duyệt')
            books = r.action_type in ('book_correction', 'refund') or r.root_cause in ('CHARGEBACK', 'FALSE_PAYMENT_SUCCESS', 'CASH_DRAWER_SHORT', 'PARTIAL_PAYMENT')
            big = abs(r.exposure) > SECOND_APPROVER_VND
            ap = [dict(level=1, role=r.owner or 'merchant_finance', title='Người lập/duyệt cấp 1')]
            why = []
            if big: why.append('số tiền > 1.000.000đ')
            if books: why.append('có thay đổi sổ sách')
            if why: ap.append(dict(level=2, role='merchant_owner', title='Chủ cửa hàng duyệt cấp 2 (khác người lập và người duyệt cấp 1)'))
            if r.root_cause == 'CHARGEBACK': ap.append(dict(level='bank', role='VPBank acquiring disputes', title='Ngân hàng xử lý phần tranh chấp thẻ'))
            return dict(required=True, approvers=ap, rule=('Maker-checker vì ' + ' và '.join(why)) if why else '1 người duyệt có tên')
        df['approval'] = df.apply(approval, axis=1)
        return df

    # ---------- phân tích theo merchant & kênh ----------
    def classify_bank_lines(self):
        """Phân loại mọi dòng sao kê KHÔNG nối được với lệnh quyết toán, dựa trên bằng chứng:
        đối tác chuyển tiền so với tên tài khoản/ngân hàng của chính cửa hàng, nhà cung cấp thanh toán của cửa hàng, và chiều tiền."""
        settled = set(self.st.bank_reference)
        m = self.m.set_index('merchant_id')
        providers = set(self.p.provider_code)
        kind = {}
        for _, r in self.bs[~self.bs.end_to_end_id.isin(settled)].iterrows():
            cp = _norm(r.counterparty); mm = m.loc[r.merchant_id]
            own = {_norm(mm.bank_account_name), _norm(mm.legal_name)}
            if cp in own and r.amount_vnd > 0: k = 'owner_capital'                    # chủ tự nạp tiền: không phải doanh thu
            elif cp == _norm(mm.bank_name): k = 'interest' if r.amount_vnd > 0 else 'account_fee'
            elif cp in providers and r.amount_vnd < 0: k = 'chargeback'              # nhà cung cấp thanh toán ghi nợ ngược
            elif r.amount_vnd > 0: k = 'customer_transfer_unreferenced'
            else: k = 'other_debit'
            kind[r.statement_line_id] = k
        return kind

    def non_sales(self):
        settled_refs = set(self.st.bank_reference)
        b = self.bs[~self.bs.end_to_end_id.isin(settled_refs)].copy()
        b['kind'] = b.statement_line_id.map(self.bs_kind)
        return b

    def merchant_views(self, df):
        ns = self.non_sales(); out = {}
        adj = self.sl[self.sl.line_type == 'adjustment']
        for mid, g in df.groupby('merchant_id'):
            mm = self.m[self.m.merchant_id == mid].iloc[0]
            cap = g[g.rail.notna()]
            ch = []
            for rail, h in cap.groupby('rail'):
                lines = self.sl[self.sl.oid.isin(h.order_id)]
                clean = h[h.tier >= 2]          # phí hiệu dụng chỉ tính trên đơn không có lỗi tiền (loại trùng, phí vượt, phạt...)
                lines = lines[lines.oid.isin(clean.order_id)]
                hs = clean[clean.order_id.isin(lines.oid)] if rail not in ('CASH', 'COD') else clean
                gross = int(hs.customer_payable.sum())
                ded = int(-lines[lines.line_type.isin(['payment_fee', 'commission', 'withholding', 'shipping_fee', 'penalty'])].amount_vnd.sum())
                if rail == 'CASH': ded = 0
                if rail == 'COD':
                    hs = clean[clean.order_id.isin(self.cod[self.cod.remittance_status == 'remitted'].order_id) | clean.order_id.isin(lines.oid)]
                    gross = int(hs.customer_payable.sum()); ded = int(self.cod[self.cod.order_id.isin(hs.order_id)].carrier_fee_vnd.sum())
                basis = 'settled'
                if not gross:                   # chưa có mẫu đã quyết toán sạch -> dùng biểu phí hợp đồng hiện hành
                    k = self.contract(mid, rail, CUTOFF.isoformat())
                    if k is not None:
                        avg = max(1, int(h.customer_payable.mean()))
                        eff = (k.percent_bps + k.payment_fee_bps + k.commission_bps + k.withholding_bps) / 100 + 100 * k.fixed_fee_vnd / avg
                        basis = 'contract'
                speed = []
                for _, r in h.iterrows():
                    ln = lines[lines.oid == r.order_id]
                    if len(ln) and isinstance(ln.booking_date.iloc[0], str):
                        speed.append(bd_between(pd.Timestamp(r.order_time).date(), dt.date.fromisoformat(ln.booking_date.min())))
                if not speed and rail not in ('CASH',):
                    k = self.contract(mid, rail, CUTOFF.isoformat()); speed_c = int(k.sla_business_days) if k is not None else None
                else: speed_c = None
                exc = h[h.is_exception == 1]
                ag = {'0-7': 0, '8-30': 0, '31-60': 0, '>60': 0}
                for a_, e_ in zip(exc.ageing_bd, exc.exposure):
                    if e_: ag['0-7' if a_ <= 7 else '8-30' if a_ <= 30 else '31-60' if a_ <= 60 else '>60'] += abs(int(e_))
                due = h[h.root_cause != 'IN_TRANSIT']
                ch.append(dict(rail=rail, orders=len(h), main_channel=h.channel.mode().iloc[0], volume=int(h.customer_payable.sum()), gross=gross, deductions=ded,
                               effective_fee_pct=round(100 * ded / gross, 2) if gross else float(round(eff, 2)) if basis == 'contract' else 0, fee_basis=basis,
                               avg_settle_bd=round(sum(speed) / len(speed), 1) if speed else (0 if rail == 'CASH' else speed_c), settle_basis='settled' if speed else 'contract',
                               match_rate=round(100 * (due.root_cause == 'NONE').sum() / len(due), 1) if len(due) else None,
                               exceptions=len(exc), money_exceptions=int((exc.exposure != 0).sum()), exception_rate=round(100 * len(exc) / len(h), 1),
                               open_short=int(exc[exc.exposure > 0].exposure.sum()), open_excess=int(exc[exc.exposure < 0].exposure.sum()),
                               in_transit=int((h.root_cause == 'IN_TRANSIT').sum()), ageing=ag))
            n = ns[ns.merchant_id == mid]
            sales_credit = int(self.bs[(self.bs.merchant_id == mid) & self.bs.end_to_end_id.isin(self.st.bank_reference)].amount_vnd.sum())
            exc = g[g.is_exception == 1]
            buckets = {'0-7': 0, '8-30': 0, '31-60': 0, '>60': 0}
            for a_, e_ in zip(exc.ageing_bd, exc.exposure):
                if e_ == 0: continue
                k_ = '0-7' if a_ <= 7 else '8-30' if a_ <= 30 else '31-60' if a_ <= 60 else '>60'
                buckets[k_] += abs(int(e_))
            out[mid] = dict(merchant_id=mid, trade_name=mm.trade_name, business_type=mm.business_type, industry=mm.industry_name, bank=mm.bank_name,
                            channels=mm.channels, orders=len(g), exceptions=len(exc), in_transit=int((g.root_cause == 'IN_TRANSIT').sum()),
                            match_rate=round(100 * (g.root_cause == 'NONE').sum() / max(1, (g.root_cause != 'IN_TRANSIT').sum()), 1),   # trên đơn đã đến hạn
                            open_short=int(exc[exc.exposure > 0].exposure.sum()), customer_money_held=int(-exc[exc.exposure < 0].exposure.sum()),
                            ageing=buckets, by_code=g.root_cause.value_counts().to_dict(), channels_detail=ch,
                            credits=dict(sales_payouts=sales_credit,
                                         non_sales={k: int(v) for k, v in n.groupby('kind').amount_vnd.sum().items()},
                                         unlinked_adjustments=int(adj[adj.merchant_id == mid].amount_vnd.sum())),
                            aml_signals=[dict(line=r.statement_line_id, date=r.booking_date, amount=int(r.amount_vnd), note='Nạp vốn chủ sở hữu, không phải doanh thu; ghi nhận & phân loại, loại khỏi doanh thu đã xác minh')
                                         for _, r in n[n.kind == 'owner_capital'].iterrows()])
            out[mid]['verified_revenue'] = self.verified_revenue(g, out[mid])
            out[mid]['money_map'] = self.money_map(g, mid, out[mid])
            out[mid]['cash_calendar'] = self.cash_calendar(g)
            out[mid]['fee_changes'] = self.fee_changes(g)
            out[mid]['fee_ledger'] = self.fee_ledger(g, mid)
            out[mid]['channel_advice'] = advise(out[mid])
        return out

    # ---------- MONEY MAP: mỗi đồng có địa chỉ ----------
    # Nhóm của từng đơn: dựa trên mã nguyên nhân engine đã gắn và chiều số lệch, không dựa trên chữ mô tả.
    CUSTOMER_MONEY = ('DUPLICATE_CAPTURE', 'CANCEL_NOT_REFUNDED')
    def money_map(self, g, mid, mv):
        """Cầu tiền của một cửa hàng, cân đến từng đồng ở hai đầu:
        (1) phía đơn: khách đã trả -> phí đúng hợp đồng -> đáng nhận -> {đang về, còn thiếu, đã hoàn khách} -> đã về quy về đơn;
        (2) phía sao kê: đã về qua ngân hàng + điều chỉnh không gắn đơn + chuyển khoản chưa gắn đơn + khoản ngoài doanh thu = tổng sao kê.
        Mọi số là tổng của kết quả engine; hai phép kiểm tổng phải ra 0đ."""
        B = {k: dict(amount=0, n=0, orders=[]) for k in ('in_transit', 'short', 'refunded', 'customer_money', 'other')}
        def put(k, amt, oid):
            if amt: B[k]['amount'] += int(amt); B[k]['n'] += 1; B[k]['orders'].append(oid)
        paid = entitled = received = cash = 0; book_only = dict(amount=0, n=0, orders=[])
        refund_due = 0; short_by = {k: dict(amount=0, n=0, orders=[]) for k in ('partner', 'customer')}
        for r in g.itertuples():
            act = int(r.actual_received or 0)
            if r.root_cause == 'CASH_DRAWER_SHORT': act -= int(r.exposure)      # POS ghi đủ, két thiếu: phần thiếu chưa hề vào tay
            if r.rail == 'CASH': cash += act
            if pd.isna(r.net_reference):
                if r.exposure > 0: book_only['amount'] += int(r.exposure); book_only['n'] += 1; book_only['orders'].append(r.order_id)
                received += act
                if act: put('other', -act, r.order_id)
                continue
            cancelled = r.root_cause == 'CANCEL_NOT_REFUNDED'
            net = 0 if cancelled else int(r.net_reference)      # đơn đã hủy: cửa hàng không được hưởng gì, mọi đồng đã về là của khách
            paid += 0 if cancelled else int(r.customer_payable); entitled += net; received += act
            d = net - act
            if r.root_cause == 'IN_TRANSIT': put('in_transit', d, r.order_id)
            elif r.root_cause in self.CUSTOMER_MONEY:
                put('customer_money', -d, r.order_id)
                refund_due += int(r.customer_payable)        # số phải hoàn = số khách đã trả cho lần thu thừa / đơn hủy (không phải net sau phí)
            elif r.root_cause == 'REFUND_NOT_SYNCED': put('refunded', d, r.order_id)
            elif d > 0 and r.exposure > 0:
                put('short', d, r.order_id)
                who = 'customer' if r.root_cause == 'PARTIAL_PAYMENT' else 'partner'     # khách trả thiếu khác với đối tác (cổng, sàn, hãng) nợ
                short_by[who]['amount'] += int(d); short_by[who]['n'] += 1; short_by[who]['orders'].append(r.order_id)
            elif d: put('other', d, r.order_id)
        orders_side = entitled - B['in_transit']['amount'] - B['short']['amount'] - B['refunded']['amount'] + B['customer_money']['amount'] - B['other']['amount']
        bs = self.bs[self.bs.merchant_id == mid]; bank_total = int(bs.amount_vnd.sum())
        ns = mv['credits']['non_sales']; adj = int(mv['credits']['unlinked_adjustments'])
        transfer = int(ns.get('customer_transfer_unreferenced', 0))
        via_bank = received - cash
        sales_in = via_bank + adj + transfer
        non_sales = {k: int(v) for k, v in ns.items() if k not in ('customer_transfer_unreferenced', 'chargeback')}
        bank_side = sales_in + sum(non_sales.values())
        for b in B.values(): b['orders'] = sorted(b['orders'])
        flows, by_rail = self.money_flows(g)
        bank_other = [dict(line=r.statement_line_id, date=str(r.booking_date)[:10], amount=int(r.amount_vnd), kind=self.bs_kind[r.statement_line_id])
                      for r in bs[bs.statement_line_id.map(lambda i: self.bs_kind.get(i) in non_sales)].sort_values('booking_date').itertuples()]
        return dict(
            flows=flows, by_rail=by_rail, bank_other=bank_other,
            paid=paid, deductions=paid - entitled, entitled=entitled, buckets=B, received=received, cash=cash, via_bank=via_bank,
            unlinked_adjustments=adj, transfers_unapplied=transfer, sales_in_bank=sales_in, non_sales=non_sales, bank_total=bank_total,
            bank_lines=int(len(bs)), book_only=book_only, short_by=short_by, customer_refund_due=refund_due,
            check=dict(orders=received - orders_side, bank=bank_total - bank_side,
                       ok=received == orders_side and bank_total == bank_side))

    def money_flows(self, g):
        """Sổ dòng tiền: mỗi đơn đúng một dòng (khách trả, phí, đáng nhận, đã về, trạng thái, số còn lệch) và bảng cộng theo kênh.
        Cùng quy tắc với money_map nên tổng các dòng phải bằng money_map; có test cho cả 40 cửa hàng."""
        flows, rails = [], {}
        for r in g.itertuples():
            act = int(r.actual_received or 0)
            if r.root_cause == 'CASH_DRAWER_SHORT': act -= int(r.exposure)
            if pd.isna(r.net_reference):         # không có giao dịch thu thành công
                state = 'book_only' if r.exposure > 0 else 'no_payment'
                f = dict(paid=0, fee=0, entitled=0, received=act, open=int(r.exposure) if r.exposure > 0 else 0)
            else:
                cancelled = r.root_cause == 'CANCEL_NOT_REFUNDED'
                net = 0 if cancelled else int(r.net_reference); paid = 0 if cancelled else int(r.customer_payable); d = net - act
                state = ('in_transit' if r.root_cause == 'IN_TRANSIT' else 'customer_money' if r.root_cause in self.CUSTOMER_MONEY else
                         'refunded' if r.root_cause == 'REFUND_NOT_SYNCED' else 'short' if d > 0 and r.exposure > 0 else 'received')
                f = dict(paid=paid, fee=paid - net, entitled=net, received=act, open=d)
            f = dict(order_id=r.order_id, date=str(r.order_time)[:10], rail=r.rail if isinstance(r.rail, str) else None, state=state, due=r.internal_date if isinstance(r.internal_date, str) else None, **f)
            flows.append(f)
            if state == 'no_payment': continue
            t = rails.setdefault(f['rail'] or 'NONE', dict(rail=f['rail'], n=0, paid=0, fee=0, entitled=0, in_transit=0, short=0, book_only=0, refunded=0, customer_money=0, received=0))
            t['n'] += 1
            for k in ('paid', 'fee', 'entitled', 'received'): t[k] += f[k]
            if state != 'received': t[state] += abs(f['open'])
        return sorted(flows, key=lambda f: (f['date'], f['order_id']), reverse=True), sorted(rails.values(), key=lambda t: -t['paid'])

    def cash_calendar(self, g):
        """Lịch tiền về: khoản trong hạn theo ngày hạn payout (và mốc kiểm tra lại = hết ân hạn); khoản đã trễ theo đội nhận việc."""
        w = g[g.root_cause == 'IN_TRANSIT']; days = []
        for (due, grace), h in w.groupby(['internal_date', 'grace_until']):
            src = h.groupby('rail').net_reference.sum()
            days.append(dict(due=due, recheck_after=grace, amount=int(h.net_reference.sum()), n=len(h), orders=sorted(h.order_id),
                             sources={k: int(v) for k, v in src.items()}))
        late = g[(g.is_exception == 1) & (g.exposure > 0) & g.grace_until.notna()]
        overdue = [dict(order_id=r.order_id, code=r.root_cause, amount=int(r.exposure), owner=r.owner, late_bd=int(r.ageing_bd), due=r.internal_date)
                   for r in late.sort_values('ageing_bd', ascending=False).itertuples()]
        return dict(as_of=CUTOFF.isoformat(), upcoming=sorted(days, key=lambda d: d['due']), overdue=overdue)

    # ---------- PHÁT HIỆN ĐỔI BIỂU PHÍ (thuật toán điểm gãy, không đọc hợp đồng khi dò) ----------
    @staticmethod
    def change_point(xs, min_side=2, min_gap=5, min_gain=0.5, cap=50):
        """Tách chuỗi bps theo thời gian thành 2 đoạn bằng tổng sai lệch tuyệt đối quanh trung vị (L1, bền với ngoại lai như phí vượt
        hay phí cố định trên đơn nhỏ). Trả về (chỉ số tách, trung vị trước, trung vị sau) hoặc None nếu không có điểm gãy đủ mạnh."""
        import statistics as st
        import math
        xs = [x for x in xs if isinstance(x, (int, float)) and math.isfinite(x)]
        n = len(xs)
        if n < 2 * min_side: return None
        cost = lambda a: sum(min(abs(x - st.median(a)), cap) for x in a)     # sai lệch bị chặn trên: một khoản phí vượt đơn lẻ không che được điểm gãy
        base = cost(xs); best = None
        for k in range(min_side, n - min_side + 1):
            c = cost(xs[:k]) + cost(xs[k:])
            if best is None or c < best[0]: best = (c, k)
        c, k = best; a, b = st.median(xs[:k]), st.median(xs[k:])
        # tinh chỉnh ranh giới: điểm sát ranh giới thuộc về đoạn có trung vị gần nó hơn
        while k < n - 1 and abs(xs[k] - a) < abs(xs[k] - b): k += 1
        while k > 1 and abs(xs[k - 1] - b) < abs(xs[k - 1] - a): k -= 1
        if abs(b - a) < min_gap or (base - c) < min_gain * base: return None
        # ranh giới ngày lấy từ quan sát 'sạch' gần nhất mỗi bên (bỏ ngoại lai như phí vượt đơn lẻ)
        j = next((i for i in range(k, n) if abs(xs[i] - b) < cap), k); i0 = next((i for i in range(j - 1, -1, -1) if abs(xs[i] - a) < cap), k - 1)
        # hai mức xen kẽ (mức cũ xuất hiện lại sau điểm gãy hoặc ngược lại) thì không phải đổi biểu phí
        near = lambda x, m, o: abs(x - m) < cap and abs(x - m) < abs(x - o)
        if any(near(x, a, b) for x in xs[j:]) or any(near(x, b, a) for x in xs[:i0 + 1]): return None
        return j, a, b, i0

    PLATFORMS = ('SHOPEE', 'TIKTOK', 'LAZADA', 'SHOPEEFOOD', 'GRABFOOD')
    CARRIERS = ('GHN', 'GHTK', 'JNT')
    FEE_TYPES = ('payment_fee', 'commission', 'shipping_fee', 'penalty', 'adjustment', 'withholding')

    def fee_ledger(self, g, mid):
        """Sổ phí: mọi khoản bị trừ trên dòng quyết toán của cửa hàng, theo tháng quyết toán.
        Nhóm theo bên thu (sàn / cổng-ví / hãng COD) và loại; so với số theo hợp đồng của đúng đơn đó.
        Mỗi dòng giữ mã dòng quyết toán, mã đợt, mã đơn, mã dòng sao kê để làm bằng chứng."""
        sl = self.sl[(self.sl.merchant_id == mid)]
        fee = sl[sl.line_type.isin(self.FEE_TYPES)].copy()
        sale = sl[sl.line_type.isin(('sale', 'platform_subsidy'))]
        d = g.set_index('order_id')
        ship = self.o.set_index('order_id').shipping_merchant_vnd
        # hợp đồng theo từng (đơn, loại): phí thanh toán/thu hộ, hoa hồng, khấu trừ, phí ship nhà bán chịu
        exp_of = {'payment_fee': 'processing_fee', 'commission': 'commission', 'withholding': 'withholding'}
        def group(r):
            if r.line_type == 'withholding': return 'tax'
            if r.provider_code in self.PLATFORMS: return 'platform'
            if r.provider_code in self.CARRIERS: return 'cod'
            return 'payment'
        lines, used = [], set()
        for r in fee.sort_values(['settlement_date', 'line_id']).itertuples():
            amt = -int(r.amount_vnd); oid = r.oid if isinstance(r.oid, str) else None
            exp = None
            if oid and oid in d.index and (oid, r.line_type) not in used:
                used.add((oid, r.line_type))
                if r.line_type in exp_of:
                    v = d.at[oid, exp_of[r.line_type]]; exp = int(v) if pd.notna(v) else None
                elif r.line_type == 'shipping_fee': exp = int(ship.get(oid, 0))
            elif oid and r.line_type in exp_of: exp = 0                 # dòng phí thứ hai cho cùng đơn (vd thu trùng): hợp đồng không có
            lines.append(dict(id=r.line_id, stl=r.settlement_id, month=str(r.settlement_date)[:7], date=str(r.settlement_date)[:10], provider=r.provider_code,
                              type=r.line_type, group=group(r), order=oid, amount=amt, contract=exp, bank=r.statement_line_id if isinstance(r.statement_line_id, str) else None,
                              note=str(r.description) if r.line_type in ('penalty', 'adjustment') else None))
        bfee = self.bs[(self.bs.merchant_id == mid) & (self.bs.statement_line_id.map(self.bs_kind) == 'account_fee')]
        for r in bfee.sort_values('booking_date').itertuples():          # phí tài khoản ngân hàng: lấy thẳng từ sao kê
            lines.append(dict(id=r.statement_line_id, stl=None, month=str(r.booking_date)[:7], date=str(r.booking_date)[:10], provider='BANK', type='account_fee',
                              group='bank', order=None, amount=-int(r.amount_vnd), contract=None, bank=r.statement_line_id, note=str(r.description)))
        sales = {}
        for r in sale.itertuples():
            k = (str(r.settlement_date)[:7], r.provider_code); sales[k] = sales.get(k, 0) + int(r.amount_vnd)
        months = sorted({l['month'] for l in lines} | {k[0] for k in sales})
        return dict(months=months, lines=lines, sales=[dict(month=m, provider=p, amount=a) for (m, p), a in sorted(sales.items())],
                    as_of=CUTOFF.isoformat())

    def fee_changes(self, g):
        """Với mỗi (nhà cung cấp, tuyến) của cửa hàng: bps phí thực trừ theo ngày giao dịch -> điểm gãy -> đối chiếu hợp đồng."""
        f = self.sl[(self.sl.line_type == 'payment_fee') & self.sl.oid.isin(g.order_id)]
        if f.empty: return []
        d = g.set_index('order_id'); f = f.assign(rail=f.oid.map(d.rail), t=f.oid.map(d.order_time), base=f.oid.map(d.customer_payable))
        out = []
        mid = g.merchant_id.iloc[0]
        for (prov, rail), h in f[f.base > 0].groupby(['provider_code', 'rail']):
            h = h.sort_values(['t', 'line_id'])
            # chỉ trừ phần phí cố định (VND/giao dịch) của hợp đồng tại ngày đó để còn lại phần %; không dùng bps hợp đồng khi dò
            fx = [int(k.fixed_fee_vnd) if (k := self.contract(mid, rail, str(t)[:10], prov)) is not None else 0 for t in h.t]
            xs = [round((-a - c) / b * 1e4) for a, b, c in zip(h.amount_vnd, h.base, fx)]
            cp = self.change_point(xs)
            if not cp: continue
            k, a, b, i0 = cp; day = str(h.t.iloc[k])[:10]; prev = str(h.t.iloc[i0])[:10]
            ks = self.c[(self.c.merchant_id == mid) & (self.c.rail_code == rail) & (self.c.effective_from > prev) & (self.c.effective_from <= day)]
            kn = ks.iloc[0] if len(ks) else None
            match = kn is not None and int(kn.percent_bps + kn.payment_fee_bps) == int(b)
            out.append(dict(provider=prov, rail=rail, before_bps=int(a), after_bps=int(b), from_date=day, last_before=prev, n_before=k, n_after=len(xs) - k,
                            contract=kn.contract_id if kn is not None else None, contract_from=kn.effective_from if kn is not None else None,
                            verdict='contract_change' if match else 'unexplained',
                            note=(f"Phí {prov} đổi từ {int(a)} lên {int(b)} bps từ khoảng {day} ({k} giao dịch trước, {len(xs) - k} sau); khớp hợp đồng {kn.contract_id} hiệu lực {kn.effective_from}: đúng hợp đồng, sổ nội bộ phải dùng biểu mới"
                                  if match else f"Phí {prov} đổi từ {int(a)} sang {int(b)} bps từ khoảng {day} nhưng KHÔNG có hợp đồng mới tương ứng: đề nghị đối chiếu và khiếu nại phần vượt")))
        return out

    def verified_revenue(self, g, mv):
        ok = g[g.root_cause.isin(['NONE', 'FEE_NOT_ACCRUED', 'COMMISSION_NOT_ACCRUED', 'WITHHOLDING_NOT_ACCRUED', 'PLATFORM_SUBSIDY_MISSING', 'STALE_FEE_SCHEDULE', 'TRANSFER_UNMATCHED'])]
        return dict(verified_net=int(ok.actual_received.sum()), verified_orders=len(ok), excluded_capital=sum(a['amount'] for a in mv['aml_signals']),
                    note='Chỉ tính tiền bán hàng đã khớp đơn + payout + sao kê. Loại góp vốn, lãi, đơn còn tranh chấp/hoàn. Chỉ dùng khi merchant đồng ý.')

# ---------- khuyến nghị kênh + phương án VPBank (so sánh có số, xếp hạng trung thực) ----------
# Không dùng phí sandbox cho VPBank. Mỗi con số có nguồn ghi ngày (docs/SOURCES.md) hoặc được đánh dấu giả định.
VPB = {
    'MerchantQR': dict(rate=0.5, rate_note='0% nội địa / 0,3% quốc tế đến 26/11/2026 (công bố 04/09/2026); phí chuẩn chưa công bố → GIẢ ĐỊNH 0,5% theo biểu QR Nam A Bank–VNPAY 15/06/2026',
                       settle_bd=0, settle_note='"gần như tức thời" vào TK VPBank (công bố 04/09/2026)', why='QR động gắn sẵn mã đơn → tự khớp, loại lỗi chuyển khoản thiếu nội dung',
                       sources=['https://thuonghieucongluan.com.vn/vpbank-sme-mot-ma-merchantqr-nhan-thanh-toan-tu-tai-khoan-the-den-vi-dien-tu-a332892.html', 'https://www.namabank.com.vn/Data/Sites/1/media/bieu-phi/doanh-nghiep/2026/website_bi%E1%BB%81u-ph%C3%AD-d%E1%BB%8Bch-v%E1%BB%A5-%C3%A1p-d%E1%BB%A5ng-cho-%C4%91%C6%A1n-v%E1%BB%8B-ch%E1%BA%A5p-nh%E1%BA%ADn-thanh-to%C3%A1n---15.06.2026.pdf']),
    'NEO Accept (SoftPOS)': dict(rate=0.0, rate_note='Miễn phí quẹt & kích hoạt (ra mắt 23/03/2026); hạn mức 100 triệu/tháng', settle_bd=1, settle_note='chưa công bố → GIẢ ĐỊNH T+1',
                       why='Nhận thẻ trên điện thoại NFC, không cần máy POS', sources=['https://www.sggp.org.vn/vpbank-ra-mat-tinh-nang-neo-accept-hoan-thien-giai-phap-thanh-toan-cho-ho-kinh-doanh-post844235.html', 'https://www.vpbank.com.vn/ho-kinh-doanh/giai-phap-song-hanh-thinh-vuong/tinh-nang-neo-accept']),
    'POS/SmartPOS': dict(rate=0.5, rate_intl=1.8, rate_note='chưa công bố → GIẢ ĐỊNH 0,5% thẻ nội địa / 1,8% quốc tế theo biểu SoftPOS Techcombank 01/03/2025', settle_bd=1, settle_note='chưa công bố → GIẢ ĐỊNH T+1',
                       why='Thẻ chip/từ/không tiếp xúc + QR động; VPBank là acquirer nên tự xử lý tranh chấp', sources=['https://www.vpbank.com.vn/doanh-nghiep-vua-va-nho/giai-phap-thanh-toan/t2p', 'https://techcombank.com/content/dam/techcombank/public-site/documents/bieu-phi-dich-vu-softpos-hieu-luc-tu-01032025.pdf']),
    'EcomPay': dict(rate=0.8, rate_intl=2.5, rate_note='chưa công bố → GIẢ ĐỊNH 0,8% nội địa / 2,5% quốc tế theo biểu thanh toán trực tuyến Nam A Bank–VNPAY 15/06/2026', settle_bd=1, settle_note='chưa công bố → GIẢ ĐỊNH T+1',
                    why='Cổng thẻ & ví cho website', sources=['https://www.namabank.com.vn/Data/Sites/1/media/bieu-phi/doanh-nghiep/2026/website_bi%E1%BB%81u-ph%C3%AD-d%E1%BB%8Bch-v%E1%BB%A5-%C3%A1p-d%E1%BB%A5ng-cho-%C4%91%C6%A1n-v%E1%BB%8B-ch%E1%BA%A5p-nh%E1%BA%ADn-thanh-to%C3%A1n---15.06.2026.pdf']),
}
MARKETPLACES = ('SHOPEE', 'TIKTOK', 'LAZADA', 'GRAB', 'SFOOD')

def _alt(rail, main_channel, household):
    if rail in MARKETPLACES: return None
    if rail in ('CARD_DOM', 'CARD_INT'):
        if main_channel == 'WEB': return 'EcomPay'
        return 'NEO Accept (SoftPOS)' if household else 'POS/SmartPOS'
    if rail in ('MOMO', 'ZALOPAY', 'VNPAY') and main_channel == 'WEB': return 'EcomPay'
    return 'MerchantQR'

def _compare(c, alt):
    v = VPB[alt]; rate = v.get('rate_intl', v['rate']) if c['rail'] == 'CARD_INT' else v['rate']
    base = c['volume'] or 1
    cur_cost = round(base * c['effective_fee_pct'] / 100); alt_cost = round(base * rate / 100)
    cur_days = c['avg_settle_bd'] if c['avg_settle_bd'] is not None else 0
    cheaper = alt_cost < cur_cost; faster = v['settle_bd'] < cur_days; same_cost = alt_cost == cur_cost
    if (cheaper and v['settle_bd'] <= cur_days) or (same_cost and faster): rank = 1
    elif cheaper or faster: rank = 2
    else: rank = 3
    when = []
    if not cheaper and not same_cost: when.append(f"phí chuẩn VPBank ≤ {c['effective_fee_pct']}%")
    if not faster and v['settle_bd'] > cur_days: when.append(f'tiền về trong ≤ {cur_days} ngày LV')
    when.append('cửa hàng nhận tiền về TK VPBank (QR/thẻ khớp sẵn theo mã đơn, VPBank xử lý tranh chấp)')
    assumed = ('GIẢ ĐỊNH' in v['rate_note']) or ('GIẢ ĐỊNH' in v['settle_note'])
    rt = {1: 'VPBank xếp #1: rẻ hơn hoặc bằng và nhanh hơn hoặc bằng', 2: 'VPBank xếp #2: có lợi một phần', 3: 'VPBank xếp sau lựa chọn hiện tại'}[rank]
    if assumed and rank == 1: rt = 'VPBank xếp #1 CHỈ KHI phí giả định đúng (cần báo giá chính thức của VPBank trước khi chuyển)'
    return dict(product=alt, cost_current=cur_cost, cost_vpbank=alt_cost, saving=cur_cost - alt_cost, rate_vpbank=rate, settle_current=cur_days, settle_vpbank=v['settle_bd'],
                rank=rank, rank_text=rt,
                better_if='; '.join(when), assumption=('GIẢ ĐỊNH' in v['rate_note']) or ('GIẢ ĐỊNH' in v['settle_note']), rate_note=v['rate_note'], settle_note=v['settle_note'], sources=v['sources'])

def advise(mv):
    """keep / change / add / drop cho từng kênh. 'change'/'drop' chỉ dựa trên BẰNG CHỨNG trong dữ liệu (tiền trễ, phí hiệu dụng
    so với kênh 0 bps sẵn có trong hợp đồng, tỷ lệ ngoại lệ). So sánh VPBank có số VND, nhưng nếu phí VPBank là giả định thì ghi rõ."""
    recs = []; hh = mv['business_type'] == 'household'; rails = {c['rail'] for c in mv['channels_detail']}
    for c in mv['channels_detail']:
        r = c['rail']; alt = _alt(r, c.get('main_channel'), hh)
        cmp_ = _compare(c, alt) if alt and r != 'CASH' else None
        why = (f"Phí hiệu dụng {c['effective_fee_pct']}%" + (' (theo hợp đồng, chưa có mẫu quyết toán sạch)' if c.get('fee_basis') == 'contract' else '') +
               f", tiền về ~{c['avg_settle_bd'] if c['avg_settle_bd'] is not None else '—'} ngày LV, {c['exceptions']}/{c['orders']} đơn ngoại lệ")
        if r in MARKETPLACES:
            d, top = 'keep', 'Giữ kênh (nguồn khách hàng); đối soát từng khoản khấu trừ theo hợp đồng'
        elif r == 'COD':
            d = 'change' if c['open_short'] > 0 else 'keep'
            top = 'Chuyển khách quen sang trả trước bằng QR động; giữ COD cho khách mới' if d == 'change' else 'Giữ COD, theo dõi hạn nộp tiền của hãng'
            why += f"; {c['money_exceptions']} đơn quá hạn chưa nộp ({c['open_short']:,}đ). Hãng vận chuyển không phải tổ chức thanh toán được cấp phép → rủi ro đối tác cao"
        elif r not in ('CARD_DOM', 'CARD_INT') and c['orders'] >= 5 and c['exception_rate'] >= 40 and c['money_exceptions'] >= 2:
            d, top = 'drop', f'Tạm ngừng {r} cho tới khi nhà cung cấp xử lý xong các khoản lệch; chuyển giao dịch sang kênh QR'
        elif r in ('MOMO', 'ZALOPAY', 'VNPAY') and c['effective_fee_pct'] >= 1.0 and 'VIETQR' in rails:
            where = 'trên trang thanh toán web' if c.get('main_channel') == 'WEB' else 'tại quầy'
            d, top = 'change', f'Hướng khách {where} sang VietQR/QR động (0 bps theo hợp đồng hiện có, T+1); giữ ví cho khách chỉ dùng ví'
        elif r == 'CASH':
            d, top = 'keep', 'Giữ tiền mặt, nộp quỹ hằng ngày; khuyến khích QR tại quầy để giảm thiếu quỹ'
            why = f"Không phí; {c['exceptions']} ngày thiếu quỹ"
        else:
            d, top = 'keep', 'Giữ' + ('; chuyển sang QR động theo đơn để tự khớp' if r in ('VIETQR', 'TRANSFER') and c['exceptions'] else '')
        if cmp_:
            pre = 'Theo GIẢ ĐỊNH phí chuẩn VPBank: ' if cmp_['assumption'] else ''
            vr = pre + cmp_['rank_text'] + f" (chi phí trên doanh số kỳ: hiện tại {cmp_['cost_current']:,}đ, VPBank {cmp_['cost_vpbank']:,}đ). VPBank là lựa chọn tốt hơn khi: {cmp_['better_if']}"
        elif r == 'CASH': vr = 'Bổ sung MerchantQR tại quầy để giảm tiền mặt (không so phí với tiền mặt)'
        else: vr = 'Không có dịch vụ VPBank thay thế sàn'
        recs.append(dict(rail=r, decision=d, top=top, why=why, vpbank=alt, vpbank_rank=vr, compare=cmp_))
    pos_like = any(c.get('main_channel') == 'POS' for c in mv['channels_detail'])
    if pos_like and not rails & {'VIETQR', 'TRANSFER'}:
        recs.append(dict(rail='VIETQR', decision='add', top='Thêm QR động tại quầy (VPBank MerchantQR): tiền về gần tức thời, tự khớp theo mã đơn',
                         why='Cửa hàng bán tại quầy nhưng chưa có kênh QR/chuyển khoản', vpbank='MerchantQR', vpbank_rank='VPBank là phương án thêm mới; phí sau khuyến mãi là giả định 0,5%', compare=None))
    return recs

def main(D, OUT):
    E = Engine(D); df = E.run(); mv = E.merchant_views(df)
    df.to_json(f'{OUT}/orders.json', orient='records', force_ascii=False, indent=0)
    flat = df.drop(columns=['facts', 'flags', 'assumptions', 'evidence', 'approval']).copy()
    flat.to_csv(f'{OUT}/orders.csv', index=False)
    json.dump(mv, open(f'{OUT}/merchants.json', 'w'), ensure_ascii=False, indent=1, default=int)
    print(df.root_cause.value_counts().to_string())
    print('exceptions', int(df.is_exception.sum()), 'short', int(df[df.exposure > 0].exposure.sum()), 'excess', int(df[df.exposure < 0].exposure.sum()))
    return df, mv

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
