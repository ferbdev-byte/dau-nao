/* M12 ô tìm ở đầu trang: mẫu combobox (ARIA APG, danh sách tự gợi ý). Tìm trong hồ sơ, file của tôi và kệ đã duyệt ngay trên máy (không dấu,
   mọi từ phải khớp), tối đa 7 dòng, dòng cuối luôn là tìm trong kho công ty. Kết quả dựng bằng textContent (F8): tên file không bao giờ thành mã. */
(function () {
  'use strict';
  var BV = window.BV, el = BV.el, G = BV.gio;
  var form = document.querySelector('[data-o="tim"]'), o = form.querySelector('[role="combobox"]'), ds = form.querySelector('[role="listbox"]');
  var viec = [], dang = -1;
  var kd = function (s) { return String(s).normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/đ/g, 'd').replace(/Đ/g, 'd').toLowerCase(); };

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
    if (v.ho) BV.hoSo.mo(v.ho, v.chon);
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
    viec.push(v);
    ds.appendChild(li);
  }
  function tim() {
    var q = o.value.trim(), tu = kd(q).split(/\s+/).filter(Boolean);
    BV.lai(ds);
    viec = [];
    dang = -1;
    o.removeAttribute('aria-activedescendant');
    if (!tu.length) return dong();
    var x = BV.hs.H(), hs = BV.hs, khop = function (s) { var k = kd(s); return tu.every(function (w) { return k.indexOf(w) >= 0; }); }, kq = [];
    var b = function (chu) { return el('b', null, chu); };
    /* thứ tự: hồ sơ, bản đã duyệt trong hồ sơ, file chưa vào hồ sơ, kệ đã duyệt, file trong hồ sơ; mỗi loại có mặt trước khi cắt ở 7 */
    x.ho.forEach(function (h) {
      if (khop(h.ma + ' ' + h.ten)) { var c = el('span'); c.appendChild(b(h.ma)); c.appendChild(document.createTextNode(' ' + h.ten)); kq.push([0, c, 'Hồ sơ', null, { ho: h.ma }]); }
      h.duyet.forEach(function (d) { if (khop(d.ten + ' ' + h.ten)) kq.push([1, b(d.ten), h.ma + ', kệ đã duyệt từ ' + G.ngay(d.tu), hs.nhan('duyet'), { ho: h.ma, chon: { loai: 'duyet', id: d.ma } }]); });
      h.tep.forEach(function (t) { if (khop(t.ten + ' ' + h.ten)) kq.push([4, b(t.ten), h.ma, hs.nhan(t.o), { ho: h.ma, chon: { loai: 'tep', id: t.ma } }]); });
    });
    x.le.forEach(function (t) { if (khop(t.ten)) kq.push([2, b(t.ten), 'Chưa vào hồ sơ nào. Bấm để mở trên Drive', hs.nhan(t.o), { lenh: 'mo-drive', tep: t.ma }]); });
    x.ke.forEach(function (t) { if (khop(t.ten)) kq.push([3, b(t.ten), 'Kệ đã duyệt, từ ' + G.ngay(t.tu) + '. Bấm để lấy về máy', hs.nhan('duyet'), { lenh: 'lay', tep: t.ma }]); });
    kq.sort(function (a, c) { return a[0] - c[0]; }).slice(0, 7).forEach(function (r) { them(r[1], r[2], r[3], r[4]); });
    if (!kq.length) { var p = el('li', 'phu', 'Không thấy trong hồ sơ, file của bạn và kệ đã duyệt.'); p.setAttribute('role', 'presentation'); ds.appendChild(p); }
    them(el('b', null, 'Tìm “' + q + '” trong kho công ty'), 'Máy chủ tìm trong những tài liệu bàn của bạn được xem', null, {});
    ds.hidden = false;
    o.setAttribute('aria-expanded', 'true');
  }
  o.addEventListener('input', tim);
  o.addEventListener('keydown', function (e) {
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      if (ds.hidden) tim();
      chon(dang < 0 ? (e.key === 'ArrowDown' ? 0 : -1) : dang + (e.key === 'ArrowDown' ? 1 : -1));
    } else if (e.key === 'Enter' && o.value.trim()) {
      e.preventDefault();
      if (ds.hidden) tim();
      ds.querySelectorAll('[role="option"]')[dang >= 0 ? dang : 0].click();   // Enter bấm dòng đang chọn, chưa chọn thì dòng đầu (W-179)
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
  document.addEventListener('click', function (e) { if (!ds.hidden && !form.contains(e.target)) dong(); });
  form.addEventListener('focusout', function (e) { if (!ds.hidden && e.relatedTarget && !form.contains(e.relatedTarget)) dong(); });
})();
