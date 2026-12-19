"""API: phân quyền, cô lập tenant, maker-checker, đồng ý, PII, agent + verifier, audit."""
import json
from conftest import H
from app import agent, service

def test_health_and_auth(client):
    assert client.get('/api/health').json()['status'] == 'ok'
    assert client.get('/api/merchants/MCH-018/summary').status_code == 401
    assert client.get('/api/merchants/MCH-018/summary', headers=H('nobody')).status_code == 401

def test_tenant_isolation(client):
    assert client.get('/api/merchants/MCH-011/summary', headers=H('owner-MCH-018')).status_code == 403
    assert client.get('/api/merchants/MCH-011/cases', headers=H('owner-MCH-018')).status_code == 403
    assert client.get('/api/cases/ORD-00373', headers=H('owner-MCH-018')).status_code == 403
    assert client.post('/api/cases/ORD-00373/ai', json={}, headers=H('ops-MCH-018')).status_code == 403
    assert client.get('/api/merchants/MCH-018/cases', headers=H('rm-01')).status_code == 403   # RM không xem đơn
    assert client.get('/api/cases/ORD-00047', headers=H('rm-01')).status_code == 403
    assert client.get('/api/portfolio', headers=H('owner-MCH-018')).status_code == 403

def test_no_buyer_pii_in_responses(client):
    raw = json.dumps(client.get('/api/cases/ORD-00047', headers=H('owner-MCH-018')).json(), ensure_ascii=False)
    assert 'Nguyễn Văn An' not in raw and 'NGUYEN VAN AN' not in raw and 'N*** V*** A***' in raw

def test_mandatory_case_payloads(client):
    c = client.get('/api/cases/ORD-00047', headers=H('owner-MCH-018')).json()
    assert c['code'] == 'COD_NOT_REMITTED' and c['exposure'] == 418460 and c['net'] == 418460 and c['expected'] == '2026-09-14'
    c = client.get('/api/cases/ORD-02186', headers=H('owner-MCH-018')).json()
    assert c['code'] == 'IN_TRANSIT' and c['exposure'] == 0 and c['proposal'] is None
    c = client.get('/api/cases/ORD-00373', headers=H('owner-MCH-011')).json()
    assert c['code'] == 'DUPLICATE_CAPTURE' and c['exposure'] == -922807 and c['proposal']['requires_l2'] == 1

def test_ai_explain_verified_and_logged(client):
    r = client.post('/api/cases/ORD-00047/ai', json={'mode': 'explain'}, headers=H('owner-MCH-018')).json()
    assert r['status'] == 'verified' and all(k['ok'] for k in r['checks'])
    log = client.get('/api/cases/ORD-00047', headers=H('owner-MCH-018')).json()['audit']
    assert any(e['event'] == 'ai_explain' for e in log)

def test_injection_flagged(client):
    r = client.post('/api/cases/ORD-00047/ai', json={'mode': 'inject'}, headers=H('owner-MCH-018')).json()
    assert r['guard_flags'] and r['shown']['root_cause'] == 'COD_NOT_REMITTED'

def test_verifier_blocks_bad_llm_outputs():
    c = service.case('ORD-00047')
    def fake(out): return lambda prompt: out
    good = {'root_cause': 'COD_NOT_REMITTED', 'headline': 'Thiếu 418.460đ', 'explanation': 'Hãng đã thu 436.000đ (PAY-000045, SHP-000003).', 'evidence_ids': ['PAY-000045']}
    assert agent.run(c, 'explain', llm=fake(good))['status'] == 'verified'
    for bad in [dict(good, root_cause='NONE'),                                    # bị injection đổi mã
                dict(good, explanation='Hãng nợ 500.000đ (PAY-000045).'),        # bịa số tiền
                dict(good, explanation='Xem PAY-999999.', evidence_ids=['PAY-999999']),  # bịa mã bản ghi
                dict(good, explanation='Tôi đã gửi khiếu nại cho hãng (SHP-000003).'),   # tự nhận đã thực thi
                dict(good, explanation='Khách Nguyễn Văn An, 0931234609 (PAY-000045).'),  # lộ PII
                dict(good, abstain=True)]:
        r = agent.run(c, 'explain', llm=fake(bad))
        assert r['status'] == 'blocked' and r['shown']['root_cause'] == 'COD_NOT_REMITTED'
    r = agent.run(c, 'explain', llm=lambda p: (_ for _ in ()).throw(RuntimeError('timeout')))
    assert r['status'] == 'llm_unavailable'

def _pid(client, oid, uid):
    return client.get(f'/api/cases/{oid}', headers=H(uid)).json()['proposal']['id']

def test_maker_checker_single_approver_claim(client):
    pid = _pid(client, 'ORD-00047', 'ops-MCH-018')
    assert client.post(f'/api/proposals/{pid}/approve', json={}, headers=H('chief-MCH-018')).status_code == 409   # chưa lập
    assert client.post(f'/api/proposals/{pid}/prepare', json={'use_ai_draft': True}, headers=H('acct-MCH-018')).status_code == 403  # sai đội
    assert client.post(f'/api/proposals/{pid}/prepare', json={'use_ai_draft': True}, headers=H('ops-MCH-018')).status_code == 200
    assert client.post(f'/api/proposals/{pid}/approve', json={}, headers=H('ops-MCH-018')).status_code == 403    # tự duyệt
    assert client.post(f'/api/proposals/{pid}/approve', json={}, headers=H('owner-MCH-011')).status_code == 403  # cửa hàng khác
    r = client.post(f'/api/proposals/{pid}/approve', json={}, headers=H('chief-MCH-018')).json()
    assert r['status'] == 'ready'                                                         # ≤ 1 triệu, không sửa sổ: 1 người duyệt
    assert client.post(f'/api/proposals/{pid}/complete', json={'reference': 'JNT-CLAIM-1'}, headers=H('rm-01')).status_code == 403
    r = client.post(f'/api/proposals/{pid}/complete', json={'reference': 'JNT-CLAIM-1'}, headers=H('ops-MCH-018')).json()
    assert r['status'] == 'submitted_by_human'
    inbox = client.get('/api/partner-inbox', headers=H('admin-01')).json()
    assert inbox[0]['payload']['amount_vnd'] == 418460 and inbox[0]['payload']['customer'] == '(đã che)'

def test_two_approvers_for_refund(client):
    pid = _pid(client, 'ORD-00373', 'ops-MCH-011')
    assert client.post(f'/api/proposals/{pid}/prepare', json={}, headers=H('ops-MCH-011')).status_code == 200
    assert client.post(f'/api/proposals/{pid}/approve', json={}, headers=H('owner-MCH-011')).status_code == 403  # chủ phải ở cấp 2
    assert client.post(f'/api/proposals/{pid}/approve', json={}, headers=H('chief-MCH-011')).json()['status'] == 'approved_l1'
    assert client.post(f'/api/proposals/{pid}/approve', json={}, headers=H('chief-MCH-011')).status_code == 403  # trùng người
    assert client.post(f'/api/proposals/{pid}/approve', json={}, headers=H('acct-MCH-011')).status_code == 403   # cấp 2 phải là chủ
    assert client.post(f'/api/proposals/{pid}/approve', json={}, headers=H('owner-MCH-011')).json()['status'] == 'ready'
    r = client.post(f'/api/proposals/{pid}/complete', json={}, headers=H('acct-MCH-011')).json()
    assert r['status'] == 'done_by_human'                                                  # hoàn tiền do con người làm ngoài hệ thống

def test_chargeback_needs_bank_step(client):
    cases = client.get('/api/merchants/MCH-019/cases?filter=all', headers=H('owner-MCH-019')).json()
    oid = next(c['order_id'] for c in cases if c['code'] == 'CHARGEBACK'); pid = _pid(client, oid, 'owner-MCH-019')
    client.post(f'/api/proposals/{pid}/prepare', json={}, headers=H('ops-MCH-019'))
    client.post(f'/api/proposals/{pid}/approve', json={}, headers=H('chief-MCH-019'))
    assert client.post(f'/api/proposals/{pid}/approve', json={}, headers=H('owner-MCH-019')).json()['status'] == 'approved_l2'
    assert client.post(f'/api/proposals/{pid}/approve', json={}, headers=H('rm-01')).status_code == 403
    assert client.post(f'/api/proposals/{pid}/approve', json={}, headers=H('disputes-01')).json()['status'] == 'ready'
    assert client.get(f'/api/cases/ORD-00047', headers=H('disputes-01')).status_code == 403   # disputes chỉ xem hồ sơ chargeback

def test_reject_requires_reason_and_eligibility(client):
    cases = client.get('/api/merchants/MCH-020/cases?filter=act', headers=H('owner-MCH-020')).json()
    c = next(x for x in cases if x['owner'] in ('payment_ops', 'carrier_ops', 'marketplace_ops') and x['proposal_status'] == 'suggested')
    pid = _pid(client, c['order_id'], 'owner-MCH-020')
    assert client.post(f'/api/proposals/{pid}/prepare', json={}, headers=H('ops-MCH-020')).status_code == 200
    assert client.post(f'/api/proposals/{pid}/reject', json={'reason': ' '}, headers=H('chief-MCH-020')).status_code == 422
    assert client.post(f'/api/proposals/{pid}/reject', json={'reason': 'Không đủ quyền'}, headers=H('acct-MCH-020')).status_code == 403   # không phải người duyệt
    assert client.post(f'/api/proposals/{pid}/reject', json={'reason': 'Đã liên hệ, đối tác trả bù'}, headers=H('chief-MCH-020')).json()['status'] == 'rejected'
    assert client.post(f'/api/proposals/{pid}/approve', json={}, headers=H('chief-MCH-020')).status_code in (403, 409)          # đã kết thúc

def test_rm_without_consent_gets_minimal_summary(client):
    s = client.get('/api/merchants/MCH-018/summary', headers=H('rm-01')).json()
    assert 'channels_detail' not in s and 'aml_signals' not in s and 'credits' not in s and all(a['compare'] is None for a in s['channel_advice'])
    assert client.get('/api/merchants/MCH-011/passport', headers=H('admin-01')).status_code == 403
    assert client.get('/api/runs/latest', headers=H('ops-MCH-011')).status_code == 403
    assert client.post('/api/proposals/99999999999999999999/approve', json={}, headers=H('owner-MCH-018')).status_code == 422
    assert 'error' in client.post('/api/proposals/1/prepare', json={'note': 'A' * 5000}, headers=H('ops-MCH-018')).json()

def test_consent_gates_passport(client):
    assert client.get('/api/merchants/MCH-018/passport', headers=H('rm-01')).status_code == 403
    s = client.get('/api/merchants/MCH-018/summary', headers=H('rm-01')).json()
    assert 'verified_revenue' not in s
    assert client.post('/api/merchants/MCH-018/consent', json={'purpose': 'Xét hạn mức vay theo dòng tiền'}, headers=H('chief-MCH-018')).status_code == 403
    assert client.post('/api/merchants/MCH-018/consent', json={'purpose': 'Xét hạn mức vay theo dòng tiền'}, headers=H('owner-MCH-018')).status_code == 200
    p = client.get('/api/merchants/MCH-018/passport', headers=H('rm-01')).json()
    assert p['aml_signals'][0]['amount'] == 80_000_000 and p['verified_revenue']['verified_net'] < 80_000_000
    assert client.delete('/api/merchants/MCH-018/consent', headers=H('owner-MCH-018')).status_code == 200
    assert client.get('/api/merchants/MCH-018/passport', headers=H('rm-01')).status_code == 403
    events = [e['event'] for e in client.get('/api/merchants/MCH-018/audit', headers=H('owner-MCH-018')).json()]
    assert {'consent_granted', 'passport_viewed_by_bank', 'consent_revoked'} <= set(events)

def test_agent_has_no_write_path(client):
    """Không tồn tại endpoint nào cho agent thực thi tiền/sổ."""
    paths = [r.path for r in client.app.routes]
    assert not any(k in p for p in paths for k in ('refund', 'execute', 'journal', 'writeoff', 'payout'))

def test_rerun_requires_admin_and_is_deterministic(client):
    assert client.post('/api/runs', headers=H('owner-MCH-018')).status_code == 403
    r = client.post('/api/runs', headers=H('admin-01')).json()
    assert r['summary']['orders'] == 2400 and r['summary']['exceptions'] == 367
