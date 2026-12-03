/* Cài và đăng nhập Claude Code (W-338, W-339; contracts/ban-viec-api-claude.md): khoá tram.claude vẽ thành màn che "Đang cài Claude Code"
   hay "Đăng nhập Claude" (chan), hoặc thanh nhắc đỏ đầu màn giữa (nhac). Lời như trang cũ (src/js/claude-ban.js CL_NUT, CL_CAU). Nút chỉ gửi
   tên lệnh Bàn Việc đã kể trong c.nut tới /api/claude. Màn khoá đang mở thì không vẽ nút, không che. Chữ động chỉ qua textContent.
   Bàn trong luồng Drive (tram.lo_drive): màn che có nút "Chuẩn bị máy làm việc"; bấm thì màn thu thành thanh có nút "Quay lại" để người dùng
   làm thẻ Chuẩn bị máy M05 ở Hôm nay trong lúc chờ (như trang trên main, src/ban-moi/ui.js veClaude); hết chặn thì bỏ trạng thái cất. */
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
  var LD = { chua: 1, dang: 1, 'chua-thay': 1, 'san-sang': 1 };      // tt của lo_drive mà thẻ Chuẩn bị máy nhận (man/chuan-bi.js TT)
  var khoa = '', cat = false;

  BV.lam.cl = function (b) {
    b.disabled = true;
    BV.post('/api/claude', { lenh: b.dataset.cl }).then(function (j) { b.disabled = false; if (j && j.cau) BV.bao(j.cau); });
  };
  function nut(chon, co, lop) {
    var h = el('div', 'hang');
    chon.filter(function (x) { return co.indexOf(x) >= 0; }).forEach(function (x) { h.appendChild(BV.nut(NUT[x], 'cl', { cl: x }, lop)); });
    return h;
  }
  function doiCat(co) {
    cat = co;
    khoa = '';
    BV.man.claude(BV.ui.s);
  }
  BV.lam['cl-the'] = function () { doiCat(true); location.hash = 'man=hom-nay'; };
  BV.lam['cl-ve'] = function () { doiCat(false); };
  function troNen(co) {         // màn cập nhật cũng che: chỉ thả khi nó không mở
    var cn = $('cap-nhat');
    co = co || (cn && !cn.hidden);
    [document.querySelector('.khung'), document.querySelector('[data-man="khoa"]')].forEach(function (e) { e.inert = co; });
  }

  BV.man.claude = function (s) {
    var c = ((s && s.tram) || {}).claude, coNut = goc.dataset.khoa === undefined;
    c = c && typeof c === 'object' ? c : null;
    var ld = ((s && s.tram) || {}).lo_drive, the = coNut && !!ld && typeof ld === 'object' && !!LD[ld.tt];
    var k = JSON.stringify([c, coNut, the, cat]);
    if (k === khoa) return;
    khoa = k;
    var co = c && Array.isArray(c.nut) && coNut ? c.nut : [], chan = !!(c && coNut && (c.chan === 'cho-cai' || c.chan === 'dang-nhap'));
    if (!chan) cat = false;
    var che = chan && !cat;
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
    if (chan && the) than.lastChild.appendChild(BV.nut('Chuẩn bị máy làm việc', 'cl-the', null, 'nho'));
    var vua = man.hidden === che;
    man.hidden = !che;
    if (vua) { troNen(che); if (che) (than.querySelector('button') || $('cl-ten')).focus(); }
    /* thanh nhắc: không che trang; lời cài dở (cau) hiện dưới khi không có màn */
    var conNhac = !!(c && c.nhac), conTin = !!(c && c.cau && !chan && c.cau !== c.nhac);
    if (chan && cat) {              // màn đã cất: thanh giữ lời đang cài (hay lời của màn) và nút che lại
      var tin = el('div', 'cl-tin');
      tin.appendChild(el('p', null, c.chan === 'cho-cai' ? c.cau || CAU.cho : CAU.chan));
      if (c.chan === 'cho-cai' && pt !== null && c.buoc === 'tai') { var g = el('progress', 'cl-tien', pt + '%'); g.max = 100; g.value = pt; tin.appendChild(g); }
      var h = el('div', 'hang');
      h.appendChild(BV.nut('Quay lại', 'cl-ve', null, 'nho'));
      tin.appendChild(h);
      nh.appendChild(tin);
      conTin = true;
    }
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
