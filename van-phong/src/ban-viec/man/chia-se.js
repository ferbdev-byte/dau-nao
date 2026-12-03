/* M18 Thư mục được chia sẻ: tài liệu người khác chia sẻ trên Drive, máy chủ giữ bản. Mở từng thư mục, lọc loại file, xếp, gõ vài chữ để tìm
   (không dấu cũng được), rồi Lấy về (/api/lay-chung, hỏi /api/tra-chung tới khi máy chủ đưa file). Danh mục (/api/thu-muc-chung) chỉ hỏi
   khi màn đang mở. Lời như trang cũ (src/js/ban-viec.js veChung, veChungDs). Chữ động chỉ qua textContent. */
(function () {
  'use strict';
  var BV = window.BV, el = BV.el;
  /* M18 có nút trên bản đồ khi bàn có mục được chia sẻ: số là file trong các mục (tram.chung) */
  BV.khai({ man: 'chia-se', ten: 'Thư mục được chia sẻ', noi: 'ban-do', chi: 'chia-se', dem: function (t) { return { so: (t.chung && t.chung.so_tep) || 0, ds: [] }; } });
  var LOAI = [['', 'Tất cả'], ['w', 'Word'], ['x', 'Excel'], ['p', 'PowerPoint'], ['pdf', 'PDF'], ['a', 'Ảnh'], ['k', 'Khác']];
  var ds = null, khoa = '', lanTai = 0, cho = null, loai = '', xep = 'moi';      // cho: {id, p} thư mục đang mở; null là danh sách các mục

  var sec = el('section');
  sec.dataset.man = 'chia-se';
  sec.setAttribute('aria-labelledby', 'bv-t-cs');
  sec.hidden = true;
  sec.innerHTML = '<div class="chao"><h1 id="bv-t-cs" tabindex="-1"></h1> <small class="phu" data-o="ctm-so"></small></div><p class="phu dan" data-o="cs-dan"></p>' +
    '<section class="the"><form class="hang ctm-timf" role="search"><input class="o" type="search" id="bv-ctm-tim" data-o="ctm-tim" autocomplete="off" maxlength="200"><button class="nut nho" type="submit">Tìm</button></form>' +
    '<div class="ctm-ds" data-o="ctm-ds"></div></section>';
  var $ = function (o) { return sec.querySelector('[data-o="' + o + '"]'); };
  sec.querySelector('h1').textContent = 'Thư mục được chia sẻ';
  $('cs-dan').textContent = 'Tài liệu người khác chia sẻ cho bạn trên Drive; máy chủ giữ bản, kể cả khi người chia sẻ đã nghỉ. Mở từng thư mục, lọc theo loại file (Word, Excel, PDF...), xếp mới sửa trước, hay gõ vài chữ của tên để tìm; bấm Lấy về là file về Kệ giấy tờ đã lấy về.';
  $('ctm-tim').setAttribute('aria-label', 'Tìm trong thư mục được chia sẻ');
  $('ctm-tim').placeholder = 'Tìm theo tên file hay thư mục, gõ không dấu cũng được';
  document.querySelector('main.giua').appendChild(sec);

  var khongDau = function (x) { return String(x).normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/đ/g, 'd').replace(/Đ/g, 'D').toLowerCase(); };
  function loaiCua(ten) {
    var e = ((/\.([^./]+)$/.exec(ten) || [])[1] || '').toLowerCase();
    return /^(docx?|odt|rtf)$/.test(e) ? 'w' : /^(xlsx?|xlsm|ods|csv)$/.test(e) ? 'x' : /^(pptx?|odp)$/.test(e) ? 'p' : e === 'pdf' ? 'pdf'
      : /^(jpe?g|png|gif|webp|heic|bmp|tiff?|svg)$/.test(e) ? 'a' : 'k';
  }
  function ngay(s) {
    var d = new Date(s * 1000), h = new Date(), hq = new Date(h - 864e5), g = String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0');
    return d.toDateString() === h.toDateString() ? 'Hôm nay ' + g : d.toDateString() === hq.toDateString() ? 'Hôm qua ' + g
      : ['Chủ nhật', 'Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy'][d.getDay()] + ' ' + d.getDate() + '/' + (d.getMonth() + 1) + ' ' + g;
  }
  var nutMuc = function (di, ten, phu) {
    var b = el('button', 'ctm-muc');
    b.type = 'button';
    b.dataset.ctmDi = di;
    b.appendChild(el('b', null, ten));
    b.appendChild(el('small', 'phu', phu));
    var li = el('li');
    li.appendChild(b);
    return li;
  };

  function ve() {
    var o = $('ctm-ds');
    if (!ds) return;
    var q = khongDau($('ctm-tim').value.trim()), m0 = cho && ds.find(function (m) { return m.id === cho.id; });
    if (cho && !m0) cho = null;
    var p = cho ? cho.p : '', tien = p ? p + '/' : '', pv = [], dem = {};
    (m0 ? [m0] : ds).forEach(function (m) { (m.ds || []).forEach(function (x) { if (!tien || x.duong.indexOf(tien) === 0) pv.push([m, x]); }); });
    pv.forEach(function (v) { var l = loaiCua(v[1].duong); dem[l] = (dem[l] || 0) + 1; });
    var so = function (a, b) { return xep === 'moi' ? b[1].luc - a[1].luc : a[1].duong.localeCompare(b[1].duong, 'vi'); };
    var dong = function (v, tu) {
      var m = v[0], x = v[1], r = x.duong.slice(tu.length), i = r.lastIndexOf('/'), ten = r.slice(i + 1), noi = i > 0 ? r.slice(0, i) : '', li = el('li', 'ctm-tep'), nd = el('span', 'nd');
      nd.appendChild(el('b', null, ten)).title = ten;
      nd.appendChild(el('small', 'phu', [m0 ? noi : m.ten + (noi ? '/' + noi : ''), x.kb + ' KB', 'sửa ' + ngay(x.luc)].filter(Boolean).join(', ')));
      li.appendChild(nd);
      li.appendChild(BV.nut('Lấy về', 'ctm-lay', { id: m.id, duong: x.duong }, 'nho'));
      return li;
    };
    var f = document.createDocumentFragment(), loc = el('div', 'hang ctm-loc');
    loc.setAttribute('role', 'group');
    loc.setAttribute('aria-label', 'Loại file');
    LOAI.forEach(function (l) {
      if (l[0] && !dem[l[0]]) return;
      var b = BV.nut(l[1] + ' ', 'ctm-loai', { loai: l[0] }, ['nho', 'ctm-chip']);
      b.appendChild(el('small', 'phu', String(l[0] ? dem[l[0]] : pv.length)));
      b.setAttribute('aria-pressed', String(loai === l[0]));
      loc.appendChild(b);
    });
    var nhan = el('label', 'ctm-xep', 'Xếp '), s = el('select', 'o');
    [['moi', 'Mới sửa trước'], ['ten', 'Tên A–Z']].forEach(function (x) { var op = new Option(x[1], x[0]); op.selected = xep === x[0]; s.appendChild(op); });
    s.dataset.o = 'ctm-xep';
    nhan.appendChild(s);
    loc.appendChild(nhan);
    f.appendChild(loc);
    if (cho) {
      var ph = p ? p.split('/') : [], dg = el('nav', 'hang ctm-dg');
      dg.setAttribute('aria-label', 'Đang ở');
      var buoc = function (di, ten, cuoi) { var b = BV.nut(ten, null, { ctmDi: di }, ['nho', 'rong']); if (cuoi) b.setAttribute('aria-current', 'true'); dg.appendChild(b); };
      buoc('', 'Tất cả');
      dg.appendChild(el('span', null, '›'));
      buoc(m0.id + '|', m0.ten, !ph.length);
      ph.forEach(function (x, i) { dg.appendChild(el('span', null, '›')); buoc(m0.id + '|' + ph.slice(0, i + 1).join('/'), x, i === ph.length - 1); });
      dg.appendChild(BV.nut('Lấy cả thư mục này (' + pv.length + ' file)', 'ctm-lay', { id: m0.id, thuMuc: p }, ['nho', 'chinh']));
      f.appendChild(dg);
    }
    var khop = function (v) { return (!loai || loaiCua(v[1].duong) === loai) && (!q || khongDau(m0 ? v[1].duong.slice(tien.length) : v[0].ten + '/' + v[1].duong).indexOf(q) >= 0); };
    var ul = el('ul', 'ctm-ul');
    if (q || loai) {          // tìm hay lọc loại: một danh sách phẳng trong phạm vi đang mở
      var ra = pv.filter(khop).sort(so);
      ra.slice(0, 300).forEach(function (v) { ul.appendChild(dong(v, m0 ? tien : '')); });
      f.appendChild(ra.length ? ul : el('p', 'phu', 'Không có file nào khớp.'));
      if (ra.length > 300) f.appendChild(el('p', 'phu', 'Còn ' + (ra.length - 300) + ' file nữa; gõ thêm chữ cho gọn.'));
    } else if (!cho) {        // các mục được chia sẻ, mỗi mục như một thư mục
      ds.forEach(function (m) { ul.appendChild(nutMuc(m.id + '|', m.ten, (m.ds || []).length + ' file, máy chủ giữ qua bàn ' + m.ban)); });
      f.appendChild(ul);
    } else {                  // trong một thư mục: thư mục con trước, rồi file
      var con = {}, tep = [];
      pv.forEach(function (v) { var r = v[1].duong.slice(tien.length), i = r.indexOf('/'); if (i > 0) con[r.slice(0, i)] = (con[r.slice(0, i)] || 0) + 1; else tep.push(v); });
      Object.keys(con).sort(function (a, b) { return a.localeCompare(b, 'vi'); }).forEach(function (t) { ul.appendChild(nutMuc(m0.id + '|' + tien + t, t, con[t] + ' file')); });
      tep.sort(so).slice(0, 300).forEach(function (v) { ul.appendChild(dong(v, tien)); });
      f.appendChild(ul.childElementCount ? ul : el('p', 'phu', 'Thư mục trống.'));
      if (tep.length > 300) f.appendChild(el('p', 'phu', 'Còn ' + (tep.length - 300) + ' file nữa; gõ tên vào ô tìm.'));
    }
    var dang = document.activeElement && o.contains(document.activeElement) ? document.activeElement.dataset.o || '' : '';
    BV.lai(o, f);
    if (dang === 'ctm-xep') o.querySelector('select').focus();
  }

  function tai() {
    var lan = ++lanTai;            // chỉ lời của lần hỏi sau cùng được vẽ
    return fetch('/api/thu-muc-chung', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (j) {
      if (lan !== lanTai) return;
      if (!j || j.loi) { BV.lai($('ctm-ds'), el('p', 'phu', j && j.loi ? String(j.loi) : 'Bàn Việc chưa trả lời. Thử lại sau vài giây.')); return; }
      ds = j.muc || [];
      ve();
    }, function () { khoa = ''; });
  }
  sec.addEventListener('click', function (e) {
    var b = e.target.closest('[data-ctm-di]');
    if (!b) return;
    var di = b.dataset.ctmDi, i = di.indexOf('|');
    cho = di ? { id: di.slice(0, i), p: di.slice(i + 1) } : null;
    loai = '';
    ve();
    var h = $('ctm-ds').querySelector('[aria-current="true"]') || $('ctm-ds').querySelector('button');
    if (h) h.focus();
  });
  sec.addEventListener('change', function (e) { if (e.target.dataset.o === 'ctm-xep') { xep = e.target.value; ve(); } });
  $('ctm-tim').addEventListener('input', ve);
  sec.querySelector('.ctm-timf').addEventListener('submit', function (e) { e.preventDefault(); ve(); });   // W-179: Enter trong ô tìm
  BV.lam['ctm-loai'] = function (b) { loai = b.dataset.loai; ve(); var c = $('ctm-ds').querySelector('[data-loai="' + loai + '"]'); if (c) c.focus(); };
  BV.lam['ctm-lay'] = function (b) {
    var ca = b.dataset.thuMuc != null;
    b.disabled = true;
    BV.post('/api/lay-chung', ca ? { id: b.dataset.id, thu_muc: b.dataset.thuMuc } : { id: b.dataset.id, duong: b.dataset.duong }).then(function (j) {
      if (!j) { b.disabled = false; return; }
      BV.bao(ca ? 'Đã xin máy chủ cả thư mục. File về Kệ giấy tờ đã lấy về.' : 'Đã xin máy chủ. File về Kệ giấy tờ đã lấy về sau ít giây.');
      var n = 0;
      (function hoi() {              // máy chủ trả lời qua hộp thư: hỏi 2 giây một lần, tối đa 3 phút
        if (++n > 90) { b.disabled = false; return; }
        setTimeout(function () {
          fetch('/api/tra-chung?ma=' + encodeURIComponent(j.ma || ''), { cache: 'no-store' }).then(function (r) { return r.json(); }).then(null, function () { return {}; }).then(function (r) {
            if (!r || !r.tt) return hoi();
            b.disabled = false;
            if (r.tt === 'da-giao') {
              var ten = String(r.file || '').split('/').pop();
              BV.bao(r.so ? 'Đã lấy về ' + r.so + ' file, trong thư mục ' + ten + ' ở Kệ giấy tờ đã lấy về. File về máy này dần trong ít phút.' : 'Đã lấy về: ' + ten);
            } else BV.bao(r.loi ? String(r.loi) : 'Máy chủ không đưa được file này.', true);
          });
        }, 2000);
      })();
    });
  };

  window.addEventListener('hashchange', function () { if (!sec.hidden) tai(); });
  BV.man['chia-se'] = function (s) {
    var c = ((s && s.tram) || {}).chung || { so_muc: 0, so_tep: 0 }, k = c.so_muc + '|' + c.so_tep;
    $('ctm-so').textContent = c.so_muc ? '(' + c.so_tep + ' file)' : '';
    if (k !== khoa && !sec.hidden) { khoa = k; tai(); }
  };
})();
