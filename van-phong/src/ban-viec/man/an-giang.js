/* M20 An Giang: gửi email và chốt hợp đồng với các xã, phường, đặc khu của tỉnh. Máy chủ giữ sổ; Bàn Việc ghi phiếu (/api/an-giang/sua) và
   hiện ngay lần sửa của mình. Danh sách gốc và hình các xã nằm trong /an-giang.json (đường SVG có sẵn); phân loại (pl) và đề xuất (dx) do
   máy chủ tính. Như trang cũ (src/js/an-giang.js) trừ ô ảnh nền OpenStreetMap: bản đồ không tải gì ngoài máy này (R-17), chỉ giữ liên kết
   ghi công. Kéo để dời, lăn chuột hay nút để phóng; tên xã hiện khi phóng đủ gần. Chữ động chỉ qua textContent. */
(function () {
  'use strict';
  var BV = window.BV, el = BV.el;
  /* M20 có nút trên bản đồ (bàn được giao An Giang): số là đề xuất máy chủ đang đưa, tên là tiêu đề đề xuất */
  BV.khai({ man: 'an-giang', ten: 'An Giang', noi: 'ban-do', chi: 'an-giang', dem: function (t) {
    var dx = (t.an_giang && t.an_giang.dx) || [];
    return { so: dx.length, ds: dx.map(function (x) { return x.tieu; }).filter(Boolean) };
  } });
  var NHAN_RONG = 1000;      // khung nhìn hẹp hơn chừng này (đơn vị bản đồ, cả tỉnh là 2000) thì hiện tên xã
  var LOC = [['tat', 'Tất cả'], ['cho', 'Chưa gửi'], ['gui', 'Đã gửi'], ['chot', 'Đã chốt'], ['thieu', 'Thiếu email']];
  var MUC = { cho: 'Chưa gửi', gui: 'Đã gửi email', chot: 'Đã chốt hợp đồng' };
  var AG = { nen: null, dang: false, khoa: '', loc: 'tat', tim: '', chon: '', tam: {}, vb: null, keo: null, nhan: {}, khung: 0, d: null };

  var sec = el('section');
  sec.dataset.man = 'an-giang';
  sec.setAttribute('aria-labelledby', 'bv-t-ag');
  sec.hidden = true;
  sec.innerHTML = '<div class="chao"><h1 id="bv-t-ag" tabindex="-1"></h1></div><p class="phu" data-o="ag-cho"></p><div class="ag" data-o="ag" hidden></div>';
  sec.querySelector('h1').textContent = 'An Giang';
  document.querySelector('main.giua').appendChild(sec);
  var o = sec.querySelector('[data-o="ag"]');

  var chuan = function (s) { return String(s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/đ/gi, 'd').toLowerCase(); };
  var xaCua = function (ma) { return ((AG.nen && AG.nen.xa) || []).find(function (x) { return x.ma === ma; }); };
  function tt(ma) {
    var d = AG.d, t = Object.assign({}, (d && d.tt && d.tt[ma]) || {}), m = AG.tam[ma];
    if (m) { if (t.luc && t.luc >= m.luc) delete AG.tam[ma]; else Object.assign(t, m.thay); }
    return t;
  }
  var muc = function (x) { var t = tt(x.ma); return t.hop_dong ? 'chot' : t.gui ? 'gui' : 'cho'; };
  var pl = function (ma) { var d = AG.d, t = tt(ma); return AG.tam[ma] || t.cho ? null : (d && d.pl && d.pl[ma]) || null; };   // đang chờ máy chủ ghi: phân loại cũ không còn đúng
  var dxLoc = function () { var d = AG.d; return AG.loc.indexOf('dx-') === 0 ? ((d && d.dx) || []).find(function (z) { return 'dx-' + z.ma === AG.loc; }) || null : null; };
  var email = function (x) { return (tt(x.ma).email || '').trim() || (x.email || []).join(', '); };
  function khop(x, loc, tim) {
    var m = muc(x);
    if (loc.indexOf('dx-') === 0) { var z = dxLoc(); if (!z || z.xa.indexOf(x.ma) < 0) return false; }
    if ((loc === 'cho' && m !== 'cho') || (loc === 'gui' && m !== 'gui') || (loc === 'chot' && m !== 'chot') || (loc === 'thieu' && email(x))) return false;
    var q = chuan(tim == null ? AG.tim : tim).trim();
    return !q || chuan(x.ten + ' ' + email(x) + ' ' + (x.sap_nhap || '') + ' ' + (tt(x.ma).ghi || '')).indexOf(q) >= 0;
  }
  var suaDuoc = function () { return !!(AG.d && AG.d.sua); };
  var q$ = function (c) { return o.querySelector(c); };
  var nutIco = function (chu, nhan, du) { var b = BV.nut(chu, null, du, ['nho', 'ico']); b.setAttribute('aria-label', nhan); return b; };

  /* ---------- khung, dựng một lần khi đã có file nền ---------- */
  function dung() {
    var n = AG.nen, k = n.khung || [2000, 1600], rg = n.rach_gia;
    AG.vb = [0, 0, k[0], k[1]];
    o.innerHTML = '<header class="hang ag-dau"><div class="hang ag-loc" role="group"></div><form class="ag-tim" role="search">' +
      '<input class="o" type="search" maxlength="80"><button class="nut nho" type="submit">Tìm</button></form></header><section class="ag-dx" hidden></section>' +
      '<div class="ag-than"><figure class="ag-bd"><svg></svg><div class="ag-zoom"></div><div class="ag-nhan-lop" aria-hidden="true"></div><small class="ag-osm">© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a></small>' +
      '<figcaption class="ag-chu"><span class="cho"></span><span class="gui"></span><span class="chot"></span></figcaption></figure>' +
      '<div class="ag-ben"><div class="ag-ct" aria-live="polite"></div><ul class="ag-ds"></ul></div></div>' +
      '<details class="ag-ls"><summary></summary><ol></ol></details>';
    q$('.ag-loc').setAttribute('aria-label', 'Lọc theo trạng thái');
    q$('.ag-tim input').setAttribute('aria-label', 'Tìm xã');
    q$('.ag-tim input').placeholder = 'Tên xã, phường, email, ghi chú';
    var csv = BV.nut('Xuất CSV', null, null, 'nho');
    csv.dataset.agCsv = '';
    q$('.ag-dau').appendChild(csv);
    q$('.ag-dx').setAttribute('aria-label', 'Máy chủ đề xuất');
    q$('.ag-ds').setAttribute('aria-label', 'Danh sách xã');
    q$('.ag-ls summary').textContent = 'Ai vừa sửa gì';
    ['cho', 'gui', 'chot'].forEach(function (m) { q$('.ag-chu .' + m).textContent = MUC[m]; });
    var svg = q$('.ag-bd svg'), NS = svg.namespaceURI;   // bộ đọc HTML tự đặt không gian tên SVG: không viết địa chỉ w3.org vào mã
    svg.setAttribute('viewBox', '0 0 ' + k[0] + ' ' + k[1]);
    svg.setAttribute('role', 'img');
    svg.setAttribute('aria-label', 'Bản đồ các xã, phường, đặc khu tỉnh An Giang');
    n.xa.filter(function (x) { return x.d; }).forEach(function (x) {
      var p = document.createElementNS(NS, 'path'), ti = document.createElementNS(NS, 'title');
      p.setAttribute('d', String(x.d));
      p.dataset.agMa = x.ma;
      ti.textContent = x.ten;
      p.appendChild(ti);
      svg.appendChild(p);
    });
    if (rg) {
      var g = document.createElementNS(NS, 'g'), c = document.createElementNS(NS, 'circle'), t = document.createElementNS(NS, 'text');
      g.setAttribute('class', 'ag-rg');
      g.setAttribute('aria-hidden', 'true');
      c.setAttribute('cx', rg[0]); c.setAttribute('cy', rg[1]); c.setAttribute('r', 9);
      t.setAttribute('x', rg[0] + 14); t.setAttribute('y', rg[1] + 5);
      t.textContent = 'Rạch Giá';
      g.appendChild(c);
      g.appendChild(t);
      svg.appendChild(g);
    }
    [['+', 'Phóng to', '1'], ['−', 'Thu nhỏ', '-1'], ['⤢', 'Xem cả tỉnh', '0']].forEach(function (z) { q$('.ag-zoom').appendChild(nutIco(z[0], z[1], { agZ: z[2] })); });
    AG.nhan = {};
    if (window.ResizeObserver) new ResizeObserver(function () { vb(); }).observe(svg);
    q$('.ag-tim').addEventListener('submit', function (e) { e.preventDefault(); });
    q$('.ag-tim input').addEventListener('input', function (e) { AG.tim = e.target.value; ve(true); });
    /* kéo để dời, lăn chuột để phóng: đổi viewBox của bản đồ */
    svg.addEventListener('wheel', function (e) {
      e.preventDefault();
      var r = svg.getBoundingClientRect(), v = AG.vb, px = v[0] + (e.clientX - r.left) / r.width * v[2], py = v[1] + (e.clientY - r.top) / r.height * v[3];
      var w = Math.max(120, Math.min(k[0] * 1.2, v[2] * (e.deltaY < 0 ? 0.8 : 1.25))), h = w * v[3] / v[2];
      AG.vb = [px - (px - v[0]) * w / v[2], py - (py - v[1]) * h / v[3], w, h];
      vb();
    }, { passive: false });
    svg.addEventListener('pointerdown', function (e) { AG.keo = { x: e.clientX, y: e.clientY, vb: AG.vb.slice(), di: false }; });
    svg.addEventListener('pointermove', function (e) {
      var g = AG.keo;
      if (!g) return;
      var dx = e.clientX - g.x, dy = e.clientY - g.y;
      if (!g.di && Math.abs(dx) + Math.abs(dy) < 6) return;
      if (!g.di) { g.di = true; try { svg.setPointerCapture(e.pointerId); } catch (x) { /* không giữ được con trỏ: vẫn kéo */ } }
      var r = svg.getBoundingClientRect();
      AG.vb = [g.vb[0] - dx / r.width * g.vb[2], g.vb[1] - dy / r.height * g.vb[3], g.vb[2], g.vb[3]];
      vb();
    });
    var tha = function () { setTimeout(function () { AG.keo = null; }, 0); };
    svg.addEventListener('pointerup', tha);
    svg.addEventListener('pointercancel', tha);
  }
  function vb() {
    var s = q$('.ag-bd svg');
    if (!s) return;
    s.setAttribute('viewBox', AG.vb.map(function (v) { return Math.round(v); }).join(' '));
    if (!AG.khung) AG.khung = requestAnimationFrame(function () { AG.khung = 0; try { nhanDat(); } catch (e) { /* bản đồ chưa có kích thước */ } });
  }
  function nhin(cx, cy, w) {
    var k = AG.nen.khung || [2000, 1600];
    if (cx == null) AG.vb = [0, 0, k[0], k[1]];
    else { var h = w * k[1] / k[0]; AG.vb = [cx - w / 2, cy - h / 2, w, h]; }
    vb();
  }
  /* tên xã trên bản đồ: thẻ nhỏ tên xã và việc nên làm, hiện khi phóng đủ gần (xã đang chọn thì luôn hiện) */
  function nhanDat() {
    var s = q$('.ag-bd svg'), lop = q$('.ag-nhan-lop');
    if (!lop || !AG.nen) return;
    var m = s.getScreenCTM(), rf = lop.getBoundingClientRect();
    if (!m || !rf.width) return;
    var gan = AG.vb[2] <= NHAN_RONG, pt = s.createSVGPoint();
    q$('.ag-bd').classList.toggle('gan', gan);
    AG.nen.xa.forEach(function (x) {
      var p = x.nhan || x.tam;
      if (!p || !x.d) return;
      var e = AG.nhan[x.ma];
      if (!e) { e = el('div', 'ag-nhan'); e.appendChild(el('b')); e.appendChild(el('small')); lop.appendChild(e); AG.nhan[x.ma] = e; }
      var l = pl(x.ma), mu = muc(x), ten = String(x.ten).replace(/^(Xã|Phường|Đặc khu)\s+/, ''), phu = (l && l.ten) || MUC[mu];
      if (e.firstChild.textContent !== ten) e.firstChild.textContent = ten;
      if (e.lastChild.textContent !== phu) e.lastChild.textContent = phu;
      e.className = 'ag-nhan ' + mu + (AG.chon === x.ma ? ' chon' : '');
      pt.x = p[0];
      pt.y = p[1];
      var q = pt.matrixTransform(m), a = q.x - rf.left, b = q.y - rf.top;
      var hien = (gan || AG.chon === x.ma) && khop(x, AG.loc) && a > -40 && b > -20 && a < rf.width + 40 && b < rf.height + 20;
      e.hidden = !hien;
      if (hien) e.style.transform = 'translate(' + a.toFixed(1) + 'px,' + b.toFixed(1) + 'px) translate(-50%,-50%)';
    });
  }

  /* ---------- các phần vẽ lại ---------- */
  var THAY = function (x) {
    var y = x.thay || {};
    return Object.keys(y).map(function (f) {
      return ({ gui: y.gui ? 'đánh dấu đã gửi email' : 'bỏ đánh dấu đã gửi', hop_dong: y.hop_dong ? 'chốt hợp đồng' : 'huỷ chốt hợp đồng', dt: 'sửa số điện thoại',
        email: 'sửa email', ghi: 'sửa ghi chú', lien_he: 'ghi lần liên hệ', hen: y.hen ? 'hẹn ngày ' + String(y.hen).split('-').reverse().join('/') : 'bỏ hẹn',
        tu_choi: y.tu_choi ? 'đánh dấu xã từ chối' : 'bỏ dấu từ chối' })[f];
    }).filter(Boolean).join(', ');
  };
  var lnkXa = function (ma, ten) { var b = BV.nut(ten, null, { agMa: ma }, ['nho', 'rong', 'lnk']); return b; };
  function veLs() {
    var ol = BV.lai(q$('.ag-ls ol')), ds = ((AG.d && AG.d.ls) || []).slice().sort(function (a, b) { return b.luc - a.luc; }).slice(0, 30);
    ds.forEach(function (x) {
      var li = el('li');
      li.appendChild(el('b', null, x.ai || ''));
      li.appendChild(document.createTextNode(' ' + THAY(x) + ' cho '));
      li.appendChild(lnkXa(x.ma, x.ten || x.ma));
      li.appendChild(el('small', 'phu', ' ' + BV.gio.truoc(x.luc)));
      ol.appendChild(li);
    });
    if (!ds.length) ol.appendChild(el('li', 'rong', 'Chưa ai sửa gì.'));
  }
  function veDx() {
    var dx = (AG.d && AG.d.dx) || [], s = q$('.ag-dx');
    s.hidden = !dx.length;
    BV.lai(s);
    if (!dx.length) return;
    s.appendChild(el('h2', null, 'Máy chủ đề xuất'));
    var ol = el('ol');
    dx.forEach(function (x) {
      var li = el('li', x.muc ? String(x.muc) : null), b = el('button', 'ag-dx-n'), p = el('p', 'ag-dx-x');
      b.type = 'button';
      b.dataset.agDx = x.ma;
      b.setAttribute('aria-pressed', String(AG.loc === 'dx-' + x.ma));
      b.appendChild(el('b', null, x.tieu));
      b.appendChild(el('span', 'phu', ' ' + (x.goi_y || '')));
      li.appendChild(b);
      (x.xa || []).slice(0, 6).forEach(function (m, i, a) { var z = xaCua(m); p.appendChild(lnkXa(m, z ? z.ten : m)); if (i < a.length - 1) p.appendChild(document.createTextNode(', ')); });
      if ((x.xa || []).length > 6) p.appendChild(document.createTextNode(' và ' + (x.xa.length - 6) + ' xã khác'));
      li.appendChild(p);
      ol.appendChild(li);
    });
    s.appendChild(ol);
  }
  function oNhap(t, f, nhan, kieu, dai, goi, khoa) {
    var l = el('label', 'ag-o'), e = el(kieu === 'ta' ? 'textarea' : 'input', 'o');
    l.appendChild(el('span', null, nhan));
    if (kieu === 'ta') e.rows = 3; else e.type = kieu;
    e.dataset.agF = f;
    e.maxLength = dai;
    e.placeholder = goi;
    e.value = t[f] || '';
    e.disabled = khoa;
    l.appendChild(e);
    return l;
  }
  function the(x) {
    var sua = suaDuoc(), khoa = !sua, t = tt(x.ma), m = muc(x), p = pl(x.ma), em = email(x), a = el('article', ['ag-the', m]), h = el('header', 'hang');
    var so = [x.km != null ? 'cách Rạch Giá khoảng ' + x.km + ' km (chim bay)' : '', x.dan_so ? Number(x.dan_so).toLocaleString('vi-VN') + ' người' : '', x.dtich ? x.dtich + ' km²' : ''].filter(Boolean);
    h.appendChild(el('h3', null, x.ten));
    h.appendChild(el('span', ['nhan', m], MUC[m]));
    var dong = nutIco('×', 'Đóng', null);
    dong.dataset.agDong = '';
    h.appendChild(dong);
    a.appendChild(h);
    if (p && p.nhom !== 'chot') { var pp = el('p', ['ag-pl', String(p.nhom || '')]); pp.appendChild(el('b', null, p.ten + '.')); pp.appendChild(document.createTextNode(' ' + (p.loi || ''))); a.appendChild(pp); }
    if (so.length) a.appendChild(el('p', 'phu', so.join(', ')));
    if (x.sap_nhap) a.appendChild(el('p', 'phu', 'Sáp nhập từ: ' + x.sap_nhap));
    var pe = el('p', 'ag-em');
    if (em) {
      em.split(/[\s,;]+/).filter(Boolean).forEach(function (e) {
        var l = el('a', null, e);
        l.href = 'mailto:' + e;
        pe.appendChild(l);
        var c = BV.nut('Chép', null, { agChep: e }, ['nho', 'rong', 'lnk']);
        pe.appendChild(c);
      });
    } else pe.appendChild(el('span', 'thieu', 'Chưa có email. Ghi vào ô Email bên dưới khi tìm được.'));
    a.appendChild(pe);
    var hop = el('div', 'hang ag-hop');
    [['gui', 'Đã gửi email'], ['hop_dong', 'Đã chốt hợp đồng'], ['tu_choi', 'Xã từ chối']].forEach(function (c) {
      var l = el('label'), i = el('input');
      i.type = 'checkbox';
      i.dataset.agF = c[0];
      i.checked = !!t[c[0]];
      i.disabled = khoa;
      l.appendChild(i);
      l.appendChild(document.createTextNode(' ' + c[1]));
      hop.appendChild(l);
    });
    a.appendChild(hop);
    var ng = el('div', 'hang ag-ngay'), lh = oNhap(t, 'lien_he', 'Liên hệ lần cuối', 'date', 10, '', khoa);
    if (sua) { var hn = BV.nut('Hôm nay', null, null, 'nho'); hn.dataset.agHn = ''; lh.appendChild(hn); }
    ng.appendChild(lh);
    ng.appendChild(oNhap(t, 'hen', 'Hẹn liên hệ lại', 'date', 10, '', khoa));
    a.appendChild(ng);
    a.appendChild(oNhap(t, 'dt', 'Số điện thoại liên hệ', 'tel', 40, 'Ví dụ 0296 3841 234', khoa));
    a.appendChild(oNhap(t, 'email', 'Email (khi danh sách thiếu hay sai)', 'text', 200, 'ten@angiang.gov.vn', khoa));
    a.appendChild(oNhap(t, 'ghi', 'Ghi chú', 'ta', 1000, 'Ai đã nghe máy, hẹn gì, cần gửi gì', khoa));
    var nut = el('div', 'hang ag-nut');
    if (sua) { var lu = BV.nut('Lưu', null, null, 'chinh'); lu.dataset.agLuu = ''; nut.appendChild(lu); } else nut.appendChild(el('small', 'phu', 'Bàn này chỉ được xem. Muốn sửa thì nhờ người điều hành cho phép.'));
    if (t.luc) nut.appendChild(el('small', 'phu', 'Sửa lần cuối: ' + (t.ai || '') + ', ' + BV.gio.truoc(t.luc) + (t.cho ? ' (đang chờ máy chủ ghi)' : '')));
    a.appendChild(nut);
    return a;
  }
  function ve(ep) {
    if (!AG.nen || !o.firstChild) return;
    var d = AG.d, ct = q$('.ag-ct'), dg = document.activeElement, go = dg && ct.contains(dg) && dg.dataset && dg.dataset.agF && dg.type !== 'checkbox';
    if (AG.loc.indexOf('dx-') === 0 && !dxLoc()) AG.loc = 'tat';     // đề xuất đang lọc đã hết: về tất cả
    var k = JSON.stringify([d && d.tt, AG.tam, AG.loc, AG.tim, AG.chon, d && d.ls, d && d.pl, d && d.dx, d && d.sua]);
    if (k === AG.khoa && !ep) return;
    AG.khoa = k;
    veDx();
    var xa = AG.nen.xa, loc = BV.lai(q$('.ag-loc'));
    LOC.forEach(function (l) {       // số trên nút lọc: không tính chữ đang tìm
      var b = BV.nut(l[1] + ' ', null, { agLoc: l[0] }, ['nho', 'ag-c', l[0]]);
      b.appendChild(el('b', null, String(xa.filter(function (x) { return khop(x, l[0], ''); }).length)));
      b.setAttribute('aria-pressed', String(AG.loc === l[0]));
      loc.appendChild(b);
    });
    [].forEach.call(o.querySelectorAll('.ag-bd path'), function (p) {
      var x = xaCua(p.dataset.agMa);
      if (!x) return;
      var c = muc(x) + (khop(x, AG.loc) ? '' : ' mo') + (AG.chon === x.ma ? ' chon' : '');
      if (p.getAttribute('class') !== c) p.setAttribute('class', c);
    });
    try { nhanDat(); } catch (e) { /* bản đồ chưa có kích thước */ }
    var z = dxLoc(), ds = (z ? z.xa.map(xaCua).filter(Boolean) : xa).filter(function (x) { return khop(x, AG.loc); }), ul = BV.lai(q$('.ag-ds'));
    ds.forEach(function (x) {       // lọc theo đề xuất: giữ thứ tự ưu tiên của máy chủ
      var m = muc(x), em = email(x), p = pl(x.ma), phu = p && p.ngay != null && m === 'gui' ? p.ten + ', gửi email ' + (p.ngay ? p.ngay + ' ngày trước' : 'hôm nay') : em || 'Chưa có email';
      var b = el('button', ['ag-h', m]), nd = el('span', 'nd'), li = el('li');
      b.type = 'button';
      b.dataset.agMa = x.ma;
      if (AG.chon === x.ma) b.setAttribute('aria-current', 'true');
      b.appendChild(el('i', 'cham')).setAttribute('aria-hidden', 'true');
      nd.appendChild(el('b', null, x.ten));
      nd.appendChild(el('small', 'phu', phu));
      b.appendChild(nd);
      b.appendChild(el('span', ['nhan', m], MUC[m]));
      li.appendChild(b);
      ul.appendChild(li);
    });
    if (!ds.length) ul.appendChild(el('li', 'rong', 'Không có xã nào khớp.'));
    if (!go) { var x = AG.chon && xaCua(AG.chon); BV.lai(ct, x ? the(x) : el('p', 'phu', 'Bấm một xã trên bản đồ hay trong danh sách để ghi đã gửi email, chốt hợp đồng, số điện thoại và ghi chú.')); }
    veLs();
  }

  /* ---------- ghi phiếu cho máy chủ ---------- */
  function luu(ma, thay) {
    if (!suaDuoc()) { BV.bao('Bàn này chỉ được xem trang An Giang. Muốn sửa thì nhờ người điều hành cho phép.', true); ve(true); return; }
    AG.tam[ma] = { thay: Object.assign({}, (AG.tam[ma] || {}).thay, thay), luc: Date.now() / 1000 };
    ve(true);
    var x = xaCua(ma);
    BV.post('/api/an-giang/sua', { ma: ma, thay: thay, ten: x ? x.ten : ma }).then(function (j) {
      if (!j) { delete AG.tam[ma]; ve(true); return; }
      BV.bao('Đã lưu. Máy chủ ghi vào sổ trong vài giây.');
    });
  }
  function luuTay() {
    var ma = AG.chon, t = tt(ma), th = {};
    if (!ma || !suaDuoc()) return;
    [].forEach.call(o.querySelectorAll('.ag-ct [data-ag-f]'), function (f) {
      if (f.type === 'checkbox') return;
      var v = f.value.trim();
      if (v !== String(t[f.dataset.agF] || '').trim()) th[f.dataset.agF] = v;
    });
    if (!Object.keys(th).length) { BV.bao('Không có gì thay đổi.'); return; }
    luu(ma, th);
  }
  var hai = function (n) { return (n < 10 ? '0' : '') + n; };
  var homNay = function () { var d = new Date(); return d.getFullYear() + '-' + hai(d.getMonth() + 1) + '-' + hai(d.getDate()); };
  function csv() {
    var xa = AG.nen.xa.filter(function (x) { return khop(x, AG.loc); }), c = function (v) {
      v = String(v == null ? '' : v);
      if (/^[=+\-@\t\r]/.test(v)) v = "'" + v;      // ô bắt đầu bằng = + - @ không thành công thức khi mở bằng Excel (chữ do người gõ)
      return '"' + v.replace(/"/g, '""') + '"';
    };
    var h = ['Tên', 'Loại', 'Email', 'Đã gửi email', 'Đã chốt hợp đồng', 'Số điện thoại', 'Ghi chú', 'Liên hệ lần cuối', 'Hẹn liên hệ lại', 'Từ chối', 'Phân loại', 'Việc nên làm', 'Cách Rạch Giá (km)', 'Sửa lần cuối', 'Người sửa'];
    var ds = xa.map(function (x) {
      var t = tt(x.ma), p = pl(x.ma) || {};
      return [x.ten, x.loai, email(x), t.gui || t.hop_dong ? 'Có' : 'Chưa', t.hop_dong ? 'Có' : 'Chưa', t.dt || '', t.ghi || '', t.lien_he || '', t.hen || '', t.tu_choi ? 'Có' : '',
        p.ten || '', p.loi || '', x.km == null ? '' : x.km, t.luc ? new Date(t.luc * 1000).toLocaleString('vi-VN') : '', t.ai || ''];
    });
    var b = new Blob(['﻿' + [h].concat(ds).map(function (r) { return r.map(c).join(','); }).join('\r\n')], { type: 'text/csv;charset=utf-8' }), a = document.createElement('a');
    a.href = URL.createObjectURL(b);
    a.download = 'An Giang ' + ((LOC.find(function (l) { return l[0] === AG.loc; }) || [])[1] || (dxLoc() || {}).tieu || '') + ' ' + new Date().toISOString().slice(0, 10) + '.csv';
    document.body.appendChild(a);
    a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 500);
  }
  o.addEventListener('click', function (e) {
    var g = function (c) { return e.target.closest(c); }, b;
    if ((b = g('[data-ag-loc]'))) { AG.loc = b.dataset.agLoc; ve(true); return; }
    if ((b = g('[data-ag-dx]'))) { AG.loc = AG.loc === 'dx-' + b.dataset.agDx ? 'tat' : 'dx-' + b.dataset.agDx; ve(true); return; }
    if (g('[data-ag-hn]') && AG.chon && suaDuoc()) { luu(AG.chon, { lien_he: homNay() }); return; }
    if ((b = g('[data-ag-z]'))) { var v = +b.dataset.agZ; if (!v) nhin(); else nhin(AG.vb[0] + AG.vb[2] / 2, AG.vb[1] + AG.vb[3] / 2, AG.vb[2] * (v > 0 ? 0.6 : 1.6)); return; }
    if (g('[data-ag-csv]')) { csv(); return; }
    if (g('[data-ag-dong]')) { AG.chon = ''; ve(true); return; }
    if (g('[data-ag-luu]')) { luuTay(); return; }
    if ((b = g('[data-ag-chep]'))) {
      var t = b.dataset.agChep;
      (navigator.clipboard ? navigator.clipboard.writeText(t) : Promise.reject(new Error('khong'))).then(function () { BV.bao('Đã chép ' + t); }, function () { BV.bao('Không chép được, bôi đen rồi Ctrl C.', true); });
      return;
    }
    if ((b = g('[data-ag-ma]')) && !(AG.keo && AG.keo.di)) {
      AG.chon = b.dataset.agMa;      // bấm xã là chọn xã đó; thẻ đóng bằng nút Đóng
      ve(true);
      if (AG.chon && b.tagName.toLowerCase() !== 'path') { var x = xaCua(AG.chon); if (x && x.tam) nhin(x.tam[0], x.tam[1], Math.min(AG.vb[2], 520)); }
    }
  });
  o.addEventListener('change', function (e) {
    var f = e.target.closest('[data-ag-f]');
    if (f && f.type === 'checkbox' && AG.chon) { var th = {}; th[f.dataset.agF] = f.checked; luu(AG.chon, th); }
  });

  function veMan() {
    var d = AG.d;
    sec.querySelector('[data-o="ag-cho"]').textContent = d ? '' : 'Bàn này không được dùng trang An Giang. Muốn dùng thì nhờ người điều hành cho phép.';
    o.hidden = !d;
    if (!d) return;
    if (!AG.nen) {
      if (!AG.dang) {
        AG.dang = true;
        fetch('/an-giang.json').then(function (r) { return r.json(); }).then(function (j) { AG.nen = j; AG.dang = false; veMan(); }, function () { AG.dang = false; });
      }
      return;
    }
    if (!o.firstChild) dung();
    ve(false);
  }
  window.addEventListener('hashchange', function () { if (!sec.hidden && AG.nen) requestAnimationFrame(function () { try { nhanDat(); } catch (e) { /* chưa có kích thước */ } }); });
  BV.man['an-giang'] = function (s) {
    var a = ((s && s.tram) || {}).an_giang;
    AG.d = a && a.duoc ? a : null;
    veMan();
  };
  BV.anGiang = { ve: function () { ve(true); } };
})();
