/* Màn khoá M02: chưa đăng nhập thì chỉ có màn này (ui.js mo() ép về 'khoa'). Nối /api/dang-nhap thật; máy chủ đếm lần sai và bắt chờ
   (tram/khoa.py), trang không đếm gì. Sai thì xoá ô, tiêu điểm về ô. Đúng thì tải lại cùng trang. Lần đầu đặt tên và mật khẩu (M03) do
   man/dat-mat-khau.js lo phần riêng (BV.manDoi). Chữ động chỉ đặt qua textContent. */
(function () {
  'use strict';
  var BV = window.BV, goc = document.documentElement;
  var $ = function (o) { return document.querySelector('[data-o="' + o + '"]'); };
  var SAI = 'Mật khẩu không đúng. Gõ lại, bấm hình con mắt để xem chữ vừa gõ, rồi bấm Đăng nhập.';   // design-decision mục 2
  var dang = null, che = '', khoaVe = '';

  var dat = function (o, chu) { var e = $(o); if (e.textContent !== chu) e.textContent = chu; e.hidden = !chu; };
  function baoLoi(chu, o) { var e = $('khoa-loi'); e.textContent = chu; e.hidden = false; if (o) o.focus(); }

  function ve(s) {
    var t = s.tram || {}, k = t.khoa || {}, can = !!k.can;
    if (can !== dang) {
      dang = can;
      if (can) goc.dataset.khoa = ''; else delete goc.dataset.khoa;
      BV.ui.mo();
    }
    if (!can) { che = khoaVe = ''; return; }
    var doi = !!k.doi, an = !doi && (!k.co_tk || !!k.bi_khoa), cty = s.cong_khai && s.org ? String(s.org) : '';
    var tuDat = !doi && !an && !!k.tu_dat;      // B36 (W-350): bàn tự đăng ký chưa đặt mật khẩu: lần đầu vào không cần mật khẩu
    var kv = JSON.stringify([k, t.ten, t.may, cty]);
    if (kv === khoaVe) return;
    khoaVe = kv;
    document.title = 'Bàn Việc' + (cty ? ' · ' + cty : '');
    dat('khoa-cty', cty);
    $('khoa-ten').textContent = doi ? 'Đặt tên và mật khẩu của bạn' : 'Bàn Việc' + (k.ten ? ' của ' + k.ten : '');
    dat('khoa-ban', 'Bàn: ' + (t.ten || 'chưa rõ tên'));
    dat('khoa-may', t.may ? 'Máy tính: ' + t.may : '');
    dat('khoa-dan', doi ? 'Mật khẩu được cấp chỉ dùng để vào lần đầu. Viết tên của bạn và đặt một mật khẩu mới, ít nhất 8 ký tự. Từ lần sau chỉ mật khẩu mới dùng được.'
      : !k.co_tk ? 'Bàn này chưa có tài khoản. Báo người điều hành tên bàn và tên máy ở trên để được cấp mật khẩu. Máy này nhận sau khi đồng bộ, không cần mở lại.'
      : k.bi_khoa ? 'Tài khoản của bàn này đang bị khoá. Hỏi người điều hành.'
      : tuDat ? 'Bàn này tự đăng ký bằng Gmail công ty và chưa có mật khẩu. Bấm Vào, rồi viết tên của bạn và đặt mật khẩu.'
      : k.ten ? 'Gõ mật khẩu của bạn để vào. Máy này nhớ đăng nhập 30 ngày, tới khi bạn bấm Đăng xuất.' : 'Gõ mật khẩu người điều hành cấp cho bàn này.');
    $('khoa-f').hidden = an;
    var kieu = an ? 'an' : doi ? 'doi' : tuDat ? 'tu' : 'vao';
    if (kieu === che) return;
    che = kieu;                                   // đổi kiểu màn: dựng lại ô, tiêu điểm vào ô đầu
    $('khoa-loi').hidden = true;
    if (BV.manDoi) BV.manDoi.ve(doi);
    $('khoa-quen').hidden = doi || tuDat;
    $('khoa-l-mk').hidden = $('khoa-mk').parentNode.hidden = tuDat;      // bàn tự đăng ký: không có ô mật khẩu, chỉ nút Vào
    if (tuDat) $('khoa-nut').textContent = 'Vào';
    if (!an) (tuDat ? $('khoa-nut') : doi && BV.manDoi ? $('khoa-ten-o') : $('khoa-mk')).focus();
  }

  function gui() {
    var o = $('khoa-mk'), n = $('khoa-nut'), doi = che === 'doi' && BV.manDoi, tu = che === 'tu';
    $('khoa-loi').hidden = true;
    if (doi) { var x = BV.manDoi.kiem(); if (x) return baoLoi(x[0], x[1]); }
    else if (!tu && !o.value) return o.focus();
    n.disabled = true;
    BV.goi(doi ? '/api/doi-mat-khau' : '/api/dang-nhap', doi ? BV.manDoi.than() : { mat_khau: tu ? '' : o.value }).then(function (j) {
      n.disabled = false;
      if (j && j.ok) { location.reload(); return; }       // vào được: tải lại cùng trang, máy chủ đã đặt phiên
      if (!doi) o.value = '';
      var loi = j && j.loi ? String(j.loi) : doi ? 'Chưa lưu được.' : 'Chưa vào được.';
      baoLoi(loi === 'Mật khẩu không đúng.' ? SAI : loi, o);
    });
  }

  $('khoa-f').addEventListener('submit', function (e) { e.preventDefault(); gui(); });
  $('khoa-f').addEventListener('input', function () { $('khoa-loi').hidden = true; });
  /* nút con mắt: hiện chữ vừa gõ; tên truy cập giữ nguyên, trạng thái nằm ở aria-pressed */
  document.querySelector('[data-man="khoa"]').addEventListener('click', function (e) {
    var b = e.target.closest('[data-mat]');
    if (!b) return;
    var o = $(b.dataset.mat), hien = o.type === 'password';
    o.type = hien ? 'text' : 'password';
    b.setAttribute('aria-pressed', String(hien));
  });
  BV.ui.moc.push(ve);
})();
