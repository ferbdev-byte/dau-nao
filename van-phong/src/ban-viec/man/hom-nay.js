/* M06 Hôm nay: lời chào, "Cần bạn làm", tủ bốn nút (lọc File của tôi), Chờ gửi, ba con số, khối ba việc. Khung tĩnh ở than.html; ở đây chỉ
   đặt chữ (textContent) và dựng danh sách. File đổi ngăn thì số đổi ngay, tờ giấy bay trong cảnh tủ (canh.js) nếu có 3D. */
(function () {
  'use strict';
  var BV = window.BV, el = BV.el, G = BV.gio;
  var sec = document.querySelector('[data-man="hom-nay"]');
  var $ = function (o) { return sec.querySelector('[data-o="' + o + '"]'); };
  var NGAN = { lam: 'Đang làm', cho: 'Chờ duyệt', xong: 'Đã xong', duyet: 'Đã duyệt' };
  var BAN_NAY = 'ban-nay-hong';
  var loc = '', khoa = '', truoc = null, kt = null, ktLuc = 0, laKt = false;

  var nho = function (k) { try { return localStorage.getItem(k); } catch (e) { return null; } };
  BV.lam['ba-viec-ro'] = function () {
    try { localStorage.setItem('bls-tram-hd', '1'); } catch (e) { /* không nhớ được thì chỉ ẩn lần này */ }
    $('ba-viec').hidden = true;
  };
  /* nút Chọn file… của ô gửi: mở màn Gửi file và hộp chọn file của nó (cùng một đường gửi; thả file thì gui.js nhận ở mọi chỗ) */
  BV.lam['chon-file'] = function () {
    location.hash = '#man=gui';
    var i = document.querySelector('[data-man="gui"] input[type="file"]');
    if (i) i.click();
  };
  /* thẻ Câu hỏi thường gặp: các câu chung của cột Trợ lý; bấm thì mở cột và trả lời ở đó */
  $('cau-ds').addEventListener('click', function (e) { if (e.target.closest('button') && BV.tl) BV.tl.mo(true); });
  function veCau() {
    var ds = BV.tl && BV.tl.cau ? BV.tl.cau() : [], o = $('cau-ds');
    $('cau-thuong').hidden = !ds.length;
    if (o.childElementCount === ds.length) return;
    BV.lai(o);
    ds.forEach(function (g) { o.appendChild(BV.nut(g[1], 'tl-hoi', { hoi: g[0] }, ['nho', 'tl-cau'])); });
  }
  [].forEach.call(sec.querySelectorAll('[data-ngan]'), function (b) {
    b.addEventListener('click', function () { loc = loc === b.dataset.ngan ? '' : b.dataset.ngan; khoa = ''; ve(BV.ui.s); });
  });

  /* mọi file của bàn: trong hồ sơ, chưa vào hồ sơ, bản đã duyệt đã gắn, kệ đã duyệt */
  function moiFile(x) {
    var ds = [], co = {};
    var them = function (t, ngan) { if (!co[t.ma]) { co[t.ma] = 1; ds.push({ ma: t.ma, ten: t.ten, o: ngan, tu: t.tu }); } };
    x.ho.forEach(function (h) { h.tep.forEach(function (t) { them(t, t.o); }); });
    x.le.forEach(function (t) { them(t, t.o); });
    x.ho.forEach(function (h) { h.duyet.forEach(function (d) { them(d, 'duyet'); }); });
    x.ke.forEach(function (k) { them(k, 'duyet'); });
    return ds;
  }

  /* biểu tượng theo loại việc, cùng màu nhóm đó trên bản đồ (không phải ô tick: không viền ô, có hình) */
  var HINH = { ho: 'M3.5 7.5a2 2 0 012-2h4l2 2h7a2 2 0 012 2v8a2 2 0 01-2 2h-13a2 2 0 01-2-2z', viec: 'M9 5h6M9 5a2 2 0 00-2 2v0h10v0a2 2 0 00-2-2M7 7H5.5v13h13V7H17M9 13l2 2 4-4',
    nhac: 'M12 4l9 16H3zM12 10v4M12 17h.01', 'tro-ly': 'M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z', ke: 'M12 4v11M7.5 10.5L12 15l4.5-4.5M5 19h14' };
  function dongViec(loai, chinh, phu, nut) {
    var li = el('li', 'viec'), nd = el('div'), b = li.appendChild(el('span', 'bieu')), N = document.querySelector('svg').namespaceURI;
    var sv = b.appendChild(document.createElementNS(N, 'svg')), d = sv.appendChild(document.createElementNS(N, 'path'));
    b.dataset.loai = loai;
    b.setAttribute('aria-hidden', 'true');
    sv.setAttribute('class', 'i');
    sv.setAttribute('viewBox', '0 0 24 24');
    d.setAttribute('d', HINH[loai]);
    chinh.title = chinh.textContent;                            // tên đủ khi ô hẹp cắt bằng dấu ba chấm
    nd.appendChild(chinh);
    [].concat(phu).forEach(function (p) { if (p) nd.appendChild(el('span', 'phu', p)); });
    li.appendChild(nd);
    if (nut) li.appendChild(nut);
    return li;
  }
  var lien = function (chu, den, lop) { var a = el('a', ['nut', 'nho'].concat(lop || []), chu); a.href = '#man=' + den; return a; };

  function veCanLam(t, x) {
    var ds = BV.lai($('ds-viec')), h = x.ho[0], hs = BV.hs, b;
    if (h) {
      b = el('b', null, h.ten + ' ');
      b.appendChild(el('span', 'ma', h.ma));
      var phu = [hs.cauChinh(h)];
      if (h.kieu === 'duyet') {
        if (h.tep.length) phu.push('Tài liệu trong hồ sơ (' + h.tep.length + ' file của tôi)');
        if (h.duyet[0]) phu.push('Bản duyệt gần nhất: ' + G.ngay(h.duyet[0].tu));
      } else phu.push('Việc thường, không có quy trình duyệt');
      ds.appendChild(dongViec('ho', b, phu, BV.nut('Làm tiếp', 'mo-ho', { ho: h.ma }, ['nho', 'chinh'])));
    } else {
      var li = el('li', 'trong');
      li.appendChild(el('b', null, x.co_drive ? 'Chưa có hồ sơ nào' : 'Máy chủ chưa gửi dữ liệu Drive cho bàn này'));
      li.appendChild(el('p', 'phu', !x.co_drive ? 'Phần này hiện lên sau lượt lấy Drive kế tiếp của máy chủ (15 phút một lần trong giờ làm). Nếu để lâu vẫn vậy, báo người điều hành.'
        : x.le.length ? 'Bạn có ' + x.le.length + ' file trên Drive chưa vào hồ sơ nào. Mở một hồ sơ rồi gắn file vào: Bàn Việc không tự gộp file theo tên.'
          : 'Máy chủ chưa thấy file nào trong thư mục của bạn trên Drive công ty. Xem mục Để file ở đâu, rồi mở hồ sơ khi đã có file.'));
      var hg = el('div', 'hang');
      hg.appendChild(lien('Mở hồ sơ mới', 'ho-so', 'chinh'));
      hg.appendChild(lien('Để file ở đâu', 'de-file'));
      li.appendChild(hg);
      ds.appendChild(li);
    }
    /* việc được giao đang chờ hay đang làm (tối đa hai): Cần bạn làm là chỗ đầu tiên nhân viên nhìn */
    // mọi bàn mở màn Việc được giao (có chính việc đó); Việc của bàn ở Sổ sách là quy trình sổ kế toán (W-197), không phải việc được giao
    /* review UX 18:41 (C2): việc trợ lý đang làm thay bạn tách xuống nhóm "Trợ lý đang làm giúp bạn" cuối danh sách, không đếm là việc của bạn */
    var v0 = t.viec || {}, tlDs = [], soGiao = 0;
    [['lam', 'Việc được giao, trợ lý đang làm'], ['cho', 'Việc được giao, đang chờ']].forEach(function (k) {
      ((v0[k[0]] || {}).ds || []).forEach(function (y) {
        if (soGiao >= 2 || !y || !y.ten) return;
        soGiao++;
        var ten = String(y.ten).trim();                            // FR-024: tên toàn gạch ngang thì không in ra
        var li = dongViec('viec', el('b', null, /^[-\s]*$/.test(ten) ? '(Việc chưa đặt tên)' : ten), k[1], lien('Mở việc', 'viec-giao'));
        li.classList.add('viec-giao');
        if (k[0] === 'lam') { li.classList.add('giup'); tlDs.push(li); } else ds.appendChild(li);
      });
    });
    var phuDem = 0;
    x.nhac.slice(0, 2).forEach(function (n) {
      phuDem++;
      ds.appendChild(dongViec('nhac', el('b', null, tenTheoMa(x, n.ma) || 'Một file trên Drive'), hs.NHAC[n.loai] || '',
        BV.nut('Sửa', 'mo-drive', { tep: n.ma, nhac: '1' }, 'nho')));
    });
    var tl = t.tac_nhan || [], tn = tl[0];
    if (tn) {
      var v = String(tn.viec || '').trim();
      tlDs.push(dongViec('tro-ly', el('b', null, BV.tenTl ? BV.tenTl(t, tn.ten) : 'Trợ lý của bàn'),
        BV.tlDung && BV.tlDung(t) ? 'đã dừng' : !v ? 'Đang chờ việc' : /^[-\s]+$/.test(v) ? '(Việc chưa đặt tên)' : v, lien('Xem việc', 'tro-ly')));
      tlDs[tlDs.length - 1].classList.add('giup');
      if (v && !(BV.tlDung && BV.tlDung(t))) tlDs[tlDs.length - 1].classList.add('dang-lam');   // chấm thở ở góc biểu tượng (B24-UX4, man/_dong.css)
    }
    if (x.ke[0]) {
      phuDem++;
      ds.appendChild(dongViec('ke', el('b', null, x.ke[0].ten), 'Vào kệ đã duyệt ' + G.ngay(x.ke[0].tu), BV.nut('Lấy về', 'lay', { tep: x.ke[0].ma }, 'nho')));
    }
    if (!phuDem) ds.appendChild(el('li', ['viec', 'rong', 'phu'], 'Không có lời nhắc nào từ máy chủ.'));
    if (tlDs.length) {
      var nh = el('li', 'nhom-tl');
      nh.appendChild(el('h3', null, 'Trợ lý đang làm giúp bạn'));
      ds.appendChild(nh);
      tlDs.forEach(function (l) { ds.appendChild(l); });
    }
  }
  /* một nguồn đếm "cần bạn làm" (review UX 18:41, N2): chip ở Hôm nay và chuông cùng đọc. Khớp đúng các dòng veCanLam dựng, trừ nhóm trợ lý:
     hồ sơ đang làm, việc được giao đang chờ (chung hạn hai dòng với việc trợ lý đang làm, xét việc đang làm trước), tối đa hai lời nhắc, bản kệ mới. */
  BV.canLam = function (t) {
    var x = BV.hs.H(), v = t.viec || {}, hop = function (k) { return ((v[k] || {}).ds || []).filter(function (y) { return y && y.ten; }).length; };
    var lam = Math.min(2, hop('lam'));
    return (x.ho[0] ? 1 : 0) + Math.min(2 - lam, hop('cho')) + Math.min(2, x.nhac.length) + (x.ke[0] ? 1 : 0);
  };
  function tenTheoMa(x, ma) {
    var f = moiFile(x).find(function (y) { return y.ma === ma; });
    return f ? f.ten : '';
  }

  function veTu(x, ds) {
    [].forEach.call(sec.querySelectorAll('[data-ngan]'), function (b) {
      var n = b.dataset.ngan;
      b.querySelector('b').textContent = String(ds.filter(function (f) { return f.o === n; }).length);
      b.setAttribute('aria-pressed', String(loc === n));
    });
    $('loc-ngan').textContent = loc ? NGAN[loc] : 'Tất cả ngăn';
    var ul = BV.lai($('ds-file')), hien = loc ? ds.filter(function (f) { return f.o === loc; }) : ds;
    if (!hien.length) ul.appendChild(el('li', 'phu', loc ? 'Ngăn này chưa có file nào.' : 'Chưa có file nào trên Drive.'));
    hien.slice(0, 40).forEach(function (f) {
      var li = el('li'), meta = el('span', 'meta');
      li.appendChild(el('span', 'ten', f.ten));
      meta.appendChild(BV.hs.nhan(f.o));
      if (f.tu) meta.appendChild(document.createTextNode(G.truoc(f.tu)));
      li.appendChild(meta);
      if (f.o !== 'mat') {
        var b = BV.nut('Mở', 'mo-drive', { tep: f.ma }, 'nho');
        b.setAttribute('aria-label', 'Mở ' + f.ten + ' trên Drive');
        li.appendChild(b);
      }
      ul.appendChild(li);
    });
  }

  /* file đổi ngăn (Đang làm, Chờ duyệt, Đã xong) so với lần vẽ trước: một tờ giấy bay */
  function bay(ds) {
    var nay = {};
    ds.forEach(function (f) { if (/^(lam|cho|xong)$/.test(f.o)) nay[f.ma] = f.o; });
    if (truoc && !sec.hidden && BV.canh && BV.canh.bay) {
      var doi = Object.keys(nay).find(function (m) { return truoc[m] && truoc[m] !== nay[m]; });
      if (doi) BV.canh.bay(truoc[doi], nay[doi]);
    }
    truoc = nay;
  }

  function veChoGui(t) {
    var h = t.hop_gui, c = $('cho-gui'), mat = (t.noi || {}).tt === 'mat';
    c.hidden = !h;
    /* mất kết nối: thẻ Chờ gửi lên đầu cột phải: Rút lại thấy ngay ở 1366x690 (design-decision mục 8) mà không đẩy Cần bạn làm xuống (review UX
       N8, bố cục anh chốt: hai việc đầu trong màn đầu); nối lại thì thẻ về chỗ cũ cạnh File của tôi */
    var cho = sec.querySelector(mat ? '.hom-phai' : '.hai-cot');
    if (mat && c.parentNode !== cho) cho.prepend(c); else if (!mat && c.parentNode !== cho) cho.appendChild(c);
    if (!h) return;
    var o = BV.lai($('cho-gui-ds'));
    /* Rút lại đứng đầu thẻ: ở 1366x690 thấy ngay, không phải cuộn (design-decision mục 8) */
    (h.da_gui || []).filter(function (x) { return !/^(dang-rut|cho-thu-hoi|da-rut)$/.test(x.tt); }).slice(0, 2).forEach(function (x) {
      var p = el('p', 'da-gui');
      p.appendChild(el('span', 'phu', 'Đã gửi lúc ' + G.gioPhut(x.luc) + ':'));
      p.appendChild(el('b', null, x.ten));
      p.appendChild(BV.nut('Rút lại', 'hg-rut', { ten: x.ten }, 'nho'));
      o.appendChild(p);
    });
    o.appendChild(el('p', ['phu', 'nho'], h.so_cho ? h.so_cho + ' file đang chờ.' + (h.tu_gui ? ' Bàn Việc tự gửi lúc ' + h.gio + '.' : '') : 'Không có file nào chờ gửi.'));
    var ul = el('ul', 'ds-cho');
    (h.cho || []).slice(0, 5).forEach(function (x) {
      var li = el('li');
      li.appendChild(el('span', 'ten', x.ten));
      li.appendChild(el('small', null, Number(x.kb) + ' KB'));
      ul.appendChild(li);
    });
    var con = BV.so(t).choGui - Math.min(5, (h.cho || []).length);    // danh sách cắt ở 5 dòng: nói còn mấy file, số khớp dòng đếm và chip
    if (con > 0) ul.appendChild(el('li', 'phu', '+' + con + ' file nữa'));
    o.appendChild(ul);
    var hg = el('div', 'hang'), gui = BV.nut('Gửi ngay', 'hg', { hg: 'gui', giu: h.giu || '' }, ['nho', 'chinh']);
    gui.disabled = !h.so_cho;
    hg.appendChild(gui);
    hg.appendChild(BV.nut('Mở thư mục', 'hg', { hg: 'mo' }, 'nho'));
    o.appendChild(hg);
  }

  function veSo(t, keToan) {
    var s = BV.so(t), cho = s.cho, lam = s.lam, xong = s.xong;          // cùng nguồn với menu và nút bản đồ
    var o = keToan ? [['Sổ hôm nay', kt ? kt.nay + ' file' : '…', kt && kt.nay ? 'đã bỏ vào thư mục Ke-toan' : 'chưa có file nào'],
      ['Bảy ngày qua', kt ? kt.tuan + ' file' : '…', 'sổ sách đã nộp'],
      ['Chờ giải trình', kt ? kt.cho + ' khoản' : '…', kt && kt.cho ? 'tiền qua ngân hàng' : 'không còn khoản nào']]
      : [['Đã gửi lên', (t.so_gui || 0) + ' file', t.gui && t.gui[0] ? 'gần nhất ' + G.truoc(t.gui[0].luc) : 'chưa gửi file nào'],
        ['Đã lấy về', (t.so_nhan || 0) + ' file', t.nhan && t.nhan[0] ? 'gần nhất ' + G.truoc(t.nhan[0].luc) : 'kệ còn trống'],
        ['Việc được giao', s.mo ? s.mo + ' việc' : '0 việc', [lam && lam + ' đang làm', cho && cho + ' chờ'].filter(Boolean).concat(xong + ' việc đã xong').join(', ')]];
    var dl = BV.lai($('so'));
    o.forEach(function (x) {
      var d = el('div');
      d.appendChild(el('dt', null, x[0]));
      d.appendChild(el('dd', 'v', x[1]));
      d.appendChild(el('dd', 's', x[2]));
      dl.appendChild(d);
    });
    $('gioi-thieu').textContent = keToan ? 'Sổ sách làm xong thì bỏ vào đây, máy tự đưa về công ty.' : 'Gửi giấy tờ lên hay lấy giấy tờ về, làm ngay ở đây.';
    if (keToan && !laKt) ktLuc = 0;                      // vừa thành bàn kế toán: hỏi số ngay
    laKt = keToan;
    if (keToan && Date.now() - ktLuc > 15000) {
      ktLuc = Date.now();
      fetch('/api/ke-toan', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (j) {
        if (!j || !j.hom_nay) return;
        var nh = j.ngan_hang || {};
        kt = { nay: j.so_hom_nay || 0, tuan: (j.gan_day || []).reduce(function (a, g) { return a + (Number(g.so) || 0); }, 0), cho: nh.co ? nh.so_cho || 0 : 0 };
        khoa = '';
        ve(BV.ui.s);
      }, function () { /* chưa hỏi được: giữ dấu … */ });
    }
  }

  function ve(s) {
    var t = (s && s.tram) || {}, x = BV.hs.H(), keToan = ((t.khoa && t.khoa.quyen) || []).indexOf('ke-toan') >= 0;
    var ds = moiFile(x), vd = (t.van_de || []).find(function (v) { return v && v.ma === BAN_NAY; });
    var k = JSON.stringify([x, t.nguoi_dung, keToan, t.tac_nhan, t.hop_gui, t.so_gui, t.gui && t.gui[0], t.so_nhan, t.nhan && t.nhan[0], t.viec, kt, loc, vd,
      new Date().getHours(), new Date().toDateString()]);
    bay(ds);
    var matMC = (t.noi || {}).tt === 'mat';
    $('vien-viec').hidden = matMC;                                // số liệu đã cũ: không nói "không có gì cần xử lý"
    if (k === khoa) return;
    khoa = k;
    var gio = new Date().getHours(), ten = String(t.nguoi_dung || '').trim();
    $('loi-chao').textContent = ten ? 'Chào buổi ' + (gio < 11 ? 'sáng' : gio < 13 ? 'trưa' : gio < 18 ? 'chiều' : 'tối') + ', ' + ten + '!' : 'Chào bạn!';
    $('cau-hoi').textContent = x.ho.length ? 'Tiếp tục công việc của bạn?' : 'Hôm nay bạn làm gì?';
    var db = $('drive-bao');
    db.textContent = vd ? vd.text + ' ' + (vd.lam || '') : '';
    db.hidden = !vd;
    veCanLam(t, x);
    veCau();
    // chip cạnh lời chào đếm đúng các dòng của Cần bạn làm ngay dưới nó (một nguồn, review B24-DNA 2)
    // dòng của nhóm trợ lý (trạng thái trợ lý, việc trợ lý đang làm) không phải việc của bạn: không đếm (review delta B24-DNA 2, review UX C2)
    var nViec = BV.canLam(t);
    $('vien-viec').textContent = nViec ? nViec + ' việc cần xử lý' : 'Không có gì cần xử lý';
    veTu(x, ds);
    veChoGui(t);
    veSo(t, keToan);
    $('ba-viec').hidden = nho('bls-tram-hd') === '1';
  }
  BV.man['hom-nay'] = ve;
})();
