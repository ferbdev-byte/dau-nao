/* M08 Để file ở đâu: thư mục của bạn trên máy này (khi Drive sẵn sàng), sơ đồ thư mục vẽ thành ô màu, mỗi ngăn một màu (FR-028),
   ba điều cần nhớ. Chỉ đọc trạng thái; nút duy nhất là mở thư mục của tôi (/api/lo-drive mo-thu-muc). */
(function () {
  'use strict';
  var BV = window.BV, el = BV.el;
  var khoa = '';
  var NGAN = [['lam', '1_DangLam', 'ngăn Đang làm: đang soạn, còn sửa'], ['cho', '2_ChoDuyet', 'ngăn Chờ duyệt: đã xong phần mình, chờ người duyệt xem'],
    ['xong', '3_DaXong', 'ngăn Đã xong: việc của bạn đã xong. Chưa phải đã duyệt']];   // tên thư mục thật kèm tên ngăn các màn khác dùng (review N4)

  var sec = el('section');
  sec.dataset.man = 'de-file';
  sec.setAttribute('aria-labelledby', 'bv-t-de-file');
  sec.hidden = true;
  sec.innerHTML = '<div class="chao"><h1 id="bv-t-de-file" tabindex="-1"></h1></div><p class="phu dan" data-o="df-dan"></p>' +
    '<div class="the noi-lam" data-o="noi-lam" hidden></div><section class="the so-do" data-o="so-do"></section><section class="the" data-o="ba-dieu"></section>';
  var $ = function (o) { return sec.querySelector('[data-o="' + o + '"]'); };
  sec.querySelector('h1').textContent = 'Để file ở đâu';
  $('df-dan').textContent = 'Bạn làm việc trên Google Drive của công ty. Máy chủ lấy về 15 phút một lần và chỉ đọc: nó không di chuyển, đổi tên hay xoá file của bạn.';

  var ba = $('ba-dieu'), ol = el('ol', 'ba-dieu');
  ba.appendChild(el('h2', null, 'Ba điều cần nhớ'));
  ol.appendChild(el('li', null, 'Đổi trạng thái là kéo file sang ngăn khác trên Drive. Bàn Việc tự cập nhật sau lượt lấy kế tiếp.'));
  var li = el('li');
  li.appendChild(document.createTextNode('Tên file theo mẫu '));
  li.appendChild(el('b', null, 'Loai_DoiTac_Ngay'));
  li.appendChild(document.createTextNode(', ví dụ '));
  li.appendChild(el('code', null, 'HD_KhachA_2026-11-20.docx'));
  li.appendChild(document.createTextNode('. Thêm phần ở giữa cũng được: '));
  li.appendChild(el('code', null, 'HD_KhachA_PL01_2026-11-20.docx'));
  li.appendChild(document.createTextNode('. Tên theo mẫu Loai_DoiTac_Ngay chỉ cần cho file trong Drive công ty; file gửi lên máy chủ thì không cần đặt tên.'));   // một câu như màn Gửi file (review N6)
  ol.appendChild(li);
  ol.appendChild(el('li', null, 'Chỉ file trong 02_BaoCao_DaDuyet mới là bản đã duyệt, do người duyệt tạo bản sao vào. Bàn Việc chỉ ghi ngày duyệt, không kết luận bản nào đang có hiệu lực.'));
  ba.appendChild(ol);
  var hs = el('a', ['nut', 'nho'], 'Giấy tờ của tôi');   // tên nút là tên màn (review N3)
  hs.href = '#man=ho-so';
  ba.appendChild(hs);
  document.querySelector('main.giua').appendChild(sec);

  function o(ngan, ten, chu) {
    var d = el('div', ['o-ngan', 'o-' + ngan]);
    d.dataset.nganO = ngan;
    d.appendChild(el('b', null, ten));
    d.appendChild(el('span', null, chu));
    return d;
  }
  BV.man['de-file'] = function (s) {
    var t = (s && s.tram) || {}, nl = BV.noiLam(t), theo = t.lo_drive && t.lo_drive.theo;
    var k = JSON.stringify([nl, theo, t.ten]);
    if (k === khoa) return;
    khoa = k;
    var n = BV.lai($('noi-lam'));
    n.hidden = !nl;
    if (nl) {
      var p = el('p');
      p.appendChild(el('b', null, 'Thư mục của bạn trên máy này:'));
      p.appendChild(document.createTextNode(' '));
      p.appendChild(el('span', 'duong-may', nl));
      n.appendChild(p);
      n.appendChild(el('p', null, 'Lưu và mở file làm việc ở đây. Google Drive trên máy tự đưa file lên thư mục bàn của bạn trên Drive công ty.' +
        (theo === 'ten' ? ' Bàn Việc nhận thư mục này theo tên. Nếu đây không phải thư mục công ty chia sẻ cho bạn, báo người điều hành.' : '')));
      var b = BV.nut('Mở thư mục của tôi', 'mo-thu-muc', null, ['nho', 'chinh']);
      n.appendChild(b);
    }
    var sd = BV.lai($('so-do')), cay = el('div', 'cay'), ban = el('div', 'tang');
    sd.appendChild(el('h2', null, 'Thư mục trên Drive công ty'));
    ban.appendChild(el('p', 'goc', '01_LamViec_NhanSu / ' + (t.ten || 'tên bàn của bạn')));
    NGAN.forEach(function (x) { ban.appendChild(o(x[0], x[1], x[2])); });
    cay.appendChild(ban);
    var ke = o('duyet', '02_BaoCao_DaDuyet', 'kệ đã duyệt, cả công ty cùng xem'), nhom = el('span', 'nhom-ke');
    ['HopDong', 'BaoGia', 'HoaDon', 'BaoCao', 'Khac'].forEach(function (x) { nhom.appendChild(el('code', null, x)); });
    ke.appendChild(nhom);
    cay.appendChild(ke);
    sd.appendChild(cay);
  };
  BV.lam['mo-thu-muc'] = function () { BV.post('/api/lo-drive', { lenh: 'mo-thu-muc' }); };
})();
