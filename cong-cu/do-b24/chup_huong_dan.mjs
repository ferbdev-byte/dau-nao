// Chụp ảnh cho màn Hướng dẫn của Bàn Việc (B56): ảnh thật từ chính giao diện, cắt đúng khối, có vòng vàng quanh chỗ phải bấm.
//   node cong-cu/do-b24/chup_huong_dan.mjs [--ra <thư mục ảnh>] [--chi <tên,tên>]
// Mặc định ghi vào docs/huong-dan-ban-viec/anh/<tên>.webp (tên ảnh là tên các tệp .md ở đó gọi). Chụp xong chạy python van-phong/src/build.py
// để nhúng ảnh mới vào trang. Chạy lại mỗi khi giao diện Bàn Việc đổi chỗ các nút.
// Bàn Việc dựng trong tiến trình với thư mục tạm và hộp thư mẫu (như chup.mjs); trạng thái của từng cảnh (file trên Drive, kỹ năng, mất nối, chuẩn
// bị máy) chèn vào /api/state ngay trong trình duyệt, dữ liệu mẫu viết ở đây, không đụng dữ liệu thật. Bài Host: một trình duyệt một lúc.
import { moTrinhDuyet, dungBan, ngu } from './cdp.mjs';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { execFileSync } from 'node:child_process';

const A = {};
for (let i = 2; i < process.argv.length; i++) { const k = process.argv[i]; if (k.startsWith('--')) A[k.slice(2)] = process.argv[++i]; }
const GOC = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const ra = path.resolve(A.ra || path.join(GOC, 'docs', 'huong-dan-ban-viec', 'anh'));
const chi = A.chi ? String(A.chi).split(',') : null;
fs.mkdirSync(ra, { recursive: true });

// ---- dữ liệu mẫu ----
const TEP = { le: [{ ma: 'f1', ten: 'Hop dong Thep Tuan Phat 2026.docx', o: 'xong' }, { ma: 'f2', ten: 'Bao gia Thep Tuan Phat thang 11.xlsx', o: 'cho' },
  { ma: 'f3', ten: 'Phieu can 0457.pdf', o: 'lam' }] };
const KY_NANG = { dang: [{ ma: 'soan-bao-gia', ten: 'Soạn báo giá', mo_ta: 'Lập báo giá theo mẫu của công ty.', nguon: 'cong-ty', bat: true },
  { ma: 'doi-chieu', ten: 'Đối chiếu phiếu cân', mo_ta: 'So phiếu cân với bảng kê.', nguon: 'vai', bat: true },
  { ma: 'nhac-no', ten: 'Viết thư nhắc nợ', mo_ta: 'Thư nhắc nợ lịch sự, đủ số liệu.', nguon: 'toi', bat: true }],
kho: [{ ma: 'ra-hop-dong', ten: 'Rà hợp đồng', mo_ta: 'Đọc hợp đồng, đánh dấu điều khoản cần xem.', ly_do: 'bạn hay làm hợp đồng', da_cai: false }] };
const DRIVE_CHUA = { tt: 'chua', buoc: 2, dang_chay: false, thu_lai: true, nut: { lenh: 'mo-google-drive', nhan: 'Mở Google Drive để đăng nhập' }, nut_phu: null,
  dong: [{ ten: 'Cài Google Drive', tt: 'xong', cau: 'Google Drive đã cài.' },
    { ten: 'Đăng nhập', tt: 'cho', cau: 'Google Drive trên máy chưa đăng nhập. Hãy đăng nhập bằng tài khoản bls.… công ty đã cấp cho bạn.' }] };
const TL_CHUA = { buoc: 'chua-dang-nhap', cau: 'Trợ lý đã cài nhưng chưa đăng nhập.', nhac: '', loi: '', nut: ['dang-nhap'] };
// B66: bàn thường (không duyệt) và bàn người duyệt có file chờ duyệt, có file đã gửi cho nhân viên
const NV = { duyet: null, sep_day: null };
const SEP = { duyet: { ds: [{ tep: 'd1', sha: 's1', ten: 'HD_ThepTuanPhat_2026-12-01.docx', ban: 'Binh', n: 1, tu: 1796000000, xem: ['Hợp đồng mua bán phế liệu số 12'] },
  { tep: 'd2', sha: 's2', ten: 'BG_KhachB_2026-12-01.xlsx', ban: 'Chi', n: 1, tu: 1796000000, xem: ['Báo giá tháng 12'] }], so_lay: [] },
sep_day: { sep: true, ban: ['Binh', 'Chi', 'Dung'], nhan: [], kho: [], tra: {}, gui: [{ ma: 'sd-1', ten: 'HD_ThepTuanPhat_2026-12-01.docx', den: ['Binh', 'Chi'], luc: 1796000000,
  han: '2026-12-10', viec: 'Xem và ký nháy', tt: [{ ban: 'Binh', xem: true, lam: true }, { ban: 'Chi' }] }] } };
// B65, B66: giao việc. QL là bàn được giao việc (An) có hai việc đã giao; NHAN là bàn người làm (Binh) có một việc chờ nhận
// B73: người có máy đang mở, đang tắt, và một người chưa có Bàn Việc (khối Ai nhận được việc)
const NGUOI = [{ ten: 'An', co_ban: true }, { ten: 'Binh', co_ban: true, mo: true, vai_tro: 'kinh doanh', lam_duoc: ['Soạn hợp đồng'], phu_trach: { khach: ['Thép Tuấn Phát'] } },
  { ten: 'Chi', co_ban: true, mo: false, vai_tro: 'kế toán', lam_duoc: ['Soạn hợp đồng', 'Làm báo giá'] }, { ten: 'Dung', co_ban: false, vai_tro: 'kho' }];
const LOAI_VIEC = [{ ma: 'hop-dong', ten: 'Soạn hợp đồng', buoc: [], nguoi: ['Binh', 'Chi'] }, { ma: 'bao-gia', ten: 'Làm báo giá', buoc: [], nguoi: ['Chi'] }];
const VIEC = (ma, tt, them) => Object.assign({ ma, tt, tu: 'An', den: 'Binh', kieu: 'mot', luc: 1796000000, nhan: {}, tieu_de: 'Soạn hợp đồng Thép Tuấn Phát',
  noi_dung: 'Soạn hợp đồng Thép Tuấn Phát', khach: 'Thép Tuấn Phát', han: '2026-12-15', loai: 'Soạn hợp đồng' }, them);
const DS_GV = (ten, them) => ({ giao: { ds: Object.assign({ bat: true, ten, nguoi: NGUOI, loai_viec: LOAI_VIEC }, them) } });
const QL = DS_GV('An', { cao_nhat: true, da_giao: [VIEC('v1', 'nhan', { nhan: { Binh: 1796003600 }, thay: { Binh: 1796002000 } }),
  VIEC('v2', 'xem', { den: 'Chi', tieu_de: 'Làm báo giá tháng 12 cho Khách B', noi_dung: 'Làm báo giá tháng 12 cho Khách B', khach: 'Khách B', loai: 'Làm báo giá',
    nhan: { Chi: 1796003600 }, thay: { Chi: 1796002000 }, ket: { ten_tep: 'BG_KhachB_2026-12-01.xlsx' } })] });
const NHAN = DS_GV('Binh', { cua_toi: [VIEC('v1', 'cho', { tep: 'd1', xem: ['Hợp đồng mua bán phế liệu số 12'] })] });
const VIEC_GO = 'Soạn hợp đồng Thép Tuấn Phát, anh Tuấn 0909 123 456, hạn 15/12';
// máy giả cho lệnh đọc việc (giao_doc): trả thẻ xác nhận mẫu để chụp, không gọi máy chủ nào (chỉ trong lượt chụp)
const DOC_GV = { doc: { tieu_de: 'Soạn hợp đồng Thép Tuấn Phát', khach: 'Thép Tuấn Phát', khach_cu: true, sdt: '0909 123 456', loai: 'hop-dong', han: '2026-12-15', ghi_chu: 'anh Tuấn', ro: true },
  de_xuat: { chon: 'Binh', ung_vien: [{ ten: 'Binh', ly_do: 'Đang giữ khách Thép Tuấn Phát · đang có 1 việc' }, { ten: 'Chi', ly_do: 'Làm được loại việc này · đang có 2 việc' }], khac: [] }, trung: [] };
const GIA_GV = `var F=window.fetch;window.fetch=function(u,o){return String(u).indexOf('/api/giao-viec')>=0&&String((o||{}).body).indexOf('giao_doc')>=0`
  + `?Promise.resolve(new Response(${JSON.stringify(JSON.stringify(DOC_GV))},{status:200,headers:{'Content-Type':'application/json'}})):F.apply(this,arguments)}`;
const q = (s) => `document.querySelector(${JSON.stringify(s)})`;
// B70: màn Quản lý dùng đúng bộ mẫu đầy của bản xem thử (xem_quan_ly.py), cùng file chờ duyệt mẫu của người duyệt
const QLM = { giao: JSON.parse(execFileSync('python', ['-c', "import json,time,xem_quan_ly as x;q=x.mau_day(time.time());"
  + "print(json.dumps({'ds':x.ds_cua(q,'Nhân viên A'),'ql':q,'cho_gui':[],'tra':[]}))"], { cwd: path.dirname(fileURLToPath(import.meta.url)) }).toString()), duyet: SEP.duyet };
const QLC = q('#ql-so .m-ql-so');
// B73: màn Tin nhắn. Cổng tin-nhan của bàn chụp được thay bằng câu trả lời mẫu (tin_mau.py) ngay trong trình duyệt rồi mới mở màn; khung thấp lại cho ảnh gọn
const TNM = execFileSync('python', ['-c', "import json,tin_mau as t;print(json.dumps({'ok':True,'ds':t.mau().kenh('tin_ds',{}),'cho':[],'hong':[],'kenh':'lan'}))"],
  { cwd: path.dirname(fileURLToPath(import.meta.url)) }).toString().trim();
const TNT = { tin: { chua: 2, moi: { so: 9, tu: 'Bình', hoi: 'n:Bình' } } };
const TN_MO = (ma, cao) => `var F=window.fetch;window.fetch=function(u){return String(u).indexOf('/api/tin-nhan')>=0?Promise.resolve(new Response(${JSON.stringify(TNM)},{status:200,headers:{'Content-Type':'application/json'}})):F.apply(this,arguments)};`
  + (cao ? `document.head.insertAdjacentHTML('beforeend','<style>.m-tn{height:${cao}px!important}</style>');` : '') + `location.hash='#/man/tin-nhan${ma ? '/' + encodeURIComponent(ma) : ''}'`;
const tha = (ten) => `var d=new DataTransfer();d.items.add(new File(['x'],${JSON.stringify(ten)}));document.getElementById('bd').dispatchEvent(new DragEvent('drop',{bubbles:true,cancelable:true,dataTransfer:d}))`;
const keo = (kieu) => `var d=new DataTransfer();d.items.add(new File(['x'],'a.pdf'));document.dispatchEvent(new DragEvent('${kieu}',{bubbles:true,cancelable:true,dataTransfer:d}))`;
// máy giả cho cổng /api/up-drive: trả "đã lên Drive" để chụp dòng ✓ (chỉ trong lượt chụp; trang thật không có chế độ giả lập)
const UP = "window.XMLHttpRequest=function(){var x=this,h={};x.upload={};x.open=function(){};x.setRequestHeader=function(k,v){h[k]=v};"
  + "x.send=function(){setTimeout(function(){x.status=200;x.responseText=JSON.stringify({ok:true,ten:decodeURIComponent(h['X-Ten']),ma:'m1',tt:'xong'});x.onload()},30)}}";

// khung là chính thẻ (.bd-pb), không phải dòng <li> chứa nó: thẻ rộng hơn dòng một khoảng đệm, lấy dòng thì mất mép phải
// ---- các cảnh: them (trạng thái chèn), den (màn mở), lam (mã chạy trước khi chụp), cho (đợi tới khi đúng), khung (các khối cần thấy), dich (chỗ phải bấm), ty (thu nhỏ ảnh toàn cảnh), rong (bề rộng cửa sổ: màn phủ chụp ở cửa sổ hẹp cho chữ trong ảnh đủ lớn) ----
const CB = { lo_drive: DRIVE_CHUA, claude: TL_CHUA }, KN = { ky_nang: KY_NANG }, BANG = q('#bv-them') + '.click()';
const CANH = [
  { ten: 'tren-hd', khung: ['.hm-phai'], dich: q('#bv-hd') },
  { ten: 'bo-file-chon', khung: ['.bd-cot.trai li[data-i="0"] .bd-pb'], dich: q('[data-lam=chon-file]') },
  { ten: 'bo-file-mo-drive', khung: ['.bd-cot.trai li[data-i="0"] .bd-pb'], dich: q('[data-lam=mo-drive]') },
  { ten: 'bo-file-xong', lam: UP + ';' + tha('Phieu can 0457.pdf'), cho: q('#c-up .bv-tot'), khung: ['.bd-cot.trai li[data-i="0"] .bd-pb'], dich: q('#c-up') },
  { ten: 'bo-file-keo', lam: keo('dragover'), khung: ['#bv'], ty: 0.5 },
  { ten: 'tim-go', lam: "document.getElementById('c-tim-o').value='tuan phat'", khung: ['.bd-cot.trai li[data-i="1"] .bd-pb'], dich: q('.m-chinh-f [type=submit]') },
  { ten: 'tim-ket-qua', lam: "var o=document.getElementById('c-tim-o');o.value='tuan phat';o.form.requestSubmit()", cho: q('#c-tra [data-lam=mo-tep]'), khung: ['#c-tra'], dich: q('#c-tra [data-lam=mo-tep]') },
  { ten: 'hoi-o', lam: "var o=document.getElementById('bv-hoi-o');o.focus();o.click()", cho: q('#bv-goi button'), khung: ['#bv-hoi', '#bv-goi'], dich: q('#bv-goi button') },
  { ten: 'hoi-tra-loi', lam: "HM.hoiTroLy('Hôm nay tôi nên làm gì trước?','truoc')", cho: q('#c-tra [data-lam=chua-dung]'), khung: ['#c-tra'], dich: q('#c-tra [data-lam=chua-dung]') },
  { ten: 'viec-the', khung: ['.bd-cot.phai li[data-i="2"] .bd-pb'], dich: q('.bd-cot.phai a[href="#/man/viec"]') },      // B73: chỉ thẻ Việc của tôi; cột phải nay còn thẻ Quản lý, Chờ duyệt chen giữa
  { ten: 'viec-can', khung: ['.m-chinh-can .bd-pb-dau', '#c-can li:last-child'], dich: q('.m-chinh-can .dna-nut') },
  // B73: màn Việc của tôi mới: khối Cần bạn làm, ba tab có số đếm, ngăn bên phải
  { ten: 'viec-man', rong: 1000, them: NHAN, den: 'viec', cho: q('#v-can-ds [data-gv=nhan]'), khung: ['#v-than'] },
  { ten: 'viec-ket-qua', rong: 1000, den: 'viec', cho: '!' + q('#v-ngan') + '.hidden', lam: q('#v-can-ds [data-lam=v-mo]') + '.click()', khung: ['#v-ngan'], dich: q('#v-ngan [data-lam=chua-dung]') },
  { ten: 'them-ky-nang', lam: BANG, khung: ['#bv-them', '#bv-them-bang'], dich: q('#bv-them-bang a[href="#/man/ky-nang"]') },
  { ten: 'them-chu-to', lam: BANG, khung: ['#bv-them', '#bv-them-bang'], dich: q('#bv-them-bang [data-lam=chu-to]') },
  { ten: 'ky-nang-man', rong: 820, them: KN, den: 'ky-nang', cho: "document.querySelectorAll('#kn-noi .bd-pb').length===3", khung: ['#kn-noi'] },
  { ten: 'ky-nang-them', rong: 820, them: KN, den: 'ky-nang', cho: "!document.getElementById('kn-them').hidden", khung: ['#kn-them'], dich: q('#kn-them [data-lam=chon]') },
  { ten: 'ky-nang-lay', rong: 820, them: KN, den: 'ky-nang', cho: q('#kn-t-kho'), lam: "document.getElementById('kn-t-kho').click()", khung: ['#kn-noi'], dich: q('#kn-noi [data-ma=ra-hop-dong]') },
  { ten: 'mat-mang-chip', them: { noi: { tt: 'mat' }, tuoi: 600 }, khung: ['.hm-phai'], dich: q('#bv-noi') },
  { ten: 'chuan-bi', them: CB, cho: q('#cd-the1 .hm-nut-chinh'), khung: ['#hm-chinh .m-cai'], ty: 0.5 },
  { ten: 'chuan-bi-drive', them: CB, cho: q('#cd-the0 .hm-nut-chinh'), khung: ['#cd-the0 .bd-pb'], dich: q('#cd-the0 .hm-nut-chinh') },
  { ten: 'chuan-bi-tro-ly', them: CB, cho: q('#cd-the1 .hm-nut-chinh'), khung: ['#cd-the1 .bd-pb'], dich: q('#cd-the1 .hm-nut-chinh') },
  // B66: gửi duyệt (bàn thường) và các mục chỉ bàn người duyệt thấy
  { ten: 'gui-duyet-nut', them: NV, lam: "var o=document.getElementById('c-tim-o');o.value='phieu can';o.form.requestSubmit()", cho: q('#c-tra [data-lam=dv-gui]'), khung: ['#c-tra'], dich: q('#c-tra [data-lam=dv-gui]') },
  { ten: 'gui-duyet-luon', them: NV, cho: '!' + q('#c-luon-o') + '.hidden', khung: ['.bd-cot.trai li[data-i="0"] .bd-pb'], dich: q('#c-luon-o') },
  { ten: 'duyet-the', them: SEP, cho: '!' + q('#c-dv') + '.hidden', khung: ['#c-dv .bd-pb'], dich: q('#c-dv a.hm-nut-chinh') },
  { ten: 'duyet-man', rong: 820, them: SEP, den: 'duyet', cho: q('#d-ds [data-lam=duyet]'), khung: ['#d-ds li'], dich: q('#d-ds [data-lam=duyet]') },
  { ten: 'sep-sau-khi-bo', them: SEP, cho: '!' + q('#c-sd-o') + '.hidden', lam: q('input[name=c-sd][value=gui]') + '.click()', khung: ['.bd-cot.trai li[data-i="0"] .bd-pb'], dich: q('#c-sd-o') },
  { ten: 'sep-da-gui', rong: 820, them: SEP, den: 'duyet', cho: '!' + q('#d-sd-o') + '.hidden', khung: ['#d-sd-o'], dich: q('#d-sd [data-lam=sd-thu]') },
  // B65, B66: người giao gõ việc, xem thẻ xác nhận, xem việc đã giao; người làm nhận việc
  { ten: 'giao-viec-ai', rong: 820, them: QL, den: 'giao', cho: q('#g-ng [data-ng]'), khung: ['#g-ai'], dich: q('#g-ng [data-ng="Binh"]') },
  { ten: 'giao-viec-go', rong: 820, them: QL, den: 'giao', lam: q('#g-chu') + '.value=' + JSON.stringify(VIEC_GO), khung: ['#g-moi'], dich: q('#hm-man [data-lam=g-doc]') },
  { ten: 'giao-viec-xac-nhan', rong: 820, them: QL, den: 'giao', lam: GIA_GV + ';' + q('#g-chu') + '.value=' + JSON.stringify(VIEC_GO) + ';' + q('#hm-man [data-lam=g-doc]') + '.click()',
    cho: q('#g-the [data-lam=g-giao]'), khung: ['#g-the fieldset', '#g-the > .bv-hang'], dich: q('#g-the [data-lam=g-giao]') },
  { ten: 'giao-viec-da-giao', rong: 820, them: QL, den: 'giao', cho: q('#g-ds [data-gv=duyet]'), khung: ['#g-ds section'], dich: q('#g-ds [data-gv=duyet]') },
  { ten: 'nhan-viec', rong: 1000, them: NHAN, den: 'viec', cho: q('#v-can-ds [data-gv=nhan]'), khung: ['#v-can'], dich: q('#v-can-ds [data-gv=nhan]') },
  { ten: 'nhan-viec-ngan', rong: 1000, them: NHAN, den: 'viec', cho: '!' + q('#v-ngan') + '.hidden', lam: q('#v-can-ds [data-lam=v-mo]') + '.click()', khung: ['#v-ngan'], dich: q('#v-ngan [data-gv=nhan]') },
  { ten: 'nhan-viec-menu', rong: 1000, them: NHAN, den: 'viec', cho: '!' + q('#v-menu') + '.hidden', lam: q('#v-can-ds [data-lam=v-menu]') + '.click()', khung: ['#v-can-ds .m-v-the', '#v-menu'], dich: q('#v-menu [data-gv=tra]') },
  // B70: màn Quản lý (người quản lý)
  { ten: 'ql-the', them: QLM, cho: '!' + q('#c-ql') + ".hidden&&/quyết/.test(" + q('#c-ql-phu') + '.textContent)', khung: ['#c-ql .bd-pb'], dich: q('#c-ql a.hm-nut-chinh') },
  { ten: 'ql-so', them: QLM, den: 'quan-ly', cho: QLC, khung: ['#ql-so'], dich: q('.m-ql-so[data-k=tre]') },
  { ten: 'ql-ban-do', them: QLM, den: 'quan-ly', cho: QLC, khung: ['.m-ql-sao'] },
  { ten: 'ql-can', them: QLM, den: 'quan-ly', cho: QLC, khung: ['#ql-can .m-ql-hd:nth-child(2)', '#ql-can-t', '#ql-can .m-ql-hd:nth-child(3)'], dich: q('#ql-can a.hm-nut-chinh') },
  { ten: 'ql-nguoi', them: QLM, den: 'quan-ly', cho: QLC, khung: ['.m-ql-ngs', '.m-ql-chua'], dich: q('.m-ql-ngs > li:nth-child(3) .m-ql-dr') },
  { ten: 'ql-ngan-nguoi', them: QLM, den: 'quan-ly', cho: QLC, lam: q('.m-ql-ng[data-ng="Dung"]') + '.click()', khung: ['#ql-ngan'], dich: q('#ql-ngan [data-lam=ql-xem-viec]') },
  { ten: 'ql-ngan-chua', them: QLM, den: 'quan-ly', cho: QLC, lam: q('.m-ql-ngc[data-ng="Giang"]') + '.click()', khung: ['#ql-ngan .m-ql-ngan-ng', '#ql-ngan .m-ql-rong'] },
  { ten: 'ql-bang', them: QLM, den: 'quan-ly', cho: QLC, khung: ['#ql-bang'], ty: 0.6 },
  { ten: 'ql-ngan-viec', them: QLM, den: 'quan-ly', cho: QLC, lam: q('.m-ql-v[data-ma="v01"]') + '.click()', khung: ['#ql-ngan .m-ql-ngan-dau', '#ql-ngan .m-ql-ngan-nut'], dich: q('#ql-ngan [data-ql=nhac]') },
  { ten: 'ql-loc', them: QLM, den: 'quan-ly', cho: QLC, khung: ['.m-ql-loc'], dich: q('[data-lam=ql-chip][data-k=tre]') },
  { ten: 'ql-cuoi', them: QLM, den: 'quan-ly', cho: QLC + '&&!' + q('#ql-cuoi') + '.hidden', khung: ['#ql-cuoi .m-ql-khoi-dau', '#ql-cuoi .m-ql-tom'] },      // B73: chỉ đầu thẻ và bốn ô số; cả thẻ cao hơn khung nhìn nên bị cắt
  // B73: nhắn tin giữa các Bàn Việc
  { ten: 'tn-them', them: TNT, lam: BANG, khung: ['#bv-them', '#bv-them-bang'], dich: q('#bv-them-bang a[href="#/man/tin-nhan"]') },
  { ten: 'tn-ds', rong: 1000, them: TNT, lam: TN_MO(''), cho: q('#tn-ds .m-tn-dong'), khung: ['#tn-ds'] },
  { ten: 'tn-hoi', rong: 1000, them: TNT, lam: TN_MO('n:Chi', 480), cho: q('#tn-tin .m-tn-tt'), khung: ['#tn-hoi'], dich: q('#tn-gui') },
  { ten: 'tn-chua', rong: 1000, them: TNT, lam: TN_MO('n:Giang', 320), cho: q('#tn-khong'), khung: ['#tn-hoi'] },
];

// trước khi trang chạy: đã xem ba bước lần đầu; mọi /api/state được chèn thêm window.__them
const BOC = "try{localStorage.setItem('bv-hd','1')}catch(e){}window.__them={};(function(){var F=window.fetch;window.fetch=function(u){return F.apply(this,arguments).then(function(r){"
  + "if(String(u).indexOf('/api/state')<0||!r.ok)return r;return r.json().then(function(j){Object.assign(j.tram,window.__them);"
  + "return new Response(JSON.stringify(j),{status:200,headers:{'Content-Type':'application/json'}})})})}})()";
// khung cần chụp (gộp các khối) và vòng vàng quanh chỗ bấm
const DO = (khung, dich) => `(function(){var d=${dich || 'null'};document.querySelector(${JSON.stringify(khung[0])}).scrollIntoView({block:'center',behavior:'instant'});if(d)d.scrollIntoView({block:'nearest',behavior:'instant'});
  var r=${JSON.stringify(khung)}.map(function(s){return document.querySelector(s).getBoundingClientRect()}),x=Math.min.apply(0,r.map(function(a){return a.left})),
  y=Math.min.apply(0,r.map(function(a){return a.top})),X=Math.max.apply(0,r.map(function(a){return a.right})),Y=Math.max.apply(0,r.map(function(a){return a.bottom}));
  if(d){var c=d.getBoundingClientRect(),v=document.createElement('div');
    v.style.cssText='position:fixed;z-index:99999;pointer-events:none;box-sizing:border-box;border:3px solid #ffb020;border-radius:14px;box-shadow:0 0 0 4px rgba(255,176,32,.28),0 0 22px 2px rgba(255,176,32,.55);left:'+(c.left-7)+'px;top:'+(c.top-7)+'px;width:'+(c.width+14)+'px;height:'+(c.height+14)+'px';
    document.body.appendChild(v)}
  var sx=scrollX,sy=scrollY;return JSON.stringify([x+sx,y+sy,X+sx,Y+sy,innerWidth+sx,innerHeight+sy])})()`;      // khung cắt của ảnh tính theo trang, không theo cửa sổ: trang đã cuộn thì cộng phần cuộn

const tam = path.resolve(A.tam || 'C:\\Orca\\_tam\\b24-do', `chup-hd-${Date.now()}`);
const ban = await dungBan(tam, false, false);
// hộp thư mẫu có một việc kiểu cũ đặt tên theo hệ thống: ảnh cho người dùng thì mang tên một việc thường ngày
for (const f of fs.readdirSync(tam, { recursive: true })) if (f.endsWith('viec-kieu-cu.md')) { const p = path.join(tam, f); fs.writeFileSync(p, fs.readFileSync(p, 'utf8').replace(/^# .*/, '# Lập bảng kê hàng nhập tháng 11')); }
const b = await moTrinhDuyet({ rong: 1366, cao: 768 });
const cho = async (js, han = 8000) => { const het = Date.now() + han; while (!(await b.tinh('!!(' + js + ')', false))) { if (Date.now() > het) throw new Error('chờ quá lâu: ' + js); await ngu(60); } };
let tong = 0;
try {
  await b.gui('Page.addScriptToEvaluateOnNewDocument', { source: BOC });
  for (const c of CANH) {
    if (chi && !chi.includes(c.ten)) continue;
    await b.coManHinh({ rong: c.rong || 1366, cao: 768 });
    await b.den(ban.url);                                     // mỗi cảnh một lần tải: cảnh trước không để lại gì
    await cho("window.HM&&HM.api&&HM.api.trang()&&document.querySelector('#bd-sao .bd-nut')");
    await b.tinh(`document.getElementById('bv').classList.add('tinh');window.__them=${JSON.stringify(Object.assign({ ho_so: TEP, bo_file: { san: true } }, c.them || {}))};HM.api.hoiNgay().then(function(){return 1})`);
    if (c.den) await b.tinh(`location.hash='#/man/${c.den}'`, false);
    await ngu(300);
    if (c.lam) await b.tinh(c.lam + ';1', false);
    if (c.cho) await cho(c.cho);
    await ngu(500);
    const [x, y, X, Y, W, H] = JSON.parse(await b.tinh(DO(c.khung, c.dich), false));
    const le = c.ty ? 0 : 12, x0 = Math.max(0, x - le), y0 = Math.max(0, y - le);
    const kq = await b.gui('Page.captureScreenshot', { format: 'webp', quality: 80,
      clip: { x: x0, y: y0, width: Math.min(W, X + le) - x0, height: Math.min(H, Y + le) - y0, scale: c.ty || 1 } });
    const du = Buffer.from(kq.data, 'base64');
    fs.writeFileSync(path.join(ra, c.ten + '.webp'), du);
    tong += du.length;
    console.log(c.ten + '.webp', Math.round(du.length / 1024) + ' KB');
  }
} finally {
  if (b.loiTrang.length) console.log('LOI TRANG:', JSON.stringify(b.loiTrang.slice(0, 20)));
  await b.dong(); await ban.dong();
  fs.rmSync(tam, { recursive: true, force: true });
}
console.log('Tổng ' + Math.round(tong / 1024) + ' KB. Chạy tiếp: python van-phong/src/build.py');
