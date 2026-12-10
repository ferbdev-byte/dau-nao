const { seg, eo } = kit;
// Chương 5: lỗi hay gặp. Thẻ "Còn đúng 1 bước" khi Bàn Việc chưa thấy thư mục Drive, và chuyện rớt mạng.
const LOI_LOI = [[0.3, 'Thấy thẻ Còn đúng 1 bước? Bấm nút ngay trên thẻ.'], [4.8, 'Trang Drive mở ra. Làm theo ba hình trên thẻ, Bàn Việc tự thấy thư mục.'], [10.2, 'Rớt mạng thì file không mất. Có mạng lại, Drive tự đưa lên.']];
kit.scene('loi', {
  init(kit) {
    kit.css('.loi-m{left:450px;top:150px;width:900px;height:430px;box-shadow:0 0 0 3000px color-mix(in srgb, var(--ground) 90%, transparent)}' +
      '.loi-m p{position:absolute;left:40px;top:290px;margin:0;font-size:42px;font-weight:700;opacity:0}.loi-m .loi-co{color:var(--accent)}');
    const K = kit.json('khung.json');
    const k = W.khung(kit, { so: 5, ten: 'Lỗi hay gặp', loi: LOI_LOI, trong: W.tam(kit, 'chua') + '<div class="soi"></div>',
      ngoai: '<div class="o-ve loi-m"><h3>Khi rớt mạng</h3>' + W.tep('Bao gia thang 12.xlsx', 'loi-f', 'left:40px;top:120px') + '<p class="loi-mat">Mất mạng: file nằm chờ, không mất</p><p class="loi-co">✓ Có mạng lại: Drive tự đưa lên</p></div>' });
    const q = (s) => k.cua.querySelector(s);
    Object.assign(this, { k, K, soi: q('.soi'), m: q('.loi-m'), mat: q('.loi-mat'), co: q('.loi-co'), tro: W.tro(kit, k.cua),
      cam: W.cam(kit, k.may, [[0, 948, 400, 1.2], [4.5, 948, 400, 1.2], [5.6, 948, 560, 1.3], [15, 948, 560, 1.3]]) });
  },
  render(t) {
    const K = this.K, c = this.cam(t);
    this.k.phu(t);
    W.soi(kit, this.soi, t, [[1.2, 4.5, K.chua.nut], [5.8, 9.9, [484, 410, 932, 296]]]);
    this.tro(t, c, [[1.8, 1100, 700], [2.8, 840, 374], [3.9, 840, 374]], [3.3]);
    const m = W.hien(kit, this.m, t, 10.0);
    this.m.style.transform = 'translateY(' + ((1 - m) * 24).toFixed(1) + 'px)';
    this.mat.style.opacity = eo(seg(t, 10.6, 11.0)) - seg(t, 12.5, 12.8);
    this.co.style.opacity = eo(seg(t, 12.8, 13.2));
  },
});
