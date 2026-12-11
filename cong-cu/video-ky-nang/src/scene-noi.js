const { seg } = kit;
// Chương 4: kỹ năng đi đâu. Nhân viên (Mai): bật ngay, tự lên công ty chờ sếp duyệt. Sếp (An): hộp hỏi Chỉ máy tôi hay Đưa vào kho công ty;
// muốn đưa lên sau thì đánh dấu rồi bấm Đưa các mục đã chọn vào kho.
const NOI_LOI = [[0.3, 'Bạn là nhân viên: kỹ năng thả vào là bật ngay cho bạn.'], [4.2, 'Bàn Việc tự gửi nó lên công ty. Sếp duyệt rồi mới vào kho.'],
  [8.6, 'Máy của sếp thì hỏi một lần: Chỉ máy tôi hay Đưa vào kho công ty.'], [13.6, 'Chỉ máy tôi: kỹ năng chỉ ở máy sếp, không gửi lên công ty.'],
  [18.4, 'Muốn đưa lên sau: đánh dấu rồi bấm Đưa các mục đã chọn vào kho.']];
kit.scene('noi', {
  init(kit) {
    const J = kit.json('khung.json');
    const k = W.khung(kit, { so: 4, tong: 7, ten: 'Chỉ máy tôi hay Đưa vào kho', loi: NOI_LOI,
      trong: W.tam(kit, 'toi') + W.tam(kit, 'ket', 'noi-ket') + W.tam(kit, 'hoi', 'noi-hoi') + W.tam(kit, 'sep-toi', 'noi-sep') + '<div class="soi"></div>',
      ngoai: '<p class="nhan noi-mai" style="left:1290px;top:40px">Máy của Mai, nhân viên</p><p class="nhan noi-an" style="left:1320px;top:40px">Máy của An, sếp</p>' });
    const q = (s) => k.cua.querySelector(s), g = (r) => [r[0] + r[2] / 2, r[1] + r[3] / 2];
    Object.assign(this, { k, J, g, ket: q('.noi-ket'), hoi: q('.noi-hoi'), sep: q('.noi-sep'), soi: q('.soi'), mai: q('.noi-mai'), an: q('.noi-an'),
      cam: W.cam(kit, k.may, [[0, 960, 470, 0.9375], [3.9, 960, 470, 0.9375], [4.4, 940, 600, 1.12], [8.2, 940, 600, 1.12], [8.8, 949, 540, 1.15], [17.9, 949, 540, 1.15],
        [18.6, 760, 690, 1.0], [24, 760, 690, 1.0]]), tro: W.tro(kit, k.cua) });
  },
  render(t) {
    const J = this.J, g = this.g, c = this.cam(t);
    this.k.phu(t);
    this.ket.style.opacity = seg(t, 4.0, 4.4);
    this.hoi.style.opacity = seg(t, 8.4, 8.8);
    this.sep.style.opacity = seg(t, 18.2, 18.6);
    W.hien(kit, this.mai, t, 0.6, 8.4); W.hien(kit, this.an, t, 8.9, 23.8);
    W.soi(kit, this.soi, t, [[4.8, 8.2, J.ket.len], [9.0, 13.3, J.hoi.hop], [13.8, 17.8, J.hoi.rieng], [18.8, 20.6, [J['sep-toi'].o1[0], J['sep-toi'].o1[1], 30, J['sep-toi'].o2[1] + 30 - J['sep-toi'].o1[1]]],
      [20.8, 23.8, J['sep-toi'].dua]]);
    this.tro(t, c, [[13.6, 1400, 760], [14.6, ...g(J.hoi.rieng)], [16.4, ...g(J.hoi.rieng)], [19.0, ...g(J['sep-toi'].o2)], [20.6, ...g(J['sep-toi'].dua)], [22.6, ...g(J['sep-toi'].dua)]], [15.4, 21.6]);
  },
});
