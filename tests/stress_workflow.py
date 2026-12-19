"""Stress maker-checker: hàng nghìn thao tác đồng thời ở mọi trạng thái; in VIOLATIONS (phải = 0).
Chạy: TRUENET_URL=http://localhost:8111 TRUENET_DB=<db của server> python tests/stress_workflow.py <seed>"""
"""Chaos: fire every action from every persona at many proposals at once, in waves; then check invariants."""
import sys, random, collections, json
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_round2 as t
random.seed(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
ms = t.ALL_M[20:40]
targets = [p for m in ms for p in t.props(m) if p['status'] == 'suggested'][:40]
print('targets', len(targets))
for wave in range(6):
    rq = []
    for p in targets:
        m = p['merchant_id']
        for u in [f'owner-{m}', f'chief-{m}', f'acct-{m}', f'ops-{m}', 'disputes-01']:
            for act in ('prepare', 'approve', 'reject', 'complete'):
                rq.append(('POST', f"/api/proposals/{p['id']}/{act}", u, {'reason': 'lý do chaos'} if act == 'reject' else {}))
    random.shuffle(rq)
    codes = t.burst(rq, workers=48)
    print('wave', wave, collections.Counter(codes))
inbox = collections.Counter(x['proposal_id'] for x in t.get('/api/partner-inbox', 'admin-01').json())
bad = []
for p0 in targets:
    c = t.get(f"/api/cases/{p0['order_id']}", f"owner-{p0['merchant_id']}").json(); p = c['proposal']
    ev = [a['event'] for a in c['audit'] if a['event'].startswith(('proposal_', 'submitted', 'done'))]
    ppl = [x for x in (p['maker'], p['l1'], p['l2']) if x]
    if len(set(ppl)) != len(ppl): bad.append((p['id'], 'same person twice', ppl))
    if 'proposal_rejected' in ev and ev.index('proposal_rejected') != len(ev) - 1: bad.append((p['id'], 'event after reject', ev))
    if ev.count('proposal_prepared') > 1: bad.append((p['id'], 'two makers', ev))
    if p['status'] in ('ready', 'submitted_by_human', 'done_by_human'):
        if not p['l1'] or (p['requires_l2'] and not p['l2']) or (p['requires_bank'] and not p['bank']): bad.append((p['id'], 'ready w/o approvals', p))
    if inbox[p['id']] > 1: bad.append((p['id'], 'dup inbox', inbox[p['id']]))
    if sum(e in ('submitted_by_human', 'done_by_human') for e in ev) > 1: bad.append((p['id'], 'double complete', ev))
    # actors: complete must be staff, maker must not approve
    acts = [(a['actor'], a['event']) for a in c['audit']]
    mk = [a for a, e in acts if e == 'proposal_prepared']
    if mk and any(a == mk[0] and e.startswith('proposal_approved') for a, e in acts): bad.append((p['id'], 'maker approved', acts))
print('final', collections.Counter(t.get(f"/api/cases/{p['order_id']}", f"owner-{p['merchant_id']}").json()['proposal']['status'] for p in targets))
print('VIOLATIONS', len(bad)); [print(b) for b in bad[:20]]
