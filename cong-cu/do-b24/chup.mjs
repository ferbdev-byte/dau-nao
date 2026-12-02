// Chụp ảnh Bàn Việc ở 1366x768 cho báo cáo trước và sau (FR-037, SC-008). Bài Host: giữ khoá bộ kiểm, một trình duyệt một lúc.
//   node cong-cu/do-b24/chup.mjs --ra <thư mục ảnh> [--giao-dien cu|moi] [--man <màn,...>] [--che-do thuong|khong-3d|giam-chuyen-dong] [--hop-thu-lon]
// Không --man: giao diện cũ chụp mọi thẻ đang hiện của bàn (#cb [data-the]); giao diện khác chụp các màn theo nút data-man.
// Bàn Việc dựng trong tiến trình với thư mục tạm như do.mjs; không chạy exe, không cửa sổ thật.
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
const gd = A['giao-dien'] || 'cu';
if (!['cu', 'moi'].includes(gd)) throw new Error('giao diện lạ: ' + gd);
const CO = { thuong: [], 'khong-3d': ['--disable-3d-apis'], 'giam-chuyen-dong': ['--force-prefers-reduced-motion'] }[A['che-do'] || 'thuong'];
if (!CO) throw new Error('chế độ lạ: ' + A['che-do']);
const ra = path.resolve(A.ra);
fs.mkdirSync(ra, { recursive: true });
const tam = path.resolve(A.tam || 'C:\\Orca\\_tam\\b24-do', `chup-${gd}-${Date.now()}`);
const ban = await dungBan(tam, gd === 'moi', !!A['hop-thu-lon']);
const b = await moTrinhDuyet({ co: CO, rong: 1366, cao: 768 });
const anh = [];
try {
  await b.den(ban.url); await ngu(1500);
  const man = A.man ? String(A.man).split(',') : await b.tinh(gd === 'cu'
    ? "[...document.querySelectorAll('#cb [role=tablist] [data-the]')].filter(x=>!x.hidden).map(x=>x.dataset.the)"
    : "[...new Set([...document.querySelectorAll('[data-man]')].map(x=>x.dataset.man))]", false);
  for (const m of ['dau', ...man]) {
    if (m !== 'dau') {
      await b.den(ban.url); await ngu(1200);
      await b.tinh(`(()=>{const m=${JSON.stringify(m)};const n=document.querySelector('#cb [data-the="'+m+'"]')||document.querySelector('[data-man="'+m+'"]');if(n)n.click();else location.hash='man='+m})()`, false);
      await ngu(800);
    }
    const ten = `${gd}-${A['che-do'] || 'thuong'}-${m}-1366x768.png`;
    await b.chup(path.join(ra, ten));
    anh.push(ten); console.log(ten);
  }
} finally {
  if (b.loiTrang.length) console.log('LOI TRANG:', JSON.stringify(b.loiTrang.slice(0, 20)));
  await b.dong(); await ban.dong();
  fs.rmSync(tam, { recursive: true, force: true });
}
fs.writeFileSync(path.join(ra, `chup-${gd}.json`), JSON.stringify({ luc: new Date().toISOString(), anh, loi_trang: b.loiTrang }, null, 1));
