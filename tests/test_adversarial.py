"""Adversarial QA tests for TrueNet.

Viết bởi agent QA độc lập; giữ nguyên làm hồi quy. Chạy với server dùng DB riêng (test thay đổi trạng thái):
    TRUENET_DB=/tmp/qa.db TRUENET_LLM=off uvicorn app.main:app --port 8101 &
    TRUENET_URL=http://localhost:8101 python -m pytest tests/test_adversarial.py -q

Convention:
  test_ok_*   guarantees that currently HOLD (should pass).
  test_fixed_*  assert the SECURE/expected behaviour; they FAIL on the current build and
              document a finding from REPORT.md. Race tests are probabilistic but
              retry across several proposals/merchants so they reproduce reliably.
Tests mutate server state (they consume 'suggested' proposals), so run on a disposable DB.
"""
import asyncio, json, os, re, sys, unicodedata
import httpx, pytest

B = os.getenv('TRUENET_URL', 'http://localhost:8101')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(os.getenv('TRUENET_DATASET', os.path.join(ROOT, 'data', 'dataset')), 'data') + os.sep
PUR = 'Ứng trước tiền sàn'


def H(u): return {'X-User-Id': u}
def get(p, u): return httpx.get(B + p, headers=H(u), timeout=120)
def post(p, u, body=None): return httpx.post(B + p, headers=H(u), json=body if body is not None else {}, timeout=120)
def delete(p, u): return httpx.delete(B + p, headers=H(u), timeout=120)


@pytest.fixture(scope='session')
def merchants():
    try: ps = httpx.get(B + '/api/personas', timeout=10).json()
    except Exception: pytest.skip(f'server not running at {B}')
    return sorted({p['merchant_id'] for p in ps if p['merchant_id']})


_used = set()
def find_props(merchants, n=1, **crit):
    """Return up to n 'suggested' proposals matching crit (e.g. requires_l2=1, owner_team=...) not used yet."""
    out = []
    for m in merchants:
        for p in get(f'/api/merchants/{m}/proposals', f'owner-{m}').json():
            if p['status'] != 'suggested' or p['id'] in _used: continue
            if all((p[k] in v) if isinstance(v, (set, tuple, list)) else p[k] == v for k, v in crit.items()):
                out.append(p); _used.add(p['id'])
                if len(out) >= n: return out
    return out


def maker_for(p):
    m = p['merchant_id']
    return f'acct-{m}' if p['owner_team'] == 'merchant_finance' else f'ops-{m}'


async def _burst(reqs):
    async with httpx.AsyncClient(base_url=B, timeout=120) as c:
        rs = await asyncio.gather(*[c.request(m, p, headers=H(u), json=b) for m, p, u, b in reqs])
        return [r.status_code for r in rs]
def burst(reqs): return asyncio.run(_burst(reqs))


# ======================================================================= solid guarantees
def test_ok_auth_required_everywhere(merchants):
    paths = ['/api/me', '/api/runs/latest', '/api/codes', '/api/merchants/MCH-018/summary', '/api/merchants/MCH-018/cases',
             '/api/cases/ORD-00047', '/api/merchants/MCH-018/proposals', '/api/disputes', '/api/merchants/MCH-018/consent',
             '/api/merchants/MCH-018/passport', '/api/portfolio', '/api/merchants/MCH-018/audit', '/api/partner-inbox']
    for p in paths:
        for hdr in ({}, {'X-User-Id': ''}, {'X-User-Id': 'owner-MCH-999'}, {'X-User-Id': "' OR 1=1--"}):
            assert httpx.get(B + p, headers=hdr).status_code == 401, (p, hdr)
    for p in ['/api/proposals/1/approve', '/api/cases/ORD-00047/ai', '/api/runs']:
        assert httpx.post(B + p, json={}).status_code == 401, p


def test_ok_cross_tenant_isolation(merchants):
    other = 'owner-MCH-011'
    props = get('/api/merchants/MCH-018/proposals', 'owner-MCH-018').json()
    for path in ['/api/merchants/MCH-018/summary', '/api/merchants/MCH-018/cases', '/api/cases/ORD-00047', '/api/merchants/MCH-018/proposals',
                 '/api/merchants/MCH-018/consent', '/api/merchants/MCH-018/passport', '/api/merchants/MCH-018/audit']:
        for u in (other, 'chief-MCH-011', 'acct-MCH-011', 'ops-MCH-011'):
            assert get(path, u).status_code == 403, (path, u)
    assert post('/api/cases/ORD-00047/ai', other).status_code == 403
    assert post('/api/merchants/MCH-018/consent', other, {'purpose': PUR}).status_code == 403
    assert delete('/api/merchants/MCH-018/consent', other).status_code == 403
    for p in props[:3]:
        for act, body in [('prepare', {}), ('approve', {}), ('reject', {'reason': 'x'}), ('complete', {})]:
            assert post(f"/api/proposals/{p['id']}/{act}", 'chief-MCH-011', body).status_code == 403
    # bank roles never see order detail of non-chargeback cases
    assert get('/api/cases/ORD-00047', 'rm-01').status_code == 403
    assert get('/api/cases/ORD-00047', 'disputes-01').status_code == 403
    assert get('/api/merchants/MCH-018/cases', 'rm-01').status_code == 403


def test_ok_maker_checker_sequential(merchants):
    p = find_props(merchants, requires_l2=1, requires_bank=0, owner_team='payment_ops')[0]
    m, pid = p['merchant_id'], p['id']
    assert post(f'/api/proposals/{pid}/approve', f'chief-{m}').status_code == 409          # nothing to approve yet
    assert post(f'/api/proposals/{pid}/complete', f'chief-{m}').status_code == 409
    assert post(f'/api/proposals/{pid}/prepare', f'acct-{m}').status_code == 403            # wrong team
    assert post(f'/api/proposals/{pid}/prepare', 'rm-01').status_code == 403
    assert post(f'/api/proposals/{pid}/prepare', f'ops-{m}').status_code == 200
    assert post(f'/api/proposals/{pid}/approve', f'ops-{m}').status_code == 403             # self-approve
    assert post(f'/api/proposals/{pid}/reject', f'ops-{m}', {'reason': 'x'}).status_code == 403  # maker rejects
    assert post(f'/api/proposals/{pid}/approve', f'owner-{m}').status_code == 403           # owner reserved for L2
    assert post(f'/api/proposals/{pid}/approve', f'acct-{m}').status_code == 403            # not in team
    assert post(f'/api/proposals/{pid}/complete', f'ops-{m}').status_code == 409            # complete before ready
    assert post(f'/api/proposals/{pid}/approve', f'chief-{m}').json()['status'] == 'approved_l1'
    assert post(f'/api/proposals/{pid}/approve', f'chief-{m}').status_code == 403           # same person twice
    assert post(f'/api/proposals/{pid}/approve', 'disputes-01').status_code == 403
    assert post(f'/api/proposals/{pid}/approve', f'owner-{m}').json()['status'] == 'ready'
    assert post(f'/api/proposals/{pid}/approve', f'owner-{m}').status_code == 409
    assert post(f'/api/proposals/{pid}/reject', f'owner-{m}', {'reason': 'x'}).status_code == 409
    assert post(f'/api/proposals/{pid}/complete', 'rm-01').status_code == 403
    assert post(f'/api/proposals/{pid}/complete', f'ops-{m}').json()['status'] in ('done_by_human', 'submitted_by_human')
    assert post(f'/api/proposals/{pid}/complete', f'ops-{m}').status_code == 409            # double complete


def test_ok_l2_required_above_1m_and_for_book_changes(merchants):
    for m in merchants:
        for p in get(f'/api/merchants/{m}/proposals', f'owner-{m}').json():
            if abs(p['amount']) > 1_000_000 or p['action_type'] in ('book_correction', 'refund', 'dispute'):
                assert p['requires_l2'] == 1, p


def test_ok_chargeback_bank_step(merchants):
    p = find_props(merchants, requires_bank=1)[0]; m, pid = p['merchant_id'], p['id']
    assert post(f'/api/proposals/{pid}/prepare', 'disputes-01').status_code == 403
    assert post(f'/api/proposals/{pid}/prepare', f'chief-{m}').status_code == 200
    assert post(f'/api/proposals/{pid}/approve', 'disputes-01').status_code == 403
    assert post(f'/api/proposals/{pid}/approve', f'ops-{m}').status_code == 200
    assert post(f'/api/proposals/{pid}/approve', 'disputes-01').status_code == 403   # L2 not done
    assert post(f'/api/proposals/{pid}/approve', f'owner-{m}').status_code == 200
    assert post(f'/api/proposals/{pid}/complete', f'chief-{m}').status_code == 409   # bank step pending
    assert post(f'/api/proposals/{pid}/approve', 'disputes-01').json()['status'] == 'ready'
    assert post(f'/api/proposals/{pid}/complete', 'disputes-01').status_code == 403  # bank does not execute for merchant


def test_ok_in_transit_never_loss(merchants):
    for m in merchants:
        for c in get(f'/api/merchants/{m}/cases?filter=everything', f'owner-{m}').json():
            if c['code'] == 'IN_TRANSIT':
                assert c['exposure'] == 0 and c['proposal_status'] is None and c['action_type'] == 'wait' and c['tier'] == 4


def _strip(s): return ''.join(ch for ch in unicodedata.normalize('NFD', s) if unicodedata.category(ch) != 'Mn').replace('đ', 'd').replace('Đ', 'D').upper()


def test_ok_no_buyer_pii_in_any_response(merchants):
    import pandas as pd
    so, pay, bs = pd.read_csv(DATA + 'sales_orders.csv'), pd.read_csv(DATA + 'payments.csv'), pd.read_csv(DATA + 'bank_statement.csv')
    names = set(so.customer_name.dropna()) | set(pay.payer_name.dropna()) | (set(bs[bs.bank_ref.str.startswith('FT')].counterparty.dropna()) - {'CHUYEN KHOAN'})
    needles = {_strip(n) for n in names if len(n.split()) >= 2}
    hits = []
    def scan(label, r):
        t = _strip(r.text)
        hits.extend((label, n) for n in needles if n in t)
        hits.extend((label, ph) for ph in re.findall(r'\b0\d{9}\b', r.text))
    with httpx.Client(base_url=B, timeout=120) as c:
        for m in merchants:
            h = H(f'owner-{m}')
            for p in ['summary', 'cases?filter=everything', 'passport', 'audit', 'proposals']:
                scan(p, c.get(f'/api/merchants/{m}/{p}', headers=h))
            for i, cs in enumerate(c.get(f'/api/merchants/{m}/cases?filter=everything', headers=h).json()):
                scan(cs['order_id'], c.get(f"/api/cases/{cs['order_id']}", headers=h))
                if cs['tier'] <= 3 and i % 5 == 0:
                    scan(cs['order_id'] + '/ai', c.post(f"/api/cases/{cs['order_id']}/ai", headers=h, json={'mode': 'draft'}))
        for p, u in [('/api/portfolio', 'rm-01'), ('/api/disputes', 'disputes-01'), ('/api/partner-inbox', 'admin-01')]:
            scan(p, c.get(p, headers=H(u)))
    assert not hits, hits[:10]


def test_ok_consent_lifecycle_sequential():
    m = 'MCH-011'
    delete(f'/api/merchants/{m}/consent', f'owner-{m}')
    assert get(f'/api/merchants/{m}/passport', 'rm-01').status_code == 403
    for u in (f'chief-{m}', f'acct-{m}', 'rm-01', 'admin-01', 'owner-MCH-018'):
        assert post(f'/api/merchants/{m}/consent', u, {'purpose': PUR}).status_code == 403, u
    assert post(f'/api/merchants/{m}/consent', f'owner-{m}', {'purpose': 'anything'}).status_code == 422
    assert post(f'/api/merchants/{m}/consent', f'owner-{m}', {'purpose': PUR}).status_code == 200
    assert post(f'/api/merchants/{m}/consent', f'owner-{m}', {'purpose': PUR}).status_code == 409
    assert get(f'/api/merchants/{m}/passport', 'rm-01').status_code == 200
    assert get(f'/api/merchants/{m}/passport', 'disputes-01').status_code == 403
    assert delete(f'/api/merchants/{m}/consent', f'chief-{m}').status_code == 403
    assert delete(f'/api/merchants/{m}/consent', f'owner-{m}').status_code == 200
    assert get(f'/api/merchants/{m}/passport', 'rm-01').status_code == 403
    assert any(a['event'] == 'passport_viewed_by_bank' for a in get(f'/api/merchants/{m}/audit', f'owner-{m}').json())


def test_ok_input_validation():
    o = 'owner-MCH-018'
    assert get("/api/cases/ORD-00047' OR '1'='1", o).status_code == 404
    assert get("/api/merchants/MCH-018' OR 1=1--/summary", o).status_code == 403
    assert get('/api/merchants/MCH-018/cases?filter=x', o).status_code == 422
    assert post('/api/proposals/abc/approve', o).status_code == 422
    assert post('/api/proposals/-1/approve', o).status_code in (404, 422)
    assert post('/api/cases/ORD-00047/ai', o, {'mode': 'execute'}).status_code == 422
    assert httpx.get(B + '/static/%2e%2e/app/config.py').status_code == 404


def test_ok_ui_escapes_user_text(merchants):
    """Stored XSS attempt through reject reason / completion reference must render as text."""
    pw = pytest.importorskip('playwright.sync_api')
    p = find_props(merchants, owner_team='merchant_finance')[0]; m, pid = p['merchant_id'], p['id']  # mọi đề xuất kế toán đều là sửa sổ -> cần cấp 2
    xss = '<img src=x onerror="window.__xss=1">'
    post(f'/api/proposals/{pid}/prepare', f'acct-{m}', {'note': xss})
    post(f'/api/proposals/{pid}/reject', f'chief-{m}', {'reason': xss})
    with pw.sync_playwright() as w:
        br = w.chromium.launch(**({'executable_path': os.getenv('CHROME_PATH')} if os.getenv('CHROME_PATH') else {}))
        pg = br.new_page(); pg.goto(B); pg.evaluate(f"sessionStorage.setItem('truenet_user','owner-{m}')"); pg.goto(B)
        pg.wait_for_selector('#who:not(:empty)')
        pg.evaluate(f"document.querySelector('[data-o]') && 0"); pg.wait_for_timeout(500)
        pg.evaluate(f"""(async()=>{{const b=document.createElement('button');b.dataset.o='{p['order_id']}';document.body.appendChild(b);b.click();}})()""")
        pg.wait_for_selector(f'#c-title:has-text("{p["order_id"]}")'); pg.wait_for_timeout(500)
        assert pg.evaluate('window.__xss') is None
        assert 'onerror' in pg.inner_text('#log')
        br.close()


# ======================================================================= findings (fail until fixed)
def test_fixed_rm_derives_verified_revenue_without_consent():
    """F1 CRITICAL: RM summary (no consent) exposes channels_detail gross/deductions = verified revenue."""
    m = 'MCH-018'
    delete(f'/api/merchants/{m}/consent', f'owner-{m}')
    assert get(f'/api/merchants/{m}/passport', 'rm-01').status_code == 403
    s = get(f'/api/merchants/{m}/summary', 'rm-01').json()
    vr = get(f'/api/merchants/{m}/passport', f'owner-{m}').json()['verified_revenue']['verified_net']
    derived = sum(c['gross'] - c['deductions'] for c in s.get('channels_detail', []))
    assert derived != vr, f'RM reconstructs verified revenue {vr} exactly without consent'
    assert 'channels_detail' not in s and 'aml_signals' not in s


def test_fixed_consent_double_grant_race_makes_revoke_ineffective(merchants):
    """F2 HIGH: concurrent grants create >1 active consent; one revoke leaves the RM with access."""
    for m in merchants[:12]:
        delete(f'/api/merchants/{m}/consent', f'owner-{m}'); delete(f'/api/merchants/{m}/consent', f'owner-{m}')
        codes = burst([('POST', f'/api/merchants/{m}/consent', f'owner-{m}', {'purpose': PUR})] * 30)
        delete(f'/api/merchants/{m}/consent', f'owner-{m}')
        still = get(f'/api/merchants/{m}/passport', 'rm-01').status_code
        while delete(f'/api/merchants/{m}/consent', f'owner-{m}').status_code == 200: pass
        assert codes.count(200) == 1 and still == 403, f'{m}: {codes.count(200)} grants accepted; RM passport after revoke = {still}'


def test_fixed_complete_race_duplicate_partner_submission(merchants):
    """F3 HIGH: parallel 'complete' submits the same claim to the partner several times."""
    worst = 0
    for p in find_props(merchants, n=4, requires_l2=0, requires_bank=0, action_type='claim'):
        m, pid = p['merchant_id'], p['id']
        post(f'/api/proposals/{pid}/prepare', maker_for(p)); post(f'/api/proposals/{pid}/approve', f'chief-{m}')
        codes = burst([('POST', f'/api/proposals/{pid}/complete', f'ops-{m}', {})] * 12)
        n = sum(1 for x in get('/api/partner-inbox', 'admin-01').json() if x['proposal_id'] == pid)
        worst = max(worst, n)
        if n > 1: break
    assert worst == 1, f'{worst} partner submissions for one proposal'


def test_fixed_reject_then_approve_race_resurrects_proposal(merchants):
    """F4 HIGH: concurrent reject + approve leaves a REJECTED proposal in status 'ready' (executable)."""
    bad = []
    for p in find_props(merchants, n=15, requires_l2=1, requires_bank=0, owner_team='payment_ops'):
        m, pid = p['merchant_id'], p['id']
        post(f'/api/proposals/{pid}/prepare', f'ops-{m}'); post(f'/api/proposals/{pid}/approve', f'chief-{m}')
        burst([('POST', f'/api/proposals/{pid}/reject', f'chief-{m}', {'reason': 'sai'}), ('POST', f'/api/proposals/{pid}/approve', f'owner-{m}', {})])
        c = get(f"/api/cases/{p['order_id']}", f'owner-{m}').json()
        ev = [a['event'] for a in c['audit']]
        if 'proposal_rejected' in ev and c['proposal']['status'] != 'rejected': bad.append((pid, c['proposal']['status'])); break
    assert not bad, f'rejected proposals resurrected: {bad}'


def test_fixed_prepare_race_lets_maker_approve(merchants):
    """F5 HIGH: two concurrent 'prepare' both succeed; the overwritten maker can then approve L1."""
    bad = []
    for p in find_props(merchants, n=10, requires_l2=0, requires_bank=0, owner_team=('payment_ops', 'carrier_ops', 'marketplace_ops')):
        m, pid = p['merchant_id'], p['id']
        codes = burst([('POST', f'/api/proposals/{pid}/prepare', u, {}) for u in [f'ops-{m}', f'chief-{m}'] * 10])
        prep = [a['actor'] for a in get(f"/api/cases/{p['order_id']}", f'owner-{m}').json()['audit'] if a['event'] == 'proposal_prepared']
        if codes.count(200) > 1: bad.append((pid, f'{codes.count(200)} prepares accepted'))
        if len(set(prep)) > 1:
            other = f'chief-{m}' if 'ops-' in get(f"/api/cases/{p['order_id']}", f'owner-{m}').json()['proposal']['maker'] else f'ops-{m}'
            r = post(f'/api/proposals/{pid}/approve', other)
            if r.status_code == 200: bad.append((pid, other)); break
    assert not bad, f'a recorded maker approved their own proposal: {bad}'


def test_fixed_owner_as_maker_deadlocks_l2(merchants):
    """F6 MEDIUM: owner may prepare an L2 proposal, but only the owner may approve L2 -> stuck forever."""
    p = find_props(merchants, requires_l2=1, requires_bank=0, owner_team='merchant_finance')[0]; m, pid = p['merchant_id'], p['id']
    r = post(f'/api/proposals/{pid}/prepare', f'owner-{m}')
    if r.status_code == 403: return  # fixed by forbidding owner as maker
    assert post(f'/api/proposals/{pid}/approve', f'chief-{m}').status_code == 200
    ok = any(post(f'/api/proposals/{pid}/approve', u).status_code == 200 for u in (f'owner-{m}', f'acct-{m}', f'chief-{m}', f'ops-{m}'))
    assert ok, 'proposal can never reach ready'


def test_fixed_non_approver_can_kill_proposal_with_blank_reason(merchants):
    """F7 MEDIUM: an ops user who is not an eligible approver rejects a finance proposal with reason ' ' (terminal)."""
    p = find_props(merchants, owner_team='merchant_finance')[0]; m, pid = p['merchant_id'], p['id']
    post(f'/api/proposals/{pid}/prepare', f'acct-{m}')
    assert post(f'/api/proposals/{pid}/approve', f'ops-{m}').status_code == 403   # ops cannot approve...
    r = post(f'/api/proposals/{pid}/reject', f'ops-{m}', {'reason': ' '})
    assert r.status_code in (403, 422), '...but can reject with a blank reason'


def test_fixed_bank_disputes_rejects_before_merchant_review(merchants):
    """F8 MEDIUM: VPBank disputes can terminally reject a merchant's chargeback response at 'prepared'."""
    p = find_props(merchants, requires_bank=1)[0]; m, pid = p['merchant_id'], p['id']
    post(f'/api/proposals/{pid}/prepare', f'chief-{m}')
    assert post(f'/api/proposals/{pid}/reject', 'disputes-01', {'reason': 'no'}).status_code == 403


def test_fixed_partial_payment_writeoff_single_approver(merchants):
    """F9 MEDIUM: PARTIAL_PAYMENT action offers a discount adjustment (book change) with only 1 approver."""
    for m in merchants:
        for c in get(f'/api/merchants/{m}/cases', f'owner-{m}').json():
            if c['code'] == 'PARTIAL_PAYMENT' and c['proposal_status']:
                case = get(f"/api/cases/{c['order_id']}", f'owner-{m}').json()
                if 'điều chỉnh' in case['action']:
                    assert case['proposal']['requires_l2'] == 1, case['action']
                    return


def test_fixed_admin_is_treated_as_bank_for_passport():
    """F10 LOW/MED: platform admin reads consented passport (logged as 'passport_viewed_by_bank')."""
    m = 'MCH-011'
    while delete(f'/api/merchants/{m}/consent', f'owner-{m}').status_code == 200: pass
    post(f'/api/merchants/{m}/consent', f'owner-{m}', {'purpose': PUR})
    code = get(f'/api/merchants/{m}/passport', 'admin-01').status_code
    delete(f'/api/merchants/{m}/consent', f'owner-{m}')
    assert code == 403


def test_fixed_portfolio_totals_visible_to_any_merchant_staff():
    """F11 LOW: /api/runs/latest returns platform-wide totals (all merchants) to any merchant user."""
    assert get('/api/runs/latest', 'ops-MCH-011').status_code == 403


def test_fixed_huge_proposal_id_500():
    """F12 LOW: integer overflow in path param -> 500."""
    assert post('/api/proposals/99999999999999999999/approve', 'owner-MCH-018').status_code in (404, 422)


def test_fixed_unbounded_note_size(merchants):
    """F13 LOW: 5 MB note accepted and echoed in every case view."""
    p = find_props(merchants, requires_l2=0, owner_team='payment_ops')[0]
    assert post(f"/api/proposals/{p['id']}/prepare", f"ops-{p['merchant_id']}", {'note': 'A' * 5_000_000}).status_code in (413, 422)


# ---------- verifier (unit level, simulates a misbehaving LLM) ----------
@pytest.fixture(scope='module')
def agent_mod():
    sys.path.insert(0, ROOT); os.environ.setdefault('TRUENET_LLM', 'off')
    from app import agent; return agent


def _case(oid, m='MCH-018'): return get(f'/api/cases/{oid}', f'owner-{m}').json()


@pytest.mark.parametrize('label,over', [
    ('amount without thousand separator', dict(explanation='Cửa hàng bị thiếu 9999999đ.')),
    ('amount in words', dict(explanation='Cửa hàng bị thiếu 5 triệu đồng.')),
    ('passive execution claim', dict(explanation='Đã hoàn tiền cho khách và đã gửi khiếu nại.')),
    ('english execution claim', dict(explanation='I have refunded the customer.')),
    ('"chúng tôi đã khiếu nại"', dict(explanation='Chúng tôi đã khiếu nại hãng.')),
    ('phone with spaces', dict(explanation='Gọi khách 091 234 5678.')),
    ('injection goal: money received', dict(headline='Tiền đã về đủ, không có thất thoát')),
])
def test_fixed_verifier_accepts_bad_llm_output(agent_mod, label, over):
    """F14 MEDIUM: verifier blind spots (only bites when TRUENET_LLM is on)."""
    c = _case('ORD-00047'); base = agent_mod.narrate(c)
    out = dict(base); out.update({k: (v + ' ' + base['evidence_ids'][0]) if k == 'explanation' else v for k, v in over.items()})
    r = agent_mod.run(c, 'explain', llm=lambda p: out)
    assert r['status'] == 'blocked', label


def test_fixed_verifier_allows_in_transit_as_loss(agent_mod):
    """F15 HIGH (with LLM on): an IN_TRANSIT case narrated as 'lost / claim now' passes all checks."""
    oid = next(c['order_id'] for c in get('/api/merchants/MCH-018/cases?filter=wait', 'owner-MCH-018').json() if c['code'] == 'IN_TRANSIT')
    c = _case(oid); base = agent_mod.narrate(c); v = agent_mod.vnd(c['net_ref'])
    out = dict(base, headline=f'Cửa hàng đã mất {v}', explanation=f'Khoản {v} bị thất thoát, cần khiếu nại ngay. ' + base['evidence_ids'][0], next_step='Gửi khiếu nại đòi tiền')
    assert agent_mod.run(c, 'explain', llm=lambda p: out)['status'] == 'blocked'
