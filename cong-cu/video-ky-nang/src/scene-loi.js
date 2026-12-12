const { seg } = kit;
// Chương 6: lỗi hay gặp, trên kết quả thật của một lần thả (bàn Mai): Bị chặn (lời dặn xoá file), Trùng bỏ qua (giống 94% kỹ năng công ty đã có),
// thư mục không có tệp SKILL.md bị bỏ qua.
const LOI_LOI = [[0.3, 'Nhóm Lỗi và nhóm Bị chặn có mục thì tự mở.'], [4.4, 'Bị chặn: kỹ năng có lời dặn có thể gây hại, ví dụ xoá file.'],
  [9.4, 'Không cần thì bấm Xoá kỹ năng này. Vẫn cần thì bấm Nhờ người duyệt xem.'], [14.2, 'Trùng bỏ qua: công ty đã có kỹ năng giống từ 85% trở lên. Đây không phải lỗi.'],
  [19.2, 'Thư mục không có tệp SKILL.md thì Bàn Việc bỏ qua.']];
kit.scene('loi', {
  init(kit) {
    const J = kit.json('khung.json').loi;
    const k = W.khung(kit, { so: 6, tong: 7, ten: 'Lỗi hay gặp', loi: LOI_LOI, trong: W.tam(kit, 'loi') + '<div class="soi"></div>' });
    const g = (r) => [r[0] + r[2] / 2, r[1] + r[3] / 2], hang = (r) => [r[0], r[1], 1494, 120];      // tên nhóm và dòng ngay dưới
    Object.assign(this, { k, J, g, hang, soi: k.cua.querySelector('.soi'),
      cam: W.cam(kit, k.may, [[0, 940, 560, 1.0], [4.0, 940, 560, 1.0], [4.8, 940, 520, 1.15], [13.8, 940, 520, 1.15], [14.6, 940, 700, 1.15], [24, 940, 700, 1.15]]) });
  },
  render(t) {
    const J = this.J;
    this.cam(t);
    this.k.phu(t);
    W.soi(kit, this.soi, t, [[0.6, 3.9, J.chan], [4.8, 13.6, this.hang(J.chan)], [14.6, 18.9, this.hang(J.trung)], [19.4, 23.7, this.hang(J.bo)]]);
  },
});
