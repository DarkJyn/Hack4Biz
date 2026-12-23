// Ô nhúng: mã nằm sau dấu # nên không vào nhật ký máy chủ. Chỉ đọc, chỉ số tổng.
{
const {ic, logo} = window.ART, w = document.querySelector('#w'), vnd = n => Math.round(n).toLocaleString('vi-VN') + 'đ', d2 = s => s.slice(8, 10) + '/' + s.slice(5, 7);
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const off = t => { w.innerHTML = `<div class="x" id="w-off">${ic('lock')}<b>Ô này đã khóa</b><p class="m">${esc(t)}</p></div>`; };
async function load() {
  try {
    const r = await fetch('/api/widget', {headers: {Authorization: 'Bearer ' + location.hash.slice(1)}}), j = await r.json();
    if (!r.ok) return off(j.error);
    w.innerHTML = `<header>${logo}Tiền của tôi<small>${esc(d2(j.as_of))}</small></header>
      <div><p class="big ${j.short ? '' : 'z'}" id="w-short">${esc(vnd(j.short))}</p><p>${j.short ? `đang bị thiếu, ${j.todo} việc cần làm` : 'không có khoản thiếu'}</p></div>
      ${j.refund_due ? `<div class="r c"><span>Phải hoàn khách</span><b>${esc(vnd(j.refund_due))}</b></div>` : ''}
      <div class="r"><span>Đang về, trong hạn</span><b>${esc(vnd(j.in_transit))}</b></div>
      <a href="/#/viec" target="_blank" rel="noopener">Xem việc cần làm</a>`;
  } catch (e) { off('Không kết nối được máy chủ'); }
}
load(); window.addEventListener('hashchange', load);
}
