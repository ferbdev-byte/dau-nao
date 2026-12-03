/* M13 Máy này: máy có ổn không (dòng đầu, từng việc cần xem kèm cách xử lý, ba ô Máy chủ, Trợ lý, Chờ gửi), thư mục đồng bộ, Gửi lên máy
   chủ (mục gập Cách dùng), trợ lý trên máy này, Google Drive của tôi (bàn được bật), nhật ký và góp ý, Có gì mới, Đăng xuất, Thoát.
   Lời và luồng như trang cũ (src/js/ban-viec.js mayChuTt, veMayTt, veDrive, veVanDe), bỏ chữ kỹ thuật (FR-022). Bàn đã lên Drive gọi
   "thư mục đồng bộ với máy chủ", không gọi "thư mục làm việc" (FR-043); đường dẫn và nút mở thư mục đó nằm trong mục thu gọn (FR-045);
   lời khuyên của vấn đề bo-thang và mục Cách dùng chỉ về thư mục của bàn trên Google Drive (FR-044, YT-4). Chỉ gửi lệnh có sẵn:
   /api/mo {noi:'lam'}, /api/chon-chung, /api/drive, /api/gop-y, /api/dang-xuat, /api/dung. Chữ động chỉ qua textContent. */
(function () {
  'use strict';
  var BV = window.BV, el = BV.el, G = BV.gio;
  var sec = el('section');
  sec.dataset.man = 'may-nay';
  sec.setAttribute('aria-labelledby', 'bv-t-may');
  sec.hidden = true;
  sec.innerHTML = '<div class="chao"><h1 id="bv-t-may" tabindex="-1"></h1></div>' +
    '<section class="the may-tinh" aria-label="Tình trạng máy này"><p class="may-dau" data-o="may-dau"></p><ul class="may-viec" data-o="may-viec"></ul>' +
    '<details class="gap" data-o="chung-tay" hidden><summary></summary><p class="phu"></p><form class="hang" novalidate><input class="o o-nhap" type="text" maxlength="400" spellcheck="false">' +
    '<button class="nut" type="submit"></button></form></details></section>' +
    '<ul class="may-so" data-o="may-so"></ul>' +
    '<div class="hai-cot"><div>' +
    '<section class="the" data-o="may-thu-muc" aria-labelledby="bv-t-tm"><h2 id="bv-t-tm"></h2><p data-o="ba-thu-muc"></p><div data-o="tm-noi"></div></section>' +
    '<section class="the" data-o="may-gui" aria-labelledby="bv-t-mg" hidden><h2 id="bv-t-mg"></h2><p class="phu" data-o="mg-tt"></p><p data-o="mg-lk"></p>' +
    '<details class="gap" data-o="may-cach"><summary></summary><ul class="cach"></ul></details></section>' +
    '<section class="the" data-o="may-dr" aria-labelledby="bv-t-dr" hidden></section>' +
    '</div><section class="the" data-o="may-tl" aria-labelledby="bv-t-mtl"><h2 id="bv-t-mtl"></h2><ul class="tn" data-o="tn-ds"></ul><div data-o="tn-cach"></div></section></div>' +
    '<section class="the" data-o="may-phu"><div class="hang" role="group" data-o="phu-nut"></div><div data-o="may-log" id="bv-may-log" hidden></div>' +
    '<div data-o="may-gy" id="bv-may-gy" hidden></div></section>' +
    '<details class="the gap" data-o="may-moi"><summary></summary><div data-o="moi-ds"></div></details>' +
    '<div class="hang may-chan" data-o="may-chan"></div>';
  var $ = function (o) { return sec.querySelector('[data-o="' + o + '"]'); };
  var hai = function (n) { return (n < 10 ? '0' : '') + n; };
  sec.querySelector('h1').textContent = 'Máy này';
  $('may-so').setAttribute('aria-label', 'Tóm tắt');
  var ct = $('chung-tay');
  ct.querySelector('summary').textContent = 'Chỉ chỗ thư mục Chung trên máy này';
  ct.querySelector('p').textContent = 'Bàn Việc chưa tìm thấy thư mục Chung của công ty trên máy này, nên chưa có việc của bàn, mẫu sổ và bản cập nhật. ' +
    'Nhờ người điều hành chỉ chỗ thư mục Chung, rồi dán đường dẫn vào đây.';
  ct.querySelector('input').placeholder = 'Dán đường dẫn thư mục Chung trên máy này (người điều hành chỉ chỗ nếu cần)';
  ct.querySelector('input').setAttribute('aria-label', 'Đường dẫn thư mục Chung trên máy này');
  ct.querySelector('button').textContent = 'Dùng thư mục này';
  $('may-gui').querySelector('h2').textContent = 'Gửi lên máy chủ';
  $('may-cach').querySelector('summary').textContent = 'Cách dùng';
  $('may-tl').querySelector('h2').textContent = 'Trợ lý trên máy này';
  var lk = el('a', null, 'Mở mục Gửi file lên máy chủ');
  lk.href = '#man=gui';
  $('mg-lk').appendChild(lk);
  /* phần phụ: Nhật ký, Góp ý mở tại chỗ (mỗi lúc một phần); Hướng dẫn là màn Gặp chuyện thì làm gì */
  $('may-phu').setAttribute('aria-label', 'Nhật ký, góp ý và hướng dẫn');
  $('phu-nut').setAttribute('aria-label', 'Phần phụ');
  [['log', 'Nhật ký', 'bv-may-log'], ['gy', 'Góp ý', 'bv-may-gy']].forEach(function (x) {
    var b = BV.nut(x[1], 'may-phu', { phu: x[0] }, 'nho');
    b.setAttribute('aria-expanded', 'false');
    b.setAttribute('aria-controls', x[2]);
    $('phu-nut').appendChild(b);
  });
  $('phu-nut').appendChild(BV.nut('Hướng dẫn', 'may-hd', null, 'nho'));
  $('may-log').innerHTML = '<h3></h3><ol class="log"></ol>';
  $('may-log').querySelector('h3').textContent = 'Vừa xảy ra trên máy này';
  $('may-gy').innerHTML = '<h3></h3><form class="gy" data-o="gy-f" novalidate><label for="bv-gy-loai"></label><select class="o" id="bv-gy-loai"></select>' +
    '<label for="bv-gy-nd"></label><textarea class="o" id="bv-gy-nd" rows="3" maxlength="800"></textarea><div class="hang"><button class="nut chinh" type="submit"></button></div></form>' +
    '<ul class="gy-ds" data-o="gy-ds"></ul>';
  var gy = $('may-gy');
  gy.querySelector('h3').textContent = 'Góp ý cho người điều hành';
  gy.querySelector('[for="bv-gy-loai"]').textContent = 'Góp ý về việc gì';
  gy.querySelector('[for="bv-gy-nd"]').textContent = 'Nội dung góp ý';
  gy.querySelector('textarea').placeholder = 'Bàn Việc chỗ nào chưa ổn, máy xếp sai giấy tờ nào, bạn muốn có thêm gì. Người điều hành đọc và trả lời ngay tại đây.';
  gy.querySelector('button').textContent = 'Gửi góp ý';
  [BV.nut('Cách dùng Bàn Việc', 'hd-ban'), BV.nut('Đăng xuất', 'may-dang-xuat'), BV.nut('Thoát Bàn Việc', 'may-thoat', null, 'nguy')].forEach(function (b) { $('may-chan').appendChild(b); });
  document.querySelector('main.giua').appendChild(sec);
  var khoa = '';

  /* ---------- việc của nút ---------- */
  BV.lam['may-mo'] = function () { BV.post('/api/mo', { noi: 'lam' }); };
  BV.lam['may-dang-xuat'] = function () { BV.post('/api/dang-xuat', {}); };     // Bàn Việc khoá lại: lần hỏi trạng thái kế tiếp tải lại trang về màn khoá
  BV.lam['may-thoat'] = function () {
    BV.hop({ tieu: 'Thoát Bàn Việc?', loi: 'Máy này sẽ thôi giữ tạm file, thôi lấy Google Drive và trợ lý thôi nhận việc, cho tới khi mở lại Bàn Việc. ' +
      'File đã lưu vẫn an toàn và vẫn đồng bộ về máy chủ như thường.' }).then(function (co) {
      if (co) BV.goi('/api/dung', {}).then(function (j) { if (j && !j.loi) BV.bao('Bàn Việc đã thoát. Mở lại Bàn Việc khi cần, như lúc bật máy.'); else BV.bao((j && j.loi) || 'Không gọi được Bàn Việc trên máy này. Thử lại sau vài giây.', true); });
    });
  };
  BV.lam['may-hd'] = function () { location.hash = 'man=gap-chuyen'; };
  BV.lam['may-phu'] = function (b) {
    var mo = b.getAttribute('aria-expanded') !== 'true';
    [].forEach.call($('phu-nut').querySelectorAll('[data-phu]'), function (x) {
      var m = mo && x === b;
      x.setAttribute('aria-expanded', String(m));
      $('may-' + x.dataset.phu).hidden = !m;
    });
  };
  BV.lam['may-cach-bat'] = function () { $('tn-cach').querySelector('p').hidden = false; };
  ct.querySelector('form').addEventListener('submit', function (e) {
    e.preventDefault();
    var o = ct.querySelector('input');
    if (!o.value.trim()) return;
    BV.post('/api/chon-chung', { duong: o.value.trim() }).then(function (j) { if (j) { o.value = ''; BV.bao('Đã ghi chỗ thư mục Chung.'); } });
  });
  gy.querySelector('form').addEventListener('submit', function (e) {
    e.preventDefault();
    var nd = gy.querySelector('textarea'), b = gy.querySelector('button');
    b.disabled = true;
    BV.post('/api/gop-y', { loai: gy.querySelector('select').value, noi_dung: nd.value }).then(function (j) {
      b.disabled = false;
      if (j) { nd.value = ''; BV.bao('Đã gửi. Người điều hành sẽ thấy trên trang điều hành sau vài chục giây.'); }
    });
  });
  /* Google Drive của tôi: nối, lấy về, chọn người chia sẻ, chọn theo link, ngắt (lời như trang cũ) */
  var DR_BAO = { noi: 'Trình duyệt sẽ mở trang đăng nhập Google.', keo: 'Đang lấy Drive về.', ngat: 'Đã ngắt Google Drive.' };
  function goiDr(than, bao, b) {
    if (b) b.disabled = true;
    return BV.post('/api/drive', than).then(function (j) { if (b) b.disabled = false; if (j) BV.bao(bao); return j; });
  }
  BV.lam.dr = function (b) {
    var lam = b.dataset.dr;
    if (lam !== 'ngat') { goiDr({ lam: lam }, DR_BAO[lam], b); return; }
    BV.hop({ tieu: 'Ngắt Google Drive khỏi máy này?', loi: 'File đã lấy về vẫn giữ nguyên.' }).then(function (co) { if (co) goiDr({ lam: 'ngat' }, DR_BAO.ngat, b); });
  };
  BV.lam['dr-chu'] = function (b) {
    var lay = b.dataset.lay === '1', chu = b.dataset.chu;
    (lay ? Promise.resolve(true) : BV.hop({ tieu: 'Thôi lấy các mục do ' + chu + ' chia sẻ?', loi: 'Bản đã về máy chủ vẫn giữ.' })).then(function (co) {
      if (co) goiDr({ lam: 'chon', chu: chu, lay: lay }, lay ? 'Đã chọn. Bàn Việc đang lấy các mục người này chia sẻ về máy chủ.' : 'Đã thôi lấy các mục người này chia sẻ.', b);
    });
  };
  BV.lam['dr-link'] = function (b) {
    BV.hop({ tieu: 'Thôi lấy thư mục này?', loi: 'Bản đã về máy chủ vẫn giữ.' }).then(function (co) {
      if (co) goiDr({ lam: 'link', url: b.dataset.url, lay: false }, 'Đã thôi lấy thư mục này.', b);
    });
  };

  /* ---------- tình trạng ---------- */
  /* thẻ Máy chủ: loại lấy từ BV.mayChu (ui.js, cùng nguồn với thanh trên); thẻ chỉ thêm chi tiết theo tuổi bản trạng thái chung (t.tuoi, giây) */
  function mayChu(t) {
    var n = t.noi || {}, tu = t.tuoi, d = tu == null ? null : new Date(Date.now() - tu * 1000), cn = d ? 'cập nhật lúc ' + hai(d.getHours()) + ':' + hai(d.getMinutes()) : '';
    var chung = ['loi', 'Chưa thấy thư mục Chung của công ty.', 'Nhờ người điều hành chia sẻ thư mục Chung cho máy này, hay tự chỉ chỗ ở mục Chỉ chỗ thư mục Chung ngay dưới.'];
    var loai = BV.mayChu(t);   // một nguồn với thanh trên và băng báo (ui.js); thẻ này chỉ thêm chi tiết
    if (loai === 'tam') return { st: 'canh', gia: 'Đang nối lại', phu: cn,
      viec: ['canh', 'Máy chủ đang khởi động lại.', 'Máy này tự nối lại khi máy chủ lên, bạn không cần bấm gì. File vẫn nằm trên máy này, không mất.'] };
    if (loai === 'mat') return { st: 'loi', gia: 'Mất kết nối', phu: n.lien_lac ? 'liên lạc lần cuối ' + G.truoc(n.lien_lac) : '',
      viec: ['loi', 'Mất kết nối với máy chủ.', 'Máy này không nối được máy chủ' + (n.lien_lac ? ' từ ' + G.gioPhut(n.lien_lac) : '') + '. Kiểm tra mạng rồi chờ một lúc. File vẫn nằm trên máy này, không mất.'] };
    if (loai === 'noi') return tu == null ? { st: 'loi', gia: 'Đã kết nối', phu: 'chưa có thư mục Chung', viec: chung }
      : tu > 600 ? { st: 'canh', gia: 'Đã kết nối', phu: cn, viec: ['canh', 'Máy chủ im lặng ' + Math.round(tu / 60) + ' phút.', 'Máy này vẫn nối được máy chủ nhưng máy chủ chưa ghi trạng thái mới. Báo người điều hành xem máy chủ.'] }
        : { st: 'tot', gia: 'Đã kết nối', phu: cn, viec: null };
    if (tu == null) return { st: 'loi', gia: 'Chưa kết nối', phu: '', viec: ['loi', 'Chưa kết nối được máy chủ.',
      'Máy này chưa tìm thấy máy chủ trong mạng nội bộ. Kiểm tra máy đang nối mạng của công ty; vẫn vậy thì báo người điều hành.'] };
    return { st: 'canh', gia: 'Không rõ', phu: cn, viec: ['canh', 'Không rõ máy chủ còn kết nối không.', 'Bản trạng thái máy chủ ' + cn +   // 'ro': bản đã quá năm phút
      ', đã quá năm phút, và Bàn Việc chưa hỏi được đường đồng bộ trên máy này. Kiểm tra máy có mạng. File vẫn nằm trên máy này, không mất.'] };
  }
  /* vấn đề máy tự kiểm (suc_khoe.py): bàn đã lên Drive thì chữ "thư mục làm việc" đổi thành thư mục đồng bộ; bo-thang khuyên làm việc ở thư mục
     của bàn trên Google Drive thay vì bỏ vào Gửi lên máy chủ (YT-4, T056 chọn làm ở trang) */
  function vanDe(v, nl) {
    var text = String(v.text || ''), lam = String(v.lam || '');
    if (nl) {
      text = text.replace(/thư mục làm việc/g, 'thư mục đồng bộ với máy chủ');
      lam = v.ma === 'bo-thang' ? 'File làm việc để trong thư mục của bạn trên Google Drive: ' + nl + '. Gửi nhầm thì báo người điều hành.'
        : lam.replace(/thư mục làm việc/g, 'thư mục đồng bộ với máy chủ');
    }
    var li = el('li', 'canh'), p = el('p');
    p.appendChild(el('b', null, text.replace(/[.!?…]*$/, '') + (v.so > 1 ? ' (' + v.so + ')' : '') + '.'));
    p.appendChild(document.createTextNode(' ' + lam + ((v.ten || []).length ? ' File: ' + v.ten.join(', ') : '')));
    li.appendChild(p);
    return li;
  }
  function o(so, lop, ten, gia, phu) {
    var li = el('li', lop);
    li.dataset.so = so;
    li.appendChild(el('span', null, ten));
    li.appendChild(el('b', null, gia));
    if (phu) li.appendChild(el('small', null, phu));
    return li;
  }

  /* Cách dùng của Gửi lên máy chủ: bảy dòng như main; bàn đã lên Drive chỉ về thư mục của bàn trên Google Drive (YT4-02) */
  var CACH = ['Bỏ file vào thư mục Gửi lên máy chủ (lối tắt trên Desktop), hay chuột phải vào file, chọn Gửi tới, Gửi lên máy chủ.',
    'Gửi nhầm thì mở Đã gửi gần đây, bấm Rút lại: máy chủ bỏ bản của nó và mọi bản cũ, file của bạn cất về thư mục “_Đã rút lại” trong Gửi lên máy chủ.',
    'Bàn Việc chỉ đưa lên máy chủ file trong thư mục làm việc. File để chỗ khác (Desktop, Tải về...) thì bỏ vào thư mục Gửi lên máy chủ.',
    'Chưa gửi thì chưa lên: bỏ nhầm thì lấy ra là xong. Gửi rồi thì file chuyển đi, danh sách nằm trong file “_Đã gửi lên máy chủ.txt” ở đó.',
    'File đang ở Zalo hay Tải về: chuột phải vào file, chọn Gửi tới (Send to), Gửi lên máy chủ. File được chép vào đó, bản gốc để nguyên.',
    'Gửi file trùng tên với file đã gửi thì không đè: file mới thêm (2) vào tên.',
    'Đừng bỏ file thẳng vào thư mục làm việc: ở đó file lên máy chủ ngay.'];
  var cachDrive = function (nl) {
    return ['File làm việc để trong thư mục của bạn trên Google Drive: ' + nl + '. Sửa ở đó là máy chủ tự có bản mới, không cần gửi.',
      'Gửi lên máy chủ chỉ dùng cho file nằm ngoài Google Drive, ví dụ file ở Zalo hay Tải về: chuột phải vào file, chọn Gửi tới (Send to), Gửi lên máy chủ. File được chép vào đó, bản gốc để nguyên.',
      CACH[1], CACH[3], CACH[5]];
  };

  function veDrive(d) {
    var k = $('may-dr');
    k.hidden = !(d && d.duoc);
    if (k.hidden) return;
    var dang = d.dang === 'noi' ? 'Đang chờ bạn đăng nhập Google trong trình duyệt vừa mở. Chọn đúng tài khoản rồi bấm Cho phép.' : d.dang === 'keo' ? 'Đang lấy Drive về…' : '';
    var tt = dang || (d.xong ? 'Tài liệu công ty đã chuyển hết từ Drive lên máy chủ. Bàn Việc thôi lấy từ Drive; tìm tài liệu trên máy chủ ở mục Tài liệu đã duyệt.' : '') ||
      (d.noi ? (d.luc ? 'Đã nối. Lần lấy gần nhất ' + G.truoc(d.luc) + ', ' + Number(d.so || 0) + ' file trong thư mục ' + d.thu_muc + '.' : 'Đã nối, đang chờ lượt lấy đầu.')
        : d.loi ? '' : d.rclone ? 'Chưa nối.' : 'Máy này chưa có công cụ lấy Drive; máy chủ sẽ đặt sẵn trong vài phút.');
    var h2 = el('h2', null, 'Google Drive của tôi');
    h2.id = 'bv-t-dr';
    var p = el('p', 'tt-dr', tt);
    p.setAttribute('role', 'status');
    if (d.dang === 'noi' && /^https?:\/\/127\.0\.0\.1:\d+\/auth\?state=[\w-]+$/.test(String(d.link || ''))) {   // đúng dạng tram/drive_ban.py _LINK
      var a = el('a', null, 'Trình duyệt chưa mở thì bấm vào đây.');
      a.href = d.link; a.target = '_blank'; a.rel = 'noopener';
      p.appendChild(document.createTextNode(' '));
      p.appendChild(a);
    }
    BV.lai(k, h2, el('p', 'phu', 'Lấy tài liệu người nghỉ việc giao lại cho bạn qua Google Drive về máy chủ công ty. Tài liệu công ty trên Drive thì máy chủ tự lấy, không cần nối ở đây.'), p);
    if (d.loi && !dang) k.appendChild(el('p', 'loi', d.loi));
    var lk = d.chon_link || [];
    if (d.noi && !d.xong && !dang) {
      if (d.theo_link || lk.length) k.appendChild(el('p', 'phu', 'Chỉ lấy đúng các thư mục chọn theo link bên dưới; mục khác trong Drive, kể cả mục cùng người đó chia sẻ, không lấy.'));
      else if (Array.isArray(d.chu_duoc)) k.appendChild(el('p', 'phu', d.chu_duoc.length ? 'Đang lấy mục do ' + d.chu_duoc.join(', ') + ' chia sẻ' +
        (d.cua_toi ? ', và Drive của tôi.' : '; Drive riêng của bạn và mục người khác chia sẻ thì không lấy.') : 'Chưa lấy gì: bấm Lấy cạnh tài khoản của người giao lại tài liệu cho bạn ở danh sách dưới.'));
      var f = el('form', 'dr-lk');
      f.dataset.o = 'dr-lk-f';
      f.noValidate = true;
      var nhan = el('label', 'phu', 'Lấy đúng thư mục được giao lại: dán link thư mục trên Drive (chỉ thư mục đó và mọi thứ bên trong được lấy, không lấy gì khác)');
      var vao = el('input', ['o', 'o-nhap']), gui = el('button', ['nut', 'chinh'], 'Lấy thư mục này'), hg = el('div', 'hang');
      vao.type = 'url'; vao.id = 'bv-dr-lk'; vao.autocomplete = 'off';
      nhan.htmlFor = 'bv-dr-lk'; gui.type = 'submit';
      hg.appendChild(vao); hg.appendChild(gui);
      f.appendChild(nhan); f.appendChild(hg);
      f.addEventListener('submit', function (e) {
        e.preventDefault();
        var url = vao.value.trim();
        if (url) goiDr({ lam: 'link', url: url, lay: true }, 'Đã chọn. Bàn Việc lấy đúng thư mục này về máy chủ, không lấy gì khác.', gui).then(function (j) { if (j) vao.value = ''; });
      });
      k.appendChild(f);
      if (lk.length) {
        var ul = el('ul', 'ng-ds');
        ul.setAttribute('aria-label', 'Thư mục lấy theo link');
        lk.forEach(function (m) {
          var li = el('li', 'dong'), nd = el('span', 'nd');
          nd.appendChild(el('b', null, 'Thư mục …' + String(m).slice(-6)));
          nd.appendChild(el('small', null, m));
          li.appendChild(nd);
          li.appendChild(el('small', 'dr-dang', 'Đang lấy'));
          li.appendChild(BV.nut('Thôi lấy', 'dr-link', { url: m }, 'nho'));
          ul.appendChild(li);
        });
        k.appendChild(ul);
      }
    }
    var ng = d.noi && !d.theo_link && !lk.length ? d.nguoi_chia || [] : [], chon = d.chon_chu || [], cty = d.chu_cty || [];
    if (ng.length) {
      var ds = el('ul', 'ng-ds');
      ds.setAttribute('aria-label', 'Ai đã chia sẻ cho bạn');
      ng.forEach(function (x) {
        var c = x.chu, li = el('li', 'dong'), nd = el('span', 'nd'), ten = x.ten || [];
        nd.appendChild(el('b', null, c || 'Không rõ chủ'));
        nd.appendChild(el('small', null, x.so + ' mục: ' + ten.join(', ') + (x.so > ten.length ? '…' : '')));
        li.appendChild(nd);
        if (c && cty.indexOf(c) >= 0) li.appendChild(el('small', 'dr-dang', 'Đang lấy (công ty chọn)'));
        else if (c && chon.indexOf(c) >= 0) { li.appendChild(el('small', 'dr-dang', 'Đang lấy')); li.appendChild(BV.nut('Thôi lấy', 'dr-chu', { chu: c, lay: '0' }, 'nho')); }
        else if (c) li.appendChild(BV.nut('Lấy', 'dr-chu', { chu: c, lay: '1' }, ['nho', 'chinh']));
        ds.appendChild(li);
      });
      k.appendChild(ds);
    }
    var hn = el('div', 'hang');
    if (!d.dang) {
      if (!d.noi) hn.appendChild(BV.nut('Nối Google Drive', 'dr', { dr: 'noi' }, 'chinh'));
      else { hn.appendChild(BV.nut('Lấy về ngay', 'dr', { dr: 'keo' })); hn.appendChild(BV.nut('Ngắt Google Drive', 'dr', { dr: 'ngat' })); }
    }
    k.appendChild(hn);
    var cd = el('details', 'gap'), ul2 = el('ul', 'cach');
    cd.appendChild(el('summary', null, 'Cách dùng'));
    ['Nối một lần, rồi bấm Lấy cạnh tài khoản của người giao lại tài liệu cho bạn.',
      'Các thư mục người đó chia sẻ được chép thành file thật lên máy chủ công ty, kể cả khi người giao đã đóng tài khoản.',
      'Drive riêng của bạn và file người khác chia sẻ cho bạn thì không lấy.'].forEach(function (c) { ul2.appendChild(el('li', null, c)); });
    cd.appendChild(ul2);
    k.appendChild(cd);
  }

  function ve(s) {
    var t = (s && s.tram) || {}, nl = BV.noiLam(t), mc = mayChu(t), kt0 = t.tro_ly === false, ds = t.tac_nhan || [], dung = !t.song && !kt0;
    var hg = t.hop_gui, vd = t.van_de || [], dr = t.drive, gyx = t.gop_y || { ds: [], loai: [] };
    var k = JSON.stringify([t.ten, t.phien_ban, mc, kt0, dung, ds, (t.viec || {}).lam, hg, vd, dr, gyx, t.nhat_ky, t.thay_doi, t.thu_muc, nl, t.tuoi == null,
      Math.floor(Date.now() / 60000)]);
    if (k === khoa) return;
    khoa = k;
    /* dòng đầu và từng việc cần xem */
    var viec = [];
    if (mc.viec) viec.push(mc.viec);
    if (dung) viec.push(['loi', 'Các trợ lý đã dừng.', 'Bấm Thoát Bàn Việc ở cuối trang, rồi mở lại Bàn Việc như lúc bật máy.']);
    var n = viec.length + vd.length, dau = BV.lai($('may-dau'));
    dau.dataset.st = viec.some(function (v) { return v[0] === 'loi'; }) ? 'loi' : n ? 'canh' : 'tot';
    dau.appendChild(el('i', 'cham ' + dau.dataset.st));
    dau.appendChild(el('b', null, n ? 'Cần bạn xem ' + n + ' việc' : 'Hoạt động tốt'));
    dau.appendChild(el('span', 'phu', 'Bàn ' + (t.ten || '') + ', bản ' + (t.phien_ban || '')));
    var ul = BV.lai($('may-viec'));
    viec.forEach(function (v) { var li = el('li', v[0]), p = el('p'); p.appendChild(el('b', null, v[1])); p.appendChild(document.createTextNode(' ' + v[2])); li.appendChild(p); ul.appendChild(li); });
    vd.forEach(function (v) { ul.appendChild(vanDe(v, nl)); });
    if (vd.length) ul.appendChild(el('li', 'phu', 'Người điều hành đã được báo tự động; tên file của bạn không gửi đi.'));
    ul.hidden = !ul.childElementCount;
    ct.hidden = t.tuoi != null;
    /* ba ô */
    var lam = ds.filter(function (a) { return BV.tlLam && BV.tlLam(t, a); }).length;
    BV.lai($('may-so'),
      o('may-chu', mc.st, 'Máy chủ', mc.gia, mc.phu),
      o('tro-ly', kt0 ? 'tat' : dung ? 'loi' : ds.length ? 'tot' : 'tat', 'Trợ lý', kt0 ? 'Chưa có' : dung ? 'Đã dừng' : !ds.length ? 'Chưa mở' : ds.length + ' đang trực',
        kt0 ? 'máy chưa cài Claude Code' : dung || !ds.length ? '' : lam ? lam + ' đang làm việc' : 'đang chờ việc'),
      o('cho-gui', hg && hg.so_cho ? 'canh' : 'tot', 'Chờ gửi', hg ? Number(hg.so_cho || 0) + ' file' : 'Không rõ',
        !hg ? '' : hg.so_cho ? (hg.tu_gui ? 'tự gửi lúc ' + hg.gio : 'chờ bạn bấm Gửi ngay') : hg.luc ? 'lần gửi gần nhất ' + G.truoc(hg.luc) : 'chưa gửi lần nào'));
    /* thư mục */
    $('may-thu-muc').querySelector('h2').textContent = nl ? 'Thư mục đồng bộ với máy chủ và phiên làm việc' : 'Thư mục và phiên làm việc';
    $('ba-thu-muc').textContent = nl
      ? 'Ba thư mục khác nhau: thư mục của bạn trên Google Drive là nơi làm việc; thư mục đồng bộ với máy chủ nhận file máy chủ gửi về; Tài liệu nhận chứa file bạn lấy từ kho công ty.'
      : 'Ba thư mục khác nhau: thư mục làm việc là nơi bạn làm, file trong đó tự lên máy chủ; Gửi lên máy chủ là chỗ bỏ file từ nơi khác để gửi; Tài liệu nhận chứa file bạn lấy từ kho công ty.';
    var tm = BV.lai($('tm-noi')), duong = el('p', 'duong', t.thu_muc || '');
    if (nl) {
      tm.appendChild(el('p', 'phu', 'Thư mục dưới đây là chỗ nhận file từ máy chủ, không phải nơi làm việc. File làm việc để trong thư mục của bạn trên Google Drive: ' + nl));
      var nc = el('details', 'gap');
      nc.dataset.o = 'dong-bo-nc';
      nc.appendChild(el('summary', null, 'Thư mục đồng bộ (nâng cao)'));
      nc.appendChild(duong);
      nc.appendChild(BV.nut('Mở thư mục đồng bộ với máy chủ', 'may-mo', null, 'nho'));
      tm.appendChild(nc);
    } else {
      tm.appendChild(duong);
      tm.appendChild(BV.nut('Mở thư mục làm việc', 'may-mo', null, 'nho'));
    }
    /* Gửi lên máy chủ: tóm tắt, đường sang màn Gửi, Cách dùng */
    $('may-gui').hidden = !hg;
    if (hg) {
      $('mg-tt').textContent = hg.so_cho ? hg.so_cho + ' file đang chờ gửi. ' + (hg.tu_gui ? 'Tự gửi lúc ' + hg.gio + ' (máy tắt lúc đó thì gửi khi mở lại).' : 'Bấm Gửi ngay khi muốn gửi.')
        : 'Không có file nào đang chờ gửi.';
      var cach = BV.lai($('may-cach').querySelector('ul'));
      (nl ? cachDrive(nl) : CACH).forEach(function (c) { cach.appendChild(el('li', null, c)); });
    }
    /* trợ lý trên máy này */
    var tn = BV.lai($('tn-ds'));
    ds.forEach(function (a) {
      var l = dung ? '' : BV.tlLam ? BV.tlLam(t, a) : '', li = el('li', dung ? 'dung' : l ? 'lam' : 'cho');
      li.appendChild(el('b', null, a.ten));
      li.appendChild(el('small', null, a.vai ? 'vai ' + (a.vai_ten || a.vai) : 'việc chung'));     // P18: tên vai có dấu khi VAI.md có
      li.appendChild(el('p', null, dung ? 'Đã dừng' : l ? 'Đang làm “' + l + '”' : a.viec && !/^Nhận việc/.test(a.viec) ? a.viec : 'Đang chờ việc'));
      tn.appendChild(li);
    });
    if (!ds.length) {
      var li0 = el('li', 'cho');
      li0.appendChild(el('b', null, kt0 ? 'Chưa có trợ lý' : 'Chưa có trợ lý nào'));
      li0.appendChild(el('p', null, kt0 ? 'Máy này chưa có Claude Code. Bàn Việc đang tự cài; cài xong và đăng nhập Claude thì trợ lý tự vào ca. Gửi và lấy giấy tờ vẫn dùng bình thường.'
        : 'Bàn Việc chưa mở trợ lý nào trên máy này.'));
      tn.appendChild(li0);
    }
    var cb = BV.lai($('tn-cach'));
    if (dung) {     // chưa có lệnh bật lại trợ lý (P17, T049): nút mở lời giải thích
      cb.appendChild(BV.nut('Cách bật lại trợ lý', 'may-cach-bat', null, 'nho'));
      var gt = el('p', 'phu', 'Thoát Bàn Việc rồi mở lại bằng lối tắt trên Desktop. Trợ lý vào ca lại ngay khi Bàn Việc mở.');
      gt.hidden = true;
      cb.appendChild(gt);
    }
    veDrive(dr);
    /* nhật ký: ≤ 30 dòng "giờ ai lời" do Bàn Việc ghi */
    var log = BV.lai($('may-log').querySelector('ol'));
    (t.nhat_ky || []).slice(0, 30).forEach(function (x) {
      var li = el('li');
      li.appendChild(el('time', null, typeof x.luc === 'number' ? G.gioPhut(x.luc) : String(x.luc || '')));
      if (x.ai !== 'tram') li.appendChild(el('b', null, x.ai));
      li.appendChild(el('span', null, x.loi));
      log.appendChild(li);
    });
    if (!log.childElementCount) log.appendChild(el('li', 'phu', 'Chưa có gì xảy ra trên máy này.'));
    /* góp ý */
    var sl = gy.querySelector('select');
    if (!sl.childElementCount) (gyx.loai || []).forEach(function (x) { sl.appendChild(el('option', null, x)); });
    var tra = (gyx.ds || []).filter(function (x) { return x.tra; }).length;
    $('phu-nut').querySelector('[data-phu="gy"]').textContent = tra ? 'Góp ý (' + tra + ' trả lời)' : 'Góp ý';
    var gd = BV.lai($('gy-ds'));
    (gyx.ds || []).slice(0, 5).forEach(function (x) {
      var li = el('li', x.xem ? '' : 'cho');
      li.appendChild(el('b', null, x.loai));
      li.appendChild(el('span', null, ' ' + x.nd));
      li.appendChild(el('small', null, G.truoc(x.luc) + (x.xem ? ', người điều hành đã xem' : ', chưa có ai xem')));
      if (x.tra) li.appendChild(el('i', null, 'Người điều hành trả lời: ' + x.tra));
      gd.appendChild(li);
    });
    /* Có gì mới: từng bản ≤ bản đang chạy */
    var td = t.thay_doi || {}, ban = Number(t.phien_ban) || 0, sm = BV.lai($('may-moi').querySelector('summary')), md = BV.lai($('moi-ds'));
    sm.appendChild(el('span', null, 'Bàn Việc bản ' + (t.phien_ban || '')));
    sm.appendChild(document.createTextNode(' '));
    sm.appendChild(el('span', 'phu', 'Có gì mới'));
    Object.keys(td).map(Number).filter(function (b) { return b <= ban; }).sort(function (a, b) { return b - a; }).forEach(function (b) {
      md.appendChild(el('b', null, 'Bản ' + b + (b === ban ? ' (đang dùng)' : '')));
      var u = el('ul');
      (td[b] || []).forEach(function (x) { u.appendChild(el('li', null, x)); });
      md.appendChild(u);
    });
  }
  BV.man['may-nay'] = ve;
})();
