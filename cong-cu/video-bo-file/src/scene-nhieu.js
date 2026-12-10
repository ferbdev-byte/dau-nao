const { seg, lerp, eo, eio } = kit;
// Chương 3b: nhiều file một lúc. Bấm Mở Drive của tôi, rồi kéo cả loạt vào 1_DangLam trên trang Drive (hình vẽ minh hoạ, không phải tài khoản thật).
const NHIEU_LOI = [[0.3, 'Nhiều file một lúc: bấm Mở Drive của tôi.'], [4.4, 'Trình duyệt mở Drive. Kéo cả loạt file vào 1_DangLam.'], [9.2, 'File lớn hơn 300 MB cũng bỏ theo cách này.']];
const NHIEU_TEP = ['Phieu can 0457.pdf', 'Phieu can 0458.pdf', 'Phieu can 0459.pdf'];
kit.scene('nhieu', {
  init(kit) {
    kit.css('.nhieu-dr{left:100px;top:36px;width:1600px;height:700px}.nhieu-thanh{height:76px;display:flex;align-items:center;gap:14px;padding:0 34px;border-bottom:2px solid var(--vien);font-size:36px;font-weight:600}' +
      '.nhieu-thanh i{width:18px;height:18px;border-radius:50%;background:var(--vien)}.nhieu-thanh span{margin-left:18px}' +
      '.nhieu-dem{left:160px;top:270px}');
    const K = kit.json('khung.json');
    const k = W.khung(kit, { so: 3, ten: 'Cách bỏ file', loi: NHIEU_LOI, trong: W.tam(kit, 'chinh') + '<div class="soi"></div>',
      ngoai: '<div class="o-ve nhieu-dr"><div class="nhieu-thanh"><i></i><i></i><i></i><span>Drive › Mai</span></div>' +
        W.ngan(0, 'nho nhieu-n0', 'left:60px;top:124px') + W.ngan(1, 'nho nhieu-n', 'left:560px;top:124px') + W.ngan(2, 'nho nhieu-n', 'left:1060px;top:124px') + '</div>' +
        '<p class="nhan nhieu-dem nhieu-d3">Đã có 3 file</p><p class="nhan nhieu-dem nhieu-d4">Đã có 4 file</p>' +
        NHIEU_TEP.map((n) => W.tep(n, 'bay nhieu-f')).join('') + W.tep('Video kho bai.mp4 · 1,2 GB', 'bay nhieu-to') });
    const q = (s) => k.cua.querySelector(s), qa = (s) => Array.from(k.cua.querySelectorAll(s));
    Object.assign(this, { k, K, soi: q('.soi'), dr: q('.nhieu-dr'), n0: q('.nhieu-n0'), n: qa('.nhieu-n'), f: qa('.nhieu-f'), to: q('.nhieu-to'), d3: q('.nhieu-d3'), d4: q('.nhieu-d4'),
      cam: W.cam(kit, k.may, [[0, 960, 410, 0.9375], [1.2, 620, K.chinh.the[1] + K.chinh.the[3] / 2, 1.45]]), tro1: W.tro(kit, k.cua), tro2: W.tro(kit, k.cua) });
  },
  render(t) {
    const c = this.cam(t), mo = this.K.chinh.mo, I = { cx: 900, cy: 385, z: 1 };
    this.k.phu(t);
    W.soi(kit, this.soi, t, [[1.2, 3.7, this.K.chinh.mo]]);
    this.tro1(t, c, [[1.4, 760, 760], [2.3, mo[0] + 157, mo[1] + 49], [3.0, mo[0] + 157, mo[1] + 49]], [2.6]);
    const dr = W.hien(kit, this.dr, t, 3.5);
    this.dr.style.transform = 'translateY(' + ((1 - dr) * 30).toFixed(1) + 'px)';
    this.k.may.style.opacity = 1 - 0.88 * seg(t, 3.5, 3.9);      // trang chính lui mờ sau cửa sổ Drive: chữ ló ra ở mép không còn gây rối
    // 1_DangLam sáng lên khi file được kéo tới
    const toi = (seg(t, 6.6, 7.4) - seg(t, 8.2, 8.8)) + (seg(t, 10.8, 11.6) - seg(t, 12.2, 12.8));
    this.n0.style.borderColor = 'color-mix(in srgb, var(--m) ' + Math.round(toi * 100) + '%, var(--vien))';
    this.n.forEach((e) => { e.style.opacity = lerp(1, 0.45, seg(t, 5.2, 5.8)); });
    // con trỏ kéo ba file, rồi một file lớn, vào 1_DangLam
    const p = this.tro2(t, I, [[5.2, 1560, 720], [5.9, 1160, 420], [6.1, 1160, 420], [7.8, 470, 236], [8.6, 470, 236], [9.7, 1060, 510], [10.3, 1060, 510], [11.9, 470, 236], [12.4, 470, 236]], [6.0, 10.2]);
    const vao = seg(t, 7.6, 8.0), xep = 1 - eio(seg(t, 6.1, 7.8));
    this.f.forEach((e, i) => {
      e.style.opacity = seg(t, 4.6 + i * 0.12, 5.0 + i * 0.12) * (1 - vao);
      e.style.transform = 'translate(' + (p.x - 60 + (t < 6.1 ? 1160 - p.x : 0)).toFixed(1) + 'px,' + (p.y - 40 + (t < 6.1 ? 420 - p.y : 0) + i * lerp(16, 92, xep)).toFixed(1) + 'px) scale(' + lerp(1, 0.9, vao).toFixed(3) + ')';
    });
    const vao2 = seg(t, 11.7, 12.1), cam2 = t < 10.3;
    this.to.style.opacity = seg(t, 9.3, 9.7) * (1 - vao2);
    this.to.style.transform = 'translate(' + ((cam2 ? 1060 : p.x) - 60).toFixed(1) + 'px,' + ((cam2 ? 510 : p.y) - 40).toFixed(1) + 'px) scale(' + lerp(1, 0.9, vao2).toFixed(3) + ')';
    this.d3.style.opacity = eo(seg(t, 7.9, 8.3)) - seg(t, 11.9, 12.2);
    this.d4.style.opacity = eo(seg(t, 11.9, 12.2));
  },
});
