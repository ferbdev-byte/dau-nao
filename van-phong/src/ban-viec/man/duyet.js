/* M35 Duyệt tài liệu (B35, W-346): chỉ bàn máy chủ cho quyền mới có tram.duyet. Chờ duyệt (xem trước, khác bản trước), Duyệt hay Trả lại
   (/api/duyet: chỉ gửi phiếu mã tệp, mã băm máy chủ đưa; máy chủ xét lại quyền rồi ghi sổ, không đổi gì trên Drive), phiếu vừa gửi,
   sổ ai lấy tài liệu nào (lọc theo bàn, ngày, tên). Lời như src/ban-moi/ui.js veDuyet. Chữ động chỉ qua textContent. */
(function () {
  'use strict';
  var BV = window.BV, el = BV.el;
  /* M35 có nút trên bản đồ khi bàn được giao duyệt: số là tài liệu chờ duyệt, cũng là việc chờ bạn */
  BV.khai({ man: 'duyet', ten: 'Duyệt tài liệu', noi: 'ban-do', chi: 'duyet', dem: function (t) {
    var ds = (t.duyet && t.duyet.ds) || [];
    return { so: ds.length, ds: ds.map(function (x) { return x.ten; }).filter(Boolean), can: ds.length };
  } });
  var CACH = { 'tu-dong': 'Tự động', 'duoc-duyet': 'Được duyệt', link: 'Theo link' };
  var loc = { ban: '', ngay: '', ten: '' }, khoa = '', khoaSl = '';

  var sec = el('section');
  sec.dataset.man = 'duyet';
  sec.setAttribute('aria-labelledby', 'bv-t-dv');
  sec.hidden = true;
  sec.innerHTML = '<div class="chao"><h1 id="bv-t-dv" tabindex="-1"></h1></div><p class="phu dan" data-o="dv-dan"></p>' +
    '<section class="the" data-o="dv-ds" aria-labelledby="bv-t-dvc"><h2 id="bv-t-dvc"></h2><div data-o="dv-cho"></div></section>' +
    '<section class="the" data-o="dv-tra" aria-labelledby="bv-t-dvt" hidden><h2 id="bv-t-dvt"></h2><ul class="dv-ul" data-o="dv-tra-ds"></ul></section>' +
    '<section class="the" data-o="dv-sl" aria-labelledby="bv-t-sl"><h2 id="bv-t-sl"></h2><form class="hang sl-loc">' +
    '<select class="o" data-sl="ban"></select><select class="o" data-sl="ngay"></select><input class="o" data-sl="ten" maxlength="200"><button class="nut nho" type="submit">Lọc</button></form>' +
    '<ul class="dv-ul" data-o="sl-ds"></ul></section>';
  var $ = function (o) { return sec.querySelector('[data-o="' + o + '"]'); };
  sec.querySelector('h1').textContent = 'Duyệt tài liệu';
  sec.querySelector('#bv-t-dvt').textContent = 'Phiếu vừa gửi';
  sec.querySelector('#bv-t-sl').textContent = 'Ai lấy tài liệu nào';
  [['ban', 'Lọc theo bàn'], ['ngay', 'Lọc theo ngày'], ['ten', 'Lọc theo tên file']].forEach(function (x) { sec.querySelector('[data-sl="' + x[0] + '"]').setAttribute('aria-label', x[1]); });
  sec.querySelector('[data-sl="ten"]').placeholder = 'Tên file';
  document.querySelector('main.giua').appendChild(sec);

  var hai = function (n) { return (n < 10 ? '0' : '') + n; };
  var ngayIso = function (t) { var d = new Date(t * 1000); return d.getFullYear() + '-' + hai(d.getMonth() + 1) + '-' + hai(d.getDate()); };
  var kd = function (x) { return String(x).normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/đ/g, 'd').replace(/Đ/g, 'D').toLowerCase(); };
  var dong = function (b, phu) {
    var li = el('li');
    if (phu && String(phu).indexOf(b) === 0) { li.appendChild(el('b', null, String(phu))); return li; }   // lời máy chủ đã mở đầu bằng nhãn: không in "Máy chủ đã ghi Máy chủ đã ghi…"
    li.appendChild(el('b', null, b));
    li.appendChild(el('small', 'phu', ' ' + phu));
    return li;
  };

  function veSl(d) {
    var bs = Array.from(new Set((d.so_lay || []).map(function (x) { return x.ban; }))).sort(), sb = sec.querySelector('[data-sl="ban"]'), kb = JSON.stringify(bs);
    if (sb.dataset.k !== kb) {
      sb.dataset.k = kb;
      sb.textContent = '';
      sb.appendChild(new Option('Mọi bàn', ''));
      bs.forEach(function (b) { var op = new Option(b, b); op.selected = b === loc.ban; sb.appendChild(op); });
      loc.ban = sb.value;
    }
    /* ô ngày là danh sách ngày có lượt lấy, ghi dd/mm/yyyy: ô date của trình duyệt hiện mm/dd/yyyy theo máy (review N5) */
    var ng = Array.from(new Set((d.so_lay || []).map(function (x) { return ngayIso(x.luc); }))).sort().reverse(), sn = sec.querySelector('[data-sl="ngay"]'), kn = JSON.stringify(ng);
    if (sn.dataset.k !== kn) {
      sn.dataset.k = kn;
      sn.textContent = '';
      sn.appendChild(new Option('Mọi ngày', ''));
      ng.forEach(function (n) { var op = new Option(n.split('-').reverse().join('/'), n); op.selected = n === loc.ngay; sn.appendChild(op); });
      loc.ngay = sn.value;   // ngày đang lọc không còn trong sổ thì ô về Mọi ngày, lọc cũng về theo
    }
    var ds = (d.so_lay || []).filter(function (x) {
      return (!loc.ban || x.ban === loc.ban) && (!loc.ngay || ngayIso(x.luc) === loc.ngay) && (!loc.ten || kd(x.ten).indexOf(kd(loc.ten)) >= 0);
    });
    var ul = BV.lai($('sl-ds'));
    ds.slice(0, 200).forEach(function (x) { ul.appendChild(dong(x.ten, x.ban + ', ' + BV.gio.gioPhut(x.luc) + ' ' + BV.gio.ngay(x.luc) + ', ' + (CACH[x.cach] || x.cach))); });
    if (!ds.length) ul.appendChild(el('li', 'rong', 'Chưa có lượt lấy nào khớp.'));
  }
  function ve(d) {
    var cho = BV.lai($('dv-cho'));
    sec.querySelector('#bv-t-dvc').textContent = 'Chờ duyệt (' + d.ds.length + ')';
    d.ds.forEach(function (x) {
      var dt = el('details', 'dv'), s = el('summary'), h = el('form', 'hang dv-hang'), ly = el('input', ['o', 'dv-ly']);
      s.appendChild(el('b', null, x.ten));
      s.appendChild(el('span', 'phu', ' bàn ' + x.ban + ', bản ' + x.n + ', chờ từ ' + BV.gio.ngay(x.tu) +
        (x.kq ? ', ' + (x.kq.q === 'duyet' ? 'đã duyệt' : 'đã trả lại') + ' (' + x.kq.ai + ')' : '')));
      dt.appendChild(s);
      if ((x.xem || []).length) { dt.appendChild(el('h3', null, 'Xem trước')); dt.appendChild(el('pre', 'dv-chu', x.xem.join('\n'))); } else dt.appendChild(el('p', 'phu', 'Không xem trước được loại file này; mở bản trên Drive để xem.'));
      if ((x.khac || []).length) {
        dt.appendChild(el('h3', null, 'Khác bản trước'));
        var pre = el('pre', 'dv-chu');
        x.khac.forEach(function (l, i) { pre.appendChild(el('span', l[0] === '+' ? 'dv-them' : l[0] === '-' ? 'dv-bot' : null, (i ? '\n' : '') + l)); });
        dt.appendChild(pre);
      }
      h.appendChild(BV.nut('Duyệt', 'dv', { dv: 'duyet', tep: x.tep, sha: x.sha }, 'chinh'));
      ly.maxLength = 300;
      ly.placeholder = 'Lý do trả lại';
      ly.setAttribute('aria-label', 'Lý do trả lại ' + x.ten);
      h.appendChild(ly);
      var tl = BV.nut('Trả lại', 'dv', { dv: 'tra', tep: x.tep, sha: x.sha });
      tl.type = 'submit';   // W-179: Enter ở ô lý do là bấm Trả lại (trình duyệt bấm nút gửi mặc định)
      h.appendChild(tl);
      dt.appendChild(h);
      cho.appendChild(dt);
    });
    if (!d.ds.length) cho.appendChild(el('p', 'phu', 'Không có tài liệu nào đang chờ duyệt.'));
    var tra = d.tra || [], ul = BV.lai($('dv-tra-ds'));
    $('dv-tra').hidden = !tra.length;
    tra.slice(0, 5).forEach(function (x) { ul.appendChild(dong(x.tt === 'nhan' ? 'Máy chủ đã ghi' : 'Máy chủ không nhận', x.loi || x.ma)); });
  }
  BV.lam.dv = function (b) {
    var tra = b.dataset.dv === 'tra', o = b.closest('.dv-hang').querySelector('.dv-ly'), ly = o ? o.value.trim() : '';
    if (tra && ly.length < 3) { BV.bao('Ghi lý do trả lại, ít nhất 3 ký tự.', true); if (o) o.focus(); return; }
    b.disabled = true;
    BV.post('/api/duyet', { lenh: b.dataset.dv, tep: b.dataset.tep, sha: b.dataset.sha, ly: ly }).then(function (j) {
      b.disabled = false;
      if (j) BV.bao(tra ? 'Đã gửi phiếu trả lại. Máy chủ ghi sổ trong ít phút.' : 'Đã gửi phiếu duyệt. Máy chủ ghi sổ trong ít phút.');
    });
  };
  var d0 = null;
  sec.addEventListener('submit', function (e) { e.preventDefault(); });   // lọc chạy theo từng phím; Trả lại đi qua BV.lam.dv
  sec.addEventListener('input', function (e) { var k = e.target.dataset.sl; if (k) { loc[k] = e.target.value; if (d0) veSl(d0); } });
  sec.addEventListener('change', function (e) { var k = e.target.dataset.sl; if (k) { loc[k] = e.target.value; if (d0) veSl(d0); } });

  BV.man.duyet = function (s) {
    var d = ((s && s.tram) || {}).duyet || null;
    d0 = d;
    ['dv-ds', 'dv-sl'].forEach(function (o) { $(o).hidden = !d; });
    if (!d) {
      $('dv-tra').hidden = true;
      $('dv-dan').textContent = 'Bàn này không được giao duyệt tài liệu.';
      khoa = khoaSl = '';
      return;
    }
    $('dv-dan').textContent = 'Tài liệu các bàn đặt trong ngăn Chờ duyệt trên Drive. Duyệt hay trả lại chỉ ghi vào sổ của máy chủ; file trên Drive không đổi chỗ.';
    var k = JSON.stringify([d.ds, d.tra]);
    if (k !== khoa) { khoa = k; ve(d); }
    var ks = JSON.stringify(d.so_lay);
    if (ks !== khoaSl) { khoaSl = ks; veSl(d); }
  };
})();
