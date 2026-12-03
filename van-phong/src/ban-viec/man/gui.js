/* M10 Gửi file lên máy chủ: ô thả (file, thư mục, bấm, Enter, Space), tiến độ và lý do từng file không gửi được, thư mục Gửi lên máy chủ
   (Gửi ngay, Mở thư mục, tự gửi), Đã gửi gần đây với Rút lại. Hỏi lại bằng hộp trong trang (BV.hop), không dùng hộp của trình duyệt.
   Việc hg, hg-rut dùng chung cho thẻ Chờ gửi của Hôm nay. */
(function () {
  'use strict';
  var BV = window.BV, el = BV.el, G = BV.gio;
  var THA_MAX = 20000, THA_LON = 300 * 1048576, THA_SONG = 4;
  var TT = { 'cho-nhan': 'đang chờ máy chủ nhận', 'da-nhan': 'máy chủ đã nhận', khac: 'máy chủ đang giữ một bản khác bản này',
    'dang-rut': 'đang rút lại, chờ máy chủ xác nhận', 'cho-thu-hoi': 'đang rút lại: file tới là máy chủ thu hồi ngay' };
  var tien = null, loi = [], khoa = '';

  var sec = el('section');
  sec.dataset.man = 'gui';
  sec.setAttribute('aria-labelledby', 'bv-t-gui');
  sec.hidden = true;
  sec.innerHTML = '<div class="chao"><h1 id="bv-t-gui" tabindex="-1"></h1></div><p class="phu dan" data-o="gui-dan"></p>' +
    '<label class="tha" data-o="tha" data-tha tabindex="0" role="button"><input type="file" multiple hidden><b></b><span class="phu"></span></label>' +
    '<div class="the-mong" data-o="gui-tien" aria-live="polite"></div><section class="the" data-o="hop-gui" hidden></section>' +
    '<section class="the" data-o="da-gui"></section>';
  var $ = function (o) { return sec.querySelector('[data-o="' + o + '"]'); };
  sec.querySelector('h1').textContent = 'Gửi file lên máy chủ';
  $('gui-dan').textContent = 'Dùng cho file nằm trên máy này, ngoài Drive công ty. File trong Drive công ty thì không cần gửi: máy chủ tự lấy về. Tên theo mẫu Loai_DoiTac_Ngay chỉ cần cho file trong Drive công ty; file gửi lên máy chủ thì không cần đặt tên.';
  var tha = $('tha'), chon = tha.querySelector('input');
  tha.querySelector('b').textContent = 'Thả file hoặc thư mục vào đây';
  tha.querySelector('span').textContent = 'hoặc bấm để chọn file. Mỗi file tối đa 300 MB.';
  document.querySelector('main.giua').appendChild(sec);

  tha.addEventListener('keydown', function (e) {
    if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); chon.click(); }
  });
  chon.addEventListener('change', function () {
    var ds = [].map.call(chon.files, function (f) { return { f: f, duong: '' }; });
    chon.value = '';
    if (ds.length) guiTha(ds);
  });
  /* nhận file thả ở màn Gửi, hay thả bất cứ đâu khi Hôm nay đang mở: bản đồ, nút Gửi file, Cần bạn làm, thanh trên (rồi mở màn Gửi để thấy tiến độ) */
  var banDo = document.querySelector('[data-man="hom-nay"] [data-o="ban-do"]'), homNay = document.querySelector('[data-man="hom-nay"]');
  var coFile = function (e) { return !!(e.dataTransfer && [].indexOf.call(e.dataTransfer.types || [], 'Files') >= 0); };
  var vaoBanDo = function (e) { return !!(banDo && homNay && !homNay.hidden && !banDo.closest('[hidden]') && coFile(e)); };
  var dangGui = function (e) { return !sec.hidden || vaoBanDo(e); };
  ['dragenter', 'dragover'].forEach(function (k) {
    document.addEventListener(k, function (e) {
      if (!dangGui(e)) { if (banDo) banDo.classList.remove('tha-vao'); return; }
      e.preventDefault();
      (sec.hidden ? banDo : tha).classList.add(sec.hidden ? 'tha-vao' : 'tren');
    });
  });
  document.addEventListener('dragleave', function (e) {
    tha.classList.remove('tren');
    if (banDo && !e.relatedTarget) banDo.classList.remove('tha-vao');      // kéo ra khỏi cửa sổ
  });
  // chỗ không màn nào nhận file: chặn trình duyệt tự mở file thay cho trang. Gắn trên window để chạy sau mọi trình nghe của document:
  // ô thả riêng của màn khác (Sổ sách, W-255) đã nhận thì để yên, không đặt dropEffect none đè lên (review delta B24-DNA 2)
  ['dragenter', 'dragover', 'drop'].forEach(function (k) {
    window.addEventListener(k, function (e) {
      if (!coFile(e) || e.defaultPrevented) return;
      e.preventDefault();
      if (k !== 'drop') e.dataTransfer.dropEffect = 'none';
    });
  });
  /* thả cả thư mục: lấy mọi file bên trong (sâu tối đa 5 tầng), giữ cây thư mục */
  function moTha(e, ra, sau) {
    if (ra.length >= THA_MAX) return Promise.resolve(0);
    if (e.isFile) {
      if (sau && /^(\.|~\$|thumbs\.db$|desktop\.ini$)/i.test(e.name)) return Promise.resolve(0);
      var duong = String(e.fullPath || '').replace(/^\/+/, '').split('/').slice(0, -1).join('/');
      return new Promise(function (r) { e.file(function (f) { ra.push({ f: f, duong: duong }); r(1); }, function () { r(0); }); });
    }
    if (!e.isDirectory || sau > 5) return Promise.resolve(0);
    var rd = e.createReader(), n = 0;
    var lo = function () {
      return new Promise(function (r) {
        rd.readEntries(function (ds) {
          if (!ds.length) return r(n);
          ds.reduce(function (p, c) { return p.then(function () { return moTha(c, ra, sau + 1).then(function (k) { n += k; }); }); }, Promise.resolve())
            .then(function () { r(lo()); });
        }, function () { r(n); });
      });
    };
    return lo();
  }
  document.addEventListener('drop', function (e) {
    if (!dangGui(e)) return;
    e.preventDefault();
    tha.classList.remove('tren');
    if (sec.hidden) { banDo.classList.remove('tha-vao'); location.hash = '#man=gui'; }
    gom(e.dataTransfer).then(function (g) { guiTha(g[0], g[1]); });
  });

  /* lỗi biết trước khi gửi: file rỗng, lối tắt, quá 300 MB */
  function loiTruoc(f) {
    if (!f.size) return 'File rỗng (0 byte), không có gì để gửi.';
    if (/\.(gdoc|gsheet|gslides|gdraw|gform|gmap|gsite|gjam|gscript|gtable|gnote)$/i.test(f.name)) return 'Lối tắt Google Docs, không có nội dung. File trong Drive của công ty thì không cần gửi: máy chủ tự lấy về.';
    if (/\.(lnk|url)$/i.test(f.name)) return 'Đây là lối tắt, không phải tài liệu. Tìm file thật rồi gửi file đó.';
    if (f.size > THA_LON) {
      return BV.noiLam(BV.ui.s && BV.ui.s.tram) ? 'File lớn hơn 300 MB. Lưu thẳng file vào thư mục đồng bộ với máy chủ, máy tự đưa về máy chủ.'
        : 'File lớn hơn 300 MB. Lưu thẳng file vào thư mục làm việc, máy tự đưa về máy chủ.';
    }
    return '';
  }
  function guiTha(tat, truoc) {
    var hong = (truoc || []).slice(), ds = [], da = 0, i = 0;
    if (tat.length > THA_MAX) hong.push({ ten: 'Còn ' + (tat.length - THA_MAX) + ' file chưa gửi', loi: 'Mỗi lần gửi tối đa ' + THA_MAX + ' file. Thả tiếp phần còn lại.' });
    tat.slice(0, THA_MAX).forEach(function (x) {
      var l = loiTruoc(x.f);
      if (l) hong.push({ ten: (x.duong ? x.duong + '/' : '') + x.f.name, loi: l }); else ds.push(x);
    });
    tien = { tong: ds.length, xong: 0 };
    loi = [];
    veTien();
    function tho() {
      if (i >= ds.length) return Promise.resolve();
      var x = ds[i++];
      return fetch('/api/gui', { method: 'POST', headers: { 'X-Tram': '1', 'X-Ten': encodeURIComponent(x.f.name), 'X-Duong': encodeURIComponent(x.duong || ''),
        'Content-Type': 'application/octet-stream' }, body: x.f })
        .then(function (r) { return r.json(); })
        .catch(function () { return { loi: 'Không đọc được file này. Đóng file nếu đang mở ở chương trình khác rồi gửi lại.' }; })
        .then(function (j) {
          if (j && j.loi) hong.push({ ten: (x.duong ? x.duong + '/' : '') + x.f.name, loi: String(j.loi) }); else da++;
          tien.xong++;
          veTien();
          return tho();
        });
    }
    var tho4 = [];
    for (var k = 0; k < Math.min(THA_SONG, ds.length); k++) tho4.push(tho());
    return Promise.all(tho4).then(function () {
      tien = null;
      loi = hong.slice(0, 50).concat(hong.length > 50 ? [{ ten: 'Và ' + (hong.length - 50) + ' file khác', loi: 'cũng không gửi được.' }] : []);
      veTien();
      if (da) BV.bao('Đã gửi ' + da + ' file. Máy chủ nhận đủ thì cạnh file ghi “máy chủ đã nhận”.' + (hong.length ? ' ' + hong.length + ' file không gửi được, lý do ghi ở từng mục.' : ''));
      else if (hong.length) BV.bao(hong.length === 1 ? hong[0].loi : hong.length + ' file không gửi được, lý do ghi ở từng mục.', true);
      BV.ui.tai();
    });
  }
  /* gom: các mục vừa thả (file, thư mục) thành [ds {f, duong}, rong]; Sổ sách (M17) dùng chung với loiTruoc */
  function gom(dt) {
    var en = dt.items ? [].map.call(dt.items, function (i) { return i.webkitGetAsEntry ? i.webkitGetAsEntry() : null; }).filter(Boolean) : [];
    if (!en.length) return Promise.resolve([[].map.call(dt.files || [], function (f) { return { f: f, duong: '' }; }), []]);
    var ra = [], rong = [];
    return en.reduce(function (p, x) {
      return p.then(function () { return moTha(x, ra, 0).then(function (n) { if (x.isDirectory && !n) rong.push({ ten: x.name, loi: 'Thư mục không có file nào.' }); }); });
    }, Promise.resolve()).then(function () { return [ra, rong]; });
  }
  BV.gui = { tha: function (ds, rong) { guiTha(ds, rong); }, gom: gom, loiTruoc: loiTruoc, MAX: THA_MAX, SONG: THA_SONG };   // tha không trả Promise: người gọi không phải chờ gửi xong

  function dong(ten, phu, nut, phuLoi) {
    var d = el('div', 'dong'), nd = el('span', 'nd');
    nd.appendChild(el('b', null, ten));
    nd.appendChild(el('small', null, phu));
    if (phuLoi) nd.appendChild(el('small', 'loi', phuLoi));
    d.appendChild(nd);
    if (nut) d.appendChild(nut);
    return d;
  }
  function veTien() {
    var o = BV.lai($('gui-tien'));
    if (tien) o.appendChild(el('p', null, 'Đang gửi ' + tien.xong + '/' + tien.tong + ' file…'));
    if (loi.length) {
      o.appendChild(el('h2', null, 'Không gửi được (' + loi.length + ')'));
      loi.forEach(function (x) { o.appendChild(dong(x.ten, '', null, x.loi)); });
    }
  }

  /* ---------- việc của nút (dùng chung với Hôm nay) ---------- */
  BV.lam.hg = function (b) {
    var lam = b.dataset.hg, giu = b.dataset.giu;
    (lam === 'gui' && giu ? BV.hop({ tieu: 'Lượt này có ' + giu + '. Chắc là gửi hết lên máy chủ?' }) : Promise.resolve(true)).then(function (co) {
      if (!co) return;
      b.disabled = true;
      BV.post('/api/hop-gui', { lam: lam }).then(function (j) {
        b.disabled = false;
        if (j && lam === 'gui') BV.bao(j.so ? 'Đã gửi ' + j.so + ' file. File lên máy chủ trong ít phút.' : 'Không có file nào để gửi.');
      });
    });
  };
  BV.lam['hg-rut'] = function (b) {
    var ten = b.dataset.ten;
    BV.hop({ tieu: 'Rút lại “' + ten + '”?', loi: 'Máy chủ sẽ thu hồi bản của lần gửi này.' }).then(function (co) {
      if (!co) return;
      BV.post('/api/hop-gui', { lam: 'rut', ten: ten }).then(function (j) {
        if (j) BV.bao('Đã gửi yêu cầu rút lại. File của bạn chỉ cất đi khi máy chủ xác nhận đã thu hồi.');
      });
    });
  };
  sec.addEventListener('change', function (e) {
    if (!e.target.matches('input[data-o="tu-gui"]')) return;
    var bat = e.target.checked, gio = (BV.ui.s.tram.hop_gui || {}).gio || '';
    BV.post('/api/hop-gui', { lam: 'tu_gui', bat: bat }).then(function (j) {
      if (j) BV.bao(bat ? 'Bàn Việc tự gửi mỗi ngày lúc ' + gio + '.' : 'Đã tắt tự gửi. File chỉ lên máy chủ khi bạn bấm Gửi ngay.');
    });
  });

  function veHop(h) {
    var o = $('hop-gui');
    o.hidden = !h;
    BV.lai(o);
    if (!h) return;
    o.appendChild(el('h2', null, 'Thư mục Gửi lên máy chủ'));
    var p = el('p');
    p.appendChild(el('b', null, 'Thư mục Gửi lên máy chủ: ' + (h.so_cho ? h.so_cho + ' file chờ gửi' : 'không có file nào chờ gửi') + '.'));
    p.appendChild(el('span', 'phu', ' ' + (h.so_cho ? (h.tu_gui ? 'Tự gửi lúc ' + h.gio + ' (máy tắt lúc đó thì gửi khi mở lại). ' : 'Bấm Gửi ngay khi muốn gửi. ') : '') +
      (h.luc ? 'Lần gửi gần nhất: ' + h.so + ' file, ' + G.truoc(h.luc) + '.' : 'Bàn Việc chưa tự gửi lần nào.')));
    o.appendChild(p);
    if (h.giu && h.so_cho) o.appendChild(el('p', 'ghi', 'Không tự gửi lượt này vì ' + h.giu + '. Mở thư mục xem lại, bỏ bớt những gì không phải giấy tờ công việc; đúng là cần gửi thì bấm Gửi ngay.'));
    (h.cho || []).forEach(function (x) { o.appendChild(dong(x.ten, Number(x.kb) + ' KB, chờ gửi')); });
    var hg = el('div', 'hang'), gui = BV.nut('Gửi ngay', 'hg', { hg: 'gui', giu: h.giu || '' }, h.so_cho ? 'chinh' : null), l = el('label', 'o-chon'), c = el('input');
    gui.disabled = !h.so_cho;
    hg.appendChild(gui);
    hg.appendChild(BV.nut('Mở thư mục', 'hg', { hg: 'mo' }));
    c.type = 'checkbox';
    c.dataset.o = 'tu-gui';
    c.checked = !!h.tu_gui;
    l.appendChild(c);
    l.appendChild(document.createTextNode('Tự gửi lúc ' + (h.gio || '')));
    hg.appendChild(l);
    o.appendChild(hg);
  }
  function veDa(t) {
    var h = t.hop_gui, o = BV.lai($('da-gui'));
    var da = h ? h.da_gui || [] : (t.gui || []).map(function (x) { return Object.assign({ xem: 1 }, x); });
    o.appendChild(el('h2', null, 'Đã gửi gần đây (' + da.length + ')'));
    if (!da.length) o.appendChild(el('p', 'phu', 'Chưa gửi file nào từ máy này.'));
    da.forEach(function (x) {
      var nut = x.xem ? null : x.tt === 'dang-rut' || x.tt === 'cho-thu-hoi' ? el('small', 'phu', 'Đang rút lại…') : x.tt === 'da-rut' ? el('small', 'phu', 'Đã rút lại')
        : BV.nut('Rút lại', 'hg-rut', { ten: x.ten }, 'nho');
      o.appendChild(dong(x.ten, x.tt === 'da-rut' ? 'Đã rút lại ' + G.truoc(x.xong) + '. File của bạn ở thư mục _Đã rút lại' : 'Gửi ' + G.truoc(x.luc) + (TT[x.tt] ? ', ' + TT[x.tt] : ''),
        nut, x.loi ? 'Chưa rút lại được: ' + x.loi : ''));
    });
  }

  BV.man.gui = function (s) {
    var t = (s && s.tram) || {}, k = JSON.stringify([t.hop_gui, t.gui, Math.floor(Date.now() / 60000)]);
    if (k === khoa) return;
    khoa = k;
    veHop(t.hop_gui);
    veDa(t);
  };
})();
