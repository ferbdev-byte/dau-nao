/* M21 Sơ đồ văn phòng (research R-16). Đọc phần văn phòng của /api/state (bản chung máy chủ: tên công ty khi công khai, phòng ban, các bàn,
   AI Lab); không thêm API. Hai dạng:
   - 3D: cảnh riêng vẽ bằng lịch vẽ chung của canh.js (canvas sang ô vp-canh khi màn mở), OrbitControls (/OrbitControls.js, chỉ nạp khi 3D vẽ
     được). Kéo xoay, lăn phóng, bấm chọn, bấm đúp hay Enter bay tới, Home về toàn cảnh; Tham quan, Tự xoay. Không chuyển động nền: lịch vẽ
     chỉ chạy khi máy quay đang bay, đang tự xoay hay người dùng đang kéo.
   - phẳng (không WebGL, bộ vẽ phần mềm, lỗi, mất ngữ cảnh, tự tắt P8): mặt bằng HTML chia khu, mỗi mục một nút; Phóng to, Thu nhỏ đổi tỉ lệ.
   Chữ động chỉ qua textContent. Móc thử: khi trang thử chèn window.__bvThu thì trạng thái màn nằm ở __bvThu.vp (data-model). */
(function () {
  'use strict';
  var BV = window.BV, el = BV.el, goc = document.documentElement;
  var KHU = [['all', 'Toàn cảnh'], ['dh', 'Điều hành'], ['kho', 'Kho và hạ tầng'], ['lv', 'Khu làm việc'], ['ai', 'AI Lab']];
  var TY = { all: 1, dh: 1.55, kho: 1.55, lv: 1.5, ai: 1.55 };
  var HA_TANG = { kho: 1, sync: 1, backup: 1, vault: 1, cloud: 1 };       // phòng ban nối vào hạ tầng thì nằm ở khu Kho và hạ tầng
  var LOI = {
    'may-yeu': 'Máy này vẽ 3D chậm, nên văn phòng hiện dạng phẳng.',
    'mat-ngu-canh': 'Sơ đồ 3D tạm mất hình (máy vừa ngủ dậy hay card màn hình đang bận), nên văn phòng hiện dạng phẳng.',
    khac: 'Máy này không vẽ được 3D, nên văn phòng hiện dạng phẳng. Bấm một phòng hay một bàn để xem.'
  };
  var V = { dang: '', khoang: 0, goc: 0, ty_le: 1, khu: 'all', chon: '', theo: '', tham_quan: false, tu_xoay: false };
  if (window.__bvThu) window.__bvThu.vp = V;
  var MUC = [], s0 = null, khoaDl = '', khoaCt = '', chonSan = 0, tq = 0, tqI = 0, xoayG = 0, C = null;

  var sec = el('section');
  sec.dataset.man = 'van-phong';
  sec.setAttribute('aria-labelledby', 'bv-t-vp');
  sec.hidden = true;
  sec.innerHTML = '<div class="chao"><h1 id="bv-t-vp" tabindex="-1"></h1></div>' +
    '<div class="vp" data-o="vp"><div class="vp-dau"><div class="hang vp-may" data-o="vp-may" role="group"></div><nav class="vp-khu" data-o="vp-khu"></nav></div>' +
    '<div class="vp-bao hang" hidden><p data-o="vp-loi" role="status"></p></div>' +
    '<div class="vp-than"><div class="vp-xem"><div class="vp-canh" data-o="vp-canh" tabindex="0" role="group" hidden><div class="vp-nhan" aria-hidden="true"></div></div>' +
    '<p class="phu vp-goi-y" data-o="vp-goi-y" hidden></p><div class="vp-phang" data-o="vp-phang" tabindex="0" hidden><div class="vp-mb"></div></div></div>' +
    '<section class="the vp-ct" data-o="vp-ct" role="region" aria-live="polite" aria-label="Chi tiết"></section></div></div>';
  document.querySelector('main.giua').appendChild(sec);
  var $ = function (o) { return sec.querySelector('[data-o="' + o + '"]'); };
  var vpEl = $('vp'), canhEl = $('vp-canh'), phangEl = $('vp-phang'), mb = phangEl.firstChild, ctEl = $('vp-ct'), nhanEl = canhEl.firstChild, baoEl = sec.querySelector('.vp-bao');
  sec.querySelector('h1').textContent = 'Sơ đồ văn phòng';
  $('vp-may').setAttribute('aria-label', 'Máy quay');
  $('vp-khu').setAttribute('aria-label', 'Sơ đồ công ty');
  $('vp-goi-y').textContent = 'Kéo để xoay, cuộn để phóng. Bấm một phòng hay một bàn để xem, bấm đúp để tới gần.';
  phangEl.setAttribute('aria-label', 'Mặt bằng văn phòng');
  [['Toàn màn hình', 'vp-full'], ['Phóng to', 'vp-to'], ['Thu nhỏ', 'vp-nho'], ['Tham quan', 'vp-tq'], ['Tự xoay', 'vp-xoay']].forEach(function (x) {
    var b = BV.nut(x[0], x[1], null, 'nho');
    if (x[1] !== 'vp-to' && x[1] !== 'vp-nho') b.setAttribute('aria-pressed', 'false');
    $('vp-may').appendChild(b);
  });
  var veLaiNut = BV.nut('Vẽ lại 3D', 'vp-ve-lai', null, 'nho');
  veLaiNut.hidden = true;
  baoEl.appendChild(veLaiNut);
  var nutLam = function (l) { return sec.querySelector('[data-lam="' + l + '"]'); };
  if (!vpEl.requestFullscreen) nutLam('vp-full').hidden = true;     // trình duyệt không có toàn màn hình: không hiện nút

  /* ---------- mục của văn phòng và trạng thái từng mục ---------- */
  var giam = function () { return goc.dataset.giam !== undefined; };
  var cu = function () { return s0 && typeof s0._tuoi === 'number' && s0._tuoi > 300; };
  function dungMuc(s) {
    var ds = [{ ma: 'cty', ten: s.cong_khai && s.name ? String(s.name) : 'Toà Điều hành', khu: 'dh', loai: 'cty' }];
    (s.phong || []).forEach(function (p) { if (p && p.ma) ds.push({ ma: 'phong:' + p.ma, ten: String(p.ten || p.ma), khu: HA_TANG[p.noi] ? 'kho' : 'dh', loai: 'phong', p: p }); });
    ds.push({ ma: 'kho', ten: 'Kho giấy tờ', khu: 'kho', loai: 'kho' });
    var ten = (s.tram || {}).ten;
    (s.staff || []).forEach(function (u) { if (u && u.name) ds.push({ ma: 'ban:' + u.name, ten: String(u.name), khu: 'lv', loai: 'ban', u: u, minh: u.an === false || u.name === ten }); });
    (s.models || []).forEach(function (m, i) { if (m) ds.push({ ma: 'ai:' + (m.id || i), ten: String(m.name || m.id || 'Máy AI'), khu: 'ai', loai: 'ai', m: m }); });
    return ds;
  }
  var ST_PHONG = { ready: ['ok', 'đang chạy'], wait: ['cho', 'đang chờ'], loi: ['loi', 'có lỗi'], off: ['tat', 'đang tắt'] };
  function tt(m) {
    if (m.loai === 'ban') return cu() ? ['kr', 'Không rõ'] : m.u.online ? ['ok', 'Đang kết nối'] : ['tat', 'Mất kết nối'];
    if (m.loai === 'phong') return m.p.st === 'an' ? ['an', 'không chia sẻ'] : ST_PHONG[m.p.st] || ['tat', 'đang tắt'];
    if (m.loai === 'ai') return (m.m.e || m.m).st === 'ready' ? ['ok', 'sẵn sàng'] : ['tat', 'chưa sẵn sàng'];
    if (m.loai === 'kho') return s0 && s0.kho && s0.kho.files ? ['ok', s0.kho.files + ' file'] : ['an', 'không chia sẻ'];
    return s0 && s0.brain && s0.brain.cli ? ['ok', 'đang chạy'] : ['an', 'không chia sẻ'];
  }
  var mucCua = function (ma) { return MUC.find(function (m) { return m.ma === ma; }) || null; };
  var khuCo = function () { return KHU.filter(function (k) { return k[0] === 'all' || MUC.some(function (m) { return m.khu === k[0]; }); }); };
  var hai = function (n) { return (n < 10 ? '0' : '') + n; };
  function phuKhu(k) {
    var ds = MUC.filter(function (m) { return m.khu === k; }), t = ds.map(tt), on = t.filter(function (x) { return x[0] === 'ok'; }).length;
    if (t.every(function (x) { return x[0] === 'an'; })) return 'không chia sẻ';
    if (k !== 'lv') return on + '/' + ds.length + ' ' + (k === 'ai' ? 'sẵn sàng' : 'đang chạy');
    var luc = s0 && typeof s0._tuoi === 'number' ? new Date(Date.now() - s0._tuoi * 1000) : null, sau = luc ? ', cập nhật lúc ' + hai(luc.getHours()) + ':' + hai(luc.getMinutes()) : '';
    return (t.some(function (x) { return x[0] === 'kr'; }) ? 'không rõ' : on + '/' + ds.length + ' đang kết nối') + sau;
  }
  // 'an' là lớp ẩn chung của trang: chấm "không chia sẻ" dùng lớp kcs
  var cham = function (x) { var c = el('i', ['vp-cham', x[0] === 'an' ? 'kcs' : x[0]]); c.setAttribute('aria-hidden', 'true'); return c; };

  /* ---------- dải khu, mặt bằng phẳng, ô chi tiết ---------- */
  function veKhu() {
    var nav = BV.lai($('vp-khu'));
    khuCo().forEach(function (k) {
      var d = el('div', 'vp-k'), b = BV.nut(k[1], null, { khu: k[0] }, 'nho'), ds = MUC.filter(function (m) { return k[0] !== 'all' && m.khu === k[0]; });
      b.setAttribute('aria-pressed', String(V.khu === k[0]));
      if (ds.length) b.setAttribute('aria-label', k[1] + ', ' + ds.length + ' mục');
      d.appendChild(b);
      if (ds.length) {
        var ul = el('ul', 'vp-ten');
        ul.setAttribute('aria-label', 'Các mục của ' + k[1]);
        ds.forEach(function (m) { var li = el('li'), n = el('button', 'vp-tn', m.ten); n.type = 'button'; n.dataset.vpMuc = m.ma; li.appendChild(n); ul.appendChild(li); });
        d.appendChild(ul);
      }
      nav.appendChild(d);
    });
  }
  function veMb() {
    BV.lai(mb);
    khuCo().filter(function (k) { return k[0] !== 'all'; }).forEach(function (k) {
      var s = el('section', ['vp-kp', k[0]]), h = el('h3', null, k[1] + ' '), ul = el('ul');
      s.dataset.khu = k[0];
      h.appendChild(el('small', 'phu', phuKhu(k[0])));
      s.appendChild(h);
      MUC.filter(function (m) { return m.khu === k[0]; }).forEach(function (m) {
        var x = tt(m), b = el('button', ['vp-o', m.loai]), li = el('li'), nd = el('span');
        b.type = 'button';
        b.dataset.vpMuc = m.ma;
        b.title = m.ten + ': ' + x[1];
        b.appendChild(cham(x));
        nd.appendChild(el('b', null, m.ten));
        nd.appendChild(el('small', 'phu', x[1]));
        b.appendChild(nd);
        li.appendChild(b);
        ul.appendChild(li);
      });
      s.appendChild(ul);
      mb.appendChild(s);
    });
  }
  var dong = function (dl, a, b) { dl.appendChild(el('dt', null, a)); dl.appendChild(el('dd', null, b)); };
  function veCt() {
    var m = mucCua(V.chon), k = JSON.stringify([V.chon, V.theo, m && tt(m), m && (m.u || m.p || m.m), cu()]);
    if (k === khoaCt) return;
    khoaCt = k;
    BV.lai(ctEl);
    if (!m) { ctEl.appendChild(el('p', 'phu', 'Bấm một phòng hay một bàn để xem.')); return; }
    var x = tt(m), h = el('h2', null, m.ten), p = el('p', 'vp-tt'), dl = el('dl', 'vp-dl');
    ctEl.appendChild(h);
    p.appendChild(cham(x));
    p.appendChild(document.createTextNode(m.loai === 'ban' ? x[1] : 'Trạng thái: ' + x[1]));
    ctEl.appendChild(p);
    if (m.loai === 'cty') ctEl.appendChild(el('p', 'phu', 'Nơi điều phối việc của cả công ty. Bàn Việc chỉ xem được văn phòng.'));
    if (m.loai === 'ban') {
      var u = m.u, ag = (u.agents || []).filter(function (a) { return a && a.active !== false; });
      dong(dl, 'Bàn Việc', u.hoat_dong ? 'Bàn Việc đang mở' : 'Bàn Việc đang đóng');
      if (m.minh) {
        dong(dl, 'Trợ lý', ag.length ? ag.map(function (a) { return a.name || 'trợ lý'; }).join(', ') : 'chưa có trợ lý');
        dong(dl, 'Việc', (u.inbox || 0) + ' việc chờ, ' + (u.doing || 0) + ' đang làm, ' + (u.done || 0) + ' đã xong');
        dong(dl, 'Hộp thư', 'Việc giao cho bàn này nằm ở hộp thư của bàn; trợ lý nhận việc và trả kết quả về đó.');
        dong(dl, 'Kỹ năng của bàn', (u.skills || []).length ? u.skills.map(function (k) { return typeof k === 'string' ? k : (k && (k.ten || k.ma)) || ''; }).filter(Boolean).join(', ') : 'chưa có');
      } else dong(dl, 'Trợ lý', ag.length + ' trợ lý');
      ctEl.appendChild(dl);
      var b = BV.nut('Theo dõi', 'vp-theo', null, 'nho');
      b.setAttribute('aria-pressed', String(V.theo === m.ma));
      ctEl.appendChild(b);
    }
  }
  function veChon() {
    [].forEach.call(sec.querySelectorAll('[data-vp-muc]'), function (b) { b.setAttribute('aria-pressed', String(b.dataset.vpMuc === V.chon)); });
    [].forEach.call($('vp-khu').querySelectorAll('[data-khu]'), function (b) { b.setAttribute('aria-pressed', String(b.dataset.khu === V.khu)); });
    var tqN = nutLam('vp-tq'), xn = nutLam('vp-xoay');
    tqN.setAttribute('aria-pressed', String(V.tham_quan));
    tqN.textContent = V.tham_quan ? 'Dừng tham quan' : 'Tham quan';
    xn.setAttribute('aria-pressed', String(V.tu_xoay));
    nutLam('vp-full').setAttribute('aria-pressed', String(document.fullscreenElement === vpEl));
    veCt();
    if (C && C.the) C.the.danh();
  }
  function chon(ma) { V.chon = ma || ''; veChon(); }

  /* ---------- dạng phẳng ---------- */
  function tyLe(t) {
    V.ty_le = Math.round(Math.max(1, Math.min(2.6, t)) * 100) / 100;
    mb.style.width = V.ty_le > 1 ? phangEl.clientWidth + 'px' : '';
    mb.style.zoom = V.ty_le;
  }
  function giuaMb(e) {
    if (!e) return;
    var r = phangEl.getBoundingClientRect(), b = e.getBoundingClientRect();
    phangEl.scrollTo({ left: phangEl.scrollLeft + b.left + b.width / 2 - r.left - r.width / 2, top: phangEl.scrollTop + b.top + b.height / 2 - r.top - r.height / 2 });
  }
  function phangKhu(k) {
    tyLe(TY[k] || 1);
    if (k === 'all') phangEl.scrollTo(0, 0); else giuaMb(mb.querySelector('[data-khu="' + k + '"]'));
  }
  function phang(ly) {
    var dau = V.dang !== 'phang';
    V.dang = 'phang';
    dungTq();
    dungXoay();
    vpEl.classList.add('phang');
    canhEl.hidden = $('vp-goi-y').hidden = true;
    nutLam('vp-tq').hidden = nutLam('vp-xoay').hidden = true;
    phangEl.hidden = false;
    baoEl.hidden = false;
    $('vp-loi').textContent = LOI[ly] || LOI.khac;
    veLaiNut.hidden = !(ly === 'may-yeu' || ly === 'mat-ngu-canh');
    if (dau) {
      veMb();
      veChon();
      requestAnimationFrame(function () { tyLe(V.theo ? 1.5 : TY[V.khu] || 1); });
    }
  }

  /* ---------- dạng 3D ---------- */
  var mauTk = function (T, ten, du) { var v = getComputedStyle(goc).getPropertyValue(ten).trim(); try { return new T.Color(v || du).convertSRGBToLinear(); } catch (e) { return new T.Color(du).convertSRGBToLinear(); } };
  var VUNG = { dh: [-15, -11, -1, -1], kho: [1, -11, 15, -1], lv: [-15, 1, 15, 11], ai: [17, -11, 25, 11] };
  var CO = { cty: [3.4, 2.6, 3.4], phong: [2.4, 1.4, 2.4], kho: [2.8, 1.8, 2.8], ban: [1.9, 0.8, 1.2], ai: [1.2, 2.2, 1.2] };
  var SUC = 96;                        // sức chứa của khối mục; văn phòng đông hơn thì các mục sau không có khối (vẫn có nút ở dải khu)
  function dungCanh(T) {
    var sc = new T.Scene(), cam = new T.PerspectiveCamera(38, 1, 0.5, 400), hop = new T.BoxGeometry(1, 1, 1);
    sc.add(new T.HemisphereLight(0xffffff, 0xd6dce6, 0.9));
    var den = new T.DirectionalLight(0xffffff, 0.75);
    den.position.set(-20, 40, 25);
    sc.add(den);
    var san = new T.InstancedMesh(hop, new T.MeshStandardMaterial({ color: 0xffffff, roughness: 0.9 }), 4);
    var khoi = new T.InstancedMesh(hop, new T.MeshStandardMaterial({ color: 0xffffff, roughness: 0.55 }), SUC);
    var den2 = new T.InstancedMesh(hop, new T.MeshBasicMaterial({ color: 0xffffff }), SUC);
    var vong = new T.Mesh(new T.RingGeometry(1, 1.25, 40), new T.MeshBasicMaterial({ color: mauTk(T, '--dna-chu', '#ededf0'), side: T.DoubleSide }));
    vong.rotation.x = -Math.PI / 2;
    vong.visible = false;
    sc.add(san, khoi, den2, vong);
    var MAU = { cty: mauTk(T, '--dna-p6', '#60a5fa'), phong: mauTk(T, '--dna-p4', '#2dd4bf'), kho: mauTk(T, '--dna-p5', '#a78bfa'), ban: mauTk(T, '--dna-the2', '#1b1b23'), ai: mauTk(T, '--dna-p3', '#f472b6') };
    var DEN = { ok: mauTk(T, '--dna-ok', '#34d399'), tat: mauTk(T, '--dna-tat', '#6b6b76'), kr: mauTk(T, '--dna-cho', '#f5b942'), cho: mauTk(T, '--dna-cho', '#f5b942'), loi: mauTk(T, '--dna-loi', '#f87171'), an: mauTk(T, '--dna-mo', '#7c7b84') };
    var nen = mauTk(T, '--dna-nen2', '#111116'), m4 = new T.Matrix4(), q = new T.Quaternion(), v = new T.Vector3(), s3 = new T.Vector3(), viTri = {};
    var dat = function (im, i, x, y, z, sx, sy, sz) { im.setMatrixAt(i, m4.compose(v.set(x, y, z), q, s3.set(sx, sy, sz))); };
    var oc = new T.OrbitControls(cam, canhEl);
    oc.enablePan = false;
    oc.enableKeys = false;
    oc.minDistance = 6;
    oc.maxDistance = 140;
    oc.maxPolarAngle = 1.3;
    oc.addEventListener('change', function () { if (!bay) BV.canh.veLai(); });
    var nhan = {}, bay = null, tL = 0, dau = true;
    var DIR = new T.Vector3(0.55, 1, 0.8).normalize();

    function xep() {                   // đặt khối theo khu: lưới trong vùng của khu
      var khu = {}, i = 0;
      MUC.forEach(function (m) { (khu[m.khu] = khu[m.khu] || []).push(m); });
      san.count = 0;
      Object.keys(VUNG).forEach(function (k) {
        if (!khu[k]) return;
        var g = VUNG[k];
        dat(san, san.count, (g[0] + g[2]) / 2, -0.05, (g[1] + g[3]) / 2, g[2] - g[0], 0.1, g[3] - g[1]);
        san.setColorAt(san.count++, nen);
      });
      viTri = {};
      Object.keys(khu).forEach(function (k) {
        var g = VUNG[k], ds = khu[k], w = g[2] - g[0] - 2, h = g[3] - g[1] - 2, cot = Math.max(1, Math.ceil(Math.sqrt(ds.length * w / h))), hang = Math.ceil(ds.length / cot);
        ds.forEach(function (m, j) {
          if (i >= SUC) return;
          var c = CO[m.loai], x = g[0] + 1 + (j % cot + 0.5) * w / cot, z = g[1] + 1 + (Math.floor(j / cot) + 0.5) * h / hang;
          viTri[m.ma] = { x: x, z: z, y: c[1], i: i };
          dat(khoi, i, x, c[1] / 2, z, c[0], c[1], c[2]);
          khoi.setColorAt(i, MAU[m.loai]);
          dat(den2, i, x, c[1] + 0.18, z, 0.5, 0.36, 0.5);
          den2.setColorAt(i, DEN[tt(m)[0]] || DEN.an);
          i++;
        });
      });
      khoi.count = den2.count = i;
      [san, khoi, den2].forEach(function (im) { im.instanceMatrix.needsUpdate = true; if (im.instanceColor) im.instanceColor.needsUpdate = true; });
      BV.lai(nhanEl);
      nhan = {};
      MUC.forEach(function (m) { if (viTri[m.ma]) { var e = el('span', 'vp-tag', m.ten); nhanEl.appendChild(e); nhan[m.ma] = e; } });
      danh();
    }
    function danh() {                  // vòng dưới mục đang chọn
      var p = viTri[V.chon];
      vong.visible = !!p;
      if (p) { var r = Math.max.apply(null, CO[mucCua(V.chon).loai]) * 0.75; vong.position.set(p.x, 0.04, p.z); vong.scale.set(r, r, r); }
      BV.canh.veLai();
    }
    var tamKhu = function (k) {
      var ds = MUC.filter(function (m) { return (k === 'all' || m.khu === k) && viTri[m.ma]; }).map(function (m) { return VUNG[m.khu]; });
      if (!ds.length) return null;
      var x0 = Math.min.apply(null, ds.map(function (g) { return g[0]; })), x1 = Math.max.apply(null, ds.map(function (g) { return g[2]; }));
      var z0 = Math.min.apply(null, ds.map(function (g) { return g[1]; })), z1 = Math.max.apply(null, ds.map(function (g) { return g[3]; }));
      return { t: new T.Vector3((x0 + x1) / 2, 0, (z0 + z1) / 2), d: (Math.max(x1 - x0, (z1 - z0) * 1.4) * 1.05 + 4) * Math.max(1, 1.5 / cam.aspect) };
    };
    function toi(t, d, huong) {        // máy quay bay tới tâm t ở khoảng d (giảm chuyển động: nhảy ngay)
      var hg = (huong || cam.position.clone().sub(oc.target)).normalize(), p1 = t.clone().add(hg.multiplyScalar(Math.max(oc.minDistance, Math.min(oc.maxDistance, d))));
      if (giam()) { bay = null; oc.target.copy(t); cam.position.copy(p1); oc.update(); BV.canh.veLai(); return; }
      bay = { t0: -1, p0: cam.position.clone(), q0: oc.target.clone(), p1: p1, q1: t.clone() };
      BV.canh.veLai();
    }
    function khungHinh(w, h) {
      cam.aspect = w / h;
      cam.updateProjectionMatrix();
      if (dau) { dau = false; var z = tamKhu('all'); oc.target.copy(z.t); cam.position.copy(z.t).add(DIR.clone().multiplyScalar(z.d)); oc.update(); }
    }
    var p2 = new T.Vector3();
    function buoc(t) {
      var dong = false, dt = tL ? Math.min(0.1, (t - tL) / 1000) : 0;
      tL = t;
      if (bay) {
        if (bay.t0 < 0) bay.t0 = t;
        var k = Math.min(1, (t - bay.t0) / 700), e = k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;
        cam.position.lerpVectors(bay.p0, bay.p1, e);
        oc.target.lerpVectors(bay.q0, bay.q1, e);
        if (k >= 1) bay = null;
        dong = true;
      } else if (V.tu_xoay && !giam()) {
        var o = cam.position.clone().sub(oc.target), a = 0.35 * dt;
        cam.position.copy(oc.target).add(o.applyAxisAngle(new T.Vector3(0, 1, 0), a));
        dong = true;
      }
      oc.update();
      V.khoang = Math.round(cam.position.distanceTo(oc.target) * 1000) / 1000;
      V.goc = Math.round(oc.getAzimuthalAngle() * 10000) / 10000;
      var r = canhEl.getBoundingClientRect();
      Object.keys(nhan).forEach(function (ma) {
        var p = viTri[ma];
        if (!p) return;
        p2.set(p.x, p.y + 0.9, p.z).project(cam);
        var e = nhan[ma], an = p2.z > 1 || Math.abs(p2.x) > 1.05 || Math.abs(p2.y) > 1.05;
        e.hidden = an;
        if (!an) e.style.transform = 'translate(' + ((p2.x + 1) / 2 * r.width).toFixed(1) + 'px,' + ((1 - p2.y) / 2 * r.height).toFixed(1) + 'px) translate(-50%,-100%)';
      });
      if (!dong) tL = 0;
      return dong;
    }
    var tia = new T.Raycaster(), nd = new T.Vector2();
    function nhat(x, y) {
      var r = canhEl.getBoundingClientRect();
      nd.set((x - r.left) / r.width * 2 - 1, -(y - r.top) / r.height * 2 + 1);
      tia.setFromCamera(nd, cam);
      var h = tia.intersectObject(khoi)[0];
      if (!h) return null;
      return Object.keys(viTri).find(function (ma) { return viTri[ma].i === h.instanceId; }) || null;
    }
    function xoay45() { var o = cam.position.clone().sub(oc.target); cam.position.copy(oc.target).add(o.applyAxisAngle(new T.Vector3(0, 1, 0), Math.PI / 4)); oc.update(); BV.canh.veLai(); }
    function phong(he) { var d = cam.position.distanceTo(oc.target); toi(oc.target.clone(), d * he); }
    function tamMuc(ma) { var p = viTri[ma]; return p ? new T.Vector3(p.x, p.y / 2, p.z) : null; }
    V.dang = '3d';
    var the = { sc: sc, cam: cam, khungHinh: khungHinh, buocT: buoc, xep: xep, danh: danh, nhat: nhat, xoay45: xoay45, phong: phong,
      khu: function (k) { var z = tamKhu(k); if (z) toi(z.t, z.d); },
      toiMuc: function (ma) { var t0 = tamMuc(ma); if (t0) toi(t0, ma === 'kho' || ma === 'cty' ? 18 : 13); } };
    C.the = the;
    xep();
    hien3d();
    return the;
  }
  function hien3d() {
    vpEl.classList.remove('phang');
    canhEl.hidden = $('vp-goi-y').hidden = false;
    phangEl.hidden = baoEl.hidden = true;
    nutLam('vp-tq').hidden = nutLam('vp-xoay').hidden = false;
    var ten = khuCo().filter(function (k) { return k[0] !== 'all'; }).map(function (k) { return k[1]; }).join(', ');
    canhEl.setAttribute('aria-label', 'Văn phòng 3D của công ty nhìn từ trên xuống: ' + ten + '. Sơ đồ công ty ở dưới có đủ các mục.');
    veChon();
  }
  var thuVien = 0;
  function bat3d() {                   // lần mở đầu: 3D vẽ được thì nạp OrbitControls rồi đăng ký cảnh; không thì dạng phẳng
    if (thuVien || V.dang) return;
    var T = window.THREE, ly = goc.dataset.khong3d;
    if (ly || !T || !BV.canh || !BV.canh.dangKy) return phang(ly || 'khong-webgl');
    thuVien = 1;
    canhEl.hidden = false;
    C = { o: canhEl, dung: dungCanh, buoc: function (t) { return C.the ? C.the.buocT(t) : false; }, tat: function (l) { phang(l); } };
    var dk = function () { BV.canh.dangKy('van-phong', C); };
    if (T.OrbitControls) return dk();
    var sc = document.createElement('script');
    sc.src = '/OrbitControls.js';
    sc.onload = function () { if (T.OrbitControls) dk(); else phang('khong-webgl'); };
    sc.onerror = function () { phang('khong-webgl'); };
    document.head.appendChild(sc);
  }

  /* ---------- tham quan, tự xoay ---------- */
  function thuTuTq() {                 // thứ tự như mã cũ: công ty, kho, hai bàn đầu, các phòng ban, máy AI sẵn sàng; mục không có thì bỏ qua
    var ban = MUC.filter(function (m) { return m.loai === 'ban'; }).slice(0, 2), ai = MUC.filter(function (m) { return m.loai === 'ai' && tt(m)[0] === 'ok'; }).slice(0, 2);
    return ['cty', 'kho'].map(mucCua).filter(Boolean).concat(ban, MUC.filter(function (m) { return m.loai === 'phong'; }), ai).map(function (m) { return m.ma; });
  }
  function buocTq() {
    var ds = thuTuTq();
    if (!ds.length) return;
    var ma = ds[tqI++ % ds.length];
    V.khu = '';
    chon(ma);
    if (C && C.the) C.the.toiMuc(ma);
  }
  function dungTq() { if (tq) clearInterval(tq); tq = 0; V.tham_quan = false; }
  function dungXoay() { if (xoayG) clearInterval(xoayG); xoayG = 0; V.tu_xoay = false; }
  function boTheo() { V.theo = ''; }

  /* ---------- nút ---------- */
  BV.lam['vp-full'] = function () {
    if (document.fullscreenElement) { if (document.exitFullscreen) document.exitFullscreen(); return; }
    var p = vpEl.requestFullscreen();
    if (p && p.catch) p.catch(function () { BV.bao('Trình duyệt không cho mở toàn màn hình.', true); });
  };
  document.addEventListener('fullscreenchange', function () { veChon(); });
  BV.lam['vp-to'] = function () { boTheo(); if (V.dang === 'phang') tyLe(V.ty_le + 0.3); else if (C && C.the) C.the.phong(0.78); veChon(); };
  BV.lam['vp-nho'] = function () { boTheo(); if (V.dang === 'phang') tyLe(V.ty_le - 0.3); else if (C && C.the) C.the.phong(1.28); veChon(); };
  BV.lam['vp-tq'] = function () {
    if (V.tham_quan) { dungTq(); veChon(); return; }
    boTheo();
    V.tham_quan = true;
    tqI = 0;
    buocTq();
    tq = setInterval(function () { if (sec.hidden || document.hidden) return; buocTq(); }, 6500);
    veChon();
  };
  BV.lam['vp-xoay'] = function () {
    if (V.tu_xoay) { dungXoay(); veChon(); return; }
    V.tu_xoay = true;
    if (giam()) xoayG = setInterval(function () { if (C && C.the && !sec.hidden) C.the.xoay45(); }, 3000);   // giảm chuyển động: bước 45 độ mỗi 3 giây
    BV.canh.veLai();
    veChon();
  };
  BV.lam['vp-theo'] = function () {
    var m = mucCua(V.chon);
    if (!m || m.loai !== 'ban') return;
    if (V.theo === m.ma) { boTheo(); veChon(); return; }
    dungTq();
    V.theo = m.ma;
    V.khu = '';
    if (V.dang === 'phang') { tyLe(1.5); giuaMb(mb.querySelector('[data-vp-muc="' + CSS.escape(m.ma) + '"]')); } else if (C && C.the) C.the.toiMuc(m.ma);
    veChon();
  };
  BV.vp = { taiLai: function () { location.reload(); } };
  BV.lam['vp-ve-lai'] = function () { location.hash = '#man=van-phong'; BV.vp.taiLai(); };
  function khu(k) {
    dungTq();
    dungXoay();
    boTheo();
    V.khu = k;
    if (V.dang === 'phang') phangKhu(k); else if (C && C.the) C.the.khu(k);
    veChon();
  }
  sec.addEventListener('click', function (e) {
    var b = e.target.closest('[data-khu]');
    if (b && b.closest('[data-o="vp-khu"]')) { khu(b.dataset.khu); return; }
    b = e.target.closest('[data-vp-muc]');
    if (b) { dungTq(); chon(b.dataset.vpMuc); veChon(); }
  });
  /* ô cảnh: bấm (không kéo quá 6 điểm ảnh) chọn khối; kéo, lăn thì thôi tham quan và theo dõi; bấm đúp, Enter bay tới; Home về toàn cảnh */
  var nhan0 = null;
  canhEl.addEventListener('pointerdown', function (e) { nhan0 = { x: e.clientX, y: e.clientY, keo: false }; });
  canhEl.addEventListener('pointermove', function (e) {
    if (!nhan0 || nhan0.keo || Math.abs(e.clientX - nhan0.x) + Math.abs(e.clientY - nhan0.y) < 6) return;
    nhan0.keo = true;
    if (V.tham_quan || V.theo) { dungTq(); boTheo(); veChon(); }
  });
  document.addEventListener('pointermove', function (e) { if (nhan0 && !nhan0.keo && e.buttons && Math.abs(e.clientX - nhan0.x) + Math.abs(e.clientY - nhan0.y) >= 6) { nhan0.keo = true; if (V.tham_quan || V.theo) { dungTq(); boTheo(); veChon(); } } });
  document.addEventListener('pointerup', function (e) {
    var n = nhan0;
    nhan0 = null;
    if (!n || n.keo || !C || !C.the || e.target !== canhEl && !canhEl.contains(e.target)) return;
    var ma = C.the.nhat(e.clientX, e.clientY);
    if (ma) { dungTq(); chon(ma); }
  });
  canhEl.addEventListener('wheel', function () { if (V.theo || V.tham_quan) { dungTq(); boTheo(); veChon(); } }, { passive: true });
  canhEl.addEventListener('dblclick', function () { if (C && C.the && V.chon) { dungTq(); V.khu = ''; C.the.toiMuc(V.chon); veChon(); } });
  canhEl.addEventListener('keydown', function (e) {
    if (e.key === 'Enter' && C && C.the && V.chon) { e.preventDefault(); dungTq(); V.khu = ''; C.the.toiMuc(V.chon); veChon(); }
    if (e.key === 'Home') { e.preventDefault(); khu('all'); }
  });
  phangEl.addEventListener('keydown', function (e) { if (e.key === 'Home' && e.target === phangEl) { e.preventDefault(); khu('all'); } });

  /* ---------- vẽ theo trạng thái ---------- */
  BV.man['van-phong'] = function (s) {
    if (!s) return;
    s0 = s;
    var ds = dungMuc(s), k = JSON.stringify([ds.map(function (m) { return [m.ma, m.ten, m.khu, tt(m)]; }), cu()]);
    MUC = ds;
    if (V.chon && !mucCua(V.chon)) V.chon = '';
    if (V.theo && !mucCua(V.theo)) V.theo = '';
    if (k !== khoaDl) {
      khoaDl = k;
      veKhu();
      if (V.dang === 'phang') { veMb(); tyLe(V.ty_le); }
      if (C && C.the) { C.the.xep(); hien3d(); }
    }
    veChon();
    if (!sec.hidden) moMan();
  };
  function moMan() {
    bat3d();
    if (!chonSan && !V.chon) chonSan = setTimeout(function () {       // mỗi lần mở mà chưa chọn gì: bàn của mình được chọn sẵn sau 0,6 giây
      chonSan = 0;
      var m = MUC.find(function (x) { return x.loai === 'ban' && x.minh; });
      if (m && !V.chon) chon(m.ma);
    }, 600);
  }
  window.addEventListener('hashchange', function () { if (!sec.hidden && s0) moMan(); });
})();
