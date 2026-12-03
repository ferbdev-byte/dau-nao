/* Khung trang mới của Bàn Việc (M01), dòng báo (M23), lời gọi Bàn Việc trên máy này.
   Hỏi /api/state 5 giây một lần; chỉ dựng lại khi dữ liệu đổi. Chữ động chỉ đặt qua textContent. Mở màn theo #man=, không đọc tham số trang.
   Mỗi màn (man/*.js) đăng ký BV.man[tên] = hàm vẽ(s), gọi ở mọi lần có trạng thái (màn tự so để khỏi vẽ lại); nút của màn mang data-lam,
   việc của nút nằm ở BV.lam[tên](nút). Cảnh 3D (canh.js) chỉ bật sau khi khung và thao tác đã xong. */
(function () {
  'use strict';
  var BV = window.BV = window.BV || {};
  var $ = function (o) { return document.querySelector('[data-o="' + o + '"]'); };
  var goc = document.documentElement;
  BV.man = BV.man || {};
  BV.lam = BV.lam || {};

  /* Dựng phần tử: chữ chỉ qua textContent. lop: một tên lớp hay mảng tên lớp. */
  BV.el = function (the, lop, chu) {
    var e = document.createElement(the);
    if (lop) e.className = [].concat(lop).join(' ');
    if (chu != null) e.textContent = chu;
    return e;
  };
  /* Nút: data-lam là việc của nút (BV.lam), du là các data-* khác. */
  BV.nut = function (chu, lam, du, lop) {
    var b = BV.el('button', ['nut'].concat(lop || []), chu);
    b.type = 'button';
    if (lam) b.dataset.lam = lam;
    Object.keys(du || {}).forEach(function (k) { b.dataset[k] = du[k]; });
    return b;
  };
  /* giờ, ngày cho người đọc (giây Unix) */
  var hai0 = function (n) { return (n < 10 ? '0' : '') + n; };
  BV.gio = {
    ngay: function (t) { if (!t) return ''; var d = new Date(t * 1000); return d.toDateString() === new Date().toDateString() ? 'hôm nay' : hai0(d.getDate()) + '/' + hai0(d.getMonth() + 1); },
    gioPhut: function (t) { var d = new Date(t * 1000); return hai0(d.getHours()) + ':' + hai0(d.getMinutes()); },
    soNgay: function (t) { return t ? Math.floor((Date.now() / 1000 - t) / 86400) : 0; },
    truoc: function (t) {
      if (!t) return '';
      var d = Math.max(0, Date.now() / 1000 - t);
      return d < 90 ? 'vừa xong' : d < 3600 ? Math.round(d / 60) + ' phút trước' : d < 86400 ? Math.round(d / 3600) + ' giờ trước' : BV.gio.ngay(t);
    }
  };
  /* Bàn đã lên Drive (luồng Drive sẵn sàng, có nơi làm việc): trả đường thư mục của bàn trên Google Drive, không thì '' (FR-043). */
  BV.noiLam = function (t) { var d = t && t.lo_drive; return d && typeof d === 'object' && d.tt === 'san-sang' && d.noi_lam ? String(d.noi_lam) : ''; };
  /* một nguồn số cho menu, nút bản đồ, ô số (lượt 3): việc còn mở = chờ + đang làm; file đã gửi lên; file chờ gửi.
     /api/state chỉ gửi đoạn đầu danh sách, tổng nằm ở viec.*.so, so_gui, hop_gui.so_cho; số nào thiếu thì đếm danh sách */
  BV.so = function (t) {
    var v = t.viec || {}, hg = t.hop_gui || {}, n = function (so, ds) { var d = (ds || []).length; return typeof so === 'number' && so > d ? so : d; };
    var c = function (k) { var o = v[k] || {}; return n(o.so, o.ds); }, cho = c('cho'), lam = c('lam');
    return { cho: cho, lam: lam, xong: c('xong'), mo: cho + lam, gui: n(t.so_gui, t.gui), choGui: n(hg.so_cho, hg.cho) };
  };
  BV.lai = function (cha) { var c = [].slice.call(arguments, 1); cha.textContent = ''; c.forEach(function (x) { if (x) cha.appendChild(x); }); return cha; };
  document.addEventListener('click', function (e) {
    var b = e.target.closest('[data-lam]');
    if (b && !b.disabled && BV.lam[b.dataset.lam]) BV.lam[b.dataset.lam](b, e);
  });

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
      return Promise.resolve(BV.ui.tai()).then(function () { return j; });   // người gọi thấy trạng thái mới (vd. vào hồ sơ vừa mở)
    });
  };

  /* ---------- mở màn theo #man= ---------- */
  var nav = $('moi-man');   // danh sách mọi màn: bảng lệnh Ctrl K đọc hết, menu tài khoản chỉ hiện mục ít dùng
  /* cột lối đi bên trái (anh chốt bố cục theo review UX, N1): năm mục chính và nhóm Ít dùng, luôn thấy. Cùng quy tắc ẩn (màn có trên nhánh,
     quyền data-chi) và cùng dấu mục đang mở với danh sách màn. "Bản đồ của bàn" là một cách xem của Hôm nay: mở Hôm nay rồi cuộn tới bản đồ. */
  var ben = $('ben'), LOI = '[data-o="moi-man"] a[data-den],[data-o="ben"] a[data-den]';
  var manDang = '', cuonBd = false;
  var CHA = { gui: 'hom-nay', 'de-file': 'gap-chuyen' };   // màn không có mục ở cột lối đi thì sáng mục chứa nó: ô thả ở Hôm nay, Để file ở đâu thuộc Trợ giúp
  function mo(ten, doiTieuDiem) {
    var khoa = goc.dataset.khoa !== undefined;      // chưa đăng nhập: chỉ có màn khoá; đã vào thì không mở được màn khoá
    ten = khoa ? 'khoa' : ten || manTrenDuong();
    var banDo = ten === 'ban-do';
    if (banDo) ten = 'hom-nay';
    if (!khoa && ten === 'khoa') ten = 'hom-nay';
    if (!khoa && BV.tl) {          // cột Trợ lý (M14) nằm cạnh màn đang mở: mục Trợ lý mở rộng cột, chọn mục khác thì thu lại
      if (ten === 'tro-ly') { BV.tl.mo(true, doiTieuDiem); ten = manDang || 'hom-nay'; doiTieuDiem = false; } else if (doiTieuDiem) BV.tl.mo(false);
    }
    var sec = document.querySelector('[data-man="' + ten + '"]') || document.querySelector('[data-man="hom-nay"]');
    ten = sec.dataset.man;
    [].forEach.call(document.querySelectorAll('[data-man]'), function (m) { if (m.dataset.man !== 'tro-ly') m.hidden = m !== sec; });
    [].forEach.call(document.querySelectorAll(LOI), function (a) {
      if (a.dataset.den === (banDo ? 'ban-do' : CHA[ten] && ben.contains(a) ? CHA[ten] : ten) && !a.hidden) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
    });
    var h = [].find.call(sec.querySelectorAll('h1'), function (x) { return !x.closest('[hidden]'); });
    $('ten-man').textContent = h ? h.textContent : '';
    if (doiTieuDiem && h) h.focus();
    if (banDo && (doiTieuDiem || !cuonBd)) {   // mở thẳng #man=ban-do cũng cuộn tới; chỉ cuộn vùng giữa, thanh trên đứng yên (review UX lượt 2)
      var giua = document.querySelector('main.giua'), bd = document.querySelector('[data-o="ban-do"]');
      if (giua.scrollHeight > giua.clientHeight) giua.scrollTop += bd.getBoundingClientRect().top - giua.getBoundingClientRect().top; else bd.scrollIntoView({ block: 'start' });
    }
    cuonBd = banDo;
    if (ten !== manDang && BV.canh && BV.canh.datMan) BV.canh.datMan(ten);
    manDang = ten;
  }
  /* điều hướng chung (B24-DNA lượt 2; specs/028 ban-do-man-moi.md mục "Điều hướng B24-DNA lượt 2"): một màn khai một dòng
     BV.khai({ man: 'ma-man', ten: 'Tên màn', noi: 'ban-do' | 'menu', chi: 'ke-toan' | 'van-phong' | 'an-giang', dem: function (t) { return { so, ds, can }; } })
     là có mục trong danh sách màn (menu tài khoản nếu noi là menu), dòng trong bảng lệnh Ctrl K (đọc từ danh sách) và, khi noi là 'ban-do', một nút trên bản đồ (man/ban-do.js đọc BV.khu).
     chi như data-chi cũ (ẩn theo quyền); dem(t) nhận /api/state .tram, trả số thật, tên việc thật (ds) và số việc đang chờ bạn (can). */
  BV.khu = [];
  BV.khai = function (k) {
    if (!k || !/^[a-z0-9-]+$/.test(k.man || '') || !k.ten || BV.khu.some(function (x) { return x.man === k.man; })) return;
    var a = document.createElement('a');
    a.href = '#man=' + k.man;
    a.dataset.den = k.man;
    a.textContent = String(k.ten);
    if (k.chi) a.dataset.chi = k.chi;
    if (k.noi === 'ban-do') { a.dataset.chinh = ''; nav.insertBefore(a, nav.querySelector('a:not([data-chinh])')); } else nav.insertBefore(a, nav.querySelector('h2'));
    BV.khu.push({ man: k.man, ten: String(k.ten), noi: k.noi === 'ban-do' ? 'ban-do' : 'menu', chi: k.chi || '', dem: typeof k.dem === 'function' ? k.dem : null, a: a });
    khoaVe = '';                                                    // lần vẽ sau xét lại quyền của mục mới
  };
  var manTrenDuong = function () { var m = /^#man=([a-z-]+)$/.exec(location.hash); return m ? m[1] : 'hom-nay'; };
  window.addEventListener('hashchange', function () { mo(manTrenDuong(), true); });   // menu tài khoản tự đóng khi đổi màn (man/nguoi-dung.js)
  document.addEventListener('keydown', function (e) {         // Esc ở màn khác: về bản đồ (khi không có hộp, bảng nổi hay ô nhập đang mở)
    if (e.key !== 'Escape' || e.defaultPrevented || manDang === 'hom-nay' || manDang === 'khoa') return;
    if (document.querySelector('dialog[open],.noi.mo,.kq-tim:not([hidden])') || e.target.closest && e.target.closest('input,textarea,select,[contenteditable]')) return;
    location.hash = '#man=hom-nay';
  });
  [nav, ben].forEach(function (n) {
    n.addEventListener('click', function (e) {
      var a = e.target.closest('a[data-den]');
      if (a && a.getAttribute('href') === location.hash) mo(manTrenDuong(), true);   // bấm lại mục đang mở: không có hashchange
    });
  });
  /* ---------- bảng chuông (menu tài khoản ở man/nguoi-dung.js) ---------- */
  function bangNoi(nut, bang) {
    function bat(m) {
      bang.classList.toggle('mo', m);
      nut.setAttribute('aria-expanded', String(m));
    }
    nut.addEventListener('click', function () { bat(!bang.classList.contains('mo')); });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && bang.classList.contains('mo')) { bat(false); nut.focus(); }
    });
    document.addEventListener('click', function (e) {
      if (bang.classList.contains('mo') && !nut.parentNode.contains(e.target)) bat(false);
    });
    return bat;
  }
  var chuong = $('chuong'), bang = $('bang-chuong');
  bangNoi(chuong, bang);
  $('mo-thu-muc').addEventListener('click', function () { BV.post('/api/lo-drive', { lenh: 'mo-thu-muc' }); });

  /* ---------- vẽ khung ---------- */
  var MAY_CHU = { noi: ['đang nối', 'tot'], mat: ['mất kết nối', 'loi'], tam: ['đang nối lại', 'canh'] };   // tam: máy chủ đang khởi động lại (W-336)
  /* máy chủ nhìn từ máy này, MỘT nguồn cho thanh trên, băng báo, dấu ở Máy này, chip trên bản đồ và thẻ Máy chủ (B24-7b): 'noi' | 'mat' | 'tam' | 'ro'.
     Nối thật là bản trạng thái máy chủ còn mới trên máy này (về qua đường đồng bộ nào cũng được); t.noi chỉ thêm tin khi hỏi được.
     Bàn chỉ dùng Drive hay không hỏi được đường đồng bộ (noi.tt rỗng) mà bản còn mới thì là đã nối, không báo "không rõ". */
  BV.mayChu = function (t) {
    var n = (t.noi || {}).tt, tu = t.tuoi;
    if (n === 'mat') return 'mat';
    if ((t.vang || {}).tt === 'tam') return 'tam';
    return n === 'noi' || (tu != null && tu <= 300) ? 'noi' : 'ro';
  };
  var DRIVE = { chua: 'chưa chuẩn bị', dang: 'đang chuẩn bị', 'chua-thay': 'chưa thấy thư mục bàn', 'san-sang': 'sẵn sàng' };
  /* một quy tắc Drive cho dòng trạng thái và chip Đầu vào (lượt 3): mất máy chủ thì tin Drive đã cũ, nói "chưa rõ", không sáng */
  BV.drive = function (t) {
    var ld = t.lo_drive && DRIVE[t.lo_drive.tt] ? t.lo_drive : null;
    if ((t.noi || {}).tt === 'mat') return { sang: false, chu: 'chưa rõ' };
    if (ld) return { sang: ld.tt === 'san-sang', chu: ld.buoc === 'chua-du-ngan' ? 'thư mục bàn chưa đủ ngăn' : DRIVE[ld.tt], loi: ld.tt !== 'san-sang' && ld.tt !== 'dang' };
    return (t.ho_so || {}).co_drive ? { sang: true, chu: 'máy chủ đã gửi' } : { sang: false, chu: 'chưa có dữ liệu' };
  };
  /* một băng báo sự cố ở đầu vùng giữa, mọi màn (review UX 18:41, N8): chuyện gì, file có sao không, bạn làm gì. Bàn Việc trên máy này không
     trả lời thì nút Gửi file tắt (không gửi được). Các chỗ khác (chip Máy chủ, dòng chấm) chỉ đổi màu, không nói lại.
     Máy chủ chưa rõ (đang hỏi) không phải sự cố: băng không đỏ, chỉ một câu "file vẫn nằm trên máy này" (W-228; review UX lượt 2). */
  var SU_CO = {
    mat: ['', ['Cứ làm việc bình thường, không cần bấm gì.', 'Quá 30 phút chưa nối lại: kiểm tra mạng của máy này.', 'Mạng vẫn có mà chưa nối: báo người điều hành.']],
    tam: ['Máy chủ đang khởi động lại.', ['Cứ làm việc bình thường, không cần bấm gì.']],
    ro: ['', []],
    chet: ['Bàn Việc trên máy này không trả lời.', ['Đóng cửa sổ này rồi mở lại Bàn Việc.', 'Vẫn vậy: khởi động lại máy, rồi báo người điều hành.']]
  };
  function suCo(loai, cho) {
    var c = SU_CO[loai], gui = $('hd-gui');
    $('su-co').hidden = !c;
    $('su-co').dataset.loai = loai;
    $('vien-may-chu').hidden = loai !== 'mat';
    if (loai === 'chet') gui.setAttribute('aria-disabled', 'true'); else gui.removeAttribute('aria-disabled');
    [].forEach.call(document.querySelectorAll('[data-lam="mo-thu-muc-drive"]'), function (b) { b.disabled = loai === 'chet'; });
    if (!c) return;
    dat('sc-gi', c[0]).hidden = !c[0];
    dat('sc-cho', cho && loai !== 'chet' ? cho + ' file sẽ tự gửi khi nối lại.' : '');
    var ol = $('sc-lam');
    if (ol.textContent !== c[1].join('')) BV.lai.apply(null, [ol].concat(c[1].map(function (x) { return BV.el('li', null, x); })));
  }
  /* một viên trạng thái trên thanh trên (anh chốt theo review UX): máy chủ và số file đang gửi; có sự cố thì băng báo ở trên nói rõ */
  var VIEN = { noi: ['Đã nối máy chủ', 'tot'], mat: ['Mất kết nối máy chủ', 'loi'], tam: ['Máy chủ đang khởi động lại', 'canh'], chet: ['Bàn Việc không trả lời', 'loi'] };
  function vien(loai, cho) {
    var v = VIEN[loai] || ['Máy chủ: không rõ', 'canh'];   // một tên với chip Máy chủ ở Đầu vào
    dat('tt-chu', v[0] + (cho && loai === 'noi' ? ' · ' + cho + ' file đang gửi' : ''));
    $('tt-cham').className = 'cham ' + v[1];
  }
  /* số trên mục của danh sách màn và cột lối đi: mọi chỗ cùng một số */
  BV.dem = function (k, so) { [].forEach.call(document.querySelectorAll('[data-dem="' + k + '"]'), function (e) { e.textContent = so; }); };
  var hai = function (n) { return (n < 10 ? '0' : '') + n; };
  var dat = function (o, chu) { var e = $(o); if (e.textContent !== chu) e.textContent = chu; return e; };
  var khoaVe = '';
  /* lượt 3 mục 8: màn chưa có trên nhánh (B24-4/5/6 khai sau bằng BV.khai hay khối [data-man]) thì chưa có nút tới nó, không đưa về Hôm nay giả.
     Mục menu và nút (Hỏi trợ lý, Mở việc, Xem việc) ẩn; thẻ, chip vẫn hiện số thật nhưng không là liên kết. Khối màn vào nhánh thì tự hiện lại. */
  BV.coMan = function (m) { return !!document.querySelector(m === 'ban-do' ? '[data-o="ban-do"]' : '[data-man="' + m + '"]'); };
  /* một quy tắc quyền cho mục menu và nút bản đồ (data-chi, BV.khai chi): bàn này có được thấy màn đó không */
  BV.duoc = function (chi, t) {
    var keToan = ((t.khoa && t.khoa.quyen) || []).indexOf('ke-toan') >= 0;
    return !chi || (chi === 'ke-toan' ? keToan : chi === 'van-phong' ? !keToan : chi === 'chia-se' ? !!(t.chung && t.chung.so_muc)
      : chi === 'duyet' ? !!t.duyet : !!(t.an_giang && t.an_giang.duoc));
  };
  function locMan(t) {
    [].forEach.call(document.querySelectorAll(LOI), function (a) { a.hidden = !BV.coMan(a.getAttribute('href').slice(5)) || !BV.duoc(a.dataset.chi, t); });
    [].forEach.call(document.querySelectorAll('a[href^="#man="],a[data-cho-man]'), function (a) {
      if (nav.contains(a) || ben.contains(a)) return;
      var h = a.getAttribute('href'), m = h ? h.slice(5) : a.dataset.choMan, co = BV.coMan(m);
      if (a.classList.contains('nut')) a.hidden = !co;
      else if (!co && h) { a.dataset.choMan = m; a.removeAttribute('href'); }
      else if (co && !h) a.setAttribute('href', '#man=' + m);
    });
    [].forEach.call(document.querySelectorAll('[data-can-man]'), function (e) { e.hidden = !BV.coMan(e.dataset.canMan); });
  }

  function ve(s) {
    var t = (s && s.tram) || {}, hs = t.ho_so || {}, noi = t.noi || {}, ld = t.lo_drive && DRIVE[t.lo_drive.tt] ? t.lo_drive : null;
    var quyen = (t.khoa && t.khoa.quyen) || [], nhac = hs.nhac || [];
    var soViec = BV.so(t).mo, hom = new Date();
    BV.ui.s = s;
    BV.ui.moc.forEach(function (f) { try { f(s); } catch (e) { /* một màn hỏng không chặn khung */ } });   // màn khoá, cập nhật, Chuẩn bị máy: mỗi màn tự so khoá vẽ của nó
    Object.keys(BV.man).forEach(function (m) {
      try { BV.man[m](s); } catch (e) { if (window.console) console.error(e); }   // một màn hỏng không làm hỏng khung
    });
    locMan(t);
    var vang = BV.mayChu(t);   // máy này mất đường đồng bộ: báo mất kết nối, khuyên kiểm tra mạng
    var k = JSON.stringify([s.cong_khai ? s.org : '', t.ten, t.phien_ban, t.phien_ban_thu, t.nguoi_dung, vang, t.may_chu_luc, quyen, ld && [ld.tt, ld.buoc],
      nhac, !!hs.co_drive, !!(t.an_giang && t.an_giang.duoc), soViec, (t.van_de || []).length, hom.toDateString(), !!(t.chung && t.chung.so_muc), !!t.duyet]);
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

    var mc = MAY_CHU[vang] || ['không rõ', 'canh'];
    dat('may-chu', 'Máy chủ: ' + mc[0]);
    $('cham-may-chu').className = 'cham ' + mc[1];
    $('may-chu-yen').hidden = vang === 'noi';
    suCo(vang === 'mat' ? 'mat' : vang === 'noi' ? '' : vang === 'tam' ? 'tam' : 'ro', BV.so(t).choGui);
    var dr = BV.drive(t);
    dat('drive', 'Drive: ' + dr.chu);
    $('cham-drive').className = 'cham ' + (dr.sang ? 'tot' : dr.loi ? 'canh' : '');
    $('mo-thu-muc').hidden = !(ld && ld.tt === 'san-sang');
    var luc = Number(t.may_chu_luc) || 0, dl = new Date(luc * 1000);
    dat('may-chu-luc', luc ? (noi.tt === 'mat' ? 'Máy chủ ghi lần cuối lúc ' : 'Máy chủ ghi lúc ') + hai(dl.getHours()) + ':' + hai(dl.getMinutes()) + ' ' +
      (dl.toDateString() === hom.toDateString() ? 'hôm nay' : hai(dl.getDate()) + '/' + hai(dl.getMonth() + 1)) : '').hidden = !luc;

    BV.dem('viec-giao', soViec ? String(soViec) : '');   // viec-ban: so-sach.js đặt theo sổ kế toán (W-197)
    BV.dem('may', vang !== 'noi' || (t.van_de || []).length ? '!' : '');
    vien(vang, BV.so(t).choGui);

    mo(manDang === 'hom-nay' && manTrenDuong() === 'ban-do' ? 'ban-do' : manDang || manTrenDuong(), false);   // vẽ lại không làm mất cách xem bản đồ
  }

  /* ---------- hỏi Bàn Việc ---------- */
  var truoc = null, soTai = 0, taiMoi = null;
  function tai() {
    var n = ++soTai;
    /* lời trả của lần hỏi cũ về sau lần mới thì bỏ, chờ lần mới: không vẽ đè trạng thái cũ lên trạng thái mới */
    taiMoi = fetch('/api/state', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (s) {
      if (n !== soTai) return taiMoi;
      var t = (s && s.tram) || {}, khoa = !!(t.khoa && t.khoa.can);
      if (truoc && (truoc.khoa !== khoa || truoc.ban !== t.phien_ban)) { location.reload(); return; }   // vừa khoá hay vừa lên bản: tải lại cùng trang
      truoc = { khoa: khoa, ban: t.phien_ban };
      ve(s);
    }, function () {
      if (n !== soTai) return taiMoi;
      dat('may-chu', 'Bàn Việc trên máy này không trả lời');
      $('cham-may-chu').className = 'cham loi';
      $('may-chu-yen').hidden = true;
      suCo('chet', 0);
      vien('chet', 0);
      khoaVe = '';
    });
    return taiMoi;
  }
  /* nhịp hỏi lại (mili giây): kho là /api/tra của Tìm trong kho, khoHet là lúc thôi chờ, tra là /api/tra khi lấy bản đã duyệt */
  BV.ui = { s: null, lanVe: 0, chuKy: 5000, tai: tai, ve: ve, mo: function (ten) { mo(ten, false); }, dang: function () { return manDang; }, moc: BV.moc || [], nhip: { kho: 2000, khoHet: 180000, tra: 2500 } };

  /* ---------- giảm chuyển động: theo hệ điều hành, đổi giữa chừng cũng theo ---------- */
  var giam = window.matchMedia ? matchMedia('(prefers-reduced-motion: reduce)') : null;
  function datGiam() {
    var g = !!(giam && giam.matches);
    if (g) goc.dataset.giam = ''; else delete goc.dataset.giam;
    if (BV.canh && BV.canh.datGiam) BV.canh.datGiam(g);
  }
  if (giam && giam.addEventListener) giam.addEventListener('change', datGiam);
  datGiam();

  /* các màn (man/*.js) nạp sau tệp này: mở màn và hỏi Bàn Việc khi mọi mã đã nạp */
  document.addEventListener('DOMContentLoaded', function () {
    mo(manTrenDuong(), false);
    tai();
    setInterval(tai, BV.ui.chuKy);
    try { if (BV.canh && BV.canh.bat) BV.canh.bat(document.querySelector('[data-o3d="tu"]')); } catch (e) { goc.dataset.khong3d = 'loi'; }
  });
})();
