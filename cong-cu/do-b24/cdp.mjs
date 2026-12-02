// Bộ điều khiển Edge không giao diện qua DevTools Protocol, cho bài Host đo B24 (Node 22+: có sẵn WebSocket, fetch; không gói ngoài).
// Dựng từ bộ đo mockup specs/028-b24-lam-lai-ui-tram/thiet-ke/bang-chung/cdp.mjs. Một trình duyệt một lúc, không cửa sổ thật,
// mạng ngoài 127.0.0.1 bị chặn ở bộ phân giải tên; tự đóng theo PID và xoá hồ sơ tạm khi xong.
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { fileURLToPath } from 'node:url';

export const ngu = (ms) => new Promise((r) => setTimeout(r, ms));

// Bàn Việc dựng trong tiến trình Python với thư mục tạm (ban_viec_tam.py; analyze-1 C2). moi: bàn được bật giao diện bản 60;
// lon: bộ hộp thư lớn của FR-033. Trả về { url, bo, cpu(): giây CPU của tiến trình Bàn Việc, dong() }.
export async function dungBan(thu, moi, lon, khoa = false) {
  const p = spawn(process.env.PYTHON || 'python', [path.join(path.dirname(fileURLToPath(import.meta.url)), 'ban_viec_tam.py'), '--goc', thu,
    ...(lon ? ['--lon'] : []), ...(moi ? ['--moi'] : []), ...(khoa ? ['--khoa'] : [])], { stdio: ['pipe', 'pipe', 'inherit'] });
  const hang = []; let cho = null; let buf = '';
  p.stdout.on('data', (d) => { buf += d; let i; while ((i = buf.indexOf('\n')) >= 0) { const l = buf.slice(0, i).trim(); buf = buf.slice(i + 1); if (cho) { const c = cho; cho = null; c(l); } else hang.push(l); } });
  const thoat = new Promise((_, j) => p.on('exit', (c) => j(new Error('Bàn Việc tạm thoát, mã ' + c))));
  thoat.catch(() => {});
  const dong1 = () => Promise.race([hang.length ? Promise.resolve(hang.shift()) : new Promise((r) => { cho = r; }), thoat]);
  const dau = JSON.parse(await dong1());
  return { url: dau.url, bo: dau.bo, cpu: async () => { p.stdin.write('cpu\n'); return JSON.parse(await dong1()).cpu; },
    dong: async () => { p.stdin.end(); if (p.exitCode === null) await new Promise((r) => p.on('exit', r)); } };
}

export function timEdge() {
  const ds = [process.env.TRINH_DUYET, path.join(process.env['ProgramFiles(x86)'] || '', 'Microsoft\\Edge\\Application\\msedge.exe'),
    path.join(process.env.ProgramFiles || '', 'Microsoft\\Edge\\Application\\msedge.exe')];
  const p = ds.find((x) => x && fs.existsSync(x));
  if (!p) throw new Error('không thấy Edge trên máy này (đặt TRINH_DUYET=<đường dẫn msedge.exe>)');
  return p;
}

// Một kết nối CDP: gửi lệnh, nghe sự kiện.
async function noi(url) {
  const ws = new WebSocket(url);
  await new Promise((r, j) => { ws.onopen = r; ws.onerror = () => j(new Error('không nối được ' + url)); });
  let id = 0; const cho = new Map(); const nghe = [];
  ws.onmessage = (e) => {
    const m = JSON.parse(e.data);
    if (m.id && cho.has(m.id)) { const { r, j } = cho.get(m.id); cho.delete(m.id); m.error ? j(new Error(JSON.stringify(m.error))) : r(m.result); }
    else if (m.method) nghe.slice().forEach((f) => f(m));
  };
  const gui = (method, params = {}) => new Promise((r, j) => { const n = ++id; cho.set(n, { r, j }); ws.send(JSON.stringify({ id: n, method, params })); });
  return { gui, nghe, dong: () => ws.close() };
}

export async function moTrinhDuyet({ co = [], rong = 1366, cao = 768 } = {}) {
  const hoso = fs.mkdtempSync(path.join(os.tmpdir(), 'b24-do-ed-'));
  const thamSo = ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${hoso}`, '--no-first-run',
    '--no-default-browser-check', '--disable-extensions', '--disable-background-networking', '--disable-sync',
    '--disable-component-update', '--disable-default-apps', '--no-pings', '--no-proxy-server', '--mute-audio', `--window-size=${rong},${cao}`,
    '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1', ...co, 'about:blank'];
  const tt = spawn(timEdge(), thamSo, { stdio: 'ignore' });
  const tep = path.join(hoso, 'DevToolsActivePort');
  for (let i = 0; i < 150 && !fs.existsSync(tep); i++) await ngu(100);
  if (!fs.existsSync(tep)) { try { process.kill(tt.pid); } catch (e) { /* đã thoát */ } throw new Error('Edge không mở cổng gỡ lỗi'); }
  let cong = '';
  for (let i = 0; i < 20 && !cong; i++) { cong = fs.readFileSync(tep, 'utf8').split('\n')[0].trim(); if (!cong) await ngu(100); }
  const goc = `http://127.0.0.1:${cong}`;
  let trang = null;
  for (let i = 0; i < 50 && !trang; i++) {
    trang = (await (await fetch(`${goc}/json/list`)).json()).find((t) => t.type === 'page');
    if (!trang) await ngu(100);
  }
  const td = await noi((await (await fetch(`${goc}/json/version`)).json()).webSocketDebuggerUrl);   // kết nối cấp trình duyệt: SystemInfo
  const p = await noi(trang.webSocketDebuggerUrl);
  const { gui, nghe } = p;
  await gui('Page.enable'); await gui('Runtime.enable'); await gui('Network.enable');
  const loiTrang = []; const yeuCau = [];
  nghe.push((m) => {
    if (m.method === 'Runtime.exceptionThrown') loiTrang.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text);
    if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') loiTrang.push(m.params.args.map((a) => a.value ?? a.description).join(' '));
    if (m.method === 'Network.requestWillBeSent') yeuCau.push(m.params.request.url);
  });
  let coHien = { width: rong, height: cao, deviceScaleFactor: 1, mobile: false };
  async function coManHinh({ rong: w = rong, cao: h = cao, ty = 1 } = {}) {
    coHien = { width: w, height: h, deviceScaleFactor: ty, mobile: false };
    await gui('Emulation.setDeviceMetricsOverride', coHien);
  }
  await coManHinh();
  async function den(url) {
    const xong = new Promise((r) => { const f = (m) => { if (m.method === 'Page.loadEventFired') { nghe.splice(nghe.indexOf(f), 1); r(); } }; nghe.push(f); });
    await gui('Page.navigate', { url });
    await Promise.race([xong, ngu(30000)]);
  }
  async function tinh(bieuThuc, cho2 = true) {
    const kq = await gui('Runtime.evaluate', { expression: bieuThuc, awaitPromise: cho2, returnByValue: true });
    if (kq.exceptionDetails) throw new Error(kq.exceptionDetails.exception?.description || kq.exceptionDetails.text);
    return kq.result.value;
  }
  async function chup(tepRa) {
    const kq = await gui('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false });
    fs.writeFileSync(tepRa, Buffer.from(kq.data, 'base64'));
  }
  // Giây CPU đã dùng của các tiến trình Edge, cộng theo loại (browser, renderer, GPU...).
  async function cpuTienTrinh() {
    const ds = (await td.gui('SystemInfo.getProcessInfo')).processInfo;
    const theoLoai = {};
    for (const x of ds) theoLoai[x.type] = (theoLoai[x.type] || 0) + x.cpuTime;
    return theoLoai;
  }
  async function dong() {
    try { await td.gui('Browser.close'); } catch (e) { /* đã đóng */ }
    await ngu(500);
    try { process.kill(tt.pid); } catch (e) { /* đã thoát */ }
    for (let i = 0; i < 10; i++) {
      try { fs.rmSync(hoso, { recursive: true, force: true }); break; } catch (e) { await ngu(300); }   // tiến trình con còn giữ tệp: chờ rồi thử lại
    }
  }
  return { gui, nghe, td, den, tinh, chup, dong, coManHinh, cpuTienTrinh, loiTrang, yeuCau, pid: tt.pid, coHien: () => coHien };
}
