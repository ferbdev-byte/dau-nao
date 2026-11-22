/**
 * Chuẩn bị thư mục làm việc trên Google Drive cho nhân sự Bảo Long Scrap.
 *
 * Chạy trong Google Apps Script (script.google.com) bằng tài khoản mẹ baolongscrap@gmail.com. Hướng dẫn: docs/HUONG-DAN-DRIVE-CHUAN-BI.md.
 *   chayThu()  : chỉ đọc Drive, in ra việc sẽ làm. Không tạo, không cấp quyền gì.
 *   chayThat() : làm đúng những việc chayThu() in ra. Từ chối khi CAU_HINH.duocChayThat chưa là true.
 *
 * Script chỉ làm hai việc:
 *   1. Tạo thư mục còn thiếu: <01_LamViec_NhanSu>/<bàn>/1_DangLam, 2_ChoDuyet, 3_DaXong. Có rồi thì để nguyên, không tạo trùng.
 *   2. Cấp quyền Người chỉnh sửa cho Gmail của nhân sự trên đúng thư mục bàn của người đó (Google tự gửi email báo cho người đó).
 * Không xoá, không đổi tên, không chuyển chỗ, không gỡ hay hạ quyền của ai, không đổi chia sẻ bằng đường liên kết, không đụng tệp,
 * không đụng 02_BaoCao_DaDuyet. Thấy điều bất thường (trùng tên, sai mã, sai chủ, nhân sự thấy được bàn khác...) thì dừng trước khi ghi gì.
 *
 * Máy chủ (host) không dùng script này và không giữ quyền ghi: host vẫn chỉ đọc Drive bằng quyền drive.readonly.
 */

var CAU_HINH = {
  // Tài khoản mẹ. Chạy bằng tài khoản khác thì script dừng, không đọc Drive.
  taiKhoan: 'baolongscrap@gmail.com',
  // Thư mục Công ty/01_LamViec_NhanSu. Mã và tên phải khớp nhau, không thì dừng.
  thuMucNhanSu: { id: '1k9vmBLHkM8eysq-iXjdNdu6DFB35DyNA', ten: '01_LamViec_NhanSu' },
  // Ba ngăn trong mỗi thư mục bàn, đúng khuôn máy chủ dùng (van-phong/thienkhu/drive_nhac.py).
  ngan: ['1_DangLam', '2_ChoDuyet', '3_DaXong'],
  // Mỗi bàn: ten = tên thư mục bàn (trùng tên bàn trên máy chủ), email = Gmail của nhân sự,
  // thuMuc = mã thư mục bàn nếu đã có (để trống với bàn chưa có thư mục).
  // Thí điểm: chỉ bàn Cuong; mã dưới đây là thư mục máy chủ đang đọc.
  ban: [
    { ten: 'Cuong', email: '', thuMuc: '1EZ9E02pLtedUCTijMMcPHqbVEjQexSlH' }
  ],
  // Chỉ đổi thành true khi người điều hành đã duyệt kết quả chạy thử. Chạy thật xong thì đổi lại false.
  duocChayThat: false
};

function chayThu() {
  var bc = chuanBi_(CAU_HINH, false);
  if (!bc.ok) throw new Error('Chạy thử KHÔNG ĐẠT (' + bc.loi.length + ' lỗi). Xem Nhật ký thực thi.');
}

function chayThat() {
  var bc = chuanBi_(CAU_HINH, true);
  if (!bc.ok) throw new Error('Chạy thật DỪNG (' + bc.loi.length + ' lỗi). Xem Nhật ký thực thi.');
}

var QUYEN_DU_ = ['OWNER', 'ORGANIZER', 'FILE_ORGANIZER', 'EDIT'];
var QUYEN_THAP_ = ['VIEW', 'COMMENT'];
var KY_TU_CAM_ = /[*?\[\]{}\/\\]/;
var DANG_EMAIL_ = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

/** Trả về báo cáo {ok, that, viec, daLam, canhBao, loi, dong}. Chạy thử không gọi hàm ghi nào của Drive. */
function chuanBi_(cfg, that) {
  var bc = { ok: false, that: !!that, viec: 0, daLam: [], canhBao: [], loi: [], dong: [] };
  var ghi = function (s) { bc.dong.push(s); console.log(s); };
  ghi(that ? '== CHẠY THẬT: tạo thư mục còn thiếu và cấp quyền ==' : '== CHẠY THỬ: chỉ đọc, không thay đổi gì trên Drive ==');
  if (that && cfg.duocChayThat !== true) {
    bc.loi.push('Chưa được duyệt chạy thật (CAU_HINH.duocChayThat chưa là true). Không làm gì.');
    return ket_(bc, ghi);
  }
  var khoa = null;
  if (that) {
    khoa = LockService.getScriptLock();
    if (!khoa.tryLock(30000)) {
      bc.loi.push('Đang có một lượt chạy khác. Không làm gì.');
      return ket_(bc, ghi);
    }
  }
  try {
    var kh = kiem_(cfg, that, bc);
    inKeHoach_(kh, bc, ghi);
    if (bc.loi.length || !that) return ket_(bc, ghi);
    lam_(kh, bc, ghi);
    var bc2 = { canhBao: [], loi: [] };
    var kh2 = kiem_(cfg, that, bc2);
    var con = kh2 ? demViec_(kh2) : 0;
    if (bc2.loi.length || con) {
      bc.canhBao.push('Kiểm lại sau khi làm: còn ' + con + ' việc, ' + bc2.loi.length + ' lỗi. Vài phút sau chạy chayThu() để xem lại.');
    } else {
      ghi('Kiểm lại: đủ thư mục và quyền, không còn việc gì.');
    }
    return ket_(bc, ghi);
  } catch (e) {
    bc.loi.push('Dừng giữa chừng: ' + ((e && e.message) || e) + (that
      ? '. Việc đã làm (nếu có) vẫn giữ trên Drive; sửa nguyên nhân rồi chạy thử lại, script không tạo trùng.'
      : '. Chưa thay đổi gì trên Drive.'));
    return ket_(bc, ghi);
  } finally {
    if (khoa) khoa.releaseLock();
  }
}

/** Chỉ đọc. Trả về kế hoạch {root, ban: [...]}, hay null khi có lỗi chặn (lỗi ghi vào bc.loi). */
function kiem_(cfg, that, bc) {
  var tk = thuong_(cfg.taiKhoan);
  var ngan = (cfg.ngan || []).map(nfc_);
  var dsBan = cfg.ban || [];
  if (!tk) bc.loi.push('Cấu hình thiếu taiKhoan.');
  if (!ngan.length) bc.loi.push('Cấu hình thiếu danh sách ngăn.');
  ngan.forEach(function (n) { if (!tenHopLe_(n)) bc.loi.push('Tên ngăn không hợp lệ: "' + n + '".'); });
  if (!dsBan.length) bc.loi.push('Cấu hình chưa có bàn nào.');
  var gonThay = {}, emailThay = {};
  dsBan.forEach(function (b) {
    var ten = nfc_(b.ten), email = thuong_(b.email);
    if (!tenHopLe_(ten)) {
      bc.loi.push('Tên bàn không hợp lệ: "' + b.ten + '" (không để trống, không có khoảng trắng ở đầu hay cuối, không có * ? [ ] { } / \\).');
    } else if (gonThay[gon_(ten)]) {
      bc.loi.push('Hai bàn trùng tên: "' + gonThay[gon_(ten)] + '" và "' + ten + '".');
    } else {
      gonThay[gon_(ten)] = ten;
    }
    if (!email) {
      if (that) bc.loi.push('Bàn ' + ten + ' chưa có Gmail của nhân sự.');
      else bc.canhBao.push('Bàn ' + ten + ' chưa có Gmail: chạy thử bỏ qua bước cấp quyền, chạy thật sẽ dừng.');
    } else if (!DANG_EMAIL_.test(email)) {
      bc.loi.push('Gmail của bàn ' + ten + ' sai dạng: "' + b.email + '".');
    } else if (email === tk) {
      bc.loi.push('Gmail của bàn ' + ten + ' trùng tài khoản mẹ.');
    } else if (emailThay[email]) {
      bc.loi.push('Gmail ' + email + ' được ghi cho hai bàn: ' + emailThay[email] + ' và ' + ten + '.');
    } else {
      emailThay[email] = ten;
    }
  });
  if (bc.loi.length) return null;

  var dangChay = '';
  try { dangChay = thuong_(Session.getEffectiveUser().getEmail()); } catch (e) { dangChay = ''; }
  if (dangChay !== tk) {
    bc.loi.push('Script đang chạy bằng ' + (dangChay || 'tài khoản không rõ') + ', phải chạy bằng ' + tk + '. Không đọc Drive.');
    return null;
  }

  var root;
  try {
    root = DriveApp.getFolderById(cfg.thuMucNhanSu.id);
  } catch (e) {
    bc.loi.push('Không mở được thư mục nhân sự (mã ' + cfg.thuMucNhanSu.id + '): ' + ((e && e.message) || e));
    return null;
  }
  if (root.isTrashed()) bc.loi.push('Thư mục nhân sự đang ở Thùng rác.');
  if (nfc_(root.getName()) !== nfc_(cfg.thuMucNhanSu.ten)) {
    bc.loi.push('Mã ' + cfg.thuMucNhanSu.id + ' là thư mục "' + root.getName() + '", không phải "' + cfg.thuMucNhanSu.ten + '".');
  }
  if (chu_(root) !== tk) bc.loi.push('Thư mục nhân sự thuộc ' + (chu_(root) || 'người khác') + ', không phải ' + tk + '.');
  if (String(root.getSharingAccess()) !== 'PRIVATE') {
    bc.loi.push('Phạm vi: thư mục nhân sự đang chia sẻ bằng đường liên kết (' + root.getSharingAccess() + '). Tắt tay trên Drive rồi chạy lại; script không đổi chia sẻ.');
  }
  if (bc.loi.length) return null;

  var conRoot = con_(root);
  var kh = { root: root, taiKhoan: tk, ban: [] };
  dsBan.forEach(function (b) {
    var p = kiemBan_(b, root, conRoot, ngan, tk, bc);
    if (p) kh.ban.push(p);
  });
  return bc.loi.length ? null : kh;
}

function kiemBan_(b, root, conRoot, ngan, tk, bc) {
  var ten = nfc_(b.ten), email = thuong_(b.email), truoc = bc.loi.length;
  var p = { ten: ten, email: email, thuMuc: null, taoBan: false, nganCo: [], nganThieu: [], quyen: '', quyenCo: '' };
  var cungTen = conRoot.filter(function (f) { return nfc_(f.getName()) === ten; });
  var ganGiong = conRoot.filter(function (f) { return nfc_(f.getName()) !== ten && gon_(f.getName()) === gon_(ten); });
  if (cungTen.length > 1) {
    bc.loi.push('Bàn ' + ten + ': có ' + cungTen.length + ' thư mục cùng tên trong ' + root.getName() + '. Gộp hay đổi tên tay; script không chọn hộ.');
  }
  if (ganGiong.length) {
    bc.loi.push('Bàn ' + ten + ': có thư mục tên gần giống (' + ganGiong.map(tenQ_).join(', ') + '). Đổi tên tay hay sửa cấu hình; script không tạo thêm.');
  }
  if (demTep_(root, ten)) {
    bc.loi.push('Bàn ' + ten + ': có tệp hay lối tắt tên "' + ten + '" trong ' + root.getName() + '. Dọn tay; script không tạo thêm.');
  }
  if (b.thuMuc) {
    if (cungTen.length === 1 && cungTen[0].getId() !== b.thuMuc) {
      bc.loi.push('Bàn ' + ten + ': thư mục "' + ten + '" có mã ' + cungTen[0].getId() + ', cấu hình ghi ' + b.thuMuc + '. Kiểm lại; script không đổi gì.');
    }
    if (!cungTen.length) {
      bc.loi.push('Bàn ' + ten + ': cấu hình ghi mã ' + b.thuMuc + ' nhưng trong ' + root.getName() + ' không có thư mục "' + ten +
        '" (có thể đã đổi tên, chuyển chỗ hay vào Thùng rác). Script không tạo thư mục mới thay.');
    }
  }
  if (email) {
    if (String(root.getAccess(email)) !== 'NONE') {
      bc.loi.push('Phạm vi: ' + email + ' đang có quyền trên ' + root.getName() + ' (thấy mọi bàn). Gỡ tay trên Drive rồi chạy lại; script không gỡ quyền.');
    } else {
      conRoot.forEach(function (f) {
        if (nfc_(f.getName()) !== ten && String(f.getAccess(email)) !== 'NONE') {
          bc.loi.push('Phạm vi: ' + email + ' đang có quyền trên thư mục ' + tenQ_(f) + ', không phải bàn ' + ten + '. Gỡ tay trên Drive rồi chạy lại; script không gỡ quyền.');
        }
      });
    }
  }
  if (bc.loi.length > truoc) return null;

  if (!cungTen.length) {
    p.taoBan = true;
    p.nganThieu = ngan.slice();
    if (email) p.quyen = 'them';
    return p;
  }
  var f = cungTen[0];
  p.thuMuc = f;
  if (chu_(f) !== tk) {
    bc.loi.push('Bàn ' + ten + ': thư mục bàn thuộc ' + (chu_(f) || 'người khác') + ', không phải ' + tk + '. Script không làm gì trên thư mục không thuộc công ty.');
  }
  if (String(f.getSharingAccess()) !== 'PRIVATE') {
    bc.loi.push('Phạm vi: thư mục bàn ' + ten + ' đang chia sẻ bằng đường liên kết (' + f.getSharingAccess() + '). Tắt tay trên Drive rồi chạy lại; script không đổi chia sẻ.');
  }
  var conBan = con_(f);
  ngan.forEach(function (n) {
    var c = conBan.filter(function (x) { return nfc_(x.getName()) === n; });
    var g = conBan.filter(function (x) { return nfc_(x.getName()) !== n && gon_(x.getName()) === gon_(n); });
    if (c.length > 1) {
      bc.loi.push('Bàn ' + ten + ': có ' + c.length + ' ngăn "' + n + '". Gộp tay; script không chọn hộ.');
    } else if (g.length) {
      bc.loi.push('Bàn ' + ten + ': có ngăn tên gần giống "' + n + '" (' + g.map(tenQ_).join(', ') + '). Đổi tên tay; script không tạo thêm.');
    } else if (demTep_(f, n)) {
      bc.loi.push('Bàn ' + ten + ': có tệp hay lối tắt tên "' + n + '". Dọn tay; script không tạo thêm.');
    } else if (c.length) {
      p.nganCo.push(n);
    } else {
      p.nganThieu.push(n);
    }
  });
  if (email) {
    var q = String(f.getAccess(email));
    p.quyenCo = q;
    if (QUYEN_THAP_.indexOf(q) >= 0) p.quyen = 'nang';
    else if (q === 'NONE') p.quyen = 'them';
    else if (QUYEN_DU_.indexOf(q) < 0) bc.loi.push('Bàn ' + ten + ': ' + email + ' có quyền lạ "' + q + '". Script không đổi.');
  }
  var khac = nguoiKhac_(f, [tk, email]);
  if (khac.length) bc.canhBao.push('Bàn ' + ten + ': thư mục bàn còn chia sẻ cho ' + khac.join(', ') + '. Script không đổi.');
  return bc.loi.length > truoc ? null : p;
}

function inKeHoach_(kh, bc, ghi) {
  if (!kh) return;
  ghi('Tài khoản: ' + kh.taiKhoan + '. Thư mục nhân sự: ' + kh.root.getName() + ' (' + kh.root.getId() + ').');
  kh.ban.forEach(function (p) {
    ghi('Bàn ' + p.ten + ', Gmail: ' + (p.email || '(chưa có)'));
    ghi(p.thuMuc ? '  có sẵn: ' + p.ten + ' (' + p.thuMuc.getId() + ')' : '  sẽ tạo: ' + p.ten);
    p.nganCo.forEach(function (n) { ghi('  có sẵn: ' + p.ten + '/' + n); });
    p.nganThieu.forEach(function (n) { ghi('  sẽ tạo: ' + p.ten + '/' + n); });
    if (p.quyen === 'them') ghi('  sẽ cấp: Người chỉnh sửa cho ' + p.email + ' trên ' + p.ten + ' (Google gửi email báo cho người này)');
    else if (p.quyen === 'nang') ghi('  sẽ nâng: ' + p.email + ' từ ' + p.quyenCo + ' lên Người chỉnh sửa trên ' + p.ten);
    else if (p.email) ghi('  có sẵn: ' + p.email + ' có quyền ' + p.quyenCo + ' trên ' + p.ten);
  });
  bc.viec = demViec_(kh);
}

function lam_(kh, bc, ghi) {
  kh.ban.forEach(function (p) {
    var f = p.thuMuc;
    if (p.taoBan) {
      f = kh.root.createFolder(p.ten);
      xong_(bc, ghi, 'đã tạo: ' + p.ten + ' (' + f.getId() + ')');
    }
    p.nganThieu.forEach(function (n) {
      var g = f.createFolder(n);
      xong_(bc, ghi, 'đã tạo: ' + p.ten + '/' + n + ' (' + g.getId() + ')');
    });
    if (p.quyen) {
      f.addEditor(p.email);
      xong_(bc, ghi, 'đã cấp: Người chỉnh sửa cho ' + p.email + ' trên ' + p.ten);
    }
  });
}

function ket_(bc, ghi) {
  bc.canhBao.forEach(function (s) { ghi('Cảnh báo: ' + s); });
  bc.loi.forEach(function (s) { ghi('LỖI: ' + s); });
  bc.ok = !bc.loi.length;
  if (!bc.ok) {
    ghi(bc.that ? 'KẾT QUẢ: DỪNG. Đã làm ' + bc.daLam.length + ' việc.' : 'KẾT QUẢ: KHÔNG ĐẠT. Sửa các lỗi trên rồi chạy thử lại.');
  } else if (bc.that) {
    ghi(bc.daLam.length ? 'KẾT QUẢ: ĐÃ XONG ' + bc.daLam.length + ' việc.' : 'KẾT QUẢ: ĐÃ ĐỦ, không có việc gì phải làm.');
  } else {
    ghi(bc.viec ? 'KẾT QUẢ: ĐẠT. Chạy thật sẽ làm ' + bc.viec + ' việc ở trên. Chưa thay đổi gì trên Drive.' : 'KẾT QUẢ: ĐẠT. Đã đủ, không có việc gì phải làm.');
  }
  return bc;
}

function xong_(bc, ghi, s) { bc.daLam.push(s); ghi('  ' + s); }
function nfc_(s) { return String(s == null ? '' : s).normalize('NFC'); }
function thuong_(s) { return nfc_(s).trim().toLowerCase(); }
function gon_(s) { return nfc_(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[đĐ]/g, 'd').toLowerCase().replace(/[^0-9a-z]/g, ''); }
function tenHopLe_(s) { return !!s && s === s.trim() && !KY_TU_CAM_.test(s) && gon_(s) !== ''; }
function chu_(x) { var o = x.getOwner(); return o ? thuong_(o.getEmail()) : ''; }
function tenQ_(f) { return '"' + f.getName() + '"'; }
function demViec_(kh) { return kh.ban.reduce(function (s, p) { return s + (p.taoBan ? 1 : 0) + p.nganThieu.length + (p.quyen ? 1 : 0); }, 0); }

/** Thư mục con chưa vào Thùng rác. */
function con_(f) {
  var ds = [], it = f.getFolders();
  while (it.hasNext()) { var x = it.next(); if (!x.isTrashed()) ds.push(x); }
  return ds;
}

/** Số tệp (kể cả lối tắt) chưa vào Thùng rác có đúng tên này, nằm ngay trong thư mục f. */
function demTep_(f, ten) {
  var n = 0, it = f.getFilesByName(ten);
  while (it.hasNext()) { if (!it.next().isTrashed()) n++; }
  return n;
}

/** Email những người khác (ngoài danh sách bo) đang có quyền trên thư mục f: chỉ để báo, không đổi. */
function nguoiKhac_(f, bo) {
  var ds = [];
  f.getEditors().concat(f.getViewers()).forEach(function (u) {
    var e = thuong_(u.getEmail());
    if (e && bo.indexOf(e) < 0 && ds.indexOf(e) < 0) ds.push(e);
  });
  return ds;
}
