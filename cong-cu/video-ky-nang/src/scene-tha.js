const { seg, lerp } = kit;
// Chương 3: thả kỹ năng ở thẻ Thêm (màn thật). Thư mục bay vào ô thả; hai nút chọn; thanh tiến độ; dòng tổng kết quả.
const THA_LOI = [[0.3, 'Ở thẻ Thêm, kéo thư mục kỹ năng thả vào ô này.'], [5.0, 'Hoặc bấm Chọn thư mục. Có tệp .zip thì bấm Chọn tệp .zip.'],
  [10.0, 'Thả một thư mục chứa nhiều kỹ năng, tới 1.000 cái. Không cần nén zip.'], [14.6, 'Bàn Việc rà từng kỹ năng trên máy bạn. Rà xong là dùng được ngay.'],
  [19.6, 'Thanh thứ hai đếm số công ty đã nhận. Dưới đó là các nhóm kết quả.']];
kit.scene('tha', {
  init(kit) {
    const J = kit.json('khung.json');
    const k = W.khung(kit, { so: 3, tong: 7, ten: 'Cách thả kỹ năng', loi: THA_LOI,
      trong: W.tam(kit, 'them') + W.tam(kit, 'tien', 'tha-tien') + W.tam(kit, 'ket', 'tha-ket') + '<div class="soi"></div>',
      ngoai: W.tep('ky-nang-cua-mai', 'bay tha-f') + '<p class="nhan tha-n" style="left:1180px;top:120px">Một thư mục, nhiều kỹ năng</p>' });
    const q = (s) => k.cua.querySelector(s), g = (r) => [r[0] + r[2] / 2, r[1] + r[3] / 2];
    Object.assign(this, { k, J, g, tien: q('.tha-tien'), ket: q('.tha-ket'), soi: q('.soi'), f: q('.tha-f'), n: q('.tha-n'),
      cam: W.cam(kit, k.may, [[0, 940, 690, 1.12], [18.8, 940, 690, 1.12], [19.8, 940, 600, 1.12], [26, 940, 600, 1.12]]), tro: W.tro(kit, k.cua) });
  },
  render(t) {
    const J = this.J, g = this.g, c = this.cam(t);
    this.k.phu(t);
    this.tien.style.opacity = seg(t, 14.2, 14.6);
    this.ket.style.opacity = seg(t, 19.2, 19.6);
    W.soi(kit, this.soi, t, [[0.6, 4.7, J.them.tha], [5.3, 8.0, J.them.muc], [8.0, 9.8, J.them.zip], [14.8, 19.0, J.tien.lo], [19.8, 25.6, J.ket.tong]]);
    // con trỏ mang thư mục vào ô thả, thả, rồi tới hai nút chọn
    const p = this.tro(t, c, [[1.0, 1700, 640], [2.8, ...g(J.them.tha)], [3.8, ...g(J.them.tha)], [5.6, ...g(J.them.muc)], [7.2, ...g(J.them.muc)], [8.2, ...g(J.them.zip)], [9.6, ...g(J.them.zip)]], [6.4]);
    const tha = seg(t, 3.5, 3.8);
    this.f.style.opacity = seg(t, 0.8, 1.1) * (1 - tha);
    this.f.style.transform = 'translate(' + (p.x - 34).toFixed(1) + 'px,' + (p.y - 26).toFixed(1) + 'px) scale(' + lerp(1, 0.9, tha).toFixed(3) + ')';
    W.hien(kit, this.n, t, 10.2, 14.2);
  },
});
