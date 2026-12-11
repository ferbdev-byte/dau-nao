const { seg } = kit;
// Chương 2: năm thẻ trên màn Kỹ năng thật (bàn mẫu Mai). Dòng tóm tắt, rồi từng thẻ sáng lên; cuối cùng bấm Thêm.
const THE_LOI = [[0.3, 'Mở màn Kỹ năng: bấm Thêm ở góc trên, rồi bấm Kỹ năng của trợ lý.'], [4.6, 'Đầu màn ghi trợ lý đang dùng bao nhiêu kỹ năng. Dưới đó là năm thẻ.'],
  [9.2, 'Của tôi: kỹ năng bạn tự thêm. Kho kỹ năng công ty: kỹ năng dùng chung.'], [14.6, 'Công ty: quy tắc và kỹ năng của công ty. Theo việc: chọn theo việc bạn làm.'],
  [20.2, 'Thêm: thêm kỹ năng của riêng bạn.']];
kit.scene('the', {
  init(kit) {
    const K = kit.json('khung.json').man;
    const k = W.khung(kit, { so: 2, tong: 7, ten: 'Năm thẻ trên màn Kỹ năng', loi: THE_LOI, trong: W.tam(kit, 'man') + '<div class="soi"></div>' });
    const g = (r) => [r[0] + r[2] / 2, r[1] + r[3] / 2];
    Object.assign(this, { k, K, soi: k.cua.querySelector('.soi'), g,
      cam: W.cam(kit, k.may, [[0, 960, 470, 0.9375], [4.2, 960, 470, 0.9375], [5.2, 760, 330, 1.35], [24, 760, 330, 1.35]]), tro: W.tro(kit, k.cua) });
  },
  render(t) {
    const K = this.K, g = this.g, c = this.cam(t);
    this.k.phu(t);
    W.soi(kit, this.soi, t, [[4.8, 8.9, K.duong], [9.3, 11.8, K.toi], [11.8, 14.4, K.kho], [14.7, 17.4, K.ct], [17.4, 20.0, K.vai], [20.3, 23.7, K.them]]);
    this.tro(t, c, [[9.0, ...g(K.toi)], [11.8, ...g(K.kho)], [14.7, ...g(K.ct)], [17.4, ...g(K.vai)], [20.4, ...g(K.them)], [22.8, ...g(K.them)]], [22.0]);
  },
});
