/* M11 File đã xoá: dải "vừa xoá" (10 phút) và nhắc chiều, loạt xoá, vừa lấy lại, danh sách còn lấy lại được (chọn bản), lấy lại tất cả.
   Chỉ gửi /api/lay-lai với mã máy chủ đã kể ({bao, duong, may?, ban?} | {loat} | {tat_ca}). Bàn đã lên Drive gọi "thư mục đồng bộ với
   máy chủ", không gọi "thư mục làm việc" (FR-043). */
(function () {
  'use strict';
  var BV = window.BV, el = BV.el, G = BV.gio;
  var moBan = '', khoa = '', vua = [];

  var sec = el('section');
  sec.dataset.man = 'xoa';
  sec.setAttribute('aria-labelledby', 'bv-t-xoa');
  sec.hidden = true;
  sec.innerHTML = '<div class="chao"><h1 id="bv-t-xoa" tabindex="-1"></h1></div>' +
    '<div class="bang-bao" data-o="vua-xoa" role="status" hidden></div><div class="bang-bao" data-o="nhac-chieu" hidden></div>' +
    '<div data-o="xoa-dau"></div><section class="the" data-o="xoa-ds"></section>';
  var $ = function (o) { return sec.querySelector('[data-o="' + o + '"]'); };
  sec.querySelector('h1').textContent = 'File đã xoá';
  document.querySelector('main.giua').appendChild(sec);

  var doc = function (k) { try { return Number(localStorage.getItem(k)) || 0; } catch (e) { return 0; } };
  var ghi = function (k, v) { try { localStorage.setItem(k, String(v)); } catch (e) { /* không nhớ được: chỉ ẩn lần này */ } };

  function xin(than) { return BV.post('/api/lay-lai', than); }
  var thanCua = function (v) { return Object.assign({ bao: v.bao, duong: v.duong }, v.nguon === 'may' ? { may: true } : {}); };
  var tim = function (b) { return ((BV.ui.s.tram.lay_lai || {}).ds || []).find(function (v) { return v.bao === b.dataset.bao && v.duong === b.dataset.duong; }); };

  BV.lam.ll = function (b) {
    var v = tim(b);
    if (!v) return;
    b.disabled = true;
    xin(thanCua(v)).then(function (j) { b.disabled = false; if (j) BV.bao('Đã xin máy chủ lấy lại file.'); });
  };
  BV.lam['ll-chon'] = function (b) { moBan = moBan === b.dataset.k ? '' : b.dataset.k; khoa = ''; ve(BV.ui.s); };
  BV.lam['ll-ban'] = function (b) {
    xin({ bao: b.dataset.bao, duong: b.dataset.duong, ban: Number(b.dataset.ban) }).then(function (j) { if (j) BV.bao('Đã xin máy chủ lấy lại file.'); });
  };
  BV.lam['ll-loat'] = function (b) { xin({ loat: b.dataset.loat }).then(function (j) { if (j) BV.bao('Đã xin máy chủ lấy lại cả loạt.'); }); };
  BV.lam['ll-tat'] = function () {
    BV.hop({ tieu: 'Lấy lại tất cả file đã xoá?' }).then(function (co) {
      if (co) xin({ tat_ca: true }).then(function (j) { if (j) BV.bao('Đã xin máy chủ lấy lại tất cả.'); });
    });
  };
  BV.lam['ll-vua'] = function (b) {
    var ds = vua.slice(), n = 0;
    b.disabled = true;
    ds.reduce(function (p, v) { return p.then(function () { return xin(thanCua(v)).then(function (j) { if (j) n++; }); }); }, Promise.resolve()).then(function () {
      b.disabled = false;
      if (n) BV.bao(ds.length === 1 ? 'Đã xin máy chủ lấy lại file.' : 'Đã xin lấy lại ' + n + ' file. File về đúng chỗ cũ sau ít giây.');
    });
  };
  BV.lam['ll-xem'] = function () { var h = $('xoa-ds').querySelector('h2[tabindex]'); if (h) { h.scrollIntoView({ block: 'start' }); h.focus(); } };
  BV.lam['ll-an'] = function (b) {
    if (b.dataset.an === 'vua') ghi('bls-xoa-vua', Date.now() / 1000); else ghi('bls-xoa-' + new Date().toDateString(), b.dataset.so);
    b.closest('[data-o]').hidden = true;
  };

  function dai(o, chu, nut) {
    var d = BV.lai($(o)), p = el('p', null, chu), hg = el('div', 'hang');
    nut.forEach(function (n) { hg.appendChild(n); });
    d.appendChild(p);
    d.appendChild(hg);
    d.hidden = false;
  }
  function veDai(x, t) {
    var an = doc('bls-xoa-vua'), bayGio = Date.now() / 1000;
    vua = x.ds.filter(function (v) { return bayGio - v.luc < 600 && v.tt !== 'dang' && v.luc > an; });
    $('vua-xoa').hidden = $('nhac-chieu').hidden = true;
    if (vua.length) {
      dai('vua-xoa', vua.length === 1 ? 'Bạn vừa xoá “' + vua[0].ten + '”. Xoá nhầm thì bấm Lấy lại.' : 'Bạn vừa xoá ' + vua.length + ' file. Xoá nhầm thì bấm Lấy lại cả ' + vua.length + ' file.',
        [BV.nut(vua.length === 1 ? 'Lấy lại' : 'Lấy lại cả ' + vua.length + ' file', 'll-vua', null, ['nho', 'chinh']), BV.nut('Xem file đã xoá', 'll-xem', null, 'nho'),
          BV.nut('Ẩn', 'll-an', { an: 'vua' }, 'nho')]);
      return;
    }
    var nh = /^(\d{1,2}):(\d{2})$/.exec(String(t.nhac_viec || ((BV.ui.s || {}).conf || {}).nhac_viec || '')) || [0, 17, 0], d = new Date();
    if (d.getHours() * 60 + d.getMinutes() >= +nh[1] * 60 + +nh[2] && x.hom_nay > doc('bls-xoa-' + d.toDateString())) {
      dai('nhac-chieu', 'Hôm nay bạn đã xoá ' + x.hom_nay + ' file. Xoá nhầm file nào thì lấy lại trước khi nghỉ.',
        [BV.nut('Xem file đã xoá', 'll-xem', null, 'nho'), BV.nut('Ẩn', 'll-an', { an: 'chieu', so: x.hom_nay }, 'nho')]);
    }
  }

  function dong(ten, phu, nut, them) {
    var d = el('div', 'dong'), nd = el('span', 'nd');
    nd.appendChild(el('b', null, ten));
    phu.forEach(function (p) { if (p) nd.appendChild(p); });
    if (them) nd.appendChild(them);
    d.appendChild(nd);
    nut.forEach(function (n) { if (n) d.appendChild(n); });
    return d;
  }
  function ve(s) {
    var t = (s && s.tram) || {}, x = t.lay_lai || { ds: [], so: 0, loat: [], vua: [] }, nl = BV.noiLam(t);
    x = { ds: x.ds || [], so: x.so || 0, hom_nay: x.hom_nay || 0, loat: x.loat || [], vua: x.vua || [] };
    var k = JSON.stringify([x, !!nl, moBan, t.nhac_viec, Math.floor(Date.now() / 60000)]);
    if (k === khoa) return;
    khoa = k;
    veDai(x, t);
    var cho = function (v) { return v.cho ? 'trong ' + v.cho : nl ? 'ở thư mục đồng bộ' : 'ở thư mục làm việc'; };
    var dau = BV.lai($('xoa-dau'));
    dau.appendChild(el('p', ['phu', 'dan'], 'File bạn xoá trong ' + (nl ? 'thư mục đồng bộ với máy chủ' : 'thư mục làm việc') + ' mà máy chủ còn giữ bản. Lấy lại thì máy chủ chép file về đúng chỗ cũ.'));
    if (nl) dau.appendChild(el('p', ['ghi', 'dan'], 'File xoá trên Google Drive: mở Thùng rác của Google Drive, hay báo người điều hành (máy chủ giữ bản đã lấy về).'));
    var o = BV.lai($('xoa-ds'));
    x.loat.forEach(function (g) {
      var p = el('p', 'ghi');
      p.appendChild(el('b', null, 'Lúc ' + G.gioPhut(g.tu) + ' ' + G.ngay(g.tu) + ', bàn này mất ' + Number(g.so) + ' file một lúc.'));
      p.appendChild(document.createTextNode(' Không cố ý xoá thì lấy lại cả loạt một lần. '));
      p.appendChild(g.dang ? el('small', null, 'Đang lấy lại…') : BV.nut('Lấy lại cả loạt', 'll-loat', { loat: (g.bao || [])[0] || '' }, ['nho', 'chinh']));
      o.appendChild(p);
    });
    if (x.vua.length) {
      o.appendChild(el('h2', null, 'Vừa lấy lại'));
      x.vua.forEach(function (v) { o.appendChild(dong(v.ten, [el('small', null, 'Đã về ' + cho(v))], [])); });
    }
    var h2 = el('h2', null, 'Còn lấy lại được (' + Number(x.so) + ')');
    h2.tabIndex = -1;
    o.appendChild(h2);
    if (!x.ds.length) o.appendChild(el('p', 'phu', 'Không có file nào đã xoá mà máy chủ còn giữ.'));
    x.ds.forEach(function (v) {
      var key = v.bao + '|' + v.duong + '|' + v.luc, ban = v.ban || [], mo = moBan === key && ban.length > 1, them = null, chon = null;
      if (mo) {
        them = el('span', 'cac-ban');
        them.appendChild(el('small', null, 'Máy chủ còn giữ các bản này, chọn bản muốn lấy:'));
        ban.forEach(function (b, i) {
          them.appendChild(BV.nut(G.gioPhut(b.luc) + ' ' + G.ngay(b.luc) + (i === 0 ? ' (lúc xoá)' : ''), 'll-ban', { bao: v.bao_chu || v.bao, duong: v.duong, ban: Number(b.luc) }, 'nho'));
        });
      }
      if (v.tt !== 'dang' && ban.length > 1) {
        chon = BV.nut('Chọn bản', 'll-chon', { k: key }, 'nho');
        chon.setAttribute('aria-expanded', String(mo));
      }
      o.appendChild(dong(v.ten, [el('small', null, 'Xoá ' + G.truoc(v.luc) + ', ' + cho(v)), v.tt === 'loi' ? el('small', 'loi', v.loi) : null],
        [chon, v.tt === 'dang' ? el('small', 'phu', 'Đang lấy lại…') : BV.nut(v.tt === 'loi' ? 'Thử lại' : 'Lấy lại', 'll', { bao: v.bao, duong: v.duong }, ['nho', 'chinh'])], them));
    });
    if (x.so > x.ds.length) o.appendChild(el('p', 'phu', 'Còn ' + (x.so - x.ds.length) + ' file nữa chưa bày ra. Lấy lại tất cả thì lấy cả những file đó.'));
    if (x.so >= 2) { var hg = el('div', 'hang'); hg.appendChild(BV.nut('Lấy lại tất cả', 'll-tat')); o.appendChild(hg); }
  }
  BV.man.xoa = ve;
})();
