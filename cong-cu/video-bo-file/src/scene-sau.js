const { seg } = kit;
// Chương 4: sau khi bỏ. Bao lâu công ty nhận, tìm lại ở ô Tìm tài liệu, gửi sếp duyệt.
const SAU_LOI = [[0.3, 'Công ty thường nhận file trong vòng 5 phút.'], [4.6, 'Muốn tìm lại: gõ tên file vào ô Tìm tài liệu.'], [9.0, 'Cần sếp xem: bấm Gửi sếp duyệt cạnh tên file.']];
kit.scene('sau', {
  init(kit) {
    const K = kit.json('khung.json');
    const k = W.khung(kit, { so: 4, ten: 'Sau khi bỏ', loi: SAU_LOI, trong: W.tam(kit, 'len') + W.tam(kit, 'go', 'sau-go') + W.tam(kit, 'tim', 'sau-tim') + '<div class="soi"></div>' });
    const q = (s) => k.cua.querySelector(s);
    Object.assign(this, { k, K, go: q('.sau-go'), tim: q('.sau-tim'), soi: q('.soi'), tro: W.tro(kit, k.cua),
      cam: W.cam(kit, k.may, [[0, 562, K.len.chang[1] + 4, 1.6], [4.2, 562, K.len.chang[1] + 4, 1.6], [5.2, 600, 823, 1.5], [8.5, 600, 823, 1.5], [9.6, 1253, 390, 1.35], [14, 1253, 390, 1.35]]) });
  },
  render(t) {
    const K = this.K, c = this.cam(t);
    this.k.phu(t);
    this.go.style.opacity = seg(t, 4.3, 4.8);
    this.tim.style.opacity = seg(t, 8.6, 9.1);
    W.soi(kit, this.soi, t, [[0.8, 4.2, K.len.chang], [5.4, 8.5, K.go.timO], [9.9, 13.7, K.tim.gui]]);
    this.tro(t, c, [[6.6, 700, 1000], [7.6, K.go.nut[0] + 61, K.go.nut[1] + 45], [8.6, K.go.nut[0] + 61, K.go.nut[1] + 45], [10.6, K.tim.gui[0] + 128, K.tim.gui[1] + 43], [13.2, K.tim.gui[0] + 128, K.tim.gui[1] + 43]], [8.1, 11.6]);
  },
});
