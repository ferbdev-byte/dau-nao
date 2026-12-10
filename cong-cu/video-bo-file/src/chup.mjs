// Chụp các màn thật của Bàn Việc làm hình nền cho video hướng dẫn bỏ file (B74): node cong-cu/video-bo-file/src/chup.mjs --ra <thư mục>
// Bàn Việc dựng trong tiến trình với thư mục tạm và dữ liệu mẫu (như cong-cu/do-b24/chup_huong_dan.mjs): tên bàn mẫu "Mai" (không trùng tên nhân viên nào), tên file mẫu,
// không email, không dữ liệu thật. Mỗi cảnh ra <tên>.webp (cửa sổ 1280x720, điểm ảnh gấp đôi) và khung.json: hộp bao của các chỗ máy quay
// và con trỏ của video cần tới, tính theo sân 1920x1080 của phim. Chụp xong: upload từng ảnh vào phim rồi ghi lại modules/khung.json (README).
import { moTrinhDuyet, dungBan, ngu } from '../../do-b24/cdp.mjs';
import fs from 'node:fs';
import path from 'node:path';

const A = {};
for (let i = 2; i < process.argv.length; i++) { const k = process.argv[i]; if (k.startsWith('--')) A[k.slice(2)] = process.argv[++i]; }
if (!A.ra) throw new Error('thiếu --ra <thư mục ghi ảnh>');
const ra = path.resolve(A.ra);
fs.mkdirSync(ra, { recursive: true });
const RONG = 1280, CAO = 720, TY = 1920 / RONG;

const TEN = 'Phieu can 0457.pdf';
const TEP = { le: [{ ma: 'f1', ten: 'Hop dong mau 2026.docx', o: 'xong' }, { ma: 'f2', ten: 'Bao gia thang 12.xlsx', o: 'cho' }, { ma: 'f3', ten: TEN, o: 'lam' }] };
const NV = { duyet: null, sep_day: null };
const SEP = { duyet: { ds: [], so_lay: [] }, sep_day: { sep: true, ban: ['Binh', 'Nga', 'Dung'], nhan: [], kho: [], tra: {}, gui: [] } };
const VUA = (chang, cau) => ({ up_drive: [{ ma: 'm1', ten: TEN, tt: 'xong', luc: 1796000000, chang, cau }] });
const DRIVE_MOT = { tt: 'dang', buoc: 'cho-loi-tat', dang_chay: false, thu_lai: false, ten_ban: 'Mai',
  nut: { lenh: 'mo-trang-ban', nhan: 'Mở trang thư mục bàn' }, nut_phu: null,
  dong: [{ ten: 'Google Drive trên máy', tt: 'xong', cau: 'Google Drive đã đăng nhập.' }, { ten: 'Thư mục bàn trong Drive của tôi', tt: 'cho', cau: 'Bấm Mở trang thư mục bàn.' }],
  mot_buoc: { cau: 'Còn đúng 1 bước: cho thư mục công ty hiện trên máy này.',
    phu: 'Bấm nút dưới đây. Trang thư mục Mai mở ra trên Google Drive. Bấm Thêm lối tắt, chọn Drive của tôi, bấm Thêm. Bàn Việc tự thấy thư mục sau đó.',
    nut: { lenh: 'mo-trang-ban', nhan: 'Mở trang, bấm Thêm lối tắt' }, gmail: '', doc: '' } };
const q = (s) => `document.querySelector(${JSON.stringify(s)})`;
const tha = `var d=new DataTransfer();d.items.add(new File(['x'],${JSON.stringify(TEN)}));document.getElementById('bd').dispatchEvent(new DragEvent('drop',{bubbles:true,cancelable:true,dataTransfer:d}))`;
const keo = "var d=new DataTransfer();d.items.add(new File(['x'],'a.pdf'));document.dispatchEvent(new DragEvent('dragover',{bubbles:true,cancelable:true,dataTransfer:d}))";
// máy giả cho cổng /api/up-drive: trả "đã lên Drive" (chỉ trong lượt chụp; trang thật không có chế độ giả lập)
const UP = "window.XMLHttpRequest=function(){var x=this,h={};x.upload={};x.open=function(){};x.setRequestHeader=function(k,v){h[k]=v};"
  + "x.send=function(){setTimeout(function(){x.status=200;x.responseText=JSON.stringify({ok:true,ten:decodeURIComponent(h['X-Ten']),ma:'m1',tt:'xong'});x.onload()},30)}}";
const THE = '.bd-cot.trai li[data-i="0"] .bd-pb';
// do: tên → bộ chọn; hộp bao ghi vào khung.json theo sân phim
const CANH = [
  { ten: 'chinh', them: NV, do: { the: THE, chon: '[data-lam=chon-file]', mo: '[data-lam=mo-drive]', video: '.m-chinh-video', tim: '.bd-cot.trai li[data-i="1"] .bd-pb', timO: '#c-tim-o', vong: '#bd-sao .bd-nut[data-i="0"]' } },
  { ten: 'keo', them: NV, lam: keo, do: {} },
  { ten: 'len', them: Object.assign({}, NV, VUA('drive', 'Bỏ lúc 09:12, đang chờ công ty nhận (thường dưới 5 phút).')), lam: UP + ';' + tha, cho: q('#c-up .bv-tot'), do: { the: THE, up: '#c-up', chang: '#c-chang' } },
  { ten: 'nhan', them: Object.assign({}, NV, VUA('nhan', 'Công ty đã nhận. Gõ tên vào ô Tìm là ra; trợ lý thấy sau ít phút.')), cho: q('#c-chang li'), do: { the: THE, chang: '#c-chang' } },
  { ten: 'go', them: NV, lam: "var o=document.getElementById('c-tim-o');o.value='phieu can';o.scrollIntoView({block:'center'})", do: { tim: '.bd-cot.trai li[data-i="1"] .bd-pb', timO: '#c-tim-o', nut: '.m-chinh-f [type=submit]' } },
  { ten: 'tim', them: NV, lam: "var o=document.getElementById('c-tim-o');o.value='phieu can';o.form.requestSubmit()", cho: q('#c-tra [data-lam=dv-gui]'), do: { tra: '#c-tra', gui: '#c-tra [data-lam=dv-gui]' } },
  { ten: 'chua', them: { lo_drive: DRIVE_MOT }, cho: q('#cd-mot .hm-nut-chinh'), do: { mot: '#cd-mot', nut: '#cd-mot .hm-nut-chinh' } },
  { ten: 'sep', them: SEP, cho: '!' + q('#c-sd-o') + '.hidden', do: { the: THE, sd: '#c-sd-o', toi: '#c-sd-o label:nth-of-type(1)', kho: '#c-sd-o label:nth-of-type(2)', gui: '#c-sd-o label:nth-of-type(3)', chon: '[data-lam=chon-file]' } },
  { ten: 'sep-gui', them: SEP, cho: '!' + q('#c-sd-o') + '.hidden', lam: q('input[name=c-sd][value=gui]') + '.click()', do: { the: THE, sd: '#c-sd-o', ban: '#c-sd-ban' } },
];
// trước khi trang chạy: đã xem ba bước lần đầu và video; mọi /api/state được chèn thêm window.__them
const BOC = "try{localStorage.setItem('bv-hd','1');localStorage.setItem('bv-video-bo-file','xong')}catch(e){}window.__them={};(function(){var F=window.fetch;window.fetch=function(u){return F.apply(this,arguments).then(function(r){"
  + "if(String(u).indexOf('/api/state')<0||!r.ok)return r;return r.json().then(function(j){Object.assign(j.tram,window.__them);"
  + "return new Response(JSON.stringify(j),{status:200,headers:{'Content-Type':'application/json'}})})})}})()";
const DO = (do_) => `JSON.stringify(Object.fromEntries(Object.entries(${JSON.stringify(do_)}).map(function(e){var n=document.querySelector(e[1]);if(!n)throw new Error('không thấy '+e[1]);var r=n.getBoundingClientRect();return[e[0],[r.left,r.top,r.width,r.height]]})))`;

const tam = path.resolve(A.tam || 'C:\\Orca\\_tam\\b24-do', `chup-video-${Date.now()}`);
const ban = await dungBan(tam, false, false);
for (const f of fs.readdirSync(tam, { recursive: true })) if (f.endsWith('viec-kieu-cu.md')) { const p = path.join(tam, f); fs.writeFileSync(p, fs.readFileSync(p, 'utf8').replace(/^# .*/, '# Lập bảng kê hàng nhập tháng 11')); }
const b = await moTrinhDuyet({ rong: RONG, cao: CAO });
const cho = async (js, han = 8000) => { const het = Date.now() + han; while (!(await b.tinh('!!(' + js + ')', false))) { if (Date.now() > het) throw new Error('chờ quá lâu: ' + js); await ngu(60); } };
const khung = {};
try {
  await b.gui('Page.addScriptToEvaluateOnNewDocument', { source: BOC });
  await b.coManHinh({ rong: RONG, cao: CAO, ty: 2 });
  for (const c of CANH) {
    await b.den(ban.url);
    await cho("window.HM&&HM.api&&HM.api.trang()&&document.querySelector('#bd-sao .bd-nut')");
    await b.tinh(`document.getElementById('bv').classList.add('tinh');window.__them=${JSON.stringify(Object.assign({ ten: 'Mai', nguoi_dung: 'Mai', ho_so: TEP, bo_file: { san: true } }, c.them))};HM.api.hoiNgay().then(function(){return 1})`);
    await ngu(300);
    if (c.lam) await b.tinh(c.lam + ';1', false);
    if (c.cho) await cho(c.cho);
    await ngu(600);
    khung[c.ten] = Object.fromEntries(Object.entries(JSON.parse(await b.tinh(DO(c.do), false))).map(([k, r]) => [k, r.map((v) => Math.round(v * TY))]));
    const kq = await b.gui('Page.captureScreenshot', { format: 'webp', quality: 84 });
    const du = Buffer.from(kq.data, 'base64');
    fs.writeFileSync(path.join(ra, c.ten + '.webp'), du);
    console.log(c.ten + '.webp', Math.round(du.length / 1024) + ' KB');
  }
} finally {
  if (b.loiTrang.length) console.log('LOI TRANG:', JSON.stringify(b.loiTrang.slice(0, 20)));
  await b.dong(); await ban.dong();
  fs.rmSync(tam, { recursive: true, force: true });
}
fs.writeFileSync(path.join(ra, 'khung.json'), JSON.stringify(khung));
console.log('Đã ghi khung.json');
