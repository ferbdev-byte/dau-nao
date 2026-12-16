// THƯ VIỆN CẢNH CỦA REEL, kiểu Lemo Mid-century Cartoon (B115; khung từ B101). film.js (máy chủ sinh từ kịch bản) chỉ xếp cảnh; mọi hàm vẽ
// nằm ở đây. Mỗi khung hình là hàm thuần của t. Đọc từ score.js: KB (kịch bản), XEM (tên công ty, số liên hệ, bảng màu), CANH.
// Kiểu vẽ (lemo/toon.js, giấy phép MIT): nền là mảng màu phẳng, nét mực có chỗ ngắt, mảng màu in lệch khỏi nét và rung theo nhịp
// 12 hình/giây, hạt giấy phủ cuối mỗi khung. Bộ vẽ nạp dạng mô-đun qua lemo/nap.js; init() chờ nó.
// Bậc cải tiến KB.cap (thienkhu/reels.py CAI_TIEN): 1 máy quay đẩy ở cảnh mở, 2 chuyển cảnh đa dạng (film.js), 3 hạt lấp lánh, 4 nhân vật
// chớp mắt và nhún theo nhịp, 5 mây trôi chim bay, 6 câu mở đầu hiện từng chữ.
(function () {
  const S = globalThis.SCORE, Studio = globalThis.Studio, G = globalThis.G;
  const { BEAT, KB, XEM } = S;
  const W = S.W, H = S.H, SAFE = S.SAFE;
  const [NEN1, NEN2, NHAN, DAM, THE] = XEM.mau;
  const CAP = KB.cap || 0;
  const FLOOR = 1500;
  let LOGO = null;
  let PAL, shape, plane, ink, ellipse, rect, rrect, spline, xform, star, sparkle, rays, text, fit, measure, clamp, lerp, seg, ss, eo, back, twos, TAU, hash, setClock, paperFinish, kidney;
  let drawScrapoo, ARM;
  let INK, RED, YEL, XANH;
  const F = (px) => Math.round(px) + 'px Baloo';
  const hx = (c) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16));
  const mix = (a, b, k) => { const A = hx(a), B = hx(b); return '#' + A.map((v, i) => Math.round(v + (B[i] - v) * k).toString(16).padStart(2, '0')).join(''); };
  const tint = (c, k) => mix(c, '#FFFFFF', k), toi = (c, k) => mix(c, '#2B2420', k);
  const sh = (ctx, pts, fill, seed, o = {}) => shape(ctx, pts, { fill, line: 4.5, seed, grain: 0.25, ...o });

  // ---------- chữ ----------
  const popK = (t, t0, d = 0.24, s = 2) => back(seg(t, t0, t0 + d), s);
  // khối chữ nhiều dòng canh giữa quanh (x, y); chữ dài thì nhỏ lại tới khi vừa số dòng
  function khoi(ctx, s, x, y, { size = 64, rong = 860, color, max = 3, plate } = {}) {
    const f = fit(ctx, String(s), '{px}px Baloo', size, rong, max, 30), lh = f.px * 1.14, h = f.lines.length * lh;
    f.lines.forEach((d, i) => text(ctx, d, x, y - h / 2 + lh * (i + 0.8), { font: f.font, fill: color || INK, align: 'center', plate }));
    return h;
  }
  // thẻ giấy: nét mực, mảng màu lệch, ngôi sao nhỏ ở mép trái
  function the(ctx, s, x, y, t, t0, { size = 60, rong = 820, fill = THE, color, rot = 0 } = {}) {
    if (t < t0) return;
    const k = popK(t, t0, 0.28, 1.9);
    const f = fit(ctx, String(s), '{px}px Baloo', size, rong, 3, 30), lh = f.px * 1.14;
    const w = Math.min(W - 60, Math.max(...f.lines.map((d) => measure(ctx, d, f.font))) + 130), h = f.lines.length * lh + f.px * 0.8;
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(k, k);
    shape(ctx, rrect(-w / 2, -h / 2, w, h, 22), { fill, line: 4.5, seed: 901, grain: 0.15, breaks: 0.08, off: [8, 7] });
    star(ctx, -w / 2 + 40, 0, 20, { n: 8, inner: 0.4, fill: NHAN, off: [0, 0], rot: t * 0.8 });
    f.lines.forEach((d, i) => text(ctx, d, 16, -h / 2 + f.px * 0.4 + lh * (i + 0.8), { font: f.font, fill: color || INK, align: 'center' }));
    ctx.restore();
  }
  // bong bóng thoại có đuôi chỉ vào người nói (tx, ty)
  function bubble(ctx, s, x, y, tx, ty, t, t0, t1, { size = 56, fill } = {}) {
    if (t < t0 || t > t1 + 0.15) return;
    const k = t > t1 ? 1 - seg(t, t1, t1 + 0.15) : popK(t, t0, 0.22, 2.2);
    if (k < 0.05) return;     // đuôi chia cho k: k gần 0 thì đuôi dài vô hạn, nét mực chia thành vô số điểm và tab Chrome treo
    const nen = fill || PAL.white;
    const f = fit(ctx, String(s), '{px}px Baloo', size, 760, 3, 34), lh = f.px * 1.14;
    const w = Math.max(...f.lines.map((d) => measure(ctx, d, f.font))) + 90, h = f.lines.length * lh + f.px * 0.8, X = -w / 2, Y = -h / 2;
    const ex = (tx - x) / k, ey = (ty - y) / k, bx = clamp(ex, X + 60, X + w - 60), side = ey > 0 ? Y + h - 4 : Y + 4;
    ctx.save(); ctx.translate(x, y); ctx.scale(k, k);
    shape(ctx, [[bx - 34, side], [ex, ey], [bx + 22, side]], { fill: nen, line: 4.5, seed: 911, grain: 0.1, off: [6, 5] });
    shape(ctx, rrect(X, Y, w, h, Math.min(h / 2, 46)), { fill: nen, line: 4.5, seed: 912, grain: 0.1, breaks: 0.06, off: [6, 5] });
    plane(ctx, [[bx - 30, side - 8], [bx + 18, side - 8], [bx + 14, side + 2], [bx - 26, side + 2]], nen, { grain: 0, off: [6, 5] });
    f.lines.forEach((d, i) => text(ctx, d, 0, Y + f.px * 0.4 + lh * (i + 0.8), { font: f.font, fill: INK, align: 'center' }));
    ctx.restore();
  }
  // chữ đóng dấu: đập xuống từ to về vừa, khung mực xoay nghiêng
  function dau(ctx, s, x, y, t, t0, { size = 150, color, rot = -0.08, khung = true } = {}) {
    if (t < t0) return;
    const k = ss(seg(t, t0, t0 + 0.12)), sc = lerp(1.7, 1, k), c = color || RED;
    const f = F(size), w = measure(ctx, s, f) + size * 0.6, h = size * 1.15;
    ctx.save(); ctx.globalAlpha *= Math.min(1, k * 1.6); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(sc, sc);
    if (khung) ink(ctx, rrect(-w / 2, -h / 2, w, h, 16), Math.max(6, size * 0.07), { closed: true, seed: 751, color: c, breaks: 0.25 });
    text(ctx, s, 0, size * 0.36, { font: f, fill: c, align: 'center', plate: PAL.white });
    ctx.restore();
  }
  // huy hiệu tròn có dấu đúng (V) hay sai (X)
  function huy(ctx, t, t0, x, y, loai, col, r = 110) {
    const k = t0 < 0 ? 1 : popK(t, t0, 0.24, 1.9); if (k <= 0) return;
    ctx.save(); ctx.translate(x, y); ctx.scale(k, k); ctx.rotate((1 - k) * 0.4);
    star(ctx, 0, 0, r * 1.2, { n: 16, inner: 0.84, fill: PAL.white, off: [0, 0], rot: 0.3 });
    shape(ctx, ellipse(0, 0, r, r, 64), { fill: col, line: 5, seed: 730, grain: 0.3 });
    if (loai === 'X') { ink(ctx, [[-r * 0.45, -r * 0.45], [r * 0.45, r * 0.45]], r * 0.22, { seed: 741 }); ink(ctx, [[r * 0.45, -r * 0.45], [-r * 0.45, r * 0.45]], r * 0.22, { seed: 742 }); }
    else ink(ctx, [[-r * 0.5, 0], [-r * 0.12, r * 0.4], [r * 0.55, -r * 0.45]], r * 0.22, { seed: 743 });
    ctx.restore();
  }
  // nhãn kiểu đầu mục: trượt vào theo nhịp hai
  function nhan_chu(ctx, s, x, y, t, t0, fill) {
    if (t < t0) return;
    const k = eo(seg(twos(t), t0 + 0.02, t0 + 0.35)), w = measure(ctx, s, F(58), 3) + 96;
    ctx.save(); ctx.translate(x - (1 - k) * 700, y);
    shape(ctx, rrect(-w / 2, -50, w, 100, 50), { fill, line: 5, seed: 13, grain: 0.3 });
    text(ctx, s, 0, 21, { font: F(58), fill: PAL.white, align: 'center', track: 3 });
    ctx.restore();
  }
  const lap_lanh = (ctx, t, n = 14, seed = 3) => {
    if (CAP < 3) return;
    for (let i = 0; i < n; i++) { const p = (t * 0.7 + hash(i, seed)) % 1, s = Math.sin(p * Math.PI); sparkle(ctx, 80 + hash(i, seed + 1) * (W - 160), 300 + hash(i, seed + 2) * 1300, 12 + 26 * s, { fill: i % 2 ? PAL.white : YEL, rot: t + i }); }
  };

  // ---------- Scrapoo (linh vật, lemo/scrapoo.js). Đơn vị cũ của cảnh: s = 1 cao chừng 450 px, chân ở y ----------
  function scrapoo(ctx, { x, y, s = 1, t = 0, wave = 0, point = 0, thumb = 0, eyes = 'normal', mouth = 'smile', squash = 0, look = 0, rot = 0 } = {}) {
    const face = eyes === 'wide' || mouth === 'o' ? 'shock' : eyes === 'happy' && mouth === 'open' ? 'joy' : mouth === 'line' ? 'neutral' : 'happy';
    const pose = { x, y, s: s * 0.69, face, look: [look, 0], tilt: rot, squash: 1 - squash * 0.18, logo: LOGO, blink: CAP >= 4 && (t % 3.1) < 0.12 ? 1 : 0 };
    if (wave) { pose.armL = ARM.wave('L', Math.sin(t * 14) * 0.35); pose.frontL = true; }
    if (point) { pose.armR = ARM.out('R'); pose.handR = 'point'; }
    if (thumb) { pose.armR = ARM.up('R'); pose.handR = 'point'; }
    drawScrapoo(ctx, pose);
  }
  const noiK = (t) => (Math.sin(t * 18) > 0 ? 'open' : 'line');

  // ---------- nhân vật phụ (đổi theo bài) ----------
  const PHU = {
    'anh-ba': { outfit: 'tee', shirt: '#3D7FC4', bottoms: 'shorts', shorts: '#5A4A3A', skin: '#D9A57A', hairStyle: 'short', hair: '#1E1A18', shoes: '#2A2A2A' },
    'chi-tu': { outfit: 'dress', shirt: '#E4613F', skin: '#E8B990', hairStyle: 'bun', hair: '#2B1D16', shoes: '#8A3A2A' },
    'ba-noi': { outfit: 'shirt', shirt: '#6E4A6B', bottoms: 'pants', shorts: '#3A3A4A', skin: '#D9A57A', hairStyle: 'bun', hair: '#C8C8C8', glasses: 'round', shoes: '#3A2A1A' },
    'chu-tam': { outfit: 'shirt', shirt: '#4C9A6A', bottoms: 'pants', shorts: '#4A3B2A', skin: '#C98E62', hairStyle: 'buzz', hair: '#1A1A1A', facialHair: 'mustache', headwear: 'cap', headwearColor: '#E8B43A', shoes: '#222222' },
    'be-na': { outfit: 'tee', shirt: '#E8B43A', bottoms: 'skirt', shorts: '#7F9CC0', skin: '#F0C49A', hairStyle: 'ponytail', hair: '#2B1D16', shoes: '#E4613F', build: 'slim' },
    // B104: cô chủ phòng khám, áo blouse trắng, kính vuông, tóc búi
    'co-chu-pk': { outfit: 'suit', robe: '#FBF6EA', shirt: '#B5C8DE', pants: '#3B4766', skin: '#E8B990', hairStyle: 'bun', hair: '#2B1D16', glasses: 'square', shoes: '#5A3A2A' },
  };
  const NHO = KB.nhan_vat === 'be-na' ? 0.82 : 1;
  // người kiểu mid-century: chân ở (0,0), cao chừng 680 đơn vị. o: gesture (akimbo, shrug, think), eyes, mouth, brows, look, sweat, blink
  function nguoi(ctx, x, y, s, st, o = {}) {
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
    ctx.save(); ctx.globalAlpha = 0.16; ctx.fillStyle = INK; ctx.beginPath(); ctx.ellipse(6, 2, 90, 11, 0, 0, TAU); ctx.fill(); ctx.restore();
    const da = st.skin, ao = st.shirt, quan = st.pants || st.shorts || '#4A3B2A';
    for (const sd of [-1, 1]) {                                                        // chân, giày
      if (st.bottoms === 'pants' || st.outfit === 'suit') sh(ctx, [[sd * 6, -300], [sd * 50, -300], [sd * 44, -24], [sd * 12, -24]], quan, 600 + sd);
      else { sh(ctx, [[sd * 12, -230], [sd * 40, -230], [sd * 36, -24], [sd * 16, -24]], da, 602 + sd); if (st.bottoms === 'shorts') sh(ctx, [[sd * 4, -310], [sd * 52, -310], [sd * 50, -210], [sd * 8, -210]], quan, 604 + sd); }
      sh(ctx, ellipse(sd * 32, -14, 34, 15, 18), st.shoes || INK, 606 + sd);
    }
    if (st.outfit === 'dress') sh(ctx, spline([[-74, -470], [74, -470], [118, -190], [-118, -190]], true, 4), ao, 610);
    else if (st.bottoms === 'skirt') sh(ctx, [[-70, -320], [70, -320], [104, -200], [-104, -200]], quan, 611);
    if (st.outfit === 'suit') sh(ctx, [[-88, -470], [88, -470], [104, -170], [-104, -170]], st.robe, 612, { shade: [{ pts: rect(40, -470, 70, 300), color: toi(st.robe, 0.12), alpha: 0.7 }] });
    if (st.outfit !== 'dress') sh(ctx, spline([[-80, -470], [80, -470], [94, -300], [-94, -300]], true, 4), st.outfit === 'suit' ? st.shirt : ao, 613);
    if (st.outfit === 'suit') for (const sd of [-1, 1]) ink(ctx, [[sd * 30, -470], [sd * 10, -330]], 4, { seed: 614 + sd });
    const g = o.gesture, tay = {                                                       // khuỷu, bàn tay
      L: g === 'akimbo' ? [[-150, -380], [-92, -310]] : g === 'shrug' ? [[-150, -380], [-178, -470]] : [[-110, -370], [-104, -270]],
      R: g === 'akimbo' ? [[150, -380], [92, -310]] : g === 'shrug' ? [[150, -380], [178, -470]] : g === 'think' ? [[110, -380], [40, -520]] : [[110, -370], [104, -270]],
    };
    for (const sd of ['L', 'R']) {
      const vai = [sd === 'L' ? -78 : 78, -450], [k, b] = tay[sd], P = spline([vai, k, b], false, 6);
      ink(ctx, P, 40, { seed: 620 + (sd === 'L' ? 0 : 1), taper: false, wob: 0.05 });
      ink(ctx, P, 30, { seed: 622, taper: false, wob: 0.05, color: st.outfit === 'suit' ? st.robe : st.outfit === 'dress' ? da : ao });
      sh(ctx, ellipse(b[0], b[1], 19, 19, 16), da, 624 + (sd === 'L' ? 0 : 1));
    }
    sh(ctx, rect(-18, -500, 36, 40), da, 626, { line: 0 });
    sh(ctx, ellipse(0, -566, 64, 72, 36), da, 627);
    for (const sd of [-1, 1]) sh(ctx, ellipse(sd * 64, -560, 12, 18, 12), da, 628 + sd);
    const toc = st.hair, kieu = st.hairStyle;                                          // tóc, mũ
    if (kieu === 'buzz') sh(ctx, ellipse(0, -600, 62, 40, 28, Math.PI, TAU), toc, 630);
    else sh(ctx, spline([[-68, -560], [-60, -630], [0, -652], [60, -630], [68, -560], [40, -604], [-20, -610]], true, 6), toc, 631);
    if (kieu === 'bun') sh(ctx, ellipse(0, -664, 30, 26, 20), toc, 632);
    if (kieu === 'ponytail') sh(ctx, spline([[50, -620], [96, -600], [104, -520], [80, -540], [62, -590]], true, 6), toc, 633);
    if (st.headwear === 'cap') { sh(ctx, ellipse(0, -612, 66, 50, 28, Math.PI, TAU), st.headwearColor, 634); sh(ctx, [[0, -616], [104, -612], [100, -600], [0, -604]], toi(st.headwearColor, 0.15), 635); }
    const lx = (o.look || 0) * 6, nham = o.blink || o.eyes === 'closed';
    for (const sd of [-1, 1]) {                                                        // mặt
      const ex = sd * 24 + lx, ey = -568;
      if (nham) ink(ctx, [[ex - 10, ey], [ex + 10, ey]], 4, { seed: 640 + sd });
      else if (o.eyes === 'happy') ink(ctx, ellipse(ex, ey + 4, 11, 8, 10, Math.PI * 1.1, Math.PI * 1.9), 4, { seed: 641 + sd });
      else if (o.eyes === 'wide') { sh(ctx, ellipse(ex, ey, 13, 15, 14), PAL.white, 642 + sd, { line: 3 }); shape(ctx, ellipse(ex, ey + 2, 6, 7, 10), { fill: INK, line: 0, off: [0, 0], grain: 0 }); }
      else shape(ctx, ellipse(ex, ey, 6, 8, 10), { fill: INK, line: 0, off: [0, 0], grain: 0 });
      const lo = o.brows === 'worried' || o.brows === 'up';
      ink(ctx, [[ex - 12, ey - 22 + (lo ? sd * 4 : 0)], [ex + 12, ey - 24 - (lo ? sd * 4 : 0)]], 4, { seed: 644 + sd });
      if (st.glasses === 'round') ink(ctx, ellipse(ex, ey, 17, 17, 18), 3.5, { closed: true, seed: 646 + sd });
      if (st.glasses === 'square') ink(ctx, rrect(ex - 18, ey - 14, 36, 28, 5), 3.5, { closed: true, seed: 648 + sd });
    }
    if (st.facialHair === 'mustache') ink(ctx, spline([[-26, -534], [0, -542], [26, -534]], false, 5), 8, { seed: 650 });
    const m = o.mouth;
    if (m === 'o') shape(ctx, ellipse(0, -516, 10, 13, 12), { fill: '#7A2E2A', line: 3, seed: 651, grain: 0 });
    else if (m === 'open') shape(ctx, spline([[-20, -526], [20, -526], [12, -506], [-12, -506]], true, 4), { fill: '#7A2E2A', line: 3, seed: 652, grain: 0 });
    else if (m === 'wavy') ink(ctx, [[-20, -518], [-10, -524], [0, -516], [10, -524], [20, -518]], 4, { seed: 653 });
    else ink(ctx, ellipse(0, -526, 18, 10, 12, Math.PI * 0.1, Math.PI * 0.9), 4.5, { seed: 654 });
    if (o.sweat > 0) for (let i = 0; i < 2; i++) shape(ctx, spline([[80 + i * 26, -640 + i * 40], [88 + i * 26, -620 + i * 40], [80 + i * 26, -610 + i * 40], [72 + i * 26, -620 + i * 40]], true, 4), { fill: PAL.blueL, line: 2.5, seed: 655 + i, grain: 0, alpha: Math.min(1, o.sweat) });
    ctx.restore();
  }
  function phu(ctx, t, x, y, s, o = {}) {
    const nhun = CAP >= 4 ? -Math.abs(Math.sin((t * Math.PI) / BEAT)) * 10 : 0;
    nguoi(ctx, x, y + nhun, s * NHO * 0.82, PHU[KB.nhan_vat] || PHU['anh-ba'], { blink: CAP >= 4 && (t % 2.7) < 0.12 ? 1 : 0, ...o });
  }

  // ---------- vật (gốc ở giữa đáy) ----------
  const V = {
    tv(ctx) { sh(ctx, rrect(-115, -180, 230, 180, 18), '#B07A4A', 201, { shade: [{ pts: rect(70, -180, 50, 180), color: '#875A33', alpha: 0.6 }] }); sh(ctx, rrect(-95, -160, 150, 140, 26), '#8E9A96', 202); sh(ctx, ellipse(85, -130, 10, 10, 12), PAL.mustard, 203, { line: 3 }); ink(ctx, [[-30, -180], [-60, -240]], 5, { seed: 204 }); ink(ctx, [[10, -180], [40, -250]], 5, { seed: 205 }); },
    thung(ctx) { sh(ctx, rrect(-110, -150, 220, 150, 6), PAL.kraft, 211, { shade: [{ pts: rect(50, -150, 60, 150), color: PAL.kraftD, alpha: 0.6 }] }); ink(ctx, [[-104, -116], [104, -116]], 4, { seed: 212, color: PAL.kraftD, breaks: 0.3 }); sh(ctx, rect(-26, -150, 52, 34), PAL.kraftL, 213, { line: 0 }); },
    'banh-xe'(ctx) { sh(ctx, ellipse(0, -100, 100, 100, 40), '#3D4450', 221); sh(ctx, ellipse(0, -100, 52, 52, 30), PAL.chrome, 222); for (let k = 0; k < 5; k++) { const a = (k * TAU) / 5; ink(ctx, [[0, -100], [Math.cos(a) * 48, -100 + Math.sin(a) * 48]], 5, { seed: 223 + k, color: PAL.chromeD }); } },
    noi(ctx) { sh(ctx, rrect(-90, -130, 180, 130, 30), PAL.chrome, 231, { shade: [{ pts: rect(50, -130, 40, 130), color: PAL.chromeD, alpha: 0.5 }] }); sh(ctx, rrect(-110, -140, 220, 22, 10), PAL.chromeD, 232); for (const sd of [-1, 1]) ink(ctx, [[sd * 110, -126], [sd * 140, -128], [sd * 138, -104]], 8, { seed: 233 + sd }); },
    lon(ctx) { sh(ctx, rrect(-55, -150, 110, 150, 14), PAL.chrome, 241); sh(ctx, rect(-55, -104, 110, 50), PAL.coral, 242, { line: 0 }); sh(ctx, ellipse(0, -150, 48, 10, 20), PAL.chromeD, 243, { line: 3 }); },
    ong(ctx) { sh(ctx, rrect(-150, -60, 300, 60, 28), PAL.chromeD, 251); ink(ctx, [[-130, -44], [130, -44]], 5, { seed: 252, color: PAL.white, alpha: 0.6 }); },
    quat(ctx) { sh(ctx, ellipse(0, -12, 80, 18, 24), PAL.blueD, 261); sh(ctx, rect(-10, -230, 20, 216), PAL.chromeD, 262); for (let k = 0; k < 3; k++) sh(ctx, xform(ellipse(0, -46, 26, 44, 16), 0, -230, (k * TAU) / 3, 1), PAL.blueL, 264 + k, { line: 3 }); ink(ctx, ellipse(0, -230, 95, 95, 48), 5, { closed: true, seed: 267, color: PAL.chromeD }); sh(ctx, ellipse(0, -230, 16, 16, 14), PAL.blueD, 268); },
    pin(ctx) { for (let k = 0; k < 3; k++) { const x = (k - 1) * 70; sh(ctx, rrect(x - 28, -150, 56, 150, 12), k === 1 ? PAL.tealD : '#3D4450', 271 + k); sh(ctx, rrect(x - 28, -150, 56, 40, 10), PAL.mustard, 274 + k); sh(ctx, rect(x - 12, -166, 24, 16), PAL.chrome, 277 + k, { line: 3 }); } },
    'ac-quy'(ctx) { sh(ctx, rrect(-120, -150, 240, 150, 12), '#3D4450', 281); sh(ctx, rrect(-120, -150, 240, 34, 8), '#5A6270', 282); sh(ctx, rect(-90, -180, 34, 30), PAL.coral, 283); sh(ctx, rect(56, -180, 34, 30), INK, 284); text(ctx, '+   −', 0, -50, { font: F(60), fill: PAL.mustard, align: 'center' }); },
    giay(ctx) { for (let k = 0; k < 5; k++) sh(ctx, rect(-110 + k * 4, -40 - k * 26, 220, 30), k % 2 ? PAL.white : PAL.paperD, 291 + k, { line: 3.5 }); sh(ctx, rect(-90, -190, 180, 30), PAL.white, 297, { line: 3.5 }); },
    'chai-nhua'(ctx) { sh(ctx, spline([[-45, 0], [45, 0], [45, -130], [22, -170], [22, -200], [-22, -200], [-22, -170], [-45, -130]], true, 4), PAL.blueL, 301, { alpha: 0.95 }); sh(ctx, rect(-26, -228, 52, 30), PAL.teal, 302); sh(ctx, rect(-45, -110, 90, 40), PAL.white, 303, { line: 3 }); },
    dong(ctx) { for (let k = 0; k < 4; k++) ink(ctx, ellipse(0, -90, 110 - k * 18, 80 - k * 12, 40), 12, { closed: true, seed: 311 + k, color: '#B5562B' }); sh(ctx, ellipse(0, -90, 50, 34, 24), toi('#B5562B', 0.3), 315, { line: 0 }); },
    sat(ctx) { for (let k = 0; k < 3; k++) sh(ctx, rrect(-150, -40 - k * 44, 300, 38, 8), k === 1 ? '#7A6F66' : '#5E5650', 321 + k, { shade: [{ pts: rect(-80 + k * 40, -40 - k * 44, 60, 38), color: '#B5562B', alpha: 0.5 }] }); },
    'nam-cham'(ctx) { ink(ctx, ellipse(0, -110, 80, 80, 40, Math.PI, TAU), 70, { seed: 330, taper: false }); ink(ctx, ellipse(0, -110, 80, 80, 40, Math.PI, TAU), 56, { seed: 331, taper: false, color: PAL.coral }); for (const sd of [-1, 1]) sh(ctx, rect(sd * 80 - 30, -110, 60, 90), PAL.chrome, 332 + sd); },
    'dien-thoai'(ctx) { sh(ctx, rrect(-60, -220, 120, 220, 20), '#3D4450', 341); sh(ctx, rrect(-48, -200, 96, 170, 10), PAL.tealL, 342, { line: 3 }); ink(ctx, [[-36, -186], [24, -70]], 4, { seed: 343, color: PAL.white, alpha: 0.7 }); },
    'kim-tiem'(ctx) { ctx.save(); ctx.rotate(-0.5); sh(ctx, rrect(-110, -70, 170, 50, 10), tint(PAL.blueL, 0.5), 351); sh(ctx, rect(60, -60, 50, 30), PAL.chromeD, 352); ink(ctx, [[110, -45], [190, -45]], 4, { seed: 353, color: PAL.chromeD }); sh(ctx, rect(-140, -80, 30, 70), PAL.blueD, 354); ctx.restore(); },
    'chai-thuoc'(ctx) { sh(ctx, rrect(-55, -150, 110, 150, 18), '#C9822B', 361); sh(ctx, rect(-60, -185, 120, 40), PAL.white, 362); sh(ctx, rect(-45, -110, 90, 60), PAL.paper, 363, { line: 3 }); text(ctx, '+', 0, -62, { font: F(52), fill: NHAN, align: 'center' }); },
    'thung-y-te'(ctx) { sh(ctx, [[-100, 0], [100, 0], [115, -200], [-115, -200]], PAL.mustard, 371); sh(ctx, rrect(-125, -230, 250, 36, 10), PAL.mustardD, 372); for (let k = 0; k < 3; k++) { const a = -Math.PI / 2 + (k * TAU) / 3; ink(ctx, ellipse(Math.cos(a) * 22, -110 + Math.sin(a) * 22, 24, 24, 20), 7, { closed: true, seed: 373 + k }); } },
    'tra-sua'(ctx) { ink(ctx, [[12, -170], [24, -260]], 12, { seed: 380, color: PAL.pink }); sh(ctx, [[-50, -150], [50, -150], [38, 0], [-38, 0]], PAL.kraftL, 381); sh(ctx, rrect(-58, -168, 116, 24, 10), PAL.white, 382); for (let k = 0; k < 6; k++) shape(ctx, ellipse(-24 + (k % 3) * 24, -24 - Math.floor(k / 3) * 22, 10, 10, 10), { fill: INK, line: 0, off: [0, 0], grain: 0 }); },
  };
  function vat(ctx, k, x, y, s = 1, rot = 0) { ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s, s); (V[k] || V.thung)(ctx); ctx.restore(); }
  const TAT_VAT = [...new Set([].concat(...(KB.canh || []).map((c) => (c.vat ? [c.vat] : []))).concat(['thung', 'tv', 'banh-xe']))];

  // ---------- bối cảnh: mảng màu phẳng, không vẽ cả căn phòng ----------
  function troi(ctx, t, mau) {
    plane(ctx, rect(-300, -300, W + 600, FLOOR + 300), mau || tint(PAL.blueL, 0.35));
    star(ctx, 860, 380, 150, { n: 12, inner: 0.72, fill: tint(PAL.mustard, 0.5), off: [0, 0], rot: t * 0.15 });
    shape(ctx, ellipse(860, 380, 80, 80, 40), { fill: PAL.mustard, line: 4.5, seed: 401, grain: 0.25 });
    if (CAP >= 5) {
      for (let k = 0; k < 3; k++) { const x = ((k * 420 + t * 40) % (W + 400)) - 200; plane(ctx, kidney(x, 260 + k * 110, 110), PAL.white, { alpha: 0.9 }); }
      for (let k = 0; k < 3; k++) { const x = ((k * 300 + t * 120) % (W + 200)) - 100, y = 420 + k * 50 + 10 * Math.sin(t * 6 + k); ink(ctx, [[x - 18, y - 8], [x, y], [x + 18, y - 8]], 4, { seed: 405 + k }); }
    }
  }
  function san(ctx, mau) { plane(ctx, rect(-300, FLOOR, W + 600, 900), mau); ink(ctx, [[-60, FLOOR], [W + 60, FLOOR + 2]], 5, { breaks: 0.3, seed: 409 }); }
  const NEN = {
    'phong-khach'(ctx, t) {
      plane(ctx, rect(-300, -300, W + 600, H + 600), NEN1);
      plane(ctx, kidney(700, 760, 420, 0.2), NEN2);
      sh(ctx, rrect(100, 380, 300, 330, 12), tint(PAL.blueL, 0.2), 410, { line: 6 }); ink(ctx, [[250, 382], [250, 708]], 5, { seed: 411 }); ink(ctx, [[102, 545], [398, 545]], 5, { seed: 412 });
      sh(ctx, rect(600, 440, 200, 150), PAL.white, 413); star(ctx, 700, 515, 56, { n: 8, inner: 0.45, fill: NHAN, off: [0, 0] });
      san(ctx, PAL.kraftL); plane(ctx, kidney(540, FLOOR + 160, 320), tint(NHAN, 0.55));
    },
    'san-nha'(ctx, t) {
      troi(ctx, t);
      for (let x = -40; x < W + 40; x += 76) sh(ctx, [[x, FLOOR], [x, FLOOR - 230], [x + 23, FLOOR - 260], [x + 46, FLOOR - 230], [x + 46, FLOOR]], PAL.white, 420 + x, { line: 3.5 });
      sh(ctx, rect(-60, FLOOR - 190, W + 120, 22), PAL.paperD, 421, { line: 3.5 });
      sh(ctx, rect(882, FLOOR - 300, 36, 300), PAL.brown, 423); sh(ctx, ellipse(900, FLOOR - 420, 150, 150, 40), PAL.avocado, 422, { shade: [{ pts: ellipse(980, FLOOR - 400, 80, 140, 20), color: PAL.avocadoD, alpha: 0.5 }] });
      san(ctx, PAL.avocadoL);
    },
    'kho-xuong'(ctx, t) {
      plane(ctx, rect(-300, -300, W + 600, H + 600), tint(PAL.chrome, 0.35));
      plane(ctx, rect(560, 560, 520, 900), NEN2);
      for (const y of [700, 980]) { sh(ctx, rect(600, y, 420, 24), '#B07A4A', 430 + y); for (let k = 0; k < 3; k++) sh(ctx, rrect(620 + k * 130, y - 110, 110, 110, 6), k % 2 ? PAL.kraft : PAL.kraftL, 432 + k + y); }
      san(ctx, PAL.chromeD);
    },
    'duong-pho'(ctx, t) {
      troi(ctx, t);
      const nha = [tint(PAL.coral, 0.45), tint(PAL.teal, 0.45), tint(PAL.mustard, 0.4), NEN2];
      for (let k = 0; k < 4; k++) { const x = -40 + k * 290, y = 620 - (k % 2) * 140; sh(ctx, rect(x, y, 260, FLOOR - y), nha[k], 440 + k); for (let r = 0; r < 4; r++) sh(ctx, rect(x + 40, y + 80 + r * 170, 70, 90), tint(PAL.blueL, 0.3), 445 + k * 4 + r, { line: 3.5 }); }
      plane(ctx, rect(-300, FLOOR, W + 600, 140), PAL.paperDD); plane(ctx, rect(-300, FLOOR + 140, W + 600, 900), '#7A7470');
      ink(ctx, [[-60, FLOOR], [W + 60, FLOOR + 2]], 5, { breaks: 0.3, seed: 461 });
    },
    // B119 (bậc cải tiến 7): đồng quê An Giang (minh họa): núi xa, hàng thốt nốt, ruộng lúa nhiều dải xanh, bờ ruộng
    'dong-que'(ctx, t) {
      troi(ctx, t, tint(PAL.blueL, 0.45));
      plane(ctx, [[-300, 1000], [80, 700], [260, 760], [470, 560], [700, 760], [900, 690], [W + 300, 1000]], tint(PAL.blue, 0.55));
      for (let k = 0; k < 4; k++) plane(ctx, rect(-300, 960 + k * 140, W + 600, 140), [PAL.avocado, PAL.avocadoL, tint(PAL.avocado, 0.3), PAL.avocadoL][k]);
      for (let k = 0; k < 5; k++) {
        const x = 90 + k * 230, y = 980 - (k % 2) * 40, gio = Math.sin(t * 1.6 + k) * 0.05;
        ink(ctx, [[x, y], [x + 8, y - 260]], 9, { seed: 520 + k, color: '#6B4A2E' });
        star(ctx, x + 8, y - 270, 70, { n: 11, inner: 0.35, fill: PAL.avocadoD || PAL.avocado, rot: gio + k });
      }
      for (let k = 0; k < 14; k++) { const x = 40 + hash(k, 81) * (W - 80), y = 1120 + hash(k, 82) * 360; ink(ctx, [[x, y], [x - 6, y - 40 - 6 * Math.sin(t * 3 + k)]], 4, { seed: 530 + k, color: PAL.avocadoD || INK }); }
      san(ctx, tint(PAL.kraft, 0.2));
    },
    'phong-kham'(ctx, t) {
      plane(ctx, rect(-300, -300, W + 600, H + 600), tint(PAL.tealL, 0.65));
      plane(ctx, rect(-300, 900, W + 600, 30), NEN2);
      sh(ctx, rrect(120, 380, 180, 180, 30), NHAN, 471); text(ctx, '+', 210, 520, { font: F(190), fill: PAL.white, align: 'center' });
      sh(ctx, rect(640, 520, 340, 420), PAL.white, 472); for (let r = 0; r < 3; r++) ink(ctx, [[640, 660 + r * 130], [980, 660 + r * 130]], 4, { seed: 473 + r });
      san(ctx, tint(PAL.chrome, 0.2));
    },
    // B104: bãi phế liệu (minh họa): hàng rào tôn, đống sắt, kiện giấy, cân bàn, xe cẩu nhỏ; bảng hiệu lấy tên công ty từ cấu hình (XEM.cty)
    'bai-phe-lieu'(ctx, t) {
      troi(ctx, t, tint(PAL.blueL, 0.45));
      for (let x = -300; x < W + 300; x += 110) sh(ctx, rect(x, FLOOR - 520, 104, 520), x % 220 ? PAL.blueL : tint(PAL.blueD, 0.35), 900 + x, { line: 3.5 });
      sh(ctx, rrect(150, FLOOR - 760, 780, 150, 16), DAM, 910, { line: 6 });
      const bang = (XEM.cty || 'BÃI PHẾ LIỆU').toUpperCase();
      text(ctx, bang, 540, FLOOR - 664, { font: F(Math.min(64, 1300 / Math.max(1, bang.length))), fill: PAL.mustardL, align: 'center' });
      for (const x of [230, 850]) sh(ctx, rect(x - 12, FLOOR - 610, 24, 110), '#5A6270', 911 + x);
      sh(ctx, spline([[-60, FLOOR], [60, FLOOR - 330], [200, FLOOR - 410], [330, FLOOR - 300], [420, FLOOR]], true, 6), '#7A6F66', 920);
      for (let k = 0; k < 7; k++) sh(ctx, xform(rrect(-60, -11, 120, 22, 6), 80 + k * 52, FLOOR - 110 - (k % 3) * 70, (k - 3) * 0.25, 1), ['#B5562B', PAL.chromeD, '#C46A2B'][k % 3], 921 + k);
      for (let k = 0; k < 3; k++) for (let r = 0; r < 2 - (k === 1 ? 1 : 0); r++) sh(ctx, rect(600 + k * 120, FLOOR - 120 - r * 112, 112, 106), PAL.paperD, 930 + k * 3 + r);
      sh(ctx, rect(560, FLOOR - 24, 230, 24), '#5A6270', 940);
      const ca = 0.08 * Math.sin(t * 0.9);
      sh(ctx, rrect(870, FLOOR - 150, 180, 110, 14), PAL.mustard, 941);
      sh(ctx, xform(rect(-14, -460, 28, 460), 960, FLOOR - 40, -0.9 + ca, 1), PAL.mustard, 942);
      san(ctx, PAL.paperDD);
    },
    // B104: mặt tiền phòng khám (minh họa): bảng chữ thập, cửa kính, chậu cây; không ghi tên cơ sở thật
    'mat-tien-pk'(ctx, t) {
      troi(ctx, t, tint(PAL.blueL, 0.5));
      sh(ctx, rect(40, FLOOR - 1020, W - 80, 1020), PAL.paper, 950, { line: 6 });
      sh(ctx, rrect(80, FLOOR - 990, W - 160, 170, 14), PAL.white, 951);
      sh(ctx, rrect(120, FLOOR - 965, 120, 120, 20), NHAN, 952); text(ctx, '+', 180, FLOOR - 860, { font: F(140), fill: PAL.white, align: 'center' });
      text(ctx, 'PHÒNG KHÁM', 600, FLOOR - 870, { font: F(86), fill: DAM, align: 'center' });
      for (let k = 0; k < 2; k++) sh(ctx, rect(110 + k * 600, FLOOR - 760, 260, 240), tint(PAL.blueL, 0.3), 953 + k);
      sh(ctx, rect(400, FLOOR - 620, 280, 600), PAL.blueL, 955, { alpha: 0.9 }); ink(ctx, [[540, FLOOR - 618], [540, FLOOR - 22]], 5, { seed: 956 });
      for (const x of [130, 950]) { sh(ctx, rrect(x - 60, FLOOR - 130, 120, 110, 12), PAL.coralD, 957 + x); sh(ctx, ellipse(x, FLOOR - 200, 80 + 4 * Math.sin(t * 1.6 + x), 90, 30), PAL.avocado, 958 + x); }
      san(ctx, PAL.paperDD);
    },
    'cong-trinh'(ctx, t) {
      troi(ctx, t, tint(PAL.mustardL, 0.4));
      ink(ctx, [[820, FLOOR], [820, 300], [300, 300]], 22, { seed: 480, color: PAL.mustardD, taper: false }); ink(ctx, [[420, 300], [420, 520 + 30 * Math.sin(t * 2)]], 5, { seed: 481 });
      for (let r = 0; r < 4; r++) sh(ctx, rect(60, FLOOR - 200 - r * 200, 380, 16), PAL.chromeD, 482 + r, { line: 3.5 });
      for (const x of [60, 250, 440]) sh(ctx, rect(x - 8, FLOOR - 820, 16, 820), PAL.chromeD, 486 + x, { line: 3.5 });
      san(ctx, PAL.kraft);
    },
  };
  function mua(ctx, t) {
    if (KB.mua === 'tet') {
      for (let k = 0; k < 4; k++) { const x = 140 + k * 260, y = 150 + 12 * Math.sin(t * 2 + k); ink(ctx, [[x, -10], [x, y - 50]], 3, { seed: 500 + k }); sh(ctx, ellipse(x, y, 50, 60, 30), RED, 504 + k); sh(ctx, rect(x - 10, y + 56, 20, 30), PAL.mustard, 508 + k, { line: 3 }); }
      for (let k = 0; k < 10; k++) star(ctx, 60 + hash(k, 51) * (W - 120), 320 + hash(k, 52) * 200, 18, { n: 5, inner: 0.55, fill: PAL.mustard, rot: k });
    } else if (KB.mua === 'mua-bao') { for (let k = 0; k < 60; k++) { const x = (hash(k, 61) * (W + 200) + t * 120) % (W + 200) - 100, y = (hash(k, 62) * H + t * 1400) % H; ink(ctx, [[x, y], [x - 12, y + 50]], 4, { seed: 600 + k, color: PAL.blueD, alpha: 0.5 }); } }
    else if (KB.mua === 'don-nha') { for (let k = 0; k < 8; k++) { const y = H - ((t * 90 + hash(k, 71) * H) % (H + 200)), x = 80 + hash(k, 72) * (W - 160) + 20 * Math.sin(t * 2 + k); ink(ctx, ellipse(x, y, 26, 26, 20), 3, { closed: true, seed: 700 + k, color: PAL.blueD, alpha: 0.6 }); } }
    else if (KB.mua === 'tuu-truong') { for (let k = 0; k < 5; k++) sh(ctx, xform(rrect(-60, -10, 120, 20, 6), 100 + k * 220, 250 + 20 * Math.sin(t * 2 + k), 0.4 + k, 1), [PAL.mustard, PAL.blue, PAL.coral][k % 3], 800 + k, { line: 3 }); }
  }
  function nen(ctx, t, { bua = false, sach = false } = {}) {
    (NEN[KB.boi_canh] || NEN['phong-khach'])(ctx, t);
    mua(ctx, t);
    if (bua) TAT_VAT.concat(TAT_VAT).slice(0, 6).forEach((k, i) => vat(ctx, k, 140 + i * 170, FLOOR + 40 + (i % 2) * 60, 0.55, (hash(i, 91) - 0.5) * 1.2));
    if (sach) lap_lanh(ctx, t);
  }

  // ---------- cảnh ----------
  const canh = {
    hook(ctx, t, c) {
      nen(ctx, t);
      TAT_VAT.slice(0, 3).forEach((k, i) => { const t0 = c.t0 + 0.05 + i * 0.12, f = seg(t, t0, t0 + 0.35); vat(ctx, k, 200 + i * 340, lerp(-300, FLOOR + 20, back(f, 1.4)), 0.8, (i - 1) * 0.2); });
      // câu mở đầu: hiện ngay giây đầu (luật hook 3 giây); bậc 6 thì hiện từng chữ theo phách
      if (CAP >= 6) {
        const tu = c.chu.split(' '), buoc = Math.min(BEAT / 2, 1.4 / tu.length);
        const hien = tu.filter((_, i) => t >= c.t0 + 0.1 + i * buoc).join(' ');
        if (hien) { shape(ctx, rrect(60, 470, W - 120, 380, 30), { fill: THE, line: 5, seed: 14, grain: 0.15, off: [8, 7] }); khoi(ctx, hien, W / 2, 660, { size: 84, rong: W - 220, color: DAM }); }
      } else the(ctx, c.chu, W / 2, 660, t, c.t0 + 0.1, { size: 84, color: DAM, rot: -0.02 });
      const up = back(seg(t, c.t0 + 0.4, c.t0 + 0.8), 1.8);
      scrapoo(ctx, { x: 780, y: lerp(2400, 1800, up), s: 0.95, t, eyes: 'wide', mouth: 'o', look: -1 });
      dau(ctx, '?', 260, 1150, t, c.t0 + 0.5, { size: 200, color: NHAN, rot: -0.2 });
    },
    chong(ctx, t, c) {
      nen(ctx, t);
      const rung = seg(t, c.t1 - BEAT * 2, c.t1);
      ctx.save(); ctx.translate(760, FLOOR); ctx.rotate(Math.sin(t * 16) * 0.06 * rung); ctx.translate(-760, -FLOOR);
      let y = FLOOR;
      c.vat.forEach((k, i) => {
        const s = 0.9 + 0.35 * i, td = c.nhip[i];
        if (t < td - 0.3) return;
        const f = seg(t, td - 0.3, td), y0 = y, a = t - td, sq = a >= 0 ? Math.exp(-a * 9) * Math.sin(a * 30) * 0.2 : 0;
        ctx.save(); ctx.translate(760, lerp(y0 - 1100, y0, f * f)); ctx.scale(s * (1 + sq), s * (1 - sq)); vat(ctx, k, 0, 0, 1, (i - 1) * 0.08); ctx.restore();
        y -= 160 * s;
      });
      ctx.restore();
      // câu thoại i hiện từ 4 phách trước khi vật i rơi tới 2 phách sau (các câu không chồng nhau)
      const tu = (i) => Math.max(c.t0 + 0.1, c.nhip[i] - BEAT * 4), den = (i) => c.nhip[i] + BEAT * 2 - 0.05;
      const noi = c.thoai.findIndex((_, i) => t >= tu(i) && t < den(i));
      phu(ctx, t, 260, FLOOR + 60, 1.25, { gesture: rung > 0 ? 'shrug' : noi >= 0 ? 'think' : 'akimbo', mouth: rung > 0 ? 'o' : noi >= 0 ? (Math.sin(t * 18) > 0 ? 'open' : 'smile') : 'smile', eyes: rung > 0 ? 'wide' : 'normal', brows: rung > 0 ? 'worried' : 'neutral', look: 0.7, sweat: rung });
      c.thoai.forEach((s, i) => bubble(ctx, s, 460, 520, 300, 820, t, tu(i), den(i), { size: 58 + 8 * i }));
      const lan = c.nhip.filter((x) => t >= x).length;
      if (lan) G.decor(() => { const k = 1 + 0.25 * (lan - 1); ctx.save(); ctx.translate(800, 300); ctx.scale(k, k); shape(ctx, rrect(-150, -50, 300, 100, 50), { fill: DAM, line: 5, seed: 15, grain: 0.3 }); text(ctx, 'Lần ' + lan, 0, 22, { font: F(60), fill: PAL.white, align: 'center' }); ctx.restore(); });
    },
    am(ctx, t, c) {
      const a = t - c.t0;
      nen(ctx, t, { bua: true });
      ctx.save(); ctx.globalAlpha = Math.max(0, 0.8 - a * 4); ctx.fillStyle = PAL.white; ctx.fillRect(0, 0, W, H); ctx.restore();
      rays(ctx, 540, 600, 18, 1200, tint(NHAN, 0.6), { rot: a * 0.3, alpha: 0.5 });
      TAT_VAT.slice(0, 5).forEach((k, i) => { const f = back(seg(a, 0, 0.5), 1.4); vat(ctx, k, 160 + i * 190, lerp(700, FLOOR + 30 - (i % 2) * 50, f), 0.8, lerp(0, (hash(i, 9) - 0.5) * 1.6, f)); });
      phu(ctx, t, 380, FLOOR + 80, 1.05, { eyes: 'closed', mouth: 'wavy', brows: 'worried' });
      for (let i = 0; i < 4; i++) { const an = t * 5 + (i * Math.PI) / 2; star(ctx, 380 + Math.cos(an) * 110, 960 + Math.sin(an) * 30, 24, { n: 5, inner: 0.5, fill: PAL.mustard, rot: an }); }
      dau(ctx, 'ẦM!', 540, 600, t, c.t0, { size: 230, color: RED, rot: -0.1 });
    },
    noi(ctx, t, c) {
      nen(ctx, t, { sach: true });
      phu(ctx, t, 250, FLOOR + 60, 1.05, { gesture: 'akimbo', eyes: 'happy', mouth: 'smile', look: 0.6 });
      const up = back(seg(t, c.t0, c.t0 + 0.35), 1.8), d = t - c.t0;
      scrapoo(ctx, { x: 760, y: lerp(2400, FLOOR + 80, up), s: 1.15, t, point: 1, mouth: noiK(t), look: -0.5, squash: Math.max(0, Math.sin(d * 20) * Math.exp(-d * 5)) });
      bubble(ctx, c.thoai, 560, 560, 720, 920, t, c.t0 + 0.2, c.t1 - 0.1, { size: 64, fill: tint(PAL.mustard, 0.45) });
      if (c.chu) the(ctx, c.chu, W / 2, 320, t, c.t0 + 0.3, { size: 52 });
    },
    buoc(ctx, t, c) {
      nen(ctx, t);
      const k = popK(t, c.nhip[0], 0.25, 2.6);
      if (k > 0) { ctx.save(); ctx.translate(W / 2, 430); ctx.scale(k, k); star(ctx, 0, 0, 150, { n: 16, inner: 0.84, fill: PAL.white, off: [0, 0], rot: 0.3 }); shape(ctx, ellipse(0, 0, 120, 120, 48), { fill: NHAN, line: 6, seed: 16, grain: 0.3 }); text(ctx, String(c.so), 0, 62, { font: F(170), fill: PAL.white, align: 'center', plate: DAM }); ctx.restore(); }
      const n = t - c.nhip[1], b = n > 0 ? Math.exp(-n * 6) * Math.sin(n * 22) * 0.12 : 0;
      if (t >= c.nhip[1] - 0.2) vat(ctx, c.vat, W / 2, 1180, 1.7 * popK(t, c.nhip[1] - 0.2, 0.3, 2) * (1 + b), 0);
      the(ctx, c.chu, W / 2, 1400, t, c.t0 + 0.25, { size: 58 });
      scrapoo(ctx, { x: 170, y: 1840, s: 0.6, t, thumb: 1, eyes: 'happy', mouth: 'smile' });
    },
    chon(ctx, t, c) {
      nen(ctx, t);
      the(ctx, KB.hook, W / 2, 380, t, c.t0, { size: 56, color: DAM });
      c.lua.forEach((l, i) => o_chon(ctx, t, l, i, c.nhip[i], 1, false, false));
      [3, 4, 5].forEach((j, i) => { if (t >= c.nhip[j] && t < (c.nhip[j + 1] || c.t1)) dau(ctx, String(3 - i), W / 2, 1640, t, c.nhip[j], { size: 190, color: DAM, rot: 0 }); });
    },
    dap_an(ctx, t, c) {
      nen(ctx, t, { sach: true });
      dau(ctx, 'ĐÁP ÁN: ' + 'ABC'[c.dap_an], W / 2, 400, t, c.nhip[0], { size: 100, color: DAM, rot: -0.05 });
      c.lua.forEach((l, i) => o_chon(ctx, t, l, i, -1, i === c.dap_an ? 1 + 0.12 * popK(t, c.nhip[0], 0.3, 2) : 0.92, i === c.dap_an, i !== c.dap_an));
      the(ctx, c.chu, W / 2, 1480, t, c.nhip[1], { size: 54 });
    },
    sai(ctx, t, c) {
      nen(ctx, t, { bua: true });
      nhan_chu(ctx, 'HIỂU LẦM', W / 2, 360, t, c.t0, RED);
      the(ctx, c.chu, W / 2, 760, t, c.t0 + 0.2, { size: 64 });
      phu(ctx, t, 300, FLOOR + 60, 1.1, { gesture: 'shrug', eyes: 'normal', mouth: 'o', brows: 'up' });
      if (t >= c.nhip[1]) huy(ctx, t, c.nhip[1], 800, 1150, 'X', RED, 130);
    },
    dung(ctx, t, c) {
      nen(ctx, t, { sach: true });
      nhan_chu(ctx, 'SỰ THẬT', W / 2, 360, t, c.t0, XANH);
      the(ctx, c.chu, W / 2, 760, t, c.t0 + 0.2, { size: 64 });
      scrapoo(ctx, { x: 760, y: FLOOR + 90, s: 1, t, thumb: 1, eyes: 'happy', mouth: 'smile', look: -0.5 });
      if (t >= c.nhip[1]) huy(ctx, t, c.nhip[1], 260, 1200, 'V', PAL.mustard, 120);
    },
    truoc(ctx, t, c) {
      nen(ctx, t, { bua: true });
      vat(ctx, c.vat, 760, FLOOR + 40, 1.2, -0.25);
      nhan_chu(ctx, 'TRƯỚC', 200, 300, t, c.t0, toi(PAL.chrome, 0.4));
      the(ctx, c.chu, W / 2, 470, t, c.t0 + 0.15, { size: 50 });
      phu(ctx, t, 300, FLOOR + 60, 1.15, { gesture: 'shrug', eyes: 'normal', mouth: Math.sin(t * 18) > 0 ? 'open' : 'o', brows: 'worried', sweat: 0.6 });
      bubble(ctx, c.thoai, 520, 800, 340, 960, t, c.t0 + 0.4, c.t1 - 0.1, { size: 56 });
    },
    sau(ctx, t, c) {
      nen(ctx, t, { sach: true });
      if (t < c.nhip[1] + 0.5) { ctx.save(); ctx.globalAlpha = 1 - seg(t, c.t0, c.t0 + 0.6); ctx.fillStyle = PAL.white; ctx.fillRect(0, 0, W, H); ctx.restore(); }
      nhan_chu(ctx, 'SAU', 200, 300, t, c.t0, XANH);
      the(ctx, c.chu, W / 2, 470, t, c.t0 + 0.15, { size: 50 });
      scrapoo(ctx, { x: 740, y: FLOOR + 90, s: 1.1, t, thumb: 1, eyes: 'happy', mouth: noiK(t) === 'open' ? 'open' : 'smile' });
      bubble(ctx, c.thoai, 520, 820, 680, 1020, t, c.nhip[1], c.t1 - 0.1, { size: 56, fill: tint(PAL.mustard, 0.45) });
      if (t >= c.nhip[1]) for (let i = 0; i < 24; i++) { const a = t - c.nhip[1], x = 540 + (hash(i, 5) - 0.5) * 1000 * Math.min(1, a * 2), y = 700 + a * 600 * hash(i, 6) - Math.sin(Math.min(1, a * 2) * Math.PI) * 300; if (y < H) star(ctx, x, y, 14, { n: 4, inner: 0.4, fill: [PAL.coral, PAL.mustard, PAL.teal][i % 3], rot: a * 4 + i }); }
    },
    gio(ctx, t, c) {
      nen(ctx, t);
      const k = popK(t, c.t0, 0.25, 2.4);
      if (k > 0) {
        ctx.save(); ctx.translate(W / 2, 400); ctx.scale(k, k);
        shape(ctx, rrect(-230, -80, 460, 160, 80), { fill: DAM, line: 5, seed: 17, grain: 0.3 });
        shape(ctx, ellipse(-140, 0, 52, 52, 30), { fill: PAL.white, line: 4.5, seed: 18, grain: 0.1 }); ink(ctx, [[-140, 0], [-140, -34]], 6, { seed: 19 }); ink(ctx, [[-140, 0], [-140 + 26 * Math.cos(t * 3), 26 * Math.sin(t * 3)]], 5, { seed: 20, color: RED });
        text(ctx, c.gio, 60, 40, { font: F(100), fill: PAL.white, align: 'center' });
        ctx.restore();
      }
      const u = seg(t, c.t0, c.t1), x = lerp(180, 880, u), nh = Math.abs(Math.sin(t * 9)) * 14;
      scrapoo(ctx, { x, y: FLOOR + 90 - nh, s: 0.95, t, eyes: 'happy', mouth: 'smile', rot: Math.sin(t * 9) * 0.05 });
      vat(ctx, c.vat, x, FLOOR - 335 - nh, 0.95, Math.sin(t * 9) * 0.06);
      the(ctx, c.chu, W / 2, 680, t, c.t0 + 0.3, { size: 56 });
    },
    ket(ctx, t, c) {
      const a = t - c.t0;
      plane(ctx, rect(-300, -300, W + 600, H + 600), DAM);
      rays(ctx, 540, 600, 24, 1500, PAL.white, { rot: a * 0.2, alpha: 0.07, r0: 200 });
      const k = popK(t, c.nhip[0], 0.3, 2);
      if (LOGO && k > 0) { ctx.save(); ctx.translate(540, 560); ctx.scale(k, k); star(ctx, 0, 0, 250, { n: 16, inner: 0.86, fill: PAL.mustard, off: [0, 0], rot: 0.2 }); ctx.beginPath(); ctx.arc(0, 0, 210, 0, TAU); ctx.fillStyle = PAL.white; ctx.fill(); ctx.clip(); ctx.drawImage(LOGO, -200, -200, 400, 400); ctx.restore(); }
      const k2 = popK(t, c.nhip[1], 0.25), k3 = popK(t, c.nhip[2], 0.25);
      if (k2 > 0) {
        ctx.save(); ctx.translate(540, 900); ctx.scale(k2, k2);
        if (XEM.cty) khoi(ctx, XEM.cty.toUpperCase(), 0, 0, { size: 96, rong: 900, color: PAL.mustardL, max: 2, plate: INK });
        khoi(ctx, c.chu, 0, 150, { size: 60, rong: 900, color: PAL.white, max: 2 });
        ctx.restore();
      }
      if (XEM.so && k3 > 0) { ctx.save(); ctx.translate(540, 1220); ctx.scale(k3, k3); shape(ctx, rrect(-400, -70, 800, 130, 65), { fill: PAL.mustard, line: 5, seed: 21, grain: 0.3 }); text(ctx, XEM.so + ' · Zalo', 0, 22, { font: F(70), fill: INK, align: 'center' }); ctx.restore(); }
      if (XEM.web && k3 > 0) { ctx.save(); ctx.globalAlpha *= 0.85 * Math.min(1, k3); text(ctx, XEM.web, 540, 1380, { font: F(50), fill: PAL.white, align: 'center' }); ctx.restore(); }      // B119: website nhẹ nhàng dưới số liên hệ
      scrapoo(ctx, { x: 820, y: 1800, s: 0.72, t, wave: 1, eyes: 'happy', mouth: 'open' });
    },
  };
  function o_chon(ctx, t, l, i, t0, s, dung_, mo) {
    if (t0 >= 0 && t < t0) return;
    const k = t0 >= 0 ? popK(t, t0, 0.22, 2.4) : 1, x = 190 + i * 350, y = 1000;
    ctx.save(); ctx.translate(x, y); ctx.scale(k * s, k * s); if (mo) ctx.globalAlpha *= 0.45;
    shape(ctx, rrect(-160, -260, 320, 520, 30), { fill: THE, line: dung_ ? 8 : 5, lineColor: dung_ ? XANH : INK, seed: 30 + i, grain: 0.15, off: [8, 7] });
    shape(ctx, ellipse(0, -205, 44, 44, 30), { fill: NHAN, line: 4.5, seed: 50 + i, grain: 0.3 }); text(ctx, 'ABC'[i], 0, -184, { font: F(60), fill: PAL.white, align: 'center' });
    vat(ctx, l.vat, 0, 60, 0.85, 0);
    khoi(ctx, l.chu, 0, 170, { size: 40, rong: 270, max: 3 });
    ctx.restore();
    if (mo) huy(ctx, t, -1, x, y, 'X', RED, 70);
    if (dung_) lap_lanh(ctx, t, 8, 9);
  }
  // mọi khung: đặt đồng hồ cho nhịp rung của mảng màu (đổi theo nhịp hai, 12 hình/giây)
  const CANH_LEMO = Object.fromEntries(Object.entries(canh).map(([k, f]) => [k, (ctx, t, c) => { setClock(t); f(ctx, t, c); }]));

  globalThis.REEL = {
    canh: CANH_LEMO,
    async init() {
      for (let i = 0; !(globalThis.TOON && globalThis.SCRAPOO); i++) {       // lemo/nap.js là mô-đun, chạy sau script thường
        if (i > 400) throw new Error('không nạp được bộ vẽ Lemo (lemo/nap.js)');
        await new Promise((ok) => setTimeout(ok, 25));
      }
      ({ PAL, shape, plane, ink, ellipse, rect, rrect, spline, xform, star, sparkle, rays, text, fit, measure, clamp, lerp, seg, ss, eo, back, twos, TAU, hash, setClock, paperFinish, kidney } = globalThis.TOON);
      ({ drawScrapoo, ARM } = globalThis.SCRAPOO);
      INK = PAL.ink; RED = PAL.coralD; YEL = PAL.mustardL; XANH = PAL.tealD;
      await Studio.loadFont('Baloo', 'assets/BalooBLS.ttf', '400');
      try { LOGO = await Studio.loadImage('assets/logo.png'); } catch (e) { LOGO = null; }      // không có logo thì huy hiệu, thẻ cuối chỉ có hình và chữ
    },
    // cuối mọi khung: hạt giấy in, rồi nhãn bắt buộc
    nhan(ctx) {
      paperFinish(ctx, ctx.canvas.width, ctx.canvas.height, 1);
      G.decor(() => {
        const w = measure(ctx, 'Video minh họa', F(36)) + 50;
        shape(ctx, rrect(SAFE.x, SAFE.y - 10, w, 60, 30), { fill: INK, line: 0, off: [0, 0], grain: 0, alpha: 0.85 });
        text(ctx, 'Video minh họa', SAFE.x + w / 2, SAFE.y + 32, { font: F(36), fill: PAL.white, align: 'center' });
      });
    },
  };
})();
