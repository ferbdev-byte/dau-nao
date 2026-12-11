// Nạp nguồn của phim vào kho phim (thư mục cong-cu/video-ky-nang): node cong-cu/video-ky-nang/src/nap.mjs <artifact.mjs của skill claude-motion> [thư mục ảnh của chup.py]
// Có thư mục ảnh thì nạp lại các ảnh màn hình (.webp) và khung.json của lượt chụp đó; không có thì chỉ nạp mã cảnh. Chạy từ gốc repo.
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const [A, anh] = process.argv.slice(2);
if (!A) throw new Error('thiếu đường dẫn artifact.mjs của skill claude-motion');
const src = path.dirname(new URL(import.meta.url).pathname.replace(/^\/(\w:)/, '$1')), goc = path.dirname(src);
const goi = (...a) => execFileSync(process.execPath, [A, ...a], { encoding: 'utf8', maxBuffer: 1 << 26 });
const tep = (ten) => ({ $file: path.join(src, ten) });
const viet = [{ op: 'set', path: 'film/meta', data: { v: 1, title: 'Kỹ năng của trợ lý', updatedAt: new Date().toISOString() } }];
if (anh) {
  fs.copyFileSync(path.join(anh, 'khung.json'), path.join(src, 'khung.json'));
  for (const f of fs.readdirSync(anh).filter((x) => x.endsWith('.webp'))) {
    const kq = JSON.parse(goi('upload', goc, path.join(anh, f), '--name', f));
    viet.push({ op: 'set', path: 'assets/' + f, data: { ref: kq.url, mime: kq.content_type, w: kq.w, h: kq.h } });
  }
}
viet.push({ op: 'set', path: 'modules/khung.json', data: { kind: 'json', text: tep('khung.json') } }, { op: 'set', path: 'modules/base.css', data: { kind: 'css', text: tep('base.css') } },
  { op: 'set', path: 'modules/shared.js', data: { kind: 'js', text: tep('shared.js') } }, { op: 'set', path: 'modules/score.js', data: { kind: 'js', text: tep('score.js') } });
for (const f of fs.readdirSync(src).filter((x) => /^scene-.*\.js$/.test(x))) viet.push({ op: 'set', path: 'modules/' + f, data: { kind: 'js', text: tep(f) } });
viet.push({ op: 'set', path: 'modules/scenes.json', data: { kind: 'json', text: tep('scenes.json') } }, { op: 'set', path: 'film/script', data: { code: 'window.CUT = kit.scenes();' } });
const lo = path.join(src, '.nap.json');
fs.writeFileSync(lo, JSON.stringify(viet));
try { goi('write-db', goc, lo); } finally { fs.rmSync(lo); }
console.log(goi('check', goc));
