/* Khung trang mới của Bàn Việc (M01), dòng báo (M23), lời gọi Bàn Việc trên máy này.
   Hỏi /api/state 5 giây một lần; chỉ dựng lại khi dữ liệu đổi. Chữ động chỉ đặt qua textContent. Mở màn theo #man=, không đọc tham số trang.
   Cảnh 3D (canh.js) chỉ bật sau khi khung và thao tác đã xong. */
(function () {
  'use strict';
  var BV = window.BV = window.BV || {};
  var $ = function (o) { return document.querySelector('[data-o="' + o + '"]'); };
  var goc = document.documentElement;

  /* ---------- dòng báo M23 ---------- */
  var henBao = 0;
  BV.bao = function (chu, loi) {
    var b = $('bao');
    b.textContent = chu || '';
    if (loi) b.dataset.loai = 'loi'; else delete b.dataset.loai;
    b.classList.toggle('mo', !!chu);
    clearTimeout(henBao);
    if (chu) henBao = setTimeout(function () { b.classList.remove('mo'); }, 4200);
  };

  /* Lời của Bàn Việc có thể kèm đường dẫn trên máy ("… Thư mục: C:\…"): bỏ phần đó, người đọc không cần (FR-022). */
  var loiDoc = function (s) { return String(s).replace(/\s*[^.:!?]*:\s*(?:[A-Za-z]:[\\/]|\\\\|\/)\S.*$/, '').trim(); };

  /* Lời gọi trần: trả lời JSON của Bàn Việc, null khi không gọi được. Màn khoá, màn cập nhật tự bày lời của chúng. */
  BV.goi = function (duong, than) {
    return fetch(duong, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Tram': '1' }, body: JSON.stringify(than || {}) })
      .then(function (r) { return r.json(); })
      .then(null, function () { return null; });
  };
  BV.post = function (duong, than) {
    return BV.goi(duong, than).then(function (j) {
      if (!j) {
        BV.bao('Không gọi được Bàn Việc trên máy này. Thử lại sau vài giây.', true);
        return null;
      }
      if (j.loi) {
        BV.bao(loiDoc(j.loi), true);
        if (j.khoa) location.reload();
        else if (j.cap_nhat) BV.ui.tai();      // có bản mới: hỏi lại để màn cập nhật hiện
        return null;
      }
      BV.ui.tai();
      return j;
    });
  };

  /* ---------- mở màn theo #man= ---------- */
  var nav = document.querySelector('aside.ben nav');
  var manDang = '';
  function mo(ten, doiTieuDiem) {
    var khoa = goc.dataset.khoa !== undefined;      // chưa đăng nhập: chỉ có màn khoá; đã vào thì không mở được màn khoá
    ten = khoa ? 'khoa' : ten || manTrenDuong();
    if (!khoa && ten === 'khoa') ten = 'hom-nay';
    var sec = document.querySelector('[data-man="' + ten + '"]') || document.querySelector('[data-man="hom-nay"]');
    ten = sec.dataset.man;
    [].forEach.call(document.querySelectorAll('[data-man]'), function (m) { m.hidden = m !== sec; });
    [].forEach.call(nav.querySelectorAll('a[data-den]'), function (a) {
      if (a.dataset.den === ten && !a.hidden) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
    });
    var h = sec.querySelector('h1');
    $('ten-man').textContent = h ? h.textContent : '';
    if (doiTieuDiem && h) h.focus();
    if (ten !== manDang && BV.canh && BV.canh.datMan) BV.canh.datMan(ten);
    manDang = ten;
  }
  var manTrenDuong = function () { var m = /^#man=([a-z-]+)$/.exec(location.hash); return m ? m[1] : 'hom-nay'; };
  window.addEventListener('hashchange', function () { mo(manTrenDuong(), true); });
  nav.addEventListener('click', function (e) {
    var a = e.target.closest('a[data-den]');
    if (a && a.getAttribute('href') === location.hash) mo(manTrenDuong(), true);   // bấm lại mục đang mở: không có hashchange
  });
  nav.addEventListener('keydown', function (e) {
    var k = { ArrowDown: 1, ArrowUp: -1, Home: 'dau', End: 'cuoi' }[e.key];
    if (!k || !e.target.matches('a')) return;
    var ds = [].filter.call(nav.querySelectorAll('a'), function (a) { return !a.hidden; }), i = ds.indexOf(e.target);
    var j = k === 'dau' ? 0 : k === 'cuoi' ? ds.length - 1 : Math.min(ds.length - 1, Math.max(0, i + k));
    e.preventDefault();
    ds[j].focus();
  });

  /* ---------- bảng chuông ---------- */
  var chuong = $('chuong'), bang = $('bang-chuong');
  function moBang(m) {
    bang.classList.toggle('mo', m);
    chuong.setAttribute('aria-expanded', String(m));
  }
  chuong.addEventListener('click', function () { moBang(!bang.classList.contains('mo')); });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && bang.classList.contains('mo')) { moBang(false); chuong.focus(); }
  });
  document.addEventListener('click', function (e) {
    if (bang.classList.contains('mo') && !e.target.closest('.noi-o')) moBang(false);
  });
  $('mo-thu-muc').addEventListener('click', function () { BV.post('/api/lo-drive', { lenh: 'mo-thu-muc' }); });

  /* ---------- vẽ khung ---------- */
  var NHAC = { cho: 'Chờ duyệt quá 3 ngày', ten: 'Chưa đặt tên đúng luật', ngan: 'Nằm ngoài ba ngăn' };
  var MAY_CHU = { noi: ['đang nối', 'tot'], mat: ['mất kết nối', 'loi'] };
  var DRIVE = { chua: 'chưa chuẩn bị', dang: 'đang chuẩn bị', 'chua-thay': 'chưa thấy thư mục bàn', 'san-sang': 'sẵn sàng' };
  var hai = function (n) { return (n < 10 ? '0' : '') + n; };
  var dat = function (o, chu) { var e = $(o); if (e.textContent !== chu) e.textContent = chu; return e; };
  var khoaVe = '';

  function ve(s) {
    var t = (s && s.tram) || {}, hs = t.ho_so || {}, noi = t.noi || {}, ld = t.lo_drive && DRIVE[t.lo_drive.tt] ? t.lo_drive : null;
    var quyen = (t.khoa && t.khoa.quyen) || [], keToan = quyen.indexOf('ke-toan') >= 0, nhac = hs.nhac || [];
    var viec = t.viec || {}, soViec = ((viec.cho || {}).so || 0) + ((viec.lam || {}).so || 0), hom = new Date();
    BV.ui.s = s;
    BV.ui.moc.forEach(function (f) { try { f(s); } catch (e) { /* một màn hỏng không chặn khung */ } });   // màn khoá, cập nhật, Chuẩn bị máy: mỗi màn tự so khoá vẽ của nó
    var k =JSON.stringify([s.cong_khai ? s.org : '', t.ten, t.phien_ban, t.phien_ban_thu, t.nguoi_dung, noi.tt, t.may_chu_luc, quyen, ld && [ld.tt, ld.buoc],
      nhac, !!hs.co_drive, !!(t.an_giang && t.an_giang.duoc), soViec, (t.van_de || []).length, hom.toDateString()]);
    if (k === khoaVe) return;
    khoaVe = k;
    BV.ui.lanVe++;

    var cty = s.cong_khai && s.org ? String(s.org) : '';
    dat('cong-ty', cty);
    document.title = 'Bàn Việc' + (cty ? ' · ' + cty : '');
    dat('ban', 'Bàn ' + (t.ten || '') + ' · bản ' + (t.phien_ban || ''));
    var ten = String(t.nguoi_dung || '');
    dat('nguoi', ten);
    dat('vt', ten.trim().charAt(0).toUpperCase());
    dat('ngay', hom.toLocaleDateString('vi-VN', { weekday: 'long' }) + ', ' + hai(hom.getDate()) + '/' + hai(hom.getMonth() + 1) + '/' + hom.getFullYear());

    var mc = MAY_CHU[noi.tt] || ['không rõ', 'canh'];
    dat('may-chu', 'Máy chủ: ' + mc[0]);
    $('cham-may-chu').className = 'cham ' + mc[1];
    $('may-chu-yen').hidden = noi.tt === 'noi';
    var dr = ld ? (ld.buoc === 'chua-du-ngan' ? 'thư mục bàn chưa đủ ngăn' : DRIVE[ld.tt]) : hs.co_drive ? 'máy chủ đã gửi' : 'chưa có dữ liệu';
    dat('drive', 'Drive: ' + dr);
    $('cham-drive').className = 'cham ' + (ld ? (ld.tt === 'san-sang' ? 'tot' : ld.tt === 'dang' ? '' : 'canh') : hs.co_drive ? 'tot' : '');
    $('mo-thu-muc').hidden = !(ld && ld.tt === 'san-sang');
    var luc = Number(t.may_chu_luc) || 0, dl = new Date(luc * 1000);
    dat('may-chu-luc', luc ? 'Máy chủ ghi lúc ' + hai(dl.getHours()) + ':' + hai(dl.getMinutes()) + ' ' +
      (dl.toDateString() === hom.toDateString() ? 'hôm nay' : hai(dl.getDate()) + '/' + hai(dl.getMonth() + 1)) : '').hidden = !luc;

    [].forEach.call(nav.querySelectorAll('a[data-chi]'), function (a) {
      var c = a.dataset.chi;
      a.hidden = c === 'ke-toan' ? !keToan : c === 'van-phong' ? keToan : !(t.an_giang && t.an_giang.duoc);
    });
    nav.querySelector('[data-dem="viec-giao"]').textContent = soViec ? String(soViec) : '';
    nav.querySelector('[data-dem="may"]').textContent = noi.tt !== 'noi' || (t.van_de || []).length ? '!' : '';

    var so = $('so-nhac');
    so.textContent = nhac.length ? String(nhac.length) : '';
    so.hidden = !nhac.length;
    chuong.setAttribute('aria-label', nhac.length ? 'Cần bạn xem ' + nhac.length + ' việc' : 'Thông báo');
    var ds = $('ds-nhac');
    ds.textContent = '';
    if (!nhac.length) {
      var p = document.createElement('p');
      p.className = 'phu';
      p.textContent = 'Không có việc nào cần xử lý.';
      ds.appendChild(p);
    }
    nhac.slice(0, 10).forEach(function (n) {
      var d = document.createElement('p'), b = document.createElement('b'), sp = document.createElement('span');
      d.className = 'tb';
      b.textContent = (n && n.ten) || 'Một file trên Drive';
      sp.textContent = (n && (NHAC[n.loai] || n.cau)) || '';
      d.appendChild(b);
      d.appendChild(sp);
      ds.appendChild(d);
    });
    mo(manDang || manTrenDuong(), false);
  }

  /* ---------- hỏi Bàn Việc ---------- */
  var truoc = null;
  function tai() {
    return fetch('/api/state', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (s) {
      var t = (s && s.tram) || {}, khoa = !!(t.khoa && t.khoa.can);
      if (truoc && (truoc.khoa !== khoa || truoc.ban !== t.phien_ban)) { location.reload(); return; }   // vừa khoá hay vừa lên bản: tải lại cùng trang
      truoc = { khoa: khoa, ban: t.phien_ban };
      ve(s);
    }, function () {
      dat('may-chu', 'Bàn Việc trên máy này không trả lời');
      $('cham-may-chu').className = 'cham loi';
      $('may-chu-yen').hidden = true;
      khoaVe = '';
    });
  }
  BV.ui = { s: null, lanVe: 0, chuKy: 5000, tai: tai, ve: ve, mo: mo, moc: BV.moc || [] };

  /* ---------- giảm chuyển động: theo hệ điều hành, đổi giữa chừng cũng theo ---------- */
  var giam = window.matchMedia ? matchMedia('(prefers-reduced-motion: reduce)') : null;
  function datGiam() {
    var g = !!(giam && giam.matches);
    if (g) goc.dataset.giam = ''; else delete goc.dataset.giam;
    if (BV.canh && BV.canh.datGiam) BV.canh.datGiam(g);
  }
  if (giam && giam.addEventListener) giam.addEventListener('change', datGiam);
  datGiam();

  mo(manTrenDuong(), false);
  tai();
  setInterval(tai, BV.ui.chuKy);
  try { if (BV.canh && BV.canh.bat) BV.canh.bat(document.querySelector('[data-o3d="tu"]')); } catch (e) { goc.dataset.khong3d = 'loi'; }
})();
