// Kiểm thử chuan-bi-thu-muc.gs trên Drive và Google Sheet giả lập, không gọi Google: node cong-cu/drive-chuan-bi/kiem-thu.js
// Drive giả chỉ cho gọi những hàm script được phép dùng; gọi hàm nào khác (xoá, đổi tên, chuyển, gỡ quyền, đổi chia sẻ, tạo ở gốc Drive...)
// là hỏng ngay. Mọi lần ghi lên Drive (tạo thư mục, cấp quyền) đều vào sổ ghi để so.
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

const HAM_THU_MUC = new Set(['getId', 'getName', 'isTrashed', 'getOwner', 'getFolders', 'getFilesByName', 'createFolder',
  'getAccess', 'addEditor', 'getSharingAccess', 'getEditors', 'getViewers']);
const HAM_TEP = new Set(['getId', 'getName', 'isTrashed', 'getOwner', 'getSharingAccess', 'getEditors', 'getViewers']);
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
  constructor() { this.muc = new Map(); this.so = 0; this.ghi = []; this.khongCoTaiKhoan = new Set(); }
  them(loai, ten, cha, o = {}) {
    const id = o.id || ('gia-' + (++this.so));
    this.muc.set(id, { id, loai, ten, cha, rac: !!o.rac, chu: o.chu || ME, quyen: Object.assign({}, o.quyen || {}), link: o.link || 'PRIVATE' });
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
    };
  }
  boc(m) {
    const d = this;
    if (m.loai !== 'thu') return canh(d.chung(m), HAM_TEP, 'File');
    const dt = Object.assign(d.chung(m), {
      // Giả như DriveApp thật có thể trả cả mục trong Thùng rác: script phải tự lọc.
      getFolders: () => lap(d.con(m.id, 'thu').map(x => d.boc(x))),
      getFilesByName: (t) => lap(d.con(m.id, 'tep').filter(x => x.ten === t).map(x => d.boc(x))),
      createFolder: (t) => { d.ghi.push(['tao', m.id, t]); return d.boc(d.muc.get(d.thuMuc(t, m.id))); },
      getAccess: (e) => d.quyenCua(m, e),
      addEditor: (e) => {
        if (d.khongCoTaiKhoan.has(e)) throw new Error('Invalid argument: ' + e);
        d.ghi.push(['quyen', m.id, e]); m.quyen[e.toLowerCase()] = 'EDIT'; return p;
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
  anh() { return JSON.stringify([...this.muc.values()].map(m => [m.id, m.ten, m.cha, m.rac, m.chu, m.quyen, m.link])); }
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


// ---------- Google Sheet giả ----------
class BangGia {
  constructor() { this.trang = [new TrangGia(this, 'Trang tính1')]; this.kichHoat = []; }
  getId() { return ID_BANG; }
  getSheetByName(t) { return this.trang.find(x => x.ten === t) || null; }
  getSheets() { return this.trang.slice(); }
  insertSheet(t) { const x = new TrangGia(this, t); this.trang.push(x); return x; }
}
class TrangGia {
  constructor(bang, ten) { this.bang = bang; this.ten = ten; this.o = new Map(); this.kiemO = []; this.dauDong = 0; this.an = []; }
  getName() { return this.ten; }
  setName(t) { this.ten = t; return this; }
  getParent() { return this.bang; }
  setFrozenRows(n) { this.dauDong = n; }
  hideColumns(c) { this.an.push(c); }
  lay(r, c) { const v = this.o.get(r + ',' + c); return v === undefined ? '' : v; }
  dat(r, c, v) { this.o.set(r + ',' + c, v); }
  getLastRow() { let n = 0; for (const [k, v] of this.o) if (v !== '') n = Math.max(n, +k.split(',')[0]); return n; }
  getRange(r, c, nr = 1, nc = 1) { return new VungGia(this, r, c, nr, nc); }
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

// Đồng hồ giả để thử thời gian chờ.
function dongHo() { return { bay: Date.UTC(2026, 10, 22, 11, 0, 0) }; }

function moi(d, o = {}) {
  const dong = [];
  const bang = o.bang || new BangGia();
  const khoa = { nha: 0 };
  const gio = o.gio || dongHo();
  d.thu = d.thu || [];
  const NgayGoc = Date;
  function NgayGia(...a) { return a.length ? new NgayGoc(...a) : new NgayGoc(gio.bay); }
  NgayGia.now = () => gio.bay; NgayGia.UTC = NgayGoc.UTC; NgayGia.prototype = NgayGoc.prototype;
  const ctx = {
    DriveApp: d.driveApp(),
    SpreadsheetApp: { openById: (id) => { if (id !== ID_BANG) throw new Error('Không mở được bảng ' + id); return bang; }, newDataValidation: () => ({ requireCheckbox: () => ({ build: () => ({ loai: 'o-kiem' }) }) }) },
    ScriptApp: scriptApp(bang),
    Session: { getEffectiveUser: () => nguoi(o.dangChay === undefined ? ME : o.dangChay) },
    LockService: { getScriptLock: () => ({ tryLock: () => o.khoa !== false, releaseLock: () => { khoa.nha++; } }) },
    console: { log: (s) => dong.push(String(s)) },
    Date: NgayGia,
  };
  if (o.nangCao !== false) ctx.Drive = driveNangCao(d);
  vm.createContext(ctx);
  vm.runInContext(MA, ctx, { filename: 'chuan-bi-thu-muc.gs' });
  return { ctx, bang, dong, khoa, gio };
}

// Chạy lõi trực tiếp với danh sách dòng cho sẵn.
function cuong(sua) { return Object.assign({ hang: 2, ten: 'Cuong', email: CUONG, thuMuc: ID_CUONG }, sua || {}); }
function loi(d, ds, o = {}) {
  const { ctx } = moi(d, o);
  const cfg = JSON.parse(JSON.stringify(ctx.CAU_HINH));
  if (o.cfg) o.cfg(cfg);
  return JSON.parse(JSON.stringify(ctx.chuanBi_(cfg, ds, o.lam || 0)));
}
function coLoi(kq, hang, s) { return kq.loi.concat(kq.dong[hang] ? kq.dong[hang].loi : []).some(x => x.includes(s)); }

function caiXong(d, o) {
  const m = moi(d, o); m.ctx.caiDat();
  m.t = m.bang.getSheetByName('Nhân sự'); m.cd = m.bang.getSheetByName('Cài đặt');
  return m;
}
function batTuDong(m, phut) { m.cd.dat(1, 2, true); if (phut !== undefined) m.cd.dat(2, 2, phut); }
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
bai('Kiểm trên Drive giống hiện trạng: kế hoạch 3 ngăn + 1 quyền, Drive không đổi', () => {
  const d = giongThat(), truoc = d.anh();
  const kq = loi(d, [cuong()]);
  assert.deepStrictEqual(kq.loi, []);
  const x = kq.dong[2];
  assert.deepStrictEqual(x.loi, []);
  assert.strictEqual(x.viec, 4);
  assert.deepStrictEqual(x.seLam.slice(0, 3), NGAN.map(n => 'tạo Cuong/' + n));
  assert.ok(x.seLam[3].startsWith('cấp quyền Người chỉnh sửa cho ' + CUONG + ' trên Cuong'));
  assert.deepStrictEqual(x.coSan, ['Cuong (' + ID_CUONG + ')']);
  assert.deepStrictEqual(d.ghi, []);
  assert.strictEqual(d.anh(), truoc);
});

bai('Làm dòng Cuong: tạo đúng 3 ngăn trong thư mục Cuong cũ (giữ mã), cấp quyền; 01, NhanvienA, 02 không đổi', () => {
  const d = giongThat();
  const kq = loi(d, [cuong()], { lam: 2 });
  assert.deepStrictEqual(kq.dong[2].loi, []);
  assert.ok(kq.dong[2].kiemLai);
  assert.deepStrictEqual(d.ghi.map(g => g.join(':')), NGAN.map(n => 'tao:' + ID_CUONG + ':' + n).concat(['quyen:' + ID_CUONG + ':' + CUONG]));
  assert.deepStrictEqual(d.conTen(ID_01, 'Cuong').map(x => x.id), [ID_CUONG]);
  assert.strictEqual(d.quyenCua(d.muc.get(ID_CUONG), CUONG), 'EDIT');
  for (const id of [ID_01, 'id-nhanviena', 'id-02', 'cty']) assert.strictEqual(d.quyenCua(d.muc.get(id), CUONG), 'NONE', id);
});

bai('Làm dòng Cuong chưa có Gmail: chỉ tạo 3 ngăn, không cấp quyền cho ai', () => {
  const d = giongThat();
  const kq = loi(d, [cuong({ email: '' })], { lam: 2 });
  assert.deepStrictEqual(kq.dong[2].loi, []);
  assert.deepStrictEqual(d.ghi.map(g => g[0]), ['tao', 'tao', 'tao']);
  assert.ok(kq.dong[2].canhBao.some(s => s.includes('Chưa có Gmail')));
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
  assert.strictEqual(kq.dong[2].viec, 4);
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
  assert.strictEqual(d.ghi.length, 4);
});

bai('Cấp quyền hỏng giữa chừng: báo việc đã làm, làm lại không tạo trùng', () => {
  const d = giongThat();
  d.khongCoTaiKhoan.add(CUONG);
  const kq = loi(d, [cuong()], { lam: 2 });
  assert.ok(coLoi(kq, 2, 'Dừng giữa chừng'));
  assert.strictEqual(kq.dong[2].daLam.length, 3);
  d.khongCoTaiKhoan.clear();
  const lai = loi(d, [cuong()], { lam: 2 });
  assert.deepStrictEqual(lai.dong[2].loi, []);
  assert.deepStrictEqual(lai.dong[2].daLam.map(s => s.split(' ')[0] + ' ' + s.split(' ')[1]), ['đã cấp']);
  for (const n of NGAN) assert.strictEqual(d.conTen(ID_CUONG, n).length, 1, n);
});


// ---------- bảng điều khiển và chạy định kỳ ----------
bai('caiDat: trang Nhân sự + dòng Cuong có mã, trang Cài đặt (tự động TẮT, chờ 10 phút), một trình kích hoạt 10 phút; không ghi lên Drive', () => {
  const d = giongThat(), truoc = d.anh();
  const { bang, t, cd, khoa } = caiXong(d);
  assert.deepStrictEqual(bang.trang.map(x => x.ten), ['Nhân sự', 'Cài đặt']);
  assert.strictEqual(t.dauDong, 1);
  assert.deepStrictEqual(t.dong(1), COT);
  assert.deepStrictEqual(t.an, [6]);
  assert.deepStrictEqual(t.dong(2).slice(0, 3), ['Cuong', '', ID_CUONG]);
  assert.ok(t.lay(2, 4).startsWith('CHỜ (tự động đang tắt). Khi bật sẽ: tạo Cuong/1_DangLam; tạo Cuong/2_ChoDuyet; tạo Cuong/3_DaXong.'), t.lay(2, 4));
  assert.ok(t.lay(2, 4).includes('Chưa có Gmail'));
  assert.strictEqual(Object.prototype.toString.call(t.lay(2, 5)), '[object Date]');
  assert.deepStrictEqual([cd.lay(1, 1), cd.lay(1, 2), cd.lay(2, 1), cd.lay(2, 2)], ['Tự động thực hiện', false, 'Chờ trước khi làm (phút)', 10]);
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
  assert.strictEqual(m.bang.trang.length, 2);
  assert.deepStrictEqual([m.cd.lay(1, 2), m.cd.lay(2, 2)], [true, 5]);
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

bai('Tự động BẬT, dòng Cuong chưa Gmail: chờ đủ 10 phút rồi tạo 3 ngăn, không cấp quyền; lượt sau báo ĐỦ', () => {
  const d = giongThat();
  const m = caiXong(d);
  batTuDong(m);
  assert.ok(sau(m, 0).startsWith('ĐÃ NHẬN. Khoảng 10 phút nữa'), m.t.lay(2, 4));
  assert.ok(sau(m, 9).startsWith('ĐÃ NHẬN. Khoảng 1 phút nữa'), m.t.lay(2, 4));
  assert.deepStrictEqual(d.ghi, []);
  assert.ok(sau(m, 1).startsWith('ĐÃ LÀM: đã tạo Cuong/1_DangLam'), m.t.lay(2, 4));
  assert.deepStrictEqual(d.ghi.map(g => g.join(':')), NGAN.map(n => 'tao:' + ID_CUONG + ':' + n));
  assert.ok(sau(m, 10).startsWith('ĐỦ: Cuong (' + ID_CUONG + '); Cuong/1_DangLam; Cuong/2_ChoDuyet; Cuong/3_DaXong.'), m.t.lay(2, 4));
  assert.strictEqual(d.ghi.length, 3);
  assert.strictEqual(m.t.lay(2, 3), ID_CUONG);
});

bai('Đưa Gmail vào danh sách: chờ 10 phút rồi cấp quyền; thư báo của Google kèm hướng dẫn thêm lối tắt', () => {
  const d = giongThat();
  const m = caiXong(d);
  batTuDong(m, 10);
  sau(m, 0); sau(m, 10);
  m.t.dat(2, 2, CUONG);
  assert.ok(sau(m, 0).startsWith('ĐÃ NHẬN. Khoảng 10 phút nữa, nếu dòng này không đổi, sẽ: cấp quyền Người chỉnh sửa cho ' + CUONG), m.t.lay(2, 4));
  assert.strictEqual(d.ghi.length, 3);
  assert.ok(sau(m, 10).startsWith('ĐÃ LÀM: đã cấp quyền Người chỉnh sửa cho ' + CUONG + ' trên Cuong.'), m.t.lay(2, 4));
  assert.deepStrictEqual(d.ghi[3], ['quyen', ID_CUONG, CUONG]);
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
  m.t.dat(2, 6, '{không phải json');
  assert.ok(sau(m, 0).startsWith('ĐÃ NHẬN. Khoảng 10 phút nữa'), m.t.lay(2, 4));
  assert.deepStrictEqual(d.ghi, []);
});

bai('Số phút chờ sai (chữ, âm, quá 1 ngày): dùng 10 phút', () => {
  for (const x of ['abc', -5, 99999, '']) {
    const d = giongThat();
    const m = caiXong(d);
    batTuDong(m, x);
    assert.ok(sau(m, 0).startsWith('ĐÃ NHẬN. Khoảng 10 phút nữa'), x + ': ' + m.t.lay(2, 4));
  }
});

// ---------- tĩnh ----------
bai('Không bài nào gọi hàm Drive ngoài danh sách được phép (xoá, đổi tên, chuyển, gỡ quyền, đổi chia sẻ, tạo ở gốc Drive)', () => {
  assert.deepStrictEqual(CAM, []);
});

bai('Mã script: chỉ ghi Drive bằng createFolder / addEditor / Drive.Permissions.create; không xoá, chuyển, gỡ quyền, đổi chia sẻ', () => {
  const cam = ['setTrashed', 'removeEditor', 'removeViewer', 'revokePermissions', 'moveTo', 'setSharing', 'setOwner', 'addViewer',
    'createFile', 'createShortcut', 'removeFolder', 'removeFile', 'addFolder', 'addFile', 'getRootFolder', 'deleteSheet', 'deleteTrigger',
    '.delete(', '.update(', '.remove(', 'MailApp', 'GmailApp', 'UrlFetchApp'];
  const ma = MA.replace(/\/\*[\s\S]*?\*\//g, '').replace(/\/\/.*$/gm, '');
  for (const c of cam) assert.ok(!ma.includes(c), 'script có ' + c);
  assert.deepStrictEqual([...new Set(ma.match(/\bDrive\.[\w.]+/g))].sort(), ['Drive.Permissions', 'Drive.Permissions.create']);
  assert.deepStrictEqual([...new Set(ma.match(/DriveApp\.\w+/g))].sort(), ['DriveApp.getFileById', 'DriveApp.getFolderById']);
  assert.deepStrictEqual([...new Set(ma.match(/\.(createFolder|addEditor)\(/g))].sort(), ['.addEditor(', '.createFolder(']);
  assert.deepStrictEqual(ma.match(/\.setName\(/g), ['.setName(']);
  assert.ok(/sh\.setName\(cfg\.trang\)/.test(ma), 'setName chỉ dùng đặt tên trang của bảng');
  assert.deepStrictEqual([...new Set(ma.match(/newTrigger\('\w+'\)/g))], ["newTrigger('chayDinhKy')"]);
});

let hong = 0;
for (const [ten, fn] of BAI) {
  try { fn(); console.log('đạt  ' + ten); } catch (e) { hong++; console.log('HỎNG ' + ten + '\n     ' + (e && e.stack || e)); }
}
console.log(hong ? `KHÔNG ĐẠT: ${hong}/${BAI.length} bài hỏng` : `ĐẠT: ${BAI.length}/${BAI.length} bài`);
process.exit(hong ? 1 : 0);
