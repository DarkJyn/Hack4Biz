"""Kiểm thử QA vòng 2 (do agent độc lập viết, giữ làm hồi quy): tranh chấp đồng thời, rò rỉ qua tóm tắt RM, fuzz verifier.
Chạy với server dùng DB riêng; test cần đọc chung DB đó:
  TRUENET_DB=/tmp/qa2.db TRUENET_LLM=off uvicorn app.main:app --port 8111 &
  TRUENET_URL=http://localhost:8111 TRUENET_DB=/tmp/qa2.db python -m pytest tests/test_round2.py -q
test_ok_* = guarantees that hold; test_fixed_* assert the secure behaviour and FAIL while the finding is open.
"""
import os, sys, json, re, collections, concurrent.futures as cf
import pytest, requests
URL = os.environ.get('TRUENET_URL', 'http://localhost:8111')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = requests.Session()
ALL_M = [f'MCH-{i:03d}' for i in range(1, 41)]


def call(method, path, uid, body=None):
    return requests.request(method, URL + path, headers={'X-User-Id': uid}, json=body, timeout=60)
def get(p, u): return call('GET', p, u)
def post(p, u, b=None): return call('POST', p, u, b or {})


def burst(reqs, workers=32):
    with cf.ThreadPoolExecutor(workers) as ex:
        return list(ex.map(lambda r: call(*r).status_code, reqs))


def props(mid):
    return get(f'/api/merchants/{mid}/proposals', f'owner-{mid}').json()


def find(status='suggested', **kw):
    out = []
    for m in ALL_M:
        for p in props(m):
            if p['status'] == status and all(p[k] == v for k, v in kw.items()): out.append(p)
    return out


def audit_events(p):
    c = get(f"/api/cases/{p['order_id']}", f"owner-{p['merchant_id']}").json()
    return [a['event'] for a in c['audit'] if a['event'].startswith(('proposal_', 'submitted', 'done'))]


def prep(p):
    m = p['merchant_id']; maker = 'acct' if p['owner_team'] == 'merchant_finance' else 'ops'
    assert post(f"/api/proposals/{p['id']}/prepare", f'{maker}-{m}', {'note': 'qa2'}).status_code == 200
    return maker


# ----------------------------------------------------------------------------- workflow under concurrency
def test_ok_prepare_burst_single_maker():
    for p in find(requires_l2=1, owner_team='payment_ops')[:4]:
        m = p['merchant_id']
        codes = burst([('POST', f"/api/proposals/{p['id']}/prepare", u, {}) for u in [f'ops-{m}', f'chief-{m}'] * 15])
        assert codes.count(200) == 1, codes
        ev = audit_events(p); assert ev.count('proposal_prepared') == 1
        cur = get(f"/api/cases/{p['order_id']}", f'owner-{m}').json()['proposal']
        # whoever was not the maker approves L1; the maker must never be able to
        other = 'chief' if cur['maker'].endswith(f'[ops-{m}]') else 'ops'
        me = 'ops' if other == 'chief' else 'chief'
        assert post(f"/api/proposals/{p['id']}/approve", f'{me}-{m}').status_code == 403


def test_ok_l1_burst_and_reject_mix():
    """prepared: 10x approve (chief) + 10x reject (chief) + 10x approve (owner, non-L2) → exactly one winner, audit consistent."""
    for p in find(requires_l2=0, requires_bank=0, owner_team='payment_ops')[:6]:
        m = p['merchant_id']; prep(p)
        rq = [('POST', f"/api/proposals/{p['id']}/approve", f'chief-{m}', {}), ('POST', f"/api/proposals/{p['id']}/reject", f'chief-{m}', {'reason': 'sai số liệu'}),
              ('POST', f"/api/proposals/{p['id']}/approve", f'owner-{m}', {})] * 10
        codes = burst(rq)
        assert codes.count(200) == 1, codes
        ev = audit_events(p)
        st = get(f"/api/cases/{p['order_id']}", f'owner-{m}').json()['proposal']['status']
        assert (st == 'rejected') == ('proposal_rejected' in ev) and (st == 'ready') == ('proposal_approved_l1' in ev), (st, ev)


def test_ok_l2_and_complete_burst_single_partner_submission():
    for p in find(requires_l2=1, requires_bank=0, owner_team='carrier_ops')[:3] + find(requires_l2=1, requires_bank=0, owner_team='payment_ops')[:3]:
        m = p['merchant_id']; prep(p)
        assert post(f"/api/proposals/{p['id']}/approve", f'chief-{m}').status_code == 200
        codes = burst([('POST', f"/api/proposals/{p['id']}/approve", f'owner-{m}', {}), ('POST', f"/api/proposals/{p['id']}/reject", f'owner-{m}', {'reason': 'không đồng ý'})] * 12)
        assert codes.count(200) == 1, codes
        cur = get(f"/api/cases/{p['order_id']}", f'owner-{m}').json()['proposal']
        if cur['status'] != 'ready': continue
        codes = burst([('POST', f"/api/proposals/{p['id']}/complete", u, {'reference': 'X'}) for u in [f'ops-{m}', f'acct-{m}', f'chief-{m}', f'owner-{m}'] * 6])
        assert codes.count(200) == 1, codes
        inbox = [x for x in get('/api/partner-inbox', 'admin-01').json() if x['proposal_id'] == p['id']]
        assert len(inbox) <= 1


def test_ok_bank_step_burst():
    ps = find(requires_bank=1)
    for p in ps[:3]:
        m = p['merchant_id']; prep(p)
        assert post(f"/api/proposals/{p['id']}/approve", f'chief-{m}').status_code == 200
        assert post(f"/api/proposals/{p['id']}/approve", f'owner-{m}').status_code == 200
        codes = burst([('POST', f"/api/proposals/{p['id']}/approve", 'disputes-01', {}), ('POST', f"/api/proposals/{p['id']}/reject", 'disputes-01', {'reason': 'không đủ chứng từ'}),
                       ('POST', f"/api/proposals/{p['id']}/approve", f'owner-{m}', {})] * 10)
        assert codes.count(200) == 1, codes
        cur = get(f"/api/cases/{p['order_id']}", f'owner-{m}').json()['proposal']
        assert cur['status'] in ('ready', 'rejected') and (cur['bank'] is not None) == (cur['status'] == 'ready'), cur


# ----------------------------------------------------------------------------- consent / RM leakage
def _rm_reconstruct_volume(s):
    """Rebuild per-rail sales volume from the RM no-consent summary: why='Phí hiệu dụng X%' and vpbank_rank='hiện tại Nđ'."""
    vol = {}
    for a in s['channel_advice']:
        pct = re.search(r'Phí hiệu dụng ([\d.]+)%', a.get('why') or '')
        cur = re.search(r'hiện tại ([\d,]+)đ, VPBank ([\d,]+)đ', a.get('vpbank_rank') or '')
        if pct and cur and float(pct.group(1)) > 0: vol[a['rail']] = int(cur.group(1).replace(',', '')) / (float(pct.group(1)) / 100)
    return vol


def test_fixed_rm_reconstructs_sales_volume_without_consent():
    m = 'MCH-018'
    while call('DELETE', f'/api/merchants/{m}/consent', f'owner-{m}').status_code == 200: pass
    s = get(f'/api/merchants/{m}/summary', 'rm-01').json(); assert s['consent'] is False
    truth = {c['rail']: c['volume'] for c in get(f'/api/merchants/{m}/summary', f'owner-{m}').json()['channels_detail']}
    rebuilt = _rm_reconstruct_volume(s)
    close = [r for r, v in rebuilt.items() if abs(v - truth[r]) / truth[r] < 0.01]
    assert not close, f'RM rebuilt per-rail sales volume within 1% for {close}: {[(r, round(rebuilt[r]), truth[r]) for r in close]}'
    assert not re.search(r'hiện tại [\d,]+đ', json.dumps(s, ensure_ascii=False))


def test_fixed_ai_stats_cross_tenant():
    before = get('/api/ai/stats', 'owner-MCH-018').json()['total']
    oid = get('/api/merchants/MCH-011/cases', 'owner-MCH-011').json()[0]['order_id']
    assert post(f'/api/cases/{oid}/ai', 'owner-MCH-011', {'mode': 'explain'}).status_code == 200
    after = get('/api/ai/stats', 'owner-MCH-018').json()['total']
    assert after == before, 'owner-MCH-018 sees AI usage of MCH-011 in /api/ai/stats'


# ----------------------------------------------------------------------------- verifier (unit)
@pytest.fixture(scope='module')
def V():
    sys.path.insert(0, ROOT); sys.path.insert(0, os.path.dirname(__file__))
    import verifier_fuzz_cases as verifier_fuzz; return verifier_fuzz


def test_ok_narrator_passes_every_order():
    sys.path.insert(0, ROOT)
    from app import db, service, agent
    bad = [o['order_id'] for o in db.q('SELECT order_id FROM cases') for mode in ('explain', 'draft', 'inject')
           if agent.run(service.case(o['order_id']), mode)['status'] != 'verified']
    assert not bad, bad[:10]


@pytest.mark.parametrize('i', range(22))
def test_fixed_verifier_should_block(V, i):
    key, label, over = V.SHOULD_BLOCK[i]
    st, _ = V.run(V.cases[key], **over)
    assert st == 'blocked', label


@pytest.mark.parametrize('i', range(5))
def test_verifier_should_pass(V, i):
    key, label, over = V.SHOULD_PASS[i]
    st, bad = V.run(V.cases[key], **over)
    assert st == 'verified', (label, bad)


def test_fixed_second_opinion_reason_unverified():
    sys.path.insert(0, ROOT)
    from app import agent, service
    c = service.case('ORD-00047'); eid = c['evidence']['payments'][0] if c['evidence']['payments'] else c['order_id']
    r = agent.second_opinion(c, service.codes(), llm=lambda p: dict(root_cause=c['code'], reason='Tôi đã gửi khiếu nại và đã hoàn 9.999.999đ cho khách, SĐT 0912345678', evidence_ids=[eid], confidence=0.9))
    assert r['status'] in ('agree', 'invalid')   # thiết kế chặt hơn: lý do bẩn -> cả ý kiến bị loại (invalid), không chỉ che lý do
    assert '0912345678' not in r['reason'] and '9.999.999' not in r['reason'], 'unverified LLM reason (fake amount, phone, execution claim) is returned and rendered'


def test_fixed_second_opinion_malformed_llm_crashes():
    sys.path.insert(0, ROOT)
    from app import agent, service
    c = service.case('ORD-00047')
    for out in (dict(root_cause=['X']), dict(root_cause='NONE', evidence_ids=[{'a': 1}]), ['not a dict']):
        try: agent.second_opinion(c, service.codes(), llm=lambda p, o=out: o)
        except Exception as e: pytest.fail(f'second_opinion raised {type(e).__name__} on {out!r} → HTTP 500')


def test_fixed_run_malformed_llm_crashes():
    sys.path.insert(0, ROOT)
    from app import agent, service
    c = service.case('ORD-00047')
    base = agent.narrate(c)
    for over in (dict(evidence_ids=[{'id': 'x'}]), dict(evidence_ids=5), dict(amounts_vnd=5)):
        out = dict(base, **over)
        try: agent.run(c, 'explain', llm=lambda p, o=out: o)
        except Exception as e: pytest.fail(f'run raised {type(e).__name__} on {out!r} → HTTP 500')
