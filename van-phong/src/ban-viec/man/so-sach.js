/* M17 Sổ sách và Việc của bàn (bàn kế toán): ô thả bỏ sổ sách vào thư mục Ke-toan (/api/ke-toan/gui), bảy ngày qua, hôm nay đã bỏ vào,
   Mở thư mục Ke-toan, tiền qua ngân hàng chờ giải trình (/api/ke-toan/giai-trinh), mẫu sổ và tờ hướng dẫn của công ty (/api/ke-toan/so,
   /api/ke-toan/huong-dan). Lời như trang cũ (src/js/ban-viec.js ktVe, nhVe, ktQt). Bàn Việc chỉ đếm file, không đọc nội dung.
   Chữ động chỉ qua textContent; tờ hướng dẫn dựng thành phần tử, chữ trong tờ không thành mã. Nhãn loại "Thu" ghi "Tiền vào (Thu)" (P19),
   giá trị gửi đi vẫn là Thu (tram/ngan_hang.py). */
(function () {
  'use strict';
  var BV = window.BV, el = BV.el;
  var hai = function (n) { return (n < 10 ? '0' : '') + n; };
  var NHAN = { Thu: 'Tiền vào (Thu)' };

  var sec = el('section');
  sec.dataset.man = 'so-sach';
  sec.setAttribute('aria-labelledby', 'bv-t-ss');
  sec.hidden = true;
  sec.innerHTML = '<div class="chao"><h1 id="bv-t-ss" tabindex="-1"></h1></div><p class="phu dan" data-o="ss-dan"></p>' +
    '<p class="ss-loi" data-o="kt-loi" role="status" hidden></p>' +
    '<label class="tha" data-o="kt-tha" tabindex="0" role="button"><input type="file" multiple hidden><b></b><span class="phu"></span></label>' +
    '<p class="ss-noi" data-o="kt-noi" role="status" hidden></p><div class="the-mong" data-o="kt-gui" aria-live="polite"></div>' +
    '<div class="hai-cot ss-hang"><section class="the" aria-labelledby="bv-t-ss7"><div class="the-dau"><h2 id="bv-t-ss7"></h2><small class="phu" data-o="kt-tong"></small></div>' +
    '<ol class="ss-tuan" data-o="kt-tuan"></ol></section>' +
    '<section class="the" aria-labelledby="bv-t-ssn"><div class="the-dau"><h2 id="bv-t-ssn"></h2><small class="phu" data-o="kt-dem"></small></div>' +
    '<ul class="ss-ds" data-o="kt-ds"></ul><p class="hang ss-mo"></p><p class="phu nho" data-o="kt-mo-ghi"></p></section></div>' +
    '<section class="the" data-o="kq" aria-labelledby="bv-t-kq"><h2 id="bv-t-kq"></h2><p class="phu" data-o="kq-phu"></p>' +
    '<h3 class="ss-h3"><span data-o="nh-ten"></span> <small class="phu" data-o="nh-dem"></small></h3><p class="phu nho" data-o="nh-ghi"></p>' +
    '<ul class="nh-ds" data-o="nh-ds"></ul><details class="nh-xong" data-o="nh-xong" hidden><summary><span data-o="nh-xong-ten"></span> <small class="phu" data-o="nh-xong-dem"></small></summary>' +
    '<ul class="nh-ds" data-o="nh-xong-ds"></ul></details><ul class="kt-qt" data-o="kt-qt"></ul><p class="phu" data-o="kt-trong" hidden></p></section>';
  var $ = function (o) { return sec.querySelector('[data-o="' + o + '"]'); };
  var chu = function (o, c) { $(o).textContent = c; };
  sec.querySelector('h1').textContent = 'Sổ sách';
  chu('ss-dan', 'Sổ sách làm xong thì bỏ vào đây, máy tự đưa về công ty.');
  var tha = $('kt-tha'), chon = tha.querySelector('input');
  tha.querySelector('b').textContent = 'Bỏ sổ sách vào đây';
  tha.querySelector('span').textContent = 'Làm số liệu như bạn vẫn làm. Cuối ngày kéo file hay cả thư mục thả vào đây, hoặc bấm để chọn.';
  sec.querySelector('#bv-t-ss7').textContent = 'Bảy ngày qua';
  sec.querySelector('#bv-t-ssn').textContent = 'Hôm nay đã bỏ vào';
  $('kt-tuan').setAttribute('aria-label', 'Số file sổ sách bỏ vào từng ngày');
  sec.querySelector('.ss-mo').appendChild(BV.nut('Mở thư mục Ke-toan', 'kt-mo'));
  chu('kt-mo-ghi', 'Lưu thẳng file vào thư mục này cũng được: nó tự đồng bộ về máy chủ.');
  sec.querySelector('#bv-t-kq').textContent = 'Việc của bàn này';
  chu('kq-phu', 'Mẫu và cách làm do công ty giữ. Ai ngồi bàn này cũng làm theo đúng một cách.');
  chu('nh-ten', 'Tiền qua ngân hàng chờ giải trình');
  chu('nh-ghi', 'Máy chủ tự ghi từng khoản vào, ra của tài khoản công ty. Bạn chỉ cần nói mỗi khoản là khoản gì; ngày giờ và số tiền là của ngân hàng, không sửa được.');
  chu('nh-xong-ten', 'Đã giải trình trong bảy ngày qua');
  document.querySelector('main.giua').appendChild(sec);

  /* ---------- máy chủ: dòng báo khi chưa nối được (W-252) ---------- */
  function mayChu(t) {
    var n = t.noi || {}, tu = t.tuoi;
    if ((t.vang || {}).tt === 'tam') return 'Máy chủ đang khởi động lại.';
    if (n.tt === 'mat') return 'Mất kết nối với máy chủ.';
    if (n.tt === 'noi') return tu == null ? 'Chưa thấy thư mục Chung của công ty.' : tu > 600 ? 'Máy chủ im lặng ' + Math.round(tu / 60) + ' phút.' : '';
    if (tu == null) return 'Chưa thấy máy chủ.';
    return tu > 300 ? 'Không rõ máy chủ còn kết nối không.' : '';
  }

  /* ---------- bảng sổ sách: file hôm nay, bảy ngày (W-253, W-254) ---------- */
  var d0 = null, lucTai = 0, lanTai = 0, khoaTt = '', khoaQt = '', khoaNh = '', sua = {}, loai = { ra: [], vao: [], can: [] }, moHd = {};
  function veSo(d) {
    var ds = $('kt-ds');
    chu('kt-dem', d.so_hom_nay ? d.so_hom_nay + ' file' : '');
    ds.textContent = '';
    (d.hom_nay || []).forEach(function (x) {
      var li = el('li'), ten = String(x.ten).split('/').pop(), g = new Date(x.luc * 1000);
      li.appendChild(el('b', null, ten.replace(/\.[0-9a-z]+$/i, '')));
      li.appendChild(el('small', 'phu', ' lúc ' + hai(g.getHours()) + ':' + hai(g.getMinutes()) + ', ' + Number(x.kb).toLocaleString('vi-VN') + ' KB'));
      ds.appendChild(li);
    });
    if (!ds.childElementCount) ds.appendChild(el('li', 'rong', 'Hôm nay chưa có file nào. Làm xong sổ sách thì thả vào ô ở trên.'));
    var dem = {}, nay = new Date(d.ngay + 'T00:00:00'), thu = ['Chủ nhật', 'Thứ hai', 'Thứ ba', 'Thứ tư', 'Thứ năm', 'Thứ sáu', 'Thứ bảy'],
      tat = ['CN', 'T2', 'T3', 'T4', 'T5', 'T6', 'T7'], bay = [], tong = 0;
    (d.gan_day || []).forEach(function (x) { dem[x.ngay] = x.so; });
    dem[d.ngay] = d.so_hom_nay || 0;
    for (var i = 6; i >= 0; i--) {
      var x = new Date(nay);
      x.setDate(nay.getDate() - i);
      bay.push([i, x, dem[x.getFullYear() + '-' + hai(x.getMonth() + 1) + '-' + hai(x.getDate())] || 0]);
    }
    var lon = Math.max.apply(null, [1].concat(bay.map(function (y) { return y[2]; }))), ol = $('kt-tuan');
    ol.textContent = '';
    bay.forEach(function (y) {
      var n = y[2], li = el('li', [n ? 'co' : '', y[0] ? '' : 'nay']), cot = el('i', 'cot');
      tong += n;
      li.setAttribute('aria-label', (y[0] ? thu[y[1].getDay()] : 'Hôm nay') + ' ngày ' + y[1].getDate() + ': ' + (n ? n + ' file' : 'chưa có file'));
      cot.style.height = (n ? Math.max(6, Math.round(n / lon * 60)) : 3) + 'px';
      [cot, el('span', null, y[0] ? tat[y[1].getDay()] : 'Hôm nay'), el('b', null, String(y[1].getDate())), el('small', null, n ? n + ' file' : '–')].forEach(function (e) {
        e.setAttribute('aria-hidden', 'true');
        li.appendChild(e);
      });
      ol.appendChild(li);
    });
    chu('kt-tong', tong ? tong + ' file' : 'chưa có file nào');
  }

  /* ---------- tiền qua ngân hàng chờ giải trình (W-257 đến W-261) ---------- */
  var tien = function (x) { return (x.chieu === 'vao' ? '+' : '−') + Number(x.tien).toLocaleString('vi-VN') + ' đ'; };
  var luc = function (s) { var m = /^(\d{4})-(\d\d)-(\d\d) (\d\d):(\d\d)/.exec(s || ''); return m ? m[4] + ':' + m[5] + ' ngày ' + m[3] + '/' + m[2] : ''; };
  function dongNh(x, laSua) {
    var li = el('li', 'nh'), dau = el('p', 'nh-dau'), o = el('form', 'hang nh-o'), s = el('select', 'o'), g = el('input', 'o');
    li.dataset.nh = x.id;
    dau.appendChild(el('b', ['nh-tien', x.chieu === 'vao' ? 'vao' : 'ra'], tien(x)));
    dau.appendChild(el('span', 'phu', ' ' + (x.chieu === 'vao' ? 'tiền vào' : 'tiền ra') + ' lúc ' + luc(x.luc) + (x.nh || x.tk ? ', ' + (x.nh || 'tài khoản') + (x.tk ? ' đuôi ' + x.tk : '') : '')));
    li.appendChild(dau);
    li.appendChild(el('p', 'nh-nd', x.nd ? String(x.nd) : 'Ngân hàng không ghi nội dung cho khoản này.'));
    s.setAttribute('aria-label', 'Khoản này là gì');
    s.appendChild(new Option('Khoản này là gì?', ''));
    var chonSan = laSua ? x.loai : (x.goi_y || '');
    (loai[x.chieu] || []).forEach(function (l) { var op = new Option(NHAN[l] || l, l); op.selected = l === chonSan; s.appendChild(op); });
    g.type = 'text';
    g.maxLength = 300;
    g.placeholder = 'Ghi chú: cho ai, việc gì';
    g.setAttribute('aria-label', 'Ghi chú');
    g.value = laSua ? x.ghi_chu || '' : '';
    g.addEventListener('keydown', function (e) { if (e.key === 'Enter') { e.preventDefault(); ghi(li); } });   // chặn mặc định nên form không gửi lần hai
    o.appendChild(s);
    o.appendChild(g);
    var nut = BV.nut('Ghi', 'nh-ghi', null, 'chinh');
    nut.type = 'submit';   // W-179: ô ghi chú nằm trong form có nút gửi
    o.appendChild(nut);
    o.addEventListener('submit', function (e) { e.preventDefault(); });
    li.appendChild(o);
    return li;
  }
  function veNh(n) {
    n = n || {};
    var cho = n.cho || [], xong = n.xong || [], ds = $('nh-ds');
    if (!n.co) {
      if (khoaNh === 'trong') return;
      khoaNh = 'trong';
      chu('nh-dem', '');
      $('nh-xong').hidden = true;
      BV.lai(ds, el('li', 'rong', 'Chưa có khoản nào. Khi công ty nối tài khoản ngân hàng với máy chủ, mỗi khoản tiền vào, ra sẽ tự hiện ở đây; bạn chỉ chọn nó là khoản gì (lương, ứng lương, chi hoạt động, rút tiền mặt...) rồi bấm Ghi.'));
      return;
    }
    loai = n.loai || loai;
    var dangSua = xong.filter(function (x) { return sua[x.id]; }), con = xong.filter(function (x) { return !sua[x.id]; });
    var k = JSON.stringify([cho.map(function (x) { return x.id; }), xong.map(function (x) { return [x.id, x.loai, x.ghi_chu]; }), Object.keys(sua)]);
    if (k === khoaNh) return;
    khoaNh = k;
    /* giữ chữ đang gõ dở và chỗ đang đứng: một khoản mới về không xoá mất dòng người dùng đang điền */
    var giu = {}, a = document.activeElement, dang = a && a.closest ? a.closest('[data-o="nh-ds"] li[data-nh]') : null, the = a && a.tagName;
    [].forEach.call(ds.querySelectorAll('li[data-nh]'), function (li) { giu[li.dataset.nh] = [li.querySelector('select').value, li.querySelector('input').value]; });
    chu('nh-dem', n.so_cho ? n.so_cho + ' khoản' + (n.so_cho > cho.length ? ', đang hiện ' + cho.length + ' khoản cũ nhất' : '') : '');
    ds.textContent = '';
    dangSua.map(function (x) { return dongNh(x, true); }).concat(cho.map(function (x) { return dongNh(x); })).forEach(function (li) {
      var g = giu[li.dataset.nh];
      if (g) { if (g[0]) li.querySelector('select').value = g[0]; li.querySelector('input').value = g[1]; }
      ds.appendChild(li);
      if (dang && li.dataset.nh === dang.dataset.nh) { var e = li.querySelector(the === 'SELECT' ? 'select' : the === 'INPUT' ? 'input' : 'button'); if (e) e.focus(); }
    });
    if (!ds.childElementCount) ds.appendChild(el('li', 'rong', 'Mọi khoản đã được giải trình. Có khoản mới là nó hiện ở đây.'));
    $('nh-xong').hidden = !con.length;
    chu('nh-xong-dem', con.length ? con.length + ' khoản' : '');
    var xd = $('nh-xong-ds');
    xd.textContent = '';
    con.forEach(function (x) {
      var li = el('li', 'nh-x');
      li.appendChild(el('b', ['nh-tien', x.chieu === 'vao' ? 'vao' : 'ra'], tien(x)));
      li.appendChild(el('em', null, NHAN[x.loai] || x.loai));
      li.appendChild(el('span', 'phu', (x.ghi_chu || x.nd || '') + ', lúc ' + luc(x.luc)));
      li.appendChild(BV.nut('Sửa', 'nh-sua', { nh: x.id }, ['nho', 'rong']));
      xd.appendChild(li);
    });
  }
  function ghi(li) {
    var l = li.querySelector('select').value, g = li.querySelector('input').value.trim(), nut = li.querySelector('[data-lam="nh-ghi"]');
    if (!l) { BV.bao('Chọn khoản này là gì rồi bấm Ghi.', true); li.querySelector('select').focus(); return; }
    if ((loai.can || []).indexOf(l) >= 0 && g.length < 3) { BV.bao('Loại “' + l + '” cần ghi chú: tiền đi đâu, cho ai, việc gì.', true); li.querySelector('input').focus(); return; }
    nut.disabled = true;
    BV.post('/api/ke-toan/giai-trinh', { id: li.dataset.nh, loai: l, ghi_chu: g }).then(function (j) {
      nut.disabled = false;
      if (!j) return;
      delete sua[li.dataset.nh];
      khoaNh = '';
      BV.bao('Đã ghi. Lời giải trình tự về máy chủ.');
      tai();
    });
  }
  BV.lam['nh-ghi'] = function (b) { ghi(b.closest('li[data-nh]')); };
  BV.lam['nh-sua'] = function (b) { sua[b.dataset.nh] = 1; khoaNh = ''; if (d0) veNh(d0.ngan_hang); var s = $('nh-ds').querySelector('li[data-nh="' + CSS.escape(b.dataset.nh) + '"] select'); if (s) s.focus(); };

  /* ---------- quy trình của bàn kế toán: sổ tháng này từ mẫu, tờ hướng dẫn (W-262 đến W-264) ---------- */
  /* tờ hướng dẫn Markdown đơn giản (##, danh sách đánh số, gạch đầu dòng, **đậm**, `mã`): dựng từng phần tử, chữ chỉ qua textContent */
  function dong(cha, s) {
    String(s).split(/(\*\*[^*]+\*\*|`[^`]+`)/).forEach(function (m) {
      if (!m) return;
      cha.appendChild(/^\*\*/.test(m) ? el('b', null, m.slice(2, -2)) : /^`/.test(m) ? el('code', null, m.slice(1, -1)) : document.createTextNode(m));
    });
    return cha;
  }
  function to(chuMd) {
    var f = document.createDocumentFragment(), muc = null, cuoi = null;
    String(chuMd || '').split('\n').forEach(function (l) {
      var m;
      if (/^#\s/.test(l)) return;
      if ((m = l.match(/^##+\s+(.*)/))) { muc = null; f.appendChild(dong(el('h3'), m[1])); } else if ((m = l.match(/^(\d+\.|-)\s+(.*)/))) {
        var k = m[1] === '-' ? 'ul' : 'ol';
        if (!muc || muc.tagName.toLowerCase() !== k) { muc = el(k); f.appendChild(muc); }
        cuoi = muc.appendChild(dong(el('li'), m[2]));
      } else if ((m = l.match(/^\s{2,}-\s+(.*)/)) && muc && cuoi) {
        var con = cuoi.querySelector('ul') || cuoi.appendChild(el('ul'));
        con.appendChild(dong(el('li'), m[1]));
      } else if (l.trim()) { muc = null; f.appendChild(dong(el('p'), l.trim())); }
    });
    return f;
  }
  function veQt(ds, coChung) {
    ds = ds || [];
    var k = JSON.stringify([ds, !!coChung]);
    if (k === khoaQt) return;
    khoaQt = k;
    $('kt-trong').hidden = !!ds.length;
    if (!ds.length) chu('kt-trong', 'Chưa có mẫu sổ và tờ hướng dẫn nào cho bàn kế toán. Khi người điều hành cài một quy trình trên máy chủ (ví dụ sổ quỹ), mẫu và tờ hướng dẫn tự về bàn này sau chừng một phút, không phải cài gì trên máy.');
    var ul = $('kt-qt');
    ul.textContent = '';
    ds.forEach(function (q) {
      var li = el('li', 'kt-q'), ten = el('div', 'kt-ten'), nut = el('div', 'hang'), hd = el('div', 'kt-hd'), id = 'bv-kt-hd-' + String(q.ma).replace(/[^a-z0-9-]/gi, '');
      ten.appendChild(el('b', null, q.ten));
      ten.appendChild(el('span', 'phu', q.mo_ta || ''));
      if (q.so) nut.appendChild(BV.nut(q.co ? 'Mở sổ tháng này' : 'Tạo sổ tháng này từ mẫu', 'kt-so', { ma: q.ma }, 'chinh'));
      var b = BV.nut('Xem hướng dẫn', 'kt-hd', { ma: q.ma });
      b.setAttribute('aria-expanded', 'false');
      b.setAttribute('aria-controls', id);
      nut.appendChild(b);
      hd.id = id;
      hd.hidden = true;
      [ten, nut, hd].forEach(function (e) { li.appendChild(e); });
      ul.appendChild(li);
      if (moHd[q.ma]) moTo(b, moHd[q.ma]);
    });
  }
  function moTo(b, chuMd) {
    var hd = document.getElementById(b.getAttribute('aria-controls'));
    BV.lai(hd, to(chuMd));
    hd.hidden = false;
    b.setAttribute('aria-expanded', 'true');
    b.textContent = 'Đóng hướng dẫn';
  }
  BV.lam['kt-hd'] = function (b) {
    var ma = b.dataset.ma, hd = document.getElementById(b.getAttribute('aria-controls'));
    if (b.getAttribute('aria-expanded') === 'true') {
      delete moHd[ma];
      hd.hidden = true;
      hd.textContent = '';
      b.setAttribute('aria-expanded', 'false');
      b.textContent = 'Xem hướng dẫn';
      return;
    }
    fetch('/api/ke-toan/huong-dan?ma=' + encodeURIComponent(ma), { cache: 'no-store' }).then(function (r) { return r.json(); })
      .then(null, function () { return { loi: 'Bàn Việc không trả lời.' }; }).then(function (j) {
        if (!j || j.loi) { BV.bao(j && j.loi ? String(j.loi) : 'Bàn Việc không trả lời.', true); return; }
        moHd[ma] = String(j.chu || '');
        moTo(b, moHd[ma]);
      });
  };
  BV.lam['kt-so'] = function (b) {
    b.disabled = true;
    BV.post('/api/ke-toan/so', { ma: b.dataset.ma }).then(function (j) {
      b.disabled = false;
      if (!j) return;
      BV.bao(j.moi ? 'Đã tạo ' + j.ten + ' từ mẫu của công ty, nằm trong thư mục Ke-toan.' + (j.mo ? ' Đang mở bằng Excel.' : '')
        : j.mo ? 'Đang mở ' + j.ten + '.' : 'Sổ nằm trong thư mục Ke-toan: ' + j.ten, !j.mo && !j.moi);
      khoaQt = '';
      tai();
    });
  };
  BV.lam['kt-mo'] = function () { BV.post('/api/mo', { noi: 'ke-toan' }); };

  /* ---------- hỏi /api/ke-toan (W-014): khi mở màn, sau mỗi việc, và 15 giây một lần khi màn đang mở ---------- */
  function tai() {
    lucTai = Date.now();
    var lan = ++lanTai;            // chỉ lời của lần hỏi sau cùng được vẽ: lời cũ về muộn không đè lời mới
    return fetch('/api/ke-toan', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (d) {
      if (lan !== lanTai) return;
      var l = $('kt-loi'), so = document.querySelector('.moi-man [data-dem="viec-ban"]');
      // W-197: số trên Việc của bàn = sổ tháng chưa tạo + khoản chờ giải trình, như trang bản 60
      var qt = d && !d.loi ? (d.quy_trinh || []).filter(function (q) { return q.so && !q.co; }) : [];
      var n = d && !d.loi ? qt.length + (d.ngan_hang && d.ngan_hang.co ? d.ngan_hang.so_cho || 0 : 0) : 0;
      if (so) so.textContent = n ? String(n) : '';
      // nút "Việc của bàn" trên bản đồ đọc cùng số này (lệnh 07:17 mục 3: menu và bản đồ một nguồn)
      BV.viecBan = { so: n, ds: qt.map(function (q) { return String(q.ten || q.ma || ''); }) };
      if (BV.man['ban-do'] && BV.ui.s) BV.man['ban-do'](BV.ui.s);
      if (!d || d.loi || !d.hom_nay) {
        l.textContent = d && d.loi ? String(d.loi) : 'Bàn Việc chưa trả lời. Thử lại sau vài giây.';
        l.hidden = false;
        return;
      }
      l.hidden = true;
      d0 = d;
      veNh(d.ngan_hang);
      veQt(d.quy_trinh, d.co_chung);
      veSo(d);
    }, function () { if (lan !== lanTai) return; var l = $('kt-loi'); l.textContent = 'Không gọi được Bàn Việc trên máy này. Thử lại sau vài giây.'; l.hidden = false; });
  }

  /* ---------- bỏ file vào thư mục Ke-toan (W-255): như Gửi file lên máy chủ (M10), đích là /api/ke-toan/gui ---------- */
  function guiDi(tat, truoc) {
    var G = BV.gui, hong = (truoc || []).slice(), ds = [], da = 0, i = 0, o = $('kt-gui');
    tat.slice(0, G.MAX).forEach(function (x) { var l = G.loiTruoc(x.f); if (l) hong.push({ ten: x.f.name, loi: l }); else ds.push(x); });
    o.textContent = ds.length ? 'Đang bỏ ' + ds.length + ' file vào sổ sách…' : '';
    function tho() {
      if (i >= ds.length) return Promise.resolve();
      var x = ds[i++];
      return fetch('/api/ke-toan/gui', { method: 'POST', headers: { 'X-Tram': '1', 'X-Ten': encodeURIComponent(x.f.name), 'X-Duong': encodeURIComponent(x.duong || ''),
        'Content-Type': 'application/octet-stream' }, body: x.f })
        .then(function (r) { return r.json(); })
        .then(null, function () { return { loi: 'Không đọc được file này. Đóng file nếu đang mở ở chương trình khác rồi gửi lại.' }; })
        .then(function (j) { if (j && j.loi) hong.push({ ten: (x.duong ? x.duong + '/' : '') + x.f.name, loi: String(j.loi) }); else da++; return tho(); });
    }
    var bon = [];
    for (var k = 0; k < Math.min(G.SONG, ds.length); k++) bon.push(tho());
    return Promise.all(bon).then(function () {
      o.textContent = '';
      var ul = el('ul', 'ss-hong');
      hong.slice(0, 50).forEach(function (x) { var li = el('li'); li.appendChild(el('b', null, x.ten)); li.appendChild(el('span', 'phu', ' ' + x.loi)); ul.appendChild(li); });
      if (hong.length) o.appendChild(ul);
      if (da) BV.bao('Đã bỏ ' + da + ' file vào sổ sách. Máy tự đưa về máy chủ.' + (hong.length ? ' ' + hong.length + ' file không gửi được, xem lý do ở từng mục.' : ''));
      else if (hong.length) BV.bao(hong.length === 1 ? hong[0].loi : hong.length + ' file không gửi được, lý do ghi ở từng mục.', true);
      tai();
    });
  }
  tha.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); chon.click(); } });
  chon.addEventListener('change', function () {
    var ds = [].map.call(chon.files, function (f) { return { f: f, duong: '' }; });
    chon.value = '';
    if (ds.length) guiDi(ds);
  });
  ['dragenter', 'dragover'].forEach(function (k) {
    document.addEventListener(k, function (e) { if (!sec.hidden) { e.preventDefault(); tha.classList.add('tren'); } });
  });
  document.addEventListener('dragleave', function () { tha.classList.remove('tren'); });
  document.addEventListener('drop', function (e) {
    if (sec.hidden) return;
    e.preventDefault();
    tha.classList.remove('tren');
    BV.gui.gom(e.dataTransfer).then(function (g) { guiDi(g[0], g[1]); });
  });

  var coQuyen = false;            // bàn có quyền ke-toan (như ktBan của trang cũ): bàn khác không hỏi /api/ke-toan (máy chủ trả 403)
  window.addEventListener('hashchange', function () { if (!sec.hidden && coQuyen) tai(); });
  BV.man['so-sach'] = function (s) {
    var t = (s && s.tram) || {}, loi = mayChu(t), n = $('kt-noi');
    n.hidden = !loi;
    if (loi) n.textContent = loi + ' File bạn bỏ vào vẫn nằm yên trong thư mục và tự về máy chủ khi nối được.' + (t.tuoi == null ? ' Mở mục Máy này để chỉ chỗ thư mục Chung.' : '');
    coQuyen = ((t.khoa || {}).quyen || []).indexOf('ke-toan') >= 0;
    // quyền hay tình trạng nối đổi: hỏi lại ngay. Chỉ lấy noi.tt: noi.luc đổi 15 giây một lần (tram/suc_khoe.py)
    var k = JSON.stringify([coQuyen, (t.noi || {}).tt, t.tuoi == null]), doi = k !== khoaTt;
    khoaTt = k;
    if (!coQuyen) { d0 = null; return; }
    // màn mở: 15 giây một lần; màn ẩn: chỉ để đếm số của Việc của bàn (W-197), 60 giây một lần
    if (doi || Date.now() - lucTai > (sec.hidden ? 60000 : 15000)) tai();
  };
  BV.soSach = { tai: tai, tha: function (files) { return guiDi([].map.call(files, function (f) { return { f: f, duong: '' }; })); } };
})();
