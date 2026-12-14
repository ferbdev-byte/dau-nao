// THƯ VIỆN CẢNH CỦA REEL (B101). film.js (máy chủ sinh từ kịch bản) chỉ xếp cảnh; mọi hàm vẽ nằm ở đây. Mỗi khung hình là hàm thuần của t.
// Đọc từ score.js: KB (kịch bản: chủ đề, kiểu kể, bảng màu, bối cảnh, nhân vật phụ, mùa, bậc cải tiến), XEM (tên công ty, số liên hệ, màu), CANH.
// Bậc cải tiến KB.cap (thienkhu/reels.py CAI_TIEN): 1 máy quay đẩy ở cảnh mở, 2 chuyển cảnh đa dạng (film.js), 3 hạt lấp lánh, 4 nhân vật
// chớp mắt và nhún theo nhịp, 5 mây trôi chim bay, 6 câu mở đầu hiện từng chữ.
(function () {
  const U = globalThis.U, G = globalThis.G, Ch = globalThis.Ch, S = globalThis.SCORE, Studio = globalThis.Studio;
  const { clamp, lerp, ease } = U;
  const { BEAT, KB, XEM } = S;
  const W = G.W, H = G.H, SAFE = G.SAFE;
  const FAM = 'Baloo, Inter, sans-serif';
  const [NEN1, NEN2, NHAN, DAM, THE] = XEM.mau;
  const GREEN = '#1F8A3C', DGREEN = '#12432A', YEL = '#FFD21F', GOLD = '#C9A227', INK = '#22201C', CREAM = '#FFF4DC', PINK = '#FF7A8A', RED = '#E5483A';
  const CAP = KB.cap || 0;
  const FLOOR = 1500;
  let LOGO = null;

  // ---------- chữ ----------
  const txt = (ctx, s, x, y, o = {}) => G.text(ctx, s, x, y, { fam: FAM, weight: 400, align: 'center', color: INK, boil: 0.3, ...o });
  const popK = (t, t0, d = 0.22, s = 2.4) => ease.outBack(clamp((t - t0) / d), s);
  function dong(ctx, s, size, rong) {
    const ra = []; let cur = '';
    for (const w of String(s).split(' ')) { const thu = cur ? cur + ' ' + w : w; if (cur && G.measure(ctx, thu, size, FAM, 400) > rong) { ra.push(cur); cur = w; } else cur = thu; }
    if (cur) ra.push(cur);
    return ra;
  }
  // khối chữ nhiều dòng canh giữa quanh (x, y); chữ dài thì nhỏ lại tới khi vừa 3 dòng
  function khoi(ctx, s, x, y, { size = 64, rong = 860, color = INK, stroke, strokeW, lh = 1.12, max = 3 } = {}) {
    let sz = size, ds = dong(ctx, s, sz, rong);
    while (ds.length > max && sz > 34) { sz -= 4; ds = dong(ctx, s, sz, rong); }
    const h = ds.length * sz * lh;
    ds.forEach((d, i) => txt(ctx, d, x, y - h / 2 + sz * lh * (i + 0.78), { size: sz, color, stroke, strokeW }));
    return { h, w: Math.max(...ds.map((d) => G.measure(ctx, d, sz, FAM, 400))), sz };
  }
  function the(ctx, s, x, y, t, t0, { size = 60, rong = 820, fill = THE, color = INK, vien = DAM, rot = 0 } = {}) {
    if (t < t0) return;
    const k = popK(t, t0, 0.25, 2);
    let sz = size, ds = dong(ctx, s, sz, rong);
    while (ds.length > 3 && sz > 34) { sz -= 4; ds = dong(ctx, s, sz, rong); }
    const w = Math.min(W - 80, Math.max(...ds.map((d) => G.measure(ctx, d, sz, FAM, 400))) + 100), h = ds.length * sz * 1.12 + sz * 0.9;
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(k, k);
    G.rrect(ctx, -w / 2 + 8, -h / 2 + 10, w, h, 34, { fill: 'rgba(0,0,0,0.18)', lw: 0, seed: 11 });
    G.rrect(ctx, -w / 2, -h / 2, w, h, 34, { fill, lw: 6, color: vien, seed: 12 });
    khoi(ctx, s, 0, 0, { size: sz, rong, color });
    ctx.restore();
  }
  function bubble(ctx, s, x, y, tx, ty, t, t0, t1, { size = 58, fill = '#FFFFFF' } = {}) {
    if (t < t0 || t > t1 + 0.15) return;
    const k = t > t1 ? 1 - clamp((t - t1) / 0.15) : popK(t, t0, 0.2, 2.2);
    if (k < 0.05) return;     // đuôi chia cho k: k gần 0 thì đuôi dài vô hạn, nét vẽ tay chia thành vô số điểm và tab Chrome treo
    let sz = size, ds = dong(ctx, s, sz, 760);
    while (ds.length > 2 && sz > 36) { sz -= 4; ds = dong(ctx, s, sz, 760); }
    const w = Math.max(...ds.map((d) => G.measure(ctx, d, sz, FAM, 400))) + 90, h = ds.length * sz * 1.12 + sz * 0.8;
    ctx.save(); ctx.translate(x, y); ctx.scale(k, k);
    G.poly(ctx, [[-30, h / 2 - 6], [30, h / 2 - 6], [(tx - x) / k, (ty - y) / k]], { fill, lw: 6, seed: 7, step: 30 });
    G.rrect(ctx, -w / 2, -h / 2, w, h, Math.min(h / 2, 60), { fill, lw: 6, seed: 8 });
    ctx.fillStyle = fill; ctx.fillRect(-26, h / 2 - 12, 52, 10);
    khoi(ctx, s, 0, 0, { size: sz, rong: 760 });
    ctx.restore();
  }
  function dau(ctx, s, x, y, t, t0, { size = 150, color = YEL, rot = -0.08 } = {}) {
    if (t < t0) return;
    const k = popK(t, t0, 0.18, 3);
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot + 0.02 * Math.sin((t - t0) * 9)); ctx.scale(k, k);
    txt(ctx, s, 0, 0, { size, color, stroke: INK, strokeW: size * 0.1 });
    ctx.restore();
  }
  function nhan_chu(ctx, s, x, y, t, t0, fill) {
    if (t < t0) return;
    const k = popK(t, t0, 0.2, 2.5);
    const w = G.measure(ctx, s, 56, FAM, 400) + 80;
    ctx.save(); ctx.translate(x, y); ctx.scale(k, k);
    G.rrect(ctx, -w / 2, -48, w, 96, 48, { fill, lw: 5, seed: 13 });
    txt(ctx, s, 0, 20, { size: 56, color: '#FFFFFF' });
    ctx.restore();
  }
  const lap_lanh = (ctx, t, n = 14, seed = 3) => { if (CAP < 3) return; for (let i = 0; i < n; i++) { const p = (t * 0.7 + G.rnd(i, seed)) % 1, s = Math.sin(p * Math.PI); G.star(ctx, 80 + G.rnd(i, seed + 1) * (W - 160), 300 + G.rnd(i, seed + 2) * 1300, 10 + 22 * s, { fill: i % 2 ? '#FFFFFF' : YEL, rot: t + i }); } };

  // ---------- Scrapoo (linh vật): thân tròn vàng, mũ gai xanh, tai, mắt nâu, găng tay, dây đeo có huy hiệu logo ----------
  function scrapoo(ctx, { x, y, s = 1, t = 0, wave = 0, point = 0, thumb = 0, eyes = 'normal', mouth = 'smile', squash = 0, look = 0, rot = 0 } = {}) {
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s * (1 + squash * 0.18), s * (1 - squash * 0.18));
    const R = 150, cy = -R - 40;
    for (const sd of [-1, 1]) G.ellipse(ctx, sd * 62, -18, 58, 30, { fill: GREEN, lw: 6, seed: 30 + sd });
    const sp = []; const n = 15;
    for (let i = 0; i <= n * 2; i++) { const a = Math.PI * 1.06 + (i / (n * 2)) * Math.PI * 0.88 - 0.04; const r = i % 2 ? R * 1.18 : R * 1.62 + 6 * Math.sin(t * 6 + i); sp.push([Math.cos(a) * r, cy - 20 + Math.sin(a) * r]); }
    sp.push([R * 1.05, cy + 10]); sp.push([-R * 1.05, cy + 10]);
    G.poly(ctx, sp, { fill: GREEN, lw: 6, seed: 33, step: 400 });
    for (const sd of [-1, 1]) { G.ellipse(ctx, sd * R * 0.78, cy - R * 0.78, 34, 34, { fill: YEL, lw: 6, seed: 35 + sd }); G.ellipse(ctx, sd * R * 0.78, cy - R * 0.78, 16, 16, { fill: '#F2A93B', lw: 0, seed: 37 }); }
    G.ellipse(ctx, 0, cy, R, R * 1.02, { fill: YEL, lw: 7, seed: 40 });
    const armL = wave ? [-R * 1.05, cy - R * 0.55 + 30 * Math.sin(t * 14)] : point ? [-R * 1.35, cy - 10] : [-R * 0.98, cy + 50];
    const armR = thumb ? [R * 1.1, cy - 30] : [R * 0.98, cy + 50];
    for (const [sd, p] of [[-1, armL], [1, armR]]) {
      G.limb(ctx, [[sd * R * 0.8, cy + 10], p], { color: YEL, lw: 40, outline: INK });
      G.ellipse(ctx, p[0], p[1], 36, 36, { fill: GREEN, lw: 6, seed: 50 + sd });
      if (sd === 1 && thumb) G.ellipse(ctx, p[0] + 6, p[1] - 40, 14, 26, { fill: GREEN, lw: 5, seed: 53 });
    }
    const ex = 52, ey = cy - 30, lx = look * 8;
    const chop = CAP >= 4 && (t % 3.1) < 0.12;
    for (const sd of [-1, 1]) {
      if (eyes === 'happy' || chop) { G.line(ctx, [[sd * ex - 26, ey + 6], [sd * ex, ey - 14], [sd * ex + 26, ey + 6]], { color: INK, lw: 9, seed: 60 + sd }); continue; }
      const er = eyes === 'wide' ? 42 : 36;
      G.ellipse(ctx, sd * ex, ey, er, er, { fill: '#FFFFFF', lw: 6, seed: 62 + sd });
      G.ellipse(ctx, sd * ex + lx, ey + 4, er * 0.66, er * 0.66, { fill: '#6B3A1E', lw: 0, seed: 64 + sd });
      G.ellipse(ctx, sd * ex + lx, ey + 4, er * 0.33, er * 0.33, { fill: '#1A0E08', lw: 0, seed: 66 + sd });
      G.ellipse(ctx, sd * ex + lx + 9, ey - 6, 8, 8, { fill: '#FFFFFF', lw: 0, seed: 68 + sd });
    }
    G.ellipse(ctx, 0, cy + 14, 22, 16, { fill: '#6B3A1E', lw: 4, seed: 70 });
    for (const sd of [-1, 1]) G.ellipse(ctx, sd * 98, cy + 20, 24, 15, { fill: 'rgba(255,140,120,0.7)', lw: 0, seed: 72 + sd });
    if (mouth === 'open') G.ellipse(ctx, 0, cy + 58, 34, 28, { fill: '#8A2A2A', lw: 5, seed: 74 });
    else if (mouth === 'o') G.ellipse(ctx, 0, cy + 56, 16, 18, { fill: '#8A2A2A', lw: 5, seed: 75 });
    else { G.poly(ctx, [[-34, cy + 42], [34, cy + 42], [0, cy + 82]], { fill: '#8A2A2A', lw: 5, seed: 76, step: 18 }); G.ellipse(ctx, 0, cy + 66, 12, 8, { fill: PINK, lw: 0, seed: 77 }); }
    const bx = R * 0.48, by = cy + R * 0.78;
    G.line(ctx, [[-R * 0.97, cy + R * 0.42], [bx, by]], { color: DGREEN, lw: 16, seed: 80 });
    G.ellipse(ctx, bx, by, 46, 46, { fill: DGREEN, lw: 6, seed: 81 });
    if (LOGO) { ctx.save(); ctx.beginPath(); ctx.arc(bx, by, 37, 0, Math.PI * 2); ctx.clip(); ctx.drawImage(LOGO, bx - 40, by - 40, 80, 80); ctx.restore(); }
    ctx.restore();
  }
  const noiK = (t) => (Math.sin(t * 18) > 0 ? 'open' : 'smile');

  // ---------- nhân vật phụ (đổi theo bài) ----------
  const PHU = {
    'anh-ba': { outfit: 'tee', shirt: '#3D7FC4', bottoms: 'shorts', shorts: '#5A4A3A', skin: '#D9A57A', hairStyle: 'short', hair: '#1E1A18', shoes: '#2A2A2A' },
    'chi-tu': { outfit: 'dress', shirt: '#E85D75', skin: '#E8B990', hairStyle: 'bun', hair: '#2B1D16', shoes: '#8A3A2A' },
    'ba-noi': { outfit: 'shirt', shirt: '#7A5C9E', bottoms: 'pants', shorts: '#3A3A4A', skin: '#D9A57A', hairStyle: 'bun', hair: '#C8C8C8', glasses: 'round', shoes: '#3A2A1A' },
    'chu-tam': { outfit: 'shirt', shirt: '#4C9A6A', bottoms: 'pants', shorts: '#4A3B2A', skin: '#C98E62', hairStyle: 'buzz', hair: '#1A1A1A', facialHair: 'mustache', headwear: 'cap', headwearColor: '#E0A020', shoes: '#222222' },
    'be-na': { outfit: 'tee', shirt: '#FFB627', bottoms: 'skirt', shorts: '#4AA3DF', skin: '#F0C49A', hairStyle: 'ponytail', hair: '#2B1D16', shoes: '#E85D75', build: 'slim' },
    // B104: cô chủ phòng khám, áo blouse trắng (bộ "suit" màu trắng), kính vuông, tóc búi
    'co-chu-pk': { outfit: 'suit', robe: '#F7F9FA', shirt: '#BFE3F2', pants: '#3A4A5A', skin: '#E8B990', hairStyle: 'bun', hair: '#2B1D16', glasses: 'square', shoes: '#5A3A2A' },
  };
  const NHO = KB.nhan_vat === 'be-na' ? 0.82 : 1;
  function phu(ctx, t, x, y, s, o = {}) {
    const nhun = CAP >= 4 ? -Math.abs(Math.sin((t * Math.PI) / BEAT)) * 10 : 0;
    Ch.person(ctx, { x, y: y + nhun, s: s * NHO, pose: 'stand', style: PHU[KB.nhan_vat] || PHU['anh-ba'], seed: 900, blink: CAP >= 4 && (t % 2.7) < 0.12 ? 1 : 0, ...o });
  }

  // ---------- vật ----------
  const V = {
    tv(ctx) { G.rrect(ctx, -115, -180, 230, 180, 18, { fill: '#8C6B4F', lw: 6, seed: 201 }); G.rrect(ctx, -95, -160, 150, 140, 26, { fill: '#5D7480', lw: 5, seed: 202 }); G.ellipse(ctx, 85, -130, 10, 10, { fill: '#E0C070', lw: 3, seed: 203 }); G.line(ctx, [[-30, -180], [-60, -240]], { color: INK, lw: 5, seed: 204 }); G.line(ctx, [[10, -180], [40, -250]], { color: INK, lw: 5, seed: 205 }); },
    thung(ctx) { G.rrect(ctx, -110, -150, 220, 150, 6, { fill: '#D9A867', lw: 6, seed: 211, hatch: { color: 'rgba(120,70,20,0.12)', gap: 12 } }); G.line(ctx, [[-110, -116], [110, -116]], { color: '#A87B45', lw: 5, seed: 212 }); G.rrect(ctx, -26, -150, 52, 34, 2, { fill: '#C79250', lw: 4, seed: 213 }); },
    'banh-xe'(ctx) { G.ellipse(ctx, 0, -100, 100, 100, { fill: '#3A3A3A', lw: 8, seed: 221 }); G.ellipse(ctx, 0, -100, 55, 55, { fill: '#9A9A9A', lw: 5, seed: 222 }); for (let k = 0; k < 5; k++) { const a = (k * Math.PI * 2) / 5; G.line(ctx, [[0, -100], [Math.cos(a) * 50, -100 + Math.sin(a) * 50]], { color: '#5A5A5A', lw: 5, seed: 223 + k }); } },
    noi(ctx) { G.rrect(ctx, -90, -130, 180, 130, 30, { fill: '#B8BEC4', lw: 6, seed: 231 }); G.rrect(ctx, -110, -130, 220, 22, 10, { fill: '#9AA2AA', lw: 5, seed: 232 }); for (const sd of [-1, 1]) G.rrect(ctx, sd * 116 - 14, -100, 28, 18, 8, { fill: '#555555', lw: 4, seed: 233 + sd }); },
    lon(ctx) { G.rrect(ctx, -55, -150, 110, 150, 14, { fill: '#C9CED4', lw: 6, seed: 241 }); G.rrect(ctx, -55, -100, 110, 46, 4, { fill: '#E04B3A', lw: 4, seed: 242 }); G.ellipse(ctx, 0, -150, 50, 10, { fill: '#AEB4BA', lw: 4, seed: 243 }); },
    ong(ctx) { G.rrect(ctx, -150, -60, 300, 60, 28, { fill: '#7F8C8D', lw: 6, seed: 251, hatch: { color: 'rgba(255,255,255,0.12)', gap: 10, angle: 0 } }); },
    quat(ctx) { G.rrect(ctx, -70, -24, 140, 24, 10, { fill: '#9AA7B4', lw: 5, seed: 261 }); G.rrect(ctx, -10, -170, 20, 150, 6, { fill: '#9AA7B4', lw: 5, seed: 262 }); G.ellipse(ctx, 0, -230, 95, 95, { fill: '#DCE7EF', lw: 6, seed: 263 }); for (let k = 0; k < 3; k++) { const a = (k * Math.PI * 2) / 3; G.ellipse(ctx, Math.cos(a) * 42, -230 + Math.sin(a) * 42, 26, 26, { fill: '#7FA6C2', lw: 4, seed: 264 + k }); } G.ellipse(ctx, 0, -230, 14, 14, { fill: '#5A6B78', lw: 4, seed: 268 }); },
    pin(ctx) { for (let k = 0; k < 3; k++) { const x = (k - 1) * 70; G.rrect(ctx, x - 28, -150, 56, 150, 12, { fill: k === 1 ? '#2E7D32' : '#333333', lw: 5, seed: 271 + k }); G.rrect(ctx, x - 28, -150, 56, 40, 10, { fill: YEL, lw: 4, seed: 274 + k }); G.rrect(ctx, x - 12, -166, 24, 18, 4, { fill: '#B0B0B0', lw: 4, seed: 277 + k }); } },
    'ac-quy'(ctx) { G.rrect(ctx, -120, -150, 240, 150, 12, { fill: '#2A2A2A', lw: 6, seed: 281 }); G.rrect(ctx, -120, -150, 240, 34, 8, { fill: '#454545', lw: 5, seed: 282 }); G.rrect(ctx, -90, -180, 34, 30, 6, { fill: RED, lw: 4, seed: 283 }); G.rrect(ctx, 56, -180, 34, 30, 6, { fill: '#1A1A1A', lw: 4, seed: 284 }); txt(ctx, '+   −', 0, -50, { size: 60, color: YEL }); },
    giay(ctx) { for (let k = 0; k < 5; k++) { G.rrect(ctx, -110 + k * 4, -40 - k * 26, 220, 30, 4, { fill: k % 2 ? '#FFFFFF' : '#F3EEDF', lw: 4, seed: 291 + k }); } G.rrect(ctx, -90, -190, 180, 30, 4, { fill: '#FFFFFF', lw: 4, seed: 297 }); },
    'chai-nhua'(ctx) { G.poly(ctx, [[-45, 0], [45, 0], [45, -130], [22, -170], [22, -200], [-22, -200], [-22, -170], [-45, -130]], { fill: 'rgba(150,210,240,0.85)', lw: 6, seed: 301, step: 40 }); G.rrect(ctx, -26, -228, 52, 30, 6, { fill: '#1E6FB8', lw: 4, seed: 302 }); G.rrect(ctx, -45, -110, 90, 40, 4, { fill: '#FFFFFF', lw: 3, seed: 303 }); },
    dong(ctx) { for (let k = 0; k < 4; k++) G.ellipse(ctx, 0, -90, 110 - k * 18, 80 - k * 12, { fill: k === 3 ? '#8A4A1E' : 'rgba(0,0,0,0)', lw: 12, color: '#C46A2B', seed: 311 + k }); },
    sat(ctx) { for (let k = 0; k < 3; k++) G.rrect(ctx, -150, -40 - k * 44, 300, 38, 8, { fill: k === 1 ? '#6E6A66' : '#585450', lw: 5, seed: 321 + k, hatch: { color: 'rgba(160,80,40,0.18)', gap: 14 } }); },
    'nam-cham'(ctx) { ctx.save(); ctx.translate(0, -110); ctx.lineCap = 'butt'; ctx.strokeStyle = INK; ctx.lineWidth = 70; ctx.beginPath(); ctx.arc(0, 0, 80, Math.PI, 0); ctx.stroke(); ctx.strokeStyle = RED; ctx.lineWidth = 58; ctx.beginPath(); ctx.arc(0, 0, 80, Math.PI, 0); ctx.stroke(); ctx.restore(); for (const sd of [-1, 1]) G.rrect(ctx, sd * 80 - 30, -110, 60, 90, 6, { fill: '#C8CCD0', lw: 5, seed: 331 + sd }); },
    'dien-thoai'(ctx) { G.rrect(ctx, -60, -220, 120, 220, 20, { fill: '#2A2A2A', lw: 6, seed: 341 }); G.rrect(ctx, -48, -200, 96, 170, 10, { fill: '#5D86A8', lw: 3, seed: 342 }); G.line(ctx, [[-40, -190], [30, -60]], { color: '#FFFFFF', lw: 4, seed: 343 }); },
    'kim-tiem'(ctx) { ctx.save(); ctx.rotate(-0.5); G.rrect(ctx, -110, -70, 170, 50, 10, { fill: 'rgba(220,240,250,0.95)', lw: 5, seed: 351 }); G.rrect(ctx, 60, -60, 50, 30, 4, { fill: '#9AA2AA', lw: 4, seed: 352 }); G.line(ctx, [[110, -45], [190, -45]], { color: '#777777', lw: 4, seed: 353 }); G.rrect(ctx, -140, -80, 30, 70, 6, { fill: '#1E6FB8', lw: 4, seed: 354 }); ctx.restore(); },
    'chai-thuoc'(ctx) { G.rrect(ctx, -55, -150, 110, 150, 18, { fill: '#C9822B', lw: 6, seed: 361 }); G.rrect(ctx, -60, -185, 120, 40, 8, { fill: '#FFFFFF', lw: 5, seed: 362 }); G.rrect(ctx, -45, -110, 90, 60, 6, { fill: '#FFF8E6', lw: 3, seed: 363 }); txt(ctx, '+', 0, -62, { size: 52, color: NHAN }); },
    'thung-y-te'(ctx) { G.poly(ctx, [[-100, 0], [100, 0], [115, -200], [-115, -200]], { fill: '#F2C230', lw: 6, seed: 371, step: 40 }); G.rrect(ctx, -125, -230, 250, 36, 10, { fill: '#C99A10', lw: 5, seed: 372 }); ctx.save(); ctx.translate(0, -110); for (let k = 0; k < 3; k++) { const a = -Math.PI / 2 + (k * Math.PI * 2) / 3; G.ellipse(ctx, Math.cos(a) * 22, Math.sin(a) * 22, 26, 26, { fill: 'rgba(0,0,0,0)', lw: 8, color: INK, seed: 373 + k }); } G.ellipse(ctx, 0, 0, 10, 10, { fill: INK, lw: 0, seed: 377 }); ctx.restore(); },
    'tra-sua'(ctx) { G.poly(ctx, [[-50, -150], [50, -150], [38, 0], [-38, 0]], { fill: '#EED3A9', lw: 6, seed: 381, step: 40 }); G.rrect(ctx, -58, -168, 116, 24, 10, { fill: '#FFFFFF', lw: 5, seed: 382 }); G.rrect(ctx, 6, -260, 14, 100, 6, { fill: PINK, lw: 4, seed: 383 }); for (let k = 0; k < 6; k++) G.ellipse(ctx, -24 + (k % 3) * 24, -30 - Math.floor(k / 3) * 22, 10, 10, { fill: '#3A2418', lw: 0, seed: 384 + k }); },
  };
  function vat(ctx, k, x, y, s = 1, rot = 0) { ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s, s); (V[k] || V.thung)(ctx); ctx.restore(); }
  const TAT_VAT = [...new Set([].concat(...(KB.canh || []).map((c) => (c.vat ? [c.vat] : []))).concat(['thung', 'tv', 'banh-xe']))];

  // ---------- bối cảnh ----------
  function troi(ctx, t, mau = '#BFE6F5') {
    const g = ctx.createLinearGradient(0, 0, 0, FLOOR); g.addColorStop(0, mau); g.addColorStop(1, NEN1);
    ctx.fillStyle = g; ctx.fillRect(-300, -300, W + 600, FLOOR + 300);
    G.ellipse(ctx, 860, 360, 80, 80, { fill: '#FFE27A', lw: 0, seed: 401 });
    if (CAP >= 5) {
      for (let k = 0; k < 3; k++) { const x = ((k * 420 + t * 40) % (W + 400)) - 200; G.ellipse(ctx, x, 260 + k * 110, 110, 40, { fill: 'rgba(255,255,255,0.9)', lw: 0, seed: 402 + k }); }
      for (let k = 0; k < 3; k++) { const x = ((k * 300 + t * 120) % (W + 200)) - 100, y = 420 + k * 50 + 10 * Math.sin(t * 6 + k); G.line(ctx, [[x - 18, y - 8], [x, y], [x + 18, y - 8]], { color: INK, lw: 4, seed: 405 + k }); }
    }
  }
  const NEN = {
    'phong-khach'(ctx, t) {
      ctx.fillStyle = NEN1; ctx.fillRect(-300, -300, W + 600, H + 600);
      for (let x = -300; x < W + 300; x += 90) { ctx.fillStyle = 'rgba(0,0,0,0.035)'; ctx.fillRect(x, -300, 40, FLOOR + 300); }
      G.rrect(ctx, 100, 380, 300, 330, 12, { fill: '#9ED3F0', lw: 8, seed: 410 }); G.line(ctx, [[250, 382], [250, 708]], { color: INK, lw: 6, seed: 411 }); G.line(ctx, [[102, 545], [398, 545]], { color: INK, lw: 6, seed: 412 });
      G.rrect(ctx, 560, 430, 200, 140, 8, { fill: NEN2, lw: 6, seed: 413 });
      G.rrect(ctx, -300, FLOOR - 20, W + 600, 900, 0, { fill: '#C98B5A', lw: 6, seed: 414, hatch: { color: 'rgba(90,50,20,0.15)', gap: 40, angle: 0 } });
    },
    'san-nha'(ctx, t) {
      troi(ctx, t);
      for (let x = -40; x < W + 40; x += 70) G.rrect(ctx, x, FLOOR - 260, 46, 260, 8, { fill: '#F5EBD8', lw: 5, seed: 420 + x });
      G.rrect(ctx, -60, FLOOR - 200, W + 120, 26, 6, { fill: '#E8D9BC', lw: 5, seed: 421 });
      G.ellipse(ctx, 900, FLOOR - 420, 150, 150, { fill: '#5BAA5E', lw: 6, seed: 422 }); G.rrect(ctx, 880, FLOOR - 300, 40, 300, 6, { fill: '#8A5A3A', lw: 5, seed: 423 });
      G.rrect(ctx, -300, FLOOR - 20, W + 600, 900, 0, { fill: '#7DBE6A', lw: 6, seed: 424, hatch: { color: 'rgba(30,90,30,0.15)', gap: 26, angle: 1.2 } });
    },
    'kho-xuong'(ctx, t) {
      ctx.fillStyle = '#D9DDE0'; ctx.fillRect(-300, -300, W + 600, H + 600);
      for (let x = -300; x < W + 300; x += 60) { ctx.fillStyle = 'rgba(0,0,0,0.06)'; ctx.fillRect(x, -300, 10, FLOOR + 300); }
      for (const y of [700, 980]) { G.rrect(ctx, 600, y, 420, 24, 4, { fill: '#8A6A4A', lw: 5, seed: 430 + y }); for (let k = 0; k < 3; k++) G.rrect(ctx, 620 + k * 130, y - 110, 110, 110, 6, { fill: k % 2 ? '#D9A867' : '#C79250', lw: 5, seed: 432 + k + y }); }
      G.rrect(ctx, -300, FLOOR - 20, W + 600, 900, 0, { fill: '#A9A9A4', lw: 6, seed: 437, hatch: { color: 'rgba(0,0,0,0.08)', gap: 60, angle: 0 } });
    },
    'duong-pho'(ctx, t) {
      troi(ctx, t);
      const nha = ['#F2C38B', '#A9D7B6', '#F5A88E', NEN2];
      for (let k = 0; k < 4; k++) { const x = -40 + k * 290; G.rrect(ctx, x, 620 - (k % 2) * 140, 260, FLOOR, 12, { fill: nha[k], lw: 6, seed: 440 + k }); for (let r = 0; r < 4; r++) G.rrect(ctx, x + 40, 700 - (k % 2) * 140 + r * 170, 70, 90, 6, { fill: '#BFE6F5', lw: 4, seed: 445 + k * 4 + r }); }
      G.rrect(ctx, -300, FLOOR - 20, W + 600, 140, 0, { fill: '#CFC8BC', lw: 6, seed: 460 });
      G.rrect(ctx, -300, FLOOR + 120, W + 600, 900, 0, { fill: '#7E7E7E', lw: 6, seed: 461 });
    },
    'phong-kham'(ctx, t) {
      ctx.fillStyle = '#F4FAFA'; ctx.fillRect(-300, -300, W + 600, H + 600);
      G.rrect(ctx, -300, 900, W + 600, 30, 0, { fill: NEN2, lw: 0, seed: 470 });
      G.rrect(ctx, 120, 380, 180, 180, 30, { fill: NHAN, lw: 6, seed: 471 }); txt(ctx, '+', 210, 520, { size: 190, color: '#FFFFFF' });
      G.rrect(ctx, 640, 520, 340, 420, 14, { fill: '#FFFFFF', lw: 6, seed: 472 }); for (let r = 0; r < 3; r++) G.line(ctx, [[640, 660 + r * 130], [980, 660 + r * 130]], { color: INK, lw: 4, seed: 473 + r });
      G.rrect(ctx, -300, FLOOR - 20, W + 600, 900, 0, { fill: '#DDE7EA', lw: 6, seed: 476, hatch: { color: 'rgba(0,0,0,0.06)', gap: 80, angle: 0 } });
    },
    // B104: bãi phế liệu (minh họa): hàng rào tôn, đống sắt, kiện giấy, cân bàn, xe cẩu nhỏ; bảng hiệu lấy tên công ty từ cấu hình (XEM.cty)
    'bai-phe-lieu'(ctx, t) {
      troi(ctx, t, '#CDEBF7');
      for (let x = -300; x < W + 300; x += 110) G.rrect(ctx, x, FLOOR - 520, 104, 520, 4, { fill: x % 220 ? '#9DB3BF' : '#8FA6B2', lw: 5, seed: 900 + x, hatch: { color: 'rgba(0,0,0,0.07)', gap: 18, angle: Math.PI / 2 } });
      G.rrect(ctx, 150, FLOOR - 760, 780, 150, 16, { fill: DGREEN, lw: 8, seed: 910 });
      const bang = (XEM.cty || 'BÃI PHẾ LIỆU').toUpperCase();
      txt(ctx, bang, 540, FLOOR - 664, { size: Math.min(64, 1300 / Math.max(1, bang.length)), color: YEL });
      for (const x of [230, 850]) G.rrect(ctx, x - 12, FLOOR - 610, 24, 110, 4, { fill: '#555555', lw: 4, seed: 911 + x });
      G.poly(ctx, [[-60, FLOOR], [60, FLOOR - 330], [200, FLOOR - 410], [330, FLOOR - 300], [420, FLOOR]], { fill: '#7A6F66', lw: 6, seed: 920, step: 60 });
      for (let k = 0; k < 7; k++) { ctx.save(); ctx.translate(80 + k * 52, FLOOR - 110 - (k % 3) * 70); ctx.rotate((k - 3) * 0.25); G.rrect(ctx, -60, -11, 120, 22, 6, { fill: ['#A0522D', '#8A8A8A', '#C46A2B'][k % 3], lw: 4, seed: 921 + k }); ctx.restore(); }
      for (let k = 0; k < 3; k++) for (let r = 0; r < 2 - (k === 1 ? 1 : 0); r++) G.rrect(ctx, 600 + k * 120, FLOOR - 120 - r * 112, 112, 106, 6, { fill: '#E8DCC0', lw: 5, seed: 930 + k * 3 + r, hatch: { color: 'rgba(120,90,40,0.25)', gap: 14 } });
      G.rrect(ctx, 560, FLOOR - 24, 230, 24, 4, { fill: '#5E6B73', lw: 5, seed: 940 });
      const ca = 0.08 * Math.sin(t * 0.9);
      ctx.save(); ctx.translate(960, FLOOR - 40); G.rrect(ctx, -90, -110, 180, 110, 14, { fill: '#F2A93B', lw: 6, seed: 941 });
      ctx.rotate(-0.9 + ca); G.rrect(ctx, -14, -460, 28, 460, 6, { fill: '#F2A93B', lw: 5, seed: 942 }); ctx.restore();
      G.rrect(ctx, -300, FLOOR - 20, W + 600, 900, 0, { fill: '#B7AFA3', lw: 6, seed: 943, hatch: { color: 'rgba(60,40,20,0.12)', gap: 34, angle: 0.3 } });
    },
    // B104: mặt tiền phòng khám (minh họa): bảng chữ thập xanh, cửa kính, chậu cây; không ghi tên cơ sở thật
    'mat-tien-pk'(ctx, t) {
      troi(ctx, t, '#D6F0FA');
      G.rrect(ctx, 40, FLOOR - 1020, W - 80, 1020, 10, { fill: '#F6F1E7', lw: 8, seed: 950 });
      G.rrect(ctx, 80, FLOOR - 990, W - 160, 170, 14, { fill: '#FFFFFF', lw: 6, seed: 951 });
      G.rrect(ctx, 120, FLOOR - 965, 120, 120, 20, { fill: NHAN, lw: 5, seed: 952 }); txt(ctx, '+', 180, FLOOR - 860, { size: 140, color: '#FFFFFF' });
      txt(ctx, 'PHÒNG KHÁM', 600, FLOOR - 870, { size: 86, color: DAM });
      for (let k = 0; k < 2; k++) G.rrect(ctx, 110 + k * 600, FLOOR - 760, 260, 240, 8, { fill: '#BFE6F5', lw: 6, seed: 953 + k });
      G.rrect(ctx, 400, FLOOR - 620, 280, 600, 10, { fill: 'rgba(170,215,235,0.9)', lw: 7, seed: 955 }); G.line(ctx, [[540, FLOOR - 618], [540, FLOOR - 22]], { color: INK, lw: 5, seed: 956 });
      for (const x of [130, 950]) { G.rrect(ctx, x - 60, FLOOR - 130, 120, 110, 12, { fill: '#C96F4A', lw: 5, seed: 957 + x }); G.ellipse(ctx, x, FLOOR - 200, 80 + 4 * Math.sin(t * 1.6 + x), 90, { fill: '#5BAA5E', lw: 5, seed: 958 + x }); }
      G.rrect(ctx, -300, FLOOR - 20, W + 600, 900, 0, { fill: '#CFC8BC', lw: 6, seed: 960, hatch: { color: 'rgba(0,0,0,0.06)', gap: 70, angle: 0 } });
    },
    'cong-trinh'(ctx, t) {
      troi(ctx, t, '#F9E3B0');
      G.line(ctx, [[820, FLOOR], [820, 300], [300, 300]], { color: '#E0A020', lw: 22, seed: 480 }); G.line(ctx, [[420, 300], [420, 520 + 30 * Math.sin(t * 2)]], { color: INK, lw: 5, seed: 481 });
      for (let r = 0; r < 4; r++) G.rrect(ctx, 60, FLOOR - 200 - r * 200, 380, 16, 4, { fill: '#8A8A8A', lw: 4, seed: 482 + r });
      for (const x of [60, 250, 440]) G.rrect(ctx, x - 8, FLOOR - 820, 16, 820, 4, { fill: '#8A8A8A', lw: 4, seed: 486 + x });
      G.rrect(ctx, -300, FLOOR - 20, W + 600, 900, 0, { fill: '#B98B5E', lw: 6, seed: 490, hatch: { color: 'rgba(60,30,10,0.15)', gap: 30, angle: 0.4 } });
    },
  };
  function mua(ctx, t) {
    if (KB.mua === 'tet') { for (let k = 0; k < 4; k++) { const x = 140 + k * 260, y = 150 + 12 * Math.sin(t * 2 + k); G.line(ctx, [[x, -10], [x, y - 50]], { color: INK, lw: 3, seed: 500 + k }); G.ellipse(ctx, x, y, 50, 60, { fill: RED, lw: 5, seed: 504 + k }); G.rrect(ctx, x - 10, y + 56, 20, 30, 4, { fill: YEL, lw: 3, seed: 508 + k }); } for (let k = 0; k < 10; k++) G.star(ctx, 60 + G.rnd(k, 51) * (W - 120), 320 + G.rnd(k, 52) * 200, 14, { fill: '#FFD21F', rot: k }); }
    else if (KB.mua === 'mua-bao') { ctx.save(); ctx.globalAlpha = 0.5; for (let k = 0; k < 60; k++) { const x = (G.rnd(k, 61) * (W + 200) + t * 120) % (W + 200) - 100, y = (G.rnd(k, 62) * H + t * 1400) % H; G.line(ctx, [[x, y], [x - 12, y + 50]], { color: '#5A86B8', lw: 4, seed: 600 + k }); } ctx.restore(); }
    else if (KB.mua === 'don-nha') { for (let k = 0; k < 8; k++) { const y = H - ((t * 90 + G.rnd(k, 71) * H) % (H + 200)), x = 80 + G.rnd(k, 72) * (W - 160) + 20 * Math.sin(t * 2 + k); G.ellipse(ctx, x, y, 26, 26, { fill: 'rgba(200,235,255,0.45)', lw: 3, seed: 700 + k }); } }
    else if (KB.mua === 'tuu-truong') { for (let k = 0; k < 5; k++) { ctx.save(); ctx.translate(100 + k * 220, 250 + 20 * Math.sin(t * 2 + k)); ctx.rotate(0.4 + k); G.rrect(ctx, -60, -10, 120, 20, 6, { fill: ['#FFB627', '#4AA3DF', '#E85D75'][k % 3], lw: 3, seed: 800 + k }); ctx.restore(); } }
  }
  function nen(ctx, t, { bua = false, sach = false } = {}) {
    (NEN[KB.boi_canh] || NEN['phong-khach'])(ctx, t);
    mua(ctx, t);
    if (bua) TAT_VAT.concat(TAT_VAT).slice(0, 6).forEach((k, i) => vat(ctx, k, 140 + i * 170, FLOOR + 40 + (i % 2) * 60, 0.55, (G.rnd(i, 91) - 0.5) * 1.2));
    if (sach) lap_lanh(ctx, t);
  }

  // ---------- cảnh ----------
  const canh = {
    hook(ctx, t, c) {
      nen(ctx, t);
      TAT_VAT.slice(0, 3).forEach((k, i) => { const t0 = c.t0 + 0.05 + i * 0.12, f = clamp((t - t0) / 0.35); vat(ctx, k, 200 + i * 340, lerp(-300, FLOOR + 20, ease.outBounce(f)), 0.8, (i - 1) * 0.2); });
      // câu mở đầu: hiện ngay giây đầu (luật hook 3 giây); bậc 6 thì hiện từng chữ theo phách
      if (CAP >= 6) {
        const tu = c.chu.split(' '), buoc = Math.min(BEAT / 2, 1.4 / tu.length);
        const hien = tu.filter((_, i) => t >= c.t0 + 0.1 + i * buoc).join(' ');
        if (hien) { ctx.save(); G.rrect(ctx, 60, 470, W - 120, 380, 40, { fill: THE, lw: 6, color: DAM, seed: 14 }); khoi(ctx, hien, W / 2, 660, { size: 84, rong: W - 220, color: DAM }); ctx.restore(); }
      } else the(ctx, c.chu, W / 2, 660, t, c.t0 + 0.1, { size: 84, color: DAM, rot: -0.02 });
      const up = ease.outBack(clamp((t - c.t0 - 0.4) / 0.4), 1.8);
      scrapoo(ctx, { x: 800, y: lerp(2200, 1750, up), s: 0.95, t, eyes: 'wide', mouth: 'o', look: -1 });
      dau(ctx, '?', 300, 1150, t, c.t0 + 0.5, { size: 220, color: YEL, rot: -0.2 });
    },
    chong(ctx, t, c) {
      nen(ctx, t);
      const rung = clamp((t - (c.t1 - BEAT * 2)) / (BEAT * 2));
      ctx.save(); ctx.translate(760, FLOOR); ctx.rotate(Math.sin(t * 16) * 0.06 * rung); ctx.translate(-760, -FLOOR);
      let y = FLOOR;
      c.vat.forEach((k, i) => {
        const s = 0.9 + 0.35 * i, td = c.nhip[i];
        if (t < td - 0.3) return;
        const f = clamp((t - (td - 0.3)) / 0.3), y0 = y, a = t - td, sq = a >= 0 ? Math.exp(-a * 9) * Math.sin(a * 30) * 0.2 : 0;
        ctx.save(); ctx.translate(760, lerp(y0 - 1100, y0, ease.inQuad(f))); ctx.scale(s * (1 + sq), s * (1 - sq)); vat(ctx, k, 0, 0, 1, (i - 1) * 0.08); ctx.restore();
        y -= 160 * s;
      });
      ctx.restore();
      // câu thoại i hiện từ 4 phách trước khi vật i rơi tới 2 phách sau (các câu không chồng nhau)
      const tu = (i) => Math.max(c.t0 + 0.1, c.nhip[i] - BEAT * 4), den = (i) => c.nhip[i] + BEAT * 2 - 0.05;
      const noi = c.thoai.findIndex((_, i) => t >= tu(i) && t < den(i));
      phu(ctx, t, 260, FLOOR + 60, 1.25, { gesture: rung > 0 ? 'shrug' : noi >= 0 ? 'think' : 'akimbo', mouth: rung > 0 ? 'o' : noi >= 0 ? noiK(t) : 'smile', eyes: rung > 0 ? 'wide' : 'normal', brows: rung > 0 ? 'worried' : 'neutral', look: 0.7, sweat: rung });
      c.thoai.forEach((s, i) => bubble(ctx, s, 460, 520, 320, 820, t, tu(i), den(i), { size: 58 + 8 * i }));
      const lan = c.nhip.filter((x) => t >= x).length;
      if (lan) G.decor(() => { const k = 1 + 0.25 * (lan - 1); ctx.save(); ctx.translate(780, 300); ctx.scale(k, k); G.rrect(ctx, -150, -50, 300, 100, 50, { fill: DAM, lw: 5, seed: 15 }); txt(ctx, 'Lần ' + lan, 0, 22, { size: 60, color: CREAM }); ctx.restore(); });
    },
    am(ctx, t, c) {
      const a = t - c.t0;
      nen(ctx, t, { bua: true });
      ctx.fillStyle = 'rgba(255,255,255,' + Math.max(0, 0.8 - a * 4) + ')'; ctx.fillRect(0, 0, W, H);
      TAT_VAT.slice(0, 5).forEach((k, i) => { const f = ease.outBounce(clamp(a / 0.5)); vat(ctx, k, 160 + i * 190, lerp(700, FLOOR + 30 - (i % 2) * 50, f), 0.8, lerp(0, (G.rnd(i, 9) - 0.5) * 1.6, f)); });
      phu(ctx, t, 380, FLOOR + 80, 1.05, { eyes: 'closed', mouth: 'wavy', brows: 'worried' });
      for (let i = 0; i < 4; i++) { const an = t * 5 + (i * Math.PI) / 2; G.star(ctx, 380 + Math.cos(an) * 110, 1080 + Math.sin(an) * 30, 22, { fill: YEL, rot: an }); }
      dau(ctx, 'ẦM!', 540, 600, t, c.t0, { size: 250, color: RED, rot: -0.1 });
    },
    noi(ctx, t, c) {
      nen(ctx, t, { sach: true });
      phu(ctx, t, 250, FLOOR + 60, 1.05, { gesture: 'akimbo', eyes: 'happy', mouth: 'smile', look: 0.6 });
      const up = ease.outBack(clamp((t - c.t0) / 0.35), 1.8);
      scrapoo(ctx, { x: 760, y: lerp(2200, FLOOR + 80, up), s: 1.15, t, point: 1, eyes: 'normal', mouth: noiK(t), look: -0.5, squash: Math.max(0, Math.sin((t - c.t0) * 20) * Math.exp(-(t - c.t0) * 5)) });
      bubble(ctx, c.thoai, 560, 560, 720, 980, t, c.t0 + 0.2, c.t1 - 0.1, { size: 66, fill: YEL });
      if (c.chu) the(ctx, c.chu, W / 2, 320, t, c.t0 + 0.3, { size: 52 });
    },
    buoc(ctx, t, c) {
      nen(ctx, t);
      const k = popK(t, c.nhip[0], 0.25, 2.6);
      ctx.save(); ctx.translate(W / 2, 430); ctx.scale(k, k); G.ellipse(ctx, 0, 0, 120, 120, { fill: NHAN, lw: 8, seed: 16 }); txt(ctx, String(c.so), 0, 62, { size: 170, color: '#FFFFFF', stroke: DAM, strokeW: 12 }); ctx.restore();
      const n = t - c.nhip[1], b = n > 0 ? Math.exp(-n * 6) * Math.sin(n * 22) * 0.12 : 0;
      if (t >= c.nhip[1] - 0.2) vat(ctx, c.vat, W / 2, 1180, 1.7 * popK(t, c.nhip[1] - 0.2, 0.3, 2) * (1 + b), 0);
      the(ctx, c.chu, W / 2, 1400, t, c.t0 + 0.25, { size: 58 });
      scrapoo(ctx, { x: 170, y: 1820, s: 0.6, t, point: 0, thumb: 1, eyes: 'happy', mouth: 'smile' });
    },
    chon(ctx, t, c) {
      nen(ctx, t);
      the(ctx, KB.hook, W / 2, 380, t, c.t0, { size: 56, color: DAM });
      c.lua.forEach((l, i) => o_chon(ctx, t, l, i, c.nhip[i], 1, false, false));
      [3, 4, 5].forEach((j, i) => { if (t >= c.nhip[j] && t < (c.nhip[j + 1] || c.t1)) dau(ctx, String(3 - i), W / 2, 1640, t, c.nhip[j], { size: 200, color: YEL, rot: 0 }); });
    },
    dap_an(ctx, t, c) {
      nen(ctx, t, { sach: true });
      dau(ctx, 'ĐÁP ÁN: ' + 'ABC'[c.dap_an], W / 2, 400, t, c.nhip[0], { size: 110, color: YEL, rot: -0.05 });
      c.lua.forEach((l, i) => o_chon(ctx, t, l, i, -1, i === c.dap_an ? 1 + 0.12 * popK(t, c.nhip[0], 0.3, 2) : 0.92, i === c.dap_an, i !== c.dap_an));
      the(ctx, c.chu, W / 2, 1480, t, c.nhip[1], { size: 54 });
    },
    sai(ctx, t, c) {
      nen(ctx, t, { bua: true });
      nhan_chu(ctx, 'HIỂU LẦM', W / 2, 360, t, c.t0, RED);
      the(ctx, c.chu, W / 2, 760, t, c.t0 + 0.2, { size: 64 });
      phu(ctx, t, 300, FLOOR + 60, 1.1, { gesture: 'shrug', eyes: 'normal', mouth: 'o', brows: 'up' });
      if (t >= c.nhip[1]) dau(ctx, '✗', 800, 1150, t, c.nhip[1], { size: 320, color: RED, rot: 0.1 });
    },
    dung(ctx, t, c) {
      nen(ctx, t, { sach: true });
      nhan_chu(ctx, 'SỰ THẬT', W / 2, 360, t, c.t0, GREEN);
      the(ctx, c.chu, W / 2, 760, t, c.t0 + 0.2, { size: 64 });
      scrapoo(ctx, { x: 760, y: FLOOR + 90, s: 1, t, thumb: 1, eyes: 'happy', mouth: 'smile', look: -0.5 });
      if (t >= c.nhip[1]) dau(ctx, '✓', 260, 1200, t, c.nhip[1], { size: 300, color: GREEN, rot: -0.1 });
    },
    truoc(ctx, t, c) {
      nen(ctx, t, { bua: true });
      vat(ctx, c.vat, 760, FLOOR + 40, 1.2, -0.25);
      nhan_chu(ctx, 'TRƯỚC', 200, 300, t, c.t0, '#7A7A7A');
      the(ctx, c.chu, W / 2, 470, t, c.t0 + 0.15, { size: 50 });
      phu(ctx, t, 300, FLOOR + 60, 1.15, { gesture: 'shrug', eyes: 'worried', mouth: noiK(t), brows: 'worried', sweat: 0.6 });
      bubble(ctx, c.thoai, 520, 800, 340, 1020, t, c.t0 + 0.4, c.t1 - 0.1, { size: 56 });
    },
    sau(ctx, t, c) {
      nen(ctx, t, { sach: true });
      if (t < c.nhip[1] + 0.5) { ctx.save(); ctx.globalAlpha = 1 - clamp((t - c.t0) / 0.6); ctx.fillStyle = '#FFFFFF'; ctx.fillRect(0, 0, W, H); ctx.restore(); }
      nhan_chu(ctx, 'SAU', 200, 300, t, c.t0, GREEN);
      the(ctx, c.chu, W / 2, 470, t, c.t0 + 0.15, { size: 50 });
      scrapoo(ctx, { x: 740, y: FLOOR + 90, s: 1.1, t, thumb: 1, eyes: 'happy', mouth: noiK(t) });
      bubble(ctx, c.thoai, 520, 820, 680, 1050, t, c.nhip[1], c.t1 - 0.1, { size: 56, fill: YEL });
      if (t >= c.nhip[1]) G.confetti(ctx, t, c.nhip[1], { n: 50, seed: 5 });
    },
    gio(ctx, t, c) {
      nen(ctx, t);
      const k = popK(t, c.t0, 0.25, 2.4);
      ctx.save(); ctx.translate(W / 2, 400); ctx.scale(k, k);
      G.rrect(ctx, -230, -80, 460, 160, 80, { fill: DAM, lw: 6, seed: 17 });
      G.ellipse(ctx, -140, 0, 52, 52, { fill: '#FFFFFF', lw: 5, seed: 18 }); G.line(ctx, [[-140, 0], [-140, -34]], { color: INK, lw: 6, seed: 19 }); G.line(ctx, [[-140, 0], [-140 + 26 * Math.cos(t * 3), 26 * Math.sin(t * 3)]], { color: RED, lw: 5, seed: 20 });
      txt(ctx, c.gio, 60, 40, { size: 100, color: CREAM });
      ctx.restore();
      const u = clamp((t - c.t0) / (c.t1 - c.t0)), x = lerp(180, 880, u), nh = Math.abs(Math.sin(t * 9)) * 14;
      scrapoo(ctx, { x, y: FLOOR + 90 - nh, s: 0.95, t, eyes: 'happy', mouth: 'smile', wave: 0, thumb: 0, rot: Math.sin(t * 9) * 0.05 });
      vat(ctx, c.vat, x, FLOOR - 330 - nh, 0.7, Math.sin(t * 9) * 0.06);
      the(ctx, c.chu, W / 2, 680, t, c.t0 + 0.3, { size: 56 });
    },
    ket(ctx, t, c) {
      const a = t - c.t0;
      ctx.fillStyle = DAM; ctx.fillRect(-300, -300, W + 600, H + 600);
      G.rays(ctx, 540, 600, { n: 24, r0: 200, r1: 1500, color: 'rgba(255,255,255,0.06)', lw: 50, spin: a * 0.2 });
      const k = popK(t, c.nhip[0], 0.3, 2);
      if (LOGO) { ctx.save(); ctx.translate(540, 560); ctx.scale(k, k); ctx.beginPath(); ctx.arc(0, 0, 210, 0, Math.PI * 2); ctx.fillStyle = '#FFFFFF'; ctx.fill(); ctx.clip(); ctx.drawImage(LOGO, -200, -200, 400, 400); ctx.restore(); }
      const k2 = popK(t, c.nhip[1], 0.25), k3 = popK(t, c.nhip[2], 0.25);
      ctx.save(); ctx.translate(540, 900); ctx.scale(k2, k2);
      if (XEM.cty) khoi(ctx, XEM.cty.toUpperCase(), 0, 0, { size: 96, rong: 900, color: YEL, stroke: INK, strokeW: 10, max: 2 });
      khoi(ctx, c.chu, 0, 150, { size: 60, rong: 900, color: CREAM, max: 2 });
      ctx.restore();
      if (XEM.so) { ctx.save(); ctx.translate(540, 1220); ctx.scale(k3, k3); G.rrect(ctx, -400, -70, 800, 130, 65, { fill: YEL, lw: 6, seed: 21 }); txt(ctx, XEM.so + ' · Zalo', 0, 22, { size: 70, color: DAM }); ctx.restore(); }
      scrapoo(ctx, { x: 820, y: 1760, s: 0.72, t, wave: 1, eyes: 'happy', mouth: 'open' });
    },
  };
  function o_chon(ctx, t, l, i, t0, s, dung_, mo) {
    if (t0 >= 0 && t < t0) return;
    const k = t0 >= 0 ? popK(t, t0, 0.22, 2.4) : 1, x = 190 + i * 350, y = 1000;
    ctx.save(); ctx.translate(x, y); ctx.scale(k * s, k * s); if (mo) ctx.globalAlpha *= 0.45;
    G.rrect(ctx, -160, -260, 320, 520, 30, { fill: THE, lw: 6, color: dung_ ? GREEN : DAM, seed: 30 + i });
    if (dung_) G.rrect(ctx, -172, -272, 344, 544, 38, { fill: 'rgba(0,0,0,0)', lw: 12, color: GREEN, seed: 40 + i });
    G.ellipse(ctx, 0, -205, 44, 44, { fill: NHAN, lw: 5, seed: 50 + i }); txt(ctx, 'ABC'[i], 0, -182, { size: 60, color: '#FFFFFF' });
    vat(ctx, l.vat, 0, 60, 0.85, 0);
    khoi(ctx, l.chu, 0, 170, { size: 40, rong: 270, max: 3 });
    ctx.restore();
    if (mo) dau(ctx, '✗', x, y, t, -1, { size: 200, color: RED, rot: 0 });
    if (dung_) lap_lanh(ctx, t, 8, 9);
  }

  globalThis.REEL = {
    canh,
    async init() {
      await Studio.loadFont('Baloo', 'assets/BalooBLS.ttf', '400');
      try { LOGO = await Studio.loadImage('assets/logo.png'); } catch (e) { LOGO = null; }      // không có logo thì thẻ cuối chỉ có chữ
    },
    // nhãn bắt buộc trên mọi khung hình
    nhan(ctx) { G.decor(() => { ctx.save(); ctx.globalAlpha = 0.85; G.rrect(ctx, SAFE.x, SAFE.y - 10, 270, 60, 30, { fill: 'rgba(0,0,0,0.45)', lw: 0, seed: 1 }); txt(ctx, 'Video minh họa', SAFE.x + 135, SAFE.y + 32, { size: 36, color: '#FFFFFF' }); ctx.restore(); }); },
  };
})();
