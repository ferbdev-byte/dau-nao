// Chép từ cong-cu/video-bo-file/src/shared.js (B74), chỉ thêm: o.tong (số chấm mốc, mặc định 5) và o.so_hien (false: không ghi số chương).
// Khung chung của video: dải chương ở trên, cửa sổ ở giữa (màn thật của Bàn Việc nằm trong lớp máy quay), dải phụ đề ở dưới.
// Toạ độ máy quay, con trỏ và vùng sáng tính theo ảnh màn hình 1920x1080; cửa sổ rộng 1800, cao 770.
window.W = {
  NGAN: [['1_DangLam', 'Đang làm', 'var(--n1)'], ['2_ChoDuyet', 'Chờ duyệt', 'var(--n2)'], ['3_DaXong', 'Đã xong', 'var(--n3)']],
  khung(kit, o) {
    const moc = Array.from({ length: o.tong || 5 }, (_, i) => i + 1).map((i) => '<i class="' + (i < o.so ? 'qua' : i === o.so ? 'dang' : '') + '"></i>').join('');
    const g = kit.h('<div class="ground"><div class="luoi"></div><div class="dau"><div class="chuong">' + (o.so_hien !== false ? '<b>' + o.so + '</b>' : '') + '<span></span></div><div class="moc">' + moc + '</div></div>' +
      '<div class="cua"><div class="may">' + (o.trong || '') + '</div>' + (o.ngoai || '') + '</div><div class="phu"></div></div>');
    g.querySelector('.chuong span').textContent = o.ten;
    const phu = g.querySelector('.phu'), ps = o.loi.map((l) => phu.appendChild(kit.el('p', { text: l[1] })));
    kit.stage.append(g);
    return { goc: g, cua: g.querySelector('.cua'), may: g.querySelector('.may'), dau: g.querySelector('.dau'), q: (s) => g.querySelector(s),
      phu(t) {
        ps.forEach((p, i) => {
          const a = o.loi[i][0], b = i + 1 < ps.length ? o.loi[i + 1][0] : 1e9, vao = kit.eo(kit.seg(t, a, a + 0.35));
          p.style.opacity = Math.min(vao, 1 - kit.seg(t, b - 0.25, b));
          p.style.transform = 'translateY(' + ((1 - vao) * 16).toFixed(1) + 'px)';
        });
      } };
  },
  // máy quay: keys [[t, cx, cy, z], ...]; giữa hai mốc thì trượt êm, muốn đứng yên thì lặp lại mốc.
  // Lúc đứng yên thì đứng hẳn (không trôi chậm): hình dễ đọc hơn và tệp xuất nhỏ đi nhiều
  cam(kit, may, keys) {
    return (t) => {
      let i = 0;
      while (i + 1 < keys.length && keys[i + 1][0] <= t) i++;
      const a = keys[i], b = keys[Math.min(i + 1, keys.length - 1)], p = a === b ? 0 : kit.eio(kit.clamp01((t - a[0]) / (b[0] - a[0])));
      const z = kit.lerp(a[3], b[3], p), cx = kit.lerp(a[1], b[1], p), cy = kit.lerp(a[2], b[2], p);
      may.style.transform = 'translate(' + (900 - cx * z).toFixed(2) + 'px,' + (385 - cy * z).toFixed(2) + 'px) scale(' + z.toFixed(4) + ')';
      return { cx, cy, z };
    };
  },
  // con trỏ to: keys [[t, x, y], ...] theo ảnh; bam: các giây bấm chuột
  tro(kit, cua) {
    const el = kit.h('<div class="tro"><div class="tro-vong"></div><svg viewBox="0 0 48 48"><path d="M5 3 L5 39 L14 31 L21 46 L28 43 L21 28 L34 28 Z" style="fill:var(--second);stroke:var(--ground);stroke-width:3;stroke-linejoin:round"/></svg></div>');
    cua.append(el);
    const vong = el.firstChild, mui = el.lastChild;
    return (t, c, keys, bam) => {
      let i = 0;
      while (i + 1 < keys.length && keys[i + 1][0] <= t) i++;
      const a = keys[i], b = keys[Math.min(i + 1, keys.length - 1)], p = a === b ? 0 : kit.eio(kit.clamp01((t - a[0]) / (b[0] - a[0])));
      const x = 900 + (kit.lerp(a[1], b[1], p) - c.cx) * c.z, y = 385 + (kit.lerp(a[2], b[2], p) - c.cy) * c.z, cuoi = keys[keys.length - 1][0];
      el.style.transform = 'translate(' + x.toFixed(1) + 'px,' + y.toFixed(1) + 'px)';
      el.style.opacity = Math.min(kit.seg(t, keys[0][0] - 0.35, keys[0][0]), 1 - kit.seg(t, cuoi + 0.7, cuoi + 1.1));
      let v = 0, s = 1, nhan = 1;
      for (const tb of bam || []) if (t >= tb && t < tb + 0.5) { const q = (t - tb) / 0.5; v = 1 - q; s = kit.lerp(0.35, 1.5, kit.eo(q)); nhan = q < 0.3 ? 0.86 : 1; }
      vong.style.opacity = v; vong.style.transform = 'scale(' + s.toFixed(3) + ')'; mui.style.transform = 'scale(' + nhan + ')';
      return { x, y };
    };
  },
  // vùng sáng: keys [[t0, t1, [x, y, rộng, cao]], ...] theo ảnh
  soi(kit, el, t, keys) {
    let o = 0;
    for (const k of keys) {
      const v = Math.min(kit.seg(t, k[0], k[0] + 0.45), 1 - kit.seg(t, k[1] - 0.3, k[1])), r = k[2];
      if (v > 0) { o = v; el.style.left = (r[0] - 12) + 'px'; el.style.top = (r[1] - 12) + 'px'; el.style.width = (r[2] + 24) + 'px'; el.style.height = (r[3] + 24) + 'px'; }
    }
    el.style.opacity = o;
  },
  hien(kit, el, t, t0, t1) {
    const vao = kit.eo(kit.seg(t, t0, t0 + 0.4)), ra = t1 == null ? 0 : kit.seg(t, t1 - 0.3, t1);
    el.style.opacity = Math.min(vao, 1 - ra);
    return vao;
  },
  // ảnh màn thật của Bàn Việc (chụp bằng src/chup.mjs), nằm trong lớp máy quay
  tam(kit, ten, cls) { return '<img class="tam ' + (cls || '') + '" src="' + kit.assets.url(ten + '.webp') + '" alt="">'; },
  tep(ten, cls, kieu) {
    return '<div class="tep ' + cls + '" style="' + (kieu || '') + '"><svg viewBox="0 0 28 34"><path d="M3 1h14l8 8v22a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V3a2 2 0 0 1 2-2z" style="fill:var(--the);stroke:var(--mo);stroke-width:2"/><path d="M17 1v8h8" style="fill:none;stroke:var(--mo);stroke-width:2"/></svg><span>' + ten + '</span></div>';
  },
  // một thư mục trong ba ngăn: i = 0, 1, 2
  ngan(i, cls, kieu) {
    const n = W.NGAN[i];
    return '<div class="ngan ' + cls + '" style="--m:' + n[2] + ';' + (kieu || '') + '"><svg viewBox="0 0 132 106"><path d="M4 16a10 10 0 0 1 10-10h34l14 14h56a10 10 0 0 1 10 10v60a10 10 0 0 1-10 10H14a10 10 0 0 1-10-10z" style="fill:color-mix(in srgb, var(--m) 26%, var(--ground));stroke:var(--m);stroke-width:5;stroke-linejoin:round"/></svg><b>' + n[0] + '</b><i>' + n[1] + '</i></div>';
  },
};
