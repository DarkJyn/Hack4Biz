"""State machine đề xuất & maker-checker. Agent KHÔNG có quyền gọi bất kỳ hàm nào ở đây.
Mọi chuyển trạng thái là compare-and-set (UPDATE ... WHERE status=<trạng thái mong đợi>): yêu cầu đồng thời chỉ một cái thắng, cái còn lại nhận 409."""
import json
from fastapi import HTTPException
from . import db, service
STAFF = ('merchant_owner', 'chief_accountant', 'accountant', 'ops')
FINAL = ('ready', 'rejected', 'submitted_by_human', 'done_by_human')

def _ids(p):
    c = service.case(p['order_id']); ev = c['evidence'] if c else {}
    return [f"proposal:{p['id']}"] + [i for i in (ev.get('payments', []) + ev.get('settlements', []) + ev.get('bank_lines', []) + [ev.get('shipment'), ev.get('refund'), ev.get('contract'), ev.get('journal')]) if i]

def get(pid):
    p = db.q1("SELECT * FROM proposals WHERE id=?", (pid,))
    if not p: raise HTTPException(404, 'Không có đề xuất')
    return p

def next_step(p):
    s = p['status']
    if s == 'suggested': return 'prepare'
    if s == 'prepared': return 'l1'
    if s == 'approved_l1': return 'l2' if p['requires_l2'] else ('bank' if p['requires_bank'] else None)
    if s == 'approved_l2': return 'bank' if p['requires_bank'] else None
    return None

def _who(u): return f"{u['name']} [{u['id']}]"
def _people(p): return {x for x in (p['maker'], p['l1'], p['l2']) if x}
def _conflict(): raise HTTPException(409, 'Đề xuất vừa được người khác cập nhật; tải lại để xem trạng thái mới')

def prepare(p, u, note='', draft=None):
    if p['status'] != 'suggested': raise HTTPException(409, f"Đề xuất đang ở trạng thái {p['status']}")
    if u['role'] not in STAFF or u['merchant_id'] != p['merchant_id']: raise HTTPException(403, 'Chỉ nhân sự của cửa hàng mới lập đề xuất')
    if not (u['role'] in ('merchant_owner', 'chief_accountant') or p['owner_team'] in u['teams']):
        raise HTTPException(403, f"Người lập phải thuộc đội {p['owner_team']}")
    if u['role'] == 'merchant_owner' and p['requires_l2']:
        raise HTTPException(403, 'Khoản này cần chủ cửa hàng duyệt cấp 2, nên chủ cửa hàng không lập đề xuất')
    ids = _ids(p)
    with db._lock:     # chuyển trạng thái + nhật ký trong cùng một vùng khóa -> thứ tự nhật ký đúng thứ tự thực tế
        n = db.cas("UPDATE proposals SET status='prepared', maker=?, maker_at=?, note=?, draft=? WHERE id=? AND status='suggested'",
                   (_who(u), db.now(), note, json.dumps(draft, ensure_ascii=False) if draft else None, p['id']))
        if n != 1: _conflict()
        db.audit(_who(u), u['role'], 'proposal_prepared', p['merchant_id'], p['order_id'], f"[suggested→prepared] {p['action']}", ids)

def _check_eligible(p, u, step):
    if step not in ('l1', 'l2', 'bank'): raise HTTPException(409, f"Không có bước duyệt nào đang chờ (trạng thái {p['status']})")
    if u['role'] == 'bank_disputes' and step != 'bank': raise HTTPException(403, 'VPBank chỉ xử lý ở bước tranh chấp thẻ, sau khi cửa hàng đã duyệt đủ cấp')
    if step == 'bank' and u['role'] != 'bank_disputes': raise HTTPException(403, 'Bước này do VPBank xử lý tranh chấp thẻ thực hiện')
    if _who(u) in _people(p): raise HTTPException(403, 'Maker-checker: người duyệt phải khác người lập và người đã duyệt trước')
    if step == 'l1':
        if u['merchant_id'] != p['merchant_id'] or not (u['role'] in ('merchant_owner', 'chief_accountant') or p['owner_team'] in u['teams']):
            raise HTTPException(403, 'Duyệt cấp 1 cần kế toán trưởng, chủ cửa hàng hoặc thành viên đội phụ trách')
        if u['role'] == 'merchant_owner' and p['requires_l2']: raise HTTPException(403, 'Khoản này cần chủ cửa hàng ở cấp 2; cấp 1 phải là người khác')
    elif step == 'l2':
        if u['role'] != 'merchant_owner' or u['merchant_id'] != p['merchant_id']: raise HTTPException(403, 'Duyệt cấp 2 phải là chủ cửa hàng')
    elif step == 'bank':
        if u['role'] != 'bank_disputes': raise HTTPException(403, 'Bước này do VPBank xử lý tranh chấp thẻ thực hiện')
    else: raise HTTPException(409, f"Không có bước duyệt nào đang chờ (trạng thái {p['status']})")

def approve(p, u, note=''):
    step = next_step(p); _check_eligible(p, u, step)
    nxt, col = {'l1': ('approved_l1', 'l1'), 'l2': ('approved_l2', 'l2'), 'bank': ('bank_reviewed', 'bank')}[step]
    me = _who(u); ids = _ids(p)
    with db._lock:
        cur = get(p['id'])
        if cur['status'] != p['status'] or me in _people(cur): _conflict()
        if db.cas(f"UPDATE proposals SET status=?, {col}=?, {col}_at=? WHERE id=? AND status=?", (nxt, me, db.now(), p['id'], p['status'])) != 1: _conflict()
        final = nxt
        if next_step(get(p['id'])) is None and db.cas("UPDATE proposals SET status='ready' WHERE id=? AND status=?", (p['id'], nxt)) == 1: final = 'ready'
        db.audit(me, u['role'], f'proposal_approved_{step}', p['merchant_id'], p['order_id'], f"[{p['status']}→{final}] " + (note or p['action']), ids)

def reject(p, u, reason):
    step = next_step(p)
    if step not in ('l1', 'l2', 'bank'): raise HTTPException(409, 'Không thể từ chối ở trạng thái này')
    _check_eligible(p, u, step)                      # chỉ người đủ quyền duyệt bước đang chờ mới được từ chối (kiểm quyền trước)
    reason = (reason or '').strip()
    if len(reason) < 5: raise HTTPException(422, 'Cần lý do từ chối rõ ràng (tối thiểu 5 ký tự)')
    me = _who(u); ids = _ids(p)
    with db._lock:
        if db.cas("UPDATE proposals SET status='rejected', closed_by=?, closed_at=?, note=? WHERE id=? AND status=?", (me, db.now(), reason, p['id'], p['status'])) != 1: _conflict()
        db.audit(me, u['role'], 'proposal_rejected', p['merchant_id'], p['order_id'], f"[{p['status']}→rejected] {reason}", ids)

def complete(p, u, case, reference=''):
    """Con người (không phải agent) ghi nhận đã thực hiện. Với claim/dispute/collect: nộp gói chứng từ vào hộp thư đối tác giả lập (đúng một lần)."""
    if p['status'] != 'ready': raise HTTPException(409, 'Chỉ thực hiện khi đã đủ phê duyệt')
    if u['role'] not in STAFF or u['merchant_id'] != p['merchant_id']: raise HTTPException(403, 'Chỉ nhân sự cửa hàng thực hiện')
    me = _who(u); ids = _ids(p)
    st = 'submitted_by_human' if p['action_type'] in ('claim', 'dispute', 'collect') else 'done_by_human'
    with db._lock:
        if db.cas("UPDATE proposals SET status=?, closed_by=?, closed_at=?, note=COALESCE(note,'')||? WHERE id=? AND status='ready'",
                  (st, me, db.now(), f' | tham chiếu: {reference}' if reference else '', p['id'])) != 1: _conflict()
        if st == 'submitted_by_human':
            partner = {'carrier_ops': 'carrier', 'marketplace_ops': 'marketplace', 'payment_ops': 'payment_provider'}.get(p['owner_team'], 'counterparty')
            payload = dict(order_id=p['order_id'], channel_order_ref=case['pack']['order']['channel_order_ref'], amount_vnd=p['amount'], reason_code=case['code'],
                           facts=case['facts'], evidence_ids=_ids(p)[1:], approvals=[x for x in (p['maker'], p['l1'], p['l2'], p['bank']) if x], customer='(đã che)')
            db.x("INSERT INTO partner_inbox(proposal_id,partner,payload,submitted_by,submitted_at) VALUES(?,?,?,?,?)", (p['id'], partner, json.dumps(payload, ensure_ascii=False), me, db.now()))
        db.audit(me, u['role'], st, p['merchant_id'], p['order_id'], f"[ready→{st}] " + p['action'] + (f' ({reference})' if reference else ''), ids)
