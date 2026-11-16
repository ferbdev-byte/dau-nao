const evRoom=e=>e.owner&&ownerOf[e.owner];
const evWho=e=>e.kind==='model'?(MD['m-'+e.model]?'m-'+e.model:'brain'):e.kind==='update'?'brain':e.kind==='hub'?((evRoom(e)&&evRoom(e).id)||'kho'):e.kind==='report'||e.kind==='remind'?'report':e.kind==='backup'?'backup':e.kind==='cookie'?'vault':e.kind==='phong'?(E[e.phong]&&E[e.phong].dept?e.phong:'brain'):e.kind==='brain_on'?'brain':e.kind==='ask'?'me':e.kind.indexOf('device')===0?'sync':(evRoom(e)&&evRoom(e).id)||'kho';
function handleEvent(e){
  log(evWho(e),e.text,tstr(e.t));const rm=evRoom(e);
  if(e.kind==='file_add'||e.kind==='file_mod'){if(rm&&rm.star&&!LS.sync.off)spawnDoc(rm,true,e.name);else flare('kho',1.5)}
  else if(e.kind==='device_on'||e.kind==='device_off'){say('sync',e.kind==='device_on'?'Có máy vừa kết nối':'Một máy vừa ngắt',4);flare('sync',1.5)}
  else if(e.kind==='report'){sweep(['report','brain','kho']);say('report','Có báo cáo mới',5)}
  else if(e.kind==='remind'){sweep(['report']);say('report','17h: nhắc việc',6)}
  else if(e.kind==='backup')backupRun();
  else if(e.kind==='cookie'){flare('vault',2);say('vault','Có file cookie trong kho',5)}
  else if(e.kind==='phong'){const id=e.phong;if(E[id]&&E[id].dept&&STAR[id]){flare(id,2);beam(id,noiCua(id),E[id].col);say(id,short(e.text,44),6)}}
  else if(e.kind==='brain_on'){flare('brain',2);say('brain','Bắt đầu phiên làm việc',4)}
  else if(e.kind==='hub'||e.kind==='skill'){if(rm&&rm.star)rm.star.flare=2}
  else if(e.kind==='model'){const m=MD['m-'+e.model];if(m&&m.star)m.star.flare=2}
}
let skKey='';
function applyLive(s,first){
  const names=s.staff.map(u=>u.name),ms=(s.models||[]).slice(0,7);
  if(first)VER=s.ver||0;
  if(!first&&(ROOMS.some(r=>names.indexOf(r.staff)<0)||(s.ver&&s.ver!==VER)||ms.length!==MODELS.length||ms.some(x=>!MD['m-'+x.id])||phongLoc(s.phong).map(d=>d.ma).join()!==PHONG_KEY)){location.reload();return}
  ms.forEach(x=>{const m=MD['m-'+x.id];m.auth=x.auth;m.sessions=x.sessions||[]});
  s.staff.forEach(u=>{if(!ownerOf[u.name]){log('sys','Có thư mục nhân viên mới trong kho: '+u.name);addRoom({name:u.name,owner:norm(u.name)==='cuong'})}});
  if(s.org&&(s.org!==ORG||(s.name&&s.name!==SYS)))setOrg(s.org,s.name);
  {const k=JSON.stringify(s.skills||[]);if(k!==skKey){skKey=k;if(selected==='brain'&&!first)setTimeout(renderCard,0)}}
  LIVE=s;calcLS(s);
  ENT.forEach(e=>{const l=LS[e.id];if(!l)return;const ch=e.st!==l.st||(e.stt||'')!==(l.pill||'');e.st=l.st;e.stt=l.pill||'';e.next=l.detail;
    if(e.kind!=='agent'||!actUntil[e.id])actText[e.id]=l.text;
    const pl=rosterPill[e.id];if(pl&&(ch||first)){pl.className='pill '+l.st;pl.textContent=l.pill||ST[l.st]}
    const st=STAR[e.id];if(st&&e.kind!=='room')st.kt=l.st==='ready'?1:l.st==='wait'?.6:.28;
    if(e.id===selected){if(ch||first)renderCard();else{const cr=$('card-real');if(cr&&cr.textContent!==l.detail)cr.textContent=l.detail}}});
  agents.forEach(a=>{if(LS[a.id])IDLE[a.id]=LS[a.id].text});
  ROOMS.forEach(r=>{const l=LS[r.id];setOnline(r,!!(l&&l.online),true)});
  s.staff.forEach(u=>{const rm=ownerOf[u.name];if(!rm)return;const k=JSON.stringify([u.agents,u.inbox,u.doing,u.done,u.skills]);rm.agents=u.agents||[];rm.skills=u.skills||[];rm.inbox=u.inbox;rm.doing=u.doing;rm.done=u.done;if(k!==rm.hubKey){rm.hubKey=k;if(selected===rm.id)renderCard()}});
  (s.events||[]).forEach(e=>{if(e.id<=lastEv)return;lastEv=e.id;if(first)log(evWho(e),e.text,tstr(e.t));else handleEvent(e)});
  if(first)lastEv=Math.max(lastEv,s.last_event||0);
  connLost=false;updStats();
  /* cập nhật chữ và bảng điều hành ngay tại đây: khi cửa sổ bị che, vòng lặp vẽ hình ngừng nhưng số liệu vẫn phải đúng */
  if(!first){stepSim(0);updUI()}
}
async function poll(){
  try{const r=await fetch('/api/state?since='+lastEv,{cache:'no-store'});if(!r.ok)throw 0;const s=await r.json();pollFail=0;applyLive(s,false)}
  catch(e){if(++pollFail>=3&&!connLost){connLost=true;updStats()}}
  setTimeout(poll,2000);
}

/* ================= cập nhật giao diện ================= */
const railEl=$('rail'),clock=$('clock'),dateEl=$('date'),roomsCount=$('rooms-count');let railKey='',rdNow=[];
/* bốn hình động của bốn ô tình hình: bìa hồ sơ có tờ giấy nhún, đám mây đẩy mũi tên lên, hai gương mặt, nhịp tim máy chủ */
const HINH=['<svg class="hinh" viewBox="0 0 48 48" aria-hidden="true"><g class="nhun"><rect class="to" x="13" y="6" width="22" height="26" rx="3"/><path d="M18 13h12M18 19h12"/></g><path class="va" d="M5 18h14l4 5h20v19a3 3 0 0 1-3 3H8a3 3 0 0 1-3-3z"/></svg>',
  '<svg class="hinh" viewBox="0 0 48 48" aria-hidden="true"><path class="to" d="M13 38a9 9 0 0 1-1-18 12 12 0 0 1 23-3 10 10 0 0 1 1 21z"/><g class="len"><path d="M24 33V22M19 26l5-5 5 5"/></g></svg>',
  '<svg class="hinh" viewBox="0 0 48 48" aria-hidden="true"><g class="nhun"><circle class="va" cx="15" cy="24" r="11"/><circle class="mu" cx="11.5" cy="22" r="1.7"/><circle class="mu" cx="18.5" cy="22" r="1.7"/><path d="M11 28q4 3 8 0"/></g><g class="nhun2"><path class="tr" d="M35 12l9 5v11l-9 5-9-5V17z"/><circle class="mu" cx="32" cy="22" r="1.6"/><circle class="mu" cx="38" cy="22" r="1.6"/><path d="M32 27h6"/></g></svg>',
  '<svg class="hinh" viewBox="0 0 48 48" aria-hidden="true"><rect class="to" x="4" y="9" width="40" height="30" rx="7"/><path class="ve-nhip" d="M9 25h8l3-8 5 15 4-10 2 3h8"/><circle class="xa tho" cx="38" cy="15" r="3"/></svg>'];
/* dải số đo dưới biển tên: hồ sơ ở đâu và an toàn không, ai đang chạy, máy chủ có ổn không */
/* số đứng đầu một câu trả lời được viết to: "12 file trong kho" thành số 12 và phần còn lại */
const numV=v=>{const m=/^(\d+(?:[\/,.]\d+)?)\s+(.+)$/.exec(v);return m?'<b>'+esc(m[1])+'</b><span>'+esc(m[2])+'</span>':'<span>'+esc(v)+'</span>'};
function updStats(){
  const on=ROOMS.filter(r=>r.online).length,cl=ROOMS.reduce((a,r)=>a+(r.agents||[]).filter(x=>x.active).length,0),mr=MODELS.filter(m=>m.e.st==='ready').length;
  const who={k:'Người và AI',g:on+'/'+ROOMS.length+(live?' kết nối':' trong ca'),v:on+'/'+ROOMS.length+(live?' nhân viên đang kết nối':' người trong ca'),s:(cl?cl+' trợ lý AI đang làm việc':'chưa trợ lý AI nào đang làm')+', '+mr+'/'+MODELS.length+' AI sẵn sàng',c:on?'ok':'warn'};
  let rd;
  if(live){const k=LIVE.kho,b=LIVE.backup||{},u=LIVE.update||{};
    rd=[{k:'Hồ sơ',g:k.files+' file',v:k.files+' file trong kho',s:k.today?'hôm nay thêm hoặc sửa '+k.today+' file':'hôm nay chưa có file mới',c:'ok'},
      {k:'Sao lưu',g:b.running?'Đang chạy':b.last?ago(b.last):'Chưa có',v:b.running?'Đang sao lưu':b.last?'Gần nhất '+ago(b.last):'Chưa sao lưu lần nào',s:'ổ đĩa còn trống '+fmtB(k.free),c:b.running?'ok':!b.last?'bad':LS.backup&&LS.backup.st==='ready'?'ok':'warn'},
      who,
      connLost?{k:'Máy chủ',g:'Mất kết nối',v:'Mất kết nối',s:'đang thử nối lại',c:'bad'}:
      {k:'Máy chủ',g:LIVE.guard?'Bình thường':'Thiếu lính canh',v:LIVE.guard?'Hoạt động bình thường':'Đang chạy, chưa có lính canh',s:'chạy liên tục '+dur(LIVE.now-LIVE.started)+'. ',c:LIVE.guard?'ok':'warn',
       act:u.ok&&u.behind?'Cập nhật ngay, có '+u.behind+' thay đổi mới':'Kiểm tra cập nhật'}];
  }else{const no=sim.filedTotal-sim.backed,p=pending();
    rd=[{k:'Hồ sơ',g:sim.filedTotal+' hồ sơ',v:sim.filedTotal+' hồ sơ trong kho',s:'hôm nay thêm '+sim.filedToday+(p?', '+p+' đang bay về':''),c:'ok'},
      {k:'Sao lưu',g:sim.backed+'/'+sim.filedTotal,v:sim.backed+'/'+sim.filedTotal+' đã lên cloud',s:'lần gần nhất lúc '+sim.lastBackup,c:no>=6?'warn':'ok'},
      who,
      {k:'Máy chủ',g:'Mô phỏng',v:'Bản mô phỏng',s:'số liệu là ví dụ, không nối máy host',c:''}];
  }
  rdNow=rd;
  {const sg=$('tq-song');if(sg&&live){const t=connLost?'Mất kết nối':'Trực tiếp';if(sg.textContent!==t){sg.textContent=t;sg.classList.toggle('mat',connLost)}}}
  const key=JSON.stringify(rd)+updBusy+sparkH;if(key===railKey)return;railKey=key;
  railEl.innerHTML=rd.map((x,i)=>'<div class="'+x.c+'" tabindex="0">'+HINH[i]+'<dt>'+x.k+'</dt><dd class="v">'+esc(x.g)+'</dd><dd class="s"><b>'+esc(x.v)+'</b>'+esc(x.s)+(i?'':sparkH)+(x.act?'<button type="button" class="lnk" data-act="update"'+(updBusy?' disabled':'')+'>'+esc(updBusy?'Đang kiểm tra…':x.act)+'</button>':'')+'</dd></div>').join('');
  /* số đo vừa đổi thì loé lên; số đứng đầu (12 file thành 13 file) thì đếm lên dần tới số mới */
  if(railCu)rd.forEach((x,i)=>{if(railCu[i]===x.g)return;const v=railEl.children[i]&&railEl.children[i].querySelector('.v');if(v)demDoi(v,railCu[i],x.g)});
  railCu=rd.map(x=>x.g);
}
let railCu=null;
function demDoi(el,cu,moi){
  el.classList.add('doi');setTimeout(()=>el.classList.remove('doi'),1500);
  const a=/^(\d+)(.*)$/.exec(cu||''),b=/^(\d+)(.*)$/.exec(moi);if(!a||!b||a[2]!==b[2]||matchMedia('(prefers-reduced-motion:reduce)').matches)return;
  const x0=+a[1],x1=+b[1],t0=performance.now(),dai=Math.min(1200,300+Math.abs(x1-x0)*60);if(x0===x1)return;
  const buoc=now=>{if(!el.isConnected)return;const k=Math.min(1,(now-t0)/dai),e=1-Math.pow(1-k,3);el.textContent=Math.round(x0+(x1-x0)*e)+b[2];if(k<1)requestAnimationFrame(buoc)};
  el.textContent=x0+b[2];requestAnimationFrame(buoc);
}
railEl.addEventListener('click',async ev=>{const b=ev.target.closest('[data-act="update"]');if(!b||updBusy)return;updBusy=true;updStats();await hostAct({do:'update'},'brain');updBusy=false;updStats()});
function updUI(){
  const t=hhmm(),ds=dateStr();if(clock.textContent!==t){clock.textContent=t;clock.classList.remove('doi');void clock.offsetWidth;clock.classList.add('doi')}if(dateEl.textContent!==ds)dateEl.textContent=ds;
  if(!live&&!sliding){const v=String(Math.floor(sim.min/5)*5);if(timeIn.value!==v)timeIn.value=v;if(timeOut.textContent!==t)timeOut.textContent=t}
  MODELS.forEach(m=>{const k=m.auth+'|'+m.sessions.map(x=>x.id+x.activity+x.status+(x.pr||'')).join(',');if(k!==m.key){m.key=k;refreshModel(m)}});
  {const mc=MODELS.filter(m=>m.e.st==='ready').length+'/'+MODELS.length+' sẵn sàng'+(MODELS.some(m=>m.busy)?', '+MODELS.reduce((a,m)=>a+m.busy,0)+' việc đang làm':''),el=$('models-count');if(el.textContent!==mc)el.textContent=mc}
  let on=0;
  ROOMS.forEach(r=>{if(r.online)on++;if(!r.star)return;const w=waitAt(r);
    if(!live)actText[r.id]=netDown>0?'Mất mạng, '+w+' hồ sơ dồn lại':r.online?(r.owner?'Máy đang mở':'Đang làm việc')+', hôm nay gửi '+r.today+' hồ sơ':r.owner?'Máy tắt':'Vắng, bàn tắt đèn';
    const na=(r.agents||[]).filter(a=>a.active).length;syncOrbs(r,na);
    const want=r.tag+(na?' · '+na+' Claude':'')+(w?' · '+w+' chờ':'');if(r.star.label.userData.text!==want)r.star.label.userData.set(want)});
  const rc=ROOMS.length+' người, '+on+(live?' đang kết nối':' đang trong ca');if(roomsCount.textContent!==rc)roomsCount.textContent=rc;
  if(!live){actText.kho=sim.filedTotal+' hồ sơ, hôm nay thêm '+sim.filedToday;actText.cloud='Đã nhận '+sim.backed+'/'+sim.filedTotal+' hồ sơ, gần nhất '+sim.lastBackup}
  ENT.forEach(e=>{const el=rosterAct[e.id];if(!el)return;const s=actOf(e.id);if(el.textContent!==s){el.textContent=s;rosterBtn[e.id].setAttribute('aria-label',E[e.id].name+': '+s)}});
  const ca=$('card-act');if(ca){const s=actOf(selected);if(ca.textContent!==s)ca.textContent=s}
  drawHolo(Math.floor(sim.min/60));
  {const kt=live?'Kho hồ sơ · '+LIVE.kho.files+' file':'Kho hồ sơ · '+sim.filedTotal+' hồ sơ',kl=STAR.kho.label;if(kl.userData.text!==kt)kl.userData.set(kt);
   if(!live){const ct='Cloud · '+sim.backed+'/'+sim.filedTotal,cl=STAR.cloud.label;if(cl.userData.text!==ct)cl.userData.set(ct)}}
  updStats();updOps();veTrang();
}

/* ================= bảng điều hành: điều cần để ý và việc đã giao ================= */
const quickVai=$('quick-vai'),watchEl=$('watch'),quickWho=$('quick-who'),lenhIn=$('lenh-in'),lenhErr=$('lenh-err'),veSeen=new Set();let veFirst=true;
let opsKey='',whoKey='',opsW=[],opsT=[];const SEV={cao:'Cần làm ngay',vua:'Nên xem',thap:'Ghi nhận'};
/* mô phỏng tự rút ra điều cần để ý từ trạng thái của nó; bản trực tiếp nhận danh sách từ máy chủ */
function demoWatch(){
  const W=[],cho=ROOMS.reduce((a,r)=>a+(r.wait||0),0),no=sim.filedTotal-sim.backed;
  if(netDown>0)W.push({muc:'cao',ma:'mat-mang',text:'Mất mạng: '+cho+' hồ sơ đang dồn lại ở các bàn.',goi_y:'Có mạng lại thì chúng tự đổ về kho hồ sơ.'});
  if(no>=6)W.push({muc:'vua',ma:'chua-sao-luu',text:no+' hồ sơ mới chưa được sao lưu.',goi_y:'',nut:'Sao lưu ngay',run:()=>doAction('backup')});
  ROOMS.forEach(r=>{if(!r.online&&r.inbox)W.push({muc:'vua',ma:'viec-cho-'+r.id,text:r.staff+' có '+r.inbox+' việc chờ trong hộp thư nhưng chưa vào ca.',goi_y:'Claude của '+r.staff+' sẽ nhận khi máy bật.',sel:r.id})});
  if(readQ.length>=6)W.push({muc:'thap',ma:'doc-cham',text:'Toà Điều hành còn '+readQ.length+' hồ sơ chưa đọc.',goi_y:''});
  return W;
}
let watchOpen=false;
function renderOps(W,T){
  const key=JSON.stringify([W.map(w=>w.ma+w.text),T.map(t=>t.id+t.state+t.agent+(t.ket_qua||'').length),live?Math.floor(Date.now()/60000):0]);
  if(key===opsKey)return;opsKey=key;opsW=W;opsT=T;
  const nang=W.filter(w=>w.muc==='cao').length;
  $('watch-count').textContent=nang?nang+' cần làm ngay':'';
  {const n=W.filter(w=>w.muc==='cao'||w.muc==='vua').length,a=$('attn');a.hidden=!n;a.className='attn'+(nang?' cao':'');a.textContent=n+' việc cần để ý'}
  /* việc nặng và vừa hiện đủ; ghi chú nhẹ gập lại thành một dòng, ai cần mới mở */
  const one=(w,i)=>{const nut=(w.do&&live)||w.run?w.nut:w.kh?'Xem kế hoạch':w.ai&&ownerOf[w.ai]?'Xem bàn '+w.ai:w.sel?'Xem':'';
    return'<li class="'+esc(w.muc)+'"><p><b class="sev">'+(SEV[w.muc]||SEV.thap)+'</b>'+esc(w.text)+(w.goi_y?'<span class="g">'+esc(w.goi_y)+'</span>':'')+'</p>'+(w.nhap!=null&&live?'<label class="nhap"><span>'+esc(w.nhap_ten||'Tên nhân viên')+'</span><input data-nhap="'+esc(w.ma)+'" maxlength="'+(w.nhap_dai||30)+'" value="'+esc(opsNhap[w.ma]!=null?opsNhap[w.ma]:w.nhap)+'"></label>':'')+(nut?'<button type="button" class="btn" data-w="'+i+'">'+esc(nut)+'</button>':'')+'</li>'};
  const chinh=W.map((w,i)=>w.muc==='thap'?'':one(w,i)).join(''),nhe=W.map((w,i)=>w.muc==='thap'?one(w,i):'').join(''),soNhe=W.filter(w=>w.muc==='thap').length;
  watchEl.innerHTML=(chinh||'<li class="ok"><p><b class="sev">Ổn</b>Không có gì cần xử lý.</p></li>')
    +(soNhe?'<li class="more"><details'+(watchOpen?' open':'')+'><summary>'+soNhe+' ghi chú khác</summary><ul class="watch">'+nhe+'</ul></details></li>':'');
  {const d=watchEl.querySelector('.more details');if(d)d.addEventListener('toggle',()=>{watchOpen=d.open})}
  /* mỗi phiếu là một dòng trong ga của nó. Phiếu mới thì rơi vào chỗ; phiếu đổi ga thì trượt từ chỗ cũ sang chỗ mới và loé một vòng màu của ga */
  const mauCua=ten=>{const r=ownerOf[ten];return r?hex(r.e.col):''};
  const the=t=>{const luc=live?(t.state==='xong'?'xong '+ago(t.updated):'giao '+ago(t.created)):(t.state==='xong'?'xong lúc ':'giao lúc ')+t.at,st=t.state==='dang-lam'?'lam':t.state==='xong'?'xong':'cho',c=mauCua(t.staff),ai=t.agent?' ('+t.agent+')':'';
    return'<li data-pv="'+esc(t.id)+'"><button type="button" class="pv '+st+'" data-s="'+esc(t.staff)+'" title="Xem bàn của '+esc(t.staff)+'"><i class="nguoi" aria-hidden="true"'+(c?' style="--c:'+c+'"':'')+'>'+esc(String(t.staff||'?').charAt(0).toUpperCase())+'</i><span class="nd"><span class="tt">'+esc(t.title)+'</span><span class="tm">'
      +esc(st==='cho'?'Chờ '+t.staff+' nhận, '+luc:st==='lam'?t.staff+ai+' đang làm, '+luc:t.staff+ai+', '+luc)+'</span>'+(t.ket_qua?'<span class="tk">'+esc(short(t.ket_qua,120))+'</span>':'')+'</span></button>'+hienKhoi(t.hien,'v'+t.id)+(live&&!tramOn&&st==='xong'?laiKhoi(t):'')+'</li>'};
  const bd=$('board');let dangLam=0;
  const dg=document.activeElement,dgMa=dg&&dg.dataset&&bd.contains(dg)?dg.dataset.laiChu:'',dgCho=dgMa?[dg.selectionStart,dg.selectionEnd]:null;   /* đang gõ góp ý thì vẽ lại không làm mất chỗ gõ */
  truotPhieu(bd,()=>{
    [['cho','t-cho','n-cho','Chưa có việc nào chờ.'],['dang-lam','t-lam','n-lam','Chưa ai đang làm.'],['xong','t-xong','n-xong','Việc xong sẽ về đây, kèm kết quả.']].forEach(c=>{
      const ds=T.filter(t=>t.state===c[0]),ul=$(c[1]),nb=$(c[2]);if(c[0]==='xong')ds.reverse();if(c[0]==='dang-lam')dangLam=ds.length;ul.parentNode.classList.toggle('co',ds.length>0);
      if(nb.textContent!==String(ds.length)){nb.textContent=ds.length;if(!veFirst){nb.classList.remove('nay');void nb.offsetWidth;nb.classList.add('nay')}}
      ul.innerHTML=ds.length?ds.slice(0,30).map(the).join(''):'<li class="none">'+c[3]+'</li>';
      if(c[0]==='xong'){const b=$('xong-them'),du=Math.min(ds.length,30)-4,an=du<=0;if(b.hidden!==an)b.hidden=an;if(!an)b.textContent=ul.classList.contains('het')?'Thu gọn':'Xem thêm '+du+' việc đã xong'}});
    bd.classList.toggle('chay',dangLam>0);bd.style.setProperty('--dai',Math.max(120,bd.offsetHeight-120)+'px')},veFirst);
  if(dgMa){const o=bd.querySelector('[data-lai-chu="'+dgMa+'"]');if(o){o.focus();try{o.setSelectionRange(dgCho[0],dgCho[1])}catch(e){}}}
  T.forEach(t=>veSeen.add(t.id+t.state));veFirst=false;
  $('tasks-count').textContent=T.length?'':'Chưa có phiếu nào. Viết việc ở trên rồi bấm giao.';
}
$('ops').addEventListener('click',ev=>{
  const b=ev.target.closest('button');if(!b)return;
  if(b.dataset.w!=null){const w=opsW[+b.dataset.w];if(!w)return;
    if(w.do&&live){b.disabled=true;const inp=watchEl.querySelector('[data-nhap="'+w.ma+'"]');hostAct(inp?Object.assign({},w.do,{ten:inp.value.trim()}):w.do,'brain').then(()=>{opsKey=''})}else if(w.run)w.run();else if(w.kh)setCmd('kh');else{const id=w.sel||(ownerOf[w.ai]&&ownerOf[w.ai].id);if(id){stopTour();select(id,true)}}}
});
/* phiếu việc trên đường việc: bấm vào thì bay tới bàn của người nhận */
$('xong-them').addEventListener('click',()=>{$('t-xong').classList.toggle('het');opsKey='';renderOps(opsW,opsT)});
$('board').addEventListener('click',ev=>{const g=ev.target.closest('[data-lai-gui]');
  if(g){const id=g.dataset.laiGui,chu=(laiChu[id]||'').trim();if(chu.length<8){toast('Viết rõ chỗ nào chưa đạt, ít nhất 8 ký tự.',true);return}
    g.disabled=true;hostAct({do:'task_lai',staff:g.dataset.nv,id,gop_y:chu},(ownerOf[g.dataset.nv]||{}).id||'brain').then(j=>{if(!j.error){delete laiChu[id];laiMo.delete(id);knKey=''}opsKey='';renderOps(opsW,opsT)});return}
  const b=ev.target.closest('[data-s]');if(!b)return;const r=ownerOf[b.dataset.s];if(r){stopTour();select(r.id,true)}});
/* một tờ phiếu, ba cách gửi: giao cho một người, để đầu não chia việc, hoặc chỉ hỏi */
function lenhLoi(t){lenhErr.textContent=t;lenhErr.hidden=false;lenhIn.focus()}
/* vẽ lại một danh sách phiếu: phiếu mới thì rơi vào chỗ; phiếu đổi chỗ thì trượt từ chỗ cũ sang chỗ mới, đổi ga thì loé một vòng màu của ga */
function truotPhieu(goc,veLai,dau){
  const dong=!dau&&window.gsap&&!document.hidden&&!matchMedia('(prefers-reduced-motion:reduce)').matches,cu={};
  if(dong)goc.querySelectorAll('li[data-pv]').forEach(li=>{if(li.offsetParent){const r=li.getBoundingClientRect();cu[li.dataset.pv]=[r.left,r.top,li.parentNode.id]}});
  veLai();
  if(dong)goc.querySelectorAll('li[data-pv]').forEach(li=>{if(!li.offsetParent)return;const o=cu[li.dataset.pv],r=li.getBoundingClientRect();
    if(!o){gsap.from(li,{y:-24,opacity:0,scale:.95,duration:.65,ease:'back.out(1.7)',clearProps:'all'});return}
    const dx=o[0]-r.left,dy=o[1]-r.top;if(Math.abs(dx)<2&&Math.abs(dy)<2)return;const doiGa=o[2]!==li.parentNode.id;
    gsap.fromTo(li,{x:dx,y:dy,position:'relative',zIndex:3},{x:0,y:0,duration:doiGa?.85:.5,ease:doiGa?'expo.out':'power3.out',clearProps:'all'});
    if(doiGa){const p=li.firstChild;p.classList.remove('pv-vua');void p.offsetWidth;p.classList.add('pv-vua')}});
}
function lenhXong(dich){const chu=lenhIn.value.trim();lenhIn.value='';lenhIn.style.height='';lenhErr.hidden=true;bayPhieu(chu,dich||'brain')}
/* giao xong một việc: tia lửa bắn ra ở nút bấm, tấm phiếu bay theo đường vồng tới đúng phòng hay đúng bàn trong văn phòng 3D, tới nơi thì loang một vòng sáng */
const tmpB=V(0,0,0);
function diemTren(id){   /* chỗ của một phòng hay một bàn trên màn hình; không thấy văn phòng thì trả về rỗng */
  if(!ready3d||!STAR[id])return null;const r=canvas.getBoundingClientRect();if(r.width<240||r.bottom<120||r.top>innerHeight-120)return null;
  entPos(id,tmpB);tmpB.y=2.4;tmpB.project(cam);if(tmpB.z>1)return null;
  const x=r.left+(tmpB.x+1)/2*r.width,y=r.top+(1-tmpB.y)/2*r.height;return x<r.left+8||x>r.right-8||y<r.top+8||y>r.bottom-8?null:{x,y}}
/* nút ga đầu của đường việc trên trang Giao việc: việc qua quản lý thì ga kế hoạch, còn lại ga Chờ nhận. Chỉ hỏi thì không bay */
function diemGa(){if(lenhKieu==='hoi')return null;const n=lenhKieu==='kh'&&!$('lon').hidden?$('lon').querySelector('.nut'):$('n-cho');if(!n||!n.offsetParent)return null;
  const r=n.getBoundingClientRect();return r.bottom<0||r.top>innerHeight?null:{n,d:{x:r.left+r.width/2,y:r.top+r.height/2}}}
function tiaLua(x,y){
  for(let i=0;i<14;i++){const e=document.createElement('i');e.className='tia';document.body.appendChild(e);
    const a=-PI/2+rnd(-1.25,1.25),v=rnd(90,230),vx=Math.cos(a)*v,vy=Math.sin(a)*v,o={t:0};
    gsap.to(o,{t:1,duration:rnd(.45,.8),ease:'power1.out',onUpdate(){const t=o.t;gsap.set(e,{x:x+vx*t,y:y+vy*t+190*t*t,rotation:Math.atan2(vy+380*t,vx)*180/PI,opacity:1-t*t,scaleX:1-.5*t})},onComplete(){e.remove()}})}}
function vongLan(x,y){for(let i=0;i<2;i++){const e=document.createElement('i');e.className='gon';document.body.appendChild(e);gsap.fromTo(e,{x,y,scale:.15,opacity:.95},{scale:1,opacity:0,duration:.9,delay:i*.16,ease:'power2.out',onComplete(){e.remove()}})}}
/* một tấm phiếu bay theo đường vồng từ a tới b, để lại vệt sáng. nho: bay vào văn phòng thì nhỏ dần, bay ra thì lớn dần */
function bayGiua(a,b,chu,nho,xong){
  const p=document.createElement('div');p.className='bay';p.innerHTML='<i></i><span></span>';p.lastChild.textContent=short(chu,36);document.body.appendChild(p);
  const cx=(a.x+b.x)/2,cy=Math.min(a.y,b.y)-Math.max(110,Math.abs(a.x-b.x)*.2),tt={t:0},s0=nho?1:.3,s1=nho?.3:1;let dem=0;
  gsap.set(p,{x:a.x-12,y:a.y-17,transformOrigin:'12px 50%',opacity:0,scale:s0*.9});
  gsap.timeline()
    .to(p,{opacity:1,scale:s0,duration:.22,ease:'back.out(2)'})
    .to(tt,{t:1,duration:1,ease:'power2.inOut',onUpdate(){const t=tt.t,u=1-t,x=u*u*a.x+2*u*t*cx+t*t*b.x,y=u*u*a.y+2*u*t*cy+t*t*b.y;gsap.set(p,{x:x-12,y:y-17,scale:s0+(s1-s0)*t});
      if(++dem%3===0&&t>.08&&t<.95){const v=document.createElement('i');v.className='vet';document.body.appendChild(v);gsap.fromTo(v,{x,y,opacity:.8,scale:.5+.5*(s0+(s1-s0)*t)},{opacity:0,scale:.1,duration:.55,ease:'power1.out',onComplete(){v.remove()}})}}},'+=.12')
    .to(p,{opacity:0,duration:.16},'-=.14')
    .add(()=>{p.remove();if(xong)xong()});
}
function bayPhieu(chu,id){
  if(!window.gsap||matchMedia('(prefers-reduced-motion:reduce)').matches){flare(id,1.6);return}
  const nut=$('kh-btn').getBoundingClientRect();tiaLua(nut.left+nut.width/2,nut.top+6);
  const ga=diemTren(id)?null:diemGa(),d=diemTren(id)||(ga&&ga.d);if(!d){flare(id,1.6);return}
  const o=lenhIn.getBoundingClientRect();bayGiua({x:o.left+28,y:o.top+22},d,chu,true,()=>{vongLan(d.x,d.y);flare(id,1.8);if(ga){ga.n.classList.remove('nay');void ga.n.offsetWidth;ga.n.classList.add('nay')}});
}
/* ba cách gửi một việc: để quản lý chia, giao thẳng một người, hoặc chỉ hỏi. Chọn cách nào thì lời giải thích và chữ trên nút đổi theo */
const KIEU={kh:['Giao cho quản lý','Quản lý chia việc, chọn người, duyệt theo điều lệ và soát kết quả. Việc ngoài điều lệ mới chuyển lên người điều hành.'],
  giao:['Giao việc','Một người làm trọn việc này. Chọn người, và chọn vai nếu chỉ trợ lý giữ vai đó được nhận.'],
  hoi:['Gửi câu hỏi','Toà Điều hành trả lời ngay bên dưới, không giao cho ai.']};
let lenhKieu='kh';
function tenNut(){const r=R[quickWho.value];$('lenh-nut').textContent=lenhKieu==='giao'&&r?'Giao cho '+r.staff:KIEU[lenhKieu][0]}
function datKieu(k){if(!KIEU[k])return;lenhKieu=k;const r=$('lenh-kieu').querySelector('input[value="'+k+'"]');if(r&&!r.checked)r.checked=true;
  const c=$('lenh-chon'),an=k!=='giao';if(c.hidden!==an)c.hidden=an;$('lenh-giai').textContent=KIEU[k][1];tenNut()}
$('lenh-kieu').addEventListener('change',ev=>{if(ev.target.name==='kieu')datKieu(ev.target.value)});
/* duyệt một kế hoạch cũng bắn tia lửa ở nút, như lúc giao việc */
$('kh-ds').addEventListener('click',ev=>{const b=ev.target.closest('[data-ok]');if(b&&window.gsap&&!matchMedia('(prefers-reduced-motion:reduce)').matches){const r=b.getBoundingClientRect();tiaLua(r.left+r.width/2,r.top+4)}});
quickWho.addEventListener('change',tenNut);
async function guiLenh(kieu){
  const t=lenhIn.value.trim();
  if(kieu==='giao'){const r=R[quickWho.value];
    if(!r)return lenhLoi('Chưa có ai để giao việc.');
    if(t.length<8)return lenhLoi('Viết rõ việc cần giao, ít nhất 8 ký tự.');
    if(t.length>600)return lenhLoi('Việc giao cho một người dài tối đa 600 ký tự. Việc dài hơn thì bấm “Giao cho quản lý”.');
    lenhXong(r.id);giveStaff(r,t,quickVai.value)}
  else if(kieu==='kh'){
    if(t.length<15)return lenhLoi('Viết rõ mục tiêu, ít nhất 15 ký tự: cần làm gì, cho ai, hạn khi nào.');
    if(!live){lenhXong('brain');demoLap(t);return}
    const btn=$('kh-btn');btn.disabled=true;const j=await hostAct({do:'plan',muc_tieu:t},'brain');btn.disabled=false;
    if(!j.error){lenhXong('brain');LIVE.ke_hoach=[{id:j.id,muc_tieu:t,tt:'dang-lap',ghi_chu:'',buoc:[],loi:[],canh_bao:[]}].concat(LIVE.ke_hoach||[]);renderKh(true);setCmd('kh')}}
  else{
    if(!t)return lenhLoi('Viết câu hỏi trước khi gửi.');
    if(t.length>300)return lenhLoi('Câu hỏi dài tối đa 300 ký tự.');
    if(asking)return lenhLoi('Toà Điều hành đang trả lời câu trước, chờ một chút.');
    lenhXong('brain');askBrain(t)}
}
$('lenh').addEventListener('submit',ev=>{ev.preventDefault();guiLenh(lenhKieu)});
lenhIn.addEventListener('input',()=>{lenhErr.hidden=true;lenhIn.style.height='auto';lenhIn.style.height=Math.min(lenhIn.scrollHeight,260)+'px'});
lenhIn.addEventListener('keydown',ev=>{if(ev.key==='Enter'&&(ev.ctrlKey||ev.metaKey)){ev.preventDefault();guiLenh(lenhKieu)}});
function updOps(){
  /* vai công ty soạn sẵn: chọn một vai thì chỉ tác nhân giữ vai đó nhận việc */
  {const vs=live?(LIVE.vai||[]):[],kv=vs.map(v=>v.name).join('|');if(kv!==quickVai.dataset.k){quickVai.dataset.k=kv;const cu=quickVai.value;
    quickVai.innerHTML='<option value="">Vai: bất kỳ</option>'+vs.map(v=>'<option value="'+esc(v.name)+'" title="'+esc(v.desc+' Kỹ năng: '+v.skills.join(', '))+'">Vai: '+esc(v.name)+'</option>').join('');quickVai.value=cu;quickVai.hidden=!vs.length}}
  const k=ROOMS.map(r=>r.staff).join('|');if(k!==whoKey){whoKey=k;const v=quickWho.value;quickWho.innerHTML=ROOMS.map(r=>'<option value="'+r.id+'">'+esc(r.staff)+'</option>').join('');if(R[v])quickWho.value=v;tenNut()}
  renderOps(live?(LIVE.watch||[]):demoWatch(),live?(LIVE.tasks||[]):DEMO_T);
  renderKh();
  renderQl();renderKn();renderTk();
  renderLich();
  renderTl();
  renderTram();
}

/* ================= việc lớn: đầu não lập kế hoạch, người điều hành duyệt, trung tâm giao lần lượt ================= */
const khDs=$('kh-ds'),khSua={},khMo={};let khKey='',DEMO_KH=[];
khDs.addEventListener('toggle',ev=>{const d=ev.target;if(d.dataset&&d.dataset.khmo)khMo[d.dataset.khmo]=d.open},true);
const KH_TT={'dang-lap':'Đầu não đang lập','cho-duyet':'Chờ duyệt','dang-chay':'Đang chạy','xong':'Xong','bo':'Đã bỏ','loi':'Chưa lập được'};
const B_TT={'cho':'Chờ bước trước','da-giao':'Đã giao, chờ nhận','dang-lam':'Đang làm','xong':'Xong','tra-lai':'Bị trả lại'};
const khList=()=>(live?(LIVE.ke_hoach||[]):DEMO_KH).filter(p=>p.tt!=='bo');
/* quản lý thường trực: đang trực hay không, và các quyết định gần nhất kèm lý do */
var qlKey='',opsNhap={},knKey='';
/* kinh nghiệm đã rút: bàn nào, vai nào, từ việc gì, ai góp ý, đã dặn lại mấy lần; dòng nào không đúng thì bỏ */
/* tài khoản Bàn Việc của từng bàn: cấp mật khẩu tạm, chọn loại văn phòng hay kế toán, khoá. Ô mật khẩu đang có chữ thì không vẽ lại, để không mất chữ đang gõ */
var tkKey='',tkTam={},tkLai={ten:'',luc:0};
function renderTk(){
  const el=$('tk-hop');if(!el)return;if(!live||tramOn){el.hidden=true;return}
  const dm=(LIVE.doi_may||{}).nguoi,ds=(LIVE.staff||[]).filter(u=>u.name!==dm),k=JSON.stringify([ds.map(u=>[u.name,u.tai_khoan,(u.devices||[]).map(d=>d.name)]),Object.keys(tkTam),Math.floor((LIVE.now||0)/60)]);el.hidden=false;if(k===tkKey)return;tkKey=k;
  const co=ds.filter(u=>(u.tai_khoan||{}).co).length;$('tk-dem').textContent=ds.length?'('+co+'/'+ds.length+' bàn đã có)':'';
  $('tk-ds').innerHTML=ds.map(u=>{const t=u.tai_khoan||{},kt=(t.quyen||[]).indexOf('ke-toan')>=0,n=esc(u.name),may=(u.devices||[]).map(d=>d.name).filter(Boolean).join(', ');
    return'<li class="'+(t.co&&!t.khoa?'':'tat')+'"><b>Bàn '+n+(may?', máy '+esc(may):', chưa ghép máy nào')+'</b>'
      +(!t.co?'Chưa có tài khoản: Bàn Việc trên máy này chưa vào được.':t.khoa?'Tài khoản đang khoá.'+(t.ten?' Người dùng: '+esc(t.ten)+'.':''):t.tam?'Đã cấp mật khẩu tạm '+ago(t.luc)+'. Người dùng chưa đặt tên và mật khẩu mới.':'Người dùng: '+esc(t.ten||'chưa ghi tên')+'. Đã đặt mật khẩu riêng '+ago(t.doi_luc)+'.')+(t.co?(kt?' Tài khoản kế toán: Bàn Việc mở ra màn hình bỏ sổ sách.':' Tài khoản văn phòng.'):'')
      +(tkTam[u.name]?'<p class="tk-tam">Mật khẩu tạm của bàn '+n+':<br><code>'+esc(tkTam[u.name])+'</code><button type="button" class="btn" data-tk-chep="'+n+'">Chép</button><button type="button" class="btn" data-tk-an="'+n+'">Đã đưa xong</button><br>Chỉ hiện lần này. Đưa cho người dùng bàn này; lần đầu mở Bàn Việc họ phải đặt tên và mật khẩu mới.</p>':'')
      +'<div class="tk-o"><fieldset class="tk-loai"><legend>Loại tài khoản</legend><label><input type="radio" name="tk-loai-'+n+'" value="vp" data-tk-loai="'+n+'"'+(kt?'':' checked')+'> Văn phòng</label><label><input type="radio" name="tk-loai-'+n+'" value="kt" data-tk-loai="'+n+'"'+(kt?' checked':'')+'> Kế toán</label></fieldset>'
      +'<button type="button" class="btn" data-tk-cap="'+n+'">'+(t.co?'Cấp lại mật khẩu tạm':'Cấp mật khẩu tạm')+'</button>'+(t.co?'<button type="button" class="btn" data-tk-khoa="'+n+'">'+(t.khoa?'Mở khoá':'Khoá')+'</button>':'')+'</div></li>'}).join('')
    ||'<li class="none">Chưa có bàn nhân viên nào trong kho.</li>';
}
function renderKn(){
  const el=$('kn-hop');if(!el)return;if(!live||tramOn){el.hidden=true;return}
  const kn=LIVE.kinh_nghiem||{},ds=kn.ds||[],k=JSON.stringify([kn.bat,ds.map(x=>[x.id,x.dat,x.dung]),Math.floor((LIVE.now||0)/60)]);if(k===knKey)return;knKey=k;
  el.hidden=false;$('kn-dem').textContent=ds.length?'('+ds.length+')':'';
  $('kn-ds').innerHTML=ds.map(x=>'<li><b>Bàn '+esc(x.ban)+(x.vai?', vai '+esc(x.vai):'')+'</b>Việc “'+esc(short(x.viec||'',80))+'”: '+esc(x.chu)
    +'<small>'+(x.nguon==='chu'?'Người điều hành góp ý':'Quản lý góp ý')+' '+ago(x.luc)+(x.dat?', làm lại thì đạt':'')+'. '+(x.dung?'Đã dặn lại '+x.dung+' lần.':'Chưa dặn lại lần nào.')+'</small><button type="button" class="btn" data-kn="'+esc(x.id)+'">Bỏ</button></li>').join('')
    ||'<li class="none">'+(kn.bat===false?'Sổ kinh nghiệm đang tắt trong cấu hình.':'Chưa có kinh nghiệm nào. Khi một kết quả bị trả lại kèm góp ý, góp ý đó hiện ở đây.')+'</li>';
}
$('watch').addEventListener('input',ev=>{const t=ev.target;if(t.dataset&&t.dataset.nhap)opsNhap[t.dataset.nhap]=t.value});
function renderQl(){
  const el=$('ql');if(!el)return;if(!live){el.hidden=true;return}
  const q=LIVE.quan_ly||{},now=LIVE.now||Date.now()/1000,k=JSON.stringify([q.bat,q.claude,now-q.nhip>200,q.dieu_le,q.so_tay,q.tien_le,q.cho_chu,(q.qd||[]).map(d=>d.luc+(d.hoan?'x':'')),q.hom_nay,Math.floor(now/60)]);if(k===qlKey)return;qlKey=k;
  const yeu=!q.bat||!q.claude||!q.nhip||now-q.nhip>200,n=$('ql-noi');n.className='noi'+(yeu?' yeu':'');
  n.innerHTML='<span>'+(!q.bat?'Quản lý đang tắt trong cấu hình.':!q.claude?'Chưa tìm thấy Claude Code trên máy chủ nên quản lý chưa trực được.':!q.nhip||now-q.nhip>200?'Quản lý không trực hơn ba phút. Thử khởi động lại máy chủ.':'Đang trực, mỗi phút xem một lần có việc gì cần quyết.')
    +'<small>'+(q.hom_nay?'Hôm nay tự quyết '+q.hom_nay[0]+' việc, chuyển lên người điều hành '+q.hom_nay[1]+' việc. ':'')+(q.lan_cuoi?'Lần quyết gần nhất: '+ago(q.lan_cuoi)+'. ':'Từ lúc máy chủ chạy chưa có việc nào cần quyết. ')+(q.cho_chu?q.cho_chu+' việc đã chuyển lên người điều hành. ':'')+(q.so_tay?'Sổ tay: '+esc(q.so_tay)+'. ':'')+(q.tien_le?'Đang theo '+q.tien_le+' tiền lệ đã quyết. ':'')+(q.dieu_le?'Điều lệ: '+esc(q.dieu_le):'Chưa có điều lệ; quản lý sẽ tạo bản mẫu ở lần quyết đầu.')+'</small></span>';
  const goDuoc=d=>!d.hoan&&((d.ma||'').indexOf('khd:')===0&&d.quyet==='duyet'||(d.ma||'').indexOf('khs:')===0&&d.quyet==='dat');
  $('ql-ds').innerHTML=(q.qd||[]).slice(0,8).map(d=>'<li class="'+(d.quyet==='hoi-chu'?'hoi':'')+(d.hoan?' go':'')+'"><b>'+esc(d.hoan?'Đã gỡ: '+d.nghia:d.quyet==='hoi-chu'?'Chuyển lên người điều hành':'Đã quyết: '+d.nghia)+'</b>'+esc(short(d.viec,150))+'<small>'+esc(d.ly_do||'không ghi lý do')+' '+ago(d.luc)+'</small>'
    +(goDuoc(d)?'<button type="button" class="btn" data-go="'+d.luc+'">Gỡ quyết định này</button>':'')+'</li>').join('')
    ||'<li class="none">Chưa có quyết định nào. Khi có phiếu xin tài liệu cần duyệt, kế hoạch chờ duyệt hay bước việc bị trả lại, quyết định hiện ở đây.</li>';
}
/* thẻ Tài liệu: đếm theo loại, tìm, mở file trên màn hình máy chủ */
var tlKey='',tlLoai='',tlLan=0;
async function tlTim(){
  const q=$('tl-q').value.trim(),lan=++tlLan,ds=$('tl-ds');
  if(!q&&!tlLoai){ds.innerHTML='<li class="none">Gõ tên khách, số hợp đồng hay địa chỉ rồi bấm Tìm, hoặc chọn một loại ở trên.</li>';return}
  let j;try{const r=await fetch('/api/act',{method:'POST',headers:{'Content-Type':'application/json','X-DauNao':'1'},body:JSON.stringify({do:'doc_tim',q,loai:tlLoai})});j=await r.json()}catch(e){j={error:'Không gọi được máy chủ.'}}
  if(lan!==tlLan)return;
  if(j.error){ds.innerHTML='<li class="none">'+esc(j.error)+'</li>';return}
  ds.innerHTML=(j.ds||[]).map(d=>'<li><b>'+esc(d.ten)+'</b>'+(d.ten!==d.file?esc(d.file):'')+'<small>'+esc((d.loai?d.loai+', ':'')+d.o+', '+d.ngay+', '+d.kb+' KB')+(d.ban_sao?', có '+d.ban_sao+' bản giống hệt ở chỗ khác':'')+'</small>'
    +'<span class="nut2"><button type="button" class="btn" data-mo="'+d.id+'">Mở</button><button type="button" class="btn" data-mo="'+d.id+'" data-tm="1">Mở thư mục</button><button type="button" class="btn" data-sua="'+d.id+'" data-loai="'+esc(d.loai||'')+'" data-ten="'+esc(d.co_ten?d.ten:'')+'">Xếp lại</button></span></li>').join('')
    ||'<li class="none">Không thấy tài liệu nào khớp. Thử ít chữ hơn, hoặc bỏ chọn loại.</li>';
}
function renderTl(){
  const el=$('khotl');if(!el)return;if(!live||tramOn){el.hidden=true;return}el.hidden=false;
  const m=LIVE.muc_luc||{},k=JSON.stringify([m,tlLoai]);if(k===tlKey)return;tlKey=k;
  $('tl-dem').textContent=(m.tong||0)+' tài liệu trong sổ'+(m.cho_ten?', '+m.cho_ten+' đang chờ đặt tên':'');
  const muc=Object.keys(m.muc||{}).filter(x=>x).map(x=>[x,x,m.muc[x]]);if(m.cho_ten)muc.push(['chua','Chưa đặt tên',m.cho_ten]);
  {const c=m.chot||{},e=$('tl-chot'),g=m.goi||[],t=(c.ngay&&c.tong?'Chốt ngày '+c.ngay.split('-').reverse().slice(0,2).join('/')+': nhận '+c.tong+' file từ '+c.so_ban+' bàn, đã xếp '+c.co_ten+(c.khong_doc?', '+c.khong_doc+' file không đọc được':'')+(c.cho?', '+c.cho+' file còn chờ':'')+'. ':'')
    +(m.mau?'Máy đang giữ '+m.mau+' mẫu bạn đã tự tay xếp. ':'')+(g[0]?'Hôm nay đã gọi đầu não '+g[0]+' lần để đặt tên'+(g[1]?' (trần '+g[1]+')':'')+'.':'');e.textContent=t;e.hidden=!t}
  $('tl-muc').innerHTML=muc.map(x=>'<button type="button" data-loai="'+esc(x[0])+'" aria-pressed="'+(tlLoai===x[0])+'">'+esc(x[1])+'<b>'+x[2]+'</b></button>').join('');
  if(!$('tl-ds').childElementCount)tlTim();
}
if($('khotl')){
  $('tl-f').addEventListener('submit',ev=>{ev.preventDefault();tlTim()});
  $('tl-muc').addEventListener('click',ev=>{const b=ev.target.closest('[data-loai]');if(!b)return;tlLoai=tlLoai===b.dataset.loai?'':b.dataset.loai;tlKey='';renderTl();tlTim()});
  $('tl-ds').addEventListener('click',async ev=>{const b=ev.target.closest('[data-mo]');if(!b)return;b.disabled=true;await hostAct({do:'doc_mo',id:+b.dataset.mo,thu_muc:b.dataset.tm?1:0},'kho');b.disabled=false});
  /* xếp lại: người điều hành tự chọn mục và đặt tên; máy giữ làm mẫu cho tài liệu cùng kiểu về sau */
  $('tl-ds').addEventListener('click',async ev=>{const b=ev.target.closest('[data-sua],[data-luu],[data-thoi]');if(!b)return;const li=b.closest('li');
    if(b.dataset.thoi!==undefined){li.querySelector('.tl-sua').remove();return}
    if(b.dataset.sua){if(li.querySelector('.tl-sua'))return;const f=document.createElement('div');f.className='tl-sua';
      f.innerHTML='<label class="vh" for="tl-sl-'+b.dataset.sua+'">Mục</label><select id="tl-sl-'+b.dataset.sua+'">'+((LIVE.muc_luc||{}).loai||[]).map(x=>'<option'+(x===b.dataset.loai?' selected':'')+'>'+esc(x)+'</option>').join('')+'</select>'
        +'<label class="vh" for="tl-st-'+b.dataset.sua+'">Tên rõ ràng</label><input id="tl-st-'+b.dataset.sua+'" maxlength="100" placeholder="Loại giấy tờ - bên liên quan - số hoặc ngày" value="'+esc(b.dataset.ten||'')+'">'
        +'<button type="button" class="btn go" data-luu="'+b.dataset.sua+'">Lưu</button><button type="button" class="btn" data-thoi>Thôi</button>';li.appendChild(f);f.querySelector('input').focus();return}
    const f=li.querySelector('.tl-sua');b.disabled=true;const j=await hostAct({do:'doc_sua',id:+b.dataset.luu,loai:f.querySelector('select').value,ten:f.querySelector('input').value},'kho');b.disabled=false;if(!j.error){tlKey='';tlTim()}});
}
/* cột việc: một hàng thẻ, mỗi lúc mở một bảng, mở trang luôn là thẻ đầu. Bảng nào trang đang ẩn (chưa có ở chế độ này) thì thẻ của nó cũng ẩn.
   Dùng cho cả cột giao việc của máy chủ lẫn cột của Bàn Việc trên máy nhân viên. Trả về hàm mở một bảng theo mã */
function dungThe(ben,dau){
  const nut=[].slice.call(ben.querySelectorAll('[data-the]')),gach=ben.querySelector('.gach');let dang=dau;
  function ve(hieu){
    nut.forEach(b=>{const an=$(b.dataset.the).hidden;if(b.hidden!==an)b.hidden=an});   /* chỉ ghi khi đổi: ghi lại cùng giá trị cũng đánh thức bộ theo dõi và trang quay vòng mãi */
    const mo_=$(dang).hidden?dau:dang;
    nut.forEach(b=>{const p=$(b.dataset.the),mo=b.dataset.the===mo_;b.setAttribute('aria-selected',mo);b.tabIndex=mo?0:-1;p.classList.toggle('an',!mo);if(mo&&hieu){p.classList.remove('mo');void p.offsetWidth;p.classList.add('mo')}
      if(mo){gach.style.width=Math.max(8,b.offsetWidth-20)+'px';gach.style.transform='translateX('+(b.offsetLeft+10)+'px)'}});
    const bt=nut.find(b=>b.dataset.the===mo_);if(bt&&window.doiTrang)window.doiTrang(bt,$(mo_));
  }
  /* đổi bảng khi đang cuộn sâu thì đưa đầu cột về ngay dưới thanh trên */
  /* đổi trang thì về đầu trang: mỗi trang đọc từ trên xuống */
  const len=()=>{if(window.cuonMuot)window.cuonMuot.scrollTo(0,{immediate:true});else window.scrollTo(0,0)};
  ben.querySelector('.the').addEventListener('click',ev=>{const b=ev.target.closest('[data-the]');if(!b||b.dataset.the===dang)return;dang=b.dataset.the;ve(true);len()});
  ben.querySelector('.the').addEventListener('keydown',ev=>{const toi=ev.key==='ArrowRight'||ev.key==='ArrowDown',lui=ev.key==='ArrowLeft'||ev.key==='ArrowUp';if(!toi&&!lui)return;const mo=nut.filter(b=>!b.hidden),i=mo.findIndex(b=>b.getAttribute('aria-selected')==='true'),b=mo[(i+(toi?1:mo.length-1))%mo.length];ev.preventDefault();b.click();b.focus()});
  {const mo=new MutationObserver(()=>ve(false));nut.forEach(b=>mo.observe($(b.dataset.the),{attributes:true,attributeFilter:['hidden']}))}
  window.addEventListener('resize',()=>ve(false));if(document.fonts&&document.fonts.ready)document.fonts.ready.then(()=>ve(false));
  ve(false);return t=>{if($(t)&&!$(t).hidden&&dang!==t){dang=t;ve(true)}};
}
if(!(live&&LIVE.tram))window.moThe=dungThe($('ben'),'tq');   /* Bàn Việc có danh sách trang riêng (cb); trang Sơ đồ chuyển sang đó */
new MutationObserver(()=>{const n=$('watch').querySelectorAll(':scope>li.cao,:scope>li.vua').length;$('the-n').textContent=n?String(n):''}).observe($('watch'),{childList:true});
/* bảng và biểu đồ trong kết quả: máy chủ đã kiểm dữ liệu, trang chỉ dựng từ dữ liệu, không nhận mã nào từ trợ lý */
const hienMo=new Set(),boKhoi=s=>String(s||'').replace(/```[ \t]*(bang|bieu-do|bảng|biểu đồ)[\s\S]*?```/gi,' ');
function hienKhoi(hs,ma){
  if(!hs||!hs.length)return'';
  const so=v=>Number(v).toLocaleString('vi-VN',{maximumFractionDigits:2});
  const mot=h=>{const ten=h.ten?'<b>'+esc(h.ten)+'</b>':'';
    if(h.kieu==='bang')return'<div class="hb">'+ten+'<div class="hcuon"><table><thead><tr>'+h.cot.map(c=>'<th scope="col">'+esc(c)+'</th>').join('')+'</tr></thead><tbody>'+h.dong.map(r=>'<tr>'+r.map(c=>'<td>'+esc(c)+'</td>').join('')+'</tr>').join('')+'</tbody></table></div></div>';
    const mx=Math.max.apply(null,h.so.map(Math.abs))||1;
    return'<div class="hb">'+ten+'<dl class="hc">'+h.nhan.map((n,i)=>'<dt>'+esc(n)+'</dt><dd'+(h.so[i]<0?' class="am"':'')+'><i style="width:'+Math.max(1,Math.round(Math.abs(h.so[i])/mx*100))+'%"></i><span>'+so(h.so[i])+'</span></dd>').join('')+'</dl></div>'};
  const co=k=>hs.some(h=>h.kieu===k),nhan=co('bang')&&co('cot')?'Xem bảng và biểu đồ':co('bang')?'Xem bảng':'Xem biểu đồ';
  return'<details class="hien" data-hien="'+esc(ma)+'"'+(hienMo.has(ma)?' open':'')+'><summary>'+nhan+'</summary>'+hs.map(mot).join('')+'</details>'}
document.addEventListener('toggle',ev=>{const d=ev.target;if(d.dataset&&d.dataset.hien){if(d.open)hienMo.add(d.dataset.hien);else hienMo.delete(d.dataset.hien)}
  if(d.dataset&&d.dataset.lai){if(d.open){laiMo.add(d.dataset.lai);const o=d.querySelector('textarea');if(o&&document.activeElement!==o)o.focus()}else laiMo.delete(d.dataset.lai)}},true);
/* trả lại một việc đã xong kèm góp ý: máy chủ giao lại cho đúng bàn đó, và bàn đó nhớ góp ý cho các lần sau */
const laiMo=new Set(),laiChu={};
function laiKhoi(t){return'<details class="hien lai" data-lai="'+esc(t.id)+'"'+(laiMo.has(t.id)?' open':'')+'><summary>Làm lại kèm góp ý</summary><div class="lai-o"><textarea data-lai-chu="'+esc(t.id)+'" rows="2" maxlength="600" placeholder="Chỗ nào chưa đạt, cần sửa gì" aria-label="Góp ý cho việc này">'+esc(laiChu[t.id]||'')+'</textarea><button type="button" class="btn" data-lai-gui="'+esc(t.id)+'" data-nv="'+esc(t.staff)+'">Giao lại</button></div></details>'}
$('board').addEventListener('input',ev=>{const o=ev.target;if(o.dataset&&o.dataset.laiChu)laiChu[o.dataset.laiChu]=o.value});
/* việc định kỳ: danh sách, lần chạy tới, và số lần máy chủ đã gọi AI hôm nay so với trần */
var lichKey='';
function renderLich(){
  const el=$('lich');if(!el)return;if(!live||tramOn){el.hidden=true;return}el.hidden=false;
  const ds=LIVE.lich||[],ai=LIVE.goi_ai||{},vs=(LIVE.vai||[]).map(v=>v.name),ng=ROOMS.map(r=>r.staff);
  const dm=LIVE.doi_may||{};const k=JSON.stringify([ds.map(l=>[l.id,l.bat,l.toi,l.so_lan,l.loi]),ai.so,ai.tran,vs,ng,dm]);if(k===lichKey)return;lichKey=k;
  $('doi-may').textContent=dm.bat?'Đội máy chủ đang bật: '+((dm.vai||[]).length?(dm.vai||[]).length+' trợ lý giữ các vai '+dm.vai.join(', ')+', làm việc trong Nhan-vien\\'+dm.nguoi+'.':'đang mở trợ lý.')+((dm.thieu||[]).length?' Vai chưa ghi kỹ năng nên chưa có trợ lý: '+dm.thieu.join(', ')+'.':''):'Đội máy chủ đang tắt. Bật lên thì mỗi vai có một trợ lý chạy ngay trên máy chủ, nhận việc như một nhân viên.';
  const dn=$('doi-may-nut');dn.dataset.doi=dm.bat?'doi_may_tat':'doi_may_bat';dn.textContent=dm.bat?'Tắt đội máy chủ':'Bật đội máy chủ';
  $('lich-ai').textContent='AI hôm nay: '+(ai.so||0)+(ai.tran?' / '+ai.tran+' lần':' lần');
  $('lich-ds').innerHTML=ds.map(l=>'<li class="'+(l.bat?'':'tat')+'"><b>'+esc(l.ten)+'</b>'+esc(l.mo_ta)+(l.kieu==='lon'?', đầu não lập kế hoạch':', giao '+esc(l.nguoi)+(l.vai?' (vai '+esc(l.vai)+')':''))
    +'<small>'+(l.bat?(l.toi?'Lần tới: '+esc(l.toi)+'. ':''):'Đang tạm dừng. ')+'Đã chạy '+(l.so_lan||0)+' lần.'+(l.loi?' Kỳ gần nhất không giao được: '+esc(l.loi):'')+'</small>'
    +'<span class="nut2"><button type="button" class="btn" data-lich="lich_bat" data-id="'+esc(l.id)+'">'+(l.bat?'Tạm dừng':'Chạy lại')+'</button><button type="button" class="btn" data-lich="lich_del" data-id="'+esc(l.id)+'">Xoá</button></span></li>').join('')
    ||'<li class="none">Chưa có việc định kỳ nào. Đặt một việc, trung tâm tự giao đúng giờ mỗi kỳ.</li>';
  const sn=$('lich-nguoi'),sv=$('lich-vai'),cn=sn.value,cv=sv.value;
  sn.innerHTML='<option value="">Đầu não lập kế hoạch</option>'+ng.map(n=>'<option>'+esc(n)+'</option>').join('');sn.value=ng.indexOf(cn)>=0?cn:(ng[0]||'');
  sv.innerHTML='<option value="">Không cần vai</option>'+vs.map(n=>'<option>'+esc(n)+'</option>').join('');sv.value=vs.indexOf(cv)>=0?cv:'';
}
if($('lich')){
  const nh=$('lich-nhip'),doi=()=>{$('lich-thu-l').hidden=nh.value!=='tuan';$('lich-ngay-l').hidden=nh.value!=='thang';$('lich-muc-l').hidden=nh.value!=='tai-lieu';$('lich-gio-l').hidden=nh.value==='tai-lieu'};nh.addEventListener('change',doi);doi();
  $('lich-f').addEventListener('submit',async ev=>{ev.preventDefault();const f=ev.target,d=Object.fromEntries(new FormData(f)),b=f.querySelector('button');
    d.do='lich_add';d.kieu=d.nguoi?'viec':'lon';b.disabled=true;const j=await hostAct(d,'brain');b.disabled=false;if(!j.error){f.ten.value='';f.viec.value='';f.closest('details').open=false}});
  $('lich').addEventListener('click',async ev=>{const b=ev.target.closest('button');if(!b)return;
    if(b.dataset.lich){b.disabled=true;await hostAct({do:b.dataset.lich,id:b.dataset.id},'brain');b.disabled=false}
    else if(b.dataset.doi){b.disabled=true;await hostAct({do:b.dataset.doi},'brain');b.disabled=false}});
}
$('tk-ds').addEventListener('click',async ev=>{const b=ev.target.closest('button');if(!b)return;const li=b.closest('li'),kt=li.querySelector('[data-tk-loai][value=kt]').checked,d=b.dataset;let j;
  if(d.tkChep){try{await navigator.clipboard.writeText(tkTam[d.tkChep]||'');toast('Đã chép mật khẩu tạm.')}catch(e){toast('Không chép được, bôi đen rồi chép tay.',true)}return}
  if(d.tkAn){delete tkTam[d.tkAn];tkKey='';renderTk();return}
  if(d.tkCap){const u=(LIVE.staff||[]).find(x=>x.name===d.tkCap);   /* bàn đã có tài khoản: cấp lại làm mật khẩu người dùng đang dùng hết hiệu lực, nên phải bấm hai lần */
    if(u&&(u.tai_khoan||{}).co&&!(tkLai.ten===d.tkCap&&Date.now()-tkLai.luc<6000)){tkLai={ten:d.tkCap,luc:Date.now()};toast('Bấm lần nữa để cấp lại. Mật khẩu bàn '+d.tkCap+' đang dùng sẽ hết hiệu lực, người dùng phải đặt lại.');return}
    tkLai={ten:'',luc:0};b.disabled=true;j=await hostAct({do:'tk_cap',staff:d.tkCap,ke_toan:kt},'brain');if(j.mat_khau_tam)tkTam[d.tkCap]=j.mat_khau_tam}
  else if(d.tkKhoa){b.disabled=true;j=await hostAct({do:'tk_khoa',staff:d.tkKhoa},'brain')}
  b.disabled=false;await poll();tkKey='';renderTk()});   /* hỏi lại trạng thái ngay, để dòng tài khoản đổi theo luôn */
$('tk-ds').addEventListener('change',async ev=>{const c=ev.target;if(!c.dataset||!c.dataset.tkLoai)return;const u=(LIVE.staff||[]).find(x=>x.name===c.dataset.tkLoai);if(!u||!(u.tai_khoan||{}).co)return;   /* chưa có tài khoản thì loại đi cùng lúc cấp mật khẩu */
  await hostAct({do:'tk_quyen',staff:c.dataset.tkLoai,ke_toan:c.value==='kt'},'brain');await poll();tkKey='';renderTk()});
$('kn-ds').addEventListener('click',async ev=>{const b=ev.target.closest('[data-kn]');if(!b)return;b.disabled=true;const j=await hostAct({do:'kn_xoa',id:b.dataset.kn},'brain');if(j.error)b.disabled=false;else{const li=b.closest('li');if(li)li.remove()}knKey=''});
$('ql-ds').addEventListener('click',async ev=>{const b=ev.target.closest('[data-go]');if(!b)return;b.disabled=true;const j=await hostAct({do:'ql_undo',luc:+b.dataset.go},'brain');if(j.error)b.disabled=false;else qlKey=''});
function renderKh(force){
  const ds=khList().filter(p=>p.tt!=='xong'&&p.tt!=='bo'),k=JSON.stringify(ds.map(p=>[p.id,p.tt,p.buoc.map(b=>b.so+b.tt+b.nguoi+(b.ket_qua||'').length+(b.hien||[]).length).join()]))+'|'+ROOMS.map(r=>r.staff).join();
  if(k===khKey&&!force)return;khKey=k;
  const n=ds.filter(p=>p.tt==='cho-duyet').length;$('kh-n').textContent=n?String(n):'';
  $('lon').hidden=!ds.length;if(!ds.length){khDs.innerHTML='';return}
  khDs.innerHTML=ds.slice(0,8).map(p=>{
    const duyet=p.tt==='cho-duyet',xong=p.buoc.filter(b=>b.tt==='xong').length,sua=khSua[p.id]||{};
    const nguoi=b=>{const v=(sua[b.so]&&sua[b.so].nguoi)||b.nguoi;return'<label><span class="vh">Người làm bước '+b.so+'</span><select data-kh="'+esc(p.id)+'" data-so="'+b.so+'">'
      +ROOMS.map(r=>'<option'+(r.staff===v?' selected':'')+'>'+esc(r.staff)+'</option>').join('')+'</select></label>'};
    const buoc=b=>'<li class="'+esc(b.tt)+'"><span class="no" aria-hidden="true">'+b.so+'</span><div><p>'+esc(b.viec)+'</p><p class="m">'
      +(duyet?nguoi(b):'<span>'+esc(b.nguoi)+'</span>')+(b.vai?'<span>vai '+esc(b.vai)+'</span>':'')+(b.sau.length?'<span>sau bước '+b.sau.join(', ')+'</span>':'')+(b.han?'<span>hạn '+esc(b.han.split('-').reverse().join('/'))+'</span>':'')
      +(duyet?'<label class="bo"><input type="checkbox" data-kh="'+esc(p.id)+'" data-bo="'+b.so+'"'+(sua[b.so]&&sua[b.so].bo?' checked':'')+'>Bỏ bước này</label>':'<b class="bt">'+(B_TT[b.tt]||'')+'</b>')+'</p>'
      +(b.ket_qua&&(b.tt==='xong'||b.tt==='tra-lai')?'<p class="kq">'+esc(short(boKhoi(b.ket_qua).replace(/\s+/g,' '),240))+'</p>':'')+(b.tt==='xong'?hienKhoi(b.hien,'k'+p.id+b.so):'')+'</div></li>';
    const nut=duyet?'<div class="kh-nut"><button type="button" class="btn go" data-ok="'+esc(p.id)+'">Duyệt và giao</button><button type="button" class="btn" data-drop="'+esc(p.id)+'">Bỏ kế hoạch</button></div>'
      :(p.tt==='dang-chay'||p.tt==='loi')?'<div class="kh-nut"><button type="button" class="btn" data-drop="'+esc(p.id)+'">'+(p.tt==='loi'?'Bỏ khỏi danh sách':'Dừng kế hoạch')+'</button></div>':'';
    const mo=khMo[p.id]!=null?khMo[p.id]:duyet,hat=p.buoc.length?p.buoc.map(b=>'<i class="'+(b.tt==='xong'?'xong':b.tt==='tra-lai'?'loi':b.tt==='cho'?'':'dang')+'"></i>').join(''):'<i class="dang"></i>';
    return'<li class="kh '+esc(p.tt)+'"><details data-khmo="'+esc(p.id)+'"'+(mo?' open':'')+'><summary><span class="kh-t">'+esc(short(p.muc_tieu,160))+'</span><span class="hat" aria-hidden="true">'+hat+'</span><span class="chip '+esc(p.tt)+'">'+(KH_TT[p.tt]||p.tt)+(p.tt==='dang-chay'?' '+xong+'/'+p.buoc.length:'')+'</span></summary><div class="than">'
      +(p.ghi_chu?'<p class="kh-g">'+esc(p.ghi_chu)+'</p>':'')+(p.bao_cao?'<p class="kh-g">Báo cáo cuối: <b>'+esc(p.bao_cao)+'</b> trong thư mục báo cáo.</p><div class="kh-nut"><button type="button" class="btn" data-mobc>Mở thư mục báo cáo</button></div>':'')+(p.loi||[]).map(x=>'<p class="kh-loi">'+esc(x)+'</p>').join('')+(duyet?(p.canh_bao||[]).map(x=>'<p class="kh-cb">'+esc(x)+'</p>').join(''):'')
      +(p.buoc.length?'<ol class="kh-b">'+p.buoc.map(buoc).join('')+'</ol>':'')+nut+'</div></details></li>'}).join('');
}
khDs.addEventListener('change',ev=>{const t=ev.target,id=t.dataset.kh;if(!id)return;const s=khSua[id]||(khSua[id]={}),so=t.dataset.so||t.dataset.bo;s[so]=s[so]||{};
  if(t.dataset.so)s[so].nguoi=t.value;else s[so].bo=t.checked});
khDs.addEventListener('click',async ev=>{const b=ev.target.closest('button');if(!b)return;
  if(b.dataset.ok){const id=b.dataset.ok,s=khSua[id]||{},buoc=Object.keys(s).map(so=>({so:+so,nguoi:s[so].nguoi||'',bo:!!s[so].bo}));b.disabled=true;
    if(live){const j=await hostAct({do:'plan_ok',id,buoc},'brain');b.disabled=false;if(!j.error){delete khSua[id];LIVE.ke_hoach.forEach(p=>{if(p.id===id)p.tt='dang-chay'});renderKh(true)}}
    else{demoDuyet(id,buoc);delete khSua[id]}}
  else if('mobc' in b.dataset){if(live)hostAct({do:'open',target:'bao-cao'},'report');else toast('Bản mô phỏng không có thư mục báo cáo.')}
  else if(b.dataset.drop){const id=b.dataset.drop;b.disabled=true;
    if(live){const j=await hostAct({do:'plan_drop',id},'brain');b.disabled=false;if(!j.error){LIVE.ke_hoach.forEach(p=>{if(p.id===id)p.tt='bo'});renderKh(true)}}
    else{const p=DEMO_KH.find(x=>x.id===id);if(p){p.tt='bo';log('brain','Người điều hành bỏ kế hoạch “'+short(p.muc_tieu,60)+'”');toast('Đã bỏ kế hoạch.')}renderKh(true)}}
});
/* mô phỏng: đầu não lập một kế hoạch ba bước nối nhau, rồi các bước lần lượt chạy */
function demoLap(t){
  const p={id:'kh-mo-phong-'+Date.now(),muc_tieu:t,tt:'dang-lap',ghi_chu:'',buoc:[],loi:[],canh_bao:[]};DEMO_KH.unshift(p);
  flare('brain',1.5);setAct('brain','Lập kế hoạch: '+short(t,40),6);log('brain','Người điều hành giao việc lớn cho đầu não: “'+short(t,70)+'”');renderKh(true);
  setTimeout(()=>{const a=ROOMS[0],b=ROOMS[1]||a,c=ROOMS[2]||a;if(!a){p.tt='loi';p.loi=['Công ty chưa có ai để giao.'];renderKh(true);return}
    p.buoc=[{so:1,viec:'Gom số liệu và giấy tờ cần cho việc: '+short(t,90),vai:'',nguoi:b.staff,sau:[],han:'',tt:'cho',ket_qua:''},
      {so:2,viec:'Soạn bản chính dựa trên số liệu của bước 1',vai:'bao-gia',nguoi:a.staff,sau:[1],han:'',tt:'cho',ket_qua:''},
      {so:3,viec:'Rà lại bản chính, ghi rõ chỗ cần sửa trước khi gửi',vai:'',nguoi:c.staff,sau:[2],han:'',tt:'cho',ket_qua:''}];
    p.ghi_chu='Chia ba bước nối nhau: gom số liệu, soạn bản chính, rà lại. Đây là kế hoạch mô phỏng.';p.tt='cho-duyet';
    log('brain','Đầu não lập xong kế hoạch: 3 bước, chờ duyệt');say('brain','Kế hoạch chờ duyệt',5);renderKh(true)},2600);
}
function demoDuyet(id,thay){
  const p=DEMO_KH.find(x=>x.id===id);if(!p||p.tt!=='cho-duyet')return;const m={},so={},giu=[];thay.forEach(x=>{m[x.so]=x});
  p.buoc.forEach(b=>{const x=m[b.so]||{};if(x.bo)return;so[b.so]=giu.length+1;if(x.nguoi)b.nguoi=x.nguoi;giu.push(b)});
  if(!giu.length){toast('Kế hoạch không còn bước nào. Bỏ kế hoạch nếu không cần nữa.',true);return}
  giu.forEach(b=>{b.sau=b.sau.filter(s=>so[s]).map(s=>so[s])});giu.forEach(b=>{b.so=so[b.so]});
  p.buoc=giu;p.tt='dang-chay';log('brain','Người điều hành duyệt kế hoạch “'+short(p.muc_tieu,60)+'” ('+giu.length+' bước)');toast('Đã duyệt. Trung tâm giao lần lượt từng bước.');renderKh(true);demoBuoc(p);
}
function demoBuoc(p){
  if(p.tt!=='dang-chay')return;const xong=p.buoc.filter(b=>b.tt==='xong').map(b=>b.so),b=p.buoc.find(b=>b.tt!=='xong');
  if(!b){p.tt='xong';log('brain','Kế hoạch “'+short(p.muc_tieu,60)+'” xong cả '+p.buoc.length+' bước');say('brain','Xong việc lớn',5);renderKh(true);return}
  const r=ownerOf[b.nguoi],ai=r?r.id:'brain';
  if(b.tt==='cho'&&b.sau.every(s=>xong.indexOf(s)>=0)){b.tt='da-giao';log(ai,'Trung tâm giao bước '+b.so+' cho '+b.nguoi);if(r)meteor('brain',r.id,E.brain.col,1.8)}
  else if(b.tt==='da-giao'){b.tt='dang-lam';log(ai,b.nguoi+' nhận bước '+b.so);if(r)r.star.flare=1.2}
  else if(b.tt==='dang-lam'){b.tt='xong';b.ket_qua='Đã làm xong bước '+b.so+' và ghi kết quả vào hộp thư.';log(ai,b.nguoi+' làm xong bước '+b.so);
    if(p.buoc.every(x=>x.tt==='xong')){p.tt='xong';log('brain','Kế hoạch “'+short(p.muc_tieu,60)+'” xong cả '+p.buoc.length+' bước');say('brain','Xong việc lớn',5);renderKh(true);return}}
  renderKh(true);setTimeout(()=>demoBuoc(p),3200);
}

/* ================= vòng lặp ================= */
const still=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;
ready3d=true;resize();{const hv=homeView();cam.position.copy(hv.pos);ctl.target.copy(hv.tgt);
  /* mở trang: máy quay bắt đầu từ xa và lệch một góc, rồi lướt về toàn cảnh */
  if(!still&&window.gsap){cam.position.copy(hv.tgt).add(hv.pos.clone().sub(hv.tgt).applyAxisAngle(V(0,1,0),-.55).multiplyScalar(1.6));cam.lookAt(ctl.target);camFly=hv;camMo=performance.now()+2600}}
if(still&&!live){setSpeed(0);hint.textContent='Mô phỏng đang dừng. Bấm 1× để chạy.'}
if(live){
  $('console').hidden=true;const tg=$('mode-tag');tg.textContent='Trực tiếp';tg.classList.add('live');
  $('sub').textContent='Dữ liệu thật từ máy host, cập nhật mỗi 2 giây: thư mục C:\\Kho, Syncthing, Claude CLI và các phiên trong Agent Orchestrator. Mỗi thư mục trong Nhan-vien là một bàn trong khu làm việc; có thư mục mới thì công ty kê thêm một bàn. Bấm một tủ máy trong AI Lab để giao việc thật cho model đó. Phòng ban nào chưa chạy ngoài đời thật thì tắt đèn.';
  $('note').textContent='Trang này chạy trên máy host và chỉ hiện những gì đo được thật: file trong C:\\Kho, trạng thái Syncthing, phiên Claude CLI, phiên trong Agent Orchestrator. Bàn sáng đèn và có người ngồi khi máy của người đó đang kết nối Syncthing. Mỗi gói dữ liệu bay về kho hồ sơ diễn lại một file thật vừa xuất hiện hoặc vừa được sửa. Trang chỉ đọc tên file, không đọc nội dung. Các nút trong thẻ hồ sơ làm việc thật trên máy host: mở thư mục, lập báo cáo, quét lại đồng bộ, giao việc cho model. Thư Ký tự lập báo cáo mỗi sáng 7h35.';
  askNote.textContent='Claude trên máy host trả lời thật và chỉ có quyền đọc C:\\Kho. Mỗi câu hỏi tính vào gói Ultra, thường mất 10 đến 60 giây.';
  applyLive(LIVE,true);setTimeout(poll,2000);
}
if(LOCAL){const ml=$('mode-link');ml.hidden=false;if(!live){ml.textContent='Về bản trực tiếp';ml.href='#'}
  ml.addEventListener('click',e=>{e.preventDefault();location.hash=live?'mo-phong':'';location.reload()})}
if(!live)ROOMS.forEach(r=>{if(sim.min>=r.on&&sim.min<r.off)setOnline(r,true,true)});
if(!live&&ROOMS.length>3){demoViec(ROOMS[1],'Tổng hợp công nợ tháng 10 theo từng khách',9000,24000);demoViec(ROOMS[2],'Rà hợp đồng thuê kho, đánh dấu điều khoản phạt',16000,40000);demoViec(ROOMS[3],'Soạn báo giá cho công ty Minh Long',30000,35000)}
stepSim(0);updUI();renderCard();
let last=performance.now(),uiT=0;
const tA=V(0,0,0);
let shT=0;
function loop(now){
  const rdt=Math.min((now-last)/1000,.05);last=now;RT+=rdt;const dt=rdt*sim.speed,fx=live?rdt:rdt*Math.min(sim.speed,3);
  for(let r=dt;r>1e-6;r-=.1)stepSim(Math.min(r,.1));
  tickMeteors(fx);tickFlow(fx);tickWalk(fx*(netDown>0?.3:1)||rdt*.2,RT);SCRT.offset.y+=rdt*.35;
  PLANTS.forEach((p,i)=>{p.rotation.z=Math.sin(RT*.9+i)*.03;p.rotation.x=Math.cos(RT*.7+i*2)*.025});BLINK.forEach((m,i)=>{m.visible=Math.sin(RT*(2+i%3)+i*1.9)>-.3});
  shT-=rdt;if(shT<=0&&view.offsetParent!==null){shT=.12;renderer.shadowMap.needsUpdate=true}
  const down_=netDown>0;
  for(const id in STAR){const s=STAR[id];s.flare=Math.max(0,s.flare-rdt*.9);s.k=lerp(s.k,s.kt,Math.min(1,rdt*2.5));s.born=Math.min(1,s.born+rdt*.6);
    /* đèn trạng thái đổi màu theo mức hoạt động; mỗi lần phòng có việc, một vòng màu loang ra trên sàn */
    const lit=s.k>.8?'ready':s.k>.45?'wait':'off',f=Math.min(1,s.flare);
    if(lit!==s.lit){s.lit=lit;s.core.material.color.setHex(STC[lit]);s.label.userData.dot(STC[lit]);if(s.scr&&!R[id])s.scr.color.setHex(lit==='off'?PAL.dim:s.col)}
    s.core.scale.setScalar(s.size*.19*(1+(lit==='ready'?.14*Math.sin(RT*2.4+s.ph):0)+f*.5)*s.born);
    s.halo.scale.setScalar(s.foot*(1.25-.75*f));s.halo.material.opacity=s.flare>0?Math.min(.75,s.flare*.6):0;
    if(s.orb)s.orb.scale.setScalar(.42*(1+.08*Math.sin(RT*2)+f*.35));
    /* người trong phòng: đang chạy thì gõ phím, đang chờ thì ngồi nhìn quanh, chưa có thì ghế trống; được gọi thì vẫy tay */
    if(s.P&&!R[id]){s.fig.visible=lit!=='off';if(!s.fig.visible&&s.P.tip)s.P.tip.visible=false;if(s.fig.visible){if(s.flare>1.3&&s.P.wave<=0)s.P.wave=1.6;animP(s.P,RT,lit==='off'?'idle':'type',rdt)}}
    if(s.puff)s.puff.position.y=Math.sin(RT*.7+s.ph)*.14;
    if(s.bubT>0){s.bubT-=rdt;if(s.bubT<=0)s.bub.visible=false}}
  for(const r of ROOMS){if(!r.star)continue;roomPos(r,r.star.g.position);const p=r.tether.geometry.attributes.position;p.setXYZ(0,r.star.g.position.x,FY,r.star.g.position.z);p.needsUpdate=true;
    (r.orbs||[]).forEach((o,i)=>{o.position.set(-1.5+(i%3)*.5,.46+Math.sin(RT*2.2+i*1.7)*.06,1.25+Math.floor(i/3)*.5);o.rotation.y=Math.sin(RT*.8+i*1.3)*.5;const e=Math.sin(RT*1.3+i*2.1)>.96?.15:1;o.userData.eyes[0].scale.y=o.userData.eyes[1].scale.y=.026*e});
    if(r.fig){r.fig.visible=r.online;if(!r.online&&r.P.tip)r.P.tip.visible=false;if(r.online){if(r.star.flare>1.3&&r.P.wave<=0)r.P.wave=1.6;animP(r.P,RT,'type',rdt)}r.scr.color.setHex(r.online?r.e.col:PAL.dim)}r.tether.material.color.setHex(down_?0xe5484d:ink(r.e.col).getHex());r.tether.material.opacity=down_?.6:r.online?.4+r.star.flare*.3:.1}
  for(const m of MODELS){if(!m.star)continue;m.moons.forEach((o,i)=>{const a=RT*(o.userData.busy?2.6:.5)+i*2.1,rr=1.7+i*.2;o.position.set(Math.cos(a)*rr,1.3+Math.sin(a*1.3+i)*.35,.3+Math.sin(a)*rr*.8)});
    m.panel.material.opacity=selected===m.id?1:.92}
  khoFill(live?24+LIVE.kho.files:40+Math.round(sim.filedTotal*.7));
  lineBoost=Math.max(0,lineBoost-rdt*.35);bdLine.material.opacity=.26+lineBoost*.45;pointer.material.opacity=.3+lineBoost*.4;
  for(let i=beams.length-1;i>=0;i--){const b=beams[i];b.t-=rdt*.9;b.l.material.opacity=Math.max(0,b.t)*.9;const p=b.l.geometry.attributes.position,A=posOf(b.a),B_=posOf(b.b);p.setXYZ(0,A.x,A.y,A.z);p.setXYZ(1,B_.x,B_.y,B_.z);p.needsUpdate=true;
    if(b.t<=0){scene.remove(b.l);b.l.geometry.dispose();beams.splice(i,1)}}
  {const s=STAR[selected];selRing.visible=!!s;if(s){selRing.position.set(s.g.position.x,.4,s.g.position.z);selRing.scale.setScalar(s.foot*(1+Math.sin(RT*3)*.03))}}
  if(camFly){const k=Math.min(1,rdt*3.2);cam.position.lerp(camFly.pos,k);ctl.target.lerp(camFly.tgt,k);cam.lookAt(ctl.target);if(cam.position.distanceTo(camFly.pos)<.25)camFly=null}
  else{if(R[selected]&&R[selected].star&&followId===selected){tA.copy(R[selected].star.g.position).sub(ctl.target);ctl.target.add(tA);cam.position.add(tA)}ctl.update()}
  uiT+=rdt;if(uiT>.25){uiT=0;updUI()}
  if(view.offsetParent!==null)renderer.render(scene,cam);   /* trang Sơ đồ đang đóng thì không vẽ: máy host khỏi tốn sức vẽ một cảnh không ai nhìn */
  requestAnimationFrame(loop);
}
/* ---- đường việc: đưa một ga vào tầm mắt ---- */
const board=$('board');
function setTab(k){if(window.moThe)moThe('viec');const el=board.querySelector('[data-col="'+k+'"]');if(el)el.scrollIntoView({behavior:'smooth',block:'start'})}
$('attn').addEventListener('click',()=>{if(window.moThe)moThe('ops');$('desk').scrollIntoView({behavior:'smooth',block:'start'})});
/* ---- tờ báo kết quả ---- */
const toastEl=$('toast');let toastT=0;
function toast(t,bad){toastEl.textContent=t;toastEl.className='toast show'+(bad?' bad':'');clearTimeout(toastT);toastT=setTimeout(()=>{toastEl.className='toast'},5200)}
/* ---- bảng lệnh (Ctrl K): gõ là tìm, Enter là làm; "tên người: việc" là giao việc ngay ---- */
const pal=$('pal'),palIn=$('pal-in'),palLs=$('pal-ls');let palL=[],palI=0;
function palAll(){
  const L=[{t:'Tải kỹ năng lên',s:'Chọn một thư mục có file SKILL.md, thành kỹ năng chung cho cả công ty',run:()=>{select('brain',true);pickSkill('dir')}}];
  ENT.forEach(e=>{if(e.kind==='me')return;const r=R[e.id];L.push({t:'Xem '+e.name,s:e.role,run:()=>{stopTour();select(e.id,true)}});
    const acts=r?roomActs(r):(live&&LS[e.id]&&LS[e.id].off)?[]:(ACT[e.id]||[]);
    acts.forEach(a=>L.push({t:e.name+': '+a[0],s:'',run:()=>{select(e.id,false);a[1]()}}))});
  L.push({t:'Giao việc lớn cho đầu não',s:'Viết mục tiêu; đầu não chia thành từng bước cho từng người, duyệt rồi mới giao',run:()=>setCmd('giao')});
  ROOMS.forEach(r=>L.push({t:'Giao việc cho '+r.staff,s:'Mở ô giao việc với người này đã chọn sẵn',run:()=>{quickWho.value=r.id;setCmd('giao')}}));
  [['cho','Xem việc chờ nhận'],['lam','Xem việc đang làm'],['xong','Xem việc đã xong']].forEach(x=>L.push({t:x[1],s:'',run:()=>setTab(x[0])}));
  L.push({t:'Toàn cảnh',s:'Đưa camera về nhìn cả văn phòng',run:()=>$('btn-home').click()},{t:'Tham quan',s:'Camera tự đi một vòng qua các phòng ban',run:()=>$('btn-tour').click()});
  return L;
}
function palDraw(){
  const q=palIn.value.trim(),i=q.indexOf(':'),w=norm(q).split(/\s+/).filter(Boolean);palL=[];
  if(i>0){const ai=norm(q.slice(0,i)),viec=q.slice(i+1).trim(),r=ROOMS.filter(r=>norm(r.staff)===ai||norm(r.staff).indexOf(ai)===0)[0];
    if(r)palL.push(viec.length>=8?{t:'Giao cho '+r.staff+': '+viec,s:'Enter để đặt việc vào hộp thư của '+r.staff,run:()=>giveStaff(r,viec)}:{t:'Giao cho '+r.staff+': …',s:'Viết rõ việc cần giao, ít nhất 8 ký tự',run:null})}
  palL=palL.concat(palAll().filter(x=>{const h=norm(x.t+' '+x.s);return w.every(k=>h.indexOf(k)>=0)})).slice(0,14);palI=Math.min(palI,Math.max(0,palL.length-1));
  palLs.innerHTML=palL.length?palL.map((x,k)=>'<li role="option" data-i="'+k+'" aria-selected="'+(k===palI)+'"><b>'+esc(x.t)+'</b>'+(x.s?'<span>'+esc(short(x.s,110))+'</span>':'')+'</li>').join(''):'<li><span>Không có lệnh nào khớp.</span></li>';
  const c=palLs.querySelector('[aria-selected="true"]');if(c&&c.scrollIntoView)c.scrollIntoView({block:'nearest'});
}
function palRun(k){const x=palL[k];if(!x||!x.run)return;pal.close();x.run()}
function palOpen(){if(tramOn||pal.open||!pal.showModal)return;palIn.value='';palI=0;pal.showModal();palDraw();palIn.focus()}
$('pal-open').addEventListener('click',palOpen);
palIn.addEventListener('input',()=>{palI=0;palDraw()});
palIn.addEventListener('keydown',ev=>{if(ev.key==='ArrowDown'||ev.key==='ArrowUp'){ev.preventDefault();palI=(palI+(ev.key==='ArrowDown'?1:palL.length-1))%Math.max(1,palL.length);palDraw()}else if(ev.key==='Enter'){ev.preventDefault();palRun(palI)}});
palLs.addEventListener('click',ev=>{const li=ev.target.closest('[data-i]');if(li)palRun(+li.dataset.i)});
pal.addEventListener('click',ev=>{if(ev.target===pal)pal.close()});
document.addEventListener('keydown',ev=>{const t=ev.target,go=t&&(/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName)||t.isContentEditable);
  if((ev.ctrlKey||ev.metaKey)&&(ev.key==='k'||ev.key==='K')){ev.preventDefault();palOpen()}else if(ev.key==='/'&&!go&&!ev.ctrlKey&&!ev.metaKey&&!ev.altKey){ev.preventDefault();palOpen()}});
/* ================= bàn của nhân viên trên Bàn Việc =================
   Trang này cũng chạy trên máy nhân viên, do Bàn Việc phục vụ. Khi đó trạng thái có thêm khoá "tram": bàn lệnh của chủ ẩn đi,
   thay bằng bàn của nhân viên: lấy tài liệu, tài liệu đã lấy, việc được giao. Văn phòng 3D ở trên chỉ để xem. */
var tramOn=!!(live&&LIVE&&LIVE.tram),thaDang=[],tramKey='',xinMa=null,xinHet=0,tveSeen={},tveFirst=true;
function tramPost(u,b){return fetch(u,{method:'POST',headers:{'Content-Type':'application/json','X-Tram':'1'},body:JSON.stringify(b||{})}).then(r=>r.json()).catch(()=>({loi:'Bàn Việc không trả lời. Bấm đúp BanViec.exe để mở lại.'}))}
function tramAgo(t){const d=Math.max(0,Date.now()/1000-t);return d<90?'vừa xong':d<3600?Math.round(d/60)+' phút trước':d<86400?Math.round(d/3600)+' giờ trước':Math.round(d/86400)+' ngày trước'}
function xinBao(cls,html){$('xin-kq').hidden=false;const p=$('xin-tra');p.className='tra '+cls;p.innerHTML=html}
function loaiTep(ten){const d=(/\.([0-9a-z]+)$/i.exec(ten)||[0,''])[1].toLowerCase();
  return{docx:['W','DOC'],doc:['W','DOC'],xlsx:['X','XLS'],xls:['X','XLS'],csv:['X','CSV'],pdf:['P','PDF'],pptx:['S','PPT'],ppt:['S','PPT'],png:['A','ẢNH'],jpg:['A','ẢNH'],jpeg:['A','ẢNH']}[d]||['',d.slice(0,4).toUpperCase()||'FILE']}
/* cục nam châm trên ô gửi: mỗi trạng thái một nét mặt và một câu nói */
var chamHen=0;const CHAM={ranh:'Thả giấy tờ vào đây, còn lại để máy chủ lo!',keo:'Ô, có hàng! Thả ra đi!',gui:'Đang hút về máy chủ…',xong:'Xong! Máy chủ sẽ tự đặt tên và xếp đúng mục.'},
  CHAM_KT={ranh:'Sổ sách hôm nay đâu? Thả vào đây nào!',keo:'Ô, có sổ! Thả ra đi!',gui:'Đang cất vào thư mục Ke-toan…',xong:'Xong! Máy tự đưa về công ty.'};
function cham(tt,loi){const th=$('tha'),b=$('cham-noi');if(!th||(th.dataset.tt===tt&&!loi))return;th.dataset.tt=tt;clearTimeout(chamHen);
  const moi=b.cloneNode(false);moi.textContent=tt==='loi'?'Ối, chưa gửi được: '+loi:(ktBan?CHAM_KT:CHAM)[tt];b.replaceWith(moi);   /* thay nút để bong bóng nảy lại */
  if(tt==='xong'||tt==='loi')chamHen=setTimeout(()=>cham('ranh'),tt==='loi'?7000:4200)}
function phao(el){   /* vụn sắt, vụn đồng, vụn nhôm tung lên rồi rơi */
  if(!el||!window.gsap||matchMedia('(prefers-reduced-motion:reduce)').matches)return;const r=el.getBoundingClientRect?el.getBoundingClientRect():{left:el.x,top:el.y,width:0,height:0},x=r.left+r.width/2,y=r.top+r.height/3;
  const mau=['#e5484d','#ffb224','#30c48d','#5b8def','#c9d1dc','#c9773b'];
  for(let i=0;i<22;i++){const e=document.createElement('i');e.className='vun';e.style.setProperty('--c',mau[i%mau.length]);if(i%3===0)e.style.borderRadius='50%';document.body.appendChild(e);
    const a=rnd(0,PI*2),v=rnd(90,260),vx=Math.cos(a)*v,vy=Math.sin(a)*v-120,o={t:0},q=rnd(-540,540);
    gsap.to(o,{t:1,duration:rnd(.7,1.15),ease:'power1.out',onUpdate(){const t=o.t;gsap.set(e,{x:x+vx*t,y:y+vy*t+330*t*t,rotation:q*t,opacity:1-t*t*t})},onComplete(){e.remove()}})}}
/* gửi xong: mỗi file một tấm phiếu bay từ ô thả về kho hồ sơ trong văn phòng. Lấy được một file: tấm phiếu bay từ kho về kệ giấy */
function bayVeKho(ds,noi){noi=noi||'kho';
  if(!window.gsap||matchMedia('(prefers-reduced-motion:reduce)').matches)return;const th=$('tha').getBoundingClientRect(),a={x:th.left+70,y:th.top+th.height/2},d=diemTren(noi);phao($('tha'));
  if(!d){flare(noi,1.6);return}
  ds.forEach((ten,i)=>setTimeout(()=>bayGiua(a,d,ten,true,()=>{vongLan(d.x,d.y);flare(noi,1.8)}),i*190))}
function bayTuKho(ten){
  if(!window.gsap||matchMedia('(prefers-reduced-motion:reduce)').matches)return;const k=$('nhan-ds').getBoundingClientRect(),b={x:k.left+34,y:clamp(k.top+24,100,innerHeight-50)},d=diemTren('kho');
  if(!d){phao(b);return}
  flare('kho',1.6);bayGiua(d,b,ten,false,()=>phao(b))}
/* trợ lý là một con ốc sáu cạnh có mặt: đang làm thì nhún và cười, đang chờ thì chớp mắt, đã dừng hay chưa có thì ngủ */
function ocSvg(st,co){co=co||44;const mieng=st==='lam'?'M16.5 27q5.5 4.6 11 0':'M17.5 28.5h9',
  mat=st==='ngu'?'<path class="mat-nham" d="M13.5 21q2.5 2.2 5 0M25.5 21q2.5 2.2 5 0"/>':'<g class="mat"><circle cx="16" cy="21" r="2.5"/><circle cx="28" cy="21" r="2.5"/></g>';
  return'<svg class="oc '+st+'" viewBox="0 0 44 44" width="'+co+'" height="'+co+'" aria-hidden="true"><path class="vo" d="M22 3.5l16.5 9.5v19L22 41.5 5.5 32V13z"/>'+mat+'<path class="mieng" d="'+mieng+'"/>'+(st==='ngu'?'<text class="z" x="32" y="13">z</text>':'')+'</svg>'}
/* trợ lý đang làm khi có việc của nó trong hộp Đang làm, hay lời gần nhất của nó là nhận việc */
function tlLam(t,a){const v=((t.viec||{}).lam||{}).ds||[],cua=v.find(x=>x.ai===a.ten);return cua?cua.ten:/^(Đang làm|Nhận việc):\s*/.test(a.viec||'')?String(a.viec).replace(/^(Đang làm|Nhận việc):\s*/,''):''}
function tlTt(t){const kt0=t.tro_ly===false,dung=!t.song&&!kt0,ds=t.tac_nhan||[];
  if(kt0)return{st:'ngu',ten:'Chưa có trợ lý',chu:'Máy này chưa cài Claude Code. Gửi và lấy giấy tờ vẫn dùng bình thường.'};
  if(dung)return{st:'ngu',ten:'Trợ lý đã dừng',chu:'Mở trang Máy này, bấm Dừng Bàn Việc rồi mở lại BanViec.exe.'};
  const lam=ds.map(a=>[a,tlLam(t,a)]).filter(x=>x[1]);
  if(lam.length)return{st:'lam',ten:lam[0][0].ten,chu:'Đang làm “'+lam[0][1]+'”',them:ds.length-1};
  return{st:'cho',ten:ds.length?ds[0].ten:'Trợ lý',chu:'Đang chờ việc. Có việc giao là tự nhận.',them:ds.length-1}}
/* đầu trang Giấy tờ: đèn nối máy chủ, trợ lý đang làm gì, ba con số. Số đổi thì loé và đếm lên dần */
let banSoCu=null,ktSo=null;
function veBanSo(){const t=LIVE.tram||{},el=$('ban-so');if(!el)return;const v=t.viec||{cho:{so:0},lam:{so:0},xong:{so:0}};
  const o=ktBan?[['Sổ hôm nay',ktSo?ktSo.nay+' file':'…',ktSo&&ktSo.nay?'đã bỏ vào thư mục Ke-toan':'chưa có file nào'],['Bảy ngày qua',ktSo?ktSo.tuan+' file':'…','sổ sách đã nộp'],['Chờ giải trình',ktSo?ktSo.cho+' khoản':'…',ktSo&&ktSo.cho?'tiền qua ngân hàng':'không còn khoản nào']]
    :[['Đã gửi lên',(t.so_gui||0)+' file',t.gui&&t.gui[0]?'gần nhất '+tramAgo(t.gui[0].luc):'chưa gửi file nào'],['Đã lấy về',(t.so_nhan||0)+' file',t.nhan&&t.nhan[0]?'gần nhất '+tramAgo(t.nhan[0].luc):'kệ còn trống'],
      ['Việc được giao',v.lam.so?v.lam.so+' đang làm':v.cho.so?v.cho.so+' đang chờ':'0 việc',(v.cho.so&&v.lam.so?v.cho.so+' chờ, ':'')+v.xong.so+' việc đã xong']];
  const k=JSON.stringify(o);if(el.dataset.k===k)return;el.dataset.k=k;
  el.innerHTML=o.map(x=>'<div><dt>'+esc(x[0])+'</dt><dd class="v">'+esc(x[1])+'</dd><dd class="s">'+esc(x[2])+'</dd></div>').join('');
  if(banSoCu)o.forEach((x,i)=>{if(banSoCu[i]!==x[1]){const d=el.children[i].querySelector('.v');if(d)demDoi(d,banSoCu[i],x[1])}});banSoCu=o.map(x=>x[1])}
function veBanDau(t){
  {const yeu=t.tuoi==null?'xau':t.tuoi>600?'vua':'ok',chu=t.tuoi==null?'Chưa thấy máy chủ':t.tuoi>600?'Máy chủ im lặng '+Math.round(t.tuoi/60)+' phút':'Đã nối máy chủ',b=$('ban-tt');
    if(b.className!=='ban-tt '+yeu)b.className='ban-tt '+yeu;if(b.lastChild.textContent!==chu)b.lastChild.textContent=chu}
  {const x=tlTt(t),b=$('ban-tl'),k=JSON.stringify(x)+ktBan;if(b.dataset.k!==k){b.dataset.k=k;
    b.innerHTML=ocSvg(x.st)+'<span class="nd"><b>'+esc(x.ten)+(x.them>0?' <small>và '+x.them+' trợ lý nữa</small>':'')+'</b><span>'+esc(x.chu)+'</span></span>'+(x.st==='lam'?'<i class="cham3" aria-hidden="true"><u></u><u></u><u></u></i>':'')+'<span class="them">'+(ktBan?'Việc của bàn':'Xem việc')+'</span>';
    b.setAttribute('aria-label',x.ten+': '+x.chu)}}
  veBanSo()}
/* trang Máy này: bốn dòng tình trạng, mỗi dòng một đèn */
function veMayTt(t){const kt0=t.tro_ly===false,ds=t.tac_nhan||[],x=tlTt(t),ic={may:'<path d="M4 6.5h12v5H4zM4 11.5h12v3.5H4z"/><path d="M6.5 9h.01M6.5 13.3h.01"/>',tl:'<path d="M10 2.5l6.5 3.75v7.5L10 17.5l-6.5-3.75v-7.5z"/><path d="M8 12.2q2 1.5 4 0M7.6 9.2v.4M12.4 9.2v.4"/>',
    ban:'<path d="M10 3.5v9M6.5 9L10 12.5 13.5 9"/><path d="M4 14v1.5h12V14"/>',tm:'<path d="M3.5 6a1.5 1.5 0 0 1 1.5-1.5h3l1.6 1.8H15A1.5 1.5 0 0 1 16.5 7.8v6.7A1.5 1.5 0 0 1 15 16H5a1.5 1.5 0 0 1-1.5-1.5z"/>'};
  const dong=(lop,i,ten,chu,nut)=>'<li class="'+lop+'"><i class="den" aria-hidden="true"><svg viewBox="0 0 20 20">'+ic[i]+'</svg></i><span class="nd"><b>'+ten+'</b><span>'+chu+'</span></span>'+(nut||'')+'</li>';
  const h=dong(t.tuoi==null?'xau':t.tuoi>600?'vua':'ok','may','Máy chủ',t.tuoi==null?'Chưa thấy. Nhờ người điều hành chia sẻ thư mục Chung cho máy này trong Syncthing.':t.tuoi>600?'Im lặng '+Math.round(t.tuoi/60)+' phút. Kiểm tra Syncthing đang chạy.':'Đã nối, máy chủ trả lời đều.')
    +dong(kt0?'tat':x.st==='ngu'?'xau':'ok','tl','Trợ lý',kt0?'Máy này chưa có Claude Code nên chưa có trợ lý nhận việc. Muốn có: cài Claude Code, đăng nhập, rồi mở lại Bàn Việc.':x.st==='ngu'?'Các trợ lý đã dừng. Bấm Dừng Bàn Việc rồi mở lại BanViec.exe.':ds.length+' trợ lý đang trực'+(x.st==='lam'?', 1 đang làm việc':'')+'.')
    +dong(t.ban_moi?'vua':'ok','ban','Bàn Việc bản '+esc(t.phien_ban),t.ban_moi?'Có bản mới. Bàn Việc tự cập nhật khi trợ lý rảnh.':'Đang dùng bản mới nhất.',t.ban_moi?'<button type="button" class="btn go" id="tram-cn">Cập nhật ngay</button>':'')
    +dong('ok','tm','Thư mục làm việc','<span class="duong">'+esc(t.thu_muc)+'</span>','<button type="button" class="btn" id="tram-mo">Mở</button>');
  const el=$('may-tt');if(el.dataset.k!==h){el.dataset.k=h;el.innerHTML=h}}
/* nhật ký của máy này: dòng mới trượt vào từ trên */
let tlogCu=null;
function veTlog(t){const ds=(t.nhat_ky||[]).slice(0,30),moi=new Set(),k=n=>n.luc+'|'+n.ai+'|'+n.loi;
  $('tram-log').innerHTML=ds.map(n=>{const kk=k(n);moi.add(kk);return'<li'+(tlogCu&&!tlogCu.has(kk)?' class="moi"':'')+'><time>'+esc(n.luc)+'</time><span class="dot'+(n.ai!=='tram'?' tl':'')+'" aria-hidden="true"></span><span>'+(n.ai!=='tram'?'<b>'+esc(n.ai)+'</b> ':'')+esc(n.loi)+'</span></li>'}).join('')||'<li><time></time><span></span><span>Chưa có gì.</span></li>';
  tlogCu=moi}
/* gửi file lên: Bàn Việc chép file vào thư mục Gui-len trong thư mục làm việc (tài khoản kế toán: vào Ke-toan, theo ngày), Syncthing đưa về máy chủ */
const THA_MAX=100,THA_LON=300*1048576;
async function thaGui(files,them){
  const kt=ktBan,tat=Array.prototype.slice.call(files),ds=tat.slice(0,THA_MAX),da=[];   /* giữ danh sách ngay: ô chọn file bị xoá trắng sau khi gọi */
  thaDang=thaDang.filter(x=>x.tt==='dang').concat(them||[],tat.length>THA_MAX?[{ten:'Còn '+(tat.length-THA_MAX)+' file chưa gửi',tt:'loi',loi:'Mỗi lần gửi tối đa '+THA_MAX+' file. Thả tiếp phần còn lại.'}]:[]);   /* lời báo của lần thả trước không còn đúng nữa */
  if(ds.length)cham('gui');
  for(const f of ds){
    const x={ten:f.name,tt:'dang'};thaDang.unshift(x);tramKey='';renderTram();
    let j;
    if(!f.size)j={loi:'File rỗng (0 byte), không có gì để gửi.'};
    else if(/\.(gdoc|gsheet|gslides|gdraw|gform|gmap|gsite|gjam|gscript|gtable|gnote)$/i.test(f.name))j={loi:'Lối tắt Google Docs, không có nội dung. File trong thư mục Drive của công ty thì không cần gửi: máy chủ tự lấy về; cần lấy thì dán link của nó vào ô Cần lấy giấy gì.'};
    else if(/\.(lnk|url)$/i.test(f.name))j={loi:'Đây là lối tắt, không phải tài liệu. Tìm file thật rồi gửi file đó.'};
    else if(f.size>THA_LON)j={loi:'File lớn hơn 300 MB. Lưu thẳng file vào thư mục làm việc, máy tự đưa về máy chủ.'};
    else try{j=await (await fetch(kt?'/api/ke-toan/gui':'/api/gui',{method:'POST',headers:{'X-Tram':'1','X-Ten':encodeURIComponent(f.name),'Content-Type':'application/octet-stream'},body:f})).json()}catch(e){j={loi:'Không đọc được file này. Đóng file nếu đang mở ở chương trình khác rồi gửi lại.'}}
    if(j.loi){x.tt='loi';x.loi=j.loi}else{const i=thaDang.indexOf(x);if(i>=0)thaDang.splice(i,1);da.push(f.name)}
    tramKey='';renderTram()}
  const hong=thaDang.filter(x=>x.tt==='loi');
  if(da.length){bayVeKho(da.slice(0,3),kt&&STAR.sosach?'sosach':'kho');toast((kt?'Đã bỏ '+da.length+' file vào sổ sách. Máy tự đưa về máy chủ.':'Đã gửi '+da.length+' file. File sẽ về máy chủ sau vài chục giây.')+(hong.length?' '+hong.length+' mục không gửi được, xem lý do ở từng mục.':''))}
  if(hong.length)cham('loi',hong.length>1||da.length?hong.length+' mục, lý do ghi ở từng mục.':hong[0].loi);else if(da.length)cham('xong');else cham('ranh');
  tramKey='';renderTram();if(kt)ktTai()}
/* thả cả thư mục: lấy mọi file bên trong, kể cả trong thư mục con. Phải lấy các mục ngay trong lúc thả; đọc bên trong thì làm sau được */
function thaMo(e,ra,sau){
  if(ra.length>=2000)return Promise.resolve(0);
  if(e.isFile){if(sau&&/^(\.|~\$|thumbs\.db$|desktop\.ini$)/i.test(e.name))return Promise.resolve(0);   /* file ẩn của hệ điều hành, file khoá của Word và Excel: không phải giấy tờ */
    return new Promise(r=>e.file(f=>{ra.push(f);r(1)},()=>r(0)))}
  if(!e.isDirectory||sau>5)return Promise.resolve(0);
  const rd=e.createReader();let n=0;
  const lo=()=>new Promise(r=>rd.readEntries(async ds=>{if(!ds.length)return r(n);for(const c of ds)n+=await thaMo(c,ra,sau+1);r(lo())},()=>r(n)));   /* mỗi lượt đọc chỉ trả một phần: đọc tới khi hết */
  return lo()}
async function thaMuc(en){
  const ra=[],bao=[];cham('gui');
  for(const e of en){const n=await thaMo(e,ra,0);if(e.isDirectory&&!n)bao.push({ten:e.name,tt:'loi',loi:'Thư mục không có file nào.'})}
  thaGui(ra,bao)}
async function xinGui(b){
  if(window.gsap&&!matchMedia('(prefers-reduced-motion:reduce)').matches){const r=$('xin-btn').getBoundingClientRect();tiaLua(r.left+r.width/2,r.top+6)}
  $('xin-btn').disabled=true;$('xin-ds').innerHTML='';xinBao('cho','Đã gửi về máy chủ, đang chờ trả lời. Thường mất 10 đến 30 giây.');
  const j=await tramPost('/api/xin',b);if(j.loi){xinBao('xau',esc(j.loi));$('xin-btn').disabled=false;return}
  xinMa=j.ma;xinHet=Date.now()+180000}
async function xinXem(){
  if(!xinMa)return;let j={};try{j=await (await fetch('/api/tra?ma='+xinMa,{cache:'no-store'})).json()}catch(e){}
  if(!j.tt){if(Date.now()>xinHet){xinMa=null;$('xin-btn').disabled=false;xinBao('xau','Máy chủ chưa trả lời. Kiểm tra Syncthing đang chạy và máy chủ đang bật, rồi thử lại.')}return}
  xinMa=null;$('xin-btn').disabled=false;const ds=j.ds||[];
  if(j.tt==='da-giao'){const ten=String(j.file||'').split('/').pop();xinBao('tot','Đã lấy về: '+esc(ten)+' <button type="button" class="btn" data-mo="'+esc(ten)+'">Mở file</button>');$('xin-in').value='';tramKey='';bayTuKho(ten)}
  else if(j.tt==='chon'){xinBao('','Có '+ds.length+' tài liệu khớp. Bấm Lấy ở tài liệu bạn cần.');
    $('xin-ds').innerHTML=ds.map(x=>{const l=loaiTep(x.ten);return'<li><div class="pv ba"><i class="loai '+l[0]+'" aria-hidden="true">'+esc(l[1])+'</i><span class="nd"><span class="tt">'+esc(x.ten)+'</span><span class="tm">'+(x.loai?'<em>'+esc(x.loai)+'</em>':'')+esc(x.thu_muc)+', '+esc(x.ngay)+', '+x.kb+' KB'+(x.quyen==='duyet'?', cần người điều hành duyệt':'')+'</span></span><button type="button" class="btn go" data-chon="'+x.id+'">Lấy</button></div></li>'}).join('')}
  else xinBao(j.tt==='cho-duyet'?'':'xau',esc(j.loi||'Máy chủ chưa trả lời được.'))}
/* giao diện của tài khoản kế toán: kế toán làm số liệu bằng công cụ của mình, cuối ngày bỏ file vào thư mục Ke-toan, Syncthing tự đưa về máy chủ.
   Màn hình này chỉ nhận file thả vào, mở thư mục, và kể lại hôm nay đã bỏ vào gì. Loại tài khoản do máy chủ chọn lúc cấp */
var ktBan=false,ktLuc=0,ktHd={},ktQtKhoa='',ktNay=null;
/* tờ hướng dẫn của công ty viết bằng Markdown đơn giản: tiêu đề ##, danh sách đánh số, gạch đầu dòng. Mã hoá hết rồi mới dựng thẻ, nên chữ trong tờ không thành mã */
function ktMd(t){const kh=[],chu=s=>esc(s).replace(/`([^`]+)`/g,'<code>$1</code>').replace(/\*\*([^*]+)\*\*/g,'<b>$1</b>');let muc=null;
  String(t||'').split('\n').forEach(l=>{let m;if(/^#\s/.test(l))return;
    if((m=l.match(/^##+\s+(.*)/))){muc=null;kh.push('<h3>'+chu(m[1])+'</h3>')}
    else if((m=l.match(/^(\d+\.|-)\s+(.*)/))){const k=m[1]==='-'?'ul':'ol';if(!muc||muc.k!==k){muc={k:k,ds:[]};kh.push(muc)}muc.ds.push({c:chu(m[2]),con:[]})}
    else if((m=l.match(/^\s{2,}-\s+(.*)/))&&muc&&muc.ds.length){muc.ds[muc.ds.length-1].con.push(chu(m[1]))}
    else if(l.trim()){muc=null;kh.push('<p>'+chu(l.trim())+'</p>')}});
  return kh.map(x=>typeof x==='string'?x:'<'+x.k+'>'+x.ds.map(i=>'<li>'+i.c+(i.con.length?'<ul>'+i.con.map(c=>'<li>'+c+'</li>').join('')+'</ul>':'')+'</li>').join('')+'</'+x.k+'>').join('')}
/* các việc công ty đã soạn quy trình cho bàn kế toán: tạo hoặc mở sổ tháng này từ mẫu, xem tờ hướng dẫn. Chỉ vẽ lại khi danh sách đổi, để tờ hướng dẫn đang mở không bị đóng.
   Con số trên thẻ là số sổ tháng này chưa tạo */
function ktQt(ds,coChung){ds=ds||[];const khoa=JSON.stringify([ds,!!coChung]);
  {const n=ds.filter(q=>q.so&&!q.co).length+nhCho,b=$('kq-so'),c=n?String(n):'';if(b.textContent!==c)b.textContent=c}
  if(khoa===ktQtKhoa)return;ktQtKhoa=khoa;const tr=$('kt-trong');tr.hidden=!!ds.length;
  if(!ds.length)tr.innerHTML='<b>Chưa có mẫu sổ và tờ hướng dẫn nào cho bàn kế toán.</b> Khi người điều hành cài một quy trình trên máy chủ (ví dụ sổ quỹ), mẫu và tờ hướng dẫn tự về bàn này sau chừng một phút, không phải cài gì trên máy.';
  $('kt-qt').innerHTML=ds.map(q=>'<li><i class="kt-ic" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M5 4.5h11a2 2 0 0 1 2 2v13H7a2 2 0 0 1-2-2z"/><path d="M5 17.5a2 2 0 0 1 2-2h11M9 8.5h5M9 11.5h3"/></svg></i><div class="ten"><b>'+esc(q.ten)+'</b><span>'+esc(q.mo_ta)+'</span></div><div class="nut">'
    +(q.so?'<button type="button" class="btn go" data-kt-so="'+esc(q.ma)+'">'+(q.co?'Mở sổ tháng này':'Tạo sổ tháng này từ mẫu')+'</button>':'')
    +'<button type="button" class="btn" data-kt-hd="'+esc(q.ma)+'" aria-expanded="'+(ktHd[q.ma]?'true':'false')+'" aria-controls="kt-hd-'+esc(q.ma)+'">'+(ktHd[q.ma]?'Đóng hướng dẫn':'Xem hướng dẫn')+'</button></div>'
    +'<div class="kt-hd" id="kt-hd-'+esc(q.ma)+'"'+(ktHd[q.ma]?'':' hidden')+'>'+(ktHd[q.ma]||'')+'</div></li>').join('')}
/* tiền qua ngân hàng chờ giải trình: máy chủ đã ghi sẵn ngày giờ, số tiền, nội dung; kế toán chọn loại và ghi chú rồi bấm Ghi.
   Chỉ vẽ lại khi danh sách đổi, và giữ lại chữ đang gõ dở, để một khoản mới về không xoá mất dòng người dùng đang điền */
var nhKhoa='',nhSua={},nhCho=0,nhLoai={ra:[],vao:[],can:[]};
function nhTien(x){return(x.chieu==='vao'?'+':'−')+Number(x.tien).toLocaleString('vi-VN')+' đ'}
function nhLuc(s){const m=/^(\d{4})-(\d\d)-(\d\d) (\d\d):(\d\d)/.exec(s||'');return m?m[4]+':'+m[5]+' ngày '+m[3]+'/'+m[2]:''}
function nhDong(x,sua){const ds=nhLoai[x.chieu]||[],chon=sua?x.loai:(x.goi_y||'');
  return'<li data-nh="'+esc(x.id)+'"><div class="nh-dau"><b class="nh-tien '+x.chieu+'">'+nhTien(x)+'</b><span>'+(x.chieu==='vao'?'tiền vào':'tiền ra')+' lúc '+nhLuc(x.luc)+(x.nh||x.tk?', '+esc((x.nh||'tài khoản')+(x.tk?' đuôi '+x.tk:'')):'')+'</span></div>'
    +'<p class="nh-nd">'+(x.nd?esc(x.nd):'Ngân hàng không ghi nội dung cho khoản này.')+'</p>'
    +'<div class="nh-o"><select aria-label="Khoản này là gì"><option value="">Khoản này là gì?</option>'+ds.map(l=>'<option'+(l===chon?' selected':'')+'>'+esc(l)+'</option>').join('')+'</select>'
    +'<input type="text" maxlength="300" value="'+esc(sua?x.ghi_chu||'':'')+'" placeholder="Ghi chú: cho ai, việc gì" aria-label="Ghi chú"><button type="button" class="btn go" data-nh-ghi>Ghi</button></div></li>'}
function nhVe(d){d=d||{};const hop=$('nh'),cho=d.cho||[],xong=d.xong||[];nhCho=d.co?(d.so_cho||0):0;if(hop.hidden)hop.hidden=false;
  if(!d.co){   /* máy chủ chưa đặt khoản nào xuống (công ty chưa nối ngân hàng, hoặc chưa có giao dịch): vẫn bày mục này và nói rõ, để người ngồi bàn biết việc đó làm ở đây */
    if(nhKhoa!=='trong'){nhKhoa='trong';$('nh-dem').textContent='';$('nh-xong').hidden=true;
      $('nh-ds').innerHTML='<li class="none">Chưa có khoản nào. Khi công ty nối tài khoản ngân hàng với máy chủ, mỗi khoản tiền vào, ra sẽ tự hiện ở đây; bạn chỉ chọn nó là khoản gì (lương, ứng lương, chi hoạt động, rút tiền mặt...) rồi bấm Ghi.</li>'}
    return}
  nhLoai=d.loai||nhLoai;const sua=xong.filter(x=>nhSua[x.id]),con=xong.filter(x=>!nhSua[x.id]),khoa=JSON.stringify([cho.map(x=>x.id),xong.map(x=>[x.id,x.loai,x.ghi_chu]),Object.keys(nhSua)]);
  if(khoa===nhKhoa)return;nhKhoa=khoa;const ds=$('nh-ds'),giu={},dang=document.activeElement&&document.activeElement.closest?document.activeElement.closest('#nh-ds li[data-nh]'):null,o=dang&&document.activeElement.tagName;
  ds.querySelectorAll('li[data-nh]').forEach(li=>{giu[li.dataset.nh]=[li.querySelector('select').value,li.querySelector('input').value]});
  $('nh-dem').textContent=d.so_cho?d.so_cho+' khoản'+(d.so_cho>cho.length?', đang hiện '+cho.length+' khoản cũ nhất':''):'';
  ds.innerHTML=sua.map(x=>nhDong(x,true)).join('')+cho.map(x=>nhDong(x)).join('')||'<li class="none">Mọi khoản đã được giải trình. Có khoản mới là nó hiện ở đây.</li>';
  ds.querySelectorAll('li[data-nh]').forEach(li=>{const g=giu[li.dataset.nh];if(g){if(g[0])li.querySelector('select').value=g[0];li.querySelector('input').value=g[1]}
    if(dang&&li.dataset.nh===dang.dataset.nh){const e=li.querySelector(o==='SELECT'?'select':o==='INPUT'?'input':'button');if(e)e.focus()}});
  $('nh-xong').hidden=!con.length;$('nh-xong-dem').textContent=con.length?con.length+' khoản':'';
  $('nh-xong-ds').innerHTML=con.map(x=>'<li><b class="nh-tien '+x.chieu+'">'+nhTien(x)+'</b><em>'+esc(x.loai)+'</em><span>'+esc(x.ghi_chu||x.nd||'')+', lúc '+nhLuc(x.luc)+'</span><button type="button" class="lnk" data-nh-sua="'+esc(x.id)+'">Sửa</button></li>').join('')}
async function nhGhi(li){const loai=li.querySelector('select').value,chu=li.querySelector('input').value.trim(),nut=li.querySelector('[data-nh-ghi]');
  if(!loai){toast('Chọn khoản này là gì rồi bấm Ghi.',true);li.querySelector('select').focus();return}
  if(nhLoai.can.indexOf(loai)>=0&&chu.length<3){toast('Loại “'+loai+'” cần ghi chú: tiền đi đâu, cho ai, việc gì.',true);li.querySelector('input').focus();return}
  nut.disabled=true;const j=await tramPost('/api/ke-toan/giai-trinh',{id:li.dataset.nh,loai:loai,ghi_chu:chu});nut.disabled=false;
  if(j.loi)return toast(j.loi,true);delete nhSua[li.dataset.nh];li.remove();nhKhoa='';toast('Đã ghi. Lời giải trình tự về máy chủ.');ktTai()}
/* bảng Sổ sách: file hôm nay đã bỏ vào, và dải bảy ngày để thấy ngày nào đã nộp. Bàn Việc chỉ đếm file trong thư mục Ke-toan, không đọc nội dung */
function ktVe(d){
  nhVe(d.ngan_hang);ktQt(d.quy_trinh,d.co_chung);
  const gio=t=>{const x=new Date(t*1000);return String(x.getHours()).padStart(2,'0')+':'+String(x.getMinutes()).padStart(2,'0')};
  $('kt-dem').textContent=d.so_hom_nay?d.so_hom_nay+' file':'';
  $('kt-ds').innerHTML=d.hom_nay.map(x=>{const l=loaiTep(x.ten),ten=x.ten.split('/').pop();
    return'<li><div class="pv tep" style="cursor:default"><i class="loai '+l[0]+'" aria-hidden="true">'+esc(l[1])+'</i><span class="nd"><span class="tt">'+esc(ten.replace(/\.[0-9a-z]+$/i,''))+'</span><span class="tm">lúc '+gio(x.luc)+', '+x.kb.toLocaleString('vi-VN')+' KB</span></span></div></li>'}).join('')
    ||'<li class="none">Hôm nay chưa có file nào. Làm xong sổ sách thì thả vào ô ở trên.</li>';
  const dem={},nay=new Date(d.ngay+'T00:00:00'),thu=['Chủ nhật','Thứ hai','Thứ ba','Thứ tư','Thứ năm','Thứ sáu','Thứ bảy'],tat=['CN','T2','T3','T4','T5','T6','T7'];let h='',tong=0;
  d.gan_day.forEach(x=>{dem[x.ngay]=x.so});dem[d.ngay]=d.so_hom_nay;
  const ngay7=[];for(let i=6;i>=0;i--){const x=new Date(nay);x.setDate(nay.getDate()-i);const k=x.getFullYear()+'-'+String(x.getMonth()+1).padStart(2,'0')+'-'+String(x.getDate()).padStart(2,'0');ngay7.push([i,x,dem[k]||0])}
  const lon=Math.max(1,...ngay7.map(y=>y[2]));   /* mỗi ngày một cột, cao theo số file so với ngày nhiều nhất */
  ngay7.forEach(([i,x,n])=>{tong+=n;
    h+='<li class="'+(n?'co':'')+(i?'':' nay')+(!i&&ktNay!=null&&n>ktNay?' vua':'')+'" aria-label="'+(i?thu[x.getDay()]:'Hôm nay')+' ngày '+x.getDate()+': '+(n?n+' file':'chưa có file')+'"><i class="cot" style="--h:'+(n?Math.max(6,Math.round(n/lon*60)):3)+'px" aria-hidden="true"></i><span aria-hidden="true">'+(i?tat[x.getDay()]:'Hôm nay')+'</span><b aria-hidden="true">'+x.getDate()+'</b><small aria-hidden="true">'+(n?n+' file':'–')+'</small></li>'});
  ktNay=d.so_hom_nay;{const kk=h;if($('kt-tuan').dataset.k!==kk){$('kt-tuan').dataset.k=kk;$('kt-tuan').innerHTML=h}}$('kt-tong').textContent=tong?tong+' file':'chưa có file nào';
  ktSo={nay:d.so_hom_nay||0,tuan:tong,cho:nhCho};veBanSo();
  const t=LIVE.tram||{},yeu=t.tuoi==null||t.tuoi>600,n=$('kt-noi');n.hidden=!yeu;
  if(yeu)n.textContent=(t.tuoi==null?'Chưa thấy máy chủ: máy này chưa nhận được thư mục Chung của công ty.':'Máy chủ im lặng '+Math.round(t.tuoi/60)+' phút.')+' File bạn bỏ vào vẫn nằm yên trong thư mục và tự về máy chủ khi nối được.'+(t.tuoi==null?' Mở thẻ Máy này để chỉ chỗ thư mục Chung.':'')}
async function ktTai(){if(!ktBan)return;ktLuc=Date.now();let j;try{j=await (await fetch('/api/ke-toan',{cache:'no-store'})).json()}catch(e){return}if(j&&j.hom_nay)ktVe(j)}
/* loại tài khoản: kế toán thì cột việc đổi sang Sổ sách và Việc của bàn; văn phòng, cục nam châm, đường bay của file vẫn là của Bàn Việc */
function ktDat(co){document.documentElement.toggleAttribute('data-kt',co);$('tv').hidden=co;$('kq').hidden=!co;
  $('the-giay').querySelector('.nhan').textContent=co?'Sổ sách':'Giấy tờ';
  $('chao-phu').textContent=co?'Sổ sách làm xong thì bỏ vào đây, máy tự đưa về công ty.':'Gửi giấy tờ lên hay lấy giấy tờ về, làm ngay ở đây.';
  $('tha-ten').textContent=co?'Bỏ sổ sách vào đây':'Gửi giấy tờ lên máy chủ';
  $('tha-mo-ta').textContent=co?'Làm số liệu như bạn vẫn làm. Cuối ngày kéo file hay cả thư mục thả vào đây, hoặc bấm để chọn.':'Kéo file hay cả thư mục thả vào đây, hoặc bấm để chọn. Tên file để sao cũng được.';
  $('cham-noi').textContent=(co?CHAM_KT:CHAM).ranh;if(co){ktTai();setTimeout(()=>$('the-kq').click(),0)}}   /* tài khoản kế toán mở ra là thấy ngay việc của bàn: sổ quỹ, tiền ngân hàng chờ giải trình */
/* khoá của Bàn Việc: chưa đăng nhập thì máy chủ giao diện chỉ đưa một văn phòng trống, trang chỉ bày ô mật khẩu. Đổi trạng thái khoá thì tải lại trang để không sót dữ liệu cũ trên màn hình */
var khoaDang=null,khoaDoi=false;
function khoaXem(){
  const t=LIVE.tram||{},k=t.khoa||{},can=!!k.can,m=$('khoa-man');if(khoaDang!==null&&khoaDang!==can){location.reload();return}
  khoaDang=can;if(m.hidden===can)m.hidden=!can;if(!can)return;
  const doi=!!k.doi,an=!doi&&(!k.co_tk||!!k.bi_khoa),nut=$('khoa-nut'),mk=$('khoa-mk');
  const dan=doi?'Mật khẩu được cấp chỉ dùng để vào lần đầu. Viết tên của bạn và đặt một mật khẩu mới, ít nhất 8 ký tự. Từ lần sau chỉ mật khẩu mới dùng được.'
    :!k.co_tk?'Bàn này chưa có tài khoản. Báo người điều hành tên bàn và tên máy ở trên để được cấp mật khẩu. Máy này nhận sau khi đồng bộ, không cần mở lại.':k.bi_khoa?'Tài khoản của bàn này đang bị khoá. Hỏi người điều hành.'
    :k.ten?'Gõ mật khẩu của bạn để vào.':'Gõ mật khẩu người điều hành cấp cho bàn này.';
  $('khoa-ten').textContent=doi?'Đặt tên và mật khẩu của bạn':'Bàn Việc'+(k.ten?' của '+k.ten:'');
  {const b='Bàn '+(t.ten||'chưa rõ tên')+(t.may?', máy '+t.may:'');if($('khoa-ban').textContent!==b)$('khoa-ban').textContent=b}
  if($('khoa-dan').textContent!==dan)$('khoa-dan').textContent=dan;
  if(mk.hidden!==an||khoaDoi!==doi||nut.hidden!==an){khoaDoi=doi;mk.hidden=nut.hidden=an;$('khoa-ten-o').hidden=$('khoa-mk2').hidden=!doi;mk.placeholder=doi?'Mật khẩu mới':'Mật khẩu';mk.autocomplete=doi?'new-password':'current-password';
    nut.textContent=doi?'Lưu và vào':'Đăng nhập';if(!an)(doi?$('khoa-ten-o'):mk).focus()}}
/* có bản Bàn Việc mới: che màn hình bằng một nút. Bấm một lần, Bàn Việc tự thay bản mới rồi chạy lại, trang tự tải lại khi bản mới lên */
var cnDang=false,cnVua=false,cnKey='',cnDaHieu=0;
function cnXem(){const m=$('cn-man'),t=LIVE.tram||{},moi=!!t.ban_moi,td=t.thay_doi||{},cu=cnDaHieu>=t.phien_ban?cnDaHieu:(t.ban_da_xem||t.phien_ban);   /* bản người dùng máy này đã được báo: Bàn Việc nhớ cạnh file cài, không nhớ trong trình duyệt */
  const vua=Object.keys(td).map(Number).filter(b=>b>cu&&b<=t.phien_ban).sort((a,b)=>b-a).reduce((a,b)=>a.concat(td[b]||[]),[]).slice(0,10);   /* mọi thứ mới từ bản người này thấy lần trước */
  cnVua=!moi&&!cnDang&&!!t.phien_ban&&cu<t.phien_ban&&vua.length>0;
  const co=cnDang||moi||cnVua,ds=moi?t.ban_moi_gi||[]:cnVua?vua:[],k=JSON.stringify([moi,cnVua,ds,t.phien_ban]);
  if(k!==cnKey&&!cnDang){cnKey=k;const g=$('cn-gi');g.innerHTML=ds.map(x=>'<li>'+esc(x)+'</li>').join('');g.hidden=!ds.length;
    if(moi){$('cn-ten').textContent='Có bản Bàn Việc mới';$('cn-dan').textContent='Bấm Cập nhật để dùng tiếp. Mất chừng nửa phút; không phải tải hay cài gì, và việc đang làm không mất.'+(ds.length?' Bản mới có:':'');$('cn-nut').textContent='Cập nhật'}
    else if(cnVua){$('cn-ten').textContent='Bàn Việc vừa lên bản '+t.phien_ban;$('cn-dan').textContent='Có gì mới:';$('cn-nut').textContent='Đã hiểu'}}
  if(m.hidden===co){m.hidden=!co;if(co&&(moi||cnDang))$('cn-nut').focus()}}   /* bảng "vừa lên bản" không lấy tiêu điểm vào nút: người đang gõ mật khẩu nhấn Enter là tắt mất bảng mà chưa kịp đọc */
async function cnBam(ev){if(cnDang)return;if(cnVua&&!(LIVE.tram||{}).ban_moi){if(ev&&ev.detail===0)return;   /* chỉ nhận bấm chuột thật, không nhận Enter hay phím cách */
  cnDaHieu=(LIVE.tram||{}).phien_ban;cnXem();tramPost('/api/da-hieu');return}
  const n=$('cn-nut'),e=$('cn-err'),d=$('cn-dan'),cu=(LIVE.tram||{}).phien_ban;n.disabled=true;e.hidden=true;
  const j=await tramPost('/api/cap-nhat');if(j.loi){n.disabled=false;e.textContent=j.loi;e.hidden=false;return}
  cnDang=true;n.hidden=true;$('cn-ten').textContent='Đang cập nhật Bàn Việc';d.textContent='Chờ chừng nửa phút. Trang này tự mở lại khi bản mới chạy lên.';
  let tat=false;const t0=Date.now(),hoi=async()=>{let p=null;try{p=await (await fetch('/api/ping',{cache:'no-store'})).json()}catch(x){}
    if(!p)tat=true;   /* bản cũ đã thoát */
    if(p&&(tat||p.phien_ban!==cu)&&Date.now()-t0>3000){location.reload();return}
    if(Date.now()-t0>150000){$('cn-ten').textContent='Chưa thấy Bàn Việc chạy lại';d.textContent='Bấm đúp BanViec.exe để mở lại. Bản mới đã được thay xong.';return}
    setTimeout(hoi,1500)};setTimeout(hoi,2000)}
function renderTram(){
  if(!tramOn||!LIVE||!LIVE.tram)return;
  cnXem();khoaXem();if(khoaDang)return;
  {const co=((LIVE.tram.khoa||{}).quyen||[]).indexOf('ke-toan')>=0;   /* loại tài khoản do máy chủ chọn lúc cấp: kế toán thì Bàn Việc là màn hình sổ sách, văn phòng thì là bàn làm việc */
    if(co!==ktBan){ktBan=co;ktDat(co)}else if(co&&Date.now()-ktLuc>15000)ktTai()}
  const t=LIVE.tram,k=JSON.stringify([t.tac_nhan,t.viec,t.nhan,t.gui,thaDang,t.nhat_ky[0],t.song,t.tuoi==null,t.tuoi>600,t.ban_moi,t.gop_y,t.phien_ban,Math.floor(Date.now()/60000)]);if(k===tramKey)return;tramKey=k;
  const kt0=t.tro_ly===false,yeu=t.tuoi==null||t.tuoi>600||(!t.song&&!kt0);
  veMayTt(t);veBanDau(t);
  {const mb=$('may-bao'),c=yeu?'!':'';if(mb.textContent!==c)mb.textContent=c}
  {const td=t.thay_doi||{},ks=Object.keys(td).map(Number).sort((a,b)=>b-a);$('tram-moi-ten').textContent='Bàn Việc bản '+t.phien_ban+(ks.length?' · bấm để xem có gì mới':'');   /* xem lại được bất cứ lúc nào từng bản đã thay đổi gì */
    $('tram-moi-ds').innerHTML=ks.map(b=>'<b>Bản '+b+(b===t.phien_ban?' (đang dùng)':'')+'</b><ul>'+(td[b]||[]).map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul>').join('')}
  {const g=t.gop_y||{ds:[],loai:[]},sl=$('gy-loai');if(sl&&!sl.childElementCount)sl.innerHTML=g.loai.map(x=>'<option>'+esc(x)+'</option>').join('');   /* góp ý đã gửi và lời đáp của người điều hành */
    $('gy-ds').innerHTML=g.ds.map(x=>'<li class="'+(x.xem?'':'cho')+'"><b>'+esc(x.loai)+'</b>'+esc(x.nd)+'<small>'+tramAgo(x.luc)+(x.xem?', người điều hành đã xem':', chưa có ai xem')+'</small>'+(x.tra?'<i>Người điều hành trả lời: '+esc(x.tra)+'</i>':'')+'</li>').join('')}
  {const ct=$('chung-tay'),an=t.tuoi!=null;if(ct.hidden!==an)ct.hidden=an}   /* chưa thấy thư mục Chung: cho người dùng chỉ chỗ bằng tay */
  {const kt0_=t.tro_ly===false,dung=!t.song&&!kt0_,the=a=>{const lam=dung?'':tlLam(t,a),st=dung?'ngu':lam?'lam':'cho';
      return'<li class="'+st+'">'+ocSvg(st,40)+'<div><b>'+esc(a.ten)+'</b><small>'+(a.vai?'vai '+esc(a.vai):'việc chung')+'</small><p>'+esc(dung?'Đã dừng':lam?'Đang làm “'+lam+'”':a.viec&&!/^Nhận việc/.test(a.viec)?a.viec:'Đang chờ việc')+(st==='lam'?'<span class="cham3"><u></u><u></u><u></u></span>':'')+'</p></div></li>'},
      h=t.tac_nhan.length?t.tac_nhan.map(the).join(''):'<li class="ngu">'+ocSvg('ngu',40)+'<div><b>'+(kt0_?'Chưa có trợ lý':'Chưa có trợ lý nào')+'</b><p>'+(kt0_?'Máy này chưa cài Claude Code. Gửi và lấy giấy tờ vẫn dùng bình thường.':'Bàn Việc chưa mở trợ lý nào trên máy này.')+'</p></div></li>';
    if($('tram-tn').dataset.k!==h){$('tram-tn').dataset.k=h;$('tram-tn').innerHTML=h;$('tv-tl').innerHTML='<ul class="tn tn-ngang">'+h+'</ul>'}}
  const ve=(v,st)=>'<li data-pv="'+esc(v.ten)+'"><div class="pv '+st+'" style="cursor:default">'+(v.ai?'<i class="nguoi oc-o" aria-hidden="true">'+ocSvg(st==='lam'?'lam':'cho',30)+'</i>':'<i class="nguoi cho-o" aria-hidden="true">…</i>')+'<span class="nd"><span class="tt">'+esc(v.ten)+'</span><span class="tm">'+esc((v.ai?v.ai+', ':'')+tramAgo(v.luc))+'</span>'+(v.ket_qua?'<span class="tk">'+esc(short(v.ket_qua,140))+'</span>':'')+'</span></div></li>';
  {const bd=$('tv-board');truotPhieu(bd,()=>{
    [['cho','Chưa có việc nào chờ. Thảnh thơi!'],['lam','Trợ lý đang làm việc nào thì phiếu nằm ở đây.'],['xong','Việc xong về đây, kèm kết quả.']].forEach(c=>{
      const o=t.viec[c[0]],ul=$('tv-'+c[0]),nb=$('tv-n-'+c[0]);if(nb.textContent!==String(o.so)){nb.textContent=o.so;if(!tveFirst){nb.classList.remove('nay');void nb.offsetWidth;nb.classList.add('nay')}}
      ul.parentNode.classList.toggle('co',o.so>0);ul.innerHTML=o.ds.length?o.ds.map(v=>ve(v,c[0])).join(''):'<li class="none">'+c[1]+'</li>'});
    bd.classList.toggle('chay',t.viec.lam.so>0);bd.style.setProperty('--dai',Math.max(120,bd.offsetHeight-120)+'px')},tveFirst)}
  {const n=t.viec.cho.so+t.viec.lam.so,b=$('tv-so'),c=n?String(n):'';if(b.textContent!==c)b.textContent=c}
  $('tv-ghi').textContent=t.viec.cho.so+t.viec.lam.so+t.viec.xong.so?'':'Trợ lý tự nhận và làm, bạn không phải làm gì.';
  $('nhan-so').textContent=t.so_nhan?t.so_nhan+' file trong thư mục Tai-lieu-nhan':'';
  truotPhieu($('nhan-ds'),()=>{$('nhan-ds').innerHTML=t.nhan.length?t.nhan.map(x=>{const l=loaiTep(x.ten);return'<li data-pv="'+esc(x.ten)+'"><button type="button" class="pv tep" data-mo="'+esc(x.ten)+'" title="Mở '+esc(x.ten)+'"><i class="loai '+l[0]+'" aria-hidden="true">'+esc(l[1])+'</i><span class="nd"><span class="tt">'+esc(x.ten.replace(/\.[0-9a-z]+$/i,''))+'</span><span class="tm">lấy '+tramAgo(x.luc)+', '+x.kb+' KB</span></span></button></li>'}).join('')+'<li class="het"><button type="button" class="btn" data-mo="">Mở thư mục tài liệu đã lấy</button></li>'
    :'<li class="none">Kệ còn trống. Gõ tên giấy tờ vào ô ở trên; file lấy về sẽ nằm ở đây.</li>'},tveFirst);
  tveFirst=false;
  $('tha-ds').innerHTML=thaDang.map(x=>'<li class="'+x.tt+'"><span>'+esc(x.ten)+' <small>'+(x.tt==='dang'?'đang gửi':esc(x.loi||''))+'</small></span></li>').join('')+(ktBan?[]:(t.gui||[])).map(x=>'<li><span>'+esc(x.ten)+' <small>đã gửi '+tramAgo(x.luc)+'</small></span></li>').join('');
  veTlog(t);
}
if(tramOn){
  document.documentElement.dataset.tram='1';$('desk').hidden=true;$('ban').hidden=false;document.title='Bàn Việc '+ORG;
  document.querySelectorAll('.khoa-org').forEach(e=>{e.textContent=ORG});
  {const so=$('sodo'),nb=$('the-sodo'),the=$('cb').querySelector('.the');$('cb').appendChild(so);the.insertBefore(nb,the.querySelector('.gach'))}
  const moBan=dungThe($('cb'),'giay');resize();
  {let thay='';try{thay=localStorage.getItem('bls-tram-hd')||''}catch(e){}$('chi-dan').hidden=!!thay}
  {const th=$('tha'),ti=$('tha-in');th.addEventListener('click',ev=>{if(ev.target!==ti)ti.click()});th.addEventListener('keydown',ev=>{if(ev.key==='Enter'||ev.key===' '){ev.preventDefault();ti.click()}});
    ti.addEventListener('change',()=>{if(ti.files.length)thaGui(ti.files);ti.value=''});
    ['dragenter','dragover'].forEach(n=>th.addEventListener(n,ev=>{ev.preventDefault();th.classList.add('keo');if(th.dataset.tt!=='gui')cham('keo')}));['dragleave','drop'].forEach(n=>th.addEventListener(n,ev=>{ev.preventDefault();th.classList.remove('keo');if(th.dataset.tt==='keo')cham('ranh')}));
    th.addEventListener('drop',ev=>{const dt=ev.dataTransfer;if(!dt)return;
      const en=Array.prototype.map.call(dt.items||[],x=>x.kind==='file'&&x.webkitGetAsEntry?x.webkitGetAsEntry():null).filter(Boolean);
      if(en.some(e=>e.isDirectory))thaMuc(en);else if(dt.files.length)thaGui(dt.files)});
    ['dragover','drop'].forEach(n=>window.addEventListener(n,ev=>ev.preventDefault()))}
  {const p=$('desk-ten');if(p)p.textContent='Bàn Việc của '+LIVE.tram.ten}
  {const g=new Date().getHours();$('chao-loi').textContent='Chào buổi '+(g<11?'sáng':g<13?'trưa':g<18?'chiều':'tối')+', '+(LIVE.tram.nguoi_dung||LIVE.tram.ten)+'!'}
  const xi=$('xin-in');
  $('xin').addEventListener('submit',ev=>{ev.preventDefault();const q=xi.value.trim();if(q.length<2){$('xin-err').textContent='Gõ tên khách, số hợp đồng hoặc địa chỉ của giấy tờ cần lấy.';$('xin-err').hidden=false;xi.focus();return}$('xin-err').hidden=true;xinGui({hoi:q})});
  xi.addEventListener('keydown',ev=>{if(ev.key==='Enter'&&!ev.shiftKey){ev.preventDefault();$('xin').requestSubmit()}});
  xi.addEventListener('input',()=>{$('xin-err').hidden=true});
  $('ban').addEventListener('click',async ev=>{const b=ev.target.closest('button');if(!b)return;
    if(b.dataset.chon)xinGui({chon:+b.dataset.chon});
    else if(b.dataset.mo!=null){const j=await tramPost('/api/mo',{ten:b.dataset.mo});if(j.loi)toast(j.loi,true)}
    else if(b.id==='chi-dan-ok'){$('chi-dan').hidden=true;try{localStorage.setItem('bls-tram-hd','1')}catch(e){}$('xin-in').focus()}
    else if(b.id==='tram-cn'){cnBam()}
    else if(b.id==='ban-san-mo'){moBan('sodo')}
    else if(b.id==='ban-tl'){moBan(ktBan?'kq':'tv')}
    else if(b.id==='tram-hd'){if(ktBan)moBan('kq');else{moBan('giay');$('chi-dan').hidden=false;$('chi-dan').scrollIntoView({behavior:'smooth',block:'nearest'})}}
    else if(b.id==='tram-thoat'){await tramPost('/api/dang-xuat');location.reload()}
    else if(b.id==='tram-mo'){const j=await tramPost('/api/mo',{noi:'lam'});if(j.loi)toast(j.loi,true)}
    else if(b.id==='tram-dung'&&confirm('Dừng Bàn Việc? Trợ lý trên máy này sẽ thôi nhận việc cho tới khi mở lại BanViec.exe.')){await tramPost('/api/dung');document.body.innerHTML='<p style="padding:48px;font-size:18px">Bàn Việc đã dừng. Đóng cửa sổ này; bấm đúp BanViec.exe để chạy lại.</p>'}});
  {
    $('kt-mo').addEventListener('click',async()=>{const j=await tramPost('/api/mo',{noi:'ke-toan'});if(j.loi)toast(j.loi,true)});
    $('gy-f').addEventListener('submit',async ev=>{ev.preventDefault();const o=$('gy-nd'),n=$('gy-nut');if(!o.value.trim()){o.focus();return}n.disabled=true;
      const j=await tramPost('/api/gop-y',{loai:$('gy-loai').value,noi_dung:o.value});n.disabled=false;if(j.loi){toast(j.loi,true);return}o.value='';tramKey='';toast('Đã gửi. Người điều hành sẽ thấy trên trang điều hành sau vài chục giây.')});
    {const gui=async()=>{const o=$('chung-o'),n=$('chung-nut');if(!o.value.trim()){o.focus();return}n.disabled=true;const j=await tramPost('/api/chon-chung',{duong:o.value});n.disabled=false;
        if(j.loi)return toast(j.loi,true);o.value='';tramKey='';ktQtKhoa='';toast('Đã nhận thư mục Chung. Dừng Bàn Việc rồi mở lại BanViec.exe để trợ lý nạp vai và kỹ năng của công ty.')};
      $('chung-nut').addEventListener('click',gui);$('chung-o').addEventListener('keydown',ev=>{if(ev.key==='Enter'){ev.preventDefault();gui()}})}
    $('nh').addEventListener('click',ev=>{const g=ev.target.closest('[data-nh-ghi]'),s=ev.target.closest('[data-nh-sua]');
      if(g)nhGhi(g.closest('li'));if(s){nhSua[s.dataset.nhSua]=1;nhKhoa='';ktTai()}});
    $('nh-ds').addEventListener('keydown',ev=>{if(ev.key==='Enter'&&ev.target.tagName==='INPUT'){ev.preventDefault();nhGhi(ev.target.closest('li'))}});
    $('kt-qt').addEventListener('click',async ev=>{const so=ev.target.closest('[data-kt-so]'),hd=ev.target.closest('[data-kt-hd]');
      if(so){so.disabled=true;const j=await tramPost('/api/ke-toan/so',{ma:so.dataset.ktSo});so.disabled=false;
        if(j.loi)return toast(j.loi,true);toast(j.moi?'Đã tạo '+j.ten+' từ mẫu của công ty, nằm trong thư mục Ke-toan.'+(j.mo?' Đang mở bằng Excel.':''):j.mo?'Đang mở '+j.ten+'.':'Sổ nằm trong thư mục Ke-toan: '+j.ten,!j.mo&&!j.moi);ktQtKhoa='';ktTai()}
      if(hd){const ma=hd.dataset.ktHd;if(ktHd[ma]){delete ktHd[ma]}else{let j;try{j=await (await fetch('/api/ke-toan/huong-dan?ma='+encodeURIComponent(ma),{cache:'no-store'})).json()}catch(e){j={loi:'Bàn Việc không trả lời.'}}
          if(j.loi)return toast(j.loi,true);ktHd[ma]=ktMd(j.chu)}ktQtKhoa='';ktTai()}});
  }
  $('cn-nut').addEventListener('click',cnBam);
  $('khoa-f').addEventListener('submit',async ev=>{ev.preventDefault();const o=$('khoa-mk'),o2=$('khoa-mk2'),ten=$('khoa-ten-o'),e=$('khoa-err'),n=$('khoa-nut'),bao=(c,cho)=>{e.textContent=c;e.hidden=false;(cho||o).focus()};
    if(khoaDoi){if(ten.value.trim().length<2)return bao('Viết tên của bạn.',ten);if(o.value.length<8)return bao('Mật khẩu mới cần ít nhất 8 ký tự.');if(o.value!==o2.value)return bao('Hai lần gõ mật khẩu mới chưa giống nhau.',o2);
      n.disabled=true;const j=await tramPost('/api/doi-mat-khau',{ten:ten.value,mat_khau:o.value});n.disabled=false;if(j.ok){o.value=o2.value='';location.reload();return}return bao(j.loi||'Chưa lưu được.')}
    if(!o.value){o.focus();return}
    n.disabled=true;const j=await tramPost('/api/dang-nhap',{mat_khau:o.value});o.value='';n.disabled=false;
    if(j.ok){location.reload();return}bao(j.loi||'Chưa đăng nhập được.')});
  ['khoa-mk','khoa-mk2','khoa-ten-o'].forEach(i=>$(i).addEventListener('input',()=>{$('khoa-err').hidden=true}));
  setInterval(xinXem,1500);
  {const toi=ownerOf[LIVE.tram.ten];if(toi)setTimeout(()=>{selected=toi.id;renderCard()},600)}
  renderTram();
}
/* ================= chuyển động của giao diện =================
   Mở trang: thanh trên hạ xuống, máy quay lướt vào văn phòng, các tấm kính và cột giao việc vào chỗ lần lượt, đường việc tự vẽ từ trên xuống.
   Thiếu GSAP hoặc người dùng tắt chuyển động thì trang hiện ngay, không thiếu gì. */
{const html=document.documentElement,G=window.gsap,tinh=!matchMedia('(hover:none) and (pointer:coarse)').matches;
  datKieu('kh');
  html.classList.remove('cho-mo');   /* trang hiện ngay, không có màn mở đầu */
  /* sơ đồ công ty ở đáy văn phòng: hình gần con trỏ thì lớn lên, hình bên cạnh lớn theo một chút.
     Độ lớn không nhảy theo từng lần chuột nhúc nhích: mỗi khung hình nó chỉ đi một phần quãng đường tới đích, nên chuyển động trôi đều và êm */
  {const dk=$('zones');let mx=-1,hen=0,truoc=0;
    const buoc=t=>{const dt=Math.min(48,truoc?t-truoc:16);truoc=t;const an=1-Math.exp(-dt/150);let con=false;
      dk.querySelectorAll('.roster button').forEach(b=>{const r=b.getBoundingClientRect(),d=mx-(r.left+r.width/2),dich=mx<0?1:1+.38*Math.exp(-d*d/1849);
        let k=b._k||1;k=Math.abs(dich-k)<.0015?dich:k+(dich-k)*an;if(k!==dich)con=true;if(k!==b._k){b._k=k;b.style.setProperty('--k',k.toFixed(4))}});
      if(con)hen=requestAnimationFrame(buoc);else{hen=0;truoc=0}},goi=()=>{if(!hen)hen=requestAnimationFrame(buoc)};
    if(dk&&tinh&&!still){dk.classList.add('muot');dk.addEventListener('pointermove',e=>{mx=e.clientX;goi()});dk.addEventListener('pointerleave',()=>{mx=-1;goi()})}}
  /* rê chuột tới một hình trong sơ đồ thì đúng chỗ của người hay phòng đó trong văn phòng gợn một vòng sóng: nhìn là biết ai ngồi đâu */
  {const dk=$('zones'),luc={};if(dk&&G&&!still)dk.addEventListener('pointerover',e=>{const b=e.target.closest&&e.target.closest('.roster button');if(!b||(e.relatedTarget&&b.contains(e.relatedTarget)))return;
      const id=b.dataset.id,now=performance.now();if(now-(luc[id]||0)<1800)return;luc[id]=now;const d=diemTren(id);if(!d)return;
      const v=document.createElement('i');v.className='gon';document.body.appendChild(v);G.fromTo(v,{x:d.x,y:d.y,scale:.2,opacity:.5},{scale:1,opacity:0,duration:1.7,ease:'sine.out',onComplete(){v.remove()}})})}
  /* sơ đồ dài quá bề ngang văn phòng thì các hình cùng nhỏ lại cho vừa */
  {const dk=$('zones'),can=()=>{const n=dk.querySelectorAll('.roster button').length,g=[].filter.call(dk.querySelectorAll('.nhom'),x=>x.querySelector('.roster').childElementCount).length;if(!n)return;
      const v=clamp(Math.floor((view.clientWidth-140-g*22)/n)-8,20,38)+'px';if(dk.style.getPropertyValue('--av')!==v)dk.style.setProperty('--av',v)};
    can();if(window.ResizeObserver)new ResizeObserver(can).observe(view);new MutationObserver(can).observe(dk,{childList:true,subtree:true})}
}
/* ================= các trang của khung mới: Tổng quan, Phòng ban, Bàn làm việc =================
   Không có dữ liệu riêng: đọc đúng những gì văn phòng 3D và cột việc đang dùng (số đo, điều cần để ý, phiếu việc, nhật ký, phòng ban, bàn).
   Mỗi phần chỉ vẽ lại khi nội dung đổi. Bấm một dòng phòng ban hay một bàn thì mở trang đó với thẻ chi tiết của nó ở bên phải */
var trangSan=false;
let tqKey='',tqLogKey='',pbKey='',nvKey='',tqbKey='',tqbDau=true,tqLogCu=null;
const stCua=e=>e&&(e.st==='ready'||e.st==='wait')?e.st:'off';
function hangPb(id){const e=E[id];if(!e)return'';const st=stCua(e);
  return'<li><button type="button" class="hang-nut" data-chon="'+esc(id)+'"'+(selected===id?' aria-current="true"':'')+'><span class="mau '+st+'" style="--c:'+hex(e.col)+'" aria-hidden="true"></span>'
    +'<span><span class="ten">'+esc(e.name)+'</span><span class="phu">'+esc(actOf(id))+'</span></span><span class="pill '+st+'">'+esc(e.stt||ST[st])+'</span></button></li>'}
/* một bàn: chấm xanh khi máy đang kết nối; có trợ lý đang làm thì hình đại diện có vòng quay và ba chấm đang gõ */
function hangNv(r){const on=!!r.online,ag=(r.agents||[]).filter(a=>a.active).length,ben=ag?ag+' trợ lý đang làm':on?(live?'Đang kết nối':'Trong ca'):(live?'Chưa kết nối':'Vắng');
  return'<li><button type="button" class="hang-nut" data-chon="'+esc(r.id)+'"'+(selected===r.id?' aria-current="true"':'')+'><span class="av'+(on?' on':' tat')+(ag?' lam':'')+'" style="--c:'+hex(r.e.col)+'" aria-hidden="true">'+esc(String(r.staff||'?').charAt(0).toUpperCase())+'</span>'
    +'<span><span class="ten">'+esc(r.staff)+'</span><span class="phu">'+esc(actOf(r.id))+'</span></span><span class="ben">'+esc(ben)+(ag?'<i class="dang-go" aria-hidden="true"><i></i><i></i><i></i></i>':'')+'</span></button></li>'}
const nhomPb=()=>[['Điều hành',['brain','report']],['Phòng ban',PHONG.map(d=>d.ma)],['Kho và hạ tầng',['sync','backup','kho','vault','cloud']],['AI Lab',MODELS.map(m=>m.id)]].map(g=>[g[0],g[1].filter(id=>E[id])]).filter(g=>g[1].length);
/* một phiếu trên dòng việc của Tổng quan: người nhận, việc, ai đang làm và từ lúc nào */
function chipViec(t){const st=t.state==='dang-lam'?'lam':t.state==='xong'?'xong':'cho',r=ownerOf[t.staff],c=r?hex(r.e.col):'',ai=t.agent?' ('+t.agent+')':'',
  luc=live?(st==='xong'?'xong '+ago(t.updated):'giao '+ago(t.created)):(st==='xong'?'xong lúc ':'giao lúc ')+t.at;
  return'<li data-pv="'+esc(t.id)+'"><button type="button" class="pv '+st+'" data-cot="'+st+'" title="'+esc(t.title)+'"><i class="nguoi" aria-hidden="true"'+(c?' style="--c:'+c+'"':'')+'>'+esc(String(t.staff||'?').charAt(0).toUpperCase())+'</i>'
    +'<span class="nd"><span class="tt">'+esc(t.title)+'</span><span class="tm">'+esc((st==='lam'?t.staff+ai+' đang làm, ':st==='cho'?'Chờ '+t.staff+' nhận, ':t.staff+ai+', ')+luc)+'</span></span></button></li>'}
/* dòng việc: ba ga trên một đường ray. Phiếu đổi ga thì trượt sang ga mới và loé màu của ga; có người đang làm thì ray chạy */
function veDong(){
  const T=opsT||[],g={cho:[],lam:[],xong:[]};
  T.forEach(t=>g[t.state==='dang-lam'?'lam':t.state==='xong'?'xong':'cho'].push(t));
  g.cho.sort((a,b)=>(a.created||0)-(b.created||0));g.lam.sort((a,b)=>(b.updated||b.created||0)-(a.updated||a.created||0));g.xong.sort((a,b)=>(b.updated||0)-(a.updated||0));
  const k=JSON.stringify(['cho','lam','xong'].map(c=>[g[c].length,g[c].slice(0,3).map(t=>t.id+t.state+t.title+(t.agent||'')+t.staff)]))+(live?Math.floor(Date.now()/60000):'');
  if(k===tqbKey)return;tqbKey=k;
  const bc=$('tq-bc'),trong={cho:'Không có việc nào đang chờ.',lam:'Chưa ai đang làm.',xong:'Việc xong sẽ về đây.'};
  truotPhieu(bc,()=>{['cho','lam','xong'].forEach(c=>{const ds=g[c],ul=$('tqb-'+c),nb=$('tqb-n-'+c),n=String(ds.length);ul.parentNode.classList.toggle('co',ds.length>0);
      if(nb.textContent!==n){nb.textContent=n;if(!tqbDau){nb.classList.remove('nay');void nb.offsetWidth;nb.classList.add('nay')}}
      ul.innerHTML=ds.length?ds.slice(0,3).map(chipViec).join('')+(ds.length>3?'<li class="them-dong">và '+(ds.length-3)+' việc nữa</li>':''):'<li class="none">'+trong[c]+'</li>'});
    bc.classList.toggle('chay',g.lam.length>0)},tqbDau);
  $('tq-viec-dem').textContent=T.length?(g.lam.length?g.lam.length+' đang làm':'chưa ai đang làm')+', '+g.cho.length+' chờ nhận':'';
  tqbDau=false;
}
/* dòng chuyện bên văn phòng: chép từ nhật ký; chuyện mới trượt vào từ trên và sáng lên một lúc */
function veSong(){
  const lis=[].slice.call(logEl.children,0,40),k=lis.map(li=>li.dataset.t+'|'+li.querySelector('time').textContent+'|'+(li.dataset.n||1)).join('\n');
  if(k===tqLogKey)return;tqLogKey=k;
  const cu=tqLogCu,moi=new Set();
  $('tq-log').innerHTML=lis.length?lis.map(li=>{const kk=li.dataset.t+'|'+li.querySelector('time').textContent+'|'+(li.dataset.n||1);moi.add(kk);return cu&&!cu.has(kk)?li.outerHTML.replace('<li','<li class="moi"'):li.outerHTML}).join('')
    :'<li><time></time><span></span><span>Chưa có chuyện gì.</span></li>';
  tqLogCu=moi;
}
function veTrang(){
  if(!trangSan)return;
  /* tổng quan: điều cần để ý, phòng ban, bàn làm việc; dòng việc; chuyện đang xảy ra */
  if(!tramOn){
    const W=opsW||[],chinh=W.filter(w=>w.muc==='cao'||w.muc==='vua'),pbIds=['brain','report'].concat(PHONG.map(d=>d.ma),['sync','backup','kho','cloud','vault']);
    const k=JSON.stringify([chinh.map(w=>w.muc+w.text),W.length,pbIds.map(id=>{const e=E[id];return e?[e.st,e.stt,actOf(id)]:0}),ROOMS.map(r=>[r.staff,r.online,actOf(r.id),(r.agents||[]).filter(a=>a.active).length])]);
    if(k!==tqKey){tqKey=k;
      $('tq-ops').innerHTML=(chinh.length?chinh.slice(0,6).map(w=>'<li><button type="button" class="hang-nut" data-mo="ops"><span class="cham '+esc(w.muc)+'" aria-hidden="true"></span><span><span class="ten">'+esc(w.text)+'</span>'+(w.goi_y?'<span class="phu">'+esc(w.goi_y)+'</span>':'')+'</span><span class="ben">'+(w.muc==='cao'?'Cần làm ngay':'Nên xem')+'</span></button></li>').join('')
        :'<li class="none">Không có gì cần xử lý.'+(W.length?' '+W.length+' ghi chú nhẹ ở trang Cần để ý.':'')+'</li>')+(chinh.length>6?'<li class="none">Còn '+(chinh.length-6)+' mục nữa ở trang Cần để ý.</li>':'');
      $('tq-pb').innerHTML=pbIds.filter(id=>E[id]).slice(0,8).map(hangPb).join('');
      $('tq-nv').innerHTML=ROOMS.length?ROOMS.slice(0,8).map(hangNv).join('')+(ROOMS.length>8?'<li class="none">Còn '+(ROOMS.length-8)+' bàn ở trang Bàn làm việc.</li>':''):'<li class="none">Chưa có bàn nào nối vào kho.</li>'}
    veDong();veSong();
    /* phòng ban: theo nhóm như sơ đồ công ty */
    const g=nhomPb(),pk=JSON.stringify([selected,g.map(x=>x[1].map(id=>{const e=E[id];return[e.st,e.stt,actOf(id)]}))]);
    if(pk!==pbKey){pbKey=pk;$('pb-ds').innerHTML=g.map(x=>'<section class="nhom-ds"><h3>'+esc(x[0])+' <small>'+x[1].length+'</small></h3><ul class="hang-ds">'+x[1].map(hangPb).join('')+'</ul></section>').join('')}
    const nk=JSON.stringify([selected,ROOMS.map(r=>[r.staff,r.online,actOf(r.id),(r.agents||[]).filter(a=>a.active).length])]);
    if(nk!==nvKey){nvKey=nk;const on=ROOMS.filter(r=>r.online).length;
      $('nv-ds').innerHTML='<section class="nhom-ds"><h3>Khu làm việc <small>'+on+'/'+ROOMS.length+(live?' đang kết nối':' trong ca')+'</small></h3><ul class="hang-ds">'+(ROOMS.length?ROOMS.map(hangNv).join(''):'<li class="none">Chưa có bàn nào nối vào kho.</li>')+'</ul></section>'}
  }
}
/* đổi trang: tên trang lên đầu trang. Văn phòng 3D đi theo trang có chỗ cho nó (Tổng quan hay Sơ đồ).
   Ở Tổng quan thẻ của thứ đang chọn nổi trên văn phòng, thu gọn; ở các trang có ô chi tiết thì thẻ nằm trong ô đó */
window.doiTrang=(b,p)=>{
  const t=(b.querySelector('.nhan')||b).textContent.trim(),h=$('tieu-de');if(h&&h.textContent!==t)h.textContent=t;
  const so=p&&p.querySelector('[data-san]'),san=$('san');if(so&&san.parentNode!==so)so.appendChild(san);
  if(p&&p.id==='tq'){if(card.parentNode!==view){view.appendChild(card);card.classList.remove('insp');cardMo(false)}}
  else{const o=p&&p.querySelector('[data-insp]');if(o&&card.parentNode!==o){o.appendChild(card);card.classList.add('insp')}}
  /* mở Bàn làm việc mà thẻ đang là của một phòng ban (hay ngược lại) thì chọn sẵn mục đầu của trang đó */
  if(p&&p.id==='nv'&&!R[selected]&&ROOMS.length)select(ROOMS[0].id);else if(p&&p.id==='pb'&&(R[selected]||selected==='me'))select('brain');
  if(so)requestAnimationFrame(resize)};
{const the=$(tramOn?'cb':'ben').querySelector('[role="tablist"]'),b=the&&the.querySelector('[aria-selected="true"]');if(b)window.doiTrang(b,$(b.dataset.the))}
{const sg=$('tq-song');if(sg){sg.textContent=live?'Trực tiếp':'Mô phỏng';sg.classList.toggle('mp',!live)}}
/* bấm trong các trang mới */
$('desk').addEventListener('click',ev=>{
  const c=ev.target.closest('[data-chon]');if(c){stopTour();const id=c.dataset.chon,ve=c.closest('#tq');if(ve&&window.moThe)moThe(R[id]?'nv':'pb');select(id,true);pbKey=nvKey='';veTrang();return}
  const m=ev.target.closest('[data-mo-the],[data-mo]');if(m&&window.moThe){moThe(m.dataset.moThe||m.dataset.mo);return}
  const k=ev.target.closest('#tq-bc [data-cot]');if(k){setTab(k.dataset.cot);return}});
/* Tổng quan để yên chừng một phút thì máy quay tự lượn chậm quanh văn phòng, như màn hình theo dõi; chạm chuột, cuộn hay gõ phím là dừng */
{let yen=0,troi=false;const dung=()=>{yen=0;if(troi){troi=false;ctl.autoRotate=false;ctl.autoRotateSpeed=.8}};
  ['pointerdown','wheel','keydown'].forEach(n=>window.addEventListener(n,dung,{passive:true,capture:true}));
  setInterval(()=>{const tq=$('tq');if(matchMedia('(prefers-reduced-motion:reduce)').matches||tramOn||!tq||tq.classList.contains('an')||!tq.contains(view)||tourTimer||followId||(ctl.autoRotate&&!troi)){yen=0;return}
    yen+=5;if(yen>=60&&!troi){troi=true;camFly=null;ctl.autoRotateSpeed=.25;ctl.autoRotate=true}},5000)}
trangSan=true;veTrang();
/* cuộn mượt bằng Lenis; vùng tự cuộn bên trong (cột bên, danh sách phiếu, khung 3D, ô nhập) giữ cách cuộn riêng */
if(window.Lenis&&!matchMedia('(prefers-reduced-motion:reduce)').matches){try{
  window.cuonMuot=new Lenis({autoRaf:true,duration:.9,prevent:n=>{for(let e=n;e&&e!==document.body;e=e.parentElement){
    if(e.id==='view'||e.tagName==='CANVAS'||e.tagName==='TEXTAREA'||e.tagName==='SELECT'||e.tagName==='DIALOG')return true;
    const o=getComputedStyle(e).overflowY;if((o==='auto'||o==='scroll')&&e.scrollHeight>e.clientHeight+1)return true}return false}})}catch(e){}}
requestAnimationFrame(loop);
}
(async()=>{
  const local=/^https?:$/.test(location.protocol)&&/^(localhost|127\.0\.0\.1)$/.test(location.hostname);let s=null;
  if(local&&location.hash!=='#mo-phong'){try{const r=await fetch('/api/state?since=0',{cache:'no-store'});if(r.ok)s=await r.json()}catch(e){}}
  main(s,local);
})();
