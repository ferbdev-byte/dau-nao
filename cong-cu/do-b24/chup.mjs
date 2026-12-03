// Chụp ảnh Bàn Việc ở 1366x768 cho báo cáo trước và sau (FR-037, SC-008). Bài Host: giữ khoá bộ kiểm, một trình duyệt một lúc.
//   node cong-cu/do-b24/chup.mjs --ra <thư mục ảnh> [--man <màn,...>] [--che-do thuong|khong-3d|giam-chuyen-dong] [--hop-thu-lon] [--khoa]
// Trang Bàn Việc viết lại ở B45. Không --man: chụp trang chính rồi mọi màn có lối vào (liên kết #/man/<tên> trong trang; tên màn có "/" trong
// tên ảnh thì dùng --man). --khoa: bàn chưa đăng nhập. B45: đã đổi địa chỉ màn theo trang mới nhưng CHƯA chạy lại trên máy host.
// Mỗi ảnh kèm tệp .txt cùng tên: chữ đang hiện trên màn (innerText). Bàn Việc dựng trong tiến trình với thư mục tạm như do.mjs; không chạy exe, không cửa sổ thật.
import { moTrinhDuyet, dungBan, ngu } from './cdp.mjs';
import fs from 'node:fs';
import path from 'node:path';

const A = {};
for (let i = 2; i < process.argv.length; i++) {
  const k = process.argv[i]; if (!k.startsWith('--')) continue;
  const v = process.argv[i + 1];
  if (v === undefined || v.startsWith('--')) A[k.slice(2)] = true; else { A[k.slice(2)] = v; i++; }
}
if (!A.ra) throw new Error('thiếu --ra <thư mục ảnh>');
const gd = A.khoa ? 'khoa' : 'moi';
const CO = { thuong: [], 'khong-3d': ['--disable-3d-apis'], 'giam-chuyen-dong': ['--force-prefers-reduced-motion'] }[A['che-do'] || 'thuong'];
if (!CO) throw new Error('chế độ lạ: ' + A['che-do']);
const ra = path.resolve(A.ra);
fs.mkdirSync(ra, { recursive: true });
const tam = path.resolve(A.tam || 'C:\\Orca\\_tam\\b24-do', `chup-${gd}-${Date.now()}`);
const ban = await dungBan(tam, !!A['hop-thu-lon'], !!A.khoa);
const b = await moTrinhDuyet({ co: CO, rong: 1366, cao: 768 });
const anh = [];
try {
  await b.den(ban.url); await ngu(1500);
  const man = A.man ? String(A.man).split(',') : A.khoa ? [] : await b.tinh(
    "[...new Set([...document.querySelectorAll('a[href^=\"#/man/\"]')].map(x=>x.getAttribute('href').slice(6)))]", false);
  for (const m of ['dau', ...man]) {
    if (m !== 'dau') {
      await b.den(ban.url); await ngu(1200);
      await b.tinh(`location.hash='#/man/'+${JSON.stringify(m)}`, false);
      await ngu(800);
    }
    const ten = `${gd}-${A['che-do'] || 'thuong'}-${m}-1366x768.png`;
    await b.chup(path.join(ra, ten));
    fs.writeFileSync(path.join(ra, ten.replace(/\.png$/, '.txt')), await b.tinh('document.body.innerText', false));   // chữ màn hình cho người duyệt (FR-039)
    anh.push(ten); console.log(ten);
  }
} finally {
  if (b.loiTrang.length) console.log('LOI TRANG:', JSON.stringify(b.loiTrang.slice(0, 20)));
  await b.dong(); await ban.dong();
  fs.rmSync(tam, { recursive: true, force: true });
}
fs.writeFileSync(path.join(ra, `chup-${gd}.json`), JSON.stringify({ luc: new Date().toISOString(), anh, loi_trang: b.loiTrang }, null, 1));
