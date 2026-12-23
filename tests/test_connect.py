"""Kết nối: quét file phải khớp engine; file lạ không làm hỏng hệ thống; ô nhúng chỉ đọc, khóa được."""
import base64, io, json, zipfile, pytest
from conftest import H
from app import connect as C, db, service
b = lambda t: base64.b64encode(t if isinstance(t, bytes) else t.encode()).decode()
O = 'Mã đơn hàng,Thời gian,Kênh thanh toán,Khách trả,Tên khách\n'
def scan(client, files, uid='owner-MCH-018', mid='MCH-018'): return client.post(f'/api/merchants/{mid}/scan', json=dict(files=[dict(name=n, data=b(t)) for n, t in files]), headers=H(uid))
def smp(client, mid='MCH-018'): return [(f['name'], f['text']) for f in client.get(f'/api/merchants/{mid}/scan-samples', headers=H(f'owner-{mid}')).json()]

SAME = {'COD_NOT_REMITTED': 'overdue', 'SETTLEMENT_LATE': 'overdue', 'PROVIDER_HOLD': 'overdue', 'FEE_OVERCHARGE': 'short', 'SHIPPING_OMITTED': 'short', 'PAYOUT_NETTING': 'short', 'PARTIAL_PAYMENT': 'short', 'CHARGEBACK': 'short', 'DUPLICATE_CAPTURE': 'over', 'CANCEL_NOT_REFUNDED': 'over'}
def test_scan_agrees_with_engine_on_40_shops(client):
    seen = 0
    for r in db.q('SELECT merchant_id FROM merchants'):
        mid = r['merchant_id']; cs = service.cases_of(mid); got = C.scan(mid, [dict(name=f['name'], data=b(f['text'])) for f in C.samples(mid, {c['order_id']: c['rail'] for c in cs})])
        assert not got['skipped'] and not got['more'] and got['orders'] == sum(1 for c in cs if c['pack']['payments']); rows = {x['ref']: x for x in got['rows']}
        for c in cs:
            x = rows.get(c['pack']['order']['channel_order_ref']); seen += bool(c['pack']['payments'])
            if c['code'] in SAME: assert x and (x['state'], x['open']) == (SAME[c['code']], c['exposure']), (c['order_id'], c['code'], x)
            elif c['code'] == 'IN_TRANSIT': assert x['state'] == 'in_transit' and x['open'] == 0 and x['due'] == c['internal']
            elif c['code'] == 'NONE': assert x is None, (c['order_id'], x)       # đơn khớp: không báo động nhầm
    assert seen >= 2380      # vài đơn chưa có giao dịch nào thì không có kênh thanh toán để xuất

def test_scan_stores_nothing_and_drops_buyer_data(client):
    before = {t: db.q1(f'SELECT COUNT(*) n FROM {t}')['n'] for t in ('cases', 'proposals', 'ai_calls', 'merchants')}
    r = scan(client, [('a.csv', O + 'ZZ-1,01/09/2026 10:00,COD - J&T,100.000,Trần Văn Bí Mật\n')]); j = r.json(); assert r.status_code == 200
    assert j['stored'] is False and j['files'][0]['dropped'] == ['Tên khách'] and 'Bí Mật' not in r.text
    assert before == {t: db.q1(f'SELECT COUNT(*) n FROM {t}')['n'] for t in before}
    a = db.q1("SELECT * FROM audit WHERE event='file_scan' ORDER BY id DESC LIMIT 1"); assert 'ZZ-1' not in json.dumps(a) and a['merchant_id'] == 'MCH-018'

def test_orders_only_never_claims_money_is_lost(client):
    j = scan(client, smp(client)[:1]).json(); assert j['need'] == 0 and j['states']['overdue']['n'] == 0 and j['states']['due_only']['n'] > 0

def test_payout_not_in_bank_is_flagged(client):
    a, p, s = smp(client); s = (s[0], '\n'.join(l for l in s[1].splitlines() if 'STL-00007' not in l)); j = scan(client, [a, p, s]).json(); assert j['states']['no_bank']['n'] == 1

def test_excel_and_other_separators(client):
    import openpyxl, datetime as dt
    w = openpyxl.Workbook(); w.active.append(['Báo cáo bán hàng']); w.active.append([]); w.active.append(['Mã hóa đơn', 'Thời gian', 'Phương thức thanh toán', 'Khách đã trả']); w.active.append(['HD01', dt.datetime(2026, 9, 1, 10), 'MoMo', 89000]); f = io.BytesIO(); w.save(f)
    for name, raw in (('a.xlsx', f.getvalue()), ('a.csv', 'Mã đơn;Ngày bán;Hình thức thanh toán;Tổng tiền\nHD01;1/9/2026;Ví MoMo;"89,000"\n'), ('a.txt', 'Mã đơn\tNgày bán\tHình thức thanh toán\tTổng tiền\nHD01\t01-09-2026\tMOMO\t89000 đ\n'.encode('utf-16'))):
        j = scan(client, [(name, raw)]).json(); assert j['rows'][0]['net'] == 89000 - 979 and j['rows'][0]['due'] == '2026-09-03', (name, j)

@pytest.mark.parametrize('v,n', [('1.234.000 đ', 1234000), ('1,234,000', 1234000), ('(1.000)', -1000), ('-979', -979), ('88021.0', 88021), ('1.234.567,50', 1234567), ('0', 0), ('', None), ('abc', None), ('1e9', None), ('9' * 30, None), ('=1+1', None)])
def test_money(v, n): assert C.money(v) == n
@pytest.mark.parametrize('v,d', [('02/12/2026', '2026-12-02'), ('2/12/2026 17:05', '2026-12-02'), ('2026-12-02T10:00:00+07:00', '2026-12-02'), ('31/02/2026', None), ('hôm qua', None)])
def test_when(v, d): x = C.when(v); assert (x and x.date().isoformat()) == d

def zipbomb():
    f = io.BytesIO(); z = zipfile.ZipFile(f, 'w', zipfile.ZIP_DEFLATED); z.writestr('xl/worksheets/sheet1.xml', b'0' * 50_000_000); z.close(); return f.getvalue()
def xxe():
    f = io.BytesIO(); z = zipfile.ZipFile(f, 'w'); z.writestr('xl/workbook.xml', '<!DOCTYPE a [<!ENTITY x SYSTEM "file:///etc/passwd">]><a>&x;</a>'); z.close(); return f.getvalue()
@pytest.mark.parametrize('raw', [b'', b'\x89PNG\r\n\x1a\n\x00\x00', b'PK\x03\x04rac', b'\xd0\xcf\x11\xe0abc', 'chỉ một dòng chữ'.encode(), 'a,b\n1,2\n'.encode(), O.encode(), (O + ',,,,\n').encode(), (O + 'X,ngày nào,MoMo,abc,\n').encode(), (O + 'X,01/09/2026,Kênh lạ,100,\n').encode(), zipbomb(), xxe(), b'x' * 2_000_001])
def test_bad_files_get_a_clear_422(client, raw):
    r = scan(client, [('x.csv', raw)]); assert r.status_code == 422 and r.json()['error'] and 'Traceback' not in r.text
def test_too_many_rows_or_files(client):
    assert scan(client, [('x.csv', O + 'A,01/09/2026,MoMo,1,\n' * 20_050)]).status_code == 422
    assert scan(client, [('x.csv', O)] * 7).status_code == 422 and client.post('/api/merchants/MCH-018/scan', json=dict(files=[dict(name='x', data='@@@')]), headers=H('owner-MCH-018')).status_code == 422
def test_duplicate_order_is_counted_once(client):
    j = scan(client, [('x.csv', O + 'A,01/09/2026,MoMo,100.000,\n' * 2)]).json(); assert j['orders'] == 1 and j['skipped'][0]['n'] == 1

def test_isolation(client):
    for uid in ('owner-MCH-011', 'rm-01', 'admin-01', 'disputes-01'):
        for p in ('sources', 'scan-samples'): assert client.get(f'/api/merchants/MCH-018/{p}', headers=H(uid)).status_code == 403
        assert scan(client, [('a.csv', O)], uid).status_code == 403 and client.post('/api/merchants/MCH-018/links', json=dict(host='pos'), headers=H(uid)).status_code == 403
    assert client.get('/api/merchants/MCH-018/sources').status_code == 401

W = lambda client, t: client.get('/api/widget', headers={'Authorization': f'Bearer {t}'})
def test_embed_lifecycle(client):
    L = '/api/merchants/MCH-018/links'; o = H('owner-MCH-018')
    for uid in ('chief-MCH-018', 'acct-MCH-018', 'ops-MCH-018'): assert client.post(L, json=dict(host='pos'), headers=H(uid)).status_code == 403
    a = client.post(L, json=dict(host='pos'), headers=o).json(); j = W(client, a['token']).json()
    assert set(j) == {'trade_name', 'as_of', 'short', 'short_n', 'in_transit', 'in_transit_n', 'refund_due', 'todo'} and j['short'] == 1853890 and 'ORD-' not in json.dumps(j)
    assert a['token'] not in json.dumps(db.q('SELECT * FROM links')) + json.dumps(db.q('SELECT * FROM audit')) and a['token'] not in client.get('/api/merchants/MCH-018/sources', headers=o).text      # chỉ lưu mã băm
    n = client.post(L, json=dict(host='pos'), headers=o).json(); assert W(client, a['token']).status_code == 401 and W(client, n['token']).status_code == 200      # cấp mã mới khóa mã cũ
    assert client.delete(f"/api/merchants/MCH-011/links/{n['id']}", headers=H('owner-MCH-011')).status_code == 404 and W(client, n['token']).status_code == 200
    assert client.delete(f"{L}/{n['id']}", headers=o).status_code == 200 and W(client, n['token']).status_code == 401 and client.delete(f"{L}/{n['id']}", headers=o).status_code == 404
    e = client.post(L, json=dict(host='bank'), headers=o).json(); db.x("UPDATE links SET expires_at='2020-01-01T00:00:00+00:00' WHERE id=?", (e['id'],)); assert W(client, e['token']).status_code == 401
    assert client.get('/api/merchants/MCH-018/summary', headers={'Authorization': f"Bearer {n['token']}"}).status_code == 401 and W(client, '').status_code == 401      # mã nhúng không mở được API khác
def test_frame_headers(client):
    assert "frame-ancestors 'none'" in client.get('/').headers['content-security-policy']; h = client.get('/nhung').headers; assert "frame-ancestors 'self'" in h['content-security-policy'] and h['referrer-policy'] == 'no-referrer'
