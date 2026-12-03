/* M19 Việc được giao (bàn văn phòng): hàng trợ lý của máy này (tên, vai, việc đang làm, nút Xem cả việc khi dài quá hai dòng), rồi hai khung
   (B24-UX3B, review UX C1): bên trái đường việc Xong rồi, Đang làm, Đang chờ (≤6 phiếu mỗi nhóm, từ /api/state tram.viec), bấm một phiếu là
   bên phải hiện việc đó: trạng thái bằng lời thường, ba bước, kết quả đủ chữ, file kết quả nhắc tới và nút mở thư mục làm việc.
   Tên trợ lý theo vai trò ("Trợ lý 1", review N5), không lộ mã máy (claude-1). Tên vai: tiêu đề VAI.md khi có dấu (tram.tac_nhan[].vai_ten, P18),
   không có thì không in mã vai. Chữ động chỉ qua textContent. Màn khác mở thẳng một việc bằng BV.moViec(nhóm, tên). */
(function () {
  'use strict';
  var BV = window.BV, el = BV.el;
  var COT = [['xong', 'Xong rồi', 'Việc xong về đây, kèm kết quả.'], ['lam', 'Đang làm', 'Trợ lý đang làm việc nào thì phiếu nằm ở đây.'],
    ['cho', 'Đang chờ', 'Chưa có việc nào chờ. Thảnh thơi!']];
  var BUOC = ['Đã giao', 'Trợ lý làm', 'Xong'], SO_BUOC = { cho: 0, lam: 1, xong: 2 };
  var LOI = {
    cho: 'Việc đang chờ tới lượt. Trợ lý làm xong việc trước thì tự nhận việc này, bạn không cần bấm gì.',
    lam: 'Trợ lý đang làm việc này. Xong sẽ báo ở đây, bạn không cần bấm gì.',
    xong: 'Trợ lý đã làm xong. Đọc kết quả bên dưới.'
  };
  var TEP = /[^\s"“”'(),:;]+\.(?:docx?|xlsx?|pptx?|pdf|txt|csv|jpe?g|png)\b/gi;   // tên file trong lời kết quả (Hop-dong\Thue-bai-ghi-chu.docx)
  var khoa = '', mo = {}, chon = null;   // chon: [nhóm, tên, lúc] của việc đang xem

  var sec = el('section');
  sec.dataset.man = 'viec-giao';
  sec.setAttribute('aria-labelledby', 'bv-t-vg');
  sec.hidden = true;
  sec.innerHTML = '<div class="chao"><h1 id="bv-t-vg" tabindex="-1"></h1></div><p class="phu dan" data-o="vg-ghi"></p>' +
    '<section class="the" aria-labelledby="bv-t-vgtl"><h2 id="bv-t-vgtl"></h2><ul class="vg-tl" data-o="vg-tl"></ul></section>' +
    '<div class="vg-hai"><div class="vg-duong" data-o="vg-duong"></div><section class="the vg-ct" data-o="vg-ct" aria-live="polite"></section></div>';
  var $ = function (o) { return sec.querySelector('[data-o="' + o + '"]'); };
  sec.querySelector('h1').textContent = 'Việc được giao';
  sec.querySelector('h2').textContent = 'Trợ lý của bàn';
  $('vg-duong').setAttribute('aria-label', 'Đường việc');
  $('vg-ct').setAttribute('aria-label', 'Việc đang xem');
  COT.forEach(function (c) {
    var s = el('section', ['the', 'vg-cot']), ul = el('ul', 'vg-ds');
    s.dataset.cot = c[0];
    s.appendChild(el('h2'));
    ul.dataset.o = 'vg-' + c[0];
    s.appendChild(ul);
    $('vg-duong').appendChild(s);
  });
  document.querySelector('main.giua').appendChild(sec);

  /* tên trợ lý cho người đọc: "Trợ lý của bàn" khi bàn chỉ có một, không thì "Trợ lý <số thứ tự>"; dùng chung cho màn khác (BV.tenTl) */
  BV.tenTl = function (t, ten) {
    var ds = (t && t.tac_nhan) || [], i = ds.map(function (a) { return a.ten; }).indexOf(ten), m = /(\d+)$/.exec(String(ten || ''));
    if (ds.length <= 1 && (i === 0 || !ten)) return 'Trợ lý của bàn';
    return 'Trợ lý ' + (i >= 0 ? i + 1 : m ? m[1] : '');
  };
  var tenViec = function (v) { var s = String(v.ten || '').trim(); return /^[-\s]*$/.test(s) ? '(Việc chưa đặt tên)' : s; };   // "---" như màn chính
  var cung = function (v, c) { return chon && chon[0] === c && chon[1] === String(v.ten || '') && chon[2] === v.luc; };

  /* nút Xem cả việc của hàng trợ lý chỉ hiện khi chữ việc dài quá hai dòng (đo sau khi vẽ) */
  function doCat() {
    [].forEach.call($('vg-tl').querySelectorAll('li[data-tn]'), function (li) {
      var p = li.querySelector('.vg-viec'), b = li.querySelector('button[aria-expanded]');
      if (!p || !b) return;
      if (mo[li.dataset.tn]) { b.hidden = false; return; }
      b.hidden = !(p.scrollHeight > p.clientHeight + 1);
    });
  }
  BV.lam['vg-mo'] = function (b) {
    var li = b.closest('li[data-tn]'), m = !mo[li.dataset.tn];
    if (m) mo[li.dataset.tn] = 1; else delete mo[li.dataset.tn];
    li.querySelector('.vg-viec').classList.toggle('cat', !m);
    b.setAttribute('aria-expanded', String(m));
    b.textContent = m ? 'Thu gọn' : 'Xem cả việc';
  };
  /* chọn một phiếu: bấm nút tên việc hay bất cứ đâu trên phiếu */
  function chonPhieu(li) {
    chon = [li.dataset.cot, li.dataset.ten, Number(li.dataset.luc)];
    khoa = '';
    BV.man['viec-giao'](BV.ui.s);
    var ct = $('vg-ct');
    if (ct.getBoundingClientRect().top > innerHeight - 80) ct.scrollIntoView({ block: 'start', behavior: 'smooth' });   // màn hẹp: chi tiết nằm dưới danh sách
  }
  BV.lam['vg-chon'] = function (b) { chonPhieu(b.closest('li')); };
  $('vg-duong').addEventListener('click', function (e) {
    var li = e.target.closest('li.vg-phieu');
    if (li && !e.target.closest('button')) chonPhieu(li);
  });
  /* màn khác (Hôm nay, thông báo) mở thẳng một việc: nhóm cho, lam hay xong và đúng tên việc */
  BV.moViec = function (cot, ten) {
    var ds = ((((BV.ui.s || {}).tram || {}).viec || {})[cot] || {}).ds || [], v = ds.filter(function (x) { return String(x.ten || '') === String(ten); })[0];
    chon = v ? [cot, String(v.ten || ''), v.luc] : null;
    khoa = '';
    location.hash = '#man=viec-giao';
    BV.man['viec-giao'](BV.ui.s);
  };

  /* nút Mở việc trên một dòng việc ở Hôm nay (hom-nay.js, dòng li.viec-giao có tên việc trong <b>): mở đúng việc đó, không chỉ danh sách
     (review C1). Bắt ở pha capture, trước khi hash đổi; tên "(Việc chưa đặt tên)" khớp việc tên rỗng hay toàn gạch. */
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href="#man=viec-giao"]'), li = a && a.closest('li.viec-giao'), b = li && li.querySelector('b');
    if (!b) return;
    var v = ((BV.ui.s || {}).tram || {}).viec || {}, ten = b.textContent;
    ['lam', 'cho', 'xong'].some(function (c) {
      var x = ((v[c] || {}).ds || []).filter(function (y) { return tenViec(y) === ten; })[0];
      if (x) { chon = [c, String(x.ten || ''), x.luc]; khoa = ''; BV.man['viec-giao'](BV.ui.s); }   // vẽ ngay, không chờ lượt hỏi máy chủ kế tiếp
      return !!x;
    });
  }, true);

  /* khung bên phải: một việc */
  function veCt(t, v, c, dung) {
    var ct = BV.lai($('vg-ct'));
    if (!v) { ct.appendChild(el('p', 'phu', 'Bấm một việc bên trái để xem việc đó.')); return; }
    ct.appendChild(el('h2', 'vg-ten', tenViec(v)));
    ct.appendChild(el('p', 'phu', 'Người điều hành giao · ' + (v.ai ? BV.tenTl(t, v.ai) + ' làm · ' : '') + BV.gio.truoc(v.luc)));
    var ol = el('ol', 'vg-buoc');
    ol.setAttribute('aria-label', 'Các bước của việc');
    BUOC.forEach(function (b, i) {
      var xong = c === 'xong', li = el('li', i < SO_BUOC[c] || xong ? 'qua' : i === SO_BUOC[c] ? 'dang' : '', b);
      if (i === SO_BUOC[c]) li.setAttribute('aria-current', 'step');
      ol.appendChild(li);
    });
    ct.appendChild(ol);
    ct.appendChild(el('p', 'vg-loi', dung && c !== 'xong' ? 'Trợ lý trên máy này đang dừng nên việc chưa chạy. Mở mục Máy này để bật lại trợ lý.' : LOI[c]));
    if (dung && c !== 'xong') ct.appendChild(el('div', 'hang')).appendChild(BV.nut('Máy này', null, null, 'nho')).addEventListener('click', function () { location.hash = '#man=may-nay'; });
    var kq = String(v.ket_qua || '');
    var o = el('section', 'vg-o');
    o.appendChild(el('h3', null, 'Kết quả'));
    o.appendChild(el('p', ['vg-kq-du', kq ? '' : 'phu'], kq || (c === 'xong' ? 'Trợ lý không ghi kết quả cho việc này.' : 'Chưa có kết quả. Việc xong thì kết quả hiện ở đây.')));
    ct.appendChild(o);
    var tep = (kq.match(TEP) || []).filter(function (x, i, a) { return a.indexOf(x) === i; }).slice(0, 4);
    tep.forEach(function (p) {
      var phan = p.split(/[\\/]/), ten = phan.pop(), f = el('section', ['vg-o', 'vg-tep']);
      f.appendChild(el('b', null, ten));
      f.appendChild(el('p', 'phu', phan.length ? 'Trong thư mục ' + phan.join(' / ') + ' của thư mục làm việc' : 'Trong thư mục làm việc của bạn'));
      ct.appendChild(f);
    });
    if (tep.length) ct.appendChild(el('div', 'hang')).appendChild(BV.nut('Mở thư mục làm việc', 'may-mo', null, 'chinh'));
  }

  BV.man['viec-giao'] = function (s) {
    var t = (s && s.tram) || {}, viec = t.viec || {}, ds = t.tac_nhan || [], kt0 = t.tro_ly === false, dung = !t.song && !kt0;
    var k = JSON.stringify([viec, ds, kt0, dung, chon, Math.floor(Date.now() / 60000)]);
    if (k === khoa) return;
    khoa = k;
    var tong = COT.reduce(function (a, c) { return a + ((viec[c[0]] || {}).so || 0); }, 0);
    $('vg-ghi').textContent = tong ? '' : 'Trợ lý tự nhận và làm, bạn không phải làm gì.';
    $('vg-ghi').hidden = !!tong;
    var tl = BV.lai($('vg-tl'));
    ds.forEach(function (a) {
      var l = dung ? '' : BV.tlLam ? BV.tlLam(t, a) : '', li = el('li', dung ? 'dung' : l ? 'lam' : 'cho'), p, b;
      li.dataset.tn = a.ten;
      li.appendChild(el('b', null, BV.tenTl(t, a.ten)));
      li.appendChild(el('small', 'phu', a.vai_ten ? 'vai ' + a.vai_ten : a.vai ? 'làm theo vai riêng' : 'việc chung'));
      p = el('p', ['vg-viec', mo[a.ten] ? '' : 'cat'], dung ? 'Đã dừng' : l ? 'Đang làm “' + l + '”' : a.viec && !/^Nhận việc/.test(a.viec) ? a.viec : 'Đang chờ việc');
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
    var dau = null, dang = null;   // việc đầu tiên (mặc định khi chưa chọn) và việc đang chọn
    COT.forEach(function (c) {
      var o = viec[c[0]] || { so: 0, ds: [] }, cot = $('vg-duong').querySelector('[data-cot="' + c[0] + '"]'), ul = BV.lai($('vg-' + c[0]));
      cot.querySelector('h2').textContent = c[1] + ' (' + (o.so || 0) + ')';
      cot.classList.toggle('co', (o.so || 0) > 0);
      (o.ds || []).forEach(function (v) {
        var li = el('li', 'vg-phieu'), nut = BV.nut(null, 'vg-chon', null, 'vg-chon');
        li.dataset.cot = c[0];
        li.dataset.ten = String(v.ten || '');
        li.dataset.luc = String(v.luc);
        nut.appendChild(el('b', null, tenViec(v)));
        nut.appendChild(el('small', 'phu', (v.ai ? BV.tenTl(t, v.ai) + ', ' : '') + BV.gio.truoc(v.luc)));
        li.appendChild(nut);
        if (v.ket_qua) li.appendChild(el('p', ['vg-kq', 'cat'], String(v.ket_qua)));
        if (!dau) dau = [v, c[0], li];
        if (cung(v, c[0])) dang = [v, c[0], li];
        ul.appendChild(li);
      });
      if (!ul.childElementCount) ul.appendChild(el('li', 'rong', c[2]));
    });
    var x = dang || dau;
    if (x) { x[2].querySelector('.vg-chon').setAttribute('aria-current', 'true'); x[2].classList.add('dang'); }
    veCt(t, x && x[0], x && x[1], dung);
    requestAnimationFrame(doCat);
  };
  window.addEventListener('hashchange', function () { if (!sec.hidden) requestAnimationFrame(doCat); });
})();
