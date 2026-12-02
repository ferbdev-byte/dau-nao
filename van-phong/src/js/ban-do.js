/* ================= Bản đồ công ty (B38): màn mặc định của máy chủ =================
   Cả công ty trên một tấm: nguồn dữ liệu ở trên, đầu não ở giữa, các bàn và phòng ban xung quanh, kho tri thức ở dưới; cột phải là việc cần anh
   xem và bản tin sáng. Chỉ bày số đo được từ /api/state (không số mẫu, không đoán); thiếu thì ghi là chưa có. Vẽ lại khi số liệu đổi, không vẽ liên tục.
   Bản tin có địa chỉ riêng /#ban-tin: chỉ bản tin, để mở hay in. */
const bdCu={};
function bdDat(id,h){if(bdCu[id]===h)return;bdCu[id]=h;const el=$(id);if(el)el.innerHTML=h}
const bdCham=st=>'<i class="bd-cham '+(st==='ready'?'ok':st==='loi'?'loi':st==='wait'?'cho':'tat')+'" aria-hidden="true"></i>';
/* mốc bản tin sáng: 7 giờ sáng gần nhất đã qua; bản tin là 24 giờ trước mốc đó */
function bdMoc(now){const d=new Date(now*1000);d.setHours(7,0,0,0);if(d.getTime()>now*1000)d.setDate(d.getDate()-1);return d.getTime()/1000}
const bdNgay=t=>{const d=new Date(t*1000);return p2(d.getDate())+'/'+p2(d.getMonth()+1)};
/* mục Cần để ý nào mở màn nào: duyệt tài liệu và lỗi ở Cần để ý, máy mới chờ xác minh ở Bàn làm việc */
const bdToi=ma=>/^may-/.test(ma)?'nv':/^drive-/.test(ma)?'pb':'ops';
function bdTrangThaiBan(u,rm){
  const vd=(u.may_nay&&u.may_nay.van_de)||[];
  if(vd.length)return['loi','Có lỗi'];
  const on=(LS[rm.id]&&LS[rm.id].online)||(u.agents||[]).some(a=>a.active);
  return on?['ready','Đang trực']:['off','Vắng'];
}
function veBanDo(){
  const s=LIVE;if(!live||!s||s.tram||s.cong_khai||!$('bd'))return;
  const T=s.tasks||[],dem=st=>T.filter(t=>t.state===st).length,lam=dem('dang-lam'),cho=dem('cho');
  /* ---- nguồn ---- */
  const dr=LS.drive,ph=s.tu_phat_hanh||{},phat=ph.phat||{},luot=ph.luot||{},b=s.brain||{},g=s.goi_ai||{};
  const banTruc=(s.staff||[]).filter(u=>{const rm=ownerOf[u.name];return rm&&bdTrangThaiBan(u,rm)[0]==='ready'}).length;
  const banPB=phat.ma||(s.tai_ban_viec&&s.tai_ban_viec.phien_ban)||0,banThu=luot.ma&&luot.ma>banPB&&luot.kq!=='quay-ve'?luot.ma:0;
  const nguon=[
    {k:'drive',ten:'Drive các bàn',st:dr?dr.st:'off',chay:!!(dr&&/kéo/i.test(dr.pill+dr.text)&&dr.st!=='off'),the:'pb',chon:dr?'drive':'',
      dong:[dr?dr.text||ST[dr.st]:'Chưa nối Google Drive']},
    {k:'ban',ten:'Bàn Việc',st:banTruc?'ready':'wait',chay:lam>0,the:'nv',
      dong:[banTruc+'/'+(s.staff||[]).length+' bàn đang trực',banPB?'Bản phát hành '+banPB:'Chưa phát hành bản nào',banThu?'Bản '+banThu+' đang thử'+(luot.buoc?' ở bàn '+luot.buoc:''):'']},
    {k:'claude',ten:'Claude',st:!b.cli?'off':g.tran&&g.so>=g.tran?'loi':'ready',chay:!!(b.busy||b.active),the:'pb',chon:'brain',
      dong:[!b.cli?'Chưa cài trên máy chủ':b.busy?'Đang trả lời':b.active?'Đang chạy một phiên':'Đang chờ lệnh',g.tran?'Hôm nay gọi '+(g.so||0)+'/'+g.tran+' lượt'+(g.so>=g.tran?', hết lượt':''):'']},
    {k:'sao-luu',ten:'Sao lưu',st:LS.backup?LS.backup.st:'off',chay:!!(s.backup&&s.backup.running),the:'pb',chon:'backup',
      dong:[LS.backup?LS.backup.text||ST[LS.backup.st]:'Chưa có số liệu']}];
  bdDat('bd-nguon',nguon.map(n=>'<li><button type="button" class="bd-o" data-bd-the="'+n.the+'"'+(n.chon?' data-bd-chon="'+esc(n.chon)+'"':'')+'>'
    +'<span class="bd-ten">'+bdCham(n.st)+esc(n.ten)+'</span>'+n.dong.filter(Boolean).map((x,i)=>'<span class="'+(i?'bd-phu':'bd-chinh')+'">'+esc(x)+'</span>').join('')+'</button></li>').join(''));
  /* ---- đầu não ---- */
  const ml=s.muc_luc||{},up=s.update||{};
  bdDat('bd-tam','<button type="button" class="bd-o bd-nao" data-bd-the="viec"><span class="bd-ten">'+bdCham(b.cli?'ready':'off')+'Đầu não</span>'
    +'<span class="bd-so"><b>'+cho+'</b><small>việc chờ</small></span><span class="bd-so"><b>'+lam+'</b><small>đang chạy</small></span>'
    +'<span class="bd-so"><b>'+(ml.tong||0)+'</b><small>tài liệu trong mục lục</small></span>'
    +'<span class="bd-phu">Máy chủ '+(s.guard?'đang chạy':'chưa có lính canh')+(up.head?', bản '+esc(String(up.head).slice(0,7)):'')+(up.behind?', có bản mới':'')+'</span></button>');
  /* ---- các bàn và phòng ban ---- */
  const ban=(s.staff||[]).map(u=>{const rm=ownerOf[u.name];if(!rm)return'';const tt=bdTrangThaiBan(u,rm),ag=u.agents||[],
      vai=[...new Set(ag.map(a=>a.vai).filter(Boolean))],kn=new Set([].concat(...ag.map(a=>a.ky_nang||[]),(u.skills||[]).map(k=>k.name))).size,
      dang=T.find(t=>t.state==='dang-lam'&&t.staff===u.name);
    return'<li><button type="button" class="bd-o" data-bd-the="nv" data-bd-chon="'+esc(rm.id)+'"><span class="bd-ten">'+bdCham(tt[0])+esc(u.name)+'<small>'+tt[1]+'</small></span>'
      +'<span class="bd-chinh">'+(ag.length?ag.length+' trợ lý'+(vai.length?': '+esc(vai.join(', ')):''):'Chưa có trợ lý')+(kn?', '+kn+' kỹ năng':'')+'</span>'
      +'<span class="bd-phu">'+(dang?'Đang làm: '+esc(short(String(dang.title||''),60)):u.inbox?u.inbox+' việc chờ nhận':'Không có việc đang làm')+'</span></button></li>'}).join('');
  const pb=phongLoc(s.phong).filter(d=>E[d.ma]).map(d=>{const l=LS[d.ma]||{};
    return'<li><button type="button" class="bd-o" data-bd-the="pb" data-bd-chon="'+esc(d.ma)+'"><span class="bd-ten">'+bdCham(l.st)+esc(E[d.ma].name)+(l.pill?'<small>'+esc(l.pill)+'</small>':'')+'</span>'
      +'<span class="bd-phu">'+esc(l.text||ST[l.st]||'')+'</span></button></li>'}).join('');
  bdDat('bd-ban',ban||'<li class="bd-trong">Chưa có bàn nào nối vào kho.</li>');
  bdDat('bd-pb',pb||'<li class="bd-trong">Chưa nối phòng ban nào.</li>');
  /* ---- kho tri thức ---- */
  const nhom=Object.entries(ml.muc||{}).sort((a,b)=>b[1]-a[1]),kn=s.kinh_nghiem||{};
  bdDat('bd-kho',[
    ['khotl','','Mục lục',(ml.tong||0)+' tài liệu',ml.quet?'Quét '+ago(ml.quet):'Chưa quét lần nào'],
    ['khotl','','Nhóm tài liệu',nhom.length+' nhóm',nhom.slice(0,3).map(x=>x[0]+' '+x[1]).join(', ')],
    ['pb','brain','Vai và quy trình',(s.vai||[]).length+' vai',(s.skills||[]).length+' kỹ năng chung'],
    ['ql','','Kinh nghiệm',kn.bat?(kn.ds||[]).length+' bài học':'Đang tắt','Trợ lý cùng đọc']
  ].map(x=>'<li><button type="button" class="bd-o" data-bd-the="'+x[0]+'"'+(x[1]?' data-bd-chon="'+x[1]+'"':'')+'><span class="bd-ten">'+esc(x[2])+'</span><span class="bd-chinh">'+esc(x[3])+'</span><span class="bd-phu">'+esc(x[4])+'</span></button></li>').join(''));
  /* ---- đường nối: chỉ chạy khi có hoạt động thật ---- */
  {const w=$('bd-day-tren');if(w){const c=nguon.map(n=>n.chay?'1':'0').join('');if(w.dataset.chay!==c){w.dataset.chay=c;w.querySelectorAll('path').forEach((p,i)=>p.classList.toggle('chay',c[i]==='1'))}}
   const d=$('bd-day-duoi');if(d)d.classList.toggle('chay',lam>0)}
  /* ---- cần anh xem ---- */
  const W=(s.watch||[]).filter(w=>w.muc==='cao'||w.muc==='vua'||w.do),mucSo={cao:0,vua:1,thap:2};W.sort((a,b)=>(mucSo[a.muc]||0)-(mucSo[b.muc]||0));
  bdDat('bd-can',W.slice(0,8).map(w=>'<li class="'+esc(w.muc)+'"><span>'+esc(w.text)+'</span><button type="button" class="btn" data-bd-the="'+bdToi(w.ma||'')+'">'+(/^tl-/.test(w.ma)?'Duyệt':'Xem')+'</button></li>').join('')
    +(W.length>8?'<li class="bd-trong">Còn '+(W.length-8)+' mục nữa ở trang Cần để ý.</li>':'')||'<li class="bd-trong">Không có gì cần anh xem lúc này.</li>');
  {const n=$('bd-can-so');if(n){const t=W.length?String(W.length):'';if(n.textContent!==t)n.textContent=t}}
  veBanTin(s);
}
/* bản tin sáng: 24 giờ trước mốc 7 giờ; chỉ từ dữ liệu máy chủ giữ (việc xong: 15 việc gần nhất, sổ lấy tài liệu: 500 dòng gần nhất) */
function veBanTin(s){
  const moc=bdMoc(s.now||Date.now()/1000),tu=moc-86400,trong=t=>t>=tu&&t<moc;
  const xong=(s.tasks||[]).filter(t=>t.state==='xong'&&trong(t.updated)),lay=(s.so_lay||[]).filter(d=>trong(d.luc)),
    duyet=(s.watch||[]).filter(w=>/^tl-/.test(w.ma||'')&&w.do),loi=(s.watch||[]).filter(w=>w.muc==='cao'||(w.muc==='vua'&&!/^tl-/.test(w.ma||''))),
    qd=(s.quan_ly&&s.quan_ly.cho_chu)||0;
  const muc=(ten,n,ds,rong)=>'<section><h4>'+ten+' <b>'+n+'</b></h4>'+(ds.length?'<ul>'+ds.map(x=>'<li>'+x+'</li>').join('')+'</ul>':'<p>'+rong+'</p>')+'</section>';
  bdDat('bd-tin-noi','<p class="bd-tin-moc">Từ 7:00 '+bdNgay(tu)+' tới 7:00 '+bdNgay(moc)+'. Số liệu lấy thẳng từ máy chủ.</p>'
    +muc('Việc đã xong',xong.length+(xong.length>=15?'+':''),xong.slice(0,6).map(t=>esc(t.staff)+': '+esc(short(String(t.title||''),70))),'Không có việc nào xong.')
    +muc('Chờ anh duyệt',duyet.length+qd,duyet.slice(0,6).map(w=>esc(w.text)).concat(qd?[qd+' quyết định của quản lý chờ anh']:[]),'Không có gì chờ duyệt.')
    +muc('Ai lấy tài liệu nào',lay.length,lay.slice(0,8).map(d=>esc(d.ban)+' lấy '+esc(d.ten)+' lúc '+tstr(d.luc)),'Không ai lấy tài liệu.')
    +muc('Lỗi đang mở',loi.length,loi.slice(0,6).map(w=>esc(w.text)),'Không có lỗi.'));
}
/* bấm trên bản đồ: mở đúng màn đã có, chọn sẵn bàn hay phòng */
$('bd').addEventListener('click',ev=>{const b=ev.target.closest('[data-bd-the]');if(!b||!window.moThe)return;const id=b.dataset.bdChon;
  moThe(b.dataset.bdThe);if(id){stopTour();select(id,true);pbKey=nvKey='';veTrang()}});
$('bd-in').addEventListener('click',()=>window.print());
/* /#ban-tin: chỉ bản tin, để mở riêng hay in */
function bdTinRieng(){const r=location.hash==='#ban-tin'&&live&&!tramOn,el=$('bd-tin');document.documentElement.classList.toggle('in-tin',r);
  const noi=r?document.body:$('bd-phai');if(el&&el.parentNode!==noi)noi.appendChild(el)}
window.addEventListener('hashchange',bdTinRieng);bdTinRieng();
veBanDo();
