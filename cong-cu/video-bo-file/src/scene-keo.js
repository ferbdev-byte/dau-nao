const { seg, lerp, eo, eio } = kit;
// Chương 3a: bỏ một file. Kéo thả vào trang chính hoặc bấm Chọn file; file vào 1_DangLam, thẻ báo từng chặng.
const KEO_LOI = [[0.3, 'Cách 1: kéo file thả vào bất cứ đâu trên trang chính.'], [5.2, 'Hoặc bấm Chọn file rồi chọn file trên máy.'], [9.4, 'File tự vào thư mục 1_DangLam.'],
  [13.2, 'Thấy dòng ✓ Đã lên Drive là được.'], [16.9, 'Vài phút sau thẻ ghi Công ty đã nhận. Vậy là xong.']];
kit.scene('keo', {
  init(kit) {
    const K = kit.json('khung.json');
    const k = W.khung(kit, { so: 3, ten: 'Cách bỏ file', loi: KEO_LOI,
      trong: W.tam(kit, 'chinh') + W.tam(kit, 'keo', 'keo-tha') + W.tam(kit, 'len', 'keo-len') + W.tam(kit, 'nhan', 'keo-nhan') + '<div class="soi"></div>',
      ngoai: '<div class="o-ve keo-dl" style="left:1030px;top:170px;width:700px;height:330px"><h3>Trong Drive của bạn</h3>' + W.ngan(0, 'nho', 'left:40px;top:96px') + W.tep('Phieu can 0457.pdf', 'keo-vao', 'left:40px;top:212px') + '</div>' +
        W.tep('Phieu can 0457.pdf', 'bay keo-f') });
    const q = (s) => k.cua.querySelector(s), the = K.chinh.the[1] + K.chinh.the[3] / 2, up = K.len.up[1] + 55;      // máy quay bám theo chỗ thẻ thật đang đứng
    Object.assign(this, { k, K, tha: q('.keo-tha'), len: q('.keo-len'), nhan: q('.keo-nhan'), soi: q('.soi'), dl: q('.keo-dl'), vao: q('.keo-vao'), f: q('.keo-f'),
      cam: W.cam(kit, k.may, [[0, 960, 410, 0.9375], [5.0, 960, 410, 0.9375], [6.2, 620, the, 1.45], [8.5, 620, the, 1.45], [9.5, 882, 582, 1.02], [12.9, 882, 582, 1.02], [13.9, 562, up, 1.6], [21, 562, up, 1.6]]),
      tro: W.tro(kit, k.cua) });
  },
  render(t) {
    const K = this.K, c = this.cam(t);
    this.k.phu(t);
    this.tha.style.opacity = seg(t, 1.9, 2.3) - seg(t, 4.7, 5.0);
    this.len.style.opacity = seg(t, 8.5, 9.0);
    this.nhan.style.opacity = seg(t, 16.9, 17.4);
    W.soi(kit, this.soi, t, [[6.3, 8.4, K.chinh.chon], [13.5, 16.7, K.len.up], [17.5, 20.8, K.nhan.chang]]);
    // con trỏ mang file vào giữa trang, thả, rồi đi tới nút Chọn file
    const p = this.tro(t, c, [[1.0, 1700, 900], [2.4, 960, 400], [4.9, 960, 400], [7.2, K.chinh.chon[0] + 132, K.chinh.chon[1] + 53], [8.7, K.chinh.chon[0] + 132, K.chinh.chon[1] + 53]], [7.6]);
    const tha = seg(t, 4.6, 4.9);
    this.f.style.opacity = seg(t, 0.8, 1.1) * (1 - tha);
    this.f.style.transform = 'translate(' + (p.x - 34).toFixed(1) + 'px,' + (p.y - 26).toFixed(1) + 'px) scale(' + lerp(1, 0.9, tha).toFixed(3) + ')';
    // hình minh hoạ: file nằm trong 1_DangLam
    const dl = W.hien(kit, this.dl, t, 9.7);
    this.dl.style.transform = 'translateY(' + ((1 - dl) * 24).toFixed(1) + 'px)';
    const vao = eo(seg(t, 10.3, 11.0));
    this.vao.style.opacity = vao; this.vao.style.transform = 'translateX(' + ((1 - vao) * -40).toFixed(1) + 'px)';
  },
});
