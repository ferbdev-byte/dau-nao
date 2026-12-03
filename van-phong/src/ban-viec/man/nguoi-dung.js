/* Bảng tên người dùng (M01, W-024, W-029 đến W-035): bấm tên mở bảng Máy này, Đăng xuất, Thoát Bàn Việc (mỗi mục một dòng
   giải thích, FR-025), rồi danh sách màn ít dùng (B24-DNA lượt 3: menu tài khoản thay thanh bên; màn chính ẩn ở đây, có trên bản đồ và Ctrl K). Đóng bằng Esc (tiêu điểm về nút tên), bấm ra ngoài, hay bấm một mục. W-192 (đổi nền) đã gỡ: DNA chỉ một nền.
   Đăng xuất và Thoát dùng việc của Máy này (may-nay.js). */
(function () {
  'use strict';
  var BV = window.BV;
  var $ = function (o) { return document.querySelector('[data-o="' + o + '"]'); };
  var nut = $('nut-nguoi'), bang = $('bang-nguoi');

  function moBang(m) {
    bang.classList.toggle('mo', m);
    nut.setAttribute('aria-expanded', String(m));
  }
  nut.addEventListener('click', function () {
    var m = !bang.classList.contains('mo');
    moBang(m);
    if (m) bang.querySelector('.muc button').focus();      // mở bảng thì tiêu điểm vào mục đầu (phím mũi tên đi qua danh sách màn, ui.js)
  });
  bang.addEventListener('click', function (e) { if (e.target.closest('.muc button,a[href]')) moBang(false); });
  window.addEventListener('hashchange', function () { moBang(false); });
  bang.addEventListener('keydown', function (e) {           // mũi tên, Home, End đi qua mục thấy được (màn chính ẩn bằng CSS, mục không quyền hidden)
    var k = { ArrowDown: 1, ArrowUp: -1, Home: 'dau', End: 'cuoi' }[e.key];
    if (!k) return;
    var ds = [].filter.call(bang.querySelectorAll('button,a[href]'), function (a) { return a.getClientRects().length > 0; }), i = ds.indexOf(e.target);
    if (i < 0) return;
    e.preventDefault();
    ds[k === 'dau' ? 0 : k === 'cuoi' ? ds.length - 1 : Math.min(ds.length - 1, Math.max(0, i + k))].focus();
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && bang.classList.contains('mo')) { moBang(false); nut.focus(); }
  });
  document.addEventListener('click', function (e) {
    if (bang.classList.contains('mo') && e.target.closest('.noi-o') !== nut.parentNode) moBang(false);
  });

  BV.lam['nd-may'] = function () { location.hash = 'man=may-nay'; };
})();
