/* ================= man/cai-dat.js: màn "Chuẩn bị máy", bắt buộc trước trang chính (B47) =================
   Bàn Việc trên máy tự kiểm hai thứ và soạn sẵn câu chữ: Google Drive (tram.lo_drive) và trợ lý (tram.claude). Màn này chỉ vẽ lại đúng câu đó,
   kể cả câu báo máy đang đăng nhập Drive bằng tài khoản không phải của công ty. Còn bước nào chưa xong thì màn thay trang chính: không có lối
   đi tắt. B53: người dùng không phải bấm "Kiểm tra lại": trang hỏi máy dày hơn (api.nhip) và máy tự kiểm lại vài giây một lần khi màn này đang mở
   (tram.lo_drive.cho_trang); bước nào xong thì vòng sáng xanh có dấu ✓ ngay, xong cả hai thì có lời chào ngắn rồi trang chính mở. Mỗi bước đang chờ
   có một hình chỉ đúng chỗ phải bấm (HINH). Máy chưa báo một trong hai trạng thái (bản Bàn Việc cũ) thì không chặn vì bước đó.
   Trợ lý đang nghỉ, chưa kiểm được (mất mạng) hay máy không cài được trợ lý thì không chặn: người dùng không tự sửa được, khoá họ ngoài cửa là vô ích.
   Vẽ như trang chính (cùng bộ vẽ HM.cd, cùng cảnh HM.bv.canh): lõi là bàn của bạn, mỗi bước là một vòng tròn; bước chưa xong thì vòng vàng
   đang nháy, xong thì vòng sáng xanh có dấu ✓ và một loạt hạt chạy về lõi. Mỗi dòng kiểm của bước là một tia. Hai vòng xanh hết thì trang chính mở.
   B56: chữ "Xem hướng dẫn" ở đầu màn mở mục Lần đầu dùng của màn Hướng dẫn (màn duy nhất mở được khi đang bị chặn).
   Hai khối và các nút của chúng dùng lại ở màn Máy này (HM.bv.cai). */
const LOP={xong:'ok',dang:'cho',cho:'cho',loi:'loi'};
const NUT_TL={'thu-lai':'Thử cài lại','dang-nhap':'Đăng nhập trợ lý','nhan-dieu-hanh':'Nhờ người điều hành giúp'};
const xongDrive=d=>!d||d.tt==='san-sang';
const xongThu=b=>!b||!!b.xong;      /* B63: bước 3 Thử bỏ 1 file; máy chưa báo thì không chặn */
const xongTL=c=>!c||!c.buoc||['san-sang','tro-ly-nghi','chua-kiem-duoc','khong-ho-tro'].indexOf(c.buoc)>=0;
const nut=(cong,x,chinh)=>x&&x.lenh&&x.nhan?'<button type="button" class="dna-nut'+(chinh?' hm-nut-chinh':'')+'" data-lam="cai" data-cong="'+cong+'" data-lenh="'+HM.esc(x.lenh)+'">'+HM.esc(x.nhan)+'</button>':'';
const dau=(xong,ten)=>'<span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">'+ten+'</h2><em>'+(xong?'Đã xong':'Chưa xong')+'</em></span>';
/* B53: câu của máy gọi trợ lý bằng tên sản phẩm ("Bấm Đăng nhập Claude") trong khi nút trên trang ghi "Đăng nhập trợ lý": đổi cho khớp chữ trên nút */
const loiTL=s=>HM.loiDoc(s).replace(/([.:!?]\s+)?Claude(?: Code)?/g,(m,d,i)=>d?d+'Trợ lý':i?'trợ lý':'Trợ lý');
const CHUA='<p class="bv-phu">Máy này chưa báo bước này: bạn không phải làm gì.</p>';
/* B53: hình chỉ chỗ bấm: một cửa sổ vẽ gọn, chỗ phải bấm có vòng nháy, dưới là một câu. Chọn theo trạng thái máy tự kể (nút máy đưa ra), không đoán thêm */
const CUA=(trong,x,y)=>'<svg viewBox="0 0 300 120" aria-hidden="true"><rect class="k" x="1" y="1" width="298" height="118" rx="8"/><path class="k" d="M1 22h298"/><circle class="c" cx="14" cy="12" r="3"/><circle class="c" cx="26" cy="12" r="3"/>'
  +trong+'<circle class="dich" cx="'+x+'" cy="'+y+'" r="16"/></svg>';
const HINH={
  'dang-nhap':[CUA('<text x="150" y="56" text-anchor="middle">Google Drive</text><rect class="n" x="88" y="70" width="124" height="30" rx="15"/><text class="tn" x="150" y="90" text-anchor="middle">Đăng nhập</text>',150,85),
    'Cửa sổ Google Drive hiện ra: bấm nút Đăng nhập rồi chọn email công ty cấp cho bạn.'],
  'tai-khoan':[CUA('<text x="16" y="47">Drive</text><rect class="m" x="70" y="34" width="150" height="18" rx="9"/><circle class="n" cx="274" cy="43" r="11"/><path class="k" d="M16 72h200M16 88h160M16 104h180"/>',274,43),
    'Đổi tài khoản: bấm ảnh đại diện ở góc phải trên của Google Drive rồi chọn email công ty cấp cho bạn.'],
  'loi-tat':[CUA('<text class="tn" x="16" y="46">Tên thư mục ▾</text><rect class="m" x="16" y="56" width="176" height="56" rx="6"/><text x="26" y="77">Sắp xếp ›</text><text x="26" y="101">Thêm lối tắt vào Drive</text>',64,42),
    'Trên trang vừa mở: bấm tên thư mục ở đầu trang, chọn Sắp xếp, rồi Thêm lối tắt vào Drive.'],
  'uac':[CUA('<text x="16" y="50">Nhà phát hành: Google LLC</text><rect class="n" x="140" y="76" width="64" height="30" rx="4"/><text class="tn" x="172" y="96" text-anchor="middle">Có</text><rect class="m" x="216" y="76" width="68" height="30" rx="4"/><text x="250" y="96" text-anchor="middle">Không</text>',172,91),
    'Windows hỏi quyền cài: thấy dòng Google LLC thì bấm Có.'],
  'cho-phep':[CUA('<text x="150" y="52" text-anchor="middle">Cho phép trợ lý làm việc?</text><rect class="n" x="96" y="68" width="108" height="32" rx="6"/><text class="tn" x="150" y="89" text-anchor="middle">Authorize</text>',150,84),
    'Trình duyệt mở trang đăng nhập: đăng nhập xong thì bấm nút Authorize (nghĩa là Cho phép).']};
const hinh=k=>HINH[k]?'<figure class="m-cai-hinh">'+HINH[k][0]+'<figcaption>'+HINH[k][1]+'</figcaption></figure>':'';
const hinhDrive=d=>d.buoc==='cho-uac'?'uac':!d.nut?'':d.nut.lenh==='mo-trang-ban'?'loi-tat':d.nut.lenh!=='mo-google-drive'?'':(d.dong||[]).some(x=>x&&x.tt==='loi')||/tai-khoan/.test(d.buoc)?'tai-khoan':'dang-nhap';
/* hai bước: {xong, ten, trong (HTML trong thẻ), tia (mỗi dòng kiểm một tia), co (máy có báo bước này)} */
const buoc=t=>{const d=t.lo_drive,c=t.claude,xd=xongDrive(d),xc=xongTL(c),dong=d?(d.dong||[]).filter(x=>x&&(x.ten||x.cau)):[];
  return[{co:!!d,xong:xd,ten:'Bước 1 · Google Drive',tia:dong.map(x=>({lop:LOP[x.tt]||'tat',r:3.2,ten:x.ten||''})),
      trong:d?'<ul class="m-cai-ds">'+dong.map(x=>'<li><i class="dna-cham '+(LOP[x.tt]||'')+(x.tt==='dang'?' chay':'')+'" aria-hidden="true"></i><span><b>'+HM.esc(x.ten||'')+'</b>'
        +(x.cau?'<small>'+HM.esc(HM.loiDoc(x.cau))+'</small>':'')+'</span></li>').join('')+'</ul>'+(d.thay&&!xd?'<p class="bv-phu m-cai-thay">'+HM.esc(d.thay)+'</p>':'')+(xd?'':hinh(hinhDrive(d))+'<div class="bv-hang">'+nut('lo-drive',d.nut,true)+nut('lo-drive',d.nut_phu)+'</div>'):CHUA},
    {co:!!c,xong:xc,ten:'Bước 2 · Trợ lý',tia:c&&c.buoc?[{lop:xc?'ok':c.buoc==='loi-cai'?'loi':'cho',r:3.2,ten:'Trợ lý'}]:[],
      trong:c?(c.cau?'<p>'+HM.esc(loiTL(c.cau))+'</p>':'')+(c.nhac?'<p class="bv-phu">'+HM.esc(loiTL(c.nhac))+'</p>':'')
        +(!xc&&Array.isArray(c.nut)&&c.nut.indexOf('dang-nhap')>=0?hinh('cho-phep'):'')+'<div class="bv-hang">'+(Array.isArray(c.nut)?c.nut:[]).filter(l=>NUT_TL[l]).map((l,i)=>nut('claude',{lenh:l,nhan:NUT_TL[l]},!xc&&i===0)).join('')+'</div>':CHUA},
    /* B63: bước 3: bỏ thử một file tới công ty (tệp thử Bàn Việc tạo sẵn); chặng thật Đã lên Drive → Công ty đã nhận */
    (b=>({co:!!b,xong:xongThu(b),ten:'Bước 3 · Thử bỏ 1 file',tia:b?[{lop:b.xong?'ok':b.chang==='drive'?'cho':'tat',r:3.2,ten:'Thử bỏ 1 file'}]:[],
      trong:b?'<p>'+HM.esc(HM.loiDoc(b.cau||''))+'</p><p class="m-chinh-buoc">'+['Đã lên Drive','Công ty đã nhận'].map((x,i)=>{const ok=b.xong||i===0&&b.chang==='drive';
          return'<span class="'+(ok?'bv-tot':'bv-phu')+'">'+(ok?'✓ ':'')+x+'</span>'}).join('<span aria-hidden="true"> → </span>')+'</p>'
        +'<div class="bv-hang">'+nut('lo-drive',b.nut,true)+'</div>':CHUA}))(t.thu_bo)]};
HM.bv.cai={
  xong:t=>xongDrive(t.lo_drive)&&xongTL(t.claude)&&xongThu(t.thu_bo),
  /* B88: ba bước thành một thanh tiến trình ngang (màn Máy này); bước máy chưa báo thì để xám */
  tien:t=>HM.tp.buoc(buoc(t).map((b,i)=>({chu:['Google Drive','Trợ lý','Thử bỏ file'][i],tt:!b.co?'':b.xong?'xong':'dang',phu:!b.co?'Máy chưa báo':b.xong?'Đã xong':'Chưa xong'})),'Ba bước chuẩn bị máy'),
  /* hai khối xếp dọc (màn Máy này): chỉ bước máy có báo */
  ve:t=>buoc(t).filter(b=>b.co).map(b=>'<section class="dna-the bd-pb" style="--mau:var(--dna-'+(b.xong?'ok':'cho')+')">'+dau(b.xong,b.ten)+b.trong+'</section>').join('')
    ||'<p class="hm-rong">Máy này chưa báo tình trạng Drive và trợ lý: chưa có gì phải làm.</p>',
  /* việc của các nút: lệnh là lệnh Bàn Việc trên máy tự kể ra; Kiểm tra lại thì nhờ máy dò lại Drive (khi máy cho phép) rồi hỏi lại trạng thái */
  lam:{cai:b=>HM.lam(b,b.dataset.cong==='claude'?'claude':'lo-drive',{lenh:b.dataset.lenh},'Bàn Việc đã nhận. Bước nào xong thì tự sáng xanh, bạn không phải bấm gì thêm.'),
    /* B63: kẹt quá 5 phút: gửi tình trạng máy cho người điều hành (chẩn đoán đầy đủ đã ở hộp thư) */
    'goi-dh':b=>HM.lam(b,'lo-drive',{lenh:'goi-dieu-hanh'},'Đã gửi tình trạng máy cho người điều hành. Họ sẽ xem và giúp bạn.'),
    'kiem-lai':async b=>{const d=HM.api.ban().lo_drive;b.disabled=true;b.classList.add('dang-lam');if(d&&d.thu_lai)await HM.api.lam('lo-drive',{lenh:'thu-lai'});else await HM.api.hoiNgay();
      b.classList.remove('dang-lam');if(b.isConnected)b.disabled=false;HM.bao('Đã kiểm tra lại.')}}
};
/* ---------- B69: thẻ một lần bấm ----------
   Máy báo tram.lo_drive.mot_buoc (bước chờ lối tắt, Drive đúng tài khoản) thì thẻ tự hiện giữa màn hình, không phải tìm: một câu, một nút lớn
   mở thẳng trang thư mục trên Drive web (máy kèm authuser là Gmail đăng ký). Ba khung hình chỉ đúng chỗ bấm của Google Drive, chữ Việt kèm
   chữ Anh, sáng lần lượt (tắt hiệu ứng thì cả ba đứng yên). Máy tự kiểm 3 giây một lần; thấy thư mục thì thẻ báo Xong rồi tự đóng. */
const KHUNG=(i,trong,x,y,chu)=>'<g class="f f'+i+'" transform="translate('+(i-1)*178+' 0)"><rect class="k" x="1" y="1" width="170" height="132" rx="8"/><path class="k" d="M1 20h170"/>'
  +'<circle class="c" cx="12" cy="11" r="3"/><circle class="c" cx="23" cy="11" r="3"/><text class="so" x="160" y="15" text-anchor="end">'+i+'</text>'+trong
  +'<circle class="dich" cx="'+x+'" cy="'+y+'" r="15"/><text class="tn" x="86" y="156" text-anchor="middle">'+chu+'</text></g>';
const hinhMot=ten=>'<figure class="m-cai-hinh m-mot-hinh"><svg viewBox="0 0 528 166" role="img" aria-label="Ba chỗ bấm trên trang Google Drive: tên thư mục, Thêm lối tắt, Drive của tôi rồi Thêm.">'
  +KHUNG(1,'<text x="10" y="44">Drive ›</text><rect class="n" x="54" y="30" width="108" height="22" rx="11"/><text class="tn" x="108" y="46" text-anchor="middle">'+HM.esc(String(ten).slice(0,12))+' ▾</text>'
    +'<path class="k" d="M10 74h150M10 92h120M10 110h140"/>',108,41,'Bấm tên thư mục')
  +KHUNG(2,'<rect class="m" x="10" y="28" width="152" height="96" rx="6"/><text x="18" y="48">Sắp xếp ›</text><text x="18" y="64">Organize ›</text>'
    +'<rect class="n" x="14" y="76" width="144" height="40" rx="6"/><text class="tn" x="22" y="93">Thêm lối tắt</text><text x="22" y="109">Add shortcut</text>',86,96,'Thêm lối tắt')
  +KHUNG(3,'<text x="10" y="40">Thêm lối tắt · Add</text><rect class="n" x="10" y="48" width="152" height="36" rx="6"/><text class="tn" x="18" y="63">Drive của tôi</text><text x="18" y="78">My Drive</text>'
    +'<rect class="n" x="96" y="96" width="66" height="28" rx="14"/><text class="tn" x="129" y="114" text-anchor="middle">Thêm</text>',129,110,'Drive của tôi → Thêm')
  +'</svg><figcaption>Không thấy Sắp xếp thì bấm ⋮ ở góc phải trên. Google hỏi đăng nhập thì chọn đúng Gmail công ty cấp.</figcaption></figure>';
function veMot(g,t){const d=t.lo_drive,m=d&&d.mot_buoc,c=g.querySelector('#cd-mot');
  if(m&&!G.motAn){G.motCo=true;
    const h='<h2 id="cd-mot-t">'+HM.esc(m.cau||'')+'</h2><p>'+HM.esc(m.phu||'')+'</p>'+(m.doc?'<p class="bv-canh">'+HM.esc(m.doc)+'</p>':'')
      +nut('lo-drive',m.nut,true)+hinhMot((d&&d.ten_ban)||'')
      +'<p class="bv-phu">Bàn Việc tự kiểm lại 3 giây một lần.'+(m.gmail?' Gmail công ty của bạn: '+HM.esc(m.gmail)+'.':'')+'</p>'
      +'<button type="button" class="bv-lien" data-lam="mot-sau">Để sau</button>';
    if(c&&!c.classList.contains('xong')){HM.dat(c,h);return}
    if(c)c.remove();
    const e=document.createElement('div');e.className='m-mot';e.id='cd-mot';e.setAttribute('role','dialog');e.setAttribute('aria-labelledby','cd-mot-t');
    g.appendChild(e);HM.dat(e,h);const b=e.querySelector('.hm-nut-chinh');if(b)b.focus({preventScroll:true});return}
  if(G.motCo&&c&&xongDrive(d)){G.motCo=false;const n=(t.bo_file&&t.bo_file.cho)||0;c.classList.add('xong');c.setAttribute('role','status');
    HM.dat(c,'<b class="m-mot-ok" aria-hidden="true">✓</b><h2 id="cd-mot-t">Xong</h2><p>Thư mục công ty đã hiện trên máy này.'+(n?' Bàn Việc đang tự bỏ '+n+' file bạn đã thả vào Drive.':'')+'</p>');
    setTimeout(()=>c.remove(),3500);return}
  if(c&&!c.classList.contains('xong'))c.remove()}
/* ---------- màn chặn: bản đồ hai vòng ---------- */
const K={W:660,H:460,CX:330,CY:250},VT=[{x:150,y:250,ten:'1 · GOOGLE DRIVE'},{x:510,y:250,ten:'2 · TRỢ LÝ'},{x:330,y:95,ten:'3 · THỬ BỎ FILE'}];      /* B63: bước 3 ở trên lõi, nhãn đặt bên phải để không đè tia */
const G={goc:null,canh:null,truoc:null,khiDoi:null,chao:0,D:{pos:VT.map(v=>[v.x,v.y]),nut:[],tia:[],lech:[],loe:{},tieu:-1,muc:(navigator.hardwareConcurrency||4)<=2?1:3,chu:[],ban:[]}};
const mau=x=>'var(--dna-'+(x?'ok':'cho')+')',vt=i=>i<0?{x:K.CX,y:K.CY+82}:i===2?{x:VT[i].x+118,y:VT[i].y}:{x:VT[i].x,y:VT[i].y+40};
function veCai(s){const g=G.goc,t=(s&&s.tram)||{},B=buoc(t),$=id=>g.querySelector('#'+id),ten=HM.tenGoi(t);if(!g)return;
  $('cd-ten').textContent=(ten||'Bàn của bạn').toUpperCase();
  let o='<defs><radialGradient id="bd-tam"><stop offset="0" stop-color="#fff" stop-opacity=".85"/><stop offset=".3" stop-color="#ffd9a8" stop-opacity=".28"/><stop offset="1" stop-color="#ff9f43" stop-opacity="0"/></radialGradient></defs><g class="bd-troi">'
    +'<circle cx="'+K.CX+'" cy="'+K.CY+'" r="70" fill="url(#bd-tam)"/>';
  B.forEach((b,i)=>{const v=VT[i];o+=HM.cd.svgNut({i,a:Math.atan2(v.y-K.CY,v.x-K.CX),x:v.x,y:v.y,cx:K.CX,cy:K.CY,mau:mau(b.xong),r:30,dai:1.05,lop:'m-buoc'+(b.xong?' xong':''),tia:b.tia,dong:!b.xong,chu:b.xong?'✓':String(i+1)});
    const li=$('cd-the'+i);li.style.setProperty('--mau',mau(b.xong));HM.dat(li.firstElementChild,dau(b.xong,b.ten)+b.trong);
    g.querySelector('.m-chinh-nhan[data-i="'+i+'"]').style.setProperty('--mau',mau(b.xong))});
  if(HM.dat($('bd-sao'),o+'</g>'))HM.cd.gan(G.D,$('bd-sao'));
  /* một bước vừa xong: hạt chạy từ vòng đó về lõi, thẻ của nó lóe một nhịp */
  const nay=B.map(b=>b.xong);
  if(G.truoc)nay.forEach((x,i)=>{if(x&&!G.truoc[i]){HM.cd.ban(G.D,i,-1,null,16);const li=$('cd-the'+i);li.classList.remove('loe');void li.offsetWidth;li.classList.add('loe')}});
  G.truoc=nay;
  /* B53: xong cả hai (chan() vừa đặt G.chao): lời chào ngắn phủ lên bản đồ, hai loạt hạt về lõi; hết giờ chào thì trang chính mở */
  if(!nay.every(Boolean)){const c=$('cd-chao');if(c)c.remove();G.chao=0}        /* đang chào mà một bước lật lại chưa xong: thôi chào */
  else if(G.chao&&!$('cd-chao')){const c=document.createElement('div');c.className='m-cai-chao';c.id='cd-chao';c.setAttribute('role','status');
    c.innerHTML='<b aria-hidden="true">✓</b><h2>Máy đã sẵn sàng</h2><p>Chào anh/chị'+(ten?' '+HM.esc(ten):'')+'. Bàn Việc đang mở…</p>';g.firstElementChild.appendChild(c);B.forEach((b,i)=>HM.cd.ban(G.D,i,-1,null,16))}
  const gd=$('cd-goi'),ket=!nay.every(Boolean)&&Date.now()-G.mo>=300000;      /* B63: kẹt quá 5 phút thì mới có nút Gọi người điều hành */
  if(ket&&!gd)g.querySelector('.m-chinh-dau .bv-hang').insertAdjacentHTML('beforeend','<button type="button" class="dna-nut" data-lam="goi-dh" id="cd-goi">Gọi người điều hành</button>');
  else if(!ket&&gd)gd.remove();
  veMot(g,t);
  HM.bv.datNhan(g,K,vt);G.canh.chay()}
const LI=i=>'<li id="cd-the'+i+'" data-i="'+i+'"><section class="dna-the bd-pb"></section><span class="bd-ten" aria-hidden="true"><i></i></span></li>',THE=(ds,phia)=>'<ul class="bd-cot '+phia+'">'+ds.map(LI).join('')+'</ul>';
HM.dangKy({ten:'cai-dat',nhan:'Chuẩn bị máy',uu:3,
  /* đang đứng ở màn này mà bước cuối vừa xong: giữ màn thêm 2,6 giây cho lời chào rồi mới nhường trang chính (mở máy đã xong sẵn thì không chào) */
  chan:t=>{const x=HM.bv.cai.xong(t);if(x&&G.goc&&!G.chao&&G.truoc&&G.truoc.indexOf(false)>=0){G.chao=Date.now()+2600;setTimeout(()=>HM.api.hoiNgay(),2700)}return!x||Date.now()<G.chao},
  mount(goc,api){G.goc=goc;G.truoc=null;G.chao=0;G.mo=Date.now();G.motCo=G.motAn=false;if(api.nhip)api.nhip(2500);
    goc.innerHTML='<div class="bd m-chinh m-cai" id="bd"><header class="m-chinh-dau"><h1 tabindex="-1">Chuẩn bị máy trước khi làm việc</h1>'
      +'<p class="bv-phu">Làm lần lượt ba bước, theo hình ở từng bước. Bàn Việc tự kiểm lại sau mỗi vài giây. Bước nào xong thì vòng tròn sáng xanh. Xong cả ba thì trang chính tự mở. Bước cuối là bỏ thử một file tới công ty.</p>'
      +'<div class="bv-hang"><button type="button" class="dna-nut" data-lam="kiem-lai">Kiểm tra lại</button><a class="bv-lien" href="#/man/huong-dan/lan-dau">Xem hướng dẫn</a><a class="bv-lien" href="#/man/huong-dan/bao-mat">Công ty thấy gì ở máy tôi?</a><a class="bv-lien" href="#/man/ky-nang">Thêm kỹ năng của tôi</a></div></header>'
      +'<div class="bd-giua">'+THE([0],'trai')
        +'<div class="bd-sao-o"><div class="bd-zoom"><canvas id="bd-hat" aria-hidden="true"></canvas>'
          +'<svg id="bd-sao" viewBox="0 0 '+K.W+' '+K.H+'" role="img" aria-label="Ba bước chuẩn bị máy: Google Drive, trợ lý, bỏ thử một file. Vòng nào xanh là bước đó đã xong."></svg>'
          +VT.map((v,i)=>'<span class="m-chinh-nhan" data-i="'+i+'" aria-hidden="true">'+v.ten+'</span>').join('')+'<span class="m-chinh-nhan tam" data-i="-1" id="cd-ten" aria-hidden="true"></span></div></div>'
        +THE([1,2],'phai')+'</div></div>';
    G.canh=HM.bv.canh(goc,G.D,K);HM.bam(goc,Object.assign({},HM.bv.cai.lam,{'mot-sau':()=>{G.motAn=true;const c=goc.querySelector('#cd-mot');if(c)c.remove()}}));
    G.khiDoi=()=>{HM.bv.datNhan(goc,K,vt);G.canh.chay()};addEventListener('resize',G.khiDoi);document.addEventListener('visibilitychange',G.khiDoi);
    this.bo=api.nghe(veCai);
  },
  unmount(){this.bo&&this.bo();if(HM.api.nhip)HM.api.nhip(5000);removeEventListener('resize',G.khiDoi);document.removeEventListener('visibilitychange',G.khiDoi);if(G.canh)G.canh.huy();G.canh=null;G.goc=null},
  tiep(){if(G.canh)G.canh.chay()}
});
