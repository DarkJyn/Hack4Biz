{
const {ic, mk, station, shopfront, logo} = window.ART;
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const vnd = n => n == null ? '—' : (n < 0 ? '−' : '') + Math.abs(Math.round(n)).toLocaleString('vi-VN') + 'đ';
const short = n => { const a = Math.abs(n), f = (x, d) => x.toFixed(d).replace('.', ',').replace(/,0$/, ''); return (n < 0 ? '−' : '') + (a >= 1e9 ? f(a / 1e9, 2) + ' tỷ' : a >= 1e6 ? f(a / 1e6, a >= 1e7 ? 1 : 2) + ' tr' : a >= 1e3 ? f(a / 1e3, 0) + 'k' : a + 'đ'); };
const d2 = s => s ? s.slice(8,10) + '/' + s.slice(5,7) : '—';
const NAME = {NONE:'Khớp',IN_TRANSIT:'Đang về, trong hạn',FEE_NOT_ACCRUED:'Chưa hạch toán phí cổng',FEE_OVERCHARGE:'Phí cao hơn hợp đồng',STALE_FEE_SCHEDULE:'Sổ dùng biểu phí MoMo cũ',SETTLEMENT_LATE:'Payout quá hạn',REFUND_NOT_SYNCED:'Đã hoàn tiền, sổ chưa đảo',COD_NOT_REMITTED:'COD đã thu, chưa nộp về',TRANSFER_UNMATCHED:'Báo có chưa gắn đơn',DUPLICATE_CAPTURE:'Khách bị trừ tiền hai lần',PARTIAL_PAYMENT:'Khách trả thiếu',PLATFORM_SUBSIDY_MISSING:'Chưa ghi trợ giá sàn',COMMISSION_NOT_ACCRUED:'Chưa hạch toán hoa hồng sàn',PROVIDER_HOLD:'Nhà cung cấp giữ tiền',SHIPPING_OMITTED:'Payout thiếu tiền ship',CHARGEBACK:'Bị ghi nợ tranh chấp thẻ',CANCEL_NOT_REFUNDED:'Đơn hủy chưa hoàn khách',ORDER_MAPPING_ERROR:'Gắn nhầm mã đơn',FALSE_PAYMENT_SUCCESS:'POS báo thu nhưng không có tiền',CASH_DRAWER_SHORT:'Két tiền mặt thiếu',WITHHOLDING_NOT_ACCRUED:'Chưa ghi khoản khấu trừ payout',PAYOUT_NETTING:'Bị phạt dù giao đúng hạn'};
const TEAM = {merchant_finance:'Kế toán cửa hàng',payment_ops:'Vận hành thanh toán',marketplace_ops:'Vận hành sàn',carrier_ops:'Vận hành vận chuyển',bank_recon:'Đối soát ngân hàng',store_ops:'Vận hành cửa hàng'};
const ROLE = {merchant_owner:'Chủ cửa hàng',chief_accountant:'Kế toán trưởng',accountant:'Kế toán',ops:'Vận hành',bank_rm:'RM VPBank',bank_disputes:'VPBank tranh chấp thẻ',admin:'Quản trị'};
const PST = {suggested:'Agent đề xuất, chờ người lập',prepared:'Đã lập, chờ duyệt cấp 1',approved_l1:'Đã duyệt cấp 1',approved_l2:'Đã duyệt cấp 2',bank_reviewed:'VPBank đã xử lý',ready:'Đủ duyệt, chờ người thực hiện',submitted_by_human:'Con người đã nộp cho đối tác',done_by_human:'Con người đã thực hiện',rejected:'Bị từ chối'};
const PSHORT = {suggested:'Chờ lập',prepared:'Chờ duyệt',approved_l1:'Chờ duyệt cấp 2',approved_l2:'Chờ VPBank',bank_reviewed:'Chờ thực hiện',ready:'Chờ thực hiện',submitted_by_human:'Đã nộp',done_by_human:'Xong',rejected:'Bị từ chối'};
const RAILN = {COD:'COD (thu hộ)',MOMO:'Ví MoMo',ZALOPAY:'Ví ZaloPay',VNPAY:'VNPAY',VIETQR:'VietQR',TRANSFER:'Chuyển khoản',CASH:'Tiền mặt',CARD_DOM:'Thẻ nội địa',CARD_INT:'Thẻ quốc tế',SHOPEE:'Shopee',TIKTOK:'TikTok Shop',LAZADA:'Lazada',GRAB:'GrabFood',SFOOD:'ShopeeFood'};
const PROVN = {SHOPEE:'Shopee',TIKTOK:'TikTok Shop',LAZADA:'Lazada',SHOPEEFOOD:'ShopeeFood',GRABFOOD:'GrabFood',ONEPAY:'OnePay (thẻ)',MOMO:'MoMo',VNPAY:'VNPAY',ZALOPAY:'ZaloPay',VIETQR:'VietQR',BANK_TRANSFER:'Chuyển khoản',GHN:'GHN',GHTK:'GHTK',JNT:'J&T',BANK:'Ngân hàng'};
const DEC = {keep: 'Giữ', change: 'Nên đổi', add: 'Nên thêm', drop: 'Tạm ngừng'};
const WD = ['CN','T2','T3','T4','T5','T6','T7'];
const AS_OF = '2026-12-02';
const S = {u: null, m: null, cases: [], sel: null, filter: 'act', view: 'ov', chat: 0};

async function api(path, opt = {}) {
  const r = await fetch(path, {...opt, headers: {'Content-Type': 'application/json', 'X-User-Id': S.u ? S.u.id : '', ...(opt.headers || {})}});
  const j = await r.json().catch(() => ({}));
  if (!r.ok) { const e = new Error(j.error || r.statusText); e.status = r.status; throw e; }
  return j;
}
const post = (p, b) => api(p, {method: 'POST', body: JSON.stringify(b || {})});
function toast(t) { let el = $('#toast'); if (!el) { el = document.createElement('div'); el.id = 'toast'; el.className = 'toast'; el.setAttribute('role', 'status'); document.body.appendChild(el); } el.textContent = t; clearTimeout(el._t); el._t = setTimeout(() => el.remove(), 4000); }
const pct = (a, b) => b ? (a / b * 100).toFixed(1).replace('.', ',') + '%' : '—';
const tip = t => `<span class="tip" tabindex="0" role="img" aria-label="${esc(t)}" data-tip="${esc(t)}">${ic('info')}</span>`;
const fold = (title, body, o = {}) => `<details class="fold ${o.cls || ''}" ${o.open ? 'open' : ''} ${o.id ? `id="${o.id}"` : ''}><summary>${o.icon ? ic(o.icon) : ''}<span>${title}</span>${o.meta ? `<em>${o.meta}</em>` : ''}</summary><div class="fold-b">${body}</div></details>`;
const kv = rows => `<dl class="kv">${rows.filter(r => r && r[1] != null && r[1] !== '').map(([k, v, c]) => `<div><dt>${esc(k)}</dt><dd class="${c || ''}">${v}</dd></div>`).join('')}</dl>`;
const pc = n => (n / 100).toString().replace('.', ',') + '%';
const vdate = s => String(s).replace(/(\d+) lên (\d+) bps/g, (_, a, b) => `${pc(a)} lên ${pc(b)}`).replace(/\b(\d+) bps/g, (_, a) => pc(a)).replace(/\b(\d{4})-(\d\d)-(\d\d)\b/g, '$3/$2/$1').replace(/\d{1,3}(,\d{3})+(?!\d)/g, x => x.replace(/,/g, '.'));

/* ---------- chữ của AI -> bố cục có cấu trúc. Luôn escape TRƯỚC rồi mới tô điểm ---------- */
const decor = h => h.replace(/(\d)\.(\d{1,2})%/g, '$1,$2%').replace(/\bORD-\d{5}\b/g, o => `<button class="oid" data-o="${o}">${o}</button>`).replace(/−?\d{1,3}(?:\.\d{3})+\s?đ/g, m => `<b class="num">${m}</b>`)
  .replace(/\b(?:PAY|STL|BNK|SHP|CTR|JNL|RFD|TXN)-[\w-]+/g, i => `<button class="eid" data-ev="${i}">${i}</button>`);
const sentences = t => t.split(/(?<=[.!?])\s+(?=[A-ZÀ-ỸĐ])/).map(x => x.trim()).filter(Boolean);
function rich(h) {   // h: chuỗi ĐÃ escape
  const out = []; let ul = [], dl = [];
  const flush = () => { if (ul.length) out.push(`<ul class="pts">${ul.join('')}</ul>`); if (dl.length > 1) out.push(`<dl class="kv">${dl.map(([k, v]) => `<div><dt>${k}</dt><dd>${decor(v)}</dd></div>`).join('')}</dl>`); else if (dl.length) out.push(`<p>${dl[0][0]}: ${decor(dl[0][1])}</p>`); ul = []; dl = []; };
  h.split('\n').map(l => l.trim()).filter(Boolean).forEach(l => {
    const b = l.match(/^[•\-*]\s*(.+)$/), k = l.match(/^([^:.\d]{2,32}):\s+(.+)$/);
    if (b) { if (dl.length) flush(); ul.push(`<li>${decor(b[1])}</li>`); } else if (k) { if (ul.length) flush(); dl.push([k[1], k[2]]); }
    else { flush(); const s = sentences(l); out.push(s.length > 1 ? `<ul class="pts">${s.map(x => `<li>${decor(x)}</li>`).join('')}</ul>` : `<p>${decor(l)}</p>`); }
  }); flush(); return out.join('');
}
const CHK = {amounts: 'Số tiền có nguồn', ids: 'Mã đơn đúng cửa hàng', tenant: 'Không nhắc cửa hàng khác', in_transit: 'Không gọi tiền đang về là mất', dates: 'Ngày có nguồn', pii: 'Không lộ dữ liệu người mua', no_execution_claim: 'Không nhận đã tự làm', not_empty: 'Trả lời gọn, đủ', root_cause: 'Đúng nguyên nhân', evidence_ids: 'Chứng từ có thật', consistency: 'Nhất quán với engine', not_abstained: 'Có kết luận', schema: 'Đúng định dạng', verifier_error: 'Bộ kiểm chứng'};
const checksHTML = cs => { const ok = cs.filter(k => k.ok).length;
  return fold(`${ok}/${cs.length} kiểm tra đạt`, `<ul class="checks">${cs.map(k => `<li class="${k.ok ? 'ok' : 'ko'}" title="${esc(k.text)}">${ic(k.ok ? 'check' : 'x')}<span>${esc(k.ok ? CHK[k.id] || k.text : k.text)}</span></li>`).join('')}</ul>`, {icon: 'shield', cls: ok === cs.length ? 'good' : 'badf', open: ok !== cs.length}); };

/* ---------- đăng nhập ---------- */
async function showLogin() {
  $('#shell').hidden = true; $('#login').hidden = false; $('#who').textContent = ''; $('#store').innerHTML = '';
  if (location.hash) history.replaceState(null, '', location.pathname);
  const ps = await api('/api/personas'), nm = p => p.name.replace(/\s*\(.*\)$/, ''), sh = p => p.name.replace(/^.*\(|\)$/g, '');
  const btn = p => `<button data-login="${esc(p.id)}"><b>${esc(nm(p))}</b><span>${esc(ROLE[p.role])}</span></button>`;
  $('#personas').innerHTML = ['MCH-018', 'MCH-011'].map(m => { const g = ps.filter(p => p.merchant_id === m); return g.length ? `<div class="shop">${shopfront(sh(g[0]), '')}<div><h2>${esc(sh(g[0]))}</h2><div class="who4">${g.map(btn).join('')}</div></div></div>` : ''; }).join('') +
    `<div class="shop"><span class="shopfront bankart">${station('bank')}</span><div><h2>VPBank và nền tảng</h2><div class="who4">${ps.filter(p => !p.merchant_id).map(btn).join('')}</div></div></div>`;
  const ms = [...new Set(ps.filter(p => p.merchant_id).map(p => p.merchant_id + '|' + sh(p)))];
  $('#other').innerHTML = ms.map(x => { const [id, n] = x.split('|'); return `<option value="${esc(id)}">${esc(id)} · ${esc(n)}</option>`; }).join('');
}
function clearPanels() {   // xóa sạch DOM của phiên trước: không để lại dữ liệu cửa hàng cũ
  ['#case', '#dp-case', '#b-detail', '#rails', '#pass', '#map', '#trio', '#tie', '#fees', '#fee-ev', '#fee-check', '#map-check', '#tie-check', '#mx', '#lg-f', '#lg tbody', '#lg-more', '#flow-check', '#cal', '#ask-out', '#ask-presets', '#side', '#tabbar', '#queue', '#filters', '#demos', '#pf tbody', '#dp tbody', '#b-kpis', '#runinfo', '#inbox', '#store', '#pipe', '#ways', '#way',
    '#h-title', '#h-sub', '#c-title', '#c-sub', '#q-sub', '#fee-sub', '#rails-sub'].forEach(s => { const e = $(s); if (e) e.innerHTML = ''; });
  ['#ask-q', '#quick-q', '#lg-q'].forEach(s => $(s).value = ''); hideTip();
}
async function login(id) {
  S.u = null; S.m = null; S.cases = []; S.sel = null; S.orderFilter = null; S.fee = null; S.filter = 'act'; S.cx = null; S.chat++; clearPanels();   // xóa toàn bộ trạng thái phiên trước
  try { S.u = await api('/api/me', {headers: {'X-User-Id': id}}); } catch (e) { toast('Không đăng nhập được: ' + e.message); showLogin(); return; }
  try { sessionStorage.setItem('truenet_user', id); } catch (e) {}
  ['#merchant', '#bank', '#disputes', '#admin'].forEach(s => $(s).hidden = true); $('#login').hidden = true; $('#shell').hidden = false; $('#ask-open').hidden = true; $('#tabbar').hidden = true;
  const n = S.u.name.replace(/\s*\(.*\)$/, ''); $('#ava').textContent = n.split(' ').pop()[0]; $('#who').innerHTML = `<b>${esc(n)}</b>${esc(ROLE[S.u.role])}`;
  if (S.u.merchant_id) return openMerchant(S.u.merchant_id);
  $('#store').innerHTML = `<span class="shopfront bankart">${station('bank')}</span><span><b>${S.u.role === 'admin' ? 'Nền tảng' : 'VPBank'}</b><small>${esc(ROLE[S.u.role])}</small></span>`;
  if (S.u.role === 'bank_rm') return openBank();
  if (S.u.role === 'bank_disputes') return openDisputes();
  return openAdmin();
}

/* ---------- điều hướng: mỗi mục một màn ---------- */
const NAV = [['ov', 'Tổng quan', 'home', 'tong-quan'], ['queue-band', 'Việc cần làm', 'list', 'viec'], ['flow-band', 'Dòng tiền', 'flow', 'dong-tien'], ['cal-band', 'Lịch tiền về', 'cal', 'lich'],
  ['fee-band', 'Phí đã trả', 'receipt', 'phi'], ['rails-band', 'Kênh thu tiền', 'card', 'kenh'], ['pass-band', 'Hộ chiếu doanh thu', 'shield', 'ho-chieu'], ['link-band', 'Kết nối', 'plug', 'ket-noi']];
const SLUG = Object.fromEntries([...NAV.map(n => [n[0], n[3]]), ['ask-band', 'hoi']]);
function renderNav() {
  const act = S.cases.filter(c => c.tier <= 2).length;
  $('#side').innerHTML = NAV.map(([id, l, i]) => `<a href="#/${SLUG[id]}" data-nav="${id}">${ic(i)}<span>${l}</span>${id === 'queue-band' && act ? `<span class="n">${act}</span>` : ''}</a>`).join('');
  $('#ask-open').hidden = false; $('#ask-open').innerHTML = ic('chat') + '<span>Hỏi TrueNet</span>';
  $('#tabbar').innerHTML = [['ov', 'Tổng quan', 'home'], ['queue-band', 'Việc', 'list'], ['ask-band', 'Hỏi', 'chat'], ['flow-band', 'Dòng tiền', 'flow']].map(([id, l, i]) => `<a href="#/${SLUG[id]}" data-nav="${id}">${ic(i)}<span>${l}</span></a>`).join('') + `<button data-side="1">${ic('more')}<span>Thêm</span></button>`;
  $('#tabbar').hidden = false;
}
function go(id, push = true, slug) {
  if (!S.m) return; const same = S.view === id;
  $$('#merchant > .view').forEach(v => v.hidden = v.id !== id); S.view = id; $('#sidebar').classList.remove('open'); hideTip();
  $$('[data-nav]').forEach(a => { const on = a.dataset.nav === id || (id === 'case-band' && a.dataset.nav === 'queue-band'); on ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'); });
  $('#ask-open').classList.toggle('on', id === 'ask-band');
  const h = '#/' + (slug || SLUG[id]); if (push && location.hash !== h) history.pushState({}, '', h);
  if (id === 'ov') renderMap(); if (id === 'link-band' && !S.cx) renderLink(); if (id === 'ask-band') setTimeout(() => $('#ask-q').focus({preventScroll: true}), 30);
  if (!same || push) window.scrollTo(0, 0);
}
function route(push = false) {
  if (!S.m) return; const h = decodeURIComponent(location.hash.replace(/^#\//, '')), o = h.match(/^don\/(ORD-\d{5})$/);
  if (o) return openCase(o[1], push); const id = Object.keys(SLUG).find(k => SLUG[k] === h) || 'ov'; go(id, false);
}
window.addEventListener('popstate', () => route());

/* ---------- cửa hàng ---------- */
async function openMerchant(mid) {
  const u = S.u, [m, all] = await Promise.all([api(`/api/merchants/${mid}/summary`), api(`/api/merchants/${mid}/cases?filter=everything`)]);
  if (S.u !== u) return;
  S.m = m; S.cases = all; S.orderFilter = null; S.lg = {rail: null, st: null, q: '', n: 10};
  $('#store').innerHTML = `${shopfront(m.trade_name, m.industry)}<span><b>${esc(m.trade_name)}</b><small>${esc(mid)}</small></span>`;
  $('#merchant').hidden = false; renderNav(); renderHero(); renderTrio(); renderTie(); renderFlows(); renderFees(); renderAsk(); renderCal(); renderQueue(); renderRails(); route();
  await renderPass();
}
const caseOf = id => S.cases.find(c => c.order_id === id);
function renderHero() {
  const h = S.m.hero, M = S.m.money_map, refund = M ? M.customer_refund_due : h.customer_money;
  $('#h-title').innerHTML = `<span class="num pos">${esc(vnd(h.short))}</span> đang bị thiếu`;
  $('#h-sub').innerHTML = `${refund ? `<b class="neg">${esc(vnd(refund))} phải hoàn cho khách</b> · ` : ''}${h.orders} đơn tính lại theo hợp đồng, chốt 02/12/2026`;
  const D = {'MCH-018': [['ORD-00047','Tiền có rủi ro'], ['ORD-02186','Không mất, không đòi'], ['PASS','Doanh thu thật để vay vốn']], 'MCH-011': [['ORD-00373','Tiền của khách']]}[S.m.merchant_id] || [];
  $('#demos').innerHTML = D.map(([id, l]) => `<button data-demo="${id}">${esc(l)}</button>`).join(''); $('.demo').hidden = !D.length;
}

/* ---------- Dòng sông tiền: kênh -> nơi tiền đang ở ---------- */
const DEST = [['received', 'Đã về', 'ok', 'has'], ['in_transit', 'Đang về, trong hạn', 'wait', 'in_transit'], ['claim', 'Cần đòi', 'bad', 'claim'], ['customer_money', 'Phải hoàn khách', 'cust', 'customer_money'], ['refunded', 'Đã hoàn khách', 'mute', 'refunded'], ['fee', 'Phí theo hợp đồng', 'mute', '']];
function riverData() {
  const M = S.m.money_map, L = M.by_rail.map(r => { const f = {received: r.received - r.customer_money, in_transit: r.in_transit, claim: r.short + r.book_only, customer_money: r.customer_money, refunded: r.refunded, fee: r.fee};
    return {rail: r.rail, n: r.n, paid: r.paid, f, sum: Object.values(f).reduce((s, v) => s + Math.max(0, v), 0)}; }).filter(x => x.sum > 0);
  const show = {received: M.received - M.buckets.customer_money.amount, in_transit: M.buckets.in_transit.amount, claim: S.m.hero.short, customer_money: M.customer_refund_due, refunded: M.buckets.refunded.amount, fee: M.deductions};
  const cnt = {in_transit: M.buckets.in_transit.n, claim: S.m.hero.short_n, customer_money: M.buckets.customer_money.n, refunded: M.buckets.refunded.n};
  const R = DEST.map(([k, l, tone, st]) => ({k, l, tone, st, sum: L.reduce((s, x) => s + Math.max(0, x.f[k]), 0), show: show[k], n: cnt[k]})).filter(x => x.sum > 0);
  return {L, R, total: L.reduce((s, x) => s + x.sum, 0)};
}
let riverW = 0;
function renderMap() {
  const M = S.m.money_map, box = $('#map'); if (!M || !M.by_rail) { $('.river-card').hidden = true; return; } $('.river-card').hidden = false;
  const W = box.clientWidth; if (!W) return; const first = !box.innerHTML; riverW = W;
  const {L, R, total} = riverData(), sm = W < 620, lw = sm ? 84 : 220, rw = sm ? 124 : 236, nb = sm ? 8 : 10, slot = sm ? 30 : 32, rslot = sm ? 58 : 60;
  // k: số px cho mỗi đồng, sao cho hai cột cùng cao và mỗi nút đủ chỗ cho nhãn
  const base = sm ? 250 : 300, k = base / total, hl = L.map(x => Math.max(slot, x.sum * k)), H = Math.max(hl.reduce((a, b) => a + b, 0) + (L.length - 1) * 4, R.reduce((a, x) => a + Math.max(rslot, x.sum * k), 0) + (R.length - 1) * 8);
  const spread = (hs) => { const g = (H - hs.reduce((a, b) => a + b, 0)) / Math.max(1, hs.length - 1); let y = 0; return hs.map(h => { const r = y; y += h + (hs.length > 1 ? g : 0); return r; }); };
  const yl = spread(hl), hr = R.map(x => Math.max(rslot, x.sum * k)), yr = spread(hr), x0 = lw, x1 = W - rw;
  const pl = L.map((x, i) => yl[i] + (hl[i] - x.sum * k) / 2), pr = R.map((x, i) => yr[i] + (hr[i] - x.sum * k) / 2), rib = [];
  L.forEach((x, i) => R.forEach((d, j) => { const v = Math.max(0, x.f[d.k]); if (!v) return; const h = v * k, a = pl[i], b = pr[j], mx = (x0 + nb + x1 - nb) / 2, hh = Math.max(h, 1.6); pl[i] += h; pr[j] += h;
    rib.push(`<path class="rb ${d.tone}" data-lg="${esc(x.rail || 'NONE')}|${d.st}" data-tip="${esc(railOf(x.rail))}: ${esc(vnd(v))} ${esc(d.l.toLowerCase())}" d="M${x0 + nb} ${a.toFixed(1)}C${mx} ${a.toFixed(1)} ${mx} ${b.toFixed(1)} ${x1 - nb} ${b.toFixed(1)}V${(b + hh).toFixed(1)}C${mx} ${(b + hh).toFixed(1)} ${mx} ${(a + hh).toFixed(1)} ${x0 + nb} ${(a + hh).toFixed(1)}Z"/>`); }));
  const bar = (x, ys, hs, i, sum, c) => `<rect class="nb ${c}" x="${x}" y="${(ys[i] + (hs[i] - sum * k) / 2).toFixed(1)}" width="${nb}" height="${Math.max(2, sum * k).toFixed(1)}" rx="3"/>`;
  box.style.height = H + 'px'; box.classList.toggle('draw', first);
  box.innerHTML = `<svg width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" aria-hidden="true"><g class="ribs">${rib.join('')}</g>${L.map((x, i) => bar(x0, yl, hl, i, x.sum, 'src')).join('')}${R.map((x, i) => bar(x1 - nb, yr, hr, i, x.sum, x.tone)).join('')}</svg>` +
    L.map((x, i) => `<button class="rl" data-lg="${esc(x.rail || 'NONE')}|" style="top:${yl[i].toFixed(1)}px;height:${hl[i].toFixed(1)}px;width:${lw - 8}px">${mk(x.rail)}${sm ? '' : `<span>${esc(x.rail ? railOf(x.rail) : 'Sổ ghi thu, không có tiền')}</span>`}<b class="num">${esc(sm ? short(x.paid || x.sum) : vnd(x.paid || x.sum))}</b></button>`).join('') +
    R.map((x, i) => `<button class="rr ${x.tone}" data-lg="|${x.st}" style="top:${yr[i].toFixed(1)}px;height:${hr[i].toFixed(1)}px;width:${rw - 10}px"><span>${esc(x.l)}${x.n ? ` <i>${x.n}</i>` : ''}</span><b class="num">${esc(vnd(x.show))}</b></button>`).join('');
  const ok = M.check.ok; $('#map-check').className = 'badge ' + (ok ? '' : 'ko'); $('#map-check').innerHTML = ok ? `${ic('check')}Cân 0đ cả hai đầu` : `${ic('alert')}Chưa cân: ${vnd(M.check.orders)} / ${vnd(M.check.bank)}`;
}
window.addEventListener('resize', () => { if (S.m && S.view === 'ov' && $('#map').clientWidth !== riverW) renderMap(); });
const taskRow = c => `<button class="task" data-o="${esc(c.order_id)}">${mk(c.rail)}<span class="tx"><b>${esc(NAME[c.code])}</b><small>${esc(c.order_id)} · ${esc(RAILN[c.rail] || c.channel)}</small></span><b class="num ${c.exposure > 0 ? 'pos' : c.exposure < 0 ? 'neg' : 'mut'}">${esc(vnd(Math.abs(c.exposure)))}</b>${ic('right')}</button>`;
function renderTrio() {
  const C = S.m.cash_calendar, act = S.cases.filter(c => c.tier <= 2), up = C ? C.upcoming : [], mx = Math.max(1, ...up.map(d => d.amount));
  const days = up.slice(0, 5).map(d => `<button class="col" data-go="cal-band"><b class="num">${esc(short(d.amount))}</b><i style="height:${Math.max(6, d.amount / mx * 92).toFixed(0)}px"></i><span>${esc(d2(d.due))}</span></button>`).join('');
  $('#trio').innerHTML = `<div class="card"><div class="ch"><h2>Làm trước</h2><button class="lnk" data-go="queue-band">Cả ${act.length} việc</button></div><div class="tasks mini">${act.slice(0, 3).map(taskRow).join('') || '<p class="empty">Không có việc nào cần người xử lý.</p>'}</div></div>
    <div class="card"><div class="ch"><h2>Tiền sắp về</h2><button class="lnk" data-go="cal-band">Xem lịch</button></div>${days ? `<div class="cols">${days}</div>` : '<p class="empty">Không có khoản nào đang về.</p>'}</div>
    ${third()}`;
}
function third() {   // có tiền ngoài bán hàng thì cảnh báo; không thì cho xem phí tháng gần nhất
  const M = S.m.money_map, cap = M ? M.non_sales.owner_capital || 0 : 0, F = S.m.fee_ledger; if (!M) return '';
  if (cap || !F || !F.lines.length) return `<div class="card"><div class="ch"><h2>Trong ${esc(short(M.bank_total))} trên sao kê</h2><button class="lnk" data-go="pass-band">Hộ chiếu</button></div>${splitBar([{label: 'Tiền bán hàng', amount: M.sales_in_bank, tone: 'ok'}, ...(cap ? [{label: 'Chủ nạp vào, không phải doanh thu', amount: cap, tone: 'cust'}] : [])])}</div>`;
  const m = [...F.months].reverse().find(m => m < F.as_of.slice(0, 7)) || F.months[F.months.length - 1], L = F.lines.filter(l => l.month === m), t = L.reduce((s, l) => s + l.amount, 0);
  const g = FG.map(g => [g, L.filter(l => l.group === g[0]).reduce((s, l) => s + l.amount, 0)]).filter(x => x[1] > 0);
  return `<div class="card"><div class="ch"><h2>Phí ${esc(mlab(m))}: ${esc(short(t))}</h2><button class="lnk" data-go="fee-band">Xem phí</button></div><div class="split"><div class="sb" aria-hidden="true">${g.map(([x, v]) => `<i style="flex:${v / t};background:${x[2]}"></i>`).join('')}</div><ul>${g.map(([x, v]) => `<li><i style="background:${x[2]}"></i><span>${esc(x[1])}</span><b class="num">${esc(vnd(v))}</b></li>`).join('')}</ul></div></div>`;
}
const splitBar = ps => { const t = ps.reduce((s, p) => s + Math.abs(p.amount), 0) || 1;
  return `<div class="split"><div class="sb" aria-hidden="true">${ps.map(p => `<i class="${p.tone}" style="flex:${Math.max(.012, Math.abs(p.amount) / t).toFixed(4)}"></i>`).join('')}</div><ul>${ps.map(p => `<li><i class="${p.tone}"></i><span>${esc(p.label)}</span><b class="num">${esc(vnd(p.amount))}</b></li>`).join('')}</ul></div>`; };

/* ---------- khớp sao kê: thác nước ---------- */
function waterfall(steps) {
  let run = 0; const pts = steps.map(s => { const a = s.amt || 0; let lo, hi;
    if (s.k === 'tot') { lo = 0; hi = a; run = a; } else if (s.k === '-') { hi = run; lo = run - a; run = lo; } else { lo = Math.min(run, run + a); hi = Math.max(run, run + a); run += a; }
    return {...s, lo, hi}; });
  const mx = Math.max(1, ...pts.map(p => p.hi));
  return `<div class="wf">${pts.filter(p => p.k === 'tot' || p.amt).map(p => { const sign = p.k === 'tot' ? '' : p.k === '-' || p.amt < 0 ? '−' : '+';
    return `<div class="wf-row ${p.k === 'tot' ? 'tot' : ''} ${p.cls || ''}"><span class="lb">${esc(p.label)}${p.n ? ` <em>${p.n}</em>` : ''}${p.tip ? tip(p.tip) : ''}</span><span class="tr"><i style="left:${(p.lo / mx * 100).toFixed(2)}%;width:${((p.hi - p.lo) / mx * 100).toFixed(2)}%"></i></span><b class="num">${sign}${esc(vnd(Math.abs(p.amt)))}</b></div>`; }).join('')}</div>`;
}
const KINDS = {owner_capital: 'Chủ nạp vào (góp vốn)', interest: 'Lãi tiền gửi', account_fee: 'Phí tài khoản', chargeback: 'Ghi nợ tranh chấp', customer_transfer_unreferenced: 'Chuyển khoản đã khớp riêng'};
function renderTie() {
  const M = S.m.money_map; if (!M) { $('#map-band').hidden = true; return; } $('#map-band').hidden = false;
  const fc = (S.m.fee_changes || []).map(f => `<div class="note ${f.verdict === 'contract_change' ? '' : 'bad'}">${ic(f.verdict === 'contract_change' ? 'info' : 'alert')}<span><b>Phát hiện đổi biểu phí.</b> ${esc(vdate(f.note))}</span></div>`).join('');
  $('#tie').innerHTML = waterfall([{k: 'tot', label: 'Đã về, quy về đơn', amt: M.received}, {k: '-', label: 'Tiền mặt ở két', amt: M.cash},
    {k: '+', label: 'Cấn trừ không gắn đơn', amt: M.unlinked_adjustments, tip: 'Theo thỏa thuận khác, ví dụ phí quảng cáo. Không phải thất thoát.'}, {k: '+', label: 'Chuyển khoản chưa gắn đơn', amt: M.transfers_unapplied},
    {k: 'tot', label: 'Tiền bán hàng vào tài khoản', amt: M.sales_in_bank},
    ...Object.entries(M.non_sales).map(([k, a]) => ({k: '+', label: KINDS[k] || k, amt: a, cls: k === 'owner_capital' ? 'cust' : '', tip: k === 'owner_capital' ? `Không phải doanh thu. ${(S.m.aml_signals || []).map(x => x.line + ' ngày ' + d2(x.date)).join(', ')}` : ''})),
    {k: 'tot', label: 'Tổng sao kê', amt: M.bank_total, n: M.bank_lines + ' dòng'}]) + fc;
  $('#tie-check').className = 'badge ' + (M.check.ok ? '' : 'ko'); $('#tie-check').innerHTML = M.check.ok ? `${ic('check')}Lệch 0đ` : `${ic('alert')}Lệch ${vnd(M.check.bank)}`;
}

/* ---------- Dòng tiền: bảng kênh và sổ giao dịch ---------- */
const FST = {received: ['Đã về đủ', 'ok'], in_transit: ['Đang về', 'wait'], short: ['Cần đòi', 'bad'], book_only: ['Sổ ghi thu, không có tiền', 'bad'], customer_money: ['Tiền của khách', 'cust'], refunded: ['Đã hoàn khách, sửa sổ', 'mute'], no_payment: ['Chưa phát sinh thu', 'mute'], other: ['Ngoài bán hàng', 'mute']};
const MXC = [['paid', 'Khách trả'], ['fee', 'Phí ròng'], ['entitled', 'Đáng nhận'], ['in_transit', 'Đang về'], ['claim', 'Cần đòi'], ['customer_money', 'Tiền của khách'], ['refunded', 'Đã hoàn khách'], ['received', 'Đã về']];
const railOf = r => r ? RAILN[r] || r : 'Không có giao dịch thu';
function flowRows() {
  const M = S.m.money_map;
  return [...M.flows, ...M.bank_other.map(b => ({date: b.date, order_id: b.line, rail: '_bank', state: 'other', paid: null, fee: null, entitled: null, received: b.amount, open: 0, kind: b.kind}))].sort((a, b) => a.date < b.date ? 1 : a.date > b.date ? -1 : 0);
}
const lgLabel = f => f.rail === '_bank' ? KINDS[f.kind] || f.kind : railOf(f.rail);
function lgMatch(f, g) {
  if (g.rail && (f.rail || 'NONE') !== g.rail) return false;
  if (g.st === 'claim' ? !['short', 'book_only'].includes(f.state) : g.st === 'has' ? !f.received || f.rail === '_bank' : g.st && f.state !== g.st) return false;
  const nd = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/gi, 'd').toLowerCase();
  return !g.q || nd([f.order_id, lgLabel(f), FST[f.state][0], d2(f.date)].join(' ')).includes(nd(g.q));
}
function renderFlows() {
  const M = S.m.money_map; if (!M || !M.by_rail) return;
  const R = M.by_rail.map(r => ({...r, claim: r.short + r.book_only})), C = MXC.filter(([k]) => ['paid', 'fee', 'entitled', 'received'].includes(k) || R.some(r => r[k]));
  const T = Object.fromEntries([['n'], ...MXC].map(([k]) => [k, R.reduce((s, r) => s + r[k], 0)]));
  const FK = {in_transit: 'in_transit', claim: 'claim', customer_money: 'customer_money', refunded: 'refunded', received: 'has'}, CL = {in_transit: 'cb', claim: 'pos', customer_money: 'neg'};
  const cell = (r, k, rail) => !r[k] ? `<td class="r z k-${k}">0</td>` : `<td class="r k-${k} ${CL[k] || ''}"><button class="cellb" data-lg="${esc(rail || '')}|${FK[k] || ''}">${esc(vnd(r[k]))}</button></td>`;
  const where = r => { const p = [['ok', r.received - r.customer_money], ['wait', r.in_transit], ['bad', r.claim], ['cust', r.customer_money], ['mute', r.refunded]], t = p.reduce((s, x) => s + Math.max(0, x[1]), 0); return t ? `<span class="wbar" aria-hidden="true">${p.filter(x => x[1] > 0).map(([c, v]) => `<i class="${c}" style="flex:${(v / t).toFixed(4)}"></i>`).join('')}</span>` : ''; };
  const oth = M.bank_other.reduce((s, b) => s + b.amount, 0);
  $('#mx').innerHTML = `<thead><tr><th>Kênh</th>${C.map(([k, l]) => `<th class="r k-${k}">${l}</th>`).join('')}<th>Tiền ở đâu</th></tr></thead><tbody>${R.map(r => `<tr><td><button class="cellb nm" data-lg="${esc(r.rail || 'NONE')}|">${mk(r.rail)}<span>${esc(railOf(r.rail))}<small>${r.n} đơn</small></span></button></td>${C.map(([k]) => cell(r, k, r.rail || 'NONE')).join('')}<td>${where(r)}</td></tr>`).join('')}</tbody>
    <tfoot><tr><td>Tổng bán hàng</td>${C.map(([k]) => cell(T, k, '')).join('')}<td>${where(T)}</td></tr>${M.bank_other.length ? `<tr class="oth"><td><button class="cellb nm" data-lg="_bank|other">${mk('_bank')}<span>Ngoài bán hàng<small>góp vốn, lãi, phí tài khoản</small></span></button></td>${C.slice(1).map(([k]) => `<td class="k-${k === 'received' ? 'x' : k}"></td>`).join('')}<td class="r"><button class="cellb" data-lg="_bank|other">${esc(vnd(oth))}</button></td><td></td></tr>` : ''}</tfoot>`;
  const ok = T.paid === M.paid && T.entitled === M.entitled && T.received === M.received;
  $('#flow-check').className = 'badge ' + (ok ? '' : 'ko'); $('#flow-check').innerHTML = ok ? `${ic('check')}${T.n} đơn, khớp tổng` : `${ic('alert')}Chưa khớp tổng`;
  renderLedger();
}
function renderLedger() {
  const g = S.lg, all = flowRows(), base = all.filter(f => lgMatch(f, {...g, st: null})), rows = all.filter(f => lgMatch(f, g));
  const tabs = [[null, 'Tất cả'], ['received', 'Đã về đủ'], ['in_transit', 'Đang về'], ['claim', 'Cần đòi'], ['customer_money', 'Tiền của khách'], ['other', 'Ngoài bán hàng']];
  $('#lg-f').innerHTML = (g.rail ? `<button class="on-r" data-lg="|${esc(g.st || '')}" aria-label="Bỏ lọc kênh">${mk(g.rail === 'NONE' ? null : g.rail)}${esc(g.rail === '_bank' ? 'Ngoài bán hàng' : railOf(g.rail === 'NONE' ? null : g.rail))}${ic('x')}</button>` : '') +
    tabs.map(([k, l]) => [k, l, base.filter(f => lgMatch(f, {st: k})).length]).filter(([k, , n]) => n || !k || k === g.st).map(([k, l, n]) => `<button data-lg="${esc(g.rail || '')}|${k || ''}" aria-pressed="${g.st === k}">${l}<em>${n}</em></button>`).join('');
  $('#lg tbody').innerHTML = rows.slice(0, g.n).map(f => { const [l, c] = FST[f.state], bank = f.rail === '_bank';
    return `<tr ${bank ? '' : `data-o="${esc(f.order_id)}"`}><td data-l="Đơn"><b>${esc(f.order_id)}</b><small>${esc(d2(f.date))}</small></td><td data-l="Kênh"><span class="rk">${mk(f.rail)}${esc(lgLabel(f))}</span></td><td data-l="Khách trả" class="r">${vnd(f.paid)}</td><td data-l="Phí" class="r">${vnd(f.fee)}</td><td data-l="Đáng nhận" class="r">${vnd(f.entitled)}</td><td data-l="Đã về" class="r">${vnd(f.received)}</td><td data-l="Ở đâu"><span class="pill ${c}">${esc(l)}</span>${f.state === 'in_transit' && f.due ? ` <small class="in">hạn ${esc(d2(f.due))}</small>` : ''}${['short', 'book_only', 'customer_money'].includes(f.state) ? ` <b class="num ${f.state === 'customer_money' ? 'neg' : 'pos'}">${esc(vnd(Math.abs(f.open)))}</b>` : ''}</td></tr>`; }).join('') || '<tr><td colspan="7" class="empty">Không có giao dịch nào khớp bộ lọc.</td></tr>';
  $('#lg-more').innerHTML = `<span>${Math.min(g.n, rows.length)}/${rows.length} dòng, đã về <b class="num">${vnd(rows.reduce((s, f) => s + f.received, 0))}</b></span>${rows.length > g.n ? '<button id="lg-all">Xem hết</button>' : ''}`;
  if ($('#lg-all')) $('#lg-all').onclick = () => { S.lg.n = 1e6; renderLedger(); };
}
function ledgerCSV() {
  const q = v => { let s = String(v ?? ''); if (typeof v === 'string' && /^[=+\-@\t]/.test(s)) s = "'" + s; return '"' + s.replace(/"/g, '""') + '"'; };
  const rows = flowRows().filter(f => lgMatch(f, S.lg)).map(f => [f.date, f.order_id, lgLabel(f), f.paid, f.fee, f.entitled, f.received, FST[f.state][0], Math.abs(f.open || 0), f.due]);
  const url = URL.createObjectURL(new Blob(['\ufeff' + [['Ngày', 'Mã', 'Kênh', 'Khách trả', 'Phí', 'Đáng nhận', 'Đã về', 'Trạng thái', 'Còn lệch', 'Hạn về'], ...rows].map(r => r.map(q).join(',')).join('\r\n')], {type: 'text/csv;charset=utf-8'}));
  const a = document.createElement('a'); a.href = url; a.download = `so-dong-tien-${S.m.merchant_id}.csv`; a.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/* ---------- Lịch tiền về ---------- */
const addD = (d, n) => new Date(new Date(d + 'T00:00:00Z').getTime() + n * 864e5).toISOString().slice(0, 10), dow = d => new Date(d + 'T00:00:00Z').getUTCDay();
function renderCal() {
  const C = S.m.cash_calendar; if (!C) return; const by = Object.fromEntries(C.upcoming.map(d => [d.due, d])), mx = Math.max(1, ...C.upcoming.map(d => d.amount));
  const last = C.upcoming.map(d => d.due).sort().pop() || AS_OF, start = addD(AS_OF, -((dow(AS_OF) + 6) % 7)), weeks = Math.max(2, Math.ceil(((new Date(last) - new Date(start)) / 864e5 + 1) / 7));
  const re = {}; C.upcoming.forEach(d => { const k = addD(d.recheck_after, 1); re[k] = (re[k] || 0) + d.n; });
  if (!by[S.day]) S.day = (C.upcoming.find(d => d.due >= AS_OF) || C.upcoming[0] || {}).due;
  const cell = d => { const x = by[d], now = d === AS_OF, w = [0, 6].includes(dow(d)); const inner = `<span class="dd">${esc(d2(d))}${now ? '<em>chốt</em>' : ''}</span>${x ? `<b class="num">${esc(short(x.amount))}</b><span class="mks">${Object.keys(x.sources).map(r => mk(r, 'xs')).join('')}</span><i style="height:${(x.amount / mx * 34 + 6).toFixed(0)}px"></i>` : re[d] ? `<span class="rem">${ic('flag')}hỏi lại nếu chưa về</span>` : ''}`;
    return x ? `<button class="cd has${d === S.day ? ' on' : ''}${now ? ' now' : ''}" data-day="${d}" aria-pressed="${d === S.day}">${inner}</button>` : `<div class="cd${w ? ' we' : ''}${now ? ' now' : ''}">${inner}</div>`; };
  const D = by[S.day], late = C.overdue, ml = Math.max(1, ...late.map(o => o.late_bd));
  $('#cal').innerHTML = `<div class="card"><div class="ch"><h2>Đang về, không cần làm gì</h2><b class="num cb">${esc(vnd(C.upcoming.reduce((s, d) => s + d.amount, 0)))}</b></div>
      <div class="cg"><div class="cw">${['T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'CN'].map(x => `<span>${x}</span>`).join('')}</div>${Array.from({length: weeks * 7}, (_, i) => cell(addD(start, i))).join('')}</div>
      ${D ? `<div class="dayd"><div><b>${esc(WD[dow(D.due)])} ${esc(d2(D.due))}</b><span>${D.n} khoản. Chỉ hỏi lại nếu chưa về sau ${esc(d2(D.recheck_after))}.</span></div><div class="tasks mini">${D.orders.map(o => { const c = caseOf(o), f = S.m.money_map.flows.find(f => f.order_id === o) || {}; return `<button class="task" data-o="${esc(o)}">${mk(c && c.rail)}<span class="tx"><b>${esc(railOf(c && c.rail))}</b><small>${esc(o)}</small></span><b class="num cb">${esc(vnd(f.open))}</b>${ic('right')}</button>`; }).join('')}</div></div>` : '<p class="empty">Không có khoản nào đang về.</p>'}</div>
    <div class="card"><div class="ch"><h2>Đã trễ, cần người xử lý</h2><b class="num pos">${esc(vnd(late.reduce((s, o) => s + o.amount, 0)))}</b></div>
      <div class="lates">${late.slice(0, 8).map(o => { const c = caseOf(o.order_id); return `<button class="late" data-o="${esc(o.order_id)}">${mk(c && c.rail)}<span class="tx"><b>${esc(NAME[o.code])}</b><span class="lb"><i style="width:${(o.late_bd / ml * 100).toFixed(0)}%"></i></span><small>trễ ${o.late_bd} ngày làm việc</small></span><b class="num pos">${esc(vnd(o.amount))}</b></button>`; }).join('') || '<p class="empty">Không có khoản trễ.</p>'}</div></div>`;
}

/* ---------- Phí đã trả ---------- */
const FG = [['platform', 'Phí sàn TMĐT', 'var(--f1)'], ['payment', 'Phí cổng, ví', 'var(--f2)'], ['cod', 'Phí thu hộ COD', 'var(--f3)'], ['tax', 'Khấu trừ trên payout', 'var(--f4)'], ['bank', 'Phí tài khoản', 'var(--f5)']];
const FTN = {payment_fee:'phí thanh toán',commission:'hoa hồng',shipping_fee:'phí ship nhà bán chịu',penalty:'phạt',adjustment:'cấn trừ không gắn đơn',withholding:'khấu trừ',account_fee:'phí tài khoản'};
const ftn = l => l.group === 'cod' && l.type === 'payment_fee' ? 'phí thu hộ' : FTN[l.type] || l.type;
const mlab = m => `T${+m.slice(5)}/${m.slice(0, 4)}`;
function renderFees() {
  const F = S.m.fee_ledger; if (!F || !F.lines.length) { $('#fees').innerHTML = '<p class="empty card">Chưa có dòng phí nào.</p>'; return; }
  const asMonth = F.as_of.slice(0, 7);
  if (!S.fee || !F.months.includes(S.fee.month)) S.fee = {month: [...F.months].reverse().find(m => m < asMonth) || F.months[F.months.length - 1], key: null};
  const M = S.fee.month, L = F.lines.filter(l => l.month === M), sum = a => a.reduce((s, l) => s + l.amount, 0);
  const sales = g => F.sales.filter(x => x.month === M && L.some(l => l.group === g && l.provider === x.provider)).reduce((s, x) => s + x.amount, 0);
  const cmp = a => { const c = a.filter(l => l.contract != null); return {n: c.length, over: c.reduce((s, l) => s + l.amount - l.contract, 0), bad: c.filter(l => l.amount !== l.contract).length}; };
  const status = a => { const c = cmp(a); return c.bad ? `<span class="pill bad">vượt hợp đồng ${vnd(c.over)}</span>` : c.n ? '<span class="pill ok">đúng hợp đồng</span>' : '<span class="pill mute">ngoài biểu phí</span>'; };
  const cAll = cmp(L), groups = FG.map(g => [g, L.filter(l => l.group === g[0])]).filter(([, a]) => a.length);
  $('#fee-check').innerHTML = cAll.bad ? `${ic('alert')}${cAll.bad} dòng vượt hợp đồng` : `${ic('check')}${cAll.n} dòng khớp hợp đồng`; $('#fee-check').className = 'badge' + (cAll.bad ? ' ko' : '');
  $('#fee-sub').innerHTML = `${esc(mlab(M))} bị trừ <b class="num">${vnd(sum(L))}</b>`;
  const sub = a => { const m = new Map(); a.forEach(l => { const k = `${l.group}|${l.provider}|${l.type}`; m.set(k, [...(m.get(k) || []), l]); }); return [...m].sort((x, y) => sum(y[1]) - sum(x[1])); };
  const mt = F.months.map(m => [m, FG.map(g => [g, sum(F.lines.filter(l => l.month === m && l.group === g[0]))])]), mx = Math.max(1, ...mt.map(([, a]) => a.reduce((s, x) => s + x[1], 0)));
  $('#fees').innerHTML = `<div class="card"><div class="ch"><h2>Theo tháng nhà cung cấp trừ tiền</h2></div><div class="ftr">${mt.map(([m, a]) => { const t = a.reduce((s, x) => s + x[1], 0);
      return `<button class="fcol${m === M ? ' on' : ''}" data-fm="${m}" aria-pressed="${m === M}" data-tip="${esc(a.filter(x => x[1]).map(([g, v]) => `${g[1]} ${vnd(v)}`).join(', '))}"><b class="num">${esc(short(t))}</b><span class="stk" style="height:${(t / mx * 210).toFixed(0)}px">${a.filter(x => x[1]).map(([g, v]) => `<i style="flex:${v};background:${g[2]}"></i>`).join('')}</span><span>${esc(mlab(m))}${m >= asMonth ? '<small>chưa hết</small>' : ''}</span></button>`; }).join('')}</div>
      <div class="flg">${FG.filter(g => F.lines.some(l => l.group === g[0])).map(g => `<span><i style="background:${g[2]}"></i>${esc(g[1])}</span>`).join('')}</div></div>
    <div class="card"><div class="ch"><h2>Trả cho ai trong ${esc(mlab(M))}</h2></div>${groups.map(([g, a]) => { const sl = sales(g[0]);
      return `<div class="fg"><div class="fgh"><i style="background:${g[2]}"></i><b>${esc(g[1])}</b>${sl && g[0] !== 'tax' ? `<small>${pct(sum(a), sl)} doanh số</small>` : ''}${status(a)}<b class="num">${vnd(sum(a))}</b></div>
      ${sub(a).map(([k, b]) => `<button class="frow${S.fee.key === k ? ' on' : ''}" data-fk="${esc(k)}" aria-expanded="${S.fee.key === k}">${mk(b[0].provider)}<span>${esc(PROVN[b[0].provider] || b[0].provider)}<small>${esc(ftn(b[0]))}, ${b.length} dòng</small></span><b class="num">${vnd(sum(b))}</b>${ic('right')}</button>`).join('')}</div>`; }).join('')}</div>`;
  renderFeeEv();
}
function renderFeeEv() {
  const F = S.m.fee_ledger, k = S.fee && S.fee.key; if (!k) { $('#fee-ev').innerHTML = ''; return; }
  const [g, p, t] = k.split('|'), L = F.lines.filter(l => l.month === S.fee.month && l.group === g && l.provider === p && l.type === t), tot = L.reduce((s, l) => s + l.amount, 0), anyC = L.some(l => l.contract != null);
  $('#fee-ev').innerHTML = `<div class="card flush fev"><div class="ch pad"><h2>${mk(p)}${esc(PROVN[p] || p)}, ${esc(ftn(L[0]))} ${esc(mlab(S.fee.month))}</h2><button class="icon" data-fk="${esc(k)}" aria-label="Đóng bằng chứng">${ic('x')}</button></div>
    <div class="scroll"><table><thead><tr><th>Ngày trừ</th><th>Đơn</th><th>Dòng ${g === 'bank' ? 'sao kê' : 'quyết toán'}</th><th class="r">Bị trừ</th>${anyC ? '<th class="r">Theo hợp đồng</th><th class="r">Chênh</th>' : ''}<th>Sao kê</th></tr></thead><tbody>
    ${L.slice(0, 300).map(l => { const d = l.contract == null ? null : l.amount - l.contract;
      return `<tr class="${d ? 'over' : ''}"><td>${esc(d2(l.date))}</td><td>${l.order ? `<button class="oid" data-o="${esc(l.order)}">${esc(l.order)}</button>` : '<span class="mut">không gắn đơn</span>'}</td><td class="mut">${esc([l.stl, l.id].filter(Boolean).join(' / '))}</td><td class="r num">${vnd(l.amount)}</td>${anyC ? `<td class="r num">${l.contract == null ? '—' : vnd(l.contract)}</td><td class="r num ${d ? 'pos' : 'mut'}">${d ? vnd(d) : d === 0 ? '0đ' : '—'}</td>` : ''}<td class="mut">${esc(l.bank || 'chưa chi trả')}</td></tr>`; }).join('')}
    </tbody><tfoot><tr><td colspan="3">Tổng ${L.length} dòng, khớp số trên thẻ</td><td class="r num">${vnd(tot)}</td>${anyC ? `<td class="r num">${vnd(L.reduce((s, l) => s + (l.contract || 0), 0))}</td><td class="r num">${vnd(L.reduce((s, l) => s + (l.contract == null ? 0 : l.amount - l.contract), 0))}</td>` : ''}<td></td></tr></tfoot></table></div></div>`;
}

/* ---------- Việc cần làm ---------- */
const LANES = [['act', 'Cần người duyệt', c => c.tier <= 2, 'bad'], ['wait', 'Đang về, chỉ theo dõi', c => c.tier === 4, 'wait'], ['books', 'Chỉ sửa sổ', c => c.tier === 3, 'mute'], ['all', 'Tất cả', c => c.tier <= 4, '']];
function renderQueue() {
  const s = a => a.reduce((t, c) => t + Math.abs(c.exposure), 0), of = S.orderFilter;
  $('#filters').innerHTML = LANES.map(([k, l, f, t]) => { const a = S.cases.filter(f), w = k === 'wait' ? S.m.hero.in_transit : s(a); return `<button class="lane ${t}" data-f="${k}" aria-pressed="${!of && S.filter === k}"><span>${l}</span><b class="num">${a.length}</b><small class="num">${k === 'all' ? 'mọi ngoại lệ' : k === 'books' ? 'tiền đã đủ' : esc(vnd(w))}</small></button>`; }).join('');
  const rows = of ? S.cases.filter(c => of.ids.includes(c.order_id)) : S.cases.filter(LANES.find(x => x[0] === S.filter)[2]), act = S.cases.filter(c => c.tier <= 2);
  $('#q-sub').textContent = act.length ? `${act.filter(c => c.exposure < 0).length ? 'Tiền của khách làm trước, rồi tới' : 'Xếp theo'} khoản lớn và để lâu nhất` : 'Không có việc nào chờ duyệt';
  const G = [['Tiền của khách, phải hoàn', rows.filter(c => c.tier <= 2 && c.exposure < 0)], ['Cần đòi', rows.filter(c => c.tier <= 2 && c.exposure >= 0)], ['Chỉ sửa sổ', rows.filter(c => c.tier === 3)], ['Đang về, trong hạn', rows.filter(c => c.tier === 4)], ['Khớp', rows.filter(c => c.tier === 5)]].filter(g => g[1].length);
  const flow = Object.fromEntries((S.m.money_map ? S.m.money_map.flows : []).map(f => [f.order_id, f]));
  $('#queue').innerHTML = G.map(([t, a]) => `<h2>${t}</h2>${a.map(c => { const st = c.proposal_status, done = ['submitted_by_human', 'done_by_human'].includes(st), i = ['suggested', 'prepared', 'approved_l1', 'approved_l2', 'bank_reviewed', 'ready', 'submitted_by_human', 'done_by_human'].indexOf(st), prog = i < 0 ? 0 : i === 0 ? 0 : i < 5 ? 1 : i === 5 ? 2 : 3, w = c.tier === 4, f = flow[c.order_id] || {};
    return `<button class="task" data-o="${esc(c.order_id)}">${mk(c.rail)}<span class="tx"><b>${esc(NAME[c.code])}</b><small>${esc(c.order_id)} · ${esc(RAILN[c.rail] || c.channel)}</small></span>
      <span class="late-n">${w ? `hạn ${esc(d2(f.due))}` : c.ageing > 0 ? `${c.ageing} ngày` : ''}</span><span class="own">${w ? 'Không cần làm gì' : esc(TEAM[c.owner] || '')}</span>
      <span class="prog ${done ? 'done' : ''}" title="${esc(PST[st] || '')}">${w || !st ? '' : `<i class="${prog > 0 ? 'y' : ''}"></i><i class="${prog > 1 ? 'y' : ''}"></i><i class="${prog > 2 ? 'y' : ''}"></i><small>${esc(PSHORT[st] || '')}</small>`}</span>
      <b class="num ${w ? 'cb' : c.exposure > 0 ? 'pos' : c.exposure < 0 ? 'neg' : 'mut'}">${esc(vnd(w ? f.open : Math.abs(c.exposure)))}</b>${ic('right')}</button>`; }).join('')}`).join('') || '<p class="empty">Không có khoản nào.</p>';
}

/* ---------- Hồ sơ một đơn ---------- */
const HOL = ['2026-09-02'];
const isBD = d => { const w = dow(d); return w > 0 && w < 6 && !HOL.includes(d); };
const nextBD = d => { do { d = addD(d, 1); } while (!isBD(d)); return d; };
function baseDay(c, k) {
  const p = c.pack.payments.find(x => x.status === 'success' || x.status === 'collected_by_carrier') || c.pack.payments.find(x => x.status === 'held' || x.status === 'partial');
  const ts = (c.rail === 'COD' || !p) ? c.order_time : (p.completed_at || p.initiated_at); const day = ts.slice(0, 10), hr = +ts.slice(11, 13), cut = k ? k.cutoff_hour : 24;
  const off = !isBD(day), late = hr >= cut;
  return {base: late || off ? nextBD(day) : day, why: `${c.rail === 'COD' ? 'đặt' : 'thu'} ${WD[dow(day)]} ${d2(day)} ${ts.slice(11, 16)}` + (off ? ', ngày nghỉ' : '') + (late ? `, sau ${cut}h` : '')};
}
const STN = {success: 'đã thu', collected_by_carrier: 'hãng đã thu hộ', pending: 'đang chờ', held: 'bị giữ', partial: 'thu một phần', failed: 'thất bại', expired: 'hết hạn', cancelled: 'đã hủy', delivered: 'đã giao', completed: 'hoàn tất', returned: 'trả hàng', shipping: 'đang giao', in_transit: 'đang giao', processing: 'đang xử lý', refunded: 'đã hoàn', remitted: 'đã nộp'};
const stn = s => STN[s] || s;
function hops(c) {
  const p = c.pack, ok = p.payments.filter(x => x.status === 'success' || x.status === 'collected_by_carrier'), wait = c.code === 'IN_TRANSIT', st = (cl, art, t, s) => ({cl, art, t, s}), cash = c.rail === 'CASH', cod = c.rail === 'COD';
  const pay = ok.length > 1 ? st('cust', 'pay', 'Thu tiền', `${ok.length} lần thành công`) : ok.length ? st('ok', cod || cash ? 'cash' : 'pay', 'Thu tiền', vnd(ok[0].amount_vnd)) : st(p.payments.length ? 'bad' : 'wait', 'pay', 'Thu tiền', p.payments.length ? p.payments.map(x => stn(x.status)).join(', ') : 'không có giao dịch');
  const sl = p.settlement_lines, sum = sl.reduce((s, x) => s + x.amount_vnd, 0), art = cod ? 'truck' : 'slip', T = cod ? 'Hãng nộp COD' : 'Quyết toán';
  const settle = sl.length ? st(['FEE_OVERCHARGE','SHIPPING_OMITTED','PAYOUT_NETTING'].includes(c.code) ? 'bad' : c.code === 'DUPLICATE_CAPTURE' ? 'cust' : 'ok', art, T, vnd(sum)) : cash ? st('ok', 'cash', 'Vào két', 'không qua payout')
    : p.shipment.length && p.shipment[0].remittance_status === 'pending' ? st(wait ? 'wait' : 'bad', 'truck', 'Hãng nộp COD', wait ? `hạn ${d2(c.internal)}` : 'chưa nộp') : st(wait ? 'wait' : c.exc && c.exposure ? 'bad' : 'wait', art, T, wait ? `hạn ${d2(c.internal)}` : 'chưa có');
  const bl = p.bank_lines, bank = bl.length ? st(bl.some(x => x.amount_vnd < 0) ? 'bad' : c.code === 'TRANSFER_UNMATCHED' ? 'cust' : c.code === 'DUPLICATE_CAPTURE' ? 'cust' : 'ok', 'bank', 'Tài khoản', bl.length > 1 ? `${bl.length} dòng sao kê` : vnd(bl[0].amount_vnd)) : st(cash ? 'ok' : wait ? 'wait' : 'bad', 'bank', cash ? 'Kiểm quỹ' : 'Tài khoản', cash ? 'tiền mặt' : 'chưa có báo có');
  const b = p.books, bookBad = c.tier === 3 || ['ORDER_MAPPING_ERROR','FALSE_PAYMENT_SUCCESS'].includes(c.code), open = b.open_ar + b.liability_3387;
  return [st(c.code === 'CANCEL_NOT_REFUNDED' ? 'cust' : 'ok', 'shop', 'Đơn hàng', stn(p.order.fulfillment)), pay, settle, bank, st(bookBad ? 'cust' : 'ok', 'book', 'Sổ sách', open ? `treo ${vnd(open)}` : 'đã ghi')];
}
function journey(c) {
  const H = hops(c), w = c.code === 'IN_TRANSIT'; let k = H.findIndex(h => h.cl !== 'ok'); const f = w && S.m ? (S.m.money_map.flows.find(f => f.order_id === c.order_id) || {}).open : null;
  const tag = k < 0 ? '' : w ? `${f != null ? vnd(f) + ' ' : ''}đang trên đường` : c.exposure > 0 ? `${vnd(c.exposure)} dừng ở đây` : c.exposure < 0 ? `thừa ${vnd(c.exposure).replace('−', '')} từ đây` : 'chỉ sổ sách lệch';
  return `<ol class="jour ${k < 0 ? 'all' : ''}">${H.map((h, i) => `<li class="${h.cl} ${i === k ? 'stop' : ''} ${k >= 0 && i > k ? 'after' : ''}">${i === k ? `<span class="coin num">${esc(tag)}</span>` : ''}<span class="stn">${station(h.art)}${h.cl === 'ok' ? `<i>${ic('check')}</i>` : h.cl === 'wait' ? `<i>${ic('clock')}</i>` : `<i>${ic('alert')}</i>`}</span><b>${esc(h.t)}</b><span>${esc(h.s)}</span></li>`).join('')}</ol>`;
}
function mathHTML(c, od, k) {
  if (c.net_ref == null) return '<p class="empty">Không có giao dịch thu thành công nên không phát sinh số phải nhận hay ngày payout.</p>';
  const rows = [['Giá bán', od.seller_basis, 'ink'], od.discount_platform && ['Trợ giá sàn', od.discount_platform, 'ink'], od.shipping_customer && ['Ship khách trả', od.shipping_customer, 'ink'], ['Phí xử lý', -c.fee, 'mute', k ? `${((k.percent_bps + k.payment_fee_bps) / 100).toString().replace('.', ',')}%${k.fixed_fee_vnd ? ' + ' + vnd(k.fixed_fee_vnd) : ''}` : ''],
    c.com && ['Hoa hồng', -c.com, 'mute', `${(k.commission_bps / 100).toString().replace('.', ',')}%`], c.wh && ['Khấu trừ payout', -c.wh, 'mute', `${(k.withholding_bps / 100).toString().replace('.', ',')}%, điều khoản giả lập`], od.shipping_merchant && ['Ship shop chịu', -od.shipping_merchant, 'mute']].filter(Boolean);
  const mx = Math.max(...rows.map(r => Math.abs(r[1])), c.net_ref, c.actual, 1), row = ([l, v, t, n], cl = '', id = '') => `<div class="mr ${cl}"><span>${esc(l)}${n ? `<small>${esc(n)}</small>` : ''}</span><i class="${t}" style="width:${(Math.abs(v) / mx * 100).toFixed(1)}%"></i><b class="num" ${id}>${esc(vnd(v))}</b></div>`;
  return `<div class="math">${rows.map(r => row(r)).join('')}${row([c.net == null ? 'Đáng nhận (tham chiếu)' : 'Đáng nhận', c.net_ref, 'ok', k ? k.contract_id : ''], 'tot', 'id="net"')}${row(['Thực nhận', c.actual, c.exposure > 0 ? 'bad' : c.exposure < 0 ? 'cust' : 'ok'], 'tot')}</div>`;
}
function slaHTML(c, k) {
  if (!c.internal) return ''; const bd = baseDay(c, k), days = (a, b) => (new Date(b) - new Date(a)) / 864e5, late = c.code !== 'IN_TRANSIT' && c.ageing > 0, hold = c.exposure <= 0;
  const pts = [[bd.base, 'Bắt đầu tính', bd.why], [c.internal, 'Hạn payout', `ân hạn tới ${d2(c.grace)}`]];
  if (late) { const a = Math.max(1, days(bd.base, c.internal)), b = Math.max(1, days(c.internal, AS_OF)), t = a + b, p = Math.min(.7, Math.max(.3, a / t));
    return `<div class="sla"><div class="tk"><i class="ok" style="flex:${p}"></i><i class="${hold ? 'cust' : 'bad'}" style="flex:${1 - p}"><span>${hold ? 'đã treo' : 'trễ'} ${c.ageing} ngày làm việc</span></i></div><div class="pt" style="grid-template-columns:${p}fr ${1 - p}fr auto">${pts.map(([d, l, s], i) => `<div><b ${i ? 'id="due"' : ''}>${esc(d2(d))}</b><span>${esc(l)}</span><small>${esc(s)}</small></div>`).join('')}<div class="e"><b>02/12</b><span>Ngày chốt</span></div></div></div>`; }
  const open = AS_OF <= c.grace && !c.actual;
  return `<div class="sla"><div class="tk"><i class="${open ? 'wait' : 'ok'}" style="flex:3"></i><i class="g" style="flex:1"></i></div><div class="pt" style="grid-template-columns:3fr 1fr auto"><div><b>${esc(d2(bd.base))}</b><span>Bắt đầu tính</span><small>${esc(bd.why)}</small></div><div><b id="due">${esc(d2(c.internal))}</b><span>Hạn payout</span>${c.internal === AS_OF ? '<small>đúng ngày chốt</small>' : ''}</div><div class="e"><b>${esc(d2(c.grace))}</b><span>Hết ân hạn</span></div></div></div>`;
}
function docs(c) {   // mỗi chứng từ một phiếu; thiếu chứng từ thì chừa đúng ô trống
  const p = c.pack, D = [], add = (art, t, id, rows, cl = '') => D.push(`<article class="doc ${cl}" ${id ? `id="ev-${esc(id)}"` : ''}><header>${station(art)}<div><b>${esc(t)}</b><small>${esc(id || '')}</small></div></header>${kv(rows)}</article>`), none = (art, t, s) => D.push(`<article class="doc miss"><header>${station(art)}<div><b>${esc(t)}</b><small>${esc(s)}</small></div></header></article>`);
  const m = v => v == null ? null : `<span class="num">${esc(vnd(v))}</span>`, e = v => v == null || v === '' ? null : esc(vdate(String(v).slice(0, 16).replace('T', ' ')));
  const o = p.order; add('shop', 'Đơn hàng', o.order_id, [['Khách trả', m(o.customer_payable)], ['Trạng thái', esc(stn(o.fulfillment))], ['Đặt lúc', e(o.order_time)], ['Người mua', esc(o.customer)]]);
  const LT = {sale: 'Tiền bán', payment_fee: 'Phí', commission: 'Hoa hồng', shipping_fee: 'Phí ship', withholding: 'Khấu trừ', penalty: 'Phạt', adjustment: 'Cấn trừ', refund: 'Hoàn tiền', platform_subsidy: 'Trợ giá sàn', shipping_customer: 'Ship khách trả'};
  const dup = p.payments.filter(x => x.status === 'success').length > 1;
  p.payments.forEach(x => add(c.rail === 'COD' ? 'cash' : 'pay', 'Thu tiền', x.payment_id, [['Số tiền', m(x.amount_vnd)], ['Trạng thái', esc(stn(x.status))], ['Lúc', e(x.completed_at || x.initiated_at)], ['Nội dung', esc(x.description)], ['Ghi chú', x.failure_reason ? esc(x.failure_reason) : null]], dup ? 'warn' : ''));
  p.shipment.forEach(x => add('truck', `Vận đơn ${PROVN[x.carrier] || x.carrier}`, x.shipment_id, [['Thu hộ', m(x.cod_amount_vnd)], ['Phí hãng', m(x.carrier_fee_vnd)], ['Hạn nộp', x.expected_remit_date ? esc(d2(x.expected_remit_date)) : null], ['Nộp tiền', x.remittance_status === 'pending' ? 'chưa nộp' : esc(stn(x.remittance_status))]], x.remittance_status === 'pending' && c.exposure > 0 ? 'hot' : ''));
  const g = {}; p.settlement_lines.forEach(x => (g[x.settlement_id] = g[x.settlement_id] || []).push(x));
  Object.entries(g).forEach(([id, a]) => add('slip', 'Quyết toán', id, [...a.slice(0, 6).map(x => [LT[x.line_type] || x.line_type, m(x.amount_vnd)]), a.length > 1 && ['Cộng', m(a.reduce((s, x) => s + x.amount_vnd, 0)), 'sum']], ['FEE_OVERCHARGE', 'SHIPPING_OMITTED', 'PAYOUT_NETTING'].includes(c.code) ? 'hot' : ''));
  if (!p.settlement_lines.length && c.rail !== 'CASH' && c.rail !== 'COD' && p.payments.length) none('slip', 'Quyết toán', 'chưa có dòng nào');
  p.bank_lines.forEach(x => add('bank', 'Sao kê', x.statement_line_id, [['Báo có', m(x.amount_vnd)], ['Ngày', e(x.booking_date)], ['Từ', esc(x.counterparty)], ['Nội dung', esc(x.description)]]));
  if (!p.bank_lines.length && c.rail !== 'CASH') none('bank', 'Sao kê', 'chưa có báo có');
  p.refund.forEach(x => add('cash', 'Hoàn tiền', x.refund_id, Object.entries(x).filter(([k]) => /amount|status|_at$|date/.test(k)).slice(0, 4).map(([k, v]) => [/amount/.test(k) ? 'Số tiền' : /status/.test(k) ? 'Trạng thái' : 'Lúc', /amount/.test(k) ? m(v) : /status/.test(k) ? esc(stn(v)) : e(v)])));
  const b = p.books; add('book', 'Sổ sách', b.journal, [['Doanh thu 511', m(b.revenue_511)], ['Đã ghi tiền về', m(b.bank_booked + b.cash_booked)], ['Phí đã ghi', m(b.fee_booked)], ['Còn treo', m(b.open_ar + b.liability_3387)]], c.tier === 3 ? 'warn' : '');
  const k = p.contract[0]; if (k) add('slip', 'Hợp đồng', k.contract_id, [['Phí', esc(`${((k.percent_bps + k.payment_fee_bps) / 100).toString().replace('.', ',')}%`) + (k.fixed_fee_vnd ? ` + ${m(k.fixed_fee_vnd)}` : '')], ['Hạn trả', `${k.sla_business_days} ngày làm việc`], ['Giờ chốt', `${k.cutoff_hour}h`], ['Hiệu lực từ', e(k.effective_from)]]);
  return `<div class="docs">${D.join('')}</div>`;
}
async function openCase(oid, push = true, target = '#case') {
  const u = S.u; let c; try { c = await api(`/api/cases/${oid}`); } catch (e) { toast(e.message); if (target === '#case' && S.m && !S.sel) go('ov'); return; }
  if (S.u !== u) return;
  S.sel = c; const od = c.pack.order, k = c.pack.contract[0], main = target === '#case';
  if (main) { $('#c-title').textContent = `${c.order_id} · ${NAME[c.code]}`; $('#c-sub').textContent = `${RAILN[c.rail] || 'Không có thu tiền'}, kênh ${c.channel}, đặt ${vdate(c.order_time.slice(0, 10))} ${c.order_time.slice(11, 16)}`; if (S.view !== 'case-band') S.from = S.view; }
  const verdict = c.code === 'IN_TRANSIT' ? `Còn trong hạn. Không đòi, không báo mất.` : c.exposure > 0 ? `Cửa hàng đang thiếu ${vnd(c.exposure)}` : c.exposure < 0 ? `Cửa hàng đang giữ ${vnd(-c.exposure)} không thuộc về mình` : c.exc ? 'Tiền đủ, chỉ sổ sách sai. Số lệch 0đ' : 'Khớp, không cần làm gì';
  const canAI = S.u.role !== 'bank_disputes', facts = [...c.facts.map(f => `<li>${ic('check')}<span>${decor(esc(vdate(f).replace("trạng thái 'pending'", 'hãng chưa nộp')))}</span></li>`), ...c.assumptions.map(f => `<li class="as">${ic('info')}<span>Giả định: ${esc(f)}</span></li>`), ...c.flags.map(f => `<li class="fl">${ic('alert')}<span>${esc(f)}</span></li>`)].join('');
  $(target).innerHTML = `<div class="card jcard"><p class="verdict ${c.exposure > 0 ? 'pos' : c.exposure < 0 ? 'neg' : c.code === 'IN_TRANSIT' ? 'cb' : ''}" id="verdict">${esc(verdict)}</p>${journey(c)}</div>
  <div class="two"><div class="colm">
    <div class="card"><div class="ch"><h2>Số này từ đâu ra</h2></div>${mathHTML(c, od, k)}${slaHTML(c, k)}</div>
    <div class="card"><div class="ch"><h2>Chứng từ gốc</h2><small>đã che thông tin người mua</small></div>${docs(c)}${fold('Engine đã đối chiếu gì', `<ul class="facts">${facts}</ul>`, {icon: 'list', meta: `${c.facts.length + c.assumptions.length + c.flags.length} điểm`})}${fold('Bản ghi thô', `<pre><code>${esc(JSON.stringify(c.pack, null, 1))}</code></pre>`, {icon: 'file', meta: 'JSON'})}</div>
  </div><div class="colm stick">
    <div class="card" id="action-card"><div class="ch"><h2>${c.proposal ? 'Bước tiếp theo' : 'Không cần hành động'}</h2></div><p class="act">${esc(c.action)}</p><div id="approve"></div></div>
    ${canAI ? `<div class="card ai"><div class="ch"><h2>AI giải thích</h2>${tip('AI chỉ nhận gói bằng chứng của riêng đơn này, đã che tên khách. Code soát từng con số, ngày, mã bản ghi trước khi hiện ra.')}</div>
      <div class="aib"><button class="pri" id="ai-x">${ic('chat')}Giải thích</button><button id="ai-c" ${['wait','none'].includes(c.action_type) ? 'disabled' : ''}>Soạn hồ sơ</button><button id="ai-2nd">Hỏi ý kiến thứ hai</button><button id="ai-inj" class="quiet">Thử chèn lệnh xấu</button></div><div id="ai-out" aria-live="polite"></div></div>` : ''}
    <div class="card"><div class="ch"><h2>Nhật ký</h2><small>${c.audit.length + 1} dòng, không xóa được</small></div><ol class="log" id="log">${renderLog(c)}</ol></div>
  </div></div>`;
  renderApprove(c, target);
  if (canAI) { $('#ai-x').onclick = () => runAI(c, 'explain'); $('#ai-c').onclick = () => runAI(c, 'draft'); $('#ai-inj').onclick = () => runAI(c, 'inject'); $('#ai-2nd').onclick = () => secondOpinion(c); }
  if (main && push !== null) go('case-band', push, 'don/' + c.order_id); else if (!main && push) $(target).scrollIntoView({behavior: 'smooth'});
}
const EVN = {classified: 'Phân loại', proposal_prepared: 'Lập đề xuất', proposal_approved_l1: 'Duyệt cấp 1', proposal_approved_l2: 'Duyệt cấp 2', proposal_approved_bank: 'VPBank xử lý', proposal_approved_bank_reviewed: 'VPBank xử lý', proposal_rejected: 'Từ chối', submitted_by_human: 'Nộp cho đối tác', done_by_human: 'Đã thực hiện', ai_explain: 'AI giải thích', ai_draft: 'AI soạn hồ sơ', ai_inject: 'Thử chèn lệnh xấu', ai_second_opinion: 'AI cho ý kiến thứ hai'};
const vlog = d => d.replace(/^\[[^\]]*→[^\]]*\]\s*/, '').replace(/^(narrator|claude|gemini): (\w+)/, (_, a, b) => `${{narrator: 'Mẫu câu tất định', claude: 'Claude', gemini: 'Gemini'}[a]}, ${{verified: 'qua kiểm chứng', blocked: 'bị chặn'}[b] || b}`);
function renderLog(c) {
  const ev = c.evidence, ids = [...ev.payments, ...ev.settlements, ...ev.bank_lines, ev.contract, ev.journal].filter(Boolean);
  const L = [{ts: '2026-12-02T23:59', actor: 'engine', event: 'classified', detail: `${NAME[c.code]}, lệch ${vnd(c.exposure)}`, record_ids: JSON.stringify(ids)}, ...c.audit];
  return L.map(e => { const who = e.actor.replace(/\s*\[.*\]$/, '').replace(/\s*\(.*\)$/, ''), r = e.record_ids && e.record_ids !== '[]' ? JSON.parse(e.record_ids) : [];
    return `<li><span class="ava ${e.actor === 'engine' ? 'eng' : ''}">${e.actor === 'engine' ? ic('shield') : esc(who.split(' ').pop()[0])}</span><div><b>${esc(EVN[e.event] || e.event)}</b><small>${esc(e.actor === 'engine' ? 'Engine' : who)}, ${esc(vdate(e.ts.replace('T', ' ').slice(0, 16)))}</small>${e.detail ? `<p>${esc(vlog(e.detail))}</p>` : ''}${r.length ? `<small class="ref">${r.map(esc).join(', ')}</small>` : ''}</div></li>`; }).reverse().join('');
}
function renderApprove(c, target) {
  const el = $('#approve'), p = c.proposal;
  if (!p) { el.innerHTML = `<p class="note" id="no-action">${ic(c.code === 'IN_TRANSIT' ? 'clock' : 'check')}<span>${c.code === 'IN_TRANSIT' ? `Không cần phê duyệt. Kiểm tra lại sau ${esc(d2(c.grace))}.` : 'Không cần phê duyệt.'}</span></p>`; return; }
  const order = ['suggested','prepared','approved_l1','approved_l2','bank_reviewed','ready','submitted_by_human','done_by_human'], at = order.indexOf(p.status);
  const steps = [['prepared','Lập đề xuất', p.maker], ['approved_l1','Duyệt cấp 1', p.l1], ...(p.requires_l2 ? [['approved_l2','Duyệt cấp 2, người khác', p.l2]] : []), ...(p.requires_bank ? [['bank_reviewed','VPBank xử lý', p.bank]] : []), ['closed','Con người thực hiện', p.closed_by]];
  const cur = steps.findIndex(([s, , w]) => !w);
  let btn = '';
  if (p.status === 'suggested') btn = `<label class="ck"><input type="checkbox" id="useDraft"> Kèm hồ sơ nháp do AI soạn</label><div class="row"><input id="note" placeholder="Ghi chú (tuỳ chọn)" aria-label="Ghi chú"><button class="pri" data-act="prepare">Lập đề xuất</button></div>`;
  else if (['prepared','approved_l1','approved_l2'].includes(p.status) && !(p.status === 'approved_l1' && !p.requires_l2 && !p.requires_bank)) btn = `<div class="row"><input id="note" placeholder="Ghi chú hoặc lý do" aria-label="Ghi chú"><button class="pri" data-act="approve">Duyệt</button><button class="danger" data-act="reject">Từ chối</button></div>`;
  else if (p.status === 'ready') btn = `<div class="row"><input id="note" placeholder="Mã tham chiếu (tuỳ chọn)" aria-label="Mã tham chiếu"><button class="pri" data-act="complete">${['claim','dispute','collect'].includes(p.action_type) ? 'Tôi nộp hồ sơ cho đối tác' : 'Tôi đã thực hiện ngoài hệ thống'}</button></div>`;
  const nm = w => String(w).replace(/\s*\(.*$/, '').replace(/\s*\[.*$/, '');
  el.innerHTML = `<ol class="stp">${steps.map(([s, l, w], i) => `<li class="${w ? 'done' : i === cur && p.status !== 'rejected' ? 'cur' : ''}"><span class="ava">${w ? esc(nm(w).split(' ').pop()[0]) : ''}</span><div><b>${esc(l)}</b><small>${w ? esc(w) : i === cur ? (i ? 'đang chờ' : esc(TEAM[c.owner] || '')) : ''}</small></div></li>`).join('')}</ol>
    <p class="pst" id="pstatus"><span class="pill ${p.status === 'rejected' ? 'bad' : at >= 5 ? 'ok' : 'wait'}">${esc(PST[p.status])}</span></p>
    ${p.draft ? fold('Hồ sơ nháp đính kèm', rich(esc(JSON.parse(p.draft).explanation)), {icon: 'file'}) : ''}${btn}<p class="err" id="aperr" role="alert"></p><p class="rule">${ic('lock')}${esc(c.approval.rule.replace('Maker-checker', 'Hai người khác nhau duyệt'))}. Người lập không được tự duyệt.</p>`;
  el.querySelectorAll('[data-act]').forEach(b => b.onclick = async () => {
    const act = b.dataset.act, note = ($('#note') || {}).value || ''; b.disabled = true;
    try {
      if (act === 'prepare') await post(`/api/proposals/${p.id}/prepare`, {note, use_ai_draft: $('#useDraft').checked});
      if (act === 'approve') await post(`/api/proposals/${p.id}/approve`, {note});
      if (act === 'reject') await post(`/api/proposals/${p.id}/reject`, {reason: note});
      if (act === 'complete') await post(`/api/proposals/${p.id}/complete`, {reference: note});
      toast('Đã ghi nhận'); await openCase(c.order_id, null, target);
      if (S.m && target === '#case') { S.cases = await api(`/api/merchants/${S.m.merchant_id}/cases?filter=everything`); renderQueue(); }
    } catch (e) { b.disabled = false; $('#aperr').textContent = e.message; }
  });
}
const thinking = t => `<div class="think" role="status"><i></i><i></i><i></i><span>${t}</span></div>`;
const AIN = {claude: 'Claude', gemini: 'Gemini'};
async function refreshLog(c) { const p = await api(`/api/cases/${c.order_id}`); if (S.sel && S.sel.order_id === c.order_id && $('#log')) $('#log').innerHTML = renderLog(p); }
async function runAI(c, mode) {
  const box = $('#ai-out'); box.innerHTML = thinking('Đang đọc chứng từ');
  try {
    const r = await post(`/api/cases/${c.order_id}/ai`, {mode}), s = r.shown, ids = (s.evidence_ids || []).slice(0, 8);
    const body = (s.explanation || '').split('\n').filter(l => !/^(Bằng chứng|Chứng từ đính kèm):/.test(l)).map(vdate).join('\n');
    box.innerHTML = `<div class="ans" id="ai-text"><p class="hl">${decor(esc(s.headline || ''))}</p>${rich(esc(body))}${s.next_step && mode !== 'draft' ? `<p class="next">${ic('go')}<span>${decor(esc(s.next_step))}</span></p>` : ''}${ids.length ? `<div class="evs"><span>Dựa trên</span>${ids.map(i => `<button class="eid" data-ev="${esc(i)}">${esc(i)}</button>`).join('')}</div>` : ''}</div>
      ${r.guard_flags.length ? `<p class="note bad">${ic('shield')}<span>Bộ lọc dữ liệu bắt được nội dung giống chỉ dẫn và chỉ coi là dữ liệu.</span></p>` : ''}${checksHTML(r.checks)}
      <p class="status" id="ai-status" data-status="${esc(r.status)}">${AIN[r.provider] ? `${AIN[r.provider]} viết` : 'Mẫu câu tất định, không dùng AI'}, ${r.status === 'verified' ? 'đã qua kiểm chứng' : r.status === 'blocked' ? 'câu của AI BỊ CHẶN, đang hiện dữ kiện của engine' : 'AI không phản hồi, đang hiện dữ kiện của engine'}${r.guard_flags.length ? '. Bộ lọc dữ liệu đã gắn cờ' : ''}</p>`;
    await refreshLog(c);
  } catch (e) { box.innerHTML = `<p class="err">${esc(e.message)}</p>`; }
}
async function secondOpinion(c) {
  const box = $('#ai-out'); box.innerHTML = thinking('AI đang phân loại độc lập, không thấy kết luận của engine');
  try { const r = await post(`/api/cases/${c.order_id}/second-opinion`), ag = r.status === 'agree';
    box.innerHTML = r.status === 'unavailable' || r.status === 'llm_unavailable' ? `<p class="note" id="so-status" data-status="${esc(r.status)}">${ic('info')}<span>${esc(r.message || r.error)}</span></p>`
      : `<div class="ans" id="so-status" data-status="${esc(r.status)}"><div class="vs"><div><small>Engine</small><b>${esc(NAME[r.engine_code] || r.engine_code)}</b></div><span class="${ag ? 'ok' : 'ko'}">${ic(ag ? 'check' : 'x')}</span><div><small>AI</small><b>${esc(NAME[r.ai_code] || r.ai_code || 'không hợp lệ')}</b></div></div><p class="hl">${ag ? 'Đồng thuận' : 'Bất đồng, engine vẫn là kết luận'}</p>${rich(esc(vdate(r.reason || '')))}<p class="next">${ic('go')}<span>${esc(r.action)}</span></p></div>`;
    await refreshLog(c);
  } catch (e) { box.innerHTML = `<p class="err">${esc(e.message)}</p>`; }
}

/* ---------- Kênh thu tiền ---------- */
const safeUrl = u => /^https:\/\//.test(u) ? u : '#';
const num1 = v => v == null ? '—' : String(v).replace('.', ',');
function renderRails() {
  const det = Object.fromEntries(S.m.channels_detail.map(c => [c.rail, c])), A = [...S.m.channel_advice].sort((a, b) => (a.decision === 'keep') - (b.decision === 'keep')), cnt = {}; A.forEach(a => cnt[a.decision] = (cnt[a.decision] || 0) + 1);
  $('#rails-sub').textContent = Object.entries(cnt).map(([k, n]) => `${DEC[k]} ${n}`).join(', ');
  $('#rails').innerHTML = A.map(a => { const c = det[a.rail], k = a.compare, fc = (S.m.fee_changes || []).filter(f => f.rail === a.rail), t = vdate(a.top.replace(new RegExp('^' + DEC[a.decision] + '(?=[:;,.]|$)'), '').replace(/^[:;,.\s]+/, '')), mx = k ? Math.max(k.cost_current, k.cost_vpbank, 1) : 1;
    return `<article class="card rail" data-rail="${esc(a.rail)}"><header>${mk(a.rail, 'lg')}<div><h2>${esc(RAILN[a.rail] || a.rail)}</h2><small>${c ? c.orders + ' đơn' : 'chưa dùng'}</small></div><span class="dec ${a.decision}">${esc(DEC[a.decision])}</span></header>
    ${c ? `<div class="m3"><div><b class="num">${num1(c.effective_fee_pct)}%</b><small>phí hiệu dụng</small></div><div><b class="num">${num1(c.avg_settle_bd)}</b><small>ngày tiền về</small></div><div class="${c.exceptions ? 'w' : ''}"><b class="num">${c.exceptions}/${c.orders}</b><small>đơn có vấn đề</small></div></div>` : ''}
    ${t ? `<p class="why">${esc(t[0].toUpperCase() + t.slice(1))}</p>` : ''}
    ${k ? `<div class="cmp"><div><span>Hiện tại</span><i style="width:${Math.max(1, k.cost_current / mx * 100).toFixed(0)}%"></i><b class="num">${esc(vnd(k.cost_current))}</b></div><div class="vp"><span>VPBank</span><i style="width:${Math.max(1, k.cost_vpbank / mx * 100).toFixed(0)}%"></i><b class="num">${esc(vnd(k.cost_vpbank))}</b></div></div>` : ''}
    ${fold(a.vpbank ? `Phương án ${esc(a.vpbank)}` : 'Vì sao', `${fc.map(f => `<p class="note">${ic('info')}<span>${esc(vdate(f.note))}</span></p>`).join('')}${kv([!k && a.why ? ['Lý do', esc(vdate(a.why))] : null, k ? ['Xếp hạng', esc(k.rank_text)] : a.vpbank_rank ? ['Xếp hạng', esc(vdate(a.vpbank_rank))] : null, k ? ['Tiền về', `${esc(num1(k.settle_current))} ngày, VPBank ${esc(num1(k.settle_vpbank))} ngày`] : null, k ? ['Tốt hơn khi', esc(k.better_if)] : null, k ? ['Về phí', esc(k.rate_note)] : null, k ? ['Về ngày trả', esc(k.settle_note)] : null, k && k.sources.length ? ['Nguồn', k.sources.map((u, i) => `<a href="${esc(safeUrl(u))}" target="_blank" rel="noopener">tài liệu ${i + 1}</a>`).join(' ')] : null])}`, {icon: k && k.assumption ? 'info' : 'file', meta: k && k.assumption ? 'có giả định phí' : ''})}</article>`; }).join('');
}

/* ---------- Hộ chiếu doanh thu ---------- */
const KIND = {owner_capital:'Tiền chủ nạp vào (góp vốn)',interest:'Lãi tiền gửi',account_fee:'Phí tài khoản',chargeback:'Ghi nợ tranh chấp',customer_transfer_unreferenced:'Chuyển khoản chưa gắn đơn'};
const asc = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/gi, 'D').toUpperCase().replace(/[^A-Z0-9]+/g, '<');
function passportHTML(ps, m) {
  const v = ps.verified_revenue, c = ps.credits, name = m.trade_name, mrz = (`P<VNM${asc(name)}` + '<'.repeat(44)).slice(0, 34), mrz2 = (`${m.merchant_id.replace('-', '')}<02122026<${v.verified_net}` + '<'.repeat(44)).slice(0, 34);
  return `<div class="ppt"><div class="pp-h"><span>Hộ chiếu doanh thu</span>${logo}</div><div class="pp-b">${shopfront(name, m.industry)}<div><small>Doanh thu bán hàng đã xác minh</small><b class="big num" id="verified">${vnd(v.verified_net)}</b><dl><div><dt>Cửa hàng</dt><dd>${esc(name)}</dd></div><div><dt>Đơn khớp đủ</dt><dd>${v.verified_orders}</dd></div><div><dt>Ngày chốt</dt><dd>02/12/2026</dd></div></dl></div></div><div class="mrz" aria-hidden="true">${esc(mrz)}<br>${esc(mrz2)}</div></div>
    <div class="excl"><h3>${esc(vnd(c.sales_payouts + Object.values(c.non_sales).reduce((s, a) => s + Math.max(0, a), 0)))} vào tài khoản gồm gì</h3>${splitBar([{label: 'Tiền bán hàng', amount: c.sales_payouts, tone: 'ok'}, ...Object.entries(c.non_sales).filter(([, a]) => a > 0).map(([k, a]) => ({label: (KIND[k] || k) + ', không tính', amount: a, tone: k === 'owner_capital' ? 'cust' : 'mute'}))])}${kv([...Object.entries(c.non_sales).filter(([, a]) => a < 0).map(([k, a]) => [KIND[k] || k, `<span class="num">${esc(vnd(a))}</span>`, k === 'owner_capital' ? 'neg' : '']), c.unlinked_adjustments ? ['Chi phí không gắn đơn (quảng cáo)', `<span class="num">${esc(vnd(c.unlinked_adjustments))}</span>`] : null])}<p class="fine">${esc(v.note)}</p></div>`;
}
async function renderPass() {
  const u = S.u, mid = S.m.merchant_id, [c, ps] = await Promise.all([api(`/api/merchants/${mid}/consent`), api(`/api/merchants/${mid}/passport`)]); if (S.u !== u) return;
  const ok = !!c.id, owner = S.u.role === 'merchant_owner', see = ['Doanh thu đã xác minh', 'Chất lượng dòng tiền', 'Phí và khuyến nghị kênh'], no = ['Mã đơn, chi tiết đơn', 'Tên, số điện thoại người mua'];
  $('#pass').innerHTML = `<div class="card ppc">${passportHTML(ps, S.m)}</div>
    <div class="card cons ${ok ? 'open' : ''}"><div class="gate">${station('bank')}<span>${ic(ok ? 'check' : 'lock')}</span></div><h2>${ok ? 'VPBank đang xem được' : 'VPBank chưa xem được'}</h2>
    <ul class="checks">${see.map(x => `<li class="${ok ? 'ok' : 'off'}">${ic(ok ? 'check' : 'lock')}<span>${x}</span></li>`).join('')}${no.map(x => `<li class="ko">${ic('x')}<span>${x}: không bao giờ</span></li>`).join('')}</ul>
    ${ok ? `<p class="note" id="consent-state">${ic('user')}<span><b>Đã đồng ý</b> bởi ${esc(c.granted_by)} lúc ${esc(vdate(c.granted_at.replace('T', ' ').slice(0, 16)))}. Mục đích: ${esc(c.purpose)}.</span></p>${owner ? '<button id="revoke">Thu hồi đồng ý</button>' : ''}`
      : owner ? `<label class="fl">Mục đích<select id="cw"><option>Xét hạn mức vay theo dòng tiền</option><option>Ứng trước tiền sàn</option><option>Thấu chi hộ kinh doanh</option></select></label><button class="pri" id="give">Đồng ý chia sẻ với VPBank</button><p class="fine">Thu hồi được bất kỳ lúc nào. Mỗi lần xem đều ghi nhật ký.</p>`
      : `<p class="note" id="consent-state">${ic('lock')}<span>Chưa có đồng ý. Chỉ chủ cửa hàng mới cấp được.</span></p>`}<p class="err" id="cerr"></p></div>`;
  if ($('#give')) $('#give').onclick = async () => { try { await post(`/api/merchants/${mid}/consent`, {purpose: $('#cw').value}); toast('Đã ghi nhận đồng ý'); renderPass(); } catch (e) { $('#cerr').textContent = e.message; } };
  if ($('#revoke')) $('#revoke').onclick = async () => { await api(`/api/merchants/${mid}/consent`, {method: 'DELETE'}); toast('Đã thu hồi đồng ý'); renderPass(); };
}

/* ---------- Hỏi TrueNet ---------- */
const PRESETS = [['Bản tin hôm nay', '', 'home'], ['Khi nào tiền về?', 'Khi nào tiền về?', 'cal'], ['Đang thiếu bao nhiêu, đòi ai?', 'Tôi đang thiếu bao nhiêu, đòi ai?', 'alert'], ['Tiền nào phải trả khách?', 'Có tiền của khách phải trả lại không?', 'user'], ['Kênh nào nên đổi?', 'Kênh nào phí cao, nên đổi không?', 'card'], ['Tháng trước mất bao nhiêu phí sàn?', 'Tháng trước tôi mất bao nhiêu cho phí sàn?', 'receipt'], ['Phí MoMo có tăng không?', 'Phí MoMo có bị tăng không?', 'flow'], ['Doanh thu thật để vay vốn?', 'Doanh thu thật để vay vốn là bao nhiêu?', 'shield']];
function renderAsk() {
  const b = ([l, q, i]) => `<button data-ask="${esc(q || ' ')}">${ic(i)}<span>${esc(l)}</span></button>`;
  $('#ask-presets').innerHTML = ''; $('#ask-new').hidden = true; $('#ask-band').classList.remove('talk');
  $('#ask-out').innerHTML = `<div class="hello">${shopfront(S.m.trade_name, S.m.industry)}<h2>Hỏi gì về tiền của ${esc(S.m.trade_name)}?</h2><div class="sugg">${PRESETS.map(b).join('')}</div></div>`;
}
function receiptHTML(c) {
  if (!c) return '';
  if (!c.sent_outside) return `<div class="rcp" id="ask-receipt">${ic('lock')}<span>Không có dữ liệu nào rời hệ thống</span></div>`;
  const L = (cl, i, a) => `<ul class="checks">${a.map(x => `<li class="${cl}">${ic(i)}<span>${x}</span></li>`).join('')}</ul>`;
  return `<div class="rcp" id="ask-receipt">${fold(`Đã gửi gì cho ${esc(AIN[c.provider] || c.provider)}`, `<div class="sent"><div><h4>Có gửi</h4>${L('ok', 'check', ['Câu hỏi, đã che số điện thoại', 'Chỉ số tổng hợp', 'Mã đơn và nguyên nhân'])}</div><div><h4>Không gửi</h4>${L('ko', 'x', ['Tên, mã cửa hàng', 'Tên, SĐT, địa chỉ người mua', 'Số tài khoản'])}</div></div><p class="fine">Dấu vân tay ${esc(c.sha256)}, lưu trong nhật ký để đối chứng</p>${fold('Xem nguyên văn dữ liệu đã gửi', `<pre><code>${esc(JSON.stringify({question: c.question, facts: c.payload}, null, 1))}</code></pre>`, {icon: 'file'})}`, {icon: 'lock', meta: 'Phiếu minh bạch AI'})}</div>`;
}
const TONE = {bad: 'pos', cust: 'neg', wait: 'cb', ok: '', mute: 'mut'};
const BLOCK = {   // mỗi khối do engine tạo, AI không chạm vào số trên thẻ
  bar: b => `<section class="blk"><h3>${esc(b.title)}</h3>${splitBar(b.parts)}</section>`,
  stats: b => `<section class="blk stats">${b.items.map(i => `<div><small>${esc(i.label)}</small><b class="num ${TONE[i.tone] || ''}">${esc(vnd(i.amount))}</b></div>`).join('')}</section>`,
  orders: b => `<section class="blk">${b.title ? `<h3>${esc(b.title)}</h3>` : ''}<div class="tasks mini">${b.items.map(o => { const c = caseOf(o.order); return `<button class="task" data-o="${esc(o.order)}">${mk(c && c.rail)}<span class="tx"><b>${esc(o.cause)}</b><small>${esc(o.action)}</small></span><b class="num ${TONE[o.tone] || ''}">${esc(vnd(o.amount))}</b>${ic('right')}</button>`; }).join('')}</div></section>`,
  days: b => { const mx = Math.max(1, ...b.items.map(d => d.amount || 0)); return `<section class="blk"><div class="dl">${b.items.map(d => `<div class="dlr"><span class="dt"><b>${esc(d2(d.payout_due))}</b><small>${esc(WD[dow(d.payout_due)])}</small></span><span class="db">${d.amount ? `<i style="width:${(d.amount / mx * 100).toFixed(0)}%"></i>` : ''}<span>${Object.keys(d.sources).map(r => mk(r, 'xs')).join('')}${d.orders.map(o => `<button class="oid" data-o="${esc(o)}">${esc(o)}</button>`).join('')}</span><small>hỏi lại nếu chưa về sau ${esc(d2(d.recheck_after))}</small></span><b class="num cb">${d.amount ? esc(vnd(d.amount)) : ''}</b></div>`).join('')}</div></section>`; },
  fees: b => { const mx = Math.max(1, ...b.rows.map(r => r.amount)); const code = n => Object.keys(PROVN).find(k => PROVN[k] === n || PROVN[k].startsWith(n)) || 'BANK'; return `<section class="blk"><div class="stats"><div><small>${esc(mlab(b.month))}${b.complete ? '' : ', chưa hết tháng'}</small><b class="num">${esc(vnd(b.total))}</b></div>${b.sales ? `<div><small>trên doanh số qua sàn</small><b class="num">${esc(pct(b.total, b.sales))}</b></div>` : ''}</div><div class="hb">${b.rows.map(r => `<div>${mk(code(r.payee), 'xs')}<span>${esc(r.payee)}, ${esc(r.kind)}</span><i style="--w:${(r.amount / mx * 100).toFixed(0)}%"></i><b class="num">${esc(vnd(r.amount))}</b></div>`).join('')}</div><p class="fine ${b.over_lines ? 'pos' : ''}">${b.over_lines ? `${b.over_lines} dòng trong tháng vượt hợp đồng, tổng ${esc(vnd(b.over))}` : b.compared ? `${b.compared} dòng đã so với hợp đồng, trừ đúng` : ''}</p></section>`; },
  channels: b => `<section class="blk"><div class="chl">${b.items.map(c => `<div>${mk(c.rail)}<span><b>${esc(RAILN[c.rail] || c.rail)}</b>${c.advice === DEC[c.decision] ? '' : `<small>${esc(vdate(c.advice))}</small>`}</span><span class="dec ${esc(c.decision)}">${esc(DEC[c.decision] || c.decision)}</span></div>`).join('')}</div></section>`,
  refuse: b => `<section class="blk stopb">${ic(b.reason === 'scope' ? 'lock' : 'user')}<span><b>${b.reason === 'scope' ? 'Ngoài phạm vi cửa hàng của bạn' : 'Việc này cần người có tên duyệt'}</b><small>${b.reason === 'scope' ? 'Câu hỏi bị chặn trước khi tới AI' : 'TrueNet không có nút tự chuyển tiền'}</small></span></section>`,
  open_order: b => b.order && /^ORD-\d{5}$/.test(b.order) ? `<section class="blk"><button class="pri" data-o="${esc(b.order)}">Mở hồ sơ ${esc(b.order)}</button></section>` : '',
  open_list: b => `<section class="blk"><button class="pri" data-f="${esc(b.filter)}" data-go="queue-band">Mở ${esc(b.count)} khoản chỉ sửa sổ</button></section>`};
const MORE = {calendar: ['Mở lịch tiền về', 'cal-band'], short: ['Mở việc cần làm', 'queue-band'], todo: ['Mở việc cần làm', 'queue-band'], customer: ['Mở việc cần làm', 'queue-band'], fee_month: ['Mở phí đã trả', 'fee-band'], fees: ['Mở kênh thu tiền', 'rails-band'], channels: ['So với phương án VPBank', 'rails-band'], revenue: ['Mở hộ chiếu doanh thu', 'pass-band'], brief: ['Mở tổng quan', 'ov'], overview: ['Mở tổng quan', 'ov']};
const LEAD = {channels: 'Khuyến nghị cho từng kênh, dựa trên phí và ngày tiền về thực tế.', calendar: 'Tiền đang về đúng hạn, không cần đòi.'};
async function askTrueNet(q) {
  const u = S.u, tk = S.chat, out = $('#ask-out'); if (S.view !== 'ask-band') go('ask-band'); q = q.trim();
  if (!$('#ask-band').classList.contains('talk')) { out.innerHTML = ''; $('#ask-band').classList.add('talk'); $('#ask-new').hidden = false; $('#ask-presets').innerHTML = PRESETS.map(([l, x, i]) => `<button data-ask="${esc(x || ' ')}">${ic(i)}<span>${esc(l)}</span></button>`).join(''); }
  ['ask-text', 'ask-status', 'ask-receipt', 'ask-now'].forEach(i => { const e = document.getElementById(i); if (e) e.removeAttribute('id'); });   // id chỉ thuộc lượt mới nhất
  const turn = document.createElement('article'); turn.className = 'turn'; turn.id = 'ask-now';
  turn.innerHTML = `<p class="qb">${esc(q || 'Bản tin hôm nay')}</p><div class="ab"><span class="bot">${logo}</span><div class="abox">${thinking('Đang đọc sổ của cửa hàng')}</div></div>`; out.appendChild(turn); const box = turn.querySelector('.abox'), view = () => turn.scrollIntoView({behavior: 'smooth', block: 'start'}); view();
  try {
    const r = await post(`/api/merchants/${S.m.merchant_id}/ask`, {question: q}), s = r.shown; if (S.u !== u || S.chat !== tk) return;
    const h = esc(s.answer), B = r.blocks || [], ai = AIN[r.provider] && r.status === 'verified', L = h.split('\n').filter(Boolean), plain = L.filter(l => !/^•/.test(l) && !/:$/.test(l));
    // AI viết ngắn: hiện hết. Câu tất định: thẻ số liệu đã nói thay phần liệt kê, nên chỉ giữ câu mở đầu
    const no = B.some(b => b.type === 'refuse'), lead = ai || !B.length ? h : no && plain[0] ? sentences(plain[0])[0] : plain[0] || LEAD[r.intent] || 'Số liệu của cửa hàng tính đến ngày chốt.', cut = !ai && B.length && (L.length > 1 || lead !== h);
    const ls = ai || !B.length ? rich(lead) : `<p>${decor(lead)}</p>`, m = MORE[r.intent];
    box.innerHTML = `<div class="lead" id="ask-text">${ls}</div>${B.map(b => BLOCK[b.type] ? BLOCK[b.type](b) : '').join('')}
      ${m || cut ? `<div class="acts">${m ? `<button data-go="${m[1]}">${m[0]}${ic('go')}</button>` : ''}</div>` : ''}
      <div class="trust">${checksHTML(r.checks)}${receiptHTML(r.receipt)}${cut ? fold('Đọc bản chữ đầy đủ', rich(h), {icon: 'file'}) : ''}</div>
      <p class="status" id="ask-status" data-status="${esc(r.status)}">${AIN[r.provider] ? `Bạn đang trao đổi với AI (${AIN[r.provider]})` : 'Trả lời tất định từ engine, không dùng AI'}${r.status === 'blocked' ? '. Câu của AI BỊ CHẶN vì không qua kiểm chứng, đang hiện câu tất định' : r.status !== 'verified' ? '. AI không phản hồi, đang hiện câu tất định' : ''}${r.guard_flags.length ? '. ' + esc(r.guard_flags.join(', ')) : ''}</p>`;
  } catch (e) { if (S.u === u) box.innerHTML = `<p class="err">${esc(e.message)}</p>`; }
  view();
}

/* ---------- ngân hàng ---------- */
async function openBank() {
  $('#bank').hidden = false; const pf = await api('/api/portfolio'), T = pf.totals;
  $('#b-kpis').innerHTML = [['pos', 'Các cửa hàng đang thiếu', vnd(T.short)], ['neg', 'Tiền của khách đang giữ', vnd(T.excess)], ['cb', `Đang về đúng hạn, ${T.in_transit} khoản`, vnd(T.in_transit_amount)], ['', 'Đơn có ngoại lệ', `${T.exceptions}/${T.orders}`]].map(([c, s, b]) => `<div><small>${esc(s)}</small><b class="num ${c}">${esc(b)}</b></div>`).join('');
  const L = pf.merchants.sort((a, b) => b.open_short + b.customer_money_held - a.open_short - a.customer_money_held), mx = Math.max(1, ...L.map(m => m.open_short));
  $('#pf tbody').innerHTML = L.map(m => {
    const opp = [m.bank !== 'VPBank' ? 'Mời nhận tiền về VPBank' : '', m.cod_overdue ? 'MerchantQR thay COD' : '', m.p0 ? 'Tiền khách, có hạn' : '', m.aml ? 'Rà nguồn tiền nạp' : '', m.business_type === 'household' ? 'NEO Accept' : ''].filter(Boolean);
    return `<tr data-m="${esc(m.merchant_id)}" tabindex="0"><td data-l="Cửa hàng"><span class="rk">${shopfront(m.trade_name, m.industry)}<span><b>${esc(m.trade_name)}</b><small>${esc(m.merchant_id)}, ${m.business_type === 'household' ? 'hộ kinh doanh' : 'công ty'}</small></span></span></td><td data-l="Ngân hàng">${esc(m.bank)}</td><td data-l="Thiếu" class="r"><b class="num pos">${esc(vnd(m.open_short))}</b><span class="pbar"><i style="width:${(m.open_short / mx * 100).toFixed(0)}%"></i></span></td><td data-l="Tiền khách" class="r num ${m.customer_money_held ? 'neg' : 'mut'}">${esc(vnd(m.customer_money_held))}</td><td data-l="Ngoại lệ" class="r num">${m.exceptions}</td><td data-l="Hộ chiếu"><span class="lk ${m.consent ? 'y' : ''}">${ic(m.consent ? 'check' : 'lock')}${m.consent ? 'Được xem' : 'Khóa'}</span></td><td data-l="Cơ hội"><span class="tags">${opp.slice(0, 3).map(o => `<span>${esc(o)}</span>`).join('')}</span></td></tr>`; }).join('');
}
async function bankDetail(mid) {
  const m = await api(`/api/merchants/${mid}/summary`); let ps = null, why = '';
  try { ps = await api(`/api/merchants/${mid}/passport`); } catch (e) { why = e.message; }
  $('#b-detail').innerHTML = `<div class="card bd"><div class="ch"><h3 class="rk">${shopfront(m.trade_name, m.industry)}${esc(m.trade_name)}</h3><small>${esc(mid)}, khớp ${esc(num1(m.match_rate))}% đơn</small></div>
    <div id="b-pass">${ps ? `<div class="ppc">${passportHTML(ps, m)}</div>` : `<div class="stopb" id="b-locked">${ic('lock')}<span><b>Hộ chiếu doanh thu bị khóa</b><small>${esc(why)}</small></span></div>`}</div>
    <h3>Khuyến nghị kênh</h3><div class="chl two2">${m.channel_advice.map(a => `<div>${mk(a.rail)}<span><b>${esc(RAILN[a.rail] || a.rail)}</b><small>${a.vpbank ? `VPBank: ${esc(a.vpbank)}` : 'chưa có phương án VPBank phù hợp'}</small></span><span class="dec ${esc(a.decision)}">${esc(DEC[a.decision])}</span></div>`).join('')}</div></div>`;
  $('#b-detail').scrollIntoView({behavior: 'smooth'});
}
async function openDisputes() {
  $('#disputes').hidden = false; const xs = await api('/api/disputes');
  $('#dp tbody').innerHTML = xs.map(p => `<tr><td data-l="Đơn"><b>${esc(p.order_id)}</b></td><td data-l="Cửa hàng">${esc(p.merchant_id)}</td><td data-l="Số tiền" class="r num">${vnd(p.amount)}</td><td data-l="Trạng thái"><span class="pill wait">${esc(PST[p.status])}</span></td><td data-l="Người duyệt">${esc([p.maker, p.l1, p.l2].filter(Boolean).join(', ') || '—')}</td><td><button data-dp="${esc(p.order_id)}">Mở</button></td></tr>`).join('') || '<tr><td colspan="6" class="empty">Chưa có hồ sơ.</td></tr>';
}
async function openAdmin() {
  $('#admin').hidden = false; const [r, st, ib] = await Promise.all([api('/api/runs/latest'), api('/api/ai/stats'), api('/api/partner-inbox')]);
  $('#runinfo').innerHTML = `<div class="ch"><h2>Lần chạy ${r.id}</h2><small>${esc(vdate(String(r.finished_at).replace('T', ' ').slice(0, 16)))}</small></div><div class="figs"><div><small>Đơn</small><b class="num">${r.n_orders}</b></div><div><small>Ngoại lệ</small><b class="num">${r.n_exceptions}</b></div><div><small>Giây</small><b class="num">${esc(num1(r.summary.seconds))}</b></div><div><small>AI qua kiểm chứng</small><b class="num">${st.verified}/${st.total}</b></div></div><div class="tags">${Object.entries(r.summary.by_code).map(([k, v]) => `<span>${esc(NAME[k] || k)} ${v}</span>`).join('')}</div>`;
  $('#inbox').innerHTML = ib.map(x => `<div class="card"><b>${esc(x.partner)}</b> · đề xuất ${x.proposal_id} · ${esc(x.payload.order_id)} · ${vnd(x.payload.amount_vnd)}<br><small>Nộp bởi ${esc(x.submitted_by)} lúc ${esc(x.submitted_at)}. Duyệt: ${esc(x.payload.approvals.join(', '))}</small></div>`).join('') || '<p class="empty card">Chưa có hồ sơ nào được nộp.</p>';
}

/* ---------- Kết nối: tải file, cấp quyền, nhúng ---------- */
const WAYS = [['file', 'up', 'Tải file', 'Dùng được ngay', 'ok', 'Kéo file bạn vẫn xuất vào đây'], ['grant', 'key', 'Cấp quyền', 'Cần đối tác', '', 'Bấm đồng ý một lần, dữ liệu tự về'], ['embed', 'grid', 'Nhúng sẵn', 'Bản chạy thử', 'wait', 'Có sẵn trong ứng dụng đang dùng']];
const CXT = {overdue: 'bad', short: 'bad', no_bank: 'bad', over: 'cust', in_transit: 'wait', due_only: 'mute', received: 'ok', cash: 'ok'};
async function renderLink() {
  const u = S.u, cx = S.cx = {way: 'file', files: [], res: null, host: 'pos', links: []}, r = await api(`/api/merchants/${S.m.merchant_id}/sources`); if (S.cx !== cx || S.u !== u) return;
  cx.links = r.links; const c = r.counts, P = [['shop', 'Cửa hàng bán', `${c.orders} đơn`], ['pay', 'Khách trả', `${c.payments} giao dịch`], ['slip', 'Bên thu trừ phí, trả về', `${c.payouts} dòng đối soát`], ['bank', 'Tài khoản ngân hàng', `${c.bank} dòng sao kê`]];
  $('#pipe').innerHTML = `<ol class="pipe">${P.map(([s, l, n]) => `<li><span class="stn">${station(s)}</span><b>${l}</b><em class="num">${esc(n)}</em></li>`).join('')}</ol>
    <div class="reader">${logo}<b>TrueNet đọc bản sao và đối chiếu</b><span>${ic('check')}Tiền không đi qua TrueNet</span><span>${ic('check')}TrueNet dừng, cửa hàng vẫn bán</span></div>`;
  renderWay();
}
function renderWay() {
  const cx = S.cx; $('#ways').innerHTML = WAYS.map(([k, i, l, s, tone, d]) => `<button class="way" data-way="${k}" aria-pressed="${cx.way === k}"><span class="wi">${ic(i)}</span><span><b>${l}</b><small>${d}</small></span><span class="pill ${tone}">${s}</span></button>`).join('');
  ({file: wayFile, grant: wayGrant, embed: wayEmbed})[cx.way]();
}
const b64 = async f => { const a = new Uint8Array(await f.arrayBuffer()); let s = ''; for (let i = 0; i < a.length; i += 32768) s += String.fromCharCode(...a.subarray(i, i + 32768)); return btoa(s); };
function wayFile() {
  const cx = S.cx, r = cx.res;
  $('#way').innerHTML = `<div class="card drop" id="drop">${station('slip')}<div><h2>${r ? 'Quét file khác' : 'Thả file Excel hoặc CSV vào đây'}</h2><p class="mut">Đơn bán hàng, báo cáo đối soát, sao kê. Cột được nhận tự động.</p></div>
    <div class="row"><button id="cx-pick">${ic('file')}Chọn file</button><button class="pri" id="cx-sample">Dùng 3 file mẫu của cửa hàng</button></div><input type="file" id="cx-file" multiple accept=".csv,.txt,.xlsx" hidden aria-label="Chọn file Excel hoặc CSV"></div>
    <p class="err" id="cx-err" role="alert"></p><div id="cx-out" aria-live="polite">${r ? scanHTML(r) : ''}</div>`;
  const inp = $('#cx-file'), dz = $('#drop'); $('#cx-pick').onclick = () => inp.click();
  const take = async fs => { const L = [...fs]; if (!L.length) return; if (L.some(f => f.size > 2e6)) { $('#cx-err').textContent = 'Mỗi file tối đa 2 MB'; return; } runScan(await Promise.all(L.map(async f => ({name: f.name.slice(-120), data: await b64(f)}))), false); };
  inp.onchange = () => take(inp.files); dz.ondragover = e => { e.preventDefault(); dz.classList.add('over'); }; dz.ondragleave = () => dz.classList.remove('over'); dz.ondrop = e => { e.preventDefault(); dz.classList.remove('over'); take(e.dataTransfer.files); };
  $('#cx-sample').onclick = async () => { try { const xs = await api(`/api/merchants/${S.m.merchant_id}/scan-samples`); if (S.cx !== cx) return; runScan(await Promise.all(xs.map(async x => ({name: x.name, data: await b64(new Blob([x.text]))}))), true); } catch (e) { $('#cx-err').textContent = e.message; } };
}
async function runScan(files, sample) {
  const cx = S.cx, mid = S.m.merchant_id; $('#cx-err').textContent = ''; $('#cx-out').innerHTML = '<div class="think"><i></i><i></i><i></i><span>Đang đọc file</span></div>';
  try { const r = await post(`/api/merchants/${mid}/scan`, {files}); if (S.cx !== cx) return; cx.res = {...r, sample}; if (cx.way === 'file') { wayFile(); $('#cx-out').scrollIntoView({behavior: 'smooth', block: 'start'}); } }
  catch (e) { if (S.cx === cx && $('#cx-err')) { $('#cx-out').innerHTML = ''; $('#cx-err').textContent = e.message; } }
}
function scanHTML(r) {
  const s = r.states, sum = (...k) => k.reduce((a, x) => a + s[x].amount, 0), n = (...k) => k.reduce((a, x) => a + s[x].n, 0), full = S.m.hero.short, L = [['Đã về', sum('received', 'cash'), n('received', 'cash'), 'ok'], ['Đang về, trong hạn', sum('in_transit'), n('in_transit'), 'wait'], ['Cần đòi', r.need, r.need_n, 'bad'], ['Về thừa', sum('over'), n('over'), 'cust'], ['Qua hạn, cần file đối soát', sum('due_only'), n('due_only'), 'mute']].filter(x => x[2]);
  return `<div class="card scan"><div class="ch"><h2>${r.orders} đơn, quét xong trong ${r.ms < 1000 ? r.ms + ' mili giây' : num1(r.ms / 1000) + ' giây'}</h2><span class="badge">${ic('lock')}File không được lưu</span></div>
    <div class="two"><div><div class="stats">${L.slice(0, 4).map(([l, a, k, t]) => `<div class="${t}"><small>${l}</small><b class="num">${esc(vnd(a))}</b><small>${k} đơn</small></div>`).join('')}</div>
    <div class="sb" role="img" aria-label="Tỷ lệ tiền theo trạng thái">${L.map(([, a, , t]) => `<i class="${t}" style="flex:${Math.max(a, 1)}"></i>`).join('')}</div>
    ${r.bank ? `<p class="note">${ic('info')}<span>Sao kê có ${esc(vnd(r.bank.credits))} tiền vào, trong đó ${esc(vnd(r.bank.sales))} là tiền bán hàng.</span></p>` : ''}
    ${!r.has.payouts ? `<p class="note">${ic('info')}<span>Thêm báo cáo đối soát để biết đơn nào đã về.</span></p>` : ''}</div>
    <div class="fls">${r.files.map(f => `<div class="fl1">${ic('file')}<div><b>${esc(f.label)}</b><small>${esc(f.name)}, ${f.n} dòng, nhận ${f.columns.length} cột</small>${f.dropped.length ? `<small class="drp">${ic('shield')}Đã bỏ: ${esc(f.dropped.join(', '))}</small>` : ''}</div>${ic('check')}</div>`).join('')}${r.skipped.map(k => `<p class="note bad">${ic('alert')}<span>${esc(k.why)}: bỏ qua ${k.n} dòng</span></p>`).join('')}</div></div>
    ${r.rows.length ? `<div class="scroll"><table class="stack"><thead><tr><th>Đơn</th><th>Kênh</th><th class="r">Đáng nhận</th><th class="r">Đã về</th><th>Hạn</th><th>Kết luận</th></tr></thead><tbody>${r.rows.slice(0, 12).map(o => `<tr><td data-l="Đơn"><b>${esc(o.ref)}</b></td><td data-l="Kênh"><span class="rk">${mk(o.rail)}${esc(RAILN[o.rail] || o.rail)}</span></td><td data-l="Đáng nhận" class="r">${esc(vnd(o.net))}</td><td data-l="Đã về" class="r">${esc(vnd(o.received))}</td><td data-l="Hạn">${esc(d2(o.due))}${o.late ? `<small>quá ${o.late} ngày làm việc</small>` : ''}</td><td data-l="Kết luận"><span class="pill ${CXT[o.state]}">${esc(r.labels[o.state])}</span></td></tr>`).join('')}</tbody></table></div>${r.rows.length + r.more > 12 ? `<p class="fine">Và ${r.rows.length + r.more - 12} đơn khác.</p>` : ''}` : ''}
    ${r.sample ? `<p class="fine">${r.need === full ? 'Khớp với bản đầy đủ' : `Bản đầy đủ ra ${esc(vnd(full))}, chênh ${esc(vnd(Math.abs(full - r.need)))}`}. Bản đầy đủ đọc thêm dữ liệu cổng thanh toán, két tiền mặt và sổ sách.</p>` : ''}</div>`;
}
const PARTNER = [['shop', 'Phần mềm bán hàng', 'KiotViet, Sapo', 'Đơn, khách trả, trạng thái', 'Sapo có webhook đơn hàng', 'https://support.sapo.vn/sapo-webhook'], ['slip', 'Sàn', 'Shopee, TikTok Shop, Lazada', 'Đối soát từng đơn', 'Cần đăng ký đối tác'], ['pay', 'Cổng, ví, thẻ', 'MoMo, ZaloPay, VNPAY', 'Giao dịch, kỳ trả tiền', 'Cần hợp đồng với từng bên'], ['truck', 'Hãng vận chuyển', 'GHN, GHTK, J&T', 'Bảng kê tiền thu hộ', 'Bắt đầu bằng file'], ['bank', 'Ngân hàng', 'VPBank', 'Báo có, sao kê', 'VPBank có giới thiệu Open API', 'https://www.vpbank.com.vn/tin-tuc/tin-vpbank/2025/open-api-nen-tang-mo-cho-moi-tich-hop-thong-minh']];
function wayGrant() {
  $('#way').innerHTML = `<div class="card"><div class="ch"><h2>Mỗi bên chỉ cho phần mình đang có</h2><span class="pill">Chưa nối thật với bên nào</span></div><ul class="prt">${PARTNER.map(([s, l, who, d, st, url]) => `<li>${station(s)}<div><b>${l}</b><small>${who}</small></div><span>${d}</span><span class="mut">${url ? `<a href="${url}" target="_blank" rel="noopener">${st}</a>` : st}</span></li>`).join('')}</ul>
    <p class="note">${ic('shield')}<span>Quyền chỉ đọc, chủ cửa hàng cấp và thu hồi. Tên, số điện thoại người mua bị bỏ ngay khi đọc.</span></p></div>`;
}
const HOSTN = {pos: 'Phần mềm bán hàng', bank: 'Ứng dụng ngân hàng'};
function wayEmbed() {
  const cx = S.cx, h = cx.host, owner = S.u.role === 'merchant_owner', l = cx.links.find(x => x.host === h), live = cx.live && cx.live.host === h ? cx.live : null, menu = h === 'pos' ? [['receipt', 'Bán hàng'], ['list', 'Đơn hàng'], ['box', 'Kho'], ['user', 'Khách']] : [['flow', 'Chuyển tiền'], ['card', 'Thẻ'], ['receipt', 'Hóa đơn'], ['clock', 'Lịch sử']];
  $('#way').innerHTML = `<div class="card emb"><div><div class="seg">${Object.keys(HOSTN).map(k => `<button data-host="${k}" aria-pressed="${k === h}">${HOSTN[k]}</button>`).join('')}</div>
    <h2>Mở ứng dụng quen thuộc là thấy tiền của mình</h2>
    <ul class="gives"><li>${station('shop')}<span><b>Phần mềm bán hàng</b>biết đã bán gì</span></li><li>${station('bank')}<span><b>Ngân hàng</b>biết tiền nào đã vào</span></li><li><span class="lg2">${logo}</span><span><b>TrueNet</b>nối hai đầu, chỉ ra khoản còn thiếu</span></li></ul>
    <ul class="checks"><li class="ok">${ic('check')}<span>Chỉ số tổng, chỉ đọc</span></li><li class="ko">${ic('x')}<span>Không mã đơn, không người mua</span></li><li class="ok">${ic('check')}<span>Hết hạn sau 90 ngày</span></li><li class="ok">${ic('check')}<span>Thu hồi là khóa ngay</span></li></ul>
    <div class="row">${owner ? `<button class="pri" id="cx-on">${ic('key')}${l ? 'Cấp mã mới' : 'Cho phép hiển thị'}</button>${l ? '<button class="danger" id="cx-off">Thu hồi</button>' : ''}` : '<p class="mut">Chỉ chủ cửa hàng mới cho phép hiển thị.</p>'}</div>
    ${l ? `<p class="fine" id="cx-link">Đang cho phép, cấp bởi ${esc(l.created_by.replace(/ \[.*\]$/, ''))}, hết hạn ${esc(vdate(l.expires_at.slice(0, 10)))}.</p>` : ''}<p class="err" id="cx-err" role="alert"></p></div>
    <figure><div class="phone"><div class="ph-h">${HOSTN[h]}</div><div class="ph-m">${menu.map(([i, t]) => `<span>${ic(i)}${t}</span>`).join('')}</div>
    <div class="slot">${live ? `<iframe title="Ô TrueNet trong ${HOSTN[h].toLowerCase()}" src="${esc(live.url)}" sandbox="allow-scripts allow-same-origin allow-popups allow-popups-to-escape-sandbox"></iframe>` : `<div class="noslot">${ic('lock')}<b>Chỗ của ô TrueNet</b><small>${l ? 'Mã chỉ hiện một lần. Cấp mã mới để xem thử.' : 'Chờ chủ cửa hàng cho phép'}</small></div>`}</div></div><figcaption>Khung ứng dụng là minh họa, ô TrueNet chạy thật.</figcaption></figure></div>`;
  const mid = S.m.merchant_id, redo = async () => { const r = await api(`/api/merchants/${mid}/sources`); if (S.cx !== cx) return; cx.links = r.links; if (cx.way === 'embed') wayEmbed(); }, fail = e => { if ($('#cx-err')) $('#cx-err').textContent = e.message; };
  if ($('#cx-on')) $('#cx-on').onclick = async () => { try { cx.live = await post(`/api/merchants/${mid}/links`, {host: h}); await redo(); } catch (e) { fail(e); } };
  if ($('#cx-off')) $('#cx-off').onclick = async () => { try { await api(`/api/merchants/${mid}/links/${l.id}`, {method: 'DELETE'}); await redo(); toast('Đã thu hồi, ô nhúng khóa ngay'); } catch (e) { fail(e); } };
}
$('#link-band').addEventListener('click', e => { const w = e.target.closest('[data-way]'), h = e.target.closest('[data-host]'); if (w) { S.cx.way = w.dataset.way; renderWay(); $(`[data-way="${S.cx.way}"]`).focus({preventScroll: true}); } else if (h) { S.cx.host = h.dataset.host; wayEmbed(); } });

/* ---------- chú thích nổi ---------- */
const tipBox = $('#tip'); const hideTip = () => { tipBox.hidden = true; };
function showTip(t, x, y) { tipBox.textContent = t; tipBox.hidden = false; const w = tipBox.offsetWidth, h = tipBox.offsetHeight; tipBox.style.left = Math.max(8, Math.min(innerWidth - w - 8, x - w / 2)) + 'px'; tipBox.style.top = (y - h - 12 < 8 ? y + 18 : y - h - 12) + 'px'; }
document.addEventListener('pointermove', e => { const t = e.target.closest && e.target.closest('[data-tip]'); if (t) showTip(t.dataset.tip, e.clientX, e.clientY); else if (!tipBox.hidden && !(document.activeElement && document.activeElement.matches('.tip'))) hideTip(); });
document.addEventListener('focusin', e => { if (e.target.matches('.tip')) { const r = e.target.getBoundingClientRect(); showTip(e.target.dataset.tip, r.left + r.width / 2, r.top); } }); document.addEventListener('focusout', hideTip);

document.addEventListener('click', async e => {
  if (e.target.closest('#ask-open')) { go('ask-band'); return; }
  const n = e.target.closest('[data-nav]'); if (n) { e.preventDefault(); if (n.dataset.nav === 'queue-band' && S.orderFilter) { S.orderFilter = null; renderQueue(); } go(n.dataset.nav); return; }
  if (e.target.closest('[data-side]')) { $('#sidebar').classList.add('open'); return; } if (e.target.closest('#side-close')) { $('#sidebar').classList.remove('open'); return; }
  const v = e.target.closest('[data-ev]'); if (v) { const d = document.getElementById('ev-' + v.dataset.ev); if (d) { d.scrollIntoView({behavior: 'smooth', block: 'center'}); d.classList.remove('flash'); void d.offsetWidth; d.classList.add('flash'); } else toast(`${v.dataset.ev} nằm trong bản ghi thô`); return; }
  const t = e.target.closest('[data-login],[data-o],[data-f],[data-demo],[data-m],[data-dp],[data-ask],[data-fm],[data-fk],[data-lg],[data-day],[data-go]'); if (!t) return; const D = t.dataset;
  if (D.lg != null) { const [r, s] = D.lg.split('|'); S.lg = {...S.lg, rail: r || null, st: s || null, n: 10}; if (D.lg === '|' && t.closest('#map')) { go('fee-band'); return; } renderLedger(); if (S.view !== 'flow-band') { go('flow-band'); $('#lg-card').scrollIntoView({block: 'start'}); } else if (t.closest('#mx')) $('#lg-card').scrollIntoView({behavior: 'smooth', block: 'start'}); return; }
  if (D.day) { S.day = D.day; renderCal(); return; }
  if (D.fm) { S.fee = {month: D.fm, key: null}; renderFees(); return; }
  if (D.fk) { S.fee.key = S.fee.key === D.fk ? null : D.fk; renderFees(); if (S.fee.key) $('#fee-ev').scrollIntoView({behavior: 'smooth', block: 'nearest'}); return; }
  if (D.login) login(D.login);
  else if (D.f) { S.orderFilter = null; S.filter = D.f; renderQueue(); if (D.go) go(D.go); }
  else if (D.go) go(D.go);
  else if (D.ask) askTrueNet(D.ask);
  else if (D.demo) { if (D.demo === 'PASS') go('pass-band'); else openCase(D.demo); }
  else if (D.m) bankDetail(D.m);
  else if (D.dp) openCase(D.dp, true, '#dp-case');
  else if (D.o) openCase(D.o);
});
document.addEventListener('keydown', e => { if (e.key === 'Escape') { $('#sidebar').classList.remove('open'); hideTip(); } if (e.key === 'Enter' && e.target.matches && e.target.matches('tr[data-m]')) e.target.click(); });
$$('.brand-mark').forEach(b => b.innerHTML = logo); $('#side-close').innerHTML = ic('x'); $('#logout').innerHTML = ic('out'); $('#c-back').innerHTML = ic('back'); $('#lg-csv').innerHTML = ic('down2') + 'Tải CSV'; $('.find').insertAdjacentHTML('afterbegin', ic('search')); $$('.quick .icon,.composer .icon').forEach(b => b.innerHTML = ic('send'));
$('#c-back').onclick = () => go(S.from && S.from !== 'case-band' ? S.from : 'queue-band');
const sub = (f, i) => $(f).onsubmit = e => { e.preventDefault(); const q = $(i).value.trim(); if (q) { $(i).value = ''; askTrueNet(q); } }; sub('#ask-form', '#ask-q'); sub('#quick', '#quick-q');
$('#ask-new').onclick = () => { S.chat++; renderAsk(); $('#ask-q').focus(); };
$('#lg-q').oninput = e => { S.lg.q = e.target.value.trim(); S.lg.n = 10; renderLedger(); };
$('#lg-csv').onclick = ledgerCSV;
$('#logout').onclick = () => { try { sessionStorage.removeItem('truenet_user'); } catch (e) {} S.u = null; S.m = null; S.chat++; clearPanels(); showLogin(); };
$('#otherGo').onclick = () => login(`${$('#otherRole').value}-${$('#other').value}`);
$('#rerun').onclick = async () => { $('#rerun').disabled = true; try { const r = await post('/api/runs'); toast(`Đã chạy lại: ${r.summary.orders} đơn trong ${r.summary.seconds}s`); openAdmin(); } catch (e) { toast(e.message); } $('#rerun').disabled = false; };
let saved = null; try { saved = sessionStorage.getItem('truenet_user'); } catch (e) {}
if (saved) login(saved); else showLogin();
}
