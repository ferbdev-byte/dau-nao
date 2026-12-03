/* M07 Hồ sơ: danh sách hồ sơ của bàn, mở hồ sơ mới, màn một hồ sơ. Dữ liệu là sổ hồ sơ trong /api/state (tram.ho_so); trang không sửa gì
   trên Drive, chỉ gửi lệnh có sẵn của /api/ho-so (mo, gan, go, bo-goi, lay, mo-drive) với mã máy chủ đã kể. Đổi trạng thái là kéo file trên Drive.
   Các việc mo-drive, lay, mo-ho dùng chung cho Hôm nay và ô tìm. */
(function () {
  'use strict';
  var BV = window.BV, el = BV.el, G = BV.gio;
  var TRAM = { lam: ['Đang làm'], cho: ['Chờ duyệt'], xong: ['Đã xong'] };   // tên ngăn cho người đọc, không in mã thư mục 2_ChoDuyet (review N5)
  var NHAC = { cho: 'Chờ duyệt quá 3 ngày', ten: 'Chưa đặt tên đúng luật', ngan: 'Nằm ngoài ba ngăn' };
  var H = function () { var h = (BV.ui.s && BV.ui.s.tram && BV.ui.s.tram.ho_so) || {}; return { ho: h.ho || [], le: h.le || [], ke: h.ke || [], nhac: h.nhac || [], co_drive: !!h.co_drive }; };
  var tenGon = function (ten) { return String(ten).replace(/\.[0-9a-z]{1,6}$/i, ''); };

  /* trạng thái một file: [lớp, câu ghi] */
  function ttTep(t) {
    if (t.o === 'cho') { var n = G.soNgay(t.tu); return ['cho', 'chờ duyệt' + (n > 0 ? ' ' + n + ' ngày' : '')]; }
    if (t.o === 'lam') return ['lam', 'đang làm'];
    if (t.o === 'xong') return ['xong', 'đã xong'];
    return t.o === 'mat' ? ['mat', 'không còn trên Drive'] : ['ngoai', 'nằm ngoài ba ngăn'];
  }
  var tepChinh = function (h) { return h.tep.find(function (t) { return t.o === 'cho'; }) || h.tep.find(function (t) { return t.o === 'lam'; }) || h.tep[0]; };
  function cauChinh(h) {
    var t = tepChinh(h);
    if (!t) return h.duyet.length ? h.duyet.length + ' bản đã duyệt, chưa gắn file nào của bạn' : 'Chưa gắn file nào';
    return tenGon(t.ten) + ' ' + ttTep(t)[1];
  }
  /* nhãn trạng thái: có chữ, không chỉ màu */
  function nhan(o) {
    var k = TRAM[o] ? o : o === 'duyet' ? 'duyet' : 'canh';
    return el('span', ['nhan', 'n-' + k], TRAM[o] ? TRAM[o][0] : o === 'duyet' ? 'Đã duyệt' : o === 'mat' ? 'Không còn trên Drive' : 'Ngoài ba ngăn');
  }
  BV.hs = { TRAM: TRAM, NHAC: NHAC, H: H, tenGon: tenGon, ttTep: ttTep, tepChinh: tepChinh, cauChinh: cauChinh, nhan: nhan };

  /* ---------- việc của nút (dùng chung) ---------- */
  BV.lam['mo-drive'] = function (b) {
    var tep = b.dataset.tep;
    BV.post('/api/ho-so', { lenh: 'mo-drive', tep: tep }).then(function (j) {
      if (!j) return;
      var n = b.dataset.nhac ? H().nhac.find(function (x) { return x.ma === tep; }) : null;   // nút Sửa của một lời nhắc: nhắc lại cần sửa gì
      BV.bao(n && (n.cau || NHAC[n.loai]) || 'Đã mở file trong trình duyệt.');
    });
  };
  BV.lam.lay = function (b) {
    b.disabled = true;
    BV.post('/api/ho-so', { lenh: 'lay', tep: b.dataset.tep }).then(function (j) {
      b.disabled = false;
      if (!j) return;
      BV.bao('Đã xin máy chủ. File sẽ về thư mục Tài liệu nhận của bạn.');
      var lan = 0;
      (function hoi() {
        if (lan++ >= 14) return;
        setTimeout(function () {
          fetch('/api/tra?ma=' + encodeURIComponent(j.ma || ''), { cache: 'no-store' }).then(function (r) { return r.json(); })
            .then(function (t) { if (t && t.chinh) BV.bao(String(t.chinh)); else hoi(); }, hoi);
        }, BV.ui.nhip.tra);
      })();
    });
  };
  ['gan', 'go', 'bo-goi'].forEach(function (l) {
    BV.lam[l] = function (b) {
      var hs = dang;
      BV.post('/api/ho-so', { lenh: l, hs: hs, tep: b.dataset.tep }).then(function (j) {
        if (j) BV.bao(l === 'gan' ? 'Đã gắn vào hồ sơ ' + hs + '.' : l === 'go' ? 'Đã gỡ khỏi hồ sơ. File trên Drive không đổi gì.' : 'Sẽ không gợi ý file này cho hồ sơ ' + hs + ' nữa.');
      });
    };
  });
  BV.lam['mo-ho'] = function (b) { BV.hoSo.mo(b.dataset.ho); };

  /* ---------- dựng màn ---------- */
  var sec = el('section');
  sec.dataset.man = 'ho-so';
  sec.setAttribute('aria-labelledby', 'bv-t-ho-so');
  sec.hidden = true;
  sec.innerHTML = '<div data-o="ds-panel"><div class="chao"><h1 id="bv-t-ho-so" tabindex="-1"></h1></div><p class="phu dan" data-o="ds-gioi"></p>' +
    '<ul class="ds-ho" data-o="ds-ho"></ul><form class="the hs-moi" data-o="hs-moi" autocomplete="off"><h2></h2><p class="phu" data-o="hs-noi" hidden></p>' +
    '<label for="bv-hs-ten"></label><input class="o-nhap" id="bv-hs-ten" name="ten" maxlength="120"><div class="chon-kieu" data-o="hs-kieu"></div>' +
    '<button class="nut chinh" type="submit"></button></form></div>' +
    '<div data-o="ct-panel" hidden><nav class="duong"><a href="#man=hom-nay"></a><span aria-hidden="true">/</span><button type="button" class="lien" data-lam="ve-ds"></button></nav>' +
    '<div class="dau-ho"><span class="ma" data-o="ma-ho"></span><h1 tabindex="-1" data-o="ten-ho"></h1></div>' +
    '<p class="vien-ds"><span class="vien" data-o="kieu-ho"></span><button type="button" class="nut nho" data-lam="hoi-ho" data-hoi="vuong"></button></p>' +
    '<p class="tra" data-o="tra-ho" role="status" hidden></p>' +
    '<div class="ho-luoi"><section class="the" data-o="ct-ho" aria-live="polite"></section>' +
    '<aside class="the"><h2></h2><div data-o="tat-ca"></div><details data-o="gan"><summary></summary><div data-o="gan-ds"></div></details>' +
    '<div class="doi"><h2></h2><ol data-o="doi"></ol></div></aside></div>' +
    '<div class="the goi-y" data-o="goi-y" hidden></div></div>';
  var $ = function (o) { return sec.querySelector('[data-o="' + o + '"]'); };
  $('ds-panel').querySelector('h1').textContent = 'Giấy tờ của tôi';   // tên mục ở cột lối đi (review N3)
  $('ds-gioi').textContent = 'Mỗi hồ sơ có mã riêng và do bạn mở. Bàn Việc không tự gộp file theo tên đối tác: file chỉ vào hồ sơ khi bạn gắn.';
  var form = $('hs-moi');
  form.querySelector('h2').textContent = 'Mở hồ sơ mới';
  form.querySelector('label').textContent = 'Tên hồ sơ';
  form.querySelector('input').placeholder = 'Ví dụ: Hợp đồng khách A';
  form.querySelector('button').textContent = 'Mở hồ sơ';
  [['duyet', 'Tài liệu có duyệt', 'File đi qua ba ngăn Đang làm, Chờ duyệt, Đã xong; bản đã duyệt nằm ở kệ riêng.'],
    ['viec', 'Việc thường', 'Chỉ có file và việc cần làm, không có quy trình duyệt.']].forEach(function (k, i) {
    var l = el('label'), r = el('input'), sp = el('span');
    r.type = 'radio'; r.name = 'kieu'; r.value = k[0]; r.checked = !i;
    sp.appendChild(el('b', null, k[1]));
    sp.appendChild(el('small', null, k[2]));
    l.appendChild(r); l.appendChild(sp);
    $('hs-kieu').appendChild(l);
  });
  var ct = $('ct-panel');
  ct.querySelector('nav').setAttribute('aria-label', 'Đường dẫn');
  ct.querySelector('nav>a').textContent = 'Hôm nay';
  ct.querySelector('nav>button').textContent = 'Giấy tờ của tôi';
  ct.querySelector('[data-lam="hoi-ho"]').textContent = 'Hồ sơ này đang vướng ở đâu?';
  ct.querySelector('aside>h2').textContent = 'Tất cả trong hồ sơ';
  ct.querySelector('.doi h2').textContent = 'Dòng đời hồ sơ';
  document.querySelector('main.giua').appendChild(sec);

  var dang = '', chon = null, giu = false, moGan = {}, khoa = '';
  function hien(tieuDiem) {
    $('ds-panel').hidden = !!dang;
    ct.hidden = !dang;
    if (!sec.hidden) {
      BV.ui.mo('ho-so');
      if (tieuDiem) (dang ? $('ten-ho') : $('ds-panel').querySelector('h1')).focus();
    }
  }
  BV.hoSo = {
    dang: function () { return dang; },        // hồ sơ đang mở (cột Trợ lý lấy làm ngữ cảnh)
    mo: function (ma, c) {
      dang = ma; chon = c || null; khoa = ''; moGan = {};
      $('tra-ho').hidden = true;
      ve(BV.ui.s);
      if (location.hash !== '#man=ho-so') { giu = true; location.hash = 'man=ho-so'; } else hien(true);
    }
  };
  window.addEventListener('hashchange', function () {
    if (giu) { giu = false; return; }
    if (location.hash !== '#man=ho-so' && dang) { dang = ''; khoa = ''; ve(BV.ui.s); }   // rời màn: lần sau vào là danh sách
  });
  BV.lam['ve-ds'] = function () { dang = ''; khoa = ''; ve(BV.ui.s); hien(true); };
  document.addEventListener('click', function (e) {          // bấm "Hồ sơ" ở thanh trái khi đang xem một hồ sơ: về danh sách
    if (dang && e.target.closest('a[data-den="ho-so"]')) BV.lam['ve-ds']();
  });

  form.addEventListener('submit', function (e) {
    e.preventDefault();
    var kieu = (form.querySelector('input[name="kieu"]:checked') || {}).value || 'duyet';
    BV.post('/api/ho-so', { lenh: 'mo', ten: form.elements.ten.value, kieu: kieu }).then(function (j) {
      if (!j) return;
      form.reset();
      BV.bao('Đã mở hồ sơ ' + j.ma + '. Gắn file vào ở mục “Gắn thêm file”.');
      BV.hoSo.mo(j.ma);
    });
  });

  /* trả lời ngay tại màn: chỉ tính trên dữ liệu của bàn, không gọi AI */
  BV.lam['hoi-ho'] = function (b) {
    var h = H().ho.find(function (x) { return x.ma === dang; }), p = $('tra-ho'), chu;
    if (!h) return;
    var cho = h.tep.filter(function (t) { return t.o === 'cho'; }).sort(function (a, c) { return a.tu - c.tu; })[0];
    if (b.dataset.hoi === 'nhac') {
      chu = !cho ? 'Hồ sơ này không có file nào đang ở ngăn Chờ duyệt.' : 'Tin nhắn soạn sẵn, bạn tự gửi qua Zalo hoặc email: Anh/chị xem giúp em ' + tenGon(cho.ten) +
        ' của hồ sơ ' + h.ten + ' (' + h.ma + '). File ' + cho.ten + ' em để trong ngăn Chờ duyệt từ ngày ' + G.ngay(cho.tu) + '. Em cảm ơn.';
    } else {
      var l = h.tep.filter(function (t) { return t.o === 'lam'; }), x = h.tep.filter(function (t) { return t.o === '' || t.o === 'mat'; });
      if (x.length) chu = x[0].ten + ' ' + (x[0].o === 'mat' ? 'không còn thấy trên Drive.' : 'đang nằm ngoài ba ngăn. Kéo nó vào một trong ba ngăn Đang làm, Chờ duyệt, Đã xong.');
      else if (cho) chu = cho.ten + ' ở ngăn Chờ duyệt từ ' + G.ngay(cho.tu) + (G.soNgay(cho.tu) > 0 ? ', đã ' + G.soNgay(cho.tu) + ' ngày' : '') + '. Bước kế là chờ, hoặc nhắc người duyệt.';
      else if (l.length) chu = l.length + ' file còn ở ngăn Đang làm, chưa đưa sang Chờ duyệt: ' + l.slice(0, 3).map(function (t) { return t.ten; }).join(', ') + '.';
      else if (!h.tep.length) chu = 'Hồ sơ chưa có file nào của bạn. Gắn file ở mục “Gắn thêm file”.';
      else if (h.kieu !== 'duyet') chu = 'Các file của hồ sơ đều đã xong.';
      else chu = h.duyet.length ? 'Các file của bạn đều đã xong, và hồ sơ đã gắn ' + h.duyet.length + ' bản trong kệ đã duyệt.' : 'Các file của bạn đều đã xong, nhưng hồ sơ chưa gắn bản nào trong kệ đã duyệt.';
    }
    p.textContent = chu;
    p.hidden = false;
  };
  BV.lam['chon-tep'] = function (b) { chon = { loai: b.dataset.loai, id: b.dataset.id }; khoa = ''; ve(BV.ui.s); };

  /* ---------- vẽ ---------- */
  function veDs(x, t) {
    var ds = BV.lai($('ds-ho'));
    if (!x.ho.length) ds.appendChild(el('li', 'phu', 'Chưa có hồ sơ nào.'));
    x.ho.forEach(function (h) {
      var b = BV.nut('', 'mo-ho', { ho: h.ma }, 'dong-ho');
      b.appendChild(el('span', 'ma', h.ma));
      b.appendChild(el('b', null, h.ten));
      b.appendChild(el('span', 'phu', h.kieu === 'duyet' ? 'Tài liệu có duyệt' : 'Việc thường'));
      b.appendChild(el('span', 'phu', h.tep.length + ' file' + (h.kieu === 'duyet' ? ', ' + h.duyet.length + ' bản đã duyệt' : '')));
      ds.appendChild(el('li')).appendChild(b);
    });
    var nl = BV.noiLam(t);
    $('hs-noi').textContent = nl ? 'Lưu file của hồ sơ vào ' + nl : '';
    $('hs-noi').hidden = !nl;
  }
  function chiTiet(h) {
    var c = BV.lai($('ct-ho')), hang = el('div', 'hang');
    if (!chon) {
      c.appendChild(el('h2', null, 'Hồ sơ trống'));
      c.appendChild(el('p', 'ghi', 'Gắn file của bạn, hay một bản trong kệ đã duyệt, ở mục “Gắn thêm file” bên dưới.'));
      return;
    }
    if (chon.loai === 'duyet') {
      var d = h.duyet.find(function (x) { return x.ma === chon.id; }), p = el('p');
      c.appendChild(el('h2', null, 'Bản đã duyệt'));
      c.appendChild(el('p', 'ten', d.ten));
      p.appendChild(nhan('duyet'));
      p.appendChild(el('span', 'phu', ' có trong kệ đã duyệt' + (d.nhom ? ' (' + d.nhom + ')' : '') + ' từ ' + G.ngay(d.tu)));
      c.appendChild(p);
      hang.appendChild(BV.nut('Lấy về máy', 'lay', { tep: d.ma }, 'chinh'));
      hang.appendChild(BV.nut('Mở trên Drive', 'mo-drive', { tep: d.ma }));
      hang.appendChild(BV.nut('Gỡ khỏi hồ sơ', 'go', { tep: d.ma }));
      c.appendChild(hang);
      c.appendChild(el('p', 'ghi', 'Bàn Việc chỉ ghi nhận ngày bản này vào kệ. Nó không kết luận bản nào đang có hiệu lực; cần chắc thì hỏi người duyệt.'));
      return;
    }
    var t = h.tep.find(function (x) { return x.ma === chon.id; }), n = G.soNgay(t.tu), q = el('p');
    c.appendChild(el('h2', null, 'File của tôi'));
    c.appendChild(el('p', 'ten', t.ten));
    q.appendChild(nhan(t.o));
    q.appendChild(el('span', 'phu', ' ' + (TRAM[t.o] ? 'trong ngăn ' + TRAM[t.o][0] + ' từ ' + G.ngay(t.tu) + (t.o === 'cho' && n > 0 ? ', đã ' + n + ' ngày' : '')
      : t.o === 'mat' ? 'lượt lấy Drive gần nhất không thấy file này' : 'kéo vào một trong ba ngăn trên Drive')));
    c.appendChild(q);
    if (t.kq) c.appendChild(el('p', 'ghi', (t.kq.q === 'duyet' ? 'Bản ' + t.kq.n + ' đã được ' + t.kq.ai + ' duyệt ' : 'Bản ' + t.kq.n + ' bị ' + t.kq.ai + ' trả lại ')
      + G.ngay(t.kq.luc) + (t.kq.ly ? '. Lý do: ' + t.kq.ly : '.')));   // kết quả duyệt B35 (W-347)
    if (t.o !== 'mat') hang.appendChild(BV.nut('Mở trên Drive', 'mo-drive', { tep: t.ma }, 'chinh'));
    if (t.o === 'cho') hang.appendChild(BV.nut('Soạn tin nhắc người duyệt', 'hoi-ho', { hoi: 'nhac' }));
    hang.appendChild(BV.nut('Gỡ khỏi hồ sơ', 'go', { tep: t.ma }));
    c.appendChild(hang);
    c.appendChild(el('p', 'ghi', 'Muốn đổi trạng thái thì kéo file sang ngăn khác trên Drive. Máy chủ chỉ đọc Drive, và Bàn Việc tự cập nhật sau lượt lấy kế tiếp (15 phút một lần).' +
      (t.o === 'xong' && h.kieu === 'duyet' ? ' Đã xong là việc của bạn đã xong, chưa phải đã duyệt.' : '')));
  }
  function dongChon(loai, x, chinh, phu, tag) {
    var b = BV.nut('', 'chon-tep', { loai: loai, id: x.ma }, 'dong'), nd = el('span', 'nd');
    b.setAttribute('aria-pressed', String(!!chon && chon.loai === loai && chon.id === x.ma));
    nd.appendChild(el('b', null, chinh));
    nd.appendChild(el('small', null, phu));
    b.appendChild(nd);
    b.appendChild(tag);
    return b;
  }
  function veHo(h, x) {
    if (!chon || !(chon.loai === 'duyet' ? h.duyet : h.tep).some(function (y) { return y.ma === chon.id; })) {
      var t0 = tepChinh(h);
      chon = t0 ? { loai: 'tep', id: t0.ma } : h.duyet[0] ? { loai: 'duyet', id: h.duyet[0].ma } : null;
    }
    $('ma-ho').textContent = h.ma;
    $('ten-ho').textContent = h.ten;
    $('kieu-ho').textContent = h.kieu === 'duyet' ? 'Tài liệu có duyệt' : 'Việc thường';
    chiTiet(h);
    var tc = BV.lai($('tat-ca'));
    if (!h.tep.length && !h.duyet.length) tc.appendChild(el('p', 'phu', 'Hồ sơ chưa có file nào. Gắn file ở mục ngay dưới.'));
    h.tep.forEach(function (t) { tc.appendChild(dongChon('tep', t, tenGon(t.ten), t.ten, nhan(t.o))); });
    h.duyet.forEach(function (d) { tc.appendChild(dongChon('duyet', d, 'Bản trong kệ từ ' + G.ngay(d.tu), d.ten, nhan('duyet'))); });
    var con = x.le.concat(h.kieu === 'duyet' ? x.ke.map(function (k) { return Object.assign({ o: 'ke' }, k); }) : []);
    var g = $('gan');
    if (!(h.ma in moGan)) moGan[h.ma] = !(h.tep.length + h.duyet.length);   // hồ sơ trống: mở sẵn mục gắn
    g.open = moGan[h.ma];
    g.querySelector('summary').textContent = 'Gắn thêm file (' + con.length + ' file chưa vào hồ sơ nào)';
    var gd = BV.lai($('gan-ds'));
    if (!con.length) gd.appendChild(el('p', 'phu', 'Không còn file nào chưa gắn.'));
    con.slice(0, 60).forEach(function (t, i) {
      var d = el('div', 'dong'), nd = el('span', 'nd'), b = BV.nut('Gắn', 'gan', { tep: t.ma }, 'nho');
      nd.id = 'bv-gan-' + i;
      nd.appendChild(el('b', null, tenGon(t.ten)));
      nd.appendChild(el('small', null, (t.o === 'ke' ? 'Kệ đã duyệt' + (t.nhom ? ', ' + t.nhom : '') : TRAM[t.o] ? 'Ngăn ' + TRAM[t.o][0] : 'Ngoài ba ngăn') + ', từ ' + G.ngay(t.tu)));
      b.setAttribute('aria-describedby', nd.id);
      d.appendChild(nd);
      d.appendChild(b);
      gd.appendChild(d);
    });
    var doi = BV.lai($('doi'));
    (h.doi || []).forEach(function (d) {
      var li = el('li');
      li.appendChild(el('b', null, G.ngay(d[0])));
      li.appendChild(el('span', null, d[1]));
      doi.appendChild(li);
    });
    var gy = BV.lai($('goi-y')), go = h.goi;
    gy.hidden = !go;
    if (go) {
      var p = el('p'), hg = el('div', 'hang');
      p.appendChild(el('b', null, go.ten));
      p.appendChild(document.createTextNode(' ' + (go.o === 'ke' ? 'trong kệ đã duyệt' : TRAM[go.o] ? 'trong ngăn ' + TRAM[go.o][0] : 'trên Drive của bạn') + ' có tên gần giống.'));
      gy.appendChild(p);
      gy.appendChild(el('p', 'phu', 'Bàn Việc chỉ gợi ý, không tự gắn. File này có thuộc hồ sơ ' + h.ma + ' không?'));
      hg.appendChild(BV.nut('Gắn vào hồ sơ', 'gan', { tep: go.ma }, ['nho', 'chinh']));
      hg.appendChild(BV.nut('Không phải', 'bo-goi', { tep: go.ma }, 'nho'));
      gy.appendChild(hg);
    }
  }
  $('gan').querySelector('summary').addEventListener('click', function () { if (dang) moGan[dang] = !$('gan').open; });   // chỉ nhớ khi người bấm

  function ve(s) {
    var t = (s && s.tram) || {}, x = H();
    var h = dang ? x.ho.find(function (y) { return y.ma === dang; }) : null;
    if (dang && !h) dang = '';                              // hồ sơ không còn (máy chủ bỏ): về danh sách
    var k = JSON.stringify([x, BV.noiLam(t), dang, chon, new Date().toDateString()]);
    if (k === khoa) return;
    khoa = k;
    veDs(x, t);
    if (h && dang) veHo(h, x);
    if (ct.hidden === !!dang) hien(false);                  // đổi giữa danh sách và một hồ sơ
  }
  BV.man['ho-so'] = ve;
})();
