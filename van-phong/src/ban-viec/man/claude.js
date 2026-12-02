/* Cài và đăng nhập Claude Code (W-338, W-339; contracts/ban-viec-api-claude.md): khoá tram.claude vẽ thành màn che "Đang cài Claude Code"
   hay "Đăng nhập Claude" (chan), hoặc thanh nhắc đỏ đầu màn giữa (nhac). Lời như trang cũ (src/js/claude-ban.js CL_NUT, CL_CAU). Nút chỉ gửi
   tên lệnh Bàn Việc đã kể trong c.nut tới /api/claude. Màn khoá đang mở thì không vẽ nút, không che. Chữ động chỉ qua textContent. */
(function () {
  'use strict';
  var BV = window.BV, el = BV.el, goc = document.documentElement;
  var $ = function (o) { return document.querySelector('[data-o="' + o + '"]'); };
  var NUT = { 'thu-lai': 'Thử lại', 'dang-nhap': 'Đăng nhập Claude', 'nhan-dieu-hanh': 'Chưa có tài khoản Claude? Nhắn người điều hành' };
  var CAU = {
    cho: 'Bàn Việc đang cài Claude Code cho bạn. Cài xong sẽ tới bước Đăng nhập Claude.',
    chan: 'Công ty đã cấp cho bạn một tài khoản Claude. Đăng nhập để trợ lý làm việc cho bạn.',
    dan: 'Một cửa sổ đen của Claude sẽ mở cùng trình duyệt. Bạn đăng nhập trong trình duyệt. Nếu trình duyệt hiện một mã, chép mã đó dán vào cửa sổ đen rồi bấm Enter.'
  };
  var khoa = '';

  BV.lam.cl = function (b) {
    b.disabled = true;
    BV.post('/api/claude', { lenh: b.dataset.cl }).then(function (j) { b.disabled = false; if (j && j.cau) BV.bao(j.cau); });
  };
  function nut(chon, co, lop) {
    var h = el('div', 'hang');
    chon.filter(function (x) { return co.indexOf(x) >= 0; }).forEach(function (x) { h.appendChild(BV.nut(NUT[x], 'cl', { cl: x }, lop)); });
    return h;
  }
  function troNen(co) {         // màn cập nhật cũng che: chỉ thả khi nó không mở
    var cn = $('cap-nhat');
    co = co || (cn && !cn.hidden);
    [document.querySelector('.khung'), document.querySelector('[data-man="khoa"]')].forEach(function (e) { e.inert = co; });
  }

  BV.man.claude = function (s) {
    var c = ((s && s.tram) || {}).claude, coNut = goc.dataset.khoa === undefined;
    c = c && typeof c === 'object' ? c : null;
    var k = JSON.stringify([c, coNut]);
    if (k === khoa) return;
    khoa = k;
    var co = c && Array.isArray(c.nut) && coNut ? c.nut : [], chan = !!(c && coNut && (c.chan === 'cho-cai' || c.chan === 'dang-nhap'));
    var man = $('cl-man'), than = BV.lai($('cl-than')), nh = BV.lai($('cl-nhac')), pt = c && typeof c.phan_tram === 'number' ? Math.max(0, Math.min(100, Math.round(c.phan_tram))) : null;
    function tien(p) {
      if (!c.cau) return;
      var cau = el('p', ['cl-cau'].concat(p ? [p] : []), c.cau);
      cau.setAttribute('role', 'status');
      than.appendChild(cau);
      if (pt !== null && c.buoc === 'tai' && !p) { var g = el('progress', 'cl-tien', pt + '%'); g.max = 100; g.value = pt; than.appendChild(g); }
    }
    if (chan && c.chan === 'cho-cai') {
      $('cl-ten').textContent = 'Đang cài Claude Code';
      $('cl-vi').textContent = CAU.cho;
      tien();
      than.appendChild(nut(['nhan-dieu-hanh'], co, 'nho'));
    } else if (chan) {
      $('cl-ten').textContent = 'Đăng nhập Claude';
      $('cl-vi').textContent = CAU.chan;
      tien('loi');
      than.appendChild(nut(['dang-nhap'], co, 'chinh'));
      than.appendChild(el('p', 'phu', CAU.dan));
      than.appendChild(nut(['nhan-dieu-hanh'], co, 'nho'));
    }
    var vua = man.hidden === chan;
    man.hidden = !chan;
    if (vua) { troNen(chan); if (chan) (than.querySelector('button') || $('cl-ten')).focus(); }
    /* thanh nhắc: không che trang; lời cài dở (cau) hiện dưới khi không có màn */
    var conNhac = !!(c && c.nhac), conTin = !!(c && c.cau && !chan && c.cau !== c.nhac);
    if (conNhac) {
      var d = el('div', 'cl-do');
      d.appendChild(el('p', null, c.nhac));
      d.appendChild(nut(['thu-lai', 'dang-nhap'], co, ['nho', 'chinh']));
      d.appendChild(nut(['nhan-dieu-hanh'], co, 'nho'));
      nh.appendChild(d);
    }
    if (conTin) nh.appendChild(el('p', 'cl-tin', c.cau));
    nh.hidden = !(conNhac || conTin);
  };
})();
