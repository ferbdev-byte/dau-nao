/* claude-ve: đầu */
/* Khoá claude của /api/state (contracts/ban-viec-api-claude.md) vẽ thành màn chờ cài, màn "Đăng nhập Claude" và thanh nhắc.
   Dùng chung cho trang cũ (js/ban-viec.js) và trang mới (ban-moi/ui.js): build.py chép nguyên khối này vào cả hai.
   o.nut: được hiện nút (màn khoá thì không). o.the: bàn có thẻ Chuẩn bị máy làm việc. Trả {man, nhac, tin}: HTML, rỗng là không vẽ.
   Chữ theo bảng câu chữ data-model mục 5; chữ từ Bàn Việc (cau, nhac) luôn được thoát. */
var CL_DANG = ['tim', 'kiem-may', 'tai', 'kiem-tep', 'cai', 'kiem-sau-cai', 'kiem-dang-nhap', 'dang-dang-nhap'];
var CL_NUT = { 'thu-lai': 'Thử lại', 'dang-nhap': 'Đăng nhập Claude', 'nhan-dieu-hanh': 'Chưa có tài khoản Claude? Nhắn người điều hành' };
var CL_CAU = {
  cho: 'Bàn Việc đang cài Claude Code cho bạn. Cài xong sẽ tới bước Đăng nhập Claude.',
  chan: 'Công ty đã cấp cho bạn một tài khoản Claude. Đăng nhập để trợ lý làm việc cho bạn.',
  dan: 'Một cửa sổ đen của Claude sẽ mở cùng trình duyệt. Bạn đăng nhập trong trình duyệt. Nếu trình duyệt hiện một mã, chép mã đó dán vào cửa sổ đen rồi bấm Enter.'
};
function claudeNhanh(c) { return !!c && (CL_DANG.indexOf(c.buoc) >= 0 || !!c.chan); }      // đang cài hay đang chặn: trang hỏi trạng thái 2 giây một lần (E3)
function clEsc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (k) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[k]; }); }
function clNut(chon, co, phu) {
  return chon.filter(function (x) { return co.indexOf(x) >= 0; }).map(function (x) {
    return '<button type="button" class="cl-nut' + (phu ? ' phu' : '') + '" data-cl="' + x + '">' + CL_NUT[x] + '</button>';
  }).join('');
}
function claudeVe(c, o) {
  o = o || {}; var r = { man: '', nhac: '', tin: '' }; if (!c || typeof c !== 'object') return r;
  var nut = o.nut && Array.isArray(c.nut) ? c.nut : [], pt = typeof c.phan_tram === 'number' ? Math.max(0, Math.min(100, Math.round(c.phan_tram))) : null;
  var tien = c.cau ? '<p class="cl-cau" role="status">' + clEsc(c.cau) + '</p>' + (pt !== null && c.buoc === 'tai' ? '<progress class="cl-tien" max="100" value="' + pt + '">' + pt + '%</progress>' : '') : '';
  var the = o.nut && o.the ? '<button type="button" class="cl-nut phu" data-cl-the>Chuẩn bị máy làm việc</button>' : '';
  if (o.nut && c.chan === 'cho-cai') {
    r.man = '<div class="cl-hop" role="alertdialog" aria-labelledby="cl-ten" aria-describedby="cl-vi"><h2 id="cl-ten">Đang cài Claude Code</h2><p id="cl-vi">' + CL_CAU.cho + '</p>' + tien +
      '<div class="cl-nuts">' + clNut(['nhan-dieu-hanh'], nut, true) + the + '</div></div>';
    return r;
  }
  if (o.nut && c.chan === 'dang-nhap') {
    r.man = '<div class="cl-hop" role="alertdialog" aria-labelledby="cl-ten" aria-describedby="cl-vi"><h2 id="cl-ten">Đăng nhập Claude</h2><p id="cl-vi">' + CL_CAU.chan + '</p>' +
      (c.cau ? '<p class="cl-cau loi" role="status">' + clEsc(c.cau) + '</p>' : '') + '<div class="cl-nuts">' + clNut(['dang-nhap'], nut) + '</div><p class="cl-dan">' + CL_CAU.dan + '</p>' +
      '<div class="cl-nuts">' + clNut(['nhan-dieu-hanh'], nut, true) + the + '</div></div>';
    return r;
  }
  if (c.nhac) r.nhac = '<p>' + clEsc(c.nhac) + '</p>' + clNut(['thu-lai', 'dang-nhap'], nut) + clNut(['nhan-dieu-hanh'], nut, true);
  if (tien && c.cau !== c.nhac) r.tin = tien;
  return r;
}
/* claude-ve: cuối */
