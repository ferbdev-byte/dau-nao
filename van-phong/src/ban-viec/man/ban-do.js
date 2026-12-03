/* Bản đồ của bàn ở màn Hôm nay (B24-DNA, specs/028 plan.md mục "B24-DNA"; lệnh anh Cường 03/12/2026 04:46, 05:03).
   Tâm là trợ lý của bàn (đám mây hạt ấm), sáu nút là sáu nhóm việc, mỗi tia một việc hay một file THẬT của nhóm (số trên nút là tổng thật, tia = min(tổng, 24)), không số bịa.
   Như clip (38e, 38g): đám mây vài trăm hạt quanh tâm, nút trôi chậm, tên nhóm đặt xa nút có mũi tên ngang màu nhóm tới thẻ; trên khối là dải Đầu vào,
   dưới là ô số, nhật ký và cây hồ sơ.
   Dữ liệu chỉ từ /api/state có sẵn (BV.ui.s, BV.hs.H()); không gọi /api mới. Canvas 2D (không cần WebGL) nằm dưới thẻ nhóm HTML, không nhận chuột.
   Một vòng requestAnimationFrame, chỉ chạy khi khối trong khung nhìn và tab đang hiện. Tự hạ: giảm chuyển động thì không chạy vòng (vẽ một khung khi
   dữ liệu đổi hay rê chuột); máy chậm thì hạ từng bậc (bậc 1 bớt hạt, thôi trôi; bậc 2 đứng yên, dừng vòng), đo như máy chủ (B24-UX3): bỏ 3 giây đầu,
   chỉ đo khi tab hiện và cửa sổ có tiêu điểm, trung vị 5 mẫu một giây dưới 30 khung/giây mới hạ; hạ không phải lỗi, không báo gì.
   Máy ≤ 2 nhân thì bớt hạt, thôi trôi từ đầu.
   Lỗi vẽ thì hiện lời trong khối và ghi console, không rơi về giao diện cũ. Chữ động chỉ textContent (BV.el). */
(function () {
  'use strict';
  var BV = window.BV, el = BV.el, G = BV.gio;
  var khoi = document.querySelector('[data-man="hom-nay"] [data-o="ban-do"]');
  if (!khoi) return;
  var nha = khoi.closest('[data-man]');                         // ô số, nhật ký, cây hồ sơ nằm dưới màn đầu, ngoài khối bản đồ
  var $ = function (o) { return nha.querySelector('[data-o="' + o + '"]'); };
  var san = $('bd-san'), cv = san.querySelector('canvas'), cx = cv.getContext('2d');
  var NHOM = [
    { ma: 'ho', ten: 'Hồ sơ', ngan: 'Hồ sơ', man: 'ho-so' }, { ma: 'drive', ten: 'Drive của tôi', ngan: 'Drive', man: 'de-file' },
    { ma: 'gui', ten: 'Gửi file lên máy chủ', ngan: 'Gửi lên', man: 'gui' }, { ma: 'nhan', ten: 'Đã lấy về', ngan: 'Lấy về', man: 'kho' },
    { ma: 'viec', ten: 'Việc được giao', ngan: 'Việc giao', man: 'viec-giao' }, { ma: 'duyet', ten: 'Đã duyệt', ngan: 'Đã duyệt', man: 'ho-so' }];
  var GOC = [-130, 180, 130, -50, 0, 50], TRAI = 3;  // độ; nửa đầu các nhóm bên trái (trên xuống), nửa sau bên phải, khớp thứ tự thẻ; tính lại theo số nhóm
  function chiaGoc(n) {                            // trái: -130 qua 180 tới 130; phải: -50 qua 0 tới 50; chia đều theo số nút mỗi bên
    var k = Math.ceil(n / 2), m = n - k, ra = [], i;
    for (i = 0; i < k; i++) ra.push(k > 1 ? -130 - 100 * i / (k - 1) : 180);
    for (i = 0; i < m; i++) ra.push(m > 1 ? -50 + 100 * i / (m - 1) : 0);
    TRAI = k;
    return ra;
  }
  var TRAN = 24, TU_LAN = 5000, DONG = 1000, PHONG = 700, DEM = 600, KHOI = 3000, HOI = 30000;
  var nhe = (navigator.hardwareConcurrency || 4) <= 2, HAT = nhe ? 60 : 260, HAT_HA = 60;
  var st = { nhom: [], chay: false, ha: false, cap: 0, giam: false, xin: 0, khung: 0, focus: -1, zoom: 0, loi: '' };
  var M = null, quang = null, hat = [], khoa = '', nkCu = null;
  var nhanHop = [], troi = 1, hep = false, W = 0, H = 0, dpr = 1, C = { x: 0, y: 0 }, R = 60, id = 0, thay = !window.IntersectionObserver, du = thay, soO = [], soCu = {};
  var re = false, tDoi = null, tFocus = 0, tCuoi = 0, dongSang = -1, zTu = 0, zDen = 0, zT0 = null, zNhom = -1, fps = { t0: 0, n: 0, truoc: 0, bat: 0, mau: [] }, tHoi = 0;
  var mq = window.matchMedia ? matchMedia('(prefers-reduced-motion: reduce)') : null;
  var laGiam = function () { return document.documentElement.hasAttribute('data-giam') || !!(mq && mq.matches); };
  var tinh = function () { return st.giam || st.ha; };
  var yen = function () { return nhe || st.cap > 0; };          // máy yếu hay đã hạ một bậc: thôi trôi, thôi lấp lánh

  function hong(e) {
    st.loi = String((e && e.message) || e || 'lỗi');
    dung();
    var p = $('bd-loi');
    p.textContent = 'Bản đồ không vẽ được: ' + st.loi;
    p.hidden = false;
    if (window.console) console.error(e);
  }

  /* hạt của đám mây ở tâm (trang trí, không là số liệu): cố định theo hạt giống; bán kính tương đối 0..1, nhân với cỡ đồ thị lúc vẽ; xếp theo màu để mỗi màu tô một lượt */
  function taoHat(n) {
    var r = 7, ds = [], rnd = function () { r = (r * 16807) % 2147483647; return (r - 1) / 2147483646; };
    for (var i = 0; i < n; i++) ds.push({ r: Math.pow(rnd(), 0.75), a: rnd() * 6.283, w: 0.00004 + (rnd() - 0.5) * 0.00008, s: 1 + rnd() * 1.8, o: 0.5 + rnd() * 0.5, f: rnd() * 6.283, c: Math.floor(i * 4 / n) });
    return ds;
  }

  /* việc thật của từng nhóm (tên), từ trạng thái có sẵn */
  function gom(t, x) {
    var ten = function (a) { return (a || []).map(function (y) { return String((y && y.ten) || ''); }).filter(Boolean); };
    var co = {}, drive = [], duyet = ten(x.ke), v = t.viec || {};
    var tep = function (f) { if (f && !co[f.ma]) { co[f.ma] = 1; drive.push(String(f.ten || f.ma)); } };
    x.ho.forEach(function (h) { (h.tep || []).forEach(tep); duyet = duyet.concat(ten(h.duyet)); });
    x.le.forEach(tep);
    var viec = [].concat(ten((v.lam || {}).ds), ten((v.cho || {}).ds));          // việc còn mở (BV.so); việc đã xong ở Nhật ký
    return { ho: ten(x.ho), drive: drive, gui: ten(t.gui), nhan: ten(t.nhan), viec: viec, duyet: duyet };
  }
  /* tổng thật của từng nhóm, cùng nguồn với menu và ô số (BV.so): gửi = đã gửi lên, việc = còn mở */
  function tong(t, ds) {
    var s = BV.so(t), n = Number(t.so_nhan);
    return { gui: s.gui, nhan: n > ds.nhan.length ? n : ds.nhan.length, viec: s.mo };
  }
  /* trạng thái thật của một file đã gửi (tram/hop_gui.py _tt): máy chủ ký nhận là xong, chưa ký là chờ, lỗi là lỗi; đang rút hay đã rút thì không còn là "đã gửi" */
  var TT_GUI = { 'da-nhan': 'xong', 'cho-nhan': 'cho', khac: 'cho', '': 'cho', loi: 'loi' };
  function nhatKy(t) {
    var r = [], co = {}, v = t.viec || {}, them = function (ds, ai, viec, tt) {
      (ds || []).forEach(function (y) {
        var k = y && y.ten ? viec + y.ten : '', m = tt || TT_GUI[String(y && y.tt || '')];
        if (k && m && !co[k]) { co[k] = 1; r.push({ luc: Number(y.luc) || 0, ai: ai, viec: viec, ten: String(y.ten), tt: m }); }
      });
    };
    them((t.hop_gui || {}).da_gui, 'Bàn Việc', 'Đã gửi lên');    // sổ gửi của hộp thư đi trước: trạng thái ở đó là mới nhất
    them(t.gui, 'Bàn Việc', 'Đã gửi lên');
    them(t.nhan, 'Bàn Việc', 'Đã lấy về', 'xong');
    them((v.xong || {}).ds, 'Trợ lý', 'Việc được giao', 'xong');
    them((v.lam || {}).ds, 'Trợ lý', 'Việc được giao', 'lam');
    them((v.cho || {}).ds, 'Trợ lý', 'Việc được giao', 'cho');
    return r.sort(function (a, b) { return b.luc - a.luc; }).slice(0, 7);
  }

  function veThe(g) {
    var li = el('li'), a = el('a', 'bd-the'), dau = el('span', 'bd-dau'), ul = el('ul', 'bd-ds');
    dau.appendChild(el('span', 'bd-ten', g.ten));                // tên dài cắt bằng dấu ba chấm: số luôn nằm trong thẻ
    li.dataset.bdNhom = g.ma;
    if (g.can) li.dataset.can = String(g.can);
    a.href = '#man=' + g.man;
    g.soEl = dau.appendChild(el('b', null, String(g.so)));
    hien(g.soEl, g.hien === g.so ? '' : String(g.hien));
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
      td.colSpan = 3;
      tr.appendChild(td);
      tb.appendChild(tr);
    }
    nk.forEach(function (y) {
      var k = y.viec + y.ten + y.luc, tr = el('tr', nkCu && !nkCu[k] ? 'moi' : null);   // hàng mới chèn ở trên, hiện dần
      moi[k] = 1;
      tr.appendChild(el('td', null, y.luc ? G.gioPhut(y.luc) : ''));
      var td = tr.appendChild(el('td'));                       // người làm chung ô với việc: bảng ở hàng dưới hẹp vẫn đủ chỗ tên file
      td.appendChild(el('span', 'ai', y.ai + ' '));
      td.appendChild(el('span', 'viec', y.viec + ' '));
      td.appendChild(el('span', 'ten', y.ten));
      tr.appendChild(el('td', ['bd-tt', y.tt], { xong: 'xong', loi: 'lỗi', lam: 'đang làm' }[y.tt] || 'chờ'));
      tb.appendChild(tr);
    });
    nkCu = moi;
  }

  /* dải Đầu vào: nguồn của bàn, sáng khi đang hoạt động; chỉ từ trạng thái có sẵn */
  // cùng quy tắc với cột Trợ lý (tro-ly.js): Bàn Việc không còn luồng chạy (song = 0) thì trợ lý đã dừng, việc trong tac_nhan là việc cũ
  var tlDung = BV.tlDung = function (t) { return !t.song && t.tro_ly !== false; };
  function veVao(t) {
    var noi = (t.noi || {}).tt, hg = t.hop_gui, tl = t.tac_nhan || [], ch = t.chung || {};
    var dr = BV.drive(t);   // cùng quy tắc với dòng trạng thái (ui.js): mất máy chủ thì "chưa rõ", không sáng
    // [sáng, chữ nhỏ, lỗi cần sửa]: chip lỗi đỏ, bấm ra Gặp chuyện thì làm gì (cách sửa); chip tốt bấm ra màn của nguồn đó
    var o = { 'may-chu': [noi === 'noi', noi === 'noi' ? 'đang nối' : noi === 'mat' ? 'mất kết nối' + (BV.coMan('gap-chuyen') ? ' · xem cách sửa' : '') : '', noi === 'mat'],
      drive: [dr.sang, dr.chu, !!dr.loi],
      gui: [!!hg && noi !== 'mat', hg ? (hg.so_cho || 0) + ' chờ gửi' : ''], chung: [ch.so_muc > 0 && noi !== 'mat', ch.so_muc > 0 ? (ch.so_tep || 0) + ' file' : ''],
      'tro-ly': [tl.length > 0 && t.tro_ly !== false && !!t.song, tlDung(t) ? 'đã dừng' : tl[0] ? String(tl[0].viec || '') : ''] };
    [].forEach.call(khoi.querySelectorAll('[data-vao]'), function (a) {
      var x = o[a.dataset.vao] || [false, ''];
      if (!a.dataset.den) a.dataset.den = a.getAttribute('href');
      a.classList.toggle('tat', !x[0] && !x[2]);
      a.classList.toggle('bat', x[0]);
      a.classList.toggle('loi', !!x[2]);
      a.setAttribute('href', x[2] ? '#man=gap-chuyen' : a.dataset.den);
      a.querySelector('small').textContent = x[1];
    });
  }
  /* cây hồ sơ của bàn: hồ sơ, dưới là file gắn vào (như cây quy trình của clip, ở quy mô một bàn) */
  function veCay(x) {
    var ul = BV.lai($('bd-cay'));
    if (!x.ho.length) { ul.appendChild(el('li', 'phu', 'Chưa có hồ sơ nào.')); return; }
    x.ho.slice(0, 4).forEach(function (h) {
      ul.appendChild(el('li', 'cay-ho', String(h.ten || h.ma)));
      var tep = (h.tep || []).concat(h.duyet || []), n = Math.min(tep.length, 3);
      tep.slice(0, n).forEach(function (f, k) { ul.appendChild(el('li', 'cay-tep', (k === n - 1 && tep.length <= n ? '└ ' : '├ ') + String(f.ten || f.ma))); });
      if (tep.length > n) ul.appendChild(el('li', 'cay-tep', '└ … ' + (tep.length - n)));
    });
  }
  /* số đang đếm chỉ là hình (CSS đọc data-hien); chữ thật luôn là số cuối, trình đọc màn hình không đọc số dở */
  function hien(e, s) { if (s) e.dataset.hien = s; else delete e.dataset.hien; }
  /* ô số của Hôm nay (man/hom-nay.js dựng lại dl mỗi lần đổi): số lớn đếm lên khi đổi, chỉ khi vòng đang chạy */
  function docSo() {
    var dl = $('so');
    soO = [].map.call(dl.children, function (d) {
      var v = d.querySelector('dd.v'), k = d.firstChild ? d.firstChild.textContent : '', m = v && /^(\d+)(.*)$/.exec(v.textContent);
      if (!m) return null;
      var o = { el: v, den: +m[1], duoi: m[2], tu: st.chay && soCu[k] != null ? soCu[k] : +m[1], t0: null };
      soCu[k] = o.den;
      o.hien = o.tu;
      if (o.tu !== o.den) hien(v, o.tu + o.duoi);
      return o;
    }).filter(Boolean);
  }

  function lop() {
    st.nhom.forEach(function (g, i) {
      g.li.className = st.focus < 0 ? '' : i === st.focus ? 'sang' : 'mo';
      if (g.can) g.li.classList.add('can');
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
    M.hat = [M.chu, M.chu2, M.am[0], M.am[1]];                // đám mây: nửa trắng xám, nửa ấm như clip
    st.nhom.forEach(function (g) { g.mau = getComputedStyle(g.li.querySelector('.bd-dau'), '::before').backgroundColor || M.chu; g.w = 0; g.khe = null; });
  }

  /* hình học theo cỡ khối: tâm giữa hai cột thẻ, sáu nút trên vòng, điểm neo ở mép thẻ */
  /* thẻ nhóm không bị cắt mép: cột không đủ cao thì bớt tên việc trong thẻ (hai, một, không tên), vẫn thiếu thì cột cuộn */
  function gonCot() {
    [$('bd-trai'), $('bd-phai')].forEach(function (c) {
      c.classList.remove('gon1', 'gon0', 'cuon');
      ['gon1', 'gon0', 'cuon'].some(function (k) {
        if (c.scrollHeight <= c.clientHeight + 1) return true;
        c.classList.add(k);
        return false;
      });
    });
  }
  function hinh() {
    var r = san.getBoundingClientRect();
    W = r.width;
    H = r.height;
    if (!W || !H) return;
    gonCot();
    dpr = Math.min(window.devicePixelRatio || 1, yen() ? 1 : 2);
    var cw = Math.round(W * dpr), ch = Math.round(H * dpr);
    if (cv.width !== cw || cv.height !== ch) { cv.width = cw; cv.height = ch; }
    var a = $('bd-trai').getBoundingClientRect().right - r.left, b = $('bd-phai').getBoundingClientRect().left - r.left;
    // vòng đủ lớn để hai nút cạnh nhau cách nhau ít nhất một đường kính (30 px) cộng khe 4 px: k nút một bên chia đều 100 độ, trục dọc nén 0,9
    var kMax = Math.max(TRAI, st.nhom.length - TRAI), rMin = kMax > 1 ? 17 / (0.9 * Math.sin(100 / (kMax - 1) / 2 * Math.PI / 180)) : 44;
    if (W < 600 || b - a < 160) { C = { x: W / 2, y: 110 }; R = Math.min(W * 0.28, 76); } else { C = { x: (a + b) / 2, y: H / 2 }; R = Math.max(44, rMin, Math.min((b - a) / 2 - 150, H / 2 - 62)); }
    // nút trôi riêng tới 5 px ngang, 4 px dọc (hai nút lại gần nhau tới ~12,8 px), kể cả lúc đứng yên: độ trôi chỉ lấy phần dư trên 34 px của
    // khoảng cách hai nút cạnh nhau, nên vòng ở mức sàn thì không trôi và nút luôn cách nhau ít nhất 34 px, máy nào phông nào cũng vậy (CI #274)
    var gan = kMax > 1 ? 2 * 0.9 * R * Math.sin(100 / (kMax - 1) / 2 * Math.PI / 180) : 99;
    troi = W < 600 || b - a < 160 ? 1 : Math.max(0, Math.min(1, (gan - 34) / 13));
    hep = W < 600 || b - a < 160;
    st.nhom.forEach(function (g, i) {
      var g0 = GOC[i] * Math.PI / 180, q = g.li.getBoundingClientRect();
      g.px = C.x + Math.cos(g0) * R;
      g.py = C.y + Math.sin(g0) * R * 0.9;
      g.mx = (i < TRAI ? q.right : q.left) - r.left;
      g.my = q.top + q.height / 2 - r.top;
      g.ct = q.top - r.top;
      g.cb = q.bottom - r.top;
      g.qx = g.px; g.qy = g.py; g.qa = g0;
    });
    quang = null;
  }

  /* tên nhóm dài hơn khe: xuống hai dòng theo từ (như nhãn của bản đồ máy chủ), không cắt; chỉ một từ quá dài mới cắt bằng dấu ba chấm */
  function haiDong(chu, khe) {
    var tu = chu.split(' '), do_ = function (c) { return cx.measureText(c).width; };
    for (var k = tu.length - 1; k > 0; k--) {
      var a = tu.slice(0, k).join(' '), b = tu.slice(k).join(' '), wa = do_(a), wb = do_(b);
      if (wa <= khe) {
        if (wb > khe) { var c = catNhan(b, khe); b = c[0]; wb = c[1]; }
        return [a, Math.max(wa, wb), b];
      }
    }
    return catNhan(chu, khe).concat(null);
  }
  function catNhan(chu, khe) {                                // bớt chữ cuối, thêm dấu ba chấm tới khi vừa khe (tên đủ vẫn ở thẻ cạnh đó)
    for (var k = chu.length - 1; k > 1; k--) {
      var c = chu.slice(0, k).trim() + '…', w = cx.measureText(c).width;
      if (w <= khe) return [c, w];
    }
    return [chu.charAt(0) + '…', cx.measureText(chu.charAt(0) + '…').width];
  }

  function viTri(i) {
    var g = st.nhom[i], z = st.zoom, s = 1 + 0.7 * z, F = st.nhom[zNhom];
    var fx = F ? C.x + (F.qx - C.x) * z : C.x, fy = F ? C.y + (F.qy - C.y) * z : C.y;
    return { x: C.x + (g.qx - fx) * s, y: C.y + (g.qy - fy) * s };
  }

  function capNhat(t) {
    var n = st.nhom.length;
    if (zT0 === null && st.zoom !== zDen) zT0 = t;
    if (zT0 !== null) {
      var e = tinh() ? 1 : Math.min(1, Math.max(0, (t - zT0) / PHONG)), m = e < 0.5 ? 2 * e * e : 1 - Math.pow(-2 * e + 2, 2) / 2;
      st.zoom = zTu + (zDen - zTu) * m;
      if (e >= 1) { st.zoom = zDen; zT0 = null; if (!zDen) zNhom = -1; else di(); }
    }
    if (!re && n && !tinh()) {                                 // không ai chạm: tự lần lượt từng nhóm (tự hạ thì đứng yên)
      if (tDoi === null || t < tDoi) tDoi = t;
      else if (t - tDoi >= TU_LAN) datFocus((st.focus + 1) % n, t);
    }
    st.nhom.forEach(function (g) {                             // số trong thẻ đếm lên khi đổi
      if (g.hien === g.so) return;
      if (g.t0 === null || t < g.t0) g.t0 = t;
      var e = tinh() ? 1 : Math.min(1, (t - g.t0) / DEM), v = e >= 1 ? g.so : Math.round(g.tu + (g.so - g.tu) * e);
      if (v !== g.hien) { g.hien = v; hien(g.soEl, v === g.so ? '' : String(v)); }
    });
    soO.forEach(function (o) {
      if (o.hien === o.den) return;
      if (o.t0 === null || t < o.t0) o.t0 = t;
      var e = tinh() ? 1 : Math.min(1, (t - o.t0) / DEM), v = e >= 1 ? o.den : Math.round(o.tu + (o.den - o.tu) * e);
      if (v !== o.hien) { o.hien = v; hien(o.el, v === o.den ? '' : v + o.duoi); }
    });
    var td = tinh() || yen() ? 0 : t, xoay = Math.sin(td * 0.00006) * 0.08;   // cả đồ thị xoay qua lại rất chậm, mỗi nút trôi nhẹ
    st.nhom.forEach(function (g, i) {
      var a = GOC[i] * Math.PI / 180 + (hep ? 0 : xoay);
      g.qa = a;
      g.qx = C.x + Math.cos(a) * R + Math.sin(td * 0.00042 + i * 1.9) * 5 * troi;
      g.qy = C.y + Math.sin(a) * R * 0.9 + Math.cos(td * 0.00035 + i * 1.3) * 4 * troi;
    });
    st.nhom.forEach(function (g) { if (g.loe === -1) g.loe = t; if (g.xung === -1) g.xung = t; });
    var f = st.nhom[st.focus];
    if (f && f.dong.length && !tinh()) {                               // dòng trong thẻ đang chọn sáng lần lượt, một giây một dòng
      var k = Math.floor(Math.max(0, t - tFocus) / DONG) % f.dong.length;
      if (k !== dongSang) { f.dong.forEach(function (d, j) { d.classList.toggle('sang', j === k); }); dongSang = k; }
    }
  }

  function ve(t) {
    var td = tinh() || yen() ? 0 : t, z = st.zoom, PI2 = Math.PI * 2, RM = hep ? R : R * 0.9;
    cx.setTransform(dpr, 0, 0, dpr, 0, 0);
    cx.clearRect(0, 0, W, H);
    cx.globalAlpha = 0.05;                                     // lưới mờ
    cx.strokeStyle = M.chu;
    cx.lineWidth = 1;
    cx.beginPath();
    for (var x = (W % 28) / 2; x < W; x += 28) { cx.moveTo(Math.round(x) + 0.5, 0); cx.lineTo(Math.round(x) + 0.5, H); }
    for (var y = (H % 28) / 2; y < H; y += 28) { cx.moveTo(0, Math.round(y) + 0.5); cx.lineTo(W, Math.round(y) + 0.5); }
    cx.stroke();
    cx.textBaseline = 'alphabetic';
    cx.textAlign = 'center';                                   // số trên nút canh giữa

    var s = 1 + 0.7 * z, F = st.nhom[zNhom], fx = F ? C.x + (F.qx - C.x) * z : C.x, fy = F ? C.y + (F.qy - C.y) * z : C.y;
    cx.setTransform(dpr * s, 0, 0, dpr * s, dpr * (C.x - fx * s), dpr * (C.y - fy * s));
    if (!quang) {
      quang = cx.createRadialGradient(C.x, C.y, 0, C.x, C.y, RM);
      quang.addColorStop(0, M.am[0]);
      quang.addColorStop(1, 'transparent');
    }
    cx.globalAlpha = 0.13;
    cx.fillStyle = quang;
    cx.beginPath();
    cx.arc(C.x, C.y, RM, 0, PI2);
    cx.fill();
    var mc = -1;
    for (var h = 0; h < hat.length; h++) {                     // đám mây hạt ấm: xoay chậm, thở, lấp lánh; mờ dần ra ngoài
      var p = hat[h], a = p.a + p.w * td, rr = p.r * RM * (1 + 0.05 * Math.sin(td * 0.0004 + p.f));
      if (p.c !== mc) { mc = p.c; cx.fillStyle = M.hat[mc]; }
      cx.globalAlpha = p.o * (1 - p.r * 0.5) * (td ? 0.65 + 0.35 * Math.sin(td * 0.0021 + p.f * 3) : 1);
      cx.fillRect(C.x + Math.cos(a) * rr - p.s / 2, C.y + Math.sin(a) * rr * 0.82 - p.s / 2, p.s, p.s);
    }

    st.nhom.forEach(function (g, i) {
      var dang = i === st.focus, mo = st.focus >= 0 && !dang, g0 = g.qa, c = Math.cos(g0), sn = Math.sin(g0), n = g.tia, px = g.qx, py = g.qy;
      cx.globalAlpha = mo ? 0.12 : 0.3;                        // nan từ tâm tới nút
      cx.strokeStyle = g.mau;
      cx.lineWidth = 1;
      cx.beginPath();
      cx.moveTo(C.x + c * RM * 0.35, C.y + sn * RM * 0.3);
      cx.lineTo(px - c * 17, py - sn * 17);
      cx.stroke();
      if (td) {                                                // một hạt chạy dọc nan từ tâm ra nút (chuyển động như bản đồ máy chủ, nhẹ)
        var u = (td * 0.00022 + i * 0.37) % 1, hx = C.x + c * RM * 0.35, hy = C.y + sn * RM * 0.3;
        cx.globalAlpha = (mo ? 0.3 : 0.85) * Math.sin(u * Math.PI);
        cx.fillStyle = g.mau;
        cx.fillRect(hx + (px - c * 17 - hx) * u - 1.5, hy + (py - sn * 17 - hy) * u - 1.5, 3, 3);
      }
      var sp = n > 1 ? Math.min(2.4, 0.35 + n * 0.09) : 0, cham = [], a0 = mo ? 0.22 : dang ? 0.9 : 0.5;
      for (var pha = 0; pha < 3; pha++) {                      // chùm tia xoè quạt: một tia một việc thật, chấm trắng ở đầu; ba nhóm tia thở lệch pha
        cx.globalAlpha = a0 * (td ? 0.7 + 0.3 * Math.sin(td * 0.0013 + pha * 2.1 + i) : 1);
        cx.beginPath();
        for (var k = pha; k < n; k += 3) {
          var a = g0 + (n > 1 ? (k / (n - 1) - 0.5) * sp : 0) + Math.sin(td * 0.00025 + k * 1.7 + i) * 0.04;
          var L = (28 + ((k * 7 + i * 3) % 7) * 4) * (td ? 1 + 0.06 * Math.sin(td * 0.0009 + k * 1.3 + i) : 1);
          var x2 = px + Math.cos(a) * L, y2 = py + Math.sin(a) * L;
          cx.moveTo(px + Math.cos(a) * 17, py + Math.sin(a) * 17);
          cx.lineTo(x2, y2);
          cham.push(x2, y2);
        }
        cx.stroke();
      }
      cx.globalAlpha = a0;
      cx.fillStyle = M.chu;
      cx.beginPath();
      for (k = 0; k < cham.length; k += 2) { cx.moveTo(cham[k] + 1.6, cham[k + 1]); cx.arc(cham[k], cham[k + 1], 1.6, 0, PI2); }
      cx.fill();
      if (g.loe > 0 && t - g.loe < 900) {                     // loé: vòng sáng nở ra một lần khi số vừa tăng
        var el_ = (t - g.loe) / 900;
        cx.globalAlpha = (1 - el_) * 0.9;
        cx.lineWidth = 2;
        cx.strokeStyle = g.mau;
        cx.beginPath();
        cx.arc(px, py, 16 + el_ * 26, 0, PI2);
        cx.stroke();
      }
      if (g.xung > 0 && t - g.xung < 400) {                   // thao tác thật (gửi, lấy về, xong việc: số đổi): một tia sáng chạy từ tâm ra nút (B24-UX4)
        var u2 = (t - g.xung) / 400, x0 = C.x + c * RM * 0.35, y0 = C.y + sn * RM * 0.3, dx = px - c * 17 - x0, dy = py - sn * 17 - y0;
        cx.globalAlpha = 1;
        cx.lineWidth = 2.5;
        cx.strokeStyle = g.mau;
        cx.beginPath();
        cx.moveTo(x0 + dx * Math.max(0, u2 - 0.35), y0 + dy * Math.max(0, u2 - 0.35));
        cx.lineTo(x0 + dx * u2, y0 + dy * u2);
        cx.stroke();
      }
      cx.globalAlpha = mo ? 0.5 : 1;                           // nút tròn viền màu nhấn, số mono; đang chọn thì tô đặc và to ra (B24-UX4); thở rất nhẹ
      cx.beginPath();
      cx.arc(px, py, (dang ? 18 : 15) + (td ? 0.7 * Math.sin(td * 0.0017 + i * 1.1) : 0), 0, PI2);
      cx.fillStyle = dang ? g.mau : M.nen;
      cx.fill();
      cx.lineWidth = 1.5;
      cx.stroke();
      if (g.can) {                                             // có việc chờ bạn: vòng sáng toả nhẹ (đứng yên khi giảm chuyển động hay máy yếu)
        var ph = td ? ((td / 1800) + i * 0.17) % 1 : 0.35;
        cx.globalAlpha = (mo ? 0.4 : 1) * (1 - ph) * 0.9;
        cx.lineWidth = 2;
        cx.beginPath();
        cx.arc(px, py, 18 + ph * 10, 0, PI2);
        cx.stroke();
        cx.globalAlpha = mo ? 0.5 : 1;
      }
      cx.fillStyle = dang ? M.nen : M.chu;
      cx.font = '600 14px ' + M.mono;
      if ('letterSpacing' in cx) cx.letterSpacing = '0px';
      cx.textBaseline = 'middle';
      cx.fillText(String(g.so), px, py + 0.5);
      cx.textBaseline = 'alphabetic';
    });

    cx.font = '600 14px ' + M.mono;                              // tên tâm vẽ sau nút, trên nền tối: nút không đè chữ
    cx.textAlign = 'center';
    if ('letterSpacing' in cx) cx.letterSpacing = '1px';
    var tam = 'Trợ lý của bàn'.toUpperCase(), tw = cx.measureText(tam).width;
    // vòng nút hẹp hơn chữ: tên tâm xuống dưới vòng, không đè nút
    var ty = tw / 2 + 6 > R * (1 + 0.7 * z) - 17 ? C.y + R * 0.9 * (1 + 0.7 * z) + 26 : C.y;
    nhanHop = [{ ten: tam, x0: C.x - tw / 2 - 6, x1: C.x + tw / 2 + 6, y0: ty - 8, y1: ty + 12 }];
    cx.globalAlpha = 0.85;
    cx.fillStyle = M.nen;
    cx.fillRect(C.x - tw / 2 - 6, ty - 8, tw + 12, 20);
    cx.globalAlpha = 0.95;
    cx.fillStyle = M.chu;
    cx.fillText(tam, C.x, ty + 7);
    cx.setTransform(dpr, 0, 0, dpr, 0, 0);
    if (!hep && z < 0.98) {                                   // tên mọi nhóm đặt xa nút, sát cột thẻ; mũi tên ngang màu nhóm tới thẻ; nhóm đang chọn sáng lên
      cx.font = '600 14px ' + M.mono;
      if ('letterSpacing' in cx) cx.letterSpacing = '3px';
      st.nhom.forEach(function (g, i) {
        var p = viTri(i), ben = i < TRAI ? -1 : 1, dang = i === st.focus, mo = st.focus >= 0 && !dang, chu = g.ngan.toUpperCase();
        if (!g.w) g.w = cx.measureText(chu).width;
        var x0 = g.mx - ben * 30, dau = g.mx - ben * 3, w = g.w, d2 = null;
        var khe = ben * (x0 - C.x) - R * (1 + 0.7 * z) - 21;    // chỗ giữa cột thẻ và vòng nút: nhãn dài hơn thì xuống dòng, không đè nút
        if (w > khe) {
          if (g.khe !== Math.round(khe)) { g.khe = Math.round(khe); g.cat = haiDong(chu, khe); }
          chu = g.cat[0]; w = g.cat[1]; d2 = g.cat[2];
        }
        var y = Math.max(g.ct + (d2 ? 33 : 16), Math.min(g.cb - 6, p.y - 28)), ya = y - 3.5, y0 = d2 ? y - 17 : y;
        var x1 = x0 - ben * w;
        cx.globalAlpha = (1 - z) * (mo ? 0.3 : dang ? 0.6 : 0.35);  // đường mảnh từ nhãn về nút
        cx.strokeStyle = g.mau;
        cx.lineWidth = 1;
        cx.beginPath();
        cx.moveTo(x1 - ben * 6, ya);
        cx.lineTo(p.x + ben * 17, p.y);
        cx.stroke();
        cx.globalAlpha = (1 - z) * (mo ? 0.35 : 1);            // mũi tên: thân ngang, đầu tam giác màu nhóm
        cx.beginPath();
        cx.moveTo(x0 + ben * 5, ya);
        cx.lineTo(dau - ben * 5, ya);
        cx.stroke();
        cx.fillStyle = g.mau;
        cx.beginPath();
        cx.moveTo(dau, ya);
        cx.lineTo(dau - ben * 7, ya - 4);
        cx.lineTo(dau - ben * 7, ya + 4);
        cx.closePath();
        cx.fill();
        cx.globalAlpha = (1 - z) * 0.85;                       // nền sau chữ để tia không đè lên tên
        cx.fillStyle = M.nen;
        cx.fillRect(Math.min(x0, x1) - 4, y0 - 13, w + 8, y - y0 + 17);
        nhanHop.push({ ten: d2 ? chu + ' ' + d2 : chu, x0: Math.min(x0, x1) - 4, x1: Math.min(x0, x1) + w + 4, y0: y0 - 13, y1: y + 4 });
        // tên nhóm mờ vẫn đạt AA (5,6:1 trên nền nhãn)
        cx.globalAlpha = (1 - z) * (mo ? 0.75 : 1);
        cx.fillStyle = dang ? g.mau : M.chu2;
        cx.textAlign = ben < 0 ? 'left' : 'right';
        cx.fillText(chu, x0, y0);
        if (d2) cx.fillText(d2, x0, y);
      });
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
    // 3 giây đầu (tải trang, dựng màn), tab ẩn, cửa sổ không có tiêu điểm (máy đang lo việc khác), khoảng trống > 0,5 giây: không đo
    if (ts - fps.bat < KHOI || document.hidden || (document.hasFocus && !document.hasFocus()) || !fps.truoc || ts - fps.truoc > 500) { fps.t0 = ts; fps.n = 0; }
    else if (++fps.n && ts - fps.t0 >= 1000) {                 // mỗi giây một mẫu; trung vị 5 mẫu: một lần giật không hạ bản đồ
      fps.mau.push(fps.n * 1000 / (ts - fps.t0));
      fps.t0 = ts; fps.n = 0;
      if (fps.mau.length >= 5) {
        var tv = fps.mau.slice().sort(function (a, b) { return a - b; })[2];
        fps.mau = [];
        if (tv < 30) { st.cap++; hat = taoHat(HAT_HA); hinh(); }   // hạ một bậc: bớt hạt, thôi trôi; lần hai thì đứng yên
      }
    }
    fps.truoc = ts;
    st.ha = st.cap >= 2;
    veKhung(ts);
    if (st.ha) {                                               // bậc 2: focus đứng yên, dừng vòng; 30 giây sau thử lại ở bậc 1
      dung(); ve1();
      clearTimeout(tHoi);
      tHoi = setTimeout(function () { st.cap = 1; st.ha = false; hinh(); chay(); }, HOI);
      return;
    }
    if (st.chay) { st.xin++; id = window.requestAnimationFrame(vong); }
  }
  function chay() {
    if (st.chay || st.loi || !cx) return;
    st.giam = laGiam();
    if (st.giam || st.ha || document.hidden || !du) {
      if (!zDen && st.zoom) { st.zoom = 0; zNhom = -1; zT0 = null; }   // không có vòng để thu ra từ từ: về toàn cảnh ngay
      if (thay && !document.hidden) ve1();
      return;
    }
    st.chay = true;
    fps.truoc = fps.bat = 0;
    fps.mau = [];
    st.xin++;
    id = window.requestAnimationFrame(vong);
  }
  function dung() {
    st.chay = false;
    if (id) { window.cancelAnimationFrame(id); id = 0; }
  }

  function trung(e) {
    var r = san.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top, s = 1 + 0.7 * st.zoom;
    var tot = -1, gan = Infinity;                               // nút sát nhau (thêm nút màn khai): chọn nút gần nhất, không phải nút đầu tiên
    for (var i = 0; i < st.nhom.length; i++) {
      var p = viTri(i), dx = Math.abs(p.x - x), dy = Math.abs(p.y - y);
      if (dx < 20 * s && dy < 20 * s && dx * dx + dy * dy < gan) { gan = dx * dx + dy * dy; tot = i; }
    }
    return tot;
  }
  /* bấm nút: phóng vào nhóm rồi mở màn của nhóm (màn đó hiện dần lên, kieu.css); bấm nền hay Esc khi đang phóng thì lùi ra */
  var zDi = '';
  function di() {
    var m = zDi;
    zDi = '';
    if (m) location.hash = '#man=' + m;
  }
  function phong(i) {
    if (i >= 0) { zNhom = i; datFocus(i, tCuoi); }
    zDi = i >= 0 ? st.nhom[i].man : '';
    zTu = st.zoom;
    zDen = i >= 0 ? 1 : 0;
    zT0 = null;
    if (!st.chay) { st.zoom = zDen; if (!zDen) zNhom = -1; ve1(); di(); }
  }
  window.addEventListener('hashchange', function () {        // quay về Hôm nay từ màn của một nhóm: bản đồ thu từ nhóm đó ra toàn cảnh
    if (khoi.closest('[hidden]') || !zDen && !st.zoom) return;
    zDi = ''; zDen = 0; zT0 = null;
    // thu ra khi vòng chạy lại (khối hiện, IntersectionObserver gọi chay); bản đồ ngoài màn (nằm dưới danh sách Hôm nay) thì về toàn cảnh ngay
    if (tinh() || zNhom < 0 || !du) { st.zoom = 0; zNhom = -1; } else zTu = st.zoom = 1;
    if (!window.IntersectionObserver) chay();
  });
  san.addEventListener('pointermove', function (e) {
    var i = trung(e), c = i < 0 && e.target.closest && e.target.closest('[data-bd-nhom]');
    if (c) i = st.nhom.findIndex(function (n) { return n.ma === c.dataset.bdNhom; });
    if (i >= 0) {
      re = true;
      if (i !== st.focus) { datFocus(i, tCuoi); if (!st.chay) ve1(); }
    } else re = false;
  });
  san.addEventListener('pointerleave', function () { re = false; tDoi = null; });
  san.addEventListener('focusin', function (e) {               // Tab tới thẻ: nhóm đó sáng như khi rê chuột
    var c = e.target.closest && e.target.closest('[data-bd-nhom]'), i = c ? st.nhom.findIndex(function (n) { return n.ma === c.dataset.bdNhom; }) : -1;
    if (i >= 0) { re = true; datFocus(i, tCuoi); if (!st.chay) ve1(); }
  });
  san.addEventListener('focusout', function () { re = false; tDoi = null; });
  if (window.MutationObserver) new MutationObserver(docSo).observe($('so'), { childList: true });
  san.addEventListener('click', function (e) {
    if (e.target.closest && e.target.closest('a')) return;       // bấm thẻ là mở màn của nhóm
    var i = trung(e);
    if (i >= 0 && BV.coMan(st.nhom[i].man)) phong(i); else if (zDen > 0) phong(-1);   // bấm nền thì lùi ra toàn cảnh; màn chưa có thì không đi đâu
  });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && zDen > 0) phong(-1); });
  document.addEventListener('visibilitychange', function () { if (document.hidden) dung(); else chay(); });
  if (mq && mq.addEventListener) mq.addEventListener('change', function () { st.giam = laGiam(); if (st.giam) { dung(); ve1(); } else chay(); });
  if (window.IntersectionObserver) {
    new IntersectionObserver(function (ds) {                   // ló vài điểm ảnh thì vẽ một khung; thấy từ một phần tư khối mới chạy vòng
      var e = ds[ds.length - 1];
      thay = e.isIntersecting;
      du = thay && e.intersectionRatio >= 0.25;
      if (!du) dung();
      if (thay) { hinh(); chay(); }
    }, { threshold: [0, 0.25] }).observe(san);
  }
  if (window.ResizeObserver) new ResizeObserver(function () { if (!st.nhom.length) return; hinh(); if (!st.chay && thay) ve1(); }).observe(san);
  if (!cx) hong(new Error('trình duyệt không hỗ trợ'));
  hat = taoHat(HAT);
  st.giam = laGiam();

  BV.man['ban-do'] = function (s) {
    try { veDuLieu(s); } catch (e) { hong(e); }                   // lỗi dữ liệu cũng hiện trong khối, không chỉ ở console
  };
  function veDuLieu(s) {
    var t = (s && s.tram) || {}, x = BV.hs.H(), ds = gom(t, x), so = tong(t, ds), nk = nhatKy(t);
    so.choGui = BV.so(t).choGui;
    var keToan = ((t.khoa && t.khoa.quyen) || []).indexOf('ke-toan') >= 0;
    // bàn kế toán: nút "Việc của bàn" cùng nguồn với mục menu cùng tên (W-197, so-sach.js đặt BV.viecBan từ /api/ke-toan)
    if (keToan) { var vb = BV.viecBan || { so: 0, ds: [] }; ds.viec = vb.ds; so.viec = vb.so; }
    // việc đang chờ bạn của từng nhóm (nút nhấp nháy nhẹ): file chờ gửi, việc chờ hay đang làm, file Drive cần sửa
    var can = { gui: so.choGui, viec: keToan ? so.viec : so.mo, drive: x.nhac.length };
    /* khu do màn khác khai (BV.khai, noi 'ban-do') theo quyền: số và tên việc thật lấy từ dem(t) của màn đó */
    var khu = (BV.khu || []).filter(function (k) { return k.noi === 'ban-do' && BV.duoc(k.chi, t) && BV.coMan(k.man); }).map(function (k) {
      var d = {};
      try { d = (k.dem && k.dem(t)) || {}; } catch (e) { if (window.console) console.error(e); }
      var dd = (Array.isArray(d.ds) ? d.ds : []).map(String);
      return { ma: 'man-' + k.man, ten: k.ten, ngan: k.ten, man: k.man, ds: dd, so: typeof d.so === 'number' && d.so >= 0 ? Math.floor(d.so) : dd.length, can: Number(d.can) || 0 };
    });
    var k = JSON.stringify([ds, so, nk, x.ho, can, keToan, khu]);
    veVao(t);
    if (k === khoa) return;
    khoa = k;
    var cu = {}, trai = BV.lai($('bd-trai')), phai = BV.lai($('bd-phai'));
    st.nhom.forEach(function (g) { cu[g.ma] = g.hien; });
    var tat = NHOM.map(function (n) {
      var kt = n.ma === 'viec' && keToan;
      return { ma: n.ma, ten: kt ? 'Việc của bàn' : n.ten, ngan: kt ? 'Việc bàn' : n.ngan, man: kt ? 'so-sach' : n.man, ds: ds[n.ma], so: so[n.ma] == null ? ds[n.ma].length : so[n.ma], can: can[n.ma] || 0 };
    }).concat(khu);
    GOC = chiaGoc(tat.length);
    st.nhom = tat.map(function (g, i) {
      g.t0 = null;
      g.loe = cu[g.ma] != null && g.so > cu[g.ma] && !tinh() ? -1 : 0;   // số vừa tăng (việc, file mới): nút loé một lần
      g.xung = cu[g.ma] != null && g.so !== cu[g.ma] && !tinh() ? -1 : 0;  // số đổi theo một thao tác thật: tia chạy từ tâm ra nút
      g.tia = Math.min(g.so, TRAN);
      g.hien = g.tu = cu[g.ma] == null || tinh() ? g.so : cu[g.ma];
      (i < TRAI ? trai : phai).appendChild(veThe(g));
      return g;
    });
    veNk(nk);
    veCay(x);
    if (st.focus >= st.nhom.length) st.focus = -1;
    lop();
    M = null;                                                  // màu đọc lại lúc vẽ khung sau, không ép tính kiểu ngay khi Hôm nay đang vẽ
    if (thay) { hinh(); if (!st.chay) ve1(); }
  }
  BV.banDo = {
    tt: function () {
      var r = san.getBoundingClientRect();
      return { nhom: st.nhom.map(function (g, i) { var p = W ? viTri(i) : { x: 0, y: 0 }; return { ma: g.ma, ten: g.ten, so: g.so, tia: g.tia, x: Math.round(r.left + p.x), y: Math.round(r.top + p.y) }; }),
        chay: st.chay, ha: st.ha, cap: st.cap, giam: laGiam(), hat: hat.length, nhe: nhe, xin: st.xin, khung: st.khung, focus: st.focus, zoom: st.zoom, loi: st.loi };
    },
    nhanChu: function () {                                      // khung các nhãn chữ vẽ trên canvas theo toạ độ trang (bài kiểm nhãn không đè nút)
      var r = san.getBoundingClientRect();
      return nhanHop.map(function (h) { return { ten: h.ten, x0: r.left + h.x0, x1: r.left + h.x1, y0: r.top + h.y0, y1: r.top + h.y1 }; });
    },
    dung: dung,
    chay: chay,
    veKhung: veKhung
  };
})();
