// Kiểm thử chuan-bi-thu-muc.gs trên Drive và Google Sheet giả lập, không gọi Google: node cong-cu/drive-chuan-bi/kiem-thu.js
// Drive giả chỉ cho gọi những hàm script được phép dùng; gọi hàm nào khác (xoá, đổi tên, chuyển, đổi chia sẻ bằng link, tạo ở gốc Drive...)
// là hỏng ngay. Mọi lần ghi lên Drive (tạo thư mục, tắt chia sẻ lại, cấp quyền, gỡ quyền khi thu hồi, chép tệp và ghi mô tả bản chép)
// đều vào sổ ghi để so.
'use strict';
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const assert = require('assert');

const MA = fs.readFileSync(path.join(__dirname, 'chuan-bi-thu-muc.gs'), 'utf8');
const ME = 'baolongscrap@gmail.com';
const ID_01 = '1k9vmBLHkM8eysq-iXjdNdu6DFB35DyNA';
const ID_CUONG = '1EZ9E02pLtedUCTijMMcPHqbVEjQexSlH';
const CUONG = 'cuong.thu@gmail.com';
const NGAN = ['1_DangLam', '2_ChoDuyet', '3_DaXong'];
const ID_BANG = '11CUx9iRsoIuG9koGnTJBBc6Z7PNhP-sqlV9ZgZ44Gug';
const COT = ['Bàn', 'Gmail nhân sự', 'Mã thư mục bàn', 'Trạng thái', 'Lúc kiểm', 'Dấu (máy dùng)'];
const COT7 = COT.concat(['Họ và tên']);
// Bản 6: bộ mẫu Gmail chuẩn dùng chung với máy chủ và Bàn Việc; họ tên mẫu của hai bàn.
const MAU = JSON.parse(fs.readFileSync(path.join(__dirname, '..', '..', 'tests', 'mau-gmail-chuan.json'), 'utf8'));
const HT_CUONG = 'Võ Ngọc Cường', X_CUONG = 'bls.vongoccuong@gmail.com';
const HT_DUY = 'Nguyễn Văn Mẫu', X_DUY = 'bls.nguyenvanmau@gmail.com';
// Bản ghi trạng thái cho bài nối hai đầu ở tests/test_drive_chuan_bi.py (biến môi trường KIEM_THU_XUAT_TRANG_THAI).
const XUAT = [];
// Số phiên bản script hiện hành (CAU_HINH.phienBan): ô Cài đặt!B3 phải gõ đúng số này. Bản 7 (B36): trang ghi cho bàn tự đăng ký, tệp mã xác minh.
const PB = 7;
const MA_XM = '0123456789abcdef0123456789abcdef', TEP_MA = 'ma-xac-minh.txt';

const HAM_THU_MUC = new Set(['getId', 'getName', 'isTrashed', 'getOwner', 'getFolders', 'getFilesByName', 'createFolder',
  'getAccess', 'addEditor', 'getSharingAccess', 'getEditors', 'getViewers', 'isShareableByEditors', 'setShareableByEditors',
  'searchFiles', 'getFiles', 'removeEditor', 'removeViewer', 'createFile']);
const HAM_TEP = new Set(['getId', 'getName', 'isTrashed', 'getOwner', 'getSharingAccess', 'getEditors', 'getViewers',
  'getMimeType', 'getDescription', 'makeCopy', 'setDescription', 'getSize', 'getLastUpdated', 'getBlob', 'setContent']);
const LOI_TAT = 'application/vnd.google-apps.shortcut';
const BIEU_MAU = 'application/vnd.google-apps.form';      // Drive giả không chép được loại này (như vài loại tệp Google thật)
const TAI_LIEU = 'application/vnd.google-apps.document';
const BANG_TINH = 'application/vnd.google-apps.spreadsheet';
const crypto = require('crypto');
function sha(s) { return crypto.createHash('sha256').update(s, 'utf8').digest('hex'); }
const HAM_DRIVE = new Set(['getFolderById', 'getFileById']);

const CAM = [];
function canh(dt, ham, ten) {
  // Bọc đối tượng: chỉ cho đọc những hàm trong danh sách; hàm khác ghi vào sổ cấm rồi ném lỗi.
  return new Proxy(dt, {
    get(t, k) {
      if (typeof k === 'symbol' || k === 'inspect' || k === 'toJSON' || k === 'then') return undefined;
      if (!ham.has(k)) { CAM.push(ten + '.' + k); throw new Error('Script gọi hàm không được phép: ' + ten + '.' + k); }
      return t[k];
    },
    set(t, k) { CAM.push(ten + '.' + String(k) + '='); throw new Error('Script ghi thuộc tính: ' + String(k)); },
  });
}

function lap(ds) { let i = 0; return { hasNext: () => i < ds.length, next: () => ds[i++] }; }
function nguoi(e) { return { getEmail: () => e }; }

class DriveGia {
  constructor() { this.muc = new Map(); this.so = 0; this.ghi = []; this.khongCoTaiKhoan = new Set(); this.banChep = new Set(); this.tim = 0; this.keoGio = null; this.thuCap = 0; }
  them(loai, ten, cha, o = {}) {
    const id = o.id || ('gia-' + (++this.so) + '-' + '0'.repeat(10));
    // chiaSe: người chỉnh sửa được chia sẻ lại (mặc định của Google là có).
    this.muc.set(id, { id, loai, ten, cha, rac: !!o.rac, chu: o.chu || ME, quyen: Object.assign({}, o.quyen || {}), link: o.link || 'PRIVATE',
      chiaSe: o.chiaSe === undefined ? true : o.chiaSe, mime: o.mime || 'application/octet-stream', moTa: o.moTa || '', co: o.co || 0,
      // nội dung (tệp thường), các trang (Google Trang tính: [{ten, gt: giá trị, ct: công thức}]), giờ sửa
      noiDung: o.noiDung !== undefined ? o.noiDung : 'nội dung ' + ten, bang: o.bang || null, sua: o.sua || Date.UTC(2026, 10, 20, 3, 0, 0) });
    return id;
  }
  thuMuc(ten, cha, o) { return this.them('thu', ten, cha, o); }
  tep(ten, cha, o) { return this.them('tep', ten, cha, o); }
  quyenCua(m, email) {
    email = email.toLowerCase();
    if (m.chu === email) return 'OWNER';
    const q = m.quyen[email];
    if (q) return q;
    const c = this.muc.get(m.cha);
    if (!c) return 'NONE';
    const k = this.quyenCua(c, email);
    return k === 'OWNER' ? 'EDIT' : k;
  }
  con(id, loai) { return [...this.muc.values()].filter(x => x.cha === id && x.loai === loai); }
  conTen(id, ten) { return this.con(id, 'thu').filter(x => !x.rac && x.ten === ten); }
  chung(m) {
    return {
      getId: () => m.id,
      getName: () => m.ten,
      isTrashed: () => m.rac,
      getOwner: () => nguoi(m.chu),
      getSharingAccess: () => m.link,
      getEditors: () => Object.keys(m.quyen).filter(e => m.quyen[e] === 'EDIT').map(nguoi),
      getViewers: () => Object.keys(m.quyen).filter(e => m.quyen[e] === 'VIEW' || m.quyen[e] === 'COMMENT').map(nguoi),
      getSize: () => m.co,
    };
  }
  boc(m) {
    const d = this;
    if (m.loai !== 'thu') {
      return canh(Object.assign(d.chung(m), {
        getMimeType: () => m.mime,
        getDescription: () => m.moTa,
        getLastUpdated: () => new Date(m.sua),
        // Như DriveApp thật, tệp Google bị đổi sang PDF khi lấy byte: script không được dùng cách đó để so nội dung.
        getBlob: () => {
          if (m.mime.startsWith('application/vnd.google-apps.')) { CAM.push('File.getBlob(' + m.mime + ')'); throw new Error('getBlob trên tệp Google'); }
          d.docByte = (d.docByte || 0) + 1;
          return canh({ getBytes: () => [...Buffer.from(m.noiDung, 'utf8')].map(b => (b > 127 ? b - 256 : b)) }, new Set(['getBytes']), 'Blob');
        },
        makeCopy: (ten, dich) => {
          const den = d.muc.get(dich.getId());
          assert.ok(den && den.loai === 'thu', 'chép vào chỗ không phải thư mục');
          if (m.mime === BIEU_MAU) throw new Error('This file type cannot be copied');
          // chepLech: bản chép khác cỡ và nội dung; chepHong: cùng cỡ mà khác nội dung (ô giá trị đầu tiên với Trang tính)
          let noiDung = m.noiDung, bang = m.bang && JSON.parse(JSON.stringify(m.bang));
          if (d.chepLech) noiDung += 'x';
          if (d.chepHong) noiDung = (noiDung[0] === 'X' ? 'Y' : 'X') + noiDung.slice(1);
          if (d.chepHong && bang) bang[0].gt[0][0] = 'đã đổi';
          if (bang && d.oBienDoi) bang[0].gt[d.oBienDoi[0]][d.oBienDoi[1]] = 'giờ khác';   // ô có công thức (như NOW()) ra giá trị khác ở bản chép
          // chepMoTa: bản chép mang sẵn mô tả của tệp gốc (Drive thật có làm vậy không: chưa xác minh)
          const id = d.tep(ten, den.id, { mime: m.mime, co: d.chepLech ? m.co + 1 : m.co, noiDung, bang, moTa: d.chepMoTa ? m.moTa : '' });
          d.ghi.push(['chep', m.id, den.id]); d.banChep.add(id);
          if (d.keoGio) d.keoGio();
          return d.boc(d.muc.get(id));
        },
        // Bản 7: chỉ được ghi nội dung tệp mã xác minh của tài khoản mẹ trong thư mục bàn; ghi tệp khác là hỏng.
        setContent: (s) => {
          if (m.ten !== TEP_MA || m.chu !== ME || d.muc.get(m.cha).cha !== ID_01) { CAM.push('File.setContent(' + m.id + ')'); throw new Error('Ghi nội dung tệp lạ: ' + m.id); }
          d.ghi.push(['tep-ma', m.cha, String(s)]); m.noiDung = String(s); return d.boc(m);
        },
        // Chỉ được ghi mô tả lên bản vừa chép; ghi lên tệp khác (tệp gốc của nhân sự) là hỏng.
        setDescription: (s) => {
          if (!d.banChep.has(m.id)) { CAM.push('File.setDescription(' + m.id + ')'); throw new Error('Ghi mô tả lên tệp không phải bản chép: ' + m.id); }
          // loiMoTa = n: n lần ghi mô tả kế tiếp lỗi trước khi ghi gì
          if (d.loiMoTa > 0) { d.loiMoTa--; throw new Error('Drive giả: ghi mô tả lỗi'); }
          d.ghi.push(['mota', m.id]); m.moTa = String(s); return d.boc(m);
        },
      }), HAM_TEP, 'File');
    }
    const dt = Object.assign(d.chung(m), {
      // Giả như DriveApp thật có thể trả cả mục trong Thùng rác: script phải tự lọc.
      getFolders: () => lap(d.con(m.id, 'thu').map(x => d.boc(x))),
      getFilesByName: (t) => lap(d.con(m.id, 'tep').filter(x => x.ten === t).map(x => d.boc(x))),
      // hongTao: tên thư mục mà Google ném lỗi một lần khi tạo (lỗi tạm giữa lượt); không có thì như cũ
      createFolder: (t) => {
        if (d.hongTao && d.hongTao.delete(t)) throw new Error('Drive giả: lỗi tạm khi tạo ' + t);
        d.ghi.push(['tao', m.id, t]); return d.boc(d.muc.get(d.thuMuc(t, m.id)));
      },
      // Bản 7: chỉ được tạo tệp mã xác minh, ngay trong một thư mục bàn của 01_LamViec_NhanSu.
      createFile: (t, nd) => {
        if (t !== TEP_MA || m.cha !== ID_01) { CAM.push('Folder.createFile(' + t + ')'); throw new Error('Tạo tệp lạ: ' + t); }
        d.ghi.push(['tep-ma', m.id, String(nd)]); return d.boc(d.muc.get(d.tep(t, m.id, { noiDung: String(nd), mime: 'text/plain' })));
      },
      // hongQuyen: Gmail mà Google ném lỗi khi đọc quyền (ca 28, 29); tập rỗng hay không có thì như cũ
      getAccess: (e) => {
        if (d.hongQuyen && d.hongQuyen.has(String(e).toLowerCase())) throw new Error('Drive giả: không đọc được quyền của ' + e);
        return d.quyenCua(m, e);
      },
      addEditor: (e) => {
        d.thuCap++;
        if (d.khongCoTaiKhoan.has(e)) throw new Error('Invalid argument: ' + e);
        d.ghi.push(['quyen', m.id, e]); m.quyen[e.toLowerCase()] = 'EDIT'; return p;
      },
      isShareableByEditors: () => m.chiaSe,
      setShareableByEditors: (b) => {
        if (b !== false) { CAM.push('Folder.setShareableByEditors(' + b + ')'); throw new Error('Script bật chia sẻ lại'); }
        if (d.hongKhoa && d.hongKhoa.delete(m.ten)) throw new Error('Drive giả: lỗi tạm khi tắt chia sẻ lại trên ' + m.ten);
        d.ghi.push(['khoa', m.id]); m.chiaSe = false; return p;
      },
      // Như DriveApp thật: gỡ người chỉnh sửa không đụng người xem và ngược lại.
      removeEditor: (e) => { d.ghi.push(['go', m.id, e]); if (m.quyen[e.toLowerCase()] === 'EDIT') delete m.quyen[e.toLowerCase()]; return p; },
      removeViewer: (e) => {
        d.ghi.push(['go', m.id, e]); if (['VIEW', 'COMMENT'].includes(m.quyen[e.toLowerCase()])) delete m.quyen[e.toLowerCase()]; return p;
      },
      getFiles: () => lap(d.con(m.id, 'tep').map(x => d.boc(x))),
      // Chỉ nhận đúng một kiểu truy vấn: tệp của một chủ, chưa vào Thùng rác.
      searchFiles: (q) => {
        const k = /^'([^'\\]+)' in owners and trashed = false$/.exec(q);
        if (!k) { CAM.push('Folder.searchFiles(' + q + ')'); throw new Error('Truy vấn lạ: ' + q); }
        d.tim++;
        return lap(d.con(m.id, 'tep').filter(x => !x.rac && x.chu === k[1]).map(x => d.boc(x)));
      },
    });
    const p = canh(dt, HAM_THU_MUC, 'Folder');
    return p;
  }
  driveApp() {
    const d = this;
    const lay = (loai) => (id) => {
      const m = d.muc.get(id);
      if (!m || m.loai !== loai) throw new Error('No item with the given ID could be found.');
      return d.boc(m);
    };
    return canh({ getFolderById: lay('thu'), getFileById: lay('tep') }, HAM_DRIVE, 'DriveApp');
  }
  // Tên, chỗ, chủ, quyền, chia sẻ của mọi mục, để so trước và sau.
  anh() { return JSON.stringify([...this.muc.values()].map(m => [m.id, m.ten, m.cha, m.rac, m.chu, m.quyen, m.link, m.chiaSe, m.moTa])); }
}

// Drive giống hiện trạng ngày 22/11/2026: Công ty/01_LamViec_NhanSu có Cuong (trống) và NhanvienA; có 02_BaoCao_DaDuyet;
// bảng điều khiển nằm ở gốc Drive của tài khoản mẹ.
function giongThat(sua) {
  const d = new DriveGia();
  const goc = d.thuMuc('Drive của tôi', null, { id: 'goc' });
  const cty = d.thuMuc('Công ty', goc, { id: 'cty' });
  d.thuMuc('01_LamViec_NhanSu', cty, { id: ID_01 });
  d.thuMuc('02_BaoCao_DaDuyet', cty, { id: 'id-02' });
  d.thuMuc('Cuong', ID_01, { id: ID_CUONG });
  const th = d.thuMuc('NhanvienA', ID_01, { id: 'id-nhanviena' });
  d.tep('BG_Mau_2026-11-20.docx', th, { chu: 'nhanviena@gmail.com' });
  d.tep('Bảo Long - Thư mục nhân sự (quản trị)', goc, { id: ID_BANG });
  if (sua) sua(d);
  return d;
}

// Như giongThat, nhưng Cuong và NhanvienA đã đủ cấu trúc (ba ngăn, đã tắt chia sẻ lại).
function giongV6(sua) {
  return giongThat(d => {
    for (const id of [ID_CUONG, 'id-nhanviena']) { d.muc.get(id).chiaSe = false; for (const n of NGAN) d.thuMuc(n, id, { chiaSe: false }); }
    if (sua) sua(d);
  });
}

// Cấu trúc bàn đủ theo Drive giả (độc lập với script): đúng một thư mục tên bàn, mã khớp ô mã, của tài khoản mẹ, không chia sẻ bằng link,
// đã tắt chia sẻ lại, đủ ba ngăn (ngăn của tài khoản mẹ đã tắt chia sẻ lại).
function duCT(d, ban, ma) {
  const f = d.conTen(ID_01, ban);
  if (f.length !== 1 || f[0].id !== ma || f[0].chu !== ME || f[0].link !== 'PRIVATE' || f[0].chiaSe) return false;
  return NGAN.every(n => { const c = d.conTen(f[0].id, n); return c.length === 1 && (c[0].chu !== ME || !c[0].chiaSe); });
}


// ---------- Google Sheet giả ----------
class BangGia {
  constructor() { this.trang = [new TrangGia(this, 'Trang tính1')]; this.kichHoat = []; }
  getId() { return ID_BANG; }
  getSheetByName(t) { return this.trang.find(x => x.ten === t) || null; }
  getSheets() { return this.trang.slice(); }
  insertSheet(t) { const x = new TrangGia(this, t); this.trang.push(x); return x; }
}
class TrangGia {
  // cot: số cột của trang (Sheets thật mặc định 26; trang bị cắt có thể ít hơn); vùng vượt số cột thì ném lỗi như Sheets thật.
  constructor(bang, ten) { this.bang = bang; this.ten = ten; this.o = new Map(); this.kiemO = []; this.dauDong = 0; this.an = []; this.cot = 26; this.themCot = []; }
  getMaxColumns() { return this.cot; }
  insertColumnsAfter(sau, n) {
    assert.ok(sau >= 1 && sau <= this.cot && n >= 1, 'insertColumnsAfter(' + sau + ', ' + n + ') sai');
    const o = new Map();
    for (const [k, v] of this.o) { const [r, c] = k.split(',').map(Number); o.set(r + ',' + (c > sau ? c + n : c), v); }
    this.o = o; this.cot += n; this.themCot.push([sau, n]);
    return this;
  }
  getName() { return this.ten; }
  setName(t) { this.ten = t; return this; }
  getParent() { return this.bang; }
  setFrozenRows(n) { this.dauDong = n; }
  hideColumns(c) { this.an.push(c); }
  lay(r, c) { const v = this.o.get(r + ',' + c); return v === undefined ? '' : v; }
  dat(r, c, v) { this.o.set(r + ',' + c, v); }
  getLastRow() { let n = 0; for (const [k, v] of this.o) if (v !== '') n = Math.max(n, +k.split(',')[0]); return n; }
  getRange(r, c, nr = 1, nc = 1) {
    if (r < 1 || c < 1 || nr < 1 || nc < 1 || c + nc - 1 > this.cot) throw new Error('Exception: The coordinates of the range are outside the dimensions of the sheet.');
    return new VungGia(this, r, c, nr, nc);
  }
  dong(r) { return [1, 2, 3, 4, 5, 6].map(c => this.lay(r, c)); }
}
class VungGia {
  constructor(t, r, c, nr, nc) { Object.assign(this, { t, r, c, nr, nc }); }
  getValues() { const v = []; for (let i = 0; i < this.nr; i++) { const h = []; for (let j = 0; j < this.nc; j++) h.push(this.t.lay(this.r + i, this.c + j)); v.push(h); } return v; }
  getValue() { return this.t.lay(this.r, this.c); }
  setValues(v) {
    assert.strictEqual(v.length, this.nr); v.forEach((h, i) => { assert.strictEqual(h.length, this.nc); h.forEach((x, j) => this.t.dat(this.r + i, this.c + j, x)); });
    return this;
  }
  setValue(x) { this.t.dat(this.r, this.c, x); return this; }
  setNumberFormat(f) { for (let i = 0; i < this.nr; i++) for (let j = 0; j < this.nc; j++) (this.t.dinhDang = this.t.dinhDang || new Map()).set((this.r + i) + ',' + (this.c + j), f); return this; }
  setFontWeight() { return this; }
  setDataValidation(dv) {
    this.t.kiemO.push([this.r, this.c, this.nr]);
    for (let i = 0; i < this.nr; i++) if (this.t.lay(this.r + i, this.c) === '') this.t.dat(this.r + i, this.c, false);
    return this;
  }
}
function scriptApp(bang) {
  return {
    getProjectTriggers: () => bang.kichHoat.map(k => ({ getHandlerFunction: () => k.ham })),
    newTrigger: (ham) => ({ timeBased: () => ({ everyMinutes: (n) => ({ create: () => { bang.kichHoat.push({ ham, phut: n }); } }) }) }),
  };
}
// Dịch vụ Drive nâng cao giả: chỉ có Permissions.create.
function driveNangCao(d) {
  return { Permissions: canh({
    create: (res, id, opt) => {
      assert.deepStrictEqual(Object.keys(res).sort(), ['emailAddress', 'role', 'type']);
      assert.strictEqual(res.role, 'writer'); assert.strictEqual(res.type, 'user');
      d.thuCap++;
      if (d.khongCoTaiKhoan.has(res.emailAddress)) throw new Error('Invalid argument: ' + res.emailAddress);
      const m = d.muc.get(id);
      assert.ok(m && m.loai === 'thu', 'cấp quyền trên mục không phải thư mục');
      d.ghi.push(['quyen', id, res.emailAddress]);
      d.thu.push({ den: res.emailAddress, id, opt: JSON.parse(JSON.stringify(opt)) });
      m.quyen[res.emailAddress.toLowerCase()] = 'EDIT';
      return { id: 'perm-' + d.thu.length };
    },
  }, new Set(['create']), 'Drive.Permissions') };
}

// Google Trang tính giả, chỉ đọc: script chỉ được lấy các trang, tên trang, vùng dữ liệu, giá trị và công thức.
function trangTinhGia(t) {
  const vung = (tr) => canh({
    getNumRows: () => tr.gt.length, getNumColumns: () => (tr.gt[0] || []).length,
    getValues: () => JSON.parse(JSON.stringify(tr.gt)), getFormulas: () => JSON.parse(JSON.stringify(tr.ct)),
  }, new Set(['getNumRows', 'getNumColumns', 'getValues', 'getFormulas']), 'Range');
  return canh({ getSheets: () => t.bang.map(tr => canh({ getName: () => tr.ten, getDataRange: () => vung(tr) }, new Set(['getName', 'getDataRange']), 'Sheet')) },
    new Set(['getSheets']), 'Spreadsheet');
}

// Đồng hồ giả để thử thời gian chờ.
function dongHo() { return { bay: Date.UTC(2026, 10, 22, 11, 0, 0) }; }

function moi(d, o = {}) {
  const dong = [];
  const bang = o.bang || new BangGia();
  const khoa = { nha: 0 };
  const gio = o.gio || dongHo();
  const tinhChat = o.tinhChat || {};      // thuộc tính của script (PropertiesService): mã xác minh đã cất
  d.thu = d.thu || [];
  const NgayGoc = Date;
  function NgayGia(...a) { return a.length ? new NgayGoc(...a) : new NgayGoc(gio.bay); }
  NgayGia.now = () => gio.bay; NgayGia.UTC = NgayGoc.UTC; NgayGia.prototype = NgayGoc.prototype;
  const ctx = {
    DriveApp: d.driveApp(),
    SpreadsheetApp: { openById: (id) => {
      if (id === ID_BANG) return bang;
      const t = d.muc.get(id);
      if (!t || t.mime !== BANG_TINH) throw new Error('Không mở được bảng ' + id);
      return trangTinhGia(t);
    }, newDataValidation: () => ({ requireCheckbox: () => ({ build: () => ({ loai: 'o-kiem' }) }) }) },
    ScriptApp: scriptApp(bang),
    Session: { getEffectiveUser: () => nguoi(o.dangChay === undefined ? ME : o.dangChay), getActiveUser: () => nguoi(o.nguoiMo === undefined ? ME : o.nguoiMo) },
    LockService: { getScriptLock: () => ({ tryLock: () => o.khoa !== false, releaseLock: () => { khoa.nha++; } }) },
    console: { log: (s) => dong.push(String(s)) },
    PropertiesService: { getScriptProperties: () => ({ getProperties: () => Object.assign({}, tinhChat), getProperty: (k) => (k in tinhChat ? tinhChat[k] : null),
      setProperty: (k, v) => { tinhChat[k] = String(v); }, deleteProperty: (k) => { delete tinhChat[k]; } }) },
    ContentService: { createTextOutput: (x) => ({ chu: String(x) }) },
    Date: NgayGia,
    Utilities: {
      formatDate: (t, mui, mau) => { assert.strictEqual(mau, 'yyyy-MM-dd'); return new NgayGoc(t.getTime() + 7 * 3600000).toISOString().slice(0, 10); },
      DigestAlgorithm: { SHA_256: 'SHA_256', MD5: 'MD5' },
      Charset: { UTF_8: 'UTF_8' },
      // Như Apps Script: trả mảng byte có dấu (-128..127)
      computeDigest: (alg, x, cs) => {
        assert.strictEqual(alg, 'SHA_256');
        const buf = typeof x === 'string' ? (assert.strictEqual(cs, 'UTF_8'), Buffer.from(x, 'utf8')) : Buffer.from(x.map(b => (b + 256) % 256));
        return [...crypto.createHash('sha256').update(buf).digest()].map(b => (b > 127 ? b - 256 : b));
      },
    },
  };
  if (o.nangCao !== false) ctx.Drive = driveNangCao(d);
  vm.createContext(ctx);
  vm.runInContext(MA, ctx, { filename: 'chuan-bi-thu-muc.gs' });
  return { ctx, bang, dong, khoa, gio, tinhChat };
}

// Chạy lõi trực tiếp với danh sách dòng cho sẵn.
function cuong(sua) { return Object.assign({ hang: 2, ten: 'Cuong', email: CUONG, thuMuc: ID_CUONG }, sua || {}); }
function loi(d, ds, o = {}) {
  const { ctx } = moi(d, o);
  const cfg = JSON.parse(JSON.stringify(ctx.CAU_HINH));
  if (o.cfg) o.cfg(cfg);
  return JSON.parse(JSON.stringify(ctx.chuanBi_(cfg, ds, o.lam || 0)));
}
function ghiTen(d) { return d.ghi.map(g => g[0] === 'khoa' ? 'khoa:' + d.muc.get(g[1]).ten : g.join(':')); }
function khoaHet(d, id) { assert.strictEqual(d.muc.get(id).chiaSe, false, d.muc.get(id).ten); for (const n of NGAN) assert.strictEqual(d.conTen(id, n)[0].chiaSe, false, n); }
const KHOA_CUONG = NGAN.map(n => ['tao:' + ID_CUONG + ':' + n, 'khoa:' + n]).flat().concat(['khoa:Cuong']);
function coLoi(kq, hang, s) { return kq.loi.concat(kq.dong[hang] ? kq.dong[hang].loi : []).some(x => x.includes(s)); }

function caiXong(d, o) {
  const m = moi(d, o); m.ctx.caiDat();
  m.t = m.bang.getSheetByName('Nhân sự'); m.cd = m.bang.getSheetByName('Cài đặt');
  return m;
}
function batTuDong(m, phut) { m.cd.dat(1, 2, true); m.cd.dat(3, 2, PB); if (phut !== undefined) m.cd.dat(2, 2, phut); }
function sau(m, phut) { m.gio.bay += phut * 60000; m.ctx.chayDinhKy(); return m.t.lay(2, 4); }

const BAI = [];
function bai(ten, fn) { BAI.push([ten, fn]); }

// ---------- cấu hình nằm trong repo ----------
bai('Cấu hình trong repo: tài khoản mẹ, đúng mã 01 và mã thư mục Cuong máy chủ đang đọc, chỉ dòng Cuong, không nhắc 02', () => {
  const ctx = vm.createContext({ console: { log() {} } });
  vm.runInContext(MA, ctx);
  const c = JSON.parse(JSON.stringify(ctx.CAU_HINH));
  assert.strictEqual(c.taiKhoan, ME);
  assert.deepStrictEqual(c.thuMucNhanSu, { id: ID_01, ten: '01_LamViec_NhanSu' });
  assert.deepStrictEqual(c.ngan, NGAN);
  assert.deepStrictEqual(c.banDau, [{ ten: 'Cuong', thuMuc: ID_CUONG }]);
  assert.strictEqual(c.bang, ID_BANG);
  assert.ok(!/02_BaoCao/.test(JSON.stringify(c)));
});

bai('Các ngăn trùng khuôn của máy chủ (drive_nhac.NGAN)', () => {
  const py = fs.readFileSync(path.join(__dirname, '..', '..', 'van-phong', 'thienkhu', 'drive_nhac.py'), 'utf8');
  const m = py.match(/^NGAN = \(([^)]*)\)/m);
  assert.ok(m, 'không thấy NGAN trong drive_nhac.py');
  assert.deepStrictEqual(m[1].split(',').map(s => s.trim().replace(/'/g, '')).filter(Boolean), NGAN);
});

// ---------- lõi ----------
bai('Kiểm trên Drive giống hiện trạng: kế hoạch 3 ngăn + tắt chia sẻ lại + 1 quyền, Drive không đổi', () => {
  const d = giongThat(), truoc = d.anh();
  const kq = loi(d, [cuong()]);
  assert.deepStrictEqual(kq.loi, []);
  const x = kq.dong[2];
  assert.deepStrictEqual(x.loi, []);
  assert.strictEqual(x.viec, 5);
  assert.deepStrictEqual(x.seLam.slice(0, 4), NGAN.map(n => 'tạo Cuong/' + n).concat(['tắt quyền chia sẻ lại của người chỉnh sửa trên Cuong']));
  assert.ok(x.seLam[4].startsWith('cấp quyền Người chỉnh sửa cho ' + CUONG + ' trên Cuong'));
  assert.deepStrictEqual(x.coSan, ['Cuong (' + ID_CUONG + ')']);
  assert.deepStrictEqual(d.ghi, []);
  assert.strictEqual(d.anh(), truoc);
});

bai('Làm dòng Cuong: tạo đúng 3 ngăn trong thư mục Cuong cũ (giữ mã), tắt chia sẻ lại trước khi cấp quyền; 01, NhanvienA, 02 không đổi', () => {
  const d = giongThat();
  const kq = loi(d, [cuong()], { lam: 2 });
  assert.deepStrictEqual(kq.dong[2].loi, []);
  assert.ok(kq.dong[2].kiemLai);
  assert.deepStrictEqual(ghiTen(d), KHOA_CUONG.concat(['quyen:' + ID_CUONG + ':' + CUONG]));
  khoaHet(d, ID_CUONG);
  for (const id of [ID_01, 'id-nhanviena', 'id-02', 'cty']) assert.strictEqual(d.muc.get(id).chiaSe, true, id);
  assert.deepStrictEqual(d.conTen(ID_01, 'Cuong').map(x => x.id), [ID_CUONG]);
  assert.strictEqual(d.quyenCua(d.muc.get(ID_CUONG), CUONG), 'EDIT');
  for (const id of [ID_01, 'id-nhanviena', 'id-02', 'cty']) assert.strictEqual(d.quyenCua(d.muc.get(id), CUONG), 'NONE', id);
});

bai('Làm dòng Cuong chưa có Gmail: chỉ tạo 3 ngăn, không cấp quyền cho ai (bản 6: có họ tên thì báo điền Gmail chuẩn vào bảng, ' +
  'chưa cấp; không họ tên thì không tạo ngăn)', () => {
  const d = giongThat();
  const kq = loi(d, [cuong({ email: '', hoTen: HT_CUONG })], { lam: 2 });
  assert.deepStrictEqual(kq.dong[2].loi, []);
  assert.deepStrictEqual(ghiTen(d), KHOA_CUONG);
  assert.strictEqual(kq.dong[2].ghiO.email, X_CUONG);
  assert.ok(kq.dong[2].kiemLai, JSON.stringify(kq.dong[2].canhBao));
  const d2 = giongThat();
  const kq2 = loi(d2, [cuong({ email: '' })], { lam: 2 });
  assert.deepStrictEqual(kq2.dong[2].loi, []);
  assert.deepStrictEqual(ghiTen(d2), ['khoa:Cuong']);
  assert.ok(kq2.dong[2].choHoTen);
});

bai('Làm lại lần hai: không tạo trùng, không cấp lại', () => {
  const d = giongThat();
  loi(d, [cuong()], { lam: 2 });
  const n = d.ghi.length, anh = d.anh();
  const kq = loi(d, [cuong()], { lam: 2 });
  assert.deepStrictEqual(kq.dong[2].daLam, []);
  assert.strictEqual(d.ghi.length, n);
  assert.strictEqual(d.anh(), anh);
  assert.strictEqual(loi(d, [cuong()]).dong[2].viec, 0);
});

bai('Chỉ làm dòng được chọn; dòng khác chỉ kiểm', () => {
  const d = giongThat();
  const kq = loi(d, [cuong(), { hang: 3, ten: 'BanMoi', email: 'moi@gmail.com', thuMuc: '' }], { lam: 3 });
  assert.deepStrictEqual(kq.dong[3].loi, []);
  assert.ok(d.ghi.every(g => g[1] !== ID_CUONG), 'không được đụng Cuong');
  const ban = d.conTen(ID_01, 'BanMoi');
  assert.strictEqual(ban.length, 1);
  assert.strictEqual(kq.dong[3].maMoi, ban[0].id);
  for (const n of NGAN) assert.strictEqual(d.conTen(ban[0].id, n).length, 1);
  assert.strictEqual(d.quyenCua(d.muc.get(ban[0].id), 'moi@gmail.com'), 'EDIT');
  khoaHet(d, ban[0].id);
  // bàn mới: tắt chia sẻ lại ngay sau khi tạo từng thư mục, trước khi cấp quyền
  assert.deepStrictEqual(ghiTen(d).map(g => g.split(':')[0]), ['tao', 'khoa', 'tao', 'khoa', 'tao', 'khoa', 'tao', 'khoa', 'quyen']);
  assert.strictEqual(kq.dong[2].viec, 5);
});

bai('Đã có một phần: chỉ tạo ngăn còn thiếu; ngăn trong Thùng rác không tính, không khôi phục', () => {
  const d = giongThat(d => { d.thuMuc('1_DangLam', ID_CUONG); d.thuMuc('2_ChoDuyet', ID_CUONG, { id: 'rac', rac: true }); });
  loi(d, [cuong()], { lam: 2 });
  assert.deepStrictEqual(d.ghi.filter(g => g[0] === 'tao').map(g => g[2]), ['2_ChoDuyet', '3_DaXong']);
  assert.ok(d.muc.get('rac').rac);
});

bai('Đang là Người xem: nâng lên Người chỉnh sửa; người khác giữ nguyên quyền, chỉ được báo', () => {
  const d = giongThat(d => { const m = d.muc.get(ID_CUONG); m.quyen[CUONG] = 'VIEW'; m.quyen['ketoan@gmail.com'] = 'VIEW'; });
  const kq = loi(d, [cuong()], { lam: 2 });
  assert.deepStrictEqual(kq.dong[2].loi, []);
  assert.strictEqual(d.muc.get(ID_CUONG).quyen[CUONG], 'EDIT');
  assert.strictEqual(d.muc.get(ID_CUONG).quyen['ketoan@gmail.com'], 'VIEW');
  assert.ok(kq.dong[2].canhBao.some(s => s.includes('ketoan@gmail.com')));
});

function dungKhongGhi(d, ds, o, mau, hang = 2) {
  const truoc = d.anh();
  for (const lam of [0, hang]) {
    const kq = loi(d, ds, Object.assign({}, o, { lam }));
    assert.ok(coLoi(kq, hang, mau), 'thiếu lỗi "' + mau + '": ' + JSON.stringify(kq.loi.concat((kq.dong[hang] || {}).loi || [])));
    assert.deepStrictEqual((kq.dong[hang] || { daLam: [] }).daLam, []);
  }
  assert.deepStrictEqual(d.ghi, []);
  assert.strictEqual(d.anh(), truoc);
}

bai('Gmail sai dạng, trùng tài khoản mẹ, một Gmail cho hai dòng; hai dòng trùng tên bàn: dừng', () => {
  dungKhongGhi(giongThat(), [cuong({ email: 'cuong@' })], {}, 'sai dạng');
  dungKhongGhi(giongThat(), [cuong({ email: ME })], {}, 'trùng tài khoản mẹ');
  dungKhongGhi(giongThat(), [cuong(), { hang: 3, ten: 'NhanvienA', email: CUONG.toUpperCase(), thuMuc: '' }], {}, 'Gmail trùng với dòng 3');
  dungKhongGhi(giongThat(), [cuong(), { hang: 3, ten: 'Cường', email: '', thuMuc: '' }], {}, 'Tên bàn trùng với dòng 3');
});

bai('Tên bàn có ký tự cấm: dừng', () => {
  dungKhongGhi(giongThat(), [cuong({ ten: 'Cuong/1', thuMuc: '' })], {}, 'Tên bàn không hợp lệ');
});

bai('Chạy bằng tài khoản khác hay không rõ: dừng, không mở thư mục nào', () => {
  dungKhongGhi(giongThat(), [cuong()], { dangChay: CUONG }, 'phải chạy bằng ' + ME);
  dungKhongGhi(giongThat(), [cuong()], { dangChay: '' }, 'tài khoản không rõ');
});

bai('Mã 01 sai, sai tên, không thuộc tài khoản mẹ, chia sẻ bằng link: dừng', () => {
  dungKhongGhi(giongThat(), [cuong()], { cfg: c => { c.thuMucNhanSu.id = 'khong-co'; } }, 'Không mở được thư mục nhân sự');
  dungKhongGhi(giongThat(), [cuong()], { cfg: c => { c.thuMucNhanSu.id = 'id-02'; } }, 'không phải "01_LamViec_NhanSu"');
  dungKhongGhi(giongThat(d => { d.muc.get(ID_01).chu = 'nguoila@gmail.com'; }), [cuong()], {}, 'thuộc nguoila@gmail.com');
  dungKhongGhi(giongThat(d => { d.muc.get(ID_01).link = 'ANYONE_WITH_LINK'; }), [cuong()], {}, 'chia sẻ bằng đường liên kết');
});

bai('Hai thư mục Cuong, thư mục gần giống ("Cường", "cuong"), tệp hay lối tắt tên Cuong trong 01: dừng', () => {
  dungKhongGhi(giongThat(d => d.thuMuc('Cuong', ID_01)), [cuong()], {}, 'Có 2 thư mục "Cuong"');
  dungKhongGhi(giongThat(d => d.thuMuc('Cường', ID_01)), [cuong()], {}, 'tên gần giống');
  dungKhongGhi(giongThat(d => d.thuMuc('cuong', ID_01)), [cuong()], {}, 'tên gần giống');
  dungKhongGhi(giongThat(d => d.tep('Cuong', ID_01)), [cuong()], {}, 'tệp hay lối tắt');
});

bai('Bàn mới có thư mục tên gần giống: không tạo thư mục mới', () => {
  dungKhongGhi(giongThat(d => d.thuMuc('Ban Moi', ID_01)), [{ hang: 2, ten: 'BanMoi', email: 'moi@gmail.com', thuMuc: '' }], {}, 'tên gần giống');
});

bai('Mã thư mục Cuong không khớp, hay thư mục Cuong đã đổi tên/vào Thùng rác: dừng, không tạo thư mục thay', () => {
  dungKhongGhi(giongThat(), [cuong({ thuMuc: 'ma-khac' })], {}, 'bảng ghi ma-khac');
  dungKhongGhi(giongThat(d => { d.muc.get(ID_CUONG).ten = 'Cuong_cu'; }), [cuong()], {}, 'Script không tạo thư mục mới thay');
  dungKhongGhi(giongThat(d => { d.muc.get(ID_CUONG).rac = true; }), [cuong()], {}, 'Script không tạo thư mục mới thay');
});

bai('Thư mục Cuong do người khác sở hữu hay chia sẻ bằng link: dừng', () => {
  dungKhongGhi(giongThat(d => { d.muc.get(ID_CUONG).chu = CUONG; }), [cuong()], {}, 'không thuộc công ty');
  dungKhongGhi(giongThat(d => { d.muc.get(ID_CUONG).link = 'ANYONE_WITH_LINK'; }), [cuong()], {}, 'thư mục bàn Cuong đang chia sẻ bằng đường liên kết');
});

bai('Phạm vi: Gmail Cuong đã có quyền trên 01, trên Công ty, hay trên thư mục NhanvienA: dừng, không gỡ', () => {
  dungKhongGhi(giongThat(d => { d.muc.get(ID_01).quyen[CUONG] = 'VIEW'; }), [cuong()], {}, 'thấy mọi bàn');
  dungKhongGhi(giongThat(d => { d.muc.get('cty').quyen[CUONG] = 'EDIT'; }), [cuong()], {}, 'thấy mọi bàn');
  dungKhongGhi(giongThat(d => { d.muc.get('id-nhanviena').quyen[CUONG] = 'VIEW'; }), [cuong()], {}, 'của bàn khác');
});

bai('Hai ngăn cùng tên hay ngăn tên gần giống: dừng', () => {
  dungKhongGhi(giongThat(d => { d.thuMuc('2_ChoDuyet', ID_CUONG); d.thuMuc('2_ChoDuyet', ID_CUONG); }), [cuong()], {}, 'ngăn "2_ChoDuyet"');
  dungKhongGhi(giongThat(d => d.thuMuc('1_Dang Lam', ID_CUONG)), [cuong()], {}, 'ngăn tên gần giống "1_DangLam"');
});

bai('Lỗi ở một dòng không chặn dòng khác', () => {
  const d = giongThat();
  const kq = loi(d, [cuong(), { hang: 3, ten: 'X', email: 'sai', thuMuc: '' }], { lam: 2 });
  assert.deepStrictEqual(kq.dong[2].loi, []);
  assert.ok(kq.dong[3].loi.length);
  assert.deepStrictEqual(ghiTen(d), KHOA_CUONG.concat(['quyen:' + ID_CUONG + ':' + CUONG]));
});

bai('Cấp quyền hỏng giữa chừng: báo việc đã làm, làm lại không tạo trùng', () => {
  const d = giongThat();
  d.khongCoTaiKhoan.add(CUONG);
  const kq = loi(d, [cuong()], { lam: 2 });
  assert.ok(coLoi(kq, 2, 'Dừng giữa chừng'));
  assert.strictEqual(kq.dong[2].daLam.length, 4);
  khoaHet(d, ID_CUONG);
  d.khongCoTaiKhoan.clear();
  const lai = loi(d, [cuong()], { lam: 2 });
  assert.deepStrictEqual(lai.dong[2].loi, []);
  assert.deepStrictEqual(lai.dong[2].daLam.map(s => s.split(' ')[0] + ' ' + s.split(' ')[1]), ['đã cấp']);
  for (const n of NGAN) assert.strictEqual(d.conTen(ID_CUONG, n).length, 1, n);
});


// ---------- bảng điều khiển và chạy định kỳ ----------
bai('caiDat: trang Nhân sự + dòng Cuong có mã, trang Cài đặt (tự động TẮT, chờ 10 phút), trang Thu hồi, một trình kích hoạt 10 phút; không ghi lên Drive', () => {
  const d = giongThat(), truoc = d.anh();
  const { bang, t, cd, khoa } = caiXong(d);
  assert.deepStrictEqual(bang.trang.map(x => x.ten), ['Nhân sự', 'Cài đặt', 'Thu hồi']);
  const th = bang.getSheetByName('Thu hồi');
  assert.deepStrictEqual(th.dong(1), ['Bàn', 'Gmail thu hồi', 'Gõ lại Gmail để xác nhận', 'Trạng thái', 'Lúc kiểm', 'Dấu (máy dùng)']);
  assert.deepStrictEqual([th.dauDong, th.an, th.getLastRow()], [1, [6], 1]);
  assert.strictEqual(t.dauDong, 1);
  assert.deepStrictEqual(t.dong(1).concat([t.lay(1, 7)]), COT7);
  assert.deepStrictEqual(t.an, [6]);
  assert.deepStrictEqual(t.dong(2).slice(0, 3), ['Cuong', '', ID_CUONG]);
  // bản 6: dòng Cuong chưa có họ và tên, ô Gmail trống: không tạo ngăn, không chia sẻ; chỉ tắt chia sẻ lại (QĐ-17)
  assert.ok(t.lay(2, 4).startsWith('CHỜ HỌ VÀ TÊN: thiếu họ và tên; nhập cột Họ và tên (hoặc gõ Gmail tay) để script tạo thư mục và chia sẻ. ' +
    'CHỜ (tự động đang tắt). Khi bật sẽ: tắt quyền chia sẻ lại của người chỉnh sửa trên Cuong.'), t.lay(2, 4));
  assert.ok(!t.lay(2, 4).includes('tạo Cuong/'), t.lay(2, 4));
  assert.strictEqual(Object.prototype.toString.call(t.lay(2, 5)), '[object Date]');
  assert.deepStrictEqual([cd.lay(1, 1), cd.lay(1, 2), cd.lay(2, 1), cd.lay(2, 2)], ['Tự động thực hiện', false, 'Chờ trước khi làm (phút)', 10]);
  assert.deepStrictEqual([cd.lay(3, 1), cd.lay(3, 2)], ['Duyệt phiên bản script', '']);
  assert.ok(cd.lay(3, 3).startsWith('Phiên bản ' + PB + ' chưa được duyệt nên chưa ghi gì lên Drive. Gõ ' + PB + ' vào ô B3 để duyệt. Khi duyệt và bật Tự động thực hiện, ' +
    'script sẽ: Nhân sự dòng 2 (Cuong): tắt quyền chia sẻ lại của người chỉnh sửa trên Cuong'), cd.lay(3, 3));
  assert.deepStrictEqual(cd.kiemO, [[1, 2, 1]]);
  assert.deepStrictEqual(bang.kichHoat, [{ ham: 'chayDinhKy', phut: 10 }]);
  assert.strictEqual(khoa.nha, 1);
  assert.deepStrictEqual(d.ghi, []);
  assert.strictEqual(d.anh(), truoc);
});

bai('caiDat chạy lại: không thêm dòng, trang, trình kích hoạt; giữ cài đặt người điều hành đã đổi', () => {
  const d = giongThat();
  const m = caiXong(d);
  batTuDong(m, 5);
  m.ctx.caiDat();
  assert.deepStrictEqual(JSON.parse(JSON.stringify(m.ctx.docBang_(m.t).map(b => b.ten))), ['Cuong']);
  assert.strictEqual(m.bang.kichHoat.length, 1);
  assert.strictEqual(m.bang.trang.length, 3);
  assert.strictEqual(m.bang.getSheetByName('Thu hồi').getLastRow(), 1);
  assert.deepStrictEqual([m.cd.lay(1, 2), m.cd.lay(2, 2), m.cd.lay(3, 2)], [true, 5, PB]);
  assert.strictEqual(m.t.lay(1, 7), 'Họ và tên');
});

bai('caiDat bằng tài khoản khác: dừng, không dựng gì', () => {
  const d = giongThat();
  const m = moi(d, { dangChay: CUONG });
  assert.throws(() => m.ctx.caiDat(), /phải chạy bằng/);
  assert.strictEqual(m.bang.trang[0].getLastRow(), 0);
  assert.deepStrictEqual(m.bang.kichHoat, []);
});

bai('caiDat gặp trang Nhân sự có tiêu đề khác: không sửa bảng', () => {
  const d = giongThat();
  const bang = new BangGia();
  const t = bang.insertSheet('Nhân sự');
  t.dat(1, 1, 'Cột khác');
  const m = moi(d, { bang });
  assert.throws(() => m.ctx.caiDat(), /tiêu đề khác/);
  assert.strictEqual(t.getLastRow(), 1);
  assert.deepStrictEqual(bang.kichHoat, []);
});

bai('Tự động TẮT: chạy định kỳ bao lâu cũng không ghi lên Drive, chỉ ghi kế hoạch', () => {
  const d = giongThat();
  const m = caiXong(d);
  m.t.dat(2, 2, CUONG);
  for (let i = 0; i < 5; i++) sau(m, 30);
  assert.deepStrictEqual(d.ghi, []);
  assert.ok(m.t.lay(2, 4).startsWith('CHỜ (tự động đang tắt). Khi bật sẽ:'), m.t.lay(2, 4));
  assert.ok(m.t.lay(2, 4).includes('cấp quyền Người chỉnh sửa cho ' + CUONG));
});

bai('Ô tự động không phải dấu kiểm (chữ "TRUE", "có", 1): vẫn coi là TẮT', () => {
  for (const x of ['TRUE', 'có', 1]) {
    const d = giongThat();
    const m = caiXong(d);
    m.cd.dat(1, 2, x); m.cd.dat(2, 2, 0);
    m.t.dat(2, 2, CUONG);
    assert.ok(sau(m, 60).startsWith('CHỜ (tự động đang tắt)'), x + ': ' + m.t.lay(2, 4));
    assert.deepStrictEqual(d.ghi, []);
  }
});

bai('Tự động BẬT, dòng Cuong chưa Gmail (có họ và tên): chờ đủ 10 phút rồi tạo 3 ngăn và tự điền Gmail, không cấp cùng lượt; ' +
  'thêm 10 phút mới cấp; lượt sau báo ĐỦ', () => {
  const d = giongThat();
  const m = caiXong(d);
  batTuDong(m);
  m.t.dat(2, 7, HT_CUONG);
  assert.ok(sau(m, 0).startsWith('ĐÃ NHẬN. Khoảng 10 phút nữa'), m.t.lay(2, 4));
  assert.ok(sau(m, 9).startsWith('ĐÃ NHẬN. Khoảng 1 phút nữa'), m.t.lay(2, 4));
  assert.deepStrictEqual(d.ghi, []);
  assert.ok(sau(m, 1).startsWith('ĐÃ LÀM: đã tạo Cuong/1_DangLam'), m.t.lay(2, 4));
  assert.ok(m.t.lay(2, 4).includes('đã tắt chia sẻ lại của người chỉnh sửa trên Cuong'), m.t.lay(2, 4));
  assert.ok(m.t.lay(2, 4).includes('đã điền ' + X_CUONG), m.t.lay(2, 4));
  assert.deepStrictEqual(ghiTen(d), KHOA_CUONG);
  assert.strictEqual(m.t.lay(2, 2), X_CUONG);
  assert.ok(sau(m, 10).startsWith('ĐÃ LÀM: đã cấp quyền Người chỉnh sửa cho ' + X_CUONG + ' trên Cuong.'), m.t.lay(2, 4));
  assert.ok(sau(m, 10).startsWith('ĐỦ: Cuong (' + ID_CUONG + '); Cuong/1_DangLam; Cuong/2_ChoDuyet; Cuong/3_DaXong'), m.t.lay(2, 4));
  assert.deepStrictEqual(ghiTen(d), KHOA_CUONG.concat(['quyen:' + ID_CUONG + ':' + X_CUONG]));
  assert.strictEqual(m.t.lay(2, 3), ID_CUONG);
});

bai('Đưa Gmail vào danh sách (bàn đã đủ cấu trúc): vẫn ĐỦ trong lúc chờ 10 phút rồi cấp quyền; thư báo của Google kèm hướng dẫn thêm lối tắt', () => {
  const d = giongV6();
  const m = caiXong(d);
  batTuDong(m, 10);
  sau(m, 0); sau(m, 10);
  assert.deepStrictEqual(d.ghi, []);
  m.t.dat(2, 2, CUONG);
  // bản 6 (QĐ-8): cấu trúc đủ thì trạng thái vẫn bắt đầu bằng ĐỦ, việc Gmail nằm trong đoạn Gmail
  assert.ok(sau(m, 0).startsWith('ĐỦ: Cuong (' + ID_CUONG + ')'), m.t.lay(2, 4));
  assert.ok(m.t.lay(2, 4).includes(' Gmail: khoảng 10 phút nữa, nếu dòng này không đổi, sẽ cấp quyền Người chỉnh sửa cho ' + CUONG + ' trên Cuong'), m.t.lay(2, 4));
  assert.deepStrictEqual(d.ghi, []);
  assert.ok(sau(m, 10).startsWith('ĐÃ LÀM: đã cấp quyền Người chỉnh sửa cho ' + CUONG + ' trên Cuong.'), m.t.lay(2, 4));
  assert.deepStrictEqual(d.ghi, [['quyen', ID_CUONG, CUONG]]);
  assert.strictEqual(d.thu.length, 1);
  assert.strictEqual(d.thu[0].opt.sendNotificationEmail, true);
  assert.ok(/Thêm lối tắt/.test(d.thu[0].opt.emailMessage) && /Google Drive for desktop/.test(d.thu[0].opt.emailMessage) && /"Cuong"/.test(d.thu[0].opt.emailMessage));
  assert.strictEqual(d.quyenCua(d.muc.get(ID_CUONG), CUONG), 'EDIT');
  for (const id of [ID_01, 'id-nhanviena', 'id-02', 'cty', ID_BANG]) assert.strictEqual(d.quyenCua(d.muc.get(id), CUONG), 'NONE', id);
});

bai('Sửa Gmail gõ nhầm trong lúc chờ: tính lại từ đầu, chỉ cấp cho Gmail cuối cùng', () => {
  const d = giongThat();
  const m = caiXong(d);
  batTuDong(m, 10);
  m.t.dat(2, 2, 'cuong.th@gmail.com');
  sau(m, 0); sau(m, 6);
  m.t.dat(2, 2, CUONG);
  assert.ok(sau(m, 6).startsWith('ĐÃ NHẬN. Khoảng 10 phút nữa'), m.t.lay(2, 4));
  assert.deepStrictEqual(d.ghi, []);
  sau(m, 10);
  assert.deepStrictEqual(d.ghi.filter(g => g[0] === 'quyen'), [['quyen', ID_CUONG, CUONG]]);
});

bai('Không có dịch vụ Drive nâng cao: vẫn cấp quyền bằng addEditor (thư mặc định của Google)', () => {
  const d = giongThat();
  const m = caiXong(d, { nangCao: false });
  batTuDong(m, 0);
  m.t.dat(2, 2, CUONG);
  sau(m, 0);
  assert.deepStrictEqual(d.ghi.filter(g => g[0] === 'quyen'), [['quyen', ID_CUONG, CUONG]]);
  assert.strictEqual(d.thu.length, 0);
});

bai('Thêm bàn mới bằng một dòng (tên + Gmail): tạo bàn, 3 ngăn, cấp quyền, tự điền mã thư mục; lượt sau ĐỦ', () => {
  const d = giongThat();
  const m = caiXong(d);
  batTuDong(m, 0);
  m.t.dat(3, 1, 'BanMoi'); m.t.dat(3, 2, 'moi@gmail.com');
  sau(m, 0);
  const ban = d.conTen(ID_01, 'BanMoi');
  assert.strictEqual(ban.length, 1);
  assert.strictEqual(m.t.lay(3, 3), ban[0].id);
  for (const n of NGAN) assert.strictEqual(d.conTen(ban[0].id, n).length, 1);
  assert.strictEqual(d.quyenCua(d.muc.get(ban[0].id), 'moi@gmail.com'), 'EDIT');
  assert.ok(m.t.lay(3, 4).startsWith('ĐÃ LÀM: đã tạo BanMoi (' + ban[0].id + ')'), m.t.lay(3, 4));
  const n = d.ghi.length;
  sau(m, 10);
  assert.ok(m.t.lay(3, 4).startsWith('ĐỦ'), m.t.lay(3, 4));
  assert.strictEqual(d.ghi.length, n);
  assert.strictEqual(d.quyenCua(d.muc.get(ID_CUONG), 'moi@gmail.com'), 'NONE');
});

bai('Dòng có lỗi (Gmail sai, Gmail đã thấy bàn khác): tự động bật vẫn không ghi gì, báo LỖI', () => {
  const d = giongThat(d => { d.muc.get('id-nhanviena').quyen['x@gmail.com'] = 'VIEW'; });
  const m = caiXong(d);
  batTuDong(m, 0);
  m.t.dat(2, 2, 'cuong@');
  m.t.dat(3, 1, 'BanMoi'); m.t.dat(3, 2, 'x@gmail.com');
  sau(m, 0); sau(m, 30);
  assert.deepStrictEqual(d.ghi, []);
  assert.ok(m.t.lay(2, 4).startsWith('LỖI: Gmail sai dạng'), m.t.lay(2, 4));
  assert.ok(m.t.lay(3, 4).startsWith('LỖI: Phạm vi: x@gmail.com'), m.t.lay(3, 4));
});

bai('Bảng điều khiển chia sẻ cho người khác hay bằng link: không tự làm gì', () => {
  for (const sua0 of [x => { x.quyen['nguoila@gmail.com'] = 'EDIT'; }, x => { x.link = 'ANYONE_WITH_LINK'; }]) {
    const d = giongThat(d => sua0(d.muc.get(ID_BANG)));
    const m = caiXong(d);
    batTuDong(m, 0);
    m.t.dat(2, 2, CUONG);
    assert.ok(sau(m, 0).startsWith('CHỜ: Bảng điều khiển đang chia sẻ'), m.t.lay(2, 4));
    sau(m, 60);
    assert.deepStrictEqual(d.ghi, []);
  }
});

bai('Chạy bằng tài khoản khác: LỖI CHUNG, không ghi lên Drive', () => {
  const d = giongThat();
  const m = caiXong(d);
  batTuDong(m, 0);
  const m2 = moi(d, { bang: m.bang, dangChay: CUONG });
  m2.ctx.chayDinhKy();
  assert.ok(m.t.lay(2, 4).startsWith('LỖI CHUNG'), m.t.lay(2, 4));
  assert.deepStrictEqual(d.ghi, []);
});

bai('Đang có lượt chạy khác: lượt này bỏ qua, không đổi gì', () => {
  const d = giongThat();
  const m = caiXong(d);
  batTuDong(m, 0);
  const truoc = m.t.lay(2, 4);
  const m2 = moi(d, { bang: m.bang, khoa: false });
  m2.ctx.chayDinhKy();
  assert.strictEqual(m.t.lay(2, 4), truoc);
  assert.deepStrictEqual(d.ghi, []);
});

bai('Bỏ Gmail khỏi danh sách hay xoá dòng: script không gỡ quyền nào', () => {
  const d = giongThat();
  const m = caiXong(d);
  batTuDong(m, 0);
  m.t.dat(2, 2, CUONG);
  sau(m, 0);
  const anh = d.anh(), n = d.ghi.length;
  m.t.dat(2, 2, '');
  sau(m, 30);
  assert.strictEqual(d.anh(), anh);
  assert.strictEqual(d.ghi.length, n);
  assert.ok(m.t.lay(2, 4).includes('còn chia sẻ cho ' + CUONG), m.t.lay(2, 4));
});

bai('Dấu máy dùng hỏng hay bị sửa tay: coi như dòng mới, chờ lại từ đầu', () => {
  const d = giongThat();
  const m = caiXong(d);
  batTuDong(m, 10);
  m.t.dat(2, 2, CUONG);                                                 // bản 6: dòng có Gmail nên không vướng "CHỜ HỌ VÀ TÊN"
  m.t.dat(2, 6, '{không phải json');
  assert.ok(sau(m, 0).startsWith('ĐÃ NHẬN. Khoảng 10 phút nữa'), m.t.lay(2, 4));
  assert.deepStrictEqual(d.ghi, []);
});

bai('Số phút chờ sai (chữ, âm, quá 1 ngày): dùng 10 phút', () => {
  for (const x of ['abc', -5, 99999, '']) {
    const d = giongThat();
    const m = caiXong(d);
    batTuDong(m, x);
    m.t.dat(2, 2, CUONG);                                               // bản 6: dòng có Gmail nên không vướng "CHỜ HỌ VÀ TÊN"
    assert.ok(sau(m, 0).startsWith('ĐÃ NHẬN. Khoảng 10 phút nữa'), x + ': ' + m.t.lay(2, 4));
  }
});


// ---------- trang Thu hồi ----------
const NGHI = 'nghi.viec@gmail.com';
const LUU = '_LuuTru_NghiViec';
// Bàn Cuong đủ ngăn, đã tắt chia sẻ lại; NGHI là Người chỉnh sửa. Trong bàn: 2 tệp NGHI sở hữu (một trong thư mục con NGHI tạo),
// một tệp của công ty, một lối tắt và một tệp trong Thùng rác của NGHI (hai thứ này không chép).
function giongNghi(sua) {
  return giongThat(d => {
    const c = d.muc.get(ID_CUONG); c.chiaSe = false; c.quyen[NGHI] = 'EDIT';
    const ng = {};
    for (const n of NGAN) ng[n] = d.thuMuc(n, ID_CUONG, { chiaSe: false });
    d.tep('BG_KhachA_2026-11-20.docx', ng['1_DangLam'], { id: 'tep-bg-khacha-01', chu: NGHI, moTa: 'của nhân sự' });
    d.tep('Mau_congty.docx', ng['1_DangLam'], { id: 'tep-mau-congty-01' });
    d.tep('Loi tat', ng['1_DangLam'], { id: 'tep-loitat-0001', chu: NGHI, mime: LOI_TAT });
    d.tep('Cu.xlsx', ng['1_DangLam'], { id: 'tep-trongrac-001', chu: NGHI, rac: true });
    const con = d.thuMuc('Con', ng['3_DaXong'], { id: 'thu-muc-con-nghi', chu: NGHI });
    d.tep('HD_KhachB_2026-11-21.pdf', con, { id: 'tep-hd-khachb-01', chu: NGHI });
    if (sua) sua(d);
  });
}
function thuHoiXong(d, o) {
  const m = caiXong(d, o);
  m.th = m.bang.getSheetByName('Thu hồi');
  return m;
}
function dongTh(m, ten, email, xn, h = 2) { m.th.dat(h, 1, ten); m.th.dat(h, 2, email); m.th.dat(h, 3, xn); }
function ttTh(m, h = 2) { return m.th.lay(h, 4); }
function goc(d) { return ['tep-bg-khacha-01', 'tep-mau-congty-01', 'tep-loitat-0001', 'tep-trongrac-001', 'tep-hd-khachb-01'].map(id => JSON.stringify(d.muc.get(id))).join(); }
function banLuu(d) {
  const l = d.conTen(ID_01, LUU), r = [];
  if (!l.length) return r;
  const di = (id, duong) => {
    for (const x of d.con(id, 'tep')) r.push([duong + x.ten, x.chu, x.moTa.split(' (')[0]]);
    for (const x of d.con(id, 'thu')) di(x.id, duong + x.ten + '/');
  };
  di(l[0].id, '');
  return r.sort();
}

bai('Thu hồi, tự động TẮT: chỉ ghi kế hoạch (gỡ quyền + chép 2 tệp của họ), Drive không đổi', () => {
  const d = giongNghi(), truoc = d.anh();
  const m = thuHoiXong(d);
  dongTh(m, 'Cuong', NGHI, NGHI);
  sau(m, 30);
  assert.ok(ttTh(m).startsWith('CHỜ (tự động đang tắt). Khi bật sẽ: gỡ quyền Người chỉnh sửa của ' + NGHI + ' trên Cuong; chép 2 tệp do ' + NGHI +
    ' sở hữu trong Cuong vào 01_LamViec_NhanSu/' + LUU + '/Cuong - ' + NGHI), ttTh(m));
  assert.ok(ttTh(m).includes('Tệp gốc vẫn thuộc ' + NGHI) && ttTh(m).includes('sở hữu 1 thư mục con'), ttTh(m));
  assert.deepStrictEqual(d.ghi, []);
  assert.strictEqual(d.anh(), truoc);
});

bai('Thu hồi thiếu hay gõ lại sai xác nhận, Gmail còn ở trang Nhân sự, tài khoản mẹ, Gmail sai, bàn không có hay gõ sai tên, dòng trùng: LỖI, không ghi gì', () => {
  const ca = [
    [['Cuong', NGHI, ''], 'chưa gõ lại đúng'],
    [['Cuong', NGHI, 'nghi.vie@gmail.com'], 'chưa gõ lại đúng'],
    [['Cuong', ME, ME], 'Không thu hồi tài khoản mẹ'],
    [['Cuong', 'nghi@', 'nghi@'], 'sai dạng'],
    [['Cường', NGHI, NGHI], 'Không có thư mục bàn "Cường"'],
    [['BanKhac', NGHI, NGHI], 'Không có thư mục bàn'],
  ];
  for (const [r, mau] of ca) {
    const d = giongNghi(), truoc = d.anh();
    const m = thuHoiXong(d);
    batTuDong(m, 0);
    dongTh(m, ...r);
    sau(m, 0); sau(m, 30);
    assert.ok(ttTh(m).startsWith('LỖI: ') && ttTh(m).includes(mau) && ttTh(m).includes('Lượt này không ghi gì lên Drive.'), r + ': ' + ttTh(m));
    assert.deepStrictEqual(d.ghi, [], r);
    assert.strictEqual(d.anh(), truoc, r);
  }
  const d = giongNghi(), truoc = d.anh();
  const m = thuHoiXong(d);
  batTuDong(m, 0);
  m.t.dat(2, 2, NGHI);
  dongTh(m, 'Cuong', NGHI, NGHI);
  dongTh(m, 'Cuong', NGHI.toUpperCase(), NGHI, 3);
  sau(m, 0); sau(m, 30);
  assert.ok(ttTh(m).includes('vẫn có ở trang Nhân sự (dòng 2)'), ttTh(m));
  m.t.dat(2, 2, '');
  sau(m, 30);
  assert.ok(ttTh(m).includes('Trùng với dòng 3') && ttTh(m, 3).includes('Trùng với dòng 2'), ttTh(m));
  assert.deepStrictEqual(d.ghi, []);
  assert.strictEqual(d.anh(), truoc);
});

bai('Gmail có quyền trên 01 (thấy mọi bàn): LỖI, không gỡ ở thư mục chung', () => {
  const d = giongNghi(x => { x.muc.get(ID_01).quyen[NGHI] = 'VIEW'; }), truoc = d.anh();
  const m = thuHoiXong(d);
  batTuDong(m, 0);
  dongTh(m, 'Cuong', NGHI, NGHI);
  sau(m, 0);
  assert.ok(ttTh(m).startsWith('LỖI: ' + NGHI + ' có quyền trên 01_LamViec_NhanSu'), ttTh(m));
  assert.deepStrictEqual(d.ghi, []);
  assert.strictEqual(d.anh(), truoc);
});

bai('Thu hồi đủ điều kiện: chờ 10 phút, gỡ đúng quyền trên Cuong, chép 2 tệp của họ vào bản lưu công ty, kiểm cỡ; tệp gốc giữ nguyên; ' +
  'báo ĐÃ CHÉP ĐỦ kèm giới hạn (tệp đã xoá trước, chủ tệp gốc), thôi đọc Drive', () => {
  const d = giongNghi();
  const m = thuHoiXong(d);
  batTuDong(m, 10);
  dongTh(m, 'Cuong', ' ' + NGHI.toUpperCase(), NGHI);
  const g0 = goc(d), th0 = JSON.stringify(d.muc.get('id-nhanviena'));
  assert.ok(sau(m, 0).startsWith('ĐỦ'), m.t.lay(2, 4));
  assert.ok(ttTh(m).startsWith('ĐÃ NHẬN. Khoảng 10 phút nữa, nếu dòng này không đổi, sẽ: gỡ quyền Người chỉnh sửa của ' + NGHI), ttTh(m));
  sau(m, 9);
  assert.deepStrictEqual(d.ghi, []);
  sau(m, 1);
  assert.ok(ttTh(m).startsWith('ĐÃ THU HỒI, ĐÃ CHÉP ĐỦ VÀ XÁC MINH NỘI DUNG: đã gỡ quyền Người chỉnh sửa của ' + NGHI + ' trên Cuong; đã chép 2/2 tệp do ' + NGHI +
    ' sở hữu vào 01_LamViec_NhanSu/' + LUU + '/Cuong - ' + NGHI + ' (2 tệp đã xác minh nội dung); ' + NGHI + ' không còn quyền trên Cuong; 2/2 tệp ' + NGHI +
    ' còn sở hữu trong Cuong lúc kiểm có bản chép đã xác minh nội dung'), ttTh(m));
  for (const id of ['tep-bg-khacha-01', 'tep-hd-khachb-01']) {         // mô tả bản chép ghi SHA-256 của chính nội dung tệp gốc
    const ban = [...d.muc.values()].find(x => x.moTa.startsWith('Bản lưu của tệp ' + id + ' '));
    assert.ok(ban.moTa.includes('; nội dung: đã xác minh sha256:' + sha(d.muc.get(id).noiDung) + ';'), ban.moTa);
    assert.ok(ban.moTa.includes('; sửa lúc ' + d.muc.get(id).sua + ';'), ban.moTa);
  }
  for (const y of [GIU_DONG_TH, 'Script chỉ thấy tệp còn trong bàn lúc kiểm', 'Chỉ tài liệu không còn trên Drive', 'Tệp gốc vẫn thuộc ' + NGHI,
    'công ty chỉ có bản chép']) assert.ok(ttTh(m).includes(y), y + ': ' + ttTh(m));
  assert.ok(!/bảo toàn|đã giữ đủ|toàn bộ dữ liệu/.test(ttTh(m)), ttTh(m));
  assert.strictEqual(d.ghi[0].join(':'), 'go:' + ID_CUONG + ':' + NGHI);
  assert.deepStrictEqual(d.ghi.map(g => g[0]).filter(k => k !== 'tao'), ['go', 'chep', 'mota', 'mota', 'chep', 'mota', 'mota']);
  assert.ok(d.ghi.filter(g => g[0] === 'go').every(g => g[1] === ID_CUONG), 'chỉ gỡ trên Cuong');
  assert.strictEqual(d.quyenCua(d.muc.get(ID_CUONG), NGHI), 'NONE');
  assert.strictEqual(goc(d), g0, 'tệp gốc không đổi (chỗ, chủ, mô tả, Thùng rác)');
  assert.strictEqual(JSON.stringify(d.muc.get('id-nhanviena')), th0);
  assert.deepStrictEqual(banLuu(d), [
    ['Cuong - ' + NGHI + '/1_DangLam/BG_KhachA_2026-11-20.docx', ME, 'Bản lưu của tệp tep-bg-khacha-01'],
    ['Cuong - ' + NGHI + '/3_DaXong/Con/HD_KhachB_2026-11-21.pdf', ME, 'Bản lưu của tệp tep-hd-khachb-01'],
  ]);
  const l = d.conTen(ID_01, LUU)[0];
  assert.strictEqual(l.chu, ME);
  assert.strictEqual(d.quyenCua(l, NGHI), 'NONE');
  assert.strictEqual(d.quyenCua(l, CUONG), 'NONE');
  const n = d.ghi.length, tim = d.tim, tt = ttTh(m);
  sau(m, 10); sau(m, 10);
  assert.strictEqual(d.ghi.length, n);
  assert.strictEqual(d.tim, tim, 'dòng đã chép đủ không đọc lại Drive');
  assert.strictEqual(ttTh(m), tt);
  assert.ok(m.t.lay(2, 4).startsWith('ĐỦ'), m.t.lay(2, 4));
  assert.ok(!m.t.lay(2, 4).includes('còn chia sẻ cho ' + NGHI), m.t.lay(2, 4));
});

bai('Hết giờ của lượt giữa lúc chép: ĐANG CHÉP, CHƯA ĐỦ; lượt sau chép tiếp, không chép trùng; đủ rồi mới báo ĐÃ CHÉP ĐỦ', () => {
  const d = giongNghi();
  const m = thuHoiXong(d);
  m.ctx.CAU_HINH.giayChep = 150;
  d.keoGio = () => { m.gio.bay += 200000; };
  batTuDong(m, 0);
  dongTh(m, 'Cuong', NGHI, NGHI);
  sau(m, 0);
  assert.ok(ttTh(m).startsWith('ĐANG CHÉP, CHƯA ĐỦ: đã gỡ quyền Người chỉnh sửa của ' + NGHI + ' trên Cuong; đã chép 1/2 tệp'), ttTh(m));
  assert.ok(ttTh(m).includes('Còn 1 tệp chưa chép, lượt sau chép tiếp.') && !ttTh(m).includes('ĐÃ CHÉP ĐỦ'), ttTh(m));
  assert.strictEqual(banLuu(d).length, 1);
  sau(m, 10);
  assert.ok(ttTh(m).startsWith('ĐÃ THU HỒI, ĐÃ CHÉP ĐỦ VÀ XÁC MINH NỘI DUNG: đã chép 1/1 tệp'), ttTh(m));
  assert.ok(ttTh(m).includes('2/2 tệp ' + NGHI + ' còn sở hữu trong Cuong lúc kiểm có bản chép đã xác minh nội dung'), ttTh(m));
  assert.deepStrictEqual(banLuu(d).map(x => x[2]), ['Bản lưu của tệp tep-bg-khacha-01', 'Bản lưu của tệp tep-hd-khachb-01']);
  assert.strictEqual(d.ghi.filter(g => g[0] === 'go').length, 1);
});

bai('Người xem: gỡ bằng removeViewer; quyền trên bàn khác chỉ được báo, không gỡ; không có tệp của họ: không tạo bản lưu', () => {
  const d = giongThat(x => { x.muc.get(ID_CUONG).quyen[NGHI] = 'VIEW'; x.muc.get('id-nhanviena').quyen[NGHI] = 'EDIT'; });
  const m = thuHoiXong(d);
  batTuDong(m, 0);
  dongTh(m, 'Cuong', NGHI, NGHI);
  sau(m, 0);
  assert.ok(ttTh(m).startsWith('ĐÃ THU HỒI, KHÔNG CÓ TỆP CẦN CHÉP: đã gỡ quyền Người xem của ' + NGHI + ' trên Cuong; ' + NGHI +
    ' không còn quyền trên Cuong; ' + NGHI + ' không sở hữu tệp nào còn trong Cuong lúc kiểm. ' + GIU_DONG_TH), ttTh(m));
  assert.ok(ttTh(m).includes(NGHI + ' còn quyền trên thư mục "NhanvienA"; dòng này chỉ thu hồi bàn Cuong.'), ttTh(m));
  assert.strictEqual(d.quyenCua(d.muc.get(ID_CUONG), NGHI), 'NONE');
  assert.strictEqual(d.muc.get('id-nhanviena').quyen[NGHI], 'EDIT');
  assert.deepStrictEqual(d.conTen(ID_01, LUU), []);
  assert.deepStrictEqual(d.ghi.filter(g => g[0] === 'go'), [['go', ID_CUONG, NGHI]]);
  const tt = ttTh(m);
  sau(m, 10);
  assert.strictEqual(ttTh(m), tt);
});

bai('Gmail đã không còn quyền và không có tệp: báo ngay, trang Thu hồi không ghi gì', () => {
  const d = giongThat(), truoc = d.anh();
  const m = thuHoiXong(d);
  batTuDong(m, 0);
  dongTh(m, 'Cuong', NGHI, NGHI);
  sau(m, 0);
  assert.ok(ttTh(m).startsWith('ĐÃ THU HỒI, KHÔNG CÓ TỆP CẦN CHÉP: ' + NGHI + ' không còn quyền trên Cuong'), ttTh(m));
  // trang Nhân sự vẫn làm phần của nó trên Cuong (tạo ngăn, tắt chia sẻ lại); trang Thu hồi không gỡ, không chép, không tạo bản lưu
  assert.deepStrictEqual(d.ghi.filter(g => g[0] !== 'tao' && g[0] !== 'khoa'), []);
  assert.ok(d.ghi.every(g => g[1] === ID_CUONG || d.muc.get(g[1]).cha === ID_CUONG), JSON.stringify(d.ghi));
  assert.deepStrictEqual(d.conTen(ID_01, LUU), []);
  assert.ok(truoc);
});

bai('Có tệp không chép được, bản chép lệch cỡ hay cùng cỡ mà khác nội dung: ĐÃ THU HỒI QUYỀN, CHÉP THIẾU, nêu tên và lý do; ' +
  'không bao giờ báo đã chép đủ; lượt sau thử lại', () => {
  for (const kieu of ['bieu-mau', 'lech', 'cung-co']) {
    const d = giongNghi(x => {
      const ng = x.conTen(ID_CUONG, '1_DangLam')[0].id;
      x.tep('Khao sat', ng, { id: 'tep-bieumau-0001', chu: NGHI, mime: kieu === 'bieu-mau' ? BIEU_MAU : 'application/pdf', co: 900 });
    });
    if (kieu === 'lech') d.chepLech = true;
    if (kieu === 'cung-co') d.chepHong = true;                          // cỡ như nhau: so cỡ không thấy, so SHA-256 thấy
    const m = thuHoiXong(d);
    batTuDong(m, 0);
    dongTh(m, 'Cuong', NGHI, NGHI);
    sau(m, 0);
    const t = ttTh(m);
    assert.ok(t.startsWith('ĐÃ THU HỒI QUYỀN, CHÉP THIẾU: đã gỡ quyền Người chỉnh sửa của ' + NGHI + ' trên Cuong; đã chép ' +
      (kieu === 'bieu-mau' ? '2/3' : '0/3') + ' tệp'), kieu + ': ' + t);
    assert.ok(t.includes(kieu === 'bieu-mau' ? '"Khao sat" (This file type cannot be copied)' : '"Khao sat" (bản chép khác nội dung tệp gốc)'), kieu + ': ' + t);
    assert.ok(!t.includes('ĐÃ CHÉP ĐỦ') && !t.includes('Có thể xoá dòng này'), t);
    assert.ok(t.includes(kieu === 'bieu-mau' ? '(2 tệp đã xác minh nội dung)' : '(0 tệp đã xác minh nội dung)'), kieu + ': ' + t);
    if (kieu !== 'bieu-mau') {
      assert.ok([...d.muc.values()].filter(x => x.moTa.startsWith('Bản lưu')).every(x => x.moTa.includes('; nội dung: lệch tệp gốc;')), kieu);
    }
    assert.strictEqual(d.quyenCua(d.muc.get(ID_CUONG), NGHI), 'NONE');
    const tim = d.tim;
    sau(m, 10);                                                         // chưa đủ: lượt sau đọc lại Drive và thử lại
    assert.ok(d.tim > tim, kieu);
    assert.ok(ttTh(m).startsWith('ĐÃ THU HỒI QUYỀN, CHÉP THIẾU'), kieu + ': ' + ttTh(m));
    if (kieu !== 'bieu-mau') assert.strictEqual(banLuu(d).length, 3, 'bản chép lệch nội dung mà tệp gốc chưa sửa: không chép lại mỗi lượt');
    if (kieu === 'bieu-mau') {
      d.muc.get('tep-bieumau-0001').mime = 'application/pdf';            // loại đó chép được rồi: lượt sau chép nốt, mới báo đủ
      sau(m, 10);
      assert.ok(ttTh(m).startsWith('ĐÃ THU HỒI, ĐÃ CHÉP ĐỦ VÀ XÁC MINH NỘI DUNG: đã chép 1/1 tệp'), ttTh(m));
      assert.ok(ttTh(m).includes('3/3 tệp ' + NGHI), ttTh(m));
    }
  }
});

bai('Kiểm nội dung theo loại tệp: tệp thường so SHA-256, Google Trang tính so công thức và giá trị; Google Tài liệu, tệp quá lớn: ' +
  '"CHƯA XÁC MINH", không báo đã chép đủ; tệp gốc sửa sau đó thì chép bản mới', () => {
  const ct = [['', '=NOW()'], ['', '']];
  const d = giongNghi(x => {
    const ng = x.conTen(ID_CUONG, '1_DangLam')[0].id;
    x.tep('Bang gia', ng, { id: 'tep-banggia-0001', chu: NGHI, mime: BANG_TINH, bang: [{ ten: 'Giá', gt: [['Thép', '23/11 9:00'], ['Đồng', 185000]], ct }] });
    x.tep('Bien ban', ng, { id: 'tep-bienban-0001', chu: NGHI, mime: TAI_LIEU });
    x.tep('Video kho.mp4', ng, { id: 'tep-video-00001', chu: NGHI, mime: 'video/mp4', co: 60 * 1024 * 1024 });
  });
  d.oBienDoi = [0, 1];                                                  // ô =NOW() ra giờ khác ở bản chép: so công thức, không so giá trị đó
  const m = thuHoiXong(d);
  batTuDong(m, 0);
  dongTh(m, 'Cuong', NGHI, NGHI);
  sau(m, 0);
  const t = ttTh(m);
  assert.ok(t.startsWith('ĐÃ THU HỒI, ĐÃ CHÉP NHƯNG CHƯA XÁC MINH NỘI DUNG 2 TỆP: đã gỡ quyền Người chỉnh sửa của ' + NGHI + ' trên Cuong; đã chép 5/5 tệp'), t);
  assert.ok(t.includes('(3 tệp đã xác minh nội dung, 2 tệp chưa xác minh)'), t);
  assert.ok(t.includes('3/5 tệp ' + NGHI + ' còn sở hữu trong Cuong lúc kiểm có bản chép đã xác minh nội dung'), t);
  assert.ok(t.includes('"Bien ban" (Google Tài liệu, script không đọc được nội dung để so)') && t.includes('"Video kho.mp4" (tệp lớn hơn 50 MB)'), t);
  assert.ok(!t.includes('ĐÃ CHÉP ĐỦ') && !t.includes('Có thể xoá dòng này') &&
    t.includes('mở so với tệp gốc trước khi coi là đã chép đủ. ' + GIU_DONG_TH), t);
  const ban = (id) => [...d.muc.values()].find(x => x.moTa.startsWith('Bản lưu của tệp ' + id + ' '));
  assert.ok(ban('tep-banggia-0001').moTa.includes('; nội dung: đã xác minh bang:'), ban('tep-banggia-0001').moTa);
  assert.ok(ban('tep-bienban-0001').moTa.includes('; nội dung: chưa xác minh (Google Tài liệu'), ban('tep-bienban-0001').moTa);
  assert.ok(ban('tep-video-00001').moTa.includes('; nội dung: chưa xác minh (tệp lớn hơn 50 MB);'), ban('tep-video-00001').moTa);
  assert.deepStrictEqual(CAM, []);                                      // không lấy byte của tệp Google, không ghi gì lên Trang tính
  const n = d.ghi.length;
  sau(m, 10);                                                           // không còn gì máy làm được: thôi đọc Drive, giữ nguyên lời báo
  assert.strictEqual(d.ghi.length, n);
  assert.strictEqual(ttTh(m), t);

  const d2 = giongNghi(x => {                                           // Trang tính: bản chép đổi giá trị một ô thường là lệch
    const ng = x.conTen(ID_CUONG, '1_DangLam')[0].id;
    x.tep('Bang gia', ng, { id: 'tep-banggia-0001', chu: NGHI, mime: BANG_TINH, bang: [{ ten: 'Giá', gt: [['Thép', 1], ['Đồng', 2]], ct: [['', ''], ['', '']] }] });
  });
  d2.chepHong = true;
  const m2 = thuHoiXong(d2);
  batTuDong(m2, 0);
  dongTh(m2, 'Cuong', NGHI, NGHI);
  sau(m2, 0);
  assert.ok(ttTh(m2).startsWith('ĐÃ THU HỒI QUYỀN, CHÉP THIẾU') && ttTh(m2).includes('"Bang gia" (bản chép khác nội dung tệp gốc)'), ttTh(m2));

  const d3 = giongNghi();                                               // tệp gốc sửa sau lần chép: lượt sau chép bản mới, giữ bản cũ
  const m3 = thuHoiXong(d3);
  batTuDong(m3, 0);
  dongTh(m3, 'Cuong', NGHI, NGHI);
  sau(m3, 0);
  assert.ok(ttTh(m3).startsWith('ĐÃ THU HỒI, ĐÃ CHÉP ĐỦ VÀ XÁC MINH NỘI DUNG'), ttTh(m3));
  m3.th.dat(2, 6, '');                                                  // xoá dấu máy dùng: lượt sau kiểm lại Drive
  const g = d3.muc.get('tep-bg-khacha-01'); g.noiDung += ' sửa thêm'; g.sua += 60000;
  sau(m3, 0);
  assert.ok(ttTh(m3).startsWith('ĐÃ THU HỒI, ĐÃ CHÉP ĐỦ VÀ XÁC MINH NỘI DUNG: đã chép 1/1 tệp'), ttTh(m3));
  assert.strictEqual(banLuu(d3).length, 3);
  const moi = [...d3.muc.values()].filter(x => x.moTa.startsWith('Bản lưu của tệp tep-bg-khacha-01 ')).map(x => x.noiDung).sort();
  assert.deepStrictEqual(moi, [g.noiDung.replace(' sửa thêm', ''), g.noiDung].sort());   // giữ bản cũ, thêm bản mới
});

bai('Phiên bản mới chưa duyệt: tự động bật vẫn không ghi gì lên Drive (Nhân sự lẫn Thu hồi); trạng thái và Cài đặt!C3 nêu đúng việc sẽ làm', () => {
  const d = giongNghi(), truoc = d.anh();
  const m = thuHoiXong(d);
  m.cd.dat(1, 2, true); m.cd.dat(2, 2, 0);                              // bật tự động, không chờ, nhưng không duyệt
  m.t.dat(3, 1, 'BanMoi'); m.t.dat(3, 2, 'moi@gmail.com');
  dongTh(m, 'Cuong', NGHI, NGHI);
  for (const x of ['', 3, '3', 'có', true, PB - 1, String(PB - 1), '0' + PB, PB + 0.5]) {
    m.cd.dat(3, 2, x);
    sau(m, 30);
    assert.deepStrictEqual(d.ghi, [], String(x));
    assert.ok(m.t.lay(3, 4).startsWith('CHỜ DUYỆT PHIÊN BẢN ' + PB + ' (chưa ghi gì lên Drive; duyệt ở trang Cài đặt, ô B3). Khi duyệt sẽ: tạo thư mục BanMoi'),
      m.t.lay(3, 4));
    assert.ok(ttTh(m).startsWith('CHỜ DUYỆT PHIÊN BẢN ' + PB + '') && ttTh(m).includes('gỡ quyền Người chỉnh sửa của ' + NGHI + ' trên Cuong'), ttTh(m));
    const c3 = m.cd.lay(3, 3);
    assert.ok(c3.startsWith('Phiên bản ' + PB + ' chưa được duyệt nên chưa ghi gì lên Drive. Gõ ' + PB + ' vào ô B3 để duyệt. Khi duyệt, script sẽ: '), c3);
    for (const y of ['Nhân sự dòng 3 (BanMoi): tạo thư mục BanMoi', 'cấp quyền Người chỉnh sửa cho moi@gmail.com',
      'Thu hồi dòng 2 (Cuong, ' + NGHI + '): gỡ quyền Người chỉnh sửa', 'chép 2 tệp']) assert.ok(c3.includes(y), y + ': ' + c3);
  }
  assert.strictEqual(d.anh(), truoc);
  m.cd.dat(3, 2, ' ' + PB + ' ');                                                 // gõ đúng số phiên bản: lượt kế làm
  sau(m, 10);
  assert.ok(m.t.lay(3, 4).startsWith('ĐÃ LÀM: đã tạo BanMoi'), m.t.lay(3, 4));
  assert.ok(ttTh(m).startsWith('ĐÃ THU HỒI, ĐÃ CHÉP ĐỦ'), ttTh(m));
  assert.ok(m.cd.lay(3, 3).startsWith('Đã duyệt phiên bản ' + PB + '.'), m.cd.lay(3, 3));
});

bai('Nâng từ bản cũ (Cài đặt chỉ có hai dòng, tự động đang bật): lượt đầu của bản mới thêm dòng duyệt, ô B3 để trống, không ghi gì lên Drive', () => {
  const d = giongNghi(), truoc = d.anh();
  const bang = new BangGia();
  const m = moi(d, { bang });
  const t = bang.trang[0];
  t.setName('Nhân sự'); t.getRange(1, 1, 1, 6).setValues([COT]); t.getRange(2, 1, 1, 3).setValues([['BanMoi', 'moi@gmail.com', '']]);
  const cd = bang.insertSheet('Cài đặt');
  cd.getRange(1, 1, 2, 3).setValues([['Tự động thực hiện', true, 'cũ'], ['Chờ trước khi làm (phút)', 0, 'cũ']]);
  m.ctx.chayDinhKy(); m.gio.bay += 3600000; m.ctx.chayDinhKy();
  assert.deepStrictEqual([cd.lay(3, 1), cd.lay(3, 2)], ['Duyệt phiên bản script', '']);
  assert.ok(t.lay(2, 4).startsWith('CHỜ DUYỆT PHIÊN BẢN ' + PB + ''), t.lay(2, 4));
  assert.strictEqual(t.lay(1, 7), '', 'chưa duyệt bản 6: không ghi tiêu đề G1');
  assert.deepStrictEqual(d.ghi, []);
  assert.strictEqual(d.anh(), truoc);
});

bai('Tên bàn trùng thư mục lưu trữ: trang Nhân sự báo LỖI, không tạo', () => {
  dungKhongGhi(giongThat(), [{ hang: 2, ten: LUU, email: 'moi@gmail.com', thuMuc: '' }], {}, 'trùng thư mục lưu trữ');
});

// ---------- C1: chỉ tin mô tả bản chép do chính script ghi cho đúng bản chép đó ----------
const LY_DO_KHONG_DAU = 'mô tả của tệp trong thư mục lưu không do script ghi cho chính tệp đó, script không khẳng định tệp đó là bản chép của tệp gốc này';
// Mô tả giả đúng dạng script đọc được. o.ban: mã đặt ở chỗ mã bản chép (bỏ trống: dạng cũ của bản 4); o.sua: giờ sửa (bỏ trống: không ghi).
function moTaGia(g, o) {
  return 'Bản lưu của tệp ' + g + ' (' + (o.ban ? 'bản chép ' + o.ban + '; ' : '') + 'cỡ gốc ' + (o.co || 0) + ' byte; ' +
    (o.sua !== undefined ? 'sửa lúc ' + o.sua + '; ' : '') + 'nội dung: ' + o.nd + '; chủ cũ ' + (o.chuCu || NGHI) + '; chép ngày 2026-11-20).';
}
function xacMinhGia(t) { return 'đã xác minh sha256:' + sha(t.noiDung); }
function thuMucLuuNghi(d) { return d.conTen(d.conTen(ID_01, LUU)[0].id, 'Cuong - ' + NGHI)[0].id; }

bai('C1 (KB6): bản chép mang sẵn mô tả giả của tệp gốc, lần ghi mô tả đầu lỗi, bản chép khác nội dung: lượt sau không ra đã xác minh, ' +
  'ghi chưa xác minh với lý do cố định, không chép lại, không đọc lại nội dung', () => {
  const d = giongNghi(x => {
    const bg = x.muc.get('tep-bg-khacha-01'), hd = x.muc.get('tep-hd-khachb-01');
    bg.moTa = moTaGia(bg.id, { co: bg.co, nd: xacMinhGia(bg) });                          // dạng cũ: không giờ sửa, đúng cỡ
    hd.moTa = moTaGia(hd.id, { ban: hd.id, co: hd.co, sua: hd.sua, nd: xacMinhGia(hd) });  // dạng mới, mã tệp gốc ở chỗ mã bản chép
  });
  d.chepMoTa = true; d.loiMoTa = 2; d.chepHong = true;
  const m = thuHoiXong(d);
  batTuDong(m, 0);
  dongTh(m, 'Cuong', NGHI, NGHI);
  sau(m, 0);
  assert.ok(ttTh(m).startsWith('ĐÃ THU HỒI QUYỀN, CHÉP THIẾU'), ttTh(m));
  const ban = banLuu(d).length, ghi = d.ghi.length, doc = d.docByte || 0;
  assert.strictEqual(ban, 2);
  for (const luot of [2, 3]) {
    if (luot === 3) m.th.dat(2, 6, '');                                 // xoá dấu máy dùng: lượt này phải kiểm lại Drive
    const tim = d.tim;
    sau(m, 10);
    const t = ttTh(m);
    assert.ok(d.tim > tim, 'lượt ' + luot + ' không đọc lại Drive');
    assert.ok(!t.includes('ĐÃ CHÉP ĐỦ') && !t.includes('Có thể xoá dòng này'), 'C1: lượt ' + luot + ' tin mô tả không do script ghi: ' + t);
    assert.ok(t.includes('0/2 tệp ' + NGHI + ' còn sở hữu trong Cuong lúc kiểm có bản chép đã xác minh nội dung'), 'C1: lượt ' + luot + ': ' + t);
    assert.ok(!t.includes('bản chép của tệp nay không còn trong bàn'), 'C1: lượt ' + luot + ': ' + t);
    assert.ok(t.startsWith('ĐÃ THU HỒI, ĐÃ CHÉP NHƯNG CHƯA XÁC MINH NỘI DUNG 2 TỆP') && t.includes(LY_DO_KHONG_DAU), 'lượt ' + luot + ': ' + t);
    assert.strictEqual(banLuu(d).length, ban, 'lượt ' + luot + ' chép lại');
    assert.strictEqual(d.ghi.length, ghi, 'lượt ' + luot + ' ghi thêm lên Drive');
    assert.strictEqual(d.docByte || 0, doc, 'lượt ' + luot + ' đọc lại nội dung');
  }
});

bai('C1: mô tả không do script ghi cho chính tệp đặt sẵn trong thư mục lưu (dạng cũ của bản 4, mã tệp khác, chữ tự đặt, mã đúng ở chỗ khác, ' +
  'mã đúng thêm ký tự): không bao giờ ra đã xác minh, không lấy chữ từ mô tả, không chép lại; "lệch tệp gốc" vẫn là chép thiếu', () => {
  const MA_BAN = { 'tep-bg-khacha-01': 'ban-dat-san-bg-01', 'tep-hd-khachb-01': 'ban-dat-san-hd-01' };
  const khac = (g) => MA_BAN[g === 'tep-bg-khacha-01' ? 'tep-hd-khachb-01' : 'tep-bg-khacha-01'];
  const ca = {
    a: (t) => moTaGia(t.id, { co: t.co, sua: t.sua, nd: xacMinhGia(t) }),                               // dạng cũ của bản 4
    b: (t) => moTaGia(t.id, { ban: khac(t.id), co: t.co, sua: t.sua, nd: xacMinhGia(t) }),              // dạng mới, mã của tệp khác
    c: (t) => moTaGia(t.id, { co: t.co, sua: t.sua, nd: 'chưa xác minh (đã so tay, khớp tệp gốc, xoá dòng được)' }),
    d: (t) => moTaGia(t.id, { co: t.co, sua: t.sua, nd: 'lệch tệp gốc' }),
    e: (t, b) => moTaGia(t.id, { co: t.co, sua: t.sua, nd: xacMinhGia(t),                                // đúng mã của chính tệp, sai chỗ
      chuCu: NGHI + ' Bản lưu của tệp ' + t.id + ' (bản chép ' + b }),
    f: (t, b) => moTaGia(t.id, { ban: b + 'x', co: t.co, sua: t.sua, nd: xacMinhGia(t) }),               // mã của chính tệp thêm một ký tự
  };
  for (const k of Object.keys(ca)) {
    const d = giongNghi(x => {                                          // mọi tệp của người nghỉ đã có mô tả khớp phiên bản: lượt 1 không chép
      const lb = x.thuMuc('Cuong - ' + NGHI, x.thuMuc(LUU, ID_01));
      for (const g of Object.keys(MA_BAN)) {
        const t = x.muc.get(g);
        x.tep(t.ten, lb, { id: MA_BAN[g], co: t.co, noiDung: t.noiDung, moTa: ca[k](t, MA_BAN[g]) });
      }
    });
    const m = thuHoiXong(d);
    batTuDong(m, 0);
    dongTh(m, 'Cuong', NGHI, NGHI);
    const ban = banLuu(d).length;
    assert.strictEqual(ban, 2, k);
    let ghi = 0, doc = 0;
    for (const luot of [1, 2, 3]) {
      if (luot > 1) m.th.dat(2, 6, '');                                 // xoá dấu máy dùng: lượt này phải kiểm lại Drive
      const tim = d.tim;
      sau(m, luot === 1 ? 0 : 10);
      const t = ttTh(m);
      assert.ok(d.tim > tim, k + ': lượt ' + luot + ' không đọc lại Drive');
      assert.ok(!t.includes('ĐÃ CHÉP ĐỦ') && !t.includes('Có thể xoá dòng này'), 'C1 (' + k + '): lượt ' + luot + ' tin mô tả không do script ghi: ' + t);
      if (k !== 'd' || luot > 1) {                                      // lượt vừa gỡ quyền mà chép thiếu chỉ nêu việc đã làm
        assert.ok(t.includes('0/2 tệp ' + NGHI + ' còn sở hữu trong Cuong lúc kiểm có bản chép đã xác minh nội dung'), 'C1 (' + k + '): lượt ' + luot + ': ' + t);
      }
      assert.ok(!t.includes('đã so tay'), 'C1 (' + k + '): chữ tự đặt lên ô Trạng thái: ' + t);
      if (k === 'd') {
        assert.ok(t.startsWith('ĐÃ THU HỒI QUYỀN, CHÉP THIẾU') && t.includes('(bản chép khác nội dung tệp gốc)') && !t.includes(LY_DO_KHONG_DAU), k + ': ' + t);
      } else {
        assert.ok(t.startsWith('ĐÃ THU HỒI, ĐÃ CHÉP NHƯNG CHƯA XÁC MINH NỘI DUNG 2 TỆP') && t.includes('"BG_KhachA_2026-11-20.docx" (' + LY_DO_KHONG_DAU + ')') &&
          t.includes('"HD_KhachB_2026-11-21.pdf" (' + LY_DO_KHONG_DAU + ')'), k + ': lượt ' + luot + ': ' + t);
      }
      assert.strictEqual(banLuu(d).length, ban, k + ': lượt ' + luot + ' chép lại');
      if (luot === 1) { ghi = d.ghi.length; doc = d.docByte || 0; }
      assert.strictEqual(d.ghi.length, ghi, k + ': lượt ' + luot + ' ghi thêm lên Drive');
      assert.strictEqual(d.docByte || 0, doc, k + ': lượt ' + luot + ' đọc lại nội dung');
    }
  }
});

bai('C1: tệp gốc có bản chép mang dấu thì mọi mô tả không dấu bị bỏ qua; câu "còn N bản chép của tệp nay không còn trong bàn" chỉ đếm bản mang dấu', () => {
  const batDau = (d) => { const m = thuHoiXong(d); batTuDong(m, 0); dongTh(m, 'Cuong', NGHI, NGHI); sau(m, 0); return m; };

  // (i) bản mang dấu lệch nội dung, thêm mô tả không dấu "đã xác minh" khớp phiên bản: vẫn chép thiếu, không dấu xong
  const d = giongNghi(x => { x.muc.get('tep-hd-khachb-01').chu = ME; });   // người nghỉ chỉ sở hữu một tệp
  d.chepHong = true;
  const m = batDau(d);
  assert.ok(ttTh(m).startsWith('ĐÃ THU HỒI QUYỀN, CHÉP THIẾU') && ttTh(m).includes('"BG_KhachA_2026-11-20.docx" (bản chép khác nội dung tệp gốc)'), ttTh(m));
  const bg = d.muc.get('tep-bg-khacha-01');
  d.tep(bg.ten, thuMucLuuNghi(d), { co: bg.co, noiDung: bg.noiDung, moTa: moTaGia(bg.id, { co: bg.co, sua: bg.sua, nd: xacMinhGia(bg) }) });
  let tim = d.tim;
  sau(m, 10);
  let t = ttTh(m);
  assert.ok(d.tim > tim, '(i) không đọc lại Drive');
  assert.ok(!t.includes('ĐÃ CHÉP ĐỦ') && !t.includes('ĐÃ CHÉP NHƯNG CHƯA XÁC MINH'), 'C1 (i): mô tả không dấu lấn bản chép mang dấu: ' + t);
  assert.ok(t.startsWith('ĐÃ THU HỒI QUYỀN, CHÉP THIẾU'), 'C1 (i): ' + t);
  assert.ok(!JSON.parse(m.th.lay(2, 6)).xong, 'C1 (i): dòng chép thiếu có dấu xong');

  // (ii) đã có bản mang dấu; tệp gốc sửa (giữ cỡ) và có mô tả không dấu không ghi giờ sửa, trùng cỡ: chép thêm đúng 1 bản, so thật
  const d2 = giongNghi();
  const m2 = batDau(d2);
  assert.ok(ttTh(m2).startsWith('ĐÃ THU HỒI, ĐÃ CHÉP ĐỦ VÀ XÁC MINH NỘI DUNG'), ttTh(m2));
  const g = d2.muc.get('tep-bg-khacha-01');
  g.noiDung += ' sửa thêm'; g.sua += 60000;
  d2.tep(g.ten, thuMucLuuNghi(d2), { co: g.co, noiDung: g.noiDung, moTa: moTaGia(g.id, { co: g.co, nd: xacMinhGia(g) }) });
  const n2 = banLuu(d2).length, doc2 = d2.docByte || 0;
  m2.th.dat(2, 6, '');
  sau(m2, 10);
  t = ttTh(m2);
  assert.strictEqual(banLuu(d2).length, n2 + 1, 'C1 (ii): mô tả không dấu chặn chép bản mới: ' + t);
  assert.ok((d2.docByte || 0) > doc2, 'C1 (ii): bản mới không được so nội dung');
  assert.ok(t.startsWith('ĐÃ THU HỒI, ĐÃ CHÉP ĐỦ VÀ XÁC MINH NỘI DUNG: đã chép 1/1 tệp'), '(ii): ' + t);

  // (iii) mô tả giả nhận là bản lưu của một mã không có trong bàn, mang sang bản chép, lần ghi mô tả đầu lỗi: không có câu "còn N bản chép"
  const d3 = giongNghi(x => {
    x.tep('Ghi chu.txt', ID_CUONG, { id: 'tep-x-nghi-0001', chu: NGHI,              // chép đầu tiên: nằm ngay trong thư mục bàn
      moTa: moTaGia('ma-khong-co-trong-ban', { ban: 'ma-khong-co-trong-ban', co: 0, sua: 1, nd: 'đã xác minh sha256:' + sha('khác') }) });
  });
  d3.chepMoTa = true; d3.loiMoTa = 1;
  const m3 = batDau(d3);
  assert.ok(ttTh(m3).startsWith('ĐÃ THU HỒI QUYỀN, CHÉP THIẾU') && ttTh(m3).includes('"Ghi chu.txt" (Drive giả: ghi mô tả lỗi)'), ttTh(m3));
  tim = d3.tim;
  sau(m3, 10);
  t = ttTh(m3);
  assert.ok(d3.tim > tim, '(iii) không đọc lại Drive');
  assert.ok(!t.includes('bản chép của tệp nay không còn trong bàn'), 'C1 (iii): mô tả không dấu được đếm là bản chép của tệp đã xoá: ' + t);

  // (iv) đối chứng: bản mang dấu của tệp đã vào Thùng rác của bàn thì vẫn được nhắc
  const d4 = giongNghi();
  const m4 = batDau(d4);
  assert.ok(ttTh(m4).startsWith('ĐÃ THU HỒI, ĐÃ CHÉP ĐỦ VÀ XÁC MINH NỘI DUNG'), ttTh(m4));
  d4.muc.get('tep-hd-khachb-01').rac = true;
  m4.th.dat(2, 6, '');
  sau(m4, 10);
  assert.ok(ttTh(m4).includes('còn 1 bản chép của tệp nay không còn trong bàn'), '(iv): ' + ttTh(m4));
});

// ---------- bản 6: Gmail chuẩn bls.<họ và tên>@gmail.com (spec 018, contracts/apps-script-v6.md) ----------
function caiV6(sua, o) { const d = giongV6(sua); const m = caiXong(d, o); m.d = d; return m; }
function bat6(m, phut) { m.cd.dat(1, 2, true); m.cd.dat(2, 2, phut || 0); m.cd.dat(3, 2, PB); }
function dongNs(m, h, ban, email, ma, hoTen) { m.t.dat(h, 1, ban); m.t.dat(h, 2, email); m.t.dat(h, 3, ma); m.t.dat(h, 7, hoTen); }
function tt(m, h) { return m.t.lay(h, 4); }
function dauNs(m, h) { return JSON.parse(m.t.lay(h, 6)); }
function chay(m, phut) { m.gio.bay += phut * 60000; m.ctx.chayDinhKy(); }
// Bảng như bản 5 đang chạy (sáu tiêu đề, chưa chạy caiDat bản 6): dong = các dòng [bàn, Gmail, mã, , , , họ tên]; cai = [tự động, phút chờ, B3].
function bang6(d, dong, cai) {
  const bang = new BangGia();
  const t = bang.trang[0];
  t.setName('Nhân sự'); t.getRange(1, 1, 1, 6).setValues([COT]);
  dong.forEach((r, i) => r.forEach((v, j) => { if (v !== '') t.dat(i + 2, j + 1, v); }));
  const cd = bang.insertSheet('Cài đặt');
  cd.getRange(1, 1, 3, 3).setValues([['Tự động thực hiện', cai[0], ''], ['Chờ trước khi làm (phút)', cai[1], ''], ['Duyệt phiên bản script', cai[2], '']]);
  const m = moi(d, { bang });
  Object.assign(m, { t, cd, d });
  return m;
}
function xuat(ca, m) {
  for (let h = 2; h <= m.t.getLastRow(); h++) {
    const ban = m.t.lay(h, 1);
    if (ban) XUAT.push({ ca, ban, maThuMuc: m.t.lay(h, 3), trangThai: m.t.lay(h, 4), duCauTruc: duCT(m.d, ban, m.t.lay(h, 3)) });
  }
}
const dienKh = (x, ban) => 'điền ' + x + ' (Gmail tự điền theo họ và tên), sau đó cấp quyền Người chỉnh sửa cho ' + x + ' trên ' + ban;
const CHO_HT = 'CHỜ HỌ VÀ TÊN: thiếu họ và tên; nhập cột Họ và tên (hoặc gõ Gmail tay) để script tạo thư mục và chia sẻ.';
// Câu giữ dòng Thu hồi từ bản 6 (contracts/apps-script-v6.md mục 8), thay câu "Có thể xoá dòng này." của bản 5.
const GIU_DONG_TH = 'Giữ dòng này: từ bản 6 script dựa vào dòng Thu hồi để không tự điền lại Gmail này cho người mới trùng họ và tên.';
const COT_G_KHAC = 'cột G không phải Họ và tên; script không tự điền Gmail cho dòng nào. Đổi tiêu đề G1 thành "Họ và tên" hay để trống cả cột G';

bai('Bản 6: gmailChuan_, gmailRutGon_ đúng bộ mẫu chung tests/mau-gmail-chuan.json; hằng tiền tố và hạn CHỜ GMAIL', () => {
  const { ctx } = moi(giongThat());
  assert.strictEqual(typeof ctx.gmailChuan_, 'function', 'chưa có gmailChuan_');
  assert.ok(MAU.gmail.length >= 24 && MAU.so_sanh.length >= 8);
  for (const x of MAU.gmail) assert.strictEqual(ctx.gmailChuan_(x.ho_ten), x.gmail, x.vi_sao + ': ' + JSON.stringify(x.ho_ten));
  for (const x of MAU.so_sanh) assert.strictEqual(ctx.gmailRutGon_(x.a) === ctx.gmailRutGon_(x.b), x.bang, x.a + ' / ' + x.b);
  assert.strictEqual(ctx.TIEN_TO_GMAIL_, 'bls.');
  assert.strictEqual(ctx.HAN_CHO_GMAIL_GIO_, 72);
  assert.strictEqual(ctx.CAU_HINH.phienBan, PB);
});

bai('Bản 6: cột Dấu đọc được dấu bản 5, bỏ trường sai kiểu, cắt lời Google ở 300 ký tự, giữ dấu xong của trang Thu hồi', () => {
  const { ctx } = moi(giongThat());
  const doc = (x) => JSON.parse(JSON.stringify(ctx.docDau_(JSON.stringify(x))));
  assert.deepStrictEqual(doc({ fp: 'a', luc: 1 }), { fp: 'a', luc: 1 });
  assert.deepStrictEqual(doc({ fp: 'a', luc: 1, cap: 'sai', dien: { gmail: 1, hoTen: 'x' }, cho: 'x', loiCuoi: 'y'.repeat(400), la: 1, xong: true }),
    { fp: 'a', luc: 1, loiCuoi: 'y'.repeat(300), xong: true });
  assert.deepStrictEqual(doc({ fp: 'a', luc: 1, cap: ['a@gmail.com'], dien: { gmail: X_DUY, hoTen: HT_DUY }, cho: 5 }),
    { fp: 'a', luc: 1, cap: ['a@gmail.com'], dien: { gmail: X_DUY, hoTen: HT_DUY }, cho: 5 });
  assert.strictEqual(ctx.docDau_(JSON.stringify({ fp: 'a', luc: 1, cap: ['a', 2] })).cap, undefined);
});

bai('Bản 6 ca 0: caiDat thêm G1 "Họ và tên" khi sáu tiêu đề cũ đúng và cả cột G trống, không đổi dữ liệu; lượt định kỳ chỉ thêm khi bật và B3 = 6 ' +
  '(không cần dòng đứng yên); tắt hay chưa duyệt thì không thêm, C3 kể việc thêm', () => {
  const m = bang6(giongV6(), [['Cuong', '', ID_CUONG]], [false, 10, '']);
  m.ctx.caiDat();
  assert.deepStrictEqual(m.t.dong(1).concat([m.t.lay(1, 7)]), COT7);
  assert.deepStrictEqual(m.t.dong(2).slice(0, 3), ['Cuong', '', ID_CUONG]);
  XUAT.push({ tieuDe: m.t.dong(1).concat([m.t.lay(1, 7)]) });
  const m2 = caiV6();                                                   // bảng mới tinh
  assert.deepStrictEqual(m2.t.dong(1).concat([m2.t.lay(1, 7)]), COT7);
  XUAT.push({ tieuDe: m2.t.dong(1).concat([m2.t.lay(1, 7)]) });
  for (const cai of [[false, 0, PB], [true, 0, PB - 1], [true, 0, '']]) {
    const m3 = bang6(giongV6(), [['Cuong', '', ID_CUONG]], cai);
    m3.ctx.chayDinhKy();
    assert.strictEqual(m3.t.lay(1, 7), '', JSON.stringify(cai));
    if (cai[2] !== PB) assert.ok(m3.cd.lay(3, 3).includes('Nhân sự: thêm tiêu đề "Họ và tên" vào ô G1'), m3.cd.lay(3, 3));
    assert.deepStrictEqual(m3.d.ghi, []);
  }
  const m4 = bang6(giongV6(), [['Cuong', '', ID_CUONG]], [true, 10, PB]);
  m4.ctx.chayDinhKy();
  assert.strictEqual(m4.t.lay(1, 7), 'Họ và tên');
  assert.deepStrictEqual(m4.t.dong(1), COT);
  XUAT.push({ tieuDe: m4.t.dong(1).concat([m4.t.lay(1, 7)]) });
});

bai('Bản 6: trang Nhân sự chỉ có 6 cột (không có cột G) mà tự động tắt hay chưa duyệt bản 6: lượt chạy không hỏng, không thêm cột, không ghi G1; ' +
  'mọi dòng coi như thiếu họ tên (không tạo ngăn, không chia sẻ); C3 kể việc thêm tiêu đề', () => {
  for (const cai of [[false, 0, PB], [true, 0, PB - 1], [true, 0, '']]) {
    const d = giongThat();                                              // Cuong, NhanvienA chưa có ngăn
    const m = bang6(d, [['Cuong', '', ID_CUONG], ['NhanvienA', '', 'id-nhanviena']], cai);
    m.t.cot = 6;
    chay(m, 0); chay(m, 30);
    assert.strictEqual(m.t.getMaxColumns(), 6, JSON.stringify(cai));
    assert.deepStrictEqual(m.t.themCot, []);
    assert.deepStrictEqual(m.t.dong(1), COT);
    for (const h of [2, 3]) assert.ok(tt(m, h).startsWith(CHO_HT), JSON.stringify(cai) + ': ' + tt(m, h));
    assert.deepStrictEqual(d.ghi, []);
    if (cai[2] !== PB) assert.ok(m.cd.lay(3, 3).includes('Nhân sự: thêm tiêu đề "Họ và tên" vào ô G1'), m.cd.lay(3, 3));
  }
  const d = giongThat();                                                // tự động bật, đã duyệt, nhưng bảng chia sẻ cho người khác: cũng không thêm cột
  d.muc.get(ID_BANG).quyen['nguoila@gmail.com'] = 'EDIT';
  const m = bang6(d, [['Cuong', '', ID_CUONG]], [true, 0, PB]);
  m.t.cot = 6;
  chay(m, 0);
  assert.strictEqual(m.t.getMaxColumns(), 6);
  assert.deepStrictEqual(d.ghi, []);
});

bai('Bản 6: trang Nhân sự chỉ có 6 cột, lượt đã duyệt (tự động bật, B3 = 6): thêm đúng một cột sau cột F rồi ghi G1, không đổi dữ liệu sáu cột; ' +
  'caiDat cũng vậy; lượt sau đọc được họ tên', () => {
  const m = bang6(giongV6(), [['Cuong', '', ID_CUONG], ['NhanvienA', '', 'id-nhanviena']], [true, 10, PB]);
  m.t.cot = 6;
  chay(m, 0);
  assert.deepStrictEqual(m.t.themCot, [[6, 1]]);
  assert.strictEqual(m.t.getMaxColumns(), 7);
  assert.deepStrictEqual(m.t.dong(1).concat([m.t.lay(1, 7)]), COT7);
  assert.deepStrictEqual(m.t.dong(2).slice(0, 3), ['Cuong', '', ID_CUONG]);
  assert.deepStrictEqual(m.t.dong(3).slice(0, 3), ['NhanvienA', '', 'id-nhanviena']);
  assert.deepStrictEqual(m.d.ghi, []);
  m.t.dat(3, 7, HT_DUY);
  chay(m, 0);
  assert.ok(tt(m, 3).includes(dienKh(X_DUY, 'NhanvienA')), tt(m, 3));
  XUAT.push({ tieuDe: m.t.dong(1).concat([m.t.lay(1, 7)]) });

  const m2 = bang6(giongV6(), [['Cuong', '', ID_CUONG]], [false, 10, '']);
  m2.t.cot = 6;
  m2.ctx.caiDat();
  assert.deepStrictEqual(m2.t.themCot, [[6, 1]]);
  assert.deepStrictEqual(m2.t.dong(1).concat([m2.t.lay(1, 7)]), COT7);
  assert.deepStrictEqual(m2.t.dong(2).slice(0, 3), ['Cuong', '', ID_CUONG]);
});

bai('Bản 6 ca 0a: G1 là chữ khác hay G1 trống mà cột G có chữ: không ghi G1 (cả caiDat), không tự điền dòng nào, mọi dòng coi như thiếu ' +
  'họ tên; Lưu ý và C3 nói cột G không phải Họ và tên', () => {
  for (const g1 of ['Ghi chú', '']) {
    const m = bang6(giongV6(), [['Cuong', '', ID_CUONG, '', '', '', HT_CUONG], ['NhanvienA', '', 'id-nhanviena', '', '', '', HT_DUY]], [true, 0, PB]);
    if (g1) m.t.dat(1, 7, g1);
    m.ctx.caiDat();
    chay(m, 10); chay(m, 10);
    assert.strictEqual(m.t.lay(1, 7), g1);
    assert.deepStrictEqual([m.t.lay(2, 2), m.t.lay(3, 2)], ['', ''], 'không tự điền');
    for (const h of [2, 3]) {
      assert.ok(tt(m, h).startsWith('ĐỦ: ') && tt(m, h).includes('Gmail: Thiếu họ và tên') && tt(m, h).includes(COT_G_KHAC), g1 + ': ' + tt(m, h));
    }
    assert.ok(m.cd.lay(3, 3).includes(COT_G_KHAC), m.cd.lay(3, 3));
    assert.deepStrictEqual(m.d.ghi, []);
  }
});

bai('Bản 6 ca 1-3, 5-8: NhanvienA (họ tên, thư mục đủ ngăn, ô mã và ô Gmail trống): lượt đầu chưa ghi gì, kế hoạch kể ghi mã, điền và cấp; ' +
  'đứng yên đủ thì ghi mã và điền, không cấp cùng lượt; thêm một thời gian chờ thì cấp; Cuong thiếu họ tên vẫn ĐỦ', () => {
  const m = caiV6(), d = m.d;
  bat6(m, 10);
  dongNs(m, 3, 'NhanvienA', '', '', HT_DUY);
  chay(m, 0);
  assert.deepStrictEqual(d.ghi, []);
  assert.deepStrictEqual([m.t.lay(3, 2), m.t.lay(3, 3)], ['', '']);
  assert.ok(tt(m, 3).startsWith('ĐÃ NHẬN. Khoảng 10 phút nữa, nếu dòng này không đổi, sẽ: ghi mã id-nhanviena vào bảng; ' + dienKh(X_DUY, 'NhanvienA') + '.'), tt(m, 3));
  xuat('ca2-luot-dau', m);
  chay(m, 10);
  assert.deepStrictEqual([m.t.lay(3, 2), m.t.lay(3, 3)], [X_DUY, 'id-nhanviena']);
  assert.deepStrictEqual(d.ghi, [], 'không cấp quyền cùng lượt điền');
  assert.ok(tt(m, 3).startsWith('ĐÃ LÀM: đã ghi mã id-nhanviena vào bảng; đã điền ' + X_DUY), tt(m, 3));
  assert.ok(tt(m, 3).includes(' Gmail: đã điền ' + X_DUY + ' (Gmail tự điền theo họ và tên); khoảng 10 phút nữa, nếu dòng này không đổi, sẽ cấp quyền ' +
    'Người chỉnh sửa cho ' + X_DUY + ' trên NhanvienA.'), tt(m, 3));
  assert.deepStrictEqual(dauNs(m, 3).dien, { gmail: X_DUY, hoTen: HT_DUY });
  xuat('ca3-da-dien', m);
  chay(m, 5);
  assert.deepStrictEqual(d.ghi, []);
  assert.ok(tt(m, 3).startsWith('ĐỦ: NhanvienA (id-nhanviena)') &&
    tt(m, 3).includes(' Gmail: khoảng 5 phút nữa, nếu dòng này không đổi, sẽ cấp quyền Người chỉnh sửa cho ' + X_DUY + ' trên NhanvienA'), tt(m, 3));
  xuat('ca7-cho-cap', m);
  chay(m, 5);
  assert.deepStrictEqual(d.ghi, [['quyen', 'id-nhanviena', X_DUY]]);
  assert.ok(tt(m, 3).startsWith('ĐÃ LÀM: đã cấp quyền Người chỉnh sửa cho ' + X_DUY + ' trên NhanvienA.') &&
    tt(m, 3).includes(' Gmail: ' + X_DUY + ' đã có quyền Người chỉnh sửa trên NhanvienA.') && !tt(m, 3).includes('không theo dạng'), tt(m, 3));
  // bản 7 (QĐ-31, R3): cap lưu Gmail dạng ô B, không còn dạng rút gọn; chỉ nhận đúng một dạng nên chặt như cũ
  assert.deepStrictEqual(dauNs(m, 3).cap, [X_DUY]);
  xuat('ca8-da-cap', m);
  chay(m, 10);
  assert.ok(tt(m, 3).startsWith('ĐỦ: NhanvienA (id-nhanviena)'), tt(m, 3));
  assert.strictEqual(d.ghi.length, 1);
  assert.ok(tt(m, 2).startsWith('ĐỦ: Cuong (' + ID_CUONG + ')') && tt(m, 2).includes(' Gmail: Thiếu họ và tên; nhập cột Họ và tên để script tự điền Gmail.'), tt(m, 2));
  xuat('ca3-thieu-ho-ten', m);
});

bai('Bản 6 ca 4 và B1: tự động tắt hay chưa duyệt bản 6 thì không ghi ô Gmail, ô mã hay Drive; Trạng thái, Lúc kiểm, Dấu vẫn ghi mỗi lượt; ' +
  'trạng thái và C3 kể cả việc điền lẫn việc cấp', () => {
  for (const cai of [[false, 0, PB], [true, 0, PB - 1], [true, 0, '']]) {
    const m = bang6(giongV6(), [['Cuong', '', ID_CUONG, '', '', '', HT_CUONG], ['NhanvienA', '', '', '', '', '', HT_DUY]], cai);
    m.t.dat(1, 7, 'Họ và tên');
    const dau = [];
    for (let i = 0; i < 3; i++) { chay(m, 30); dau.push(m.t.lay(3, 5)); }
    assert.deepStrictEqual(m.d.ghi, [], JSON.stringify(cai));
    assert.deepStrictEqual([m.t.lay(2, 2), m.t.lay(3, 2), m.t.lay(3, 3)], ['', '', ''], JSON.stringify(cai));
    for (const h of [2, 3]) {
      assert.strictEqual(Object.prototype.toString.call(m.t.lay(h, 5)), '[object Date]');
      assert.strictEqual(typeof dauNs(m, h).fp, 'string');
    }
    assert.strictEqual(new Set(dau.map(x => x.getTime())).size, 3, 'Lúc kiểm ghi mỗi lượt');
    assert.ok(tt(m, 3).startsWith(cai[0] ? 'CHỜ DUYỆT PHIÊN BẢN ' + PB + '' : 'CHỜ (tự động đang tắt)') && tt(m, 3).includes('ghi mã id-nhanviena vào bảng; ' + dienKh(X_DUY, 'NhanvienA')), tt(m, 3));
    assert.ok(tt(m, 2).startsWith('ĐỦ: Cuong (' + ID_CUONG + ')') && tt(m, 2).includes(' Gmail: ') && tt(m, 2).includes(dienKh(X_CUONG, 'Cuong')), tt(m, 2));
    if (cai[2] !== PB) {
      const c3 = m.cd.lay(3, 3);
      assert.ok(c3.startsWith('Phiên bản ' + PB + ' chưa được duyệt') && c3.includes(dienKh(X_DUY, 'NhanvienA')) && c3.includes(dienKh(X_CUONG, 'Cuong')), c3);
    }
    xuat('ca4-tat-chua-duyet', m);
  }
});

bai('Bản 6 ca 2: thiếu họ và tên, ô Gmail trống, chưa đủ cấu trúc: CHỜ HỌ VÀ TÊN; không tạo thư mục hay ngăn, không chia sẻ; vẫn ghi mã ' +
  'và tắt chia sẻ lại', () => {
  const d = giongThat();                                                // Cuong, NhanvienA: chưa có ngăn, chưa tắt chia sẻ lại
  const m = caiXong(d); m.d = d;
  bat6(m, 0);
  dongNs(m, 3, 'NhanvienA', '', '', '');
  dongNs(m, 4, 'BanMoi', '', '', '');
  chay(m, 0); chay(m, 10);
  assert.ok(tt(m, 4).startsWith(CHO_HT), tt(m, 4));
  assert.deepStrictEqual(d.conTen(ID_01, 'BanMoi'), []);
  assert.ok(tt(m, 3).startsWith(CHO_HT), tt(m, 3));
  assert.strictEqual(m.t.lay(3, 3), 'id-nhanviena', 'vẫn ghi mã');
  assert.deepStrictEqual(ghiTen(d).sort(), ['khoa:Cuong', 'khoa:NhanvienA']);
  for (const id of [ID_CUONG, 'id-nhanviena']) for (const n of NGAN) assert.deepStrictEqual(d.conTen(id, n), [], n);
  xuat('ca2-cho-ho-ten', m);
});

bai('Bản 6 ca 4, 11: thiếu họ tên mà Gmail gõ tay thì làm như bản 5 kèm lưu ý; Gmail khác dạng: ô không đổi, lưu ý, vẫn cấp', () => {
  const m = caiV6();
  bat6(m, 0);
  m.t.dat(2, 2, CUONG);
  dongNs(m, 3, 'NhanvienA', 'nguyenvana@gmail.com', 'id-nhanviena', HT_DUY);
  chay(m, 0);
  assert.ok(tt(m, 2).startsWith('ĐÃ LÀM: đã cấp quyền Người chỉnh sửa cho ' + CUONG + ' trên Cuong.') && tt(m, 2).includes('Lưu ý: ') &&
    tt(m, 2).includes('Thiếu họ và tên'), tt(m, 2));
  assert.strictEqual(m.t.lay(3, 2), 'nguyenvana@gmail.com');
  assert.ok(tt(m, 3).startsWith('ĐÃ LÀM: đã cấp quyền Người chỉnh sửa cho nguyenvana@gmail.com trên NhanvienA.') &&
    tt(m, 3).includes('Gmail không theo dạng bls.<họ và tên>@gmail.com'), tt(m, 3));
  assert.deepStrictEqual(ghiTen(m.d).sort(), ['quyen:' + ID_CUONG + ':' + CUONG, 'quyen:id-nhanviena:nguyenvana@gmail.com'].sort());
  xuat('ca11-khac-dang', m);
});

bai('Bản 6 ca 9, 10, 11a: Google từ chối Gmail chuẩn (kể cả viết hoa, khác dấu chấm): ĐỦ kèm CHỜ GMAIL, mốc lần đầu, lượt sau thử lại; quá 72 giờ ' +
  'thành LỖI GMAIL, thôi thử; dòng đổi thì xoá mốc', () => {
  for (const o of [X_DUY, 'BLSNguyenVanMau@gmail.com', 'b.l.s.nguyenvanmau@gmail.com']) {
    const m = caiV6(), d = m.d, e = o.toLowerCase();
    bat6(m, 0);
    dongNs(m, 3, 'NhanvienA', o, 'id-nhanviena', HT_DUY);
    d.khongCoTaiKhoan.add(e);
    chay(m, 0);
    const t1 = tt(m, 3), luc1 = m.gio.bay;
    assert.ok(t1.startsWith('ĐỦ: NhanvienA (id-nhanviena)'), o + ': ' + t1);
    assert.ok(t1.includes(' Gmail: CHỜ GMAIL: Google chưa cho cấp quyền cho ' + e + ' (thường do Gmail này chưa được tạo). Lời Google: Invalid argument: ' + e), t1);
    assert.ok(!t1.includes('không theo dạng'), t1);
    assert.strictEqual(m.t.lay(3, 2), o, 'ô giữ nguyên');
    assert.strictEqual(dauNs(m, 3).cho, luc1);
    assert.strictEqual(dauNs(m, 3).loiCuoi, 'Invalid argument: ' + e);
    xuat('ca9-cho-gmail', m);
    const n = d.thuCap;
    chay(m, 60);
    assert.strictEqual(d.thuCap, n + 1, 'lượt sau thử lại');
    assert.strictEqual(dauNs(m, 3).cho, luc1, 'giữ mốc lần đầu');
    chay(m, 72 * 60 - 60);                                              // đúng 72 giờ: vẫn thử
    assert.strictEqual(d.thuCap, n + 2);
    chay(m, 1);                                                         // quá 72 giờ
    assert.strictEqual(d.thuCap, n + 2, 'quá hạn thì thôi thử');
    const t2 = tt(m, 3);
    assert.ok(t2.startsWith('ĐỦ: NhanvienA (id-nhanviena)') && t2.includes(' Gmail: LỖI GMAIL: quá 72 giờ Google vẫn chưa cho cấp quyền cho ' + e +
      '; script thôi tự thử cho tới khi dòng này đổi. Lời Google lần cuối: Invalid argument: ' + e), t2);
    xuat('ca10-loi-gmail-han', m);
    d.khongCoTaiKhoan.clear();
    chay(m, 60);
    assert.strictEqual(d.thuCap, n + 2, 'không thử tới khi dòng đổi');
    assert.deepStrictEqual(d.ghi, []);
    m.t.dat(3, 2, '');                                                  // dòng đổi: xoá ô (chưa từng cấp) thì được điền lại, mốc bị xoá
    chay(m, 0);
    assert.strictEqual(m.t.lay(3, 2), X_DUY);
    assert.strictEqual(dauNs(m, 3).cho, undefined);
    chay(m, 0);
    assert.deepStrictEqual(d.ghi, [['quyen', 'id-nhanviena', X_DUY]]);
  }
});

bai('Bản 6 ca 11 sửa (F1): Gmail khác dạng bị Google từ chối: dòng đủ cấu trúc vẫn ĐỦ kèm "Gmail: LỖI GMAIL: Google không cho cấp quyền"; ' +
  'dòng chưa đủ cấu trúc LỖI như bản 5', () => {
  const m = caiV6();
  bat6(m, 0);
  dongNs(m, 3, 'NhanvienA', 'nguyenvana@gmail.com', 'id-nhanviena', HT_DUY);
  m.d.khongCoTaiKhoan.add('nguyenvana@gmail.com');
  chay(m, 0);
  const t = tt(m, 3);
  assert.ok(t.startsWith('ĐỦ: NhanvienA (id-nhanviena)'), t);
  assert.ok(t.includes(' Gmail: LỖI GMAIL: Google không cho cấp quyền cho nguyenvana@gmail.com. Lời Google: Invalid argument: nguyenvana@gmail.com'), t);
  assert.ok(t.includes('Gmail không theo dạng bls.<họ và tên>@gmail.com'), t);
  assert.strictEqual(m.t.lay(3, 2), 'nguyenvana@gmail.com');
  xuat('ca11-khac-dang-bi-tu-choi', m);
  const d2 = giongThat();
  const m2 = caiXong(d2);
  bat6(m2, 0);
  dongNs(m2, 3, 'NhanvienA', 'nguyenvana@gmail.com', 'id-nhanviena', HT_DUY);
  d2.khongCoTaiKhoan.add('nguyenvana@gmail.com');
  chay(m2, 0);
  assert.ok(tt(m2, 3).startsWith('LỖI: Dừng giữa chừng: Invalid argument: nguyenvana@gmail.com'), tt(m2, 3));
});

bai('Bản 6 ca 12, 13, 17: không tự điền Gmail đang ở trang Thu hồi hay đã từng cấp rồi bị xoá (kể cả thời gian chờ 0), không cấp lại, không gỡ; ' +
  'Gmail tự điền chưa từng cấp mà bị xoá thì được điền lại; trang Thu hồi đọc không được thì không tự điền', () => {
  const m = caiV6();
  bat6(m, 0);
  dongTh(Object.assign(m, { th: m.bang.getSheetByName('Thu hồi') }), 'NhanvienA', 'blsnguyenvanmau@gmail.com', '');
  dongNs(m, 3, 'NhanvienA', '', 'id-nhanviena', HT_DUY);
  chay(m, 0); chay(m, 10);
  assert.strictEqual(m.t.lay(3, 2), '');
  assert.ok(tt(m, 3).startsWith('ĐỦ: ') && tt(m, 3).includes(' Gmail: không tự điền: ' + X_DUY + ' đang ở trang Thu hồi; gõ Gmail tay nếu muốn cấp lại'), tt(m, 3));
  assert.deepStrictEqual(m.d.ghi, []);

  const m2 = caiV6();
  bat6(m2, 0);
  m2.bang.getSheetByName('Thu hồi').dat(1, 1, 'Cột khác');
  dongNs(m2, 3, 'NhanvienA', '', 'id-nhanviena', HT_DUY);
  chay(m2, 0); chay(m2, 10);
  assert.strictEqual(m2.t.lay(3, 2), '', 'trang Thu hồi không đọc được: không tự điền');

  const m3 = caiV6();
  bat6(m3, 0);
  dongNs(m3, 3, 'NhanvienA', '', 'id-nhanviena', HT_DUY);
  chay(m3, 0);
  assert.strictEqual(m3.t.lay(3, 2), X_DUY);
  m3.t.dat(3, 2, ''); chay(m3, 0);                                    // ca 17: chưa từng cấp thì điền lại
  assert.strictEqual(m3.t.lay(3, 2), X_DUY);
  chay(m3, 0);
  assert.deepStrictEqual(m3.d.ghi, [['quyen', 'id-nhanviena', X_DUY]]);
  m3.t.dat(3, 2, '');                                                   // ca 13: xoá sau khi cấp = thu hồi
  chay(m3, 0); chay(m3, 10);
  assert.strictEqual(m3.t.lay(3, 2), '');
  assert.ok(tt(m3, 3).startsWith('ĐỦ: ') && tt(m3, 3).includes(' Gmail: không tự điền: dòng này đã từng cấp quyền cho ' + X_DUY +
    ' rồi bị xoá Gmail (coi như thu hồi); gõ Gmail tay nếu muốn cấp lại'), tt(m3, 3));
  assert.strictEqual(m3.d.ghi.length, 1, 'không gỡ, không cấp lại');
  // bản 7 (QĐ-31, R3): cap lưu Gmail dạng ô B, không còn dạng rút gọn; chỉ nhận đúng một dạng nên chặt như cũ
  assert.deepStrictEqual(dauNs(m3, 3).cap, [X_DUY]);
});

bai('Bản 6 ca 14, 15: trùng họ tên thì chỉ dòng trên được tự điền; Gmail chuẩn trùng Gmail gõ tay ở dòng khác thì không điền; họ tên không ' +
  'tạo được Gmail chuẩn thì lưu ý; các dòng đó vẫn được tạo bàn như dòng thiếu Gmail của bản 5', () => {
  const m = caiV6();
  bat6(m, 0);
  dongNs(m, 3, 'BanA', '', '', 'Nguyễn Văn An');
  dongNs(m, 4, 'BanB', '', '', 'Nguyen Van An');
  dongNs(m, 5, 'BanC', '', '', 'Ab');
  chay(m, 0);
  assert.strictEqual(m.t.lay(3, 2), 'bls.nguyenvanan@gmail.com');
  assert.strictEqual(m.t.lay(4, 2), '');
  assert.ok(tt(m, 4).includes('trùng họ tên với dòng 3, nhập Gmail tay'), tt(m, 4));
  assert.strictEqual(m.t.lay(5, 2), '');
  assert.ok(tt(m, 5).includes('họ và tên không tạo được Gmail chuẩn; gõ Gmail tay'), tt(m, 5));
  for (const b of ['BanA', 'BanB', 'BanC']) assert.strictEqual(m.d.conTen(ID_01, b).length, 1, b);
  assert.deepStrictEqual(m.d.ghi.filter(g => g[0] === 'quyen'), []);

  const m2 = caiV6();
  bat6(m2, 0);
  dongNs(m2, 3, 'BanA', '', '', 'Nguyễn Văn An');
  dongNs(m2, 4, 'BanB', 'blsnguyenvanan@gmail.com', '', '');
  chay(m2, 0);
  assert.strictEqual(m2.t.lay(3, 2), '');
  assert.ok(tt(m2, 3).includes('trùng họ tên với dòng 4, nhập Gmail tay'), tt(m2, 3));

  // review PR-2 P1: dòng trên cùng họ tên đã gõ tay Gmail khác, hay Gmail sai dạng: dòng dưới vẫn không tự điền, không được cấp quyền
  for (const go of ['an.khac@gmail.com', 'an.khac@']) {
    const m3 = caiV6();
    bat6(m3, 0);
    dongNs(m3, 3, 'BanA', go, '', 'Nguyễn Văn An');
    dongNs(m3, 4, 'BanB', '', '', 'Nguyen Van An');
    chay(m3, 0); chay(m3, 10);
    assert.strictEqual(m3.t.lay(4, 2), '', go);
    assert.ok(tt(m3, 4).includes('trùng họ tên với dòng 3, nhập Gmail tay'), go + ': ' + tt(m3, 4));
    const banB = m3.d.conTen(ID_01, 'BanB').map(x => x.id);
    assert.deepStrictEqual(m3.d.ghi.filter(g => g[0] === 'quyen' && (banB.includes(g[1]) || g[2] === 'bls.nguyenvanan@gmail.com')), [], go);
  }
});

bai('Bản 6 ca 16, 18: họ tên đổi sau khi tự điền thì không cấp, báo xoá ô để điền lại; xoá ô thì điền theo họ tên mới; lỗi cấu trúc vẫn LỖI', () => {
  const m = caiV6();
  bat6(m, 0);
  dongNs(m, 3, 'NhanvienA', '', 'id-nhanviena', HT_DUY);
  chay(m, 0);
  assert.strictEqual(m.t.lay(3, 2), X_DUY);
  m.t.dat(3, 7, 'Nguyễn Văn Mẫu Hai');
  chay(m, 0); chay(m, 10);
  assert.strictEqual(m.t.lay(3, 2), X_DUY);
  assert.deepStrictEqual(m.d.ghi, []);
  assert.ok(tt(m, 3).startsWith('ĐỦ: ') && tt(m, 3).includes(' Gmail: họ và tên đã đổi sau khi tự điền; xoá ô Gmail để điền lại'), tt(m, 3));
  m.t.dat(3, 2, '');
  chay(m, 0);
  assert.strictEqual(m.t.lay(3, 2), 'bls.nguyenvanmauhai@gmail.com');

  const m2 = caiV6(d => d.thuMuc('NhanvienA', ID_01));
  bat6(m2, 0);
  dongNs(m2, 3, 'NhanvienA', '', '', HT_DUY);
  chay(m2, 0);
  assert.ok(tt(m2, 3).startsWith('LỖI: Có 2 thư mục "NhanvienA"'), tt(m2, 3));
  assert.strictEqual(m2.t.lay(3, 2), '');
  assert.deepStrictEqual(m2.d.ghi, []);
});

bai('Bản 6 ca 19, 20 (F2): Thu hồi, kiểm trùng và người khác trên thư mục bàn so Gmail theo dạng rút gọn', () => {
  const d = giongNghi(x => { x.muc.get(ID_CUONG).quyen[X_CUONG] = 'EDIT'; });
  const m = thuHoiXong(d);
  batTuDong(m, 0);
  m.t.dat(2, 2, X_CUONG);
  dongTh(m, 'Cuong', 'blsvongoccuong@gmail.com', 'blsvongoccuong@gmail.com');
  sau(m, 0); sau(m, 30);
  assert.ok(ttTh(m).startsWith('LỖI: ') && ttTh(m).includes('vẫn có ở trang Nhân sự (dòng 2)'), ttTh(m));
  assert.deepStrictEqual(d.ghi.filter(g => g[0] === 'go'), []);
  assert.strictEqual(d.muc.get(ID_CUONG).quyen[X_CUONG], 'EDIT');

  dungKhongGhi(giongThat(), [{ hang: 2, ten: 'BanA', email: 'bls.an@gmail.com', thuMuc: '' }, { hang: 3, ten: 'BanB', email: 'blsan@gmail.com', thuMuc: '' }],
    {}, 'Gmail trùng với dòng 3');

  const m2 = caiV6(x => { x.muc.get('id-nhanviena').quyen['blsnguyenvanmau@gmail.com'] = 'EDIT'; });
  bat6(m2, 0);
  dongNs(m2, 3, 'NhanvienA', X_DUY, 'id-nhanviena', HT_DUY);
  chay(m2, 0);
  assert.ok(!tt(m2, 3).includes('còn chia sẻ cho'), tt(m2, 3));
});

bai('Bản 6 ca 21 (P2): Thu hồi xong, không tệp hay đã chép đủ: trạng thái bảo giữ dòng Thu hồi, không còn "Có thể xoá dòng này" ở đâu trong script', () => {
  const d = giongNghi();                                                // có tệp: chép đủ và xác minh
  const m = thuHoiXong(d);
  batTuDong(m, 0);
  dongTh(m, 'Cuong', NGHI, NGHI);
  sau(m, 0);
  assert.ok(ttTh(m).startsWith('ĐÃ THU HỒI, ĐÃ CHÉP ĐỦ VÀ XÁC MINH NỘI DUNG: ') && ttTh(m).includes('. ' + GIU_DONG_TH), ttTh(m));
  assert.ok(!ttTh(m).includes('Có thể xoá dòng này'), ttTh(m));
  const d2 = giongThat(x => { x.muc.get(ID_CUONG).quyen[NGHI] = 'VIEW'; });   // không có tệp của họ
  const m2 = thuHoiXong(d2);
  batTuDong(m2, 0);
  dongTh(m2, 'Cuong', NGHI, NGHI);
  sau(m2, 0);
  assert.ok(ttTh(m2).startsWith('ĐÃ THU HỒI, KHÔNG CÓ TỆP CẦN CHÉP: ') && ttTh(m2).includes('. ' + GIU_DONG_TH), ttTh(m2));
  assert.ok(!ttTh(m2).includes('Có thể xoá dòng này'), ttTh(m2));
  assert.ok(!MA.includes('Có thể xoá dòng này'), 'script vẫn còn chuỗi "Có thể xoá dòng này"');
  // T020: trạng thái cuối khi có tệp script không so được nội dung (Google Tài liệu) cũng bảo giữ dòng
  const d3 = giongNghi(x => { x.tep('Bien ban', x.conTen(ID_CUONG, '1_DangLam')[0].id, { id: 'tep-bienban-0001', chu: NGHI, mime: TAI_LIEU }); });
  const m3 = thuHoiXong(d3);
  batTuDong(m3, 0);
  dongTh(m3, 'Cuong', NGHI, NGHI);
  sau(m3, 0);
  assert.ok(ttTh(m3).startsWith('ĐÃ THU HỒI, ĐÃ CHÉP NHƯNG CHƯA XÁC MINH NỘI DUNG 1 TỆP: ') &&
    ttTh(m3).includes('trước khi coi là đã chép đủ. ' + GIU_DONG_TH), ttTh(m3));
  assert.ok(JSON.parse(m3.th.lay(2, 6)).xong, 'trạng thái cuối');
  assert.ok(!MA.includes('xoá dòng'), 'script vẫn còn chuỗi "xoá dòng"');
});

bai('Bản 6 ca 22 (P2, A2): người đã nghỉ được cấp rồi thu hồi (dòng Thu hồi còn, dòng Nhân sự cũ đã xoá); người mới trùng họ tên ở bàn khác, ' +
  'chờ 0: không tự điền, không cấp, báo Gmail đang ở trang Thu hồi', () => {
  const X_AN = 'bls.nguyenvanan@gmail.com';
  const m = caiV6(), d = m.d;
  m.th = m.bang.getSheetByName('Thu hồi');
  bat6(m, 0);
  dongNs(m, 3, 'BanA', '', '', 'Nguyễn Văn An');
  chay(m, 0); chay(m, 0);                                               // điền rồi cấp
  const banA = d.conTen(ID_01, 'BanA')[0].id;
  assert.deepStrictEqual(d.ghi.filter(g => g[0] === 'quyen'), [['quyen', banA, X_AN]]);
  for (let c = 1; c <= 7; c++) m.t.dat(3, c, '');                       // nghỉ việc: xoá dòng Nhân sự cũ, ghi dòng Thu hồi
  dongTh(m, 'BanA', X_AN, X_AN);
  chay(m, 0);
  assert.ok(ttTh(m).startsWith('ĐÃ THU HỒI, KHÔNG CÓ TỆP CẦN CHÉP: đã gỡ quyền Người chỉnh sửa của ' + X_AN + ' trên BanA') && ttTh(m).includes(GIU_DONG_TH), ttTh(m));
  dongNs(m, 4, 'BanB', '', '', 'Nguyen Van An');
  chay(m, 0); chay(m, 10);
  assert.strictEqual(m.t.lay(4, 2), '');
  const banB = d.conTen(ID_01, 'BanB').map(x => x.id);
  assert.deepStrictEqual(d.ghi.filter(g => g[0] === 'quyen' && (banB.includes(g[1]) || g[1] !== banA)), []);
  assert.strictEqual(d.ghi.filter(g => g[0] === 'quyen').length, 1, 'không cấp lại');
  assert.ok(tt(m, 4).includes('không tự điền: ' + X_AN + ' đang ở trang Thu hồi; gõ Gmail tay nếu muốn cấp lại'), tt(m, 4));
});

// ---------- bản 7: Gmail chuẩn của người giữ Gmail đã thu hồi (spec 018 bản 7, contracts/apps-script-v6.md mục 9) ----------
const X_AN = 'bls.nguyenvanan@gmail.com', TAY_AN = 'an.canhan@gmail.com', HT_AN = 'Nguyễn Văn An';
const NHAN_SO = 'Sổ người giữ Gmail (máy dùng, đừng sửa)';
function capCho(d) { return d.ghi.filter(g => g[0] === 'quyen').map(g => g[2]); }

bai('Bản 7 ca 23 (REV3-1, US3 13a): Gmail gõ tay có quyền từ trước (bản 5 hay chia sẻ tay); nghỉ việc đúng hướng dẫn (xoá ô Gmail, ghi và giữ dòng ' +
  'Thu hồi cho Gmail đó), giữ họ tên: không tự điền, không cấp Gmail chuẩn của người đã nghỉ (chờ 0 và 10)', () => {
  for (const cho of [0, 10]) {
    const m = caiV6(x => { x.muc.get(ID_CUONG).quyen[TAY_AN] = 'EDIT'; }), d = m.d;
    m.th = m.bang.getSheetByName('Thu hồi');
    bat6(m, cho);
    dongNs(m, 2, 'Cuong', TAY_AN, ID_CUONG, HT_AN);
    for (let i = 0; i < 3; i++) chay(m, cho);
    m.t.dat(2, 2, '');
    dongTh(m, 'Cuong', TAY_AN, TAY_AN);
    for (let i = 0; i < 6; i++) chay(m, cho);
    assert.ok(ttTh(m).startsWith('ĐÃ THU HỒI, KHÔNG CÓ TỆP CẦN CHÉP: đã gỡ quyền Người chỉnh sửa của ' + TAY_AN + ' trên Cuong'), 'chờ ' + cho + ': ' + ttTh(m));
    assert.strictEqual(m.t.lay(2, 2), '', 'chờ ' + cho);
    assert.deepStrictEqual(capCho(d).filter(e => e.toLowerCase() === X_AN), [], 'chờ ' + cho);
    assert.ok(tt(m, 2).startsWith('ĐỦ: ') && tt(m, 2).includes(' Gmail: không tự điền'), 'chờ ' + cho + ': ' + tt(m, 2));
    xuat('ca23-rev3-1-cho' + cho, m);
  }
});

bai('Bản 7 ca 24 (REV3-7, US3 13b): người nghỉ ở BanA dùng Gmail gõ tay do bản 6 cấp; nghỉ việc chỉ xoá dòng Nhân sự, ghi và giữ dòng Thu hồi cho ' +
  'Gmail đó (không có dòng Thu hồi cho Gmail chuẩn); người mới "Nguyen Van An" ở BanB: không tự điền, không cấp, báo người giữ', () => {
  const m = caiV6(), d = m.d;
  m.th = m.bang.getSheetByName('Thu hồi');
  bat6(m, 0);
  dongNs(m, 3, 'BanA', TAY_AN, '', HT_AN);
  chay(m, 0); chay(m, 0);
  assert.deepStrictEqual(capCho(d), [TAY_AN]);
  for (let c = 1; c <= 7; c++) m.t.dat(3, c, '');                       // nghỉ việc: chỉ xoá dòng Nhân sự cũ
  dongTh(m, 'BanA', TAY_AN, TAY_AN);
  chay(m, 0);
  assert.ok(ttTh(m).startsWith('ĐÃ THU HỒI, KHÔNG CÓ TỆP CẦN CHÉP: đã gỡ quyền Người chỉnh sửa của ' + TAY_AN + ' trên BanA'), ttTh(m));
  dongNs(m, 4, 'BanB', '', '', 'Nguyen Van An');
  for (let i = 0; i < 4; i++) chay(m, 0);
  assert.strictEqual(m.t.lay(4, 2), '');
  assert.deepStrictEqual(capCho(d), [TAY_AN], 'không lệnh cấp nào cho ' + X_AN);
  assert.ok(tt(m, 4).startsWith('ĐỦ: BanB') && tt(m, 4).includes(' Gmail: không tự điền: ' + X_AN + ' là Gmail chuẩn của người giữ ' + TAY_AN +
    ' đang ở trang Thu hồi; gõ Gmail tay nếu muốn cấp'), tt(m, 4));
  xuat('ca24-rev3-7', m);
});

bai('Bản 7 ca 25 (QĐ-10 b, FR-017e): Gmail ô B đã có quyền Người chỉnh sửa hay Chủ sở hữu trên thư mục bàn từ trước: một lượt tự động tắt, hay B3 = 5, ' +
  'là Dấu có cap đúng dạng ô B; Drive không có lệnh ghi nào', () => {
  for (const q of ['EDIT', 'OWNER']) {
    for (const cai of [[false, 0, PB], [true, 0, PB - 1]]) {
      const m = caiV6(x => { x.muc.get(ID_CUONG).quyen[TAY_AN] = q; }), d = m.d;
      m.cd.dat(1, 2, cai[0]); m.cd.dat(2, 2, cai[1]); m.cd.dat(3, 2, cai[2]);
      dongNs(m, 2, 'Cuong', TAY_AN, ID_CUONG, HT_AN);
      chay(m, 0);
      assert.deepStrictEqual(dauNs(m, 2).cap, [TAY_AN], q + ' ' + JSON.stringify(cai));
      assert.deepStrictEqual(d.ghi, [], q + ' ' + JSON.stringify(cai));
    }
  }
});

bai('Bản 7 ca 26 (QĐ-29, FR-017g, US3 13c): dòng Nhân sự có Gmail bị xoá trước lượt đầu bản 6, chỉ còn dòng Thu hồi cho Gmail đó: chưa rõ người giữ ' +
  'nên không dòng nào được tự điền; dòng Gmail gõ tay vẫn được cấp; dòng Thu hồi và C3 nói chưa rõ người giữ', () => {
  const m = caiV6(x => { x.muc.get(ID_CUONG).quyen[TAY_AN] = 'EDIT'; }), d = m.d;
  m.th = m.bang.getSheetByName('Thu hồi');
  bat6(m, 0);
  dongTh(m, 'Cuong', TAY_AN, TAY_AN);
  dongNs(m, 3, 'BanA', '', '', 'Nguyen Van An');
  dongNs(m, 4, 'BanB', '', '', 'Trần Thị Bích');
  dongNs(m, 5, 'NhanvienA', 'go.tay@gmail.com', 'id-nhanviena', 'Lê Văn Tay');
  chay(m, 0);
  const sTh = ttTh(m);
  chay(m, 10); chay(m, 10);
  for (const h of [3, 4]) {
    assert.strictEqual(m.t.lay(h, 2), '', 'dòng ' + h);
    assert.ok(tt(m, h).includes(' Gmail: không tự điền: trang Thu hồi dòng 2 có ' + TAY_AN + ' chưa rõ họ và tên người giữ; gõ Gmail tay'), tt(m, h));
  }
  assert.deepStrictEqual(capCho(d), ['go.tay@gmail.com']);
  assert.ok(sTh.startsWith('ĐÃ THU HỒI') && sTh.includes('Lưu ý: ') &&
    sTh.includes('chưa rõ họ và tên người giữ Gmail này: script không tự điền Gmail cho dòng nào'), sTh);
  assert.ok(m.cd.lay(3, 3).includes('Trang Thu hồi có dòng 2 chưa rõ họ và tên người giữ Gmail: script không tự điền Gmail cho dòng nào; gõ Gmail tay.'),
    m.cd.lay(3, 3));
});

bai('Bản 7 ca 27 (QĐ-28, QĐ-29, analyze-gl1 F1): ô A5:B5 trang Cài đặt có chữ khác: không bị ghi đè; sổ không dùng được nên mọi dòng Thu hồi chưa rõ ' +
  'người giữ, kể cả dòng có người giữ ở trang Nhân sự hiện tại; không dòng nào được tự điền; C3 nói sổ sai mẫu', () => {
  const E1 = 'binh.cu@gmail.com';
  const m = caiV6(), d = m.d;
  m.th = m.bang.getSheetByName('Thu hồi');
  m.cd.dat(5, 1, 'Ghi chú của anh'); m.cd.dat(5, 2, 'đừng đụng');
  bat6(m, 0);
  dongTh(m, 'NhanvienA', E1, E1);
  dongNs(m, 3, 'NhanvienA', '', 'id-nhanviena', 'Lê Văn Bình');           // dòng dùng lại: họ tên mới, Dấu còn cap của Gmail cũ E1
  m.t.dat(3, 6, JSON.stringify({ fp: 'cu', luc: 0, cap: [E1] }));
  dongNs(m, 4, 'BanB', '', '', 'Nguyen Van An');
  for (let i = 0; i < 4; i++) chay(m, 0);
  assert.deepStrictEqual([m.cd.lay(5, 1), m.cd.lay(5, 2)], ['Ghi chú của anh', 'đừng đụng']);
  assert.deepStrictEqual([m.t.lay(3, 2), m.t.lay(4, 2)], ['', '']);
  assert.deepStrictEqual(capCho(d), []);
  assert.ok(tt(m, 4).includes(' Gmail: không tự điền: trang Thu hồi dòng 2 có ' + E1 + ' chưa rõ họ và tên người giữ; gõ Gmail tay'), tt(m, 4));
  assert.ok(m.cd.lay(3, 3).includes('Ô A5:B5 trang Cài đặt có chữ khác; sổ người giữ Gmail không dùng được.'), m.cd.lay(3, 3));
});

bai('Bản 7 ca 31 (QĐ-28, QĐ-29; analyze-gl1 E1, C1): Gmail tự điền đang chờ cấp (chờ 10); người giữ Gmail vừa thu hồi có cùng Gmail chuẩn, hay trang ' +
  'Thu hồi có dòng chưa rõ, hay trang Thu hồi không đọc được: không cấp quyền cho Gmail tự điền đó', () => {
  for (const kieu of ['nguoi-giu', 'chua-ro', 'doi-tieu-de']) {
    const m = caiV6(), d = m.d;
    m.th = m.bang.getSheetByName('Thu hồi');
    bat6(m, 10);
    dongNs(m, 3, 'BanB', '', '', 'Nguyen Van An');                     // dòng trên: được tự điền (QĐ-18)
    dongNs(m, 4, 'BanA', TAY_AN, '', HT_AN);
    chay(m, 0); chay(m, 10);
    assert.strictEqual(m.t.lay(3, 2), X_AN, kieu);
    assert.deepStrictEqual(capCho(d), [TAY_AN], kieu);
    if (kieu === 'nguoi-giu') {
      for (let c = 1; c <= 7; c++) m.t.dat(4, c, '');
      dongTh(m, 'BanA', TAY_AN, TAY_AN);
    } else if (kieu === 'chua-ro') {
      dongTh(m, 'Cuong', 'la.ai@gmail.com', 'la.ai@gmail.com');
    } else {
      m.th.dat(1, 1, 'Cột khác');
    }
    for (let i = 0; i < 4; i++) chay(m, 10);
    assert.deepStrictEqual(capCho(d).filter(e => e.toLowerCase() === X_AN), [], kieu);
    const lyDo = kieu === 'nguoi-giu' ? 'của người giữ ' + TAY_AN + ' đang ở trang Thu hồi' :
      kieu === 'chua-ro' ? 'trang Thu hồi dòng 2 có la.ai@gmail.com chưa rõ họ và tên người giữ' : 'không đọc được trang Thu hồi';
    assert.ok(tt(m, 3).includes(' Gmail: không cấp quyền: ' + X_AN + ' là Gmail tự điền mà ') && tt(m, 3).includes(lyDo) &&
      tt(m, 3).includes('gõ Gmail khác vào cột B nếu muốn cấp'), kieu + ': ' + tt(m, 3));
  }
});

bai('Bản 7 (QĐ-28, analyze-gl1 E2): dòng đổi họ tên thì sổ giữ cả hai cặp người giữ; thu hồi Gmail đó thì Gmail chuẩn của cả hai họ tên đều không ' +
  'được tự điền ở dòng khác', () => {
  const E = 'nv.cu@gmail.com', XA = 'bls.levananh@gmail.com', XB = 'bls.tranvanbao@gmail.com';
  const m = caiV6(), d = m.d;
  m.th = m.bang.getSheetByName('Thu hồi');
  bat6(m, 0);
  dongNs(m, 3, 'NhanvienA', E, 'id-nhanviena', 'Lê Văn Anh');
  chay(m, 0);
  m.t.dat(3, 7, 'Trần Văn Bảo');
  chay(m, 0);
  assert.deepStrictEqual(JSON.parse(m.cd.lay(5, 2)).so['nvcu@gmail.com'].slice().sort(), ['blslevananh@gmail.com', 'blstranvanbao@gmail.com']);
  for (let c = 1; c <= 7; c++) m.t.dat(3, c, '');
  dongTh(m, 'NhanvienA', E, E);
  dongNs(m, 4, 'BanA', '', '', 'Lê Văn Anh');
  dongNs(m, 5, 'BanB', '', '', 'Trần Văn Bảo');
  for (let i = 0; i < 3; i++) chay(m, 0);
  for (const [h, x] of [[4, XA], [5, XB]]) {
    assert.strictEqual(m.t.lay(h, 2), '', x);
    assert.ok(tt(m, h).includes(' Gmail: không tự điền: ' + x + ' là Gmail chuẩn của người giữ ' + E + ' đang ở trang Thu hồi'), tt(m, h));
  }
  assert.deepStrictEqual(capCho(d), [E]);
});

bai('Bản 7 (QĐ-28, data-model 8a): sau một lượt có dòng người giữ (kể cả khi tự động tắt), A5 là nhãn cố định, B5 là JSON {v:1, so} theo Gmail ' +
  'rút gọn; dòng 4 trống; Drive không có lệnh ghi', () => {
  const m = caiV6();
  dongNs(m, 3, 'NhanvienA', TAY_AN, 'id-nhanviena', HT_AN);
  chay(m, 0);
  assert.strictEqual(m.cd.lay(5, 1), NHAN_SO);
  assert.deepStrictEqual(JSON.parse(m.cd.lay(5, 2)), { v: 1, so: { 'ancanhan@gmail.com': ['blsnguyenvanan@gmail.com'] } });
  assert.deepStrictEqual([m.cd.lay(4, 1), m.cd.lay(4, 2), m.cd.lay(4, 3)], ['', '', '']);
  const b5 = m.cd.lay(5, 2);
  chay(m, 10);
  assert.strictEqual(m.cd.lay(5, 2), b5, 'không đổi thì giữ nguyên');
  assert.deepStrictEqual(m.d.ghi, []);
});

bai('Bản 7 ca 28 (QĐ-30, R5, US3 13e): Google lỗi khi đọc quyền của Gmail ở một dòng Nhân sự: chỉ dòng đó báo LỖI GMAIL (vẫn ĐỦ), không cấp; dòng ' +
  'khác vẫn được tự điền rồi cấp, trang Thu hồi vẫn thu hồi, Lúc kiểm mọi dòng đổi', () => {
  const HONG = 'loi.quyen@gmail.com';
  const m = caiV6(x => { x.muc.get(ID_CUONG).quyen[NGHI] = 'EDIT'; x.hongQuyen = new Set([HONG]); }), d = m.d;
  m.th = m.bang.getSheetByName('Thu hồi');
  // người giữ của NGHI có sẵn trong sổ (không từ cột B), để dòng Thu hồi không bị chiều đóng
  m.cd.dat(5, 1, NHAN_SO); m.cd.dat(5, 2, JSON.stringify({ v: 1, so: { 'nghiviec@gmail.com': ['blsnguoicu@gmail.com'] } }));
  bat6(m, 0);
  dongNs(m, 2, 'Cuong', '', ID_CUONG, HT_CUONG);
  dongNs(m, 3, 'NhanvienA', HONG, 'id-nhanviena', 'Lê Văn Lỗi');
  dongTh(m, 'Cuong', NGHI, NGHI);
  chay(m, 0);
  for (const h of [2, 3]) assert.strictEqual(m.t.lay(h, 5).getTime(), m.gio.bay, 'Lúc kiểm dòng ' + h);
  assert.strictEqual(m.th.lay(2, 5).getTime(), m.gio.bay, 'Lúc kiểm dòng Thu hồi');
  assert.strictEqual(m.t.lay(2, 2), X_CUONG);
  assert.ok(ttTh(m).startsWith('ĐÃ THU HỒI, KHÔNG CÓ TỆP CẦN CHÉP: đã gỡ quyền Người chỉnh sửa của ' + NGHI + ' trên Cuong'), ttTh(m));
  chay(m, 0);
  for (const h of [2, 3]) assert.strictEqual(m.t.lay(h, 5).getTime(), m.gio.bay, 'Lúc kiểm dòng ' + h);
  assert.ok(tt(m, 3).startsWith('ĐỦ: NhanvienA (id-nhanviena)') &&
    tt(m, 3).includes(' Gmail: LỖI GMAIL: không đọc được quyền của ' + HONG + ' trên Drive. Lời Google: '), tt(m, 3));
  assert.deepStrictEqual(capCho(d), [X_CUONG]);
});

bai('Bản 7 ca 29 (QĐ-30, R5): Google lỗi khi đọc quyền của Gmail ở một dòng Thu hồi: chỉ dòng đó LỖI, dòng Thu hồi khác vẫn thu hồi', () => {
  const HONG = 'loi.quyen@gmail.com';
  const d = giongThat(x => { x.muc.get(ID_CUONG).quyen[NGHI] = 'EDIT'; x.muc.get('id-nhanviena').quyen[HONG] = 'EDIT'; x.hongQuyen = new Set([HONG]); });
  const m = thuHoiXong(d);
  batTuDong(m, 0);
  dongTh(m, 'NhanvienA', HONG, HONG, 2);
  dongTh(m, 'Cuong', NGHI, NGHI, 3);
  sau(m, 0);
  assert.ok(ttTh(m, 2).startsWith('LỖI: Không đọc được Drive cho dòng này: '), ttTh(m, 2));
  assert.ok(ttTh(m, 3).startsWith('ĐÃ THU HỒI, KHÔNG CÓ TỆP CẦN CHÉP: đã gỡ quyền Người chỉnh sửa của ' + NGHI + ' trên Cuong'), ttTh(m, 3));
  assert.deepStrictEqual(d.ghi.filter(g => g[0] === 'go'), [['go', ID_CUONG, NGHI]]);
  assert.strictEqual(d.muc.get('id-nhanviena').quyen[HONG], 'EDIT');
});

bai('Bản 7 ca 30 (QĐ-31, R3): Dấu cap lưu Gmail dạng ô B; xoá ô Gmail thì câu "đã từng cấp" in đúng Gmail đã cấp; Dấu cũ cap dạng rút gọn vẫn chặn', () => {
  const m = caiV6(), d = m.d;
  bat6(m, 0);
  dongNs(m, 3, 'NhanvienA', TAY_AN, 'id-nhanviena', HT_AN);
  chay(m, 0);
  assert.deepStrictEqual(capCho(d), [TAY_AN]);
  assert.deepStrictEqual(dauNs(m, 3).cap, [TAY_AN]);
  m.t.dat(3, 2, '');                                                    // không có dòng Thu hồi: câu là khong-dien-da-cap
  chay(m, 0); chay(m, 10);
  assert.strictEqual(m.t.lay(3, 2), '');
  assert.ok(tt(m, 3).includes(' Gmail: không tự điền: dòng này đã từng cấp quyền cho ' + TAY_AN +
    ' rồi bị xoá Gmail (coi như thu hồi); gõ Gmail tay nếu muốn cấp lại'), tt(m, 3));
  assert.ok(!tt(m, 3).includes('ancanhan@gmail.com'), tt(m, 3));
  assert.deepStrictEqual(capCho(d), [TAY_AN]);

  const m2 = caiV6();                                                   // Dấu cũ (bản 6 trước R3): cap dạng rút gọn
  bat6(m2, 0);
  dongNs(m2, 3, 'NhanvienA', '', 'id-nhanviena', HT_AN);
  m2.t.dat(3, 6, JSON.stringify({ fp: 'cu', luc: 0, cap: ['ancanhan@gmail.com'] }));
  chay(m2, 0); chay(m2, 10);
  assert.strictEqual(m2.t.lay(3, 2), '');
  assert.ok(tt(m2, 3).includes(' Gmail: không tự điền: dòng này đã từng cấp quyền cho ancanhan@gmail.com'), tt(m2, 3));
  assert.deepStrictEqual(capCho(m2.d), []);
});

// ---------- bản 7 sửa theo review-pr2-gl1-v1 (P1 = S1', N1): "rõ người giữ" chỉ khi đã thấy Gmail ở cột B cùng họ tên ----------
const C3_CHUA_RO = 'chưa rõ họ và tên người giữ Gmail: script không tự điền Gmail cho dòng nào';

bai('Bản 7 ADV-04 (review-pr2-gl1-v1 P1): dòng chưa có họ tên lúc Gmail gõ tay ở cột B; nghỉ việc đúng hướng dẫn; dùng lại dòng cho người mới ' +
  '(họ tên khác): chiều đóng KHÔNG tự hết, sổ ghi "?" cho Gmail đã thu hồi, người mới trùng họ tên người cũ không được điền, không được cấp', () => {
  const m = caiV6(x => { x.muc.get(ID_CUONG).quyen[TAY_AN] = 'EDIT'; }), d = m.d;
  m.th = m.bang.getSheetByName('Thu hồi');
  bat6(m, 0);
  dongNs(m, 2, 'Cuong', TAY_AN, ID_CUONG, '');                          // người điều hành chưa nhập họ tên
  chay(m, 0); chay(m, 0);
  m.t.dat(2, 2, '');                                                    // nghỉ việc: xoá ô Gmail, ghi và giữ dòng Thu hồi
  dongTh(m, 'Cuong', TAY_AN, TAY_AN);
  chay(m, 0);
  assert.ok(m.cd.lay(3, 3).includes(C3_CHUA_RO), 'sau nghỉ: ' + m.cd.lay(3, 3));
  m.t.dat(2, 7, 'Lê Văn Bình');                                         // bàn Cuong giao cho người mới
  chay(m, 0);
  assert.ok(m.cd.lay(3, 3).includes(C3_CHUA_RO), 'sau khi dùng lại dòng: ' + m.cd.lay(3, 3));
  dongNs(m, 3, 'BanB', '', '', 'Nguyen Van An');
  for (let i = 0; i < 4; i++) chay(m, 0);
  assert.ok(m.cd.lay(3, 3).includes(C3_CHUA_RO), 'cuối: ' + m.cd.lay(3, 3));
  // review-pr2-gl1-v2: luật chặt QĐ-28 ghi "?" cho Gmail thấy ở cột B của dòng chưa có họ tên, thay vì bỏ trống Gmail đó trong sổ
  let soE = [];
  try { soE = JSON.parse(m.cd.lay(5, 2)).so['ancanhan@gmail.com'] || []; } catch (e) { soE = []; }   // B5 trống hay không có E: rỗng
  assert.ok(soE.includes('?'), 'sổ: ' + m.cd.lay(5, 2));
  assert.strictEqual(m.t.lay(3, 2), '');
  assert.deepStrictEqual(capCho(d).filter(e => e.toLowerCase() === X_AN), []);
  xuat('adv04-dung-lai', m);
});

bai('Bản 7 ADV-04b (review-pr2-gl1-v1 P1): như ADV-04 nhưng nhập lại họ tên NGƯỜI CŨ vào dòng cũ sau khi xoá ô Gmail: chiều đóng, ' +
  'không điền, không cấp Gmail chuẩn người cũ', () => {
  const m = caiV6(x => { x.muc.get(ID_CUONG).quyen[TAY_AN] = 'EDIT'; }), d = m.d;
  m.th = m.bang.getSheetByName('Thu hồi');
  bat6(m, 0);
  dongNs(m, 2, 'Cuong', TAY_AN, ID_CUONG, '');
  chay(m, 0); chay(m, 0);
  m.t.dat(2, 2, '');
  dongTh(m, 'Cuong', TAY_AN, TAY_AN);
  chay(m, 0);
  m.t.dat(2, 7, HT_AN);
  dongNs(m, 3, 'BanB', '', '', 'Nguyen Van An');
  for (let i = 0; i < 4; i++) chay(m, 0);
  assert.ok(m.cd.lay(3, 3).includes(C3_CHUA_RO), m.cd.lay(3, 3));
  assert.deepStrictEqual([m.t.lay(2, 2), m.t.lay(3, 2)], ['', '']);
  assert.deepStrictEqual(capCho(d).filter(e => e.toLowerCase() === X_AN), []);
  xuat('adv04b-ho-ten-cu', m);
});

bai('Bản 7 ADV-06b (review-pr2-gl1-v1 N1): sổ có cặp của dòng người nghỉ đã dùng lại; chỉ xoá B5 (A5 còn nhãn); người mới trùng họ tên ' +
  'người cũ: không điền, không cấp Gmail chuẩn người cũ', () => {
  const m = caiV6(), d = m.d;
  m.th = m.bang.getSheetByName('Thu hồi');
  bat6(m, 0);
  dongNs(m, 3, 'BanA', TAY_AN, '', HT_AN);
  chay(m, 0); chay(m, 0);
  m.t.dat(3, 2, '');
  dongTh(m, 'BanA', TAY_AN, TAY_AN);
  m.t.dat(3, 7, 'Lê Văn Bình');                                         // dùng lại dòng BanA cho người mới
  chay(m, 0);
  m.cd.dat(5, 2, '');                                                   // chỉ xoá ô dữ liệu của sổ
  dongNs(m, 4, 'BanB', '', '', 'Nguyen Van An');
  for (let i = 0; i < 4; i++) chay(m, 0);
  assert.strictEqual(m.t.lay(4, 2), '');
  assert.deepStrictEqual(capCho(d).filter(e => e.toLowerCase() === X_AN), []);
  assert.ok(m.cd.lay(3, 3).includes(C3_CHUA_RO), 'C3: ' + m.cd.lay(3, 3));
  xuat('adv06b-xoa-b5', m);
});

// ---------- bản 7 sửa theo review-pr2-gl1-v2 (P1 = S1''): Gmail từng thấy ở cột B của dòng chưa có họ tên thì sổ có "?" và chiều đóng ----------
bai('Bản 7 R2-01 (review-pr2-gl1-v2 P1): dòng chưa có họ tên khi bản 6 thấy Gmail ở cột B; nhập họ tên NGƯỜI MỚI khi ô Gmail còn Gmail người cũ, ' +
  'một lượt, rồi nghỉ việc đúng hướng dẫn: chiều đóng, sổ có "?", người mới trùng họ tên người cũ không được điền, không được cấp', () => {
  const m = caiV6(x => { x.muc.get(ID_CUONG).quyen[TAY_AN] = 'EDIT'; }), d = m.d;
  m.th = m.bang.getSheetByName('Thu hồi');
  bat6(m, 0);
  dongNs(m, 2, 'Cuong', TAY_AN, ID_CUONG, '');                          // người điều hành chưa nhập họ tên
  chay(m, 0); chay(m, 0);
  m.t.dat(2, 7, 'Lê Văn Bình');                                         // bàn giao: nhập họ tên người mới trước, Gmail người cũ còn ở cột B
  chay(m, 0);
  m.t.dat(2, 2, '');                                                    // rồi nghỉ việc: xoá ô Gmail, ghi và giữ dòng Thu hồi
  dongTh(m, 'Cuong', TAY_AN, TAY_AN);
  chay(m, 0);
  dongNs(m, 3, 'BanB', '', '', 'Nguyen Van An');
  for (let i = 0; i < 4; i++) chay(m, 0);
  assert.strictEqual(m.t.lay(3, 2), '', 'LỖ: tự điền Gmail chuẩn của người đã nghỉ cho bàn người mới');
  assert.deepStrictEqual(capCho(d).filter(e => e.toLowerCase() === X_AN), [], 'LỖ: cấp Gmail chuẩn của người đã nghỉ cho bàn người mới');
  assert.ok(m.cd.lay(3, 3).includes(C3_CHUA_RO), 'cuối: ' + m.cd.lay(3, 3));
  let soE = [];
  try { soE = JSON.parse(m.cd.lay(5, 2)).so['ancanhan@gmail.com'] || []; } catch (e) { soE = []; }
  assert.ok(soE.includes('?'), 'sổ: ' + m.cd.lay(5, 2));
  xuat('r2-01-ban-giao', m);
});

bai('Bản 7 R2-01b (review-pr2-gl1-v2 P1): như R2-01 nhưng lượt bàn giao chạy khi tự động TẮT; bật tự động sau: chiều đóng, không điền, không cấp', () => {
  const m = caiV6(x => { x.muc.get(ID_CUONG).quyen[TAY_AN] = 'EDIT'; }), d = m.d;
  m.th = m.bang.getSheetByName('Thu hồi');
  m.cd.dat(1, 2, false); m.cd.dat(2, 2, 0); m.cd.dat(3, 2, PB);
  dongNs(m, 2, 'Cuong', TAY_AN, ID_CUONG, '');
  chay(m, 0);
  m.t.dat(2, 7, 'Lê Văn Bình');
  chay(m, 0);
  m.t.dat(2, 2, '');
  dongTh(m, 'Cuong', TAY_AN, TAY_AN);
  m.cd.dat(1, 2, true);
  chay(m, 0);
  dongNs(m, 3, 'BanB', '', '', 'Nguyen Van An');
  for (let i = 0; i < 4; i++) chay(m, 0);
  assert.strictEqual(m.t.lay(3, 2), '', 'LỖ (tự động tắt lúc bàn giao)');
  assert.deepStrictEqual(capCho(d).filter(e => e.toLowerCase() === X_AN), [], 'LỖ (tự động tắt lúc bàn giao)');
  assert.ok(m.cd.lay(3, 3).includes(C3_CHUA_RO), 'cuối: ' + m.cd.lay(3, 3));
  xuat('r2-01b-tu-dong-tat', m);
});

bai('Bản 7 R2-01e (GIỚI HẠN đã ghi trong tài liệu, không phải hành vi mong muốn): họ tên người kế nhiệm đã ở dòng TRƯỚC lượt đầu bản 6, ' +
  'Gmail người cũ còn ở cột B; nghỉ việc đúng hướng dẫn: sổ coi người kế nhiệm là người giữ, không chiều đóng, người mới trùng họ tên người cũ được tự điền', () => {
  const m = caiV6(x => { x.muc.get(ID_CUONG).quyen[TAY_AN] = 'EDIT'; });
  m.th = m.bang.getSheetByName('Thu hồi');
  bat6(m, 0);
  dongNs(m, 2, 'Cuong', TAY_AN, ID_CUONG, 'Lê Văn Bình');               // lượt đầu bản 6 đã thấy Gmail An cùng họ tên Bình
  chay(m, 0); chay(m, 0);
  m.t.dat(2, 2, '');
  dongTh(m, 'Cuong', TAY_AN, TAY_AN);
  chay(m, 0);
  dongNs(m, 3, 'BanB', '', '', 'Nguyen Van An');
  for (let i = 0; i < 4; i++) chay(m, 0);
  let soE = [];
  try { soE = JSON.parse(m.cd.lay(5, 2)).so['ancanhan@gmail.com'] || []; } catch (e) { soE = []; }
  assert.deepStrictEqual(soE, ['blslevanbinh@gmail.com'], 'sổ: ' + m.cd.lay(5, 2));
  assert.ok(!m.cd.lay(3, 3).includes(C3_CHUA_RO), 'C3: ' + m.cd.lay(3, 3));
  assert.strictEqual(m.t.lay(3, 2), X_AN);
  xuat('r2-01e-gioi-han', m);
});

// ---------- bản 7 (B36): bàn tự đăng ký bằng Gmail bls.<tên>, mã xác minh ----------
const goiTrang = (m, q) => m.ctx.doGet({ parameter: q }).chu;
const dk = (ban, ma) => ({ ban, gmail: 'bls.' + ban + '@gmail.com', ma: ma || MA_XM });

const maCat = (m, ban) => JSON.parse(m.tinhChat['ma-xac-minh:' + ban]);
const NGAY = 86400000;

bai('Bản 7: trang ghi (doGet) thêm dòng [tên, , , , , , tên] (ô chữ) và cất mã; chỉ tài khoản mẹ mở, đúng dạng, bản đã duyệt; trùng bàn, Gmail ' +
  'hay tên Windows giữ chỗ thì không ghi', () => {
  const m = caiV6(); bat6(m, 0);
  m.t.dat(2, 7, HT_CUONG);
  const cuoi = m.t.getLastRow(), ghiTruoc = m.d.ghi.length;
  for (const q of [{}, { ban: 'nhanviend', gmail: 'bls.nhanviend@gmail.com' }, { ban: 'NhanvienD', gmail: 'bls.NhanvienD@gmail.com', ma: MA_XM }, { ban: 'nhanviend', gmail: 'bls.mai@gmail.com', ma: MA_XM },
    dk('nhanviend', MA_XM.toUpperCase()), dk('nhanviend', MA_XM.slice(1)), dk('la'), dk('a'.repeat(27)), dk('nhanviend/..'), dk('nhânviend'), { ban: 'nhanviend', gmail: 'BLS.nhanviend@gmail.com', ma: MA_XM },
    { ban: 'nhanviend', gmail: 'bls.nhanviend@gmail.com ', ma: MA_XM }, dk('nul'), dk('con'), dk('com1'), dk('lpt9')]) {
    assert.ok(goiTrang(m, q).startsWith('Không ghi'), JSON.stringify(q));
  }
  assert.strictEqual(m.t.getLastRow(), cuoi);
  assert.deepStrictEqual(m.tinhChat, {});
  const kq = goiTrang(m, dk('nhanviend'));
  assert.ok(kq.startsWith('Đã ghi bàn nhanviend'), kq);
  const h = cuoi + 1;
  assert.strictEqual(m.t.getLastRow(), h);
  assert.deepStrictEqual([1, 2, 3, 7].map(c => m.t.lay(h, c)), ['nhanviend', '', '', 'nhanviend']);   // Gmail chuẩn của họ tên "nhanviend" đúng là bls.nhanviend@gmail.com
  assert.deepStrictEqual([1, 7].map(c => m.t.dinhDang.get(h + ',' + c)), ['@', '@']);      // NÊN SỬA 7: ô chữ, tên như 000123 không thành số
  assert.deepStrictEqual(maCat(m, 'nhanviend'), { ma: MA_XM, luc: m.gio.bay });
  for (const c of ['cuong', 'vongoccuong']) assert.ok(goiTrang(m, dk(c)).startsWith('Không ghi'), c);   // trùng bàn Cuong; trùng Gmail chuẩn họ tên
  m.cd.dat(3, 2, PB - 1);                                                                  // bản 7 chưa duyệt
  assert.ok(goiTrang(m, dk('mai')).startsWith('Không ghi'));
  m.cd.dat(3, 2, PB);
  const khac = moi(m.d, { bang: m.bang, dangChay: 'khac@gmail.com', tinhChat: m.tinhChat });   // không chạy bằng tài khoản mẹ
  assert.ok(khac.ctx.doGet({ parameter: dk('mai') }).chu.startsWith('Không ghi'));
  for (const ai of ['la@gmail.com', '']) {                                                  // NÊN SỬA 6: người mở không phải tài khoản mẹ (triển khai nhầm "Bất kỳ ai")
    const mo = moi(m.d, { bang: m.bang, nguoiMo: ai, tinhChat: m.tinhChat });
    assert.ok(mo.ctx.doGet({ parameter: dk('mai') }).chu.startsWith('Không ghi'), ai);
  }
  assert.strictEqual(m.t.getLastRow(), h);
  assert.deepStrictEqual(m.d.ghi.slice(ghiTruoc), []);                                     // trang ghi không ghi gì lên Drive
});

bai('Bản 7 (C4): trang ghi không thay mã đang cất còn hạn (trang lạ gọi địa chỉ này không phá được lượt đang chờ); gọi lại cùng mã không đổi gì; ' +
  'hết 7 ngày thì nhận mã mới; dòng có Gmail khác thì không ghi', () => {
  const m = caiV6(); bat6(m, 0);
  assert.ok(goiTrang(m, dk('nhanviend')).startsWith('Đã ghi bàn nhanviend'));
  const h = m.t.getLastRow(), luc = m.gio.bay;
  m.gio.bay += 60000;
  assert.ok(goiTrang(m, dk('nhanviend')).startsWith('Đã ghi bàn nhanviend'));                         // máy chủ mở lại cùng mã
  assert.ok(goiTrang(m, dk('nhanviend', 'f'.repeat(32))).startsWith('Không ghi'));               // mã khác trong hạn
  assert.deepStrictEqual([m.t.getLastRow(), maCat(m, 'nhanviend')], [h, { ma: MA_XM, luc }]);
  m.gio.bay = luc + 7 * NGAY;
  assert.ok(goiTrang(m, dk('nhanviend', 'f'.repeat(32))).startsWith('Đã ghi bàn nhanviend'));          // hết hạn: nhận mã mới, không thêm dòng
  assert.deepStrictEqual([m.t.getLastRow(), maCat(m, 'nhanviend').ma], [h, 'f'.repeat(32)]);
  m.t.dat(h, 2, 'nhanviend.khac@gmail.com');                                                     // dòng nhanviend đã có Gmail khác: không ghi đè, không cất mã
  m.gio.bay += 8 * NGAY;
  assert.ok(goiTrang(m, dk('nhanviend', 'e'.repeat(32))).startsWith('Không ghi'));
  assert.strictEqual(maCat(m, 'nhanviend').ma, 'f'.repeat(32));
});

bai('Bản 7 (F4): bàn tự đăng ký trùng thư mục hay tệp có sẵn trong 01 (người cũ): trang ghi không thêm dòng; dòng như vậy có sẵn trên bảng ' +
  'thì lượt định kỳ báo LỖI, không nhận thư mục cũ, không chia sẻ, không đặt mã', () => {
  const m = caiV6(); bat6(m, 0);
  const cu = m.d.thuMuc('hung', ID_01);
  m.d.tep('tuan', ID_01);
  const cuoi = m.t.getLastRow();
  for (const b of ['hung', 'tuan']) assert.ok(goiTrang(m, dk(b)).startsWith('Không ghi'), b);
  assert.strictEqual(m.t.getLastRow(), cuoi);
  assert.deepStrictEqual(m.tinhChat, {});
  const h = cuoi + 1;                                                                      // dòng chép tay vào bảng, mã đã cất từ trước
  m.t.dat(h, 1, 'hung'); m.t.dat(h, 7, 'hung');
  m.tinhChat['ma-xac-minh:hung'] = JSON.stringify({ ma: MA_XM, luc: m.gio.bay });
  for (let i = 0; i < 5; i++) chay(m, 1);
  assert.ok(tt(m, h).startsWith('LỖI'), tt(m, h));
  assert.ok(tt(m, h).includes('thư mục có sẵn'), tt(m, h));
  assert.strictEqual(m.t.lay(h, 3), '');                                                   // không ghi mã thư mục cũ
  assert.strictEqual(m.d.quyenCua(m.d.muc.get(cu), 'bls.hung@gmail.com'), 'NONE');
  assert.deepStrictEqual(m.d.con(cu, 'tep'), []);
});

for (const [ca, hong] of [['lúc tạo ngăn', d => { d.hongTao = new Set([NGAN[0]]); }], ['lúc tắt chia sẻ lại', d => { d.hongKhoa = new Set(['nhanviend']); }]]) bai(
  'Bản 7 (review delta, PHẢI SỬA 1): Drive lỗi một lần sau khi tạo thư mục bàn tự đăng ký (' + ca + '): lượt đó vẫn ghi ô mã, ' +
  'các lượt sau tạo ngăn thiếu, cấp quyền, đặt mã; thư mục chính script vừa tạo không bị coi là thư mục người cũ', () => {
  const m = caiV6(); bat6(m, 0);
  const h = m.t.getLastRow() + 1;
  assert.ok(goiTrang(m, dk('nhanviend')).startsWith('Đã ghi'));
  hong(m.d);
  const ds = [];
  for (let i = 0; i < 8; i++) { chay(m, 1); ds.push(tt(m, h)); }
  assert.strictEqual((m.d.hongTao || m.d.hongKhoa).size, 0, 'lỗi tạm chưa xảy ra');
  assert.ok(ds.some(s => s.includes('Dừng giữa chừng')), ds.join(' || '));
  const f = m.d.conTen(ID_01, 'nhanviend');
  assert.strictEqual(f.length, 1);
  assert.strictEqual(m.t.lay(h, 3), f[0].id);
  assert.ok(tt(m, h).startsWith('ĐỦ'), ds.join(' || '));
  for (const n of NGAN) assert.strictEqual(m.d.conTen(f[0].id, n).length, 1, n);
  assert.strictEqual(m.d.quyenCua(f[0], 'bls.nhanviend@gmail.com'), 'EDIT');
  assert.deepStrictEqual(m.d.con(f[0].id, 'tep').filter(x => x.ten === TEP_MA).map(x => x.noiDung), [MA_XM]);
});

bai('Bản 7: lượt định kỳ đặt mã vào ma-xac-minh.txt trong thư mục bàn khi Gmail của dòng đã có quyền, rồi đánh dấu đã đặt (giữ 7 ngày); ' +
  'tự động tắt thì không; hết hạn thì bỏ mã, đăng ký lại ghi đè đúng tệp của tài khoản mẹ; tệp cùng tên của người khác thì không ghi', () => {
  const m = caiV6(); bat6(m, 0);
  const h = m.t.getLastRow() + 1, luc = m.gio.bay;
  assert.ok(goiTrang(m, dk('nhanviend')).startsWith('Đã ghi'));
  m.cd.dat(1, 2, false);
  chay(m, 1); chay(m, 1);
  assert.deepStrictEqual(m.d.ghi.filter(g => g[0] === 'tep-ma'), []);
  bat6(m, 0);
  for (let i = 0; i < 5; i++) chay(m, 1);
  const f = m.d.conTen(ID_01, 'nhanviend')[0];
  assert.ok(f, 'đã tạo thư mục nhanviend: ' + tt(m, h));
  assert.strictEqual(m.d.quyenCua(f, 'bls.nhanviend@gmail.com'), 'EDIT');
  const tepMa = () => m.d.con(f.id, 'tep').filter(x => x.ten === TEP_MA && !x.rac);
  assert.deepStrictEqual(tepMa().map(x => [x.noiDung, x.chu]), [[MA_XM, ME]]);
  assert.deepStrictEqual(maCat(m, 'nhanviend'), { ma: MA_XM, luc, dat: true });
  assert.ok(goiTrang(m, dk('nhanviend', 'e'.repeat(32))).startsWith('Không ghi'));               // C4: đã đặt mà còn hạn: không thay
  chay(m, 1);
  assert.deepStrictEqual(tepMa().map(x => x.noiDung), [MA_XM]);
  m.gio.bay = luc + 7 * NGAY;
  chay(m, 1);                                                                              // hết hạn: bỏ mã đã cất
  assert.deepStrictEqual(m.tinhChat, {});
  assert.ok(goiTrang(m, dk('nhanviend', 'e'.repeat(32))).startsWith('Đã ghi'));
  chay(m, 1);
  assert.deepStrictEqual(tepMa().map(x => [x.noiDung, x.chu]), [['e'.repeat(32), ME]]);
  tepMa()[0].chu = 'bls.nhanviend@gmail.com';                                                    // tệp do người khác giữ: không ghi đè, giữ mã, báo
  m.gio.bay += 7 * NGAY;
  chay(m, 1);
  goiTrang(m, dk('nhanviend', 'd'.repeat(32)));
  chay(m, 1);
  assert.deepStrictEqual(tepMa().map(x => x.noiDung), ['e'.repeat(32)]);
  assert.strictEqual(maCat(m, 'nhanviend').ma, 'd'.repeat(32));
  assert.ok(!maCat(m, 'nhanviend').dat);
  assert.ok(m.cd.lay(3, 3).includes(TEP_MA), m.cd.lay(3, 3));
});

bai('Bản 7 (C6): người khác thấy được thư mục bàn (quyền trên 01 kế thừa xuống, quyền trên thư mục bàn, trên tệp mã có sẵn) hay có đường liên kết: ' +
  'không đặt mã, giữ mã, báo ở C3; gỡ xong thì đặt', () => {
  const m = caiV6(); bat6(m, 0);
  assert.ok(goiTrang(m, dk('nhanviend')).startsWith('Đã ghi'));
  m.d.muc.get(ID_01).quyen['ke.toan@gmail.com'] = 'VIEW';                                   // người xem thư mục nhân sự: thấy mọi bàn
  for (let i = 0; i < 5; i++) chay(m, 1);
  const f = m.d.conTen(ID_01, 'nhanviend')[0];
  assert.ok(f && m.d.quyenCua(f, 'bls.nhanviend@gmail.com') === 'EDIT');
  const tepMa = () => m.d.con(f.id, 'tep').filter(x => x.ten === TEP_MA && !x.rac);
  assert.deepStrictEqual(tepMa(), []);
  assert.ok(m.cd.lay(3, 3).includes('ke.toan@gmail.com'), m.cd.lay(3, 3));
  assert.ok(!maCat(m, 'nhanviend').dat);
  delete m.d.muc.get(ID_01).quyen['ke.toan@gmail.com'];
  f.quyen['nguoi.la@gmail.com'] = 'COMMENT';                                               // người khác trên chính thư mục bàn
  chay(m, 1);
  assert.deepStrictEqual(tepMa(), []);
  delete f.quyen['nguoi.la@gmail.com'];
  f.link = 'ANYONE_WITH_LINK';                                                             // đường liên kết
  chay(m, 1);
  assert.deepStrictEqual(tepMa(), []);
  f.link = 'PRIVATE';
  chay(m, 1);
  assert.deepStrictEqual(tepMa().map(x => x.noiDung), [MA_XM]);
  assert.strictEqual(maCat(m, 'nhanviend').dat, true);
  tepMa()[0].quyen['ban.be@gmail.com'] = 'VIEW';                                            // tệp mã có sẵn chia sẻ cho người khác
  m.gio.bay += 7 * NGAY;
  chay(m, 1);
  assert.ok(goiTrang(m, dk('nhanviend', 'c'.repeat(32))).startsWith('Đã ghi'));
  chay(m, 1);
  assert.deepStrictEqual(tepMa().map(x => x.noiDung), [MA_XM]);
  assert.ok(m.cd.lay(3, 3).includes('ban.be@gmail.com'), m.cd.lay(3, 3));
});

// ---------- tĩnh ----------
bai('Không bài nào gọi hàm Drive ngoài danh sách được phép (xoá, đổi tên, chuyển, đổi chủ, đổi chia sẻ, tạo ở gốc Drive, ghi lên tệp gốc)', () => {
  assert.deepStrictEqual(CAM, []);
});

bai('Mã script: ghi Drive chỉ bằng createFolder, setShareableByEditors(false), addEditor, Drive.Permissions.create; gỡ quyền chỉ trong goQuyen_ ' +
  '(chỉ lamThuHoi_ gọi), chép và ghi mô tả bản chép chỉ trong lamThuHoi_; không xoá, chuyển, đổi chủ, đổi chia sẻ bằng link', () => {
  const cam = ['setTrashed', 'revokePermissions', 'moveTo', 'setSharing', 'setOwner', 'addViewer', 'addCommenter', 'removeCommenter',
    'createShortcut', 'removeFolder', 'removeFile', 'addFolder', 'addFile', 'getRootFolder', 'deleteSheet', 'deleteTrigger',
    'searchFolders', '.delete(', '.update(', '.remove(', 'MailApp', 'GmailApp', 'UrlFetchApp', 'DocumentApp'];
  const ma = MA.replace(/\/\*[\s\S]*?\*\//g, '').replace(/\/\/.*$/gm, '');
  for (const c of cam) assert.ok(!ma.includes(c), 'script có ' + c);
  const ham = (ten) => { const i = ma.indexOf('function ' + ten + '('); assert.ok(i >= 0, ten); const j = ma.indexOf('\nfunction ', i + 1); return ma.slice(i, j < 0 ? undefined : j); };
  const dem = (x, c) => x.split(c).length - 1;
  for (const c of ['.removeEditor(', '.removeViewer(']) { assert.strictEqual(dem(ma, c), 1, c); assert.strictEqual(dem(ham('goQuyen_'), c), 1, c); }
  assert.strictEqual(dem(ma, 'goQuyen_('), 2);
  assert.strictEqual(dem(ham('lamThuHoi_'), 'goQuyen_('), 1);
  for (const [c, n] of [['.makeCopy(', 1], ['.setDescription(', 2]]) { assert.strictEqual(dem(ma, c), n, c); assert.strictEqual(dem(ham('lamThuHoi_'), c), n, c); }
  assert.ok(/var ban = t\.tep\.makeCopy\([^;]*\);\s*ban\.setDescription\(moTaBan_\(t, ban\.getId\(\), p\.email, ngay, 'đang kiểm'\)\);/.test(ham('lamThuHoi_')),
    'mô tả (mã tệp gốc và mã của chính bản chép) ghi lên bản vừa chép ngay sau khi chép');
  assert.deepStrictEqual(ham('lamThuHoi_').match(/moTaBan_\([^,]*, [^,]*,/g), ['moTaBan_(t, ban.getId(),', 'moTaBan_(t, ban.getId(),'],
    'cả hai lần ghi mô tả mang mã của chính bản vừa chép');
  assert.strictEqual(dem(ham('lamThuHoi_'), 'ban.setDescription('), 2, 'mô tả chỉ ghi lên bản vừa chép');
  assert.ok(/if \(g\.dau && b\.dau && g\.dau === b\.dau\) chep\+\+;/.test(ham('lamThuHoi_')), 'chỉ đếm là đã chép khi nội dung khớp');
  assert.ok(new RegExp('phienBan: ' + PB + ',').test(ma) && /kq\.duyet = /.test(ham('docCaiDat_')), 'có chốt duyệt phiên bản');
  assert.strictEqual(dem(ma, 'lamThuHoi_('), 2);
  // bản 7: tạo hay ghi nội dung tệp chỉ một chỗ, đúng tệp mã xác minh trong datMa_
  for (const c of ['.createFile(', '.setContent(']) { assert.strictEqual(dem(ma, c), 1, c); assert.strictEqual(dem(ham('datMa_'), c), 1, c); }
  assert.ok(/f\.createFile\(TEP_MA_, ma\)/.test(ham('datMa_')) && /\.setContent\(ma\)/.test(ham('datMa_')), 'chỉ ghi mã vào tệp mã xác minh');
  assert.deepStrictEqual([...new Set(ma.match(/setShareableByEditors\([^)]*\)/g))], ['setShareableByEditors(false)']);
  assert.deepStrictEqual(ma.match(/\.searchFiles\([^)]*\)/g), [`.searchFiles("'" + email + "' in owners and trashed = false")`]);
  assert.deepStrictEqual([...new Set(ma.match(/\bDrive\.[\w.]+/g))].sort(), ['Drive.Permissions', 'Drive.Permissions.create']);
  assert.deepStrictEqual([...new Set(ma.match(/DriveApp\.\w+/g))].sort(), ['DriveApp.getFileById', 'DriveApp.getFolderById']);
  assert.deepStrictEqual([...new Set(ma.match(/\.(createFolder|addEditor)\(/g))].sort(), ['.addEditor(', '.createFolder(']);
  assert.deepStrictEqual([...new Set(ma.match(/\bUtilities\.\w+/g))].sort(), ['Utilities.Charset', 'Utilities.DigestAlgorithm', 'Utilities.computeDigest',
    'Utilities.formatDate']);
  assert.deepStrictEqual([...new Set(ma.match(/SpreadsheetApp\.\w+/g))].sort(), ['SpreadsheetApp.newDataValidation', 'SpreadsheetApp.openById']);
  assert.deepStrictEqual(ma.match(/\.setName\(/g), ['.setName(']);
  assert.ok(/sh\.setName\(cfg\.trang\)/.test(ma), 'setName chỉ dùng đặt tên trang của bảng');
  assert.deepStrictEqual([...new Set(ma.match(/newTrigger\('\w+'\)/g))], ["newTrigger('chayDinhKy')"]);
});

let hong = 0;
for (const [ten, fn] of BAI) {
  try { fn(); console.log('đạt  ' + ten); } catch (e) { hong++; console.log('HỎNG ' + ten + '\n     ' + (e && e.stack || e)); }
}
if (process.env.KIEM_THU_XUAT_TRANG_THAI) fs.writeFileSync(process.env.KIEM_THU_XUAT_TRANG_THAI, JSON.stringify(XUAT, null, 1), 'utf8');
console.log(hong ? `KHÔNG ĐẠT: ${hong}/${BAI.length} bài hỏng` : `ĐẠT: ${BAI.length}/${BAI.length} bài`);
process.exit(hong ? 1 : 0);
