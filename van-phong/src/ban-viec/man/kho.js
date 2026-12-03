/* M09 Tìm trong kho công ty: cùng đường xin tài liệu của giao diện cũ (/api/xin, /api/tra, /api/mo). Máy chủ tìm theo quyền của bàn, trả
   về một file, một danh sách để chọn, hay lời từ chối. File lấy về nằm trong thư mục Tài liệu nhận; trang không hiện tên thư mục kỹ thuật. */
(function () {
  'use strict';
  var BV = window.BV, el = BV.el, G = BV.gio;
  var kho = { ma: '', het: 0, lop: '', loi: '', ds: [], vua: '' }, hen = 0, khoa = '';

  var sec = el('section');
  sec.dataset.man = 'kho';
  sec.setAttribute('aria-labelledby', 'bv-t-kho');
  sec.hidden = true;
  sec.innerHTML = '<div class="chao"><h1 id="bv-t-kho" tabindex="-1"></h1></div><p class="phu dan" data-o="kho-dan"></p>' +
    '<form class="tim-kho" data-o="kho-f" autocomplete="off"><input class="o-nhap" maxlength="300"><button class="nut chinh" type="submit"></button></form>' +
    '<p class="kho-tt" data-o="kho-tt" role="status"></p><div class="hang" data-o="kho-mo" hidden></div><div data-o="kho-ds"></div>' +
    '<section class="the" data-o="kho-nhan"></section>';
  var $ = function (o) { return sec.querySelector('[data-o="' + o + '"]'); };
  var form = $('kho-f'), o = form.querySelector('input'), nut = form.querySelector('button');
  sec.querySelector('h1').textContent = 'Tài liệu đã duyệt';   // tên mục ở cột lối đi (review N3)
  $('kho-dan').textContent = 'Máy chủ tìm trong những tài liệu bàn của bạn được xem. Gõ tên khách, số hợp đồng, tên file, hoặc dán link Google Drive.';
  o.placeholder = 'Ví dụ: hợp đồng khách A tháng 11';
  o.setAttribute('aria-label', 'Tài liệu cần tìm trong kho công ty');
  nut.textContent = 'Tìm';
  document.querySelector('main.giua').appendChild(sec);

  function veTt() {
    var tt = $('kho-tt');
    tt.textContent = kho.loi;
    tt.dataset.loai = kho.lop;
    nut.disabled = !!kho.ma;
    var m = BV.lai($('kho-mo'));
    m.hidden = !(kho.vua && !kho.ds.length);
    if (!m.hidden) m.appendChild(BV.nut('Mở file', 'mo-tep', { ten: kho.vua }, 'nho'));
    var d = BV.lai($('kho-ds'));
    kho.ds.forEach(function (x) {
      var r = el('div', 'dong'), nd = el('span', 'nd'), b = BV.nut('Lấy', 'kho-chon', { id: Number(x.id) }, ['nho', 'chinh']);
      nd.appendChild(el('b', null, x.ten));
      nd.appendChild(el('small', null, (x.loai ? x.loai + ', ' : '') + (x.thu_muc || '') + (x.ngay ? ', ' + x.ngay : '') + (x.kb ? ', ' + Number(x.kb) + ' KB' : '') +
        (x.quyen === 'duyet' ? ', cần người điều hành duyệt' : '')));
      b.disabled = !!kho.ma;
      b.setAttribute('aria-describedby', 'bv-kho-' + Number(x.id));
      nd.id = 'bv-kho-' + Number(x.id);
      r.appendChild(nd);
      r.appendChild(b);
      d.appendChild(r);
    });
  }
  function xin(than) {
    kho.ds = []; kho.vua = ''; kho.lop = ''; kho.ma = 'dang';
    kho.loi = 'Đã gửi về máy chủ, đang chờ trả lời. Thường mất 10 đến 30 giây; gõ khác tên file thì máy chủ phải đoán theo ý, có thể tới 2 phút.';
    veTt();
    clearTimeout(hen);
    /* gọi thẳng (không qua BV.post): lời lỗi của phiếu xin hiện ở dòng trạng thái của màn */
    fetch('/api/xin', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Tram': '1' }, body: JSON.stringify(than) })
      .then(function (r) { return r.json(); }, function () { return { loi: 'Không gọi được Bàn Việc trên máy này. Thử lại sau vài giây.' }; })
      .then(function (j) {
        if (!j || j.loi || !j.ma) { kho.ma = ''; kho.lop = 'loi'; kho.loi = (j && j.loi) || 'Không gửi được phiếu xin.'; return veTt(); }
        kho.ma = j.ma;
        kho.het = Date.now() + BV.ui.nhip.khoHet;
        hen = setTimeout(xem, BV.ui.nhip.kho);
      });
  }
  function xem() {
    if (!kho.ma || kho.ma === 'dang') return;
    var ma = kho.ma;
    fetch('/api/tra?ma=' + encodeURIComponent(ma), { cache: 'no-store' }).then(function (r) { return r.json(); }).catch(function () { return {}; }).then(function (j) {
      if (kho.ma !== ma) return;
      j = j || {};
      if (!j.tt) {
        if (Date.now() >= kho.het) {
          kho.ma = ''; kho.lop = 'loi';
          kho.loi = 'Máy chủ chưa trả lời. Phiếu vẫn nằm trong hộp thư và sẽ được trả lời khi máy này nối lại với máy chủ.';
          return veTt();
        }
        hen = setTimeout(xem, BV.ui.nhip.kho);
        return;
      }
      kho.ma = '';
      kho.ds = [];
      if (j.tt === 'da-giao') { kho.vua = String(j.file || '').split('/').pop(); kho.lop = 'tot'; kho.loi = 'Đã lấy về: ' + kho.vua; BV.ui.tai(); }
      else if (j.tt === 'chon') {
        kho.ds = (j.ds || []).filter(function (x) { return x && typeof x === 'object'; });
        kho.loi = j.loi || 'Có ' + kho.ds.length + ' tài liệu khớp. Bấm Lấy ở tài liệu bạn cần.';
      } else { kho.lop = j.tt === 'cho-duyet' ? '' : 'loi'; kho.loi = j.loi || 'Máy chủ chưa trả lời được.'; }
      veTt();
    });
  }
  form.addEventListener('submit', function (e) {
    e.preventDefault();
    var q = o.value.trim();
    if (q.length < 2) { kho.ma = ''; kho.ds = []; kho.vua = ''; kho.lop = ''; kho.loi = 'Viết tên khách, số hợp đồng hoặc tên file cần lấy.'; veTt(); o.focus(); return; }
    xin({ hoi: q });
  });
  BV.lam['kho-chon'] = function (b) { xin({ chon: Number(b.dataset.id) }); };
  BV.lam['mo-tep'] = function (b) { BV.post('/api/mo', b.dataset.ten ? { ten: b.dataset.ten } : {}); };
  /* ô tìm ở đầu trang: mở màn Kho và tìm ngay chữ đã gõ */
  BV.kho = {
    tim: function (q) {
      location.hash = 'man=kho';
      o.value = q;
      if (q.trim().length >= 2) xin({ hoi: q.trim() }); else o.focus();
    }
  };

  BV.man.kho = function (s) {
    var t = (s && s.tram) || {}, nhan = t.nhan || [], k = JSON.stringify([nhan, t.so_nhan]);
    if (k === khoa) return;
    khoa = k;
    var c = BV.lai($('kho-nhan'));
    c.appendChild(el('h2', null, 'Đã lấy về (' + (t.so_nhan || nhan.length) + ')'));
    if (!nhan.length) c.appendChild(el('p', 'phu', 'Chưa lấy file nào về máy này.'));
    nhan.forEach(function (x) {
      var r = el('div', 'dong'), nd = el('span', 'nd'), b = BV.nut('Mở', 'mo-tep', { ten: x.ten }, 'nho');
      nd.appendChild(el('b', null, x.ten));
      nd.appendChild(el('small', null, (x.muc ? 'Thư mục' : Number(x.kb) + ' KB') + ', ' + G.ngay(x.luc) + ' ' + G.gioPhut(x.luc)));
      b.setAttribute('aria-label', 'Mở ' + x.ten);
      r.appendChild(nd);
      r.appendChild(b);
      c.appendChild(r);
    });
    var hg = el('div', 'hang');
    hg.appendChild(BV.nut('Mở thư mục Tài liệu nhận', 'mo-tep', { ten: '' }, 'nho'));
    c.appendChild(hg);
  };
})();
