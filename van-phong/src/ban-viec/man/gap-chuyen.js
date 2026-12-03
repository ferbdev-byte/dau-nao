/* M16 Gặp chuyện thì làm gì: bốn nhóm gập, bấm câu nào mở câu đó (lời như trang cũ, src/than.html phần Hướng dẫn). Bỏ tên thư mục mã (FR-022);
   bàn đã lên Drive gọi "thư mục đồng bộ với máy chủ" (FR-043). Nút Cách dùng Bàn Việc (W-312): Hôm nay hiện lại khối ba việc; bàn kế toán mở
   Việc của bàn. Chữ động chỉ qua textContent. */
(function () {
  'use strict';
  var BV = window.BV, el = BV.el;
  var NHOM = [
    ['Gửi file lên máy chủ', [
      ['Lỡ bỏ nhầm file vào Gửi lên máy chủ', 'Chưa tới giờ gửi thì mở thư mục Gửi lên máy chủ và lấy file ra là xong, chưa có gì lên máy chủ.'],
      ['Đã gửi nhầm file lên máy chủ', 'Mở mục Gửi file lên máy chủ, phần Đã gửi gần đây, bấm Rút lại cạnh file đó. Máy chủ bỏ bản của nó và mọi bản cũ; file của bạn không mất, được cất về thư mục “_Đã rút lại” trong Gửi lên máy chủ. Nếu đã có người lấy file đó về máy họ, báo người điều hành.'],
      ['Lỡ kéo cả thư mục ảnh hay rất nhiều file', 'Lượt quá 200 file, quá 1 GB hay gần toàn ảnh thì Bàn Việc không tự gửi lúc 16:30 mà báo ở mục Gửi lên máy chủ. Mở thư mục, bỏ bớt những gì không phải giấy tờ công việc; đúng là cần gửi thì bấm Gửi ngay.'],
      ['Sửa file rồi, muốn máy chủ có bản mới', 'Bỏ file đã sửa vào Gửi lên máy chủ, giữ nguyên tên. Gửi đi thì máy chủ thay bản cũ bằng bản mới; bản cũ máy chủ vẫn giữ trong lịch sử.'],
      ['Máy tắt lúc 16:30', 'Không sao: lần mở máy sau Bàn Việc tự gửi bù những file đang chờ.'],
      ['Không biết file đã gửi đi đâu', 'Mở file “_Đã gửi lên máy chủ.txt” trong thư mục Gửi lên máy chủ: ghi từng file đã gửi và giờ gửi, mới nhất ở trên.']]],
    ['Tìm và lấy tài liệu', [
      ['Tìm tài liệu mà không ra', 'Tả khác đi: tên khách, số hợp đồng, địa chỉ, hay tả nội dung. File vừa gửi cần vài phút mới tìm được. Chắc chắn có mà vẫn không thấy thì hỏi người điều hành: có thể file thuộc mảng bạn chưa được giao.'],
      ['Tìm mà chờ lâu', 'Gõ khác tên file thì máy chủ phải đoán theo ý, có thể tới 2 phút. Không cần bấm lại.'],
      ['Lấy file về, sửa xong, muốn mọi người có bản mới', 'File lấy về nằm trong thư mục Tài liệu nhận trên máy bạn; sửa ở đó thì người khác chưa thấy. Bỏ bản đã sửa vào Gửi lên máy chủ để máy chủ có bản mới.']]],
    ['Xoá nhầm và giấy tờ riêng', [
      ['Xoá nhầm file trong thư mục làm việc', 'Máy chủ còn giữ bản cũ. Bàn Việc báo ở mục File đã xoá; bấm Lấy lại.'],
      ['Giấy tờ riêng tư (lương, căn cước, hồ sơ nhân sự)', 'Không cần cho công việc thì đừng gửi. Đã gửi thì máy chủ không đưa nội dung cho AI đọc, và chỉ người được giao đúng mảng đó cùng người điều hành thấy.']]],
    ['Tài khoản và máy', [
      ['Quên mật khẩu Bàn Việc hay bị khoá vì gõ sai', 'Báo người điều hành cấp mật khẩu tạm, rồi đặt mật khẩu mới của riêng bạn.'],
      ['Mất máy, máy hỏng hay đổi máy mới', 'Báo người điều hành ngay để khoá máy cũ. Giấy tờ đã gửi vẫn nằm trên máy chủ; máy mới cài Bàn Việc và nối lại là có.'],
      ['Máy chủ không trả lời', 'Kiểm mạng của máy. File trong Gửi lên máy chủ vẫn nằm chờ, không mất; có mạng lại là gửi.']]]];
  var sec = el('section');
  sec.dataset.man = 'gap-chuyen';
  sec.setAttribute('aria-labelledby', 'bv-t-gc');
  sec.hidden = true;
  sec.innerHTML = '<div class="chao"><h1 id="bv-t-gc" tabindex="-1"></h1></div><div class="gc-ds"></div><div class="hang"></div>';
  sec.querySelector('h1').textContent = 'Trợ giúp';   // tên mục ở cột lối đi (review N3)
  var xoaNham = null;
  NHOM.forEach(function (n) {
    var d = el('details', ['the', 'nhom']), s = el('summary');
    s.appendChild(el('b', null, n[0]));
    s.appendChild(document.createTextNode(' '));
    s.appendChild(el('small', 'phu', n[1].length + ' câu'));
    d.appendChild(s);
    n[1].forEach(function (c) {
      var x = el('details', 'cau'), cs = el('summary', null, c[0]);
      x.appendChild(cs);
      x.appendChild(el('p', null, c[1]));
      d.appendChild(x);
      if (c[0] === 'Xoá nhầm file trong thư mục làm việc') xoaNham = cs;
    });
    sec.querySelector('.gc-ds').appendChild(d);
  });
  sec.querySelector('.hang').appendChild(BV.nut('Cách dùng Bàn Việc', 'hd-ban'));
  document.querySelector('main.giua').appendChild(sec);

  BV.lam['hd-ban'] = function () {
    var t = (BV.ui.s && BV.ui.s.tram) || {};
    if (((t.khoa && t.khoa.quyen) || []).indexOf('ke-toan') >= 0) { location.hash = 'man=so-sach'; return; }
    try { localStorage.removeItem('bls-tram-hd'); } catch (e) { /* không xoá được thì chỉ hiện lần này */ }
    var b = document.querySelector('[data-o="ba-viec"]');
    if (b) b.hidden = false;
    location.hash = 'man=hom-nay';
  };
  BV.man['gap-chuyen'] = function (s) {
    var c = BV.noiLam((s && s.tram) || {}) ? 'Xoá nhầm file trong thư mục đồng bộ với máy chủ' : 'Xoá nhầm file trong thư mục làm việc';
    if (xoaNham.textContent !== c) xoaNham.textContent = c;
  };
})();
