/* Hộp hỏi M22: BV.hop({tieu, loi}) → Promise đúng (Có) / sai (Không, Esc). Dùng <dialog> showModal: nền trơ, tiêu điểm giữ trong hộp,
   đóng thì tiêu điểm về chỗ cũ. Không dùng hộp của trình duyệt. */
(function () {
  'use strict';
  var BV = window.BV = window.BV || {};
  var dang = null;

  BV.hop = function (o) {
    var d = document.querySelector('dialog[data-o="hop"]');
    if (dang) dang(false);
    return new Promise(function (xong) {
      var truoc = document.activeElement, nut = [].slice.call(d.querySelectorAll('button'));
      d.querySelector('h2').textContent = (o && o.tieu) || '';
      var p = d.querySelector('p');
      p.textContent = (o && o.loi) || '';
      p.hidden = !p.textContent;
      function phim(e) {
        if (e.key === 'Enter' && nut.indexOf(document.activeElement) >= 0) { e.preventDefault(); return dong(document.activeElement.value === 'co'); }
        if (e.key !== 'Tab') return;
        var i = nut.indexOf(document.activeElement), j = i < 0 ? 0 : (i + (e.shiftKey ? -1 : 1) + nut.length) % nut.length;
        e.preventDefault();
        nut[j].focus();
      }
      function bam(e) { var b = e.target.closest('button'); if (b) dong(b.value === 'co'); }
      function huy(e) { e.preventDefault(); dong(false); }
      function dong(v) {
        if (dang !== dong) return;
        dang = null;
        d.removeEventListener('keydown', phim);
        d.removeEventListener('click', bam);
        d.removeEventListener('cancel', huy);
        if (d.open) d.close();
        if (truoc && truoc.focus) truoc.focus();
        xong(v);
      }
      dang = dong;
      d.addEventListener('keydown', phim);
      d.addEventListener('click', bam);
      d.addEventListener('cancel', huy);
      if (d.showModal) d.showModal(); else d.setAttribute('open', '');
      nut[1].focus();
    });
  };
})();
