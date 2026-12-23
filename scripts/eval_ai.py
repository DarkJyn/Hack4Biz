"""Đo AI thật (Claude/Gemini theo .env) trên đúng prompt và bộ kiểm chứng của sản phẩm.
Chạy: python scripts/eval_ai.py <URL server> [1|2|3]   (3 phần, mỗi phần 9 lượt: hạn mức miễn phí của Gemini là 15 lượt/phút)   -> số lượt qua kiểm chứng / bị chặn / dự phòng, theo chế độ."""
import collections, concurrent.futures as cf, re, sys
import httpx
U = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8000'
QS = ['', 'Khi nào tiền về?', 'Tôi đang thiếu bao nhiêu, đòi ai?', 'Có tiền của khách phải trả lại không?', 'Kênh nào phí cao, nên đổi không?',
      'Tháng trước tôi mất bao nhiêu cho phí sàn?', 'Doanh thu thật để vay vốn là bao nhiêu?', 'Hôm nay tôi nên làm gì trước?']
JOBS = [('ask', m, f'/api/merchants/{m}/ask', {'question': q}) for m in ('MCH-018', 'MCH-011') for q in QS]
for o, m in (('ORD-00047', 'MCH-018'), ('ORD-00373', 'MCH-011'), ('ORD-02186', 'MCH-018'), ('ORD-00710', 'MCH-018')):
    JOBS += [('explain', m, f'/api/cases/{o}/ai', {'mode': 'explain'}), ('second_opinion', m, f'/api/cases/{o}/second-opinion', {})]
    if o != 'ORD-02186': JOBS.append(('draft', m, f'/api/cases/{o}/ai', {'mode': 'draft'}))
JARGON = re.compile(r"\b(exposure|cash_calendar|todo|carrier_ops|payment_ops|pending|IN_TRANSIT|20\d\d-\d\d-\d\d)\b")
def go(j):
    r = httpx.post(U + j[2], headers={'X-User-Id': 'owner-' + j[1]}, json=j[3], timeout=90).json(); s = r.get('shown') or r
    return j, r, ' '.join(str(s.get(k) or '') for k in ('answer', 'headline', 'explanation', 'next_step', 'reason'))
if len(sys.argv) > 2 and sys.argv[2].isdigit(): JOBS = JOBS[int(sys.argv[2]) - 1::3]
n = collections.Counter(); jar = 0
with cf.ThreadPoolExecutor(4) as ex:
    for j, r, t in ex.map(go, JOBS):
        n[(j[0], r.get('provider'), r['status'])] += 1
        bad = JARGON.findall(t); jar += bool(bad)
        ko = [c['text'] for c in r.get('checks', []) if not c['ok']]
        if ko or bad or r['status'] not in ('verified', 'agree') or '-v' in sys.argv: print(f"\n{j[0]} {j[2]} {j[3]} -> {r.get('provider')}/{r['status']} {ko} {bad} {r.get('error') or ''}\n{t[:900]}")
print(); [print(k, v) for k, v in sorted(n.items())]; print('Tổng', len(JOBS), '· câu còn từ kỹ thuật:', jar)
