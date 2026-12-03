/* Cảnh tủ ba ngăn M26 (three.js r128 đặt sẵn ở /three.min.js). Chỉ minh hoạ: mọi số liệu nằm ở HTML; canvas pointer-events:none, aria-hidden.
   Ngân sách: ≤ 6 lần vẽ, ≤ 462 tam giác (tủ 4 lần vẽ, tờ giấy bay 1), DPR ≤ 1,5 (máy yếu bắt đầu ở 1). Một lịch vẽ duy nhất, chỉ vẽ khi có thay đổi; dừng khi ô bị ẩn.
   Không WebGL, bộ vẽ phần mềm, lỗi dựng hay vẽ, mất ngữ cảnh, máy yếu (P8): dọn hết, về hình tĩnh SVG, ghi lý do ở data-khong3d.
   ui.js gọi bat() sau khi khung và thao tác đã xong. */
(function () {
  'use strict';
  var BV = window.BV = window.BV || {};
  var goc = document.documentElement;
  var st = { rd: null, the: null, cv: null, o: null, o0: null, raf: 0, tat: '', gpu: '', tiLe: 1, giam: false, ro: null, man: '', canh: {}, p8: null,
    cb: null, tang: 3, cham: -1e9, bay: null, soBay: 0 };

  var phanMem = function (ten) { return /SwiftShader|Basic Render|llvmpipe|Software/i.test(String(ten || '')); };

  /* P8 (hàm thuần): dãy khung/giây theo cửa sổ 1 giây (đã bỏ 3 giây khởi động). TB5 là trung bình 5 cửa sổ gần nhất; mỗi cửa sổ TB5 dưới
     ngưỡng thì đồng hồ +1, đạt ngưỡng thì về 0. Đồng hồ tới 2: hạ DPR về 1 (không đặt lại đồng hồ); tới 5: tắt 3D. Ngưỡng 55, màn dưới
     60 Hz thì 0,92 × Hz. Trả {ha, tat, nguong}: số thứ tự giây (từ 1) lúc hạ, lúc tắt; 0 là không. */
  var nguong = function (hz) { return hz < 60 ? 0.92 * hz : 55; };
  function p8Moi(hz) {
    var ng = nguong(hz), gan = [], dong = 0, giay = 0, ha = 0, tat = 0, t0 = -1, dau = -1, cuoi = -1, n = 0;
    function cuaSo(fps) {             // một cửa sổ 1 giây xong: trả 'ha', 'tat' hay null
      if (tat) return null;
      giay++;
      gan.push(fps);
      if (gan.length > 5) gan.shift();
      var tb = gan.reduce(function (a, b) { return a + b; }, 0) / gan.length;
      dong = tb < ng ? dong + 1 : 0;
      if (dong >= 5) { tat = giay; return 'tat'; }
      if (dong >= 2 && !ha) { ha = giay; return 'ha'; }
      return null;
    }
    function khung(t) {               // một khung vẽ lúc t (mili giây, performance.now); trả 'ha', 'tat' hay null
      if (t0 < 0) t0 = t;
      if (t - t0 < 3000) { cuoi = t; return null; }                // 3 giây khởi động không tính
      if (dau < 0 || t - cuoi > 500) { dau = t; n = 0; cuoi = t; return null; }   // vừa vẽ lại sau lúc nghỉ: mở cửa sổ mới
      cuoi = t;
      n++;
      if (t - dau < 1000) return null;
      var fps = n * 1000 / (t - dau);
      dau = t;
      n = 0;
      return cuaSo(fps);
    }
    return { khung: khung, cuaSo: cuaSo, kq: function () { return { ha: ha, tat: tat, nguong: ng }; } };
  }
  function p8(day, hz) {
    var p = p8Moi(hz || 60);
    (day || []).forEach(function (f) { p.cuaSo(f); });
    return p.kq();
  }

  function tat(lyDo) {
    if (st.tat) return;
    st.tat = lyDo;
    goc.dataset.khong3d = lyDo;
    if (st.raf) cancelAnimationFrame(st.raf);
    st.raf = 0;
    [st.the].concat(Object.keys(st.canh).map(function (m) { return st.canh[m].the; })).forEach(function (th) {
      if (th) th.sc.traverse(function (o) {
        if (o.geometry) o.geometry.dispose();
        [].concat(o.material || []).forEach(function (m) { if (m.map) m.map.dispose(); m.dispose(); });
      });
    });
    if (st.rd) st.rd.dispose();
    if (st.ro) st.ro.disconnect();
    if (st.cv) st.cv.remove();
    st.rd = st.the = st.cv = st.ro = null;
    Object.keys(st.canh).forEach(function (m) { baoTat(st.canh[m]); });
  }
  function baoTat(c) { try { if (c.tat) c.tat(st.tat); } catch (e) { /* cảnh hỏng không chặn việc dọn */ } }

  function mauToken(T, ten, du) {
    var v = getComputedStyle(goc).getPropertyValue(ten).trim();
    try { return new T.Color(v || du).convertSRGBToLinear(); } catch (e) { return new T.Color(du).convertSRGBToLinear(); }
  }

  /* Tủ ba tầng: khung 12 hộp, mặt ngăn 3 hộp (màu theo ngăn), 4 cột, một bóng: 4 lần vẽ, 342 tam giác. Tờ giấy bay: 1 lần vẽ, 2 tam giác. */
  function dung(T) {
    var sc = new T.Scene(), cam = new T.PerspectiveCamera(30, 1, 0.1, 100);
    sc.add(new T.HemisphereLight(0xffffff, 0xd6dce6, 0.95));
    var den = new T.DirectionalLight(0xffffff, 0.8);
    den.position.set(-4, 8, 6);
    sc.add(den);
    var nhom = new T.Group();
    nhom.rotation.y = -0.18;
    sc.add(nhom);
    var W = 3.2, D = 2.3, H = 0.42, DAY = 0.07, CACH = 0.95, hop = new T.BoxGeometry(1, 1, 1);
    var khung = new T.InstancedMesh(hop, new T.MeshStandardMaterial({ color: mauToken(T, '--dna-mo', '#7c7b84'), roughness: 0.55 }), 12);
    var mat = new T.InstancedMesh(hop, new T.MeshStandardMaterial({ color: 0xffffff, roughness: 0.45 }), 3);
    var cot = new T.InstancedMesh(new T.CylinderGeometry(0.045, 0.045, 1, 10), new T.MeshStandardMaterial({ color: mauToken(T, '--dna-chu2', '#b4b3b8'), roughness: 0.35, metalness: 0.6 }), 4);
    var MAU = [mauToken(T, '--dna-p4', '#2dd4bf'), mauToken(T, '--dna-cho', '#f5b942'), mauToken(T, '--dna-p6', '#60a5fa')];   // dưới Đã xong, giữa Chờ duyệt, trên Đang làm
    var nen = document.createElement('canvas');
    nen.width = nen.height = 128;
    var g = nen.getContext('2d'), r = g.createRadialGradient(64, 64, 4, 64, 64, 64);
    r.addColorStop(0, 'rgba(15,35,70,.32)');
    r.addColorStop(1, 'rgba(15,35,70,0)');
    g.fillStyle = r;
    g.fillRect(0, 0, 128, 128);
    var bong = new T.Mesh(new T.PlaneGeometry(7, 5), new T.MeshBasicMaterial({ transparent: true, depthWrite: false, map: new T.CanvasTexture(nen) }));
    bong.rotation.x = -Math.PI / 2;
    bong.position.y = 0.01;
    var giay = new T.Mesh(new T.PlaneGeometry(0.46, 0.6), new T.MeshStandardMaterial({ color: 0xffffff, roughness: 0.6, side: T.DoubleSide }));
    giay.visible = false;
    nhom.add(khung, mat, cot, bong, giay);
    var m4 = new T.Matrix4(), q = new T.Quaternion(), v = new T.Vector3(), s = new T.Vector3();
    var dat = function (im, i, x, y, z, sx, sy, sz) { im.setMatrixAt(i, m4.compose(v.set(x, y, z), q, s.set(sx, sy, sz))); };
    var k = 0, i;
    for (i = 0; i < 3; i++) {
      var y = 0.2 + i * CACH;
      dat(khung, k++, 0, y, 0, W, DAY, D);
      dat(khung, k++, 0, y + H / 2, -D / 2, W, H, DAY);
      dat(khung, k++, -W / 2, y + H / 2, 0, DAY, H, D);
      dat(khung, k++, W / 2, y + H / 2, 0, DAY, H, D);
      dat(mat, i, 0, y + 0.12, D / 2, W, 0.24, DAY);
      mat.setColorAt(i, MAU[i]);
    }
    var cao = 0.2 + 2 * CACH + H + 0.25;
    [[-1, -1], [1, -1], [-1, 1], [1, 1]].forEach(function (p, j) { dat(cot, j, p[0] * (W / 2 - 0.06), cao / 2, p[1] * (D / 2 - 0.06), 1, cao, 1); });
    function tang(n) {               // tủ dựng dần (Chuẩn bị máy): n tầng từ dưới lên, đủ ba tầng mới có cột; không thêm lần vẽ nào
      khung.count = 4 * n;
      mat.count = n;
      cot.count = n >= 3 ? 4 : 0;
    }
    var nhin = new T.Vector3(0, 1.25, 0);
    function khungHinh(rong, cao2) {
      cam.aspect = rong / cao2;
      var kx = cam.aspect < 1.25 ? 1.25 / cam.aspect : 1;
      cam.position.set(5.6, 4.6, 7.4).normalize().multiplyScalar(10.5 * kx).add(new T.Vector3(0, 0.6, 0));
      cam.lookAt(nhin);
      cam.updateProjectionMatrix();
    }
    /* mặt trước của ngăn: Đang làm trên cùng, Chờ duyệt giữa, Đã xong dưới cùng */
    var truoc = function (ngan) { return new T.Vector3(0, 0.2 + { xong: 0, cho: 1, lam: 2 }[ngan] * CACH + H + 0.2, D / 2 + 0.3); };
    return { sc: sc, cam: cam, khungHinh: khungHinh, nhom: nhom, tang: tang, giay: giay, truoc: truoc };
  }

  /* Một canvas đi theo ô đang cần (design-decision mục 6): màn khoá giữ tủ to, Chuẩn bị máy giữ tủ dựng dần, còn lại về ô tủ Hôm nay.
     Cảnh đăng ký có ô riêng (c.o) và hàm dựng riêng (c.dung, như màn Văn phòng M21) thì canvas sang ô đó và vẽ cảnh của nó (c.the), dựng lần đầu
     khi màn mở; lỗi dựng thì tắt 3D như tủ. */
  var o3d = function (ten) { return document.querySelector('[data-o3d="' + ten + '"]'); };
  var tenCanh = function () { return st.man === 'khoa' ? 'khoa' : st.cb ? 'chuan-bi' : st.man; };
  var rieng = function () { var c = st.canh[tenCanh()]; return c && c.o ? c : null; };
  var canhVe = function () { var c = rieng(); return c && c.the ? c.the : st.the; };
  function chon() {
    var ten = tenCanh(), r = rieng(), o = r ? r.o : ten === 'khoa' || ten === 'chuan-bi' ? o3d(ten) : st.o0;
    if (r && !r.the && st.rd) { try { r.the = r.dung(window.THREE, st.rd); } catch (e) { return tat('dung-loi'); } }
    if (st.the) {
      st.tang = ten === 'chuan-bi' ? st.cb.tang : 3;
      st.the.tang(st.tang);
      if (ten !== 'khoa') st.the.nhom.rotation.y = -0.18;
    }
    if (o && o !== st.o) {
      st.o = o;
      if (st.cv) o.prepend(st.cv);
      if (st.ro) { st.ro.disconnect(); st.ro.observe(o); }
    }
    doiCo();
  }
  /* Màn khoá: tủ lắc nhẹ trong 30 giây sau lần đụng cuối (chuột, phím) rồi đứng yên; giảm chuyển động thì không lắc. */
  st.canh.khoa = {
    buoc: function (t) {
      var y = -0.18;
      if (!st.giam && t - st.cham < 30000) y += 0.12 * Math.sin(t / 2400);
      st.the.nhom.rotation.y = y;
      return !st.giam && t - st.cham < 30000;
    }
  };
  function cham() {
    st.cham = performance.now();
    if (tenCanh() !== 'khoa' || !st.rd) return;
    if (st.raf) cancelAnimationFrame(st.raf);
    st.raf = 0;
    veLai();
  }
  document.addEventListener('pointermove', cham, { passive: true });
  document.addEventListener('keydown', cham);

  /* Một lịch vẽ: veLai() xin một khung. Mỗi khung chỉ gọi cảnh đã đăng ký của màn đang mở (dangKy): buoc(t) trả đúng là cảnh còn chuyển
     động, thì lịch xin khung kế và đưa performance.now() cho P8: 'ha' thì tỉ lệ điểm ảnh về 1, 'tat' thì tắt 3D ('may-yeu') và báo mọi cảnh.
     Không cảnh nào chuyển động (tủ Hôm nay đứng yên, design-decision mục 5, 6) thì khung vẽ rồi thôi, P8 không lấy mẫu. */
  function ve() {
    st.raf = 0;
    if (!st.rd) return;
    var c = st.canh[tenCanh()], t = performance.now(), dong = false;
    try {
      dong = !!(c && c.buoc && c.buoc(t));
      dong = buocBay(t) || dong;
      var th = canhVe();
      st.rd.render(th.sc, th.cam);
    } catch (e) { return tat('ve-loi'); }
    if (!dong) return;
    var kq = st.p8.khung(t);
    if (kq === 'tat') return tat('may-yeu');
    if (kq === 'ha') { st.tiLe = 1; doiCo(); }
    veLai();
  }
  /* Tờ giấy bay từ ngăn cũ sang ngăn mới theo cung, 900 ms, rồi ẩn (design-decision mục 5). Số trên trang đã đổi trước, không chờ cảnh. */
  function buocBay(t) {
    var b = st.bay, g = st.the.giay;
    if (!b) return false;
    if (b.t0 < 0) b.t0 = t;
    var k = Math.min(1, (t - b.t0) / 900), e = k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;
    g.visible = k < 1;
    g.position.lerpVectors(b.tu, b.den, e);
    g.position.y += Math.sin(Math.PI * e) * 0.9;
    g.position.z += Math.sin(Math.PI * e) * 0.6;
    g.rotation.set(-0.35, 0, Math.sin(Math.PI * e) * 0.5);
    if (k >= 1) st.bay = null;
    return k < 1;
  }
  function bay(tu, den) {
    if (st.tat || st.giam || !st.rd || !st.o || !st.o.getClientRects().length || tu === den) return false;
    st.soBay++;
    st.bay = { t0: -1, tu: st.the.truoc(tu), den: st.the.truoc(den) };
    veLai();
    return true;
  }
  function veLai() {
    if (st.rd && !st.raf && !document.hidden && st.o && st.o.getClientRects().length) st.raf = requestAnimationFrame(ve);
  }
  function doiCo() {
    if (!st.rd || !st.o) return;
    var b = st.o.getBoundingClientRect();
    if (!b.width || !b.height) return;
    st.rd.setPixelRatio(st.tiLe);      // giữ mức đã hạ qua mọi lần đổi cỡ
    st.rd.setSize(b.width, b.height, false);
    canhVe().khungHinh(b.width, b.height);
    veLai();
  }

  /* Tự dò ngữ cảnh trước (three in lỗi ra console khi không tạo được), rồi đưa cho WebGLRenderer. */
  function taoGl(cv, chanPhanMem) {
    var tc = { antialias: true, alpha: true, powerPreference: 'low-power', failIfMajorPerformanceCaveat: chanPhanMem };
    try { return cv.getContext('webgl2', tc) || cv.getContext('webgl', tc); } catch (e) { return null; }
  }

  function bat(o) {
    st.o = st.o0 = o;
    st.giam = goc.dataset.giam !== undefined;
    var T = window.THREE;
    if (!T || !o) return tat('thieu-thu-vien');
    var thu = window.__bvThu || {}, cv = document.createElement('canvas');
    var gl = taoGl(cv, !thu.boQuaPhanMem);
    if (!gl) {                         // trình duyệt từ chối vì chỉ có bộ vẽ phần mềm, hay không có WebGL
      var thuLai = taoGl(document.createElement('canvas'), false), mat = thuLai && thuLai.getExtension('WEBGL_lose_context');
      if (mat) mat.loseContext();
      return tat(thuLai ? 'phan-mem' : 'khong-webgl');
    }
    var x = gl.getExtension('WEBGL_debug_renderer_info');
    st.gpu = String(gl.getParameter(x ? x.UNMASKED_RENDERER_WEBGL : gl.RENDERER) || '');
    cv.setAttribute('aria-hidden', 'true');
    st.cv = cv;
    if (phanMem(st.gpu) && !thu.boQuaPhanMem) return tat('phan-mem');
    try { st.rd = new T.WebGLRenderer({ canvas: cv, context: gl }); } catch (e) { return tat('khong-webgl'); }
    var yeu = (navigator.deviceMemory && navigator.deviceMemory <= 4) || (navigator.hardwareConcurrency && navigator.hardwareConcurrency <= 4);
    st.tiLe = Math.min(window.devicePixelRatio || 1, yeu ? 1 : 1.5);
    st.p8 = p8Moi(60);
    st.rd.outputEncoding = T.sRGBEncoding;
    st.rd.setClearColor(0x000000, 0);
    cv.addEventListener('webglcontextlost', function (e) { e.preventDefault(); tat('mat-ngu-canh'); });
    try { st.the = dung(T); } catch (e) { return tat('dung-loi'); }
    o.prepend(cv);
    if (window.ResizeObserver) { st.ro = new ResizeObserver(doiCo); st.ro.observe(o); } else window.addEventListener('resize', doiCo);
    document.addEventListener('visibilitychange', veLai);
    chon();
  }

  BV.canh = {
    bat: bat,
    p8: p8,
    p8Moi: p8Moi,
    p8Lai: function () { if (st.rd && !st.tat) st.p8 = p8Moi(60); },   // đo lại từ đầu (3 giây khởi động); đã tắt thì không bật lại
    phanMem: phanMem,
    datMan: function (ten) { st.man = ten; chon(); },
    /* Chuẩn bị máy (man/chuan-bi.js): d là khoá lo_drive đang bày, null khi thẻ ẩn. Số tầng = số bước đã xong. */
    chuanBi: function (d) {
      st.cb = d ? { tang: (Array.isArray(d.dong) ? d.dong : []).filter(function (x) { return x && x.tt === 'xong'; }).length } : null;
      chon();
    },
    dangKy: function (man, c) { st.canh[man] = c; if (st.tat) baoTat(c); else if (c.o) chon(); else veLai(); },
    veLai: veLai,
    datGiam: function (g) { st.giam = !!g; veLai(); },
    bay: bay,
    tt: function () { return { dpr: st.rd ? st.rd.getPixelRatio() : st.tiLe, giam: st.giam, tat: st.tat, gpu: st.gpu, o: st.o ? st.o.dataset.o3d : '', tang: st.tang, bay: st.soBay }; },
    thongSo: function () { if (!st.rd) return null; var i = st.rd.info.render; return { ve: i.calls, tam_giac: i.triangles }; }
  };
})();
