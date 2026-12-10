const { seg, lerp, eo, eio } = kit;
// Chương 1: Drive là gì. Bên trái là máy của bạn, bên phải là Drive; chỉ file bạn tự bỏ sang mới tới công ty.
const MO_LOI = [[2.8, 'Drive là kho giấy tờ trên mạng của công ty.'], [7.2, 'Công ty chỉ nhận file bạn tự bỏ vào Drive.'], [11.8, 'File khác trên máy bạn thì không ai lấy.']];
kit.scene('mo', {
  init(kit) {
    kit.css('.mo-ten{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:30px}' +
      '.mo-ten h1{margin:0;font-size:150px;font-weight:800;letter-spacing:-2px}.mo-ten i{width:220px;height:12px;border-radius:6px;background:var(--main)}.mo-ten p{margin:0;font-size:48px;color:var(--mo)}' +
      '.mo-o{position:absolute;top:50px;width:640px;height:670px;box-sizing:border-box;border-radius:26px;background:var(--the2);border:3px solid var(--vien);opacity:0}' +
      '.mo-o h3{margin:28px 0 0 40px;font-size:44px;font-weight:700}.mo-o p{margin:6px 0 0 40px;font-size:32px;color:var(--mo)}' +
      '.mo-duong{position:absolute;left:750px;top:553px;width:300px;height:0;border-top:4px dashed var(--vien);opacity:0}' +
      '.mo-di{border-color:var(--main);box-shadow:0 12px 34px rgba(0,0,0,.45)}' +
      '.mo-ghi{position:absolute;margin:0;font-size:36px;font-weight:700;opacity:0}.mo-ghi.tot{color:var(--accent)}');
    const k = W.khung(kit, { so: 1, ten: 'Drive là gì', loi: MO_LOI, ngoai:
      '<div class="mo-ten"><h1>Bỏ file vào Drive</h1><i></i><p>Video hướng dẫn · 2 phút</p></div>' +
      '<div class="mo-o mo-may" style="left:100px"><h3>Máy của bạn</h3><p>File riêng, file đang soạn</p></div>' +
      '<div class="mo-o mo-drive" style="left:1060px"><h3>Drive của công ty</h3><p>Kho giấy tờ trên mạng</p></div>' +
      W.tep('Ảnh gia đình.jpg', 'mo-t', 'left:150px;top:200px') + W.tep('Ghi chú riêng.txt', 'mo-t', 'left:150px;top:304px') + W.tep('Bảng tính nháp.xlsx', 'mo-t', 'left:150px;top:408px') +
      W.ngan(0, 'nho mo-n', 'left:1110px;top:200px') + W.ngan(1, 'nho mo-n', 'left:1110px;top:304px') + W.ngan(2, 'nho mo-n', 'left:1110px;top:408px') +
      '<div class="mo-duong"></div><p class="nhan mo-tu" style="left:762px;top:420px">Bạn tự bỏ vào</p>' +
      W.tep('Phieu can 0457.pdf', 'mo-t mo-di', 'left:0;top:0') +
      '<p class="mo-ghi tot" style="left:1110px;top:630px">✓ Công ty nhận file này</p><p class="mo-ghi mo-lai" style="left:150px;top:530px">Ở lại trên máy bạn</p>' });
    const q = (s) => k.cua.querySelector(s), qa = (s) => Array.from(k.cua.querySelectorAll(s));
    Object.assign(this, { k, ten: q('.mo-ten'), o: qa('.mo-o'), drive: q('.mo-drive'), t3: qa('.mo-t:not(.mo-di)'), n: qa('.mo-n'), di: q('.mo-di'), duong: q('.mo-duong'), tu: q('.mo-tu'), tot: q('.mo-ghi.tot'), lai: q('.mo-lai') });
  },
  render(t) {
    this.k.phu(t);
    // t = 0 là ảnh bìa: tên phim hiện sẵn, rồi nhường chỗ cho hình
    this.ten.style.opacity = 1 - seg(t, 2.3, 2.8);
    this.ten.style.transform = 'scale(' + lerp(1, 1.03, seg(t, 0, 2.8)).toFixed(4) + ')';
    this.o.forEach((o, i) => { const v = eo(seg(t, 2.7 + i * 0.15, 3.3 + i * 0.15)); o.style.opacity = v; o.style.transform = 'translateY(' + ((1 - v) * 24).toFixed(1) + 'px)'; });
    const nhan = seg(t, 3.4, 3.9) - seg(t, 11.6, 12.0) * 0;
    this.drive.style.borderColor = nhan > 0 ? 'color-mix(in srgb, var(--main) ' + Math.round(nhan * 100) + '%, var(--vien))' : '';
    this.t3.forEach((e, i) => { const v = eo(seg(t, 3.0 + i * 0.12, 3.5 + i * 0.12)); e.style.opacity = v * lerp(1, 0.45, seg(t, 11.9, 12.5)); });
    this.n.forEach((e, i) => { const v = eo(seg(t, 3.9 + i * 0.3, 4.4 + i * 0.3)); e.style.opacity = v; e.style.transform = 'translateX(' + ((1 - v) * 30).toFixed(1) + 'px)'; });
    // file bạn tự bỏ: đi từ máy sang Drive
    const di = eio(seg(t, 8.0, 9.8)), vao = eo(seg(t, 3.4, 3.9));
    this.di.style.opacity = vao;
    this.di.style.transform = 'translate(' + lerp(150, 1110, di).toFixed(1) + 'px,' + (512 - Math.sin(di * Math.PI) * 34).toFixed(1) + 'px)';
    this.duong.style.opacity = seg(t, 7.3, 7.8) - seg(t, 10.0, 10.5);
    W.hien(kit, this.tu, t, 7.4, 10.5);
    W.hien(kit, this.tot, t, 10.0);
    W.hien(kit, this.lai, t, 12.2);
  },
});
