const { seg, lerp, eo, eio } = kit;
// Chương 1: Kỹ năng là gì. Một thư mục kỹ năng (có tệp SKILL.md) đi tới trợ lý; trợ lý làm việc theo lời dặn trong đó.
const MO_LOI = [[2.8, 'Kỹ năng là lời dặn để trợ lý làm tốt một loại việc.'], [7.6, 'Mỗi kỹ năng là một thư mục có tệp SKILL.md bên trong.'],
  [12.4, 'Kỹ năng của công ty luôn bật sẵn. Bạn không phải làm gì.']];
kit.scene('mo', {
  init(kit) {
    kit.css('.mo-ten{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:30px}' +
      '.mo-ten h1{margin:0;font-size:150px;font-weight:800;letter-spacing:-2px}.mo-ten i{width:220px;height:12px;border-radius:6px;background:var(--main)}.mo-ten p{margin:0;font-size:48px;color:var(--mo)}' +
      '.mo-o{position:absolute;top:60px;width:640px;height:640px;box-sizing:border-box;border-radius:26px;background:var(--the2);border:3px solid var(--vien);opacity:0}' +
      '.mo-o h3{margin:28px 0 0 40px;font-size:44px;font-weight:700}.mo-o p{margin:6px 0 0 40px;font-size:32px;color:var(--mo)}' +
      '.mo-duong{position:absolute;left:750px;top:420px;width:300px;height:0;border-top:4px dashed var(--vien);opacity:0}' +
      '.mo-viec{position:absolute;left:1110px;width:540px;box-sizing:border-box;padding:18px 26px;border-radius:16px;background:var(--the);border:2px solid var(--vien);font-size:34px;font-weight:600;opacity:0}' +
      '.mo-viec small{display:block;font-size:28px;font-weight:500;color:var(--mo)}.mo-viec.tot{border-color:var(--accent);color:var(--accent)}' +
      '.mo-di{border-color:var(--main);box-shadow:0 12px 34px rgba(0,0,0,.45)}');
    const k = W.khung(kit, { so: 1, tong: 7, ten: 'Kỹ năng là gì', loi: MO_LOI, ngoai:
      '<div class="mo-ten"><h1>Kỹ năng của trợ lý</h1><i></i><p>Video hướng dẫn · 3 phút</p></div>' +
      '<div class="mo-o mo-may" style="left:100px"><h3>Thư mục kỹ năng</h3><p>bao-gia-thep</p></div>' +
      '<div class="mo-o mo-tl" style="left:1060px"><h3>Trợ lý</h3><p>Làm việc cho bạn</p></div>' +
      W.tep('SKILL.md', 'mo-t', 'left:150px;top:230px') + W.tep('mau-bao-gia.csv', 'mo-t', 'left:150px;top:334px') +
      '<div class="mo-duong"></div><p class="nhan mo-tu" style="left:780px;top:300px">Lời dặn</p>' +
      '<div class="mo-viec mo-v1" style="top:230px">Việc: soạn báo giá thép<small>Bạn nhờ trợ lý</small></div>' +
      '<div class="mo-viec mo-v2 tot" style="top:380px">✓ Làm theo lời dặn<small>Đúng mẫu công ty, đúng giá hôm nay</small></div>' +
      W.tep('SKILL.md', 'mo-t mo-di', 'left:0;top:0') });
    const q = (s) => k.cua.querySelector(s), qa = (s) => Array.from(k.cua.querySelectorAll(s));
    Object.assign(this, { k, ten: q('.mo-ten'), o: qa('.mo-o'), tl: q('.mo-tl'), t2: qa('.mo-t:not(.mo-di)'), di: q('.mo-di'), duong: q('.mo-duong'), tu: q('.mo-tu'), v1: q('.mo-v1'), v2: q('.mo-v2') });
  },
  render(t) {
    this.k.phu(t);
    // t = 0 là ảnh bìa: tên phim hiện sẵn, rồi nhường chỗ cho hình
    this.ten.style.opacity = 1 - seg(t, 2.3, 2.8);
    this.ten.style.transform = 'scale(' + lerp(1, 1.03, seg(t, 0, 2.8)).toFixed(4) + ')';
    this.o.forEach((o, i) => { const v = eo(seg(t, 2.7 + i * 0.15, 3.3 + i * 0.15)); o.style.opacity = v; o.style.transform = 'translateY(' + ((1 - v) * 24).toFixed(1) + 'px)'; });
    this.t2.forEach((e, i) => { const v = eo(seg(t, 7.8 + i * 0.3, 8.3 + i * 0.3)); e.style.opacity = v; e.style.transform = 'translateX(' + ((1 - v) * -30).toFixed(1) + 'px)'; });
    W.hien(kit, this.v1, t, 3.6);
    this.v1.style.transform = 'translateY(' + ((1 - eo(seg(t, 3.6, 4.0))) * 20).toFixed(1) + 'px)';
    // lời dặn đi từ thư mục sang trợ lý
    const di = eio(seg(t, 13.6, 15.2));
    this.di.style.opacity = eo(seg(t, 13.2, 13.6)) * (1 - seg(t, 15.2, 15.5));
    this.di.style.transform = 'translate(' + lerp(150, 1110, di).toFixed(1) + 'px,' + (230 - Math.sin(di * Math.PI) * 40).toFixed(1) + 'px)';
    this.duong.style.opacity = seg(t, 13.0, 13.4) - seg(t, 15.4, 15.8);
    W.hien(kit, this.tu, t, 13.2, 15.8);
    const xong = eo(seg(t, 15.5, 16.0));
    this.v2.style.opacity = xong; this.v2.style.transform = 'scale(' + lerp(0.94, 1, xong).toFixed(4) + ')';
    this.tl.style.borderColor = xong > 0 ? 'color-mix(in srgb, var(--accent) ' + Math.round(xong * 100) + '%, var(--vien))' : '';
  },
});
