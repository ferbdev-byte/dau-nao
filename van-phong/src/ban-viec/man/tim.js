/* M12 ô tìm ở đầu trang: mẫu combobox (ARIA APG, danh sách tự gợi ý). Tìm trong hồ sơ, file của tôi, kệ đã duyệt, file đã gửi và đã lấy về ngay
   trên máy (không dấu, mọi từ phải khớp, tên tắt quen dùng), tối đa 7 dòng, dòng cuối luôn là tìm trong kho công ty. Kết quả dựng bằng textContent (F8): tên file không bao giờ thành mã.
   Ô tìm cũng là bảng lệnh của bàn (một lối vào duy nhất: nút Tìm, Ctrl K, phím /): ô trống thì liệt kê hành động rồi mọi màn; gõ thì tài liệu,
   hành động, màn trùng tên cùng một danh sách. */
(function () {
  'use strict';
  var BV = window.BV, el = BV.el, G = BV.gio;
  var form = document.querySelector('[data-o="tim"]'), o = form.querySelector('[role="combobox"]'), ds = form.querySelector('[role="listbox"]');
  var viec = [], dang = -1;
  var kd = function (s) { return String(s).normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/đ/g, 'd').replace(/Đ/g, 'd').toLowerCase(); };
  /* review UX 18:41 (C3): gõ như nói. Bỏ dấu cả hai phía; gạch ngang, gạch dưới, dấu chấm và dấu cách như nhau; khớp từng từ, không cần liền
     nhau; tên viết tắt quen dùng trong tên file (HD_KhachA...) khớp cả khi gõ đủ chữ và ngược lại. */
  var TAT = [['hop dong', 'hd'], ['bao gia', 'bg'], ['phieu can', 'pc']];
  var gon = function (s) { return ' ' + kd(s).replace(/[-_.\s]+/g, ' ').trim() + ' '; };
  var chuan = function (s) { return gon(String(s).replace(/(\p{Ll})(\p{Lu})/gu, '$1 $2')) + gon(s).slice(1); };   // BaoGia: khớp cả "bao gia" lẫn "baogia"
  /* câu gõ thành các nhóm; một nhóm khớp khi chuỗi có một trong các cách viết của nó (tên tắt chỉ khớp ở đầu một chữ: " hd") */
  function nhom(q) {
    var c = gon(q), ds = [];
    TAT.forEach(function (x) {
      var du = ' ' + x[0] + ' ', tat = ' ' + x[1] + ' ';
      while (c.indexOf(du) >= 0 || c.indexOf(tat) >= 0) {
        c = c.replace(c.indexOf(du) >= 0 ? du : tat, ' ');
        ds.push([x[0], ' ' + x[1]]);
      }
    });
    return ds.concat(c.split(' ').filter(Boolean).map(function (w) { return [w]; }));
  }

  /* chữ khớp tô sáng (B24-UX4): tìm trên chữ bỏ dấu, tô đúng chỗ đó trong tên gốc; chữ đọc ra (textContent) vẫn là tên y nguyên.
     Từ một chữ cái chỉ tô ở đầu một chữ, kẻo tô cả tên. */
  function to(ten, tu) {
    var s = String(ten), n = '', vt = [], on = [], i, j;
    for (i = 0; i < s.length; i++) {
      var c = kd(s[i]).replace(/[-_.\s]/g, ' ');
      for (j = 0; j < c.length; j++) { n += c[j]; vt.push(i); }
    }
    tu.forEach(function (g) {
      g.forEach(function (w) {
        w = w.trim();
        for (var k = w ? n.indexOf(w) : -1; k >= 0; k = n.indexOf(w, k + 1)) {
          if (w.length > 1 || !k || n[k - 1] === ' ') for (var q = k; q < k + w.length; q++) on[vt[q]] = 1;
        }
      });
    });
    var b = el('b'), cur = '', m = false;
    var day = function () { if (cur) b.appendChild(m ? el('mark', null, cur) : document.createTextNode(cur)); cur = ''; };
    for (i = 0; i < s.length; i++) { if (!!on[i] !== m) { day(); m = !!on[i]; } cur += s[i]; }
    day();
    return b;
  }

  function dong() {
    ds.hidden = true;
    o.setAttribute('aria-expanded', 'false');
    o.removeAttribute('aria-activedescendant');
    dang = -1;
  }
  function chon(i) {
    var op = ds.querySelectorAll('[role="option"]');
    if (!op.length) return;
    dang = (i + op.length) % op.length;
    [].forEach.call(op, function (x, j) { x.setAttribute('aria-selected', String(j === dang)); });
    o.setAttribute('aria-activedescendant', op[dang].id);
    op[dang].scrollIntoView({ block: 'nearest' });
  }
  function lam(i) {
    var v = viec[i], q = o.value.trim();
    if (!v) return;
    dong();
    o.value = '';
    if (v.man) location.hash = '#man=' + v.man;
    else if (v.ho) BV.hoSo.mo(v.ho, v.chon);
    else if (v.lenh) BV.lam[v.lenh](BV.nut('', v.lenh, { tep: v.tep }));
    else BV.kho.tim(q);
  }
  function them(chinh, phu, tag, v) {
    var li = el('li'), nd = el('span', 'nd');
    li.setAttribute('role', 'option');
    li.id = 'bv-kq-' + viec.length;
    li.setAttribute('aria-selected', 'false');
    nd.appendChild(chinh);
    nd.appendChild(el('small', null, phu));
    li.appendChild(nd);
    if (tag) li.appendChild(tag);
    li.dataset.i = viec.length;
    if (v.man) li.dataset.den = v.man;   // không dùng data-man: đó là dấu của phần màn (ui.js mo)
    if (v.hd) li.dataset.loai = 'hanh-dong';
    viec.push(v);
    ds.appendChild(li);
  }
  /* mọi màn bàn này mở được: lấy từ danh sách màn trong menu tài khoản, kể cả màn chính menu không hiện (mục bị ẩn theo quyền thì không có) */
  function moiMan() {
    var co = {};
    return [].filter.call(document.querySelectorAll('[data-o="moi-man"] a[data-den]'), function (a) {
      var m = a.getAttribute('href').slice(5), k = m + a.firstChild.textContent;
      if (a.hidden || co[k]) return false;
      co[k] = 1;
      return true;
    }).map(function (a) { return { ten: a.firstChild.textContent, man: a.getAttribute('href').slice(5) }; });
  }
  /* hành động: các nút của thanh Làm nhanh (trừ chính nút Tìm, nút bị ẩn thì không có) và mở thư mục của tôi */
  function hanhDong() {
    return [].filter.call(document.querySelectorAll('.hanh-dong a[href^="#man="]'), function (a) { return !a.hidden; }).map(function (a) {
      var s = a.querySelector('span');
      return { ten: s.firstChild.textContent, phu: s.querySelector('small').textContent, v: { man: a.getAttribute('href').slice(5), hd: 1 } };
    }).concat([{ ten: 'Mở thư mục của tôi', phu: 'Mở thư mục Drive của bạn trên máy này', v: { lenh: 'mo-thu-muc', hd: 1 } }]);
  }
  function tim(tatCa) {
    var q = o.value.trim(), tu = nhom(q);
    BV.lai(ds);
    viec = [];
    dang = -1;
    o.removeAttribute('aria-activedescendant');
    if (!tu.length && tatCa !== true) return dong();
    if (!tu.length) {
      hanhDong().forEach(function (h) { them(el('b', null, h.ten), h.phu, null, h.v); });
      moiMan().forEach(function (m) { them(el('b', null, m.ten), 'Đi tới', null, { man: m.man }); });
      ds.hidden = false;
      o.setAttribute('aria-expanded', 'true');
      return;
    }
    var x = BV.hs.H(), hs = BV.hs, kq = [];
    var khop = function (s) { var k = chuan(s); return tu.every(function (g) { return g.some(function (w) { return k.indexOf(w) >= 0; }); }); };
    var b = function (chu) { return to(chu, tu); };
    /* thứ tự: hồ sơ, bản đã duyệt trong hồ sơ, file chưa vào hồ sơ, kệ đã duyệt, file trong hồ sơ; mỗi loại có mặt trước khi cắt ở 7 */
    x.ho.forEach(function (h) {
      if (khop(h.ma + ' ' + h.ten)) { var c = el('span'); c.appendChild(b(h.ma)); c.appendChild(document.createTextNode(' ' + h.ten)); kq.push([0, c, 'Hồ sơ', null, { ho: h.ma }]); }
      h.duyet.forEach(function (d) { if (khop(d.ten + ' ' + h.ten)) kq.push([1, b(d.ten), h.ma + ', kệ đã duyệt từ ' + G.ngay(d.tu), hs.nhan('duyet'), { ho: h.ma, chon: { loai: 'duyet', id: d.ma } }]); });
      h.tep.forEach(function (t) { if (khop(t.ten + ' ' + h.ten)) kq.push([4, b(t.ten), h.ma, hs.nhan(t.o), { ho: h.ma, chon: { loai: 'tep', id: t.ma } }]); });
    });
    x.le.forEach(function (t) { if (khop(t.ten)) kq.push([2, b(t.ten), 'Chưa vào hồ sơ nào. Bấm để mở trên Drive', hs.nhan(t.o), { lenh: 'mo-drive', tep: t.ma }]); });
    x.ke.forEach(function (t) { if (khop(t.ten)) kq.push([3, b(t.ten), 'Kệ đã duyệt, từ ' + G.ngay(t.tu) + '. Bấm để lấy về máy', hs.nhan('duyet'), { lenh: 'lay', tep: t.ma }]); });
    /* file đã gửi lên (kể cả vừa gửi, còn chờ) mở màn Gửi file; file đã lấy về mở màn Tìm trong kho, nơi có danh sách đã lấy */
    var t0 = (BV.ui.s && BV.ui.s.tram) || {}, hg = t0.hop_gui || {}, daCo = {};
    [[t0.gui, 'Đã gửi lên', 'gui'], [hg.da_gui, 'Đã gửi lên', 'gui'], [hg.cho, 'Đang chờ gửi', 'gui'], [t0.nhan, 'Đã lấy về máy này', 'kho']].forEach(function (n) {
      (n[0] || []).forEach(function (f) {
        if (!f || !f.ten || daCo[n[2] + f.ten] || !khop(f.ten)) return;
        daCo[n[2] + f.ten] = 1;
        kq.push([5, b(f.ten), n[1] + (f.luc ? ', ' + G.truoc(f.luc) : ''), null, { man: n[2] }]);
      });
    });
    kq.sort(function (a, c) { return a[0] - c[0]; }).slice(0, 7).forEach(function (r) { them(r[1], r[2], r[3], r[4]); });
    if (!kq.length) {
      var p = el('li', 'phu', 'Không thấy trong hồ sơ, file của bạn và kệ đã duyệt.'), gy = el('li', ['phu', 'goi-y'], 'Thử gõ ít chữ hơn: chỉ tên khách, số hợp đồng, hay chữ tắt HD, BG, PC.');
      p.setAttribute('role', 'presentation');
      gy.setAttribute('role', 'presentation');
      ds.appendChild(p);
      ds.appendChild(gy);
    }
    hanhDong().filter(function (h) { return khop(h.ten); }).forEach(function (h) { them(el('b', null, h.ten), h.phu, null, h.v); });
    moiMan().filter(function (m) { return khop(m.ten); }).slice(0, 3).forEach(function (m) { them(el('b', null, m.ten), 'Đi tới', null, { man: m.man }); });
    them(el('b', null, 'Tìm “' + q + '” trong kho công ty'), 'Máy chủ tìm trong những tài liệu bàn của bạn được xem', null, {});
    ds.hidden = false;
    o.setAttribute('aria-expanded', 'true');
  }
  o.addEventListener('input', tim);
  function moBangLenh() { o.focus(); tim(true); }
  document.addEventListener('keydown', function (e) {
    var go = e.target.closest && e.target.closest('input,textarea,select,[contenteditable]');
    if ((e.ctrlKey || e.metaKey) && !e.altKey && (e.key === 'k' || e.key === 'K') || e.key === '/' && !go && !e.ctrlKey && !e.metaKey && !e.altKey) {
      if (document.querySelector('[data-man="khoa"]:not([hidden])')) return;     // chưa đăng nhập: không có bảng lệnh
      e.preventDefault();
      moBangLenh();
    }
  });
  var hdTim = document.querySelector('[data-o="hd-tim"]');
  if (hdTim) hdTim.addEventListener('click', moBangLenh);
  o.addEventListener('keydown', function (e) {
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      if (ds.hidden) tim();
      chon(dang < 0 ? (e.key === 'ArrowDown' ? 0 : -1) : dang + (e.key === 'ArrowDown' ? 1 : -1));
    } else if (e.key === 'Enter' && (o.value.trim() || dang >= 0 && !ds.hidden)) {
      e.preventDefault();
      if (ds.hidden) tim();
      // Enter bấm dòng đang chọn (cả khi ô trống: bảng lệnh), chưa chọn thì dòng đầu (W-179)
      ds.querySelectorAll('[role="option"]')[dang >= 0 ? dang : 0].click();
    } else if (e.key === 'Escape' && !ds.hidden) { e.preventDefault(); dong(); }
  });
  form.addEventListener('submit', function (e) {
    e.preventDefault();
    if (!o.value.trim()) return o.focus();
    tim();
    ds.querySelector('[role="option"]').click();   // nút Tìm kiếm bấm dòng đầu; dòng cuối (tìm trong kho) luôn có
  });
  ds.addEventListener('mousedown', function (e) { e.preventDefault(); });   // giữ tiêu điểm ở ô khi bấm một dòng
  ds.addEventListener('click', function (e) { var li = e.target.closest('[role="option"]'); if (li) lam(Number(li.dataset.i)); });
  document.addEventListener('click', function (e) { if (!ds.hidden && !form.contains(e.target) && !(hdTim && hdTim.contains(e.target))) dong(); });
  form.addEventListener('focusout', function (e) { if (!ds.hidden && e.relatedTarget && !form.contains(e.relatedTarget)) dong(); });
})();
