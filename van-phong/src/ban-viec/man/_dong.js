/* Chuyển động tương tác của Bàn Việc (B24-UX4, lệnh anh 03/12 20:09): cùng DNA với bản đồ máy chủ (thở, loé, hạt chạy) nhưng PHẢN ỨNG theo thao tác
   của nhân viên. Kiểu ở man/_dong.css. Chỉ thêm lớp, tấm phủ và hạt; không đổi bố cục, không đổi chữ của màn.
   - Tấm phủ, hạt, thẻ bay nằm riêng trong body (aria-hidden, không nhận chuột): danh sách của màn không có thêm dòng nào, chữ đọc được ngay.
   - Mỗi chuyển động ≤ 400 ms, không chặn thao tác. Tắt hiệu ứng (menu tài khoản, nhớ trên máy này) hay Windows xin bớt chuyển động thì
     trang có data-giam: không chạy gì ở đây, chỉ còn đổi màu và thanh tiến độ. Máy yếu (bản đồ đã tự hạ bậc, hay không có 3D) thì bỏ hạt. */
(function () {
  'use strict';
  var BV = window.BV, el = BV.el, goc = document.documentElement;
  var dong = function () { return goc.dataset.giam === undefined; };
  var hat = function () {
    if (!dong() || goc.dataset.khong3d !== undefined) return false;
    var b = BV.banDo && BV.banDo.tt && BV.banDo.tt();
    return !(b && b.cap > 0);
  };
  var hien = function (e) { return !!(e && e.getClientRects().length && !e.closest('[hidden]')); };
  var phu = function (lop) {                       // tấm phủ riêng: không thuộc màn nào, bài đọc chữ của màn không thấy
    var d = el('div', lop);
    d.setAttribute('aria-hidden', 'true');
    document.body.appendChild(d);
    return d;
  };
  var go = function (e, lop) {                     // gắn lớp chạy một lần; bỏ khi chạy xong để lần sau chạy lại được
    if (!e || !dong()) return;
    e.classList.remove(lop);
    void e.offsetWidth;
    e.classList.add(lop);
    setTimeout(function () { e.classList.remove(lop); }, 450);
  };

  /* ---------- 7. bật / tắt hiệu ứng (menu tài khoản): nhớ 'tat' hay 'bat' trên máy này; chưa chọn thì theo Windows (ui.js datGiam) ---------- */
  BV.lam['hieu-ung'] = function () {
    var bat = !dong();
    try { localStorage.setItem('bv-hieu-ung', bat ? 'bat' : 'tat'); } catch (e) { /* không nhớ được thì chỉ đổi lần này */ }
    if (BV.datGiam) BV.datGiam(bat ? 'bat' : 'tat');
  };
  function nutHu() {
    var b = document.querySelector('[data-lam="hieu-ung"]'), s = document.querySelector('[data-o="hu-chu"]');
    if (!b) return;
    b.setAttribute('aria-pressed', String(dong()));
    if (s) s.textContent = dong() ? 'Đang bật. Thấy rối mắt hay máy chậm thì bấm để tắt.' : 'Đang tắt: trang đứng yên, chỉ đổi màu. Bấm để bật lại.';
  }
  new MutationObserver(nutHu).observe(goc, { attributes: true, attributeFilter: ['data-giam'] });

  /* ---------- 1. gửi giấy tờ: kéo file vào trang thì ô thả sáng viền, hạt hút về ô; thả thì mỗi file thành một thẻ bay vào chỗ Đang gửi ---------- */
  var coFile = function (e) { return !!(e.dataTransfer && [].indexOf.call(e.dataTransfer.types || [], 'Files') >= 0); };
  var keo = { x: 0, y: 0, luc: 0, hat: [], cv: null, raf: 0, het: 0 };
  function oTha() {                                // ô thả đang thấy: màn Gửi file, ô Gửi giấy tờ ở Hôm nay, rồi nút Gửi file thanh trên
    return [].filter.call(document.querySelectorAll('label.tha,.tha-nhanh,[data-o="hd-gui"]'), hien)[0] || null;
  }
  function vongHat() {
    keo.raf = 0;
    var cv = keo.cv, cx = cv.getContext('2d'), o = oTha(), con = Date.now() - keo.luc < 300 && goc.dataset.keo !== undefined;
    if (cv.width !== innerWidth || cv.height !== innerHeight) { cv.width = innerWidth; cv.height = innerHeight; }
    cx.clearRect(0, 0, cv.width, cv.height);
    if (o && con && keo.hat.length < 70) {
      for (var k = 0; k < 2; k++) keo.hat.push({ x: keo.x + (Math.random() - 0.5) * 60, y: keo.y + (Math.random() - 0.5) * 60, t: 0 });
    }
    var r = o && o.getBoundingClientRect(), tx = r ? r.left + r.width / 2 : keo.x, ty = r ? r.top + r.height / 2 : keo.y;
    cx.fillStyle = getComputedStyle(goc).getPropertyValue('--dna-cho').trim() || '#e8a33d';
    keo.hat = keo.hat.filter(function (h) {
      h.t += 0.045;
      h.x += (tx - h.x) * 0.09;
      h.y += (ty - h.y) * 0.09;
      cx.globalAlpha = Math.max(0, Math.sin(Math.min(h.t, 1) * Math.PI)) * 0.9;
      cx.fillRect(h.x - 1.5, h.y - 1.5, 3, 3);
      return h.t < 1;
    });
    if (keo.hat.length || con) keo.raf = requestAnimationFrame(vongHat);
    else { cv.parentNode.remove(); keo.cv = null; }
  }
  function boKeo() { delete goc.dataset.keo; }
  ['dragenter', 'dragover'].forEach(function (k) {
    document.addEventListener(k, function (e) {
      if (!coFile(e)) return;
      goc.dataset.keo = '';
      keo.x = e.clientX; keo.y = e.clientY; keo.luc = Date.now();
      clearTimeout(keo.het);
      keo.het = setTimeout(boKeo, 400);           // dragleave không chắc tới (kéo ra ngoài cửa sổ): thôi sáng khi hết dragover
      if (!hat()) return;
      if (!keo.cv) keo.cv = phu('dong-hat').appendChild(document.createElement('canvas'));
      if (!keo.raf) keo.raf = requestAnimationFrame(vongHat);
    }, true);
  });
  document.addEventListener('drop', function (e) {
    boKeo();
    if (!coFile(e) || !dong()) return;
    var ten = [].slice.call(e.dataTransfer.files || [], 0, 5).map(function (f) { return f.name; }), x = e.clientX, y = e.clientY;
    if (ten.length) setTimeout(function () { bay(ten, x, y); }, 60);   // chờ màn Gửi file mở (gui.js đổi màn ngay khi thả)
  }, true);
  /* chọn file bằng hộp chọn (không kéo thả): thẻ bay từ ô thả */
  document.addEventListener('change', function (e) {
    var i = e.target;
    if (!dong() || !i.matches || !i.matches('input[type="file"]') || !i.files || !i.files.length) return;
    var r = (i.closest('label') || oTha() || document.body).getBoundingClientRect(), ten = [].slice.call(i.files, 0, 5).map(function (f) { return f.name; });
    setTimeout(function () { bay(ten, r.left + r.width / 2, r.top + r.height / 2); }, 60);
  }, true);
  function bay(ten, x, y) {
    var d = document.querySelector('[data-man="gui"] [data-o="gui-tien"]');
    var r = (hien(d) ? d : oTha() || document.body).getBoundingClientRect();
    ten.forEach(function (t, i) {
      var c = phu('dong-the');
      c.appendChild(el('b', null, t));
      c.style.left = x + 'px';
      c.style.top = y + 'px';
      if (!c.animate) return c.remove();
      var a = c.animate([{ transform: 'none', opacity: 1 },          // căn giữa bằng translate của CSS (.dong-the)
        { transform: 'translate(' + (r.left + 24 - x) + 'px,' + (r.top + 12 - y) + 'px)scale(.6)', opacity: 0 }],
        { duration: 380, delay: i * 60, easing: 'cubic-bezier(.3,.7,.2,1)', fill: 'both' });
      a.onfinish = a.oncancel = function () { c.remove(); };
    });
  }
  /* thanh tiến độ: gui.js ghi "Đang gửi x/y file…"; thanh vẽ bằng CSS theo --tien của khung (chữ để nguyên cho người đọc và bài kiểm).
     File không gửi được: khung rung nhẹ một lần, chữ đỏ và lý do từng file đã có sẵn */
  function theoTien() {
    var d = document.querySelector('[data-man="gui"] [data-o="gui-tien"]');
    if (!d) return;
    new MutationObserver(function () {
      var p = d.querySelector('p'), m = p && /(\d+)\s*\/\s*(\d+)/.exec(p.textContent);
      d.classList.toggle('dang-gui', !!m);
      if (m) d.style.setProperty('--tien', String(Math.min(1, Number(m[1]) / Math.max(1, Number(m[2])))));
      else if (d.querySelector('.dong')) go(d, 'rung');
    }).observe(d, { childList: true });
  }
  /* máy chủ nhận file: dòng ở Đã gửi đổi sang "máy chủ đã nhận" thì chớp xanh và hiện dấu tích */
  function theoNhan() {
    var d = document.querySelector('[data-man="gui"] [data-o="da-gui"]'), cu = null;
    if (!d) return;
    new MutationObserver(function () {
      var moi = {};
      [].forEach.call(d.querySelectorAll('.dong'), function (r) {
        var b = r.querySelector('b'), k = b && b.textContent, nhan = r.textContent.indexOf('máy chủ đã nhận') >= 0;
        if (!k) return;
        moi[k] = nhan;
        if (nhan && cu && cu[k] === false) go(r, 'vua-nhan');
      });
      cu = moi;
    }).observe(d, { childList: true, subtree: true });
  }

  /* ---------- 2. Cần bạn làm: dòng vừa hết việc (làm xong, đã lấy về, đã sửa) loé rồi thu gọn bằng một bản sao nằm đè; danh sách thật không đợi ---------- */
  function theoCanLam() {
    var ds = document.querySelector('[data-man="hom-nay"] [data-o="ds-viec"]'), cu = null;
    if (!ds) return;
    var chup = function () {
      var r0 = ds.getBoundingClientRect(), m = {};
      [].forEach.call(ds.querySelectorAll('li.viec:not(.rong)'), function (li) {
        var b = li.querySelector('b'), r = li.getBoundingClientRect();
        if (b) m[b.textContent + '|' + li.className] = { li: li, x: r.left - r0.left, y: r.top - r0.top, w: r.width, h: r.height };
      });
      return m;
    };
    new MutationObserver(function () {
      var moi = chup(), mat = cu ? Object.keys(cu).filter(function (k) { return !moi[k]; }) : [];
      if (mat.length && mat.length <= 2 && Object.keys(moi).length && hien(ds) && dong()) {
        var r0 = ds.getBoundingClientRect();
        mat.forEach(function (k) {
          var o = cu[k], c = phu(['dong-roi', 'can-ngay']);  // can-ngay: bản sao mang đúng kiểu dòng của Cần bạn làm
          c.inert = true;
          c.appendChild(el('ul', 'ds-viec')).appendChild(o.li.cloneNode(true));
          c.style.cssText = 'left:' + (r0.left + o.x) + 'px;top:' + (r0.top + o.y) + 'px;width:' + o.w + 'px;height:' + o.h + 'px';
          setTimeout(function () { c.remove(); }, 450);
        });
      }
      cu = moi;
    }).observe(ds, { childList: true });
  }
  /* số trên cột lối đi, menu, chip: đổi số thì nảy (tăng) hay chìm (giảm) một lần */
  var dem0 = BV.dem;
  BV.dem = function (k, so) {
    var so_ = /^\d+$/.test(String(so));          // chỉ số đếm thật; dấu "!" của Máy này thì thôi
    var doi = [].filter.call(document.querySelectorAll('[data-dem="' + k + '"]'), function (e) { return so_ && /^\d+$/.test(e.textContent) && e.textContent !== String(so); });
    var cu = doi.map(function (e) { return Number(e.textContent); });
    dem0(k, so);
    doi.forEach(function (e, i) { go(e, Number(so) < cu[i] ? 'dem-giam' : 'dem-tang'); });
  };

  /* ---------- 4. trợ lý làm xong một việc: chuông rung nhẹ, thẻ Vừa xong loé ---------- */
  var xong = null;
  BV.man._dong = function (s) {
    var v = s && s.tram && s.tram.viec && s.tram.viec.xong, n = v ? Number(v.so) || 0 : null;
    if (n !== null && xong !== null && n > xong) {
      go(document.querySelector('[data-o="chuong"]'), 'rung');
      var nk = document.getElementById('bv-t-nk');
      go(nk && nk.closest('section'), 'loe');
    }
    if (n !== null) xong = n;
  };

  document.addEventListener('DOMContentLoaded', function () { nutHu(); theoTien(); theoNhan(); theoCanLam(); });
})();
