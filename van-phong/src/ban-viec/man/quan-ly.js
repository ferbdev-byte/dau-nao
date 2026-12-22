/* ================= man/quan-ly.js: màn Quản lý (B70) =================
   Chỉ bàn người quản lý thấy (giao_ds.quan_ly: người quyền cao nhất trong sơ đồ, hay người duyệt; B71: chưa có dữ liệu thì theo duyet,
   sep_day đã đồng bộ, mục không bao giờ ẩn mà màn ghi đang lấy dữ liệu). Bàn Việc trên máy hỏi bảng tổng quan
   (tin giao_ql, GIAO-THUC mục 23) mỗi 15 giây và kể ở /api/state `tram.giao.ql`; trang chỉ vẽ và lọc, máy chủ xét quyền và luật.
   Bố cục, từ trên xuống (B70 làm lại theo lời chủ 10/12):
   - Hàng bốn số lớn: Cần bạn quyết, Đang chạy, Sắp hạn, Trễ hạn. Bấm số là tới phần đó (và lọc bảng việc).
   - Bản đồ người kiểu trang chính (CÔNG TY ở giữa, mỗi người một vòng: vòng to theo số việc giữ, đỏ khi có việc trễ, sáng khi máy đang mở,
     hạt chạy về giữa khi người đó vừa hoạt động) cạnh các thẻ "Cần bạn quyết": mỗi thẻ một việc thật, một nút đúng tên hành động.
   - Lưới thẻ người đều nhau; bảng cột việc (Trễ hạn, Chờ nhận, Đang làm, Chờ duyệt) có thanh lọc một hàng: ô tìm, hộp chọn người, nhóm nút ngày và hạn, hộp chọn loại việc.
   - Bấm thẻ người, vòng người hay thẻ việc là mở ngăn bên phải: chi tiết và các thao tác (B65 giao_bam). Esc đóng, trả tiêu điểm về chỗ cũ.
   - Tóm tắt cuối ngày (chỉ người quyền cao nhất): 14 ngày, chọn ngày bằng hộp chọn ở góc thẻ; nằm cạnh khối Việc trên màn rộng.
   B73: mỗi khối là một thẻ có viền và nền, xếp trên lưới 12 cột để không còn mảng trống bên phải. */
const QE=HM.esc,QV=HM.gv;
const MO=['cho','nhan','nop','xem'];
const NAC=[['cai','Cài Google Drive'],['chay','Mở Google Drive'],['tai-khoan','Đăng nhập đúng tài khoản'],['chia-se','Công ty chia sẻ thư mục'],['thu-muc','Thấy thư mục công ty'],['thu-bo','Bỏ thử một file']];
const COT=[['tre','Trễ hạn','loi'],['cho','Chờ nhận','p3'],['nhan','Đang làm','p4'],['xem','Chờ duyệt','p6']];      /* B73: việc trễ là thứ người quản lý cần thấy trước */
const Q={nguoi:'',loai:'',khi:'',tre:false,xong:false,tim:'',them:false,ngay:0,ngan:null,cu:{},so:{},vao:false,bao:{}};
const K={W:660,H:500,CX:330,CY:250};
const ql=t=>((t&&t.giao)||{}).ql||null;
const p2=n=>String(n).padStart(2,'0');
const ngayD=s=>s?s.slice(8,10)+'/'+s.slice(5,7)+'/'+s.slice(0,4):'';
const ngayN=s=>s?s.slice(8,10)+'/'+s.slice(5,7):'';
const luc=t=>{if(!t)return'chưa có';const d=new Date(t*1000);return p2(d.getHours())+':'+p2(d.getMinutes())+' '+p2(d.getDate())+'/'+p2(d.getMonth()+1)+'/'+d.getFullYear()};
/* thẻ "File chờ duyệt": file nằm trong danh sách nhắc (chờ quá N giờ) thì ghi rõ ngay trên thẻ, không bật dòng báo che màn */
const lauQua=(r,f)=>(r.nhac_duyet||[]).some(x=>x.ban===f.ban&&x.ten===f.ten);
const truoc=s=>{const l=lau(s);return l==='chưa tới 1 giờ'?'vừa xong':l+' trước'};
const lau=s=>{const g=Math.max(0,Date.now()/1000-s)/3600;return g<1?'chưa tới 1 giờ':g<24?Math.floor(g)+' giờ':Math.floor(g/24)+' ngày'};
const iso=d=>d.getFullYear()+'-'+p2(d.getMonth()+1)+'-'+p2(d.getDate());
const chu1=HM.gv.chu1,mauNg=HM.gv.mauNg;      /* vòng chữ cái đầu tên và màu của một người: một bản ở man/giao.js */
const cot=v=>v.han_tt==='tre'&&MO.indexOf(v.tt)>=0?'tre':v.tt==='cho'?'cho':v.tt==='nhan'?'nhan':v.tt==='nop'||v.tt==='xem'?'xem':'';
const giu=(r,ten)=>r.viec.filter(v=>MO.indexOf(v.tt)>=0&&v.den===ten);
const ai=v=>v.den||(v.ung||[]).join(', ')||v.tu;
/* ---------- lọc ---------- */
function loc(v){
  if(Q.nguoi&&[v.den,v.tu,v.chiu].concat(v.phu||[],v.ung||[]).indexOf(Q.nguoi)<0)return false;
  if(Q.loai&&v.loai!==Q.loai)return false;
  if(Q.tre&&v.han_tt!=='tre')return false;
  if(Q.khi){const n=new Date(),t2=new Date(n.getFullYear(),n.getMonth(),n.getDate()-((n.getDay()+6)%7)),dau=Q.khi==='nay'?iso(n):iso(t2),
      cuoi=Q.khi==='nay'?iso(n):iso(new Date(t2.getFullYear(),t2.getMonth(),t2.getDate()+6)),g=iso(new Date(v.luc*1000));
    if(!(g>=dau&&g<=cuoi||v.han&&v.han>=dau&&v.han<=cuoi))return false}
  if(Q.tim&&!HM.bv.khop(Q.tim,[v.ten,v.khach,v.loai,v.den,v.tu].join(' ')))return false;
  return true}
/* ---------- hàng số lớn ---------- */
const soCan=c=>(c.duyet||[]).length+c.cho_nhan.length+c.tra.length+c.chuyen_nhieu.length+(c.giup||[]).length+(c.ban_cu||[]).length;
function veSo(goc,r){const c=r.chay,so={can:soCan(r.can),chay:c.tong,sap:c.sap_han.length,tre:c.tre_han.length};
  const O=[['can','Cần bạn quyết','p3','Việc chờ bạn trả lời'],['chay','Đang chạy','p4','Việc chưa xong'],['sap','Sắp hạn','cho','Hạn trong một ngày làm việc'],['tre','Trễ hạn','loi','Quá hạn mà chưa nộp']];
  HM.dat(goc.querySelector('#ql-so'),O.map(o=>'<li><button type="button" class="m-ql-so'+(so[o[0]]?'':' khong')+'" data-lam="ql-so" data-k="'+o[0]+'" style="--mau:var(--dna-'+o[2]+')">'
    +'<b>'+so[o[0]]+'</b><span>'+o[1]+'</span><small>'+o[3]+'</small></button></li>').join(''));
  if(Q.vao)Object.keys(so).forEach(k=>{if(Q.so[k]!==undefined&&Q.so[k]!==so[k]){const b=goc.querySelector('.m-ql-so[data-k="'+k+'"]');b.classList.remove('doi');void b.offsetWidth;b.classList.add('doi')}});
  Q.so=so}
/* ---------- thẻ "Cần bạn quyết": mỗi thẻ một việc thật, một nút chính ---------- */
function the(mau,dau,ten,phu,nut,mo){return'<li class="m-ql-hd" style="--mau:var(--dna-'+mau+')">'+(mo?'<button type="button" class="m-ql-hd-mo" data-lam="ql-mo" '+mo+'>':'<div class="m-ql-hd-mo">')
  +'<span class="dna-nhan m-ql-hd-dau">'+dau+'</span><b>'+ten+'</b><small>'+phu+'</small>'+(mo?'</button>':'</div>')+nut+'</li>'}
function veCan(goc,r,t,ds){const c=r.can,e=QE,V=ma=>r.viec.find(x=>x.ma===ma),quyen=!!ds.cao_nhat,ra=[];
  const N=(l,ma,chu)=>quyen?'<button type="button" class="dna-nut hm-nut-chinh" data-lam="ql" data-ql="'+l+'" data-ma="'+e(ma)+'" data-khoa="ql:'+l+':'+e(ma)+'">'+chu+'</button>':'';
  (c.giup||[]).forEach(g=>ra.push(the('loi','Máy cần giúp',e(g.nguoi||g.ban),e(HM.ngan(g.cau||'Kẹt ở màn Chuẩn bị máy.',90)).replace(/\.+$/,'')+'. Báo '+e(truoc(g.luc))+'.',
    '<button type="button" class="dna-nut hm-nut-chinh" data-lam="ql-mo" data-ng="'+e(g.nguoi||g.ban)+'">Giúp máy của '+e(g.nguoi||g.ban)+'</button>')));
  (c.ban_cu||[]).forEach(b=>ra.push(the('cho','Bàn Việc bản cũ','Bàn '+e(b.ai),'Chạy bản cũ quá 24 giờ. Nhờ người ở bàn đó thoát hẳn Bàn Việc rồi mở lại.','')));   /* B171 */
  c.tra.map(V).filter(Boolean).forEach(v=>ra.push(the('loi','Bị trả về',e(v.ten||'Việc chưa đặt tên'),'Lý do: '+e(HM.ngan(v.ly_do||'không ghi.',90)),N('giao-lai',v.ma,'Giao lại'),'data-ma="'+e(v.ma)+'"')));
  (c.duyet||[]).slice().sort((a,b)=>a.tu-b.tu).forEach(f=>ra.push(the(lauQua(r,f)?'cho':'p3',lauQua(r,f)?'File chờ duyệt quá lâu':'File chờ duyệt',e(HM.ngan(f.ten,60)),'Của '+e(f.nguoi||f.ban)+', chờ '+e(lau(f.tu))+'.',
    t.duyet?'<a class="dna-nut hm-nut-chinh" href="#/man/duyet">Duyệt file này</a>':'<span class="bv-phu">Người duyệt mở ở màn Duyệt.</span>')));
  c.chuyen_nhieu.map(V).filter(Boolean).forEach(v=>ra.push(the('cho','Chuyển '+v.so_chuyen+' lần',e(v.ten||'Việc chưa đặt tên'),'Đang ở '+e(ai(v))+'. Nên chốt một người làm.',N('giao-lai',v.ma,'Chốt người làm'),'data-ma="'+e(v.ma)+'"')));
  c.cho_nhan.map(V).filter(Boolean).forEach(v=>ra.push(the('cho','Chưa ai nhận',e(v.ten||'Việc chưa đặt tên'),'Gửi '+e(ai(v))+' '+e(truoc(v.luc))+'.',N('nhac',v.ma,'Nhắc người nhận'),'data-ma="'+e(v.ma)+'"')));
  const het=ra.length>5&&!Q.them;
  HM.dat(goc.querySelector('#ql-can-dem'),ra.length?ra.length+' việc':'');
  HM.dat(goc.querySelector('#ql-can'),!ra.length?'<p class="m-ql-rong"><b>Không có gì cần bạn quyết.</b> Việc bị trả về, việc chưa ai nhận và file chờ duyệt sẽ hiện ở đây.</p>'
    :'<ul class="m-ql-hds">'+(het?ra.slice(0,5):ra).join('')+'</ul>'+(ra.length>5?'<button type="button" class="dna-nut" data-lam="ql-them">'+(het?'Xem thêm '+(ra.length-5):'Thu gọn')+'</button>':''))}
/* ---------- bản đồ người ----------
   Không vẽ chùm tia như trang chính: vòng to nhỏ là tải việc, đường nối và hạt là hoạt động. Nhãn tên nằm phía không có đường nối
   (người ở nửa trên: nhãn trên vòng; nửa dưới: dưới vòng), chữ CÔNG TY vẽ trong SVG giữa lõi, đường nối bắt đầu từ mép lõi. */
function viTri(n){if(n===1)return[[K.CX+230,K.CY]];if(n===2)return[[K.CX-230,K.CY],[K.CX+230,K.CY]];
  return Array.from({length:n},(_,i)=>{const g=-Math.PI/2+Math.PI/n+i*2*Math.PI/n;return[K.CX+262*Math.cos(g),K.CY+150*Math.sin(g)]})}
const banKinh=n=>26+Math.min(n,8)*2.5;
function nhanVt(r,i){const p=Q.D.pos[i];if(!p||!r||!r.nguoi[i])return{x:K.CX,y:K.CY};const tren=p[1]<K.CY-10,g=banKinh(giu(r,r.nguoi[i].ten).length);return{x:p[0],y:p[1]+(tren?-1:1)*(g+6),tren}}
function veBanDo(goc,r){const ng=r.nguoi.slice(0,10),pos=viTri(ng.length),D=Q.D;D.pos=pos;
  let o='<defs><radialGradient id="bd-tam"><stop offset="0" stop-color="#fff" stop-opacity=".85"/><stop offset=".3" stop-color="#ffd9a8" stop-opacity=".28"/><stop offset="1" stop-color="#ff9f43" stop-opacity="0"/></radialGradient></defs><g class="bd-troi">'
    +'<circle cx="'+K.CX+'" cy="'+K.CY+'" r="64" fill="url(#bd-tam)"/>';
  ng.forEach((p,i)=>{const g=giu(r,p.ten),tre=g.some(v=>v.han_tt==='tre'),[x,y]=pos[i],goc_=Math.atan2(y-K.CY,x-K.CX);
    o+=HM.cd.svgNut({i,a:goc_,x,y,cx:+(K.CX+58*Math.cos(goc_)).toFixed(1),cy:+(K.CY+58*Math.sin(goc_)).toFixed(1),r:banKinh(g.length),
      mau:!p.co_ban?'var(--dna-tat)':tre?'var(--dna-loi)':g.length?'var(--dna-p4)':'var(--dna-ok)',lop:'m-ql-nut'+(p.co_ban?'':' chua')+(tre?' tre':''),dong:!!p.mo,chu:QE(chu1(p.ten)),tia:[]})});
  o+='<text class="m-ql-cty" x="'+K.CX+'" y="'+(K.CY+5)+'">CÔNG TY</text>';
  if(HM.dat(goc.querySelector('#bd-sao'),o+'</g>'))HM.cd.gan(D,goc.querySelector('#bd-sao'));
  HM.dat(goc.querySelector('#ql-nhan'),ng.map((p,i)=>'<span class="m-chinh-nhan m-ql-nhan" data-i="'+i+'" style="--mau:'+(!p.co_ban?'var(--dna-tat)':'var(--dna-p4)')+'" aria-hidden="true">'+QE(p.ten)+'<small>'+(!p.co_ban?'chưa có bàn':giu(r,p.ten).length+' việc')+'</small></span>').join(''));
  /* người vừa hoạt động (lần cuối mới hơn lần vẽ trước): hạt chạy từ vòng người đó về giữa */
  ng.forEach((p,i)=>{const cu=Q.cu[p.ten];if(Q.vao&&cu!==undefined&&p.cuoi>cu)HM.cd.ban(D,i,-1,null,14);Q.cu[p.ten]=p.cuoi});
  HM.bv.datNhan(goc,K,i=>nhanVt(r,i));
  Q.canh.chay()}
/* ---------- lưới người ---------- */
function oTai(g){const n=Math.min(g.length,10);return'<span class="m-ql-tai" aria-hidden="true">'+g.slice(0,n).map(v=>'<i class="'+(v.han_tt||'')+'"></i>').join('')
  +(g.length>n?'<em>+'+(g.length-n)+'</em>':'')+'</span>'}
const nac=d=>d.nac6!=null?d.nac6:d.nac;      /* B69: sáu nấc; máy chủ cũ chỉ có năm */
function chipDrive(p){const d=p.drive;if(!p.co_ban)return'';
  if(!d)return'<span class="m-ql-dr" title="Máy này chưa kể tình trạng Google Drive.">Drive chưa rõ</span>';
  const n=nac(d);if(n>=NAC.length)return'<span class="m-ql-dr ok">Drive sẵn sàng</span>';
  const k=NAC[n]||['',''];return'<span class="m-ql-dr ket" title="Kẹt ở bước '+(n+1)+' trên '+NAC.length+': '+QE(k[1])+'">'+(k[0]==='chia-se'?'Drive chưa được chia sẻ':'Drive kẹt bước '+(n+1)+'/'+NAC.length)+'</span>'}
/* B73: người có máy cần giúp hay việc trễ đứng đầu; người chưa cài Bàn Việc không có gì để bày nên gom thành một hàng nút gọn ở cuối */
function veNguoi(goc,r){const e=QE,giup=((r.can||{}).giup||[]).map(x=>x.nguoi),canY=p=>giup.indexOf(p.ten)>=0||giu(r,p.ten).some(v=>v.han_tt==='tre');
  const co=r.nguoi.filter(p=>p.co_ban),chua=r.nguoi.filter(p=>!p.co_ban),xep=co.filter(canY).concat(co.filter(p=>!canY(p)));
  HM.dat(goc.querySelector('#ql-ng-dem'),r.nguoi.length?co.length+' người có Bàn Việc, '+co.filter(p=>p.mo).length+' máy đang mở':'');
  HM.dat(goc.querySelector('#ql-ng'),!r.nguoi.length?'<p class="m-ql-rong"><b>Sơ đồ người chưa có ai.</b> Người điều hành thêm người ở phòng Giao Việc trên trang điều hành.</p>'
    :(xep.length?'<ul class="m-ql-ngs">'+xep.map(p=>{const g=giu(r,p.ten),tre=g.filter(v=>v.han_tt==='tre').length,sap=g.filter(v=>v.han_tt==='sap').length;
      return'<li><button type="button" class="m-ql-ng'+(tre?' tre':'')+'" data-lam="ql-mo" data-ng="'+e(p.ten)+'" style="--mau:'+mauNg(p.ten)+'">'
        +'<span class="m-ql-av" aria-hidden="true">'+e(chu1(p.ten))+'<i class="'+(p.mo?'mo':'')+'"></i></span>'
        +'<span class="m-ql-ng-ten"><b>'+e(p.ten)+'</b><small>'+e(p.vai_tro||'Chưa ghi vai trò')+' · '+(p.mo?'máy đang mở':'máy đang tắt')+'</small></span>'
        +oTai(g)+'<span class="m-ql-ng-so">'+(g.length?g.length+' việc'+(tre?', <em class="tre">'+tre+' trễ hạn</em>':'')+(sap?', <em class="sap">'+sap+' sắp hạn</em>':''):'Không giữ việc nào')+'</span>'
        +'<span class="m-ql-ng-gap">'+(p.gap?(p.gap.uu_tien==='gap'?'<em class="dna-nhan m-ql-gap">Gấp</em>':'')+e(HM.ngan(p.gap.ten,46))+(p.gap.han?', hạn '+ngayN(p.gap.han):''):'')+'</span>'
        +'<span class="m-ql-ng-chan">'+chipDrive(p)+'</span></button></li>'}).join('')+'</ul>':'')
     +(chua.length?'<div class="m-ql-chua"><p class="bv-phu">Chưa cài Bàn Việc ('+chua.length+' người). Họ chưa nhận việc và tin nhắn trên máy được.</p><ul>'
        +chua.map(p=>'<li><button type="button" class="m-ql-ngc chua" data-lam="ql-mo" data-ng="'+e(p.ten)+'"><span class="m-ql-av nho" aria-hidden="true">'+e(chu1(p.ten))+'</span>'
          +'<span><b>'+e(p.ten)+'</b>'+(p.vai_tro?'<small>'+e(p.vai_tro)+'</small>':'')+'</span></button></li>').join('')+'</ul></div>':''))}
/* ---------- bảng cột việc ---------- */
function theViec(v){const e=QE,n=v.den||(v.ung||[])[0]||v.tu;
  return'<li><button type="button" class="m-ql-v'+(v.han_tt?' '+v.han_tt:'')+'" data-lam="ql-mo" data-ma="'+e(v.ma)+'">'
    +'<b>'+(v.uu_tien==='gap'?'<em class="dna-nhan m-ql-gap">Gấp</em>':'')+e(v.ten||'Việc chưa đặt tên')+'</b>'
    +(v.khach?'<small>'+e(v.khach)+'</small>':'')
    +'<span class="m-ql-v-chan"><span class="m-ql-av nho" style="--mau:'+mauNg(n)+'" aria-hidden="true">'+e(chu1(n))+'</span><span class="m-ql-v-ai">'+e(ai(v))+'</span>'
    +(v.han?'<span class="m-ql-han">'+(v.han_tt==='tre'?'Trễ, ':'')+ngayN(v.han)+'</span>':'')+'</span></button></li>'}
/* B73: thanh lọc một hàng: ô tìm, hộp chọn người, bốn nút liền nhau cho ngày và hạn, hộp chọn loại việc. data-khoa: chọn xong HM.dat dựng lại
   hộp chọn thì tiêu điểm vẫn ở đó. Chưa có việc nào: vẫn vẽ khung bốn cột ở dạng mờ để người quản lý thấy trước việc sẽ nằm ở đâu. */
function veViec(goc,r,ds){const e=QE,v=r.viec.filter(loc),mo=r.viec.filter(x=>MO.indexOf(x.tt)>=0).length;
  const ch=(k,gt,chu,bat)=>'<button type="button" class="dna-chip m-ql-chip" data-lam="ql-chip" data-k="'+k+'" data-v="'+e(gt)+'" aria-pressed="'+(bat?'true':'false')+'">'+chu+'</button>';
  const chon=(k,nhan,tat,L,gt)=>'<select class="bv-o m-ql-chon" data-k="'+k+'" data-khoa="ql-chon-'+k+'" aria-label="'+nhan+'"><option value="">'+tat+'</option>'+L.map(x=>'<option'+(x===gt?' selected':'')+'>'+e(x)+'</option>').join('')+'</select>';
  const loai=[...new Set(r.viec.map(x=>x.loai).filter(Boolean))].sort();
  goc.querySelector('.m-ql-loc').hidden=!r.viec.length;
  HM.dat(goc.querySelector('#ql-chip'),chon('nguoi','Lọc theo người','Mọi người',r.nguoi.map(p=>p.ten),Q.nguoi)
    +'<div class="m-ql-doan" role="group" aria-label="Lọc theo ngày và hạn">'+ch('khi','nay','Hôm nay',Q.khi==='nay')+ch('khi','tuan','Tuần này',Q.khi==='tuan')+ch('tre','1','Trễ hạn',Q.tre)+ch('xong','1','Đã xong',Q.xong)+'</div>'
    +(loai.length?chon('loai','Lọc theo loại việc','Mọi loại việc',loai,Q.loai):''));
  const loc1=Q.nguoi||Q.loai||Q.khi||Q.tre||Q.tim,giao=ds.cao_nhat?'<a class="dna-nut'+(mo||Q.xong?'':' hm-nut-chinh')+'" href="#/man/giao">Giao việc</a>':'';
  HM.dat(goc.querySelector('#ql-dem'),!mo&&!Q.xong?'':v.filter(x=>MO.indexOf(x.tt)>=0).length+' trên '+mo+' việc đang chạy'+(loc1?' khớp bộ lọc':''));
  HM.dat(goc.querySelector('#ql-viec-nut'),mo||Q.xong?giao:'');
  if(!mo&&!Q.xong){HM.dat(goc.querySelector('#ql-bang'),'<p class="m-ql-huong"><span><b>Chưa có việc nào đang chạy.</b> Việc bạn giao sẽ nằm trong bốn cột dưới đây.</span>'+giao+'</p>'
    +'<div class="m-ql-cots mo" aria-hidden="true">'+COT.map(c=>'<div class="m-ql-cot" style="--mau:var(--dna-'+c[2]+')"><h3><i class="dna-cham"></i>'+c[1]+'</h3><i class="m-ql-ma"></i><i class="m-ql-ma"></i></div>').join('')+'</div>');return}
  const cs=COT.concat(Q.xong?[['xong','Đã xong','ok']]:[]);
  HM.dat(goc.querySelector('#ql-bang'),'<div class="m-ql-cots">'+cs.map(c=>{const d=v.filter(x=>c[0]==='xong'?x.tt==='xong':cot(x)===c[0]);
    return'<section class="m-ql-cot" style="--mau:var(--dna-'+c[2]+')" aria-label="'+c[1]+': '+d.length+' việc"><h3><i class="dna-cham" aria-hidden="true"></i>'+c[1]+'<em>'+d.length+'</em></h3>'
      +(d.length?'<ul>'+d.map(theViec).join('')+'</ul>':'<p class="m-ql-cot-rong">Không có việc nào.</p>')+'</section>'}).join('')+'</div>')}
/* ---------- tóm tắt cuối ngày ---------- */
/* B73: bốn ô số có màu theo nghĩa; không nói một ý hai lần: các dòng "Giao mới", "Còn mở" đã nằm trong ô số nên bỏ, có đoạn trợ lý viết gọn
   thì các dòng còn lại gấp vào "Xem từng dòng". Dòng "Cần giúp: A (lý do), B (lý do)." thành hàng cảnh báo, mỗi người một nút mở ngăn của họ.
   Cả bốn số bằng 0: một dòng thay cho bốn số 0. */
function veCuoi(goc,r,ds){const o=goc.querySelector('#ql-cuoi'),e=QE;o.hidden=!ds.cao_nhat;goc.querySelector('#ql-than').classList.toggle('khong-cuoi',!ds.cao_nhat);if(!ds.cao_nhat)return;
  const L=r.cuoi_ngay||[],i=Math.min(Q.ngay,Math.max(0,L.length-1)),x=L[i],hn=iso(new Date()),ten=y=>y.ngay===hn?'Hôm nay':ngayD(y.ngay);
  HM.dat(o.querySelector('#ql-cuoi-goc'),L.length>1?'<select class="bv-o m-ql-chon" data-k="ngay" data-khoa="ql-chon-ngay" aria-label="Chọn ngày">'+L.map((y,j)=>'<option value="'+j+'"'+(j===i?' selected':'')+'>'+ten(y)+'</option>').join('')+'</select>'
    :x?'<span class="bv-phu">'+ten(x)+'</span>':'');
  if(!x)return HM.dat(o.querySelector('#ql-cuoi-than'),'<p class="m-ql-rong"><b>Chưa có tóm tắt nào.</b> Bản đầu tiên có lúc 17:00 ngày làm việc. Tóm tắt chỉ hiện ở đây, không gửi thư.</p>');
  const s=x.so,khong=!(s.xong||s.moi||s.mo||s.tre),CG='Cần giúp: ',cg=x.dong.find(d=>d.indexOf(CG)===0)||'';
  const giup=[...cg.slice(CG.length).matchAll(/\s*([^,(]+?) \(([^)]*)\)/g)].map(m=>[m[1],m[2]]);
  const ct=x.dong.filter(d=>!/^(Giao mới hôm nay|Còn mở|Cần giúp):/.test(d)&&!(/^Xong hôm nay:/.test(d)&&!s.xong));
  HM.dat(o.querySelector('#ql-cuoi-than'),(khong?'<p class="m-ql-tom-khong">'+(x.ngay===hn?'Hôm nay':'Ngày '+ngayD(x.ngay))+' chưa có việc nào.</p>'
      :'<ul class="m-ql-tom">'+[['xong','xong','ok'],['moi','giao mới','p4'],['mo','còn mở',''],['tre','trễ hạn','loi']].map(k=>'<li class="'+(s[k[0]]?k[2]:'khong')+'"><b>'+s[k[0]]+'</b><span>'+k[1]+'</span></li>').join('')+'</ul>')
    +(giup.length?'<div class="m-ql-giup gon"><b>Cần giúp</b>'+giup.map(g=>r.nguoi.some(p=>p.ten===g[0])?'<button type="button" class="dna-nut" data-lam="ql-mo" data-ng="'+e(g[0])+'">'+e(g[0])+': '+e(g[1])+'</button>':'<span>'+e(g[0])+': '+e(g[1])+'</span>').join('')+'</div>':'')
    +(khong?'':(x.ngan?'<p class="m-ql-cuoi-ngan">'+e(x.ngan)+'</p>':'')
      +(ct.length?(x.ngan?'<details class="m-ql-cuoi-ct"><summary>Xem từng dòng</summary>':'')+'<ul class="m-ql-cuoi-ds">'+ct.map(d=>'<li>'+e(d)+'</li>').join('')+'</ul>'+(x.ngan?'</details>':''):''))
    +'<p class="bv-phu">Lập lúc '+luc(x.luc)+' từ sổ giao việc.'+(x.ngan&&!khong?' Đoạn in nghiêng do trợ lý viết gọn từ sổ đó.':'')+'</p>')}
/* ---------- ngăn bên phải ---------- */
function nganViec(v,ds){const e=QE,mo=MO.indexOf(v.tt)>=0,quyen=!!ds.cao_nhat,N=(l,chu,chinh)=>'<button type="button" class="dna-nut'+(chinh?' hm-nut-chinh':'')+'" data-lam="ql" data-ql="'+l+'" data-ma="'+e(v.ma)+'" data-khoa="ql:'+l+':'+e(v.ma)+'">'+chu+'</button>';
  const hang=[['Trạng thái',e(QV.TT[v.tt]||v.tt)],['Người giữ',e(ai(v))],['Người giao',e(v.tu)],['Khách',e(v.khach||'Không ghi')],['Loại việc',e(v.loai||'Không ghi')],
    ['Giao lúc',luc(v.luc)],['Hạn',v.han?'<span class="'+(v.han_tt==='tre'?'bv-loi':v.han_tt==='sap'?'bv-canh':'')+'">'+ngayD(v.han)+(v.han_tt==='tre'?', đã trễ':v.han_tt==='sap'?', sắp tới':'')+'</span>':'Không hạn']];
  if(v.so_chuyen)hang.push(['Đã chuyển',v.so_chuyen+' lần']);
  if(v.ly_do)hang.push([v.tt==='tra'?'Lý do trả về':'Ghi chú',e(v.ly_do)]);
  if(v.nhac_tay)hang.push(['Nhắc gần nhất',e(v.nhac_tay.ai)+' lúc '+luc(v.nhac_tay.luc)+(v.nhac_tay.chu?': “'+e(v.nhac_tay.chu)+'”':'')]);
  const nut=!quyen?[]:mo?[N('nhac','Nhắc người làm',1),N('han','Đổi hạn'),N('giao-lai','Giao lại'),N('gap',v.uu_tien==='gap'?'Bỏ gấp':'Đặt gấp'),N('huy','Huỷ việc')]:v.tt==='tra'?[N('giao-lai','Giao lại',1),N('huy','Huỷ việc')]:[];
  return'<p class="dna-nhan m-ql-ngan-dau">'+(v.uu_tien==='gap'?'<em class="dna-nhan m-ql-gap">Gấp</em>':'')+'Việc</p><h2 id="ql-ngan-t" tabindex="-1">'+e(v.ten||'Việc chưa đặt tên')+'</h2>'
    +'<dl class="m-ql-dl">'+hang.map(h=>'<dt>'+h[0]+'</dt><dd>'+h[1]+'</dd>').join('')+'</dl>'
    +(nut.length?'<div class="m-ql-ngan-nut">'+nut.join('')+'</div>':quyen?'':'<p class="bv-phu">Chỉ người quyền cao nhất đổi được việc này.</p>')
    +(HM.man['tin-nhan']?'<a class="bv-lien" href="#/man/tin-nhan/'+encodeURIComponent('v:'+v.ma)+'">Nhắn về việc này</a> ':'')
    +'<a class="bv-lien" href="#/man/giao">Mở ở màn Giao việc</a>'}
/* B73: ngăn người trả lời ngay hai câu: người này đang thế nào, và tôi làm gì được với họ */
const DRV={cai:'Máy chưa cài Google Drive.',chay:'Google Drive trên máy chưa mở.','tai-khoan':'Google Drive chưa đăng nhập đúng tài khoản công ty.',
  'chia-se':'Công ty chưa chia sẻ thư mục cho người này.','thu-muc':'Máy chưa thấy thư mục công ty.','thu-bo':'Chưa thử bỏ file lần nào.'};
const nhom=(ten,ds)=>ds.length?'<h3>'+ten+'</h3><ul class="m-ql-ngan-ds">'+ds.map(theViec).join('')+'</ul>':'';
function nganNguoi(p,r,ds){const e=QE,d=p.drive,gp=((r.can||{}).giup||[]).find(x=>x.nguoi===p.ten),pt=p.phu_trach||{},L=x=>(x||[]).map(e).join(', ');
  const dau='<p class="m-ql-ngan-dau">Người</p><div class="m-ql-ngan-ng'+(p.co_ban?'':' chua')+'" style="--mau:'+mauNg(p.ten)+'"><span class="m-ql-av lon" aria-hidden="true">'+e(chu1(p.ten))+(p.co_ban?'<i class="'+(p.mo?'mo':'')+'"></i>':'')+'</span>'
    +'<span><h2 id="ql-ngan-t" tabindex="-1">'+e(p.ten)+'</h2><small>'+e(p.vai_tro||'Chưa ghi vai trò')+'</small></span></div>';
  const phu=[['Làm được',L(p.lam_duoc)],['Khách phụ trách',L(pt.khach)],['Giấy tờ phụ trách',L(pt.giay_to)],['Khu vực',L(pt.khu_vuc)]].filter(h=>h[1]);
  const dl=hang=>'<dl class="m-ql-dl">'+hang.map(h=>'<dt>'+h[0]+'</dt><dd>'+h[1]+'</dd>').join('')+'</dl>';
  if(!p.co_ban)return dau+'<div class="m-ql-rong"><p><b>Người này chưa cài Bàn Việc.</b> Vì vậy họ chưa nhận tin nhắn và chưa nhận việc trên máy được.</p>'
    +'<p>Bước tiếp: nhờ người điều hành cài Bàn Việc cho máy của họ. Cài xong, tên họ tự sáng lên ở đây.</p></div>'+(phu.length?dl(phu):'')
    /* B73: vẫn giao được cho người chưa có Bàn Việc, nhưng nói rõ việc phải chờ */
    +(ds.cao_nhat?'<div class="m-ql-ngan-nut cot"><a class="dna-nut" href="#/man/giao/'+encodeURIComponent(p.ten)+'">Giao việc cho người này</a></div><p class="bv-phu">Giao được, nhưng việc chờ tới khi họ có Bàn Việc.</p>':'');
  const g=giu(r,p.ten),tre=g.filter(v=>v.han_tt==='tre'),cho=r.viec.filter(v=>v.tt==='cho'&&v.han_tt!=='tre'&&(v.den===p.ten||(v.ung||[]).indexOf(p.ten)>=0)),
    lam=g.filter(v=>v.tt!=='cho'&&v.han_tt!=='tre'),xong=r.viec.filter(v=>v.tt==='xong'&&v.den===p.ten).sort((a,b)=>b.cuoi-a.cuoi).slice(0,3),n=d?nac(d):0;
  const toi=p.ten===ds.ten,nut=(HM.man['tin-nhan']&&!toi?'<a class="dna-nut hm-nut-chinh" href="#/man/tin-nhan/'+encodeURIComponent('n:'+p.ten)+'">Nhắn tin</a>':'')
    +(ds.cao_nhat&&!toi?'<a class="dna-nut'+(HM.man['tin-nhan']?'':' hm-nut-chinh')+'" href="#/man/giao/'+encodeURIComponent(p.ten)+'">Giao việc cho người này</a>':'')
    +'<button type="button" class="dna-nut" data-lam="ql-xem-viec" data-ng="'+e(p.ten)+'">Xem việc của người này</button>';
  return dau+dl([['Bàn Việc',p.mo?'<span class="bv-tot">Đang mở</span>':'Đang tắt'],['Thấy lần cuối',luc(p.cuoi)],['Phiên bản',p.ban>HM.GOC_HIEN_THI?HM.banHien(p.ban).replace('Phiên bản ',''):'chưa rõ'],
      ['Google Drive',!d?'Máy chưa kể tình trạng.':n>=NAC.length?'<span class="bv-tot">Sẵn sàng</span>':'<span class="bv-canh">'+DRV[NAC[n][0]]+'</span>']].concat(phu))
    +'<div class="m-ql-ngan-nut cot">'+nut+'</div>'
    +(gp?'<div class="m-ql-giup"><b>Máy đang cần giúp</b><p>'+e(gp.cau||'Kẹt ở màn Chuẩn bị máy.')+'</p><small>Gửi lúc '+luc(gp.luc)+'</small></div>':'')
    +'<p class="m-ql-cuoi-so"><span><b>'+g.length+'</b> đang giữ</span><span><b>'+cho.length+'</b> chờ nhận</span><span class="'+(tre.length?'tre':'')+'"><b>'+tre.length+'</b> trễ hạn</span></p>'
    +(g.length||cho.length||xong.length?nhom('Trễ hạn',tre)+nhom('Chờ nhận',cho)+nhom('Đang làm',lam)+nhom('Vừa xong',xong):'<p class="bv-phu">Chưa có việc nào ở chỗ người này.</p>')
    +(d&&n<NAC.length?'<h3>Google Drive đang kẹt ở bước '+(n+1)+'</h3><ol class="m-ql-nac">'+NAC.map((x,i)=>'<li class="'+(i<n?'ok':i===n?'ket':'')+'">'+x[1]+(i<n?'<span class="vh">: xong</span>':i===n?'<span class="vh">: đang kẹt ở đây</span>':'')+'</li>').join('')+'</ol>'
      +(d.luc?'<p class="bv-phu">Máy báo lần cuối '+e(truoc(d.luc))+'.</p>':''):'')}
function veNgan(goc,r,ds){const o=goc.querySelector('#ql-ngan'),x=Q.ngan;
  if(!x){if(!o.hidden){o.hidden=true;goc.querySelector('#ql-mo-nen').hidden=true;const t=Q.ve;Q.ve=null;if(t&&t.isConnected)t.focus({preventScroll:true})}return}
  const v=x.ma&&r.viec.find(y=>y.ma===x.ma),p=x.ng&&r.nguoi.find(y=>y.ten===x.ng);
  if(!v&&!p){Q.ngan=null;return veNgan(goc,r,ds)}
  const moi=o.hidden||Q.doi;Q.doi=false;HM.dat(o.querySelector('#ql-ngan-than'),v?nganViec(v,ds):nganNguoi(p,r,ds));
  o.setAttribute('aria-label',v?'Chi tiết việc':'Chi tiết người');
  /* B73: gỡ hẳn lớp hoạt cảnh vào màn (vo.js gắn 'vao', fill both để lại transform làm ngăn position:fixed trôi theo trang).
     Trước đây tắt bằng CSS :has lúc ngăn mở, nên lúc đóng cả màn chạy lại hoạt cảnh từ mờ 0: trang chính lộ ra như một lớp bóng. */
  if(moi){HM.$('hm-man').classList.remove('vao');o.hidden=false;goc.querySelector('#ql-mo-nen').hidden=false;o.scrollTop=0;o.querySelector('#ql-ngan-t').focus({preventScroll:true})}}
/* ---------- thẻ Tài liệu công ty: số tệp theo loại (công ty đã xếp loại tệp trên Drive của bàn này); bấm loại hay Tìm là mở Tài liệu của tôi đã lọc ---------- */
function veTl(goc,t){const l=HM.td?HM.td.loai(HM.td.dong(t)):[],n=l.reduce((s,x)=>s+x[1],0);
  HM.dat(goc.querySelector('#ql-tl-dem'),n?n+' tệp':'');
  HM.dat(goc.querySelector('#ql-tl'),!l.length?'<li class="bv-phu">Chưa có tài liệu nào được công ty xếp loại. Bỏ file vào Drive là công ty tự lấy và xếp.</li>'
    :l.map(x=>'<li><button type="button" class="dna-nut" data-lam="ql-tl" data-loai="'+QE(x[0])+'">'+QE(x[0])+' <b>'+x[1]+'</b></button></li>').join(''))}
/* ---------- B140: thẻ Repo hot tuần, chỉ bàn người duyệt (máy chủ chỉ gửi repo_hot cho bàn đó); bấm Đưa cho worker là máy chủ ghi một đề xuất việc, không cài gì ---------- */
function veRh(goc,r){const x=r.repo_hot,k=goc.querySelector('#ql-k-rh');k.hidden=!x;if(!x)return;const ds=x.ds||[];
  HM.dat(goc.querySelector('#ql-rh-dem'),ds.length&&x.luc?'Tìm lúc '+luc(x.luc):'');
  HM.dat(goc.querySelector('#ql-rh'),!ds.length?'<li class="bv-phu">Chưa có bản tin. Máy chủ tìm mỗi Chủ nhật lúc 20:17.</li>'
    :ds.map((p,i)=>'<li class="m-ql-rh-mot"><div class="m-ql-rh-dau"><a href="'+QE(/^https:\/\/github\.com\//.test(p.link||'')?p.link:'#')+'" target="_blank" rel="noopener noreferrer">'+QE(p.ten)+'</a><span class="bv-phu">'+(+p.sao||0)+' sao</span></div>'
      +'<dl><dt>Repo này là gì</dt><dd>'+QE(p.la||'')+'</dd><dt>Tác dụng</dt><dd>'+QE(p.tac_dung||'')+'</dd><dt>Làm được gì cho công ty</dt><dd>'+QE(p.cong_ty||'')+'</dd></dl>'
      +(p.dua?'<span class="bv-phu">Đã đưa cho worker ngày '+ngayD(p.dua)+'.</span>'
        :'<button type="button" class="dna-nut hm-nut-chinh" data-lam="ql-rh" data-so="'+(i+1)+'" data-khoa="ql:rh:'+(i+1)+'">Đưa cho worker</button>')+'</li>').join(''))}
/* ---------- vẽ cả màn ---------- */
function ve(goc,t){const r=ql(t),ds=QV.ds(t)||{};
  HM.dat(goc.querySelector('#ql-tat'),QV.ds(t)&&!ds.quan_ly&&!QV.laQL(t)?'<p class="bv-canh">Chỉ người quản lý xem được màn này.</p>':!r?QV.dangLay(t):'');
  goc.querySelector('#ql-than').hidden=!r;if(!r)return;
  veSo(goc,r);veTl(goc,t);veRh(goc,r);veCan(goc,r,t,ds);veBanDo(goc,r);veNguoi(goc,r);veViec(goc,r,ds);veCuoi(goc,r,ds);veNgan(goc,r,ds);
  Q.vao=true}
/* gửi một thao tác (B65 giao_bam), rồi hỏi lại bảng ngay để số liệu đổi theo */
async function bam(nut,api){const ma=nut.dataset.ma,l=nut.dataset.ql,t=api.ban(),r=ql(t)||{viec:[]},ds=QV.ds(t)||{},v=r.viec.find(x=>x.ma===ma);
  if(!v)return HM.bao('Việc này không còn trong danh sách.',true);
  const B=(lenh,d,ok)=>QV.gui(nut,'giao_bam',Object.assign({ma,lenh,id:QV.id()},d||{}),ok).then(j=>{if(j)HM.api.lam('giao-viec',{loai:'giao_ql',d:{}}).then(()=>api.hoiNgay());return j});
  let k;
  switch(l){
    case'nhac':k=await QV.hop('Nhắc '+ai(v)+' làm việc “'+HM.ngan(v.ten,60)+'”. Họ thấy lời nhắc ngay trên việc của mình.',{ly:{nhan:'Lời nhắc (không bắt buộc)'},nut:'Gửi lời nhắc'});
      return k&&B('nhac',{chu:k.ly},'Đã nhắc '+ai(v)+'.');
    case'han':k=await QV.hop('Đổi hạn việc “'+HM.ngan(v.ten,60)+'”. Người làm được báo đọc lại.',{ngay:{nhan:'Hạn mới',gt:v.han},nut:'Lưu hạn'});
      return k&&B('sua',{han:k.han},k.han?'Đã đổi hạn sang '+ngayD(k.han)+'.':'Đã bỏ hạn.');
    case'gap':return B('uu_tien',{muc:v.uu_tien==='gap'?'':'gap'},v.uu_tien==='gap'?'Đã bỏ gấp.':'Đã đặt gấp. Việc lên đầu danh sách của người làm.');
    case'huy':k=await QV.hop('Huỷ việc “'+HM.ngan(v.ten,60)+'”? File đã nộp vẫn giữ.',{ly:{nhan:'Lý do',can:1},nut:'Huỷ việc'});return k&&B('huy',{ly_do:k.ly},'Đã huỷ việc.');
    case'giao-lai':{const ng=(ds.nguoi||[]).filter(x=>x.co_ban&&x.ten!==ds.ten&&x.ten!==v.den).map(x=>x.ten);if(!ng.length)return HM.bao('Chưa có ai khác có Bàn Việc để giao lại.',true);
      k=await QV.hop('Giao lại việc “'+HM.ngan(v.ten,60)+'” cho ai? Người đang giữ thôi giữ việc này.',{chon:{nhan:'Giao cho',ds:ng.map(n=>[n,n])},nut:'Giao lại'});
      return k&&B('giao_lai',{cho:k.chon},'Đã giao lại cho '+k.chon+'.')}
  }}
HM.dangKy({ten:'quan-ly',nhan:'Quản lý',them:true,thu:14,duoc:t=>QV.laQL(t),
  mount(goc,api){Object.assign(Q,{nguoi:'',loai:'',khi:'',tre:false,xong:false,tim:'',them:false,ngay:0,ngan:null,ve:null,doi:false,cu:{},so:{},vao:false});document.body.classList.add('bao-goc');
    Q.D={pos:[],nut:[],tia:[],lech:[],loe:{},tieu:-1,muc:(navigator.hardwareConcurrency||4)<=2?1:3,chu:[],ban:[]};
    /* B73: mỗi khối một thẻ có viền, nền, tên ở góc trái và số đếm hay hành động ở góc phải; #ql-than là lưới 12 cột (quan-ly.css) */
    const khoi=(id,tid,mau,ten,o_goc,than,them)=>'<section class="m-ql-khoi" id="'+id+'" aria-labelledby="'+tid+'" style="--mau:var(--dna-'+mau+')"'+(them||'')+'><div class="m-ql-khoi-dau"><h2 class="dna-nhan" id="'+tid+'">'+ten+'</h2><div class="m-ql-khoi-goc">'+o_goc+'</div></div>'+than+'</section>';
    goc.innerHTML='<div class="bd m-chinh m-ql" id="bd"><div id="ql-tat"></div>'
      +'<div id="ql-than" hidden><ul class="m-ql-sos" id="ql-so" aria-label="Tình hình hôm nay"></ul>'
      +khoi('ql-k-tl','ql-tl-t','p6','Tài liệu công ty','<span class="bv-phu" id="ql-tl-dem"></span>',
        '<form class="m-ql-tl-f" id="ql-tl-f" role="search"><input class="bv-o" type="search" name="q" maxlength="120" autocomplete="off" aria-label="Tìm tài liệu công ty" placeholder="Ví dụ: giay phep kinh doanh, hop dong">'
        +'<button type="submit" class="dna-nut hm-nut-chinh">Tìm</button></form><ul class="m-ql-tl" id="ql-tl" aria-label="Số tệp theo loại"></ul>')
      +khoi('ql-k-rh','ql-rh-t','p5','Repo hot tuần','<span class="bv-phu" id="ql-rh-dem"></span>','<ul class="m-ql-rh" id="ql-rh" aria-label="Repo hot tuần này"></ul>',' hidden')
      +khoi('ql-k-can','ql-can-t','p3','Cần bạn quyết','<span class="bv-phu" id="ql-can-dem"></span>','<div id="ql-can"></div>')
      +'<div class="bd-sao-o m-ql-sao"><div class="bd-zoom"><canvas id="bd-hat" aria-hidden="true"></canvas>'
        +'<svg id="bd-sao" viewBox="0 0 '+K.W+' '+K.H+'" role="img" aria-label="Bản đồ người: công ty ở giữa, mỗi người một vòng tròn. Vòng to là giữ nhiều việc, vòng đỏ là có việc trễ hạn, vòng sáng là máy đang mở."></svg>'
        +'<div id="ql-nhan"></div></div></div>'
      +khoi('ql-k-ng','ql-ng-t','p7','Từng người','<span class="bv-phu" id="ql-ng-dem"></span>','<div id="ql-ng"></div>')
      +khoi('ql-k-viec','ql-viec-t','p4','Việc','<span class="bv-phu" id="ql-dem" aria-live="polite"></span><span id="ql-viec-nut"></span>',
        '<div class="m-ql-loc"><label class="m-ql-tim"><span class="vh">Tìm việc theo tên việc, khách hay người</span><input class="bv-o" type="search" id="ql-tim" maxlength="80" placeholder="Tìm tên việc, khách, người" autocomplete="off"></label><div class="m-ql-chips" id="ql-chip"></div></div>'
        +'<div id="ql-bang"></div>')
      +khoi('ql-cuoi','ql-cuoi-t','p2','Tóm tắt cuối ngày','<span id="ql-cuoi-goc"></span>','<div id="ql-cuoi-than"></div>',' hidden')
      +'</div><div class="m-ql-nen" id="ql-mo-nen" data-lam="ql-dong" hidden></div>'
      +'<aside class="m-ql-ngan" id="ql-ngan" role="dialog" aria-modal="false" hidden><button type="button" class="dna-nut m-ql-dong" data-lam="ql-dong">Đóng</button><div id="ql-ngan-than"></div></aside></div>';
    const v=()=>ve(goc,api.ban());
    Q.canh=HM.bv.canh(goc,Q.D,K);
    const cuon=id=>{const o=goc.querySelector(id);if(o)o.scrollIntoView({behavior:HM.$('bv').classList.contains('tinh')?'auto':'smooth',block:'start'})};
    const mo=b=>{if(!Q.ngan)Q.ve=b;Q.doi=true;Q.ngan=b.dataset.ma?{ma:b.dataset.ma}:{ng:b.dataset.ng};v()};
    HM.bam(goc,{'ql-so':b=>{const k=b.dataset.k;if(k==='can')return cuon('#ql-k-can');Object.assign(Q,{tre:k==='tre',khi:'',nguoi:'',loai:'',xong:false});v();cuon('#ql-k-viec')},
      'ql-them':()=>{Q.them=!Q.them;v()},'ql-mo':mo,'ql-xem-viec':b=>{Object.assign(Q,{nguoi:b.dataset.ng,tre:false,khi:'',loai:'',tim:'',ngan:null});goc.querySelector('#ql-tim').value='';v();cuon('#ql-k-viec')},'ql-dong':()=>{Q.ngan=null;v()},
      'ql-chip':b=>{const k=b.dataset.k,g=b.dataset.v;if(k==='tre'||k==='xong')Q[k]=!Q[k];else if(k==='khi')Q.khi=Q.khi===g?'':g;else Q[k]=g;v()},
      'ql-tl':b=>HM.dh.mo('tai-lieu-cua-toi','loai:'+b.dataset.loai),
      'ql-rh':b=>QV.gui(b,'giao_bam',{them:'repo_hot',so:+b.dataset.so,id:QV.id()},'Đã tạo đề xuất việc cho worker. Chưa cài gì.')
        .then(j=>{if(j)HM.api.lam('giao-viec',{loai:'giao_ql',d:{}}).then(()=>api.hoiNgay())}),
      ql:b=>bam(b,api)});
    goc.querySelector('#ql-tl-f').addEventListener('submit',e=>{e.preventDefault();const q=e.target.q.value.trim();HM.dh.mo('tai-lieu-cua-toi',q?'tim:'+q:'lich-su')});
    goc.querySelector('#ql-tim').addEventListener('input',e=>{Q.tim=e.target.value.trim();v()});
    goc.querySelector('#ql-than').addEventListener('change',e=>{const s=e.target.closest('select.m-ql-chon');if(!s)return;const k=s.dataset.k;Q[k]=k==='ngay'?+s.value:s.value;v()});      /* hộp chọn người, loại việc, ngày tóm tắt */
    /* bấm vòng người trên bản đồ là mở ngăn của người đó (bàn phím: thẻ người ngay dưới làm cùng việc) */
    goc.querySelector('.m-ql-sao').addEventListener('click',e=>{const n=e.target.closest('.bd-nut,.m-ql-nhan'),r=ql(api.ban());if(!n||!r)return;const p=r.nguoi[+n.dataset.i];
      if(p){if(!Q.ngan)Q.ve=goc.querySelector('[data-lam="ql-mo"][data-ng="'+CSS.escape(p.ten)+'"]');Q.doi=true;Q.ngan={ng:p.ten};v()}});
    this.esc=e=>{if(e.key==='Escape'&&Q.ngan&&!document.querySelector('dialog[open]')){e.preventDefault();Q.ngan=null;v()}};
    document.addEventListener('keydown',this.esc,true);      /* pha bắt: chạy trước Esc của vỏ (về trang chính), nếu không Esc đóng luôn cả màn */
    this.co=()=>{const r=ql(api.ban());if(r)HM.bv.datNhan(goc,K,i=>nhanVt(r,i))};
    addEventListener('resize',this.co);
    HM.api.lam('giao-viec',{loai:'giao_ql',d:{}}).then(()=>api.hoiNgay());      /* mở màn là lấy số mới, không chờ lượt 15 giây */
    this.bo=api.nghe(s=>ve(goc,(s&&s.tram)||{}))},
  unmount(){document.body.classList.remove('bao-goc');this.bo&&this.bo();document.removeEventListener('keydown',this.esc,true);removeEventListener('resize',this.co);Q.canh&&Q.canh.huy()}
});
