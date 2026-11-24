/**
 * Chuẩn bị thư mục Drive cho nhân sự Bảo Long Scrap, tự động theo danh sách; thu hồi quyền khi nhân sự nghỉ việc, có xác nhận.
 *
 * Dự án Apps Script riêng trong tài khoản mẹ baolongscrap@gmail.com. Đầu vào duy nhất là Google Sheet
 * "Bảo Long - Thư mục nhân sự (quản trị)" ở gốc Drive của tài khoản đó (CAU_HINH.bang):
 *   trang "Nhân sự": mỗi dòng một bàn, Bàn | Gmail nhân sự | Mã thư mục bàn | Trạng thái | Lúc kiểm | Dấu (máy dùng);
 *   trang "Thu hồi": mỗi dòng một lần thu hồi, Bàn | Gmail thu hồi | Gõ lại Gmail để xác nhận | Trạng thái | Lúc kiểm | Dấu (máy dùng);
 *   trang "Cài đặt": ô "Tự động thực hiện" (mặc định tắt) và số phút chờ.
 * Hướng dẫn: docs/HUONG-DAN-DRIVE-CHUAN-BI.md.
 *
 * Cứ 10 phút, chayDinhKy() kiểm mọi dòng (chỉ đọc Drive) và ghi trạng thái. Khi "Tự động thực hiện" bật, dòng nào cần làm và
 * không đổi trong số phút chờ (để kịp sửa nếu gõ nhầm Gmail) thì script làm đúng kế hoạch của dòng đó.
 * Trang Nhân sự:
 *   1. tạo thư mục bàn và các ngăn 1_DangLam, 2_ChoDuyet, 3_DaXong còn thiếu trong 01_LamViec_NhanSu;
 *   2. tắt quyền chia sẻ lại của người chỉnh sửa trên thư mục bàn và ba ngăn (nhân sự không tự thêm người khác vào bàn được);
 *   3. cấp quyền Người chỉnh sửa cho Gmail của dòng đó trên đúng thư mục bàn; thư báo của Google kèm hướng dẫn thêm lối tắt
 *      một lần để thư mục hiện trong Google Drive for desktop.
 * Trang Thu hồi (chỉ khi Gmail đã gõ lại đúng ở ô xác nhận và không còn ở trang Nhân sự):
 *   1. gỡ quyền của Gmail đó trên đúng thư mục bàn của dòng;
 *   2. chép các tệp trong thư mục bàn do Gmail đó sở hữu vào 01_LamViec_NhanSu/_LuuTru_NghiViec/<bàn> - <Gmail>: bản chép thuộc tài khoản mẹ,
 *      nhân sự không thấy. Tệp gốc giữ nguyên chỗ và chủ. Chép không hết trong một lượt thì lượt sau chép tiếp, không chép trùng.
 *      Mỗi bản chép được so nội dung với tệp gốc (dauNoiDung_): khớp thì "đã xác minh"; loại script không đọc được nội dung, tệp quá lớn
 *      hay đọc lỗi thì "chưa xác minh", không bao giờ tính là đã chép đủ; lệch thì là chép thiếu. Mô tả bản chép ghi cả mã của chính
 *      bản chép; mô tả không mang đúng mã đó (dạng cũ, sửa tay, mang sang khi chép) không bao giờ tính là đã xác minh.
 * Không xoá, không đổi tên, không chuyển chỗ, không gỡ hay hạ quyền ngoài dòng Thu hồi đã xác nhận, không đổi chia sẻ bằng đường liên kết,
 * không sửa tệp, không đụng 02_BaoCao_DaDuyet. Thấy bất thường thì không ghi gì và báo LỖI ở dòng đó.
 * Bảng điều khiển phải là của riêng tài khoản mẹ (không chia sẻ cho ai); nếu không, script không tự làm gì.
 * Mỗi phiên bản script (CAU_HINH.phienBan) phải được duyệt riêng: trang Cài đặt, ô B3 gõ đúng số phiên bản. Chưa duyệt thì dù "Tự động
 * thực hiện" bật, script chỉ kiểm và ghi kế hoạch (ô C3 liệt kê đúng việc sẽ làm), không ghi gì lên Drive. Vừa triển khai bản mới thì
 * bản mới chưa được duyệt, nên không đổi quyền hay thư mục nào ngoài ý muốn.
 *
 * Máy chủ (host) không dùng script này và không giữ quyền ghi: host vẫn chỉ đọc Drive bằng quyền drive.readonly.
 *
 * caiDat(): chạy một lần sau khi cấp quyền. Kiểm tài khoản, dựng các trang (có sẵn dòng bàn Cuong; tự động tắt),
 * cài trình kích hoạt 10 phút, rồi kiểm lần đầu. Chạy lại không tạo trùng, không đổi cài đặt đã có.
 */

var CAU_HINH = {
  // Phiên bản script. Tăng số này ở mỗi bản có cách ghi lên Drive mới: bản mới chỉ ghi khi người điều hành đã gõ đúng số này ở Cài đặt!B3.
  phienBan: 5,
  // Tài khoản mẹ. Chạy bằng tài khoản khác thì script dừng, không đọc Drive.
  taiKhoan: 'baolongscrap@gmail.com',
  // Thư mục Công ty/01_LamViec_NhanSu. Mã và tên phải khớp nhau, không thì dừng.
  thuMucNhanSu: { id: '1k9vmBLHkM8eysq-iXjdNdu6DFB35DyNA', ten: '01_LamViec_NhanSu' },
  // Các ngăn trong mỗi thư mục bàn, đúng khuôn máy chủ dùng (van-phong/thienkhu/drive_nhac.py).
  ngan: ['1_DangLam', '2_ChoDuyet', '3_DaXong'],
  // Bảng điều khiển: Google Sheet riêng của tài khoản mẹ, ở gốc Drive (không nằm trong Công ty nên máy chủ không kéo).
  bang: '11CUx9iRsoIuG9koGnTJBBc6Z7PNhP-sqlV9ZgZ44Gug',
  trang: 'Nhân sự',
  trangThuHoi: 'Thu hồi',
  trangCaiDat: 'Cài đặt',
  phutChoMacDinh: 10,
  // Bản chép tệp của nhân sự nghỉ việc: thư mục này trong 01_LamViec_NhanSu. Nhân sự chỉ có quyền trên bàn của mình nên không thấy;
  // máy chủ chỉ kéo các bàn có trong bảng nên không kéo thư mục này. Không đặt tên bàn trùng tên này.
  luuTru: '_LuuTru_NghiViec',
  // Giây tối đa của một lượt chạy dành cho việc chép khi thu hồi (Google dừng một lượt ở 6 phút); còn thì lượt sau chép tiếp.
  giayChep: 240,
  // Kiểm nội dung bản chép: tệp thường so SHA-256 các byte (tệp lớn hơn số byte này thì chưa xác minh); Google Trang tính so công thức và
  // giá trị mọi ô (bảng nhiều hơn số ô này thì chưa xác minh).
  toiDaBam: 50 * 1024 * 1024,
  toiDaO: 200000,
  // Dòng có sẵn khi cài đặt. Thí điểm: chỉ bàn Cuong; mã dưới đây là thư mục máy chủ đang đọc.
  banDau: [{ ten: 'Cuong', thuMuc: '1EZ9E02pLtedUCTijMMcPHqbVEjQexSlH' }]
};

var COT_ = ['Bàn', 'Gmail nhân sự', 'Mã thư mục bàn', 'Trạng thái', 'Lúc kiểm', 'Dấu (máy dùng)'];
var COT_TH_ = ['Bàn', 'Gmail thu hồi', 'Gõ lại Gmail để xác nhận', 'Trạng thái', 'Lúc kiểm', 'Dấu (máy dùng)'];
var C_BAN_ = 1, C_EMAIL_ = 2, C_MA_ = 3, C_XN_ = 3, C_TT_ = 4, C_DAU_ = 6;
var CAI_DAT_ = [
  ['Tự động thực hiện', false, 'Bật: script tự tạo thư mục, cấp quyền (trang Nhân sự) và thu hồi quyền đã xác nhận (trang Thu hồi) sau thời gian chờ. Tắt: chỉ kiểm và ghi kế hoạch.'],
  ['Chờ trước khi làm (phút)', 10, 'Thời gian để sửa nếu gõ nhầm Gmail. Dòng đổi thì tính lại từ đầu.'],
  ['Duyệt phiên bản script', '', 'Script ghi ở ô bên phải số phiên bản đang chạy và đúng việc sẽ làm; gõ số đó vào ô này để duyệt.']
];
var QUYEN_DU_ = ['OWNER', 'ORGANIZER', 'FILE_ORGANIZER', 'EDIT'];
var QUYEN_THAP_ = ['VIEW', 'COMMENT'];
var TEN_QUYEN_ = { EDIT: 'Người chỉnh sửa', VIEW: 'Người xem', COMMENT: 'Người nhận xét' };
var LOI_TAT_ = 'application/vnd.google-apps.shortcut';
var BANG_TINH_ = 'application/vnd.google-apps.spreadsheet';
var LOAI_GOOGLE_ = { 'application/vnd.google-apps.document': 'Google Tài liệu', 'application/vnd.google-apps.presentation': 'Google Trang trình bày',
  'application/vnd.google-apps.drawing': 'Google Bản vẽ', 'application/vnd.google-apps.form': 'Google Biểu mẫu' };
var KY_TU_CAM_ = /[*?\[\]{}\/\\]/;
var DANG_EMAIL_ = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
var MO_TA_ = /^Bản lưu của tệp ([A-Za-z0-9_-]{10,200}) /;
// Mã của chính bản chép, ở đúng chỗ ngay sau mã tệp gốc. Chỉ mô tả mang đúng mã của tệp đang đọc mới do script ghi cho bản chép đó.
var DAU_BAN_ = /^Bản lưu của tệp [A-Za-z0-9_-]{10,200} \(bản chép ([A-Za-z0-9_-]{10,200}); /;
var LY_DO_KHONG_DAU_ = 'mô tả của tệp trong thư mục lưu không do script ghi cho chính tệp đó, script không khẳng định tệp đó là bản chép của tệp gốc này';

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
  dongDuyet_(cd);
  if (!trangThuHoi_(cfg, ss)) throw new Error('Trang "' + cfg.trangThuHoi + '" đã có tiêu đề khác. Không sửa bảng.');

  var co = ScriptApp.getProjectTriggers().map(function (t) { return t.getHandlerFunction(); });
  if (co.indexOf('chayDinhKy') < 0) ScriptApp.newTrigger('chayDinhKy').timeBased().everyMinutes(10).create();

  var loiBang = bangRieng_(cfg, ss);
  if (loiBang) console.log('Cảnh báo: ' + loiBang);
  chayDinhKy();
  console.log('Đã cài: trang "' + cfg.trang + '", trang "' + cfg.trangThuHoi + '", trang "' + cfg.trangCaiDat + '", trình kích hoạt chayDinhKy (10 phút).');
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
    var cdTrang = ss.getSheetByName(cfg.trangCaiDat);
    if (cdTrang) dongDuyet_(cdTrang);
    var cd = docCaiDat_(cfg, ss), luc = new Date(), bay = luc.getTime(), keHoach = [];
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
        keHoach.push(cfg.trang + ' dòng ' + b.hang + ' (' + b.ten + '): ' + d.seLam.join('; '));
      } else if (!cd.duyet) {
        s = choDuyet_(cfg) + d.seLam.join('; ') + '.';
        keHoach.push(cfg.trang + ' dòng ' + b.hang + ' (' + b.ten + '): ' + d.seLam.join('; '));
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
    var th = trangThuHoi_(cfg, ss);
    if (th) chayThuHoi_(cfg, th, ds, cd, loiBang, luc, bay + cfg.giayChep * 1000, keHoach);
    if (cdTrang) ghiDuyet_(cfg, cdTrang, cd, keHoach);
  } finally {
    khoa.releaseLock();
  }
}

/**
 * Trang Thu hồi: các dòng chưa chép đủ thì kiểm, ghi trạng thái; tự động bật, phiên bản đã duyệt và đủ thời gian chờ thì thu hồi.
 * het: lúc phải ngừng chép. Trạng thái: ĐÃ THU HỒI, ĐÃ CHÉP ĐỦ (mọi tệp Gmail đó còn sở hữu trong bàn lúc kiểm đều có bản chép đúng cỡ);
 * ĐANG CHÉP (hết giờ của lượt); ĐÃ THU HỒI QUYỀN, CHÉP THIẾU (có tệp chưa chép được: kèm tên và lý do); LỖI. Không dòng nào nói đã giữ được
 * tệp họ đã xoá hay chuyển khỏi bàn trước lúc kiểm: script không thấy những tệp đó.
 */
function chayThuHoi_(cfg, th, dsNs, cd, loiBang, luc, het, keHoach) {
  var bay = luc.getTime();
  var ds = docThuHoi_(th).filter(function (r) {
    var cu = docDau_(r.dau);
    return !(cu && cu.xong && cu.fp === dauVetTh_(r));      // dòng đã chép đủ và không đổi: không đọc lại Drive
  });
  if (!ds.length) return;
  var kq = thuHoi_(cfg, ds, dsNs, 0, 0);
  ds.forEach(function (r) {
    var d = kq.dong[r.hang], fp = dauVetTh_(r), cu = docDau_(r.dau);
    var dau = { fp: fp, luc: cu && cu.fp === fp ? cu.luc : bay };
    var s;
    if (kq.loi.length) {
      s = 'LỖI CHUNG: ' + kq.loi.join(' | ') + ' Lượt này không ghi gì lên Drive.';
    } else if (d.loi.length) {
      s = 'LỖI: ' + d.loi.join(' | ') + ' Lượt này không ghi gì lên Drive.';
    } else if (!d.viec && d.thieu.length) {
      s = 'ĐÃ THU HỒI QUYỀN, CHÉP THIẾU: ' + d.coSan.join('; ') + '. Chưa có bản chép đúng của ' + d.thieu.length + ' tệp: ' +
        d.thieu.slice(0, 5).join('; ') + (d.thieu.length > 5 ? '…' : '') + '.';
    } else if (!d.viec) {
      s = chuXongTh_(d, []);
      dau.xong = true;
    } else {
      var truoc = d.daGo ? 'ĐÃ THU HỒI QUYỀN, CHƯA CHÉP ĐỦ (' + d.daDu + '/' + d.tongTep + ' tệp có bản chép đã xác minh nội dung). ' : '';
      if (!cd.tuDong) {
        s = truoc + 'CHỜ (tự động đang tắt). Khi bật sẽ: ' + d.seLam.join('; ') + '.';
        keHoach.push(cfg.trangThuHoi + ' dòng ' + r.hang + ' (' + r.ten + ', ' + thuong_(r.email) + '): ' + d.seLam.join('; '));
      } else if (!cd.duyet) {
        s = truoc + choDuyet_(cfg) + d.seLam.join('; ') + '.';
        keHoach.push(cfg.trangThuHoi + ' dòng ' + r.hang + ' (' + r.ten + ', ' + thuong_(r.email) + '): ' + d.seLam.join('; '));
      } else if (loiBang) {
        s = truoc + 'CHỜ: ' + loiBang + ' Chưa làm gì.';
      } else {
        var con = Math.ceil((dau.luc + cd.phutCho * 60000 - bay) / 60000);
        if (con > 0) {
          s = truoc + 'ĐÃ NHẬN. Khoảng ' + con + ' phút nữa, nếu dòng này không đổi, sẽ: ' + d.seLam.join('; ') + '.';
        } else {
          var kq2 = thuHoi_(cfg, ds, dsNs, r.hang, het), d2 = kq2.dong[r.hang];
          d = d2;
          if (kq2.loi.length || d2.loi.length) {
            s = 'LỖI: ' + kq2.loi.concat(d2.loi).join(' | ') +
              (d2.daLam.length ? ' Đã làm trước khi dừng: ' + d2.daLam.join('; ') + '.' : ' Chưa thay đổi gì trên Drive.');
          } else if (d2.conLai) {
            s = 'ĐANG CHÉP, CHƯA ĐỦ: ' + d2.daLam.join('; ') + '. Còn ' + d2.conLai + ' tệp chưa chép, lượt sau chép tiếp.';
          } else if (d2.thieu.length) {
            s = 'ĐÃ THU HỒI QUYỀN, CHÉP THIẾU: ' + d2.daLam.join('; ') + '. Chưa có bản chép đúng của ' + d2.thieu.length + ' tệp: ' +
              d2.thieu.slice(0, 5).join('; ') + (d2.thieu.length > 5 ? '…' : '') + '. Lượt sau chép lại tệp chép lỗi; bản chép lệch nội dung cần người xem.';
          } else if (d2.kiemLai) {
            s = chuXongTh_(d2.sau, d2.daLam);
            dau.xong = true;
          } else {
            s = 'ĐÃ LÀM, CHƯA KIỂM LẠI ĐƯỢC: ' + d2.daLam.join('; ') + '.';
          }
        }
      }
    }
    if (d.canhBao.length) s += ' Lưu ý: ' + d.canhBao.join(' | ');
    th.getRange(r.hang, C_TT_, 1, 3).setValues([[s, luc, JSON.stringify(dau)]]);
  });
}

/** Chỉ báo "đã chép đủ" khi mọi tệp có bản chép đã xác minh nội dung; còn tệp chưa xác minh thì nói rõ, không báo an toàn. */
function chuXongTh_(x, daLam) {
  var s = daLam.concat(x.coSan).join('; ');
  if (!x.tongTep) return 'ĐÃ THU HỒI, KHÔNG CÓ TỆP CẦN CHÉP: ' + s + '. Có thể xoá dòng này.';
  if (x.chuaXM.length) {
    return 'ĐÃ THU HỒI, ĐÃ CHÉP NHƯNG CHƯA XÁC MINH NỘI DUNG ' + x.chuaXM.length + ' TỆP: ' + s + '. Chưa xác minh: ' +
      x.chuaXM.slice(0, 5).join('; ') + (x.chuaXM.length > 5 ? '…' : '') +
      '. Chưa khẳng định các bản chép này đúng nội dung: mở so với tệp gốc trước khi xoá dòng.';
  }
  return 'ĐÃ THU HỒI, ĐÃ CHÉP ĐỦ VÀ XÁC MINH NỘI DUNG: ' + s + '. Có thể xoá dòng này.';
}

function choDuyet_(cfg) {
  return 'CHỜ DUYỆT PHIÊN BẢN ' + cfg.phienBan + ' (chưa ghi gì lên Drive; duyệt ở trang ' + cfg.trangCaiDat + ', ô B3). Khi duyệt sẽ: ';
}

/** Trang Cài đặt có dòng duyệt (nhãn, ghi chú); không bao giờ ghi vào ô duyệt B3. */
function dongDuyet_(cd) {
  if (nfc_(cd.getRange(3, 1).getValue()).trim() === '') cd.getRange(3, 1).setValue(CAI_DAT_[2][0]);
}

/** Ghi vào Cài đặt!C3 phiên bản đang chạy, đã duyệt chưa, và đúng các việc sẽ làm khi duyệt. */
function ghiDuyet_(cfg, cdTrang, cd, keHoach) {
  var n = cfg.phienBan, s;
  if (cd.duyet) {
    s = 'Đã duyệt phiên bản ' + n + '. ' + (cd.tuDong ? 'Script ghi lên Drive theo các trang.' : 'Tự động thực hiện đang tắt: chỉ kiểm.');
  } else {
    s = 'Phiên bản ' + n + ' chưa được duyệt nên chưa ghi gì lên Drive. Gõ ' + n + ' vào ô B3 để duyệt. Khi duyệt' +
      (cd.tuDong ? '' : ' và bật Tự động thực hiện') + ', script sẽ: ' + (keHoach.join(' | ') || 'chưa có việc gì') + '.';
  }
  cdTrang.getRange(3, 3).setValue(s.slice(0, 45000));
}

// ---------------------------------------------------------------- lõi: kiểm và làm (trang Nhân sự)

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
    kq.dong[b.hang] = { loi: [], canhBao: [], coSan: [], seLam: [], viec: 0, daLam: [], maMoi: '', kiemLai: false, conLai: 0,
      thieu: [], chuaXM: [], tongTep: 0, daDu: 0, daGo: false, sau: null, p: null };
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
    } else if (gon_(ten) === gon_(cfg.luuTru)) {
      d.loi.push('Tên bàn trùng thư mục lưu trữ "' + cfg.luuTru + '". Đặt tên bàn khác.');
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

  var root = moGoc_(cfg, tk, kq);
  if (!root) return null;
  var conRoot = con_(root);
  ds.forEach(function (b) {
    var d = kq.dong[b.hang];
    if (!d.loi.length) kiemBan_(b, root, conRoot, ngan, tk, d);
  });
  return { root: root };
}

/** Chỉ đọc. Kiểm tài khoản đang chạy và thư mục nhân sự; trả về thư mục, hay null khi có lỗi chung (ghi vào kq.loi). */
function moGoc_(cfg, tk, kq) {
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
  return kq.loi.length ? null : root;
}

function kiemBan_(b, root, conRoot, ngan, tk, d) {
  var ten = nfc_(b.ten), email = thuong_(b.email), ma = String(b.thuMuc || '').trim();
  var p = { ten: ten, email: email, thuMuc: null, taoBan: false, nganThieu: [], khoa: [], quyen: '' };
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
    if (f.isShareableByEditors()) p.khoa.push({ thuMuc: f, ten: ten });
    var conBan = con_(f);
    ngan.forEach(function (n) {
      var c = conBan.filter(function (x) { return nfc_(x.getName()) === n; });
      var g = conBan.filter(function (x) { return nfc_(x.getName()) !== n && gon_(x.getName()) === gon_(n); });
      if (c.length > 1) d.loi.push('Có ' + c.length + ' ngăn "' + n + '". Script không chọn hộ.');
      else if (g.length) d.loi.push('Có ngăn tên gần giống "' + n + '" (' + g.map(tenQ_).join(', ') + '). Script không tạo thêm.');
      else if (demTep_(f, n)) d.loi.push('Có tệp hay lối tắt tên "' + n + '". Script không tạo thêm.');
      else if (c.length) {
        d.coSan.push(ten + '/' + n);
        if (chu_(c[0]) === tk && c[0].isShareableByEditors()) p.khoa.push({ thuMuc: c[0], ten: ten + '/' + n });
      } else p.nganThieu.push(n);
    });
    if (email) {
      var q = String(f.getAccess(email));
      if (QUYEN_THAP_.indexOf(q) >= 0) p.quyen = 'nang';
      else if (q === 'NONE') p.quyen = 'them';
      else if (QUYEN_DU_.indexOf(q) >= 0) d.coSan.push(email + ' có quyền ' + q);
      else d.loi.push(email + ' có quyền lạ "' + q + '". Script không đổi.');
    }
    var khac = nguoiKhac_(f, [tk, email]);
    if (khac.length) d.canhBao.push('Thư mục bàn còn chia sẻ cho ' + khac.join(', ') + '; script không gỡ (gỡ người đã nghỉ bằng trang ' + CAU_HINH.trangThuHoi + ').');
  }
  if (d.loi.length) return;
  if (p.taoBan) d.seLam.push('tạo thư mục ' + ten);
  p.nganThieu.forEach(function (n) { d.seLam.push('tạo ' + ten + '/' + n); });
  if (p.khoa.length) d.seLam.push('tắt quyền chia sẻ lại của người chỉnh sửa trên ' + p.khoa.map(function (x) { return x.ten; }).join(', '));
  if (p.quyen === 'them') d.seLam.push('cấp quyền Người chỉnh sửa cho ' + email + ' trên ' + ten + ' (Google gửi thư báo kèm hướng dẫn thêm lối tắt)');
  if (p.quyen === 'nang') d.seLam.push('nâng ' + email + ' lên Người chỉnh sửa trên ' + ten);
  d.viec = d.seLam.length;
  d.p = p;
}

/** Làm kế hoạch một bàn: thư mục mới tạo thì tắt chia sẻ lại ngay, trước khi cấp quyền cho ai. */
function lamBan_(root, p, d) {
  var f = p.thuMuc;
  if (p.taoBan) {
    f = root.createFolder(p.ten);
    f.setShareableByEditors(false);
    d.maMoi = f.getId();
    d.daLam.push('đã tạo ' + p.ten + ' (' + d.maMoi + ')');
  }
  p.nganThieu.forEach(function (n) {
    var g = f.createFolder(n);
    g.setShareableByEditors(false);
    d.daLam.push('đã tạo ' + p.ten + '/' + n + ' (' + g.getId() + ')');
  });
  if (p.khoa.length) {
    p.khoa.forEach(function (x) { x.thuMuc.setShareableByEditors(false); });
    d.daLam.push('đã tắt chia sẻ lại của người chỉnh sửa trên ' + p.khoa.map(function (x) { return x.ten; }).join(', '));
  }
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

// ---------------------------------------------------------------- lõi: thu hồi (trang Thu hồi)

/**
 * Kiểm (chỉ đọc) các dòng thu hồi; lam = số dòng thì thu hồi đúng dòng đó khi dòng đó không có lỗi. het: lúc phải ngừng chép (mili giây).
 * ds: [{hang, ten, email, xacNhan}], dsNs: các dòng trang Nhân sự. Trả về như chuanBi_; conLai: số tệp còn phải chép ở lượt sau.
 */
function thuHoi_(cfg, ds, dsNs, lam, het) {
  var kq = moiKetQua_(ds), tk = thuong_(cfg.taiKhoan);
  var trongNs = {}, theoCap = {};
  dsNs.forEach(function (b) { var e = thuong_(b.email); if (e && !trongNs[e]) trongNs[e] = b.hang; });
  ds.forEach(function (r) {
    var d = kq.dong[r.hang], ten = nfc_(r.ten), email = thuong_(r.email);
    if (!tenHopLe_(ten)) d.loi.push('Tên bàn không hợp lệ: "' + r.ten + '".');
    if (!email || !DANG_EMAIL_.test(email) || /['\\]/.test(email)) {
      d.loi.push('Gmail thu hồi sai dạng hay để trống: "' + r.email + '".');
    } else if (email === tk) {
      d.loi.push('Không thu hồi tài khoản mẹ.');
    } else if (thuong_(r.xacNhan) !== email) {
      d.loi.push('Ô "' + COT_TH_[C_XN_ - 1] + '" chưa gõ lại đúng ' + email + '.');
    } else if (trongNs[email]) {
      d.loi.push(email + ' vẫn có ở trang ' + cfg.trang + ' (dòng ' + trongNs[email] + '). Xoá Gmail khỏi dòng đó trước; ' +
        'script không thu hồi Gmail còn trong danh sách nhân sự.');
    }
    if (!d.loi.length) (theoCap[gon_(ten) + '|' + email] = theoCap[gon_(ten) + '|' + email] || []).push(r.hang);
  });
  Object.keys(theoCap).forEach(function (k) {
    var hs = theoCap[k];
    if (hs.length > 1) hs.forEach(function (h) { kq.dong[h].loi.push('Trùng với dòng ' + hs.filter(function (x) { return x !== h; }).join(', ') + '.'); });
  });
  var root = moGoc_(cfg, tk, kq);
  if (!root) return kq;
  var conRoot = con_(root);
  var luu = conRoot.filter(function (f) { return nfc_(f.getName()) === nfc_(cfg.luuTru); });
  if (luu.length > 1) kq.loi.push('Có ' + luu.length + ' thư mục "' + cfg.luuTru + '" trong ' + root.getName() + '. Script không chọn hộ.');
  else if (luu.length && chu_(luu[0]) !== tk) kq.loi.push('Thư mục "' + cfg.luuTru + '" thuộc ' + (chu_(luu[0]) || 'người khác') + ', không phải ' + tk + '.');
  if (kq.loi.length) return kq;
  ds.forEach(function (r) {
    var d = kq.dong[r.hang];
    if (!d.loi.length) kiemThuHoi_(cfg, r, root, conRoot, luu[0] || null, tk, d);
  });
  var d = lam ? kq.dong[lam] : null;
  if (d && !d.loi.length && d.p && d.viec) {
    try {
      lamThuHoi_(cfg, root, d.p, d, het);
    } catch (e) {
      d.loi.push('Dừng giữa chừng: ' + ((e && e.message) || e) + '. Lượt sau script làm tiếp; không chép trùng.');
    }
    if (!d.loi.length && !d.conLai && !d.thieu.length) {
      var kq2 = thuHoi_(cfg, ds, dsNs, 0, 0), d2 = kq2.dong[lam];
      if (kq2.loi.length || d2.loi.length || d2.viec || d2.thieu.length) {
        d.canhBao.push('Kiểm lại sau khi làm: còn ' + d2.viec + ' việc, ' + d2.thieu.length + ' tệp chưa có bản chép đúng, ' +
          (kq2.loi.length + d2.loi.length) + ' lỗi; lượt sau xem lại.');
      } else {
        d.kiemLai = true;
        d.sau = { coSan: d2.coSan, tongTep: d2.tongTep, chuaXM: d2.chuaXM };
      }
    }
  }
  Object.keys(kq.dong).forEach(function (k) { delete kq.dong[k].p; });
  return kq;
}

function kiemThuHoi_(cfg, r, root, conRoot, luu, tk, d) {
  var ten = nfc_(r.ten), email = thuong_(r.email);
  var cungTen = conRoot.filter(function (f) { return nfc_(f.getName()) === ten; });
  if (cungTen.length !== 1) {
    d.loi.push(cungTen.length ? 'Có ' + cungTen.length + ' thư mục "' + ten + '" trong ' + root.getName() + '. Script không chọn hộ.'
      : 'Không có thư mục bàn "' + ten + '" trong ' + root.getName() + '. Ghi đúng tên bàn; script không đoán.');
    return;
  }
  var f = cungTen[0];
  if (chu_(f) !== tk) { d.loi.push('Thư mục bàn thuộc ' + (chu_(f) || 'người khác') + ', không phải ' + tk + '. Script không làm gì.'); return; }
  if (String(root.getAccess(email)) !== 'NONE') {
    d.loi.push(email + ' có quyền trên ' + root.getName() + ' (thấy mọi bàn): gỡ ở một bàn không đủ. Gỡ quyền đó trên Drive bằng tay; ' +
      'script không gỡ ở thư mục chung.');
    return;
  }
  var q = String(f.getAccess(email));
  if (q !== 'NONE' && !TEN_QUYEN_[q]) { d.loi.push(email + ' có quyền lạ "' + q + '" trên ' + ten + '. Script không đổi.'); return; }
  conRoot.forEach(function (x) {
    if (x.getId() !== f.getId() && nfc_(x.getName()) !== nfc_(cfg.luuTru) && String(x.getAccess(email)) !== 'NONE') {
      d.canhBao.push(email + ' còn quyền trên thư mục ' + tenQ_(x) + '; dòng này chỉ thu hồi bàn ' + ten + '.');
    }
  });
  var p = { ten: ten, email: email, thuMuc: f, go: q === 'NONE' ? '' : q, luu: luu, tenLuu: ten + ' - ' + email, luuBan: null, tep: [], canChep: [] };
  d.daGo = !p.go;
  var dem = { thuMuc: 0 };
  tepCua_(f, email, [], p.tep, dem);
  var luuBan = luu ? con_(luu).filter(function (x) { return nfc_(x.getName()) === nfc_(p.tenLuu); }) : [];
  if (luuBan.length > 1) { d.loi.push('Có ' + luuBan.length + ' thư mục "' + p.tenLuu + '" trong ' + cfg.luuTru + '. Script không chọn hộ.'); return; }
  p.luuBan = luuBan[0] || null;
  var daChep = {};
  if (p.luuBan) daChep_(p.luuBan, daChep);
  var lech = [], trongBan = {};
  p.canChep = p.tep.filter(function (t) {
    trongBan[t.id] = true;
    var co = daChep[t.id] || [];
    var coDau = co.filter(function (x) { return x.dau; });
    if (coDau.length) co = coDau;        // có bản chép mang dấu thì bỏ qua mọi mô tả không dấu
    if (!co.length) return true;
    // bản chép của đúng phiên bản tệp gốc đang có: cùng giờ sửa (bản chép cũ không ghi giờ sửa thì cùng cỡ)
    var hop = co.filter(function (x) { return x.sua >= 0 ? x.sua === t.sua : x.goc === t.co; });
    if (!hop.length) {
      lech.push('"' + t.ten + '"');
      return true;                       // tệp gốc đã sửa sau lần chép trước: chép thêm bản mới, giữ bản cũ
    }
    var tot = hop.filter(function (x) { return x.dau && x.nd.indexOf('đã xác minh ') === 0; })[0];   // chỉ tin kết quả do script ghi
    if (tot) { d.daDu++; return false; }
    var cxm = hop.filter(function (x) { return x.nd.indexOf('lệch') !== 0; })[0];
    if (cxm) {                           // có bản chép nhưng script chưa so được nội dung: không tính là đủ
      // mô tả không do script ghi cho chính bản chép: lý do cố định, không lấy chữ nào từ mô tả
      var ly = /^chưa xác minh \((.*)\)$/.exec(cxm.nd);
      d.chuaXM.push('"' + t.ten + '" (' + (!cxm.dau ? LY_DO_KHONG_DAU_ : ly ? ly[1] : cxm.nd === 'đang kiểm' ? 'chưa kiểm xong bản chép' :
        'bản chép cũ, chỉ ghi cỡ') + ')');
      return false;
    }
    // chỉ có bản chép lệch nội dung: báo thiếu, không chép lại mỗi lượt
    d.thieu.push('"' + t.ten + '" (bản chép khác nội dung tệp gốc)');
    return false;
  });
  d.tongTep = p.tep.length;
  // chỉ đếm tệp gốc có bản chép mang dấu: mô tả không dấu không đủ để nói công ty còn giữ bản chép
  var moCoi = Object.keys(daChep).filter(function (id) { return !trongBan[id] && daChep[id].some(function (x) { return x.dau; }); }).length;

  if (p.go) d.seLam.push('gỡ quyền ' + TEN_QUYEN_[p.go] + ' của ' + email + ' trên ' + ten);
  else d.coSan.push(email + ' không còn quyền trên ' + ten);
  if (p.canChep.length) {
    d.seLam.push('chép ' + p.canChep.length + ' tệp do ' + email + ' sở hữu trong ' + ten + ' vào ' + root.getName() + '/' + cfg.luuTru + '/' + p.tenLuu +
      ' (bản chép thuộc ' + tk + ')');
  }
  if (p.tep.length) {
    d.coSan.push(d.daDu + '/' + p.tep.length + ' tệp ' + email + ' còn sở hữu trong ' + ten + ' lúc kiểm có bản chép đã xác minh nội dung trong ' +
      cfg.luuTru + '/' + p.tenLuu + (d.chuaXM.length ? ', ' + d.chuaXM.length + ' tệp có bản chép chưa xác minh nội dung' : ''));
  } else {
    d.coSan.push(email + ' không sở hữu tệp nào còn trong ' + ten + ' lúc kiểm');
  }
  if (moCoi) d.coSan.push('còn ' + moCoi + ' bản chép của tệp nay không còn trong bàn (bị xoá hay chuyển sau khi chép)');
  if (lech.length) d.canhBao.push(lech.length + ' tệp gốc đã sửa sau lần chép trước (' + lech.slice(0, 5).join(', ') + '): chép thêm bản mới, giữ bản cũ.');
  if (p.tep.length) {
    d.canhBao.push('Tệp gốc vẫn thuộc ' + email + ': Gmail thường không chuyển chủ hộ được, họ vẫn mở, sửa hay xoá được tệp gốc; công ty chỉ có bản chép.');
  }
  if (dem.thuMuc) d.canhBao.push(email + ' sở hữu ' + dem.thuMuc + ' thư mục con trong ' + ten + '; tệp bên trong đã tính vào việc chép.');
  d.canhBao.push('Script chỉ thấy tệp còn trong bàn lúc kiểm. Tệp đã bị xoá hay chuyển khỏi bàn trước đó: xem trên máy chủ, trang AI tài liệu, đánh dấu ' +
    '"Chỉ tài liệu không còn trên Drive" rồi gõ tên bàn; máy chủ chỉ có bản của tệp đã kịp kéo về.');
  d.viec = d.seLam.length;
  d.p = p;
}

/** Chỉ đọc. Tệp (không tính lối tắt) chưa vào Thùng rác do email sở hữu trong cây thư mục f; duong: tên các thư mục từ thư mục bàn xuống. */
function tepCua_(f, email, duong, ra, dem) {
  var it = f.searchFiles("'" + email + "' in owners and trashed = false");
  while (it.hasNext()) {
    var t = it.next();
    if (t.getMimeType() === LOI_TAT_) continue;
    ra.push({ tep: t, id: t.getId(), ten: t.getName(), co: t.getSize(), sua: t.getLastUpdated().getTime(), duong: duong });
  }
  con_(f).forEach(function (c) {
    if (chu_(c) === email) dem.thuMuc++;
    tepCua_(c, email, duong.concat([c.getName()]), ra, dem);
  });
}

/** Chỉ đọc. {mã tệp gốc: [{goc: cỡ tệp gốc lúc chép, sua: giờ sửa tệp gốc lúc chép (-1: bản chép cũ không ghi), nd: kết quả so nội dung,
 *  ban: cỡ bản chép, dau: mô tả mang đúng mã của chính tệp này ở chỗ mã bản chép (chỉ khi đó mô tả do script ghi cho bản chép này)}]}
 *  của các bản lưu (mã ghi trong mô tả bản chép) trong cây thư mục g. */
function daChep_(g, ra) {
  var it = g.getFiles();
  while (it.hasNext()) {
    var t = it.next();
    if (t.isTrashed()) continue;
    var mo = String(t.getDescription() || '');
    var m = MO_TA_.exec(mo), cg = /cỡ gốc (\d+) byte/.exec(mo), su = /; sửa lúc (\d+);/.exec(mo), nd = /; nội dung: ([^;]*);/.exec(mo);
    if (m) {
      var b = DAU_BAN_.exec(mo);
      (ra[m[1]] = ra[m[1]] || []).push({ goc: cg ? Number(cg[1]) : -1, sua: su ? Number(su[1]) : -1, nd: nd ? nd[1] : '', ban: t.getSize(),
        dau: !!b && b[1] === t.getId() });
    }
  }
  con_(g).forEach(function (c) { daChep_(c, ra); });
}

/** Chỉ đọc. Dấu nội dung để so tệp gốc với bản chép: SHA-256 các byte (tệp thường, tối đa cfg.toiDaBam byte), hay SHA-256 công thức (ô có
 *  công thức) và giá trị (ô còn lại) mọi ô của mọi trang (Google Trang tính). Loại script không đọc được nội dung để so (Google Tài liệu,
 *  Trang trình bày, Bản vẽ...: script chỉ có quyền Drive và Bảng tính), tệp quá lớn hay đọc lỗi: dau rỗng kèm lý do. */
function dauNoiDung_(f, cfg) {
  try {
    var mime = String(f.getMimeType());
    if (mime === BANG_TINH_) {
      var ds = SpreadsheetApp.openById(f.getId()).getSheets(), phan = [], o = 0;
      for (var i = 0; i < ds.length; i++) {
        var v = ds[i].getDataRange();
        o += v.getNumRows() * v.getNumColumns();
        if (o > cfg.toiDaO) return { dau: '', ly: 'Google Trang tính hơn ' + cfg.toiDaO + ' ô' };
        var gt = v.getValues(), ct = v.getFormulas();
        phan.push([ds[i].getName(), gt.map(function (h, r) { return h.map(function (x, c) { return ct[r][c] ? ['=', ct[r][c]] : x; }); })]);
      }
      return { dau: 'bang:' + bam_(JSON.stringify(phan)), ly: '' };
    }
    if (mime.indexOf('application/vnd.google-apps.') === 0) {
      return { dau: '', ly: (LOAI_GOOGLE_[mime] || 'tệp Google') + ', script không đọc được nội dung để so' };
    }
    if (f.getSize() > cfg.toiDaBam) return { dau: '', ly: 'tệp lớn hơn ' + Math.round(cfg.toiDaBam / 1048576) + ' MB' };
    return { dau: 'sha256:' + bam_(f.getBlob().getBytes()), ly: '' };
  } catch (e) {
    return { dau: '', ly: 'không đọc được nội dung: ' + String((e && e.message) || e).replace(/[;()]/g, ',') };
  }
}

function bam_(x) {
  var b = typeof x === 'string' ? Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, x, Utilities.Charset.UTF_8)
    : Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, x);
  var s = '';
  for (var i = 0; i < b.length; i++) s += ('0' + ((b[i] + 256) % 256).toString(16)).slice(-2);
  return s;
}

/** Mô tả của bản chép: mã tệp gốc, mã của chính bản chép (maBan, chỉ có sau khi chép nên không ai ghi sẵn được lên tệp gốc), cỡ và
 *  giờ sửa tệp gốc lúc chép, kết quả so nội dung (không có dấu ;). */
function moTaBan_(t, maBan, email, ngay, nd) {
  return 'Bản lưu của tệp ' + t.id + ' (bản chép ' + maBan + '; cỡ gốc ' + t.co + ' byte; sửa lúc ' + t.sua + '; nội dung: ' + nd + '; chủ cũ ' + email + '; chép ngày ' + ngay + ').';
}

/** Gỡ quyền trước (ngăn hỏng thêm), rồi chép tệp của họ đến khi hết giờ của lượt. */
function lamThuHoi_(cfg, root, p, d, het) {
  if (p.go) {
    goQuyen_(p.thuMuc, p.email, p.go);
    d.daLam.push('đã gỡ quyền ' + TEN_QUYEN_[p.go] + ' của ' + p.email + ' trên ' + p.ten);
  }
  if (!p.canChep.length) return;
  var luu = p.luu || root.createFolder(cfg.luuTru);
  var dich = p.luuBan || luu.createFolder(p.tenLuu);
  var ngay = Utilities.formatDate(new Date(), 'Asia/Ho_Chi_Minh', 'yyyy-MM-dd');
  var bo = {}, chep = 0, chuaXM = 0;
  for (var i = 0; i < p.canChep.length; i++) {
    if (new Date().getTime() >= het) { d.conLai = p.canChep.length - i; break; }
    var t = p.canChep[i];
    try {
      var g = dauNoiDung_(t.tep, cfg);                 // đọc tệp gốc trước khi chép
      var ban = t.tep.makeCopy(t.ten, thuMucCon_(dich, t.duong, bo));
      ban.setDescription(moTaBan_(t, ban.getId(), p.email, ngay, 'đang kiểm'));   // ghi mã tệp gốc ngay: lượt bị ngắt cũng không chép trùng
      var b = g.dau ? dauNoiDung_(ban, cfg) : { dau: '', ly: g.ly };
      var nd = !g.dau || !b.dau ? 'chưa xác minh (' + (g.ly || b.ly) + ')' : g.dau === b.dau ? 'đã xác minh ' + g.dau : 'lệch tệp gốc';
      ban.setDescription(moTaBan_(t, ban.getId(), p.email, ngay, nd));
      if (g.dau && b.dau && g.dau === b.dau) chep++;
      else if (g.dau && b.dau) d.thieu.push('"' + t.ten + '" (bản chép khác nội dung tệp gốc)');
      else { chuaXM++; d.chuaXM.push('"' + t.ten + '" (' + (g.ly || b.ly) + ')'); }
    } catch (e) {
      d.thieu.push('"' + t.ten + '" (' + ((e && e.message) || e) + ')');
    }
  }
  d.daLam.push('đã chép ' + (chep + chuaXM) + '/' + p.canChep.length + ' tệp do ' + p.email + ' sở hữu vào ' + root.getName() + '/' + cfg.luuTru + '/' +
    p.tenLuu + ' (' + chep + ' tệp đã xác minh nội dung' + (chuaXM ? ', ' + chuaXM + ' tệp chưa xác minh' : '') + ')');
}

/** Chỉ gọi từ dòng Thu hồi đã xác nhận, trên đúng thư mục bàn của dòng đó. */
function goQuyen_(f, email, q) {
  if (q === 'EDIT') f.removeEditor(email);
  else f.removeViewer(email);
}

/** Thư mục trong bản lưu theo đúng đường dẫn tệp gốc; thiếu thì tạo. bo: nhớ các thư mục đã tìm trong lượt. */
function thuMucCon_(goc, duong, bo) {
  var f = goc, k = '';
  duong.forEach(function (ten) {
    k += '\u0000' + ten;
    if (!bo[k]) {
      var c = con_(f).filter(function (x) { return nfc_(x.getName()) === nfc_(ten); });
      bo[k] = c.length ? c[0] : f.createFolder(ten);
    }
    f = bo[k];
  });
  return f;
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

function docThuHoi_(th) {
  var n = th.getLastRow();
  if (n < 2) return [];
  var v = th.getRange(2, 1, n - 1, C_DAU_).getValues(), ds = [];
  v.forEach(function (r, i) {
    var ten = nfc_(r[C_BAN_ - 1]).trim(), email = String(r[C_EMAIL_ - 1]).trim(), xn = String(r[C_XN_ - 1]).trim();
    if (!ten && !email && !xn) return;
    ds.push({ hang: i + 2, ten: ten, email: email, xacNhan: xn, dau: String(r[C_DAU_ - 1] || '') });
  });
  return ds;
}

/** Trang Thu hồi; chưa có thì dựng (chỉ tiêu đề). null khi trang có tiêu đề khác: khi đó không đọc trang này. */
function trangThuHoi_(cfg, ss) {
  var th = ss.getSheetByName(cfg.trangThuHoi);
  if (!th) th = ss.insertSheet(cfg.trangThuHoi);
  if (th.getLastRow() === 0) {
    th.getRange(1, 1, 1, COT_TH_.length).setValues([COT_TH_]).setFontWeight('bold');
    th.setFrozenRows(1);
    th.hideColumns(C_DAU_);
    return th;
  }
  var dau = th.getRange(1, 1, 1, COT_TH_.length).getValues()[0].map(function (x) { return String(x); });
  return dau.join('|') === COT_TH_.join('|') ? th : null;
}

function docCaiDat_(cfg, ss) {
  var cd = ss.getSheetByName(cfg.trangCaiDat), kq = { tuDong: false, phutCho: cfg.phutChoMacDinh, duyet: false };
  if (!cd) return kq;
  var v = cd.getRange(1, 1, 3, 2).getValues();
  kq.tuDong = v[0][1] === true;
  // Duyệt: đúng nhãn dòng 3 và ô B3 đúng số phiên bản đang chạy (chữ hay số). Bản sau tăng số thì phải duyệt lại.
  kq.duyet = nfc_(v[2][0]).trim() === CAI_DAT_[2][0] && String(v[2][1]).trim() === String(cfg.phienBan);
  v = v.map(function (h) { return [h[1]]; });
  var p = Number(v[1][0]);
  if (String(v[1][0]).trim() !== '' && isFinite(p) && p >= 0 && p <= 1440) kq.phutCho = p;
  return kq;
}

function dauVet_(b) { return [nfc_(b.ten).trim(), thuong_(b.email), String(b.thuMuc || '').trim()].join('|'); }
function dauVetTh_(r) { return ['thu-hoi', nfc_(r.ten).trim(), thuong_(r.email), thuong_(r.xacNhan)].join('|'); }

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
function gon_(s) { return nfc_(s).normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[đĐ]/g, 'd').toLowerCase().replace(/[^0-9a-z]/g, ''); }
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
