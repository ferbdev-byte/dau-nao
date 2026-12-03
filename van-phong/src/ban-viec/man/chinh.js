/* ================= man/chinh.js: trang chính của Bàn Việc = bản đồ của một bàn (B45, cho người ít dùng máy tính) =================
   Cùng ngôn ngữ hình với bản đồ công ty của app Host, vẽ bằng chính bộ vẽ đó (host-moi/chuyen-dong.js, host-moi/ban-do/ban-do.css):
   - Giữa: lõi sáng là bàn của bạn (tên người), đám hạt bay quanh.
   - Ba nút tròn lớn quanh lõi, mỗi nút một việc, một màu, một thẻ bên: Bỏ file vào Drive, Tìm tài liệu, Việc của tôi (số việc nằm trong nút).
     Mỗi tia của nút là một thứ thật: file trên Drive, file đã lấy về, việc được giao. Bấm nút tròn, dòng chữ dưới nút hay thẻ đều làm được việc đó.
   - Phía trên: nút Công ty. Hạt chạy từ lõi lên khi bàn gửi đi (hỏi, tìm), chạy xuống khi công ty trả lời hay giao việc.
   - Cột phải: Cần bạn làm (tối đa ba việc, mỗi việc một câu một nút; không có thì "Hôm nay không có gì cần làm.").
   - Ô Hỏi trợ lý nằm ở thanh trên (vo.html); câu trả lời hiện thành thẻ bên trượt vào từ phải.
   Công ty chỉ lấy file người dùng tự bỏ vào thư mục Drive của họ: trang không có chỗ "gửi file lên".
   Khung dựng một lần khi mở; phần đổi theo trạng thái ghi bằng HM.dat (chỉ ghi khi đổi) nên chữ đang gõ trong ô tìm không mất.
   Một vòng requestAnimationFrame; dừng khi trang ẩn, có màn khác phủ lên hay người dùng tắt hiệu ứng trong nút Thêm. */
const W=660,H=600,CX=330,CY=320;      /* ba nút lớn cân quanh lõi: hai nút trái cách đều trên dưới, nút phải ngang lõi */
const NUT=[{ma:'drive',ten:'Bỏ file vào Drive',mau:'var(--dna-p2)',x:158,y:214,r:30,icon:'tep'},
  {ma:'tim',ten:'Tìm tài liệu',mau:'var(--dna-p6)',x:158,y:426,r:30,icon:'tim'},
  {ma:'viec',ten:'Việc của tôi',mau:'var(--dna-p8)',x:502,y:320,r:30},
  {ma:'cty',ten:'Công ty',mau:'var(--dna-chu2)',x:330,y:64,r:13}];
const C={goc:null,api:null,dh:null,s:null,id:0,ve:0,dung:false,truoc:null,tra:null,hen:0,can:null,khiDoi:null,
  D:{pos:NUT.map(n=>[n.x,n.y]),nut:[],tia:[],lech:[],loe:{},tieu:-1,muc:(navigator.hardwareConcurrency||4)<=2?1:3,chu:[],ban:[]}};
const $=id=>C.goc.querySelector('#'+id);
const GOI=[['truoc','Hôm nay tôi nên làm gì trước?'],['ten','Đặt tên file thế nào cho đúng?'],['de','Để hợp đồng ở thư mục nào?']];
/* câu trả lời cho ba câu gợi ý: lấy từ việc thật của bàn và cách làm của công ty, không gọi AI */
const TRA={
  truoc(t){const c=HM.bv.canLam(t,1)[0],v=HM.bv.viec(t);
    return c?c.cau+' Bấm nút "'+c.nut+'" ở mục Cần bạn làm.':v.mo?'Bạn không phải làm gì thêm. Trợ lý đang lo '+v.mo+' việc được giao; xong sẽ báo ở mục Việc của tôi.':'Hôm nay không có gì cần làm. Có giấy tờ mới thì bỏ vào Drive.'},
  ten:()=>'Đặt tên theo mẫu: loại giấy tờ, tên khách, ngày. Ví dụ HD_KhachA_2026-11-20 là hợp đồng với khách A ngày 20/11/2026. HD là hợp đồng, BG là báo giá, PC là phiếu cân.',
  de:()=>'Đang soạn thì để trong thư mục Đang làm trên Drive của bạn. Soạn xong, cần người xem thì kéo sang Chờ duyệt. Người duyệt xem xong sẽ chuyển sang Đã duyệt.'
};
/* hướng dẫn lần mở đầu: ba bước, mỗi lần một bước, lúc nào cũng có nút Bỏ qua; xem lại được từ màn Trợ giúp */
const BUOC=[['Bỏ file vào Drive','Kéo file vào thư mục Drive của bạn. Hệ thống tự lấy về công ty, bạn không phải gửi đi đâu.'],
  ['Tìm tài liệu','Gõ tên khách hay tên giấy tờ vào ô Tìm tài liệu là ra.'],['Hỏi trợ lý','Gõ câu hỏi vào ô Hỏi trợ lý ở trên cùng, như đang nhắn tin.']];
HM.huongDan=()=>{if(document.querySelector('dialog.bv-hd'))return;const d=document.createElement('dialog');let i=0;d.className='bv-hop bv-hd dna';d.setAttribute('aria-label','Hướng dẫn ba bước');
  const ve=()=>{d.innerHTML='<p class="bv-buoc">Bước '+(i+1)+' trong 3</p><h2>'+HM.esc(BUOC[i][0])+'</h2><p>'+HM.esc(BUOC[i][1])+'</p><div class="bv-hang"><button type="button" class="dna-nut" value="bo">Bỏ qua</button>'
    +'<button type="button" class="dna-nut hm-nut-chinh" value="tiep">'+(i<2?'Tiếp':'Bắt đầu dùng')+'</button></div>';d.querySelector('[value="tiep"]').focus()};
  d.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;if(b.value==='tiep'&&i<2){i++;ve()}else d.close()});
  d.addEventListener('close',()=>{HM.nho.ghi('bv-hd','1');d.remove()});HM.$('bv').appendChild(d);d.showModal();ve()};
/* ---------- khung: dựng một lần ---------- */
const DAU=(i,phai)=>'<span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan" id="c-t'+i+'">'+HM.esc(NUT[i].ten)+'</h2>'+(phai||'')+'</span>';
const THE=(i,trong,phai)=>'<li style="--mau:'+NUT[i].mau+'" data-i="'+i+'"><section class="dna-the bd-pb" aria-labelledby="c-t'+i+'">'+DAU(i,phai)+trong+'</section><span class="bd-ten" aria-hidden="true"><i></i></span></li>';
const NHAN=(i,them)=>'<span class="m-chinh-nhan m-'+NUT[i].ma+'" data-i="'+i+'" data-lam="nut" style="--mau:'+NUT[i].mau+'" aria-hidden="true">'+HM.esc(NUT[i].ten.toUpperCase())+(them||'')+'</span>';
const KHUNG=()=>'<div class="bd m-chinh" id="bd">'
  +'<header class="m-chinh-dau"><h1 id="c-chao">Chào anh/chị</h1><p class="bv-phu">Bấm vào vòng tròn, dòng chữ hay thẻ đều được.</p></header>'
  +'<div id="c-moi"></div>'
  +'<div class="bd-giua">'
    +'<ul class="bd-cot trai">'
      +THE(0,'<p>Hệ thống chỉ lấy file bạn tự bỏ vào đây.</p><button type="button" class="dna-nut hm-nut-chinh" data-lam="mo-drive">Mở Drive của tôi</button><a class="bv-lien" href="#/man/tro-giup/ten-file">Cách đặt tên file</a>')
      +THE(1,'<form class="m-chinh-f" data-f="tim" role="search"><input class="bv-o" id="c-tim-o" name="q" type="text" autocomplete="off" maxlength="300" aria-label="Tìm tài liệu" placeholder="Tên khách hoặc tên giấy tờ">'
        +'<button type="submit" class="dna-nut hm-nut-chinh">Tìm</button></form><p class="bd-pb-mo">Gõ không dấu cũng được.</p>')
    +'</ul>'
    +'<div class="bd-sao-o"><div class="bd-zoom"><canvas id="bd-hat" aria-hidden="true"></canvas>'
      +'<svg id="bd-sao" viewBox="0 0 '+W+' '+H+'" role="img" aria-label="Bản đồ bàn của bạn: bạn ở giữa, ba vòng tròn là ba việc hay làm, phía trên là công ty"></svg>'
      +NHAN(0)+NHAN(1)+NHAN(2,' (<span id="c-so">0</span>)')+NHAN(3)+'<span class="m-chinh-nhan tam" data-i="-1" id="c-ten" aria-hidden="true"></span></div></div>'
    +'<ul class="bd-cot phai">'
      +THE(2,'<span class="bd-pb-ds" id="c-viec"></span><span class="bd-pb-mo" id="c-viec-phu"></span><a class="dna-nut hm-nut-chinh" href="#/man/viec">Xem việc của tôi</a>','<em id="c-dem"></em>')
      +'<li class="m-chinh-can" style="--mau:var(--dna-p5)"><section aria-labelledby="c-can-t"><h2 class="dna-nhan" id="c-can-t">Cần bạn làm</h2><ul id="c-can"></ul></section></li>'
    +'</ul></div>'
  +'<aside class="dna-the bd-pb m-chinh-tra" id="c-tra" aria-live="polite" aria-label="Trợ lý trả lời" hidden></aside></div>';
/* ---------- đồ thị: lõi, ba nút việc, nút công ty; mỗi tia một thứ thật ---------- */
function sao(t){const B=HM.bv,v=B.viec(t),cho=!!(C.tra&&C.tra.cho);
  const tia=[B.tep(t).map(x=>({lop:x.o==='duyet'?'ok':'tep',r:2.6,ten:x.ten})),
    (t.nhan||[]).filter(x=>x&&x.ten).map(x=>({lop:'tep',r:2.6,ten:'Đã lấy về: '+x.ten})),
    v.dsLam.map(x=>({lop:'ok',r:3.4,ten:'Trợ lý đang làm: '+B.tenViec(x)})).concat(v.dsCho.map(x=>({lop:'cho',r:2.8,ten:'Chờ tới lượt: '+B.tenViec(x)})),v.dsXong.map(x=>({lop:'ky',r:2.4,ten:'Đã xong: '+B.tenViec(x)}))),[]];
  let o='<defs><radialGradient id="bd-tam"><stop offset="0" stop-color="#fff" stop-opacity=".85"/><stop offset=".3" stop-color="#ffd9a8" stop-opacity=".28"/><stop offset="1" stop-color="#ff9f43" stop-opacity="0"/></radialGradient></defs><g class="bd-troi">'
    +'<circle cx="'+CX+'" cy="'+CY+'" r="70" fill="url(#bd-tam)"/>';
  NUT.forEach((n,i)=>{o+=HM.cd.svgNut({i,a:Math.atan2(n.y-CY,n.x-CX),x:n.x,y:n.y,cx:CX,cy:CY,mau:n.mau,r:n.r,dai:1.05,lop:'m-'+n.ma,tia:tia[i],dong:i===2?v.lam>0:i===3&&cho,chu:i===2?String(v.mo):'',
    trong:n.icon?HM.icon(n.icon,'m-chinh-ic').replace('<svg ','<svg x="'+(n.x-12)+'" y="'+(n.y-12)+'" width="24" height="24" '):i===3?'<circle class="bd-diem '+(HM.daNoi(C.s)?'ok':'tat')+'" cx="'+n.x+'" cy="'+n.y+'" r="4.5"/>':''})});
  (t.tac_nhan||[]).forEach((a,i,A)=>{const g=i*2*Math.PI/Math.max(1,A.length)+.4,r=26+(i%2)*12;      /* trợ lý của bàn: chấm nhỏ quanh lõi */
    o+='<circle class="bd-diem ok" cx="'+(CX+r*Math.cos(g)).toFixed(1)+'" cy="'+(CY+r*Math.sin(g)).toFixed(1)+'" r="4.2"><title>'+HM.esc('Trợ lý '+(i+1)+(a&&a.viec?': '+a.viec:''))+'</title></circle>'});
  return o+'</g>'}
/* dòng chữ dưới mỗi nút là HTML (chữ 16 px dù đồ thị co giãn): đặt theo toạ độ nút mỗi khi khung đổi cỡ */
function datNhan(){const z=C.goc&&C.goc.querySelector('.bd-zoom');if(!z||!z.clientWidth)return;const K=HM.cd.vua(z.clientWidth,z.clientHeight,W,H);
  z.querySelectorAll('.m-chinh-nhan').forEach(e=>{const i=+e.dataset.i,n=i<0?{x:CX,y:CY,r:72}:NUT[i];
    e.style.left=(K.ox+n.x*K.k).toFixed(1)+'px';e.style.top=(K.oy+(n.y+(i===3?0:n.r+10))*K.k).toFixed(1)+'px'})}
/* ---------- vòng vẽ ---------- */
const hat=()=>C.goc&&C.goc.querySelector('#bd-hat');
function vong(t){C.id=0;const g=C.goc;if(!g||!g.isConnected)return;
  if(C.dung||document.hidden||!HM.cd.bat()||!g.offsetParent){g.dataset.chuyenDong='dung';return}
  if(t-C.ve>=33){C.ve=t;HM.cd.tho(C.D,t,CX,CY);HM.cd.veHat(C.D,hat(),t,W,H,CX,CY)}
  C.id=requestAnimationFrame(vong)}
function chay(){const g=C.goc;if(C.id||!g)return;g.firstElementChild.classList.toggle('bat-tay',HM.cd.bat());
  if(C.dung||document.hidden||!HM.cd.bat()){HM.cd.veHat(C.D,hat(),0,W,H,CX,CY);g.dataset.chuyenDong='dung';return}      /* đứng yên: một khung tĩnh */
  g.dataset.chuyenDong='chay';C.id=requestAnimationFrame(vong)}
/* rê chuột hay Tab tới nút, dòng chữ, thẻ: cả bộ ba cùng sáng */
function soi(i){C.D.tieu=i;C.goc.querySelectorAll('.tieu').forEach(n=>n.classList.remove('tieu'));if(i>=0)C.goc.querySelectorAll('[data-i="'+i+'"]').forEach(n=>n.classList.add('tieu'))}
/* thẻ của nút i lóe sáng một nhịp (vừa có tin về nút đó) */
function loe(i){C.D.loe[i]=performance.now();const li=C.goc&&C.goc.querySelector('.bd-cot>li[data-i="'+i+'"]');if(!li)return;li.classList.remove('loe');void li.offsetWidth;li.classList.add('loe')}
/* ---------- vẽ theo trạng thái ---------- */
function ve(s){C.s=s;const t=(s&&s.tram)||{},B=HM.bv,v=B.viec(t),ten=HM.tenGoi(t);
  $('c-chao').textContent='Chào anh/chị'+(ten?' '+ten:'');$('c-ten').textContent=(ten||'Bàn của bạn').toUpperCase();
  /* vừa lên bản mới: các dòng thay đổi của những bản người dùng chưa xem */
  const cu=+t.ban_da_xem||0,pb=+t.phien_ban||0,td=t.thay_doi||{},moi=cu&&cu<pb?Object.keys(td).map(Number).filter(n=>n>cu&&n<=pb).sort((a,b)=>b-a).reduce((ra,n)=>ra.concat(td[n]||[]),[]).filter(x=>typeof x==='string'&&x).slice(0,4):[];
  HM.dat($('c-moi'),moi.length?'<section class="dna-the bd-pb m-chinh-moi" style="--mau:var(--dna-p3)"><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">Bàn Việc vừa có bản mới</h2></span><ul>'
    +moi.map(x=>'<li>'+HM.esc(x)+'</li>').join('')+'</ul><button type="button" class="dna-nut" data-lam="da-hieu">Đã hiểu</button></section>':'');
  if(HM.dat($('bd-sao'),sao(t)))HM.cd.gan(C.D,$('bd-sao'));
  if(C.D.tieu>=0)soi(C.D.tieu);
  C.D.chu=v.dsLam.concat(v.dsCho).map(B.tenViec).concat(B.tep(t).map(x=>x.ten)).filter(Boolean).slice(0,14).map(x=>HM.ngan(x,30));
  /* thẻ Việc của tôi: việc trợ lý đang làm (chấm nhấp nháy) rồi việc chờ tới lượt, tối đa ba dòng */
  const dong=v.dsLam.map(x=>[x,'ok chay']).concat(v.dsCho.map(x=>[x,'cho'])).slice(0,3);
  HM.dat($('c-viec'),dong.length?dong.map(d=>'<span><i class="dna-cham '+d[1]+'" aria-hidden="true"></i>'+HM.esc(B.tenViec(d[0]))+'</span>').join(''):'<span class="hm-mo">Chưa có việc nào được giao.</span>');
  $('c-viec-phu').textContent=v.mo?(v.lam?'Trợ lý đang làm '+v.lam+' việc':'Trợ lý chưa bắt đầu')+(v.cho?', '+v.cho+' việc chờ tới lượt.':'.'):v.xong?'Đã xong '+v.xong+' việc.':'';
  $('c-dem').textContent=v.mo+' việc';HM.cd.demSo($('c-so'),v.mo);
  /* cần bạn làm: dòng mới so với lần vẽ trước thì trượt vào */
  const can=B.canLam(t,3),cuCan=C.can;C.can=can.map(c=>c.cau);
  HM.dat($('c-can'),can.length?can.map(c=>'<li class="dna-the bd-pb'+(cuCan&&cuCan.indexOf(c.cau)<0?' moi':'')+'"><span>'+HM.esc(c.cau)+'</span>'+(c.tep?'<button type="button" class="dna-nut" data-lam="mo-tep" data-tep="'+HM.esc(c.tep)+'">'+HM.esc(c.nut)+'</button>'
    :'<a class="dna-nut" href="#/man/'+c.den+'">'+HM.esc(c.nut)+'</a>')+'</li>').join(''):'<li class="dna-the bd-pb"><span class="bv-phu">Hôm nay không có gì cần làm.</span></li>');
  /* công ty vừa giao việc, trợ lý vừa làm xong, file vừa về: hạt chạy từ Công ty xuống lõi rồi nút đó lóe sáng */
  const dem={mo:v.mo,xong:v.xong,nhan:(t.nhan||[]).length},tr=C.truoc;C.truoc=dem;
  if(tr&&(dem.mo>tr.mo||dem.xong>tr.xong))HM.cd.ban(C.D,3,-1,()=>loe(2));
  if(tr&&dem.nhan>tr.nhan)HM.cd.ban(C.D,3,-1,()=>loe(1));
  HM.$('bv-hoi').classList.toggle('dang',v.lam>0||!!(C.tra&&C.tra.cho));      /* trợ lý đang làm việc: biểu tượng ở ô hỏi thở */
  datNhan();chay()}
/* ---------- hỏi trợ lý, tìm tài liệu: một thẻ trả lời trượt vào từ phải ---------- */
const DS=(ten,dong)=>dong.length?'<h3 class="dna-nhan">'+ten+'</h3><ul class="bv-ds">'+dong.join('')+'</ul>':'';
function veTra(moi){const r=C.tra,el=$('c-tra');if(!r){el.hidden=true;return}
  HM.dat(el,'<span class="bd-pb-dau"><i class="dna-cham '+(r.cho?'cho chay':'ok')+'" aria-hidden="true"></i><h2 class="dna-nhan">'+(r.kieu==='tim'?'Kết quả tìm':'Trợ lý trả lời')+'</h2>'
    +'<button type="button" class="dna-nut" data-lam="dong-tra">Đóng</button></span><p class="m-chinh-cau">'+HM.esc(r.q)+'</p>'
    +(r.tl?'<p>'+HM.esc(r.tl)+'</p>':'')
    +(r.ve?'<p class="bv-tot">Đã lấy về: '+HM.esc(r.ve)+'</p><button type="button" class="dna-nut hm-nut-chinh" data-lam="mo-ve" data-ten="'+HM.esc(r.ve)+'">Mở file</button>':'')
    +DS('Trên Drive của bạn',r.tai.map(f=>'<li><span>'+HM.esc(f.ten)+(HM.bv.NGAN[f.o]?'<small>'+HM.bv.NGAN[f.o]+'</small>':'')+'</span><button type="button" class="dna-nut" data-lam="mo-tep" data-tep="'+HM.esc(f.ma)+'">Mở</button></li>'))
    +DS('Ở công ty',r.ds.map(x=>'<li><span>'+HM.esc(x.ten)+'<small>'+HM.esc([x.loai,x.ngay,x.quyen==='duyet'?'cần người điều hành duyệt':''].filter(Boolean).join(', '))+'</small></span>'
      +'<button type="button" class="dna-nut" data-lam="lay" data-id="'+Number(x.id)+'"'+(r.cho?' disabled':'')+'>Lấy về</button></li>'))
    +(r.cho?'<p class="bv-phu">Đang hỏi công ty. Thường mất 10 đến 30 giây.</p>':''));
  el.hidden=false;if(moi){el.classList.remove('vao');void el.offsetWidth;el.classList.add('vao')}}
/* gửi phiếu về công ty rồi chờ trả lời: hạt chạy lõi → Công ty lúc gửi, Công ty → lõi lúc có trả lời */
async function xin(than){const r=C.tra;clearTimeout(C.hen);r.cho=true;r.tl='';veTra();ve(C.s);HM.cd.ban(C.D,3,1);
  const j=await C.api.lam('xin',than);if(C.tra!==r)return;
  const xong=chu=>{r.cho=false;if(chu)r.tl=chu;veTra();if(C.s)ve(C.s)};
  if(!j||j.loi||!j.ma)return xong(HM.loiDoc(j&&j.loi));
  const t0=Date.now(),lap=async()=>{const k=await C.api.doc('tra',j.ma);if(C.tra!==r)return;
    if(k&&k.tt){HM.cd.ban(C.D,3,-1,()=>loe(1));
      if(k.tt==='da-giao'){r.ds=[];r.ve=String(k.file||'').split('/').pop();return xong('')}
      if(k.tt==='chon'){r.ds=(k.ds||[]).filter(x=>x&&typeof x==='object'&&x.ten).slice(0,8);return xong(r.ds.length?'Có '+r.ds.length+' tài liệu khớp. Bấm Lấy về ở tài liệu bạn cần.':'Công ty chưa có tài liệu nào khớp.')}
      return xong(k.loi?HM.loiDoc(k.loi):k.tt==='cho-duyet'?'Tài liệu này cần người điều hành duyệt. Em đã gửi lời xin giúp bạn.':'Công ty chưa trả lời được. Thử hỏi cách khác.')}
    if(Date.now()-t0>150000)return xong('Công ty chưa trả lời. Câu hỏi vẫn được giữ; khi máy nối lại sẽ có trả lời.');
    C.hen=setTimeout(lap,2000)};
  lap()}
function hoi(q,ma,kieu){const t=C.api.ban();clearTimeout(C.hen);C.tra={q,kieu:kieu||'hoi',cho:false,tl:'',ve:'',tai:[],ds:[]};
  if(ma&&TRA[ma]){C.tra.tl=TRA[ma](t);veTra(true);return}
  C.tra.tai=HM.bv.tep(t).filter(f=>HM.bv.khop(q,f.ten)).slice(0,5);veTra(true);xin({hoi:q})}
HM.dangKy({ten:'chinh',nhan:'Trang chính',goc:true,
  mount(goc,api,dh){C.goc=goc;C.api=api;C.dh=dh;C.truoc=null;C.can=null;C.tra=null;C.dung=false;goc.innerHTML=KHUNG();const bd=goc.firstElementChild;
    const moDrive=b=>{HM.cd.ban(C.D,0,1);HM.lam(b,'lo-drive',{lenh:'mo-trang-ban'},'Đã mở Drive của bạn trong trình duyệt. Kéo file vào đó là xong.')};
    /* việc của một nút: bấm nút tròn, dòng chữ dưới nút hay thẻ đều tới đây */
    const lamNut=i=>{if(i===0)moDrive(bd.querySelector('[data-lam="mo-drive"]'));else if(i===1)$('c-tim-o').focus();else if(i===2)dh.mo('viec');
      else if(i===3)HM.bao(HM.daNoi(C.s)?'Bàn của bạn đang nối với công ty.':'Đang kết nối lại với công ty. Bạn cứ làm việc, em tự nối lại.')};
    HM.bam(goc,{
      'da-hieu':b=>HM.lam(b,'da-hieu'),
      'mo-drive':moDrive,
      'mo-tep':b=>HM.lam(b,'ho-so',{lenh:'mo-drive',tep:b.dataset.tep},'Đã mở file trong trình duyệt.'),
      'mo-ve':b=>HM.lam(b,'mo',{ten:b.dataset.ten}),
      nut:b=>lamNut(+b.dataset.i),
      lay:b=>xin({chon:Number(b.dataset.id)}),
      'dong-tra':()=>{clearTimeout(C.hen);C.tra=null;veTra();if(C.s)ve(C.s)}
    });
    bd.addEventListener('click',e=>{if(e.target.closest('button,a,input,form,[data-lam],#c-tra'))return;const n=e.target.closest('#bd-sao .bd-nut,.bd-cot>li[data-i]');if(n)lamNut(+n.dataset.i)});
    bd.addEventListener('submit',e=>{e.preventDefault();const o=e.target.elements.q,q=o.value.trim();if(q.length<2)return o.focus();o.value='';hoi(q,'','tim')});
    const co=e=>e.target.closest&&e.target.closest('#bd-sao .bd-nut,.bd-cot>li[data-i],.m-chinh-nhan[data-lam]');
    bd.addEventListener('mouseover',e=>{const n=co(e);if(n)soi(+n.dataset.i)});
    bd.addEventListener('mouseout',e=>{const n=co(e);if(n&&!n.contains(e.relatedTarget))soi(-1)});
    bd.addEventListener('focusin',e=>{const n=e.target.closest('.bd-cot>li[data-i]');if(n)soi(+n.dataset.i)});
    bd.addEventListener('focusout',e=>{if(e.target.closest('.bd-cot>li[data-i]'))soi(-1)});
    bd.addEventListener('animationend',e=>{if(e.animationName==='m-chinh-loe')e.target.closest('li').classList.remove('loe')});
    C.khiDoi=()=>{datNhan();chay()};addEventListener('resize',C.khiDoi);document.addEventListener('visibilitychange',C.khiDoi);
    HM.goiY=GOI;HM.hoiTroLy=(q,ma)=>hoi(q,ma,'hoi');
    this.bo=api.nghe(s=>{try{ve(s)}catch(e){HM.baoLoi(e,'Trang chính')}});
    if(HM.nho.doc('bv-hd')!=='1')HM.huongDan();
  },
  unmount(){this.bo&&this.bo();clearTimeout(C.hen);removeEventListener('resize',C.khiDoi);document.removeEventListener('visibilitychange',C.khiDoi);
    if(C.id)cancelAnimationFrame(C.id);C.id=0;C.goc=null;C.tra=null;HM.hoiTroLy=null;HM.goiY=null;HM.$('bv-hoi').classList.remove('dang')},
  dung(){C.dung=true},      /* có màn khác phủ lên: vòng tự dừng ở khung kế */
  tiep(){C.dung=false;chay()}
});
