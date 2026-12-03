/* Màn con của Bàn Việc (B24-UX3B): khuôn màn Host đã duyệt (B38-3) cho mọi màn mở từ bản đồ. Kiểu ở man/_man-con.css.
   1. Đầu mỗi màn con có nút "← Hôm nay" (liên kết #man=hom-nay, như Esc; tên nút là tên màn, review N3) đứng trước tên màn.
   2. Mở một màn: một tấm mờ bay từ nút vừa bấm (nút bản đồ, mục menu) tới vùng màn rồi tan, như khung phủ phóng ra của Host. Tấm nằm riêng,
      không đụng nội dung màn: chỗ bấm không xê dịch, chữ đọc được ngay. Xin bớt chuyển động hay máy yếu (data-giam, data-khong3d): không bay. */
(function () {
  'use strict';
  var BV = window.BV, goc = document.documentElement;
  var KHONG = { 'hom-nay': 1, khoa: 1, 'tro-ly': 1 };
  var MUI = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M19 12H5M11 6l-6 6 6 6"/></svg>';

  var LEN = '<svg class="i" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 16V4M7 9l5-5 5 5M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3"/></svg>';

  function gan() {
    [].forEach.call(document.querySelectorAll('label.tha'), function (o) {   // ô thả file (Gửi file, Sổ sách): hình tải lên trên chữ
      if (!o.querySelector('svg')) o.insertAdjacentHTML('afterbegin', LEN);
    });
    [].forEach.call(document.querySelectorAll('section[data-man]'), function (sec) {
      if (KHONG[sec.dataset.man] || sec.querySelector('.ve-ban-do')) return;
      [].forEach.call(sec.querySelectorAll('.chao,.dau-ho'), function (dau) {
        var a = BV.el('a', 've-ban-do');
        a.href = '#man=hom-nay';
        a.innerHTML = MUI;
        a.appendChild(document.createTextNode('Hôm nay'));
        dau.insertBefore(a, dau.firstChild);
      });
    });
  }

  var bam = null;                                  // nút vừa bấm để mở màn: chỗ tấm bắt đầu bay
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href^="#man="],[data-den]');
    bam = a ? { r: a.getBoundingClientRect(), luc: Date.now() } : bam;
  }, true);
  window.addEventListener('hashchange', function () {
    gan();
    var m = /^#man=([a-z-]+)$/.exec(location.hash), giua = document.querySelector('main.giua');
    var nut = bam && Date.now() - bam.luc < 800 ? bam.r : null;
    bam = null;
    if (!m || KHONG[m[1]] || !giua || !nut || goc.dataset.giam !== undefined || goc.dataset.khong3d !== undefined) return;
    var den = giua.getBoundingClientRect();
    if (!den.width || !den.height || !document.body.animate) return;
    var tam = BV.el('div', 'man-con-bay');
    tam.setAttribute('aria-hidden', 'true');
    tam.style.cssText = 'left:' + den.left + 'px;top:' + den.top + 'px;width:' + den.width + 'px;height:' + den.height + 'px';
    document.body.appendChild(tam);
    var tu = 'translate(' + (nut.left - den.left) + 'px,' + (nut.top - den.top) + 'px) scale(' + Math.max(nut.width / den.width, .02) + ',' + Math.max(nut.height / den.height, .02) + ')';
    var d = tam.animate([{ transform: tu, opacity: .9 }, { transform: 'none', opacity: .55, offset: .7 }, { transform: 'none', opacity: 0 }],
      { duration: 450, easing: 'cubic-bezier(.2,.7,.2,1)' });
    d.onfinish = d.oncancel = function () { tam.remove(); };
  });
  document.addEventListener('DOMContentLoaded', gan);
})();
