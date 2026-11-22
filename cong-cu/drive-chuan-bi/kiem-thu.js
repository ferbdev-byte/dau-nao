// Kiểm thử chuan-bi-thu-muc.gs trên Drive giả lập, không gọi Google: node cong-cu/drive-chuan-bi/kiem-thu.js
// Drive giả chỉ cho gọi những hàm script được phép dùng; gọi hàm nào khác (xoá, đổi tên, chuyển, gỡ quyền, đổi chia sẻ, tạo ở gốc Drive...)
// là hỏng ngay. Mọi lần ghi (tạo thư mục, cấp quyền) đều vào sổ ghi để so.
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

const HAM_THU_MUC = new Set(['getId', 'getName', 'isTrashed', 'getOwner', 'getFolders', 'getFilesByName', 'createFolder',
  'getAccess', 'addEditor', 'getSharingAccess', 'getEditors', 'getViewers']);
const HAM_DRIVE = new Set(['getFolderById']);

function canh(dt, ham, ten) {
  // Bọc đối tượng: chỉ cho đọc những hàm trong danh sách; hàm khác ghi vào sổ cấm rồi ném lỗi.
  return new Proxy(dt, {
    get(t, k) {
      if (typeof k === 'symbol' || k === 'inspect' || k === 'toJSON' || k === 'then') return undefined;
      if (!ham.has(k)) { canh.cam.push(ten + '.' + k); throw new Error('Script gọi hàm không được phép: ' + ten + '.' + k); }
      return t[k];
    },
    set(t, k) { canh.cam.push(ten + '.' + String(k) + '='); throw new Error('Script ghi thuộc tính: ' + String(k)); },
  });
}
canh.cam = [];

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
  boc(m) {
    const d = this;
    const dt = {
      getId: () => m.id,
      getName: () => m.ten,
      isTrashed: () => m.rac,
      getOwner: () => nguoi(m.chu),
      // Giả như DriveApp thật có thể trả cả mục trong Thùng rác: script phải tự lọc.
      getFolders: () => lap(d.con(m.id, 'thu').map(x => d.boc(x))),
      getFilesByName: (t) => lap(d.con(m.id, 'tep').filter(x => x.ten === t).map(x => d.boc(x))),
      createFolder: (t) => { d.ghi.push(['tao', m.id, t]); return d.boc(d.muc.get(d.thuMuc(t, m.id))); },
      getAccess: (e) => d.quyenCua(m, e),
      addEditor: (e) => {
        if (d.khongCoTaiKhoan.has(e)) throw new Error('Invalid argument: ' + e);
        d.ghi.push(['quyen', m.id, e]); m.quyen[e.toLowerCase()] = 'EDIT'; return p;
      },
      getSharingAccess: () => m.link,
      getEditors: () => Object.keys(m.quyen).filter(e => m.quyen[e] === 'EDIT').map(nguoi),
      getViewers: () => Object.keys(m.quyen).filter(e => m.quyen[e] === 'VIEW' || m.quyen[e] === 'COMMENT').map(nguoi),
    };
    const p = canh(dt, HAM_THU_MUC, 'Folder');
    return p;
  }
  driveApp() {
    const d = this;
    return canh({
      getFolderById: (id) => {
        const m = d.muc.get(id);
        if (!m || m.loai !== 'thu') throw new Error('No item with the given ID could be found.');
        return d.boc(m);
      },
    }, HAM_DRIVE, 'DriveApp');
  }
  // Sổ quyền và tên của mọi mục, để so trước và sau.
  anh() { return JSON.stringify([...this.muc.values()].map(m => [m.id, m.ten, m.cha, m.rac, m.chu, m.quyen, m.link])); }
}

// Drive giống hiện trạng ngày 22/11/2026: Công ty/01_LamViec_NhanSu có Cuong (trống) và NhanvienA; có 02_BaoCao_DaDuyet.
function giongThat(sua) {
  const d = new DriveGia();
  const cty = d.thuMuc('Công ty', null, { id: 'cty' });
  d.thuMuc('01_LamViec_NhanSu', cty, { id: ID_01 });
  d.thuMuc('02_BaoCao_DaDuyet', cty, { id: 'id-02' });
  d.thuMuc('Cuong', ID_01, { id: ID_CUONG });
  const th = d.thuMuc('NhanvienA', ID_01, { id: 'id-nhanviena' });
  d.tep('BG_Mau_2026-11-20.docx', th, { chu: 'nhanviena@gmail.com' });
  if (sua) sua(d);
  return d;
}

function chay(d, o = {}) {
  const dong = [];
  let nha = 0;
  const ctx = vm.createContext({
    DriveApp: d.driveApp(),
    Session: { getEffectiveUser: () => nguoi(o.dangChay === undefined ? ME : o.dangChay) },
    LockService: { getScriptLock: () => ({ tryLock: () => o.khoa !== false, releaseLock: () => { nha++; } }) },
    console: { log: (s) => dong.push(String(s)) },
  });
  vm.runInContext(MA, ctx, { filename: 'chuan-bi-thu-muc.gs' });
  const cfg = JSON.parse(JSON.stringify(ctx.CAU_HINH));
  if (o.email !== undefined) cfg.ban[0].email = o.email; else cfg.ban[0].email = CUONG;
  if (o.duyet !== undefined) cfg.duocChayThat = o.duyet; else cfg.duocChayThat = !!o.that;
  if (o.cfg) o.cfg(cfg);
  const bc = JSON.parse(JSON.stringify(ctx.chuanBi_(cfg, !!o.that)));
  return { bc, dong, nha };
}

function coDong(dong, s) { return dong.some(x => x.includes(s)); }
function coLoi(bc, s) { return bc.loi.some(x => x.includes(s)); }

const BAI = [];
function bai(ten, fn) { BAI.push([ten, fn]); }

// ---------- cấu hình nằm trong repo ----------
bai('Cấu hình trong repo: chỉ thí điểm Cuong, đúng mã thư mục máy chủ đang đọc, chưa được chạy thật', () => {
  const ctx = vm.createContext({ console: { log() {} } });
  vm.runInContext(MA, ctx);
  const c = JSON.parse(JSON.stringify(ctx.CAU_HINH));
  assert.strictEqual(c.taiKhoan, ME);
  assert.deepStrictEqual(c.thuMucNhanSu, { id: ID_01, ten: '01_LamViec_NhanSu' });
  assert.deepStrictEqual(c.ngan, NGAN);
  assert.strictEqual(c.ban.length, 1);
  assert.strictEqual(c.ban[0].ten, 'Cuong');
  assert.strictEqual(c.ban[0].thuMuc, ID_CUONG);
  assert.strictEqual(c.duocChayThat, false);
  assert.ok(!/02_BaoCao/.test(JSON.stringify(c)), 'cấu hình không được nhắc tới 02');
});

bai('Ba ngăn trùng khuôn của máy chủ (drive_nhac.NGAN)', () => {
  const py = fs.readFileSync(path.join(__dirname, '..', '..', 'van-phong', 'thienkhu', 'drive_nhac.py'), 'utf8');
  const m = py.match(/^NGAN = \(([^)]*)\)/m);
  assert.ok(m, 'không thấy NGAN trong drive_nhac.py');
  assert.deepStrictEqual(m[1].split(',').map(s => s.trim().replace(/'/g, '')).filter(Boolean), NGAN);
});

bai('chayThat() với cấu hình trong repo: từ chối, không đọc Drive, không ghi', () => {
  const d = giongThat();
  const ctx = vm.createContext({ DriveApp: d.driveApp(), Session: { getEffectiveUser: () => nguoi(ME) },
    LockService: { getScriptLock: () => ({ tryLock: () => true, releaseLock() {} }) }, console: { log() {} } });
  vm.runInContext(MA, ctx);
  assert.throws(() => ctx.chayThat(), /DỪNG/);
  assert.deepStrictEqual(d.ghi, []);
});

bai('chayThu() với cấu hình trong repo (chưa có Gmail): đạt, chỉ báo thiếu Gmail, không ghi', () => {
  const d = giongThat();
  const dong = [];
  const ctx = vm.createContext({ DriveApp: d.driveApp(), Session: { getEffectiveUser: () => nguoi(ME) },
    LockService: { getScriptLock: () => { throw new Error('chạy thử không được khoá'); } }, console: { log: (s) => dong.push(s) } });
  vm.runInContext(MA, ctx);
  ctx.chayThu();
  assert.deepStrictEqual(d.ghi, []);
  assert.ok(coDong(dong, 'chưa có Gmail'));
  assert.ok(coDong(dong, 'sẽ tạo: Cuong/1_DangLam'));
  assert.ok(!coDong(dong, 'sẽ cấp'));
});

// ---------- luồng chính ----------
bai('Chạy thử trên Drive giống hiện trạng: kế hoạch 3 ngăn + 1 quyền, Drive không đổi', () => {
  const d = giongThat();
  const truoc = d.anh();
  const { bc, dong } = chay(d);
  assert.ok(bc.ok, bc.loi.join('\n'));
  assert.strictEqual(bc.viec, 4);
  assert.deepStrictEqual(d.ghi, []);
  assert.strictEqual(d.anh(), truoc);
  for (const n of NGAN) assert.ok(coDong(dong, 'sẽ tạo: Cuong/' + n), n);
  assert.ok(coDong(dong, 'có sẵn: Cuong (' + ID_CUONG + ')'));
  assert.ok(coDong(dong, 'sẽ cấp: Người chỉnh sửa cho ' + CUONG + ' trên Cuong'));
  assert.ok(coDong(dong, 'Chưa thay đổi gì trên Drive'));
});

bai('Chạy thật: tạo đúng 3 ngăn trong thư mục Cuong cũ (giữ mã), cấp quyền Cuong; NhanvienA, 01, 02 không đổi', () => {
  const d = giongThat();
  const { bc, nha } = chay(d, { that: true });
  assert.ok(bc.ok, bc.loi.join('\n'));
  assert.strictEqual(nha, 1, 'phải nhả khoá');
  assert.deepStrictEqual(d.ghi.map(g => g[0] + ':' + g[1] + ':' + g[2]),
    NGAN.map(n => 'tao:' + ID_CUONG + ':' + n).concat(['quyen:' + ID_CUONG + ':' + CUONG]));
  assert.deepStrictEqual(d.conTen(ID_01, 'Cuong').map(x => x.id), [ID_CUONG]);
  for (const n of NGAN) assert.strictEqual(d.conTen(ID_CUONG, n).length, 1, n);
  assert.strictEqual(d.quyenCua(d.muc.get(ID_CUONG), CUONG), 'EDIT');
  for (const id of [ID_01, 'id-nhanviena', 'id-02', 'cty']) assert.strictEqual(d.quyenCua(d.muc.get(id), CUONG), 'NONE', id);
  assert.ok(coDong(bc.dong, 'Kiểm lại: đủ thư mục và quyền'));
});

bai('Chạy thật lần hai: không tạo trùng, không cấp lại, báo đã đủ', () => {
  const d = giongThat();
  chay(d, { that: true });
  const ghi1 = d.ghi.length, anh1 = d.anh();
  const { bc } = chay(d, { that: true });
  assert.ok(bc.ok, bc.loi.join('\n'));
  assert.strictEqual(d.ghi.length, ghi1);
  assert.strictEqual(d.anh(), anh1);
  assert.ok(coDong(bc.dong, 'ĐÃ ĐỦ'));
  const thu = chay(d).bc;
  assert.strictEqual(thu.viec, 0);
  assert.ok(coDong(thu.dong, 'có sẵn: ' + CUONG + ' có quyền EDIT'));
});

bai('Đã có một phần: chỉ tạo ngăn còn thiếu', () => {
  const d = giongThat(d => d.thuMuc('1_DangLam', ID_CUONG));
  const { bc } = chay(d, { that: true });
  assert.ok(bc.ok, bc.loi.join('\n'));
  assert.deepStrictEqual(d.ghi.filter(g => g[0] === 'tao').map(g => g[2]), ['2_ChoDuyet', '3_DaXong']);
  assert.strictEqual(d.conTen(ID_CUONG, '1_DangLam').length, 1);
});

bai('Ngăn trong Thùng rác: không tính, không khôi phục, không xoá; tạo ngăn mới', () => {
  const d = giongThat(d => d.thuMuc('1_DangLam', ID_CUONG, { id: 'rac', rac: true }));
  const { bc } = chay(d, { that: true });
  assert.ok(bc.ok, bc.loi.join('\n'));
  assert.ok(d.muc.get('rac').rac, 'mục trong rác vẫn nằm trong rác');
  assert.strictEqual(d.conTen(ID_CUONG, '1_DangLam').length, 1);
});

bai('Bàn chưa có thư mục (không ghi mã): tạo bàn, 3 ngăn, cấp quyền trên bàn', () => {
  const d = giongThat();
  const { bc } = chay(d, { that: true, email: 'moi@gmail.com', cfg: c => { c.ban = [{ ten: 'BanMoi', email: 'moi@gmail.com', thuMuc: '' }]; } });
  assert.ok(bc.ok, bc.loi.join('\n'));
  const ban = d.conTen(ID_01, 'BanMoi');
  assert.strictEqual(ban.length, 1);
  for (const n of NGAN) assert.strictEqual(d.conTen(ban[0].id, n).length, 1);
  assert.deepStrictEqual(d.ghi.filter(g => g[0] === 'quyen'), [['quyen', ban[0].id, 'moi@gmail.com']]);
  assert.strictEqual(d.quyenCua(d.muc.get(ban[0].id), 'moi@gmail.com'), 'EDIT');
  assert.strictEqual(d.quyenCua(d.muc.get(ID_CUONG), 'moi@gmail.com'), 'NONE');
});

bai('Cuong đang là Người xem: nâng lên Người chỉnh sửa, người khác giữ nguyên quyền', () => {
  const d = giongThat(d => { const m = d.muc.get(ID_CUONG); m.quyen[CUONG] = 'VIEW'; m.quyen['ketoan@gmail.com'] = 'VIEW'; });
  const { bc } = chay(d, { that: true });
  assert.ok(bc.ok, bc.loi.join('\n'));
  const m = d.muc.get(ID_CUONG);
  assert.strictEqual(m.quyen[CUONG], 'EDIT');
  assert.strictEqual(m.quyen['ketoan@gmail.com'], 'VIEW');
  assert.ok(coDong(bc.dong, 'còn chia sẻ cho ketoan@gmail.com'));
});

// ---------- dừng trước khi ghi ----------
function dungKhongGhi(d, o, mau) {
  const truoc = d.anh();
  for (const that of [false, true]) {
    const { bc } = chay(d, Object.assign({}, o, { that }));
    assert.ok(!bc.ok, 'phải dừng (' + (that ? 'chạy thật' : 'chạy thử') + ')');
    assert.ok(coLoi(bc, mau), 'thiếu lỗi "' + mau + '": ' + bc.loi.join(' | '));
  }
  assert.deepStrictEqual(d.ghi, []);
  assert.strictEqual(d.anh(), truoc);
}

bai('Chưa duyệt (duocChayThat=false): chạy thật từ chối trước khi đọc Drive', () => {
  const d = giongThat();
  const { bc } = chay(d, { that: true, duyet: false });
  assert.ok(!bc.ok && coLoi(bc, 'Chưa được duyệt'));
  assert.deepStrictEqual(d.ghi, []);
});

bai('Chạy thật thiếu Gmail: dừng', () => {
  const d = giongThat();
  const { bc } = chay(d, { that: true, email: '' });
  assert.ok(!bc.ok && coLoi(bc, 'chưa có Gmail'));
  assert.deepStrictEqual(d.ghi, []);
});

bai('Gmail sai dạng, trùng tài khoản mẹ, một Gmail cho hai bàn: dừng', () => {
  dungKhongGhi(giongThat(), { email: 'cuong@' }, 'sai dạng');
  dungKhongGhi(giongThat(), { email: ME }, 'trùng tài khoản mẹ');
  dungKhongGhi(giongThat(), { cfg: c => c.ban.push({ ten: 'NhanvienA', email: CUONG, thuMuc: '' }) }, 'cho hai bàn');
});

bai('Tên bàn có ký tự cấm hay khoảng trắng thừa: dừng', () => {
  dungKhongGhi(giongThat(), { cfg: c => { c.ban[0] = { ten: 'Cuong/1', email: CUONG }; } }, 'Tên bàn không hợp lệ');
  dungKhongGhi(giongThat(), { cfg: c => { c.ban[0] = { ten: ' Cuong', email: CUONG }; } }, 'Tên bàn không hợp lệ');
});

bai('Chạy bằng tài khoản khác: dừng, không mở thư mục nào', () => {
  dungKhongGhi(giongThat(), { dangChay: 'cuong.thu@gmail.com' }, 'phải chạy bằng ' + ME);
  dungKhongGhi(giongThat(), { dangChay: '' }, 'tài khoản không rõ');
});

bai('Mã thư mục nhân sự sai, sai tên, không thuộc tài khoản mẹ, chia sẻ bằng link: dừng', () => {
  dungKhongGhi(giongThat(), { cfg: c => { c.thuMucNhanSu.id = 'khong-co'; } }, 'Không mở được thư mục nhân sự');
  dungKhongGhi(giongThat(), { cfg: c => { c.thuMucNhanSu.id = 'id-02'; } }, 'không phải "01_LamViec_NhanSu"');
  dungKhongGhi(giongThat(d => { d.muc.get(ID_01).chu = 'nguoila@gmail.com'; }), {}, 'Thư mục nhân sự thuộc nguoila@gmail.com');
  dungKhongGhi(giongThat(d => { d.muc.get(ID_01).link = 'ANYONE_WITH_LINK'; }), {}, 'chia sẻ bằng đường liên kết');
});

bai('Hai thư mục Cuong trong 01: dừng, không chọn hộ', () => {
  dungKhongGhi(giongThat(d => d.thuMuc('Cuong', ID_01)), {}, 'thư mục cùng tên');
});

bai('Thư mục tên gần giống ("Cường", "cuong"): dừng, không tạo thêm', () => {
  dungKhongGhi(giongThat(d => d.thuMuc('Cường', ID_01)), {}, 'tên gần giống');
  dungKhongGhi(giongThat(d => d.thuMuc('cuong', ID_01)), {}, 'tên gần giống');
});

bai('Bàn chưa có thư mục nhưng có tên gần giống: không tạo thư mục mới', () => {
  dungKhongGhi(giongThat(d => d.thuMuc('Ban Moi', ID_01)), { email: 'moi@gmail.com', cfg: c => { c.ban = [{ ten: 'BanMoi', email: 'moi@gmail.com' }]; } }, 'tên gần giống');
});

bai('Tệp hay lối tắt tên Cuong nằm trong 01: dừng', () => {
  dungKhongGhi(giongThat(d => d.tep('Cuong', ID_01)), {}, 'tệp hay lối tắt');
});

bai('Mã thư mục Cuong không khớp, hay thư mục Cuong đã đổi tên/vào Thùng rác: dừng, không tạo thư mục thay', () => {
  dungKhongGhi(giongThat(), { cfg: c => { c.ban[0].thuMuc = 'ma-khac'; } }, 'cấu hình ghi ma-khac');
  dungKhongGhi(giongThat(d => { d.muc.get(ID_CUONG).ten = 'Cuong_cu'; }), {}, 'Script không tạo thư mục mới thay');
  dungKhongGhi(giongThat(d => { d.muc.get(ID_CUONG).rac = true; }), {}, 'Script không tạo thư mục mới thay');
});

bai('Thư mục Cuong do người khác sở hữu hay chia sẻ bằng link: dừng', () => {
  dungKhongGhi(giongThat(d => { d.muc.get(ID_CUONG).chu = CUONG; }), {}, 'không thuộc công ty');
  dungKhongGhi(giongThat(d => { d.muc.get(ID_CUONG).link = 'ANYONE_WITH_LINK'; }), {}, 'thư mục bàn Cuong đang chia sẻ bằng đường liên kết');
});

bai('Phạm vi: Gmail Cuong đã có quyền trên 01, trên Công ty, hay trên thư mục NhanvienA: dừng, không gỡ', () => {
  dungKhongGhi(giongThat(d => { d.muc.get(ID_01).quyen[CUONG] = 'VIEW'; }), {}, 'thấy mọi bàn');
  dungKhongGhi(giongThat(d => { d.muc.get('cty').quyen[CUONG] = 'EDIT'; }), {}, 'thấy mọi bàn');
  dungKhongGhi(giongThat(d => { d.muc.get('id-nhanviena').quyen[CUONG] = 'VIEW'; }), {}, 'không phải bàn Cuong');
});

bai('Hai ngăn cùng tên hay ngăn tên gần giống: dừng', () => {
  dungKhongGhi(giongThat(d => { d.thuMuc('2_ChoDuyet', ID_CUONG); d.thuMuc('2_ChoDuyet', ID_CUONG); }), {}, 'ngăn "2_ChoDuyet"');
  dungKhongGhi(giongThat(d => d.thuMuc('1_Dang Lam', ID_CUONG)), {}, 'ngăn tên gần giống "1_DangLam"');
});

bai('Đang có lượt chạy khác (không lấy được khoá): chạy thật dừng', () => {
  const d = giongThat();
  const { bc } = chay(d, { that: true, khoa: false });
  assert.ok(!bc.ok && coLoi(bc, 'lượt chạy khác'));
  assert.deepStrictEqual(d.ghi, []);
});

bai('Cấp quyền hỏng giữa chừng (Gmail không phải tài khoản Google): báo việc đã làm, chạy lại không tạo trùng', () => {
  const d = giongThat();
  d.khongCoTaiKhoan.add(CUONG);
  const { bc, nha } = chay(d, { that: true });
  assert.ok(!bc.ok && coLoi(bc, 'Dừng giữa chừng'));
  assert.strictEqual(nha, 1, 'phải nhả khoá cả khi hỏng');
  assert.strictEqual(bc.daLam.length, 3);
  assert.ok(coDong(bc.dong, 'Đã làm 3 việc'));
  d.khongCoTaiKhoan.clear();
  const lai = chay(d, { that: true }).bc;
  assert.ok(lai.ok, lai.loi.join('\n'));
  assert.deepStrictEqual(lai.daLam.map(s => s.split(':')[0]), ['đã cấp']);
  for (const n of NGAN) assert.strictEqual(d.conTen(ID_CUONG, n).length, 1, n);
});

bai('Không bài nào gọi hàm ngoài danh sách được phép (xoá, đổi tên, chuyển, gỡ quyền, đổi chia sẻ, tạo ở gốc Drive)', () => {
  assert.deepStrictEqual(canh.cam, []);
});

bai('Mã script không chứa lời gọi xoá, đổi tên, chuyển chỗ, gỡ quyền hay đổi chia sẻ', () => {
  const cam = ['setTrashed', 'removeEditor', 'removeViewer', 'revokePermissions', 'setName', 'moveTo', 'setSharing', 'setOwner',
    'addViewer', 'createFile', 'createShortcut', 'removeFolder', 'removeFile', 'addFolder', 'addFile', 'getRootFolder'];
  const ma = MA.replace(/\/\*[\s\S]*?\*\//g, '').replace(/\/\/.*$/gm, '');
  for (const c of cam) assert.ok(!ma.includes(c), 'script có ' + c);
  assert.ok(!/\bDrive\.[A-Z]/.test(ma), 'script dùng dịch vụ Drive nâng cao');
  assert.deepStrictEqual([...new Set(ma.match(/\.(createFolder|addEditor)\(/g))].sort(), ['.addEditor(', '.createFolder(']);
});

let hong = 0;
for (const [ten, fn] of BAI) {
  try { fn(); console.log('đạt  ' + ten); } catch (e) { hong++; console.log('HỎNG ' + ten + '\n     ' + (e && e.stack || e)); }
}
console.log(hong ? `KHÔNG ĐẠT: ${hong}/${BAI.length} bài hỏng` : `ĐẠT: ${BAI.length}/${BAI.length} bài`);
process.exit(hong ? 1 : 0);
