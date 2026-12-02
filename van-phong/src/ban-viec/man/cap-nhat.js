/* Màn cập nhật và hộp "Vừa lên bản" M04. Có bản mới (tram.ban_moi): phủ trang một nút Cập nhật, kể cả lúc đang ở màn khoá, không đòi
   đăng nhập (/api/cap-nhat không cần phiên). Bấm một lần: Bàn Việc tự thay bản mới rồi chạy lại; trang hỏi /api/ping, bản mới lên thì mở lại
   trang đầu. Vừa lên bản: hộp nhỏ trong thanh bên, không phủ trang, không lấy tiêu điểm; Đã hiểu báo Bàn Việc nhớ (/api/da-hieu).
   Lời và luồng như trang cũ (src/js/ban-viec.js cnXem, cnBam). Chữ động chỉ đặt qua textContent. */
(function () {
  'use strict';
  var BV = window.BV;
  var $ = function (o) { return document.querySelector('[data-o="' + o + '"]'); };
  var dang = false, khoaCn = '', khoaVl = '', daHieu = 0;

  function danhSach(ul, ds) {
    ul.textContent = '';
    ds.forEach(function (x) { var li = document.createElement('li'); li.textContent = String(x); ul.appendChild(li); });
    ul.hidden = !ds.length;
  }
  function troNen(co) {           // màn cập nhật đang phủ: phần còn lại của trang không bấm, không nhận tiêu điểm
    [document.querySelector('.khung'), document.querySelector('[data-man="khoa"]')].forEach(function (e) { e.inert = co; });
  }

  function veCn(t) {
    var co = dang || !!t.ban_moi, o = $('cap-nhat');
    if (!dang) {
      var ds = Array.isArray(t.ban_moi_gi) ? t.ban_moi_gi : [], k = JSON.stringify([co, ds]);
      if (k !== khoaCn) {
        khoaCn = k;
        $('cn-ten').textContent = 'Có bản Bàn Việc mới';
        $('cn-dan').textContent = 'Bấm Cập nhật để dùng tiếp. Mất chừng nửa phút; không phải tải hay cài gì, và việc đang làm không mất.' + (ds.length ? ' Bản mới có:' : '');
        danhSach($('cn-gi'), ds);
      }
    }
    if (o.hidden !== co) return;
    o.hidden = !co;
    troNen(co);
    if (co) $('cn-nut').focus();
  }

  function veVl(t) {
    var ban = Number(t.phien_ban) || 0, td = t.thay_doi || {}, cu = daHieu >= ban ? daHieu : Number(t.ban_da_xem) || ban;
    var vua = Object.keys(td).map(Number).filter(function (b) { return b > cu && b <= ban; }).sort(function (a, b) { return b - a; })
      .reduce(function (a, b) { return a.concat(Array.isArray(td[b]) ? td[b] : []); }, []).slice(0, 10);   // mọi thứ mới từ bản người này thấy lần trước
    var co = !t.ban_moi && !(t.khoa && t.khoa.can) && ban > 0 && vua.length > 0, h = $('vua-len'), k = JSON.stringify([co, ban, vua]);
    if (k === khoaVl) return;
    khoaVl = k;
    h.hidden = !co;
    if (!co) return;
    $('vl-ten').textContent = 'Bàn Việc vừa lên bản ' + ban;
    danhSach($('vl-gi'), vua);
  }

  $('vl-nut').addEventListener('click', function () {
    var h = $('vua-len'), coTieuDiem = h.contains(document.activeElement);
    daHieu = Number((BV.ui.s && BV.ui.s.tram || {}).phien_ban) || 0;
    h.hidden = true;
    khoaVl = '';
    if (coTieuDiem) { var a = document.querySelector('aside.ben nav a[aria-current]'); if (a) a.focus(); }   // hộp mất: tiêu điểm không rơi về đầu trang
    BV.goi('/api/da-hieu', {});
  });

  $('cn-nut').addEventListener('click', function () {
    if (dang) return;
    var n = $('cn-nut'), loi = $('cn-loi'), cu = (BV.ui.s && BV.ui.s.tram || {}).phien_ban;
    n.disabled = true;
    loi.hidden = true;
    BV.goi('/api/cap-nhat', {}).then(function (j) {
      n.disabled = false;
      if (!j || j.loi) {
        loi.textContent = j && j.loi ? String(j.loi) : 'Không gọi được Bàn Việc trên máy này. Thử lại sau vài giây.';
        loi.hidden = false;
        return;
      }
      dang = true;
      n.hidden = true;
      $('cn-gi').hidden = true;
      $('cn-ten').textContent = 'Đang cập nhật Bàn Việc';
      $('cn-dan').textContent = 'Chờ chừng nửa phút. Trang này tự mở lại khi bản mới chạy lên.';
      $('cn-ten').setAttribute('tabindex', '-1');
      $('cn-ten').focus();
      var tat = false, t0 = Date.now();
      function hoi() {
        fetch('/api/ping', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(null, function () { return null; }).then(function (p) {
          if (!p) tat = true;                 // bản cũ đã thoát
          if (p && (tat || p.phien_ban !== cu) && Date.now() - t0 > 3000) { location.replace('/'); return; }
          if (Date.now() - t0 > 150000) {
            $('cn-ten').textContent = 'Chưa thấy Bàn Việc chạy lại';
            $('cn-dan').textContent = 'Bấm đúp lối tắt Bàn Việc trên Desktop để mở lại. Bản mới đã được thay xong.';
            return;
          }
          setTimeout(hoi, 1500);
        });
      }
      setTimeout(hoi, 2000);
    });
  });

  BV.ui.moc.push(function (s) { var t = s.tram || {}; veCn(t); veVl(t); });
})();
