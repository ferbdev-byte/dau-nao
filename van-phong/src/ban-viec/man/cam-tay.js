/* ================= man/cam-tay.js: chuyến đi cầm tay lần đầu, mỗi máy một lần (B64) =================
   Thay hộp hướng dẫn ba bước cũ (bấm qua được mà không làm gì). Tám bước, người dùng phải tự tay làm xong bước này mới sang bước sau; không có nút cho qua,
   chỉ có "Tạm dừng, làm sau" (lần mở sau đi tiếp đúng bước đang dở). Bước nào máy đã đạt sẵn (đã đăng nhập từ trước) thì tự đánh dấu, lướt qua có báo.
     1 Google Drive · 2 đăng nhập trợ lý · 3 bỏ 1 file thật (ba bước này là màn Chuẩn bị máy, man/cai-dat.js)
     4 tìm đúng file vừa bỏ · 5 hỏi trợ lý một câu và nhận trả lời · 6 mở Việc của tôi
     7 bàn có quyền duyệt: mở màn Duyệt; bàn thường: bấm Gửi sếp duyệt · 8 mở Hướng dẫn "?" rồi nút Thêm. Kết: "Bạn đã sẵn sàng".
   Nhớ theo máy, không nhớ trong trình duyệt: Bàn Việc trên máy kể tram.cam_tay = {buoc: số bước đã xong, xong: lúc xong} (một tệp trên chính máy đó);
   mỗi bước xong trang gửi cổng cam-tay. Máy không kể khoá này (bản cũ) thì không có chuyến đi. Xem lại: nút Thêm → "Xem lại hướng dẫn"
   (đi lại từ đầu trong trang, không ghi về máy).
   Hình: phần còn lại của trang mờ đi, chỗ cần bấm được rọi sáng (.ct-roi, không chặn bấm chuột), một mũi tên, một câu ngắn ở thanh "Bước n/8"
   luôn thấy; xong bước thì dấu ✓ và một loạt hạt. Kẹt một bước quá 5 phút thì có nút Gọi người điều hành (can-giup.json, B63).
   Trang không tự làm thay: mỗi bước xét bằng việc thật đã xảy ra (trạng thái máy kể, thẻ trả lời đang bày, màn đang mở). */
const SO=8,KET=300000;
const CT={n:-1,lai:false,dung:false,tat:false,tu:0,da:{},cho:0,san:false,moi:false,guiLuc:0,dang:false,el:null,traCu:null,dvCu:0,dichCu:null};
const ban=()=>HM.api.ban()||{},tra=()=>HM.bv.traHien?HM.bv.traHien():null,mo=ten=>HM.dh.hien()===ten,sep=t=>!!t.duyet;
const cai=t=>HM.bv.cai.buocXong(t);
/* file người dùng vừa bỏ gần nhất mà Bàn Việc trên máy còn kể (up_drive) */
const vuaBo=t=>{const ds=(t.up_drive||[]).filter(x=>x&&x.ten&&['drive','nhan','tim'].indexOf(x.chang)>=0);return ds.length?String(ds[ds.length-1].ten):''};
/* file bước 4 đòi tìm ra: file vừa bỏ nếu công ty đã kể nó trong danh sách tìm được; không thì file mới nhất công ty đang kể (bỏ bằng tệp thử, hay danh sách chưa kịp có file vừa bỏ);
   công ty chưa kể file nào thì tìm một lần là đủ, không để người dùng kẹt */
const canTim=t=>{const k=HM.bv.kd,ds=HM.bv.tep(t),f=vuaBo(t),co=f&&ds.find(x=>k(x.ten)===k(f));return co?co.ten:ds.length?ds.slice().sort((a,b)=>b.tu-a.tu)[0].ten:''};
const coNutGui=()=>!!document.querySelector('#c-chang [data-lam="dv-gui"],#c-tra [data-lam="dv-gui"]');
/* mỗi bước: ten, cau(t) một câu ngắn, dich (các bộ chọn, cái đầu tiên đang thấy là chỗ rọi sáng), xong(t), san: được tự đánh dấu khi đã đạt sẵn,
   man: màn phủ mà bước này mở (đang ở màn phủ khác thì chỉ nút Về trang chính) */
const B=[
  {ten:'Google Drive',san:true,cau:()=>'Bấm nút có viền cam ở thẻ Bước 1. Đăng nhập Google Drive bằng email công ty cấp.',dich:['#cd-the0 .hm-nut-chinh','#cd-the0'],xong:t=>cai(t)[0]},
  {ten:'Đăng nhập trợ lý',san:true,cau:()=>'Bấm nút có viền cam ở thẻ Bước 2. Trang mới mở ra thì bấm nút Authorize (nghĩa là Cho phép).',dich:['#cd-the1 .hm-nut-chinh','#cd-the1'],xong:t=>cai(t)[1]},
  {ten:'Bỏ 1 file thật',san:true,cau:t=>(t.thu_bo||{}).chang==='drive'?'File đã lên Drive. Chờ vài phút tới khi dòng “Công ty đã nhận” sáng xanh.':'Bấm nút Chọn file ở thẻ Bước 3, rồi chọn một file của bạn.',
    dich:['#cd-the2 [data-lam="chon-thu"]','#cd-the2'],xong:t=>cai(t)[2]},
  {ten:'Tìm file vừa bỏ',cau:t=>{const f=canTim(t);return f?'Gõ vài chữ trong tên file vừa bỏ (“'+HM.ngan(f,40)+'”) vào ô có viền cam, rồi bấm nút Tìm.':'Gõ tên khách hay tên giấy tờ vào ô có viền cam, rồi bấm nút Tìm.'},dich:['#hm-chinh form[data-f="tim"] .m-chinh-fh'],
    xong:t=>{const r=tra(),f=canTim(t);return!!r&&r!==CT.traCu&&r.kieu==='tim'&&(!f||r.tai.some(x=>HM.bv.kd(x.ten)===HM.bv.kd(f)))}},
  {ten:'Hỏi trợ lý',cau:()=>HM.$('bv-goi').hidden?'Bấm vào ô Hỏi trợ lý ở trên cùng màn hình.':'Bấm một câu gợi ý trong bảng vừa hiện ra, rồi chờ trợ lý trả lời.',dich:['#bv-goi:not([hidden])','#bv-hoi'],
    xong:()=>{const r=tra();return!!r&&r!==CT.traCu&&r.kieu==='hoi'&&!!r.tl}},
  {ten:'Việc của tôi',man:'viec',cau:()=>'Bấm nút Xem việc của tôi có viền cam. Việc công ty giao cho bạn nằm ở đó.',dich:['#hm-chinh a[href="#/man/viec"]'],xong:()=>mo('viec')},
  {ten:t=>sep(t)?'Màn Duyệt':'Gửi sếp duyệt',man:'duyet',san:t=>!sep(t),
    cau:t=>sep(t)?'Bấm nút Mở màn Duyệt có viền cam. File mọi người gửi lên chờ bạn duyệt ở đó.':coNutGui()?'Bấm nút Gửi sếp duyệt ở dòng file vừa bỏ. Hộp hỏi hiện ra thì bấm Gửi duyệt.':'Tìm lại file vừa bỏ ở ô có viền cam. Dòng file hiện ra sẽ có nút Gửi sếp duyệt.',
    dich:t=>sep(t)?['#hm-chinh a[href="#/man/duyet"]']:['#c-chang [data-lam="dv-gui"]','#c-tra [data-lam="dv-gui"]','#hm-chinh form[data-f="tim"] .m-chinh-fh'],
    xong:t=>sep(t)?mo('duyet'):Object.keys(HM.bv.dvCho).length>CT.dvCu||HM.bv.tep(t).some(f=>f.o==='cho')},
  {ten:'Hướng dẫn và nút Thêm',man:'huong-dan',cau:()=>CT.da.hd?'Bấm nút Thêm ở góc trên bên phải. Các mục còn lại nằm ở đó.':'Bấm nút Hướng dẫn có dấu ? ở thanh trên cùng. Quên cách làm thì vào đây xem lại.',
    dich:()=>CT.da.hd?['#bv-them']:['#bv-hd'],xong:()=>{if(mo('huong-dan'))CT.da.hd=true;return!!CT.da.hd&&!HM.$('bv-them-bang').hidden}}
];
const goi=(f,t)=>typeof f==='function'?f(t):f;
/* vào một bước: mốc giờ để tính kẹt, và những gì đã có sẵn từ trước (thẻ trả lời cũ, file đã gửi duyệt) không được tính là vừa làm */
function vao(){CT.tu=Date.now();CT.da={};CT.moi=true;CT.cho=0;CT.traCu=tra();CT.dvCu=Object.keys(HM.bv.dvCho||{}).length}
function an(){if(CT.el)CT.el.hidden=true}
/* kể về máy bước đã xong (chỉ tiến); máy chưa nhận thì vòng sau gửi lại */
function gui(){const m=ban().cam_tay;if(CT.lai||CT.dang||!m||CT.n<=m.buoc)return;CT.dang=true;CT.guiLuc=Date.now();HM.api.lam('cam-tay',{buoc:Math.min(CT.n,SO)}).then(()=>{CT.dang=false})}
const HAT=()=>Array.from({length:12},(_,i)=>'<i style="--g:'+i*30+'deg"></i>').join('');
function no(){const e=HM.$('ct-no');if(!e)return;e.innerHTML=HAT();e.classList.remove('chay');void e.offsetWidth;e.classList.add('chay')}
function dung(){if(CT.el)return CT.el;const d=document.createElement('div');d.className='ct';d.id='ct';
  d.innerHTML='<div class="ct-roi" id="ct-roi" aria-hidden="true" hidden></div><i class="ct-mui" id="ct-mui" aria-hidden="true" hidden></i>'
    +'<section class="ct-thanh duoi" id="ct-thanh" aria-label="Hướng dẫn từng bước"><div class="ct-dau"><b id="ct-so"></b><ol class="ct-cham" id="ct-cham" aria-hidden="true"></ol><span id="ct-ten"></span></div>'
    +'<p class="ct-cau" id="ct-cau" role="status" aria-live="polite"></p><div class="ct-nut"><button type="button" class="dna-nut" data-lam="ct-dung" id="ct-dung"></button>'
    +'<button type="button" class="dna-nut hm-nut-chinh" data-lam="ct-goi" id="ct-goi" hidden>Gọi người điều hành</button></div><span class="ct-no" id="ct-no" aria-hidden="true"></span></section>';
  HM.$('bv').appendChild(d);
  HM.bam(d,{
    'ct-dung':()=>{const lai=CT.lai;if(lai){CT.lai=false;CT.tat=true}else CT.dung=true;an();
      HM.bao(lai?'Đã thoát hướng dẫn.':'Đã tạm dừng ở bước '+(CT.n+1)+'/'+SO+'. Lần sau mở Bàn Việc, hướng dẫn đi tiếp từ bước này. Muốn đi tiếp ngay: bấm nút Thêm, chọn Xem lại hướng dẫn.','',9000)},
    'ct-goi':b=>HM.lam(b,'lo-drive',{lenh:'goi-dieu-hanh'},'Đã gửi cho người điều hành. Họ sẽ xem và giúp bạn.')});
  CT.el=d;return d}
/* chỗ cần bấm của bước: phần tử đầu tiên đang thấy; đang có màn phủ khác che trang chính thì là nút Về trang chính; có hộp hỏi đang mở thì thôi rọi */
function timDich(b,t){if(document.querySelector('dialog[open]'))return null;
  const coMan=!HM.$('hm-man').hidden;let e=null;
  for(const q of goi(b.dich,t)){const x=document.querySelector(q);if(x&&x.getClientRects().length){e=x;break}}
  if(coMan&&(!e||HM.$('hm-chinh').contains(e))&&!mo(b.man)){const v=document.querySelector('#hm-man [data-hm-ve]');return v?{e:v,ve:true}:null}
  return e?{e}:null}
/* đặt vùng rọi sáng, mũi tên và thanh: toạ độ chia cho mức phóng "Chữ to hơn" của #bv; thanh nằm dưới, chỉ lên trên khi đích nằm đúng chỗ thanh */
function dat(dich){const bv=HM.$('bv'),z=bv.classList.contains('chu-to')?1.15:1,roi=HM.$('ct-roi'),mui=HM.$('ct-mui'),th=HM.$('ct-thanh'),px=(e,o)=>Object.keys(o).forEach(k=>{e.style[k]=(o[k]/z).toFixed(1)+'px'});
  if(!dich){roi.hidden=mui.hidden=true;th.classList.add('duoi');th.classList.remove('tren');CT.dichCu=null;return}
  let r=dich.e.getBoundingClientRect();const W=innerWidth,H=innerHeight,p=6;
  if(CT.dichCu!==dich.e){CT.dichCu=dich.e;if(r.top<0||r.bottom>H){dich.e.scrollIntoView({block:'center'});r=dich.e.getBoundingClientRect()}}
  roi.hidden=mui.hidden=false;px(roi,{left:r.left-p,top:r.top-p,width:r.width+2*p,height:r.height+2*p});
  const dau=(parseFloat(bv.style.getPropertyValue('--bv-dau'))||64)*z,hT=th.offsetHeight*z,bw=th.offsetWidth*z,bl=(W-bw)/2,ngang=r.right>bl&&r.left<bl+bw;
  const len=ngang&&r.bottom>H-88*z-hT-8&&r.top>dau+10*z+hT+8;th.classList.toggle('tren',len);th.classList.toggle('duoi',!len);
  const duoiDich=r.top<dau+44;mui.classList.toggle('len',duoiDich);px(mui,{left:r.left+r.width/2-12,top:duoiDich?r.bottom+p+6:r.top-p-22})}
function ve(t,goc){const el=dung(),b=B[CT.n],vua=!!CT.cho,ten=goi(b.ten,t);let cau,dich=null;
  if(vua)cau=CT.san?'✓ Bước '+(CT.n+1)+' · '+ten+': máy này đã làm xong từ trước, bạn không phải làm lại.':'✓ Xong bước '+(CT.n+1)+' · '+ten+'.';
  else if(goc==='cai-dat'&&CT.n>=3&&!HM.bv.cai.xong(t))cau='Máy này cần chuẩn bị lại. Làm xong các thẻ trên màn hình, hướng dẫn sẽ đi tiếp.';
  else{cau=b.cau(t);dich=timDich(b,t);if(dich&&dich.ve)cau='Bấm nút Về trang chính có viền cam để làm bước này.'}
  el.hidden=false;HM.$('ct-so').textContent='Bước '+(CT.n+1)+'/'+SO;HM.$('ct-ten').textContent=ten;
  HM.dat(HM.$('ct-cham'),B.map((x,i)=>'<li class="'+(i<CT.n||i===CT.n&&vua?'xong':i===CT.n?'nay':'')+'"></li>').join(''));
  if(HM.$('ct-cau').textContent!==cau)HM.$('ct-cau').textContent=cau;
  HM.$('ct-thanh').classList.toggle('vua',vua);HM.$('ct-dung').textContent=CT.lai?'Thoát hướng dẫn':'Tạm dừng, làm sau';
  HM.$('ct-goi').hidden=vua||CT.lai||goc==='cai-dat'||Date.now()-CT.tu<KET;      /* màn Chuẩn bị máy đã có nút gọi riêng của nó */
  dat(dich)}
/* đủ tám bước: lời kết một lần */
function ket(){CT.tat=true;CT.lai=false;an();const d=document.createElement('dialog');d.className='bv-hop ct-ket dna';d.setAttribute('aria-labelledby','ct-ket-t');
  d.innerHTML='<b class="ct-tich" aria-hidden="true">✓<span class="ct-no chay">'+HAT()+'</span></b><h2 id="ct-ket-t">Bạn đã sẵn sàng</h2>'
    +'<p>Bạn vừa tự tay làm đủ '+SO+' việc hay dùng nhất của Bàn Việc. Muốn xem lại: bấm nút Thêm, chọn Xem lại hướng dẫn.</p><div class="bv-hang"><button type="button" class="dna-nut hm-nut-chinh">Bắt đầu làm việc</button></div>';
  d.addEventListener('click',e=>{if(e.target.closest('button'))d.close()});d.addEventListener('close',()=>d.remove());HM.$('bv').appendChild(d);d.showModal()}
function nhip(){const s=HM.api.trang(),t=ban(),m=t.cam_tay,now=Date.now();
  if(!s||!m||(t.khoa&&t.khoa.can))return an();
  if(CT.n<0){CT.n=m.xong?SO:Math.min(m.buoc,SO);CT.tat=!!m.xong;vao()}
  if(!CT.lai&&!CT.dang&&CT.n>m.buoc&&now-CT.guiLuc>5000)gui();
  if(CT.tat||CT.dung)return an();
  const goc=HM.dh.goc();if(goc!=='chinh'&&goc!=='cai-dat')return an();      /* màn khoá hay màn cập nhật đang đứng: chờ */
  if(CT.n>=SO)return ket();
  if(CT.cho){if(now<CT.cho)return ve(t,goc);CT.n++;vao();gui();return nhip()}
  let xong=false;try{xong=!!B[CT.n].xong(t)}catch(e){}
  if(xong){CT.san=CT.moi&&!!goi(B[CT.n].san,t);CT.cho=now+(CT.san?900:1600);dung();if(!CT.san)no()}
  CT.moi=false;ve(t,goc)}
const nhipAn=()=>{try{nhip()}catch(e){HM.baoLoi(e,'Hướng dẫn từng bước')}};
/* Thêm → Xem lại hướng dẫn: chuyến đi chưa xong thì đi tiếp bước đang dở; đã xong thì đi lại từ bước 1 (chỉ trong trang) */
HM.camTay={co:()=>!!ban().cam_tay,
  lai(){const m=ban().cam_tay;if(!m)return;CT.dung=false;if(m.xong||CT.lai){CT.lai=true;CT.tat=false;CT.n=0;vao()}HM.dh.ve();nhipAn()}};
HM.api.nghe(nhipAn);setInterval(nhipAn,400);addEventListener('resize',nhipAn);addEventListener('scroll',nhipAn,true);
