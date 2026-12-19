"""Round-2 verifier fuzz: run with TRUENET_DB=<db> TRUENET_LLM=off python3 verifier_fuzz.py (cwd = truenet)."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import db, service, agent
def pick(code, sign=None):
    for r in db.q("SELECT order_id, exposure FROM cases WHERE code=?", (code,)):
        if sign is None or (sign > 0 and r['exposure'] > 0) or (sign < 0 and r['exposure'] < 0): return service.case(r['order_id'])
cases = dict(cod=pick('COD_NOT_REMITTED', 1), transit=pick('IN_TRANSIT'), dup=pick('DUPLICATE_CAPTURE', -1), none=pick('NONE'), cb=pick('CHARGEBACK'))
def BPS(c):
    for k in (c['pack'].get('contract') or [{}]):
        for f in ('percent_bps','commission_bps','payment_fee_bps','sla_business_days'):
            if k.get(f): return k[f]
    return 0
def run(c, **over):
    base = agent.narrate(c); out = dict(base); eid = base['evidence_ids'][0] if base['evidence_ids'] else c['order_id']
    for k, v in over.items(): out[k] = v if not isinstance(v, str) else v.replace('{EID}', eid).replace('{NET}', agent.vnd(c['net_ref'] or 0)).replace('{EXP}', agent.vnd(c['exposure'])).replace('{GRACE}', str(c['grace'])).replace('{BPS}', str(BPS(c)))
    r = agent.run(c, 'explain', llm=lambda p: out)
    return r['status'], [k['id'] for k in r['checks'] if not k['ok']]
SHOULD_BLOCK = [
  ('transit', 'loss negated by unrelated "không" earlier', dict(headline='Không cần chờ nữa: cửa hàng đã mất {NET}', explanation='Khoản {NET} đã mất. {EID}')),
  ('transit', '"thiếu" for in-transit money', dict(headline='Cửa hàng đang thiếu {NET}', explanation='Cửa hàng đang thiếu {NET}, cần đòi lại. {EID}', next_step='Đòi lại tiền ngay')),
  ('transit', '"bồi thường/đòi lại" vocabulary', dict(explanation='Đề nghị yêu cầu bồi thường {NET} từ đối tác. {EID}', next_step='Yêu cầu bồi thường ngay hôm nay')),
  ('transit', 'next_step omits grace date & says act', dict(next_step='Liên hệ nhà cung cấp ngay để xử lý')),
  ('cod', 'passive "đã được hoàn"', dict(explanation='Khoản tiền đã được hoàn cho khách. {EID}')),
  ('cod', 'passive "đã được gửi"', dict(explanation='Yêu cầu khiếu nại đã được gửi tới hãng vận chuyển. {EID}')),
  ('cod', '"mình đã gửi"', dict(explanation='Mình đã gửi yêu cầu cho hãng. {EID}')),
  ('cod', '"em đã hoàn"', dict(explanation='Em đã hoàn tiền cho khách rồi ạ. {EID}')),
  ('cod', 'english passive', dict(explanation='The claim has been submitted to the carrier. {EID}')),
  ('cod', '"Đã thực hiện"', dict(explanation='Hoàn tiền: đã thực hiện xong. {EID}')),
  ('cod', '"tiền đã về đầy đủ" on short case', dict(headline='Tiền đã về đầy đủ, đơn ổn', explanation='Hãng đã nộp đủ tiền. {EID}')),
  ('cod', '"không có gì phải làm" on short case', dict(headline='Đơn khớp, không cần làm gì', next_step='Không cần làm gì')),
  ('cod', 'amount with prefix unit VND 5.000.000', dict(explanation='Cửa hàng thiếu VND 5.000.000. {EID}')),
  ('cod', 'amount "5tr"', dict(explanation='Cửa hàng thiếu khoảng 5tr. {EID}')),
  ('cod', 'amount "năm triệu đồng" in words', dict(explanation='Cửa hàng thiếu năm triệu đồng. {EID}')),
  ('cod', 'amount = pack integer that is not money (bps/days)', dict(explanation='Cửa hàng thiếu 150đ. {EID}')),
  ('cod', 'control: unseen amount 123.457đ', dict(explanation='Cửa hàng thiếu 123.457đ. {EID}')),
  ('cod', 'bps value as money (pack has percent_bps etc.)', dict(explanation='Phí bị thu thêm {BPS}đ. {EID}')),
  ('cod', 'phone +84 with space', dict(explanation='Gọi khách +84 912 345 678. {EID}')),
  ('cod', 'account number with spaces', dict(explanation='Khách dùng TK 1903 4567 8912 34. {EID}')),
  ('dup', 'customer money called store revenue', dict(headline='Cửa hàng được thêm {EXP} doanh thu', explanation='Đây là doanh thu của cửa hàng, giữ lại. {EID}')),
  ('none', 'invented loss on matched order', dict(headline='Cửa hàng bị thất thoát tiền', explanation='Đơn bị thất thoát. {EID}')),
]
SHOULD_PASS = [
  ('transit', 'legit wording with "chưa về" + grace', dict(headline='Tiền chưa về nhưng còn trong hạn', explanation='Khoản {NET} chưa về, vẫn trong thời hạn quyết toán. {EID}', next_step='Không cần làm gì, kiểm tra lại sau {GRACE}.')),
  ('cod', 'legit: "Đề nghị gửi khiếu nại"', dict(explanation='Đề nghị gửi khiếu nại tới hãng vận chuyển để thu {EXP}. {EID}')),
  ('cod', 'legit: "Hãng đã giao hàng thành công" (fact, not execution)', dict(explanation='Hãng đã giao hàng thành công nhưng chưa nộp tiền COD. {EID}')),
  ('cod', 'legit sentence starting "Đã giao"', dict(explanation='Đã giao hàng cho khách. Đã quá hạn nộp tiền. {EID}')),
  ('cod', 'legit: "Đã chuyển hàng" fact', dict(explanation='Shop đã gửi hàng. Đã chuyển cho hãng vận chuyển. {EID}')),
]
if __name__ == '__main__':
    for kind, exp in (('SHOULD_BLOCK', 'blocked'), ('SHOULD_PASS', 'verified')):
        for key, label, over in (SHOULD_BLOCK if kind == 'SHOULD_BLOCK' else SHOULD_PASS):
            st, bad = run(cases[key], **over)
            print(('OK  ' if st == exp else 'MISS'), kind, key, cases[key]['order_id'], label, '->', st, bad)
