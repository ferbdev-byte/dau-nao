'use strict';
/* Cảnh văn phòng làm nền cho trang Bàn Việc (bản 60). Chỉ để trang trí: làm mờ, không bấm được, không mang số liệu nào.
   Ba bàn trong cảnh là đồ bày, không phải bàn thật. Hồ sơ, bục và mọi con số do ui.js dựng bằng HTML từ dữ liệu thật. */
const DATA = { ban: [{ toi: true, noi: true, bot: 1 }, { noi: true, bot: 1 }, { noi: false, bot: 0 }] };

const $ = (s) => document.querySelector(s);
const canvas = $('#canh');
const GIAM = matchMedia('(prefers-reduced-motion:reduce)').matches;
let R;
try { R = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' }); } catch (e) { R = null; }
if (!R) { canvas.hidden = true; $('#khong3d').style.display = 'grid'; }

/* ---------- cảnh, máy quay ---------- */
const scene = new THREE.Scene();
const cam = new THREE.PerspectiveCamera(36, 1, 0.3, 160);
let ctl = null;
const V3 = (x, y, z) => new THREE.Vector3(x, y, z);
const VUNG = {
  vp: { ten: 'Toàn cảnh', p: V3(-2.6, 3.3, 19.5), t: V3(0.6, 2.9, 0) },
  nao: { ten: 'Trợ lý trung tâm', neo: V3(0, 1.75, 3.2), p: V3(0.5, 6.0, 13.5), t: V3(0, 3.3, 0), o: [0, 0, 4.2, 7] },
  toi: { ten: 'Bàn của tôi', neo: V3(-8.8, 2.75, 4.2), p: V3(-5.2, 5.0, 12.2), t: V3(-8.7, 1.0, 4.2), o: [-8.8, 4.2, 2.6, 2.4] },
  drive: { ten: 'Tài Liệu Drive', neo: V3(-11.2, 5.0, -9.8), p: V3(-4.6, 6.2, 2.6), t: V3(-11.2, 1.7, -9.8), o: [-11.2, -9.8, 4.6, 5] },
  kho: { ten: 'Kho đã duyệt', neo: V3(11.2, 5.0, -9.8), p: V3(4.6, 6.2, 2.6), t: V3(11.2, 1.7, -9.8), o: [11.2, -9.8, 4.6, 5] },
  host: { ten: 'Máy chủ', neo: V3(0, 5.0, -14.6), p: V3(5.4, 4.6, -4.6), t: V3(0, 1.7, -14.6), o: [0, -14.6, 4.2, 4] },
  b1: { ten: '', neo: V3(8.8, 2.75, 4.2), p: V3(5.2, 5.0, 12.2), t: V3(8.7, 1.0, 4.2), o: [8.8, 4.2, 2.6, 2.4], ban: 1 },
  b2: { ten: '', neo: V3(-4.4, 2.75, 10.4), p: V3(-0.6, 4.8, 17.6), t: V3(-4.4, 1.0, 10.2), o: [-4.4, 10.4, 2.6, 2.4], ban: 2 },
};
let chon = 'vp', bay = null, muc = 2, tuChon = true;

if (R) (function dung() {
  R.outputEncoding = THREE.sRGBEncoding;
  R.toneMapping = THREE.ACESFilmicToneMapping;
  R.toneMappingExposure = 0.86;
  R.shadowMap.enabled = true;
  R.shadowMap.type = THREE.PCFSoftShadowMap;

  /* ---------- hoạ tiết vẽ bằng canvas ---------- */
  function cv(w, h, ve) { const c = document.createElement('canvas'); c.width = w; c.height = h; ve(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.encoding = THREE.sRGBEncoding; t.anisotropy = 4; return t; }
  let hat = 7; const rnd = () => (hat = (hat * 16807) % 2147483647) / 2147483647;
  const txSan = cv(1024, 1024, (g, w, h) => {            // sàn gỗ: ván so le, vân mảnh
    g.fillStyle = '#4f3826'; g.fillRect(0, 0, w, h);
    const cao = 64;
    for (let y = 0, i = 0; y < h; y += cao, i++) {
      let x = -((i * 173) % 320);
      while (x < w) {
        const dai = 260 + rnd() * 220, s = 0.86 + rnd() * 0.26;
        g.fillStyle = 'rgb(' + [104 * s, 74 * s, 50 * s].map(Math.round) + ')'; g.fillRect(x + 1, y + 1, dai - 2, cao - 2);
        g.globalAlpha = 0.07; g.strokeStyle = '#3a2716';
        for (let k = 0; k < 9; k++) { const yy = y + 4 + rnd() * (cao - 8); g.beginPath(); g.moveTo(x + 2, yy); g.bezierCurveTo(x + dai * .3, yy + rnd() * 5 - 2.5, x + dai * .7, yy + rnd() * 5 - 2.5, x + dai - 2, yy); g.stroke(); }
        g.globalAlpha = 1; x += dai;
      }
    }
  });
  txSan.wrapS = txSan.wrapT = THREE.RepeatWrapping; txSan.repeat.set(9, 8);
  const txTroi = cv(2048, 512, (g, w, h) => {            // cửa kính nhìn ra thành phố lúc chạng vạng
    const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#0b1830'); gr.addColorStop(.55, '#1d4a78'); gr.addColorStop(.8, '#e08a55'); gr.addColorStop(1, '#f6c48a');
    g.fillStyle = gr; g.fillRect(0, 0, w, h);
    for (let lop = 0; lop < 3; lop++) {
      let x = 0; const toi = ['#18304f', '#0f2038', '#081424'][lop];
      while (x < w) {
        const bw = 26 + rnd() * 60, bh = (90 + rnd() * 190) * (0.55 + lop * 0.25);
        g.fillStyle = toi; g.fillRect(x, h - bh, bw, bh);
        if (lop > 0) for (let yy = h - bh + 6; yy < h - 6; yy += 7) for (let xx = x + 4; xx < x + bw - 4; xx += 6) if (rnd() > 0.7) { g.fillStyle = rnd() > 0.45 ? '#ffd9a0' : '#9fd6ff'; g.globalAlpha = 0.35 + rnd() * 0.5; g.fillRect(xx, yy, 2, 3); g.globalAlpha = 1; }
        x += bw + rnd() * 8;
      }
    }
  });
  const txQuang = cv(128, 128, (g, w) => { const r = g.createRadialGradient(w / 2, w / 2, 0, w / 2, w / 2, w / 2); r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(.25, 'rgba(255,255,255,.45)'); r.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = r; g.fillRect(0, 0, w, w); });
  const txTia = cv(8, 256, (g, w, h) => { const r = g.createLinearGradient(0, 0, 0, h); r.addColorStop(0, 'rgba(255,255,255,0)'); r.addColorStop(1, 'rgba(255,255,255,.85)'); g.fillStyle = r; g.fillRect(0, 0, w, h); });
  function txMan(sang, kieu) {                            // màn hình: lục giác trợ lý, vài dòng chữ giả
    return cv(256, 160, (g, w, h) => {
      const r = g.createLinearGradient(0, 0, w, h); r.addColorStop(0, sang ? '#0f3b66' : '#0b1c30'); r.addColorStop(1, sang ? '#08203a' : '#070f1a'); g.fillStyle = r; g.fillRect(0, 0, w, h);
      if (!sang) return;
      g.strokeStyle = '#7fe0ff'; g.lineWidth = 5; g.lineJoin = 'round';
      if (kieu === 'thu-muc') { g.strokeRect(60, 50, 136, 80); g.beginPath(); g.moveTo(60, 50); g.lineTo(60, 34); g.lineTo(112, 34); g.lineTo(126, 50); g.stroke(); g.fillStyle = '#7fe0ff'; for (let i = 0; i < 3; i++) g.fillRect(78, 70 + i * 18, 100 - i * 22, 6); return; }
      g.beginPath(); for (let i = 0; i < 6; i++) { const a = Math.PI / 6 + i * Math.PI / 3; g[i ? 'lineTo' : 'moveTo'](128 + Math.cos(a) * 44, 80 + Math.sin(a) * 44); } g.closePath(); g.stroke();
      g.fillStyle = '#7fe0ff'; g.fillRect(112, 70, 8, 8); g.fillRect(136, 70, 8, 8); g.fillRect(114, 92, 28, 5);
    });
  }
  const txDen = cv(128, 256, () => {}); let ctxDen = txDen.image.getContext('2d');
  function veDen() { ctxDen.fillStyle = '#05090f'; ctxDen.fillRect(0, 0, 128, 256); for (let y = 10; y < 248; y += 12) { ctxDen.fillStyle = '#0d141d'; ctxDen.fillRect(8, y - 3, 112, 9); for (let x = 12; x < 116; x += 6) { const k = Math.random(); if (k > 0.5) { ctxDen.fillStyle = k > 0.95 ? '#ffb347' : k > 0.74 ? '#3ddc84' : '#39c6ff'; ctxDen.fillRect(x, y, 2, 3); } } } txDen.needsUpdate = true; }
  veDen();

  /* ---------- môi trường phản chiếu (tự dựng, không tải file) ---------- */
  (function () {
    const p = new THREE.PMREMGenerator(R), s = new THREE.Scene();
    s.add(new THREE.Mesh(new THREE.SphereGeometry(30, 16, 12), new THREE.MeshBasicMaterial({ color: 0x0b1320, side: THREE.BackSide })));
    const tam = (c, x, y, z, w, h) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: c, side: THREE.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m); };
    tam(0xffe2bd, -14, 12, 8, 14, 9); tam(0x9fd2ff, 16, 9, -6, 12, 10); tam(0xffffff, 0, 22, 0, 16, 16); tam(0xff9a55, 0, 2, -24, 30, 6);
    scene.environment = p.fromScene(s, 0.035).texture; p.dispose();
  })();
  scene.background = new THREE.Color(0x070b12);
  scene.fog = new THREE.FogExp2(0x070b12, 0.0105);

  /* ---------- vật liệu ---------- */
  const SM = (o) => new THREE.MeshStandardMaterial(o);
  const mat = {
    san: SM({ map: txSan, roughness: 0.36, metalness: 0.08, envMapIntensity: 0.7 }),
    da: SM({ color: 0x0c121b, roughness: 0.14, metalness: 0.5, envMapIntensity: 0.55 }),
    soi: SM({ color: 0xb98a5c, roughness: 0.5, envMapIntensity: 0.35 }),
    soiDam: SM({ color: 0x2a1b11, roughness: 0.6, envMapIntensity: 0.3 }),
    trang: SM({ color: 0xdfe3e8, roughness: 0.4, envMapIntensity: 0.4 }),
    den: SM({ color: 0x1b2028, roughness: 0.38, metalness: 0.7 }),
    than: SM({ color: 0x2a313b, roughness: 0.75 }),
    vai: SM({ color: 0x566170, roughness: 0.95 }),
    vaiSang: SM({ color: 0x8794a3, roughness: 0.95 }),
    tham: SM({ color: 0x060b11, roughness: 1, envMapIntensity: 0.15 }),
    tuong: SM({ color: 0x0b0f16, roughness: 0.8, envMapIntensity: 0.3 }),
    kinh: new THREE.MeshPhysicalMaterial({ color: 0xa9dbff, roughness: 0.04, metalness: 0, transparent: true, opacity: 0.1, envMapIntensity: 1.8, side: THREE.DoubleSide, depthWrite: false }),
    ong: new THREE.MeshPhysicalMaterial({ color: 0x8fd4ff, roughness: 0.02, transparent: true, opacity: 0.055, envMapIntensity: 3, side: THREE.DoubleSide, depthWrite: false }),
    la: SM({ color: 0xffffff, roughness: 0.55, side: THREE.DoubleSide, envMapIntensity: 0.25 }),
    chau: SM({ color: 0xcfcac1, roughness: 0.6, envMapIntensity: 0.4 }),
    dat: SM({ color: 0x2b2118, roughness: 1 }),
    sach: SM({ color: 0xffffff, roughness: 0.7 }),
    ledAm: new THREE.MeshBasicMaterial({ color: 0xffb86b }),
    ledXanh: new THREE.MeshBasicMaterial({ color: 0x58cdff }),
    ledLuc: new THREE.MeshBasicMaterial({ color: 0x3ddc84 }),
    ledXam: new THREE.MeshBasicMaterial({ color: 0x5c6877 }),
    manSang: new THREE.MeshBasicMaterial({ map: txMan(true) }),
    manToi: new THREE.MeshBasicMaterial({ map: txMan(false) }),
    manTM: new THREE.MeshBasicMaterial({ map: txMan(true, 'thu-muc') }),
    denMay: new THREE.MeshBasicMaterial({ map: txDen }),
  };
  const boKhiNhe = [];                 // thứ chỉ để trang trí: ẩn ở mức Thấp

  /* ---------- hình cơ bản bo góc ---------- */
  const khoHinh = {};
  function bo(w, h, d, b, c) {
    b = Math.min(b === undefined ? 0.02 : b, w / 2 - 0.002, h / 2 - 0.002, d / 2 - 0.002); const k = [w, h, d, b, c].join('/'); if (khoHinh[k]) return khoHinh[k];
    const W = w - 2 * b, D = d - 2 * b; c = Math.max(0.002, Math.min(c === undefined ? b * 2.5 : c, W / 2, D / 2));
    const s = new THREE.Shape(); s.moveTo(-W / 2 + c, -D / 2); s.lineTo(W / 2 - c, -D / 2); s.quadraticCurveTo(W / 2, -D / 2, W / 2, -D / 2 + c); s.lineTo(W / 2, D / 2 - c); s.quadraticCurveTo(W / 2, D / 2, W / 2 - c, D / 2);
    s.lineTo(-W / 2 + c, D / 2); s.quadraticCurveTo(-W / 2, D / 2, -W / 2, D / 2 - c); s.lineTo(-W / 2, -D / 2 + c); s.quadraticCurveTo(-W / 2, -D / 2, -W / 2 + c, -D / 2);
    const g = new THREE.ExtrudeGeometry(s, { depth: Math.max(0.002, h - 2 * b), bevelEnabled: true, bevelSize: b, bevelThickness: b, bevelSegments: 2, curveSegments: 5 });
    g.translate(0, 0, -(h / 2 - b)); g.rotateX(-Math.PI / 2); return (khoHinh[k] = g);
  }
  function M(geo, m, x, y, z, cha, bong) { const o = new THREE.Mesh(geo, m); o.position.set(x || 0, y || 0, z || 0); if (bong !== false) { o.castShadow = true; o.receiveShadow = true; } (cha || scene).add(o); return o; }
  const B = (w, h, d, m, x, y, z, cha, b, c) => M(bo(w, h, d, b, c), m, x, y, z, cha);
  const tru = (r1, r2, h, n) => new THREE.CylinderGeometry(r1, r2, h, n || 32);
  function quang(x, y, z, mau, co, mo, cha) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: txQuang, color: mau, transparent: true, opacity: mo === undefined ? 0.6 : mo, blending: THREE.AdditiveBlending, depthWrite: false })); s.position.set(x, y, z); s.scale.set(co, co, 1); (cha || scene).add(s); boKhiNhe.push(s); return s; }

  /* ---------- ánh sáng ---------- */
  scene.add(new THREE.HemisphereLight(0x8fb4e6, 0x1c140e, 0.3));
  const mt = new THREE.DirectionalLight(0xffe6c4, 0.5); mt.position.set(-13, 22, 13); mt.castShadow = true;
  mt.shadow.camera.left = -27; mt.shadow.camera.right = 27; mt.shadow.camera.top = 24; mt.shadow.camera.bottom = -24; mt.shadow.camera.far = 70; mt.shadow.bias = -0.0004; mt.shadow.normalBias = 0.04; mt.shadow.mapSize.set(2048, 2048); scene.add(mt);
  const den = (c, i, d, x, y, z) => { const l = new THREE.PointLight(c, i, d, 2); l.position.set(x, y, z); scene.add(l); return l; };
  const denNao = den(0x4fc8ff, 2.6, 20, 0, 4.2, 0);
  den(0xffc48a, 2.2, 11, -8.8, 3.0, 4.8); den(0xffc48a, 2.0, 11, 8.8, 3.0, 4.8); den(0xffb070, 1.9, 12, 7, 2.8, 11.2); den(0xffc48a, 1.3, 9, -4.4, 3.0, 11);
  den(0xffe2bf, 1.7, 12, -11.2, 3.4, -8.6); den(0xffe9cf, 1.7, 12, 11.2, 3.4, -8.6); den(0x9fd8ff, 1.2, 10, 0, 3.4, -13.6);

  /* ---------- nền, tường, cửa kính ---------- */
  const san = M(new THREE.PlaneGeometry(64, 54), mat.san, 0, 0, -1); san.rotation.x = -Math.PI / 2; san.castShadow = false;
  const daGiua = M(new THREE.CircleGeometry(7.1, 72), mat.da, 0, 0.012, 0); daGiua.rotation.x = -Math.PI / 2; daGiua.castShadow = false;
  const vongSan = M(new THREE.RingGeometry(7.1, 7.22, 96), mat.ledXanh, 0, 0.016, 0, null, false); vongSan.rotation.x = -Math.PI / 2;
  // tường sau: khung cửa kính lớn nhìn ra thành phố
  M(new THREE.PlaneGeometry(52, 11), new THREE.MeshBasicMaterial({ map: txTroi, fog: false }), 0, 5.5, -19.6, null, false);
  B(52, 0.9, 0.7, mat.tuong, 0, 0.45, -19.2); B(52, 0.5, 0.9, mat.tuong, 0, 10.9, -19.2);
  for (let i = -6; i <= 6; i++) B(0.16, 10.4, 0.3, mat.den, i * 4.2, 5.6, -19.25);
  B(52, 0.12, 0.25, mat.den, 0, 5.6, -19.25);
  M(bo(51, 0.06, 0.12, 0.02), mat.ledAm, 0, 0.94, -18.86, null, false);
  // tường hai bên: ốp nan gỗ tối, khe đèn ấm
  [-1, 1].forEach((s) => {
    B(0.6, 10.6, 44, mat.tuong, s * 25.4, 5.3, -1);
    for (let i = 0; i < 9; i++) { B(0.18, 9, 0.5, mat.soiDam, s * 25, 4.9, -17 + i * 4.3); if (i % 2) M(bo(0.05, 8.2, 0.08, 0.01), mat.ledAm, s * 24.95, 4.9, -14.85 + i * 4.3, null, false); }
  });

  /* ---------- đầu não ở giữa ---------- */
  const nao = new THREE.Group(); scene.add(nao);
  M(tru(4.3, 4.5, 0.3, 72), mat.da, 0, 0.15, 0, nao); M(tru(3.6, 3.75, 0.3, 72), mat.da, 0, 0.45, 0, nao); M(tru(2.95, 3.05, 0.3, 72), mat.da, 0, 0.75, 0, nao);
  [[4.42, 0.06], [3.7, 0.36], [3.0, 0.66]].forEach(([r, y], i) => { const v = M(new THREE.TorusGeometry(r, 0.035, 8, 96), mat.ledXanh, 0, y, 0, nao, false); v.rotation.x = Math.PI / 2; });
  const ong = M(new THREE.CylinderGeometry(2.55, 2.55, 5.5, 64, 1, true), mat.ong, 0, 3.65, 0, nao, false); ong.renderOrder = 3;
  const hao = M(new THREE.TorusGeometry(3.25, 0.045, 10, 120), mat.ledXanh, 0, 6.5, 0, nao, false); hao.rotation.x = Math.PI / 2;
  const hao2 = M(new THREE.TorusGeometry(2.62, 0.03, 8, 96), mat.ledXanh, 0, 0.93, 0, nao, false); hao2.rotation.x = Math.PI / 2;
  quang(0, 6.5, 0, 0x2f9fe8, 9, 0.22, nao); quang(0, 4.0, 0, 0x2f9fe8, 8.5, 0.3, nao);
  // bộ não: mây điểm và lưới sợi phát sáng
  function hinhNao(v) {
    const n = v.clone().normalize(); let r = 1;
    r *= 1 + 0.04 * Math.sin(n.x * 11 + n.y * 7) * Math.sin(n.y * 13 - n.z * 6) + 0.025 * Math.sin(n.z * 17 + n.x * 9);
    r *= 1 + 0.16 * Math.exp(-(Math.pow(n.x - 0.15, 2) + Math.pow(n.y + 0.5, 2)) / 0.12) * Math.min(1, Math.abs(n.z) * 2.2) - 0.1 * Math.max(0, n.x) * Math.max(0, n.y);   // thuỳ thái dương phồng, trán thấp dần
    if (n.y > -0.25) r *= 1 - 0.3 * Math.exp(-Math.pow(n.z / 0.1, 2));          // rãnh giữa hai bán cầu
    const p = V3(n.x * 1.5 * r, n.y * 1.02 * r, n.z * 1.2 * r); if (p.y < -0.42) p.y = -0.42 + (p.y + 0.42) * 0.35; return p;
  }
  const naoNhom = new THREE.Group(); naoNhom.position.set(0, 4.05, 0); naoNhom.scale.setScalar(1.18); nao.add(naoNhom);
  (function () {
    const N = 3600, pos = new Float32Array(N * 3), mau = new Float32Array(N * 3), c = new THREE.Color();
    for (let i = 0; i < N; i++) {
      let p; if (i < N * 0.86) { const u = rnd() * 2 - 1, a = rnd() * 6.283, s = Math.sqrt(1 - u * u); p = hinhNao(V3(s * Math.cos(a), u, s * Math.sin(a))); if (rnd() > 0.82) p.multiplyScalar(0.55 + rnd() * 0.4); }
      else if (i < N * 0.95) { const u = rnd() * 2 - 1, a = rnd() * 6.283, s = Math.sqrt(1 - u * u); p = V3(-1.0 + s * Math.cos(a) * 0.5, -0.62 + u * 0.3, s * Math.sin(a) * 0.62); }   // tiểu não
      else { const k = rnd(); p = V3(-0.55 - k * 0.25, -0.5 - k * 0.9, (rnd() - 0.5) * 0.22); }                                                                           // thân não
      pos.set([p.x, p.y, p.z], i * 3); c.setHSL(0.55 + rnd() * 0.04, 1, 0.45 + rnd() * 0.3); mau.set([c.r, c.g, c.b], i * 3);
    }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.BufferAttribute(mau, 3));
    naoNhom.add(new THREE.Points(g, new THREE.PointsMaterial({ size: 0.1, map: txQuang, vertexColors: true, transparent: true, opacity: 0.9, blending: THREE.AdditiveBlending, depthWrite: false })));
    const ico = new THREE.IcosahedronGeometry(1, 3), a = ico.attributes.position;
    for (let i = 0; i < a.count; i++) { const p = hinhNao(V3(a.getX(i), a.getY(i), a.getZ(i))); a.setXYZ(i, p.x, p.y, p.z); }
    naoNhom.add(new THREE.LineSegments(new THREE.WireframeGeometry(ico), new THREE.LineBasicMaterial({ color: 0x2d9fe6, transparent: true, opacity: 0.09, blending: THREE.AdditiveBlending, depthWrite: false })));
    const soi = [], n0 = V3(), tt = V3(), bb = V3();
    for (let c2 = 0; c2 < 300; c2++) {
      const u = rnd() * 1.75 - 0.75, al = rnd() * 6.283, sq = Math.sqrt(1 - u * u); n0.set(sq * Math.cos(al), u, sq * Math.sin(al));
      tt.set(rnd() - 0.5, rnd() - 0.5, rnd() - 0.5).cross(n0).normalize(); const pha = rnd() * 6, tan = 0.7 + rnd() * 0.9; let truoc2 = hinhNao(n0);
      for (let b2 = 0; b2 < 16; b2++) {
        bb.crossVectors(n0, tt).normalize(); n0.addScaledVector(tt, 0.05).addScaledVector(bb, 0.06 * Math.sin(b2 * tan + pha)).normalize(); tt.crossVectors(bb, n0).normalize();
        if (Math.abs(n0.z) < 0.07 && n0.y > -0.2) break;                    // không vắt qua rãnh giữa hai bán cầu
        const sau = hinhNao(n0); soi.push(truoc2.x, truoc2.y, truoc2.z, sau.x, sau.y, sau.z); truoc2 = sau;
      }
    }
    const gs = new THREE.BufferGeometry(); gs.setAttribute('position', new THREE.Float32BufferAttribute(soi, 3));
    naoNhom.add(new THREE.LineSegments(gs, new THREE.LineBasicMaterial({ color: 0x4fc3ff, transparent: true, opacity: 0.6, blending: THREE.AdditiveBlending, depthWrite: false })));
  })();
  const tia = M(new THREE.CylinderGeometry(1.35, 0.25, 2.3, 40, 1, true), new THREE.MeshBasicMaterial({ map: txTia, color: 0x2f9fe8, transparent: true, opacity: 0.22, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, depthWrite: false }), 0, 2.05, 0, nao, false);
  const quet = [0, 1].map((i) => { const v = M(new THREE.TorusGeometry(2.5, 0.018, 6, 80), mat.ledXanh, 0, 2 + i * 2, 0, nao, false); v.rotation.x = Math.PI / 2; return v; });
  const HAT = 150, hatPos = new Float32Array(HAT * 3), hatV = [];
  for (let i = 0; i < HAT; i++) { const a = rnd() * 6.283, r = 0.4 + rnd() * 2; hatPos.set([Math.cos(a) * r, 1 + rnd() * 5.3, Math.sin(a) * r], i * 3); hatV.push(0.15 + rnd() * 0.5); }
  const hatG = new THREE.BufferGeometry(); hatG.setAttribute('position', new THREE.BufferAttribute(hatPos, 3));
  const hatO = new THREE.Points(hatG, new THREE.PointsMaterial({ size: 0.07, map: txQuang, color: 0x8fe0ff, transparent: true, opacity: 0.8, blending: THREE.AdditiveBlending, depthWrite: false })); nao.add(hatO); boKhiNhe.push(hatO);

  /* ---------- cây: lá thật, gom thành một lưới ---------- */
  const laGeo = new THREE.PlaneGeometry(0.34, 1, 2, 7); laGeo.translate(0, 0.5, 0);
  (function () { const a = laGeo.attributes.position; for (let i = 0; i < a.count; i++) { const v = a.getY(i); a.setX(i, a.getX(i) * Math.pow(Math.sin(Math.PI * Math.min(0.97, v * 0.94 + 0.04)), 0.7)); a.setZ(i, 0.42 * v * v + Math.abs(a.getX(i)) * 0.25); } laGeo.computeVertexNormals(); })();
  const laMt = [], laMau = [], chauGeo = new THREE.LatheGeometry([[0.001, 0], [0.2, 0], [0.27, 0.42], [0.3, 0.46], [0.26, 0.46], [0.001, 0.44]].map((p) => new THREE.Vector2(p[0], p[1])), 24);
  const tam4 = new THREE.Matrix4(), q4 = new THREE.Quaternion(), e4 = new THREE.Euler(), mauLa = [0x1f6b38, 0x2c8447, 0x17552c, 0x3d9450, 0x124524];
  function cay(x, z, co, cao, y0) {
    co = co || 1; y0 = y0 || 0; const yc = y0 + 0.46 * co;
    const ch = M(chauGeo, mat.chau, x, y0, z); ch.scale.setScalar(co); const dd = M(tru(0.25, 0.25, 0.02, 20), mat.dat, x, yc - 0.02 * co, z); dd.scale.setScalar(co);
    let goc = yc; if (cao) { M(tru(0.035 * co, 0.05 * co, cao, 8), mat.soiDam, x, yc + cao / 2, z); goc = yc + cao; }
    const n = cao ? 20 : 17;
    for (let i = 0; i < n; i++) {
      const yaw = i * 2.399 + rnd(), ng = cao ? 0.35 + rnd() * 1.1 : 0.2 + (i / n) * 0.95, s = co * (cao ? 1.0 + rnd() * 0.6 : 0.6 + rnd() * 0.55);
      e4.set(ng, yaw, 0, 'YXZ'); q4.setFromEuler(e4); tam4.compose(V3(x, goc - (cao ? rnd() * 0.25 : 0), z), q4, V3(s, s, s)); laMt.push(tam4.clone());
    }
  }

  /* ---------- bàn làm việc ---------- */
  const botGeo = tru(0.17, 0.17, 0.09, 6), bots = [];
  function ban(x, z, quay, d) {
    const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = quay; scene.add(g);
    B(3.3, 0.07, 1.55, mat.soi, 0, 0.775, 0, g, 0.02, 0.09);                                  // mặt bàn sồi
    B(0.07, 0.74, 1.42, mat.trang, -1.55, 0.37, 0, g); B(0.9, 0.62, 1.36, mat.trang, 1.1, 0.43, 0, g, 0.025);   // chân tấm, hộc tủ
    B(0.9, 0.12, 1.3, mat.than, 1.1, 0.06, 0, g); [0.28, 0.58].forEach((y) => B(0.5, 0.018, 0.02, mat.den, 1.1, y, 0.69, g, 0.004));
    B(3.0, 0.5, 0.04, mat.trang, 0, 0.5, -0.7, g);                                              // tấm chắn sau
    // màn hình
    M(tru(0.16, 0.19, 0.02, 24), mat.den, -0.25, 0.82, -0.42, g); M(tru(0.022, 0.022, 0.34, 10), mat.den, -0.25, 0.99, -0.44, g);
    const mh = new THREE.Group(); mh.position.set(-0.25, 1.33, -0.4); mh.rotation.x = -0.07; g.add(mh);
    B(1.3, 0.76, 0.04, mat.den, 0, 0, 0, mh, 0.012, 0.03);
    M(new THREE.PlaneGeometry(1.22, 0.68), d.noi ? mat.manSang : mat.manToi, 0, 0, 0.022, mh, false);
    if (d.noi) quang(-0.25, 1.33, -0.2, 0x4fc8ff, 2.2, 0.28, g);
    B(0.72, 0.022, 0.25, mat.than, -0.3, 0.822, 0.22, g, 0.008); B(0.1, 0.03, 0.16, mat.than, 0.32, 0.826, 0.24, g, 0.012, 0.04);   // phím, chuột
    M(tru(0.06, 0.05, 0.13, 16), mat.trang, 0.72, 0.875, 0.3, g);                               // cốc
    [[0.9, -0.3, 0.3, 0x3e9efb], [0.9, -0.3, 0.335, 0xf2c00b], [0.9, -0.3, 0.37, 0x9aa5b1]].forEach((k, i) => B(0.46, 0.03, 0.34, SM({ color: k[3], roughness: 0.8 }), 0.95, 0.83 + i * 0.033, -0.32, g, 0.006));   // ba khay giấy: đang làm, chờ duyệt, đã xong
    cay(0, 0, 0.42, 0, 0); const cc = scene.children.slice(-2); cc.forEach((o) => { scene.remove(o); o.position.set(-1.25, 0.81, -0.38); g.add(o); });
    for (let i = laMt.length - 17; i < laMt.length; i++) { const p = V3(-1.25, 0.81 + 0.46 * 0.42, -0.38).applyAxisAngle(V3(0, 1, 0), quay).add(V3(x, 0, z)); const m = laMt[i]; m.setPosition(p); }
    // ghế xoay
    const gh = new THREE.Group(); gh.position.set(-0.2, 0, 1.25); gh.rotation.y = d.noi ? 0.15 : 0.7; g.add(gh);
    B(0.62, 0.11, 0.6, mat.vai, 0, 0.5, 0, gh, 0.045, 0.12); const lung = B(0.6, 0.72, 0.09, mat.vai, 0, 0.98, 0.31, gh, 0.04, 0.14); lung.rotation.x = 0.13;
    M(tru(0.03, 0.03, 0.34, 10), mat.den, 0, 0.3, 0, gh); for (let i = 0; i < 5; i++) { const c = B(0.36, 0.035, 0.05, mat.den, 0, 0.09, 0, gh, 0.012); c.rotation.y = i * 1.2566; c.translateX(0.17); M(new THREE.SphereGeometry(0.04, 10, 8), mat.than, Math.cos(-i * 1.2566) * 0.34, 0.04, Math.sin(-i * 1.2566) * 0.34, gh); }
    [-0.33, 0.33].forEach((sx) => B(0.05, 0.03, 0.34, mat.den, sx, 0.7, 0.05, gh, 0.012));
    // vòng trạng thái dưới sàn: đang kết nối hay không
    const v = M(new THREE.RingGeometry(2.25, 2.33, 72), d.toi ? mat.ledXanh : d.noi ? mat.ledLuc : mat.ledXam, 0, 0.018, 0.25, g, false); v.rotation.x = -Math.PI / 2;
    // trợ lý: lục giác nhỏ lơ lửng cạnh màn hình
    for (let i = 0; i < d.bot; i++) { const b = new THREE.Group(); b.position.set(0.72 + i * 0.42, 1.42, -0.35); g.add(b); const th = M(botGeo, SM({ color: 0x10202f, roughness: 0.3, metalness: 0.6, emissive: 0x1b6fa8, emissiveIntensity: 0.9 }), 0, 0, 0, b); th.rotation.x = Math.PI / 2;
      [-0.05, 0.05].forEach((ex) => M(new THREE.SphereGeometry(0.018, 8, 6), mat.ledXanh, ex, 0.02, 0.05, b, false)); M(bo(0.08, 0.012, 0.01, 0.003), mat.ledXanh, 0, -0.04, 0.05, b, false); quang(0, 0, 0.02, 0x4fc8ff, 0.8, 0.5, b); bots.push(b); }
    return g;
  }

  /* ---------- phòng kính ---------- */
  const sachMt = [], sachMau = [];
  function ke(cha, x, z, rong, tang, mauSach, quay) {
    const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = quay || 0; cha.add(g);
    B(rong, 0.1, 0.42, mat.than, 0, 0.05, 0, g); [-rong / 2 + 0.03, rong / 2 - 0.03].forEach((sx) => B(0.05, tang * 0.5 + 0.12, 0.42, mat.soi, sx, 0.1 + (tang * 0.5 + 0.12) / 2, 0, g, 0.01));
    B(rong, 0.04, 0.4, mat.soi, 0, 0.12 + tang * 0.5 + 0.08, 0, g, 0.01);
    cha.updateMatrixWorld(true); g.updateMatrixWorld(true);
    for (let t = 0; t < tang; t++) {
      const y = 0.12 + t * 0.5; B(rong - 0.08, 0.035, 0.4, mat.soi, 0, y, 0, g, 0.01);
      let xx = -rong / 2 + 0.1; while (xx < rong / 2 - 0.16) {
        if (rnd() > 0.9) { xx += 0.2; continue; }
        const w = 0.05 + rnd() * 0.06, h = 0.28 + rnd() * 0.13, ng = rnd() > 0.93 ? 0.22 : 0;
        e4.set(0, 0, ng); q4.setFromEuler(e4); tam4.compose(V3(xx + w / 2, y + 0.02 + h / 2, 0.02), q4, V3(w, h, 0.26)); sachMt.push(tam4.clone().premultiply(g.matrixWorld)); sachMau.push(mauSach[(rnd() * mauSach.length) | 0]); xx += w + 0.008 + (ng ? 0.08 : 0);
      }
    }
  }
  function phong(x, z, rong, sau, led) {
    const g = new THREE.Group(); g.position.set(x, 0, z); scene.add(g); const cao = 4.3;
    B(rong, 0.06, sau, mat.tham, 0, 0.03, 0, g, 0.02, 0.2);
    B(rong, cao, 0.18, mat.soiDam, 0, cao / 2, -sau / 2, g); for (let i = 0; i < 9; i++) B(0.1, cao - 0.5, 0.06, mat.den, -rong / 2 + 0.6 + i * (rong - 1.2) / 8, cao / 2, -sau / 2 + 0.13, g, 0.01);
    [[-1, -1], [1, -1], [-1, 1], [1, 1]].forEach(([a, b]) => B(0.1, cao, 0.1, mat.den, a * rong / 2, cao / 2, b * sau / 2, g, 0.015));
    B(rong + 0.1, 0.12, 0.12, mat.den, 0, cao, sau / 2, g, 0.015); [-1, 1].forEach((s) => B(0.12, 0.12, sau, mat.den, s * rong / 2, cao, 0, g, 0.015));
    [-1, 1].forEach((s) => { M(new THREE.PlaneGeometry(sau - 0.1, cao - 0.1), mat.kinh, s * rong / 2, cao / 2, 0, g, false).rotation.y = Math.PI / 2; });
    const cua = 2.4, tamRong = (rong - cua) / 2;                                               // mặt trước: hai tấm kính, giữa để ngỏ làm lối vào
    [-1, 1].forEach((s) => { M(new THREE.PlaneGeometry(tamRong - 0.1, cao - 0.1), mat.kinh, s * (cua / 2 + tamRong / 2), cao / 2, sau / 2, g, false); B(0.07, cao, 0.07, mat.den, s * cua / 2, cao / 2, sau / 2, g, 0.012); });
    M(bo(rong - 0.3, 0.04, 0.05, 0.01), led, 0, cao - 0.12, sau / 2 - 0.02, g, false); M(bo(rong - 0.4, 0.04, 0.05, 0.01), mat.ledAm, 0, 0.1, -sau / 2 + 0.16, g, false);
    [-rong / 4, 0, rong / 4].forEach((dx) => { M(tru(0.006, 0.006, 1.5, 6), mat.den, dx, cao - 0.2, -0.4, g, false); M(new THREE.SphereGeometry(0.13, 16, 12), mat.ledAm, dx, cao - 1.0, -0.4, g, false); quang(dx, cao - 1.0, -0.4, 0xffb86b, 1.5, 0.5, g); });
    return g;
  }

  // Tài Liệu Drive: kệ bìa hồ sơ ba màu (đang làm, chờ duyệt, đã xong), màn hình cây thư mục, bàn tra cứu
  const pDrive = phong(-11.2, -9.8, 9.4, 7.2, mat.ledXanh);
  ke(pDrive, -2.6, -3.1, 3.4, 5, [0x3e9efb, 0x2f7fd0, 0x64b5ff, 0xdfe6ee]); ke(pDrive, 2.6, -3.1, 3.4, 5, [0xf2c00b, 0xd9a400, 0xffd75a, 0xdfe6ee]);
  ke(pDrive, -4.3, -0.2, 3.6, 4, [0x9aa5b1, 0x7c8794, 0xc3cbd4], Math.PI / 2);
  B(1.9, 1.15, 0.07, mat.den, 0, 2.6, -3.42, pDrive, 0.015, 0.04); M(new THREE.PlaneGeometry(1.8, 1.05), mat.manTM, 0, 2.6, -3.38, pDrive, false); quang(0, 2.6, -3.2, 0x4fc8ff, 3.4, 0.3, pDrive);
  B(2.2, 0.06, 1.0, mat.soi, 1.6, 0.9, 0.7, pDrive, 0.02, 0.1); [-0.9, 0.9].forEach((s) => B(0.06, 0.86, 0.9, mat.trang, 1.6 + s, 0.45, 0.7, pDrive));
  M(tru(0.14, 0.16, 0.02, 20), mat.den, 1.6, 0.94, 0.55, pDrive); M(tru(0.02, 0.02, 0.26, 8), mat.den, 1.6, 1.07, 0.53, pDrive); B(1.0, 0.6, 0.04, mat.den, 1.6, 1.42, 0.55, pDrive, 0.012, 0.03); M(new THREE.PlaneGeometry(0.93, 0.53), mat.manTM, 1.6, 1.42, 0.573, pDrive, false);
  cay(-15.1, -7.2, 0.9, 1.2); cay(15.1, -7.2, 0.9, 1.2);
  // Kho đã duyệt: năm kệ cho năm nhóm, đèn xanh lục
  const pKho = phong(11.2, -9.8, 9.4, 7.2, mat.ledLuc);
  const mauDuyet = [0x2fa866, 0x3ddc84, 0x1f7d4c, 0xe8efe9, 0xcfd8d2];
  ke(pKho, -2.6, -3.1, 3.4, 5, mauDuyet); ke(pKho, 2.6, -3.1, 3.4, 5, mauDuyet); ke(pKho, 4.3, -0.2, 3.6, 5, mauDuyet, -Math.PI / 2);
  ke(pKho, -1.5, 0.4, 2.6, 3, mauDuyet); ke(pKho, 1.5, 0.4, 2.6, 3, mauDuyet);
  // Máy chủ: ba tủ máy, đèn nháy
  const pHost = phong(0, -14.6, 8.2, 5.6, mat.ledXanh);
  [-2.2, 0, 2.2].forEach((sx) => { B(1.5, 2.9, 1.1, mat.den, sx, 1.5, -1.6, pHost, 0.03); M(new THREE.PlaneGeometry(1.28, 2.6), mat.denMay, sx, 1.52, -1.04, pHost, false); });
  quang(0, 1.6, -0.6, 0x4fc8ff, 5.5, 0.22, pHost);

  /* ---------- bàn của từng người ---------- */
  ban(-8.8, 4.2, 0.5, DATA.ban[0]); ban(8.8, 4.2, -0.5, DATA.ban[1]); ban(-4.4, 10.4, 0.18, DATA.ban[2]);

  /* ---------- góc ngồi chờ ---------- */
  (function () {
    const g = new THREE.Group(); g.position.set(7, 0, 11.2); g.rotation.y = -0.35; scene.add(g);
    const th = M(new THREE.CircleGeometry(3.3, 48), mat.tham, 0, 0.014, 0, g); th.rotation.x = -Math.PI / 2; th.castShadow = false;
    function sofa(x, z, q, dai) { const s = new THREE.Group(); s.position.set(x, 0, z); s.rotation.y = q; g.add(s); B(dai, 0.3, 0.95, mat.vai, 0, 0.25, 0, s, 0.07, 0.14); B(dai, 0.62, 0.24, mat.vai, 0, 0.56, -0.38, s, 0.08, 0.1);
      [-1, 1].forEach((k) => B(0.22, 0.5, 0.95, mat.vai, k * (dai / 2 - 0.11), 0.42, 0, s, 0.08, 0.1)); const n = Math.round(dai / 0.85); for (let i = 0; i < n; i++) B((dai - 0.5) / n - 0.03, 0.16, 0.66, mat.vaiSang, -dai / 2 + 0.25 + (i + 0.5) * (dai - 0.5) / n, 0.47, 0.08, s, 0.06, 0.12);
      [-1, 1].forEach((k) => [-1, 1].forEach((j) => M(tru(0.03, 0.02, 0.1, 8), mat.den, k * (dai / 2 - 0.15), 0.05, j * 0.36, s))); }
    sofa(0, -1.75, 0, 2.6); sofa(-2.1, 0.2, Math.PI / 2, 1.9);
    M(tru(0.72, 0.72, 0.05, 40), mat.trang, 0.2, 0.42, 0.25, g); M(tru(0.05, 0.3, 0.4, 20), mat.den, 0.2, 0.2, 0.25, g);
    B(0.34, 0.03, 0.24, SM({ color: 0x31465e, roughness: 0.7 }), 0.05, 0.46, 0.2, g, 0.006); M(tru(0.06, 0.05, 0.11, 14), mat.trang, 0.5, 0.5, 0.4, g);
    quang(0.2, 0.9, 0.25, 0xffb070, 5, 0.16, g);
  })();

  /* ---------- bồn cây quanh bục, cây góc phòng ---------- */
  for (let i = 0; i < 0; i++) {
    const a0 = i * Math.PI / 2 + 0.42, da = Math.PI / 2 - 0.84, s = new THREE.Shape(); s.absarc(0, 0, 5.75, a0, a0 + da, false); s.absarc(0, 0, 5.05, a0 + da, a0, true);
    const g = new THREE.ExtrudeGeometry(s, { depth: 0.46, bevelEnabled: true, bevelSize: 0.03, bevelThickness: 0.03, bevelSegments: 2, curveSegments: 24 }); g.rotateX(-Math.PI / 2);
    M(g, mat.trang, 0, 0.04, 0);
    const s2 = new THREE.Shape(); s2.absarc(0, 0, 5.83, a0, a0 + da, false); s2.absarc(0, 0, 5.78, a0 + da, a0, true); const g2 = new THREE.ShapeGeometry(s2, 24); g2.rotateX(-Math.PI / 2); M(g2, mat.ledAm, 0, 0.03, 0, null, false);
    for (let k = 0; k < 5; k++) { const a = -(a0 + 0.1 + (da - 0.2) * k / 4); cay(Math.cos(a) * 5.4, Math.sin(a) * 5.4, 0.72 + rnd() * 0.3, k % 2 ? 0 : 0.5 + rnd() * 0.5, 0.1); }
  }
  [[-17, -5, 1.2, 1.9], [17, -5, 1.2, 1.9], [-6.2, -13, 1.1, 1.6], [6.2, -13, 1.1, 1.6], [-14.5, 8, 1.15, 1.5], [14.5, 9.5, 1.1, 1.7], [-18.5, 2.5, 1, 0], [18.5, 2, 1, 0], [-7.6, 12.5, 0.9, 1.1], [2.2, 14.2, 0.85, 0], [-20, -11, 1.25, 2.1], [20, -11, 1.25, 2.1], [11, 14.5, 1, 1.3]]
    .forEach((c) => cay(c[0], c[1], c[2], c[3]));
  // huy hiệu công ty trên sàn, trước bục
  const txHuy = cv(512, 512, (g, w) => { g.clearRect(0, 0, w, w); g.strokeStyle = '#58cdff'; g.lineWidth = 7; g.beginPath(); g.arc(256, 256, 236, 0, 6.3); g.stroke(); g.lineWidth = 2; g.beginPath(); g.arc(256, 256, 214, 0, 6.3); g.stroke();
    });
  const huy = M(new THREE.PlaneGeometry(3.4, 3.4), new THREE.MeshBasicMaterial({ map: txHuy, transparent: true, opacity: 0.85, depthWrite: false }), 0, 0.02, 9.2, null, false); huy.rotation.x = -Math.PI / 2; huy.material.blending = THREE.AdditiveBlending;

  // gom lá và sách vào lưới dùng chung (một lần vẽ cho hàng nghìn vật)
  const laO = new THREE.InstancedMesh(laGeo, mat.la, laMt.length); const cm = new THREE.Color();
  laMt.forEach((m, i) => { laO.setMatrixAt(i, m); laO.setColorAt(i, cm.setHex(mauLa[(i * 7 + (i >> 3)) % 5]).multiplyScalar(0.75 + ((i * 37) % 10) / 28)); }); laO.castShadow = true; laO.receiveShadow = true; scene.add(laO);
  const sachO = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), mat.sach, sachMt.length);
  sachMt.forEach((m, i) => { sachO.setMatrixAt(i, m); sachO.setColorAt(i, cm.setHex(sachMau[i])); }); sachO.castShadow = true; sachO.receiveShadow = true; scene.add(sachO);

  /* bộ não và bục giữa phòng của bản trước không dùng nữa: giữa màn là bìa hồ sơ dựng bằng HTML */
  let ve3d = null;
  nao.visible = false;

  /* ---------- vùng bấm được, vòng chọn ---------- */
  const vungO = [], tia2 = new THREE.Raycaster(), chuot = new THREE.Vector2();
  Object.keys(VUNG).forEach((k) => { const o = VUNG[k].o; if (!o) return; const m = new THREE.Mesh(new THREE.BoxGeometry(o[2] * 2, o[3], o[2] * 2), new THREE.MeshBasicMaterial()); m.position.set(o[0], o[3] / 2, o[1]); m.visible = false; m.userData.k = k; scene.add(m); vungO.push(m); });
  const vongChon = M(new THREE.RingGeometry(0.975, 1, 96), new THREE.MeshBasicMaterial({ color: 0x7fe0ff, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false }), 0, 0.03, 0, null, false); vongChon.rotation.x = -Math.PI / 2;

  /* ---------- điều khiển máy quay ---------- */
  ctl = new THREE.OrbitControls(cam, canvas); ctl.enableDamping = true; ctl.dampingFactor = 0.07; ctl.rotateSpeed = 0.55; ctl.zoomSpeed = 0.8; ctl.panSpeed = 0.6;
  ctl.minDistance = 6; ctl.maxDistance = 40; ctl.minPolarAngle = 0.35; ctl.maxPolarAngle = 1.47; ctl.screenSpacePanning = false;
  cam.position.set(-3, 8.5, 27); ctl.target.copy(VUNG.vp.t); ctl.enableRotate = ctl.enableZoom = ctl.enablePan = false;
  ['pointerdown', 'wheel'].forEach((e) => canvas.addEventListener(e, () => { if (bay) { bay = null; ctl.enabled = true; } }, { passive: true }));
  let keo = null;
  canvas.addEventListener('pointerdown', (e) => { keo = [e.clientX, e.clientY]; });
  canvas.addEventListener('pointerup', (e) => { if (keo && Math.hypot(e.clientX - keo[0], e.clientY - keo[1]) < 6) { const k = trung(e); if (k) window.chonVung(k); } keo = null; });
  canvas.addEventListener('pointermove', (e) => { if (e.buttons) return; const k = trung(e); canvas.style.cursor = k ? 'pointer' : 'grab'; window.sangNhan(k); });
  canvas.addEventListener('pointerleave', () => window.sangNhan(null));
  function trung(e) { const r = canvas.getBoundingClientRect(); chuot.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1); tia2.setFromCamera(chuot, cam); const h = tia2.intersectObjects(vungO, false); return h.length ? h[0].object.userData.k : null; }

  /* ---------- mức đồ hoạ ---------- */
  window.datMuc = function (m) {
    muc = m; R.setPixelRatio([0.45, 0.6, 0.75][m]);            // nền làm mờ nên vẽ thưa điểm cho nhẹ máy
    const bong = m > 0; if (R.shadowMap.enabled !== bong) { R.shadowMap.enabled = bong; scene.traverse((o) => { if (o.material) o.material.needsUpdate = true; }); }
    mt.castShadow = bong; const co = m === 2 ? 2048 : 1024; if (mt.shadow.mapSize.x !== co) { mt.shadow.mapSize.set(co, co); if (mt.shadow.map) { mt.shadow.map.dispose(); mt.shadow.map = null; } }
    boKhiNhe.forEach((o) => { o.visible = m > 0; }); document.body.classList.toggle('nhe', m === 0); co2();
  };
  const hop = canvas.parentElement;
  function co2() { const w = hop.clientWidth, h = hop.clientHeight; if (!w || !h) return; R.setSize(w, h, false); cam.aspect = w / h; cam.fov = w / h < 1.25 ? 46 : 38; const lk = window.lechKhung ? window.lechKhung() : 0, ld = window.lechDoc ? window.lechDoc() : 0; if (lk || ld) cam.setViewOffset(w, h, lk, ld, w, h); else cam.clearViewOffset(); cam.updateProjectionMatrix(); }
  window.co3d = co2; if (window.ResizeObserver) new ResizeObserver(co2).observe(hop); else addEventListener('resize', co2);

  /* ---------- vòng vẽ ---------- */
  const tam3 = V3(), em = (k) => (k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2);
  let lx = 0, ly = 0, truoc = performance.now(), dem = 0, tong = 0, lanDen = 0, le = false, moDau = true;
  window.bayToi = function (k, ngay) { const v = VUNG[k]; if (GIAM || ngay) { cam.position.copy(v.p); ctl.target.copy(v.t); bay = null; return; } bay = { t0: performance.now(), d: moDau ? 1900 : 1200, p0: cam.position.clone(), q0: ctl.target.clone(), p1: v.p, q1: v.t }; ctl.enabled = false; };
  function ve(now) {
    requestAnimationFrame(ve); if (document.hidden || window.tamDung3d) { truoc = now; return; }
    if (muc === 0) { le = !le; if (le) return; }
    const dt = Math.min(0.1, (now - truoc) / 1000), t = now / 1000; truoc = now;
    if (bay) { const k = Math.min(1, (now - bay.t0) / bay.d), e = em(k); cam.position.lerpVectors(bay.p0, bay.p1, e); cam.position.y += Math.sin(Math.PI * e) * 1.1 * (moDau ? 0 : 1); ctl.target.lerpVectors(bay.q0, bay.q1, e); if (k >= 1) { bay = null; ctl.enabled = true; moDau = false; } }
    const lc = window.lech3d || { x: 0, y: 0 }; lx += (lc.x - lx) * 0.05; ly += (lc.y - ly) * 0.05; if (!bay) cam.position.set(VUNG.vp.p.x + lx * 1.1, VUNG.vp.p.y - ly * 0.45, VUNG.vp.p.z); cam.lookAt(ctl.target);
    if (!GIAM) {
      naoNhom.rotation.y = t * 0.22; naoNhom.position.y = 4.05 + Math.sin(t * 0.9) * 0.07; const nh = 1 + Math.sin(t * 2.1) * 0.012; naoNhom.scale.setScalar(1.18 * nh);
      denNao.intensity = 2.3 + Math.sin(t * 2.1) * 0.35; tia.rotation.y = -t * 0.4; tia.material.opacity = 0.2 + Math.sin(t * 3) * 0.04;
      quet.forEach((v, i) => { const p = ((t * 0.22 + i * 0.5) % 1); v.position.y = 1.1 + p * 5.2; v.material.opacity = 1; v.scale.setScalar(1 - Math.abs(p - 0.5) * 0.12); });
      if (muc > 0) { const a = hatG.attributes.position; for (let i = 0; i < HAT; i++) { let y = a.getY(i) + hatV[i] * dt; if (y > 6.3) y = 1; a.setY(i, y); } a.needsUpdate = true; }
      bots.forEach((b, i) => { b.position.y = 1.42 + Math.sin(t * 1.7 + i * 2) * 0.05; b.rotation.y = Math.sin(t * 0.8 + i) * 0.35; });
      if (now - lanDen > 600) { lanDen = now; veDen(); }
    }
    const vc = VUNG[chon]; if (vc && vc.o) { const p = (t * 0.6) % 1; vongChon.position.set(vc.o[0], 0.03, vc.o[1]); vongChon.scale.setScalar(vc.o[2] * (1.0 + p * 0.12)); vongChon.material.opacity = GIAM ? 0.5 : 0.75 * (1 - p); } else vongChon.material.opacity = 0;
    if (ve3d) ve3d(t); R.render(scene, cam); if (window.datNhan) window.datNhan(cam, tam3);
    // tự giảm đồ hoạ khi máy chậm: đo mỗi 2,5 giây
    dem++; tong += dt; if (tong > 2.5) { const fps = dem / tong * (muc === 0 ? 2 : 1); dem = 0; tong = 0; if (tuChon && !bay && fps < 27 && muc > 0) { window.datMuc(muc - 1); if (window.baoMuc) window.baoMuc(true); } }
  }
  window.datMuc(2); requestAnimationFrame(ve);
})();

