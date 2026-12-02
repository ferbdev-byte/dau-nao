/* Đặt tên và mật khẩu lần đầu M03: cùng biểu mẫu với màn khoá (man/khoa.js gọi BV.manDoi). Mật khẩu được cấp chỉ vào được một lần; máy chủ
   kiểm lại mọi điều (/api/doi-mat-khau), trang chỉ kiểm trước cho người dùng đỡ gửi uổng. Con mắt ở cả hai ô mật khẩu (design-decision mục 8). */
(function () {
  'use strict';
  var BV = window.BV;
  var $ = function (o) { return document.querySelector('[data-o="' + o + '"]'); };

  BV.manDoi = {
    ve: function (doi) {
      ['khoa-l-ten', 'khoa-ten-o', 'khoa-l-mk2', 'khoa-o-mk2'].forEach(function (o) { $(o).hidden = !doi; });
      var mk = $('khoa-mk');
      $('khoa-l-mk').textContent = doi ? 'Mật khẩu mới' : 'Mật khẩu';
      mk.placeholder = doi ? 'Mật khẩu mới, ít nhất 8 ký tự' : 'Mật khẩu';
      mk.autocomplete = doi ? 'new-password' : 'current-password';
      $('khoa-nut').textContent = doi ? 'Lưu và vào' : 'Đăng nhập';
      [].forEach.call(document.querySelectorAll('[data-man="khoa"] [data-mat]'), function (b) {   // đổi kiểu màn: chữ ẩn lại
        b.setAttribute('aria-pressed', 'false');
        $(b.dataset.mat).type = 'password';
      });
    },
    kiem: function () {                    // [lời, ô cần sửa] hay null
      var ten = $('khoa-ten-o'), mk = $('khoa-mk'), mk2 = $('khoa-mk2');
      if (ten.value.trim().length < 2) return ['Viết tên của bạn.', ten];
      if (mk.value.length < 8) return ['Mật khẩu mới cần ít nhất 8 ký tự.', mk];
      if (mk.value !== mk2.value) return ['Hai lần gõ mật khẩu mới chưa giống nhau.', mk2];
      return null;
    },
    than: function () { return { ten: $('khoa-ten-o').value, mat_khau: $('khoa-mk').value }; }
  };
})();
