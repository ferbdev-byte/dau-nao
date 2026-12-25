// B243: soát chữ dày cho trang cảnh (mặc định mỗi 0,1 giây) và xuất tiếng động, chữ đã vẽ cho máy chủ.
// readcheck của engine chỉ lấy 8 mốc nên sót lỗi; ở đây dùng cùng ngưỡng (sát mép 14 px, chữ đè chữ trên 32%, bỏ con dấu) trên mọi mốc.
// node soat.mjs <index.html> <ra.json> [bước giây]    biến EXPLAINER_ROOT: thư mục engine explainer-video; CHROME_PATH: Chrome.
// Ra: {"duration", "events", "chu": [mọi dòng chữ đã vẽ], "loi": [...]}. Mã thoát 1 khi có lỗi.
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const ROOT = process.env.EXPLAINER_ROOT;
const [html, ra, buoc = '0.1'] = process.argv.slice(2);
if (!ROOT || !html || !ra) { console.error('dùng: EXPLAINER_ROOT=... node soat.mjs <index.html> <ra.json> [bước]'); process.exit(2); }
setTimeout(() => { console.error('soát quá 300 giây'); process.exit(3); }, 300000).unref();
const nap = (p) => import(pathToFileURL(path.join(ROOT, p)).href);
const { startStaticServer, REPO_ROOT } = await nap('core/render/server.mjs');
const { launchHeadlessBrowser, resolveTargetUrl } = await nap('core/render/browser.mjs');

const r = resolveTargetUrl(path.resolve(html), '', REPO_ROOT);
const srv = await startStaticServer({ rootDir: REPO_ROOT, extraMount: r.extraMount });
const br = await launchHeadlessBrowser();
const loi = [], chu = new Set();
let kq = { duration: 0, events: [] };
try {
  const ctx = await br.newContext({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: .5 });
  const page = await ctx.newPage();
  page.on('pageerror', (e) => loi.push('lỗi trang: ' + e.message));
  page.on('console', (m) => { if (m.type() === 'error') loi.push('lỗi trang: ' + m.text()); });
  page.on('response', (s) => { if (s.status() >= 400 && !s.url().endsWith('favicon.ico')) loi.push(s.status() + ' ' + s.url()); });
  await page.goto(`${srv.baseUrl}${r.urlPath}?aspect=9:16&capture=1`, { waitUntil: 'networkidle', timeout: 30000 });
  await page.waitForFunction(() => window.READY === true && typeof window.__EXPLAINER_READCHECK__ === 'function', null, { timeout: 30000 });
  kq = await page.evaluate(() => ({ duration: window.DUR, events: window.EV }));
  const b = Math.max(.02, Number(buoc));
  for (let t = 0; t < kq.duration; t += b) {
    const rc = await page.evaluate((x) => window.__EXPLAINER_READCHECK__(x), +t.toFixed(3));
    rc.texts.forEach((x) => chu.add(x.text));
    for (const x of rc.texts) {
      if (x.alpha >= .45 && (x.x0 < 14 || x.y0 < 14 || x.x1 > rc.width - 14 || x.y1 > rc.height - 14)) loi.push(`${t.toFixed(1)} s: chữ sát mép "${x.text}"`);
    }
    const ro = rc.texts.filter((x) => x.alpha >= .55 && x.role !== 'stamp');
    for (let i = 0; i < ro.length; i++) for (let j = i + 1; j < ro.length; j++) {
      const p = ro[i], q = ro[j];
      const giao = Math.max(0, Math.min(p.x1, q.x1) - Math.max(p.x0, q.x0)) * Math.max(0, Math.min(p.y1, q.y1) - Math.max(p.y0, q.y0));
      const ti = giao / Math.max(1, Math.min((p.x1 - p.x0) * (p.y1 - p.y0), (q.x1 - q.x0) * (q.y1 - q.y0)));
      if (ti > .32) loi.push(`${t.toFixed(1)} s: chữ đè chữ "${p.text}" / "${q.text}" ${Math.round(ti * 100)}%`);
    }
  }
  await ctx.close();
} catch (e) {
  loi.push('soát: ' + e.message);
} finally {
  await br.close();
  await srv.close();
}
const ds = [...new Set(loi)];
fs.writeFileSync(ra, JSON.stringify({ duration: kq.duration, events: kq.events, chu: [...chu], loi: ds }, null, 1));
if (ds.length) { console.error(ds.slice(0, 5).join('\n')); process.exit(1); }
console.log(`soat xong: ${kq.events.length} tieng dong, ${chu.size} dong chu`);
