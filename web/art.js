// Hình vẽ của TrueNet: biểu tượng, dấu kênh thu tiền, trạm trên hành trình của tiền, mặt tiền cửa hàng. Vẽ bằng SVG, không dùng logo của bên thứ ba.
{
const ICON = {home: 'M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z', flow: 'M3 5c7 0 7 7 18 7M3 12h18M3 19c7 0 7-7 18-7', list: 'm3 6 2 2 4-4M3 14l2 2 4-4M13 6h8M13 14h8M3 20h18',
  cal: 'M8 2v4M16 2v4M3 10h18M5 4h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z', receipt: 'M5 2v20l2.5-2 2.5 2 2-2 2 2 2.5-2 2.5 2V2zM9 8h6M9 12h6', card: 'M2 7a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2zM2 10h20M6 15h4',
  shield: 'M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10zM9 12l2 2 4-4', chat: 'M21 15a2 2 0 0 1-2 2H8l-5 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z', check: 'M20 6 9 17l-5-5', alert: 'M12 8v5M12 17h.01M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20z',
  x: 'M18 6 6 18M6 6l12 12', file: 'M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8zM14 2v6h6M9 13h6M9 17h4', info: 'M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20zM12 16v-4M12 8h.01', clock: 'M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20zM12 7v5l3 2',
  right: 'm9 5 7 7-7 7', down: 'm5 9 7 7 7-7', back: 'M19 12H5M11 6l-6 6 6 6', go: 'M5 12h14M13 6l6 6-6 6', send: 'M12 19V5M6 11l6-6 6 6', lock: 'M6 11V8a6 6 0 0 1 12 0v3M5 11h14v10H5z', user: 'M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4 21c0-4 4-6 8-6s8 2 8 6', out: 'M15 4h4a1 1 0 0 1 1 1v14a1 1 0 0 1-1 1h-4M10 8l-4 4 4 4M6 12h10',
  down2: 'M12 4v12M6 11l6 6 6-6M4 21h16', more: 'M5 12h.01M12 12h.01M19 12h.01', hand: 'M12 3v18M7 7h7a3 3 0 0 1 0 6H9a3 3 0 0 0 0 6h8', plug: 'M9 2v6M15 2v6M6 8h12v4a6 6 0 0 1-12 0zM12 18v4', up: 'M12 16V4M6 9l6-6 6 6M4 21h16', key: 'M8 19a5 5 0 1 0 0-10 5 5 0 0 0 0 10zM11.500 10.500 20 2M16 6l3 3', grid: 'M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z', box: 'M3 7l9-4 9 4v10l-9 4-9-4zM3 7l9 4 9-4M12 11v10',
  search: 'M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14zM21 21l-5-5', flag: 'M5 22V3h12l-2 4 2 4H5'};
const ic = (n, c = '') => `<svg class="i ${c}" viewBox="0 0 24 24" aria-hidden="true"><path d="${ICON[n]}"/></svg>`;

// Dấu kênh: ô màu nhạt + nét đậm cùng tông. Chữ cái chỉ để nhận ra kênh, không phải logo.
const G = {truck: '<path d="M3 7h10v9H3zM13 10h4l3 3v3h-7zM7 18.5a1.8 1.8 0 1 0 0-3.6 1.8 1.8 0 0 0 0 3.6zM16.500 18.500a1.800 1.800 0 1 0 0-3.600 1.800 1.800 0 0 0 0 3.600z"/>', cash: '<path d="M3 7h18v10H3zM12 14.500a2.500 2.500 0 1 0 0-5 2.500 2.500 0 0 0 0 5zM6 10v4M18 10v4"/>',
  qr: '<path d="M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h2v2h-2zM18 14h2M18 18h2v2M14 18v2"/>', card: '<path d="M3 6h18v12H3zM3 10h18M6 15h4"/>', globe: '<path d="M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/>',
  swap: '<path d="M7 4 3 8l4 4M3 8h16M17 12l4 4-4 4M21 16H5"/>', bag: '<path d="M5 8h14l-1 12H6zM9 8a3 3 0 0 1 6 0"/>', note: '<path d="M13 4v11.500a3.500 3.500 0 1 1-3.500-3.500M13 4c.5 2.500 2 4 5 4"/>', bowl: '<path d="M3 12h18a9 9 0 0 1-6 8H9a9 9 0 0 1-6-8zM9 4c-1 2 1 3 0 5M14 4c-1 2 1 3 0 5"/>',
  bank: '<path d="M3 9 12 4l9 5zM5 9v8M10 9v8M14 9v8M19 9v8M3 20h18"/>', q: '<path d="M9 9a3 3 0 1 1 4 3c-1 .5-1 1.500-1 2.500M12 18h.01"/>'};
const MARK = {COD: ['truck', '#ffe8d3', '#7c3a00'], CASH: ['cash', '#dff3e2', '#1b5a2a'], VIETQR: ['qr', '#dfeafb', '#123f86'], TRANSFER: ['swap', '#e2e8f0', '#334155'], MOMO: ['Mo', '#fbdff0', '#8c1258'], ZALOPAY: ['Z', '#d8ecfd', '#0a4b8f'], VNPAY: ['VN', '#fde3e3', '#96161f'],
  CARD_DOM: ['card', '#e5e7ee', '#323c52'], CARD_INT: ['globe', '#dcefee', '#0d5653'], SHOPEE: ['bag', '#ffe3d6', '#97330e'], TIKTOK: ['note', '#e6e6e9', '#1b1b1f'], LAZADA: ['La', '#e3e4fa', '#27307f'], GRAB: ['G', '#dcf5e2', '#0c5a2a'], SFOOD: ['bowl', '#ffe3d6', '#97330e'], _bank: ['bank', '#e8ece9', '#3c4a42']};
const ALIAS = {SHOPEEFOOD: 'SFOOD', GRABFOOD: 'GRAB', ONEPAY: 'CARD_DOM', BANK_TRANSFER: 'TRANSFER', GHN: 'COD', GHTK: 'COD', JNT: 'COD', BANK: '_bank'};
const mk = (r, cls = '') => { const [g, bg, fg] = MARK[r] || MARK[ALIAS[r]] || ['q', '#e8ece9', '#3c4a42'];
  return `<span class="mk ${cls}" style="background:${bg};color:${fg}" aria-hidden="true">${G[g] ? `<svg viewBox="0 0 24 24">${G[g]}</svg>` : g}</span>`; };

// Năm trạm của một đồng tiền
const ST = {
  shop: '<path class="t" d="M12 28h40v24H12z"/><path class="f" d="M9 14h46l3 13c0 3-3 5-6 5s-5-2-5-5c0 3-2.500 5-5 5s-5-2-5-5c0 3-2.500 5-5 5s-5-2-5-5c0 3-2 5-5 5s-5-2-5-5c0 3-2 5-5 5s-6-2-6-5z"/><path class="w" d="M18 37h12v15H18zM35 37h12v9H35z"/>',
  pay: '<rect class="f" x="19" y="8" width="26" height="48" rx="5"/><rect class="w" x="23" y="14" width="18" height="32" rx="2"/><path class="s" d="m27 30 4 4 7-8"/><path class="l" d="M30 51h4"/>',
  cash: '<rect class="t" x="8" y="22" width="44" height="26" rx="3"/><rect class="f" x="13" y="16" width="44" height="26" rx="3"/><circle class="w" cx="35" cy="29" r="7"/><path class="l" d="M19 22v14M51 22v14"/>',
  truck: '<path class="t" d="M6 18h32v28H6z"/><path class="f" d="M38 26h11l9 10v10H38z"/><path class="w" d="M43 30h5l5 6H43z"/><circle class="f" cx="19" cy="47" r="6"/><circle class="w" cx="19" cy="47" r="2.500"/><circle class="f" cx="47" cy="47" r="6"/><circle class="w" cx="47" cy="47" r="2.500"/><path class="s" d="M14 28h15M14 35h9"/>',
  slip: '<path class="t" d="M20 12h32v40H20z"/><path class="f" d="M14 8h32v48l-5.300-4-5.300 4-5.400-4-5.300 4-5.300-4L14 56z"/><path class="l" d="M21 18h18M21 26h18M21 34h10"/>',
  bank: '<path class="f" d="M8 24 32 8l24 16v4H8z"/><path class="t" d="M12 28h40v20H12z"/><path class="f" d="M14 30h6v16h-6zM29 30h6v16h-6zM44 30h6v16h-6zM8 48h48v6H8z"/><circle class="w" cx="32" cy="20" r="3"/>',
  book: '<path class="t" d="M14 10h36v44H14z"/><path class="f" d="M32 14c-6-4-14-4-22-3v40c8-1 16-1 22 3 6-4 14-4 22-3V11c-8-1-16-1-22 3z"/><path class="l" d="M32 14v40M16 20c4-.4 7 0 11 1M16 28c4-.4 7 0 11 1M37 21c4-1 7-1.400 11-1M37 29c4-1 7-1.400 11-1"/>'};
const station = n => `<svg class="st-art" viewBox="0 0 64 64" aria-hidden="true">${ST[n]}</svg>`;

// Mặt tiền cửa hàng: mái hiên sọc theo màu riêng, tủ kính theo ngành hàng
const GOODS = {food: '<circle cx="17" cy="46" r="4" fill="#e2703a"/><circle cx="25" cy="46" r="4" fill="#d9a11c"/><path d="M29 50c0-7 3-10 7-10-1 5-2 8-4 10z" fill="#3b8f4a"/>', cloth: '<path d="M14 39h7l1 11h-3l-1.500-6-1.500 6h-3z" fill="#2f5d9b"/><path d="M27 39h7l1 11h-3l-1.500-6-1.500 6h-3z" fill="#17365f"/>', any: '<path d="M14 42h9v8h-9zM26 40h9v10h-9z" fill="#b6c4bb"/>'};
const shopfront = (name, industry) => { const t = (name + ' ' + (industry || '')).toLowerCase(), k = /organic|bếp|food|f&b|phở|trà|cà phê|coffee|thực phẩm|grocery/.test(t) ? 'food' : /denim|fashion|thời trang|studio|wear/.test(t) ? 'cloth' : 'any';
  const c = {food: '#2e8b57', cloth: '#2f5d9b', any: '#00794a'}[k];
  return `<svg class="shopfront" viewBox="0 0 64 60" aria-hidden="true"><path d="M6 24h52v32H6z" fill="#fbfaf5"/><path d="M11 34h27v18H11z" fill="#dfece6"/>${GOODS[k]}<path d="M43 34h11v22H43z" fill="${c}"/><circle cx="46" cy="46" r="1.200" fill="#fff"/>${[0, 1, 2, 3, 4, 5].map(i => `<path d="M${4 + i * 9.33} 8h9.330v16a4.660 4.660 0 0 1-9.330 0z" fill="${i % 2 ? '#fff' : c}"/>`).join('')}<path d="M4 6h56v4H4z" fill="${c}"/><path d="M2 56h60v2H2z" fill="#c9d3cc"/></svg>`; };

// Dấu TrueNet: nhiều dòng tiền nhập về một điểm
const logo = '<svg class="logo" viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="9" fill="#12211a"/><path d="M6 9c9 0 7 7 15 7M6 16h15M6 23c9 0 7-7 15-7" fill="none" stroke="#5fe0a0" stroke-width="2.600" stroke-linecap="round"/><circle cx="24" cy="16" r="3.200" fill="#fff"/></svg>';
window.ART = {ic, mk, station, shopfront, logo};
}
