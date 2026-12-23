"""TrueNet API. Chạy: uvicorn app.main:app --port 8000  (mở http://localhost:8000)"""
import json
from typing import Literal, Optional
import sqlite3, re
from fastapi import FastAPI, Depends, HTTPException, Body, Path, Request, Header
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from . import db, service, workflow, agent, security, ask as askmod, connect
from .security import user, require_merchant_scope, require_role, PERSONAS
from .config import ROOT, AS_OF, LLM_ENABLED, LLM_PROVIDERS, MODELS, ENGINE_VERSION
from .engine import VPB

from contextlib import asynccontextmanager
@asynccontextmanager
async def lifespan(app):
    security._load(); service.ensure_data(); yield

app = FastAPI(lifespan=lifespan, title='TrueNet API', version=ENGINE_VERSION,
              description='Trợ lý bảo toàn doanh thu cho cửa hàng. Engine tất định tính tiền & ngày; AI chỉ giải thích/soạn hồ sơ qua bộ kiểm chứng; mọi hành động do con người duyệt và thực hiện.')


def _err(status, msg): return JSONResponse(status_code=status, content={'error': msg})
@app.exception_handler(HTTPException)
def _h(req, e): return _err(e.status_code, e.detail)
@app.exception_handler(RequestValidationError)
def _v(req, e):
    msg = '; '.join(f"{'.'.join(str(x) for x in er.get('loc', [])[1:])}: {er.get('msg')}" for er in e.errors())
    return _err(422, f'Dữ liệu vào không hợp lệ: {msg}')
PID = Path(..., ge=1, le=2_000_000_000)

# ---------- hệ thống ----------
@app.get('/api/health')
def health():
    r = db.q1("SELECT * FROM runs WHERE status='done' ORDER BY id DESC LIMIT 1")
    return dict(status='ok', as_of=AS_OF, engine_version=ENGINE_VERSION, llm=' > '.join(f'{p}:{MODELS[p]}' for p in LLM_PROVIDERS) if LLM_ENABLED else 'narrator (không có API key)', last_run=r and r['id'])

@app.get('/api/personas')
def personas(merchant_id: Optional[str] = None):
    if not PERSONAS: security._load()
    xs = [dict(id=p['id'], name=p['name'], role=p['role'], merchant_id=p['merchant_id']) for p in PERSONAS.values()]
    return [p for p in xs if not merchant_id or p['merchant_id'] in (merchant_id, None)]

@app.get('/api/me')
def me(u=Depends(user)): return u

@app.post('/api/runs')
def new_run(u=Depends(user)):
    require_role(u, 'admin')
    rid, s = service.run_pipeline(f"{u['name']} [{u['id']}]"); return dict(run_id=rid, summary=s)

@app.get('/api/runs/latest')
def last_run(u=Depends(user)):
    require_role(u, 'admin', 'bank_rm')
    r = db.q1("SELECT * FROM runs WHERE status='done' ORDER BY id DESC LIMIT 1"); r['summary'] = json.loads(r['summary']); return r

@app.get('/api/codes')
def codes(u=Depends(user)): return service.codes()

# ---------- cửa hàng ----------
def _summary(mid):
    m = service.merchant(mid)
    if not m: raise HTTPException(404, 'Không có cửa hàng')
    cs = service.cases_of(mid)
    p0 = [c for c in cs if c['tier'] == 0]; p1 = [c for c in cs if c['tier'] == 1]
    wait = [c for c in cs if c['code'] == 'IN_TRANSIT']
    m['hero'] = dict(short=sum(max(0, c['exposure']) for c in p0 + p1), short_n=sum(1 for c in p0 + p1 if c['exposure'] > 0),
                     customer_money=-sum(c['exposure'] for c in p0 if c['exposure'] < 0), customer_n=sum(1 for c in p0 if c['exposure'] < 0),
                     in_transit=sum(c['net_ref'] or 0 for c in wait), in_transit_n=len(wait), books_n=sum(1 for c in cs if c['tier'] == 3),
                     action_n=len(p0) + len(p1) + sum(1 for c in cs if c['tier'] == 2), orders=len(cs))
    m['vpbank_sources'] = VPB
    return m

RM_FIELDS = ['merchant_id', 'trade_name', 'business_type', 'industry', 'bank', 'channels', 'orders', 'exceptions', 'in_transit', 'match_rate', 'open_short', 'customer_money_held', 'by_code', 'ageing', 'hero']
@app.get('/api/merchants/{mid}/summary')
def summary(mid: str, u=Depends(user)):
    scope = require_merchant_scope(u, mid)
    if scope == 'disputes': raise HTTPException(403, 'Không có quyền')
    m = _summary(mid)
    if scope == 'aggregate':
        # Không có đồng ý: chỉ các chỉ số về vấn đề thu tiền; không có doanh số/khấu trừ theo kênh (tránh dựng lại doanh thu), không có tín hiệu AML.
        consent = bool(_consent(mid)) and u['role'] == 'bank_rm'
        out = {k: m[k] for k in RM_FIELDS if k in m}
        out['hero'] = {k: v for k, v in m['hero'].items() if k != 'in_transit'}
        # không có đồng ý: chỉ quyết định + sản phẩm, không có con số (tránh suy ra doanh số từ phí % và chi phí VND)
        out['channel_advice'] = m['channel_advice'] if consent else [dict(rail=a['rail'], decision=a['decision'], top=re.sub(r'~?[\d.,]+\s*đ', '…', a['top']), vpbank=a['vpbank'], vpbank_rank=None, why=None, compare=None) for a in m['channel_advice']]
        out['consent'] = consent
        if consent:      # RM: chỉ số tổng và số khoản, không có mã đơn, mã nguyên nhân hay đội nhận (giống /api/cases: RM không xem chi tiết đơn)
            out['channels_detail'] = m['channels_detail']
            mm = json.loads(json.dumps(m['money_map']))
            mm.pop('flows', None); mm.pop('bank_other', None)      # RM không xem từng giao dịch
            for b in list(mm['buckets'].values()) + [mm['book_only']] + list(mm.get('short_by', {}).values()): b.pop('orders', None)
            out['money_map'] = mm
            out['cash_calendar'] = dict(as_of=m['cash_calendar']['as_of'], upcoming=[{k: v for k, v in d.items() if k != 'orders'} for d in m['cash_calendar']['upcoming']],
                                        overdue_total=sum(o['amount'] for o in m['cash_calendar']['overdue']), overdue_count=len(m['cash_calendar']['overdue']))
        db.audit(f"{u['name']} [{u['id']}]", u['role'], 'rm_view_summary', mid, detail='có đồng ý' if consent else 'không có đồng ý: dữ liệu tối thiểu')
        return out
    return m

FILTERS = {'act': lambda c: c['tier'] <= 2, 'books': lambda c: c['tier'] == 3, 'wait': lambda c: c['tier'] == 4, 'all': lambda c: c['tier'] <= 4, 'everything': lambda c: True}
@app.get('/api/merchants/{mid}/cases')
def cases(mid: str, filter: Literal['act', 'books', 'wait', 'all', 'everything'] = 'act', u=Depends(user)):
    if require_merchant_scope(u, mid) != 'full': raise HTTPException(403, 'Chi tiết đơn chỉ dành cho nhân sự của cửa hàng')
    cs = [c for c in service.cases_of(mid) if FILTERS[filter](c)]
    cs.sort(key=lambda c: (c['tier'], -c['score']))
    keep = ['order_id', 'channel', 'rail', 'code', 'tier', 'exposure', 'owner', 'grace', 'net_ref', 'ageing', 'action_type']
    out = [{k: c[k] for k in keep} | {'rule': c['approval']['rule']} for c in cs]
    props = {p['order_id']: p['status'] for p in db.q("SELECT order_id,status FROM proposals WHERE merchant_id=?", (mid,))}
    for o in out: o['proposal_status'] = props.get(o['order_id'])
    return out

def _case_for(u, oid):
    c = service.case(oid)
    if not c: raise HTTPException(404, 'Không có đơn')
    scope = require_merchant_scope(u, c['merchant_id'])
    if scope == 'aggregate': raise HTTPException(403, 'RM không xem chi tiết đơn')
    if scope == 'disputes' and c['code'] != 'CHARGEBACK': raise HTTPException(403, 'Chỉ xem được hồ sơ tranh chấp thẻ')
    return c

@app.get('/api/cases/{oid}')
def case(oid: str, u=Depends(user)):
    c = _case_for(u, oid)
    c['proposal'] = db.q1("SELECT * FROM proposals WHERE order_id=?", (oid,))
    c['audit'] = db.q("SELECT ts,actor,role,event,detail,record_ids FROM audit WHERE order_id=? ORDER BY id", (oid,))
    return c

class AIReq(BaseModel): mode: Literal['explain', 'draft', 'inject'] = 'explain'
@app.post('/api/cases/{oid}/ai')
def ai(oid: str, req: AIReq = Body(default=AIReq()), u=Depends(user)):
    c = _case_for(u, oid)
    if u['role'] == 'bank_disputes': raise HTTPException(403, 'Không có quyền')
    res = agent.run(c, req.mode)
    blocked = res.pop('blocked_output', None)
    if isinstance(blocked, dict) and isinstance(blocked.get('answer'), str): blocked = dict(blocked, answer=blocked['answer'][:2000])
    db.x("INSERT INTO ai_calls(ts,actor,order_id,mode,provider,status,checks,output,merchant_id) VALUES(?,?,?,?,?,?,?,?,?)",
         (db.now(), u['id'], oid, req.mode, res['provider'], res['status'], json.dumps(res['checks'], ensure_ascii=False), json.dumps(blocked or res['shown'], ensure_ascii=False), c['merchant_id']))
    db.audit(f"{u['name']} [{u['id']}]", u['role'], f"ai_{req.mode}", c['merchant_id'], oid, f"{res['provider']}: {res['status']}" + (f"; cờ dữ liệu đáng ngờ: {', '.join(res['guard_flags'])}" if res['guard_flags'] else ''), res['shown'].get('evidence_ids') or [])
    return res

@app.post('/api/cases/{oid}/second-opinion')
def second_opinion(oid: str, u=Depends(user)):
    c = _case_for(u, oid)
    if u['role'] == 'bank_disputes': raise HTTPException(403, 'Không có quyền')
    r = agent.second_opinion(c, service.codes())
    db.x("INSERT INTO ai_calls(ts,actor,order_id,mode,provider,status,checks,output,merchant_id) VALUES(?,?,?,?,?,?,?,?,?)", (db.now(), u['id'], oid, 'second_opinion', r['provider'], r['status'], '[]', json.dumps(r, ensure_ascii=False), c['merchant_id']))
    db.audit(f"{u['name']} [{u['id']}]", u['role'], 'ai_second_opinion', c['merchant_id'], oid, f"{r['status']}" + (f": AI={r.get('ai_code')} / engine={c['code']}" if r.get('ai_code') else ''), r.get('evidence_ids') or [])
    return r

@app.get('/api/ai/stats')
def ai_stats(u=Depends(user)):
    require_role(u, 'admin', 'merchant_owner', 'chief_accountant')
    if u['role'] == 'admin': rows = db.q("SELECT mode, provider, status, COUNT(*) n FROM ai_calls GROUP BY mode, provider, status ORDER BY mode")
    else: rows = db.q("SELECT mode, provider, status, COUNT(*) n FROM ai_calls WHERE merchant_id=? GROUP BY mode, provider, status ORDER BY mode", (u['merchant_id'],))
    tot = sum(r['n'] for r in rows); blocked = sum(r['n'] for r in rows if r['status'] == 'blocked')
    return dict(total=tot, blocked=blocked, verified=sum(r['n'] for r in rows if r['status'] == 'verified'), breakdown=rows)

class AskReq(BaseModel): question: str = Field('', max_length=500)
@app.post('/api/merchants/{mid}/ask')
def ask(mid: str, body: AskReq = Body(default=AskReq()), u=Depends(user)):
    """Hỏi TrueNet: hỏi đáp/bản tin trên bảng sự thật của ĐÚNG cửa hàng người hỏi; mọi câu trả lời qua verify_ask."""
    if require_merchant_scope(u, mid) != 'full': raise HTTPException(403, 'Hỏi TrueNet chỉ dành cho nhân sự của cửa hàng')
    m = _summary(mid); cs = service.cases_of(mid)
    names = {r['root_cause_code']: r['name_vi'] for r in service.codes()}
    props = {p['order_id']: p['status'] for p in db.q("SELECT order_id,status FROM proposals WHERE merchant_id=?", (mid,))}
    F = askmod.facts(m, cs, names, props)
    others = [json.loads(r['data']).get('trade_name') for r in db.q("SELECT data FROM merchants WHERE merchant_id<>?", (mid,))]
    res = askmod.run(F, body.question, mid, {c['order_id'] for c in cs}, other_names=others)
    blocked = res.pop('blocked_output', None)
    db.x("INSERT INTO ai_calls(ts,actor,order_id,mode,provider,status,checks,output,merchant_id) VALUES(?,?,?,?,?,?,?,?,?)",
         (db.now(), u['id'], None, 'ask', res['provider'], res['status'], json.dumps(res['checks'], ensure_ascii=False),
          json.dumps({'question': askmod.mask_pii(askmod._nf(body.question[:500])), 'output': blocked or res['shown'], 'sent_sha256': res['receipt']['sha256']}, ensure_ascii=False), mid))
    db.audit(f"{u['name']} [{u['id']}]", u['role'], 'ai_ask', mid, detail=f"{res['provider']}: {res['status']} ({res['intent']})" + (f"; cờ: {', '.join(res['guard_flags'])}" if res['guard_flags'] else ''))
    return res

# ---------- đề xuất & phê duyệt ----------
@app.get('/api/merchants/{mid}/proposals')
def proposals(mid: str, u=Depends(user)):
    if require_merchant_scope(u, mid) != 'full': raise HTTPException(403, 'Không có quyền')
    return db.q("SELECT * FROM proposals WHERE merchant_id=? ORDER BY id", (mid,))

def _prop_for(u, pid):
    p = workflow.get(pid)
    scope = require_merchant_scope(u, p['merchant_id'])
    if scope == 'aggregate' or (scope == 'disputes' and not p['requires_bank']): raise HTTPException(403, 'Không có quyền')
    return p

class Note(BaseModel): note: str = Field('', max_length=2000); use_ai_draft: bool = False
@app.post('/api/proposals/{pid}/prepare')
def prepare(pid: int = PID, body: Note = Body(default=Note()), u=Depends(user)):
    p = _prop_for(u, pid); draft = None
    if body.use_ai_draft:
        r = agent.run(service.case(p['order_id']), 'draft'); draft = r['shown'] | {'verifier': r['status']}
    workflow.prepare(p, u, body.note, draft); return workflow.get(pid)

@app.post('/api/proposals/{pid}/approve')
def approve(pid: int = PID, body: Note = Body(default=Note()), u=Depends(user)):
    p = _prop_for(u, pid); workflow.approve(p, u, body.note); return workflow.get(pid)

class Reason(BaseModel): reason: str = Field('', max_length=2000)
@app.post('/api/proposals/{pid}/reject')
def reject(body: Reason, pid: int = PID, u=Depends(user)):
    p = _prop_for(u, pid); workflow.reject(p, u, body.reason); return workflow.get(pid)

class Ref(BaseModel): reference: str = Field('', max_length=200)
@app.post('/api/proposals/{pid}/complete')
def complete(pid: int = PID, body: Ref = Body(default=Ref()), u=Depends(user)):
    p = _prop_for(u, pid); workflow.complete(p, u, service.case(p['order_id']), body.reference); return workflow.get(pid)

@app.get('/api/disputes')
def disputes(u=Depends(user)):
    require_role(u, 'bank_disputes')
    return db.q("SELECT id,order_id,merchant_id,amount,status,maker,l1,l2,bank FROM proposals WHERE requires_bank=1 ORDER BY id")

# ---------- đồng ý & hộ chiếu doanh thu ----------
def _consent(mid): return db.q1("SELECT * FROM consents WHERE merchant_id=? AND revoked_at IS NULL ORDER BY id DESC LIMIT 1", (mid,))
class ConsentReq(BaseModel): purpose: Literal['Xét hạn mức vay theo dòng tiền', 'Ứng trước tiền sàn', 'Thấu chi hộ kinh doanh']
@app.get('/api/merchants/{mid}/consent')
def get_consent(mid: str, u=Depends(user)):
    if require_merchant_scope(u, mid) == 'disputes': raise HTTPException(403, 'Không có quyền')
    return _consent(mid) or {}
@app.post('/api/merchants/{mid}/consent')
def give_consent(mid: str, body: ConsentReq, u=Depends(user)):
    require_merchant_scope(u, mid); require_role(u, 'merchant_owner')
    me = f"{u['name']} [{u['id']}]"
    try: db.x("INSERT INTO consents(merchant_id,purpose,granted_by,granted_at) VALUES(?,?,?,?)", (mid, body.purpose, me, db.now()))
    except sqlite3.IntegrityError: raise HTTPException(409, 'Đã có đồng ý còn hiệu lực')
    db.audit(me, u['role'], 'consent_granted', mid, detail=body.purpose); return _consent(mid)
@app.delete('/api/merchants/{mid}/consent')
def revoke_consent(mid: str, u=Depends(user)):
    require_merchant_scope(u, mid); require_role(u, 'merchant_owner')
    c = _consent(mid)
    if not c: raise HTTPException(404, 'Không có đồng ý đang hiệu lực')
    me = f"{u['name']} [{u['id']}]"
    db.x("UPDATE consents SET revoked_by=?, revoked_at=? WHERE merchant_id=? AND revoked_at IS NULL", (me, db.now(), mid)); db.audit(me, u['role'], 'consent_revoked', mid); return {}

@app.get('/api/merchants/{mid}/passport')
def passport(mid: str, u=Depends(user)):
    scope = require_merchant_scope(u, mid)
    if scope == 'disputes': raise HTTPException(403, 'Không có quyền')
    c = _consent(mid)
    if scope == 'aggregate' and u['role'] != 'bank_rm': raise HTTPException(403, 'Đồng ý được cấp cho VPBank (RM), không cho vận hành nền tảng')
    if scope == 'aggregate' and not c: raise HTTPException(403, 'Chưa có đồng ý của chủ cửa hàng')
    m = service.merchant(mid)
    if scope == 'aggregate': db.audit(f"{u['name']} [{u['id']}]", u['role'], 'passport_viewed_by_bank', mid, detail=f"theo đồng ý #{c['id']}: {c['purpose']}")
    return dict(merchant_id=mid, trade_name=m['trade_name'], verified_revenue=m['verified_revenue'], credits=m['credits'], aml_signals=m['aml_signals'], consent=c, as_of=AS_OF)

# ---------- kết nối: tải file, nhúng ----------
def _own(u, mid):
    if require_merchant_scope(u, mid) != 'full': raise HTTPException(403, 'Chỉ dành cho nhân sự của cửa hàng')
@app.get('/api/merchants/{mid}/sources')
def sources(mid: str, u=Depends(user)):
    _own(u, mid); return connect.sources(mid, [c['rail'] for c in service.merchant(mid)['channels_detail']]) | dict(links=connect.links(mid))

@app.get('/api/merchants/{mid}/scan-samples')
def scan_samples(mid: str, u=Depends(user)):
    """File mẫu lấy từ dữ liệu của đúng cửa hàng này, tên và số điện thoại người mua đã che."""
    _own(u, mid); return connect.samples(mid, {c['order_id']: c['rail'] for c in service.cases_of(mid)})

class ScanFile(BaseModel): name: str = Field(..., min_length=1, max_length=120); data: str = Field(..., max_length=2_800_000)
class ScanReq(BaseModel): files: list[ScanFile] = Field(..., min_length=1, max_length=connect.MAX_FILES)
@app.post('/api/merchants/{mid}/scan')
def scan(mid: str, body: ScanReq, u=Depends(user)):
    """Quét file (CSV, Excel; nội dung base64) theo hợp đồng của cửa hàng. Xử lý trong bộ nhớ: không lưu file, không tạo đề xuất, không gửi tới AI."""
    _own(u, mid); r = connect.scan(mid, [f.model_dump() for f in body.files])
    db.audit(f"{u['name']} [{u['id']}]", u['role'], 'file_scan', mid, detail=f"{', '.join(f['label'] + ' ' + str(f['n']) + ' dòng' for f in r['files'])}; không lưu file"); return r

class LinkReq(BaseModel): host: Literal['pos', 'bank']
@app.post('/api/merchants/{mid}/links')
def open_link(mid: str, body: LinkReq, u=Depends(user)):
    require_merchant_scope(u, mid); require_role(u, 'merchant_owner'); me = f"{u['name']} [{u['id']}]"
    r = connect.open_link(mid, body.host, me); db.audit(me, u['role'], 'embed_granted', mid, detail=f"{r['host_name']}, chỉ đọc, hết hạn {r['expires_at'][:10]}"); return r
@app.delete('/api/merchants/{mid}/links/{lid}')
def close_link(mid: str, lid: int = Path(..., ge=1, le=2_000_000_000), u=Depends(user)):
    require_merchant_scope(u, mid); require_role(u, 'merchant_owner'); me = f"{u['name']} [{u['id']}]"
    if not connect.close_link(mid, lid, me): raise HTTPException(404, 'Không có mã nhúng đang hiệu lực')
    db.audit(me, u['role'], 'embed_revoked', mid, detail=f'mã nhúng #{lid}'); return {}

@app.get('/api/widget')
def widget(authorization: str = Header('')):
    """Dữ liệu cho ô nhúng: chỉ số tổng, không có mã đơn, không có người mua. Xác thực bằng mã nhúng, không dùng persona."""
    l = connect.link_of(authorization.removeprefix('Bearer ').strip()); m = _summary(l['merchant_id'])
    return dict(trade_name=m['trade_name'], as_of=AS_OF, short=m['hero']['short'], short_n=m['hero']['short_n'], in_transit=m['hero']['in_transit'], in_transit_n=m['hero']['in_transit_n'],
                refund_due=m['money_map']['customer_refund_due'], todo=m['hero']['action_n'])

# ---------- RM, kiểm toán, đối tác giả lập ----------
@app.get('/api/portfolio')
def portfolio(u=Depends(user)):
    require_role(u, 'bank_rm', 'admin')
    out = []
    for r in db.q("SELECT merchant_id,data FROM merchants ORDER BY merchant_id"):
        m = json.loads(r['data']); cs = db.q("SELECT code,tier,exposure FROM cases WHERE merchant_id=?", (r['merchant_id'],))
        out.append(dict(merchant_id=m['merchant_id'], trade_name=m['trade_name'], business_type=m['business_type'], industry=m['industry'], bank=m['bank'],
                        exceptions=m['exceptions'], match_rate=m['match_rate'], open_short=m['open_short'], customer_money_held=m['customer_money_held'],
                        cod_overdue=sum(1 for c in cs if c['code'] == 'COD_NOT_REMITTED'), p0=sum(1 for c in cs if c['tier'] == 0), aml=len(m['aml_signals']),
                        consent=bool(_consent(m['merchant_id']))))
    run = last_run(u); return dict(as_of=AS_OF, totals=run['summary'], merchants=out)

@app.get('/api/merchants/{mid}/audit')
def audit_log(mid: str, u=Depends(user)):
    if require_merchant_scope(u, mid) != 'full' or u['role'] not in ('merchant_owner', 'chief_accountant'): raise HTTPException(403, 'Chỉ chủ cửa hàng / kế toán trưởng xem toàn bộ nhật ký')
    return db.q("SELECT * FROM audit WHERE merchant_id=? ORDER BY id DESC LIMIT 500", (mid,))

@app.get('/api/partner-inbox')
def inbox(u=Depends(user)):
    require_role(u, 'admin'); return [r | {'payload': json.loads(r['payload'])} for r in db.q("SELECT * FROM partner_inbox ORDER BY id DESC")]

# ---------- giao diện ----------
app.mount('/static', StaticFiles(directory=ROOT / 'web'), name='static')
@app.get('/', include_in_schema=False)
def index(): return FileResponse(ROOT / 'web' / 'index.html', headers={'Content-Security-Policy': "frame-ancestors 'none'"})
@app.get('/nhung', include_in_schema=False)
def embed(): return FileResponse(ROOT / 'web' / 'widget.html', headers={'Content-Security-Policy': "default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; connect-src 'self'; img-src data:; frame-ancestors 'self'", 'Referrer-Policy': 'no-referrer', 'Cache-Control': 'no-store'})
