"""Chạy pipeline engine, đóng gói bằng chứng (đã che PII) và lưu vào SQLite."""
import json, math, time
import pandas as pd
from . import db
from .config import DATASET_DIR, AS_OF, ENGINE_VERSION
from .engine import Engine
from .pii import mask_name, scrub_text

def _clean(x):
    if isinstance(x, float) and (math.isnan(x)): return None
    if isinstance(x, dict): return {k: _clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)): return [_clean(v) for v in x]
    if hasattr(x, 'item'): return _clean(x.item())
    if isinstance(x, float) and x.is_integer(): return int(x)
    return x

def _rec(frame, cols):
    return [_clean(r) for r in frame[cols].to_dict('records')]

def run_pipeline(actor='system'):
    t0 = time.time()
    run_id = db.x("INSERT INTO runs(started_at,as_of,engine_version,status) VALUES(?,?,?,?)", (db.now(), AS_OF, ENGINE_VERSION, 'running'))
    E = Engine(str(DATASET_DIR)); df = E.run(); mv = E.merchant_views(df)
    o = E.o.set_index('order_id')
    P = E.p.copy(); P['payer_name'] = P.payer_name.map(mask_name); P['description'] = P.description.map(scrub_text)
    BS = E.bs.copy(); ft = BS.statement_line_id.map(E.bs_kind) == 'customer_transfer_unreferenced'
    BS.loc[ft, 'counterparty'] = BS.loc[ft, 'counterparty'].map(mask_name); BS.loc[ft, 'description'] = 'CK (nội dung đã che)'
    COD = E.cod.set_index('order_id'); RF = E.rf.set_index('order_id')
    rows = []
    for _, r in df.iterrows():
        od = o.loc[r.order_id]; ev = r.evidence; a = E.ar.loc[r.order_id]
        pack = dict(
            order=dict(order_id=r.order_id, merchant_id=od.merchant_id, channel=od.channel_code, channel_order_ref=od.ref, order_time=od.order_time,
                       fulfillment=od.fulfillment_status, delivered_at=od.delivered_at, cancelled_at=od.cancelled_at, promise_deliver_by=od.promise_deliver_by,
                       gmv=int(od.gmv_vnd), discount_merchant=int(od.discount_merchant_vnd), discount_platform=int(od.discount_platform_vnd),
                       shipping_customer=int(od.shipping_customer_vnd), shipping_merchant=int(od.shipping_merchant_vnd), seller_basis=int(od.seller_basis_vnd),
                       customer_payable=int(od.customer_payable_vnd), oms_payment_status=od.oms_payment_status, customer=mask_name(od.customer_name), phone=od.customer_phone_masked),
            payments=_rec(P[P.payment_id.isin(ev['payments']) | (P.order_id == r.order_id)], ['payment_id', 'order_id', 'provider_code', 'method_code', 'provider_txn_id', 'provider_order_ref', 'initiated_at', 'completed_at', 'status', 'amount_vnd', 'fee_vnd', 'payer_name', 'description', 'failure_reason']),
            settlement_lines=_rec(E.sl[E.sl.line_id.isin(ev['settlement_lines'])], ['line_id', 'settlement_id', 'provider_code', 'line_type', 'amount_vnd', 'statement_line_id', 'booking_date']),
            bank_lines=_rec(BS[BS.statement_line_id.isin(ev['bank_lines'])], ['statement_line_id', 'booking_date', 'amount_vnd', 'counterparty', 'description', 'end_to_end_id']),
            shipment=_rec(COD.loc[[r.order_id]].reset_index(), ['shipment_id', 'carrier', 'tracking_no', 'delivered_at', 'cod_amount_vnd', 'carrier_fee_vnd', 'expected_remit_date', 'remittance_status']) if r.order_id in COD.index else [],
            refund=_rec(RF.loc[[r.order_id]].reset_index(), ['refund_id', 'completed_at', 'amount_vnd', 'reason_code']) if r.order_id in RF.index else [],
            books=dict(journal=ev['journal'], revenue_511=int(a.revenue_511_vnd), vat=int(a.vat_amount_vnd), fee_booked=int(a.fee_booked_vnd), commission_booked=int(a.commission_booked_vnd),
                       withholding_booked=int(a.withholding_booked_vnd), bank_booked=int(a.bank_booked_vnd), cash_booked=int(a.cash_booked_vnd), open_ar=int(a.open_ar_vnd), liability_3387=int(a.liability_3387_vnd)),
            contract=_rec(E.c[E.c.contract_id == ev['contract']], ['contract_id', 'rail_code', 'provider_code', 'effective_from', 'effective_to', 'percent_bps', 'fixed_fee_vnd', 'commission_bps', 'payment_fee_bps', 'withholding_bps', 'sla_business_days', 'cutoff_hour']) if ev['contract'] else [])
        f = _clean(dict(order_id=r.order_id, merchant_id=r.merchant_id, channel=r.channel, rail=r.rail, order_time=r.order_time, payable=r.customer_payable,
                 net=r.contractual_net, net_ref=r.net_reference, fee=r.processing_fee, com=r.commission, wh=r.withholding,
                 expected=r.expected_payout_date, internal=r.internal_date, grace=r.grace_until, actual=r.actual_received, code=r.root_cause, exc=r.is_exception,
                 stage=r.loss_stage, owner=r.owner, exposure=r.exposure, tier=r.tier, score=r.priority_score, ageing=r.ageing_bd,
                 action_type=r.action_type, action=r.action, approval=r.approval, facts=r.facts, flags=r['flags'], assumptions=r.assumptions, evidence=ev, pack=pack))
        rows.append((r.order_id, r.merchant_id, run_id, int(r.tier), r.root_cause, int(r.exposure), json.dumps(f, ensure_ascii=False, default=str)))
    db.x("DELETE FROM cases"); db.many("INSERT INTO cases VALUES(?,?,?,?,?,?,?)", rows)
    db.x("DELETE FROM merchants")
    db.many("INSERT INTO merchants VALUES(?,?)", [(k, json.dumps(_clean(v), ensure_ascii=False, default=str)) for k, v in mv.items()])
    codes = E.rc.reset_index().fillna('').to_dict('records')
    db.x("INSERT OR REPLACE INTO kv VALUES('codes',?)", (json.dumps(codes, ensure_ascii=False),))
    summ = dict(orders=len(df), exceptions=int(df.is_exception.sum()), in_transit=int((df.root_cause == 'IN_TRANSIT').sum()),
                in_transit_amount=int(df[df.root_cause == 'IN_TRANSIT'].net_reference.sum()),
                short=int(df[df.exposure > 0].exposure.sum()), excess=int(-df[df.exposure < 0].exposure.sum()), by_code=df.root_cause.value_counts().to_dict(), seconds=round(time.time() - t0, 1))
    db.x("UPDATE runs SET finished_at=?, n_orders=?, n_exceptions=?, status='done', summary=? WHERE id=?", (db.now(), len(df), summ['exceptions'], json.dumps(summ), run_id))
    # mở đề xuất (trạng thái 'suggested') cho mọi ngoại lệ cần hành động; giữ đề xuất cũ nếu đã có người xử lý
    for _, r in df[df.action_type.isin(['refund', 'dispute', 'claim', 'collect', 'investigate', 'book_correction'])].iterrows():
        ap = r.approval; levels = [a['level'] for a in ap['approvers']]
        if db.q1("SELECT id FROM proposals WHERE order_id=?", (r.order_id,)): continue
        db.x("""INSERT INTO proposals(order_id,merchant_id,action_type,action,amount,status,requires_l2,requires_bank,owner_team,rule,created_at)
                VALUES(?,?,?,?,?,?,?,?,?,?,?)""", (r.order_id, r.merchant_id, r.action_type, r.action, int(r.exposure), 'suggested', int(2 in levels), int('bank' in levels), r.owner, ap['rule'], db.now()))
    db.audit(actor, 'system', 'pipeline_run', detail=json.dumps({k: summ[k] for k in ['orders', 'exceptions', 'short', 'excess', 'seconds']}))
    return run_id, summ

def ensure_data():
    if not db.q1("SELECT 1 FROM cases LIMIT 1"): run_pipeline('startup')

def case(order_id):
    r = db.q1("SELECT data FROM cases WHERE order_id=?", (order_id,)); return json.loads(r['data']) if r else None
def cases_of(mid):
    return [json.loads(r['data']) for r in db.q("SELECT data FROM cases WHERE merchant_id=? ORDER BY tier, exposure", (mid,))]
def merchant(mid):
    r = db.q1("SELECT data FROM merchants WHERE merchant_id=?", (mid,)); return json.loads(r['data']) if r else None
def codes(): return json.loads(db.q1("SELECT v FROM kv WHERE k='codes'")['v'])
