(function () {
'use strict';
/* Trang Bàn Việc bản 60. Mọi thứ trên trang lấy từ /api/state của Bàn Việc trên máy này (khoá tram): sổ hồ sơ của bàn, file của bàn trong ba ngăn
   và kệ đã duyệt do máy chủ gửi. Trang không sửa gì trên Drive; đổi trạng thái là kéo file sang ngăn khác trên Drive.
   Trợ lý ở đây chỉ trả lời bằng phép tính trên dữ liệu đó, không gọi AI và không đọc nội dung file. */
const $ = (s) => document.querySelector(s);
const esc = (s) => String(s == null ? '' : s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const kd = (s) => String(s).toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/đ/g, 'd');
const svg = (d, lop) => '<svg class="i' + (lop ? ' ' + lop : '') + '" viewBox="0 0 24 24">' + d + '</svg>';
const BUT = '<path d="M4 20h4l10-10-4-4L4 16zM13 7l4 4"/>', DONG_HO = '<path d="M7 3h10M7 21h10M8 3c0 5 8 5 8 9s-8 4-8 9M16 3c0 5-8 5-8 9s8 4 8 9"/>', TICH = '<path d="M5 12l5 5 9-10"/>',
  DAU = '<circle cx="12" cy="12" r="8"/><path d="M8.500 12.500l2.500 2.500 4.500-5"/>', CANH = '<path d="M12 4l9 16H3zM12 10v5M12 17.500v.010"/>',
  TAI = '<path d="M6 3h8l4 4v14H6zM14 3v4h4M9 13h6M9 17h4"/>', KHIEN = '<path d="M12 3l7 3v5c0 5-3 8-7 10-4-2-7-5-7-10V6z"/><path d="M9 12l2.200 2.200L15.200 10"/>',
  THU = '<path d="M3 7V5h7l2 2h9v12H3z"/>', HOI = '<path d="M4 5h16v11H10l-5 4v-4H4z"/><path d="M8.500 10.500h.010M12 10.500h.010M15.500 10.500h.010"/>';
const TRAM = { lam: ['Đang làm', '1_DangLam', BUT], cho: ['Chờ duyệt', '2_ChoDuyet', DONG_HO], xong: ['Đã xong', '3_DaXong', TICH] };
const MAU = { cho: '#ffb547', lam: '#5ab4ff', xong: '#8adcff', duyet: '#4be19a', ngoai: '#ffb547', mat: '#8593a3' };
const NHAC = { cho: 'Chờ duyệt quá 3 ngày', ten: 'Chưa đặt tên đúng luật', ngan: 'Nằm ngoài ba ngăn' };

let S = {}, T = {}, H = { ho: [], le: [], ke: [], nhac: [], co_drive: false };
let man = 'nay', ho = '', chon = null, khoaVe = '', nhap = { ten: '', kieu: 'duyet' }, clNc = '';
const gio = () => Date.now() / 1000;
const ngay = (t) => { if (!t) return ''; const d = new Date(t * 1000), h = new Date(); return d.toDateString() === h.toDateString() ? 'hôm nay' : String(d.getDate()).padStart(2, '0') + '/' + String(d.getMonth() + 1).padStart(2, '0'); };
const soNgay = (t) => (t ? Math.floor((gio() - t) / 86400) : 0);
const gioPhut = (t) => { const d = new Date(t * 1000); return String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0'); };
const tenGon = (ten) => String(ten).replace(/\.[0-9a-z]{1,6}$/i, '');
const hs = (ma) => H.ho.find((h) => h.ma === ma);
const tt = (k) => (TRAM[k] ? '<span class="tt ' + k + '">' + svg(TRAM[k][2]) + TRAM[k][0] + '</span>' : '<span class="tt cho">' + svg(CANH) + (k === 'mat' ? 'Không còn trên Drive' : 'Ngoài ba ngăn') + '</span>');
const ttDuyet = '<span class="tt duyet">Đã duyệt</span>';
let hen = 0; function bao(s) { const b = $('#bao'); b.textContent = s; b.classList.add('mo'); clearTimeout(hen); hen = setTimeout(() => b.classList.remove('mo'), 4200); }

/* ---------- nối với Bàn Việc ---------- */
async function gui(than) {
  let j; try { j = await (await fetch('/api/ho-so', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Tram': '1' }, body: JSON.stringify(than) })).json(); }
  catch (e) { bao('Không gọi được Bàn Việc trên máy này. Thử lại sau vài giây.'); return null; }
  if (j.loi) { bao(j.loi); if (j.khoa || j.cap_nhat) location.replace(j.cap_nhat ? '/cu' : '/'); return null; }
  await tai(); return j;
}
async function tai() {
  let s; try { s = await (await fetch('/api/state', { cache: 'no-store' })).json(); } catch (e) { $('#tt-mc').textContent = 'Bàn Việc trên máy này không trả lời'; $('#cham-mc').className = 'cham mat'; return; }
  const t = s.tram || {};
  if ((t.khoa && t.khoa.can) || t.giao_dien !== 'moi') return location.replace('/');      // chưa đăng nhập hay chưa được bật: trang cũ lo
  if (t.ban_moi) return location.replace('/cu');                                         // có bản mới: màn cập nhật nằm ở trang cũ
  S = s; T = t; H = t.ho_so || H;
  const k = JSON.stringify([H, t.tac_nhan, t.noi, t.nguoi_dung, t.ten, s.name, t.may_chu_luc, t.nhan, new Date().toDateString()]);
  if (k === khoaVe) return; khoaVe = k;
  if (man === 'ho' && !hs(ho)) man = 'hs';
  ve();
}
function veKhung() {
  const ten = T.nguoi_dung || T.ten || '', cty = S.name || '', n = (T.noi || {}).tt;
  document.title = 'Bàn Việc' + (cty ? ' · ' + cty : ''); $('#cty').textContent = cty; $('#ban-ten').textContent = 'Bàn ' + (T.ten || '') + ' · bản ' + (T.phien_ban || '');
  $('#nguoi-ten').textContent = ten; $('#nguoi-chu').textContent = (ten[0] || '?').toUpperCase();
  const tl = 'Trợ lý' + (cty ? ' ' + cty.split(/\s+/).slice(0, 2).join(' ') : ''); $('#tl-ten').textContent = tl; $('#tl-nut').textContent = tl;
  $('#cham-mc').className = 'cham' + (n === 'noi' ? ' ok' : n === 'mat' ? ' mat' : ''); $('#tt-mc').textContent = 'Máy chủ: ' + (n === 'noi' ? 'đang nối' : n === 'mat' ? 'mất kết nối' : 'không rõ');
  $('#cham-dr').className = 'cham' + (H.co_drive ? ' ok' : ''); $('#tt-dr').textContent = H.co_drive ? 'Drive: máy chủ đã gửi' : 'Drive: chưa có dữ liệu';
  $('#tt-luc').textContent = T.may_chu_luc ? 'Máy chủ ghi lúc ' + gioPhut(T.may_chu_luc) + ' ' + ngay(T.may_chu_luc) : '';
  const c = $('#chuong'); c.hidden = !H.nhac.length; c.setAttribute('aria-label', H.nhac.length + ' việc cần xử lý');
}

/* ---------- chuyển màn ---------- */
function mo(m, id) {
  man = m; if (id) { ho = id; chon = null; }
  document.querySelectorAll('.man').forEach((s) => s.classList.toggle('mo', s.id === 'm-' + m));
  document.querySelectorAll('#ben [data-man]').forEach((b) => (b.dataset.man === m || (m === 'ho' && b.dataset.man === 'hs')) ? b.setAttribute('aria-current', 'page') : b.removeAttribute('aria-current'));
  const sau = m === 'hs' || m === 'dau' || m === 'kho'; document.body.classList.toggle('sau', sau);
  clearTimeout(henDung); window.tamDung3d = false; if (sau) henDung = setTimeout(() => { window.tamDung3d = true; }, 900);   // nền mờ hẳn rồi thì dừng vẽ cho nhẹ máy
  if (m === 'nay') moTroLy(true, false); else if (!document.body.classList.contains('cl-rong')) moTroLy(false);
  ve(); nguCanh(true);
}
let henDung = 0;
function ve() { veKhung(); veNay(); veDs(); if (man === 'ho') veHo(); if (man === 'dau') veDau(); if (man === 'kho') veKho(); nguCanh(true); }

/* ---------- trạng thái một file ---------- */
function ttTep(t) {                                           // [lớp màu, câu ghi, biểu tượng]
  if (t.o === 'cho') { const n = soNgay(t.tu); return ['cho', 'chờ duyệt' + (n > 0 ? ' ' + n + ' ngày' : ''), DONG_HO]; }
  if (t.o === 'lam') return ['lam', 'đang làm', BUT];
  if (t.o === 'xong') return ['xong', 'đã xong', TICH];
  return t.o === 'mat' ? ['mat', 'không còn trên Drive', CANH] : ['ngoai', 'nằm ngoài ba ngăn', CANH];
}
const tepChinh = (h) => h.tep.find((t) => t.o === 'cho') || h.tep.find((t) => t.o === 'lam') || h.tep[0];
function cauChinh(h) {
  const t = tepChinh(h); if (!t) return h.duyet.length ? h.duyet.length + ' bản đã duyệt, chưa gắn file nào của bạn' : 'Chưa gắn file nào';
  return tenGon(t.ten) + ' ' + ttTep(t)[1];
}

/* ---------- bìa nổi dùng chung cho Hôm nay và màn của từng hồ sơ ----------
   Thẻ bên trái là bản trong kệ đã duyệt mà người dùng đã gắn: chỉ ghi ngày, không ghi "hiệu lực".
   Hồ sơ việc thường không có thẻ bên trái và không có dãy trạng thái. */
function veHolo(h, trong) {                                   // trong = đang ở màn của hồ sơ này: bấm thẻ là chọn, không chuyển màn
  const coDuyet = h.kieu === 'duyet', dsD = coDuyet ? h.duyet.slice(0, 2) : [], t0 = tepChinh(h), khac = h.tep.filter((t) => t !== t0), s0 = t0 ? ttTep(t0) : null;
  const la = (loai, x) => !!chon && chon.loai === loai && chon.id === x.ma;
  const bam = (loai, x) => (trong ? 'data-' + loai + '="' + x.ma + '" aria-pressed="' + la(loai, x) + '"' : 'data-ho="' + h.ma + '" data-chon-' + loai + '="' + x.ma + '"');
  const tieu = trong && chon ? (chon.loai === 'duyet' ? h.duyet : h.tep).find((x) => x.ma === chon.id) || t0 : t0;
  const dem = (x) => h.tep.filter((t) => t.o === x).length, X = [190, 330, 470, 610];
  const ga = [['lam', TRAM.lam[0], BUT, dem('lam')], ['cho', TRAM.cho[0], DONG_HO, dem('cho')], ['xong', TRAM.xong[0], TICH, dem('xong')], ['duyet', 'Đã duyệt', KHIEN, h.duyet.length]];
  const toi = (k) => { const x = k === 'duyet' ? h.duyet[0] : h.tep.find((t) => t.o === k); return x ? bam(k === 'duyet' ? 'duyet' : 'tep', x).replace(/ aria-pressed="\w+"/, '') : (trong ? 'disabled' : 'data-ho="' + h.ma + '"'); };
  const day = (a) => '<path d="' + a + '" fill="none" stroke="rgba(235,244,255,.8)" stroke-width="1.2"/>', cham = (x, y, r, m) => '<circle cx="' + x + '" cy="' + y + '" r="' + r + '" fill="' + (m || '#fff') + '"/>';
  let r0 = '';
  if (!trong) r0 = '<button class="the lq" data-ho="' + h.ma + '">' + svg(THU) + '<span><b>Tài liệu trong hồ sơ</b>(' + h.tep.length + ' file của tôi)</span></button>';
  else if (khac.length > 1) r0 = '<button class="the lq" ' + bam('tep', khac[0]) + '>' + svg(THU) + '<span><b>' + khac.length + ' file khác của tôi</b>(xem danh sách bên phải)</span></button>';
  else if (khac.length) r0 = '<button class="the lq" ' + bam('tep', khac[0]) + '>' + svg(TAI) + '<span><b>' + esc(tenGon(khac[0].ten)) + '</b>(' + ttTep(khac[0])[1] + ')</span></button>';
  return '<div class="holo">' +
    '<svg class="net" viewBox="0 0 800 380" aria-hidden="true"><ellipse cx="392" cy="336" rx="420" ry="50" fill="url(#g-bong)"/><path d="M34,296 V324 A358,46 0 0 0 750,324 V296 Z" fill="url(#g-than)"/><path d="M34,324 A358,46 0 0 0 750,324" fill="none" stroke="rgba(160,190,225,.16)"/>' +
    '<ellipse cx="392" cy="296" rx="358" ry="46" fill="url(#g-mat)" stroke="rgba(205,225,248,.3)" stroke-width="1.2"/><ellipse cx="392" cy="294" rx="250" ry="30" fill="none" stroke="rgba(150,205,255,.16)"/></svg>' +
    '<span class="quang"></span>' +
    '<span class="bia-o"><button class="bia" ' + (trong ? (t0 ? 'data-tep="' + t0.ma + '"' : 'disabled') : 'data-ho="' + h.ma + '"') + ' aria-label="Hồ sơ ' + h.ma + ', ' + esc(h.ten) + '"><span class="mo"></span>' +
    '<svg class="vb" viewBox="0 0 240 250" aria-hidden="true"><path d="M22,0 H196 L240,44 V228 A22,22 0 0 1 218,250 H22 A22,22 0 0 1 0,228 V22 A22,22 0 0 1 22,0 Z" fill="url(#g-sang)" stroke="url(#g-vien)" stroke-width="1.8"/><path d="M196,0 L240,44 H208 A12,12 0 0 1 196,32 Z" fill="rgba(236,245,255,.6)" stroke="rgba(255,255,255,.9)" stroke-width="1.2" stroke-linejoin="round"/></svg>' +
    '<span class="chu">' + svg(TAI) + '<b>' + esc(h.ten) + '</b><i>' + esc(tieu ? tieu.ten : h.ma) + '</i></span></button></span>' +
    dsD.map((x, i) => '<button class="the t' + i + '" ' + bam('duyet', x) + '><b>' + esc(ngay(x.tu) === 'hôm nay' ? 'Hôm nay' : ngay(x.tu)) + '</b><span>' + (i ? 'Bản duyệt trước' : 'Bản duyệt gần nhất') + '</span><i class="huy">' + svg(TICH) + '</i></button>').join('') + r0 +
    (t0 ? '<button class="the pl chu-dai ' + s0[0] + '" ' + bam('tep', t0) + '><span class="h1">' + svg(TAI) + '<b>' + esc(tenGon(t0.ten)) + '</b></span><span>(' + s0[1] + ')</span><i class="huy">' + svg(s0[2]) + '</i></button>'
      : '<span class="the pl chu-dai mat"><span>Chưa gắn file nào của bạn</span></span>') +
    '<svg class="net" viewBox="0 0 800 380" aria-hidden="true">' + (dsD[0] ? day('M224,71 C252,71 252,104 286,106') + cham(224, 71, 4) : '') + (dsD[1] ? day('M160,197 C204,192 214,152 272,152') + cham(160, 197, 4) : '') +
    (r0 ? day('M498,84 C530,84 526,42 556,42') + cham(556, 42, 3.5) : '') + day('M504,150 C546,150 552,176 590,176') + cham(590, 176, 4.5, MAU[s0 ? s0[0] : 'mat']) + '</svg>' +
    (coDuyet ? ga.map((g, i) => '<button class="ga ' + g[0] + (g[3] ? ' co' : ' khong') + '" style="left:' + X[i] + 'px" ' + toi(g[0]) + '><span class="vong">' + svg(g[2]) + '</span><b>' + g[1] + '</b><small>(' + g[3] + ')</small></button>' +
      (i < 3 ? '<span class="mui" style="left:' + (X[i] + 70) + 'px">' + svg('<path d="M6 7l5 5-5 5M13 7l5 5-5 5"/>') + '</span>' : '')).join('') : '<span class="ghi-buc">Việc thường, không có quy trình duyệt</span>') + '</div>';
}
/* đặt bìa nổi vào khoảng trống giữa thanh bên, tấm bên phải, tiêu đề và dải dưới; co theo cỡ cửa sổ */
function datHolo() {
  const goc = $('#m-' + man); if (!goc) return; const el = goc.querySelector('.holo'), dd = goc.querySelector('.dau-de'); if (!el || !dd) return;
  const cl = $('#claude'), ct = goc.querySelector('.ct'), dai = goc.querySelector('.dai,.goi-gan'), trai = 278;
  const phai = !cl.classList.contains('an') ? (cl.classList.contains('rong') ? innerWidth - Math.min(614, innerWidth * 0.44 + 14) - 12 : innerWidth - cl.offsetWidth - 22) : ct ? innerWidth - ct.offsetWidth - 26 : innerWidth - 20;
  const tren = dd.getBoundingClientRect().bottom + 4, duoi = (dai || $('#thanh .khung')).getBoundingClientRect().top - (dai ? 8 : 16), s = Math.max(0.5, Math.min((phai - trai) / 800, (duoi - tren) / 380, 1.08));
  el.style.transform = 'translate(' + Math.round((trai + phai) / 2 - 400 * s) + 'px,' + Math.round(Math.max(tren, (tren + duoi) / 2 - 190 * s)) + 'px) scale(' + s.toFixed(3) + ')';
}
addEventListener('resize', datHolo);

/* ---------- 1. Hôm nay ---------- */
function tenTheoMa(ma) { for (const h of H.ho) for (const t of h.tep) if (t.ma === ma) return t.ten; const x = H.le.find((t) => t.ma === ma); return x ? x.ten : ''; }
function veNay() {
  const h = H.ho[0], ten = T.nguoi_dung || T.ten || '', d = new Date(), thu = ['Chủ Nhật', 'Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy'][d.getDay()];
  const phu = [];
  H.nhac.slice(0, 2).forEach((n) => phu.push([TAI, tenTheoMa(n.ma) || 'Một file trên Drive', NHAC[n.loai] || '', 'Sửa', 'data-lenh="mo-drive" data-tep="' + esc(n.ma) + '" title="' + esc(n.cau || '') + '"']));
  const tn = (T.tac_nhan || [])[0]; if (tn) phu.push(['<path d="M5 20V10M10 20V4M15 20v-8M20 20V8"/>', 'Trợ lý ' + tn.ten, tn.viec || 'Đang chờ việc', 'Xem', 'data-cu="1"']);
  if (H.ke[0]) phu.push([DAU, H.ke[0].ten, 'Vào kệ đã duyệt ' + ngay(H.ke[0].tu), 'Lấy về', 'data-lenh="lay" data-tep="' + esc(H.ke[0].ma) + '"']);
  $('#m-nay').innerHTML = '<div class="dau-de"><p class="chao">Chào ' + esc(ten) + ',</p><h1 class="cau-hoi">' + (h ? 'Tiếp tục công việc của bạn?' : 'Hôm nay bạn làm gì?') + '</h1>' +
    '<span class="vien-tin">' + svg('<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M4 10h16M9 3v4M15 3v4"/>') + thu + ', ' + d.toLocaleDateString('vi-VN') + '</span><span class="vien-tin">' + svg('<circle cx="12" cy="12" r="4"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2"/>') + (H.nhac.length ? H.nhac.length + ' việc cần xử lý' : 'Không có gì cần xử lý') + '</span></div>' +
    (h ? veHolo(h, false) : '<div class="trong kinh"><h2>' + (H.co_drive ? 'Chưa có hồ sơ nào' : 'Máy chủ chưa gửi dữ liệu Drive cho bàn này') + '</h2><p>' +
      (!H.co_drive ? '' : H.le.length ? 'Bạn có ' + H.le.length + ' file trên Drive chưa vào hồ sơ nào. Mở một hồ sơ rồi gắn file vào: Bàn Việc không tự gộp file theo tên.' : 'Máy chủ chưa thấy file nào trong thư mục của bạn trên Drive công ty. Xem mục Để file ở đâu, rồi mở hồ sơ khi đã có file.')
      + (H.co_drive ? ''
        : 'Phần này hiện lên sau lượt lấy Drive kế tiếp của máy chủ (15 phút một lần trong giờ làm). Nếu để lâu vẫn vậy, báo người điều hành.') + '</p>' +
      '<button class="nut chinh" data-man="hs">Mở hồ sơ mới</button> <button class="nut" data-man="dau">Để file ở đâu</button></div>') +
    '<div class="dai kinh"><div class="chinh2"><span class="bieu">' + svg(THU) + '</span><span class="nd"><b>' + esc(h ? h.ten : 'Chưa có hồ sơ') + '</b><span>' + esc(h ? cauChinh(h) : 'Mở hồ sơ đầu tiên để bắt đầu') + '</span></span>' +
    (h ? '<button class="nut chinh" data-ho="' + h.ma + '">Làm tiếp' + svg('<path d="M5 12h14M13 6l6 6-6 6"/>') + '</button>' : '<button class="nut chinh" data-man="hs">Mở hồ sơ mới</button>') + '</div>' +
    (phu.length ? phu.slice(0, 3).map((x) => '<div class="phu">' + svg(x[0]) + '<span class="nd"><b>' + esc(x[1]) + '</b><span>' + esc(x[2]) + '</span></span><button class="nut nho" ' + x[4] + '>' + x[3] + '</button></div>').join('') : '<div class="phu rong">Không có lời nhắc nào từ máy chủ.</div>') + '</div>';
  datHolo();
}

/* ---------- danh sách hồ sơ và mở hồ sơ mới ---------- */
function veDs() {
  if (document.activeElement && document.activeElement.id === 'hs-ten') return;          // đang gõ tên hồ sơ mới thì không vẽ lại
  $('#m-hs').innerHTML = '<div class="tam kinh"><h1 class="ten-hs">Hồ sơ của tôi</h1><p class="muted" style="margin-top:8px;max-width:46em">Mỗi hồ sơ có mã riêng và do bạn mở. Bàn Việc không tự gộp file theo tên đối tác: file chỉ vào hồ sơ khi bạn gắn.</p>' +
    (H.ho.length ? '<ul class="ds-hs">' + H.ho.map((h) => '<li><button data-ho="' + h.ma + '"><span class="ma" style="text-align:center">' + h.ma + '</span><b>' + esc(h.ten) + '</b><span class="muted">' + (h.kieu === 'duyet' ? 'Tài liệu có duyệt' : 'Việc thường') + '</span><span class="muted">' + h.tep.length + ' file' + (h.kieu === 'duyet' ? ', ' + h.duyet.length + ' bản đã duyệt' : '') + '</span></button></li>').join('') + '</ul>' : '<p style="margin-top:20px">Chưa có hồ sơ nào.</p>') +
    '<form id="hs-moi" class="bang" style="max-width:560px" autocomplete="off"><h2 style="font-size:18px;font-weight:600">Mở hồ sơ mới</h2><label for="hs-ten" class="muted" style="display:block;margin-top:12px">Tên hồ sơ</label><input class="o-nhap" id="hs-ten" maxlength="120" placeholder="Ví dụ: Hợp đồng khách A" value="' + esc(nhap.ten) + '">' +
    '<div class="chon-kieu">' + [['duyet', 'Tài liệu có duyệt', 'File đi qua ba ngăn Đang làm, Chờ duyệt, Đã xong; bản đã duyệt nằm ở kệ riêng.'], ['viec', 'Việc thường', 'Chỉ có file và việc cần làm, không có quy trình duyệt.']].map((k) => '<label><input type="radio" name="kieu" value="' + k[0] + '"' + (nhap.kieu === k[0] ? ' checked' : '') + '><span><b>' + k[1] + '</b><small>' + k[2] + '</small></span></label>').join('') + '</div>' +
    '<button class="nut chinh" type="submit">Mở hồ sơ</button></form></div>';
}
function veDau() {
  $('#m-dau').innerHTML = '<div class="tam kinh"><h1 class="ten-hs">Để file ở đâu</h1><p class="muted" style="margin-top:8px;max-width:48em">Bạn làm việc trên Google Drive của công ty. Máy chủ lấy về 15 phút một lần và chỉ đọc: nó không di chuyển, đổi tên hay xoá file của bạn.</p>' +
    '<div class="cay"><b>01_LamViec_NhanSu</b> / <b>' + esc(T.ten || 'tên bàn của bạn') + '</b>\n   1_DangLam    <i>đang soạn, còn sửa</i>\n   2_ChoDuyet   <i>đã xong phần mình, chờ người duyệt xem</i>\n   3_DaXong     <i>việc của bạn đã xong. Chưa phải đã duyệt</i>\n\n<b>02_BaoCao_DaDuyet</b>   <i>kệ đã duyệt, cả công ty cùng xem</i>\n   HopDong   BaoGia   HoaDon   BaoCao   Khac</div>' +
    '<h2 style="font-size:17px;font-weight:600;margin-top:20px">Ba điều cần nhớ</h2><ol style="margin:8px 0 0 20px;line-height:1.9;max-width:50em"><li>Đổi trạng thái là kéo file sang ngăn khác trên Drive. Bàn Việc tự cập nhật sau lượt lấy kế tiếp.</li>' +
    '<li>Tên file theo luật <b>Loai_DoiTac_Ngay</b>, ví dụ <code>HD_KhachA_2026-11-20.docx</code>. Thêm phần ở giữa cũng được: <code>HD_KhachA_PL01_2026-11-20.docx</code>.</li>' +
    '<li>Chỉ file trong <b>02_BaoCao_DaDuyet</b> mới là bản đã duyệt, do người duyệt tạo bản sao vào. Bàn Việc chỉ ghi ngày duyệt, không kết luận bản nào đang có hiệu lực.</li></ol></div>';
}

/* ---------- tìm trong kho công ty: cùng đường xin tài liệu của giao diện cũ (/api/xin, /api/tra, /api/mo) ----------
   Máy chủ tìm theo quyền của bàn, trả về một file, một danh sách để chọn, hay lời từ chối. File lấy về nằm trong thư mục Tài liệu nhận. */
let kho = { q: '', ma: '', het: 0, lop: '', loi: '', ds: [] }, henKho = 0;
const post = async (u, b) => { try { return await (await fetch(u, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Tram': '1' }, body: JSON.stringify(b) })).json(); } catch (e) { return { loi: 'Không gọi được Bàn Việc trên máy này. Thử lại sau vài giây.' }; } };
async function khoGui(b) {
  kho.ds = []; kho.lop = ''; kho.loi = 'Đã gửi về máy chủ, đang chờ trả lời. Thường mất 10 đến 30 giây; gõ khác tên file thì máy chủ phải đoán theo ý, có thể tới 2 phút.'; kho.ma = 'dang'; veKho();
  const j = await post('/api/xin', b); if (j.loi || !j.ma) { kho.ma = ''; kho.lop = 'xau'; kho.loi = j.loi || 'Không gửi được phiếu xin.'; return veKho(); }
  kho.ma = j.ma; kho.het = Date.now() + 180000; clearInterval(henKho); henKho = setInterval(khoXem, 2000);
}
async function khoXem() {
  if (!kho.ma || kho.ma === 'dang') return; let j = {}; try { j = await (await fetch('/api/tra?ma=' + encodeURIComponent(kho.ma), { cache: 'no-store' })).json(); } catch (e) { /* vòng sau thử lại */ }
  if (!j.tt) { if (Date.now() > kho.het) { kho.ma = ''; clearInterval(henKho); kho.lop = 'xau'; kho.loi = 'Máy chủ chưa trả lời. Phiếu vẫn nằm trong hộp thư và sẽ được trả lời khi máy này nối lại với máy chủ.'; veKho(); } return; }
  kho.ma = ''; clearInterval(henKho); kho.ds = [];
  if (j.tt === 'da-giao') { const ten = String(j.file || '').split('/').pop(); kho.lop = 'tot'; kho.loi = 'Đã lấy về: ' + ten; kho.vua = ten; khoaVe = ''; tai(); }
  else if (j.tt === 'chon') { kho.ds = (j.ds || []).filter((x) => x && typeof x === 'object'); kho.lop = ''; kho.loi = j.loi || 'Có ' + kho.ds.length + ' tài liệu khớp. Bấm Lấy ở tài liệu bạn cần.'; }
  else { kho.lop = j.tt === 'cho-duyet' ? '' : 'xau'; kho.loi = j.loi || 'Máy chủ chưa trả lời được.'; }
  veKho();
}
function veKho() {
  if (!$('#kho-f')) $('#m-kho').innerHTML = '<div class="tam kinh"><h1 class="ten-hs">Tìm trong kho công ty</h1><p class="muted" style="margin-top:8px;max-width:48em">Máy chủ tìm trong những tài liệu bàn của bạn được xem. Gõ tên khách, số hợp đồng, tên file, hoặc dán link Google Drive.</p>' +
    '<form id="kho-f" autocomplete="off"><input class="o-nhap" id="kho-o" maxlength="300" placeholder="Ví dụ: hợp đồng khách A tháng 11" aria-label="Tài liệu cần tìm trong kho công ty"><button class="nut chinh" type="submit" id="kho-nut">Tìm</button></form>' +
    '<p id="kho-tt" role="status"></p><div class="kho-ds" id="kho-ds"></div><div class="kho-ds" id="kho-nhan"></div></div>';
  const o = $('#kho-o'); if (document.activeElement !== o) o.value = kho.q; $('#kho-nut').disabled = !!kho.ma;
  const tt = $('#kho-tt'); tt.className = kho.lop; tt.textContent = kho.loi;
  if (kho.vua && !kho.ds.length) tt.insertAdjacentHTML('beforeend', ' <button type="button" class="nut nho" data-mo-tep="' + esc(kho.vua) + '">Mở file</button>');
  $('#kho-ds').innerHTML = kho.ds.map((x) => '<div class="dong"><span class="nd"><b>' + esc(x.ten) + '</b><small>' + (x.loai ? esc(x.loai) + ', ' : '') + esc(x.thu_muc || '') + (x.ngay ? ', ' + esc(x.ngay) : '') + (x.kb ? ', ' + Number(x.kb) + ' KB' : '') + (x.quyen === 'duyet' ? ', cần người điều hành duyệt' : '') + '</small></span><button class="nut nho chinh" type="button" data-kho-chon="' + Number(x.id) + '"' + (kho.ma ? ' disabled' : '') + '>Lấy</button></div>').join('');
  const nhan = T.nhan || [];
  $('#kho-nhan').innerHTML = '<h2>Tài liệu đã lấy (' + (T.so_nhan || nhan.length) + ')</h2>' + (nhan.length ? nhan.map((x) => '<div class="dong"><span class="nd"><b>' + esc(x.ten) + '</b><small>' + (x.muc ? 'Thư mục' : Number(x.kb) + ' KB') + ', ' + ngay(x.luc) + ' ' + gioPhut(x.luc) + '</small></span><button class="nut nho" type="button" data-mo-tep="' + esc(x.ten) + '">Mở</button></div>').join('') : '<p class="muted" style="padding:10px 0">Chưa lấy tài liệu nào về máy này.</p>') +
    '<p style="margin-top:14px"><button class="nut nho" type="button" data-mo-tep="">Mở thư mục Tài liệu nhận</button></p>';
}
function timKho(q) { kho.q = q; kho.vua = ''; mo('kho'); $('#kho-o').value = q; if (q.length >= 2) khoGui({ hoi: q }); else $('#kho-o').focus(); }

/* ---------- 2. màn của một hồ sơ ---------- */
function veHo() {
  const h = hs(ho); if (!h) return; const cu = $('#m-ho .ct'), cuon = cu ? cu.scrollTop : 0, moGan = cu && cu.querySelector('details') ? cu.querySelector('details').open : false;
  if (!chon || !(chon.loai === 'duyet' ? h.duyet : h.tep).some((x) => x.ma === chon.id)) { const t = tepChinh(h); chon = t ? { loai: 'tep', id: t.ma } : h.duyet[0] ? { loai: 'duyet', id: h.duyet[0].ma } : null; }
  const con = H.le.concat(h.kieu === 'duyet' ? H.ke.map((x) => Object.assign({ o: 'ke' }, x)) : []);
  const g = h.goi;
  $('#m-ho').innerHTML = '<div class="dau-de"><p><button class="lien" data-man="nay">Hôm nay</button> <span class="muted">/</span> <button class="lien" data-man="hs">Hồ sơ</button></p>' +
    '<div class="dau-ho"><span class="ma">' + h.ma + '</span><h1 class="ten-hs">' + esc(h.ten) + '</h1></div>' +
    '<span class="vien-tin">' + (h.kieu === 'duyet' ? 'Tài liệu có duyệt' : 'Việc thường') + '</span><button class="vien-tin" data-hoi="vuong">' + svg(HOI) + 'Hồ sơ này đang vướng ở đâu?</button></div>' +
    veHolo(h, true) +
    '<aside class="ct kinh" aria-label="Chi tiết hồ sơ"><div class="chi-tiet">' + chiTiet(h) + '</div>' +
    '<h2>Tất cả trong hồ sơ</h2>' + (h.tep.length + h.duyet.length ? '' : '<p class="muted" style="padding:10px 0">Hồ sơ chưa có file nào. Gắn file ở mục ngay dưới.</p>') +
    h.tep.map((t) => '<button class="dong" data-tep="' + t.ma + '" aria-pressed="' + (chon && chon.loai === 'tep' && chon.id === t.ma) + '"><span class="nd"><b>' + esc(tenGon(t.ten)) + '</b><small>' + esc(t.ten) + '</small></span>' + tt(t.o) + '</button>').join('') +
    h.duyet.map((d) => '<button class="dong" data-duyet="' + d.ma + '" aria-pressed="' + (chon && chon.loai === 'duyet' && chon.id === d.ma) + '"><span class="nd"><b>Bản trong kệ từ ' + ngay(d.tu) + '</b><small>' + esc(d.ten) + '</small></span>' + ttDuyet + '</button>').join('') +
    '<details' + (moGan ? ' open' : '') + ' style="margin-top:18px"><summary style="cursor:pointer;font-weight:600;font-size:16px">Gắn thêm file (' + con.length + ' file chưa vào hồ sơ nào)</summary>' +
    (con.length ? con.slice(0, 60).map((t) => '<div class="dong"><span class="nd"><b>' + esc(tenGon(t.ten)) + '</b><small>' + (t.o === 'ke' ? 'Kệ đã duyệt' + (t.nhom ? ', ' + esc(t.nhom) : '') : TRAM[t.o] ? 'Ngăn ' + TRAM[t.o][1] : 'Ngoài ba ngăn') + ', từ ' + ngay(t.tu) + '</small></span><button class="nut nho" data-lenh="gan" data-tep="' + esc(t.ma) + '">Gắn</button></div>').join('') : '<p class="muted" style="padding:10px 0">Không còn file nào chưa gắn.</p>') + '</details>' +
    '<div class="doi"><h2>Dòng đời hồ sơ</h2><ol>' + h.doi.map((d) => '<li><b>' + ngay(d[0]) + '</b><span>' + esc(d[1]) + '</span></li>').join('') + '</ol></div></aside>' +
    (g ? '<div class="goi-gan kinh"><span class="nd"><b>' + esc(g.ten) + '</b> ' + (g.o === 'ke' ? 'trong kệ đã duyệt' : TRAM[g.o] ? 'trong ngăn ' + TRAM[g.o][1] : 'trên Drive của bạn') + ' có tên gần giống.<br><span class="muted">Bàn Việc chỉ gợi ý, không tự gắn. File này có thuộc hồ sơ ' + h.ma + ' không?</span></span><button class="nut nho" data-lenh="gan" data-tep="' + esc(g.ma) + '">Gắn vào hồ sơ</button><button class="nut nho" data-lenh="bo-goi" data-tep="' + esc(g.ma) + '">Không phải</button></div>' : '');
  $('#m-ho .ct').scrollTop = cuon; datHolo();
}
function chiTiet(h) {
  if (!chon) return '<h2>Hồ sơ trống</h2><p class="ghi">Gắn file của bạn, hay một bản trong kệ đã duyệt, ở mục “Gắn thêm file” bên dưới.</p>';
  if (chon.loai === 'duyet') { const d = h.duyet.find((x) => x.ma === chon.id);
    return '<h2>Bản đã duyệt</h2><p class="ten">' + esc(d.ten) + '</p><p>' + ttDuyet + ' <span class="muted">có trong kệ đã duyệt' + (d.nhom ? ' (' + esc(d.nhom) + ')' : '') + ' từ ' + ngay(d.tu) + '</span></p><div class="hang"><button class="nut chinh" data-lenh="lay" data-tep="' + esc(d.ma) + '">Lấy về máy</button><button class="nut" data-lenh="mo-drive" data-tep="' + esc(d.ma) + '">Mở trên Drive</button><button class="nut" data-lenh="go" data-tep="' + esc(d.ma) + '">Gỡ khỏi hồ sơ</button></div>' +
      '<p class="ghi">Bàn Việc chỉ ghi nhận ngày bản này vào kệ. Nó không kết luận bản nào đang có hiệu lực; cần chắc thì hỏi người duyệt.</p>'; }
  const t = h.tep.find((x) => x.ma === chon.id), n = soNgay(t.tu);
  return '<h2>File của tôi</h2><p class="ten">' + esc(t.ten) + '</p><p>' + tt(t.o) + ' <span class="muted">' + (TRAM[t.o] ? 'trong ngăn ' + TRAM[t.o][1] + ' từ ' + ngay(t.tu) + (t.o === 'cho' && n > 0 ? ', đã ' + n + ' ngày' : '') : t.o === 'mat' ? 'lượt lấy Drive gần nhất không thấy file này' : 'kéo vào một trong ba ngăn trên Drive') + '</span></p>' +
    '<div class="hang">' + (t.o === 'mat' ? '' : '<button class="nut chinh" data-lenh="mo-drive" data-tep="' + esc(t.ma) + '">Mở trên Drive</button>') + (t.o === 'cho' ? '<button class="nut" data-hoi="nhac">Soạn tin nhắc người duyệt</button>' : '') + '<button class="nut" data-lenh="go" data-tep="' + esc(t.ma) + '">Gỡ khỏi hồ sơ</button></div>' +
    '<p class="ghi">Muốn đổi trạng thái thì kéo file sang ngăn khác trên Drive. Máy chủ chỉ đọc Drive, và Bàn Việc tự cập nhật sau lượt lấy kế tiếp (15 phút một lần).' + (t.o === 'xong' && h.kieu === 'duyet' ? ' Đã xong là việc của bạn đã xong, chưa phải đã duyệt.' : '') + '</p>';
}

/* ---------- 3. trợ lý theo ngữ cảnh: chỉ tính trên dữ liệu của bàn ---------- */
const hsNc = () => (man === 'ho' ? hs(ho) : H.ho[0]);
function tenNc() { const h = hsNc(); return man === 'hs' || man === 'dau' || man === 'kho' || !h ? 'Đang xem: các hồ sơ của bạn' : 'Đang xem: ' + h.ma + ' ' + h.ten; }
const moiTep = () => H.ho.reduce((a, h) => a.concat(h.tep.map((t) => Object.assign({ hs: h.ma }, t))), []).concat(H.le);
const GOI = {
  ho: [['vuong', 'Hồ sơ này đang vướng ở đâu?', CANH], ['hl', 'Bản nào đang có hiệu lực?', '<path d="M12 4v16M5 8h14M5 8l-2.500 6a3 3 0 005 0zM19 8l-2.500 6a3 3 0 005 0zM8 20h8"/>'], ['nhac', 'Soạn tin nhắc người duyệt', HOI], ['tom', 'Tóm tắt hồ sơ này', TAI]],
  viec: [['vuong', 'Hồ sơ này đang vướng ở đâu?', CANH], ['tom', 'Tóm tắt hồ sơ này', TAI]],
  ds: [['truoc', 'Hôm nay tôi nên làm gì trước?', TICH], ['lau', 'File nào chờ duyệt lâu nhất?', DONG_HO]],
};
const nutHs = (ma) => '<div class="hang"><button class="nut nho chinh" data-ho="' + ma + '">Mở ' + ma + '</button></div>';
const TRA = {
  truoc: () => { const n = H.nhac[0]; if (n) return esc(n.cau || NHAC[n.loai] || '') + '<div class="hang"><button class="nut nho chinh" data-lenh="mo-drive" data-tep="' + esc(n.ma) + '">Mở file trên Drive</button></div>';
    const c = moiTep().filter((t) => t.o === 'cho').sort((a, b) => a.tu - b.tu)[0]; return c ? 'Không có lời nhắc nào từ máy chủ. File chờ duyệt lâu nhất là <b>' + esc(c.ten) + '</b>, từ ' + ngay(c.tu) + '.' + (c.hs ? nutHs(c.hs) : '') : 'Không có lời nhắc nào và không có file nào đang chờ duyệt.'; },
  lau: () => { const c = moiTep().filter((t) => t.o === 'cho').sort((a, b) => a.tu - b.tu)[0]; return c ? '<b>' + esc(c.ten) + '</b>, vào ngăn 2_ChoDuyet ' + ngay(c.tu) + (soNgay(c.tu) > 0 ? ', đã ' + soNgay(c.tu) + ' ngày' : '') + '.' + (c.hs ? nutHs(c.hs) : ' File này chưa vào hồ sơ nào.') : 'Bạn không có file nào trong ngăn 2_ChoDuyet.'; },
  vuong: () => { const h = hsNc(); if (!h) return 'Bạn chưa có hồ sơ nào.'; const c = h.tep.filter((t) => t.o === 'cho').sort((a, b) => a.tu - b.tu)[0], l = h.tep.filter((t) => t.o === 'lam'), x = h.tep.filter((t) => t.o === '' || t.o === 'mat');
    if (x.length) return '<b>' + esc(x[0].ten) + '</b> ' + (x[0].o === 'mat' ? 'không còn thấy trên Drive.' : 'đang nằm ngoài ba ngăn. Kéo nó vào 1_DangLam, 2_ChoDuyet hay 3_DaXong.');
    if (c) return '<b>' + esc(c.ten) + '</b> ở ngăn 2_ChoDuyet từ ' + ngay(c.tu) + (soNgay(c.tu) > 0 ? ', đã ' + soNgay(c.tu) + ' ngày' : '') + '. Bước kế là chờ, hoặc nhắc người duyệt.<div class="hang"><button class="nut nho chinh" data-hoi="nhac">Soạn tin nhắc người duyệt</button></div>';
    if (l.length) return l.length + ' file còn ở ngăn 1_DangLam, chưa đưa sang Chờ duyệt: ' + l.slice(0, 3).map((t) => esc(t.ten)).join(', ') + '.';
    if (!h.tep.length) return 'Hồ sơ chưa có file nào của bạn. Gắn file ở mục “Gắn thêm file”.';
    return h.kieu === 'duyet' ? (h.duyet.length ? 'Các file của bạn đều đã xong, và hồ sơ đã gắn ' + h.duyet.length + ' bản trong kệ đã duyệt.' : 'Các file của bạn đều đã xong, nhưng hồ sơ chưa gắn bản nào trong kệ đã duyệt.') : 'Các file của hồ sơ đều đã xong.'; },
  nhac: () => { const h = hsNc(), c = h && h.tep.filter((t) => t.o === 'cho').sort((a, b) => a.tu - b.tu)[0]; if (!c) return 'Hồ sơ này không có file nào đang ở ngăn 2_ChoDuyet.';
    return 'Tin nhắn soạn sẵn, bạn tự gửi qua Zalo hoặc email:<div class="nhap" id="tin-nhac">Anh/chị xem giúp em ' + esc(tenGon(c.ten)) + ' của hồ sơ ' + esc(h.ten) + ' (' + h.ma + '). File ' + esc(c.ten) + ' em để trong ngăn 2_ChoDuyet từ ngày ' + ngay(c.tu) + '. Em cảm ơn.</div><div class="hang"><button class="nut nho chinh" id="chep">Chép tin nhắn</button></div>'; },
  hl: () => { const h = hsNc(), d = h && h.duyet[0]; return 'Tôi không kết luận được bản nào đang có hiệu lực: Bàn Việc chỉ ghi nhận ngày một bản vào kệ đã duyệt.' + (d ? ' Trong hồ sơ này, bản vào kệ gần nhất là <b>' + esc(d.ten) + '</b> (' + ngay(d.tu) + ').' : ' Hồ sơ này chưa gắn bản nào trong kệ đã duyệt.') + ' Cần chắc thì hỏi người duyệt.'; },
  tom: () => { const h = hsNc(); if (!h) return 'Bạn chưa có hồ sơ nào.'; return 'Hồ sơ ' + h.ma + ' “' + esc(h.ten) + '”: ' + h.tep.length + ' file của bạn' + (h.kieu === 'duyet' ? ', ' + h.duyet.length + ' bản trong kệ đã duyệt' : ', không có quy trình duyệt') + '.' + (h.doi[0] ? ' Sự kiện mới nhất (' + ngay(h.doi[0][0]) + '): ' + esc(h.doi[0][1]) : ''); },
};
function nguCanh(giu) {
  const nc = tenNc(); $('#cl-nc').textContent = nc; if (giu && nc === clNc) return; clNc = nc;
  const h = hsNc(), k = (man === 'ho' || man === 'nay') && h ? (h.kieu === 'duyet' ? 'ho' : 'viec') : 'ds';
  $('#cl-ds').innerHTML = '<h3>Gợi ý cho bạn</h3><div class="goi">' + GOI[k].concat(k === 'ds' ? [] : GOI.ds).map((g) => '<button data-hoi="' + g[0] + '">' + svg(g[2]) + g[1] + svg('<path d="M9 6l6 6-6 6"/>') + '</button>').join('') + '</div>';
}
function moTroLy(b, rong) {
  $('#claude').classList.toggle('an', !b); document.body.classList.toggle('cl-mo', b);
  if (rong !== undefined || !b) { const r = b && !!rong; $('#claude').classList.toggle('rong', r); document.body.classList.toggle('cl-rong', r); $('#cl-rong').setAttribute('aria-pressed', r); }
  if (b) nguCanh(true);
  datHolo(); setTimeout(datHolo, 330);
}
function hoi(ma) {
  moTroLy(true, true); const ds = $('#cl-ds'), cau = (GOI.ho.concat(GOI.ds).find((g) => g[0] === ma) || [0, ''])[1];
  ds.insertAdjacentHTML('beforeend', '<div class="hoi-toi">' + esc(cau) + '</div><div class="tra">' + (TRA[ma] ? TRA[ma]() : '') + '</div>'); ds.scrollTop = ds.scrollHeight;
}

/* ---------- tìm trong hồ sơ và file của tôi ---------- */
function tim() {
  const q = kd($('#o').value).split(/\s+/).filter(Boolean), kq = $('#kq'); if (!q.length) { kq.classList.remove('mo'); return; }
  const ds = [], khop = (s) => q.every((x) => kd(s).includes(x));
  H.ho.forEach((h) => { if (khop(h.ma + ' ' + h.ten)) ds.push('<button type="button" role="option" data-ho="' + h.ma + '"><span class="nd"><b>' + h.ma + '</b> ' + esc(h.ten) + '<small>Hồ sơ</small></span></button>');
    h.duyet.forEach((d) => { if (khop(d.ten + ' ' + h.ten)) ds.push('<button type="button" role="option" data-ho="' + h.ma + '" data-chon-duyet="' + d.ma + '"><span class="nd">' + esc(d.ten) + '<small>' + h.ma + ', kệ đã duyệt từ ' + ngay(d.tu) + '</small></span>' + ttDuyet + '</button>'); });
    h.tep.forEach((t) => { if (khop(t.ten + ' ' + h.ten)) ds.push('<button type="button" role="option" data-ho="' + h.ma + '" data-chon-tep="' + t.ma + '"><span class="nd">' + esc(t.ten) + '<small>' + h.ma + '</small></span>' + tt(t.o) + '</button>'); }); });
  H.le.forEach((t) => { if (khop(t.ten)) ds.push('<button type="button" role="option" data-lenh="mo-drive" data-tep="' + esc(t.ma) + '"><span class="nd">' + esc(t.ten) + '<small>Chưa vào hồ sơ nào. Bấm để mở trên Drive</small></span>' + tt(t.o) + '</button>'); });
  H.ke.forEach((t) => { if (khop(t.ten)) ds.push('<button type="button" role="option" data-lenh="lay" data-tep="' + esc(t.ma) + '"><span class="nd">' + esc(t.ten) + '<small>Kệ đã duyệt, từ ' + ngay(t.tu) + '. Bấm để lấy về máy</small></span>' + ttDuyet + '</button>'); });
  kq.innerHTML = (ds.length ? ds.slice(0, 7).join('') : '<p>Không thấy trong hồ sơ, file của bạn và kệ đã duyệt.</p>') + '<button type="button" role="option" class="kho-dong" data-tim-kho="1"><span class="nd">Tìm “' + esc($('#o').value.trim()) + '” trong kho công ty<small>Máy chủ tìm trong những tài liệu bàn của bạn được xem</small></span></button>';
  const dau = kq.querySelector('button'); if (dau) dau.classList.add('dau-tien'); kq.classList.add('mo');
}
$('#o').addEventListener('input', tim);
$('#thanh').addEventListener('submit', (e) => { e.preventDefault(); if (!$('#o').value.trim()) return $('#o').focus(); tim(); const b = $('#kq button'); if (b) b.click(); });

/* ---------- bấm ---------- */
async function lenh(b) {
  const l = b.dataset.lenh, tep = b.dataset.tep;
  if (l === 'mo-drive') { const j = await gui({ lenh: l, tep }); if (j) bao('Đã mở file trong trình duyệt.'); return; }
  if (l === 'lay') { b.disabled = true; const j = await gui({ lenh: l, tep }); if (!j) { b.disabled = false; return; } bao('Đã xin máy chủ. File sẽ về thư mục Tài liệu nhận của bạn.');
    for (let i = 0; i < 14; i++) { await new Promise((r) => setTimeout(r, 2500)); let t = {}; try { t = await (await fetch('/api/tra?ma=' + encodeURIComponent(j.ma), { cache: 'no-store' })).json(); } catch (e) { /* thử lại ở vòng sau */ } if (t.chinh) { bao(t.chinh); break; } } return; }
  if (l === 'gan' || l === 'go' || l === 'bo-goi') { const j = await gui({ lenh: l, hs: ho, tep }); if (j) bao(l === 'gan' ? 'Đã gắn vào hồ sơ ' + ho + '.' : l === 'go' ? 'Đã gỡ khỏi hồ sơ. File trên Drive không đổi gì.' : 'Sẽ không gợi ý file này cho hồ sơ ' + ho + ' nữa.'); }
}
document.addEventListener('click', (e) => {
  const q = (s) => e.target.closest(s); let b;
  if (!q('#them') && !q('#nut-them')) $('#them').classList.remove('mo');
  if (!q('#thanh')) $('#kq').classList.remove('mo');
  if ((b = q('[data-lenh]'))) { $('#kq').classList.remove('mo'); return lenh(b); }
  if (q('[data-tim-kho]')) { const v = $('#o').value.trim(); $('#kq').classList.remove('mo'); $('#o').value = ''; return timKho(v); }
  if ((b = q('[data-kho-chon]'))) return khoGui({ chon: Number(b.dataset.khoChon) });
  if ((b = q('[data-mo-tep]'))) return post('/api/mo', b.dataset.moTep ? { ten: b.dataset.moTep } : {}).then((j) => { if (j.loi) bao(j.loi); });
  if (q('[data-cu]')) return location.assign('/cu');
  if ((b = q('[data-hoi]'))) return hoi(b.dataset.hoi);
  if ((b = q('[data-ho]'))) { mo('ho', b.dataset.ho); if (b.dataset.chonTep) chon = { loai: 'tep', id: b.dataset.chonTep }; if (b.dataset.chonDuyet) chon = { loai: 'duyet', id: b.dataset.chonDuyet }; veHo(); $('#kq').classList.remove('mo'); $('#o').value = ''; return; }
  if ((b = q('[data-man]'))) { $('#them').classList.remove('mo'); return mo(b.dataset.man); }
  if ((b = q('[data-tep]'))) { chon = { loai: 'tep', id: b.dataset.tep }; return veHo(); }
  if ((b = q('[data-duyet]'))) { chon = { loai: 'duyet', id: b.dataset.duyet }; return veHo(); }
  if (q('#chuong')) return hoi('truoc');
  if (q('#nut-claude')) return moTroLy(true, !$('#claude').classList.contains('rong') || $('#claude').classList.contains('an'));
  if (q('#cl-rong')) return moTroLy(true, !$('#claude').classList.contains('rong'));
  if (q('#cl-dong')) return moTroLy(false);
  if (q('#nut-them')) { const m = $('#them').classList.toggle('mo'); return $('#nut-them').setAttribute('aria-expanded', m); }
  if (q('#chep')) { const s = $('#tin-nhac').textContent; (navigator.clipboard ? navigator.clipboard.writeText(s) : Promise.reject()).then(() => bao('Đã chép tin nhắn.'), () => bao('Không chép được. Bôi đen tin nhắn rồi chép tay.')); }
});
document.addEventListener('input', (e) => { if (e.target.id === 'kho-o') kho.q = e.target.value; if (e.target.id === 'hs-ten') nhap.ten = e.target.value; if (e.target.name === 'kieu') nhap.kieu = e.target.value; });
document.addEventListener('submit', async (e) => {
  if (e.target.id === 'kho-f') { e.preventDefault(); const v = $('#kho-o').value.trim(); kho.q = v; kho.vua = ''; if (v.length < 2) { kho.lop = 'xau'; kho.loi = 'Viết tên khách, số hợp đồng hoặc tên file cần lấy.'; return veKho(); } return khoGui({ hoi: v }); }
  if (e.target.id !== 'hs-moi') return; e.preventDefault(); if (document.activeElement) document.activeElement.blur();
  const j = await gui({ lenh: 'mo', ten: nhap.ten, kieu: nhap.kieu }); if (!j) return; nhap = { ten: '', kieu: 'duyet' }; bao('Đã mở hồ sơ ' + j.ma + '. Gắn file vào ở mục “Gắn thêm file”.'); mo('ho', j.ma);
});
addEventListener('keydown', (e) => { if (e.key !== 'Escape') return; if ($('#kq').classList.contains('mo')) $('#kq').classList.remove('mo'); else if ($('#claude').classList.contains('rong')) moTroLy(man === 'nay', false); });
addEventListener('pointermove', (e) => { window.lech3d = { x: e.clientX / innerWidth - 0.5, y: e.clientY / innerHeight - 0.5 }; });
window.lechKhung = () => 0; window.lechDoc = () => 0; window.chonVung = window.sangNhan = function () {}; window.baoMuc = function () {};
try { sessionStorage.removeItem('gd-moi'); } catch (e) { /* không có sessionStorage thì thôi */ }
moTroLy(true, false); if (window.bayToi) window.bayToi('vp', true);
tai(); setInterval(tai, 5000);
})();
