const { seg, eo } = kit;
// Chương 5: lỗi hay gặp. Thẻ "Còn đúng 1 bước" khi Bàn Việc chưa thấy thư mục Drive (trích đúng phần đầu thẻ thật, không để chữ quanh thẻ bị cắt ở mép),
// rồi ba chỗ bấm trên trang Drive vẽ to, sáng lần lượt từng bước (cùng hình và chữ với ba hình nhỏ trên thẻ, man/cai-dat.js hinhMot), cuối cùng là chuyện rớt mạng.
const LOI_LOI = [[0.3, 'Thấy thẻ Còn đúng 1 bước? Bấm nút ngay trên thẻ.'], [4.2, 'Trang Drive mở ra. Bước 1: bấm vào tên thư mục.'], [8.0, 'Bước 2: bấm Sắp xếp, rồi bấm Thêm lối tắt.'],
  [11.8, 'Bước 3: chọn Drive của tôi, rồi bấm Thêm. Bàn Việc tự thấy thư mục.'], [16.6, 'Rớt mạng thì file không mất. Có mạng lại, Drive tự đưa lên.']];
const LOI_MOC = [4.2, 8.0, 11.8, 16.2];      // giây bắt đầu của bước 1, 2, 3 và lúc trang Drive đóng
const LOI_KHUNG = '<rect class="k nen" x="1" y="1" width="170" height="132" rx="8"/><path class="k" d="M1 20h170"/><circle class="c" cx="12" cy="11" r="3"/><circle class="c" cx="23" cy="11" r="3"/>';
const LOI_BUOC = [
  ['Bấm tên thư mục', '<text x="10" y="45">Drive ›</text><rect class="n" x="54" y="30" width="108" height="22" rx="11"/><text class="tn" x="108" y="45" text-anchor="middle">Mai ▾</text><path class="k" d="M10 74h150M10 92h120M10 110h140"/>'],
  ['Thêm lối tắt', '<rect class="m" x="10" y="28" width="152" height="96" rx="6"/><text x="18" y="48">Sắp xếp ›</text><text x="18" y="64">Organize ›</text><rect class="n" x="14" y="76" width="144" height="40" rx="6"/><text class="tn" x="22" y="93">Thêm lối tắt</text><text x="22" y="109">Add shortcut</text>'],
  ['Drive của tôi → Thêm', '<text x="10" y="40">Thêm lối tắt · Add</text><rect class="n" x="10" y="48" width="152" height="36" rx="6"/><text class="tn" x="18" y="63">Drive của tôi</text><text x="18" y="78">My Drive</text><rect class="n" x="96" y="96" width="66" height="28" rx="14"/><text class="tn" x="129" y="114" text-anchor="middle">Thêm</text>']];
kit.scene('loi', {
  init(kit) {
    kit.css('.loi-che{position:absolute;border-radius:18px;box-shadow:0 0 0 4000px var(--the)}' +
      '.loi-dr{left:50px;top:30px;width:1700px;height:710px}' +
      '.loi-b{position:absolute;top:104px;width:520px;box-sizing:border-box;padding:0 0 22px;border-radius:22px;border:4px solid var(--vien);background:var(--the);overflow:hidden}' +
      '.loi-b svg{display:block;width:512px;height:405px}.loi-b svg text{fill:var(--mo);font-size:11px}.loi-b svg .tn{fill:var(--second);font-weight:700}' +
      '.loi-b svg .k{fill:none;stroke:var(--vien);stroke-width:1.2}.loi-b svg .nen{fill:var(--ground)}.loi-b svg .c{fill:var(--vien);stroke:none}' +
      '.loi-b svg .n{fill:color-mix(in srgb, var(--main) 24%, var(--ground));stroke:var(--main);stroke-width:1.2}.loi-b svg .m{fill:var(--the2);stroke:var(--vien);stroke-width:1.2}' +
      '.loi-b p{display:flex;align-items:center;justify-content:center;gap:16px;margin:18px 0 0;font-size:36px;font-weight:700;white-space:nowrap}' +
      '.loi-b p b{display:grid;place-items:center;flex:none;width:52px;height:52px;border-radius:50%;background:var(--main);color:var(--ground);font-size:32px}' +
      '.loi-xong{left:900px;top:662px;transform:translateX(-50%);background:var(--accent)}' +
      '.loi-m{left:450px;top:150px;width:900px;height:430px}' +
      '.loi-m p{position:absolute;left:40px;top:290px;margin:0;font-size:42px;font-weight:700;opacity:0}.loi-m .loi-co{color:var(--accent)}');
    const K = kit.json('khung.json'), mot = K.chua.mot, nut = K.chua.nut;
    // phần đầu thẻ thật: từ mép trên thẻ tới dưới nút; mọi thứ ngoài khung này bị che kín nên không còn chữ nào bị cắt ở mép
    const R = [mot[0], mot[1], mot[2], nut[1] + nut[3] + 12 - mot[1]];
    const k = W.khung(kit, { so: 5, ten: 'Lỗi hay gặp', loi: LOI_LOI,
      trong: W.tam(kit, 'chua') + '<div class="loi-che" style="left:' + R[0] + 'px;top:' + R[1] + 'px;width:' + R[2] + 'px;height:' + R[3] + 'px"></div><div class="soi"></div>',
      ngoai: '<div class="o-ve loi-dr"><h3>Trang Google Drive vừa mở</h3>' + LOI_BUOC.map((b, i) => '<div class="loi-b" style="left:' + (37 + i * 550) + 'px"><svg viewBox="0 0 172 136">' + LOI_KHUNG + b[1] + '</svg><p><b>' + (i + 1) + '</b>' + b[0] + '</p></div>').join('') + '</div>' +
        '<p class="nhan loi-xong">✓ Bàn Việc tự thấy thư mục</p>' +
        '<div class="o-ve loi-m"><h3>Khi rớt mạng</h3>' + W.tep('Bao gia thang 12.xlsx', 'loi-f', 'left:40px;top:120px') + '<p class="loi-mat">Mất mạng: file nằm chờ, không mất</p><p class="loi-co">✓ Có mạng lại: Drive tự đưa lên</p></div>' });
    const q = (s) => k.cua.querySelector(s);
    Object.assign(this, { k, K, R, soi: q('.soi'), dr: q('.loi-dr'), b: Array.from(k.cua.querySelectorAll('.loi-b')), xong: q('.loi-xong'), m: q('.loi-m'), mat: q('.loi-mat'), co: q('.loi-co'),
      tro: W.tro(kit, k.cua), tro2: W.tro(kit, k.cua), cam: W.cam(kit, k.may, [[0, R[0] + R[2] / 2, R[1] + R[3] / 2 - 20, 1.5]]) });
  },
  render(t) {
    const nut = this.K.chua.nut, c = this.cam(t), I = { cx: 900, cy: 385, z: 1 };
    this.k.phu(t);
    W.soi(kit, this.soi, t, [[2.0, 4.0, nut]]);
    this.tro(t, c, [[1.6, nut[0] + 620, nut[1] + 150], [2.6, nut[0] + nut[2] - 50, nut[1] + 60], [3.6, nut[0] + nut[2] - 50, nut[1] + 60]], [3.1]);
    // trang Drive: ba bước, bước đang nói thì sáng, hai bước kia mờ
    const dr = Math.min(W.hien(kit, this.dr, t, 3.9), 1 - seg(t, LOI_MOC[3], LOI_MOC[3] + 0.3));
    this.dr.style.opacity = dr;
    this.k.may.style.opacity = 1 - seg(t, 3.9, 4.3);      // thẻ thật lui hẳn khi trang Drive mở: không còn chữ nào ló ra sau khung khác
    this.b.forEach((e, i) => {
      const sang = Math.min(seg(t, LOI_MOC[i] - 0.2, LOI_MOC[i] + 0.25), 1 - seg(t, LOI_MOC[i + 1] - 0.2, LOI_MOC[i + 1] + 0.25));
      e.style.opacity = 0.34 + 0.66 * sang;
      e.style.borderColor = 'color-mix(in srgb, var(--main) ' + Math.round(sang * 100) + '%, var(--vien))';
    });
    // con trỏ chỉ đúng chỗ bấm của từng bước (toạ độ theo cửa sổ: trang Drive 50,30; khung bước 37 + i*550, 104; hình phóng 512/172 lần)
    const s = 512 / 172, cho = (i, x, y) => [50 + 3 + 37 + 4 + i * 550 + x * s + 14, 30 + 3 + 104 + 4 + y * s + 10];
    const a = cho(0, 108, 41), b = cho(1, 86, 96), d = cho(2, 86, 66), e = cho(2, 129, 110);
    this.tro2(t, I, [[4.6, 700, 660], [5.5, a[0], a[1]], [7.9, a[0], a[1]], [8.9, b[0], b[1]], [11.7, b[0], b[1]], [12.7, d[0], d[1]], [13.9, d[0], d[1]], [14.6, e[0], e[1]], [15.9, e[0], e[1]]], [6.0, 9.6, 13.2, 15.0]);
    this.xong.style.opacity = eo(seg(t, 15.2, 15.6)) - seg(t, LOI_MOC[3], LOI_MOC[3] + 0.3);
    const m = W.hien(kit, this.m, t, 16.4);
    this.m.style.transform = 'translateY(' + ((1 - m) * 24).toFixed(1) + 'px)';
    this.mat.style.opacity = eo(seg(t, 16.9, 17.3)) - seg(t, 18.6, 18.9);
    this.co.style.opacity = eo(seg(t, 18.9, 19.3));
  },
});
