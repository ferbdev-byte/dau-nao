const { seg, lerp, eo, eio } = kit;
// Chương 2, phần chính: ba thư mục và nghĩa của từng cái. Đi chậm, mỗi lần chỉ một thư mục sáng.
const NGAN_LOI = [[0.4, 'Trong Drive của bạn có ba thư mục.'], [4.2, '1_DangLam: file bạn đang soạn.'], [8.0, 'Mọi file mới đều bỏ vào đây.'],
  [12.0, '2_ChoDuyet: file đã gửi sếp, đang chờ sếp xem.'], [16.6, 'Bấm Gửi sếp duyệt là file tự sang đây. Bạn không cần kéo tay.'],
  [22.0, '3_DaXong: file đã làm xong. Bạn tự kéo sang đây để cất.'], [27.4, 'Đã xong chưa phải là đã duyệt.'], [30.6, 'Không biết bỏ đâu thì bỏ vào 1_DangLam.']];
// lúc nào thư mục nào sáng: [từ, tới, thư mục]
const NGAN_SANG = [[4.2, 12.0, 0], [12.0, 22.0, 1], [22.0, 30.6, 2], [30.6, 99, 0]];
kit.scene('ngan', {
  init(kit) {
    kit.css('.ngan-ta{position:absolute;top:404px;width:540px;margin:0;padding-left:34px;box-sizing:border-box;font-size:34px;color:var(--mo)}' +
      '.ngan-f{left:0;top:0;opacity:0;box-shadow:0 12px 34px rgba(0,0,0,.45)}' +
      '.ngan-chu{position:absolute;margin:0;padding:12px 24px;border-radius:14px;border:2px solid var(--n3);background:var(--the2);font-size:34px;font-weight:700;opacity:0}');
    const x = [60, 630, 1200];
    const k = W.khung(kit, { so: 2, ten: 'Ba thư mục', loi: NGAN_LOI, ngoai:
      W.ngan(0, 'ngan-o', 'left:60px;top:90px') + W.ngan(1, 'ngan-o', 'left:630px;top:90px') + W.ngan(2, 'ngan-o', 'left:1200px;top:90px') +
      '<p class="ngan-ta" style="left:60px">File bạn đang soạn</p><p class="ngan-ta" style="left:630px">Đã gửi sếp, đang chờ</p><p class="ngan-ta" style="left:1200px">Đã làm xong, cất ở đây</p>' +
      W.tep('Phieu can 0457.pdf', 'ngan-f ngan-a') + W.tep('Hop dong mau.docx', 'ngan-f ngan-b') + W.tep('File mới bất kỳ', 'ngan-f ngan-c') +
      '<p class="nhan ngan-p1" style="left:80px;top:600px">File mới vào đây</p><p class="nhan ngan-p2" style="left:80px;top:600px">Bấm Gửi sếp duyệt</p>' +
      '<p class="ngan-chu" style="left:1220px;top:600px">Chưa phải là đã duyệt</p>' });
    const q = (s) => k.cua.querySelector(s), qa = (s) => Array.from(k.cua.querySelectorAll(s));
    Object.assign(this, { k, x, o: qa('.ngan-o'), ta: qa('.ngan-ta'), a: q('.ngan-a'), b: q('.ngan-b'), c: q('.ngan-c'), p1: q('.ngan-p1'), p2: q('.ngan-p2'), chu: q('.ngan-chu'), tro: W.tro(kit, k.cua) });
  },
  render(t) {
    this.k.phu(t);
    const co = seg(t, 4.2, 4.6);
    this.o.forEach((o, i) => {
      let s = 0;
      for (const w of NGAN_SANG) if (w[2] === i) s += seg(t, w[0], w[0] + 0.4) - seg(t, w[1], w[1] + 0.4);
      const vao = eo(seg(t, 0.5 + i * 0.5, 1.1 + i * 0.5)), mo = lerp(1, lerp(0.32, 1, s), co);
      o.style.opacity = vao * mo; this.ta[i].style.opacity = vao * mo;
      o.style.transform = 'translateY(' + ((1 - vao) * 30).toFixed(1) + 'px) scale(' + (1 + 0.03 * s * co).toFixed(4) + ')';
      o.style.borderColor = 'color-mix(in srgb, var(--m) ' + Math.round(s * co * 100) + '%, var(--vien))';
    });
    // file A: file mới vào 1_DangLam, rồi tự sang 2_ChoDuyet khi bấm Gửi sếp duyệt
    const aVao = eo(seg(t, 8.3, 9.1)), aSang = eio(seg(t, 18.0, 19.8));
    this.a.style.opacity = aVao * lerp(1, 0.32, seg(t, 22.0, 22.4));
    this.a.style.transform = 'translate(' + lerp(80, 650, aSang).toFixed(1) + 'px,' + (490 + (1 - aVao) * 90).toFixed(1) + 'px)';
    W.hien(kit, this.p1, t, 9.0, 12.0);
    W.hien(kit, this.p2, t, 16.9, 20.6);
    // file B: bạn tự kéo từ 1_DangLam sang 3_DaXong
    const bKeo = eio(seg(t, 24.4, 26.2));
    this.b.style.opacity = eo(seg(t, 22.4, 22.9)) * lerp(1, 0.32, seg(t, 30.6, 31.0));
    this.b.style.transform = 'translate(' + lerp(80, 1220, bKeo).toFixed(1) + 'px,490px) scale(' + (1 + 0.04 * (seg(t, 24.0, 24.2) - seg(t, 26.2, 26.4))).toFixed(4) + ')';
    this.tro(t, { cx: 900, cy: 385, z: 1 }, [[23.1, 760, 700], [23.9, 150, 540], [24.4, 150, 540], [26.2, 1290, 540], [26.8, 1290, 540]], [24.0]);
    this.chu.style.opacity = eo(seg(t, 27.5, 27.9)) * lerp(1, 0.32, seg(t, 30.6, 31.0));
    // câu chốt: file mới bất kỳ cũng vào 1_DangLam
    const cVao = eo(seg(t, 31.3, 32.1));
    this.c.style.opacity = cVao; this.c.style.borderColor = 'var(--main)';
    this.c.style.transform = 'translate(80px,' + (490 + (1 - cVao) * 90).toFixed(1) + 'px)';
  },
});
