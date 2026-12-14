// Scrapoo (linh vật) vẽ theo kiểu Lemo Mid-century Cartoon (B115): mũ gai xanh, thân vàng, găng tay xanh, dây đeo có huy hiệu.
// Huy hiệu là logo công ty (ảnh từ máy chủ) cắt tròn; không có logo thì chỉ có nét xoáy. Không viết tên công ty vào mã.
// Đơn vị: chân ở (0,0), đỉnh mũ ≈ -660. pose = { x, y, s, face, blink, look:[dx,dy], armL, armR ({a1,a2}), handL, handR, tilt, squash, frontL, behindR, logo }
// face: neutral, happy, joy, worried, shock, dizzy, cross. Góc: 0 = sang phải, π/2 = xuống. L = tay bên trái màn hình.
import { PAL, shape, ink, ellipse, spline, move, xform, starPts, clamp, reg, rrect } from './toon.js';
import { drawHand } from './chars.js';

export const SC = { G: '#3E8C4A', GD: '#2C6B39', Y: '#EDBE3A', YD: '#C99A22', BR: '#6B3F22', BRD: '#3A2416', CHEEK: '#F09A86' };
export const UA = 74, FA = 66, HK = 1.75;
export const SH = { L: [-136, -278], R: [136, -278] };
const REST = { L: { a1: 2.1, a2: 1.8 }, R: { a1: 1.04, a2: 1.34 } };

export function ik(sh, tgt, bend = 1) {
  const dx = tgt[0] - sh[0], dy = tgt[1] - sh[1];
  const d = clamp(Math.hypot(dx, dy), 20, UA + FA - 0.5), base = Math.atan2(dy, dx);
  const A = Math.acos(clamp((UA * UA + d * d - FA * FA) / (2 * UA * d), -1, 1));
  const a1 = base - bend * A, el = [sh[0] + Math.cos(a1) * UA, sh[1] + Math.sin(a1) * UA];
  return { a1, a2: Math.atan2(tgt[1] - el[1], tgt[0] - el[0]) };
}
export function joints(pose, side) {
  const sh = SH[side], arm = pose['arm' + side] || REST[side];
  const el = [sh[0] + Math.cos(arm.a1) * UA, sh[1] + Math.sin(arm.a1) * UA];
  const ha = [el[0] + Math.cos(arm.a2) * FA, el[1] + Math.sin(arm.a2) * FA];
  return { sh, el, ha, a2: arm.a2 };
}
const sy = pose => (pose.s ?? 1) * (pose.squash ?? 1);
export const toWorld = (pose, p) => [pose.x + p[0] * (pose.s ?? 1), pose.y + p[1] * sy(pose)];
export function handWorld(pose, side) { const J = joints(pose, side); return { p: toWorld(pose, J.ha), a: J.a2 }; }
export function reachTo(pose, side, world, bend) {
  const tgt = [(world[0] - pose.x) / (pose.s ?? 1), (world[1] - pose.y) / sy(pose)];
  return ik(SH[side], tgt, bend ?? (side === 'R' ? -1 : 1));
}
export const ARM = {
  up: side => side === 'R' ? { a1: -1.0, a2: -1.45 } : { a1: -2.14, a2: -1.69 },
  wave: (side, w) => side === 'R' ? { a1: -0.9, a2: -1.5 + w } : { a1: -2.24, a2: -1.64 - w },
  hip: side => side === 'R' ? { a1: 0.6, a2: 2.4 } : { a1: 2.54, a2: 0.74 },
  out: side => side === 'R' ? { a1: -0.2, a2: -0.1 } : { a1: -2.94, a2: -3.04 },
};

function arm(ctx, pose, side, seed) {
  const J = joints(pose, side);
  const P = spline([J.sh, [(J.sh[0] + J.el[0]) / 2, (J.sh[1] + J.el[1]) / 2], J.el, [(J.el[0] + J.ha[0]) / 2, (J.el[1] + J.ha[1]) / 2], J.ha], false, 6);
  ink(ctx, P, 62, { seed, taper: false, wob: 0.06 });
  const o = reg(seed, 1);
  ink(ctx, move(P, o[0] * 0.5, o[1] * 0.5), 50, { seed: seed + 1, taper: false, wob: 0.04, color: SC.Y });
  drawHand(ctx, J.ha[0], J.ha[1], J.a2, pose['hand' + side] || 'open', side === 'R' ? -1 : 1, HK, SC.G);
}
function eyes(ctx, pose) {
  const [lx, ly] = pose.look || [0, 0], face = pose.face || 'neutral';
  for (const sx of [-1, 1]) {
    const ex = sx * 66, ey = -408;
    if ((pose.blink || 0) > 0.5 || face === 'joy') { ink(ctx, ellipse(ex, ey + 10, 34, 22, 16, Math.PI * 1.1, Math.PI * 1.9), 8, { seed: 40 + sx }); continue; }
    if (face === 'dizzy') { ink(ctx, [[ex - 24, ey - 24], [ex + 24, ey + 24]], 9, { seed: 44 + sx }); ink(ctx, [[ex + 24, ey - 24], [ex - 24, ey + 24]], 9, { seed: 46 + sx }); continue; }
    const big = face === 'worried' || face === 'shock' ? 1.1 : 1;
    shape(ctx, ellipse(ex, ey, 44 * big, 52 * big, 32), { fill: PAL.white, line: 4.5, seed: 41 + sx, grain: 0.05, breaks: 0.05 });
    const px = ex + lx * 12, py = ey + 4 + ly * 12, ps = face === 'shock' ? 0.7 : 1;
    shape(ctx, ellipse(px, py, 29 * ps, 33 * ps, 24), { fill: SC.BR, line: 0, off: [0, 0], grain: 0 });
    shape(ctx, ellipse(px, py + 3, 17 * ps, 20 * ps, 20), { fill: SC.BRD, line: 0, off: [0, 0], grain: 0 });
    shape(ctx, ellipse(px + 9, py - 12, 8, 9, 12), { fill: PAL.white, line: 0, off: [0, 0], grain: 0 });
  }
}
function brows(ctx, face) {
  const happy = face === 'happy' || face === 'joy', up = face === 'worried' || face === 'shock', cross = face === 'cross';
  for (const sx of [-1, 1]) {
    const inner = up ? -30 : happy ? -6 : cross ? 14 : 0, outer = up ? 2 : cross ? -12 : -4;
    ink(ctx, spline([[sx * 30, -478 + inner], [sx * 62, -488 + (inner + outer) / 2 - (happy ? 8 : 0)], [sx * 98, -476 + outer]], false, 6), 15, { seed: 50 + sx, color: SC.GD });
  }
}
function mouth(ctx, face) {
  if (face === 'worried' || face === 'shock') {
    const k = face === 'shock' ? 1.3 : 1;
    shape(ctx, ellipse(0, -300, 38 * k, 30 * k, 28), { fill: SC.BRD, line: 4, seed: 61, grain: 0 });
    shape(ctx, ellipse(0, -284 + (k - 1) * 20, 22, 10, 16), { fill: SC.CHEEK, line: 0, off: [0, 0], grain: 0 });
  } else if (face === 'happy' || face === 'joy') {
    shape(ctx, spline([[-62, -322], [0, -316], [62, -322], [40, -282], [0, -268], [-40, -282]], true, 6), { fill: SC.BRD, line: 4, seed: 62, grain: 0 });
    shape(ctx, ellipse(0, -282, 26, 11, 16), { fill: SC.CHEEK, line: 0, off: [0, 0], grain: 0 });
  } else if (face === 'cross') {
    ink(ctx, spline([[-34, -298], [0, -310], [34, -298]], false, 6), 8, { seed: 64 });
  } else ink(ctx, spline([[-34, -312], [0, -300], [34, -312]], false, 6), 7, { seed: 63 });
}
function emblem(ctx, logo) {
  shape(ctx, ellipse(-6, -168, 66, 66, 40), { fill: logo ? PAL.white : SC.G, line: 5, seed: 16, grain: 0.25 });
  if (logo) { ctx.save(); ctx.beginPath(); ctx.arc(-6, -168, 58, 0, Math.PI * 2); ctx.clip(); ctx.drawImage(logo, -64, -226, 116, 116); ctx.restore(); return; }
  shape(ctx, xform(spline([[-1, 0.1], [-0.4, -0.55], [0.5, -0.6], [0.95, -0.1], [0.45, -0.3], [-0.2, -0.2], [-0.55, 0.35]], true, 8), -6, -170, -0.1, 40),
    { fill: SC.Y, line: 0, off: [0, 0], grain: 0.1 });
}
function pouch(ctx) {
  shape(ctx, rrect(-214, -120, 96, 104, 18), { fill: SC.G, line: 5, seed: 17, grain: 0.25, shade: [{ pts: rrect(-150, -120, 32, 104, 8), color: SC.GD, alpha: 0.6 }] });
  const c = [-166, -66], r = 24;        // dấu tái chế, gọn thành ba nét đuổi nhau
  for (let i = 0; i < 3; i++) {
    const a0 = -Math.PI / 2 + i * 2.094, a1 = a0 + 1.6;
    ink(ctx, [[c[0] + Math.cos(a0) * r, c[1] + Math.sin(a0) * r], [c[0] + Math.cos(a1) * r, c[1] + Math.sin(a1) * r]], 5, { seed: 18 + i, color: PAL.white, taper: false });
  }
}

export function drawScrapoo(ctx, pose) {
  const s = pose.s ?? 1, q = pose.squash ?? 1;
  ctx.save(); ctx.translate(pose.x, pose.y); ctx.scale(s, s * q); ctx.rotate(pose.tilt || 0);
  for (const sx of [-1, 1]) shape(ctx, ellipse(sx * 78, -24, 76, 38, 28), { fill: SC.G, line: 5, seed: 10 + sx, grain: 0.2 });
  shape(ctx, ellipse(0, -190, 166, 178, 48), { fill: SC.Y, line: 5.5, seed: 12, grain: 0.3, shade: [{ pts: ellipse(112, -184, 90, 200, 24), color: SC.YD, alpha: 0.55 }] });
  const sash = [[132, -306], [40, -226], [-70, -126], [-150, -84]];
  ink(ctx, sash, 50, { seed: 14, taper: false, wob: 0.05 });
  ink(ctx, move(sash, 3, 2), 40, { seed: 15, taper: false, wob: 0.05, color: SC.G });
  pouch(ctx);
  if (!pose.frontL) arm(ctx, pose, 'L', 20);
  if (pose.behindR) arm(ctx, pose, 'R', 24);
  shape(ctx, starPts(0, -440, 268, 13, 0.8, 0.12), { fill: SC.G, line: 5, seed: 30, grain: 0.25, breaks: 0.12,
    shade: [{ pts: starPts(40, -430, 268, 13, 0.8, 0.12), color: SC.GD, alpha: 0.35 }] });
  for (const sx of [-1, 1]) {
    shape(ctx, ellipse(sx * 158, -612, 50, 48, 28), { fill: SC.G, line: 5, seed: 31 + sx, grain: 0.2 });
    shape(ctx, ellipse(sx * 158, -610, 24, 24, 20), { fill: SC.Y, line: 0, off: [0, 0], grain: 0 });
  }
  shape(ctx, ellipse(0, -420, 224, 210, 48), { fill: SC.G, line: 0, seed: 33, grain: 0.2 });
  shape(ctx, ellipse(0, -398, 184, 166, 48), { fill: SC.Y, line: 5, seed: 34, grain: 0.3, shade: [{ pts: ellipse(150, -380, 70, 180, 20), color: SC.YD, alpha: 0.45 }] });
  shape(ctx, spline([[-196, -446], [-130, -560], [0, -604], [130, -560], [196, -446], [140, -496], [60, -500], [10, -486], [-50, -508], [-130, -498]], true, 6),
    { fill: SC.G, line: 5, seed: 35, grain: 0.2, breaks: 0.15 });
  for (const sx of [-1, 1]) shape(ctx, ellipse(sx * 122, -336, 30, 18, 20), { fill: SC.CHEEK, line: 0, off: [0, 0], grain: 0, alpha: 0.6 });
  eyes(ctx, pose); brows(ctx, pose.face || 'neutral');
  shape(ctx, ellipse(0, -356, 27, 20, 24), { fill: SC.BR, line: 4, seed: 36, grain: 0.1 });
  shape(ctx, ellipse(-7, -362, 8, 5, 10), { fill: '#9A6A48', line: 0, off: [0, 0], grain: 0 });
  mouth(ctx, pose.face || 'neutral');
  emblem(ctx, pose.logo);           // trước gai mũ để huy hiệu không bị che
  if (!pose.behindR) arm(ctx, pose, 'R', 24);
  if (pose.frontL) arm(ctx, pose, 'L', 20);
  ctx.restore();
}
