/* ================= man/cai-dat.js: màn "Chuẩn bị máy", bắt buộc trước trang chính (B47) =================
   Bàn Việc trên máy tự kiểm hai thứ và soạn sẵn câu chữ: Google Drive (tram.lo_drive) và trợ lý (tram.claude). Màn này chỉ vẽ lại đúng câu đó,
   kể cả câu báo máy đang đăng nhập Drive bằng tài khoản không phải của công ty. Còn bước nào chưa xong thì màn thay trang chính: không có lối
   đi tắt, chỉ có "Kiểm tra lại". Máy chưa báo một trong hai trạng thái (bản Bàn Việc cũ) thì không chặn vì bước đó.
   Trợ lý đang nghỉ, chưa kiểm được (mất mạng) hay máy không cài được trợ lý thì không chặn: người dùng không tự sửa được, khoá họ ngoài cửa là vô ích.
   Vẽ như trang chính (cùng bộ vẽ HM.cd, cùng cảnh HM.bv.canh): lõi là bàn của bạn, mỗi bước là một vòng tròn; bước chưa xong thì vòng vàng
   đang nháy, xong thì vòng sáng xanh có dấu ✓ và một loạt hạt chạy về lõi. Mỗi dòng kiểm của bước là một tia. Hai vòng xanh hết thì trang chính mở.
   Hai khối và các nút của chúng dùng lại ở màn Máy này (HM.bv.cai). */
const LOP={xong:'ok',dang:'cho',cho:'cho',loi:'loi'};
const NUT_TL={'thu-lai':'Thử cài lại','dang-nhap':'Đăng nhập trợ lý','nhan-dieu-hanh':'Nhờ người điều hành giúp'};
const xongDrive=d=>!d||d.tt==='san-sang';
const xongTL=c=>!c||!c.buoc||['san-sang','tro-ly-nghi','chua-kiem-duoc','khong-ho-tro'].indexOf(c.buoc)>=0;
const nut=(cong,x,chinh)=>x&&x.lenh&&x.nhan?'<button type="button" class="dna-nut'+(chinh?' hm-nut-chinh':'')+'" data-lam="cai" data-cong="'+cong+'" data-lenh="'+HM.esc(x.lenh)+'">'+HM.esc(x.nhan)+'</button>':'';
const dau=(xong,ten)=>'<span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">'+ten+'</h2><em>'+(xong?'Đã xong':'Chưa xong')+'</em></span>';
const CHUA='<p class="bv-phu">Máy này chưa báo bước này: bạn không phải làm gì.</p>';
/* hai bước: {xong, ten, trong (HTML trong thẻ), tia (mỗi dòng kiểm một tia), co (máy có báo bước này)} */
const buoc=t=>{const d=t.lo_drive,c=t.claude,xd=xongDrive(d),xc=xongTL(c),dong=d?(d.dong||[]).filter(x=>x&&(x.ten||x.cau)):[];
  return[{co:!!d,xong:xd,ten:'Bước 1 · Google Drive',tia:dong.map(x=>({lop:LOP[x.tt]||'tat',r:3.2,ten:x.ten||''})),
      trong:d?'<ul class="m-cai-ds">'+dong.map(x=>'<li><i class="dna-cham '+(LOP[x.tt]||'')+(x.tt==='dang'?' chay':'')+'" aria-hidden="true"></i><span><b>'+HM.esc(x.ten||'')+'</b>'
        +(x.cau?'<small>'+HM.esc(HM.loiDoc(x.cau))+'</small>':'')+'</span></li>').join('')+'</ul>'+(xd?'':'<div class="bv-hang">'+nut('lo-drive',d.nut,true)+nut('lo-drive',d.nut_phu)+'</div>'):CHUA},
    {co:!!c,xong:xc,ten:'Bước 2 · Trợ lý',tia:c&&c.buoc?[{lop:xc?'ok':c.buoc==='loi-cai'?'loi':'cho',r:3.2,ten:'Trợ lý'}]:[],
      trong:c?(c.cau?'<p>'+HM.esc(HM.loiDoc(c.cau))+'</p>':'')+(c.nhac?'<p class="bv-phu">'+HM.esc(HM.loiDoc(c.nhac))+'</p>':'')
        +'<div class="bv-hang">'+(Array.isArray(c.nut)?c.nut:[]).filter(l=>NUT_TL[l]).map((l,i)=>nut('claude',{lenh:l,nhan:NUT_TL[l]},!xc&&i===0)).join('')+'</div>':CHUA}]};
HM.bv.cai={
  xong:t=>xongDrive(t.lo_drive)&&xongTL(t.claude),
  /* hai khối xếp dọc (màn Máy này): chỉ bước máy có báo */
  ve:t=>buoc(t).filter(b=>b.co).map(b=>'<section class="dna-the bd-pb" style="--mau:var(--dna-'+(b.xong?'ok':'cho')+')">'+dau(b.xong,b.ten)+b.trong+'</section>').join('')
    ||'<p class="hm-rong">Máy này chưa báo tình trạng Drive và trợ lý: chưa có gì phải làm.</p>',
  /* việc của các nút: lệnh là lệnh Bàn Việc trên máy tự kể ra; Kiểm tra lại thì nhờ máy dò lại Drive (khi máy cho phép) rồi hỏi lại trạng thái */
  lam:{cai:b=>HM.lam(b,b.dataset.cong==='claude'?'claude':'lo-drive',{lenh:b.dataset.lenh}),
    'kiem-lai':async b=>{const d=HM.api.ban().lo_drive;b.disabled=true;if(d&&d.thu_lai)await HM.api.lam('lo-drive',{lenh:'thu-lai'});else await HM.api.hoiNgay();if(b.isConnected)b.disabled=false;HM.bao('Đã kiểm tra lại.')}}
};
/* ---------- màn chặn: bản đồ hai vòng ---------- */
const K={W:660,H:460,CX:330,CY:214},VT=[{x:150,y:214,ten:'1 · GOOGLE DRIVE'},{x:510,y:214,ten:'2 · TRỢ LÝ'}];
const G={goc:null,canh:null,truoc:null,khiDoi:null,D:{pos:VT.map(v=>[v.x,v.y]),nut:[],tia:[],lech:[],loe:{},tieu:-1,muc:(navigator.hardwareConcurrency||4)<=2?1:3,chu:[],ban:[]}};
const mau=x=>'var(--dna-'+(x?'ok':'cho')+')',vt=i=>i<0?{x:K.CX,y:K.CY+82}:{x:VT[i].x,y:VT[i].y+40};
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
  HM.bv.datNhan(g,K,vt);G.canh.chay()}
const THE=(i,phia)=>'<ul class="bd-cot '+phia+'"><li id="cd-the'+i+'" data-i="'+i+'"><section class="dna-the bd-pb"></section><span class="bd-ten" aria-hidden="true"><i></i></span></li></ul>';
HM.dangKy({ten:'cai-dat',nhan:'Chuẩn bị máy',uu:3,
  chan:t=>!HM.bv.cai.xong(t),
  mount(goc,api){G.goc=goc;G.truoc=null;
    goc.innerHTML='<div class="bd m-chinh m-cai" id="bd"><header class="m-chinh-dau"><h1 tabindex="-1">Chuẩn bị máy trước khi làm việc</h1>'
      +'<p class="bv-phu">Hai vòng dưới đây sáng xanh hết thì Bàn Việc mới mở. Làm xong một bước thì bấm Kiểm tra lại.</p>'
      +'<button type="button" class="dna-nut" data-lam="kiem-lai">Kiểm tra lại</button></header>'
      +'<div class="bd-giua">'+THE(0,'trai')
        +'<div class="bd-sao-o"><div class="bd-zoom"><canvas id="bd-hat" aria-hidden="true"></canvas>'
          +'<svg id="bd-sao" viewBox="0 0 '+K.W+' '+K.H+'" role="img" aria-label="Hai bước chuẩn bị máy: Google Drive và trợ lý. Vòng nào xanh là bước đó đã xong."></svg>'
          +VT.map((v,i)=>'<span class="m-chinh-nhan" data-i="'+i+'" aria-hidden="true">'+v.ten+'</span>').join('')+'<span class="m-chinh-nhan tam" data-i="-1" id="cd-ten" aria-hidden="true"></span></div></div>'
        +THE(1,'phai')+'</div></div>';
    G.canh=HM.bv.canh(goc,G.D,K);HM.bam(goc,HM.bv.cai.lam);
    G.khiDoi=()=>{HM.bv.datNhan(goc,K,vt);G.canh.chay()};addEventListener('resize',G.khiDoi);document.addEventListener('visibilitychange',G.khiDoi);
    this.bo=api.nghe(veCai);
  },
  unmount(){this.bo&&this.bo();removeEventListener('resize',G.khiDoi);document.removeEventListener('visibilitychange',G.khiDoi);if(G.canh)G.canh.huy();G.canh=null;G.goc=null},
  tiep(){if(G.canh)G.canh.chay()}
});
