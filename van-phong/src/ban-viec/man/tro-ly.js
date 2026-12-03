/* M14 cột Trợ lý: cột thứ ba của lưới khung (aside.tl), không nổi lên trên phần giữa (FR-016, B25 mục 2). Thu gọn 76 px là nghỉ; nút tròn,
   mục Trợ lý ở thanh bên hay một nút Xem việc mở rộng 304 px; Esc, nút tròn hay chọn mục khác ở thanh bên thì thu lại.
   Trợ lý trả lời từ dữ liệu của bàn (sổ hồ sơ trong /api/state), không gọi AI, chưa gõ câu hỏi riêng được (FR-028). Câu trả lời dựng bằng
   textContent: tên hồ sơ, tên file là dữ liệu, không thành HTML (F8). Trợ lý dừng: khung "Trợ lý đã dừng" và nút cách bật lại (P17);
   bàn chưa có trợ lý (chưa cài Claude Code) không tô đỏ (FR-023). */
(function () {
  'use strict';
  var BV = window.BV, el = BV.el, G = BV.gio, goc = document.documentElement;
  var cot = document.querySelector('aside.tl'), nut = cot.querySelector('[data-o="tl-nut"]');
  var sec = el('section');
  sec.dataset.man = 'tro-ly';
  sec.id = 'bv-tl';
  sec.setAttribute('aria-labelledby', 'bv-t-tl');
  sec.hidden = true;
  sec.innerHTML = '<h2 id="bv-t-tl" tabindex="-1"></h2><p class="phu nho" data-o="tl-ghi"></p>' +
    '<div class="bang-bao" data-o="tl-dung" hidden><b></b><p></p><div class="hang"></div><p class="phu" data-o="tl-cach" hidden></p></div>' +
    '<p class="tl-tt" data-o="tl-tt"></p><p class="phu nho" data-o="tl-nc"></p><h3>Về việc của bạn</h3><div class="tl-goi" data-o="tl-goi"></div>' +
    '<h3>Người mới hay hỏi</h3><div class="tl-goi" data-o="tl-moi"></div>' +
    '<div class="tl-ds" data-o="tl-ds" aria-live="polite"></div>';
  var $ = function (o) { return sec.querySelector('[data-o="' + o + '"]'); };
  $('tl-ghi').textContent = 'Bấm một câu để xem trả lời, lấy từ dữ liệu của bàn này. Chưa gõ câu hỏi riêng được.';
  $('tl-dung').querySelector('b').textContent = 'Trợ lý đã dừng';
  $('tl-dung').querySelector('p').textContent = 'Các trợ lý trên máy này đã dừng: việc được giao nằm chờ tới khi trợ lý chạy lại.';
  $('tl-dung').querySelector('.hang').appendChild(BV.nut('Cách bật lại trợ lý', 'tl-cach', null, 'nho'));
  $('tl-cach').textContent = 'Thoát Bàn Việc rồi mở lại bằng lối tắt trên Desktop. Trợ lý vào ca lại ngay khi Bàn Việc mở.';
  cot.appendChild(sec);
  var khoaNc = '', khoaTt = '';

  /* ---------- mở rộng, thu gọn ---------- */
  var rong = function () { return goc.dataset.tl !== undefined; };
  function mo(b, tieuDiem) {
    if (b) goc.dataset.tl = ''; else delete goc.dataset.tl;
    sec.hidden = !b;
    nut.setAttribute('aria-expanded', String(b));
    nut.setAttribute('aria-label', b ? 'Thu gọn trợ lý' : 'Mở rộng trợ lý');
    if (b) { khoaNc = ''; ve(BV.ui.s); if (tieuDiem) sec.querySelector('h2').focus(); }
  }
  BV.tl = { mo: mo, cau: function () { return GOI.ds.concat(GOI.moi); } };   // câu chung và câu người mới (review C4): thẻ Câu hỏi thường gặp ở Hôm nay đọc
  nut.addEventListener('click', function () { mo(!rong(), false); });
  /* Esc thu cột khi không còn gì nổi hơn đang mở (hộp hỏi, bảng chuông, bảng tên, kết quả tìm, màn Claude): bắt ở pha capture để biết trạng
     thái trước khi các bảng đó tự đóng. */
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape' || !rong()) return;
    if (document.querySelector('dialog[open], .noi.mo, [role="combobox"][aria-expanded="true"], [data-o="cl-man"]:not([hidden])')) return;
    mo(false);
    nut.focus();
  }, true);

  /* ---------- ngữ cảnh và câu gợi ý ---------- */
  var GOI = {
    ho: [['vuong', 'Hồ sơ này đang vướng ở đâu?'], ['hl', 'Bản nào đang có hiệu lực?'], ['nhac', 'Soạn tin nhắc người duyệt'], ['tom', 'Tóm tắt hồ sơ này']],
    viec: [['vuong', 'Hồ sơ này đang vướng ở đâu?'], ['tom', 'Tóm tắt hồ sơ này']],
    ds: [['truoc', 'Hôm nay tôi nên làm gì trước?'], ['lau', 'File nào chờ duyệt lâu nhất?']],
    moi: [['ten', 'Đặt tên file thế nào cho đúng?'], ['toi', 'File tôi vừa gửi đã tới máy chủ chưa?'], ['de', 'Để hợp đồng ở thư mục nào?']]   // luôn hiện (review C4)
  };
  function hsNc() {
    var x = BV.hs.H(), m = BV.ui.dang();
    if (m === 'ho-so') { var d = BV.hoSo && BV.hoSo.dang(); return d ? x.ho.find(function (h) { return h.ma === d; }) || null : null; }
    return m === 'hom-nay' ? x.ho[0] || null : null;
  }
  var moiTep = function (x) { return x.ho.reduce(function (a, h) { return a.concat((h.tep || []).map(function (t) { return Object.assign({ hs: h.ma }, t); })); }, []).concat(x.le); };
  var choLau = function (ds) { return ds.filter(function (t) { return t.o === 'cho'; }).sort(function (a, b) { return a.tu - b.tu; })[0]; };
  var ngayCho = function (t) { var n = G.soNgay(t.tu); return n > 0 ? ', đã ' + n + ' ngày' : ''; };

  /* mỗi câu trả lời là một mảng phần: chuỗi (chữ thường), ['b', chữ] (chữ đậm), hay một nút đã dựng */
  var hang = function () { var h = el('div', 'hang'); [].slice.call(arguments).forEach(function (n) { h.appendChild(n); }); return h; };
  var nutHs = function (ma) { return hang(BV.nut('Mở ' + ma, 'mo-ho', { ho: ma }, ['nho', 'chinh'])); };
  var nutDrive = function (ma) { return hang(BV.nut('Mở file trên Drive', 'mo-drive', { tep: ma }, ['nho', 'chinh'])); };
  var denMan = function (ten, man) { var a = el('a', ['nut', 'nho'], ten); a.href = '#man=' + man; return hang(a); };   // tên nút là tên màn (review N3)
  var GUI_TT = { 'cho-nhan': 'chưa tới, đang chờ máy chủ nhận', 'da-nhan': 'đã tới máy chủ', khac: 'đã tới, nhưng máy chủ đang giữ một bản khác bản này' };
  var TRA = {
    truoc: function (x) {
      var n = x.nhac[0];
      if (n) return [n.cau || BV.hs.NHAC[n.loai] || '', nutDrive(n.ma)];
      var c = choLau(moiTep(x));
      return c ? ['Không có lời nhắc nào từ máy chủ. File chờ duyệt lâu nhất là ', ['b', c.ten], ', từ ' + G.ngay(c.tu) + '.', c.hs ? nutHs(c.hs) : null]
        : ['Không có lời nhắc nào và không có file nào đang chờ duyệt.'];
    },
    lau: function (x) {
      var c = choLau(moiTep(x));
      return c ? [['b', c.ten], ', vào ngăn Chờ duyệt ' + G.ngay(c.tu) + ngayCho(c) + '.', c.hs ? nutHs(c.hs) : ' File này chưa vào hồ sơ nào.']
        : ['Bạn không có file nào trong ngăn Chờ duyệt.'];
    },
    vuong: function (x, h) {
      if (!h) return ['Bạn chưa có hồ sơ nào.'];
      var tep = h.tep || [], c = choLau(tep), l = tep.filter(function (t) { return t.o === 'lam'; }), ng = tep.filter(function (t) { return t.o === '' || t.o === 'mat'; });
      if (ng.length) return [['b', ng[0].ten], ng[0].o === 'mat' ? ' không còn thấy trên Drive.' : ' đang nằm ngoài ba ngăn. Kéo nó vào một trong ba ngăn Đang làm, Chờ duyệt, Đã xong.'];
      if (c) return [['b', c.ten], ' ở ngăn Chờ duyệt từ ' + G.ngay(c.tu) + ngayCho(c) + '. Bước kế là chờ, hoặc nhắc người duyệt.',
        hang(BV.nut('Soạn tin nhắc người duyệt', 'tl-hoi', { hoi: 'nhac' }, ['nho', 'chinh']))];
      if (l.length) return [l.length + ' file còn ở ngăn Đang làm, chưa đưa sang Chờ duyệt: ' + l.slice(0, 3).map(function (t) { return t.ten; }).join(', ') + '.'];
      if (!tep.length) return ['Hồ sơ chưa có file nào của bạn. Gắn file ở mục “Gắn thêm file”.'];
      var d = (h.duyet || []).length;
      return [h.kieu !== 'duyet' ? 'Các file của hồ sơ đều đã xong.' : d ? 'Các file của bạn đều đã xong, và hồ sơ đã gắn ' + d + ' bản trong kệ đã duyệt.'
        : 'Các file của bạn đều đã xong, nhưng hồ sơ chưa gắn bản nào trong kệ đã duyệt.'];
    },
    nhac: function (x, h) {
      var c = h && choLau(h.tep || []);
      if (!c) return ['Hồ sơ này không có file nào đang ở ngăn Chờ duyệt.'];
      var tin = el('p', 'nhap', 'Anh/chị xem giúp em ' + BV.hs.tenGon(c.ten) + ' của hồ sơ ' + h.ten + ' (' + h.ma + '). File ' + c.ten +
        ' em để trong ngăn Chờ duyệt từ ngày ' + G.ngay(c.tu) + '. Em cảm ơn.');
      return ['Tin nhắn soạn sẵn, bạn tự gửi qua Zalo hoặc email:', tin, hang(BV.nut('Chép tin nhắn', 'tl-chep', null, ['nho', 'chinh']))];
    },
    hl: function (x, h) {
      var d = h && (h.duyet || [])[0];
      return ['Tôi không kết luận được bản nào đang có hiệu lực: Bàn Việc chỉ ghi nhận ngày một bản vào kệ đã duyệt.',
        d ? ' Trong hồ sơ này, bản vào kệ gần nhất là ' : ' Hồ sơ này chưa gắn bản nào trong kệ đã duyệt.', d ? ['b', d.ten] : null,
        d ? ' (' + G.ngay(d.tu) + ').' : null, ' Cần chắc thì hỏi người duyệt.'];
    },
    ten: function () {
      return ['Tên theo mẫu Loai_DoiTac_Ngay chỉ cần cho file trong Drive công ty; file gửi lên máy chủ thì không cần đặt tên. Ví dụ ', ['b', 'HD_KhachA_2026-11-20.docx'], ': HD là hợp đồng, BG là báo giá, PC là phiếu cân; tiếp theo là tên đối tác, rồi ngày.',
        denMan('Để file ở đâu', 'de-file')];
    },
    toi: function () {
      var t = (BV.ui.s && BV.ui.s.tram) || {}, da = t.hop_gui ? t.hop_gui.da_gui || [] : t.gui || [], x = da[0];
      if (!x) return ['Máy này chưa gửi file nào lên máy chủ.', denMan('Gửi file lên máy chủ', 'gui')];
      return [['b', String(x.ten || '')], ' gửi ' + G.truoc(x.luc) + ': ' + (GUI_TT[x.tt] || (x.tt ? 'xem dòng của file này ở mục Gửi file lên máy chủ' : 'đã gửi đi từ máy này. Bàn Việc chưa có tin máy chủ báo đã nhận file này')) + '.',
        denMan('Gửi file lên máy chủ', 'gui')];
    },
    de: function () {
      return ['Đang soạn thì để trong ngăn Đang làm, ở thư mục bàn của bạn trên Drive công ty. Soạn xong, cần người duyệt xem thì kéo sang ngăn Chờ duyệt.' +
        ' Bản đã duyệt do người duyệt chép vào kệ đã duyệt, nhóm Hợp đồng (thư mục HopDong).', denMan('Để file ở đâu', 'de-file')];
    },
    tom: function (x, h) {
      if (!h) return ['Bạn chưa có hồ sơ nào.'];
      var doi = (h.doi || [])[0];
      return ['Hồ sơ ' + h.ma + ' “' + h.ten + '”: ' + (h.tep || []).length + ' file của bạn' +
        (h.kieu === 'duyet' ? ', ' + (h.duyet || []).length + ' bản trong kệ đã duyệt' : ', không có quy trình duyệt') + '.' +
        (doi ? ' Sự kiện mới nhất (' + G.ngay(doi[0]) + '): ' + doi[1] : '')];
    }
  };
  function hoi(ma) {
    var x = BV.hs.H(), cau = GOI.ho.concat(GOI.ds, GOI.moi).find(function (g) { return g[0] === ma; }), tra = el('div', 'tra'), ds = $('tl-ds');
    if (!cau || !TRA[ma]) return;
    TRA[ma](x, hsNc()).forEach(function (p) {
      if (p == null) return;
      if (typeof p === 'string') tra.appendChild(document.createTextNode(p));
      else if (Array.isArray(p)) tra.appendChild(el(p[0], null, p[1]));
      else tra.appendChild(p);
    });
    ds.appendChild(el('p', 'hoi-toi', cau[1]));
    ds.appendChild(tra);
    while (ds.childElementCount > 12) ds.removeChild(ds.firstElementChild);   // giữ sáu lượt hỏi gần nhất
    tra.scrollIntoView({ block: 'nearest' });
  }
  BV.lam['tl-hoi'] = function (b) { hoi(b.dataset.hoi); };
  BV.lam['tl-mo'] = function () { mo(true, true); };
  BV.lam['tl-cach'] = function () { $('tl-cach').hidden = false; };
  BV.chep = BV.chep || function (s) { return navigator.clipboard ? navigator.clipboard.writeText(s) : Promise.reject(new Error('khong')); };
  BV.lam['tl-chep'] = function (b) {
    var tin = b.closest('.tra').querySelector('.nhap');
    Promise.resolve().then(function () { return BV.chep(tin.textContent); })
      .then(function () { BV.bao('Đã chép tin nhắn.'); }, function () { BV.bao('Không chép được. Bôi đen tin nhắn rồi chép tay.', true); });
  };

  /* ---------- trạng thái các trợ lý trên máy này ---------- */
  function tlLam(t, a) {
    var v = ((t.viec || {}).lam || {}).ds || [], cua = v.find(function (x) { return x.ai === a.ten; });
    return cua ? cua.ten : /^(Đang làm|Nhận việc):\s*/.test(a.viec || '') ? String(a.viec).replace(/^(Đang làm|Nhận việc):\s*/, '') : '';
  }
  BV.tlLam = tlLam;

  function ve(s) {
    var t = (s && s.tram) || {}, kt0 = t.tro_ly === false, dung = !t.song && !kt0, ds = t.tac_nhan || [];
    var kt = JSON.stringify([kt0, dung, ds, (t.viec || {}).lam]);
    if (kt !== khoaTt) {
      khoaTt = kt;
      sec.querySelector('h2').textContent = 'Câu hỏi thường gặp';   // chưa hỏi tự do được nên không gọi là Hỏi trợ lý (review C4)
      $('tl-dung').hidden = !dung;
      var dem = dung ? 'đã dừng' : '';
      BV.dem('tro-ly', dem);
      cot.querySelector('[data-o="tl-dem"]').textContent = dem;
      var tt = BV.lai($('tl-tt')), lam = ds.map(function (a) { return [a, tlLam(t, a)]; }).filter(function (x) { return x[1]; });
      if (kt0) tt.textContent = 'Máy này chưa có Claude Code. Bàn Việc đang tự cài; cài xong và đăng nhập Claude thì trợ lý tự vào ca. Gửi và lấy giấy tờ vẫn dùng bình thường.';
      else if (!dung) {
        var ten = lam.length ? lam[0][0].ten : ds.length ? ds[0].ten : 'Trợ lý';
        tt.appendChild(el('b', null, BV.tenTl ? BV.tenTl(t, ten) : ten));   // "Trợ lý 1", không in mã máy claude-1 (review N5)
        if (ds.length > 1) tt.appendChild(el('small', null, ' và ' + (ds.length - 1) + ' trợ lý nữa'));
        tt.appendChild(el('span', null, lam.length ? 'Đang làm “' + lam[0][1] + '”' : 'Đang chờ việc. Có việc giao là tự nhận.'));
      }
      tt.hidden = dung;
    }
    if (sec.hidden) return;
    var h = hsNc(), nc = h ? 'Đang xem: ' + h.ma + ' ' + h.ten : 'Đang xem: các hồ sơ của bạn', k = h ? (h.kieu === 'duyet' ? 'ho' : 'viec') : 'ds';
    if (nc + k === khoaNc) return;
    khoaNc = nc + k;
    $('tl-nc').textContent = nc;
    var goi = BV.lai($('tl-goi'));
    GOI[k].concat(k === 'ds' ? [] : GOI.ds).forEach(function (g) { goi.appendChild(BV.nut(g[1], 'tl-hoi', { hoi: g[0] }, ['nho', 'tl-cau'])); });
    var moi = $('tl-moi');
    if (!moi.childElementCount) GOI.moi.forEach(function (g) { moi.appendChild(BV.nut(g[1], 'tl-hoi', { hoi: g[0] }, ['nho', 'tl-cau'])); });
  }
  BV.man['tro-ly'] = ve;
})();
