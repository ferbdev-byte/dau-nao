const { seg, eo, lerp } = kit;
// Câu chốt của bản cho mọi người. Người không có quyền duyệt xem tới hết cảnh này là xong.
const KET_LOI = [[0.3, 'Không biết bỏ đâu? Bỏ vào 1_DangLam.'], [3.0, 'Muốn xem lại: bấm Xem video hướng dẫn trên thẻ Bỏ file vào Drive.']];
kit.scene('ket', {
  init(kit) {
    kit.css('.ket-c{position:absolute;left:800px;margin:0;font-weight:800;white-space:nowrap}.ket-hoi{top:150px;font-size:84px}.ket-dap{top:262px;font-size:100px;color:var(--main)}' +
      '.ket-lai{top:450px;font-size:36px;font-weight:600;color:var(--mo);opacity:0}.ket-nut{top:514px;padding:20px 40px;border-radius:18px;border:3px solid var(--main);background:color-mix(in srgb, var(--main) 16%, var(--ground));font-size:46px;font-weight:700;opacity:0}');
    const k = W.khung(kit, { so: 6, ten: 'Nhớ một câu', loi: KET_LOI, ngoai: W.ngan(0, 'ket-o', 'left:150px;top:210px') +
      '<p class="ket-c ket-hoi">Không biết bỏ đâu?</p><p class="ket-c ket-dap">Bỏ vào 1_DangLam</p><p class="ket-c ket-lai">Xem lại bất cứ lúc nào</p><p class="ket-c ket-nut">Xem video hướng dẫn</p>' });
    const q = (s) => k.cua.querySelector(s);
    Object.assign(this, { k, o: q('.ket-o'), hoi: q('.ket-hoi'), dap: q('.ket-dap'), lai: q('.ket-lai'), nut: q('.ket-nut') });
  },
  render(t) {
    this.k.phu(t);
    const o = eo(seg(t, 0, 0.6));
    this.o.style.opacity = o; this.o.style.borderColor = 'var(--m)';
    this.o.style.transform = 'scale(' + lerp(1.08, 1.14, o).toFixed(4) + ')';
    this.hoi.style.opacity = eo(seg(t, 0.2, 0.7));
    const d = eo(seg(t, 0.8, 1.4));
    this.dap.style.opacity = d; this.dap.style.transform = 'translateY(' + ((1 - d) * 20).toFixed(1) + 'px)';
    W.hien(kit, this.lai, t, 3.0); W.hien(kit, this.nut, t, 3.2);
  },
});
