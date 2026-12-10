const { seg } = kit;
// Chương riêng cho người duyệt (từ giây 120): khung "Sau khi bỏ file" và ba lựa chọn. Bàn Việc chỉ phát đoạn này cho vai duyệt.
const SEP_LOI = [[0.3, 'Riêng người duyệt: thẻ Bỏ file có khung Sau khi bỏ file.'], [4.8, 'Chọn trước, rồi mới bỏ file.'], [8.0, 'Chỉ mình tôi: chỉ bạn thấy file. Dòng này được chọn sẵn.'],
  [12.4, 'Đã duyệt, đưa vào kho công ty: ai được xem loại giấy tờ này đều tìm thấy.'], [17.8, 'Gửi cho người khác: đánh dấu người nhận. Họ thấy file ở Việc của tôi.']];
kit.scene('sep', {
  init(kit) {
    const K = kit.json('khung.json');
    const k = W.khung(kit, { so: 6, ten: 'Dành cho người duyệt', loi: SEP_LOI, trong: W.tam(kit, 'sep') + W.tam(kit, 'sep-gui', 'sep-g') + '<div class="soi"></div>',
      ngoai: '<p class="nhan sep-p1" style="left:830px;top:420px">1. Chọn ở đây trước</p><p class="nhan sep-p2" style="left:700px;top:37px">2. Rồi mới bấm Chọn file</p>' });
    const q = (s) => k.cua.querySelector(s), cy = K.sep.sd[1] + 87;      // khung Sau khi bỏ file luôn đứng cùng một chỗ trong hình
    Object.assign(this, { k, K, g: q('.sep-g'), soi: q('.soi'), p1: q('.sep-p1'), p2: q('.sep-p2'),
      cam: W.cam(kit, k.may, [[0, 643, cy, 1.4], [17.4, 643, cy, 1.4], [18.4, 643, cy + 80, 1.4]]) });
  },
  render(t) {
    const K = this.K.sep, ban = this.K['sep-gui'].ban;
    this.cam(t);
    this.k.phu(t);
    this.g.style.opacity = seg(t, 17.6, 18.1);
    W.soi(kit, this.soi, t, [[1.0, 4.9, K.sd], [5.2, 7.8, [K.chon[0], K.chon[1], K.sd[2], K.sd[1] + K.sd[3] - K.chon[1]]], [8.2, 12.1, K.toi], [12.6, 17.4, K.kho], [18.5, 23.6, [K.gui[0], K.gui[1], K.gui[2], ban[1] + ban[3] - K.gui[1]]]]);
    W.hien(kit, this.p1, t, 5.4, 7.9); W.hien(kit, this.p2, t, 6.2, 7.9);
  },
});
