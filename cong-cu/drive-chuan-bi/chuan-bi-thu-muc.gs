/**
 * Chuẩn bị thư mục Drive cho nhân sự Bảo Long Scrap, tự động theo danh sách.
 *
 * Dự án Apps Script riêng trong tài khoản mẹ baolongscrap@gmail.com. Đầu vào duy nhất là Google Sheet
 * "Bảo Long - Thư mục nhân sự (quản trị)" ở gốc Drive của tài khoản đó (CAU_HINH.bang):
 *   trang "Nhân sự": mỗi dòng một bàn, Bàn | Gmail nhân sự | Mã thư mục bàn | Trạng thái | Lúc kiểm | Dấu (máy dùng);
 *   trang "Cài đặt": ô "Tự động thực hiện" (mặc định tắt) và số phút chờ.
 * Hướng dẫn: docs/HUONG-DAN-DRIVE-CHUAN-BI.md.
 *
 * Cứ 10 phút, chayDinhKy() kiểm mọi dòng (chỉ đọc Drive) và ghi trạng thái. Khi "Tự động thực hiện" bật, dòng nào cần làm và
 * không đổi trong số phút chờ (để kịp sửa nếu gõ nhầm Gmail) thì script làm đúng kế hoạch của dòng đó:
 *   1. tạo thư mục bàn và các ngăn 1_DangLam, 2_ChoDuyet, 3_DaXong còn thiếu trong 01_LamViec_NhanSu;
 *   2. cấp quyền Người chỉnh sửa cho Gmail của dòng đó trên đúng thư mục bàn; thư báo của Google kèm hướng dẫn thêm lối tắt
 *      một lần để thư mục hiện trong Google Drive for desktop.
 * Không xoá, không đổi tên, không chuyển chỗ, không gỡ hay hạ quyền của ai, không đổi chia sẻ bằng đường liên kết, không đụng tệp,
 * không đụng 02_BaoCao_DaDuyet. Thấy bất thường thì không ghi gì và báo LỖI ở dòng đó.
 * Bảng điều khiển phải là của riêng tài khoản mẹ (không chia sẻ cho ai); nếu không, script không tự làm gì.
 *
 * Máy chủ (host) không dùng script này và không giữ quyền ghi: host vẫn chỉ đọc Drive bằng quyền drive.readonly.
 *
 * caiDat(): chạy một lần sau khi cấp quyền. Kiểm tài khoản, dựng hai trang (có sẵn dòng bàn Cuong; tự động tắt),
 * cài trình kích hoạt 10 phút, rồi kiểm lần đầu. Chạy lại không tạo trùng, không đổi cài đặt đã có.
 */

var CAU_HINH = {
  // Tài khoản mẹ. Chạy bằng tài khoản khác thì script dừng, không đọc Drive.
  taiKhoan: 'baolongscrap@gmail.com',
  // Thư mục Công ty/01_LamViec_NhanSu. Mã và tên phải khớp nhau, không thì dừng.
  thuMucNhanSu: { id: '1k9vmBLHkM8eysq-iXjdNdu6DFB35DyNA', ten: '01_LamViec_NhanSu' },
  // Các ngăn trong mỗi thư mục bàn, đúng khuôn máy chủ dùng (van-phong/thienkhu/drive_nhac.py).
  ngan: ['1_DangLam', '2_ChoDuyet', '3_DaXong'],
  // Bảng điều khiển: Google Sheet riêng của tài khoản mẹ, ở gốc Drive (không nằm trong Công ty nên máy chủ không kéo).
  bang: '11CUx9iRsoIuG9koGnTJBBc6Z7PNhP-sqlV9ZgZ44Gug',
  trang: 'Nhân sự',
  trangCaiDat: 'Cài đặt',
  phutChoMacDinh: 10,
  // Dòng có sẵn khi cài đặt. Thí điểm: chỉ bàn Cuong; mã dưới đây là thư mục máy chủ đang đọc.
  banDau: [{ ten: 'Cuong', thuMuc: '1EZ9E02pLtedUCTijMMcPHqbVEjQexSlH' }]
};

var COT_ = ['Bàn', 'Gmail nhân sự', 'Mã thư mục bàn', 'Trạng thái', 'Lúc kiểm', 'Dấu (máy dùng)'];
var C_BAN_ = 1, C_EMAIL_ = 2, C_MA_ = 3, C_TT_ = 4, C_DAU_ = 6;
var CAI_DAT_ = [
  ['Tự động thực hiện', false, 'Bật: script tự tạo thư mục và cấp quyền cho các dòng ở trang Nhân sự sau thời gian chờ. Tắt: chỉ kiểm và ghi kế hoạch.'],
  ['Chờ trước khi làm (phút)', 10, 'Thời gian để sửa nếu gõ nhầm Gmail. Dòng đổi thì tính lại từ đầu.']
];
var QUYEN_DU_ = ['OWNER', 'ORGANIZER', 'FILE_ORGANIZER', 'EDIT'];
var QUYEN_THAP_ = ['VIEW', 'COMMENT'];
var KY_TU_CAM_ = /[*?\[\]{}\/\\]/;
var DANG_EMAIL_ = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

// ---------------------------------------------------------------- các hàm chạy

function caiDat() {
  var cfg = CAU_HINH;
  var dangChay = taiKhoanDangChay_();
  if (dangChay !== thuong_(cfg.taiKhoan)) {
    throw new Error('Script đang chạy bằng ' + (dangChay || 'tài khoản không rõ') + ', phải chạy bằng ' + cfg.taiKhoan + '. Không cài gì.');
  }
  var ss = SpreadsheetApp.openById(cfg.bang);
  var sh = ss.getSheetByName(cfg.trang);
  if (!sh) {
    var cac = ss.getSheets();
    if (cac.length === 1 && cac[0].getLastRow() === 0) {
      sh = cac[0];
      sh.setName(cfg.trang);
    } else {
      sh = ss.insertSheet(cfg.trang);
    }
  }
  if (sh.getLastRow() === 0) {
    sh.getRange(1, 1, 1, COT_.length).setValues([COT_]).setFontWeight('bold');
    sh.setFrozenRows(1);
  } else {
    var dau = sh.getRange(1, 1, 1, COT_.length).getValues()[0].map(function (x) { return String(x); });
    if (dau.join('|') !== COT_.join('|')) {
      throw new Error('Trang "' + cfg.trang + '" đã có tiêu đề khác (' + dau.join(', ') + '). Không sửa bảng.');
    }
  }
  sh.hideColumns(C_DAU_);
  var ds = docBang_(sh);
  cfg.banDau.forEach(function (b) {
    var co = ds.some(function (x) { return gon_(x.ten) === gon_(b.ten); });
    if (!co) {
      var h = sh.getLastRow() + 1;
      sh.getRange(h, 1, 1, C_MA_).setValues([[b.ten, '', b.thuMuc || '']]);
      ds.push({ hang: h, ten: b.ten, email: '', thuMuc: b.thuMuc || '', dau: '' });
    }
  });

  var cd = ss.getSheetByName(cfg.trangCaiDat);
  if (!cd) cd = ss.insertSheet(cfg.trangCaiDat);
  if (cd.getLastRow() === 0) {
    cd.getRange(1, 1, CAI_DAT_.length, 3).setValues(CAI_DAT_);
    cd.getRange(1, 2).setDataValidation(SpreadsheetApp.newDataValidation().requireCheckbox().build());
  }

  var co = ScriptApp.getProjectTriggers().map(function (t) { return t.getHandlerFunction(); });
  if (co.indexOf('chayDinhKy') < 0) ScriptApp.newTrigger('chayDinhKy').timeBased().everyMinutes(10).create();

  var loiBang = bangRieng_(cfg, ss);
  if (loiBang) console.log('Cảnh báo: ' + loiBang);
  chayDinhKy();
  console.log('Đã cài: trang "' + cfg.trang + '", trang "' + cfg.trangCaiDat + '", trình kích hoạt chayDinhKy (10 phút).');
}

/** Cứ 10 phút: kiểm mọi dòng, ghi trạng thái; khi tự động bật thì làm các dòng đã đủ thời gian chờ. */
function chayDinhKy() {
  var cfg = CAU_HINH;
  var ss = SpreadsheetApp.openById(cfg.bang);
  var sh = ss.getSheetByName(cfg.trang);
  if (!sh) throw new Error('Chưa có trang "' + cfg.trang + '". Chạy caiDat() trước.');
  var khoa = LockService.getScriptLock();
  if (!khoa.tryLock(30000)) return;
  try {
    var cd = docCaiDat_(cfg, ss), luc = new Date(), bay = luc.getTime();
    var loiBang = cd.tuDong ? bangRieng_(cfg, ss) : '';
    var ds = docBang_(sh), kq = chuanBi_(cfg, ds, 0);
    ds.forEach(function (b) {
      var d = kq.dong[b.hang], fp = dauVet_(b), cu = docDau_(b.dau);
      var dau = cu && cu.fp === fp ? cu : { fp: fp, luc: bay };
      var s;
      if (kq.loi.length) {
        s = 'LỖI CHUNG: ' + kq.loi.join(' | ');
      } else if (d.loi.length) {
        s = 'LỖI: ' + d.loi.join(' | ');
      } else if (!d.viec) {
        s = 'ĐỦ: ' + (d.coSan.join('; ') || '(không có gì)') + '.';
      } else if (!cd.tuDong) {
        s = 'CHỜ (tự động đang tắt). Khi bật sẽ: ' + d.seLam.join('; ') + '.';
      } else if (loiBang) {
        s = 'CHỜ: ' + loiBang + ' Chưa làm gì.';
      } else {
        var con = Math.ceil((dau.luc + cd.phutCho * 60000 - bay) / 60000);
        if (con > 0) {
          s = 'ĐÃ NHẬN. Khoảng ' + con + ' phút nữa, nếu dòng này không đổi, sẽ: ' + d.seLam.join('; ') + '.';
        } else {
          var kq2 = chuanBi_(cfg, ds, b.hang), d2 = kq2.dong[b.hang];
          d = d2;
          if (kq2.loi.length || d2.loi.length) {
            s = 'LỖI: ' + kq2.loi.concat(d2.loi).join(' | ') +
              (d2.daLam.length ? ' Đã làm trước khi dừng: ' + d2.daLam.join('; ') + '.' : ' Chưa thay đổi gì trên Drive.');
          } else {
            if (d2.maMoi && !b.thuMuc) {
              sh.getRange(b.hang, C_MA_).setValue(d2.maMoi);
              dau = { fp: dauVet_({ ten: b.ten, email: b.email, thuMuc: d2.maMoi }), luc: bay };
            }
            s = 'ĐÃ LÀM: ' + d2.daLam.join('; ') + '.';
          }
        }
      }
      if (d.canhBao.length) s += ' Lưu ý: ' + d.canhBao.join(' | ');
      sh.getRange(b.hang, C_TT_, 1, 3).setValues([[s, luc, JSON.stringify(dau)]]);
    });
  } finally {
    khoa.releaseLock();
  }
}

// ---------------------------------------------------------------- lõi: kiểm và làm

/**
 * Kiểm (chỉ đọc) mọi dòng; lam = số dòng thì làm kế hoạch của đúng dòng đó khi dòng đó không có lỗi.
 * ds: [{hang, ten, email, thuMuc}]. Trả về {loi: [lỗi chung], dong: {hang: {loi, canhBao, coSan, seLam, viec, daLam, maMoi, kiemLai}}}.
 */
function chuanBi_(cfg, ds, lam) {
  var kq = moiKetQua_(ds);
  var kh = kiem_(cfg, ds, kq);
  var d = lam ? kq.dong[lam] : null;
  if (kh && d && !d.loi.length && d.p) {
    try {
      lamBan_(kh.root, d.p, d);
    } catch (e) {
      d.loi.push('Dừng giữa chừng: ' + ((e && e.message) || e) + '. Lượt sau script thử lại; không tạo trùng.');
    }
    if (!d.loi.length) {
      var kq2 = moiKetQua_(ds);
      kiem_(cfg, ds, kq2);
      var d2 = kq2.dong[lam];
      if (kq2.loi.length || d2.loi.length || d2.viec) {
        d.canhBao.push('Kiểm lại sau khi làm: còn ' + d2.viec + ' việc, ' + (kq2.loi.length + d2.loi.length) + ' lỗi; lượt sau xem lại.');
      } else {
        d.kiemLai = true;
      }
    }
  }
  Object.keys(kq.dong).forEach(function (k) { delete kq.dong[k].p; });
  return kq;
}

function moiKetQua_(ds) {
  var kq = { loi: [], dong: {} };
  ds.forEach(function (b) {
    kq.dong[b.hang] = { loi: [], canhBao: [], coSan: [], seLam: [], viec: 0, daLam: [], maMoi: '', kiemLai: false, p: null };
  });
  return kq;
}

/** Chỉ đọc. Trả về {root} khi kiểm được Drive, hay null khi có lỗi chung (ghi vào kq.loi). Lỗi từng dòng ghi vào kq.dong[hang].loi. */
function kiem_(cfg, ds, kq) {
  var tk = thuong_(cfg.taiKhoan);
  var ngan = (cfg.ngan || []).map(nfc_);
  if (!tk) kq.loi.push('Cấu hình thiếu taiKhoan.');
  if (!ngan.length) kq.loi.push('Cấu hình thiếu danh sách ngăn.');
  ngan.forEach(function (n) { if (!tenHopLe_(n)) kq.loi.push('Tên ngăn không hợp lệ: "' + n + '".'); });
  if (kq.loi.length) return null;

  var theoTen = {}, theoEmail = {};
  ds.forEach(function (b) {
    var d = kq.dong[b.hang], ten = nfc_(b.ten), email = thuong_(b.email);
    if (!tenHopLe_(ten)) {
      d.loi.push('Tên bàn không hợp lệ: "' + b.ten + '" (không để trống, không có * ? [ ] { } / \\).');
    } else {
      (theoTen[gon_(ten)] = theoTen[gon_(ten)] || []).push(b.hang);
    }
    if (!email) {
      d.canhBao.push('Chưa có Gmail: chỉ tạo thư mục, chưa cấp quyền cho ai.');
    } else if (!DANG_EMAIL_.test(email)) {
      d.loi.push('Gmail sai dạng: "' + b.email + '".');
    } else if (email === tk) {
      d.loi.push('Gmail trùng tài khoản mẹ.');
    } else {
      (theoEmail[email] = theoEmail[email] || []).push(b.hang);
    }
  });
  var trung = function (nhom, loai) {
    Object.keys(nhom).forEach(function (k) {
      var hs = nhom[k];
      if (hs.length < 2) return;
      hs.forEach(function (h) {
        kq.dong[h].loi.push(loai + ' trùng với dòng ' + hs.filter(function (x) { return x !== h; }).join(', ') + '.');
      });
    });
  };
  trung(theoTen, 'Tên bàn');
  trung(theoEmail, 'Gmail');

  var dangChay = taiKhoanDangChay_();
  if (dangChay !== tk) {
    kq.loi.push('Script đang chạy bằng ' + (dangChay || 'tài khoản không rõ') + ', phải chạy bằng ' + tk + '. Không đọc Drive.');
    return null;
  }
  var root;
  try {
    root = DriveApp.getFolderById(cfg.thuMucNhanSu.id);
  } catch (e) {
    kq.loi.push('Không mở được thư mục nhân sự (mã ' + cfg.thuMucNhanSu.id + '): ' + ((e && e.message) || e));
    return null;
  }
  if (root.isTrashed()) kq.loi.push('Thư mục nhân sự đang ở Thùng rác.');
  if (nfc_(root.getName()) !== nfc_(cfg.thuMucNhanSu.ten)) {
    kq.loi.push('Mã ' + cfg.thuMucNhanSu.id + ' là thư mục "' + root.getName() + '", không phải "' + cfg.thuMucNhanSu.ten + '".');
  }
  if (chu_(root) !== tk) kq.loi.push('Thư mục nhân sự thuộc ' + (chu_(root) || 'người khác') + ', không phải ' + tk + '.');
  if (String(root.getSharingAccess()) !== 'PRIVATE') {
    kq.loi.push('Phạm vi: thư mục nhân sự đang chia sẻ bằng đường liên kết (' + root.getSharingAccess() + '). Script không đổi chia sẻ.');
  }
  if (kq.loi.length) return null;

  var conRoot = con_(root);
  ds.forEach(function (b) {
    var d = kq.dong[b.hang];
    if (!d.loi.length) kiemBan_(b, root, conRoot, ngan, tk, d);
  });
  return { root: root };
}

function kiemBan_(b, root, conRoot, ngan, tk, d) {
  var ten = nfc_(b.ten), email = thuong_(b.email), ma = String(b.thuMuc || '').trim();
  var p = { ten: ten, email: email, thuMuc: null, taoBan: false, nganThieu: [], quyen: '' };
  var cungTen = conRoot.filter(function (f) { return nfc_(f.getName()) === ten; });
  var ganGiong = conRoot.filter(function (f) { return nfc_(f.getName()) !== ten && gon_(f.getName()) === gon_(ten); });
  if (cungTen.length > 1) d.loi.push('Có ' + cungTen.length + ' thư mục "' + ten + '" trong ' + root.getName() + '. Script không chọn hộ.');
  if (ganGiong.length) d.loi.push('Có thư mục tên gần giống (' + ganGiong.map(tenQ_).join(', ') + '). Sửa tên bàn cho trùng hẳn; script không tạo thêm.');
  if (demTep_(root, ten)) d.loi.push('Có tệp hay lối tắt tên "' + ten + '" trong ' + root.getName() + '. Script không tạo thêm.');
  if (ma) {
    if (cungTen.length === 1 && cungTen[0].getId() !== ma) {
      d.loi.push('Thư mục "' + ten + '" có mã ' + cungTen[0].getId() + ', bảng ghi ' + ma + '. Script không đổi gì.');
    }
    if (!cungTen.length) {
      d.loi.push('Bảng ghi mã ' + ma + ' nhưng trong ' + root.getName() + ' không có thư mục "' + ten +
        '" (có thể đã đổi tên, chuyển chỗ hay vào Thùng rác). Script không tạo thư mục mới thay.');
    }
  }
  if (email) {
    if (String(root.getAccess(email)) !== 'NONE') {
      d.loi.push('Phạm vi: ' + email + ' đang có quyền trên ' + root.getName() + ' (thấy mọi bàn). Script không gỡ quyền, không cấp thêm.');
    } else {
      conRoot.forEach(function (f) {
        if (nfc_(f.getName()) !== ten && String(f.getAccess(email)) !== 'NONE') {
          d.loi.push('Phạm vi: ' + email + ' đang có quyền trên thư mục ' + tenQ_(f) + ' của bàn khác. Script không gỡ quyền, không cấp thêm.');
        }
      });
    }
  }
  if (d.loi.length) return;

  if (!cungTen.length) {
    p.taoBan = true;
    p.nganThieu = ngan.slice();
    if (email) p.quyen = 'them';
  } else {
    var f = cungTen[0];
    p.thuMuc = f;
    if (chu_(f) !== tk) d.loi.push('Thư mục bàn thuộc ' + (chu_(f) || 'người khác') + ', không phải ' + tk + '. Script không làm gì trên thư mục không thuộc công ty.');
    if (String(f.getSharingAccess()) !== 'PRIVATE') {
      d.loi.push('Phạm vi: thư mục bàn ' + ten + ' đang chia sẻ bằng đường liên kết (' + f.getSharingAccess() + '). Script không đổi chia sẻ.');
    }
    d.coSan.push(ten + ' (' + f.getId() + ')');
    var conBan = con_(f);
    ngan.forEach(function (n) {
      var c = conBan.filter(function (x) { return nfc_(x.getName()) === n; });
      var g = conBan.filter(function (x) { return nfc_(x.getName()) !== n && gon_(x.getName()) === gon_(n); });
      if (c.length > 1) d.loi.push('Có ' + c.length + ' ngăn "' + n + '". Script không chọn hộ.');
      else if (g.length) d.loi.push('Có ngăn tên gần giống "' + n + '" (' + g.map(tenQ_).join(', ') + '). Script không tạo thêm.');
      else if (demTep_(f, n)) d.loi.push('Có tệp hay lối tắt tên "' + n + '". Script không tạo thêm.');
      else if (c.length) d.coSan.push(ten + '/' + n);
      else p.nganThieu.push(n);
    });
    if (email) {
      var q = String(f.getAccess(email));
      if (QUYEN_THAP_.indexOf(q) >= 0) p.quyen = 'nang';
      else if (q === 'NONE') p.quyen = 'them';
      else if (QUYEN_DU_.indexOf(q) >= 0) d.coSan.push(email + ' có quyền ' + q);
      else d.loi.push(email + ' có quyền lạ "' + q + '". Script không đổi.');
    }
    var khac = nguoiKhac_(f, [tk, email]);
    if (khac.length) d.canhBao.push('Thư mục bàn còn chia sẻ cho ' + khac.join(', ') + '; script không gỡ.');
  }
  if (d.loi.length) return;
  if (p.taoBan) d.seLam.push('tạo thư mục ' + ten);
  p.nganThieu.forEach(function (n) { d.seLam.push('tạo ' + ten + '/' + n); });
  if (p.quyen === 'them') d.seLam.push('cấp quyền Người chỉnh sửa cho ' + email + ' trên ' + ten + ' (Google gửi thư báo kèm hướng dẫn thêm lối tắt)');
  if (p.quyen === 'nang') d.seLam.push('nâng ' + email + ' lên Người chỉnh sửa trên ' + ten);
  d.viec = d.seLam.length;
  d.p = p;
}

function lamBan_(root, p, d) {
  var f = p.thuMuc;
  if (p.taoBan) {
    f = root.createFolder(p.ten);
    d.maMoi = f.getId();
    d.daLam.push('đã tạo ' + p.ten + ' (' + d.maMoi + ')');
  }
  p.nganThieu.forEach(function (n) {
    var g = f.createFolder(n);
    d.daLam.push('đã tạo ' + p.ten + '/' + n + ' (' + g.getId() + ')');
  });
  if (p.quyen === 'them') {
    capQuyen_(f, p.email, p.ten);
    d.daLam.push('đã cấp quyền Người chỉnh sửa cho ' + p.email + ' trên ' + p.ten);
  } else if (p.quyen === 'nang') {
    f.addEditor(p.email);
    d.daLam.push('đã nâng ' + p.email + ' lên Người chỉnh sửa trên ' + p.ten);
  }
}

/** Cấp quyền Người chỉnh sửa; có dịch vụ Drive nâng cao thì thư báo của Google kèm hướng dẫn thêm lối tắt. */
function capQuyen_(f, email, ten) {
  if (typeof Drive !== 'undefined' && Drive && Drive.Permissions && Drive.Permissions.create) {
    Drive.Permissions.create({ role: 'writer', type: 'user', emailAddress: email }, f.getId(),
      { sendNotificationEmail: true, emailMessage: thuMoi_(ten) });
  } else {
    f.addEditor(email);
  }
}

function thuMoi_(ten) {
  return 'Bảo Long Scrap đã cấp cho bạn thư mục làm việc "' + ten + '".\n' +
    'Làm một lần duy nhất: bấm Mở bên dưới, chuột phải vào thư mục "' + ten + '" → Sắp xếp → Thêm lối tắt → Drive của tôi → Thêm.\n' +
    'Sau đó mở Google Drive for desktop trên máy tính (đăng nhập bằng Gmail này): thư mục "' + ten + '" nằm trong Drive của tôi. ' +
    'Làm việc và lưu tài liệu trong 1_DangLam, 2_ChoDuyet, 3_DaXong như bình thường.';
}

// ---------------------------------------------------------------- bảng

function docBang_(sh) {
  var n = sh.getLastRow();
  if (n < 2) return [];
  var v = sh.getRange(2, 1, n - 1, C_DAU_).getValues(), ds = [];
  v.forEach(function (r, i) {
    var ten = nfc_(r[C_BAN_ - 1]).trim(), email = String(r[C_EMAIL_ - 1]).trim(), ma = String(r[C_MA_ - 1]).trim();
    if (!ten && !email && !ma) return;
    ds.push({ hang: i + 2, ten: ten, email: email, thuMuc: ma, dau: String(r[C_DAU_ - 1] || '') });
  });
  return ds;
}

function docCaiDat_(cfg, ss) {
  var cd = ss.getSheetByName(cfg.trangCaiDat), kq = { tuDong: false, phutCho: cfg.phutChoMacDinh };
  if (!cd) return kq;
  var v = cd.getRange(1, 2, 2, 1).getValues();
  kq.tuDong = v[0][0] === true;
  var p = Number(v[1][0]);
  if (String(v[1][0]).trim() !== '' && isFinite(p) && p >= 0 && p <= 1440) kq.phutCho = p;
  return kq;
}

function dauVet_(b) { return [nfc_(b.ten).trim(), thuong_(b.email), String(b.thuMuc || '').trim()].join('|'); }

function docDau_(s) {
  try {
    var x = JSON.parse(s);
    return x && typeof x.fp === 'string' && typeof x.luc === 'number' ? x : null;
  } catch (e) {
    return null;
  }
}

/** '' khi bảng điều khiển là của riêng tài khoản mẹ; không thì lý do. */
function bangRieng_(cfg, ss) {
  var tk = thuong_(cfg.taiKhoan), f = DriveApp.getFileById(ss.getId());
  if (chu_(f) !== tk) return 'Bảng điều khiển không thuộc ' + tk + '.';
  if (String(f.getSharingAccess()) !== 'PRIVATE') return 'Bảng điều khiển đang chia sẻ bằng đường liên kết.';
  var khac = nguoiKhac_(f, [tk]);
  if (khac.length) return 'Bảng điều khiển đang chia sẻ cho ' + khac.join(', ') + '; script chỉ tự làm khi bảng là của riêng tài khoản mẹ.';
  return '';
}

// ---------------------------------------------------------------- tiện ích

function taiKhoanDangChay_() {
  try { return thuong_(Session.getEffectiveUser().getEmail()); } catch (e) { return ''; }
}
function nfc_(s) { return String(s == null ? '' : s).normalize('NFC'); }
function thuong_(s) { return nfc_(s).trim().toLowerCase(); }
function gon_(s) { return nfc_(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[đĐ]/g, 'd').toLowerCase().replace(/[^0-9a-z]/g, ''); }
function tenHopLe_(s) { return !!s && s === s.trim() && !KY_TU_CAM_.test(s) && gon_(s) !== ''; }
function chu_(x) { var o = x.getOwner(); return o ? thuong_(o.getEmail()) : ''; }
function tenQ_(f) { return '"' + f.getName() + '"'; }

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

/** Email những người khác (ngoài danh sách bo) đang có quyền trên f: chỉ để báo, không đổi. */
function nguoiKhac_(f, bo) {
  var ds = [];
  f.getEditors().concat(f.getViewers()).forEach(function (u) {
    var e = thuong_(u.getEmail());
    if (e && bo.indexOf(e) < 0 && ds.indexOf(e) < 0) ds.push(e);
  });
  return ds;
}
