/* Chuẩn bị máy làm việc M05, trong màn Hôm nay (design-decision mục 2 và 7). Bàn Việc tự lo Google Drive cho máy này: khoá lo_drive của
   /api/state (null khi luồng không chạy). Lời trên thẻ lấy nguyên từ Bàn Việc (cau, nhan); trang chỉ chọn cách vẽ và chỉ gửi một trong năm
   lệnh, không gửi đường dẫn hay mã nào (contracts/tram-api-lo-drive.md mục 2, 3). Nút đứng ngay dưới bước đang chờ; bước thêm lối tắt có dải
   ba hình. Cột phải: dải mất mạng, thẻ Gmail của bàn (contracts/ban-viec-gmail.md mục 4, 5), tủ dựng dần. Chữ động chỉ đặt qua textContent. */
(function () {
  'use strict';
  var BV = window.BV;
  var $ = function (o) { return document.querySelector('[data-o="' + o + '"]'); };
  var LENH = ['thu-lai', 'mo-google-drive', 'mo-trang-ban', 'mo-thu-muc', 'tao-gmail'];
  var TT = { chua: 1, dang: 1, 'chua-thay': 1, 'san-sang': 1 };
  var DOC = { xong: 'Đã xong', dang: 'Đang làm', cho: 'Cần làm', loi: 'Cần làm', chua: 'Chưa tới' };   // 'cho' là việc người dùng phải tự làm
  var DAU = { xong: '<path d="M5 12.5l4.500 4.500L19 7.500"/>', dang: '<path d="M6 12h.010M12 12h.010M18 12h.010"/>', cho: '<path d="M12 6v8M12 18v.010"/>',
    loi: '<path d="M12 6v8M12 18v.010"/>', chua: '<circle cx="12" cy="12" r="4"/>' };
  var VE_HINH = [      // dải ba hình của bước thêm lối tắt (plan P11): khung trang Drive, trình đơn, hộp chọn chỗ; nhãn nằm ở chú thích
    ['1. Bấm tên thư mục ở đầu trang.', '<rect x="4" y="6" width="152" height="52" rx="4"/><path d="M4 18h152"/><rect class="sang" x="12" y="24" width="64" height="12" rx="3"/><path class="tro" d="M60 34l10 14 3-6 6-1z"/>'],
    ['2. Sắp xếp (Organize) → Thêm lối tắt (Add shortcut)', '<rect x="8" y="6" width="68" height="52" rx="4"/><path d="M16 18h44M16 44h44"/><rect class="sang" x="12" y="25" width="60" height="12" rx="3"/><rect x="82" y="22" width="70" height="30" rx="4"/><rect class="sang" x="86" y="27" width="62" height="10" rx="3"/>'],
    ['3. Tất cả vị trí (All locations) → Drive của tôi (My Drive) → Thêm (Add)', '<rect x="6" y="4" width="148" height="56" rx="4"/><path d="M14 14h60M14 26h80"/><rect class="sang" x="12" y="31" width="90" height="11" rx="3"/><rect class="nut-ve" x="112" y="46" width="36" height="10" rx="3"/>']];
  var dang = null, truoc = '', gon = false, tkGon = false, tkTao = false, khoaVe = '';

  function el(the, lop, chu) {
    var e = document.createElement(the);
    if (lop) e.className = lop;
    if (chu) e.textContent = chu;
    return e;
  }
  function svg(duong, hop) {
    var s = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    s.setAttribute('viewBox', hop || '0 0 24 24');
    s.setAttribute('aria-hidden', 'true');
    s.innerHTML = duong;                // chỉ hằng của tệp này
    return s;
  }
  function nut(n, lop) {
    if (!n || LENH.indexOf(n.lenh) < 0) return null;
    var b = el('button', 'nut' + (lop ? ' ' + lop : ''), String(n.nhan || ''));
    b.type = 'button';
    b.dataset.ld = n.lenh;
    return b;
  }
  /* lời một bước: câu có danh sách sau dấu hai chấm (các ý cách nhau bằng ";") thì mỗi ý một gạch đầu dòng; chữ giữ nguyên, chỉ đổi cách vẽ */
  function cau(s) {
    var f = document.createDocumentFragment();
    s = String(s);
    for (var i = 0; i < s.length;) {
      var j = s.indexOf('. ', i);
      j = j < 0 ? s.length : j + 1;
      var c = s.slice(i, j), k = c.indexOf(':');
      if (k >= 0 && c.indexOf(';', k) > k) {
        var ul = el('ul', 'cb-y');
        f.appendChild(el('span', '', s.slice(0, i + k + 1)));
        c.slice(k + 1).split(';').map(function (y) { return y.trim(); }).filter(Boolean).forEach(function (y) { ul.appendChild(el('li', '', y)); });
        f.appendChild(ul);
        if (s.slice(j).trim()) f.appendChild(el('span', '', s.slice(j).trim()));
        return f;
      }
      i = j + 1;
    }
    f.appendChild(el('span', '', s));
    return f;
  }
  function baHinh() {
    var d = el('div', 'ba-hinh');
    d.dataset.o = 'ba-hinh';
    d.setAttribute('data-phai-thay', '');
    VE_HINH.forEach(function (h) {
      var f = el('figure');
      f.appendChild(svg(h[1], '0 0 160 64'));
      f.appendChild(el('figcaption', '', h[0]));
      d.appendChild(f);
    });
    return d;
  }

  function veBuoc(d) {
    var ol = $('cb-buoc'), dong = Array.isArray(d.dong) ? d.dong.slice(0, 3) : [];
    var tt = dong.map(function (x) { return x && DAU[x.tt] ? x.tt : 'chua'; });
    var cho = tt.findIndex(function (x) { return x === 'cho' || x === 'loi'; });
    if (cho < 0) cho = tt.indexOf('dang');
    if (cho < 0) cho = Math.max(0, tt.findIndex(function (x) { return x !== 'xong'; }));
    if (d.dang_chay) ol.setAttribute('aria-busy', 'true'); else ol.removeAttribute('aria-busy');
    ol.textContent = '';
    dong.forEach(function (x, i) {
      var li = el('li'), dau = el('span', 'cb-dau'), nd = el('div', 'cb-nd');
      li.dataset.tt = tt[i];
      dau.setAttribute('role', 'img');
      dau.setAttribute('aria-label', DOC[tt[i]]);
      dau.appendChild(svg(DAU[tt[i]]));
      nd.appendChild(el('b', '', String((x && x.ten) || '')));
      if (x && x.cau) nd.appendChild(cau(x.cau));
      li.appendChild(dau);
      li.appendChild(nd);
      if (i === cho) {
        var hang = el('div', 'hang'), chinh = nut(d.nut, 'chinh');
        [chinh, nut(d.nut_phu), d.thu_lai ? nut({ lenh: 'thu-lai', nhan: 'Thử lại' }) : null].forEach(function (b) {
          if (!b) return;
          if (b === chinh || b.dataset.ld === 'thu-lai') b.setAttribute('data-phai-thay', '');
          if (d.thieu_ho_ten && b.dataset.ld === 'mo-google-drive') {     // chưa có họ tên thì chưa biết Gmail đúng: chưa cho đăng nhập Drive
            b.disabled = true;
            b.setAttribute('aria-describedby', 'bv-cb-cho-ten');
          }
          hang.appendChild(b);
        });
        if (hang.querySelector('[aria-describedby]')) { var p = el('p', 'phu nho', 'Đang chờ người điều hành nhập tên.'); p.id = 'bv-cb-cho-ten'; hang.appendChild(p); }
        if (hang.childNodes.length) li.appendChild(hang);
        if (d.buoc === 'cho-loi-tat' || d.buoc === 'ngoai-goc') li.appendChild(baHinh());
      }
      ol.appendChild(li);
    });
  }

  function veTk(d) {
    var g = $('tk-g'), x = typeof d.gmail === 'string' ? d.gmail : '', h = el('h2', '', 'Tài khoản Google của bàn');
    h.id = 'bv-tk-ten';
    g.textContent = '';
    g.classList.toggle('gon', !!(tkGon && x && !d.thieu_ho_ten && !d.gmail_loi));
    g.hidden = !(d.thieu_ho_ten || d.gmail_loi || x);
    g.appendChild(h);
    if (d.thieu_ho_ten) return g.appendChild(el('p', '', 'Quản trị chưa nhập họ và tên cho bàn này.'));
    if (d.gmail_loi) return g.appendChild(el('p', '', 'Họ và tên trên bảng nhân sự chưa tạo được Gmail chuẩn. Báo người điều hành.'));
    if (!x) return;
    var gm = el('b', 'tk-gm', x), chep = el('button', 'nut nho', 'Chép');
    gm.dataset.o = 'tk-gm';
    gm.setAttribute('data-phai-thay', '');
    chep.type = 'button';
    chep.dataset.tk = 'chep';
    if (tkGon) {
      h.className = 'an';
      var p = el('p', 'tk-mail', 'Gmail của bàn: ');
      p.appendChild(gm);
      p.appendChild(chep);
      return g.appendChild(p);
    }
    g.appendChild(el('p', '', 'Tên trên bảng nhân sự: ' + String(d.ho_ten || '')));
    var m = el('p', 'tk-mail');
    m.appendChild(gm);
    m.appendChild(chep);
    g.appendChild(m);
    g.appendChild(el('p', 'tk-nhac', 'Gmail này phải ĐÚNG Y HỆT tên trên, vì thư mục làm việc trên Google Drive của công ty chỉ chia sẻ cho đúng Gmail này. Dùng Gmail khác sẽ không thấy thư mục.'));
    if (tkTao) {
      var ol = el('ol', 'tk-hd');
      ['Trên trang Google vừa mở, gõ đúng tên người dùng ' + x.split('@')[0] + ' (có dấu chấm sau bls).', 'Đặt mật khẩu của bạn. Bàn Việc không hỏi và không giữ mật khẩu này.',
        'Tạo xong thì quay lại đây bấm Tôi đã tạo xong.'].forEach(function (y) { ol.appendChild(el('li', '', y)); });
      g.appendChild(ol);
    }
    var hang = el('p', 'hang'), co = el('button', 'nut chinh nho', tkTao ? 'Tôi đã tạo xong' : 'Tôi đã có Gmail này');
    co.type = 'button';
    co.dataset.tk = 'gon';
    hang.appendChild(co);
    hang.appendChild(nut({ lenh: 'tao-gmail', nhan: 'Tạo Gmail này' }, 'nho'));
    g.appendChild(hang);
  }

  function ve(s, ep) {
    var t = (s && s.tram) || {}, d = t.lo_drive && typeof t.lo_drive === 'object' && TT[t.lo_drive.tt] ? t.lo_drive : null, noi = t.noi || {};
    if (!d) { truoc = ''; gon = false; }
    else {
      if (d.tt === 'san-sang' && truoc && truoc !== 'san-sang') gon = true;     // vừa sẵn sàng trong lần mở này: giữ một dòng
      else if (d.tt !== 'san-sang') gon = false;
      truoc = d.tt;
    }
    dang = d;
    var co = !!d && !(t.khoa && t.khoa.can) && (d.tt !== 'san-sang' || gon), k = JSON.stringify([co, d, gon, tkGon, tkTao, noi.tt]);
    if (k === khoaVe && !ep) return;
    khoaVe = k;
    var sec = $('chuan-bi'), tu = document.querySelector('[data-man="hom-nay"] .the.tu');
    sec.hidden = !co;
    if (tu) tu.hidden = co;              // đang chuẩn bị: tủ dựng dần ở cột phải thay cho thẻ Drive của tôi
    if (BV.canh && BV.canh.chuanBi) BV.canh.chuanBi(co ? d : null);
    if (!co) return;
    var san = d.tt === 'san-sang';
    $('cb-buoc').hidden = $('cb-phai').hidden = san;
    $('cb-san-sang').hidden = !san;
    if (san) return;
    veBuoc(d);
    $('cb-mat-mang').hidden = noi.tt !== 'mat';
    veTk(d);
  }

  function chep() {
    var x = (dang || {}).gmail;
    if (!x) return;
    var chon = function () {
      try { getSelection().selectAllChildren($('tk-gm')); } catch (e) { /* không chọn được thì chỉ báo */ }
      BV.bao('Không chép được. Gmail đã được chọn sẵn, bấm Ctrl C để chép.');
    };
    try { navigator.clipboard.writeText(String(x)).then(function () { BV.bao('Đã chép Gmail.'); }, chon); } catch (e) { chon(); }
  }

  $('chuan-bi').addEventListener('click', function (e) {
    var b = e.target.closest('button');
    if (!b || b.disabled) return;
    if (b.dataset.tk === 'gon') { tkGon = true; return ve(BV.ui.s, true); }     // "Tôi đã có Gmail này" / "Tôi đã tạo xong": không gửi lệnh nào
    if (b.dataset.tk === 'chep') return chep();
    var l = b.dataset.ld;
    if (LENH.indexOf(l) < 0) return;
    b.disabled = true;
    BV.post('/api/lo-drive', { lenh: l }).then(function (j) {
      b.disabled = false;
      if (j && l === 'tao-gmail') { tkTao = true; ve(BV.ui.s, true); }        // trang Google đã mở: hiện ba dòng hướng dẫn
    });
  });
  BV.ui.moc.push(ve);
})();
