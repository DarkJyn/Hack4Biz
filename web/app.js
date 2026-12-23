{
const $ = s => document.querySelector(s);
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const vnd = n => n == null ? '—' : (n < 0 ? '−' : '') + Math.abs(Math.round(n)).toLocaleString('vi-VN') + 'đ';
const d2 = s => s ? s.slice(8,10) + '/' + s.slice(5,7) : '—';
const NAME = {NONE:'Khớp',IN_TRANSIT:'Đang về, trong hạn',FEE_NOT_ACCRUED:'Chưa hạch toán phí cổng',FEE_OVERCHARGE:'Phí cao hơn hợp đồng',STALE_FEE_SCHEDULE:'Sổ dùng biểu phí MoMo cũ',SETTLEMENT_LATE:'Payout quá hạn',REFUND_NOT_SYNCED:'Đã hoàn tiền, sổ chưa đảo',COD_NOT_REMITTED:'COD đã thu, chưa nộp về',TRANSFER_UNMATCHED:'Báo có chưa gắn đơn',DUPLICATE_CAPTURE:'Khách bị trừ tiền hai lần',PARTIAL_PAYMENT:'Khách trả thiếu',PLATFORM_SUBSIDY_MISSING:'Chưa ghi trợ giá sàn',COMMISSION_NOT_ACCRUED:'Chưa hạch toán hoa hồng sàn',PROVIDER_HOLD:'Nhà cung cấp giữ tiền',SHIPPING_OMITTED:'Payout thiếu tiền ship',CHARGEBACK:'Bị ghi nợ tranh chấp thẻ',CANCEL_NOT_REFUNDED:'Đơn hủy chưa hoàn khách',ORDER_MAPPING_ERROR:'Gắn nhầm mã đơn',FALSE_PAYMENT_SUCCESS:'POS báo thu nhưng không có tiền',CASH_DRAWER_SHORT:'Két tiền mặt thiếu',WITHHOLDING_NOT_ACCRUED:'Chưa ghi khoản khấu trừ payout',PAYOUT_NETTING:'Bị phạt dù giao đúng hạn'};
const TEAM = {merchant_finance:'Kế toán cửa hàng',payment_ops:'Vận hành thanh toán',marketplace_ops:'Vận hành sàn',carrier_ops:'Vận hành vận chuyển',bank_recon:'Đối soát ngân hàng',store_ops:'Vận hành cửa hàng'};
const ROLE = {merchant_owner:'Chủ cửa hàng',chief_accountant:'Kế toán trưởng',accountant:'Kế toán',ops:'Vận hành',bank_rm:'RM VPBank',bank_disputes:'VPBank tranh chấp thẻ',admin:'Quản trị'};
const PST = {suggested:'Agent đề xuất · chờ người lập',prepared:'Đã lập · chờ duyệt cấp 1',approved_l1:'Đã duyệt cấp 1',approved_l2:'Đã duyệt cấp 2',bank_reviewed:'VPBank đã xử lý',ready:'Đủ duyệt · chờ người thực hiện',submitted_by_human:'Con người đã nộp cho đối tác',done_by_human:'Con người đã thực hiện',rejected:'Bị từ chối'};
const S = {u: null, m: null, cases: [], sel: null, filter: 'act'};

async function api(path, opt = {}) {
  const r = await fetch(path, {...opt, headers: {'Content-Type': 'application/json', 'X-User-Id': S.u ? S.u.id : '', ...(opt.headers || {})}});
  const j = await r.json().catch(() => ({}));
  if (!r.ok) { const e = new Error(j.error || r.statusText); e.status = r.status; throw e; }
  return j;
}
const post = (p, b) => api(p, {method: 'POST', body: JSON.stringify(b || {})});
function toast(t) { let el = $('#toast'); if (!el) { el = document.createElement('div'); el.id = 'toast'; el.className = 'toast'; el.setAttribute('role', 'status'); document.body.appendChild(el); } el.textContent = t; clearTimeout(el._t); el._t = setTimeout(() => el.remove(), 4000); }
const P = c => 'P' + c.tier;
const ICON = {home:'M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z', flow:'M8 3 4 7l4 4M4 7h16M16 21l4-4-4-4M20 17H4',
  list:'m3 6 2 2 4-4M3 14l2 2 4-4M13 6h8M13 14h8M3 20h18', cal:'M8 2v4M16 2v4M3 10h18M5 4h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z',
  receipt:'M4 2v20l3-2 3 2 3-2 3 2 3-2 1 .7V2l-3 2-3-2-3 2-3-2-3 2zM8 8h8M8 12h8M8 16h5', card:'M2 7a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2zM2 10h20',
  shield:'M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10zM9 12l2 2 4-4', chat:'M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z', check:'M20 6 9 17l-5-5',
  alert:'M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0zM12 9v4M12 17h.01', x:'M18 6 6 18M6 6l12 12', file:'M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8zM14 2v6h6M9 13h6M9 17h4',
  info:'M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20zM12 16v-4M12 8h.01', clock:'M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20zM12 6v6l4 2'};
const ic = n => `<svg class="i" viewBox="0 0 24 24" aria-hidden="true"><path d="${ICON[n]}"/></svg>`;
const pct = (a, b) => b ? (a / b * 100).toFixed(1).replace('.', ',') + '%' : '—';

/* ---------- đăng nhập ---------- */
async function showLogin() {
  ['#merchant','#bank','#disputes','#admin','#side','#ask-open'].forEach(s => $(s).hidden = true); closeAsk(); $('#login').hidden = false; $('#logout').hidden = true; $('#who').textContent = ''; $('#store').textContent = '';
  const ps = await api('/api/personas');
  const pick = ps.filter(p => ['MCH-018','MCH-011'].includes(p.merchant_id) || !p.merchant_id);
  $('#personas').innerHTML = pick.map(p => `<button data-login="${esc(p.id)}"><b>${esc(p.name)}</b><span class="small">${esc(ROLE[p.role])}${p.merchant_id ? ' · ' + esc(p.merchant_id) : ''}</span></button>`).join('');
  const ms = [...new Set(ps.filter(p => p.merchant_id).map(p => p.merchant_id + '|' + p.name.replace(/^.*\(|\)$/g, '')))];
  $('#other').innerHTML = ms.map(x => { const [id, n] = x.split('|'); return `<option value="${esc(id)}">${esc(id)} · ${esc(n)}</option>`; }).join('');
}
function clearPanels() {   // xóa sạch DOM của phiên trước: không để lại dữ liệu cửa hàng cũ, không trùng id phần tử
  ['#case', '#dp-case', '#b-detail', '#rails', '#pass', '#map', '#fees', '#fee-ev', '#fee-check', '#map-check', '#mx', '#lg-f', '#lg tbody', '#lg-more', '#flow-check', '#cal', '#ask-out', '#ask-presets', '#map-sum', '#side', '#queue tbody', '#kpis', '#demos', '#pf tbody', '#dp tbody', '#b-kpis', '#runinfo', '#inbox'].forEach(s => { const e = $(s); if (e) e.innerHTML = ''; });
  ['#h-title', '#h-sub', '#c-title', '#c-sub'].forEach(s => { const e = $(s); if (e) e.textContent = ''; });
}
async function login(id) {
  S.u = null; S.m = null; S.cases = []; S.sel = null; clearPanels();   // xóa toàn bộ trạng thái phiên trước
  try { S.u = await api('/api/me', {headers: {'X-User-Id': id}}); } catch (e) { toast('Không đăng nhập được: ' + e.message); return; }
  closeAsk(); $('#side').hidden = true; $('#ask-open').hidden = true;
  try { sessionStorage.setItem('truenet_user', id); } catch (e) {}
  $('#login').hidden = true; $('#logout').hidden = false;
  $('#who').textContent = `${S.u.name} · ${ROLE[S.u.role]}`;
  $('#store').textContent = S.u.merchant_id ? '' : ROLE[S.u.role];
  if (S.u.merchant_id) return openMerchant(S.u.merchant_id);
  if (S.u.role === 'bank_rm') return openBank();
  if (S.u.role === 'bank_disputes') return openDisputes();
  return openAdmin();
}

/* ---------- điều hướng ---------- */
const NAV = [['ov', 'Tổng quan', 'home'], ['map-band', 'Dòng tiền', 'flow'], ['flow-band', 'Sổ dòng tiền', 'file'], ['cal-band', 'Lịch tiền về', 'cal'], ['queue-band', 'Việc cần làm', 'list'],
  ['fee-band', 'Phí đã trả', 'receipt'], ['rails-band', 'Kênh thu tiền', 'card'], ['pass-band', 'Hộ chiếu doanh thu', 'shield']];
let spy = null;
function renderNav() {
  const act = S.cases.filter(c => c.tier <= 2).length;
  $('#side').innerHTML = NAV.map(([id, l, i]) => `<a href="#${id}" data-nav="${id}">${ic(i)}<span>${l}</span>${id === 'queue-band' && act ? `<span class="n red">${act}</span>` : ''}</a>`).join('') +
    '<div class="sep"></div><a href="#" data-askopen="1">' + ic('chat') + '<span>Hỏi TrueNet</span></a>';
  $('#side').hidden = false; $('#ask-open').hidden = false; $('#ask-open').innerHTML = ic('chat') + '<span>Hỏi TrueNet</span>'; $('#ask-open').setAttribute('aria-label', 'Hỏi TrueNet');
  if (spy) spy.disconnect();
  spy = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) $('#side').querySelectorAll('a[data-nav]').forEach(a => a.setAttribute('aria-current', a.dataset.nav === e.target.id)); }), {rootMargin: '-45% 0px -50% 0px'});
  NAV.forEach(([id]) => spy.observe($('#' + id)));
}
function openAsk() { $('#ask-drawer').hidden = false; $('#ask-scrim').hidden = false; $('#ask-open').setAttribute('aria-expanded', 'true'); setTimeout(() => $('#ask-q').focus(), 50); }
function closeAsk() { $('#ask-drawer').hidden = true; $('#ask-scrim').hidden = true; $('#ask-open').setAttribute('aria-expanded', 'false'); }

/* ---------- cửa hàng ---------- */
async function openMerchant(mid, focus) {
  $('#merchant').hidden = false;
  const [m, all] = await Promise.all([api(`/api/merchants/${mid}/summary`), api(`/api/merchants/${mid}/cases?filter=everything`)]);
  S.m = m; S.cases = all;
  $('#asof').textContent = '02/12/2026';
  S.orderFilter = null; $('#store').textContent = `${m.trade_name} · ${mid}`; renderNav(); renderHero(); renderMap(); S.lg = {rail: null, st: null, q: '', n: 12}; $('#lg-q').value = ''; renderFlows(); renderFees(); renderAsk(); renderCal(); renderFilters(); await renderQueue(); renderRails(); await renderPass();
  const first = focus || (all.filter(c => c.tier < 4)[0] || all[0]).order_id;
  await openCase(first, !!focus);
}
function renderHero() {
  const h = S.m.hero, M = S.m.money_map;
  $('#h-store').textContent = `${S.m.trade_name} · ${S.m.merchant_id}`;
  $('#h-title').innerHTML = `<span class="amt num">${esc(vnd(h.short))}</span> đang bị thiếu`;
  $('#h-sub').textContent = `${h.orders} đơn đã tính lại theo hợp đồng · ${h.action_n} việc cần duyệt · ${h.books_n} chỉ sửa sổ`;
  const refund = M ? M.customer_refund_due : h.customer_money;
  $('#kpis').innerHTML = [['red', 'alert', 'Cần đòi', vnd(h.short), `${h.short_n} khoản`, '#queue-band'],
    ['amb', 'file', 'Phải hoàn cho khách', vnd(refund), refund ? `${h.customer_n} khoản · xử lý trước` : 'không có', '#map-band'],
    ['blue', 'clock', 'Đang về, trong hạn', vnd(h.in_transit), `${h.in_transit_n} khoản · không cần làm gì`, '#cal-band'],
    ['ok', 'check', 'Đơn khớp hoàn toàn', S.m.match_rate + '%', 'tiền và sổ', '#queue-band']]
    .map(([c, i, l, b, s, href]) => `<a class="kpi ${c}" href="${href}"><span class="lab">${ic(i)}${esc(l)}</span><b>${esc(b)}</b><span class="small">${esc(s)}</span></a>`).join('');
  const D = {'MCH-018': [['ORD-00047','Tiền có rủi ro'], ['ORD-02186','Không mất, không đòi'], ['PASS','Doanh thu thật ≠ tiền vào TK']], 'MCH-011': [['ORD-00373','Tiền của khách']]}[S.m.merchant_id] || [];
  $('#demos').innerHTML = D.map(([id, l]) => `<button data-demo="${id}">${esc(l)}<small>${id === 'PASS' ? esc(S.m.merchant_id) : esc(id)}</small></button>`).join('') || '<span class="small">Có ở MCH-018 và MCH-011</span>';
  $('.demo').hidden = !D.length;
}
/* ---------- Mỗi đồng có địa chỉ ---------- */
function waterfall(steps) {
  let run = 0; const pts = steps.map(s => { const a = s.amt || 0; let lo, hi;
    if (s.k === 'tot') { lo = 0; hi = a; run = a; } else if (s.k === '-') { hi = run; lo = run - a; run = lo; } else { lo = Math.min(run, run + a); hi = Math.max(run, run + a); run += a; }
    return {...s, lo, hi}; });
  const mx = Math.max(1, ...pts.map(p => p.hi));
  return `<div class="wf">${pts.filter(p => p.k === 'tot' || p.amt).map(p => { const sign = p.k === 'tot' ? '' : p.k === '-' || p.amt < 0 ? '−' : '+';
    return `<div class="wf-row ${p.k === 'tot' ? 'tot' : ''} ${p.cls || ''}" ${p.ids && p.ids.length ? `data-ids="${esc(p.ids.join(','))}" data-label="${esc(p.label)}" role="button" tabindex="0"` : ''}>
      <span class="lb">${esc(p.label)}${p.n ? ` <span class="c">${p.n}</span>` : ''}${p.tip ? ` <span class="tip" tabindex="0" data-tip="${esc(p.tip)}"></span>` : ''}</span>
      <span class="tr"><i style="left:${(p.lo / mx * 100).toFixed(2)}%;width:${((p.hi - p.lo) / mx * 100).toFixed(2)}%"></i></span>
      <b>${sign}${esc(vnd(Math.abs(p.amt)))}</b></div>`; }).join('')}</div>`;
}
function renderMap() {
  const M = S.m.money_map; if (!M) { $('#map-band').hidden = true; return; } $('#map-band').hidden = false;
  const B = M.buckets, sb = M.short_by;
  const left = waterfall([
    {k: 'tot', label: 'Khách đã trả', amt: M.paid, tip: 'Số khách phải trả trên các đơn có thu tiền thành công; đơn hủy không tính.'},
    {k: '-', label: 'Phí theo hợp đồng', amt: M.deductions, tip: 'Phí, hoa hồng, khấu trừ tính theo hợp đồng hiệu lực ngày giao dịch (Phụ lục A).'},
    {k: 'tot', label: 'Đáng nhận', amt: M.entitled},
    {k: '-', label: 'Đang về, trong hạn', amt: B.in_transit.amount, n: B.in_transit.n, ids: B.in_transit.orders, cls: 'wait', tip: 'Chưa tới hạn payout: không cần làm gì.'},
    {k: '-', label: 'Đối tác còn nợ', amt: sb.partner.amount, n: sb.partner.n, ids: sb.partner.orders, cls: 'bad', tip: 'Cổng thanh toán, sàn, hãng vận chuyển chưa trả đủ: cần đòi.'},
    {k: '-', label: 'Khách trả thiếu', amt: sb.customer.amount, n: sb.customer.n, ids: sb.customer.orders, cls: 'bad'},
    {k: '-', label: 'Đã hoàn khách, sổ chưa đảo', amt: B.refunded.amount, n: B.refunded.n, ids: B.refunded.orders, tip: 'Không phải mất: chỉ cần sửa sổ.'},
    {k: '+', label: 'Tiền của khách đang giữ', amt: B.customer_money.amount, n: B.customer_money.n, ids: B.customer_money.orders, cls: 'cust', tip: `Thu trùng hoặc đơn hủy chưa hoàn. Phải hoàn cho khách ${vnd(M.customer_refund_due)} (số khách đã trả).`},
    {k: 'tot', label: 'Đã về, quy về đơn', amt: M.received}]);
  const out = M.book_only.amount ? `<div class="wf-row out bad" data-ids="${esc(M.book_only.orders.join(','))}" data-label="Sổ báo đã thu nhưng không có tiền" role="button" tabindex="0"><span class="lb">Sổ báo đã thu, không có tiền <span class="c">${M.book_only.n}</span> <span class="tip" tabindex="0" data-tip="POS báo thu hoặc gắn nhầm đơn. Nằm ngoài tiền đáng nhận nhưng vẫn tính vào cần đòi."></span></span><span class="tr"></span><b>${esc(vnd(M.book_only.amount))}</b></div>` : '';
  const right = waterfall([
    {k: 'tot', label: 'Đã về, quy về đơn', amt: M.received},
    {k: '-', label: 'Tiền mặt ở két', amt: M.cash},
    {k: 'tot', label: 'Qua ngân hàng', amt: M.via_bank},
    {k: '+', label: 'Cấn trừ không gắn đơn', amt: M.unlinked_adjustments, tip: 'Theo thỏa thuận khác, ví dụ phí quảng cáo. Không phải thất thoát.'},
    {k: '+', label: 'Chuyển khoản chưa gắn đơn', amt: M.transfers_unapplied},
    {k: 'tot', label: 'Tiền bán hàng vào TK', amt: M.sales_in_bank},
    ...Object.entries(M.non_sales).map(([k, a]) => ({k: '+', label: KINDS[k] || k, amt: a, cls: k === 'owner_capital' ? 'aml' : '',
      tip: k === 'owner_capital' ? `Không phải doanh thu · ${(S.m.aml_signals || []).map(x => x.line + ' ngày ' + d2(x.date)).join(', ')}` : 'Không phải doanh thu'})),
    {k: 'tot', label: 'Tổng sao kê', amt: M.bank_total, n: M.bank_lines + ' dòng'}]);
  const cap = M.non_sales.owner_capital || 0;
  $('#map-sum').innerHTML = `Khách trả <b>${vnd(M.paid)}</b> → đáng nhận <b>${vnd(M.entitled)}</b> → đã về <b>${vnd(M.received)}</b>. Đang về <b style="color:var(--blue)">${vnd(B.in_transit.amount)}</b>, cần đòi <b style="color:var(--red)">${vnd(B.short.amount + M.book_only.amount)}</b>` +
    (B.customer_money.amount ? `, phải hoàn khách <b style="color:var(--amb)">${vnd(M.customer_refund_due)}</b>` : '') + '.' + (cap ? ` Sao kê ${vnd(M.bank_total)} gồm ${vnd(cap)} tiền chủ nạp vào, không phải doanh thu.` : '');
  const fc = (S.m.fee_changes || []).map(f => `<div class="callout ${f.verdict === 'contract_change' ? '' : 'bad'}">${ic(f.verdict === 'contract_change' ? 'info' : 'alert')}<span><b>Phát hiện đổi biểu phí</b> · ${esc(vdate(f.note))}</span></div>`).join('');
  $('#map').innerHTML = `<div class="card"><h3>Từ đơn hàng</h3>${left}${out}</div><div class="card"><h3>Đến sao kê ngân hàng</h3>${right}</div>${fc ? `<div class="mfull">${fc}</div>` : ''}`;
  const ok = M.check.ok;
  $('#map-check').className = 'badge ' + (ok ? '' : 'ko'); $('#map-check').innerHTML = ok ? `${ic('check')}Cân 0đ cả hai đầu` : `${ic('alert')}Chưa cân: ${vnd(M.check.orders)} / ${vnd(M.check.bank)}`;
}
const KINDS = {owner_capital: 'Chủ nạp vào (góp vốn)', interest: 'Lãi tiền gửi', account_fee: 'Phí tài khoản', chargeback: 'Ghi nợ tranh chấp', customer_transfer_unreferenced: 'Chuyển khoản đã khớp riêng'};
/* ---------- Sổ dòng tiền: mọi kênh, mọi giao dịch ---------- */
const FST = {received: ['Đã về đủ', 'ok2'], in_transit: ['Đang về, trong hạn', 'P4'], short: ['Cần đòi', 'P1'], book_only: ['Sổ báo thu, không có tiền', 'P1'], customer_money: ['Tiền của khách', 'P2'], refunded: ['Đã hoàn khách, sửa sổ', 'P3'], no_payment: ['Chưa phát sinh thu', 'P3'], other: ['Ngoài bán hàng', 'P3']};
const MXC = [['n', 'Đơn'], ['paid', 'Khách trả'], ['fee', 'Phí ròng'], ['entitled', 'Đáng nhận'], ['in_transit', 'Đang về'], ['claim', 'Cần đòi'], ['customer_money', 'Tiền của khách'], ['refunded', 'Đã hoàn khách'], ['received', 'Đã về']];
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
  const M = S.m.money_map; if (!M || !M.by_rail) { $('#flow-band').hidden = true; return; } $('#flow-band').hidden = false;
  const R = M.by_rail.map(r => ({...r, claim: r.short + r.book_only})), C = MXC.filter(([k]) => ['n', 'paid', 'fee', 'entitled', 'received'].includes(k) || R.some(r => r[k]));
  const T = Object.fromEntries(MXC.map(([k]) => [k, R.reduce((s, r) => s + r[k], 0)]));
  const FK = {in_transit: 'in_transit', claim: 'claim', customer_money: 'customer_money', refunded: 'refunded', received: 'has'}, CL = {in_transit: 'cb', claim: 'pos', customer_money: 'neg'};
  const cell = (r, k, rail) => k === 'n' ? `<td class="r">${r.n}</td>` : !r[k] ? '<td class="r z">–</td>' : `<td class="r ${CL[k] || ''}"><button class="cellb" data-lg="${esc(rail || '')}|${FK[k] || ''}">${esc(vnd(r[k]))}</button></td>`;
  const oth = M.bank_other.reduce((s, b) => s + b.amount, 0);
  $('#mx').innerHTML = `<thead><tr><th>Kênh</th>${C.map(([, l]) => `<th class="r">${l}</th>`).join('')}</tr></thead><tbody>${R.map(r => `<tr><td><button class="cellb nm" data-lg="${esc(r.rail || 'NONE')}|">${esc(railOf(r.rail))}</button></td>${C.map(([k]) => cell(r, k, r.rail || 'NONE')).join('')}</tr>`).join('')}</tbody>
    <tfoot><tr><td>Tổng bán hàng</td>${C.map(([k]) => cell(T, k, '')).join('')}</tr>${M.bank_other.length ? `<tr class="oth"><td colspan="${C.length}"><button class="cellb nm" data-lg="_bank|other">Ngoài bán hàng</button> <span class="small">góp vốn, lãi, phí tài khoản: không tính là doanh thu</span></td><td class="r"><button class="cellb" data-lg="_bank|other">${esc(vnd(oth))}</button></td></tr>` : ''}</tfoot>`;
  const ok = T.paid === M.paid && T.entitled === M.entitled && T.received === M.received;
  $('#flow-check').className = 'badge ' + (ok ? '' : 'ko'); $('#flow-check').innerHTML = ok ? `${ic('check')}${T.n} đơn · khớp tổng Dòng tiền` : `${ic('alert')}Chưa khớp tổng`;
  renderLedger();
}
function renderLedger() {
  const g = S.lg, all = flowRows(), base = all.filter(f => lgMatch(f, {...g, st: null})), rows = all.filter(f => lgMatch(f, g));
  const tabs = [[null, 'Tất cả'], ['received', 'Đã về đủ'], ['in_transit', 'Đang về'], ['claim', 'Cần đòi'], ['customer_money', 'Tiền của khách'], ['other', 'Ngoài bán hàng']];
  $('#lg-f').innerHTML = (g.rail ? `<button data-lg="|${esc(g.st || '')}" aria-pressed="true">${esc(g.rail === '_bank' ? 'Ngoài bán hàng' : railOf(g.rail === 'NONE' ? null : g.rail))} ${ic('x')}</button>` : '') +
    tabs.map(([k, l]) => [k, l, base.filter(f => lgMatch(f, {st: k})).length]).filter(([k, , n]) => n || !k || k === g.st).map(([k, l, n]) => `<button data-lg="${esc(g.rail || '')}|${k || ''}" aria-pressed="${g.st === k}">${l} · ${n}</button>`).join('');
  $('#lg tbody').innerHTML = rows.slice(0, g.n).map(f => { const [l, c] = FST[f.state], bank = f.rail === '_bank';
    return `<tr ${bank ? '' : `data-o="${esc(f.order_id)}"`}><td data-l="Ngày">${esc(d2(f.date))}</td><td data-l="Mã"><b>${esc(f.order_id)}</b></td><td data-l="Kênh">${esc(lgLabel(f))}</td><td data-l="Khách trả" class="r">${vnd(f.paid)}</td><td data-l="Phí" class="r">${vnd(f.fee)}</td><td data-l="Đáng nhận" class="r">${vnd(f.entitled)}</td><td data-l="Đã về" class="r">${vnd(f.received)}</td><td data-l="Ở đâu"><span class="pill ${c}">${esc(l)}</span>${f.state === 'in_transit' && f.due ? ` <span class="small">hạn ${esc(d2(f.due))}</span>` : ''}${['short', 'book_only', 'customer_money'].includes(f.state) ? ` <b class="num ${f.state === 'customer_money' ? 'neg' : 'pos'}">${esc(vnd(Math.abs(f.open)))}</b>` : ''}</td></tr>`; }).join('') || '<tr><td colspan="8">Không có giao dịch nào khớp bộ lọc.</td></tr>';
  $('#lg-more').innerHTML = `<span class="small">${Math.min(g.n, rows.length)}/${rows.length} dòng · đã về <b>${vnd(rows.reduce((s, f) => s + f.received, 0))}</b></span>${rows.length > g.n ? '<button id="lg-all">Xem hết</button>' : ''}`;
  if ($('#lg-all')) $('#lg-all').onclick = () => { S.lg.n = 1e6; renderLedger(); };
}
function ledgerCSV() {
  const q = v => { let s = String(v ?? ''); if (typeof v === 'string' && /^[=+\-@\t]/.test(s)) s = "'" + s; return '"' + s.replace(/"/g, '""') + '"'; };
  const rows = flowRows().filter(f => lgMatch(f, S.lg)).map(f => [f.date, f.order_id, lgLabel(f), f.paid, f.fee, f.entitled, f.received, FST[f.state][0], Math.abs(f.open || 0), f.due]);
  const url = URL.createObjectURL(new Blob(['\ufeff' + [['Ngày', 'Mã', 'Kênh', 'Khách trả', 'Phí', 'Đáng nhận', 'Đã về', 'Trạng thái', 'Còn lệch', 'Hạn về'], ...rows].map(r => r.map(q).join(',')).join('\r\n')], {type: 'text/csv;charset=utf-8'}));
  const a = document.createElement('a'); a.href = url; a.download = `so-dong-tien-${S.m.merchant_id}.csv`; a.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
}
/* ---------- Lịch tiền về ---------- */
function renderCal() {
  const C = S.m.cash_calendar; if (!C) return;
  const up = C.upcoming.map(d => `<div class="day"><div class="d"><b>${esc(WD[new Date(d.due + 'T00:00:00Z').getUTCDay()])} ${esc(d2(d.due))}</b><span>${d.n} khoản</span></div>
    <div class="amt">${vnd(d.amount)}</div>${d.due <= C.as_of ? '<span class="grace">đang trong ân hạn</span>' : ''}
    <div class="src">${Object.entries(d.sources).map(([k, a]) => `<span>${esc(RAILN[k] || k)} ${vnd(a)}</span>`).join('')}</div>
    <div class="small">${d.orders.map(o => `<button class="lnk" data-o="${esc(o)}">${esc(o)}</button>`).join(' ')}</div>
    <div class="small">Hỏi lại nếu chưa về sau ${esc(d2(d.recheck_after))}</div></div>`).join('') || '<p class="small">Không có khoản nào đang về.</p>';
  const od = C.overdue.slice(0, 6).map(o => `<button class="late" data-o="${esc(o.order_id)}"><span><b>${esc(o.order_id)}</b> · ${esc(NAME[o.code])}</span><span class="num pos">${vnd(o.amount)}</span><span class="small">${o.code === 'PARTIAL_PAYMENT' ? 'khách còn nợ' : 'đối tác trễ'} ${o.late_bd} ngày LV · ${esc(TEAM[o.owner] || '')}</span></button>`).join('');
  $('#cal').innerHTML = `<div><h3 class="ct"><span class="dot"></span>Đang về · không cần làm gì</h3><div class="days">${up}</div></div>
    <div><h3 class="ct"><span class="dot red"></span>Đã trễ · cần người xử lý (${C.overdue.length})</h3><div class="lates">${od || '<p class="small">Không có khoản trễ.</p>'}</div>${C.overdue.length > 6 ? `<button class="lnk" style="margin-top:8px" data-ids="${esc(C.overdue.map(o => o.order_id).join(','))}" data-label="Khoản đã trễ">Xem cả ${C.overdue.length} khoản</button>` : ''}</div>`;
}
/* ---------- Hỏi TrueNet ---------- */
// ---------- Phí đã trả ----------
const FG = [['platform', 'Phí sàn TMĐT', 'var(--s1)'], ['payment', 'Phí cổng thanh toán, ví', 'var(--s2)'], ['cod', 'Phí thu hộ COD', 'var(--s3)'], ['bank', 'Phí tài khoản ngân hàng', 'var(--s5)'], ['tax', 'Khấu trừ trên payout', 'var(--s4)']];
const FGN = Object.fromEntries(FG.map(g => [g[0], g]));
const PROVN = {SHOPEE:'Shopee',TIKTOK:'TikTok Shop',LAZADA:'Lazada',SHOPEEFOOD:'ShopeeFood',GRABFOOD:'GrabFood',ONEPAY:'OnePay (thẻ)',MOMO:'MoMo',VNPAY:'VNPAY',ZALOPAY:'ZaloPay',VIETQR:'VietQR',BANK_TRANSFER:'Chuyển khoản',GHN:'GHN',GHTK:'GHTK',JNT:'J&T',BANK:'Ngân hàng'};
const FTN = {payment_fee:'phí thanh toán',commission:'hoa hồng',shipping_fee:'phí ship nhà bán chịu',penalty:'phạt',adjustment:'cấn trừ không gắn đơn',withholding:'khấu trừ',account_fee:'phí tài khoản'};
const ftn = l => l.group === 'cod' && l.type === 'payment_fee' ? 'phí thu hộ' : FTN[l.type] || l.type;
const mlab = m => `T${+m.slice(5)}/${m.slice(0, 4)}`;
function renderFees() {
  const F = S.m.fee_ledger; if (!F || !F.lines.length) { $('#fee-band').hidden = true; return; } $('#fee-band').hidden = false;
  const asMonth = F.as_of.slice(0, 7);
  if (!S.fee || !F.months.includes(S.fee.month)) S.fee = {month: [...F.months].reverse().find(m => m < asMonth) || F.months[F.months.length - 1], key: null};
  const M = S.fee.month, L = F.lines.filter(l => l.month === M);
  const sum = a => a.reduce((s, l) => s + l.amount, 0);
  const sales = g => F.sales.filter(x => x.month === M && L.some(l => l.group === g && l.provider === x.provider)).reduce((s, x) => s + x.amount, 0);
  const cmp = a => { const c = a.filter(l => l.contract != null); return {n: c.length, over: c.reduce((s, l) => s + l.amount - l.contract, 0), bad: c.filter(l => l.amount !== l.contract).length, out: a.filter(l => l.contract == null && l.order == null || ['penalty', 'adjustment'].includes(l.type)).length}; };
  const status = a => { const c = cmp(a); return c.bad ? `<span class="fst fbad">${ic('alert')}Vượt hợp đồng ${vnd(c.over)} · ${c.bad} dòng</span>` : c.n ? `<span class="fst fok">${ic('check')}Đúng hợp đồng · ${c.n} dòng</span>` : '<span class="fst">Ngoài biểu phí hợp đồng</span>'; };
  const total = sum(L), groups = FG.map(g => [g, L.filter(l => l.group === g[0])]).filter(([, a]) => a.length), max = Math.max(...groups.map(([, a]) => sum(a)));
  const plat = L.filter(l => l.group === 'platform'), cAll = cmp(L);
  $('#fee-check').innerHTML = cAll.bad ? `${ic('alert')}${cAll.bad} dòng vượt hợp đồng` : `${ic('check')}${cAll.n} dòng khớp hợp đồng`;
  $('#fee-check').className = 'badge' + (cAll.bad ? ' bad' : '');
  const sent = `${mlab(M)}: bị trừ <b>${vnd(total)}</b>` + (plat.length ? ` · phí sàn <b>${vnd(sum(plat))}</b>` + (sales('platform') ? ` = ${pct(sum(plat), sales('platform'))} doanh số qua sàn` : '') : '') + '.' +
    (cAll.bad ? ` <span class="pos">${cAll.bad} dòng vượt hợp đồng, tổng ${vnd(cAll.over)}</span> (đã có trong việc cần làm).` : ' Mọi khoản có biểu phí đều trừ đúng hợp đồng.');
  const sub = a => { const m = new Map(); a.forEach(l => { const k = `${l.group}|${l.provider}|${l.type}`; m.set(k, [...(m.get(k) || []), l]); }); return [...m].sort((x, y) => sum(y[1]) - sum(x[1])); };
  const gs = groups.map(([g, a]) => { const sl = sales(g[0]), amt = sum(a);
    return `<div class="fg"><div class="fgh"><i style="background:${g[2]}"></i><b>${esc(g[1])}</b><b class="num">${vnd(amt)}</b></div>
      <div class="fbar"><i style="width:${(amt / max * 100).toFixed(1)}%;background:${g[2]}"></i></div>
      <div class="fmeta">${sl && g[0] !== 'tax' ? `<span>${pct(amt, sl)} doanh số đã quyết toán</span>` : ''}${status(a)}</div>
      ${sub(a).map(([k, b]) => `<div class="frow${S.fee.key === k ? ' on' : ''}" data-fk="${esc(k)}" role="button" tabindex="0"><span>${esc(PROVN[b[0].provider] || b[0].provider)} · ${esc(ftn(b[0]))}${b[0].note && b[0].type !== 'account_fee' ? ` <span class="tip" tabindex="0" data-tip="${esc(b[0].note)}"></span>` : ''}</span><span class="small">${b.length} dòng</span><b class="num">${vnd(sum(b))}</b></div>`).join('')}</div>`; }).join('');
  // xu hướng theo tháng: cột chồng theo nhóm
  const mt = F.months.map(m => [m, FG.map(g => [g, sum(F.lines.filter(l => l.month === m && l.group === g[0]))])]), mx = Math.max(...mt.map(([, a]) => a.reduce((s, x) => s + x[1], 0)));
  const trend = `<div class="ftr">${mt.map(([m, a]) => { const t = a.reduce((s, x) => s + x[1], 0);
      return `<button class="fcol${m === M ? ' on' : ''}" data-fm="${m}" title="${esc(mlab(m))}: ${a.filter(x => x[1]).map(([g, v]) => `${g[1]} ${vnd(v)}`).join(' · ')}"><span class="num small">${vnd(t)}</span><span class="stk" style="height:${(t / mx * 150).toFixed(0)}px">${a.filter(x => x[1]).map(([g, v]) => `<i style="flex:${v};background:${g[2]}"></i>`).join('')}</span><span>${esc(mlab(m))}${m >= asMonth ? '*' : ''}</span></button>`; }).join('')}</div>
    <div class="flg">${FG.filter(g => F.lines.some(l => l.group === g[0])).map(g => `<span><i style="background:${g[2]}"></i>${esc(g[1])}</span>`).join('')}</div>
    <p class="small" style="margin-top:8px">Theo tháng nhà cung cấp trừ tiền${F.months.some(m => m >= asMonth) ? ' · * tháng chưa hết' : ''}</p>`;
  $('#fees').innerHTML = `<p class="msum">${sent}</p><div class="card"><div class="filters">${F.months.map(m => `<button data-fm="${m}" aria-pressed="${m === M}">${esc(mlab(m))}</button>`).join('')}</div>${gs}</div><div class="card"><h3>Phí theo tháng</h3>${trend}</div>`;
  renderFeeEv();
}
function renderFeeEv() {
  const F = S.m.fee_ledger, k = S.fee && S.fee.key; if (!k) { $('#fee-ev').innerHTML = ''; return; }
  const [g, p, t] = k.split('|'), L = F.lines.filter(l => l.month === S.fee.month && l.group === g && l.provider === p && l.type === t), tot = L.reduce((s, l) => s + l.amount, 0);
  const anyC = L.some(l => l.contract != null);
  $('#fee-ev').innerHTML = `<div class="card flush fev"><div style="padding:16px 16px 0"><h3>${ic('file')} Bằng chứng: ${esc(PROVN[p] || p)} · ${esc(ftn(L[0]))} · ${esc(mlab(S.fee.month))}</h3>
    <p class="small" style="margin-bottom:8px">${L.length} dòng ${g === 'bank' ? 'sao kê' : 'quyết toán'} · tổng ${vnd(tot)} khớp số trên thẻ${anyC ? '' : ' · không có trong biểu phí hợp đồng: đối chiếu thỏa thuận riêng hoặc thông báo phạt'}</p>
    </div><div class="tw"><table><thead><tr><th>Ngày trừ</th><th>Đợt · dòng</th><th>Đơn</th><th class="r">Bị trừ</th>${anyC ? '<th class="r">Theo hợp đồng</th><th class="r">Chênh</th>' : ''}<th>Sao kê</th></tr></thead><tbody>
    ${L.slice(0, 300).map(l => { const d = l.contract == null ? null : l.amount - l.contract;
      return `<tr class="${d ? 'over' : ''}"><td>${esc(d2(l.date))}</td><td class="mono small">${esc([l.stl, l.id].filter(Boolean).join(' · '))}</td><td>${l.order ? `<button class="lnk" data-o="${esc(l.order)}">${esc(l.order)}</button>` : '<span class="small">không gắn đơn</span>'}</td><td class="r num">${vnd(l.amount)}</td>${anyC ? `<td class="r num">${l.contract == null ? '—' : vnd(l.contract)}</td><td class="r num">${d ? vnd(d) : d === 0 ? '0' : '—'}</td>` : ''}<td class="mono small">${esc(l.bank || 'chưa chi trả')}</td></tr>`; }).join('')}
    </tbody><tfoot><tr><td colspan="3"><b>Tổng</b></td><td class="r num"><b>${vnd(tot)}</b></td>${anyC ? `<td class="r num">${vnd(L.reduce((s, l) => s + (l.contract || 0), 0))}</td><td class="r num">${vnd(L.reduce((s, l) => s + (l.contract == null ? 0 : l.amount - l.contract), 0))}</td>` : ''}<td></td></tr></tfoot></table></div></div>`;
}

const PRESETS = [['Bản tin hôm nay', ''], ['Khi nào tiền về?', 'Khi nào tiền về?'], ['Tôi đang thiếu bao nhiêu, đòi ai?', 'Tôi đang thiếu bao nhiêu, đòi ai?'], ['Có tiền của khách phải trả lại không?', 'Có tiền của khách phải trả lại không?'], ['Kênh nào nên đổi?', 'Kênh nào phí cao, nên đổi không?'], ['Phí có bị tăng không?', 'Phí MoMo có bị tăng không?'], ['Tháng trước mất bao nhiêu phí sàn?', 'Tháng trước tôi mất bao nhiêu cho phí sàn?'], ['Doanh thu thật để vay vốn?', 'Doanh thu thật để vay vốn là bao nhiêu?']];
function renderAsk() {
  $('#ask-presets').innerHTML = PRESETS.map(([l, q]) => `<button data-ask="${esc(q || ' ')}">${esc(l)}</button>`).join('');
  $('#ask-form').onsubmit = e => { e.preventDefault(); const q = $('#ask-q').value.trim(); if (q) askTrueNet(q); };
}
function receiptHTML(c) {
  if (!c) return '';
  if (!c.sent_outside) return `<div class="rcp" id="ask-receipt">${ic('shield')}<div><b>Phiếu minh bạch AI</b><br>Không có dữ liệu nào rời hệ thống.</div></div>`;
  return `<div class="rcp" id="ask-receipt">${ic('shield')}<div><b>Phiếu minh bạch AI</b> · đã gửi tới ${esc({claude: 'Claude', gemini: 'Gemini'}[c.provider] || c.provider)}<br>Chỉ số tổng hợp và mã đơn. Đã bỏ tên, mã cửa hàng; không có tên, SĐT, địa chỉ người mua.
    <details><summary>Xem đúng dữ liệu đã gửi · dấu vân tay ${esc(c.sha256)}</summary><pre><code>${esc(JSON.stringify({question: c.question, facts: c.payload}, null, 1))}</code></pre></details></div></div>`;
}
async function askTrueNet(q) {
  openAsk(); const box = $('#ask-out'); q = q.trim(); box.innerHTML = '<p class="small">Đang đọc số liệu của cửa hàng…</p>';
  try {
    const r = await post(`/api/merchants/${S.m.merchant_id}/ask`, {question: q}), s = r.shown;
    const txt = esc(s.answer).replace(/\bORD-\d{5}\b/g, o => `<button class="lnk" data-o="${o}">${o}</button>`);
    box.innerHTML = `<div class="out" id="ask-text">${q ? `<div class="small">Bạn hỏi: ${esc(q)}</div>` : ''}${txt}</div>
      <details class="chk"><summary>${r.checks.filter(k => k.ok).length}/${r.checks.length} kiểm tra đạt</summary><div class="checks">${r.checks.map(k => `<div class="${k.ok ? 'ok' : 'ko'}">${esc(k.text)}</div>`).join('')}</div></details>
      <p class="status" id="ask-status" data-status="${esc(r.status)}">${({claude: 'Bạn đang trao đổi với AI (Claude)', gemini: 'Bạn đang trao đổi với AI (Gemini)'})[r.provider] || 'Trả lời tất định từ engine: không dùng mô hình AI, không gửi dữ liệu ra ngoài'} · ${r.status === 'verified' ? 'đã qua kiểm chứng' : r.status === 'blocked' ? 'câu trả lời của AI BỊ CHẶN vì không qua kiểm chứng; đang hiện câu trả lời tất định' : 'AI không phản hồi; hiện câu trả lời tất định'}${r.guard_flags.length ? ' · ' + esc(r.guard_flags.join(', ')) : ''}</p>${receiptHTML(r.receipt)}`;
  } catch (e) { box.innerHTML = `<p class="err">${esc(e.message)}</p>`; }
}
const FIL = [['act','Cần làm',c => c.tier <= 2], ['books','Chỉ sửa sổ',c => c.tier === 3], ['wait','Đang về',c => c.tier === 4], ['all','Tất cả ngoại lệ',c => c.tier <= 4]];
function renderFilters() { $('#filters').innerHTML = (S.orderFilter ? `<button data-f="clear" aria-pressed="true" id="of-clear">${esc(S.orderFilter.label)} · ${S.orderFilter.ids.length} ${ic('x')}</button>` : '') + FIL.map(([k, l, f]) => `<button data-f="${k}" aria-pressed="${!S.orderFilter && S.filter === k}">${l} · ${S.cases.filter(f).length}</button>`).join(''); }
async function renderQueue() {
  const rows = S.orderFilter ? S.cases.filter(c => S.orderFilter.ids.includes(c.order_id)).sort((a, b) => a.tier - b.tier || Math.abs(b.exposure) - Math.abs(a.exposure)) : await api(`/api/merchants/${S.m.merchant_id}/cases?filter=${S.filter}`);
  $('#queue tbody').innerHTML = rows.map(c => `<tr data-o="${esc(c.order_id)}" class="${S.sel && S.sel.order_id === c.order_id ? 'on' : ''}"><td data-l="Ưu tiên"><span class="pill ${P(c)}">${P(c)}</span></td><td data-l="Đơn"><b>${esc(c.order_id)}</b><div class="small">${esc(c.channel)} · ${esc(RAILN[c.rail] || c.rail || '')}</div></td><td data-l="Nguyên nhân">${esc(NAME[c.code])}</td><td data-l="Lệch" class="r ${c.exposure > 0 ? 'pos' : c.exposure < 0 ? 'neg' : ''}">${esc(vnd(c.exposure))}</td><td data-l="Đội">${esc(TEAM[c.owner] || '—')}</td><td data-l="Trạng thái" class="small">${esc(PST[c.proposal_status] || (c.tier === 4 ? 'Không cần làm gì' : '—'))}</td></tr>`).join('') || '<tr><td colspan="6">Không có khoản nào.</td></tr>';
}

const HOL = ['2026-09-02'];
const isBD = d => { const w = new Date(d + 'T00:00:00Z').getUTCDay(); return w > 0 && w < 6 && !HOL.includes(d); };
const nextBD = d => { let t = new Date(d + 'T00:00:00Z'); do { t = new Date(t.getTime() + 864e5); } while (!isBD(t.toISOString().slice(0, 10))); return t.toISOString().slice(0, 10); };
const WD = ['CN','T2','T3','T4','T5','T6','T7'];
const RAILN = {COD:'COD (thu hộ)',MOMO:'Ví MoMo',ZALOPAY:'Ví ZaloPay',VNPAY:'VNPAY',VIETQR:'VietQR',TRANSFER:'Chuyển khoản',CASH:'Tiền mặt',CARD_DOM:'Thẻ nội địa',CARD_INT:'Thẻ quốc tế',SHOPEE:'Shopee',TIKTOK:'TikTok Shop',LAZADA:'Lazada',GRAB:'GrabFood',SFOOD:'ShopeeFood'};
function baseDay(c, k) {
  const p = c.pack.payments.find(x => x.status === 'success' || x.status === 'collected_by_carrier') || c.pack.payments.find(x => x.status === 'held' || x.status === 'partial');
  const ts = (c.rail === 'COD' || !p) ? c.order_time : (p.completed_at || p.initiated_at); const day = ts.slice(0, 10), hr = +ts.slice(11, 13), cut = k ? k.cutoff_hour : 24;
  const off = !isBD(day), late = hr >= cut;
  return {base: late || off ? nextBD(day) : day, why: `${c.rail === 'COD' ? 'đặt' : 'thu'} ${WD[new Date(day + 'T00:00:00Z').getUTCDay()]} ${d2(day)} ${ts.slice(11, 16)}` + (off ? ' · ngày nghỉ' : '') + (late ? ` · sau ${cut}h` : '')};
}
const STN = {success: 'đã thu', collected_by_carrier: 'hãng đã thu hộ', pending: 'đang chờ', held: 'bị giữ', partial: 'thu một phần', failed: 'thất bại', expired: 'hết hạn', cancelled: 'đã hủy', delivered: 'đã giao', completed: 'hoàn tất', returned: 'trả hàng', shipping: 'đang giao', in_transit: 'đang giao', processing: 'đang xử lý', refunded: 'đã hoàn'};
const stn = s => STN[s] || s;
const vdate = s => String(s).replace(/\b(\d{4})-(\d\d)-(\d\d)\b/g, '$3/$2/$1').replace(/\d{1,3}(,\d{3})+(?!\d)/g, x => x.replace(/,/g, '.'));
function hops(c) {
  const p = c.pack, ok = p.payments.filter(x => x.status === 'success' || x.status === 'collected_by_carrier'), wait = c.code === 'IN_TRANSIT';
  const st = (cl, t, ids, s) => ({cl, t, ids, s});
  const pay = ok.length > 1 ? st('bad', 'Thu tiền', ok.map(x => x.payment_id), `${ok.length} lần thành công`) : ok.length ? st('ok', 'Thu tiền', ok.map(x => x.payment_id), `${stn(ok[0].status)} ${vnd(ok[0].amount_vnd)}`) : st(p.payments.length ? 'bad' : 'wait', 'Thu tiền', p.payments.map(x => x.payment_id), p.payments.length ? p.payments.map(x => stn(x.status)).join(', ') : 'không có giao dịch');
  const sl = p.settlement_lines, sum = sl.reduce((s, x) => s + x.amount_vnd, 0);
  const settle = sl.length ? st(['FEE_OVERCHARGE','SHIPPING_OMITTED','PAYOUT_NETTING','DUPLICATE_CAPTURE'].includes(c.code) ? 'bad' : 'ok', 'Quyết toán', [...new Set(sl.map(x => x.settlement_id))], `${sl.length} dòng, net ${vnd(sum)}`)
    : c.rail === 'CASH' ? st('ok', 'Quyết toán', [], 'tiền mặt, không có payout')
    : p.shipment.length && p.shipment[0].remittance_status === 'pending' ? st(wait ? 'wait' : 'bad', 'Hãng nộp COD', [p.shipment[0].shipment_id], `chưa nộp · hạn ${d2(c.internal)}`)
    : st(wait ? 'wait' : c.exc && c.exposure ? 'bad' : 'wait', 'Quyết toán', [], wait ? `chờ đến ${d2(c.internal)}` : 'chưa có');
  const bl = p.bank_lines; const bank = bl.length ? st(bl.some(x => x.amount_vnd < 0) ? 'bad' : c.code === 'TRANSFER_UNMATCHED' ? 'warn' : 'ok', 'Sao kê', bl.map(x => x.statement_line_id), bl.map(x => vnd(x.amount_vnd)).join(' · ')) : st(c.rail === 'CASH' ? 'ok' : wait ? 'wait' : 'bad', 'Sao kê', [], c.rail === 'CASH' ? 'kiểm quỹ' : 'chưa có báo có');
  const b = p.books, bookBad = c.tier === 3 || ['ORDER_MAPPING_ERROR','FALSE_PAYMENT_SUCCESS'].includes(c.code);
  return [st(c.code === 'CANCEL_NOT_REFUNDED' ? 'bad' : 'ok', 'Đơn hàng', [p.order.order_id], `${stn(p.order.fulfillment)} · ${vnd(p.order.customer_payable)}`), pay, settle, bank, st(bookBad ? 'warn' : 'ok', 'Sổ sách', [b.journal], `doanh thu ${vnd(b.revenue_511)} · treo ${vnd(b.open_ar + b.liability_3387)}`)];
}
async function openCase(oid, scroll = true, target = '#case') {
  let c; try { c = await api(`/api/cases/${oid}`); } catch (e) { toast(e.message); return; }
  S.sel = c; const p = c.pack, od = p.order, k = p.contract[0];
  if (target === '#case') { $('#c-title').textContent = `${c.order_id} · ${NAME[c.code]}`; $('#c-sub').textContent = `${S.m ? S.m.trade_name : c.merchant_id} · kênh ${c.channel} · ${c.rail || 'không có thu tiền'} · đặt ${vdate(c.order_time.slice(0, 10))} ${c.order_time.slice(11, 16)}`; }
  const late = c.code !== 'IN_TRANSIT' && c.ageing > 0;
  const verdict = c.code === 'IN_TRANSIT' ? `Còn trong hạn: không đòi, không báo mất. Kiểm tra lại sau ${d2(c.grace)}.` : c.exposure > 0 ? `Cửa hàng đang thiếu ${vnd(c.exposure)}` : c.exposure < 0 ? `Cửa hàng đang giữ ${vnd(-c.exposure)} không thuộc về mình` : c.exc ? 'Tiền đủ, chỉ sổ sách sai: số lệch bằng 0' : 'Khớp: không cần làm gì';
  const math = c.net_ref != null ? `<div class="math num">
    <div><span>Giá bán</span><span>${vnd(od.seller_basis)}</span></div>
    ${od.discount_platform ? `<div><span>+ Trợ giá sàn</span><span>${vnd(od.discount_platform)}</span></div>` : ''}
    ${od.shipping_customer ? `<div><span>+ Ship khách trả</span><span>${vnd(od.shipping_customer)}</span></div>` : ''}
    <div><span>− Phí xử lý${k ? ` (${k.percent_bps + k.payment_fee_bps} bps${k.fixed_fee_vnd ? ' + ' + vnd(k.fixed_fee_vnd) : ''})` : ''}</span><span>${vnd(-c.fee)}</span></div>
    ${c.com ? `<div><span>− Hoa hồng (${k.commission_bps} bps)</span><span>${vnd(-c.com)}</span></div>` : ''}
    ${c.wh ? `<div><span>− Khấu trừ payout (${k.withholding_bps} bps, điều khoản HĐ giả lập)</span><span>${vnd(-c.wh)}</span></div>` : ''}
    ${od.shipping_merchant ? `<div><span>− Ship shop chịu</span><span>${vnd(-od.shipping_merchant)}</span></div>` : ''}
    <div class="tot"><span>Net theo hợp đồng ${k ? esc(k.contract_id) : ''}${c.net == null ? ' (tham chiếu)' : ''}</span><span id="net">${vnd(c.net_ref)}</span></div>
    <div><span>Thực nhận quy về đơn</span><span>${vnd(c.actual)}</span></div></div>` : `<p class="small">Không có giao dịch thu thành công nên không phát sinh net hay ngày payout (Phụ lục A).</p>`;
  const bd = c.internal ? baseDay(c, k) : null;
  const tl = c.internal ? `<div class="tl"><div><span>Ngày gốc</span><b>${d2(bd.base)}</b>${esc(bd.why)}</div><div><span>Hạn payout</span><b id="due">${d2(c.internal)}</b>+${k ? (c.rail === 'COD' ? 7 : k.sla_business_days) : ''} ngày LV, cutoff ${k ? k.cutoff_hour : ''}h</div><div><span>Hết ân hạn</span><b>${d2(c.grace)}</b>+1 ngày LV</div><div class="now"><span>Ngày chốt</span><b>02/12</b>${late ? `trễ ${c.ageing} ngày LV` : 'chưa trễ'}</div></div>` : '';
  const H = hops(c);
  const canAI = S.u.role !== 'bank_disputes';
  $(target).innerHTML = `<div>
    <div class="card"><div class="verdict ${c.exposure > 0 ? 'pos' : c.exposure < 0 ? 'neg' : ''}" id="verdict">${esc(verdict)}</div>
      <div class="chain">${H.map(h => `<div class="hop ${h.cl === 'ok' ? '' : h.cl}"><b>${esc(h.t)}</b><span class="st">${esc(h.s)}</span><div>${h.ids.map(esc).join(' · ') || '—'}</div></div>`).join('')}</div>
      ${math}${tl}</div>
    <div class="card" style="margin-top:16px"><h3>Bằng chứng</h3><ul class="facts">${c.facts.map(f => `<li>${esc(vdate(f).replace("trạng thái 'pending'", 'hãng chưa nộp'))}</li>`).join('')}${c.assumptions.map(f => `<li class="small">Giả định: ${esc(f)}</li>`).join('')}${c.flags.map(f => `<li class="pos">${esc(f)}</li>`).join('')}</ul>
      <details><summary>Bản ghi gốc (đã che PII)</summary><pre><code>${esc(JSON.stringify(p, null, 1))}</code></pre></details></div>
  </div><div>
    ${canAI ? `<div class="card ai"><h3>AI giải thích <span class="tip" tabindex="0" data-tip="AI chỉ nhận gói bằng chứng của riêng đơn này, đã che tên khách. Code soát mã nguyên nhân, mã bản ghi, con số, PII và tuyên bố đã thực hiện trước khi hiện ra."></span></h3>
      <div class="row"><button class="pri" id="ai-x">Giải thích</button><button id="ai-c" ${['wait','none'].includes(c.action_type) ? 'disabled' : ''}>Soạn hồ sơ</button><button id="ai-2nd">Ý kiến thứ hai</button><button id="ai-inj" class="ghost">Thử chèn lệnh</button></div>
      <div id="ai-out" aria-live="polite"></div></div>` : ''}
    <div class="card" style="margin-top:16px" id="action-card"><h3>Đề xuất hành động</h3>
      <p><span class="pill ${P(c)}">${P(c)}</span> ${esc(c.action)}</p>
      <p class="small">Đội nhận: ${esc(TEAM[c.owner] || 'không cần')} · ${esc(c.approval.rule)}</p>
      <div id="approve"></div>
      <details style="margin-top:10px" ${c.audit.length ? "open" : ""}><summary>Nhật ký kiểm toán (${c.audit.length + 1})</summary><div class="log" id="log">${renderLog(c)}</div></details></div>
  </div>`;
  renderApprove(c, target);
  if (canAI) { $('#ai-x').onclick = () => runAI(c, 'explain'); $('#ai-c').onclick = () => runAI(c, 'draft'); $('#ai-inj').onclick = () => runAI(c, 'inject'); $('#ai-2nd').onclick = () => secondOpinion(c); }
  if (target === '#case') $('#queue tbody').querySelectorAll('tr').forEach(r => r.classList.toggle('on', r.dataset.o === c.order_id));
  if (scroll) $(target === '#case' ? '#case-band' : target).scrollIntoView({behavior: 'smooth'});
}
function renderLog(c) {
  const ev = c.evidence; const ids = [...ev.payments, ...ev.settlements, ...ev.bank_lines, ev.contract, ev.journal].filter(Boolean);
  const L = [{ts: '2026-12-02T23:59', actor: 'engine', event: 'classified', detail: `${c.code}, số lệch ${vnd(c.exposure)}`, record_ids: JSON.stringify(ids)}, ...c.audit];
  return L.map(e => `<div>[${esc(e.ts.replace('T', ' ').slice(0, 16))}] ${esc(e.actor)}: ${esc(e.event)} ${esc(e.detail || '')}${e.record_ids && e.record_ids !== '[]' ? ' ⟵ ' + esc(JSON.parse(e.record_ids).join(', ')) : ''}</div>`).join('');
}
function renderApprove(c, target) {
  const el = $('#approve'), p = c.proposal;
  if (!p) { el.innerHTML = `<p class="small" id="no-action">Không cần phê duyệt. ${c.code === 'IN_TRANSIT' ? `Agent đặt mốc kiểm tra lại sau ${d2(c.grace)}; không gửi khiếu nại, không ghi nhận thất thoát.` : 'Không có hành động.'}</p>`; return; }
  const steps = [['prepared','Lập'], ['approved_l1','Duyệt cấp 1'], ...(p.requires_l2 ? [['approved_l2','Duyệt cấp 2']] : []), ...(p.requires_bank ? [['bank_reviewed','VPBank']] : []), ['ready','Đủ duyệt'], ['closed','Con người thực hiện']];
  const order = ['suggested','prepared','approved_l1','approved_l2','bank_reviewed','ready','submitted_by_human','done_by_human'];
  const at = order.indexOf(p.status);
  const who = [p.maker && 'Lập: ' + p.maker, p.l1 && 'Cấp 1: ' + p.l1, p.l2 && 'Cấp 2: ' + p.l2, p.bank && 'VPBank: ' + p.bank, p.closed_by && 'Kết thúc: ' + p.closed_by].filter(Boolean);
  let btn = '';
  if (p.status === 'suggested') btn = `<label class="small"><input type="checkbox" id="useDraft"> Đính kèm hồ sơ nháp do agent soạn (đã kiểm chứng)</label><div class="row"><input id="note" placeholder="Ghi chú (tuỳ chọn)"><button class="pri" data-act="prepare">Lập đề xuất</button></div>`;
  else if (['prepared','approved_l1','approved_l2'].includes(p.status) && !(p.status === 'approved_l1' && !p.requires_l2 && !p.requires_bank)) btn = `<div class="row"><input id="note" placeholder="Ghi chú / lý do"><button class="pri" data-act="approve">Duyệt</button><button class="danger" data-act="reject">Từ chối</button></div>`;
  else if (p.status === 'ready') btn = `<div class="row"><input id="note" placeholder="Mã tham chiếu khi thực hiện (tuỳ chọn)"><button class="pri" data-act="complete">${['claim','dispute','collect'].includes(p.action_type) ? 'Tôi nộp hồ sơ cho đối tác' : 'Tôi đã thực hiện ngoài hệ thống'}</button></div>`;
  el.innerHTML = `<div class="steps">${steps.map(([s, l]) => { const i = s === 'closed' ? 6 : order.indexOf(s); return `<span class="${at >= i ? 'done' : ''} ${at + 1 === i ? 'cur' : ''}">${l}</span>`; }).join('')}</div>
    <p class="small" id="pstatus">Trạng thái: <b>${esc(PST[p.status])}</b>${who.length ? '<br>' + who.map(esc).join('<br>') : ''}</p>
    ${p.draft ? `<details><summary>Hồ sơ nháp đính kèm</summary><div class="out">${esc(JSON.parse(p.draft).explanation)}</div></details>` : ''}
    ${btn}<p class="err" id="aperr" role="alert"></p>
    <p class="small">Đăng nhập: <b>${esc(S.u.name)}</b> · máy chủ chặn người lập tự duyệt</p>`;
  el.querySelectorAll('[data-act]').forEach(b => b.onclick = async () => {
    const act = b.dataset.act, note = ($('#note') || {}).value || '';
    try {
      if (act === 'prepare') await post(`/api/proposals/${p.id}/prepare`, {note, use_ai_draft: $('#useDraft').checked});
      if (act === 'approve') await post(`/api/proposals/${p.id}/approve`, {note});
      if (act === 'reject') await post(`/api/proposals/${p.id}/reject`, {reason: note});
      if (act === 'complete') await post(`/api/proposals/${p.id}/complete`, {reference: note});
      toast('Đã ghi nhận'); await openCase(c.order_id, false, target); if (S.m && target === '#case') renderQueue();
    } catch (e) { $('#aperr').textContent = e.message; }
  });
}
async function runAI(c, mode) {
  const box = $('#ai-out'); box.innerHTML = '<p class="small">Agent đang đọc gói bằng chứng…</p>';
  try {
    const r = await post(`/api/cases/${c.order_id}/ai`, {mode}); const s = r.shown;
    box.innerHTML = `<div class="out" id="ai-text"><b>${esc(s.headline || '')}</b>\n${esc(s.explanation || '')}${s.next_step ? `\n\n→ ${esc(s.next_step)}` : ''}</div>
      <details class="chk"><summary>${r.checks.filter(k => k.ok).length}/${r.checks.length} kiểm tra đạt</summary><div class="checks">${r.checks.map(k => `<div class="${k.ok ? 'ok' : 'ko'}">${esc(k.text)}</div>`).join('')}</div></details>
      <p class="status" id="ai-status" data-status="${esc(r.status)}">Nguồn: ${({claude: 'Claude', gemini: 'Gemini'})[r.provider] || 'narrator tất định (chưa cấu hình API key)'} · ${r.status === 'verified' ? 'đã qua kiểm chứng' : r.status === 'blocked' ? 'BỊ CHẶN: câu trả lời của AI không qua kiểm chứng; đang hiện dữ kiện gốc của engine' : 'AI không phản hồi; hiện dữ kiện engine'}${r.guard_flags.length ? ` · Bộ lọc dữ liệu phát hiện nội dung giống chỉ dẫn tại ${esc(r.guard_flags.join(', '))} và coi là dữ liệu` : ''}</p>`;
    const p = await api(`/api/cases/${c.order_id}`); $('#log').innerHTML = renderLog(p);
  } catch (e) { box.innerHTML = `<p class="err">${esc(e.message)}</p>`; }
}
const DEC = {keep: 'Giữ', change: 'Nên đổi', add: 'Nên thêm', drop: 'Tạm ngừng'};
const safeUrl = u => /^https:\/\//.test(u) ? u : '#';
async function secondOpinion(c) {
  const box = $('#ai-out'); box.innerHTML = '<p class="small">AI đang phân loại độc lập (không thấy mã của engine)…</p>';
  try { const r = await post(`/api/cases/${c.order_id}/second-opinion`);
    box.innerHTML = r.status === 'unavailable' || r.status === 'llm_unavailable' ? `<p class="small" id="so-status" data-status="${esc(r.status)}">${esc(r.message || r.error)}</p>`
      : `<div class="out" id="so-status" data-status="${esc(r.status)}"><b>${r.status === 'agree' ? 'Đồng thuận' : 'Bất đồng / không hợp lệ'}</b>: AI chọn ${esc(r.ai_code)}, engine chọn ${esc(r.engine_code)}\n${esc(r.reason)}\n→ ${esc(r.action)}</div>`;
    const p = await api(`/api/cases/${c.order_id}`); $('#log').innerHTML = renderLog(p);
  } catch (e) { box.innerHTML = `<p class="err">${esc(e.message)}</p>`; }
}
function renderRails() {
  const max = Math.max(3, ...S.m.channels_detail.map(c => Math.min(c.effective_fee_pct, 15)));
  const det = Object.fromEntries(S.m.channels_detail.map(c => [c.rail, c]));
  $('#rails').innerHTML = S.m.channel_advice.map(a => { const c = det[a.rail], k = a.compare, fc = (S.m.fee_changes || []).filter(f => f.rail === a.rail);
    const top = (a.top.startsWith(DEC[a.decision]) ? a.top.slice(DEC[a.decision].length) : a.top).replace(/^[:;,\s]+/, '') || 'Chi tiết';
    return `<div class="rail" data-rail="${esc(a.rail)}">
    <div class="nm"><b>${esc(RAILN[a.rail] || a.rail)}</b><span class="small">${c ? c.orders + ' đơn · ' + esc(c.main_channel) : 'chưa dùng'}</span></div>
    <div class="k fee">${c ? `<span class="small">Phí hiệu dụng</span> <b>${c.effective_fee_pct}%</b><div class="bar"><i style="width:${Math.min(c.effective_fee_pct, 15) / max * 100}%"></i></div>` : ''}</div>
    <div class="k">${c ? `<span class="small">Tiền về</span><br><b>${c.avg_settle_bd ?? '—'}</b> <span class="small">ngày LV</span>` : ''}</div>
    <div class="k">${c ? `<span class="small">Ngoại lệ</span><br><b>${c.exceptions}</b>${c.open_short ? ` <span class="small pos">${esc(vnd(c.open_short))}</span>` : ''}` : ''}</div>
    <span class="dec ${a.decision === 'keep' ? 'keep' : 'change'}">${esc(DEC[a.decision])}${fc.length ? ' · ' + ic('alert') : ''}</span>
    <details><summary>${esc(top)}</summary><p class="small">${esc(a.why || '')}</p>
      ${fc.map(f => `<div class="callout ${f.verdict === 'contract_change' ? '' : 'bad'}">${ic('info')}<span>${esc(f.note)}</span></div>`).join('')}
      ${a.vpbank ? `<div class="vpb"><b>VPBank: ${esc(a.vpbank)}</b> · ${esc(a.vpbank_rank)}
      ${k ? `<table><tr><th></th><th class="r">Hiện tại</th><th class="r">VPBank</th></tr><tr><td>Chi phí kỳ</td><td class="r">${vnd(k.cost_current)}</td><td class="r">${vnd(k.cost_vpbank)}</td></tr><tr><td>Tiền về (ngày LV)</td><td class="r">${esc(k.settle_current)}</td><td class="r">${esc(k.settle_vpbank)}</td></tr></table>
      <div class="small">${esc(k.rate_note)} · ${esc(k.settle_note)} · ${k.sources.map((u, i) => `<a href="${esc(safeUrl(u))}" target="_blank" rel="noopener">nguồn ${i + 1}</a>`).join(' ')}</div>` : ''}</div>` : a.vpbank_rank ? `<p class="small">${esc(a.vpbank_rank)}</p>` : ''}</details></div>`; }).join('');
}
const KIND = {owner_capital:'tiền chủ nạp vào (góp vốn), ngân hàng phân loại riêng',interest:'lãi tiền gửi',account_fee:'phí tài khoản',chargeback:'ghi nợ tranh chấp',customer_transfer_unreferenced:'chuyển khoản chưa gắn đơn (đã khớp riêng)'};
function passportHTML(ps) {
  const v = ps.verified_revenue, c = ps.credits;
  return `<div class="small">Doanh thu bán hàng đã xác minh (${v.verified_orders} đơn)</div><div class="big num" id="verified">${vnd(v.verified_net)}</div>
    <div class="split num"><div><span>Tiền payout vào tài khoản</span><span>${vnd(c.sales_payouts)}</span></div>
    ${Object.entries(c.non_sales).map(([k, a]) => `<div><span>Loại: ${esc(KIND[k] || k)}</span><span>${vnd(a)}</span></div>`).join('')}
    ${c.unlinked_adjustments ? `<div><span>Chi phí kỳ không gắn đơn (quảng cáo)</span><span>${vnd(c.unlinked_adjustments)}</span></div>` : ''}</div><p class="small" style="margin-top:8px">${esc(v.note)}</p>`;
}
async function renderPass() {
  const mid = S.m.merchant_id, c = await api(`/api/merchants/${mid}/consent`), ok = !!c.id, owner = S.u.role === 'merchant_owner';
  const ps = await api(`/api/merchants/${mid}/passport`);
  $('#pass').innerHTML = `<div class="card"><h3>${ic('shield')} Đồng ý chia sẻ với VPBank</h3>
    <p class="small" style="margin-bottom:12px">Dùng cho hồ sơ vay, ứng tiền, thấu chi · ghi nhật ký · thu hồi được bất kỳ lúc nào</p>
    ${ok ? `<p id="consent-state"><b>Đã đồng ý</b> bởi ${esc(c.granted_by)} lúc ${esc(c.granted_at.replace('T', ' ').slice(0, 16))}, mục đích: ${esc(c.purpose)}.</p>${owner ? '<button id="revoke">Thu hồi đồng ý</button>' : ''}`
      : owner ? `<div class="row"><select id="cw" aria-label="Mục đích"><option>Xét hạn mức vay theo dòng tiền</option><option>Ứng trước tiền sàn</option><option>Thấu chi hộ kinh doanh</option></select><button class="pri" id="give">Đồng ý chia sẻ với VPBank</button></div>`
      : '<p class="small" id="consent-state">Chưa có đồng ý. Chỉ chủ cửa hàng mới cấp được.</p>'}<p class="err" id="cerr"></p></div>
    <div class="card"><span class="badge ${ok ? '' : 'ko'}" style="margin-bottom:10px">${ok ? 'VPBank đang xem được' : 'VPBank chưa xem được'}</span>${passportHTML(ps)}</div>`;
  if ($('#give')) $('#give').onclick = async () => { try { await post(`/api/merchants/${mid}/consent`, {purpose: $('#cw').value}); toast('Đã ghi nhận đồng ý'); renderPass(); } catch (e) { $('#cerr').textContent = e.message; } };
  if ($('#revoke')) $('#revoke').onclick = async () => { await api(`/api/merchants/${mid}/consent`, {method: 'DELETE'}); toast('Đã thu hồi đồng ý'); renderPass(); };
}

/* ---------- ngân hàng ---------- */
async function openBank() {
  $('#bank').hidden = false; const pf = await api('/api/portfolio'), T = pf.totals;
  $('#b-kpis').innerHTML = [['red', 'Các cửa hàng đang thiếu', vnd(T.short)], ['amb', 'Tiền của khách đang giữ', vnd(T.excess)], ['blue', `Đang về đúng hạn · ${T.in_transit} khoản`, vnd(T.in_transit_amount)], ['', 'Ngoại lệ / tổng đơn', `${T.exceptions} / ${T.orders}`]].map(([c, s, b]) => `<div class="kpi ${c}"><span class="lab">${esc(s)}</span><b>${esc(b)}</b></div>`).join('');
  $('#pf tbody').innerHTML = pf.merchants.sort((a, b) => b.open_short + b.customer_money_held - a.open_short - a.customer_money_held).map(m => {
    const opp = [m.bank !== 'VPBank' ? 'Chưa nhận tiền về VPBank' : '', m.cod_overdue ? 'MerchantQR trả trước thay COD' : '', m.p0 ? 'Có khoản P0 (tiền khách/tranh chấp có hạn)' : '', m.aml ? 'Rà soát nguồn tiền nạp' : '', m.business_type === 'household' ? 'NEO Accept cho hộ kinh doanh' : ''].filter(Boolean).join(' · ');
    return `<tr data-m="${esc(m.merchant_id)}"><td><b>${esc(m.trade_name)}</b><div class="small">${esc(m.merchant_id)} · ${esc(m.industry)}</div></td><td>${m.business_type === 'household' ? 'Hộ KD' : 'Công ty'}</td><td>${esc(m.bank)}</td><td class="num">${m.exceptions}</td><td class="num pos">${esc(vnd(m.open_short))}</td><td class="num neg">${esc(vnd(m.customer_money_held))}</td><td class="num">${m.cod_overdue}</td><td>${m.aml ? 'Có' : '—'}</td><td>${m.consent ? 'Có' : '—'}</td><td class="small">${esc(opp)}</td></tr>`; }).join('');
}
async function bankDetail(mid) {
  const m = await api(`/api/merchants/${mid}/summary`); let ps = null, why = '';
  try { ps = await api(`/api/merchants/${mid}/passport`); } catch (e) { why = e.message; }
  $('#b-detail').innerHTML = `<div class="card"><h3>${esc(m.trade_name)} · ${esc(mid)}</h3><p class="small">${m.exceptions} ngoại lệ · khớp ${m.match_rate}% · thiếu ${vnd(m.hero.short)} · tiền khách ${vnd(m.hero.customer_money)}. Chi tiết từng đơn không hiển thị cho RM.${m.consent ? '' : ' Chưa có đồng ý: không hiển thị doanh số, phí hiệu dụng và so sánh chi phí.'}</p>
    <div id="b-pass" style="margin-top:12px">${ps ? passportHTML(ps) : `<p class="err" id="b-locked">Hộ chiếu doanh thu bị khoá: ${esc(why)}</p>`}</div>
    <h3 style="margin-top:14px">Khuyến nghị kênh</h3><ul class="facts">${m.channel_advice.map(a => `<li><b>${esc(a.rail)}</b>: ${esc(DEC[a.decision].toLowerCase())}. ${esc(a.top)}${a.vpbank ? ` · VPBank: ${esc(a.vpbank)}${a.vpbank_rank ? ' (' + esc(a.vpbank_rank) + ')' : ''}` : ''}</li>`).join('')}</ul></div>`;
  $('#b-detail').scrollIntoView({behavior: 'smooth'});
}
async function openDisputes() {
  $('#disputes').hidden = false; const xs = await api('/api/disputes');
  $('#dp tbody').innerHTML = xs.map(p => `<tr><td><b>${esc(p.order_id)}</b></td><td>${esc(p.merchant_id)}</td><td class="num">${vnd(p.amount)}</td><td class="small">${esc(PST[p.status])}</td><td class="small">${esc([p.maker, p.l1, p.l2].filter(Boolean).join(' · ') || '—')}</td><td><button data-dp="${esc(p.order_id)}">Mở</button></td></tr>`).join('') || '<tr><td colspan="6">Chưa có hồ sơ.</td></tr>';
}
async function openAdmin() {
  $('#admin').hidden = false; const r = await api('/api/runs/latest');
  $('#runinfo').innerHTML = `<b>Lần chạy #${r.id}</b> · ${esc(r.finished_at)} · ${r.n_orders} đơn · ${r.n_exceptions} ngoại lệ · ${r.summary.seconds}s<br><span class="small">${esc(Object.entries(r.summary.by_code).map(([k, v]) => k + ': ' + v).join(' · '))}</span>`;
  const st = await api('/api/ai/stats');
  $('#runinfo').innerHTML += `<br><span class="small">AI: ${st.total} lượt gọi · ${st.verified} qua kiểm chứng · ${st.blocked} bị chặn</span>`;
  const ib = await api('/api/partner-inbox');
  $('#inbox').innerHTML = ib.map(x => `<div class="card" style="margin-bottom:8px"><b>${esc(x.partner)}</b> · đề xuất #${x.proposal_id} · ${esc(x.payload.order_id)} · ${vnd(x.payload.amount_vnd)}<br><span class="small">Nộp bởi ${esc(x.submitted_by)} lúc ${esc(x.submitted_at)} · duyệt: ${esc(x.payload.approvals.join(', '))}</span></div>`).join('') || '<p class="small">Chưa có hồ sơ nào được nộp.</p>';
}

document.addEventListener('click', async e => {
  if (e.target.closest('[data-askopen],#ask-open')) { e.preventDefault(); openAsk(); return; }
  if (e.target.closest('#ask-close,#ask-scrim')) { closeAsk(); return; }
  const t = e.target.closest('[data-login],[data-o],[data-f],[data-demo],[data-m],[data-dp],[data-ids],[data-ask],[data-fm],[data-fk],[data-lg]'); if (!t) return;
  if (t.dataset.lg != null) { const [r, s] = t.dataset.lg.split('|'); S.lg = {...S.lg, rail: r || null, st: s || null, n: 12}; renderLedger(); if (t.closest('#mx')) $('#lg-card').scrollIntoView({behavior: 'smooth', block: 'nearest'}); return; }
  if (t.dataset.fm) { S.fee = {month: t.dataset.fm, key: null}; renderFees(); return; }
  if (t.dataset.fk) { S.fee.key = S.fee.key === t.dataset.fk ? null : t.dataset.fk; renderFees(); if (S.fee.key) $('#fee-ev').scrollIntoView({behavior: 'smooth', block: 'nearest'}); return; }
  if (t.dataset.login) login(t.dataset.login);
  else if (t.dataset.f) { S.orderFilter = null; if (t.dataset.f !== 'clear') S.filter = t.dataset.f; renderFilters(); renderQueue(); }
  else if (t.dataset.ids) { S.orderFilter = {label: t.dataset.label, ids: t.dataset.ids.split(',')}; renderFilters(); await renderQueue(); $('#queue-band').scrollIntoView({behavior: 'smooth'}); }
  else if (t.dataset.ask) askTrueNet(t.dataset.ask);
  else if (t.dataset.demo) { if (t.dataset.demo === 'PASS') $('#pass-band').scrollIntoView({behavior: 'smooth'}); else openCase(t.dataset.demo); }
  else if (t.dataset.m) bankDetail(t.dataset.m);
  else if (t.dataset.dp) openCase(t.dataset.dp, true, '#dp-case');
  else if (t.dataset.o) openCase(t.dataset.o);
});
document.addEventListener('keydown', e => { if (e.key === 'Escape' && !$('#ask-drawer').hidden) return closeAsk(); const t = e.target.closest && e.target.closest('.wf-row[data-ids],.frow[data-fk]'); if (t && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); t.click(); } });
$('#ask-close').innerHTML = ic('x');
$('#lg-q').oninput = e => { S.lg.q = e.target.value.trim(); S.lg.n = 12; renderLedger(); };
$('#lg-csv').onclick = ledgerCSV;
$('#logout').onclick = () => { try { sessionStorage.removeItem('truenet_user'); } catch (e) {} S.u = null; S.m = null; clearPanels(); showLogin(); };
$('#otherGo').onclick = () => login(`${$('#otherRole').value}-${$('#other').value}`);
$('#rerun').onclick = async () => { $('#rerun').disabled = true; try { const r = await post('/api/runs'); toast(`Đã chạy lại: ${r.summary.orders} đơn trong ${r.summary.seconds}s`); openAdmin(); } catch (e) { toast(e.message); } $('#rerun').disabled = false; };
let saved = null; try { saved = sessionStorage.getItem('truenet_user'); } catch (e) {}
if (saved) login(saved); else showLogin();
}
