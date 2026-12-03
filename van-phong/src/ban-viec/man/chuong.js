/* M15 bảng chuông: lời nhắc máy chủ gửi cho bàn (tram.ho_so.nhac). Mỗi dòng: tên file, loại nhắc, câu nhắc, nút Mở file trên Drive (lệnh có sẵn
   mo-drive với mã máy chủ đã kể). Tối đa 10 dòng, còn thì ghi "Còn n lời nhắc nữa". Không có lời nhắc: không chấm đỏ, bảng ghi "Không có việc
   nào cần xử lý." Mở, đóng (bấm chuông, Esc, bấm ra ngoài) ở ui.js. Chữ động chỉ qua textContent. */
(function () {
  'use strict';
  var BV = window.BV, el = BV.el;
  var $ = function (o) { return document.querySelector('[data-o="' + o + '"]'); };
  var khoa = '';

  function tenTheoMa(x, ma) {
    var t = null;
    x.ho.some(function (h) { t = (h.tep || []).find(function (f) { return f.ma === ma; }); return !!t; });
    t = t || x.le.find(function (f) { return f.ma === ma; }) || x.ke.find(function (f) { return f.ma === ma; });
    return t ? t.ten : '';
  }

  BV.man.chuong = function (s) {
    var x = BV.hs.H(), nhac = x.nhac, can = BV.canLam ? BV.canLam((s && s.tram) || {}) : 0, k = JSON.stringify([nhac, x.ho.length, x.le.length, can]);
    if (k === khoa) return;
    khoa = k;
    var so = $('so-nhac'), nut = $('chuong'), ds = BV.lai($('ds-nhac'));
    so.textContent = nhac.length ? String(nhac.length) : '';
    so.hidden = !nhac.length;
    nut.setAttribute('aria-label', nhac.length ? 'Cần bạn xem ' + nhac.length + ' việc' : 'Thông báo');
    /* không lời nhắc mà Cần bạn làm còn việc: nói đúng như vậy, không nói "không có việc" trái với chip ở Hôm nay (review UX N2) */
    if (!nhac.length) { ds.appendChild(el('p', 'phu', can ? 'Máy chủ không có lời nhắc mới. Cần bạn làm còn ' + can + ' việc ở màn Hôm nay.' : 'Không có việc nào cần xử lý.')); return; }
    nhac.slice(0, 10).forEach(function (n) {
      var d = el('div', 'tb'), loai = BV.hs.NHAC[n.loai] || '';
      d.appendChild(el('b', null, n.ten || tenTheoMa(x, n.ma) || 'Một file trên Drive'));
      if (loai) d.appendChild(el('span', null, loai));
      if (n.cau && n.cau !== loai) d.appendChild(el('span', 'cau', n.cau));
      if (n.ma) { var h = el('div', 'hang'); h.appendChild(BV.nut('Mở file trên Drive', 'mo-drive', { tep: n.ma, nhac: '1' }, ['nho', 'chinh'])); d.appendChild(h); }
      ds.appendChild(d);
    });
    if (nhac.length > 10) ds.appendChild(el('p', 'phu', 'Còn ' + (nhac.length - 10) + ' lời nhắc nữa'));
  };
})();
