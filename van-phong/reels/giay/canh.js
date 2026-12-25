// B243: các mẫu cảnh giấy cắt cho Reel tự động. Mỗi mẫu nhận (số cảnh, tham số, mốc lời đọc, hàm ghi tiếng động) và trả hàm vẽ (tau, dai).
// Tham số do máy chủ đọc từ kịch bản và kiểm độ dài trước khi dựng (thienkhu/reels.py, MAU_CANH); chữ trên hình chỉ đến từ kịch bản.
// Hình gốc từ hai video mẫu chủ đã duyệt (B235). Đồ vật là hình minh họa chung: không tên, không mã, không nhãn hàng.
import { K, F_VN, TAU, clamp, lerp, Easing, tw, taoMoc } from './chung.js';

export function lapCanh(B, L, EV) {
  const { st, c, at, fade, hcn, tron, daGiac, tron2, net, cat, nen, scrapoo, dau, nhanGiay, soi, dongChu, toGiay, tich, chuKy, sotRac, dauVang, xeThung, biaKep, nha, mayHuy, canhKet } = B;
  const { DUR, CUT } = L;
  const moc = taoMoc(L);
  const daiCanh = (i) => (i + 1 < CUT.length ? CUT[i + 1] : DUR) - CUT[i];

  // ---------- đồ vật ----------
  function kimTiem() {             // ống kim tiêm đã dùng, kim chĩa xuống; gốc ở giữa thân ống
    net([[0, 150], [0, 262]], '#7C8A80', 5);
    cat(daGiac([[-13, 118], [13, 118], [7, 154], [-7, 154]]), K.lime, { w: 2.5, bong: 0 });
    cat(hcn(-7, -198, 14, 84, 3), K.leaf, { w: 2.5, bong: 0 });
    cat(hcn(-44, -214, 88, 20, 8), K.leaf, { w: 3, bong: .4 });
    cat(hcn(-36, -120, 72, 240, 10), K.white, { w: 3.5 });
    cat(hcn(-56, -130, 112, 18, 7), K.paper, { w: 3, bong: 0 });
    for (let i = 0; i < 7; i++) net([[-28, -86 + i * 27], [i % 2 ? -8 : 4, -86 + i * 27]], K.bar, 4);
    cat(hcn(-28, 74, 56, 22, 5), K.ink, { vien: null, bong: 0 });
  }
  function bongBang() {            // cuộn băng gạc và miếng bông; gốc ở giữa
    cat(daGiac([[-86, 34], [-124, 70], [-108, 86], [-66, 52]]), K.white, { w: 3, bong: .3 });
    cat(hcn(-88, -22, 136, 80, 16), K.white, { w: 3 });
    for (let i = 0; i < 5; i++) net([[-70 + i * 24, -14], [-70 + i * 24, 50]], K.bar, 3);
    for (const y of [4, 32]) net([[-82, y], [40, y]], K.bar, 3);
    const e = new Path2D(); e.ellipse(46, 18, 22, 40, 0, 0, TAU);
    cat(e, K.paper, { w: 3, bong: 0 });
    cat(tron(46, 18, 8), K.bar, { vien: null, bong: 0 });
    const BONG = [[-30, -62, 30], [6, -76, 26], [36, -58, 24], [2, -50, 26]];
    for (const [x, y, r] of BONG) cat(tron(x, y, r), K.white, { w: 3, bong: .3 });
    for (const [x, y, r] of BONG) cat(tron(x, y, r - 2.5), K.white, { vien: null, bong: 0 });
  }
  function chaiLo() {              // chai thuốc và ống thuốc, nhãn không chữ; gốc ở giữa
    cat(hcn(-74, -26, 92, 118, 16), K.white, { w: 3 });
    cat(hcn(-74, 8, 92, 48, 0), K.jade, { w: 2.5, bong: 0 });
    dongChu(-62, 20, [[0, 68], [16, 48]], 7);
    cat(hcn(-52, -54, 48, 30, 6), K.white, { w: 3, bong: 0 });
    cat(hcn(-62, -84, 68, 34, 9), K.leaf, { w: 3, bong: 0 });
    cat(new Path2D('M40 92 L40 -4 C40 -26 50 -30 50 -46 C50 -56 46 -62 48 -84 L64 -84 C66 -62 62 -56 62 -46 C62 -30 72 -26 72 -4 L72 92 Z'), K.jade, { w: 3 });
    c.fillStyle = K.leaf; c.fillRect(42.5, 34, 27, 56);
  }
  function hopVang(mo = 0) {       // hộp vàng đựng vật sắc nhọn; gốc ở giữa đáy. mo 0..1: nắp nhấc lên
    cat(daGiac([[-75, -128], [75, -128], [64, 0], [-64, 0]]), K.gold, { w: 3 });
    cat(hcn(-44, -104, 88, 70, 10), K.white, { w: 2.5, bong: 0 });
    at(0, -69, 1, -.75, () => { net([[-30, 0], [30, 0]], K.ink, 5); cat(hcn(-16, -8, 30, 16, 3), K.white, { w: 2.5, bong: 0 }); net([[-30, -9], [-30, 9]], K.ink, 4); });
    at(-90 * mo, -140 - 60 * mo, 1, -.6 * mo, () => {
      cat(hcn(-84, -18, 168, 36, 10), K.paper, { w: 3, bong: .4 });
      cat(hcn(-22, -36, 44, 20, 8), K.paper, { w: 3, bong: 0 });
    });
  }
  function thungMo(mo = 0) {       // thùng giấy đựng hồ sơ; gốc ở giữa đáy. mo 0..1: hai cánh nắp mở ra
    cat(hcn(-78, -128, 156, 128, 6), K.bia, { w: 3 });
    cat(hcn(-40, -100, 80, 56, 6), K.white, { w: 2.5, bong: 0 });
    dongChu(-28, -88, [[0, 56], [16, 40], [32, 56]], 7);
    for (const d of [-1, 1]) {
      const tx = lerp(d * 2, d * 118, mo), ty = lerp(-134, -196, mo);
      cat(daGiac([[d * 78, -128], [d * 78, -138], [tx, ty - 8], [tx, ty]]), '#CDBB90', { w: 3, bong: .3 });
    }
  }
  function thungHoSo(yTe) {        // thùng hồ sơ đã đậy nắp; gốc ở giữa đáy. yTe: nhãn chữ thập xanh lá, không thì thanh xám
    cat(hcn(-72, -110, 144, 110, 6), K.bia, { w: 3 });
    cat(hcn(-80, -128, 160, 28, 5), '#CDBB90', { w: 3, bong: .3 });
    cat(hcn(-32, -82, 64, 52, 5), K.white, { w: 2.5, bong: 0 });
    if (yTe) { c.fillStyle = K.leaf; c.fillRect(-5, -74, 10, 36); c.fillRect(-18, -61, 36, 10); }
    else dongChu(-22, -70, [[0, 44], [14, 32], [28, 44]], 6);
  }
  function biaHoSo(dong, yTe, an) { // bìa hồ sơ, gốc ở giữa bìa. dong: chữ trên nhãn bìa (1-2 dòng); an: chữ chỉ để trang trí
    cat(daGiac([[-150, -172], [-52, -172], [-36, -204], [-134, -204]]), K.bia, { w: 3, bong: .4 });
    cat(hcn(-150, -180, 300, 370, 10), K.bia, { w: 3 });
    cat(hcn(-122, -152, 244, 128, 10), K.white, { w: 2.5, bong: 0 });
    dong.forEach((s, k) => st.drawText(s, 0, dong.length > 1 ? -100 + k * 52 : -74, { size: 42, weight: 800, family: F_VN, color: K.ink, align: 'center', maxWidth: 220, decorative: an, role: 'label' }));
    if (yTe) { c.fillStyle = K.leaf; c.fillRect(-9, 6, 18, 56); c.fillRect(-28, 25, 56, 18); }
    else dongChu(-80, 14, [[0, 160], [24, 120]], 12);
    dongChu(-112, 88, [[0, 224], [28, 180], [56, 224]], 12);
    c.fillStyle = 'rgba(11,42,27,.16)'; c.fillRect(-150, 160, 300, 8);
  }
  function racSinhHoat(nay) {      // vài món rác sinh hoạt nhô lên khỏi miệng sọt; gốc ở tâm miệng sọt
    at(8, -36 - nay * .6, 1, .1, () => {
      cat(daGiac([[-40, -6], [-26, -34], [4, -42], [34, -24], [42, 6], [24, 34], [-10, 40], [-36, 22]]), K.paper, { w: 2.5, bong: .3 });
      net([[-20, -10], [0, -22], [12, -2], [-6, 14], [6, 30]], '#9AA39A', 2.5); net([[12, -2], [30, 4]], '#9AA39A', 2.5);
    });
    at(92, -30 - nay, 1, .3, () => {
      cat(daGiac([[-30, -44], [30, -44], [22, 44], [-22, 44]]), K.white, { w: 2.5, bong: .3 });
      cat(daGiac([[-27, -16], [27, -16], [24, 12], [-24, 12]]), K.lime, { w: 2, bong: 0 });
      cat(hcn(-34, -54, 68, 14, 5), K.paper, { w: 2.5, bong: 0 });
    });
    at(-86, -8 - nay * .8, 1, -.12, () => {
      cat(new Path2D('M-8 -30 C-40 -34 -62 -6 -66 30 C-52 14 -34 6 -14 6 Z'), K.gold, { w: 2.5, bong: .3 });
      cat(new Path2D('M8 -30 C40 -34 62 -6 66 30 C52 14 34 6 14 6 Z'), K.gold, { w: 2.5, bong: .3 });
      cat(new Path2D('M-12 -34 C-6 -52 6 -52 12 -34 C14 -10 8 34 0 52 C-8 34 -14 -10 -12 -34 Z'), '#E9C74A', { w: 2.5, bong: .3 });
      cat(hcn(-5, -62, 10, 16, 3), K.ink, { vien: null, bong: 0 });
    });
  }
  function baoTai(x, y, truoc) {   // bao tải mở miệng: gọi hai lần, miệng bao (phía sau) rồi thân bao (phía trước)
    const rx = 204, h = 262;
    if (!truoc) { const m = new Path2D(); m.ellipse(x, y, rx, 40, 0, 0, TAU); cat(m, K.toi, { w: 3, bong: 0 }); return; }
    const than = new Path2D();
    than.ellipse(x, y, rx, 40, 0, Math.PI, 0, true);
    than.bezierCurveTo(x + rx + 36, y + 90, x + rx + 32, y + h - 30, x + rx - 14, y + h);
    than.quadraticCurveTo(x, y + h + 20, x - rx + 14, y + h);
    than.bezierCurveTo(x - rx - 32, y + h - 30, x - rx - 36, y + 90, x - rx, y);
    than.closePath();
    cat(than, K.bia);
    c.save(); c.clip(than); c.fillStyle = 'rgba(63,145,80,.5)'; for (const d of [-150, 134]) c.fillRect(x + d, y - 50, 16, h + 90); c.restore();
    const vanh = new Path2D(); vanh.ellipse(x, y, rx, 40, 0, 0, Math.PI);
    c.save(); c.strokeStyle = K.ink; c.lineWidth = 3; c.stroke(vanh); c.restore();
  }
  function hopDongNho() {          // tờ hợp đồng nhỏ đã ký, có dấu tích; gốc ở giữa
    cat(hcn(-62, -80, 124, 160, 6), K.white, { w: 3, bong: .6 });
    cat(hcn(-62, -80, 124, 34, 6), K.lime, { w: 3, bong: 0 });
    dongChu(-44, -30, [[0, 88], [22, 70], [44, 88]], 9);
    net('M-42 56 q10 -20 18 -4 t16 -4 t14 4', K.ink, 3);
    cat(tron(48, 62, 27), K.leaf, { w: 3, bong: .3 });
    tich(48, 62, .72, K.white, 9);
  }
  function dienThoai(tau) {        // điện thoại đang reo, màn hình không có số; gốc ở giữa máy
    for (const d of [-1, 1]) for (let i = 0; i < 2; i++) {
      const ph = (tau * 1.6 + i * .5) % 1;
      c.save(); c.globalAlpha *= 1 - ph; c.strokeStyle = K.leaf; c.lineWidth = 7; c.lineCap = 'round';
      c.beginPath(); c.arc(0, 0, 118 + ph * 44, d > 0 ? -.55 : Math.PI - .55, d > 0 ? .55 : Math.PI + .55); c.stroke();
      c.restore();
    }
    at(0, 0, 1, Math.sin(tau * 26) * .07, () => {
      cat(hcn(-64, -108, 128, 216, 24), K.ink, { vien: null });
      cat(hcn(-52, -88, 104, 160, 10), K.lime, { vien: null, bong: 0 });
      at(0, -2, 1, -.7, () => {
        c.save(); c.strokeStyle = K.ink; c.lineWidth = 13; c.lineCap = 'round';
        c.beginPath(); c.arc(0, -34, 46, Math.PI * .22, Math.PI * .78); c.stroke();
        c.restore();
        for (const d of [-1, 1]) cat(hcn(d * 35 - 14, -14, 28, 22, 8), K.ink, { vien: null, bong: 0 });
      });
      cat(tron(0, 90, 8), K.bar, { vien: null, bong: 0 });
    });
  }
  function canDia(goc) {           // cân bàn, mặt đồng hồ không có số; gốc ở giữa chân cân. goc: góc kim
    cat(hcn(-150, -92, 300, 92, 18), K.green, { w: 3 });
    cat(hcn(-18, -150, 36, 62, 6), K.ink, { vien: null, bong: 0 });
    cat(hcn(-150, -172, 300, 26, 10), K.bar, { w: 3, bong: .4 });
    cat(tron(0, -46, 37), K.white, { w: 3, bong: 0 });
    for (let i = 0; i < 8; i++) { const a = i / 8 * TAU; net([[Math.cos(a) * 26, -46 + Math.sin(a) * 26], [Math.cos(a) * 32, -46 + Math.sin(a) * 32]], K.ink, 2.5); }
    net([[0, -46], [Math.cos(goc) * 25, -46 + Math.sin(goc) * 25]], K.ink, 5);
    cat(tron(0, -46, 6), K.lime, { w: 2, bong: 0 });
  }
  const LUA = new Path2D('M0 0 C-84 0 -100 -72 -64 -130 C-54 -102 -36 -98 -32 -114 C-46 -172 -10 -222 14 -264 C14 -216 54 -198 64 -140 C72 -152 76 -168 74 -180 C106 -122 98 0 0 0 Z');
  function ngonLua(tau, pha) {     // ngọn lửa giấy cắt ba lớp, gốc ở chân lửa
    [[1, K.gold, 3], [.66, '#E9C74A', 0], [.34, K.paper, 0]].forEach(([s, mau, w], k) =>
      at(0, 0, s * (1 + .05 * Math.sin(tau * 13 + pha + k)), .07 * Math.sin(tau * 9 + pha * 2 + k * 1.7), () => cat(LUA, mau, { w, bong: k ? 0 : .4 }), s * (1 + .11 * Math.sin(tau * 16 + pha + k * 2))));
  }
  function thungPhuy(truoc) {      // thùng phuy đốt giấy: gọi hai lần, miệng thùng rồi thân thùng; gốc ở giữa đáy
    const rx = 152, h = 372;
    if (!truoc) { const m = new Path2D(); m.ellipse(0, -h, rx, 34, 0, 0, TAU); cat(m, K.toi, { w: 3, bong: 0 }); return; }
    const than = new Path2D();
    than.ellipse(0, -h, rx, 34, 0, Math.PI, 0, true);
    than.lineTo(rx, -16); than.quadraticCurveTo(0, 18, -rx, -16); than.closePath();
    cat(than, K.mid);
    c.save(); c.clip(than); c.strokeStyle = K.green; c.lineWidth = 15;
    for (const y of [-h * .68, -h * .36]) { c.beginPath(); c.ellipse(0, y, rx, 34, 0, 0, Math.PI); c.stroke(); }
    c.restore();
    c.save(); c.strokeStyle = K.ink; c.lineWidth = 3; c.lineJoin = 'round'; c.stroke(than); c.restore();
  }
  function thungGiay(mo, bang, niem, chu) {   // thùng giấy trên xe đẩy, gốc ở giữa đáy. mo: nắp còn mở; bang: băng dán; niem: dấu niêm phong
    if (mo > .02) for (const [x, r] of [[-98, -.1], [0, .03], [96, .11]]) at(x, lerp(-146, -306, mo), .52, r, () => biaHoSo(['HỒ SƠ'], false, true));
    cat(hcn(-190, -250, 380, 250, 8), K.bia, { w: 3 });
    c.fillStyle = 'rgba(11,42,27,.10)'; c.fillRect(-190, -62, 380, 10);
    for (const d of [-1, 1]) {
      const tx = lerp(d * 3, d * 268, mo), ty = lerp(-258, -372, mo);
      cat(daGiac([[d * 190, -250], [d * 190, -268], [tx, ty - 16], [tx, ty]]), '#CDBB90', { w: 3, bong: .3 });
    }
    if (bang > 0) { c.save(); c.globalAlpha *= bang; cat(hcn(-36, -278, 72, lerp(20, 128, bang), 4), K.white, { w: 2.5, bong: .3 }); c.restore(); }
    dau(0, -92, -.05, niem, chu, 40);
  }
  function xeDay(quay) {           // xe đẩy hàng, gốc ở giữa mặt sàn xe
    net([[-226, 8], [-226, -330], [-282, -352]], K.ink, 13);
    cat(hcn(-240, 0, 480, 24, 8), K.ink, { vien: null, bong: .5 });
    for (const x of [-160, 160]) at(x, 52, 1, quay, () => {
      cat(tron(0, 0, 30), K.ink, { vien: null, bong: .4 });
      cat(tron(0, 0, 13), K.lime, { w: 2, bong: 0 });
      net([[-11, 0], [11, 0]], K.ink, 3);
    });
  }
  function hinhKhoa(tau, t0) {     // ổ khóa: quai sập xuống lúc t0
    const y0 = -12 - (1 - tw(tau, t0, t0 + .24, Easing.easeOutBack)) * 24;
    c.save(); c.strokeStyle = K.ink; c.lineWidth = 15; c.lineCap = 'round';
    c.beginPath(); c.moveTo(-27, y0 + 8); c.lineTo(-27, y0 - 14); c.arc(0, y0 - 14, 27, Math.PI, 0); c.lineTo(27, y0 + 8); c.stroke();
    c.restore();
    cat(hcn(-46, -12, 92, 70, 14), K.ink, { vien: null, bong: 0 });
    c.fillStyle = K.lime; c.beginPath(); c.arc(0, 14, 10, 0, TAU); c.fill(); c.fillRect(-4, 16, 8, 24);
  }
  function hinhLa(tau, t0) {       // chiếc lá bật ra lúc t0
    at(0, 6, tw(tau, t0, t0 + .35, Easing.easeOutBack), .5 + Math.sin(tau * 2) * .05, () => {
      cat(new Path2D('M0 64 C-54 30 -54 -30 0 -68 C54 -30 54 30 0 64 Z'), K.green, { vien: null, bong: 0 });
      c.save(); c.strokeStyle = K.lime; c.lineWidth = 6; c.lineCap = 'round';
      c.beginPath(); c.moveTo(0, 54); c.lineTo(0, -46);
      for (const [y, d] of [[30, 22], [-2, 19]]) for (const s of [-1, 1]) { c.moveTo(0, y); c.lineTo(s * d, y - d * .85); }
      c.stroke();
      c.restore();
    });
  }
  function hinhTich(tau, t0) { tich(0, 0, 2.2 * tw(tau, t0, t0 + .3, Easing.easeOutBack), K.ink, 9); }
  function hopLuu(truoc, chu, an) { // hộp lưu hồ sơ: gọi hai lần, miệng hộp rồi mặt trước; gốc ở giữa đáy
    if (!truoc) { cat(daGiac([[-170, -250], [170, -250], [146, -290], [-146, -290]]), K.toi, { w: 3, bong: 0 }); return; }
    cat(hcn(-170, -250, 340, 250, 8), K.bia, { w: 3 });
    cat(hcn(-140, -182, 280, 92, 12), K.white, { w: 2.5, bong: 0 });
    st.drawText(chu, 0, -122, { size: 42, weight: 800, family: F_VN, color: K.ink, align: 'center', maxWidth: 250, decorative: an, role: 'label' });
    cat(hcn(-44, -62, 88, 24, 12), K.toi, { vien: null, bong: 0 });
  }

  // Bảng đồ vật cho tham số "vat": hàm vẽ (gốc ở giữa món), cỡ ở cảnh móc, cỡ trên đĩa, góc trên đĩa, chỗ dừng trong sọt.
  const VAT = {
    'giay': { ve: () => toGiay(214, 290), moc: 1.1, dia: .62, r: .08, cuoi: 905 },
    'bia': { ve: () => biaHoSo(['HỒ SƠ'], false, true), moc: .95, dia: .52, r: .06, cuoi: 905 },
    'bia-y-te': { ve: () => biaHoSo(['HỒ SƠ', 'BỆNH ÁN'], true, true), moc: .95, dia: .52, r: .06, cuoi: 905 },
    'thung': { ve: () => at(0, 64, 1, 0, () => thungHoSo(false)), moc: 1.3, dia: .95, r: 0, cuoi: 960 },
    'kim-tiem': { ve: kimTiem, moc: 1.15, dia: .44, r: .62, cuoi: 905 },
    'bong-bang': { ve: bongBang, moc: 1.3, dia: 1, r: 0, cuoi: 960 },
    'chai-thuoc': { ve: chaiLo, moc: 1.4, dia: 1, r: 0, cuoi: 960 },
    'hop-vang': { ve: () => at(0, 75, 1, 0, () => hopVang()), moc: 1.2, dia: .9, r: 0, cuoi: 960 },
  };
  const vat = (ma) => VAT[ma] || VAT.giay;

  // ---------- mẫu cảnh. G(k): lúc bắt đầu câu thứ k của cảnh; am(giây, tên, độ to): tiếng động ----------
  const MAU = {};

  // Móc: một món bị bỏ nhầm chỗ, bật ngược ra, dấu đỏ đóng lên. p: vat, noi ('rac' | 'bao'), nhan, dau.
  MAU.moc = (p, G, am) => {
    const v = vat(p.vat), bao = p.noi === 'bao';
    const G0 = Math.max(G(1), 1.25), cham = .62, bat = G0 + .02, dong = G0 + .42;
    am(.16, 'whoosh', .6); am(cham, 'pop', .8); am(bat, 'whoosh', .7); am(dong + .14, 'stamp', 1);
    return (tau, dai) => {
      nen(K.stone, K.san, 1250, 1);
      const rung = tau > dong + .14 ? 16 * (1 - tw(tau, dong + .14, dong + .54, Easing.linear)) : tau > cham ? 7 * (1 - tw(tau, cham, cham + .3, Easing.linear)) : 0;
      st.useCamera({ zoom: 1 + .03 * tau / dai, shake: rung, seed: 5 }, () => {
        cat(tron(600, 640, 420), K.jade, { vien: null, bong: .7 });
        const roi = tw(tau, .16, cham, Easing.easeInCubic), ra = tw(tau, bat, bat + .4, Easing.easeOutBack);
        let q = { x: lerp(600, 628, roi), y: lerp(170, v.cuoi, roi), r: lerp(-.7, .22, roi), s: v.moc };
        q = tron2(q, { x: 600, y: 520 + Math.sin(tau * 3) * 8, r: -.18, s: v.moc }, ra);
        const mon = () => fade(tw(tau, .1, .2), () => at(q.x, q.y, q.s, q.r, v.ve));
        const nay = tau > cham ? Math.sin(tw(tau, cham, cham + .28, Easing.linear) * Math.PI) * 22 : 0;
        if (bao) baoTai(600, 985, false); else sotRac(600, 1000, false);
        if (ra < .5) mon();                                  // món còn trong sọt: nằm sau thân sọt
        if (!bao) at(600, 1000, tw(tau, 0, .36, Easing.easeOutBack), 0, () => racSinhHoat(nay));
        if (bao) baoTai(600, 985, true); else sotRac(600, 1000, true);
        at(600, 1150, tw(tau, .05, .4, Easing.easeOutBack), -.02, () => nhanGiay(p.nhan, { size: 32, rong: 320 }));
        if (ra >= .5) {                                      // món đã bật ra: vòng sáng phía sau rồi tới món
          fade(.9 * tw(tau, bat + .2, bat + .5), () => cat(tron(600, 520, 250), K.paper, { vien: K.lime, w: 8, bong: .5 }));
          mon();
        }
        dau(540, 884, -.08, tw(tau, dong, dong + .14, Easing.linear), p.dau, 56);
        const nhay = tau > bat ? Math.sin(tw(tau, bat, bat + .42, Easing.linear) * Math.PI) * 36 : 0;
        scrapoo(tau < bat ? 'lo' : 'giat', 190, 1092 - nhay, 118, tw(tau, .12, .5, Easing.easeOutBack), tau, -.06);
      });
    };
  };

  // Ba món hiện trên ba đĩa giấy rồi rơi vào hộp riêng. p: mon [{vat, ten}] x3, hop ('vang' | 'thung').
  MAU.ba_mon = (p, G, am) => {
    const g = Math.max(G(1), 1.5), b = (g - .35) / 2.4, T = [.15, .15 + b, .15 + 2 * b], X = [220, 540, 860];
    T.forEach((t) => am(t, 'pop', .6)); am(g + .3, 'whoosh', .5); am(g + 1.2, 'click', .8);
    return (tau, dai) => {
      const mo = tw(tau, g - .3, g) * (1 - tw(tau, g + 1.02, g + 1.2, Easing.easeInCubic));
      nen(K.jade, K.sanNgoc, 1250, 2);
      st.useCamera({ zoom: 1 + .025 * tau / dai }, () => {
        cat(tron(540, 640, 430), K.paper, { vien: null, bong: .7 });
        p.mon.slice(0, 3).forEach((m, k) => {
          const v = vat(m.vat), vao = tw(tau, T[k], T[k] + .35, Easing.easeOutBack), t0 = g + .08 + k * .2, roi = tw(tau, t0, t0 + .44, Easing.easeInCubic);
          fade(1 - tw(tau, t0, t0 + .3), () => {           // đĩa và nhãn mờ đi khi món rời đĩa
            at(X[k], 560, vao, 0, () => cat(tron(0, 0, 134), K.white, { w: 3, bong: .7 }));
            at(X[k], 754, vao, 0, () => nhanGiay(m.ten, { size: 34, rong: 236, an: vao < .5 || roi > 0 }));
          });
          const q = tron2({ x: X[k], y: 560 + Math.sin(tau * 2.4 + k * 2) * 5, r: v.r, s: vao * v.dia }, { x: 540 + (k - 1) * 34, y: 1080, r: (k - 1) * .6, s: v.dia * .8 }, roi);
          at(q.x, q.y - Math.sin(roi * Math.PI) * 70, q.s, q.r, v.ve);
        });
        at(540, 1238, 2 * tw(tau, .04, .4, Easing.easeOutBack), 0, () => (p.hop === 'vang' ? hopVang(mo) : thungMo(mo)));   // hộp vẽ sau: món rơi khuất sau thành hộp
        at(712, 962, tw(tau, g + 1.24, g + 1.52, Easing.easeOutBack), 0, () => { cat(tron(0, 0, 46), K.lime, { w: 3.5, bong: .5 }); tich(0, 0, 1.25); });
        scrapoo('quyet', 896, 1120, 100, tw(tau, .2, .6, Easing.easeOutBack), tau, .05);
      });
    };
  };

  // Hai hay ba cơ sở mọc lên, mỗi nơi nhận một tờ hợp đồng nhỏ. p: nha [{ten, kieu ('cong' | 'sao' | 'giay')}] x2-3.
  MAU.co_so = (p, G, am) => {
    const g = Math.max(G(1), 1.4), n = Math.min(3, p.nha.length);
    const KHUNG = n >= 3
      ? [{ x: 540, w: 400, h: 560, co: 40, tang: 3, mau: K.paper }, { x: 196, w: 330, h: 400, co: 34, tang: 2, mau: K.white }, { x: 884, w: 340, h: 400, co: 32, tang: 2, mau: K.white }]
      : [{ x: 300, w: 400, h: 520, co: 38, tang: 3, mau: K.paper }, { x: 780, w: 400, h: 460, co: 38, tang: 2, mau: K.white }];
    const DS = KHUNG.map((k, j) => ({ ...k, ten: p.nha[j].ten, kieu: p.nha[j].kieu, t: .12 + j * (g - .4) / n, thu: n >= 3 ? [1, 0, 2][j] : j }));
    DS.forEach((s) => { am(s.t, 'pop', .6); am(g + .08 + s.thu * .2, 'paper_flip', .6); });
    return (tau, dai) => {
      nen(K.paper, K.san, 1250, 3);
      st.useCamera({ zoom: 1 + .025 * tau / dai }, () => {
        cat(tron(540, 700, 440), K.jade, { vien: null, bong: .7 });
        for (const s of DS) {                              // từng nhà mọc lên từ mặt đất
          const vao = tw(tau, s.t, s.t + .4, Easing.easeOutBack);
          at(s.x, 1250, 1, 0, () => nha({ ...s, an: vao < .6 }), vao);
        }
        for (const s of DS) {
          const u = tw(tau, g + .05 + s.thu * .2, g + .4 + s.thu * .2, Easing.easeOutBack);
          at(s.x + 96, 1132 - (1 - u) * 30, u, (s.thu - (n - 1) / 2) * .08, hopDongNho);
        }
        scrapoo('cuoi', 540, n >= 3 ? 446 : 430, 100, tw(tau, .2, .6, Easing.easeOutBack), tau, .03);
      });
    };
  };

  // Xe thu gom chạy tới, ba món nhảy lên thùng, cửa cuốn kéo xuống, băng chữ hiện. p: chu, hang ('hop-vang' | 'thung').
  MAU.xe = (p, G, am) => {
    const S = 1.25, X0 = 600, yTe = p.hang === 'hop-vang';
    const G3 = Math.max(G(1), 1.6), T_GOM = clamp(lerp(G(0), G3, .42), .85, 99), E = Math.max(G3, T_GOM + 1.05);   // E: lúc cửa cuốn đóng xong một nửa
    const HOP = [{ x0: 315, y0: 1250 - (yTe ? 156 : 128), lx: -216 }, { x0: 232, y0: 1250, lx: -96 }, { x0: 398, y0: 1250, lx: 24 }];
    const mon = yTe ? () => hopVang() : () => thungHoSo(false);
    am(.78, 'sub_drop', .7); [0, 1, 2].forEach((k) => am(T_GOM + k * .24, 'pop', .5)); am(E + .3, 'click', .9);
    return (tau, dai) => {
      nen(K.jade, K.sanNgoc, 1250, 4);
      st.useCamera({ zoom: 1 + .022 * tau / dai }, () => {
        cat(tron(540, 610, 400), K.paper, { vien: null, bong: .7 });
        const den = tw(tau, .1, .78), nhun = tau > .78 ? Math.exp(-(tau - .78) * 7) * Math.sin((tau - .78) * 22) * 10 : 0;
        const dong = tw(tau, E - .1, E + .34, Easing.easeInOutCubic);
        const no = tw(tau, E + .4, E + .8), di = tw(tau, dai - .5, dai, Easing.easeInCubic);
        const X = lerp(1760, X0, den) + di * 70, rungXe = no * Math.sin(tau * 38) * 1.6;
        const u = HOP.map((_, k) => tw(tau, T_GOM + k * .24, T_GOM + k * .24 + .42, Easing.linear));
        for (let i = 0; i < 7; i++) {                      // vạch đường trôi khi xe chạy
          const x = ((i * 230 - (tau - E - .4) * no * 420) % 1610 + 1610) % 1610 - 260;
          fade(.75, () => cat(hcn(x, 1292, 120, 13, 6), K.white, { vien: null, bong: 0 }));
        }
        at(X, 1250 + nhun + rungXe, S, 0, () => xeThung({
          quay: (lerp(1760, X0, den) - X0) / 58 / S + (tau > E + .4 ? (tau - E - .4) * no * 7 : 0),
          dong,
          trong: () => HOP.forEach((h, k) => { if (u[k] >= 1) at(h.lx, -142, .66, 0, mon); }),
          tren: () => {
            const b = tw(tau, E + .34, E + .62, Easing.easeOutBack);
            at(-90, -262, b, 0, () => nhanGiay(p.chu, { size: 44, rong: 312, an: b < .98 || di > 0 }));
          },
        }));
        for (let i = 0; i < 3; i++) {                      // khói ống xả
          const ph = ((tau - E - .4) * 1.4 + i / 3) % 1;
          if (no > 0 && ph > 0) fade((1 - ph) * no * .8, () => cat(tron(X - 440 - ph * 90, 1196 - ph * 70, 16 + ph * 22), K.white, { vien: null, bong: .3 }));
        }
        HOP.forEach((h, k) => {                            // món còn ở ngoài hay đang nhảy
          if (u[k] >= 1) return;
          const e = Easing.easeInOutCubic(u[k]), vao = tw(tau, .02 + k * .08, .34 + k * .08, Easing.easeOutBack);
          at(lerp(h.x0, X0 + h.lx * S, e), lerp(h.y0, 1250 - 142 * S, e) - Math.sin(u[k] * Math.PI) * 250, lerp(1, .66 * S, e) * vao, Math.sin(u[k] * Math.PI) * .3, mon);
        });
        scrapoo('quyet', 850, 452, 104, tw(tau, .15, .55, Easing.easeOutBack), tau, .04);
      });
    };
  };

  // Tờ hợp đồng: từng điều được tích theo lời đọc, hai bên ký. p: tieu_de, dong [chữ] x2-3.
  MAU.hop_dong = (p, G, am) => {
    const g = Math.max(G(1), 1.2), n = Math.min(3, p.dong.length);
    const T = n >= 3 ? [lerp(G(0), g, .6), g + .12, g + .8] : [lerp(G(0), g, .6), g + .3];
    am(.06, 'paper_flip', .8); T.forEach((t) => am(t, 'marker', .7));
    return (tau, dai) => {
      const vao = tw(tau, .04, .46, Easing.easeOutBack);
      nen(K.green, K.toi, 1250, 5);
      st.useCamera({ zoom: 1 + .025 * tau / dai }, () => {
        at(540, 700 + (1 - vao) * 80, vao, lerp(-.1, -.012, vao), () => {
          cat(hcn(-330, -410, 660, 820, 12), K.paper, { w: 4 });
          st.drawText(p.tieu_de, 0, -296, { size: 52, weight: 800, family: F_VN, color: K.ink, align: 'center', maxWidth: 580, decorative: vao < .6, role: 'title' });
          cat(hcn(-80, -262, 160, 10, 5), K.leaf, { vien: null, bong: 0 });
          p.dong.slice(0, n).forEach((s, k) => {
            const y = -128 + k * 150 + (3 - n) * 75, u = tw(tau, T[k], T[k] + .3, Easing.easeOutBack);
            fade(tw(tau, T[k], T[k] + .2), () => cat(hcn(-296, y - 60, 592, 120, 16), K.jade, { vien: null, bong: 0 }));   // dòng đang đọc tới được tô nền
            cat(tron(-236, y, 36), u > 0 ? K.lime : K.white, { w: 3, bong: 0 });
            if (u > 0) tich(-236, y, u);
            st.drawText(s, -176, y + 10, { size: 48, weight: 700, family: F_VN, color: K.ink, maxWidth: 450, decorative: vao < .6, role: 'label' });
            dongChu(-176, y + 32, [[0, 360]], 10);
          });
          fade(tw(tau, g + 1.3, g + 1.7), () => { for (const x of [-250, 70]) { chuKy(x, 330, 1.15); c.fillStyle = K.bar; c.fillRect(x - 8, 350, 190, 5); } });
        });
        scrapoo('cuoi', 912, 1150, 96, tw(tau, .3, .7, Easing.easeOutBack), tau, .04);
      });
    };
  };

  // Tờ lịch treo tường, các ô định kỳ được tích; điện thoại reo để hẹn thêm. p: tieu_de.
  MAU.lich = (p, G, am) => {
    const g = Math.max(G(1), 1.5);
    [.55, .8, 1.05, 1.3].forEach((t) => am(t, 'data_tick', .6)); am(g + .05, 'radar_ping', .6); am(g + .9, 'pop', .7);
    return (tau, dai) => {
      nen(K.stone, K.san, 1250, 6);
      st.useCamera({ zoom: 1 + .025 * tau / dai }, () => {
        cat(tron(520, 680, 430), K.jade, { vien: null, bong: .7 });
        const vao = tw(tau, .04, .46, Easing.easeOutBack);
        at(450, 690 + (1 - vao) * 70, vao, -.02, () => {
          cat(hcn(-310, -340, 620, 680, 20), K.white, { w: 4 });
          c.save(); c.clip(hcn(-310, -340, 620, 680, 20)); c.fillStyle = K.green; c.fillRect(-310, -340, 620, 132); c.restore();
          for (const x of [-190, 190]) cat(hcn(x - 13, -378, 26, 74, 13), K.ink, { vien: null, bong: .3 });
          st.drawText(p.tieu_de, 0, -254, { size: 56, weight: 800, family: F_VN, color: K.paper, align: 'center', maxWidth: 560, decorative: vao < .6, role: 'title' });
          for (let r = 0; r < 4; r++) for (let q = 0; q < 5; q++) {
            const x = -268 + q * 110, y = -176 + r * 122, dinhKy = q === 1, them = r === 2 && q === 3;
            const u = dinhKy ? tw(tau, .55 + r * .25, .8 + r * .25, Easing.easeOutBack) : them ? tw(tau, g + .9, g + 1.2, Easing.easeOutBack) : 0;
            cat(hcn(x, y, 96, 104, 12), u > 0 ? (dinhKy ? K.lime : K.gold) : K.stone, { w: 2.5, bong: 0 });
            if (u > 0) tich(x + 48, y + 54, 1.1 * u);
          }
        });
        at(872, 884, tw(tau, g, g + .35, Easing.easeOutBack), 0, () => dienThoai(tau));
        scrapoo('quyet', 880, 452, 100, tw(tau, .2, .6, Easing.easeOutBack), tau, .04);
      });
    };
  };

  // Biên bản trên bìa kẹp, món được đặt lên cân. p: tieu_de, dong [chữ] x2, vat ('hop-vang' | 'thung').
  MAU.bien_ban = (p, G, am) => {
    const g = Math.max(G(1), 1.3), dat = .95, mon = p.vat === 'hop-vang' ? () => hopVang() : () => thungHoSo(false);
    am(.06, 'paper_flip', .7); am(dat, 'sub_drop', .5); am(g + .1, 'marker', .7); am(g + .62, 'marker', .7);
    return (tau, dai) => {
      const vao = tw(tau, .04, .46, Easing.easeOutBack);
      nen(K.jade, K.sanNgoc, 1250, 7);
      st.useCamera({ zoom: 1 + .025 * tau / dai }, () => {
        cat(tron(540, 690, 430), K.paper, { vien: null, bong: .7 });
        at(372, 706 + (1 - vao) * 70, vao, -.025, () => biaKep({
          tieuDe: p.tieu_de, dong: p.dong.slice(0, 2),
          u: [tw(tau, g + .1, g + .4), tw(tau, g + .62, g + .92)], ky: tw(tau, g + 1.15, g + 1.5), an: vao < .6,
        }));
        const bay = tw(tau, .5, dat, Easing.linear), nay = tau > dat ? Math.exp(-(tau - dat) * 6) * Math.sin((tau - dat) * 20) : 0;
        at(846, 1250, tw(tau, .1, .45, Easing.easeOutBack), 0, () => canDia(-Math.PI / 2 + (bay >= 1 ? 2.1 + nay * .9 : 0)));
        if (bay > 0) at(lerp(1210, 846, Easing.easeOutCubic(bay)), 1078 - Math.sin(bay * Math.PI) * 150 + (bay >= 1 ? nay * 4 : 0), 1.2, (1 - bay) * .35, mon);
        scrapoo('cuoi', 850, 520, 100, tw(tau, .2, .6, Easing.easeOutBack), tau, .04);
      });
    };
  };

  // Tự đốt: thùng phuy bốc khói, tờ giấy nét đứt bị gạch chéo. p: chu (chữ trên tờ giấy).
  MAU.dot = (p, G, am) => {
    const g = Math.max(G(1), 1.4), Xp = 322;
    am(.58, 'pop', .6); am(.78, 'pop', .6); am(.8, 'whoosh', .7); am(g + .02, 'paper_flip', .7); am(g + .5, 'marker', .8); am(g + .64, 'marker', .8);
    return (tau, dai) => {
      const lua = tw(tau, .78, 1.2, Easing.easeOutBack), cheo = tw(tau, g + .5, g + .78, Easing.linear);
      nen(K.paper, K.san, 1250, 2);
      const rung = tau > g + .78 ? 9 * (1 - tw(tau, g + .78, g + 1.1, Easing.linear)) : 0;
      st.useCamera({ zoom: 1 + .025 * tau / dai, shake: rung, seed: 3 }, () => {
        cat(tron(540, 660, 430), K.jade, { vien: null, bong: .7 });
        for (let i = 0; i < 7; i++) {                      // khói bay lên, lớn dần rồi tan
          const ph = (tau * .4 + i / 7) % 1;
          fade((1 - ph) * Math.min(1, ph * 5) * lua * .85, () => cat(tron(Xp + Math.sin(i * 2.3 + tau * 1.1) * 24 + ph * 110, lerp(640, 230, ph), 36 + ph * 64), i % 2 ? K.bar : '#9AA39A', { vien: null, bong: .3 }));
        }
        for (let i = 0; i < 12; i++) {                     // bụi tro
          const ph = (tau * .55 + i * .083) % 1;
          fade((1 - ph) * lua, () => cat(tron(Xp - 120 + (i * 53) % 250 + Math.sin(tau * 2 + i) * 16 + ph * 60, lerp(720, 280, ph), 4 + (i % 3) * 1.6), K.ink, { vien: null, bong: 0 }));
        }
        at(Xp, 1250, tw(tau, .02, .4, Easing.easeOutBack), 0, () => {
          thungPhuy(false);
          [[-44, -.2], [48, .16]].forEach(([dx, r], k) => {
            const u = tw(tau, .22 + k * .2, .6 + k * .2, Easing.easeInCubic);
            fade(tw(tau, .2 + k * .2, .3 + k * .2), () => at(dx, lerp(-880, -336, u), .5, r, () => biaHoSo(['HỒ SƠ'], false, true)));
          });
          for (const [dx, s, pha] of [[-72, .72, 0], [70, .84, 2.1], [0, 1.12, 4.2]]) at(dx, -352, s * lua, 0, () => ngonLua(tau, pha));
          thungPhuy(true);
        });
        const to = tw(tau, g, g + .36, Easing.easeOutBack);
        at(782, 610 + (1 - to) * 40, to, .04, () => {        // tờ giấy chỉ còn nét đứt
          const k = hcn(-172, -226, 344, 452, 10);
          c.save(); c.fillStyle = 'rgba(255,255,255,.6)'; c.fill(k);
          c.setLineDash([24, 17]); c.lineCap = 'round'; c.strokeStyle = K.ink; c.lineWidth = 4.5; c.stroke(k);
          c.strokeStyle = K.bar; c.lineWidth = 9;
          for (let i = 0; i < 5; i++) { c.beginPath(); c.moveTo(-124, -66 + i * 54); c.lineTo(124 - (i % 2) * 64, -66 + i * 54); c.stroke(); }
          c.restore();
          st.drawText(p.chu, 0, -138, { size: 50, weight: 800, family: F_VN, color: K.ink, align: 'center', maxWidth: 300, decorative: to < .6, role: 'label' });
          if (cheo > 0) {                                  // gạch chéo đỏ nằm dưới chữ để chữ vẫn đọc được
            const a = Math.min(1, cheo * 2), b = Math.max(0, cheo * 2 - 1);
            net([[-128, -84], [lerp(-128, 128, a), lerp(-84, 190, a)]], K.red, 24);
            if (b > 0) net([[128, -84], [lerp(128, -128, b), lerp(-84, 190, b)]], K.red, 24);
          }
        });
        scrapoo('lo', 850, 1096, 108, tw(tau, .12, .5, Easing.easeOutBack), tau, .05);
      });
    };
  };

  // Thùng hồ sơ trên xe đẩy được đậy, dán băng, đóng dấu; máy hủy đứng chờ. p: dau.
  MAU.niem_phong = (p, G, am) => {
    am(.12, 'paper_flip', .6); am(1.24, 'stamp', .9); am(2.2, 'whoosh', .5);
    return (tau, dai) => {
      const S = 1.12, lan = tw(tau, Math.min(2.15, dai - .6), dai, Easing.easeInOutCubic), X = lerp(372, 500, lan);
      nen(K.stone, K.san, 1250, 3);
      st.useCamera({ zoom: 1 + .025 * tau / dai }, () => {
        cat(tron(540, 690, 430), K.jade, { vien: null, bong: .7 });
        c.save(); c.translate(848 - 430 * .62, 1250 - 1250 * .62); c.scale(.62, .62);
        mayHuy(tau, 0, 0);
        c.restore();
        const vao = tw(tau, 0, .4, Easing.easeOutBack);
        at(X, 1250 - 82 * S, S * vao, 0, () => {
          xeDay((X - 372) / (30 * S));
          thungGiay(1 - tw(tau, .45, .9, Easing.easeInOutCubic), tw(tau, .9, 1.15), tw(tau, 1.2, 1.34, Easing.linear), p.dau);
        });
        scrapoo('quyet', 850, 452, 104, tw(tau, .15, .55, Easing.easeOutBack), tau, .04);
      });
    };
  };

  // Máy hủy cắt hồ sơ thành sợi, kính phóng to một sợi. p: nhan (có thể rỗng).
  MAU.may_huy = (p, G, am) => {
    am(.5, 'pop', .6); am(1.05, 'marker', .7);
    return (tau, dai) => {
      nen(K.jade, K.sanNgoc, 1250, 4);
      st.useCamera({ zoom: 1 + .022 * tau / dai }, () => {
        mayHuy(tau, 1, lerp(.3, 1, tau / dai), () => at(0, 0, .74, 0, () => biaHoSo(['HỒ SƠ'], false, true)));
        const lx = 840, ly = 792, lr = 150;
        for (const [mau, w] of [[K.ink, 9], [K.lime, 4.5]]) {     // vòng ôm một sợi vừa ra khỏi dao, nối sang kính
          c.save(); c.strokeStyle = mau; c.lineWidth = w; c.lineCap = 'round';
          c.stroke(tron(567, 716, 30));
          c.beginPath(); c.moveTo(597, 724); c.lineTo(692, 751); c.stroke();
          c.restore();
        }
        at(lx, ly, tw(tau, .45, .9, Easing.easeOutBack), 0, () => {
          cat(tron(0, 0, lr), K.paper, { w: 5 });
          c.save(); c.clip(tron(0, 0, lr - 4));
          at(-6, 6, 1, .12, () => {
            cat(hcn(-38, -210, 76, 420, 4), K.white, { w: 3, bong: .6 });
            c.fillStyle = K.bar;
            for (let y = -196; y < 200; y += 30) if (Math.abs(y + 6) > 44) c.fillRect(-26, y, 52, 12);
          });
          c.restore();
          at(-6, 6, 1, .12, () => {                          // thước đo ngang sợi giấy
            c.lineCap = 'round';
            c.strokeStyle = K.lime; c.lineWidth = 18; c.beginPath(); c.moveTo(-38, 0); c.lineTo(38, 0); c.stroke();
            c.strokeStyle = K.ink; c.lineWidth = 5;
            c.beginPath(); c.moveTo(-38, 0); c.lineTo(38, 0); c.moveTo(-38, -28); c.lineTo(-38, 28); c.moveTo(38, -28); c.lineTo(38, 28); c.stroke();
          });
        });
        if (p.nhan) at(lx, 1022, tw(tau, 1.0, 1.4, Easing.easeOutBack), -.03, () => nhanGiay(p.nhan, { size: 52, rong: 300 }));
        scrapoo('quyet', 850, 440, 104, tw(tau, .15, .55, Easing.easeOutBack), tau, .04);
      });
    };
  };

  // Một hay hai thẻ (hình, tên, dòng mô tả) hiện lần lượt theo lời đọc. p: the [{ten, mo, hinh ('khoa' | 'la' | 'tich')}] x1-2.
  MAU.chuan = (p, G, am) => {
    const n = Math.min(2, p.the.length), HINH = { khoa: hinhKhoa, la: hinhLa, tich: hinhTich };
    const DS = p.the.slice(0, n).map((o, k) => ({ ...o, y: n > 1 ? [440, 846][k] : 640, t: k ? Math.max(G(1) - .3, .9) : .22, xoay: k ? .02 : -.02 }));
    DS.forEach((o) => { am(o.t + .02, 'paper_flip', .7); am(o.t + .52, 'click', .8); });
    return (tau, dai) => {
      nen(K.green, K.toi, 1250, 7);
      st.useCamera({ zoom: 1 + .025 * tau / dai }, () => {
        for (let i = 0; i < 14; i++) {                     // sợi giấy rơi chậm phía sau thẻ
          const ph = (tau * .22 + i * .139) % 1;
          fade(.45, () => at(80 + (i * 73) % 930, lerp(120, 1250, ph), 1, Math.sin(tau * 1.3 + i) * .5 + i, () => soi(120, i + 3)));
        }
        for (const o of DS) {
          const vao = tw(tau, o.t, o.t + .42, Easing.easeOutBack);
          at(540, o.y + (1 - vao) * 50, vao, lerp(o.xoay * 6, o.xoay, vao), () => {
            cat(hcn(-430, -170, 860, 340, 28), K.paper, { w: 4 });
            cat(tron(-290, 0, 100), K.lime, { w: 4, bong: .4 });
            at(-290, 0, 1.1, 0, () => (HINH[o.hinh] || hinhTich)(tau, o.t + .5));
            st.drawText(o.ten, -160, -8, { size: 54, weight: 800, family: F_VN, color: K.ink, maxWidth: 560, decorative: vao < .5, role: 'title' });
            cat(hcn(-160, 22, 120, 9, 4.5), K.leaf, { vien: null, bong: 0 });
            if (o.mo) st.drawText(o.mo, -160, 96, { size: 46, weight: 600, family: F_VN, color: K.mid, maxWidth: 560, decorative: vao < .5, role: 'subtitle' });
          });
        }
        scrapoo('cuoi', 900, 1130, 96, tw(tau, .3, .7, Easing.easeOutBack), tau, .04);
      });
    };
  };

  // Biên bản ký xong bay vào hộp lưu hồ sơ. p: tieu_de, hop (chữ trên hộp).
  MAU.luu = (p, G, am) => {
    const g = Math.max(G(1), 2);
    am(.06, 'paper_flip', .7); [.62, .92, 1.22].forEach((t) => am(t, 'marker', .7)); am(1.58, 'stamp', .8);
    am(g - .1, 'pop', .6); am(g + .27, 'whoosh', .5); am(g + 1.2, 'sub_drop', .5); am(g + 1.34, 'click', .8);
    return (tau, dai) => {
      const vao = tw(tau, .04, .46, Easing.easeOutBack);
      const bay = tw(tau, g + .25, g + .9, Easing.easeInOutCubic), roi = tw(tau, g + .9, g + 1.24, Easing.easeInCubic);
      const BB = { tieuDe: p.tieu_de, dong: ['', '', ''], u: [0, 1, 2].map((k) => tw(tau, .6 + k * .3, .9 + k * .3)) };
      const kyDau = () => {
        fade(tw(tau, 1.35, 1.62), () => { for (const x of [-190, 6]) { chuKy(x, 250); c.fillStyle = K.bar; c.fillRect(x - 6, 264, 140, 5); } });
        at(160, 236, .56 * tw(tau, 1.55, 1.85, Easing.easeOutBack), 0, dauVang);
      };
      nen(K.jade, K.sanNgoc, 1250, 8);
      st.useCamera({ zoom: 1 + .025 * tau / dai }, () => {
        cat(tron(540, 690, 430), K.paper, { vien: null, bong: .7 });
        const hop = tw(tau, g - .12, g + .22, Easing.easeOutBack);
        at(806, 1250, hop, 0, () => hopLuu(false));
        const q = tron2({ x: 396, y: 706 + (1 - vao) * 70, r: -.025, s: vao }, { x: 806, y: 846, r: .04, s: .42 }, bay);
        at(q.x, q.y - Math.sin(bay * Math.PI) * 130 + roi * 256, q.s, q.r, () => { biaKep({ ...BB, an: vao < .6 || bay > 0 }); kyDau(); });
        at(806, 1250, hop, 0, () => hopLuu(true, p.hop, hop < .6));
        at(962, 1004, tw(tau, g + 1.3, g + 1.58, Easing.easeOutBack), 0, () => { cat(tron(0, 0, 46), K.lime, { w: 3.5, bong: .5 }); tich(0, 0, 1.25); });
        scrapoo('cuoi', 880, 470, 100, tw(tau, .2, .6, Easing.easeOutBack), tau, .04);
      });
    };
  };

  // Thẻ kết: logo, tên, dịch vụ, cụm nhấn. p: dich_vu, nhan_manh.
  MAU.ket = (p, G, am) => { am(.35, 'chime', .8); return canhKet(p.dich_vu, p.nhan_manh); };

  // ---------- lắp ----------
  const ds = L.KB.canh, ket = ds.length - 1, xen = { [ket]: 'soi' };
  if (ds.length >= 7) xen[3] = 'day';
  if (ds.length >= 8) xen[5] = 'soi';
  const canh = ds.map((p, i) => {
    const dai = daiCanh(i);
    const am = (dt, sfx, gain) => { if (dt >= 0 && dt < dai - .05) EV.push({ t: +(CUT[i] + dt).toFixed(3), sfx, gain }); };
    if (xen[i]) am(0, 'shutter', .8);
    const lam = MAU[p.mau];
    if (!lam) throw new Error('mẫu cảnh lạ: ' + p.mau);
    return lam(p, (k) => moc(i, k), am);
  });
  EV.sort((a, b) => a.t - b.t);
  return { canh, xen };
}

