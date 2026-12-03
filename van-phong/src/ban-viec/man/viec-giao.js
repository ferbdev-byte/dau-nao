/* M19 Việc được giao (bàn văn phòng): hàng trợ lý của máy này (tên, vai, việc đang làm, nút Xem cả việc khi dài quá hai dòng), rồi hai khung
   (B24-UX3B, review UX C1): bên trái đường việc Xong rồi, Đang làm, Đang chờ (≤6 phiếu mỗi nhóm, từ /api/state tram.viec), bấm một phiếu là
   bên phải hiện việc đó: trạng thái bằng lời thường, ba bước, kết quả đủ chữ, file kết quả nhắc tới và nút mở thư mục làm việc.
   Tên trợ lý theo vai trò ("Trợ lý 1", review N5), không lộ mã máy (claude-1). Tên vai: tiêu đề VAI.md khi có dấu (tram.tac_nhan[].vai_ten, P18),
   không có thì không in mã vai. Chữ động chỉ qua textContent. Nút Mở việc ở Hôm nay mở thẳng việc đó (bắt cú bấm, không sửa hom-nay.js). */
(function () {
  'use strict';
  var BV = window.BV, el = BV.el;
  /* nhóm theo phác thảo đã chốt (ux-phac-thao-2-viec): một thẻ danh sách, việc vừa xong lên đầu */
  var COT = [['xong', 'Vừa xong', 'Việc xong về đây, kèm kết quả.'], ['lam', 'Trợ lý đang làm', 'Trợ lý đang làm việc nào thì phiếu nằm ở đây.'],
    ['cho', 'Đang chờ tới lượt', 'Chưa có việc nào chờ. Thảnh thơi!']];
  var BUOC = ['Đã giao', 'Trợ lý làm', 'Xong'], SO_BUOC = { cho: 0, lam: 1, xong: 2 };
  var LOI = {
    cho: 'Việc đang chờ tới lượt. Trợ lý làm xong việc trước thì tự nhận việc này, bạn không cần bấm gì.',
    khong: 'Máy này chưa có trợ lý nên việc nằm chờ. Có trợ lý là việc tự chạy, bạn không cần bấm gì.',
    dung: 'Trợ lý trên máy này đang dừng nên việc chưa chạy. Thoát Bàn Việc rồi mở lại bằng lối tắt trên Desktop: trợ lý vào ca lại ngay.',
    lam: 'Trợ lý đang làm việc này. Xong sẽ báo ở đây, bạn không cần bấm gì.',
    xong: 'Trợ lý đã làm xong. Đọc kết quả bên dưới.'
  };
  // shortcut: tên file đoán từ lời kết quả, tên có dấu cách chỉ bắt được phần cuối; khi phiếu Xong có danh sách file riêng thì đọc danh sách đó
  var TEP = /[^\s"“”'(),:;]+\.(?:docx?|xlsx?|pptx?|pdf|txt|csv|jpe?g|png)\b/gi;
  var KQ_TOI_DA = 200;   // /api/state chỉ gửi 200 chữ đầu của kết quả (Bàn Việc cắt trước khi gửi)
  var LUC = { cho: ['giao ', 'vừa giao'], lam: ['nhận ', 'vừa nhận'], xong: ['xong ', 'vừa xong'] };
  var khoa = '', khoaCt = '', mo = {}, chon = null;   // chon: [nhóm, tên, lúc] của việc đang xem

  var sec = el('section');
  sec.dataset.man = 'viec-giao';
  sec.setAttribute('aria-labelledby', 'bv-t-vg');
  sec.hidden = true;
  sec.innerHTML = '<div class="chao"><h1 id="bv-t-vg" tabindex="-1"></h1></div><p class="phu dan" data-o="vg-ghi"></p>' +
    '<div class="vg-hai"><div class="the vg-duong" data-o="vg-duong" role="group"></div><section class="the vg-ct" data-o="vg-ct"></section></div>' +
    '<section class="the" aria-labelledby="bv-t-vgtl"><h2 id="bv-t-vgtl"></h2><ul class="vg-tl" data-o="vg-tl"></ul></section>';
  var $ = function (o) { return sec.querySelector('[data-o="' + o + '"]'); };
  sec.querySelector('h1').textContent = 'Việc được giao';
  sec.querySelector('h2').textContent = 'Trợ lý của bàn';
  $('vg-duong').setAttribute('aria-label', 'Đường việc');
  $('vg-ct').setAttribute('aria-label', 'Việc đang xem');
  COT.forEach(function (c) {
    var s = el('section', 'vg-cot'), ul = el('ul', 'vg-ds');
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
  /* giờ theo nhóm: "giao 5 phút trước", "nhận…", "xong…": việc chờ không đọc như đã xong */
  var lucChu = function (c, luc) { var x = BV.gio.truoc(luc); return x === 'vừa xong' ? LUC[c][1] : LUC[c][0] + x; };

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
    var n = $('vg-duong').querySelector('.vg-chon[aria-current]');
    if (n) n.focus({ preventScroll: true });
    var ct = $('vg-ct');
    if (ct.getBoundingClientRect().top > innerHeight - 80) ct.scrollIntoView({ block: 'start', behavior: 'smooth' });   // màn hẹp: chi tiết nằm dưới danh sách
  }
  BV.lam['vg-chon'] = function (b) { chonPhieu(b.closest('li')); };
  $('vg-duong').addEventListener('click', function (e) {
    var li = e.target.closest('li.vg-phieu');
    if (li && !e.target.closest('button')) chonPhieu(li);
  });
  /* màn khác (Hôm nay, chuông) mở thẳng một việc: nhóm cho, lam hay xong, tên việc như /api/state, lúc (không bắt buộc) */
  BV.moViec = function (cot, ten, luc) {
    var ds = ((((BV.ui.s || {}).tram || {}).viec || {})[cot] || {}).ds || [];
    var v = ds.filter(function (x) { return String(x.ten || '') === String(ten) && (luc == null || x.luc === luc); })[0];
    chon = v ? [cot, String(v.ten || ''), v.luc] : null;
    khoa = '';
    location.hash = '#man=viec-giao';
    BV.man['viec-giao'](BV.ui.s);
  };

  /* nút Mở việc trên một dòng việc ở Hôm nay (hom-nay.js, dòng li.viec-giao có tên việc trong <b>): mở đúng việc đó, không chỉ danh sách
     (review C1). Bắt ở pha capture, trước khi hash đổi; tên "(Việc chưa đặt tên)" khớp việc tên rỗng hay toàn gạch. Dòng phụ "đang chờ" thì tìm ở
     nhóm chờ trước, kẻo hai việc trùng tên ở hai nhóm mở nhầm. */
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href="#man=viec-giao"]'), li = a && a.closest('li.viec-giao'), b = li && li.querySelector('b');
    if (!b) return;
    var v = ((BV.ui.s || {}).tram || {}).viec || {}, ten = b.textContent, phu = (li.querySelector('.phu') || {}).textContent || '';
    (/đang chờ/.test(phu) ? ['cho', 'lam', 'xong'] : ['lam', 'cho', 'xong']).some(function (c) {
      var x = ((v[c] || {}).ds || []).filter(function (y) { return tenViec(y) === ten; })[0];
      if (x) { chon = [c, String(x.ten || ''), x.luc]; khoa = ''; BV.man['viec-giao'](BV.ui.s); }   // vẽ ngay, không chờ lượt hỏi máy chủ kế tiếp
      return !!x;
    });
  }, true);

  /* khung bên phải: một việc */
  function veCt(t, v, c, dung, khong) {
    var k = JSON.stringify([v, c, dung, khong, BV.noiLam(t), (t.tac_nhan || []).map(function (a) { return a.ten; }), Math.floor(Date.now() / 60000)]);
    if (k === khoaCt) return;   // khung chỉ dựng lại khi việc đang xem đổi: không xoá chữ người đang bôi, không đọc lại cả khung
    khoaCt = k;
    var ct = BV.lai($('vg-ct'));
    if (!v) { ct.appendChild(el('p', 'phu', 'Bấm một việc bên trái để xem việc đó.')); return; }
    ct.appendChild(el('h2', 'vg-ten', tenViec(v)));
    ct.appendChild(el('p', 'phu', 'Người điều hành giao · ' + (v.ai ? BV.tenTl(t, v.ai) + ' làm · ' : '') + lucChu(c, v.luc)));
    var ol = el('ol', 'vg-buoc');
    ol.setAttribute('aria-label', 'Các bước của việc');
    BUOC.forEach(function (b, i) {
      var xong = c === 'xong', li = el('li', i < SO_BUOC[c] || xong ? 'qua' : i === SO_BUOC[c] ? 'dang' : '', b);
      if (i === SO_BUOC[c]) li.setAttribute('aria-current', 'step');
      ol.appendChild(li);
    });
    ct.appendChild(ol);
    ct.appendChild(el('p', 'vg-loi', LOI[c !== 'xong' && khong ? 'khong' : c !== 'xong' && dung ? 'dung' : c]));
    var kq = String(v.ket_qua || ''), cut = kq.length >= KQ_TOI_DA;
    var o = el('section', 'vg-o');
    o.appendChild(el('h3', null, 'Kết quả'));
    o.appendChild(el('p', ['vg-kq-du', kq ? '' : 'phu'], kq ? kq + (cut ? '…' : '') : c === 'xong' ? 'Trợ lý không ghi kết quả cho việc này.' : 'Chưa có kết quả. Việc xong thì kết quả hiện ở đây.'));
    if (cut) o.appendChild(el('p', 'phu', 'Bàn Việc chỉ hiện đoạn đầu của kết quả.'));
    ct.appendChild(o);
    var tep = (kq.match(TEP) || []).filter(function (x, i, a) { return a.indexOf(x) === i; }).slice(0, 4);
    if (tep.length) {
      var f = el('section', ['vg-o', 'vg-tep']);
      f.appendChild(el('h3', null, 'Kết quả có nhắc tới file'));
      tep.forEach(function (p) {
        var phan = p.split(/[\\/]/).filter(Boolean), ten = phan.pop(), d = el('p');
        d.appendChild(el('b', null, ten));
        if (phan.length) d.appendChild(el('span', 'phu', ' trong ' + phan.join(' / ')));
        f.appendChild(d);
      });
      ct.appendChild(f);
    }
    // nút gọi /api/mo {noi:'lam'} như mục Máy này; bàn đã lên Drive thì thư mục đó là thư mục đồng bộ, gọi đúng tên (FR-043)
    if (tep.length || c === 'xong') ct.appendChild(el('div', 'hang')).appendChild(BV.nut(BV.noiLam(t) ? 'Mở thư mục đồng bộ với máy chủ' : 'Mở thư mục làm việc', 'may-mo', null, 'chinh'));
  }

  BV.man['viec-giao'] = function (s) {
    var t = (s && s.tram) || {}, viec = t.viec || {}, ds = t.tac_nhan || [], kt0 = t.tro_ly === false, dung = !t.song && !kt0;
    var k = JSON.stringify([viec, ds, kt0, dung, chon, Math.floor(Date.now() / 60000)]);
    if (k === khoa) return;
    khoa = k;
    var fo = document.activeElement, fl = fo && sec.contains(fo) && fo.closest('li.vg-phieu'), fk = fl ? [fl.dataset.cot, fl.dataset.ten, fl.dataset.luc] : null;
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
    var dau = null, dang = null, theoTen = null;   // việc đầu tiên (mặc định khi chưa chọn), việc đang chọn, việc cùng tên ở nhóm khác
    fl = null;
    COT.forEach(function (c) {
      var o = viec[c[0]] || { so: 0, ds: [] }, cot = $('vg-duong').querySelector('[data-cot="' + c[0] + '"]'), ul = BV.lai($('vg-' + c[0]));
      cot.querySelector('h2').textContent = c[1] + ' · ' + (o.so || 0);
      cot.classList.toggle('co', (o.so || 0) > 0);
      (o.ds || []).forEach(function (v) {
        var li = el('li', 'vg-phieu'), nut = BV.nut(null, 'vg-chon', null, 'vg-chon');
        li.dataset.cot = c[0];
        li.dataset.ten = String(v.ten || '');
        li.dataset.luc = String(v.luc);
        nut.appendChild(el('b', null, tenViec(v)));
        nut.appendChild(el('small', 'phu', (v.ai ? BV.tenTl(t, v.ai) + ', ' : '') + lucChu(c[0], v.luc)));
        li.appendChild(nut);
        if (v.ket_qua) li.appendChild(el('p', ['vg-kq', 'cat'], String(v.ket_qua)));
        if (!dau) dau = [v, c[0], li];
        if (cung(v, c[0])) dang = [v, c[0], li];
        if (!dang && !theoTen && chon && chon[1] === String(v.ten || '')) theoTen = [v, c[0], li];   // việc đổi nhóm (trợ lý nhận, làm xong): đi theo nó
        if (fk && fk[0] === c[0] && fk[1] === li.dataset.ten && fk[2] === li.dataset.luc) fl = nut;
        ul.appendChild(li);
      });
      if (!ul.childElementCount) ul.appendChild(el('li', 'rong', c[2]));
    });
    var x = dang || theoTen || dau;
    if (x && !dang && theoTen) chon = [x[1], String(x[0].ten || ''), x[0].luc];
    if (x) { x[2].querySelector('.vg-chon').setAttribute('aria-current', 'true'); x[2].classList.add('dang'); }
    if (fl) fl.focus({ preventScroll: true });   // lượt vẽ lại không làm rơi tiêu điểm khỏi phiếu đang đứng
    veCt(t, x && x[0], x && x[1], dung, kt0 || !ds.length);
    requestAnimationFrame(doCat);
  };
  window.addEventListener('hashchange', function () { if (!sec.hidden) requestAnimationFrame(doCat); });
})();
