const { seg } = kit;
// Chương 5: thẻ Kho kỹ năng công ty (màn thật của Mai). Ba nhóm gập; mở Hợp với việc của bạn; bấm Kéo về; kỹ năng về thẻ Công ty, nhóm Kéo từ thư viện.
const KHO_LOI = [[0.3, 'Thẻ Kho kỹ năng công ty: kỹ năng dùng chung của công ty.'], [4.8, 'Kho bày tất cả. Nhóm đóng sẵn, bấm tên nhóm để mở.'],
  [9.6, 'Hợp với việc của bạn: công ty chọn theo việc bạn làm, có ghi lý do.'], [14.6, 'Cần cái nào thì bấm Kéo về. Trợ lý dùng từ việc kế tiếp.'],
  [20.2, 'Kỹ năng đã kéo về nằm ở thẻ Công ty, nhóm Kéo từ thư viện.']];
kit.scene('kho', {
  init(kit) {
    const J = kit.json('khung.json');
    const k = W.khung(kit, { so: 5, tong: 7, ten: 'Kho kỹ năng công ty', loi: KHO_LOI,
      trong: W.tam(kit, 'kho') + W.tam(kit, 'kho-goi', 'kho-goi') + W.tam(kit, 'cong-ty', 'kho-ct') + '<div class="soi"></div>' });
    const q = (s) => k.cua.querySelector(s), g = (r) => [r[0] + r[2] / 2, r[1] + r[3] / 2];
    Object.assign(this, { k, J, g, goi: q('.kho-goi'), ct: q('.kho-ct'), soi: q('.soi'),
      cam: W.cam(kit, k.may, [[0, 940, 600, 1.12], [8.8, 940, 600, 1.12], [9.6, 940, 560, 1.2], [19.6, 940, 560, 1.2], [20.4, 940, 640, 1.12], [26, 940, 640, 1.12]]),
      tro: W.tro(kit, k.cua) });
  },
  render(t) {
    const J = this.J, K = J.kho, G = J['kho-goi'], C = J['cong-ty'], g = this.g, c = this.cam(t);
    this.k.phu(t);
    this.goi.style.opacity = seg(t, 9.0, 9.4);
    this.ct.style.opacity = seg(t, 19.8, 20.2);
    W.soi(kit, this.soi, t, [[0.6, 4.5, K.kho], [5.0, 8.8, [K.goi[0], K.goi[1], 560, K.sep[1] + K.sep[3] - K.goi[1]]], [9.8, 14.3, G.dong], [14.8, 19.6, G.keo],
      [20.4, 25.7, [C.tv[0], C.tv[1], 1494, 150]]]);
    this.tro(t, c, [[5.6, 1300, 900], [7.0, ...g(K.goi)], [8.6, ...g(K.goi)], [9.4, ...g(G.goi)], [14.0, ...g(G.goi)], [15.0, ...g(G.keo)], [17.6, ...g(G.keo)]], [7.8, 16.4]);
  },
});
