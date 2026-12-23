"""Kết nối: ba cách đưa TrueNet vào chỗ cửa hàng đang bán.
1. Tải file: đọc file xuất từ phần mềm bán hàng, sàn, ngân hàng (CSV, Excel), tự nhận cột, tính theo ĐÚNG hợp đồng của cửa hàng. Xử lý trong bộ nhớ, không lưu.
2. Cấp quyền: chưa nối thật với đối tác nào (giao diện ghi rõ).
3. Nhúng: ô TrueNet chỉ đọc trong ứng dụng khác, mở bằng mã do chủ cửa hàng cấp; máy chủ chỉ giữ mã băm.
Ngày và phí dùng chung hàm với engine; test đối chiếu kết quả quét với engine trên 40 cửa hàng."""
import base64, binascii, csv, datetime as dt, functools, hashlib, io, re, secrets, time, unicodedata, zipfile
import pandas as pd
from fastapi import HTTPException
from . import db
from .config import AS_OF, DATASET_DIR
from .engine import add_bd, bd_between, fee, is_bd, next_bd
from .pii import mask_name, scrub_text

MAX_FILES, MAX_BYTES, MAX_ROWS, MAX_COLS, MAX_UNZIP = 6, 2_000_000, 20_000, 60, 40_000_000

# ---------- đọc file ----------
def norm(s): return re.sub(r'[^a-z0-9]+', ' ', ''.join(c for c in unicodedata.normalize('NFD', str(s if s is not None else '')) if unicodedata.category(c) != 'Mn').replace('đ', 'd').replace('Đ', 'D').lower()).strip()
def bad(msg): raise HTTPException(422, msg)

def _xlsx(raw, name):
    import openpyxl
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            if sum(i.file_size for i in z.infolist()) > MAX_UNZIP: bad(f'{name}: file Excel quá lớn sau khi giải nén')
            if any(b'<!DOCTYPE' in z.open(i).read(2048) for i in z.infolist() if i.filename.endswith(('.xml', '.rels'))): bad(f'{name}: file Excel không hợp lệ')
        ws = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True).worksheets[0]
        ws.reset_dimensions()
        rows = []
        for r in ws.iter_rows(values_only=True, max_col=MAX_COLS):
            rows.append(['' if v is None else v.isoformat(sep='T') if isinstance(v, dt.datetime) else str(int(v)) if isinstance(v, float) and v.is_integer() else str(v) for v in r])
            if len(rows) > MAX_ROWS + 20: bad(f'{name}: tối đa {MAX_ROWS:,} dòng'.replace(',', '.'))
        return rows
    except HTTPException: raise
    except Exception: bad(f'{name}: không đọc được file Excel này')

def _csv(raw, name):
    if b'\x00' in raw[:200] and not raw.startswith((b'\xff\xfe', b'\xfe\xff')): bad(f'{name}: không phải file CSV hay Excel (.xlsx)')
    for enc in (('utf-16',) if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else ('utf-8-sig', 'cp1258')):
        try: text = raw.decode(enc); break
        except UnicodeDecodeError: continue
    else: bad(f'{name}: không đọc được bảng mã, hãy lưu dạng CSV UTF-8 hoặc Excel')
    head = text[:4000]; d = max(',;\t', key=head.count)
    rows = []
    try:
        for r in csv.reader(io.StringIO(text, newline=''), delimiter=d):
            rows.append(r[:MAX_COLS])
            if len(rows) > MAX_ROWS + 20: bad(f'{name}: tối đa {MAX_ROWS:,} dòng'.replace(',', '.'))
    except csv.Error: bad(f'{name}: file CSV bị lỗi')
    return rows

def read_file(name, b64):
    try: raw = base64.b64decode(b64, validate=True)
    except (binascii.Error, ValueError): bad(f'{name}: nội dung không hợp lệ')
    if not raw: bad(f'{name}: file trống')
    if len(raw) > MAX_BYTES: bad(f'{name}: tối đa 2 MB mỗi file')
    if raw.startswith(b'\xd0\xcf\x11\xe0'): bad(f'{name}: file Excel đời cũ (.xls), hãy lưu lại dạng .xlsx hoặc CSV')
    return _xlsx(raw, name) if raw.startswith(b'PK') else _csv(raw, name)

def money(v):
    """'1.234.000 đ', '1,234,000', '(1.000)', '-500', '88021.0' -> số nguyên; không đọc được -> None."""
    s = re.sub(r'(?i)vn[dđ]|đ|₫|\s|\u00a0', '', str(v or '')).replace('−', '-')
    neg = s.startswith('-') or s.endswith('-') or (s.startswith('(') and s.endswith(')')); s = s.strip('()+-')
    if not s: return None
    m = re.fullmatch(r'(\d{1,3}(?:([.,])\d{3})(?:\2\d{3})*)(?:(?!\2)[.,](\d{1,2}))?', s)
    if m: n = int(re.sub(r'\D', '', m[1]))
    elif re.fullmatch(r'\d{1,15}(?:[.,]\d{1,2})?', s): n = round(float(s.replace(',', '.')))
    else: return None
    return -n if neg else n if n < 10 ** 13 else None

def when(v):
    """ISO hoặc ngày kiểu Việt Nam (ngày trước tháng). Không có giờ -> 00:00."""
    s = str(v or '').strip()
    try: return dt.datetime.fromisoformat(s.replace('Z', '+00:00')).replace(tzinfo=None)
    except ValueError: pass
    m = re.match(r'(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})(?:[ T,]+(\d{1,2}):(\d{2}))?', s)
    if m:
        try: return dt.datetime(int(m[3]), int(m[2]), int(m[1]), int(m[4] or 0), int(m[5] or 0))
        except ValueError: pass
    return None

# ---------- nhận cột: tên cột thường gặp, không dấu ----------
COL = {
    'ref': ['ma don hang', 'ma don', 'ma hoa don', 'order id', 'order sn', 'ma don san', 'order no', 'so don hang'],
    'time': ['thoi gian thanh toan', 'thoi gian', 'ngay ban', 'ngay dat hang', 'ngay tao', 'thoi gian dat hang', 'ngay hoa don', 'order date', 'order time'],
    'rail': ['kenh thanh toan', 'phuong thuc thanh toan', 'hinh thuc thanh toan', 'kenh thu tien', 'payment method'],
    'paid': ['khach da tra', 'khach tra', 'tong thanh toan', 'khach can tra', 'tong tien', 'thanh tien', 'total', 'amount paid'],
    'status': ['trang thai thanh toan', 'payment status'], 'fulfil': ['trang thai giao hang', 'trang thai don', 'trang thai don hang', 'trang thai', 'order status'],
    'basis': ['tien hang', 'tien hang sau giam gia', 'gia tri hang hoa'], 'subsidy': ['san tro gia', 'tro gia san'],
    'ship_c': ['phi ship khach tra', 'phi giao hang khach tra'], 'ship_m': ['phi ship shop chiu', 'phi ship shop tra'],
    'payout': ['ma ky tra', 'ma dot tra', 'ma doi soat', 'ma phien doi soat', 'ma thanh toan', 'payout id', 'settlement id', 'statement id'],
    'line': ['loai khoan', 'loai giao dich', 'noi dung khoan', 'type'],
    'amount': ['so tien', 'thuc nhan', 'so tien thuc nhan', 'so tien thuc tra', 'amount', 'phat sinh'],
    'date': ['ngay giao dich', 'ngay hach toan', 'ngay', 'ngay hieu luc', 'transaction date', 'booking date'],
    'credit': ['ghi co', 'so tien ghi co', 'phat sinh co', 'tien vao', 'credit'], 'debit': ['ghi no', 'so tien ghi no', 'phat sinh no', 'tien ra', 'debit'],
    'desc': ['noi dung', 'dien giai', 'mo ta', 'noi dung giao dich', 'description', 'noi dung chuyen khoan']}
ALIAS = {a: k for k, xs in COL.items() for a in xs}
PII_COL = re.compile(r'\b(ten khach|khach hang|nguoi mua|nguoi nhan|ten nguoi|dien thoai|sdt|so dt|phone|email|dia chi|address|customer|buyer|cccd|cmnd|doi tac|ten doi tuong|so tai khoan|tai khoan doi ung)\b')
KIND = {'orders': 'Đơn bán hàng', 'payouts': 'Báo cáo đối soát', 'bank': 'Sao kê ngân hàng'}
LABEL = {'ref': 'Mã đơn', 'time': 'Thời gian', 'rail': 'Kênh thanh toán', 'paid': 'Khách trả', 'status': 'Trạng thái thanh toán', 'fulfil': 'Trạng thái đơn', 'basis': 'Tiền hàng', 'subsidy': 'Sàn trợ giá', 'ship_c': 'Ship khách trả', 'ship_m': 'Ship shop chịu',
         'payout': 'Mã kỳ trả', 'line': 'Loại khoản', 'amount': 'Số tiền', 'date': 'Ngày', 'credit': 'Tiền vào', 'debit': 'Tiền ra', 'desc': 'Nội dung'}

def kind_of(k):
    k = set(k)
    if {'ref', 'rail'} <= k and k & {'paid', 'basis', 'amount'} and k & {'time', 'date'}: return 'orders'
    if {'ref', 'amount'} <= k: return 'payouts'
    if k & {'amount', 'credit'} and k & {'date', 'time'} and 'desc' in k: return 'bank'
    return None

def table(name, b64):
    """Tìm dòng tiêu đề trong 20 dòng đầu (sao kê thường có phần đầu trang), nhận cột, bỏ cột dữ liệu cá nhân ngay khi đọc."""
    rows = read_file(name, b64); best = (0, None, None, None)
    for i, r in enumerate(rows[:20]):
        m = {}
        for j, h in enumerate(r):
            k = ALIAS.get(norm(h))
            if k and k not in m: m[k] = j
        kd = kind_of(m)
        if kd and len(m) > best[0]: best = (len(m), i, m, kd)
    if not best[0]: bad(f'{name}: chưa nhận ra loại file. Cần một trong ba: đơn bán (mã đơn, thời gian, kênh thanh toán, khách trả), báo cáo đối soát (mã đơn, số tiền), sao kê (ngày, số tiền, nội dung)')
    _, i, m, kd = best; head = rows[i]
    drop = [str(h).strip()[:40] for j, h in enumerate(head) if j not in m.values() and PII_COL.search(norm(h))]
    body = [{k: (r[j] if j < len(r) else '') for k, j in m.items()} for r in rows[i + 1:] if any(str(c).strip() for c in r)]
    if len(body) > MAX_ROWS: bad(f'{name}: tối đa {MAX_ROWS:,} dòng'.replace(',', '.'))
    if not body: bad(f'{name}: không có dòng dữ liệu nào')
    return dict(name=name, kind=kd, label=KIND[kd], rows=body, columns=[dict(from_=str(head[j]).strip()[:40], to=LABEL[k]) for k, j in m.items()], dropped=drop, ignored=sum(1 for j, h in enumerate(head) if j not in m.values() and str(h).strip()) - len(drop))

# ---------- tính theo hợp đồng ----------
RAILS = [('SFOOD', 'shopeefood|shopee food'), ('SHOPEE', 'shopee'), ('TIKTOK', 'tiktok|tik tok'), ('LAZADA', 'lazada'), ('GRAB', 'grab'), ('MOMO', 'momo'), ('ZALOPAY', 'zalo'), ('VNPAY', 'vnpay|vn pay'), ('CARD_INT', 'the quoc te|visa|master|jcb|amex'), ('CARD_DOM', r'\bthe\b|napas|\bcard\b'),
         ('COD', r'\bcod\b|thu ho|ghn|ghtk|j t|\bjt\b'), ('VIETQR', 'vietqr|viet qr|qr dong|^qr$'), ('TRANSFER', 'chuyen khoan|transfer|^ck$'), ('CASH', 'tien mat|cash')]
CARRIER = [('GHTK', 'ghtk|giao hang tiet kiem'), ('GHN', 'ghn|giao hang nhanh'), ('JNT', r'j t|\bjt\b|jnt')]
def rail_of(s):
    n = norm(s); r = next((k for k, p in RAILS if re.search(p, n)), None)
    return r, (next((k for k, p in CARRIER if re.search(p, n)), None) if r == 'COD' else None)

@functools.lru_cache(maxsize=1)
def _contracts(): return pd.read_csv(DATASET_DIR / 'reference' / 'merchant_provider_contracts.csv', encoding='utf-8-sig').where(lambda d: d.notna(), None).to_dict('records')
def contract(mid, rail, provider, day):
    ks = [c for c in _contracts() if c['merchant_id'] == mid and c['rail_code'] == rail and c['effective_from'] <= day and (not c['effective_to'] or c['effective_to'] >= day)]
    return next((c for c in ks if c['provider_code'] == provider), ks[0] if ks else None)

def expect(k, t, paid, basis, subsidy, ship_c, ship_m, cod):
    net = basis + subsidy + ship_c - ship_m - fee(paid, k['percent_bps']) - int(k['fixed_fee_vnd']) - fee(paid, k['payment_fee_bps']) - fee(basis, k['commission_bps']) - fee(basis, k['withholding_bps'])
    d = t.date()
    if t.hour >= int(k['cutoff_hour']) or not is_bd(d): d = next_bd(d)
    due = add_bd(d, 7 if cod else int(k['sla_business_days'])); return net, due, add_bd(due, 1)

ST = {'received': 'Đã về đủ', 'in_transit': 'Đang về, trong hạn', 'overdue': 'Quá hạn, chưa thấy tiền', 'short': 'Về thiếu', 'over': 'Về thừa, có thể là tiền của khách', 'no_bank': 'Báo đã trả, sao kê chưa có', 'unpaid': 'Khách chưa trả', 'closed': 'Đơn hủy, đã hoàn', 'cash': 'Tiền mặt', 'due_only': 'Đã qua hạn, cần file đối soát'}
def scan(mid, files):
    t0 = time.perf_counter()
    if not files: bad('Chưa có file nào')
    if len(files) > MAX_FILES: bad(f'Tối đa {MAX_FILES} file một lần')
    T = [table(f['name'], f['data']) for f in files]; by = lambda k: [r for t in T if t['kind'] == k for r in t['rows']]
    O, P, B = by('orders'), by('payouts'), by('bank'); skipped = {}
    skip = lambda why: skipped.__setitem__(why, skipped.get(why, 0) + 1)
    if not O: bad('Cần ít nhất file đơn bán hàng: mã đơn, thời gian, kênh thanh toán, khách trả')
    # sao kê
    bank, last = [], None
    for r in B:
        d = when(r.get('date') or r.get('time')); a = money(r.get('amount'))
        if a is None: a = (money(r.get('credit')) or 0) - abs(money(r.get('debit')) or 0)
        if d is None or not a: skip('Dòng sao kê không có ngày hoặc số tiền'); continue
        bank.append((d.date(), a, str(r.get('desc') or '').upper())); last = max(last or d.date(), d.date())
    as_of = max(dt.date.fromisoformat(AS_OF), min(last, dt.date.today())) if last else dt.date.fromisoformat(AS_OF)
    # đối soát: cộng theo đơn và theo kỳ trả
    got, kinds, po, payout_of = {}, {}, {}, {}
    for r in P:
        a = money(r.get('amount'))
        if a is None: skip('Dòng đối soát không đọc được số tiền'); continue
        ref, pid = str(r.get('ref') or '').strip().upper(), str(r.get('payout') or '').strip().upper()
        if pid: po[pid] = po.get(pid, 0) + a
        if not ref: continue
        got[ref] = got.get(ref, 0) + a; payout_of.setdefault(ref, set()).add(pid)
        if re.search(r'\bhoan\b|refund', norm(r.get('line'))): kinds.setdefault(ref, set()).add('refund')
    toks = {}
    for i, (_, a, d) in enumerate(bank):
        for w in re.findall(r'[A-Z0-9][A-Z0-9_-]{3,}', d): toks.setdefault(w, []).append(i)
    linked, in_bank = set(), {}
    for pid, a in po.items():
        hit = next((i for i in toks.get(pid, []) if bank[i][1] == a and i not in linked), None); in_bank[pid] = hit is not None
        if hit is not None: linked.add(hit)
    bills = {str(r.get('ref') or '').strip().upper(): money(r.get('paid')) or 0 for r in O}
    for i, (_, a, d) in enumerate(bank):      # tranh chấp thẻ: sao kê bị ghi nợ, nội dung có mã đơn, số trừ không nhỏ hơn giá trị đơn
        w = next((w for w in re.findall(r'[A-Z0-9][A-Z0-9_-]{3,}', d) if w in got and 0 < bills.get(w, 0) <= -a), None) if a < 0 else None
        if w: got[w] += a
    out, seen = [], set()
    for r in O:
        ref = str(r.get('ref') or '').strip().upper(); t = when(r.get('time') or r.get('date')); paid = money(r.get('paid') if 'paid' in r else r.get('amount') if 'amount' in r else r.get('basis'))
        if not ref or t is None or paid is None or paid < 0: skip('Dòng đơn thiếu mã, thời gian hoặc số tiền'); continue
        if ref in seen: skip('Mã đơn lặp lại trong file'); continue
        rail, prov = rail_of(r.get('rail')); k = contract(mid, rail, prov, t.date().isoformat()) if rail else None
        if not k: skip('Kênh thanh toán chưa có hợp đồng phí của cửa hàng'); continue
        seen.add(ref); basis = money(r.get('basis')); v = lambda c: money(r.get(c)) or 0
        full = basis is not None; net, due, grace = expect(k, t, paid, basis if full else paid, v('subsidy') if full else 0, v('ship_c') if full else 0, v('ship_m') if full else 0, rail == 'COD')
        stt, ful = norm(r.get('status')), norm(r.get('fulfil')); g = got.get(ref); ids = payout_of.get(ref, set())
        closed = bool(re.search(r'\bhuy\b|cancel|tra hang|returned', ful)); refund = 'refund' in kinds.get(ref, ())
        open_ = 0
        if rail == 'CASH': st = 'cash'
        elif refund or (closed and (g or 0) <= 0): st = 'closed'
        elif closed: st, open_ = 'over', -g
        elif g is None and re.search(r'^chua|^cho |unpaid|pending', stt): st = 'unpaid'
        elif g is None: st = ('overdue' if P else 'due_only') if as_of > grace else 'in_transit'; open_ = net if st == 'overdue' else 0
        elif g != net: st, open_ = ('short' if g < net else 'over'), net - g
        elif bank and any(p and not in_bank.get(p) for p in ids): st = 'no_bank'; open_ = net
        else: st = 'received'
        out.append(dict(ref=ref[:40], rail=rail, date=t.date().isoformat(), net=net, received=g or 0, due=due.isoformat(), state=st, open=open_, late=max(0, bd_between(grace, as_of)) if st == 'overdue' else 0))
    if not out: bad('Không đọc được đơn nào. ' + '; '.join(f'{k}: {n} dòng' for k, n in skipped.items()))
    S = {s: dict(n=0, amount=0) for s in ST}
    for o in out: s = S[o['state']]; s['n'] += 1; s['amount'] += abs(o['open']) if o['open'] else o['net']
    order = ['overdue', 'short', 'no_bank', 'over', 'due_only', 'in_transit']; todo = sorted((o for o in out if o['state'] in order), key=lambda o: (order.index(o['state']), -abs(o['open'] or o['net'])))
    credits = sum(a for _, a, _ in bank if a > 0); sales = sum(bank[i][1] for i in linked)
    return dict(as_of=as_of.isoformat(), orders=len(out), states=S, labels=ST, need=sum(o['open'] for o in out if o['open'] > 0), need_n=sum(1 for o in out if o['open'] > 0), rows=todo[:100], more=max(0, len(todo) - 100),
                bank=dict(credits=credits, sales=sales, other=credits - sum(bank[i][1] for i in linked if bank[i][1] > 0)) if bank else None, has=dict(payouts=bool(P), bank=bool(B)),
                files=[dict(name=t['name'], kind=t['kind'], label=t['label'], n=len(t['rows']), columns=[dict(source=c['from_'], to=c['to']) for c in t['columns']], dropped=t['dropped'], ignored=t['ignored']) for t in T],
                skipped=[dict(why=k, n=n) for k, n in skipped.items()], ms=round((time.perf_counter() - t0) * 1000), stored=False)

# ---------- file mẫu: dữ liệu của đúng cửa hàng, viết lại theo kiểu file người bán vẫn xuất ----------
@functools.lru_cache(maxsize=1)
def _raw():
    r = lambda f: pd.read_csv(DATASET_DIR / 'data' / f'{f}.csv', encoding='utf-8-sig'); return {k: r(k) for k in ('sales_orders', 'payments', 'settlement_lines', 'settlements', 'bank_statement', 'cod_shipments')}
RN = {'VIETQR': 'VietQR', 'MOMO': 'Ví MoMo', 'ZALOPAY': 'Ví ZaloPay', 'VNPAY': 'VNPAY', 'BANK_TRANSFER': 'Chuyển khoản', 'CASH': 'Tiền mặt', 'GHN': 'COD - GHN', 'GHTK': 'COD - GHTK', 'JNT': 'COD - J&T', 'SHOPEE': 'Shopee', 'TIKTOK': 'TikTok Shop', 'LAZADA': 'Lazada', 'GRABFOOD': 'GrabFood', 'SHOPEEFOOD': 'ShopeeFood'}
PS = {'paid': 'Đã thanh toán', 'cod_collected': 'Hãng đã thu hộ', 'pending_transfer': 'Chờ chuyển khoản', 'partial': 'Trả một phần', 'unpaid': 'Chưa thanh toán'}
FS = {'delivered': 'Đã giao', 'in_transit': 'Đang giao', 'returned': 'Đã trả hàng', 'cancelled': 'Đã hủy'}
LT = {'sale': 'Tiền bán hàng', 'payment_fee': 'Phí thanh toán', 'commission': 'Hoa hồng sàn', 'withholding': 'Khấu trừ', 'platform_subsidy': 'Sàn trợ giá', 'shipping_fee': 'Phí ship shop chịu', 'penalty': 'Phạt giao trễ', 'refund': 'Hoàn tiền khách', 'adjustment': 'Điều chỉnh khác'}
vn = lambda n: f'{int(n):,}'.replace(',', '.')
def _dump(head, rows):
    f = io.StringIO(newline=''); w = csv.writer(f, lineterminator='\r\n'); w.writerow(head); w.writerows(rows); return '\ufeff' + f.getvalue()
def samples(mid, card_rail):
    R = _raw(); m = {k: v[v.merchant_id == mid] for k, v in R.items()}; P = m['payments'].sort_values('initiated_at'); ref = m['sales_orders'].channel_order_ref.str.strip(); o2 = dict(zip(ref, m['sales_orders'].order_id)); pays = {}
    for p in P.itertuples(): pays.setdefault(o2.get(p.provider_order_ref, p.order_id), []).append(p)
    A = []
    for o in m['sales_orders'].sort_values('order_time').itertuples():
        xs = pays.get(o.order_id) or [p for p in P.itertuples() if p.order_id == o.order_id]
        if not xs: continue
        p = next((x for x in xs if x.status in ('success', 'collected_by_carrier')), xs[0]); t = o.order_time if p.method_code == 'COD' or not isinstance(p.completed_at, str) else p.completed_at
        rn = {'CARD_INT': 'Thẻ quốc tế', 'CARD_DOM': 'Thẻ nội địa'}.get(card_rail.get(o.order_id), 'Thẻ') if p.provider_code == 'ONEPAY' else RN[p.provider_code]
        A.append([o.channel_order_ref.strip(), when(t).strftime('%d/%m/%Y %H:%M'), rn, PS[o.oms_payment_status], FS[o.fulfillment_status], vn(o.seller_basis_vnd), vn(o.discount_platform_vnd), vn(o.shipping_customer_vnd), vn(o.shipping_merchant_vnd), vn(o.customer_payable_vnd), mask_name(o.customer_name), o.customer_phone_masked])
    pid = dict(zip(m['settlements'].settlement_id, m['settlements'].settlement_date))
    B = [[l.settlement_id, '/'.join(reversed(pid[l.settlement_id].split('-'))), l.channel_order_ref if isinstance(l.channel_order_ref, str) else '', LT[l.line_type], vn(l.amount_vnd)] for l in m['settlement_lines'].itertuples()]
    C = [['/'.join(reversed(b.booking_date.split('-'))), vn(b.amount_vnd) if b.amount_vnd > 0 else '', vn(-b.amount_vnd) if b.amount_vnd < 0 else '', 'CHUYEN KHOAN DEN' if b.amount_vnd > 0 and re.search(r'chuyen khoan|\bck\b|\bmua\b|thanh toan', norm(b.description)) else scrub_text(b.description)] for b in m['bank_statement'].itertuples()]
    return [dict(name='don-ban-hang.csv', text=_dump(['Mã đơn hàng', 'Thời gian', 'Kênh thanh toán', 'Trạng thái thanh toán', 'Trạng thái đơn', 'Tiền hàng', 'Sàn trợ giá', 'Phí ship khách trả', 'Phí ship shop chịu', 'Khách trả', 'Tên khách', 'Số điện thoại'], A)),
            dict(name='bao-cao-doi-soat.csv', text=_dump(['Mã kỳ trả', 'Ngày trả', 'Mã đơn hàng', 'Loại khoản', 'Số tiền'], B)),
            dict(name='sao-ke-ngan-hang.csv', text='\ufeffSAO KÊ TÀI KHOẢN\r\nKỳ: 01/09/2026 - 02/12/2026\r\n\r\n' + _dump(['Ngày giao dịch', 'Ghi có', 'Ghi nợ', 'Nội dung'], C)[1:])]

def sources(mid, rails):
    m = {k: v[v.merchant_id == mid] for k, v in _raw().items()}
    return dict(as_of=AS_OF, rails=rails, counts=dict(orders=len(m['sales_orders']), payments=len(m['payments']), payouts=len(m['settlement_lines']), shipments=len(m['cod_shipments']), bank=len(m['bank_statement'])))

# ---------- ô nhúng ----------
HOSTS = {'pos': 'Phần mềm bán hàng', 'bank': 'Ứng dụng ngân hàng'}
TTL_DAYS = 90
_h = lambda t: hashlib.sha256(t.encode()).hexdigest()
_utc = lambda d=0: (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=d)).isoformat(timespec='seconds')
def links(mid): return [dict(r, host_name=HOSTS[r['host']]) for r in db.q("SELECT id,host,created_by,created_at,expires_at,views FROM links WHERE merchant_id=? AND revoked_at IS NULL AND expires_at>? ORDER BY id", (mid, _utc()))]
def open_link(mid, host, me):
    t = secrets.token_urlsafe(32)
    with db._lock:      # mỗi ứng dụng một mã còn hiệu lực: cấp mã mới thì mã cũ khóa ngay
        db.x("UPDATE links SET revoked_by=?, revoked_at=? WHERE merchant_id=? AND host=? AND revoked_at IS NULL", (me, _utc(), mid, host))
        i = db.x("INSERT INTO links(merchant_id,host,token_hash,created_by,created_at,expires_at) VALUES(?,?,?,?,?,?)", (mid, host, _h(t), me, _utc(), _utc(TTL_DAYS)))
    return dict(id=i, host=host, host_name=HOSTS[host], token=t, url=f'/nhung#{t}', expires_at=_utc(TTL_DAYS))
def close_link(mid, i, me): return db.cas("UPDATE links SET revoked_by=?, revoked_at=? WHERE id=? AND merchant_id=? AND revoked_at IS NULL", (me, _utc(), i, mid))
def link_of(token):
    r = db.q1("SELECT * FROM links WHERE token_hash=? AND revoked_at IS NULL AND expires_at>?", (_h(token or ''), _utc()))
    if not r: raise HTTPException(401, 'Mã nhúng không đúng, đã hết hạn hoặc đã bị thu hồi')
    db.x("UPDATE links SET views=views+1 WHERE id=?", (r['id'],)); return r
