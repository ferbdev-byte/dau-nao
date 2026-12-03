// B38-3: đo app Host mới trên "máy yếu" và chụp từng màn. Chạy trên máy host (Edge, Node 22+), qua bài MayYeu của
// tests/test_b38_host_moi_trinh_duyet.py (máy chủ thử trong thư mục tạm), hoặc tay:
//   node cong-cu/do-host-moi.mjs --url http://127.0.0.1:<cổng>/host-moi --ra C:\Orca\_tam\gui [--tien-to b38-3t-] [--cpu 4]
// CPU chậm 4 lần (Emulation.setCPUThrottlingRate, như lượt may-yeu của do-b24). Đo: từ lúc mở trang tới lúc có số liệu đầu và bản đồ
// đã vẽ (so_lieu_ms); từ lúc đổi địa chỉ tới lúc khung màn có chữ, từng màn (man). Chụp <ra>/<tiền tố>ban-do.png, <tiền tố><màn>.png,
// <tiền tố>ctrl-k.png. In một dòng JSON cuối; mã thoát 1 khi có lỗi trang hay quá 2 giây.
import { moTrinhDuyet, ngu } from './do-b24/cdp.mjs';
import fs from 'node:fs';
import path from 'node:path';

const A = {};
for (let i = 2; i < process.argv.length; i += 2) A[process.argv[i].replace(/^--/, '')] = process.argv[i + 1];
if (!A.url || !A.ra) throw new Error('cần --url <địa chỉ app> --ra <thư mục ảnh>');
const ra = path.resolve(A.ra), tien = A['tien-to'] ?? 'b38-3t-', HAN = 2000;
fs.mkdirSync(ra, { recursive: true });

// chờ tới khi biểu thức đúng; trả số ms (đồng hồ trang) hay -1 khi quá hạn
const cho = (b, bt, han = 10000) => b.tinh(`(async()=>{const t0=performance.now();while(performance.now()-t0<${han}){if(${bt})return performance.now()-t0;await new Promise(r=>setTimeout(r,20))}return -1})()`);

const b = await moTrinhDuyet({ rong: 1440, cao: 900 });
const kq = { url: A.url, cpu: +(A.cpu || 4), man: {}, anh: [] };
try {
  await b.gui('Emulation.setCPUThrottlingRate', { rate: kq.cpu });
  const t0 = Date.now();
  await b.gui('Page.navigate', { url: A.url });
  await ngu(50);
  const coSo = "window.HM&&HM.api&&HM.api.trang()&&document.getElementById('hm-chinh')&&(document.getElementById('hm-chinh').children.length>0||!Object.values(HM.man).some(o=>o.goc))";
  const doi = await cho(b, coSo, 15000);
  kq.so_lieu_ms = doi < 0 ? -1 : Date.now() - t0;
  await ngu(800);
  const chup = async (ten) => { const p = path.join(ra, tien + ten + '.png'); await b.chup(p); kq.anh.push(p); };
  await chup('ban-do');
  const ds = await b.tinh("Object.values(HM.man).filter(o=>!o.goc&&!o.an).map(o=>o.ten)", false);
  for (const ten of ds) {
    const ms = await b.tinh(`(async()=>{const t0=performance.now();location.hash='#/man/${ten}';
      while(performance.now()-t0<${HAN * 3}){const n=document.getElementById('hm-man-noi');if(!document.getElementById('hm-man').hidden&&n&&n.textContent.trim())return performance.now()-t0;await new Promise(r=>setTimeout(r,16))}return -1})()`);
    kq.man[ten] = ms < 0 ? 99999 : Math.round(ms);
    await ngu(600);
    await chup(ten);
    await b.tinh("location.hash='#/'", false); await ngu(300);
  }
  await b.tinh("document.dispatchEvent(new KeyboardEvent('keydown',{key:'k',ctrlKey:true,bubbles:true,cancelable:true}))", false);
  await ngu(400);
  await chup('ctrl-k');
  kq.hm_loi = await b.tinh("(HM.loi||[]).map(x=>x.chu)", false);
} finally {
  kq.loi = [...b.loiTrang, ...(kq.hm_loi || [])];
  await b.dong();
}
console.log(JSON.stringify(kq));
process.exitCode = kq.loi.length || kq.so_lieu_ms < 0 || kq.so_lieu_ms >= HAN || Object.values(kq.man).some((x) => x >= HAN) ? 1 : 0;
