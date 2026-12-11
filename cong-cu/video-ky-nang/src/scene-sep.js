const { seg } = kit;
// Chương 7, chỉ cho sếp (Bàn Việc chỉ phát đoạn này cho bàn người duyệt): Chờ bạn duyệt; nhóm Hệ thống soạn với Giữ, Sửa, Bỏ; Gỡ khỏi kho.
const SEP_LOI = [[0.3, 'Riêng sếp: thẻ Của tôi có phần Chờ bạn duyệt.'], [4.2, 'Đọc kỹ năng, chọn Phát cho, rồi bấm Duyệt. Không hợp thì bấm Không duyệt.'],
  [10.0, 'Nhóm Hệ thống soạn: kỹ năng công ty soạn sẵn, chờ sếp xem.'], [14.6, 'Bấm Giữ để mọi bàn thấy. Bấm Sửa để sửa lời dặn. Không dùng thì bấm Bỏ.'],
  [20.4, 'Gỡ khỏi kho: bàn khác thôi thấy kỹ năng đó.'], [25.2, 'Máy nào đã kéo về thì vẫn giữ.']];
kit.scene('sep', {
  init(kit) {
    const J = kit.json('khung.json');
    const k = W.khung(kit, { so: 7, tong: 7, ten: 'Dành cho người duyệt', loi: SEP_LOI,
      trong: W.tam(kit, 'duyet') + W.tam(kit, 'sep-ht', 'sep-ht') + W.tam(kit, 'sep-go', 'sep-go') + W.tam(kit, 'sep-go-hoi', 'sep-hoi') + '<div class="soi"></div>' });
    const q = (s) => k.cua.querySelector(s), g = (r) => [r[0] + r[2] / 2, r[1] + r[3] / 2];
    Object.assign(this, { k, J, g, ht: q('.sep-ht'), go: q('.sep-go'), hoi: q('.sep-hoi'), soi: q('.soi'),
      cam: W.cam(kit, k.may, [[0, 940, 400, 1.1], [9.4, 940, 400, 1.1], [10.2, 940, 450, 1.1], [19.6, 940, 450, 1.1], [20.4, 940, 560, 1.1], [30, 940, 560, 1.1]]),
      tro: W.tro(kit, k.cua) });
  },
  render(t) {
    const J = this.J, D = J.duyet, H = J['sep-ht'], G = J['sep-go'], Q = J['sep-go-hoi'], g = this.g, c = this.cam(t);
    this.k.phu(t);
    this.ht.style.opacity = seg(t, 9.6, 10.0);
    this.go.style.opacity = seg(t, 19.8, 20.2);
    this.hoi.style.opacity = seg(t, 23.6, 23.9);
    W.soi(kit, this.soi, t, [[0.6, 4.0, [D.the[0], D.the[1], D.the[2], 420]], [4.4, 9.4, [D.duyet[0] - 200, D.duyet[1] - 6, D.khong[0] + D.khong[2] - D.duyet[0] + 200, 84]],
      [10.2, 14.3, H.nhom], [14.8, 19.6, [H.giu[0], H.giu[1], H.bo[0] + H.bo[2] - H.giu[0], 72]], [20.6, 23.4, G.go], [24.2, 29.6, Q.co]]);
    this.tro(t, c, [[5.0, 1300, 760], [6.2, ...g(D.duyet)], [8.4, ...g(D.duyet)], [15.2, ...g(H.giu)], [16.4, ...g(H.sua)], [17.6, ...g(H.bo)], [19.0, ...g(H.bo)],
      [21.0, ...g(G.go)], [23.6, ...g(G.go)], [25.4, ...g(Q.co)], [28.0, ...g(Q.co)]], [7.2, 22.8, 26.6]);
  },
});
