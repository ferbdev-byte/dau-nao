// Bài Host đo B24 (spec 028: FR-011..FR-014, FR-033, FR-047; research R-05; data-model "Phép đo"). Chỉ chạy trên máy host, ngoài
// test_server.py, khi giữ khoá bộ kiểm C:\Orca\BaoLong\khoa-bo-kiem.txt; một trình duyệt một lúc. Node thuần, Edge có sẵn không giao diện.
//
//   node cong-cu/do-b24/do.mjs [--luot gpu-intel,may-yeu,gpu-yeu,swiftshader,khong-3d,giam-chuyen-dong,chan-mang]
//        [--giao-dien moi,khoa] [--hop-thu-lon] [--man <màn,...>] [--ra <tệp.json>] [--tam <thư mục tạm>]
//        [--tai 10] [--api 100] [--cuon 10] [--giay 30] [--lap 5] [--ranh 300] [--ranh-luot gpu-intel] [--luid 0,79402] [--giu]
//   node cong-cu/do-b24/do.mjs --tu-kiem      (tự kiểm phần tính số và phần đọc LUID, không mở trình duyệt)
//
// Bàn Việc dựng trong tiến trình Python với thư mục tạm (ban_viec_tam.py; analyze-1 C2): không chạy BanViec.exe hay tệp cài, không
// trả lời "Có" ở hộp tự chạy cùng Windows, không đọc Syncthing hay Startup của máy. GPU Intel chọn bằng --use-adapter-luid; LUID dò lúc
// chạy ở trang edge://gpu (analyze-1 C3), không viết cứng vì Windows cấp lại mỗi lần khởi động. Không đổi cài đặt Windows nào.
// Mỗi dòng kết quả có đủ năm trường của "Phép đo": may, luot, canh, ket_qua, cach_gia_lap.
import { moTrinhDuyet, dungBan, ngu } from './cdp.mjs';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';

// ---------- tính số ----------
const sap = (a) => [...a].sort((x, y) => x - y);
export function phanVi(a, p) { if (!a.length) return null; const s = sap(a); return s[Math.min(s.length - 1, Math.ceil((p / 100) * s.length) - 1)]; }
const tron = (x, n = 1) => (x == null ? null : Math.round(x * 10 ** n) / 10 ** n);
// Khoảng giữa hai khung (ms) -> số liệu của SC-004: khung/giây trung bình, p95, p99, số khung > 33 ms, khung lâu nhất.
export function thongKeKhung(k) {
  const tong = k.reduce((s, x) => s + x, 0);
  return { so_khung: k.length, fps_tb: tron(tong ? (k.length * 1000) / tong : 0), p95_ms: tron(phanVi(k, 95), 2), p99_ms: tron(phanVi(k, 99), 2),
    khung_tren_33ms: k.filter((x) => x > 33).length, lau_nhat_ms: tron(k.length ? Math.max(...k) : null, 2) };
}
export const thongKeMoc = (a) => ({ lan: a.length, trung_vi: tron(phanVi(a, 50)), p95: tron(phanVi(a, 95)), lon_nhat: tron(a.length ? Math.max(...a) : null) });
// Các GPU trang edge://gpu kê: "GPU1 : VENDOR= 0x8086, DEVICE=0x7d67 [Intel(R) Graphics], ..., LUID={0,79402}, ..." (đã xác minh 26/11/2026:
// SystemInfo.getInfo của CDP không có LUID; trang edge://gpu có).
export function docGpu(chu) {
  return [...chu.matchAll(/VENDOR=\s*0x([0-9a-f]+),\s*DEVICE=0x([0-9a-f]+)(?:\s*\[([^\]]*)\])?[^{}]*?LUID=\{(-?\d+),(\d+)\}/gi)]
    .map((m) => ({ vendor: m[1].toLowerCase(), device: m[2].toLowerCase(), ten: m[3] || '', luid: `${m[4]},${m[5]}` }));
}

if (process.argv.includes('--tu-kiem')) {
  const t = thongKeKhung([10, 10, 10, 40]);
  console.assert(t.so_khung === 4 && t.khung_tren_33ms === 1 && t.lau_nhat_ms === 40 && t.fps_tb === 57.1 && t.p95_ms === 40, JSON.stringify(t));
  console.assert(phanVi([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 95) === 10 && phanVi([5], 50) === 5 && phanVi([], 50) === null);
  const g = docGpu('GPU0 : VENDOR= 0x10de, DEVICE=0x2d04 [NVIDIA GeForce RTX 5060 Ti], SUBSYS=0x7377, REV=161, LUID={0,74233}, DRIVER_VENDOR=NVIDIA *ACTIVE* GPU1 : VENDOR= 0x8086, DEVICE=0x7d67 [Intel(R) Graphics], SUBSYS=0x88ef1043, REV=6, LUID={0,79402}, DRIVER_VERSION=1 NPU0 : VENDOR= 0x8086, DEVICE=0xad1d, LUID={0,80328}, DRIVER_VERSION=0');
  console.assert(g.length === 3 && g[1].luid === '0,79402' && g[1].ten === 'Intel(R) Graphics' && g[2].ten === '' && g[2].luid === '0,80328', JSON.stringify(g));
  console.log('tu kiem xong');
  process.exit(0);
}

// ---------- tham số ----------
const A = {};
for (let i = 2; i < process.argv.length; i++) {
  const k = process.argv[i]; if (!k.startsWith('--')) continue;
  const v = process.argv[i + 1];
  if (v === undefined || v.startsWith('--')) A[k.slice(2)] = true; else { A[k.slice(2)] = v; i++; }
}
const so = (k, d) => (A[k] === undefined ? d : Number(A[k]));
const ds = (k, d) => String(A[k] ?? d).split(',').map((s) => s.trim()).filter(Boolean);
const CH = { tai: so('tai', 10), api: so('api', 100), cuon: so('cuon', 10), giay: so('giay', 30), lap: so('lap', 5), ranh: so('ranh', 300), rong: 1366, cao: 768 };

// Bảy lượt (research R-05; analyze-1 E2, E14). intel: chọn GPU tích hợp Intel bằng LUID dò lúc chạy.
const LUOT = {
  'gpu-intel': { intel: true },
  'may-yeu': { intel: true, cpu: 4, gia_lap: 'máy yếu: Emulation.setCPUThrottlingRate 4 (CPU chậm 4 lần) trên GPU Intel' },
  'gpu-yeu': { intel: true, ty: 2, gia_lap: 'GPU yếu: deviceScaleFactor 2 (gấp 4 lần điểm ảnh phải vẽ) trên GPU Intel' },
  swiftshader: { co: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'], gia_lap: 'bộ vẽ phần mềm SwiftShader (--use-angle=swiftshader)' },
  'khong-3d': { co: ['--disable-3d-apis'], gia_lap: 'không WebGL (--disable-3d-apis)' },
  'giam-chuyen-dong': { intel: true, co: ['--force-prefers-reduced-motion'], gia_lap: 'giảm chuyển động (--force-prefers-reduced-motion) trên GPU Intel' },
  'chan-mang': { intel: true, mang: true, gia_lap: 'chặn mọi tên miền trừ 127.0.0.1 (--host-resolver-rules), ghi mọi yêu cầu trang gửi khi bộ đệm trống' },
};
// Giao diện đo. Từ B24-7 Bàn Việc chỉ còn một trang (ban-viec.html, màn đầu Hôm nay); số của trang cũ (cu) và bản 60 nằm ở bao-cao-do-b24-1.md.
// moi: bàn đã đăng nhập; khoa: bàn chưa đăng nhập, trang dừng ở màn khoá (ô mật khẩu). Màn mở bằng #man=<tên> như mục trình đơn của trang.
// dung: phần tử của thao tác chính đầu tiên (FR-012): nút đầu tiên của "Cần bạn làm", có sau lời /api/state đầu;
// cuon: danh sách dài để cuộn (FR-033), vung là chỗ đặt con trỏ chuột khi lăn.
const MO_HO = "location.hash='#man=hom-nay'; await new Promise(r=>setTimeout(r,300)); location.hash='#man=ho-so'; await new Promise(r=>setTimeout(r,400));";
const GIAO_DIEN = {
  moi: { dung: '[data-man="hom-nay"] [data-o="ds-viec"] button', cuon: [
    { ten: 'ho-so-200-file', mo: MO_HO + " document.querySelector('[data-man=\"ho-so\"] [data-ho=\"HS-0001\"]').click()", vung: '[data-man="ho-so"]' },
    { ten: 'danh-sach-ho-so', mo: MO_HO, vung: '[data-man="ho-so"]' },
    { ten: 'viec-duoc-giao (danh sach phieu)', mo: "location.hash='#man=viec-giao'", vung: '[data-man="viec-giao"]' }] },
  khoa: { khoa: true, dung: '#bv-khoa-mk', cuon: [] },
};
const luotChon = ds('luot', 'gpu-intel');
const gdChon = ds('giao-dien', 'moi');
for (const l of luotChon) if (!LUOT[l]) throw new Error('lượt lạ: ' + l + ' (có: ' + Object.keys(LUOT).join(', ') + ')');
for (const g of gdChon) if (!GIAO_DIEN[g]) throw new Error('giao diện lạ: ' + g + ' (có: ' + Object.keys(GIAO_DIEN).join(', ') + ')');
const manChon = ds('man', '');
const ranhLuot = ds('ranh-luot', 'gpu-intel');
const TAM = path.resolve(A.tam || 'C:\\Orca\\_tam\\b24-do');
if (TAM.toLowerCase().startsWith('c:\\kho')) throw new Error('thư mục tạm không được nằm trong kho thật');
const RA = A.ra ? path.resolve(A.ra) : path.join(TAM, 'ket-qua.json');

// ---------- đo trong trang ----------
const KHUNG = (ms) => `new Promise(r=>{const t=[];let d=null;function f(n){if(d===null)d=n;t.push(n);if(n-d<${ms})requestAnimationFrame(f);else{const k=[];for(let i=1;i<t.length;i++)k.push(t[i]-t[i-1]);r(k)}}requestAnimationFrame(f)})`;
// Mốc "dùng được" (FR-012): phần tử thao tác chính đầu tiên hiện, có cỡ, không bị phủ (điểm giữa của nó là chính nó). Tự thôi sau 20 giây.
// window.__mocLy giữ lý do lần xét cuối chưa đạt, để báo cáo nói được vì sao không tới mốc.
const MOC = (sel) => `(()=>{const S=${JSON.stringify(sel)};const d=performance.now();function ok(e){if(!e||e.disabled)return'khong-thay';const r=e.getBoundingClientRect();if(r.width<1||r.height<1)return'khong-co-co';if(r.bottom<0||r.top>innerHeight)return'ngoai-khung y='+Math.round(r.top);const x=document.elementFromPoint(r.left+r.width/2,(Math.max(r.top,0)+Math.min(r.bottom,innerHeight))/2);return x&&(x===e||e.contains(x)||x.contains(e))?'':'bi-phu: '+(x?x.tagName+'#'+x.id+'.'+x.className:'-')}
 function f(){const l=ok(document.querySelector(S));if(!l){window.__dungDuoc=performance.now();return}window.__mocLy=l;if(performance.now()-d<20000)requestAnimationFrame(f)}requestAnimationFrame(f)})()`;
const MAY_TRANG = `(()=>{const c=document.createElement('canvas');const g=c.getContext('webgl');let ren=null;if(g){const e=g.getExtension('WEBGL_debug_renderer_info');ren=e?g.getParameter(e.UNMASKED_RENDERER_WEBGL):g.getParameter(g.RENDERER)}
 return{renderer_webgl:ren,khung_nhin:innerWidth+'x'+innerHeight,dpr:devicePixelRatio,giam_chuyen_dong:matchMedia('(prefers-reduced-motion: reduce)').matches,
 canvas:[...document.querySelectorAll('canvas')].map(x=>x.width+'x'+x.height+' (hiện '+x.clientWidth+'x'+x.clientHeight+')')}})()`;

async function choDungDuoc(b) {
  for (let i = 0; i < 200; i++) { const v = await b.tinh('window.__dungDuoc ?? null', false); if (v != null) return v; await ngu(100); }
  return null;
}

async function doTai(b, url) {
  const lanh = [], am = [], nap = [], ly = new Set();
  for (const [dsMoc, xoa] of [[lanh, true], [am, false]]) {
    for (let i = 0; i < CH.tai; i++) {
      if (xoa) { await b.gui('Network.clearBrowserCache'); await b.den('about:blank'); }
      await b.den(url);
      const v = await choDungDuoc(b);
      if (v != null) dsMoc.push(v); else ly.add(await b.tinh('window.__mocLy ?? "chưa xét lần nào"', false));
      if (xoa) nap.push(await b.tinh("(()=>{const n=performance.getEntriesByType('navigation')[0];return n?n.loadEventEnd:null})()", false));
    }
  }
  return { lanh: thongKeMoc(lanh), am: thongKeMoc(am), load_event_lanh: thongKeMoc(nap.filter((x) => x != null)),
    khong_toi_moc: 2 * CH.tai - lanh.length - am.length, ly_khong_toi: [...ly] };
}

async function doApi(url) {
  const t = []; let byte = 0;
  for (let i = 0; i < CH.api; i++) {
    const d = performance.now();
    const r = await fetch(url + 'api/state'); const b = await r.arrayBuffer();
    t.push(performance.now() - d); byte = b.byteLength;
    if (!r.ok) throw new Error('/api/state trả ' + r.status);
  }
  return { ...thongKeMoc(t), byte_tra_loi: byte };
}

async function doCuon(b, c) {
  await b.tinh(`(async()=>{${c.mo}})()`);
  await ngu(800);
  // Con trỏ đặt giữa phần tử cuộn được lớn nhất trong vùng (overflow auto/scroll, có phần dư); không có thì giữa vùng (trang cuộn cả).
  const vung = await b.tinh(`(()=>{const v=document.querySelector(${JSON.stringify(c.vung)});if(!v)return null;
    const ds=[v,...v.querySelectorAll('*')].filter(x=>/(auto|scroll)/.test(getComputedStyle(x).overflowY)&&x.scrollHeight-x.clientHeight>20&&x.clientHeight>0);
    const e=ds.sort((a,b)=>(b.scrollHeight-b.clientHeight)-(a.scrollHeight-a.clientHeight))[0]||v;const r=e.getBoundingClientRect();
    window.__cuon=0;document.addEventListener('scroll',()=>window.__cuon++,{capture:true,passive:true});
    return{x:Math.round(Math.min(Math.max(r.left+r.width/2,5),innerWidth-5)),y:Math.round(Math.min(Math.max(r.top+r.height/2,5),innerHeight-5)),
      dong:v.querySelectorAll('li,button,tr').length,cao:Math.max(document.scrollingElement.scrollHeight,e.scrollHeight),
      phan_tu_cuon:e===v?'(cả vùng)':e.tagName+(e.id?'#'+e.id:'')+(e.className?'.'+String(e.className).split(' ')[0]:'')}})()`, false);
  if (!vung) return { loi: 'không thấy ' + c.vung };
  const khung = b.tinh(KHUNG(CH.cuon * 1000));
  const dau = Date.now(); let chieu = 1;
  while (Date.now() - dau < CH.cuon * 1000) {   // lăn chuột đều: 120 điểm mỗi 100 ms, đổi chiều mỗi 2 giây
    if (Math.floor((Date.now() - dau) / 2000) % 2) chieu = -1; else chieu = 1;
    await b.gui('Input.dispatchMouseEvent', { type: 'mouseWheel', x: vung.x, y: vung.y, deltaX: 0, deltaY: 120 * chieu });
    await ngu(100);
  }
  const k = await khung;
  const suKien = await b.tinh('window.__cuon', false);
  return { ...thongKeKhung(k), phan_tu_trong_vung: vung.dong, chieu_cao_noi_dung: vung.cao, phan_tu_cuon: vung.phan_tu_cuon, su_kien_cuon: suKien,
    ...(suKien ? {} : { canh_bao: 'không cuộn được lần nào: nội dung vừa khung hay con trỏ không nằm trên chỗ cuộn được; số khung không phải số khi cuộn' }) };
}

async function veMan(b, man) {
  return b.tinh(`(()=>{location.hash='#man='+${JSON.stringify(man)};return'hash'})()`, false);
}

async function doTre(b) {   // phím Tab 20 lần; Event Timing ghi mọi sự kiện ≥ 16 ms (kiểu INP, FR-014 CHK008)
  await b.tinh(`window.__tre=[];new PerformanceObserver(l=>l.getEntries().forEach(e=>window.__tre.push(e.duration))).observe({type:'event',durationThreshold:16})`, false);
  for (let i = 0; i < 20; i++) {
    await b.gui('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Tab', code: 'Tab', windowsVirtualKeyCode: 9 });
    await b.gui('Input.dispatchKeyEvent', { type: 'keyUp', key: 'Tab', code: 'Tab', windowsVirtualKeyCode: 9 });
    await ngu(150);
  }
  await ngu(300);
  const t = await b.tinh('window.__tre', false);
  return { phim: 20, su_kien_tu_16ms: t.length, p95_ms: t.length ? tron(phanVi(t, 95)) : '< 16 (không sự kiện nào từ 16 ms)' };
}

async function doKhiAn(b) {   // FR-014: khung vẽ khi cửa sổ ẩn phải bằng 0 sau 1 giây. Thẻ khác lên trước thì trang này ẩn.
  const { targetId } = await b.td.gui('Target.createTarget', { url: 'about:blank' });
  await ngu(1000);
  const kq = await b.tinh(`new Promise(r=>{let n=0;const f=()=>{n++;requestAnimationFrame(f)};requestAnimationFrame(f);setTimeout(()=>r({khung_1_5_giay:n,hien:document.visibilityState}),1500)})`);
  await b.td.gui('Target.closeTarget', { targetId });
  await b.gui('Page.bringToFront');
  return kq;
}

async function doRanh(b, ban) {   // CPU lúc rảnh (FR-014 CHK018, analyze-4 E35; FR-033 CHK022): trang mở, không ai đụng
  const loi = os.cpus().length;
  const td0 = await b.cpuTienTrinh(), py0 = await ban.cpu(), t0 = performance.now();
  await ngu(CH.ranh * 1000);
  const td1 = await b.cpuTienTrinh(), py1 = await ban.cpu(), giay = (performance.now() - t0) / 1000;
  const phan = (a, z) => tron(((z - a) / giay) * 100, 2);
  const edge = {}; let tong = 0;
  for (const k of Object.keys(td1)) { edge[k] = phan(td0[k] || 0, td1[k]); tong += (td1[k] - (td0[k] || 0)); }
  return { giay: tron(giay), don_vi: '% một nhân CPU (chia ' + loi + ' để ra % cả máy)', so_nhan: loi, edge_theo_tien_trinh: edge,
    edge_tong: tron((tong / giay) * 100, 2), ban_viec_python: phan(py0, py1) };
}

// ---------- máy và GPU ----------
function thongTinMayTinh() {
  let quet = null, gpuWin = null;
  try {   // chỉ đọc: tần số quét và tên card của Windows
    const r = execFileSync('powershell', ['-NoProfile', '-Command', 'Get-CimInstance Win32_VideoController | Select-Object Name,CurrentRefreshRate,CurrentHorizontalResolution,CurrentVerticalResolution | ConvertTo-Json -Compress'], { encoding: 'utf8', timeout: 30000 });
    gpuWin = [].concat(JSON.parse(r)); quet = gpuWin.map((g) => `${g.Name}: ${g.CurrentRefreshRate ?? '-'} Hz ${g.CurrentHorizontalResolution ?? ''}x${g.CurrentVerticalResolution ?? ''}`);
  } catch (e) { quet = 'không đọc được: ' + e.message; }
  return { cpu: os.cpus()[0].model, so_nhan: os.cpus().length, ram_gb: tron(os.totalmem() / 2 ** 30), windows: os.release(), tan_so_quet_man: quet };
}

async function doLuid() {
  if (A.luid) return { luid: String(A.luid), nguon: 'tham số --luid' };
  const b = await moTrinhDuyet({ co: ['--use-angle=d3d11'] });
  let chu = '';
  try {
    await b.den('edge://gpu');
    for (let i = 0; i < 40 && !/LUID=/.test(chu); i++) {
      await ngu(250);
      chu = await b.tinh(`(()=>{const o=[];const di=(n)=>{if(n.shadowRoot)di(n.shadowRoot);for(const c of n.childNodes){if(c.nodeType===3)o.push(c.textContent);else di(c)}};di(document);return o.join(' ')})()`, false);
    }
  } finally { await b.dong(); }
  const gpu = docGpu(chu);
  const intel = gpu.find((g) => g.vendor === '8086' && /intel/i.test(g.ten));
  return { luid: intel ? intel.luid : null, nguon: 'trang edge://gpu, dòng GPUn ... LUID={cao,thấp}', gpu };
}

// ---------- chạy ----------
const ketQua = { luc: new Date().toISOString(), lenh: process.argv.slice(2).join(' '), cau_hinh: CH, may_tinh: thongTinMayTinh(), dong: [], hong: [] };
const can = luotChon.some((l) => LUOT[l].intel);
ketQua.luid = can ? await doLuid() : null;
fs.mkdirSync(TAM, { recursive: true });
const ghi = () => { fs.mkdirSync(path.dirname(RA), { recursive: true }); fs.writeFileSync(RA, JSON.stringify(ketQua, null, 1)); };

for (const gd of gdChon) {
  const G = GIAO_DIEN[gd];
  const thu = path.join(TAM, `ban-${gd}-${A['hop-thu-lon'] ? 'lon' : 'mau'}-${Date.now()}`);
  const ban = await dungBan(thu, !!A['hop-thu-lon'], G.khoa);
  ketQua.bo_du_lieu = ban.bo;
  try {
    const api = await doApi(ban.url);
    ketQua.dong.push({ may: ketQua.may_tinh, luot: '-', canh: { giao_dien: gd, ten: '/api/state', bo: ban.bo.ten }, ket_qua: api, cach_gia_lap: null });
    console.log(gd, '/api/state', JSON.stringify(api));
    for (const l of luotChon) {
      const L = LUOT[l];
      const co = [...(L.co || [])];
      if (L.intel) {
        if (!ketQua.luid?.luid) { ketQua.hong.push(`${gd}/${l}: không dò được LUID của GPU Intel`); continue; }
        co.push('--use-angle=d3d11', `--use-adapter-luid=${ketQua.luid.luid}`);
      }
      const d = performance.now();
      const b = await moTrinhDuyet({ co, rong: CH.rong, cao: CH.cao });
      const moNguoi = tron(performance.now() - d);
      const dong = (canh, kq) => { const x = { may, luot: l, canh: { giao_dien: gd, bo: ban.bo.ten, ...canh }, ket_qua: kq, cach_gia_lap: L.gia_lap || null }; ketQua.dong.push(x); console.log(gd, l, canh.ten, JSON.stringify(kq)); ghi(); };
      let may = {};
      try {
        if (L.cpu) await b.gui('Emulation.setCPUThrottlingRate', { rate: L.cpu });
        if (L.ty) await b.coManHinh({ rong: CH.rong, cao: CH.cao, ty: L.ty });
        await b.gui('Page.addScriptToEvaluateOnNewDocument', { source: MOC(G.dung) });
        const tai = await doTai(b, ban.url);
        const trang = await b.tinh(MAY_TRANG, false);
        const nhip = thongKeKhung(await b.tinh(KHUNG(1000)));
        const thongTin = await b.td.gui('SystemInfo.getInfo');
        may = { ...ketQua.may_tinh, ...trang, edge: (await b.td.gui('Browser.getVersion')).product, co_trinh_duyet: co.join(' ') || '(mặc định)',
          nhip_raf_hz: nhip.fps_tb, gpu_edge: thongTin.gpu.devices.map((x) => x.deviceString) };
        if (L.intel && !/intel/i.test(String(trang.renderer_webgl))) ketQua.hong.push(`${gd}/${l}: bộ vẽ WebGL không có "Intel": ${trang.renderer_webgl}`);
        dong({ ten: 'tai-trang', mo_trinh_duyet_nguoi_ms: moNguoi, moc: G.dung }, tai);
        for (const c of G.cuon) {
          await b.den(ban.url); await choDungDuoc(b);
          dong({ ten: 'cuon: ' + c.ten }, await doCuon(b, c).catch((e) => ({ loi: e.message })));   // bộ mẫu nhỏ không có hồ sơ: ghi lỗi của cảnh, lượt chạy tiếp
        }
        for (const m of manChon) {
          await b.den(ban.url); await choDungDuoc(b);
          const cach = await veMan(b, m); await ngu(1000);
          const lap = [];
          for (let i = 0; i < CH.lap; i++) lap.push(thongKeKhung(await b.tinh(KHUNG(CH.giay * 1000))));
          dong({ ten: 'man: ' + m, cach_mo: cach, giay: CH.giay }, { lap, canvas_sau: (await b.tinh(MAY_TRANG, false)).canvas, tre_phim: await doTre(b) });
        }
        await b.den(ban.url); await choDungDuoc(b);
        dong({ ten: 'cua-so-an' }, await doKhiAn(b));
        if (CH.ranh > 0 && ranhLuot.includes(l)) {
          await b.den(ban.url); await choDungDuoc(b);
          dong({ ten: 'ranh', man: 'màn đầu sau khi vào' }, await doRanh(b, ban));
        }
        dong({ ten: 'bo-nho' }, await b.gui('Runtime.getHeapUsage'));
        if (L.mang) {
          await b.gui('Network.clearBrowserCache'); b.yeuCau.length = 0;
          await b.den(ban.url); await choDungDuoc(b); await ngu(3000);
          dong({ ten: 'yeu-cau-mang' }, { tong: b.yeuCau.length, ngoai_127: [...new Set(b.yeuCau.filter((u) => !/^(http:\/\/127\.0\.0\.1[:/]|data:|blob:|about:)/.test(u)))] });
        }
        if (b.loiTrang.length) dong({ ten: 'loi-trang' }, b.loiTrang.slice(0, 30));
      } catch (e) {
        ketQua.hong.push(`${gd}/${l}: ${e.message}`);
      } finally { await b.dong(); }
    }
  } finally {
    await ban.dong();
    if (!A.giu) fs.rmSync(thu, { recursive: true, force: true });
  }
}
ghi();
console.log('ket qua:', RA);
if (ketQua.hong.length) { console.log('HONG:\n' + ketQua.hong.join('\n')); process.exit(1); }
