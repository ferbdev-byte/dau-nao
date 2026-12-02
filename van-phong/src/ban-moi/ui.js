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
/* Bàn Việc tự lo Google Drive cho máy này: khoá lo_drive của /api/state (null khi luồng không chạy). Lời trên thẻ lấy nguyên từ Bàn Việc (cau, nhan);
   trang chỉ chọn cách vẽ và chỉ gửi một trong năm lệnh, không gửi đường dẫn hay mã nào. */
const LD_LENH = ['thu-lai', 'mo-google-drive', 'mo-trang-ban', 'mo-thu-muc', 'tao-gmail'];
const LD_TT = { chua: 'Drive: chưa chuẩn bị', dang: 'Drive: đang chuẩn bị', 'chua-thay': 'Drive: chưa thấy thư mục bàn', 'san-sang': 'Drive: sẵn sàng' };
const LD_DOC = { xong: 'Đã xong', dang: 'Đang làm', cho: 'Cần làm', loi: 'Cần làm', chua: 'Chưa tới' };   // chữ cho trình đọc màn hình; 'cho' là việc người dùng phải tự làm, vẽ "!" như 'loi' (hợp đồng mục 2)
const LD_DAU = { xong: TICH, dang: '<path d="M6 12h.010M12 12h.010M18 12h.010"/>', cho: '<path d="M12 6v8M12 18v.010"/>', loi: '<path d="M12 6v8M12 18v.010"/>', chua: '<circle cx="12" cy="12" r="4"/>' };
let ldTruoc = '', ldGon = false;      // tt thấy ở lần hỏi trước; ldGon: vừa thấy chuyển sang Sẵn sàng trong lần mở trang này, giữ một dòng tới khi rời Hôm nay
let tkGon = false, tkTao = false;     // thẻ Gmail của bàn trong lần mở trang này: đã thu gọn; đã mở trang tạo Gmail (hiện ba dòng hướng dẫn)
const ld = () => (T.lo_drive && typeof T.lo_drive === 'object' && LD_TT.hasOwnProperty(T.lo_drive.tt) ? T.lo_drive : null);   // tt lạ hay thiếu: coi như không có luồng, trang như bản cũ
const noiLam = () => { const d = ld(); return d && d.tt === 'san-sang' && d.noi_lam ? String(d.noi_lam) : ''; };
const nutLd = (n, lop) => (n && LD_LENH.includes(n.lenh) ? '<button class="nut' + (lop ? ' ' + lop : '') + '" type="button" data-ld="' + n.lenh + '">' + esc(n.nhan) + '</button>' : '');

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
  if (j.loi) { bao(j.loi); if (j.khoa || j.cap_nhat || j.dang_nhap_claude) tai(); return null; }      // B34: thẻ khoá / thẻ cập nhật ngay trên trang này; 423 (dang_nhap_claude): màn Đăng nhập Claude hiện ngay
  await tai(); return j;
}
async function tai() {
  let s; try { s = await (await fetch('/api/state', { cache: 'no-store' })).json(); } catch (e) { $('#tt-mc').textContent = 'Bàn Việc trên máy này không trả lời'; $('#cham-mc').className = 'cham mat'; return; }
  const t = s.tram || {};
  if (t.trang && t.trang !== 'moi') return location.replace('/');                        // B34: bàn kế toán: trang đầu là sổ sách ở trang cũ
  if (t.khoa && t.khoa.can && daVao) return location.replace('/');                         // vừa hết phiên: tải lại cho sạch dữ liệu cũ trên màn hình
  if (veCua(t)) { S = s; T = t; veClaude(true); return; }         // thẻ khoá đang che: chỉ tiến trình và thanh nhắc, không nút (như màn khoá trang cũ)
  daVao = true;
  S = s; T = t; H = t.ho_so || H;
  const d = ld(), dt = d ? String(d.tt || '') : '';
  if (dt === 'san-sang' && ldTruoc && ldTruoc !== 'san-sang') ldGon = true; else if (dt !== 'san-sang') ldGon = false;
  ldTruoc = dt; veMoi(); veClaude();
  const k = JSON.stringify([H, t.tac_nhan, t.noi, t.nguoi_dung, t.ten, s.name, t.may_chu_luc, t.nhan, new Date().toDateString(), d, ldGon, !!t.duyet]);
  if (k === khoaVe) { if (MAN_DONG[man]) MAN_DONG[man](); return; } khoaVe = k;
  if (man === 'ho' && !hs(ho)) man = 'hs';
  ve();
}
/* B34: thẻ khoá (đăng nhập, đặt tên và mật khẩu mới, chưa có tài khoản, bị khoá) và thẻ cập nhật nằm ngay trên trang mới, cùng khung với Hôm nay:
   không còn đường tự động nào về trang cũ. Lời như trang cũ (src/js/ban-viec.js khoaXem, cnXem). Trả về true khi thẻ đang che trang. */
let daVao = false, cuaK = '', cuaDoi = false, cuaTuDat = false, cnDang = false;
function veCua(t) {
  const k = t.khoa || {}, can = !!k.can, cn = cnDang || (!can && !!t.ban_moi), c = $('#cua'), vua = !c.hidden;
  document.body.classList.toggle('khoa', can || cn);
  c.hidden = !(can || cn);
  if (c.hidden) { if (vua) { cuaK = ''; khoaVe = ''; } return false; }
  if (cnDang) return true;
  const doi = can && !!k.doi, an = can && !doi && (!k.co_tk || !!k.bi_khoa), ds = cn ? (Array.isArray(t.ban_moi_gi) ? t.ban_moi_gi : []) : [];
  const tuDat = can && !doi && !an && !!k.tu_dat;      // B36: bàn tự đăng ký chưa đặt mật khẩu: lần đầu vào không cần mật khẩu
  const key = JSON.stringify([can, doi, an, tuDat, k.ten, t.ten, t.may, ds]);
  if (key === cuaK) return true; cuaK = key;
  document.title = 'Bàn Việc';
  $('#cua-ten').textContent = cn ? 'Có bản Bàn Việc mới' : doi ? 'Đặt tên và mật khẩu của bạn' : 'Bàn Việc' + (k.ten ? ' của ' + k.ten : '');
  $('#cua-ban').textContent = 'Bàn ' + (t.ten || 'chưa rõ tên') + (t.may ? ', máy ' + t.may : '');
  $('#cua-dan').textContent = cn ? 'Bấm Cập nhật để dùng tiếp. Mất chừng nửa phút; không phải tải hay cài gì, và việc đang làm không mất.' + (ds.length ? ' Bản mới có:' : '')
    : doi ? 'Mật khẩu được cấp chỉ dùng để vào lần đầu. Viết tên của bạn và đặt một mật khẩu mới, ít nhất 8 ký tự. Từ lần sau chỉ mật khẩu mới dùng được.'
    : !k.co_tk ? 'Bàn này chưa có tài khoản. Báo người điều hành tên bàn và tên máy ở trên để được cấp mật khẩu. Máy này nhận sau khi đồng bộ, không cần mở lại.'
    : k.bi_khoa ? 'Tài khoản của bàn này đang bị khoá. Hỏi người điều hành.'
    : tuDat ? 'Bàn này tự đăng ký bằng Gmail công ty và chưa có mật khẩu. Bấm Vào, rồi viết tên của bạn và đặt mật khẩu.'
    : k.ten ? 'Gõ mật khẩu của bạn để vào. Máy này nhớ đăng nhập 30 ngày, tới khi bạn bấm Đăng xuất.' : 'Gõ mật khẩu người điều hành cấp cho bàn này.';
  const g = $('#cua-gi'); g.innerHTML = ds.map((x) => '<li>' + esc(x) + '</li>').join(''); g.hidden = !ds.length;
  $('#cua-loi').hidden = true; $('#cua-cn').hidden = !cn; $('#cua-f').hidden = !can || an;
  if (can && !an) {
    cuaDoi = doi; cuaTuDat = tuDat; $('#cua-l-ten').hidden = $('#cua-l-mk2').hidden = !doi;
    $('#cua-l-mk').hidden = tuDat;
    $('#cua-mk-nhan').textContent = doi ? 'Mật khẩu mới, ít nhất 8 ký tự' : 'Mật khẩu';
    $('#cua-mk').autocomplete = doi ? 'new-password' : 'current-password';
    $('#cua-nut').textContent = doi ? 'Lưu và vào' : tuDat ? 'Vào' : 'Đăng nhập';
    (doi ? $('#cua-ten-o') : tuDat ? $('#cua-nut') : $('#cua-mk')).focus();
  } else if (cn) $('#cua-cn').focus();
  return true;
}
const cuaLoi = (c, o) => { const e = $('#cua-loi'); e.textContent = c; e.hidden = false; if (o) o.focus(); };
async function cuaGui() {
  const o = $('#cua-mk'), o2 = $('#cua-mk2'), ten = $('#cua-ten-o'), n = $('#cua-nut'); let j;
  $('#cua-loi').hidden = true;
  if (cuaDoi) {
    if (ten.value.trim().length < 2) return cuaLoi('Viết tên của bạn.', ten);
    if (o.value.length < 8) return cuaLoi('Mật khẩu mới cần ít nhất 8 ký tự.', o);
    if (o.value !== o2.value) return cuaLoi('Hai lần gõ mật khẩu mới chưa giống nhau.', o2);
    n.disabled = true; j = await post('/api/doi-mat-khau', { ten: ten.value, mat_khau: o.value });
  } else {
    if (!o.value && !cuaTuDat) return o.focus();
    n.disabled = true; j = await post('/api/dang-nhap', { mat_khau: o.value });
  }
  n.disabled = false; o.value = o2.value = '';
  if (!j.ok) return cuaLoi(j.loi || 'Chưa vào được.', o);
  cuaK = ''; khoaVe = ''; return tai();
}
async function cuaCapNhat() {      // một lần bấm: Bàn Việc tự thay bản mới rồi chạy lại; trang chờ bản mới trả lời rồi mở lại trang đầu
  const n = $('#cua-cn'), cu = T.phien_ban; n.disabled = true; $('#cua-loi').hidden = true;
  const j = await post('/api/cap-nhat', {}); n.disabled = false;
  if (j.loi) return cuaLoi(j.loi);
  cnDang = true; n.hidden = true; $('#cua-gi').hidden = true;
  $('#cua-ten').textContent = 'Đang cập nhật Bàn Việc'; $('#cua-dan').textContent = 'Chờ chừng nửa phút. Trang này tự mở lại khi bản mới chạy lên.';
  let tat = false; const t0 = Date.now();
  const hoi = async () => { let p = null; try { p = await (await fetch('/api/ping', { cache: 'no-store' })).json(); } catch (e) { /* bản cũ đã thoát */ }
    if (!p) tat = true;
    if (p && (tat || p.phien_ban !== cu) && Date.now() - t0 > 3000) return location.replace('/');
    if (Date.now() - t0 > 150000) { $('#cua-ten').textContent = 'Chưa thấy Bàn Việc chạy lại'; $('#cua-dan').textContent = 'Bấm đúp biểu tượng Bàn Việc để mở lại. Bản mới đã được thay xong.'; return; }
    setTimeout(hoi, 1500); };
  setTimeout(hoi, 2000);
}
/* Bàn Việc vừa lên bản: các dòng THAY_DOI của mọi bản người dùng chưa được báo, như trang cũ (src/js/ban-viec.js cnXem). Hộp nằm trong thanh trái,
   không phủ trang, không lấy tiêu điểm; Đã hiểu báo Bàn Việc nhớ (/api/da-hieu). Bàn Việc gửi cả bản lớn hơn bản đang chạy: không bày. */
let daHieu = 0;
const thayDoi = () => (T.thay_doi && typeof T.thay_doi === 'object' && !Array.isArray(T.thay_doi) ? T.thay_doi : null);
const banCo = (td, f) => Object.keys(td).map(Number).filter((b) => Number.isFinite(b) && f(b) && Array.isArray(td[b])).sort((a, b) => b - a);
function veMoi() {
  const m = $('#moi-ban'), td = thayDoi(), pb = Number(T.phien_ban) || 0; if (!m) return;
  const cu = daHieu >= pb ? daHieu : (T.ban_da_xem || pb);
  const vua = td && pb && !T.ban_moi ? banCo(td, (b) => b > cu && b <= pb).reduce((a, b) => a.concat(td[b]), []).slice(0, 10) : [];
  if (vua.length) dat('#moi-ban', '<h2 id="moi-ten">Bàn Việc vừa lên bản ' + esc(pb) + '</h2><ul>' + vua.map((x) => '<li>' + esc(x) + '</li>').join('') + '</ul><button class="nut nho chinh" type="button" data-moi="1">Đã hiểu</button>');
  m.hidden = !vua.length;
}
function veKhung() {
  const ten = T.nguoi_dung || T.ten || '', cty = S.name || '', n = (T.noi || {}).tt;
  document.title = 'Bàn Việc' + (cty ? ' · ' + cty : ''); $('#cty').textContent = cty; $('#ban-ten').textContent = 'Bàn ' + (T.ten || '') + ' · bản ' + (T.phien_ban || '');
  $('#nguoi-ten').textContent = ten; $('#nguoi-chu').textContent = (ten[0] || '?').toUpperCase();
  const tl = 'Trợ lý' + (cty ? ' ' + cty.split(/\s+/).slice(0, 2).join(' ') : ''); $('#tl-ten').textContent = tl; $('#tl-nut').textContent = tl;
  $('#cham-mc').className = 'cham' + (n === 'noi' ? ' ok' : n === 'mat' ? ' mat' : ''); $('#tt-mc').textContent = 'Máy chủ: ' + (n === 'noi' ? 'đang nối' : n === 'mat' ? 'mất kết nối' : 'không rõ');
  const d = ld(), dt = d && (d.buoc === 'chua-du-ngan' ? 'Drive: thư mục bàn chưa đủ ngăn' : LD_TT[d.tt]);   // Bàn Việc đang lo Drive cho máy này thì chữ Drive theo cùng trạng thái với thẻ
  $('#cham-dr').className = 'cham' + (dt ? (d.tt === 'san-sang' ? ' ok' : d.tt === 'dang' ? '' : ' mat') : H.co_drive ? ' ok' : '');
  $('#tt-dr').textContent = dt || (H.co_drive ? 'Drive: máy chủ đã gửi' : 'Drive: chưa có dữ liệu');
  $('#dr-nut').innerHTML = d && d.tt === 'san-sang' ? nutLd({ lenh: 'mo-thu-muc', nhan: 'Mở thư mục của tôi' }, 'nho') : '';   // Sẵn sàng: nút mở thư mục luôn ở chân thanh trái
  $('#tt-luc').textContent = T.may_chu_luc ? 'Máy chủ ghi lúc ' + gioPhut(T.may_chu_luc) + ' ' + ngay(T.may_chu_luc) : '';
  $('#them-duyet').hidden = !T.duyet;                            // B35: chỉ bàn được giao duyệt
  const c = $('#chuong'); c.hidden = !H.nhac.length; c.setAttribute('aria-label', H.nhac.length + ' việc cần xử lý');
}

/* ---------- Claude Code: màn chờ cài, màn Đăng nhập Claude, thanh nhắc (khối vẽ chung ở js/claude-ban.js) ---------- */
let clThe = false, clKhoa = '';
function veClaude(khoa) {
  const c = T.claude, v = claudeVe(c, { nut: !khoa, the: !khoa && !!ld() }), cat = clThe && !!v.man;   // bấm Chuẩn bị máy làm việc: màn thu thành thanh có nút quay lại
  if (!v.man) clThe = false;
  const k = JSON.stringify([v, cat]); if (k === clKhoa) return; clKhoa = k;
  const m = $('#claude-man'), n = $('#claude-nhac');
  const h = cat ? '<div class="cl-tin">' + (v.tin || '<p>' + CL_CAU.cho + '</p>') + '<button type="button" class="cl-nut" data-cl-ve>Quay lại</button></div>'
    : (v.nhac ? '<div class="cl-do">' + v.nhac + '</div>' : '') + (!v.man && v.tin ? '<div class="cl-tin">' + v.tin + '</div>' : '');
  m.innerHTML = cat ? '' : v.man; m.hidden = cat || !v.man; n.innerHTML = h; n.hidden = !h;
}
async function clBam(b) {   // nút Claude chỉ gửi tên lệnh
  b.disabled = true; const j = await post('/api/claude', { lenh: b.dataset.cl }); b.disabled = false;
  if (j.loi) return bao(j.loi); if (j.cau) bao(j.cau); clKhoa = ''; tai();
}

/* ---------- chuyển màn ---------- */
function mo(m, id) {
  if (man === 'nay' && m !== 'nay') ldGon = false;               // dòng "Sẵn sàng làm việc" chỉ giữ tới khi rời Hôm nay
  man = m; if (id) { ho = id; chon = null; }
  document.querySelectorAll('.man').forEach((s) => s.classList.toggle('mo', s.id === 'm-' + m));
  document.querySelectorAll('#ben [data-man]').forEach((b) => (b.dataset.man === m || (m === 'ho' && b.dataset.man === 'hs')) ? b.setAttribute('aria-current', 'page') : b.removeAttribute('aria-current'));
  const sau = m !== 'nay' && m !== 'ho'; document.body.classList.toggle('sau', sau);
  clearTimeout(henDung); window.tamDung3d = false; if (sau) henDung = setTimeout(() => { window.tamDung3d = true; }, 900);   // nền mờ hẳn rồi thì dừng vẽ cho nhẹ máy
  if (m === 'nay') moTroLy(true, false); else if (!document.body.classList.contains('cl-rong')) moTroLy(false);
  ve(); nguCanh(true);
}
let henDung = 0;
function ve() { veKhung(); veNay(); veDs(); if (man === 'ho') veHo(); if (man === 'dau') veDau(); if (man === 'kho') veKho(); if (MAN_DONG[man]) MAN_DONG[man](); nguCanh(true); }

/* ---------- trạng thái một file ---------- */
function ttTep(t) {                                           // [lớp màu, câu ghi, biểu tượng]
  if (t.o === 'cho' && t.kq) return t.kq.q === 'duyet' ? ['duyet', 'đã được ' + t.kq.ai + ' duyệt', KHIEN] : ['ngoai', 'bị ' + t.kq.ai + ' trả lại: ' + t.kq.ly, CANH];   // B35: kết quả người duyệt ghi ở máy chủ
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
  else if (khac.length) r0 = '<button class="the lq" ' + bam('tep', khac[0]) + '>' + svg(TAI) + '<span><b>' + esc(tenGon(khac[0].ten)) + '</b>(' + esc(ttTep(khac[0])[1]) + ')</span></button>';
  return '<div class="holo">' +
    '<svg class="net" viewBox="0 0 800 380" aria-hidden="true"><ellipse cx="392" cy="336" rx="420" ry="50" fill="url(#g-bong)"/><path d="M34,296 V324 A358,46 0 0 0 750,324 V296 Z" fill="url(#g-than)"/><path d="M34,324 A358,46 0 0 0 750,324" fill="none" stroke="rgba(160,190,225,.16)"/>' +
    '<ellipse cx="392" cy="296" rx="358" ry="46" fill="url(#g-mat)" stroke="rgba(205,225,248,.3)" stroke-width="1.2"/><ellipse cx="392" cy="294" rx="250" ry="30" fill="none" stroke="rgba(150,205,255,.16)"/></svg>' +
    '<span class="quang"></span>' +
    '<span class="bia-o"><button class="bia" ' + (trong ? (t0 ? 'data-tep="' + t0.ma + '"' : 'disabled') : 'data-ho="' + h.ma + '"') + ' aria-label="Hồ sơ ' + h.ma + ', ' + esc(h.ten) + '"><span class="mo"></span>' +
    '<svg class="vb" viewBox="0 0 240 250" aria-hidden="true"><path d="M22,0 H196 L240,44 V228 A22,22 0 0 1 218,250 H22 A22,22 0 0 1 0,228 V22 A22,22 0 0 1 22,0 Z" fill="url(#g-sang)" stroke="url(#g-vien)" stroke-width="1.8"/><path d="M196,0 L240,44 H208 A12,12 0 0 1 196,32 Z" fill="rgba(236,245,255,.6)" stroke="rgba(255,255,255,.9)" stroke-width="1.2" stroke-linejoin="round"/></svg>' +
    '<span class="chu">' + svg(TAI) + '<b>' + esc(h.ten) + '</b><i>' + esc(tieu ? tieu.ten : h.ma) + '</i></span></button></span>' +
    dsD.map((x, i) => '<button class="the t' + i + '" ' + bam('duyet', x) + '><b>' + esc(ngay(x.tu) === 'hôm nay' ? 'Hôm nay' : ngay(x.tu)) + '</b><span>' + (i ? 'Bản duyệt trước' : 'Bản duyệt gần nhất') + '</span><i class="huy">' + svg(TICH) + '</i></button>').join('') + r0 +
    (t0 ? '<button class="the pl chu-dai ' + s0[0] + '" ' + bam('tep', t0) + '><span class="h1">' + svg(TAI) + '<b>' + esc(tenGon(t0.ten)) + '</b></span><span>(' + esc(s0[1]) + ')</span><i class="huy">' + svg(s0[2]) + '</i></button>'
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
  el.style.visibility = dd.querySelector('.lo-dr,.tk-g') && duoi - tren < 380 * 0.5 ? 'hidden' : '';   // thẻ Chuẩn bị máy làm việc chiếm chỗ: không đủ chỗ thì tạm ẩn bìa nổi, dải Tiếp tục công việc giữ nguyên
  el.style.transform = 'translate(' + Math.round((trai + phai) / 2 - 400 * s) + 'px,' + Math.round(Math.max(tren, (tren + duoi) / 2 - 190 * s)) + 'px) scale(' + s.toFixed(3) + ')';
}
addEventListener('resize', datHolo);

/* ---------- 1. Hôm nay ---------- */
/* thẻ "Chuẩn bị máy làm việc": ba dòng theo thứ tự bước, một nút chính, nút phụ, Thử lại (contracts/tram-api-lo-drive.md mục 2, 3) */
function veLoDrive() {
  const d = ld(); if (!d) return '';
  if (d.tt === 'san-sang') return ldGon ? '<div class="lo-dr gon kinh" role="status"><span class="ld-dau" aria-hidden="true">' + svg(TICH) + '</span><b>Sẵn sàng làm việc</b>' + nutLd(d.nut && d.nut.lenh === 'mo-thu-muc' ? d.nut : { lenh: 'mo-thu-muc', nhan: 'Mở thư mục của tôi' }, 'chinh nho') + '</div>' : '';
  const dong = Array.isArray(d.dong) ? d.dong.slice(0, 3) : [], nut = nutLd(d.nut, 'chinh') + nutLd(d.nut_phu) + (d.thu_lai ? nutLd({ lenh: 'thu-lai', nhan: 'Thử lại' }) : '');
  return veTk(d) + '<section class="lo-dr kinh" aria-labelledby="ld-ten"' + (d.dang_chay ? ' aria-busy="true"' : '') + '><h2 id="ld-ten">Chuẩn bị máy làm việc</h2><ol>' +
    dong.map((x) => { const k = x && LD_DAU[x.tt] ? x.tt : 'chua'; return '<li class="' + k + '"><span class="ld-dau" role="img" aria-label="' + LD_DOC[k] + '">' + svg(LD_DAU[k]) + '</span><span class="nd"><b>' + esc(x && x.ten) + '</b>' + (x && x.cau ? cauLd(x.cau) : '') + '</span></li>'; }).join('') +
    '</ol>' + (nut ? '<p class="hang">' + nut + '</p>' : '') + '</section>';
}
/* thẻ "Tài khoản Google của bàn" (contracts/ban-viec-gmail.md mục 4-5), ngay trên thẻ Chuẩn bị máy làm việc. Gmail lấy nguyên từ Bàn Việc (d.gmail, đã tính
   theo họ tên trên bảng nhân sự); tên người dùng tự đặt không dùng để tính gì. Bàn Việc bản cũ không có bốn khoá thì không vẽ. */
function veTk(d) {
  const mot = (s) => '<section class="tk-g kinh" aria-labelledby="tk-ten"><h2 id="tk-ten">Tài khoản Google của bàn</h2><p>' + s + '</p></section>';
  if (d.thieu_ho_ten) return mot('Quản trị chưa nhập họ và tên cho bàn này.');
  if (d.gmail_loi) return mot('Họ và tên trên bảng nhân sự chưa tạo được Gmail chuẩn. Báo người điều hành.');
  const x = typeof d.gmail === 'string' ? d.gmail : ''; if (!x) return '';
  const gm = '<b id="tk-gm">' + esc(x) + '</b>', chep = '<button class="nut nho" type="button" data-tk="chep">Chép</button>';
  if (tkGon) return '<div class="tk-g gon kinh"><span>Gmail của bàn: ' + gm + '</span>' + chep + '</div>';
  return '<section class="tk-g kinh" aria-labelledby="tk-ten"><h2 id="tk-ten">Tài khoản Google của bàn</h2><p>Tên trên bảng nhân sự: ' + esc(d.ho_ten) + '</p>' +
    '<p class="tk-mail">' + gm + chep + '</p><p class="tk-nhac">Gmail này phải ĐÚNG Y HỆT tên trên, vì thư mục làm việc trên Google Drive của công ty chỉ chia sẻ cho đúng Gmail này. Dùng Gmail khác sẽ không thấy thư mục.</p>' +
    (tkTao ? '<ol class="tk-hd"><li>Trên trang Google vừa mở, gõ đúng tên người dùng ' + esc(x.split('@')[0]) + ' (có dấu chấm sau bls).</li><li>Đặt mật khẩu của bạn. Bàn Việc không hỏi và không giữ mật khẩu này.</li>' +
      '<li>Tạo xong thì quay lại đây bấm Tôi đã tạo xong.</li></ol>' : '') +
    '<p class="hang"><button class="nut chinh" type="button" data-tk="gon">' + (tkTao ? 'Tôi đã tạo xong' : 'Tôi đã có Gmail này') + '</button>' + nutLd({ lenh: 'tao-gmail', nhan: 'Tạo Gmail này' }) + '</p></section>';
}
/* Chép Gmail; trình duyệt không cho chép thì chọn sẵn chữ để người dùng tự bấm Ctrl C */
function tkBam(b) {
  if (b.dataset.tk === 'gon') { tkGon = true; return veNay(); }        // "Tôi đã có Gmail này" / "Tôi đã tạo xong": không gửi lệnh nào
  const x = (ld() || {}).gmail; if (!x) return;
  const chon = () => { try { getSelection().selectAllChildren($('#tk-gm')); } catch (e) { /* không chọn được thì chỉ báo */ } bao('Không chép được. Gmail đã được chọn sẵn, bấm Ctrl C để chép.'); };
  try { navigator.clipboard.writeText(String(x)).then(() => bao('Đã chép Gmail.'), chon); } catch (e) { chon(); }
}
/* lời của một dòng: câu nào có danh sách sau dấu hai chấm (các ý cách nhau bằng ";") thì vẽ mỗi ý một gạch đầu dòng; chữ giữ nguyên, chỉ đổi cách vẽ */
function cauLd(s) {
  s = String(s);
  for (let i = 0; i < s.length;) {
    let j = s.indexOf('. ', i); j = j < 0 ? s.length : j + 1;   // một câu: từ i tới hết dấu chấm
    const c = s.slice(i, j), k = c.indexOf(':');
    if (k >= 0 && c.indexOf(';', k) > k) return '<span>' + esc(s.slice(0, i + k + 1)) + '</span><ul class="ld-y">' + c.slice(k + 1).split(';').map((y) => y.trim()).filter(Boolean).map((y) => '<li>' + esc(y) + '</li>').join('') + '</ul>' + esc(s.slice(j).trim());
    i = j + 1;
  }
  return '<span>' + esc(s) + '</span>';
}
function tenTheoMa(ma) { for (const h of H.ho) for (const t of h.tep) if (t.ma === ma) return t.ten; const x = H.le.find((t) => t.ma === ma); return x ? x.ten : ''; }
function veNay() {
  const h = H.ho[0], ten = T.nguoi_dung || T.ten || '', d = new Date(), thu = ['Chủ Nhật', 'Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy'][d.getDay()];
  const phu = [], the = veLoDrive();                            // thẻ nằm ngay dưới phần chào; chưa có hồ sơ thì thay thẻ trống
  H.nhac.slice(0, 2).forEach((n) => phu.push([TAI, tenTheoMa(n.ma) || 'Một file trên Drive', NHAC[n.loai] || '', 'Sửa', 'data-lenh="mo-drive" data-tep="' + esc(n.ma) + '" data-nhac="1" title="' + esc(n.cau || '') + '"']));
  const tl = T.tac_nhan || [], tn = tl[0];                       // một trợ lý thì không bày tên kỹ thuật; nút đưa sang giao diện cũ nên báo trước ở dòng phụ
  if (tn) phu.push(['<path d="M5 20V10M10 20V4M15 20v-8M20 20V8"/>', tl.length === 1 ? 'Trợ lý của bàn' : 'Trợ lý ' + tn.ten, (tn.viec || 'Đang chờ việc') + ' · mở ở giao diện cũ', 'Xem việc', 'data-cu="1"', 'tl']);   // tl: tên ô được xuống hai dòng
  if (H.ke[0]) phu.push([DAU, H.ke[0].ten, 'Vào kệ đã duyệt ' + ngay(H.ke[0].tu), 'Lấy về', 'data-lenh="lay" data-tep="' + esc(H.ke[0].ma) + '"']);
  $('#m-nay').innerHTML = '<div class="dau-de"><p class="chao">Chào ' + esc(ten) + ',</p><h1 class="cau-hoi">' + (h ? 'Tiếp tục công việc của bạn?' : 'Hôm nay bạn làm gì?') + '</h1>' +
    '<span class="vien-tin">' + svg('<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M4 10h16M9 3v4M15 3v4"/>') + thu + ', ' + d.toLocaleDateString('vi-VN') + '</span><span class="vien-tin">' + svg('<circle cx="12" cy="12" r="4"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2"/>') + (H.nhac.length ? H.nhac.length + ' việc cần xử lý' : 'Không có gì cần xử lý') + '</span>' + the + '</div>' +
    (h ? veHolo(h, false) : the ? '' : '<div class="trong kinh"><h2>' + (H.co_drive ? 'Chưa có hồ sơ nào' : 'Máy chủ chưa gửi dữ liệu Drive cho bàn này') + '</h2><p>' +
      (!H.co_drive ? '' : H.le.length ? 'Bạn có ' + H.le.length + ' file trên Drive chưa vào hồ sơ nào. Mở một hồ sơ rồi gắn file vào: Bàn Việc không tự gộp file theo tên.' : 'Máy chủ chưa thấy file nào trong thư mục của bạn trên Drive công ty. Xem mục Để file ở đâu, rồi mở hồ sơ khi đã có file.')
      + (H.co_drive ? ''
        : 'Phần này hiện lên sau lượt lấy Drive kế tiếp của máy chủ (15 phút một lần trong giờ làm). Nếu để lâu vẫn vậy, báo người điều hành.') + '</p>' +
      '<button class="nut chinh" data-man="hs">Mở hồ sơ mới</button> <button class="nut" data-man="dau">Để file ở đâu</button></div>') +
    '<div class="dai kinh"><div class="chinh2"><span class="bieu">' + svg(THU) + '</span><span class="nd"><b>' + esc(h ? h.ten : 'Chưa có hồ sơ') + '</b><span>' + esc(h ? cauChinh(h) : 'Mở hồ sơ đầu tiên để bắt đầu') + '</span></span>' +
    (h ? '<button class="nut chinh" data-ho="' + h.ma + '">Làm tiếp' + svg('<path d="M5 12h14M13 6l6 6-6 6"/>') + '</button>' : '<button class="nut chinh" data-man="hs">Mở hồ sơ mới</button>') + '</div>' +
    (phu.length ? phu.slice(0, 3).map((x) => '<div class="phu' + (x[5] ? ' ' + x[5] : '') + '" title="' + esc(x[1] + (x[2] ? ' · ' + x[2] : '')) + '">' + svg(x[0]) + '<span class="nd"><b>' + esc(x[1]) + '</b><span>' + esc(x[2]) + '</span></span><button class="nut nho" ' + x[4] + '>' + x[3] + '</button></div>').join('') : '<div class="phu rong">Không có lời nhắc nào từ máy chủ.</div>') + '</div>';
  datHolo();
}

/* ---------- danh sách hồ sơ và mở hồ sơ mới ---------- */
function veDs() {
  if (document.activeElement && document.activeElement.id === 'hs-ten') return;          // đang gõ tên hồ sơ mới thì không vẽ lại
  const nl = noiLam();
  $('#m-hs').innerHTML = '<div class="tam kinh"><h1 class="ten-hs">Hồ sơ của tôi</h1><p class="muted" style="margin-top:8px;max-width:46em">Mỗi hồ sơ có mã riêng và do bạn mở. Bàn Việc không tự gộp file theo tên đối tác: file chỉ vào hồ sơ khi bạn gắn.</p>' +
    (H.ho.length ? '<ul class="ds-hs">' + H.ho.map((h) => '<li><button data-ho="' + h.ma + '"><span class="ma" style="text-align:center">' + h.ma + '</span><b>' + esc(h.ten) + '</b><span class="muted">' + (h.kieu === 'duyet' ? 'Tài liệu có duyệt' : 'Việc thường') + '</span><span class="muted">' + h.tep.length + ' file' + (h.kieu === 'duyet' ? ', ' + h.duyet.length + ' bản đã duyệt' : '') + '</span></button></li>').join('') + '</ul>' : '<p style="margin-top:20px">Chưa có hồ sơ nào.</p>') +
    '<form id="hs-moi" class="bang" style="max-width:560px" autocomplete="off"><h2 style="font-size:18px;font-weight:600">Mở hồ sơ mới</h2>' +
    (nl ? '<p class="muted" style="margin-top:6px;overflow-wrap:anywhere">Lưu file của hồ sơ vào ' + esc(nl) + '</p>' : '') + '<label for="hs-ten" class="muted" style="display:block;margin-top:12px">Tên hồ sơ</label><input class="o-nhap" id="hs-ten" maxlength="120" placeholder="Ví dụ: Hợp đồng khách A" value="' + esc(nhap.ten) + '">' +
    '<div class="chon-kieu">' + [['duyet', 'Tài liệu có duyệt', 'File đi qua ba ngăn Đang làm, Chờ duyệt, Đã xong; bản đã duyệt nằm ở kệ riêng.'], ['viec', 'Việc thường', 'Chỉ có file và việc cần làm, không có quy trình duyệt.']].map((k) => '<label><input type="radio" name="kieu" value="' + k[0] + '"' + (nhap.kieu === k[0] ? ' checked' : '') + '><span><b>' + k[1] + '</b><small>' + k[2] + '</small></span></label>').join('') + '</div>' +
    '<button class="nut chinh" type="submit">Mở hồ sơ</button></form></div>';
}
function veDau() {
  const nl = noiLam(), d = ld();
  $('#m-dau').innerHTML = '<div class="tam kinh"><h1 class="ten-hs">Để file ở đâu</h1><p class="muted" style="margin-top:8px;max-width:48em">Bạn làm việc trên Google Drive của công ty. Máy chủ lấy về 15 phút một lần và chỉ đọc: nó không di chuyển, đổi tên hay xoá file của bạn.</p>' +
    (nl ? '<div class="ghi" style="margin-top:14px;max-width:50em"><p><b>Thư mục của bạn trên máy này:</b> <span style="overflow-wrap:anywhere">' + esc(nl) + '</span></p><p style="margin-top:6px">Lưu và mở file làm việc ở đây. Google Drive trên máy tự đưa file lên thư mục bàn của bạn trên Drive công ty.' +
      (d.theo === 'ten' ? ' Bàn Việc nhận thư mục này theo tên. Nếu đây không phải thư mục công ty chia sẻ cho bạn, báo người điều hành.' : '') + '</p>' +
      '<p style="margin-top:10px">' + nutLd({ lenh: 'mo-thu-muc', nhan: 'Mở thư mục của tôi' }, 'chinh nho') + '</p></div>' : '') +
    '<div class="cay"><b>01_LamViec_NhanSu</b> / <b>' + esc(T.ten || 'tên bàn của bạn') + '</b>\n   1_DangLam    <i>đang soạn, còn sửa</i>\n   2_ChoDuyet   <i>đã xong phần mình, chờ người duyệt xem</i>\n   3_DaXong     <i>việc của bạn đã xong. Chưa phải đã duyệt</i>\n\n<b>02_BaoCao_DaDuyet</b>   <i>kệ đã duyệt, cả công ty cùng xem</i>\n   HopDong   BaoGia   HoaDon   BaoCao   Khac</div>' +
    '<h2 style="font-size:17px;font-weight:600;margin-top:20px">Ba điều cần nhớ</h2><ol style="margin:8px 0 0 20px;line-height:1.9;max-width:50em"><li>Đổi trạng thái là kéo file sang ngăn khác trên Drive. Bàn Việc tự cập nhật sau lượt lấy kế tiếp.</li>' +
    '<li>Tên file theo luật <b>Loai_DoiTac_Ngay</b>, ví dụ <code>HD_KhachA_2026-11-20.docx</code>. Thêm phần ở giữa cũng được: <code>HD_KhachA_PL01_2026-11-20.docx</code>.</li>' +
    '<li>Chỉ file trong <b>02_BaoCao_DaDuyet</b> mới là bản đã duyệt, do người duyệt tạo bản sao vào. Bàn Việc chỉ ghi ngày duyệt, không kết luận bản nào đang có hiệu lực.</li></ol></div>';
}

/* ---------- tìm trong kho công ty: cùng đường xin tài liệu của giao diện cũ (/api/xin, /api/tra, /api/mo) ----------
   Máy chủ tìm theo quyền của bàn, trả về một file, một danh sách để chọn, hay lời từ chối. File lấy về nằm trong thư mục Tài liệu nhận. */
let kho = { q: '', ma: '', het: 0, lop: '', loi: '', ds: [] }, henKho = 0;
const post = async (u, b) => { let j; try { j = await (await fetch(u, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Tram': '1' }, body: JSON.stringify(b) })).json(); } catch (e) { return { loi: 'Không gọi được Bàn Việc trên máy này. Thử lại sau vài giây.' }; }
  if (j && (j.khoa || j.cap_nhat || j.dang_nhap_claude)) tai();   // 423 trả dang_nhap_claude: vẽ ngay màn Đăng nhập Claude       // B34: hết phiên hay có bản mới: thẻ khoá / thẻ cập nhật ngay trên trang này
  return j || {}; };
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

/* ---------- Gửi lên máy chủ, File đã xoá, Máy này: cùng các cổng của giao diện cũ (/api/gui, /api/hop-gui, /api/lay-lai, /api/drive...) ----------
   Mỗi màn dựng khung một lần rồi chỉ thay phần số liệu, để ô đang gõ không bị xoá khi trạng thái mới về. */
const THA_MAX = 20000, THA_LON = 300 * 1048576, THA_SONG = 4; let thaTien = null, thaLoi = [], xoaMo = '';
const truoc = (t) => { const d = Math.max(0, gio() - t); return !t ? '' : d < 90 ? 'vừa xong' : d < 3600 ? Math.round(d / 60) + ' phút trước' : d < 86400 ? Math.round(d / 3600) + ' giờ trước' : ngay(t); };
const dat = (id, h) => { const e = $(id); if (e && e.dataset.k !== h) { e.dataset.k = h; e.innerHTML = h; } };
const dong = (ten, phu, nut, lop) => '<div class="dong' + (lop ? ' ' + lop : '') + '"><span class="nd"><b>' + ten + '</b><small>' + phu + '</small></span>' + (nut || '') + '</div>';
function thaMo(e, ra, sau) {                                    // thả cả thư mục: lấy mọi file bên trong, giữ cây thư mục
  if (ra.length >= THA_MAX) return Promise.resolve(0);
  if (e.isFile) { if (sau && /^(\.|~\$|thumbs\.db$|desktop\.ini$)/i.test(e.name)) return Promise.resolve(0);
    const duong = String(e.fullPath || '').replace(/^\/+/, '').split('/').slice(0, -1).join('/'); return new Promise((r) => e.file((f) => { ra.push({ f, duong }); r(1); }, () => r(0))); }
  if (!e.isDirectory || sau > 5) return Promise.resolve(0);
  const rd = e.createReader(); let n = 0;
  const lo = () => new Promise((r) => rd.readEntries(async (ds) => { if (!ds.length) return r(n); for (const c of ds) n += await thaMo(c, ra, sau + 1); r(lo()); }, () => r(n)));
  return lo();
}
async function thaGui(tat, bao0) {
  const ds = tat.slice(0, THA_MAX), hong = (bao0 || []).slice(); let da = 0, i = 0;
  if (tat.length > THA_MAX) hong.push({ ten: 'Còn ' + (tat.length - THA_MAX) + ' file chưa gửi', loi: 'Mỗi lần gửi tối đa ' + THA_MAX + ' file. Thả tiếp phần còn lại.' });
  thaTien = { tong: ds.length, xong: 0 }; thaLoi = []; veGui();
  async function tho() { while (i < ds.length) { const { f, duong } = ds[i++]; let j;
    if (!f.size) j = { loi: 'File rỗng (0 byte), không có gì để gửi.' };
    else if (/\.(gdoc|gsheet|gslides|gdraw|gform|gmap|gsite|gjam|gscript|gtable|gnote)$/i.test(f.name)) j = { loi: 'Lối tắt Google Docs, không có nội dung. File trong Drive của công ty thì không cần gửi: máy chủ tự lấy về.' };
    else if (/\.(lnk|url)$/i.test(f.name)) j = { loi: 'Đây là lối tắt, không phải tài liệu. Tìm file thật rồi gửi file đó.' };
    else if (f.size > THA_LON) j = { loi: noiLam() ? 'File lớn hơn 300 MB. Lưu thẳng file vào thư mục đồng bộ với máy chủ, máy tự đưa về máy chủ.' : 'File lớn hơn 300 MB. Lưu thẳng file vào thư mục làm việc, máy tự đưa về máy chủ.' };
    else try { j = await (await fetch('/api/gui', { method: 'POST', headers: { 'X-Tram': '1', 'X-Ten': encodeURIComponent(f.name), 'X-Duong': encodeURIComponent(duong || ''), 'Content-Type': 'application/octet-stream' }, body: f })).json(); }
    catch (e) { j = { loi: 'Không đọc được file này. Đóng file nếu đang mở ở chương trình khác rồi gửi lại.' }; }
    if (j.loi) hong.push({ ten: (duong ? duong + '/' : '') + f.name, loi: j.loi }); else da++;
    thaTien.xong++; if (thaTien.xong % 4 === 0) veGui(); } }
  await Promise.all(Array.from({ length: Math.min(THA_SONG, ds.length) }, tho));
  thaTien = null; thaLoi = hong.slice(0, 50).concat(hong.length > 50 ? [{ ten: 'Và ' + (hong.length - 50) + ' file khác', loi: 'cũng không gửi được.' }] : []);
  if (da) bao('Đã gửi ' + da + ' file. Máy chủ nhận đủ thì cạnh file ghi “máy chủ đã nhận”.' + (hong.length ? ' ' + hong.length + ' file không gửi được, lý do ghi ở từng mục.' : ''));
  else if (hong.length) bao(hong.length === 1 ? hong[0].loi : hong.length + ' file không gửi được, lý do ghi ở từng mục.');
  khoaVe = ''; await tai(); veGui();
}
function veGui() {
  if (!$('#gui-tha')) $('#m-gui').innerHTML = '<div class="tam kinh"><h1 class="ten-hs">Gửi file lên máy chủ</h1><p class="muted" style="margin-top:8px;max-width:48em">Dùng cho file nằm trên máy này, ngoài Drive công ty. File trong Drive công ty thì không cần gửi: máy chủ tự lấy về.</p>' +
    '<label id="gui-tha" tabindex="0"><input type="file" id="gui-chon" multiple hidden><b>Thả file hoặc thư mục vào đây</b><span>hoặc bấm để chọn file. Mỗi file tối đa 300 MB.</span></label>' +
    '<div class="kho-ds" id="gui-tien"></div><div class="kho-ds" id="gui-hop"></div><div class="kho-ds" id="gui-da"></div></div>';
  const h = T.hop_gui, tt = { 'cho-nhan': 'đang chờ máy chủ nhận', 'da-nhan': 'máy chủ đã nhận', khac: 'máy chủ đang giữ một bản khác bản này', 'dang-rut': 'đang rút lại, chờ máy chủ xác nhận', 'cho-thu-hoi': 'đang rút lại: file tới là máy chủ thu hồi ngay' };
  dat('#gui-tien', (thaTien ? '<p role="status" style="margin-top:14px">Đang gửi ' + thaTien.xong + '/' + thaTien.tong + ' file…</p>' : '') +
    (thaLoi.length ? '<h2>Không gửi được (' + thaLoi.length + ')</h2>' + thaLoi.map((x) => dong(esc(x.ten), '<span style="color:#ffb4a8">' + esc(x.loi) + '</span>')).join('') : ''));
  dat('#gui-hop', !h ? '' : '<h2>Thư mục Gửi lên máy chủ</h2><p style="padding:8px 0"><b>Thư mục Gửi lên máy chủ: ' + (h.so_cho ? h.so_cho + ' file chờ gửi' : 'không có file nào chờ gửi') + '.</b> <span class="muted">' +
    esc((h.so_cho ? (h.tu_gui ? 'Tự gửi lúc ' + h.gio + ' (máy tắt lúc đó thì gửi khi mở lại). ' : 'Bấm Gửi ngay khi muốn gửi. ') : '') + (h.luc ? 'Lần gửi gần nhất: ' + h.so + ' file, ' + truoc(h.luc) + '.' : 'Bàn Việc chưa tự gửi lần nào.')) + '</span></p>' +
    (h.giu && h.so_cho ? '<p class="ghi">Không tự gửi lượt này vì ' + esc(h.giu) + '. Mở thư mục xem lại, bỏ bớt những gì không phải giấy tờ công việc; đúng là cần gửi thì bấm Gửi ngay.</p>' : '') +
    (h.cho || []).map((x) => dong(esc(x.ten), Number(x.kb) + ' KB, chờ gửi')).join('') +
    '<p class="hang" style="display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin-top:12px"><button class="nut' + (h.so_cho ? ' chinh' : '') + '" type="button" data-hg="gui" data-giu="' + esc(h.giu || '') + '"' + (h.so_cho ? '' : ' disabled') + '>Gửi ngay</button><button class="nut" type="button" data-hg="mo">Mở thư mục</button>' +
    '<label style="display:flex;gap:8px;align-items:center;cursor:pointer"><input type="checkbox" id="hg-tu"' + (h.tu_gui ? ' checked' : '') + '>Tự gửi lúc ' + esc(h.gio || '') + '</label></p>');
  const da = h ? h.da_gui || [] : (T.gui || []).map((x) => Object.assign({ xem: 1 }, x));
  dat('#gui-da', '<h2>Đã gửi gần đây (' + da.length + ')</h2>' + (da.length ? da.map((x) => dong(esc(x.ten), (x.tt === 'da-rut' ? 'Đã rút lại ' + truoc(x.xong) + '. File của bạn ở thư mục _Đã rút lại' : 'Gửi ' + truoc(x.luc) + (tt[x.tt] ? ', ' + tt[x.tt] : '')) + (x.loi ? '<br><span style="color:#ffb4a8">Chưa rút lại được: ' + esc(x.loi) + '</span>' : ''),
    x.xem ? '' : x.tt === 'dang-rut' || x.tt === 'cho-thu-hoi' ? '<small class="muted">Đang rút lại…</small>' : x.tt === 'da-rut' ? '<small class="muted">Đã rút lại</small>' : '<button class="nut nho" type="button" data-hg-rut="' + esc(x.ten) + '">Rút lại</button>')).join('') : '<p class="muted" style="padding:10px 0">Chưa gửi file nào từ máy này.</p>'));
}
function veXoa() {
  if (!$('#xoa-ds')) $('#m-xoa').innerHTML = '<div class="tam kinh"><h1 class="ten-hs">File đã xoá</h1><div id="xoa-dau"></div><div class="kho-ds" id="xoa-ds"></div></div>';
  const nl = noiLam();                                            // Sẵn sàng: nơi làm việc là Google Drive, thư mục máy chủ biết là thư mục đồng bộ
  dat('#xoa-dau', '<p class="muted" style="margin-top:8px;max-width:48em">File bạn xoá trong ' + (nl ? 'thư mục đồng bộ với máy chủ' : 'thư mục làm việc') + ' mà máy chủ còn giữ bản. Lấy lại thì máy chủ chép file về đúng chỗ cũ.</p>' +
    (nl ? '<p class="ghi" style="margin-top:10px;max-width:48em">File xoá trên Google Drive: mở Thùng rác của Google Drive, hay báo người điều hành (máy chủ giữ bản đã lấy về).</p>' : ''));
  const x = T.lay_lai || { ds: [], so: 0, loat: [], vua: [] }, cho = (v) => (v.cho ? 'trong ' + v.cho : nl ? 'ở thư mục đồng bộ' : 'ở thư mục làm việc');
  dat('#xoa-ds', (x.loat || []).map((g) => '<p class="ghi" style="margin-top:14px"><b>Lúc ' + gioPhut(g.tu) + ' ' + ngay(g.tu) + ', bàn này mất ' + Number(g.so) + ' file một lúc.</b> Không cố ý xoá thì lấy lại cả loạt một lần. ' + (g.dang ? '<small>Đang lấy lại…</small>' : '<button class="nut nho chinh" type="button" data-ll-loat="' + esc(g.bao[0]) + '">Lấy lại cả loạt</button>') + '</p>').join('') +
    ((x.vua || []).length ? '<h2>Vừa lấy lại</h2>' + x.vua.map((v) => dong(esc(v.ten), 'Đã về ' + esc(cho(v)))).join('') : '') +
    '<h2>Còn lấy lại được (' + Number(x.so || 0) + ')</h2>' + (x.ds.length ? x.ds.map((v) => { const k = v.bao + '|' + v.duong, ban = v.ban || [], mo1 = xoaMo === k && ban.length > 1;
      return dong(esc(v.ten), 'Xoá ' + truoc(v.luc) + ', ' + esc(cho(v)) + (v.tt === 'loi' ? '. <span style="color:#ffb4a8">' + esc(v.loi) + '</span>' : '') +
        (mo1 ? '<br>Máy chủ còn giữ các bản này, chọn bản muốn lấy: ' + ban.map((b, i) => '<button class="nut nho" type="button" style="margin:6px 6px 0 0" data-ll="' + esc(v.bao_chu) + '" data-duong="' + esc(v.duong) + '" data-ban="' + Number(b.luc) + '">' + gioPhut(b.luc) + ' ' + ngay(b.luc) + (i === 0 ? ' (lúc xoá)' : '') + '</button>').join('') : ''),
        v.tt === 'dang' ? '<small class="muted">Đang lấy lại…</small>' : (ban.length > 1 ? '<button class="nut nho" type="button" data-ll-ban="' + esc(k) + '">Chọn bản</button>' : '') + '<button class="nut nho chinh" type="button" data-ll="' + esc(v.bao) + '" data-duong="' + esc(v.duong) + '"' + (v.nguon === 'may' ? ' data-may="1"' : '') + '>' + (v.tt === 'loi' ? 'Thử lại' : 'Lấy lại') + '</button>'); }).join('')
      : '<p class="muted" style="padding:10px 0">Không có file nào đã xoá mà máy chủ còn giữ.</p>') +
    (x.so > x.ds.length ? '<p class="muted" style="padding:8px 0">Còn ' + (x.so - x.ds.length) + ' file nữa chưa bày ra. Lấy lại tất cả thì lấy cả những file đó.</p>' : '') +
    (x.so >= 2 ? '<p style="margin-top:12px"><button class="nut" type="button" data-ll-tat="1">Lấy lại tất cả</button></p>' : ''));
}
function mayChuTt() {                                           // như giao diện cũ: hỏi Syncthing trên máy này trước, không đoán theo tuổi bản trạng thái
  const n = T.noi || {}, tu = T.tuoi, cn = tu == null ? '' : 'cập nhật lúc ' + gioPhut(gio() - tu), chung = 'Nhờ người điều hành chia sẻ thư mục Chung cho máy này trong Syncthing, hay tự chỉ chỗ ở cuối trang này.';
  if ((T.vang || {}).tt === 'tam') return { st: 'vua', gia: 'Đang nối lại', phu: cn, viec: ['Máy chủ đang khởi động lại.', 'Máy này tự nối lại khi máy chủ lên, bạn không cần bấm gì. File vẫn nằm trên máy này, không mất.'] };   // Bàn Việc bản 68: máy chủ tạm vắng
  if (n.tt === 'mat') return { st: 'xau', gia: 'Mất kết nối', phu: n.lien_lac ? 'liên lạc lần cuối ' + truoc(n.lien_lac) : '', viec: ['Mất kết nối với máy chủ.', 'Syncthing trên máy này không nối được máy chủ. Kiểm tra mạng và Syncthing. File vẫn nằm trên máy này, không mất.'] };
  if (n.tt === 'noi') return tu == null ? { st: 'xau', gia: 'Đã kết nối', phu: 'chưa có thư mục Chung', viec: ['Chưa thấy thư mục Chung của công ty.', chung] }
    : tu > 600 ? { st: 'vua', gia: 'Đã kết nối', phu: cn, viec: ['Máy chủ im lặng ' + Math.round(tu / 60) + ' phút.', 'Máy này vẫn nối được máy chủ nhưng máy chủ chưa ghi trạng thái mới. Báo người điều hành xem máy chủ.'] } : { st: 'ok', gia: 'Đã kết nối', phu: cn };
  if (tu == null) return { st: 'xau', gia: 'Chưa kết nối', phu: '', viec: ['Chưa thấy máy chủ.', chung] };
  if (tu > 300) return { st: 'vua', gia: 'Không rõ', phu: cn, viec: ['Không rõ máy chủ còn kết nối không.', 'Bản trạng thái máy chủ ' + cn + ', đã quá năm phút, và chưa hỏi được Syncthing trên máy này. Kiểm tra Syncthing đang chạy và máy có mạng.'] };
  return { st: 'ok', gia: 'Đã kết nối', phu: cn };
}
function veMay() {
  if (!$('#may-tt')) $('#m-may').innerHTML = '<div class="tam kinh"><h1 class="ten-hs">Máy này</h1><div id="may-tt"></div><div class="kho-ds" id="may-tl"></div><div class="kho-ds" id="may-dr"></div><div class="kho-ds" id="may-moi"></div>' +
    '<div class="kho-ds"><h2>Góp ý cho người điều hành</h2><form id="gy-f" autocomplete="off"><select class="o-nhap" id="gy-loai" aria-label="Loại góp ý" style="max-width:320px"></select><textarea class="o-nhap" id="gy-nd" rows="3" maxlength="800" placeholder="Viết điều bạn gặp hay muốn có" aria-label="Nội dung góp ý"></textarea><button class="nut" type="submit">Gửi góp ý</button></form><div id="gy-ds"></div></div>' +
    '<div class="kho-ds" id="may-cuoi"></div></div>';
  const mc = mayChuTt(), ds = T.tac_nhan || [], kt0 = T.tro_ly === false, ngu = !kt0 && !T.song, hg = T.hop_gui, viec = [];
  if (mc.viec) viec.push(mc.viec); if (ngu) viec.push(['Các trợ lý đã dừng.', 'Bấm Thoát Bàn Việc ở cuối trang, rồi mở lại Bàn Việc như lúc bật máy.']);
  (T.van_de || []).forEach((x) => viec.push([String(x.text || '').replace(/[.!?…]*$/, '') + (x.so > 1 ? ' (' + x.so + ')' : '') + '.', String(x.lam || '') + ((x.ten || []).length ? ' File: ' + x.ten.join(', ') : '')]));
  const o = (lop, ten, gia, phu) => '<div class="o-so ' + lop + '"><span>' + ten + '</span><b>' + esc(gia) + '</b><small>' + esc(phu || '') + '</small></div>';
  dat('#may-tt', '<p class="may-dau ' + (viec.length ? 'vua' : 'ok') + '"><span class="cham' + (viec.length ? ' mat' : ' ok') + '"></span><b>' + (viec.length ? 'Cần bạn xem ' + viec.length + ' việc' : 'Hoạt động tốt') + '</b><span class="muted">Bàn ' + esc(T.ten || '') + ', bản ' + esc(T.phien_ban || '') + '</span></p>' +
    viec.map((v) => '<p class="ghi" style="margin-top:8px"><b>' + esc(v[0]) + '</b> ' + esc(v[1]) + '</p>').join('') +
    '<div class="ba-o">' + o(mc.st, 'Máy chủ', mc.gia, mc.phu) + o(kt0 ? 'tat' : ngu ? 'xau' : 'ok', 'Trợ lý', kt0 ? 'Chưa có' : ngu ? 'Đã dừng' : !ds.length ? 'Chưa mở' : ds.length + ' đang trực', kt0 ? 'máy chưa cài Claude Code' : '') +
    o(hg && hg.so_cho ? 'vua' : 'ok', 'Chờ gửi', hg ? hg.so_cho + ' file' : 'Không rõ', !hg ? '' : hg.so_cho ? (hg.tu_gui ? 'tự gửi lúc ' + hg.gio : 'chờ bạn bấm Gửi ngay') : hg.luc ? 'lần gửi gần nhất ' + truoc(hg.luc) : 'chưa gửi lần nào') + '</div>');
  dat('#may-tl', ds.length ? '<h2>Trợ lý trên máy này</h2>' + ds.map((a) => dong(esc(a.ten) + (a.vai ? ' <span class="muted" style="font-weight:400">vai ' + esc(a.vai) + '</span>' : ''), ngu ? 'Đã dừng' : esc(a.viec || 'Đang chờ việc'))).join('') : '');
  const d = T.drive;
  if (!d || !d.duoc) dat('#may-dr', ''); else {
    const dang = d.dang === 'noi' ? 'Đang chờ bạn đăng nhập Google trong trình duyệt vừa mở. Chọn đúng tài khoản rồi bấm Cho phép.' : d.dang === 'keo' ? 'Đang lấy Drive về…' : '';
    const tt = dang || (d.xong ? 'Tài liệu công ty đã chuyển hết từ Drive lên máy chủ. Bàn Việc thôi lấy từ Drive.' : '') || (d.noi ? (d.luc ? 'Đã nối. Lần lấy gần nhất ' + truoc(d.luc) + ', ' + Number(d.so) + ' file trong thư mục ' + d.thu_muc + '.' : 'Đã nối, đang chờ lượt lấy đầu.') : d.loi ? '' : d.rclone ? 'Chưa nối.' : 'Máy này chưa có công cụ lấy Drive; máy chủ sẽ đặt sẵn trong vài phút.');
    const lk = d.chon_link || [], ng = d.noi && !d.theo_link && !lk.length ? d.nguoi_chia || [] : [], chon = d.chon_chu || [], cty = d.chu_cty || [];
    dat('#may-dr', '<h2>Google Drive của tôi</h2><p style="padding:8px 0">' + esc(tt) + (d.dang === 'noi' && d.link ? ' <a class="lien" href="' + esc(d.link) + '" target="_blank" rel="noopener">Trình duyệt chưa mở thì bấm vào đây.</a>' : '') + (d.loi && !dang ? ' <span style="color:#ffb4a8">' + esc(d.loi) + '</span>' : '') + '</p>' +
      lk.map((m) => dong('Thư mục …' + esc(m.slice(-6)), esc(m), '<small class="muted">Đang lấy</small><button class="nut nho" type="button" data-dr-link="' + esc(m) + '">Thôi lấy</button>')).join('') +
      ng.map((x) => { const c = x.chu, co = chon.includes(c) || cty.includes(c); return dong(esc(c || 'Không rõ chủ'), Number(x.so) + ' mục: ' + (x.ten || []).map(esc).join(', ') + (x.so > (x.ten || []).length ? '…' : ''),
        !c ? '' : cty.includes(c) ? '<small class="muted">Đang lấy (công ty chọn)</small>' : co ? '<small class="muted">Đang lấy</small><button class="nut nho" type="button" data-dr-chu="' + esc(c) + '" data-dr-lay="0">Thôi lấy</button>' : '<button class="nut nho chinh" type="button" data-dr-chu="' + esc(c) + '" data-dr-lay="1">Lấy</button>'); }).join('') +
      (d.noi && !d.xong && !d.dang ? '<form id="dr-lk-f" autocomplete="off" style="display:flex;gap:10px;max-width:760px;margin-top:12px"><input class="o-nhap" id="dr-lk-o" style="margin:0;flex:1" placeholder="Dán link một thư mục Drive để chỉ lấy đúng thư mục đó" aria-label="Link thư mục Drive"><button class="nut" type="submit">Lấy thư mục này</button></form>' : '') +
      '<p style="display:flex;gap:10px;flex-wrap:wrap;margin-top:12px">' + (d.noi || d.dang ? '' : '<button class="nut chinh" type="button" data-dr="noi">Nối Google Drive</button>') + (d.noi && !d.dang ? '<button class="nut" type="button" data-dr="keo">Lấy về ngay</button><button class="nut" type="button" data-dr="ngat">Ngắt Google Drive</button>' : '') + '</p>');
  }
  const td = thayDoi(), bs = td ? banCo(td, (b) => b <= (Number(T.phien_ban) || 0)) : [];       // dat chỉ ghi khi chữ đổi: mục đang mở vẫn mở
  dat('#may-moi', bs.length ? '<details><summary>Có gì mới</summary>' + bs.map((b) => '<h3>Bản ' + b + '</h3><ul>' + td[b].map((x) => '<li>' + esc(x) + '</li>').join('') + '</ul>').join('') + '</details>' : '');
  const g = T.gop_y || { ds: [], loai: [] }, sl = $('#gy-loai'); if (!sl.childElementCount) sl.innerHTML = (g.loai || []).map((x) => '<option>' + esc(x) + '</option>').join('');
  dat('#gy-ds', (g.ds || []).slice(0, 5).map((x) => dong(esc(x.loai || 'Góp ý') + ' <span class="muted" style="font-weight:400">' + truoc(x.luc) + (x.xem ? ', người điều hành đã xem' : '') + '</span>', esc(x.nd || '') + (x.tra ? '<br><b>Người điều hành đáp:</b> ' + esc(x.tra) : ''))).join(''));
  const nl = noiLam();                                            // Sẵn sàng: thư mục đồng bộ chỉ còn là chỗ nhận tệp từ máy chủ, không giới thiệu là nơi làm việc
  dat('#may-cuoi', '<h2>' + (nl ? 'Thư mục đồng bộ với máy chủ và phiên làm việc' : 'Thư mục và phiên làm việc') + '</h2>' +
    (nl ? '<p class="ghi" style="margin-top:8px">Thư mục dưới đây là chỗ nhận tệp từ máy chủ, không phải nơi làm việc. File làm việc để trong thư mục của bạn trên Google Drive: <span style="overflow-wrap:anywhere">' + esc(nl) + '</span></p>' : '') +
    '<p class="muted" style="padding:8px 0;overflow-wrap:anywhere">' + esc(T.thu_muc || '') + '</p>' +
    (T.tuoi == null ? '<form id="chung-f" autocomplete="off" style="display:flex;gap:10px;max-width:760px;margin-bottom:12px"><input class="o-nhap" id="chung-o" style="margin:0;flex:1" placeholder="Dán đường dẫn thư mục Chung lấy trong Syncthing" aria-label="Đường dẫn thư mục Chung"><button class="nut" type="submit">Chỉ chỗ</button></form>' : '') +
    '<p style="display:flex;gap:10px;flex-wrap:wrap"><button class="nut" type="button" data-may="mo">' + (nl ? 'Mở thư mục đồng bộ với máy chủ' : 'Mở thư mục làm việc') + '</button><button class="nut" type="button" data-may="dang-xuat">Đăng xuất</button><button class="nut" type="button" data-may="dung">Thoát Bàn Việc</button><a class="nut" href="/cu" style="text-decoration:none;color:inherit">Sơ đồ văn phòng (giao diện cũ)</a></p>');
}
/* ---------- B35: duyệt tài liệu và sổ ai lấy tài liệu nào. Chỉ bàn máy chủ cho quyền mới có khoá duyet trong /api/state;
   duyệt hay trả lại chỉ gửi phiếu (mã tệp, mã băm máy chủ đưa), máy chủ xét lại quyền rồi ghi sổ. Không đổi gì trên Drive. ---------- */
const sl = { ban: '', ngay: '', ten: '' }, CACH = { 'tu-dong': 'Tự động', 'duoc-duyet': 'Được duyệt', link: 'Theo link' };
const ngayIso = (t) => { const d = new Date(t * 1000); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); };
function veDuyet() {
  const d = T.duyet, m = $('#m-duyet');
  if (!d) { if (m.dataset.co !== '0') { m.dataset.co = '0'; m.innerHTML = '<div class="tam kinh"><h1 class="ten-hs">Duyệt tài liệu</h1><p class="muted" style="margin-top:8px">Bàn này không được giao duyệt tài liệu.</p></div>'; } return; }
  if (m.dataset.co !== '1') { m.dataset.co = '1'; m.innerHTML = '<div class="tam kinh"><h1 class="ten-hs">Duyệt tài liệu</h1><p class="muted" style="margin-top:8px;max-width:48em">Tài liệu các bàn đặt trong ngăn 2_ChoDuyet. Duyệt hay trả lại chỉ ghi vào sổ của máy chủ; tệp trên Drive không đổi chỗ.</p>' +
    '<div class="kho-ds" id="dv-ds"></div><div class="kho-ds" id="dv-tra"></div><div class="kho-ds"><h2>Ai lấy tài liệu nào</h2><form id="sl-f" autocomplete="off" style="display:flex;gap:10px;flex-wrap:wrap;margin:8px 0">' +
    '<select class="o-nhap" id="sl-ban" aria-label="Lọc theo bàn" style="margin:0;max-width:200px"></select><input class="o-nhap" id="sl-ngay" type="date" aria-label="Lọc theo ngày" style="margin:0;max-width:180px"><input class="o-nhap" id="sl-ten" placeholder="Tên tệp" aria-label="Lọc theo tên tệp" style="margin:0;flex:1;min-width:160px"></form><div id="sl-ds"></div></div></div>'; }
  const dong2 = (l) => '<span class="' + (l[0] === '+' ? 'dv-them' : l[0] === '-' ? 'dv-bot' : '') + '">' + esc(l) + '</span>';
  dat('#dv-ds', '<h2>Chờ duyệt (' + d.ds.length + ')</h2>' + (d.ds.length ? d.ds.map((x) => '<details class="dv"><summary><b>' + esc(x.ten) + '</b> <span class="muted">bàn ' + esc(x.ban) + ', bản ' + esc(x.n) + ', chờ từ ' + ngay(x.tu) +
      (x.kq ? ', ' + (x.kq.q === 'duyet' ? 'đã duyệt' : 'đã trả lại') + ' (' + esc(x.kq.ai) + ')' : '') + '</span></summary>' +
    ((x.xem || []).length ? '<h3>Xem trước</h3><pre class="dv-chu">' + x.xem.map(esc).join('\n') + '</pre>' : '<p class="muted">Không xem trước được loại tệp này; mở bản trên Drive để xem.</p>') +
    ((x.khac || []).length ? '<h3>Khác bản trước</h3><pre class="dv-chu">' + x.khac.map(dong2).join('\n') + '</pre>' : '') +
    '<div class="hang" style="display:flex;gap:10px;flex-wrap:wrap;margin-top:8px"><button class="nut chinh" type="button" data-dv="duyet" data-dv-tep="' + esc(x.tep) + '" data-dv-sha="' + esc(x.sha) + '">Duyệt</button>' +
    '<input class="o-nhap dv-ly" maxlength="300" placeholder="Lý do trả lại" aria-label="Lý do trả lại ' + esc(x.ten) + '" style="margin:0;flex:1;min-width:200px"><button class="nut" type="button" data-dv="tra" data-dv-tep="' + esc(x.tep) + '" data-dv-sha="' + esc(x.sha) + '">Trả lại</button></div></details>').join('')
    : '<p class="muted" style="padding:8px 0">Không có tài liệu nào đang chờ duyệt.</p>'));
  dat('#dv-tra', (d.tra || []).length ? '<h2>Phiếu vừa gửi</h2>' + d.tra.slice(0, 5).map((x) => dong(x.tt === 'nhan' ? 'Máy chủ đã ghi' : 'Máy chủ không nhận', esc(x.loi || x.ma))).join('') : '');
  const bs = Array.from(new Set((d.so_lay || []).map((x) => x.ban))).sort(), sb = $('#sl-ban'), kb = JSON.stringify(bs);
  if (sb.dataset.k !== kb) { sb.dataset.k = kb; sb.innerHTML = '<option value="">Mọi bàn</option>' + bs.map((b) => '<option' + (b === sl.ban ? ' selected' : '') + '>' + esc(b) + '</option>').join(''); }
  const ds = (d.so_lay || []).filter((x) => (!sl.ban || x.ban === sl.ban) && (!sl.ngay || ngayIso(x.luc) === sl.ngay) && (!sl.ten || kd(x.ten).includes(kd(sl.ten))));
  dat('#sl-ds', ds.length ? ds.slice(0, 200).map((x) => dong(esc(x.ten), esc(x.ban) + ', ' + gioPhut(x.luc) + ' ' + ngay(x.luc) + ', ' + esc(CACH[x.cach] || x.cach))).join('') : '<p class="muted" style="padding:8px 0">Chưa có lượt lấy nào khớp.</p>');
}
async function bamDuyet(b) {
  const tra = b.dataset.dv === 'tra', o = b.closest('.hang').querySelector('.dv-ly'), ly = o ? o.value.trim() : '';
  if (tra && ly.length < 3) { bao('Ghi lý do trả lại, ít nhất 3 ký tự.'); if (o) o.focus(); return; }
  b.disabled = true; const j = await post('/api/duyet', { lenh: b.dataset.dv, tep: b.dataset.dvTep, sha: b.dataset.dvSha, ly }); b.disabled = false;
  if (j.loi) return bao(j.loi);
  bao(tra ? 'Đã gửi phiếu trả lại. Máy chủ ghi sổ trong ít phút.' : 'Đã gửi phiếu duyệt. Máy chủ ghi sổ trong ít phút.'); khoaVe = ''; tai();
}
const MAN_DONG = { gui: veGui, xoa: veXoa, may: veMay, duyet: veDuyet };
async function bamThem(q) {                                    // các nút của ba màn trên; trả true khi đã xử lý
  let b; const xong = async (j, loi) => { if (j.loi) { bao(j.loi); return true; } if (loi) bao(loi); khoaVe = ''; await tai(); return true; };
  if ((b = q('[data-hg]'))) { if (b.dataset.hg === 'gui' && b.dataset.giu && !confirm('Lượt này có ' + b.dataset.giu + '. Chắc là gửi hết lên máy chủ?')) return true;
    b.disabled = true; const j = await post('/api/hop-gui', { lam: b.dataset.hg }); b.disabled = false; return xong(j, b.dataset.hg === 'gui' ? (j.so ? 'Đã gửi ' + j.so + ' file. File lên máy chủ trong ít phút.' : 'Không có file nào để gửi.') : ''); }
  if ((b = q('[data-hg-rut]'))) { if (!confirm('Rút lại “' + b.dataset.hgRut + '”? Máy chủ sẽ thu hồi bản của lần gửi này.')) return true; return xong(await post('/api/hop-gui', { lam: 'rut', ten: b.dataset.hgRut }), 'Đã gửi yêu cầu rút lại. File của bạn chỉ cất đi khi máy chủ xác nhận đã thu hồi.'); }
  if ((b = q('[data-ll-ban]'))) { xoaMo = xoaMo === b.dataset.llBan ? '' : b.dataset.llBan; veXoa(); return true; }
  if ((b = q('[data-ll]'))) { b.disabled = true; return xong(await post('/api/lay-lai', Object.assign({ bao: b.dataset.ll, duong: b.dataset.duong }, b.dataset.may ? { may: true } : {}, b.dataset.ban ? { ban: +b.dataset.ban } : {})), 'Đã xin máy chủ lấy lại file.'); }
  if ((b = q('[data-ll-loat]'))) return xong(await post('/api/lay-lai', { loat: b.dataset.llLoat }), 'Đã xin máy chủ lấy lại cả loạt.');
  if (q('[data-ll-tat]')) { if (!confirm('Lấy lại tất cả file đã xoá?')) return true; return xong(await post('/api/lay-lai', { tat_ca: true }), 'Đã xin máy chủ lấy lại tất cả.'); }
  if ((b = q('[data-dr]'))) { b.disabled = true; const j = await post('/api/drive', { lam: b.dataset.dr }); b.disabled = false; return xong(j); }
  if ((b = q('[data-dr-chu]'))) return xong(await post('/api/drive', { lam: 'chon', chu: b.dataset.drChu, lay: b.dataset.drLay === '1' }));
  if ((b = q('[data-dr-link]'))) return xong(await post('/api/drive', { lam: 'link', url: b.dataset.drLink, lay: false }));
  if ((b = q('[data-may]'))) { const k = b.dataset.may;
    if (k === 'mo') { const j = await post('/api/mo', { noi: 'lam' }); if (j.loi) bao(j.loi); return true; }
    if (k === 'dang-xuat') { await post('/api/dang-xuat', {}); location.replace('/'); return true; }
    if (k === 'dung' && confirm('Thoát Bàn Việc? Máy này sẽ thôi giữ tạm file và trợ lý thôi nhận việc cho tới khi mở lại Bàn Việc. Google Drive trên máy và file đã lưu vẫn đồng bộ như thường.')) { await post('/api/dung', {}); bao('Bàn Việc đã thoát. Mở lại Bàn Việc khi cần, như lúc bật máy.'); }
    return true; }
  return false;
}
document.addEventListener('change', async (e) => {
  if (e.target.id === 'gui-chon') { const ds = Array.prototype.slice.call(e.target.files).map((f) => ({ f, duong: '' })); e.target.value = ''; if (ds.length) thaGui(ds); }
  if (e.target.id === 'hg-tu') { const j = await post('/api/hop-gui', { lam: 'tu_gui', bat: e.target.checked }); if (j.loi) bao(j.loi); khoaVe = ''; tai(); }
});
['dragenter', 'dragover'].forEach((k) => document.addEventListener(k, (e) => { if (man === 'gui') { e.preventDefault(); const t = $('#gui-tha'); if (t) t.classList.add('tren'); } }));
document.addEventListener('dragleave', () => { const t = $('#gui-tha'); if (t) t.classList.remove('tren'); });
document.addEventListener('drop', async (e) => {
  if (man !== 'gui') return; e.preventDefault(); const t = $('#gui-tha'); if (t) t.classList.remove('tren');
  const dt = e.dataTransfer, en = dt.items ? Array.prototype.map.call(dt.items, (i) => (i.webkitGetAsEntry ? i.webkitGetAsEntry() : null)).filter(Boolean) : [];
  if (!en.length) return thaGui(Array.prototype.slice.call(dt.files || []).map((f) => ({ f, duong: '' })));
  const ra = [], baoRong = []; for (const x of en) { const n = await thaMo(x, ra, 0); if (x.isDirectory && !n) baoRong.push({ ten: x.name, loi: 'Thư mục không có file nào.' }); } thaGui(ra, baoRong);
});

/* ---------- 2. màn của một hồ sơ ---------- */
let hoVe = '';                                                  // hồ sơ vẽ lần trước: lần đầu vẽ một hồ sơ thì mục Gắn thêm file mở sẵn khi hồ sơ chưa có file
function veHo() {
  const h = hs(ho); if (!h) return; const cu = $('#m-ho .ct'), cuon = cu ? cu.scrollTop : 0, dt = cu && cu.querySelector('details');
  const moGan = hoVe === h.ma && dt ? dt.open : !(h.tep.length + h.duyet.length); hoVe = h.ma;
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
    (t.kq ? '<p class="ghi">' + esc((t.kq.q === 'duyet' ? 'Bản ' + t.kq.n + ' đã được ' + t.kq.ai + ' duyệt ' : 'Bản ' + t.kq.n + ' bị ' + t.kq.ai + ' trả lại ') + ngay(t.kq.luc) + (t.kq.ly ? '. Lý do: ' + t.kq.ly : '.')) + '</p>' : '') +
    '<div class="hang">' + (t.o === 'mat' ? '' : '<button class="nut chinh" data-lenh="mo-drive" data-tep="' + esc(t.ma) + '">Mở trên Drive</button>') + (t.o === 'cho' ? '<button class="nut" data-hoi="nhac">Soạn tin nhắc người duyệt</button>' : '') + '<button class="nut" data-lenh="go" data-tep="' + esc(t.ma) + '">Gỡ khỏi hồ sơ</button></div>' +
    '<p class="ghi">Muốn đổi trạng thái thì kéo file sang ngăn khác trên Drive. Máy chủ chỉ đọc Drive, và Bàn Việc tự cập nhật sau lượt lấy kế tiếp (15 phút một lần).' + (t.o === 'xong' && h.kieu === 'duyet' ? ' Đã xong là việc của bạn đã xong, chưa phải đã duyệt.' : '') + '</p>';
}

/* ---------- 3. trợ lý theo ngữ cảnh: chỉ tính trên dữ liệu của bàn ---------- */
const hsNc = () => (man === 'ho' ? hs(ho) : H.ho[0]);
function tenNc() { const h = hsNc(); return (man !== 'nay' && man !== 'ho') || !h ? 'Đang xem: các hồ sơ của bạn' : 'Đang xem: ' + h.ma + ' ' + h.ten; }
const moiTep = () => H.ho.reduce((a, h) => a.concat(h.tep.map((t) => Object.assign({ hs: h.ma }, t))), []).concat(H.le);
const GOI = {
  ho: [['vuong', 'Hồ sơ này đang vướng ở đâu?', CANH], ['hl', 'Bản nào đang có hiệu lực?', '<path d="M12 4v16M5 8h14M5 8l-2.500 6a3 3 0 005 0zM19 8l-2.500 6a3 3 0 005 0zM8 20h8"/>'], ['nhac', 'Soạn tin nhắc người duyệt', HOI], ['tom', 'Tóm tắt hồ sơ này', TAI]],
  viec: [['vuong', 'Hồ sơ này đang vướng ở đâu?', CANH], ['tom', 'Tóm tắt hồ sơ này', TAI]],
  ds: [['truoc', 'Hôm nay tôi nên làm gì trước?', TICH], ['lau', 'File nào chờ duyệt lâu nhất?', DONG_HO]],
};
const nutHs = (ma) => '<div class="hang"><button class="nut nho chinh" data-ho="' + ma + '">Mở ' + ma + '</button></div>';
const TRA = {
  chuong: () => (H.nhac.length ? H.nhac.slice(0, 10).map((n) => '<p><b>' + esc(tenTheoMa(n.ma) || 'Một file trên Drive') + '</b> <span class="muted">' + esc(NHAC[n.loai] || '') + '</span><br>' + esc(n.cau || NHAC[n.loai] || '') +
    '</p><div class="hang"><button class="nut nho chinh" data-lenh="mo-drive" data-tep="' + esc(n.ma) + '">Mở file trên Drive</button></div>').join('') + (H.nhac.length > 10 ? '<p class="muted">Còn ' + (H.nhac.length - 10) + ' lời nhắc nữa</p>' : '') : 'Không có việc nào cần xử lý.'),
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
  moTroLy(true, true); const ds = $('#cl-ds'), cau = ma === 'chuong' ? 'Những việc cần xử lý' : (GOI.ho.concat(GOI.ds).find((g) => g[0] === ma) || [0, ''])[1];
  const khoi = '<div class="hoi-toi">' + esc(cau) + '</div><div class="tra">' + (TRA[ma] ? TRA[ma]() : '') + '</div>';
  if (ma === 'chuong') {                                         // bấm chuông lần nữa: thay danh sách cũ bằng danh sách mới, không xếp chồng
    ds.innerHTML = ds.innerHTML.replace(/<!--chuong-->[\s\S]*?<!--\/chuong-->/g, ''); ds.insertAdjacentHTML('beforeend', '<!--chuong-->' + khoi + '<!--/chuong-->');
  } else ds.insertAdjacentHTML('beforeend', khoi);
  ds.scrollTop = ds.scrollHeight;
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
async function loDrive(b) {                                     // nút của thẻ Chuẩn bị máy làm việc: chỉ gửi tên lệnh, Bàn Việc tự biết mở gì
  const l = b.dataset.ld; if (!LD_LENH.includes(l)) return;
  b.disabled = true; const j = await post('/api/lo-drive', { lenh: l }); b.disabled = false;
  if (l === 'tao-gmail' && !j.loi) tkTao = true;               // trang Google đã mở: hiện ba dòng hướng dẫn và nút Tôi đã tạo xong
  if (j.loi) bao(j.loi); khoaVe = ''; await tai();
}
async function lenh(b) {
  const l = b.dataset.lenh, tep = b.dataset.tep;
  if (l === 'mo-drive') { const j = await gui({ lenh: l, tep }); if (!j) return;
    const n = b.dataset.nhac ? H.nhac.find((x) => x.ma === tep) : null;   // nút Sửa của một lời nhắc: nhắc lại cần sửa gì
    bao(n && (n.cau || NHAC[n.loai]) ? n.cau || NHAC[n.loai] : 'Đã mở file trong trình duyệt.'); return; }
  if (l === 'lay') { b.disabled = true; const j = await gui({ lenh: l, tep }); if (!j) { b.disabled = false; return; } bao('Đã xin máy chủ. File sẽ về thư mục Tài liệu nhận của bạn.');
    for (let i = 0; i < 14; i++) { await new Promise((r) => setTimeout(r, 2500)); let t = {}; try { t = await (await fetch('/api/tra?ma=' + encodeURIComponent(j.ma), { cache: 'no-store' })).json(); } catch (e) { /* thử lại ở vòng sau */ } if (t.chinh) { bao(t.chinh); break; } } return; }
  if (l === 'gan' || l === 'go' || l === 'bo-goi') { const j = await gui({ lenh: l, hs: ho, tep }); if (j) bao(l === 'gan' ? 'Đã gắn vào hồ sơ ' + ho + '.' : l === 'go' ? 'Đã gỡ khỏi hồ sơ. File trên Drive không đổi gì.' : 'Sẽ không gợi ý file này cho hồ sơ ' + ho + ' nữa.'); }
}
document.addEventListener('click', (e) => {
  const q = (s) => e.target.closest(s); let b;
  if (q('#cua-cn')) return cuaCapNhat();
  if (!q('#them') && !q('#nut-them')) $('#them').classList.remove('mo');
  if (!q('#thanh')) $('#kq').classList.remove('mo');
  if (q('[data-hg],[data-hg-rut],[data-ll],[data-ll-ban],[data-ll-loat],[data-ll-tat],[data-dr],[data-dr-chu],[data-dr-link],[data-may]')) return bamThem(q);
  if ((b = q('[data-dv]'))) return bamDuyet(b);
  if ((b = q('[data-ld]'))) return loDrive(b);
  if ((b = q('[data-cl]'))) return clBam(b);
  if (q('[data-cl-the]')) { clThe = true; veClaude(); return mo('nay'); }    // tạm cất màn Claude để chuẩn bị máy (thẻ Drive ở Hôm nay)
  if (q('[data-cl-ve]')) { clThe = false; return veClaude(); }
  if ((b = q('[data-tk]'))) return tkBam(b);
  if (q('[data-moi]')) { daHieu = T.phien_ban; $('#moi-ban').hidden = true; return post('/api/da-hieu', {}); }   // Đã hiểu: không nhắc lại bản này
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
  if (q('#chuong')) return hoi('chuong');
  if (q('#nut-claude')) return moTroLy(true, !$('#claude').classList.contains('rong') || $('#claude').classList.contains('an'));
  if (q('#cl-rong')) return moTroLy(true, !$('#claude').classList.contains('rong'));
  if (q('#cl-dong')) return moTroLy(false);
  if (q('#nut-them')) { const m = $('#them').classList.toggle('mo'); return $('#nut-them').setAttribute('aria-expanded', m); }
  if (q('#chep')) { const s = $('#tin-nhac').textContent; (navigator.clipboard ? navigator.clipboard.writeText(s) : Promise.reject()).then(() => bao('Đã chép tin nhắn.'), () => bao('Không chép được. Bôi đen tin nhắn rồi chép tay.')); }
});
document.addEventListener('input', (e) => { if (/^cua-/.test(e.target.id || '')) $('#cua-loi').hidden = true; if (/^sl-/.test(e.target.id || '')) { sl[e.target.id.slice(3)] = e.target.value; veDuyet(); } if (e.target.id === 'kho-o') kho.q = e.target.value; if (e.target.id === 'hs-ten') nhap.ten = e.target.value; if (e.target.name === 'kieu') nhap.kieu = e.target.value; });
document.addEventListener('submit', async (e) => {
  if (e.target.id === 'cua-f') { e.preventDefault(); return cuaGui(); }
  if (e.target.id === 'sl-f') return e.preventDefault();
  if (e.target.id === 'gy-f') { e.preventDefault(); const o = $('#gy-nd'), j = await post('/api/gop-y', { loai: $('#gy-loai').value, noi_dung: o.value }); if (j.loi) return bao(j.loi); o.value = ''; bao('Đã gửi. Người điều hành sẽ thấy trên trang điều hành sau vài chục giây.'); khoaVe = ''; return tai(); }
  if (e.target.id === 'dr-lk-f') { e.preventDefault(); const j = await post('/api/drive', { lam: 'link', url: $('#dr-lk-o').value.trim(), lay: true }); if (j.loi) return bao(j.loi); khoaVe = ''; return tai(); }
  if (e.target.id === 'chung-f') { e.preventDefault(); const j = await post('/api/chon-chung', { duong: $('#chung-o').value }); if (j.loi) return bao(j.loi); bao('Đã ghi chỗ thư mục Chung.'); khoaVe = ''; return tai(); }
  if (e.target.id === 'kho-f') { e.preventDefault(); const v = $('#kho-o').value.trim(); kho.q = v; kho.vua = ''; if (v.length < 2) { kho.lop = 'xau'; kho.loi = 'Viết tên khách, số hợp đồng hoặc tên file cần lấy.'; return veKho(); } return khoGui({ hoi: v }); }
  if (e.target.id !== 'hs-moi') return; e.preventDefault(); if (document.activeElement) document.activeElement.blur();
  const j = await gui({ lenh: 'mo', ten: nhap.ten, kieu: nhap.kieu }); if (!j) return; nhap = { ten: '', kieu: 'duyet' }; bao('Đã mở hồ sơ ' + j.ma + '. Gắn file vào ở mục “Gắn thêm file”.'); mo('ho', j.ma);
});
addEventListener('keydown', (e) => { if (e.key !== 'Escape') return; if ($('#kq').classList.contains('mo')) $('#kq').classList.remove('mo'); else if ($('#claude').classList.contains('rong')) moTroLy(man === 'nay', false); });
addEventListener('pointermove', (e) => { window.lech3d = { x: e.clientX / innerWidth - 0.5, y: e.clientY / innerHeight - 0.5 }; });
window.lechKhung = () => 0; window.lechDoc = () => 0; window.chonVung = window.sangNhan = function () {}; window.baoMuc = function () {};
try { sessionStorage.removeItem('gd-moi'); } catch (e) { /* không có sessionStorage thì thôi */ }
moTroLy(true, false); if (window.bayToi) window.bayToi('vp', true);
setInterval(() => { if (claudeNhanh(T.claude)) tai(); }, 2000);   // đang cài hay đang chặn: hỏi 2 giây một lần
tai(); setInterval(tai, 5000);
})();
