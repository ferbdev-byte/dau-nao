/* M19 Việc được giao (bàn văn phòng): hàng trợ lý của máy này (tên, vai, việc đang làm, nút Xem cả việc khi dài quá hai dòng) và đường việc
   ba cột Đang chờ, Đang làm, Xong rồi (≤6 phiếu mỗi cột, từ /api/state tram.viec). Lời như trang cũ (src/js/ban-viec.js renderTram).
   Tên vai: tiêu đề VAI.md khi có dấu (tram.tac_nhan[].vai_ten, P18), không thì mã vai như hôm nay. Chữ động chỉ qua textContent. */
(function () {
  'use strict';
  var BV = window.BV, el = BV.el;
  var COT = [['cho', 'Đang chờ', 'Chưa có việc nào chờ. Thảnh thơi!'], ['lam', 'Đang làm', 'Trợ lý đang làm việc nào thì phiếu nằm ở đây.'],
    ['xong', 'Xong rồi', 'Việc xong về đây, kèm kết quả.']];
  var khoa = '', mo = {};

  var sec = el('section');
  sec.dataset.man = 'viec-giao';
  sec.setAttribute('aria-labelledby', 'bv-t-vg');
  sec.hidden = true;
  sec.innerHTML = '<div class="chao"><h1 id="bv-t-vg" tabindex="-1"></h1></div><p class="phu dan" data-o="vg-ghi"></p>' +
    '<section class="the" aria-labelledby="bv-t-vgtl"><h2 id="bv-t-vgtl"></h2><ul class="vg-tl" data-o="vg-tl"></ul></section>' +
    '<div class="vg-duong" data-o="vg-duong"></div>';
  var $ = function (o) { return sec.querySelector('[data-o="' + o + '"]'); };
  sec.querySelector('h1').textContent = 'Việc được giao';
  sec.querySelector('h2').textContent = 'Trợ lý của bàn';
  $('vg-duong').setAttribute('aria-label', 'Đường việc');
  COT.forEach(function (c) {
    var s = el('section', ['the', 'vg-cot']), ul = el('ul', 'vg-ds');
    s.dataset.cot = c[0];
    s.appendChild(el('h2'));
    ul.dataset.o = 'vg-' + c[0];
    s.appendChild(ul);
    $('vg-duong').appendChild(s);
  });
  document.querySelector('main.giua').appendChild(sec);

  /* nút Xem cả việc chỉ hiện khi chữ dài quá phần gập (đo sau khi vẽ): việc của trợ lý (hai dòng) và kết quả của một phiếu (ba dòng, B24-UX3B:
     trước đây cắt cứng 140 ký tự, người dùng không đọc được hết kết quả) */
  function doCat() {
    [].forEach.call(sec.querySelectorAll('li[data-tn]'), function (li) {
      var p = li.querySelector('[data-cat]'), b = li.querySelector('button[aria-expanded]');
      if (!p || !b) return;
      if (mo[li.dataset.tn]) { b.hidden = false; return; }
      b.hidden = !(p.scrollHeight > p.clientHeight + 1);
    });
  }
  BV.lam['vg-mo'] = function (b) {
    var li = b.closest('li[data-tn]'), m = !mo[li.dataset.tn];
    if (m) mo[li.dataset.tn] = 1; else delete mo[li.dataset.tn];
    li.querySelector('[data-cat]').classList.toggle('cat', !m);
    b.setAttribute('aria-expanded', String(m));
    b.textContent = m ? 'Thu gọn' : 'Xem cả việc';
  };

  BV.man['viec-giao'] = function (s) {
    var t = (s && s.tram) || {}, viec = t.viec || {}, ds = t.tac_nhan || [], kt0 = t.tro_ly === false, dung = !t.song && !kt0;
    var k = JSON.stringify([viec, ds, kt0, dung, Math.floor(Date.now() / 60000)]);
    if (k === khoa) return;
    khoa = k;
    var tong = COT.reduce(function (a, c) { return a + ((viec[c[0]] || {}).so || 0); }, 0);
    $('vg-ghi').textContent = tong ? '' : 'Trợ lý tự nhận và làm, bạn không phải làm gì.';
    $('vg-ghi').hidden = !!tong;
    var tl = BV.lai($('vg-tl'));
    ds.forEach(function (a) {
      var l = dung ? '' : BV.tlLam ? BV.tlLam(t, a) : '', li = el('li', dung ? 'dung' : l ? 'lam' : 'cho'), p, b;
      li.dataset.tn = a.ten;
      li.appendChild(el('b', null, a.ten));
      li.appendChild(el('small', 'phu', a.vai ? 'vai ' + (a.vai_ten || a.vai) : 'việc chung'));
      p = el('p', ['vg-viec', mo[a.ten] ? '' : 'cat'], dung ? 'Đã dừng' : l ? 'Đang làm “' + l + '”' : a.viec && !/^Nhận việc/.test(a.viec) ? a.viec : 'Đang chờ việc');
      p.dataset.cat = '';
      li.appendChild(p);
      b = BV.nut(mo[a.ten] ? 'Thu gọn' : 'Xem cả việc', 'vg-mo', null, ['nho', 'rong']);
      b.setAttribute('aria-expanded', String(!!mo[a.ten]));
      b.hidden = true;
      li.appendChild(b);
      tl.appendChild(li);
    });
    if (!ds.length) {
      var li0 = el('li', 'cho');
      li0.appendChild(el('b', null, kt0 ? 'Chưa có trợ lý' : 'Chưa có trợ lý nào'));
      li0.appendChild(el('p', null, kt0 ? 'Máy này chưa có Claude Code. Bàn Việc đang tự cài; cài xong và đăng nhập Claude thì trợ lý tự vào ca. Gửi và lấy giấy tờ vẫn dùng bình thường.'
        : 'Bàn Việc chưa mở trợ lý nào trên máy này.'));
      tl.appendChild(li0);
    }
    COT.forEach(function (c) {
      var o = viec[c[0]] || { so: 0, ds: [] }, cot = $('vg-duong').querySelector('[data-cot="' + c[0] + '"]'), ul = BV.lai($('vg-' + c[0]));
      cot.querySelector('h2').textContent = c[1] + ' (' + (o.so || 0) + ')';
      cot.classList.toggle('co', (o.so || 0) > 0);
      (o.ds || []).forEach(function (v) {
        var li = el('li', 'vg-phieu'), ten = String(v.ten || ''), kh = c[0] + '|' + ten + '|' + v.luc;
        li.appendChild(el('b', null, /^[-\s]*$/.test(ten) ? '(Việc chưa đặt tên)' : ten));   // "---" như màn chính (hom-nay.js), không lộ chữ trống
        li.appendChild(el('small', 'phu', (v.ai ? v.ai + ', ' : '') + BV.gio.truoc(v.luc)));
        if (v.ket_qua) {                                   // kết quả đủ chữ, gập ba dòng; dài hơn thì có Xem cả việc / Thu gọn
          var kq = el('p', ['vg-kq', mo[kh] ? '' : 'cat'], String(v.ket_qua)), nk = BV.nut(mo[kh] ? 'Thu gọn' : 'Xem cả việc', 'vg-mo', null, 'nho');
          kq.dataset.cat = '';
          li.dataset.tn = kh;
          nk.setAttribute('aria-expanded', String(!!mo[kh]));
          nk.hidden = true;
          li.appendChild(kq);
          li.appendChild(nk);
        }
        ul.appendChild(li);
      });
      if (!ul.childElementCount) ul.appendChild(el('li', 'rong', c[2]));
    });
    requestAnimationFrame(doCat);
  };
  window.addEventListener('hashchange', function () { if (!sec.hidden) requestAnimationFrame(doCat); });
})();
