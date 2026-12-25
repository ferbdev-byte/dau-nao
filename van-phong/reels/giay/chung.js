// B243: đồ nghề giấy cắt dán cho video Reel dọc 9:16 (kiểu explainer-video "Storybook Paper-Cut", tô theo màu thương hiệu).
// Chép từ bộ dùng chung của video mẫu chủ đã duyệt (B233, B235), bỏ tên công ty viết cứng: tên, logo, ảnh linh vật do máy chủ đưa vào lúc dựng.
// Mọi hình là hàm của thời gian (không Math.random, không Date.now). Chạy trên runtime của engine explainer-video (/core/runtime).
import { ExplainerStage } from '/core/runtime/stage.js';
import { TAU, clamp, lerp, Easing, createRng, noise2D } from '/core/runtime/motion.js';

export { TAU, clamp, lerp, Easing, createRng };
export const K = {
  green: '#104028', mid: '#1C5A38', leaf: '#3F9150', lime: '#D4EF5C', stone: '#EDEEE9', paper: '#F8F8F4',
  jade: '#DCEDE8', gold: '#DDAF26', ink: '#0B2A1B', red: '#D8342C', white: '#FFFFFF', bar: '#B9C0B7', toi: '#07180F',
  san: '#D5DBD2', sanNgoc: '#C3D2C6', bia: '#D9C9A3',          // bia: giấy bìa nâu nhạt (thùng giấy, bao tải)
};
export const F_VN = 'BeVN, "Segoe UI", sans-serif', F_BL = 'Baloo, BeVN, sans-serif';
export const SCR = { x: 540, y: 1012, r: 388 };             // vùng tròn cắt linh vật từ ảnh gốc 1080x1920
export const tw = (t, a, b, e = Easing.easeOutCubic) => e(clamp((t - a) / (b - a), 0, 1));

// moc(i, k): lúc câu phụ đề thứ k của cảnh i bắt đầu, tính từ đầu cảnh. Hình bám theo lời bằng các mốc này.
// Cảnh chỉ có một câu thì mốc câu thứ hai lấy ở 45% cảnh.
export const taoMoc = ({ DUR, CUT, PHU_DE }) => (i, k = 0) => {
  const q = PHU_DE.filter((x) => x.c === i)[k];
  if (q) return q.s - CUT[i];
  return k ? ((i + 1 < CUT.length ? CUT[i + 1] : DUR) - CUT[i]) * .45 : .1;
};
// ten: hai dòng tên trên thẻ kết; logo: tệp logo trong thư mục dựng; suKien: mảng tiếng động, các mẫu cảnh ghi thêm vào trước khi chạy.
export function taoKhung({ id, title, lich, suKien, ten, logo }) {
  const { DUR, CUT, PHU_DE } = lich;
  const st = new ExplainerStage({ id, title, aspect: '9:16', duration: DUR, fps: 30, bg: K.stone, events: suKien });
  const c = st.ctx, W = st.W, H = st.H;
  const A = {};
  let GIAY = null;

  // ---------- đồ nghề ----------
  function at(x, y, s, r, ve, sy = s) {
    if (Math.abs(s) < .02) return;
    c.save(); c.translate(x, y); c.rotate(r); c.scale(s, sy); ve(); c.restore();
  }
  function fade(a, ve) { if (a <= .003) return; c.save(); c.globalAlpha *= clamp(a, 0, 1); ve(); c.restore(); }
  function hcn(x, y, w, h, r = 0) { const p = new Path2D(); p.roundRect(x, y, w, h, r); return p; }
  function tron(x, y, r) { const p = new Path2D(); p.arc(x, y, r, 0, TAU); return p; }
  function daGiac(d) { const p = new Path2D(); d.forEach(([x, y], i) => (i ? p.lineTo(x, y) : p.moveTo(x, y))); p.closePath(); return p; }
  const tron2 = (a, b, u) => ({ x: lerp(a.x, b.x, u), y: lerp(a.y, b.y, u), r: lerp(a.r, b.r, u), s: lerp(a.s, b.s, u) });
  function net(d, mau, w, kin = false) {            // nét bút: đường gấp khúc hay chuỗi lệnh SVG
    c.save(); c.strokeStyle = mau; c.lineWidth = w; c.lineCap = 'round'; c.lineJoin = 'round';
    if (typeof d === 'string') c.stroke(new Path2D(d));
    else { c.beginPath(); d.forEach(([x, y], i) => (i ? c.lineTo(x, y) : c.moveTo(x, y))); if (kin) c.closePath(); c.stroke(); }
    c.restore();
  }

  // Một mảnh giấy cắt: bóng đổ mềm, mảng màu phẳng, viền mực mảnh.
  function cat(p, mau, { vien = K.ink, w = 3, bong = 1 } = {}) {
    c.save();
    if (bong > 0) { c.shadowColor = 'rgba(11,42,27,.30)'; c.shadowBlur = 12 * bong; c.shadowOffsetX = 5 * bong; c.shadowOffsetY = 8 * bong; }
    c.fillStyle = mau; c.fill(p);
    c.restore();
    if (vien && w > 0) { c.save(); c.strokeStyle = vien; c.lineWidth = w; c.lineJoin = 'round'; c.lineCap = 'round'; c.stroke(p); c.restore(); }
  }

  // Hạt giấy đứng yên phủ lên mọi cảnh: vệt loang lớn, hạt mịn, sợi giấy.
  function taoGiay() {
    const g = document.createElement('canvas'); g.width = W; g.height = H;
    const x = g.getContext('2d'), r = createRng(2412);
    const lop = (w, h, mau) => {
      const k = document.createElement('canvas'); k.width = w; k.height = h;
      const kx = k.getContext('2d'), im = kx.createImageData(w, h);
      for (let yy = 0, i = 0; yy < h; yy++) for (let xx = 0; xx < w; xx++, i += 4) {
        const v = mau(xx, yy), sang = v > 0;
        im.data[i] = sang ? 255 : 11; im.data[i + 1] = sang ? 255 : 42; im.data[i + 2] = sang ? 246 : 27; im.data[i + 3] = Math.abs(v);
      }
      kx.putImageData(im, 0, 0);
      return k;
    };
    x.drawImage(lop(135, 240, (xx, yy) => 6 * noise2D(xx / 21, yy / 18, 7) + 4 * noise2D(xx / 6, yy / 7, 61)), 0, 0, W, H);
    x.drawImage(lop(W, H, () => 15 * (r() + r() - 1)), 0, 0);
    x.lineCap = 'round';
    for (let i = 0; i < 1100; i++) {
      const fx = r() * W, fy = r() * H, a = r() * TAU, l = 6 + r() * 24;
      x.strokeStyle = r() > .5 ? 'rgba(255,255,255,.11)' : 'rgba(11,42,27,.07)'; x.lineWidth = .8 + r();
      x.beginPath(); x.moveTo(fx, fy); x.lineTo(fx + Math.cos(a) * l, fy + Math.sin(a) * l); x.stroke();
    }
    return g;
  }

  // Tường + sàn giấy (mép sàn cắt tay).
  function nen(tuong, san, y = 1250, seed = 1) {
    c.fillStyle = tuong; c.fillRect(0, 0, W, H);
    if (!san) return;
    const r = createRng(seed), p = new Path2D(); p.moveTo(-20, y);
    for (let x = 70; x < W; x += 110) p.lineTo(x, y + (r() - .5) * 9);
    p.lineTo(W + 20, y); p.lineTo(W + 20, H + 20); p.lineTo(-20, H + 20); p.closePath();
    c.save(); c.shadowColor = 'rgba(11,42,27,.20)'; c.shadowBlur = 16; c.shadowOffsetY = -5; c.fillStyle = san; c.fill(p); c.restore();
  }

  // Nhãn "Video minh họa" luôn bật, góc trên trái.
  function nhan() {
    const x = 72, y = 140, h = 54, chu = 'Video minh họa';
    c.save(); c.font = `700 26px ${F_VN}`; const w = c.measureText(chu).width + 46; c.restore();
    cat(hcn(x, y, w, h, 27), K.green, { vien: 'rgba(248,248,244,.55)', w: 2, bong: .5 });   // viền sáng để nhãn không chìm trên nền xanh đậm
    st.drawText(chu, x + 23, y + h / 2 + 1, { size: 26, weight: 700, family: F_VN, color: K.paper, baseline: 'middle', role: 'chip' });
  }

  // Huy hiệu tròn viền trắng (logo, linh vật). vung = vùng tròn cắt từ ảnh gốc.
  function huyHieu(anh, x, y, r, rot = 0, vung = null) {
    if (r < 1 || !anh) return;
    at(x, y, 1, rot, () => {
      cat(tron(0, 0, r * 1.09), K.white, { vien: 'rgba(11,42,27,.45)', w: 2 });
      c.save(); c.clip(tron(0, 0, r));
      if (vung) c.drawImage(anh, vung.x - vung.r, vung.y - vung.r, vung.r * 2, vung.r * 2, -r, -r, r * 2, r * 2);
      else c.drawImage(anh, -r * 1.05, -r * 1.05, r * 2.1, r * 2.1);
      c.restore();
    });
  }
  // Linh vật: dang 'cuoi' | 'giat' (giật mình) | 'lo' (lo lắng) | 'quyet' (quyết tâm). u: 0..1 lúc bật ra.
  const DANG = ['cuoi', 'giat', 'lo', 'quyet'];
  function scrapoo(dang, x, y, r, u, tau, nghieng = 0) { huyHieu(A[dang] || A.cuoi, x, y, r * u, nghieng + Math.sin(tau * 2.2) * .03, SCR); }

  // Dấu đỏ đóng mạnh. u: 0..1.
  function dau(x, y, rot, u, chu, size) {
    if (u <= 0 || !chu) return;
    c.save(); c.globalAlpha *= clamp(u * 4, 0, 1) * .94;
    c.save(); c.font = `800 ${size}px ${F_VN}`; c.letterSpacing = '3px'; let w = c.measureText(chu).width; c.restore();
    if (w > 640) { size = Math.floor(size * 640 / w); w = 640; }      // chữ dài: thu cỡ để lúc to nhất (x1.55) dấu vẫn cách mép khung
    at(x, y, lerp(1.55, 1, Easing.easeInCubic(u)), rot, () => {
      const bw = w + 72, bh = size * 1.6;
      c.strokeStyle = K.red; c.lineJoin = 'round';
      c.lineWidth = 9; c.stroke(hcn(-bw / 2, -bh / 2, bw, bh, 14));
      c.lineWidth = 3; c.stroke(hcn(-bw / 2 + 14, -bh / 2 + 14, bw - 28, bh - 28, 7));
      st.drawText(chu, 0, size * .36, { size, weight: 800, family: F_VN, color: K.red, align: 'center', letterSpacing: 3, role: 'stamp' });
    });
    c.restore();
  }

  // Phụ đề thương hiệu: Baloo trắng viền xanh đậm, một cụm từ khóa vàng chanh, dòng cuối ở y = 1440.
  function phuDe(t) {
    const q = PHU_DE.find((x) => t >= x.s && t < x.e);
    if (!q || !q.l || !q.l.length) return;
    const a = Math.min(clamp((t - q.s) / .1, 0, 1), clamp((q.e - t) / .1, 0, 1));
    const nay = lerp(.86, 1, Easing.easeOutBack(clamp((t - q.s) / .22, 0, 1)));
    let size = 68;
    c.save(); c.font = `800 ${size}px ${F_BL}`; const rong = Math.max(...q.l.map((s) => c.measureText(s).width)); c.restore();
    if (rong > 900) size = Math.floor(size * 900 / rong * 10) / 10;
    const n = q.l.length, cach = size * 1.15, yGiua = 1440 - (n - 1) * cach / 2 - size * .3;
    at(540, yGiua, nay, 0, () => q.l.forEach((s, i) => {
      const y = 1440 - (n - 1 - i) * cach - yGiua;
      st.drawText(s, 0, y, { size, weight: 800, family: F_BL, color: K.white, align: 'center', strokeColor: K.ink, strokeWidth: 14, alpha: a, role: 'caption' });
      const j = q.k ? s.indexOf(q.k) : -1;
      if (j < 0) return;
      c.save(); c.globalAlpha *= a; c.font = `800 ${size}px ${F_BL}`; c.textAlign = 'left'; c.textBaseline = 'alphabetic'; c.fillStyle = K.lime;
      c.fillText(q.k, -c.measureText(s).width / 2 + c.measureText(s.slice(0, j)).width, y);
      c.restore();
    }));
  }

  // Nhãn chữ trên một mảnh giấy màu, gốc ở giữa nhãn. Chữ dài thì thu cỡ để vừa rong.
  function nhanGiay(chu, { size = 34, mau = K.lime, rong = 420, an = false, vai = 'label' } = {}) {
    if (!chu) return;
    c.save(); c.font = `800 ${size}px ${F_VN}`; let w = c.measureText(chu).width; c.restore();
    if (w > rong) { size = Math.floor(size * rong / w); w = rong; }
    const bw = w + 44, bh = size * 1.9;
    cat(hcn(-bw / 2, -bh / 2, bw, bh, 14), mau, { w: 3, bong: .5 });
    st.drawText(chu, 0, size * .36, { size, weight: 800, family: F_VN, color: K.ink, align: 'center', decorative: an, role: vai });
  }

  // ---------- đồ vật dùng chung ----------
  function soi(dai, seed, rong = 17) {            // một sợi giấy vụn
    cat(hcn(-rong / 2, -dai / 2, rong, dai, 2), K.white, { w: 2, bong: .3 });
    c.fillStyle = K.bar; const r = createRng(seed);
    for (let y = -dai / 2 + 7; y < dai / 2 - 9; y += 11) if (r() > .22) c.fillRect(-rong / 2 + 3.5, y, rong - 7, 5);
  }
  function dongChu(x, y, ds, cao = 12) { c.fillStyle = K.bar; for (const [dy, w] of ds) c.fillRect(x, y + dy, w, cao); }   // các thanh xám thay cho chữ
  function toGiay(w, h) {                          // một tờ tài liệu không chữ
    cat(hcn(-w / 2, -h / 2, w, h, 3), K.white, { w: 3, bong: .7 });
    c.fillStyle = K.ink; c.fillRect(-w * .28, -h / 2 + 26, w * .56, 16);
    c.fillStyle = K.bar;
    for (let y = -h / 2 + 64; y < h / 2 - 24; y += 26) c.fillRect(-w / 2 + 26, y, w - 52 - (((y * 7) % 60) + 60) % 60, 11);
  }
  function tich(x, y, s, mau = K.green, w = 10) { net([[x - 17 * s, y + 1 * s], [x - 5 * s, y + 14 * s], [x + 19 * s, y - 13 * s]], mau, w * s); }   // dấu tích
  function chuKy(x, y, s = 1, mau = K.ink) { at(x, y, s, 0, () => net('M0 0 q18 -36 32 -8 t28 -8 t26 6 t34 -16', mau, 3.5)); }                  // nét chữ ký, không phải tên ai
  function sotRac(x, y, truoc) {                   // sọt rác: gọi hai lần, phần sau (miệng) rồi phần trước (thân)
    const wt = 172, wb = 128, h = 250;
    if (!truoc) {
      const m = new Path2D(); m.ellipse(x, y, wt, 36, 0, 0, TAU);
      cat(m, K.toi, { vien: K.lime, w: 7, bong: 0 });
      return;
    }
    const than = new Path2D();
    than.ellipse(x, y, wt, 36, 0, Math.PI, 0, true);
    than.lineTo(x + wb, y + h); than.quadraticCurveTo(x, y + h + 22, x - wb, y + h); than.closePath();
    cat(than, K.green);
    c.save(); c.clip(than); c.strokeStyle = 'rgba(212,239,92,.5)'; c.lineWidth = 3;
    for (let i = -6; i <= 6; i++) { c.beginPath(); c.moveTo(x + i * 30, y - 10); c.lineTo(x + i * 22, y + h + 30); c.stroke(); }
    for (let j = 1; j <= 3; j++) { c.beginPath(); c.ellipse(x, y + j * 64, lerp(wt, wb, j * 64 / h), 32, 0, 0, Math.PI); c.stroke(); }
    c.restore();
    const vanh = new Path2D(); vanh.ellipse(x, y, wt, 36, 0, 0, Math.PI);
    c.save(); c.strokeStyle = K.lime; c.lineWidth = 10; c.lineCap = 'round'; c.stroke(vanh); c.restore();
  }
  function dauVang() {           // con dấu giấy vàng có ruy băng (không chữ, không quốc huy)
    for (const d of [-1, 1]) cat(daGiac([[d * 8, 30], [d * 46, 118], [d * 22, 104], [d * 6, 126]]), K.leaf, { w: 2.5, bong: .4 });
    const p = new Path2D();
    for (let i = 0; i < 28; i++) { const a = i / 28 * TAU, r = i % 2 ? 62 : 72; if (i) p.lineTo(Math.cos(a) * r, Math.sin(a) * r); else p.moveTo(r, 0); }
    p.closePath();
    cat(p, K.gold, { w: 3 });
    cat(tron(0, 0, 40), K.paper, { w: 3, bong: 0 });
    tich(0, 0, 1);
  }

  // Xe thu gom nhìn ngang, đầu xe bên phải. Gốc (0, 0) ở giữa xe, trên mặt đường. quay: góc bánh xe; thung(): phần vẽ thêm trên thùng xe.
  function xe({ quay = 0, thung = null } = {}) {
    cat(hcn(-330, -438, 480, 330, 18), K.green);                                                    // thùng xe
    const cab = new Path2D();
    cab.moveTo(150, -108); cab.lineTo(150, -332); cab.lineTo(262, -332); cab.quadraticCurveTo(318, -322, 330, -232); cab.lineTo(330, -108); cab.closePath();
    cat(cab, K.mid);
    cat(daGiac([[178, -306], [258, -306], [298, -236], [178, -236]]), K.jade, { w: 2.5, bong: 0 });  // kính
    cat(hcn(196, -214, 44, 10, 5), K.ink, { vien: null, bong: 0 });                                  // tay nắm cửa
    cat(hcn(298, -168, 38, 24, 6), K.gold, { w: 2.5, bong: 0 });                                     // đèn
    cat(hcn(-342, -116, 686, 32, 8), K.ink, { vien: null, bong: .4 });                               // gầm
    if (thung) thung();
    for (const x of [-212, 224]) at(x, -58, 1, quay, () => {                                         // bánh
      cat(tron(0, 0, 58), K.ink, { vien: null, bong: .5 });
      cat(tron(0, 0, 27), K.lime, { w: 2.5, bong: 0 });
      for (let k = 0; k < 3; k++) net([[0, 0], [Math.cos(k * TAU / 3) * 25, Math.sin(k * TAU / 3) * 25]], K.ink, 4);
    });
  }

  // Xe thu gom có cửa thùng bên hông. dong 0..1: cửa cuốn kéo xuống; trong(): đồ đã nằm trong thùng; tren(): vẽ lên cửa cuốn khi đã đóng hẳn.
  function xeThung({ quay = 0, dong = 0, trong = null, tren = null } = {}) {
    xe({
      quay,
      thung: () => {
        const cua = hcn(-296, -404, 412, 262, 12);
        cat(cua, K.toi, { vien: null, bong: 0 });
        c.save(); c.clip(cua);
        if (trong) trong();
        if (dong > 0) {
          c.fillStyle = K.mid; c.fillRect(-296, -404, 412, 262 * dong);
          c.strokeStyle = 'rgba(11,42,27,.45)'; c.lineWidth = 3;
          for (let y = -404 + 262 * dong - 22; y > -404; y -= 34) { c.beginPath(); c.moveTo(-296, y); c.lineTo(116, y); c.stroke(); }
          c.fillStyle = K.lime; c.fillRect(-296, -404 + 262 * dong - 12, 412, 12);
        }
        c.restore();
        c.save(); c.strokeStyle = K.lime; c.lineWidth = 6; c.stroke(cua); c.restore();
        if (dong >= 1 && tren) tren();
        huyHieu(A.logo, 238, -170, 34);                                                             // logo trên cửa cabin
      },
    });
  }

  // Bìa kẹp có một tờ biên bản, gốc ở giữa bìa (rộng 540, cao 740). dong: nhãn từng dòng ('' = chỉ có thanh xám); u[k] 0..1: dấu tích dòng k; ky 0..1: hai nét chữ ký.
  function biaKep({ tieuDe, dong, u, ky = 0, an = false }) {
    cat(hcn(-270, -370, 540, 740, 18), K.bia, { w: 3 });
    cat(hcn(-236, -318, 472, 660, 6), K.white, { w: 2.5, bong: .3 });
    cat(hcn(-92, -400, 184, 66, 12), K.ink, { vien: null, bong: .4 });                              // kẹp
    cat(hcn(-56, -386, 112, 22, 8), K.bar, { vien: null, bong: 0 });
    st.drawText(tieuDe, 0, -226, { size: 40, weight: 800, family: F_VN, color: K.ink, align: 'center', maxWidth: 430, decorative: an, role: 'title' });
    cat(hcn(-60, -200, 120, 8, 4), K.leaf, { vien: null, bong: 0 });
    const cach = dong.length > 2 ? 122 : 158;
    dong.forEach((s, k) => {
      const y = -104 + k * cach;
      cat(tron(-176, y, 32), u[k] > 0 ? K.lime : K.white, { w: 3, bong: 0 });
      if (u[k] > 0) tich(-176, y, .9 * Easing.easeOutBack(clamp(u[k], 0, 1)));
      if (s) st.drawText(s, -124, y + 6, { size: 38, weight: 700, family: F_VN, color: K.ink, maxWidth: 330, decorative: an, role: 'label' });
      dongChu(-124, y + (s ? 30 : -18), s ? [[0, 300]] : [[0, 320], [26, 236]], 11);
    });
    fade(ky, () => { for (const x of [-190, 44]) { chuKy(x, 250); c.fillStyle = K.bar; c.fillRect(x - 6, 264, 152, 5); } });
  }

  // Mặt tiền một cơ sở bằng giấy cắt. Gốc ở giữa chân nhà. kieu: 'cong' (chữ thập xanh lá) | 'sao' (ngôi sao) | 'giay' (tờ giấy, cho văn phòng).
  function nha({ w, h, mau = K.paper, mai = K.green, kieu = 'cong', ten = '', co = 34, an = false, tang = 2 }) {
    cat(hcn(-w / 2, -h, w, h, 6), mau, { w: 3 });
    cat(hcn(-w / 2 - 14, -h - 26, w + 28, 40, 8), mai, { w: 3, bong: .5 });                          // mái
    const o = (w - 60) / 3;
    for (let j = 0; j < tang; j++) for (let i = 0; i < 3; i++) cat(hcn(-w / 2 + 30 + i * o + 9, -h + 148 + j * 92, o - 18, 60, 5), K.jade, { w: 2.5, bong: 0 });   // cửa sổ
    cat(hcn(-34, -92, 68, 92, 6), K.mid, { w: 2.5, bong: 0 });                                       // cửa
    cat(tron(18, -44, 5), K.lime, { vien: null, bong: 0 });
    cat(hcn(-w / 2 + 16, -h + 32, w - 32, 84, 12), K.white, { w: 2.5, bong: 0 });                    // biển
    at(-w / 2 + 62, -h + 74, 1, 0, () => {
      if (kieu === 'cong') { c.fillStyle = K.leaf; c.fillRect(-9, -26, 18, 52); c.fillRect(-26, -9, 52, 18); }
      else if (kieu === 'giay') { cat(hcn(-20, -26, 40, 52, 4), K.paper, { w: 2.5, bong: 0 }); dongChu(-12, -12, [[0, 24], [12, 18], [24, 24]], 5); }
      else cat(daGiac([[0, -28], [8, -8], [28, 0], [8, 8], [0, 28], [-8, 8], [-28, 0], [-8, -8]]), K.gold, { w: 2, bong: 0 });
    });
    st.drawText(ten, 36, -h + 86, { size: co, weight: 800, family: F_VN, color: K.ink, align: 'center', maxWidth: w - 124, decorative: an, role: 'label' });
  }

  // Máy hủy giấy công nghiệp: tâm x = 430, chân chạm sàn y = 1250. chay 0..1: máy đang chạy; cao 0..1: đống sợi; nap(): thứ đang vào phễu.
  const DONG = (() => {
    const r = createRng(31), a = [];
    for (let i = 0; i < 56; i++) {
      const h = Math.pow(r(), 1.6);
      a.push({ h, x: (r() - .5) * 410 * (1 - h * .6), y: -8 - h * 100, rot: (r() - .5) * 2.7, dai: 84 + r() * 66, seed: i + 40 });
    }
    return a.sort((p, q) => p.h - q.h);
  })();
  function mayHuy(tau, chay = 1, cao = 1, nap = () => toGiay(214, 290)) {
    const cx = 430;
    for (const d of [-1, 1]) cat(hcn(cx + d * 204 - 15, 846, 30, 408, 5), K.ink, { vien: null, bong: .5 });   // chân máy
    for (let i = 0; i < 16; i++) {                                                                            // sợi đang rơi
      const ph = (tau * .6 + i * .1873) % 1, x = cx - 135.5 + ((i * 7) % 10) * 30.3, y = lerp(800, 1190, ph * (.4 + .6 * ph));
      fade(clamp((1 - ph) * 5, 0, 1) * chay, () => at(x, y, 1, Math.sin(tau * 2.4 + i * 1.9) * .34 * ph, () => soi(150 - 22 * (i % 3), i)));
    }
    for (const s of DONG) if (s.h <= cao) at(cx + s.x, 1246 + s.y, 1, s.rot, () => soi(s.dai, s.seed));       // đống sợi lớn dần
    cat(daGiac([[cx - 262, 292], [cx + 262, 292], [cx + 176, 474], [cx - 176, 474]]), K.green);               // phễu nạp
    cat(daGiac([[cx - 224, 312], [cx + 224, 312], [cx + 156, 458], [cx - 156, 458]]), K.toi, { vien: null, bong: 0 });
    c.save(); { const v = new Path2D(); v.rect(-400, -700, W + 800, 1158); c.clip(v); }
    for (let k = 0; k < 2; k++) {
      const ph = (tau / 2.6 + k * .5) % 1;
      fade(chay, () => at(cx + (k ? -14 : 34) * (1 - ph), lerp(196, 540, ph), 1, lerp(k ? -.16 : .26, 0, ph), nap));
    }
    c.restore();
    cat(hcn(cx - 232, 466, 464, 390, 26), K.green);                                                           // thân máy và cửa sổ cắt
    c.fillStyle = K.leaf;
    for (const [bx, by] of [[cx - 208, 490], [cx + 208, 490], [cx - 208, 832], [cx + 208, 832]]) { c.beginPath(); c.arc(bx, by, 6, 0, TAU); c.fill(); }
    const cs = hcn(cx - 190, 514, 380, 232, 16);
    cat(cs, K.toi, { vien: null, bong: 0 });
    c.save(); c.clip(cs);
    c.fillStyle = K.white; c.fillRect(cx - 150, 500, 300, 112);
    c.fillStyle = K.bar;
    for (let y = 488 + (tau * 150) % 26; y < 604; y += 26) c.fillRect(cx - 128, y, 256, 9);
    for (let i = 0; i < 10; i++) {
      const x = cx - 145 + i * 30.3 + Math.sin(tau * 8 + i * 2.1) * 1.6;
      c.fillStyle = K.white; c.fillRect(x, 640, 19, 120);
      c.fillStyle = K.bar;
      for (let y = 640 + (tau * 150 + i * 9) % 22; y < 760; y += 22) c.fillRect(x + 3, y, 13, 6);
    }
    for (let i = 0; i < 12; i++) cat(hcn(cx - 167 + i * 30.3, 560, 20, 92, 7), K.leaf, { w: 2, bong: 0 });   // dao hàng sau
    for (let i = 0; i < 12; i++) {                                                                            // dao hàng trước
      const x = cx - 182 + i * 30.3, d = hcn(x, 574, 22, 100, 8);
      cat(d, K.lime, { w: 2.5, bong: 0 });
      c.save(); c.clip(d); c.strokeStyle = K.ink; c.lineWidth = 2.5;
      for (let j = -1; j < 4; j++) { const y = 574 + ((tau * 170 + i * 17) % 34) + j * 34; c.beginPath(); c.moveTo(x, y); c.lineTo(x + 22, y + 6); c.stroke(); }
      c.restore();
    }
    c.restore();
    c.save(); c.strokeStyle = K.lime; c.lineWidth = 6; c.stroke(cs); c.restore();
    huyHieu(A.logo, cx - 176, 802, 28);
    cat(tron(cx + 150, 802, 12), tau % .8 < .5 ? K.lime : '#8FA53A', { w: 2.5, bong: 0 });
    cat(tron(cx + 188, 802, 12), K.gold, { w: 2.5, bong: 0 });
  }

  // ---------- thẻ kết: logo + tên công ty (hai dòng, như trang chủ) ----------
  function tenLon(x, y, size, a1, a2) {
    const ls = -.03 * size, [d1, d2] = ten;
    const dong = (chu, yy, a) => fade(a, () => {
      const dy = (1 - a) * 46;
      for (const [oy, mau, an] of [[5, 'rgba(11,47,29,.32)', true], [0, K.green, false]]) {
        st.drawText(chu, x, yy + dy + oy, { size, weight: 800, family: F_VN, color: mau, align: 'center', letterSpacing: ls, maxWidth: 930, decorative: an, role: 'title' });
      }
    });
    dong(d1, d2 ? y : y + .48 * size, a1);
    if (d2) dong(d2, y + .95 * size, a2);
  }
  // dichVu: dòng tên dịch vụ; nhanManh: cụm đặt trên vệt bút vàng chanh.
  function canhKet(dichVu, nhanManh) {
    return (tau, dai) => {
      nen(K.paper, K.green, 1596, 8);
      st.useCamera({ zoom: 1 + .012 * tau / dai }, () => {      // đẩy máy thật chậm để thẻ kết không đứng hình
        at(540, 466, tw(tau, 0, .5, Easing.easeOutBack), 0, () => cat(tron(0, 0, 268), K.jade, { vien: null, bong: .7 }));
        const d1 = tw(tau, .12, .6, Easing.easeOutBack);
        huyHieu(A.logo, 540, 466, 190 * d1, (1 - d1) * -.5);
        tenLon(540, 934, 168, tw(tau, .5, .9), tw(tau, .68, 1.08));
        const a3 = tw(tau, 1.2, 1.55);
        fade(a3, () => st.drawText(dichVu, 540, 1214 + (1 - a3) * 28, { size: 60, weight: 700, family: F_VN, color: K.ink, align: 'center', maxWidth: 900, role: 'subtitle' }));
        const a4 = tw(tau, 1.5, 1.95);
        if (a4 > 0 && nhanManh) {
          let size = 68;
          c.save(); c.font = `800 ${size}px ${F_VN}`; let w = c.measureText(nhanManh).width; c.restore();
          if (w > 860) { size = Math.floor(size * 860 / w); w = 860; }
          const x0 = 540 - w / 2 - 26, rong = (w + 52) * a4;
          cat(daGiac([[x0, 1252], [x0 + rong, 1246], [x0 + rong + 6, 1328], [x0 - 5, 1334]]), K.lime, { vien: null, bong: .35 });
          fade(tw(tau, 1.62, 1.95), () => st.drawText(nhanManh, 540, 1312, { size, weight: 800, family: F_VN, color: K.ink, align: 'center', role: 'subtitle' }));
        }
        scrapoo('cuoi', 540, 1472, 104, tw(tau, 1.9, 2.3, Easing.easeOutBack), tau, .01);
      });
    };
  }

  // ---------- lắp cảnh ----------
  // canh: các hàm vẽ (tau, dai). xen: {số cảnh: 'soi' | 'day'} = cảnh mở bằng chuyển cảnh: khung cũ bị cắt thành dải rồi rơi, hay bị đẩy sang trái.
  function chay({ canh, xen = {} }) {
    const T_XEN = .46, ket = canh.length - 1;
    const daiCanh = (i) => (i + 1 < CUT.length ? CUT[i + 1] : DUR) - CUT[i];
    let ANH_CU = null;
    function ve(t) {
      let i = 0;
      while (i < CUT.length - 1 && t >= CUT[i + 1]) i++;
      const tau = t - CUT[i], kieu = tau < T_XEN ? xen[i] : null;
      if (kieu) {                                  // vẽ khung cuối của cảnh trước rồi chụp lại
        canh[i - 1](daiCanh(i - 1) - 1 / 60, daiCanh(i - 1));
        if (!ANH_CU) { ANH_CU = document.createElement('canvas'); ANH_CU.width = W; ANH_CU.height = H; }
        const x = ANH_CU.getContext('2d'); x.clearRect(0, 0, W, H); x.drawImage(st.canvas, 0, 0);
        st.frameTexts.length = 0; c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(0, 0, W, H);
      }
      canh[i](tau, daiCanh(i));
      if (kieu === 'soi') {
        const n = 18, w = W / n;
        for (let k = 0; k < n; k++) {
          const e = clamp((tau - ((k * 7) % n) * .008) / (T_XEN - .15), 0, 1) ** 2;
          c.save(); c.translate(k * w + w / 2, e * (H + 260)); c.rotate((k % 2 ? 1 : -1) * e * .1);
          c.drawImage(ANH_CU, k * w, 0, w, H, -w / 2, 0, w, H);
          c.strokeStyle = 'rgba(11,42,27,.55)'; c.lineWidth = 2; c.strokeRect(-w / 2, 0, w, H);
          c.restore();
        }
      } else if (kieu === 'day') {
        const e = Easing.easeInOutCubic(tau / T_XEN);
        c.save(); c.shadowColor = 'rgba(11,42,27,.45)'; c.shadowBlur = 30; c.shadowOffsetX = 12;
        c.drawImage(ANH_CU, -e * (W + 60), 0);
        c.restore();
      }
      nhan();
      if (i !== ket) huyHieu(A.logo, 962, 167, 46);
      c.drawImage(GIAY, 0, 0);
      phuDe(t);
    }
    // Phông và ảnh phải nạp xong trước khi bắt đầu (bộ dựng chờ window.READY).
    async function nap() {
      const VN = 'U+0102-0103,U+0110-0111,U+0128-0129,U+0168-0169,U+01A0-01A1,U+01AF-01B0,U+0300-0301,U+0303-0304,U+0308-0309,U+0323,U+0329,U+1EA0-1EF9,U+20AB';
      const LA = 'U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD';
      const font = (ten, tep, d) => new FontFace(ten, `url(${tep})`, d).load().then((f) => document.fonts.add(f));
      const anh = (tep) => new Promise((ok, hong) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => hong(new Error('không nạp được ' + tep)); i.src = tep; });
      const viec = [font('Baloo', 'fonts/BalooBLS.ttf', { weight: '800' })];
      for (const w of [600, 700, 800]) {
        viec.push(font('BeVN', `fonts/be-vietnam-pro-latin-${w}-normal.woff2`, { weight: `${w}`, unicodeRange: LA }));
        viec.push(font('BeVN', `fonts/be-vietnam-pro-vietnamese-${w}-normal.woff2`, { weight: `${w}`, unicodeRange: VN }));
      }
      await Promise.all(viec);
      A.logo = await anh(logo);
      for (const d of DANG) A[d] = await anh(`anh/linh-vat-${d}.jpg`);
      GIAY = taoGiay();
    }
    nap().then(() => st.start(ve)).catch((e) => console.error('LỖI NẠP: ' + e.message));
  }

  return { st, c, W, H, A, at, fade, hcn, tron, daGiac, tron2, net, cat, nen, huyHieu, scrapoo, dau, nhanGiay, soi, dongChu, toGiay, tich, chuKy, sotRac, dauVang, xe, xeThung, biaKep, nha, mayHuy, canhKet, chay };
}
