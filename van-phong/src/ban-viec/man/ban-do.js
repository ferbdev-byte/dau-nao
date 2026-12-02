/* Bản đồ của bàn ở màn Hôm nay (B24-DNA, specs/028 plan.md mục "B24-DNA"; lệnh anh Cường 03/12/2026 04:46, 05:03).
   Tâm là trợ lý của bàn (đám mây hạt ấm), sáu nút là sáu nhóm việc, mỗi tia một việc hay một file THẬT của nhóm (trần 14), không số bịa.
   Dữ liệu chỉ từ /api/state có sẵn (BV.ui.s, BV.hs.H()); không gọi /api mới. Canvas 2D (không cần WebGL) nằm dưới thẻ nhóm HTML, không nhận chuột.
   Một vòng requestAnimationFrame, chỉ chạy khi khối trong khung nhìn và tab đang hiện. Tự hạ: giảm chuyển động thì không chạy vòng (vẽ một khung khi
   dữ liệu đổi hay rê chuột); dưới 30 khung/giây suốt 2 giây thì bớt hạt, thôi trôi, dừng vòng; máy ≤ 2 nhân thì bớt hạt, thôi trôi từ đầu.
   Lỗi vẽ thì hiện lời trong khối và ghi console, không rơi về giao diện cũ. Chữ động chỉ textContent (BV.el). */
(function () {
  'use strict';
  var BV = window.BV, el = BV.el, G = BV.gio;
  var khoi = document.querySelector('[data-man="hom-nay"] [data-o="ban-do"]');
  if (!khoi) return;
  var $ = function (o) { return khoi.querySelector('[data-o="' + o + '"]'); };
  var san = $('bd-san'), cv = san.querySelector('canvas'), cx = cv.getContext('2d');
  var NHOM = [
    { ma: 'ho', ten: 'Hồ sơ', man: 'ho-so' }, { ma: 'drive', ten: 'Drive của tôi', man: 'de-file' }, { ma: 'gui', ten: 'Gửi file lên máy chủ', man: 'gui' },
    { ma: 'nhan', ten: 'Đã lấy về', man: 'kho' }, { ma: 'viec', ten: 'Việc được giao', man: 'viec-giao' }, { ma: 'duyet', ten: 'Đã duyệt', man: 'ho-so' }];
  var GOC = [-130, 180, 130, -50, 0, 50];          // độ; ba nhóm đầu bên trái (trên xuống), ba nhóm sau bên phải, khớp thứ tự thẻ
  var TRAN = 14, TU_LAN = 5000, DONG = 1000, PHONG = 700, DEM = 600, KHOI = 3000, HOI = 30000;
  var nhe = (navigator.hardwareConcurrency || 4) <= 2;
  var st = { nhom: [], chay: false, ha: false, giam: false, xin: 0, khung: 0, focus: -1, zoom: 0, loi: '' };
  var M = null, quang = null, hat = [], chuNen = [], khoa = '', nkCu = null;
  var W = 0, H = 0, dpr = 1, C = { x: 0, y: 0 }, R = 60, id = 0, thay = !window.IntersectionObserver;
  var re = false, tDoi = null, tFocus = 0, tCuoi = 0, dongSang = -1, zTu = 0, zDen = 0, zT0 = null, zNhom = -1, fps = { t0: 0, n: 0, truoc: 0, bat: 0 }, tHoi = 0;
  var mq = window.matchMedia ? matchMedia('(prefers-reduced-motion: reduce)') : null;
  var laGiam = function () { return document.documentElement.hasAttribute('data-giam') || !!(mq && mq.matches); };
  var tinh = function () { return st.giam || st.ha; };

  function hong(e) {
    st.loi = String((e && e.message) || e || 'lỗi');
    dung();
    var p = $('bd-loi');
    p.textContent = 'Bản đồ không vẽ được: ' + st.loi;
    p.hidden = false;
    if (window.console) console.error(e);
  }

  /* hạt của đám mây ở tâm: cố định theo hạt giống, ít hơn máy chủ */
  function taoHat(n) {
    var r = 7, ds = [], rnd = function () { r = (r * 16807) % 2147483647; return (r - 1) / 2147483646; };
    for (var i = 0; i < n; i++) ds.push({ r: 4 + Math.pow(rnd(), 0.7) * 34, a: rnd() * 6.283, w: (rnd() - 0.5) * 0.0003, s: 0.8 + rnd() * 1.6, o: 0.35 + rnd() * 0.55, c: i % 4 });
    return ds;
  }

  /* việc thật của từng nhóm (tên), từ trạng thái có sẵn */
  function gom(t, x) {
    var ten = function (a) { return (a || []).map(function (y) { return String((y && y.ten) || ''); }).filter(Boolean); };
    var co = {}, drive = [], duyet = ten(x.ke), v = t.viec || {}, hg = t.hop_gui || {};
    var tep = function (f) { if (f && !co[f.ma]) { co[f.ma] = 1; drive.push(String(f.ten || f.ma)); } };
    x.ho.forEach(function (h) { (h.tep || []).forEach(tep); duyet = duyet.concat(ten(h.duyet)); });
    x.le.forEach(tep);
    var viec = [].concat(ten((v.cho || {}).ds), ten((v.lam || {}).ds), ten((v.xong || {}).ds));
    return { ho: ten(x.ho), drive: drive, gui: ten(t.gui).concat(ten(hg.cho)), nhan: ten(t.nhan), viec: viec, duyet: duyet };
  }
  /* tổng thật của từng nhóm: /api/state chỉ gửi đoạn đầu danh sách (gui[:5], nhan[:12], cho[:20], viec.*.ds), tổng nằm ở so_gui, so_nhan, so_cho, viec.*.so */
  function tong(t, ds) {
    var v = t.viec || {}, hg = t.hop_gui || {}, n = function (so, d) { return typeof so === 'number' && so > d ? so : d; };
    var vs = function (k) { var o = v[k] || {}; return n(o.so, ((o.ds) || []).length); };
    return { gui: n(t.so_gui, (t.gui || []).length) + n(hg.so_cho, (hg.cho || []).length), nhan: n(t.so_nhan, ds.nhan.length), viec: vs('cho') + vs('lam') + vs('xong') };
  }
  /* trạng thái thật của một file đã gửi (tram/hop_gui.py _tt): máy chủ ký nhận là xong, chưa ký là chờ, lỗi là lỗi; đang rút hay đã rút thì không còn là "đã gửi" */
  var TT_GUI = { 'da-nhan': 'xong', 'cho-nhan': 'cho', khac: 'cho', '': 'cho', loi: 'loi' };
  function nhatKy(t) {
    var r = [], co = {}, them = function (ds, viec, tt) {
      (ds || []).forEach(function (y) {
        var k = y && y.ten ? viec + y.ten : '', m = tt || TT_GUI[String(y && y.tt || '')];
        if (k && m && !co[k]) { co[k] = 1; r.push({ luc: Number(y.luc) || 0, viec: viec, ten: String(y.ten), tt: m }); }
      });
    };
    them((t.hop_gui || {}).da_gui, 'Đã gửi lên');                // sổ gửi của hộp thư đi trước: trạng thái ở đó là mới nhất
    them(t.gui, 'Đã gửi lên');
    them(t.nhan, 'Đã lấy về', 'xong');
    return r.sort(function (a, b) { return b.luc - a.luc; }).slice(0, 6);
  }

  function veThe(g) {
    var li = el('li'), a = el('a', 'bd-the'), dau = el('span', 'bd-dau', g.ten), ul = el('ul', 'bd-ds');
    li.dataset.bdNhom = g.ma;
    a.href = '#man=' + g.man;
    g.soEl = dau.appendChild(el('b', null, String(g.hien)));
    g.ds.slice(0, 3).forEach(function (n) { ul.appendChild(el('li', null, n)); });
    a.appendChild(dau);
    a.appendChild(ul);
    li.appendChild(a);
    g.li = li;
    g.dong = [].slice.call(ul.children);
    return li;
  }
  function veNk(nk) {
    var tb = BV.lai($('bd-nk')), moi = {};
    if (!nk.length) {
      var tr = el('tr'), td = el('td', null, 'Chưa có file nào.');
      td.colSpan = 4;
      tr.appendChild(td);
      tb.appendChild(tr);
    }
    nk.forEach(function (y) {
      var k = y.viec + y.ten + y.luc, tr = el('tr', nkCu && !nkCu[k] ? 'moi' : null);   // hàng mới chèn ở trên, hiện dần
      moi[k] = 1;
      tr.appendChild(el('td', null, y.luc ? G.gioPhut(y.luc) : ''));
      tr.appendChild(el('td', null, y.viec));
      tr.appendChild(el('td', 'ten', y.ten));
      tr.appendChild(el('td', ['bd-tt', y.tt], y.tt === 'xong' ? 'xong' : y.tt === 'loi' ? 'lỗi' : 'chờ'));
      tb.appendChild(tr);
    });
    nkCu = moi;
  }

  function lop() {
    st.nhom.forEach(function (g, i) {
      g.li.className = st.focus < 0 ? '' : i === st.focus ? 'sang' : 'mo';
      g.dong.forEach(function (d) { d.classList.remove('sang'); });
    });
    dongSang = -1;
  }
  function datFocus(i, t) {
    if (i === st.focus) return;
    st.focus = i;
    tFocus = tDoi = t;
    lop();
  }

  function mau() {
    var cs = getComputedStyle(document.documentElement), v = function (k, d) { return cs.getPropertyValue(k).trim() || d; };
    M = { nen: v('--dna-nen', '#0b0b0e'), chu: v('--dna-chu', '#f3f2ef'), chu2: v('--dna-chu2', '#b4b3b8'), mono: v('--dna-mono', 'monospace'),
      am: [v('--dna-p2', '#ff9f43'), v('--dna-cho', '#f5b942'), v('--dna-p5', '#facc15'), v('--dna-p1', '#ff5a4e')] };
    st.nhom.forEach(function (g) { g.mau = getComputedStyle(g.li.querySelector('.bd-dau'), '::before').backgroundColor || M.chu; });
  }

  /* hình học theo cỡ khối: tâm giữa hai cột thẻ, sáu nút trên vòng, điểm neo ở mép thẻ */
  function hinh() {
    var r = san.getBoundingClientRect();
    W = r.width;
    H = r.height;
    if (!W || !H) return;
    dpr = Math.min(window.devicePixelRatio || 1, nhe || st.ha ? 1 : 2);
    var cw = Math.round(W * dpr), ch = Math.round(H * dpr);
    if (cv.width !== cw || cv.height !== ch) { cv.width = cw; cv.height = ch; }
    var a = $('bd-trai').getBoundingClientRect().right - r.left, b = $('bd-phai').getBoundingClientRect().left - r.left;
    if (W < 600 || b - a < 160) { C = { x: W / 2, y: 110 }; R = Math.min(W * 0.28, 76); } else { C = { x: (a + b) / 2, y: H / 2 }; R = Math.max(44, Math.min((b - a) / 2 - 64, H / 2 - 56)); }
    st.nhom.forEach(function (g, i) {
      var g0 = GOC[i] * Math.PI / 180, q = g.li.getBoundingClientRect();
      g.px = C.x + Math.cos(g0) * R;
      g.py = C.y + Math.sin(g0) * R * 0.9;
      g.mx = (i < 3 ? q.right : q.left) - r.left;
      g.my = q.top + q.height / 2 - r.top;
    });
    chuNen = [];
    st.nhom.forEach(function (g) { chuNen = chuNen.concat(g.ds.slice(0, 2)); });
    var x0 = W < 600 ? 8 : a + 8, xw = Math.max(1, (W < 600 ? W : b - a) - 160);   // chữ mờ chỉ ở cột giữa, không nằm dưới thẻ
    chuNen = chuNen.slice(0, 10).map(function (c, k) { return { chu: c, x: x0 + (k * 97) % xw, y: 16 + (k * 53) % Math.max(1, H - 24) }; });
    quang = null;
  }

  function viTri(i) {
    var g = st.nhom[i], z = st.zoom, s = 1 + 0.7 * z, F = st.nhom[zNhom];
    var fx = F ? C.x + (F.px - C.x) * z : C.x, fy = F ? C.y + (F.py - C.y) * z : C.y;
    return { x: C.x + (g.px - fx) * s, y: C.y + (g.py - fy) * s };
  }

  function capNhat(t) {
    var n = st.nhom.length;
    if (zT0 === null && st.zoom !== zDen) zT0 = t;
    if (zT0 !== null) {
      var e = tinh() ? 1 : Math.min(1, Math.max(0, (t - zT0) / PHONG)), m = e < 0.5 ? 2 * e * e : 1 - Math.pow(-2 * e + 2, 2) / 2;
      st.zoom = zTu + (zDen - zTu) * m;
      if (e >= 1) { st.zoom = zDen; zT0 = null; if (!zDen) zNhom = -1; }
    }
    if (!re && n && !tinh()) {                                 // không ai chạm: tự lần lượt từng nhóm (tự hạ thì đứng yên)
      if (tDoi === null || t < tDoi) tDoi = t;
      else if (t - tDoi >= TU_LAN) datFocus((st.focus + 1) % n, t);
    }
    st.nhom.forEach(function (g) {                             // số trong thẻ đếm lên khi đổi
      if (g.hien === g.so) return;
      if (g.t0 === null || t < g.t0) g.t0 = t;
      var e = tinh() ? 1 : Math.min(1, (t - g.t0) / DEM), v = e >= 1 ? g.so : Math.round(g.tu + (g.so - g.tu) * e);
      if (v !== g.hien) { g.hien = v; g.soEl.textContent = String(v); }
    });
    var f = st.nhom[st.focus];
    if (f && f.dong.length && !tinh()) {                               // dòng trong thẻ đang chọn sáng lần lượt, một giây một dòng
      var k = Math.floor(Math.max(0, t - tFocus) / DONG) % f.dong.length;
      if (k !== dongSang) { f.dong.forEach(function (d, j) { d.classList.toggle('sang', j === k); }); dongSang = k; }
    }
  }

  function ve(t) {
    var td = tinh() || nhe ? 0 : t, z = st.zoom, PI2 = Math.PI * 2;
    cx.setTransform(dpr, 0, 0, dpr, 0, 0);
    cx.clearRect(0, 0, W, H);
    cx.globalAlpha = 0.05;                                     // lưới mờ
    cx.strokeStyle = M.chu;
    cx.lineWidth = 1;
    cx.beginPath();
    for (var x = (W % 28) / 2; x < W; x += 28) { cx.moveTo(Math.round(x) + 0.5, 0); cx.lineTo(Math.round(x) + 0.5, H); }
    for (var y = (H % 28) / 2; y < H; y += 28) { cx.moveTo(0, Math.round(y) + 0.5); cx.lineTo(W, Math.round(y) + 0.5); }
    cx.stroke();
    cx.globalAlpha = 0.08;                                     // chữ mờ nền: tên việc thật
    cx.fillStyle = M.chu;
    cx.font = '10px ' + M.mono;
    cx.textAlign = 'left';
    cx.textBaseline = 'alphabetic';
    chuNen.forEach(function (c, k) { cx.fillText(c.chu, c.x + Math.sin(td * 0.00012 + k) * 6, c.y); });

    var s = 1 + 0.7 * z, F = st.nhom[zNhom], fx = F ? C.x + (F.px - C.x) * z : C.x, fy = F ? C.y + (F.py - C.y) * z : C.y;
    cx.setTransform(dpr * s, 0, 0, dpr * s, dpr * (C.x - fx * s), dpr * (C.y - fy * s));
    if (!quang) {
      quang = cx.createRadialGradient(C.x, C.y, 0, C.x, C.y, 58);
      quang.addColorStop(0, M.am[0]);
      quang.addColorStop(1, 'transparent');
    }
    cx.globalAlpha = 0.16;
    cx.fillStyle = quang;
    cx.beginPath();
    cx.arc(C.x, C.y, 58, 0, PI2);
    cx.fill();
    hat.forEach(function (p) {                                 // đám mây hạt ấm: trôi rất chậm
      var a = p.a + p.w * td;
      cx.globalAlpha = p.o;
      cx.fillStyle = M.am[p.c];
      cx.beginPath();
      cx.arc(C.x + Math.cos(a) * p.r, C.y + Math.sin(a) * p.r * 0.8, p.s, 0, PI2);
      cx.fill();
    });
    cx.globalAlpha = 0.9;
    cx.fillStyle = M.chu2;
    cx.font = '600 10px ' + M.mono;
    cx.textAlign = 'center';
    if ('letterSpacing' in cx) cx.letterSpacing = '2px';
    cx.fillText('Trợ lý của bàn'.toUpperCase(), C.x, C.y + 56);

    st.nhom.forEach(function (g, i) {
      var dang = i === st.focus, mo = st.focus >= 0 && !dang, g0 = GOC[i] * Math.PI / 180, c = Math.cos(g0), sn = Math.sin(g0), n = g.tia;
      cx.globalAlpha = mo ? 0.12 : 0.3;                        // nan từ tâm tới nút
      cx.strokeStyle = g.mau;
      cx.lineWidth = 1;
      cx.beginPath();
      cx.moveTo(C.x + c * 34, C.y + sn * 30);
      cx.lineTo(g.px - c * 17, g.py - sn * 17);
      cx.stroke();
      var sp = n > 1 ? Math.min(1.5, n * 0.16) : 0, cham = [];
      cx.globalAlpha = mo ? 0.25 : dang ? 0.95 : 0.55;         // chùm tia: một tia một việc thật, chấm ở đầu
      cx.beginPath();
      for (var k = 0; k < n; k++) {
        var a = g0 + (n > 1 ? (k / (n - 1) - 0.5) * sp : 0) + Math.sin(td * 0.00025 + k * 1.7 + i) * 0.04, L = 34 + ((k * 7 + i * 3) % 5) * 5;
        var x2 = g.px + Math.cos(a) * L, y2 = g.py + Math.sin(a) * L;
        cx.moveTo(g.px + Math.cos(a) * 17, g.py + Math.sin(a) * 17);
        cx.lineTo(x2, y2);
        cham.push(x2, y2);
      }
      cx.stroke();
      cx.fillStyle = g.mau;
      cx.beginPath();
      for (k = 0; k < cham.length; k += 2) { cx.moveTo(cham[k] + 1.8, cham[k + 1]); cx.arc(cham[k], cham[k + 1], 1.8, 0, PI2); }
      cx.fill();
      cx.globalAlpha = mo ? 0.5 : 1;                           // nút tròn viền màu nhấn, số mono; đang chọn thì tô đặc
      cx.beginPath();
      cx.arc(g.px, g.py, 15, 0, PI2);
      cx.fillStyle = dang ? g.mau : M.nen;
      cx.fill();
      cx.lineWidth = 1.5;
      cx.stroke();
      cx.fillStyle = dang ? M.nen : M.chu;
      cx.font = '600 11px ' + M.mono;
      if ('letterSpacing' in cx) cx.letterSpacing = '0px';
      cx.textBaseline = 'middle';
      cx.fillText(String(g.so), g.px, g.py + 0.5);
      cx.textBaseline = 'alphabetic';
    });

    cx.setTransform(dpr, 0, 0, dpr, 0, 0);
    var f = st.nhom[st.focus];
    if (f && z < 0.98) {                                      // nhãn HOA giãn chữ, đường ngang và chấm tới thẻ của nhóm
      var p = viTri(st.focus), ben = st.focus < 3 ? -1 : 1, xg = f.mx - ben * 14;
      cx.globalAlpha = 1 - z;
      cx.strokeStyle = f.mau;
      cx.fillStyle = f.mau;
      cx.lineWidth = 1;
      cx.beginPath();
      cx.moveTo(p.x + ben * 17, p.y);
      cx.lineTo(xg, p.y);
      cx.lineTo(f.mx, f.my);
      cx.stroke();
      cx.beginPath();
      cx.arc(f.mx, f.my, 2.5, 0, PI2);
      cx.fill();
      cx.fillStyle = M.chu;
      cx.font = '600 10px ' + M.mono;
      cx.textAlign = ben < 0 ? 'right' : 'left';
      if ('letterSpacing' in cx) cx.letterSpacing = '2px';
      cx.fillText(f.ten.toUpperCase(), p.x + ben * 22, p.y - 9);
      if ('letterSpacing' in cx) cx.letterSpacing = '0px';
    }
    cx.globalAlpha = 1;
  }

  function veKhung(t) {
    if (!cx || st.loi) return;
    if (!W) hinh();
    if (!W) return;
    if (!M) mau();
    try {
      tCuoi = t;
      capNhat(t);
      ve(t);
      st.khung++;
    } catch (e) { hong(e); }
  }
  var ve1 = function () { veKhung(performance.now()); };

  function vong(ts) {
    id = 0;
    if (!st.chay) return;
    if (!fps.bat) fps.bat = ts;
    if (ts - fps.bat < KHOI) { fps.t0 = ts; fps.n = 0; }       // 3 giây đầu (tải trang, dựng màn) không đo, kẻo một lần giật hạ bản đồ
    else if (fps.truoc && ts - fps.truoc <= 500) {             // khoảng trống > 0,5 giây (tab ẩn, chụp ảnh) không tính
      fps.n++;
      if (ts - fps.t0 >= 2000) { if (fps.n * 1000 / (ts - fps.t0) < 30) st.ha = true; fps.t0 = ts; fps.n = 0; }
    } else { fps.t0 = ts; fps.n = 0; }
    fps.truoc = ts;
    veKhung(ts);
    if (st.ha) {                                               // máy yếu: bớt hạt, thôi trôi, focus đứng yên, dừng vòng; 30 giây sau thử lại
      hat = taoHat(14); dung(); hinh(); ve1();
      clearTimeout(tHoi);
      tHoi = setTimeout(function () { st.ha = false; hat = taoHat(nhe ? 14 : 36); hinh(); chay(); }, HOI);
      return;
    }
    if (st.chay) { st.xin++; id = window.requestAnimationFrame(vong); }
  }
  function chay() {
    if (st.chay || st.loi || !cx) return;
    st.giam = laGiam();
    if (st.giam || st.ha || document.hidden || !thay) { if (thay && !document.hidden) ve1(); return; }
    st.chay = true;
    fps.truoc = fps.bat = 0;
    st.xin++;
    id = window.requestAnimationFrame(vong);
  }
  function dung() {
    st.chay = false;
    if (id) { window.cancelAnimationFrame(id); id = 0; }
  }

  function trung(e) {
    var r = san.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top, s = 1 + 0.7 * st.zoom;
    for (var i = 0; i < st.nhom.length; i++) { var p = viTri(i); if (Math.abs(p.x - x) < 20 * s && Math.abs(p.y - y) < 20 * s) return i; }
    return -1;
  }
  function phong(i) {
    if (i >= 0) { zNhom = i; datFocus(i, tCuoi); }
    zTu = st.zoom;
    zDen = i >= 0 ? 1 : 0;
    zT0 = null;
    if (!st.chay) { st.zoom = zDen; if (!zDen) zNhom = -1; ve1(); }
  }
  san.addEventListener('pointermove', function (e) {
    var i = trung(e), c = i < 0 && e.target.closest && e.target.closest('[data-bd-nhom]');
    if (c) i = NHOM.findIndex(function (n) { return n.ma === c.dataset.bdNhom; });
    if (i >= 0) {
      re = true;
      if (i !== st.focus) { datFocus(i, tCuoi); if (!st.chay) ve1(); }
    } else re = false;
  });
  san.addEventListener('pointerleave', function () { re = false; tDoi = null; });
  san.addEventListener('click', function (e) {
    if (e.target.closest && e.target.closest('a')) return;       // bấm thẻ là mở màn của nhóm
    var i = trung(e);
    if (i >= 0) phong(i); else if (zDen > 0) phong(-1);          // bấm nền thì lùi ra toàn cảnh
  });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && zDen > 0) phong(-1); });
  document.addEventListener('visibilitychange', function () { if (document.hidden) dung(); else chay(); });
  if (mq && mq.addEventListener) mq.addEventListener('change', function () { st.giam = laGiam(); if (st.giam) { dung(); ve1(); } else chay(); });
  if (window.IntersectionObserver) {
    new IntersectionObserver(function (ds) {
      thay = ds[ds.length - 1].isIntersecting;
      if (thay) { hinh(); chay(); } else dung();
    }).observe(san);
  }
  if (window.ResizeObserver) new ResizeObserver(function () { if (!st.nhom.length) return; hinh(); if (!st.chay && thay) ve1(); }).observe(san);
  if (!cx) hong(new Error('trình duyệt không hỗ trợ'));
  hat = taoHat(nhe ? 14 : 36);
  st.giam = laGiam();

  BV.man['ban-do'] = function (s) {
    var t = (s && s.tram) || {}, x = BV.hs.H(), ds = gom(t, x), so = tong(t, ds), nk = nhatKy(t), k = JSON.stringify([ds, so, nk]);
    if (k === khoa) return;
    khoa = k;
    var cu = {}, trai = BV.lai($('bd-trai')), phai = BV.lai($('bd-phai'));
    st.nhom.forEach(function (g) { cu[g.ma] = g.hien; });
    st.nhom = NHOM.map(function (n, i) {
      var g = { ma: n.ma, ten: n.ten, man: n.man, ds: ds[n.ma], so: so[n.ma] == null ? ds[n.ma].length : so[n.ma], t0: null };
      g.tia = Math.min(g.so, TRAN);
      g.hien = g.tu = cu[n.ma] == null || tinh() ? g.so : cu[n.ma];
      (i < 3 ? trai : phai).appendChild(veThe(g));
      return g;
    });
    veNk(nk);
    if (st.focus >= st.nhom.length) st.focus = -1;
    lop();
    M = null;                                                  // màu đọc lại lúc vẽ khung sau, không ép tính kiểu ngay khi Hôm nay đang vẽ
    if (thay) { hinh(); if (!st.chay) ve1(); }
  };
  BV.banDo = {
    tt: function () {
      var r = san.getBoundingClientRect();
      return { nhom: st.nhom.map(function (g, i) { var p = W ? viTri(i) : { x: 0, y: 0 }; return { ma: g.ma, ten: g.ten, so: g.so, tia: g.tia, x: Math.round(r.left + p.x), y: Math.round(r.top + p.y) }; }),
        chay: st.chay, ha: st.ha, giam: laGiam(), xin: st.xin, khung: st.khung, focus: st.focus, zoom: st.zoom, loi: st.loi };
    },
    dung: dung,
    chay: chay,
    veKhung: veKhung
  };
})();
