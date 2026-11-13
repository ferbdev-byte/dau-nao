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
const railEl=$('rail'),clock=$('clock'),dateEl=$('date'),roomsCount=$('rooms-count');let railKey='';
/* dải số đo dưới biển tên: hồ sơ ở đâu và an toàn không, ai đang chạy, máy chủ có ổn không */
/* số đứng đầu một câu trả lời được viết to: "12 file trong kho" thành số 12 và phần còn lại */
const numV=v=>{const m=/^(\d+(?:[\/,.]\d+)?)\s+(.+)$/.exec(v);return m?'<b>'+esc(m[1])+'</b><span>'+esc(m[2])+'</span>':'<span>'+esc(v)+'</span>'};
function updStats(){
  const on=ROOMS.filter(r=>r.online).length,cl=ROOMS.reduce((a,r)=>a+(r.agents||[]).filter(x=>x.active).length,0),mr=MODELS.filter(m=>m.e.st==='ready').length;
  const who={k:'Người và AI',v:on+'/'+ROOMS.length+(live?' nhân viên đang kết nối':' người trong ca'),s:(cl?cl+' trợ lý AI đang làm việc':'chưa trợ lý AI nào đang làm')+', '+mr+'/'+MODELS.length+' AI sẵn sàng',c:on?'ok':'warn'};
  let rd;
  if(live){const k=LIVE.kho,b=LIVE.backup||{},u=LIVE.update||{};
    rd=[{k:'Hồ sơ',v:k.files+' file trong kho',s:k.today?'hôm nay thêm hoặc sửa '+k.today+' file':'hôm nay chưa có file mới',c:'ok'},
      {k:'Sao lưu',v:b.running?'Đang sao lưu':b.last?'Gần nhất '+ago(b.last):'Chưa sao lưu lần nào',s:'ổ đĩa còn trống '+fmtB(k.free),c:b.running?'ok':!b.last?'bad':LS.backup&&LS.backup.st==='ready'?'ok':'warn'},
      who,
      connLost?{k:'Máy chủ',v:'Mất kết nối',s:'đang thử nối lại',c:'bad'}:
      {k:'Máy chủ',v:LIVE.guard?'Hoạt động bình thường':'Đang chạy, chưa có lính canh',s:'chạy liên tục '+dur(LIVE.now-LIVE.started)+'. ',c:LIVE.guard?'ok':'warn',
       act:u.ok&&u.behind?'Cập nhật ngay, có '+u.behind+' thay đổi mới':'Kiểm tra cập nhật'}];
  }else{const no=sim.filedTotal-sim.backed,p=pending();
    rd=[{k:'Hồ sơ',v:sim.filedTotal+' hồ sơ trong kho',s:'hôm nay thêm '+sim.filedToday+(p?', '+p+' đang bay về':''),c:'ok'},
      {k:'Sao lưu',v:sim.backed+'/'+sim.filedTotal+' đã lên cloud',s:'lần gần nhất lúc '+sim.lastBackup,c:no>=6?'warn':'ok'},
      who,
      {k:'Máy chủ',v:'Bản mô phỏng',s:'số liệu là ví dụ, không nối máy host',c:''}];
  }
  const key=JSON.stringify(rd)+updBusy+sparkH;if(key===railKey)return;railKey=key;
  railEl.innerHTML=rd.map((x,i)=>'<div class="'+x.c+'" title="'+esc(x.v+'. '+x.s)+'"><dt>'+x.k+'</dt>'+(i?'':sparkH)+'<dd class="v">'+numV(x.v)+'</dd><dd class="s">'+esc(x.s)+(x.act?' <button type="button" class="lnk" data-act="update"'+(updBusy?' disabled':'')+'>'+esc(updBusy?'Đang kiểm tra…':x.act)+'</button>':'')+'</dd></div>').join('');
}
railEl.addEventListener('click',async ev=>{const b=ev.target.closest('[data-act="update"]');if(!b||updBusy)return;updBusy=true;updStats();await hostAct({do:'update'},'brain');updBusy=false;updStats()});
function updUI(){
  const t=hhmm(),ds=dateStr();if(clock.textContent!==t)clock.textContent=t;if(dateEl.textContent!==ds)dateEl.textContent=ds;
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
  ENT.forEach(e=>{const el=rosterAct[e.id];if(!el)return;const s=actOf(e.id);if(el.textContent!==s){el.textContent=s;rosterBtn[e.id].title=E[e.id].name+': '+s}});
  const ca=$('card-act');if(ca){const s=actOf(selected);if(ca.textContent!==s)ca.textContent=s}
  drawHolo(Math.floor(sim.min/60));
  {const kt=live?'Kho hồ sơ · '+LIVE.kho.files+' file':'Kho hồ sơ · '+sim.filedTotal+' hồ sơ',kl=STAR.kho.label;if(kl.userData.text!==kt)kl.userData.set(kt);
   if(!live){const ct='Cloud · '+sim.backed+'/'+sim.filedTotal,cl=STAR.cloud.label;if(cl.userData.text!==ct)cl.userData.set(ct)}}
  updStats();updOps();
}

/* ================= bảng điều hành: điều cần để ý và việc đã giao ================= */
const quickVai=$('quick-vai'),watchEl=$('watch'),quickWho=$('quick-who'),quickIn=$('quick-in'),quickErr=$('quick-err');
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
  const one=(w,i)=>{const nut=(w.do&&live)||w.run?w.nut:w.ai&&ownerOf[w.ai]?'Xem bàn '+w.ai:w.sel?'Xem':'';
    return'<li class="'+esc(w.muc)+'"><p><b class="sev">'+(SEV[w.muc]||SEV.thap)+'</b>'+esc(w.text)+(w.goi_y?'<span class="g">'+esc(w.goi_y)+'</span>':'')+'</p>'+(nut?'<button type="button" class="btn" data-w="'+i+'">'+esc(nut)+'</button>':'')+'</li>'};
  const chinh=W.map((w,i)=>w.muc==='thap'?'':one(w,i)).join(''),nhe=W.map((w,i)=>w.muc==='thap'?one(w,i):'').join(''),soNhe=W.filter(w=>w.muc==='thap').length;
  watchEl.innerHTML=(chinh||'<li class="ok"><p><b class="sev">Ổn</b>Không có gì cần anh xử lý.</p></li>')
    +(soNhe?'<li class="more"><details'+(watchOpen?' open':'')+'><summary>'+soNhe+' ghi chú khác</summary><ul class="watch">'+nhe+'</ul></details></li>':'');
  {const d=watchEl.querySelector('.more details');if(d)d.addEventListener('toggle',()=>{watchOpen=d.open})}
  const the=t=>'<li><button type="button" data-s="'+esc(t.staff)+'"><span class="tt">'+esc(t.title)+'</span><span class="tm">'+esc(t.staff+(t.agent?', '+t.agent:'')+', '+(live?(t.state==='xong'?'xong '+ago(t.updated):'giao '+ago(t.created)):(t.state==='xong'?'xong lúc ':'giao lúc ')+t.at))+'</span>'+(t.ket_qua?'<span class="tk">'+esc(short(t.ket_qua,120))+'</span>':'')+'</button></li>';
  [['cho','t-cho','n-cho','Việc vừa giao nằm ở đây cho tới khi một Claude nhận.'],['dang-lam','t-lam','n-lam','Claude nhận việc thì thẻ chuyển sang đây.'],['xong','t-xong','n-xong','Việc xong hiện ở đây, kèm kết quả.']].forEach(c=>{
    const ds=T.filter(t=>t.state===c[0]);if(c[0]==='xong')ds.reverse();$(c[2]).textContent=ds.length;$(c[1]).innerHTML=ds.length?ds.slice(0,30).map(the).join(''):'<li class="none">'+c[3]+'</li>'});
  $('tasks-count').textContent=T.length?'':'chọn người, viết việc, bấm Giao việc';
}
$('ops').addEventListener('click',ev=>{
  const b=ev.target.closest('button');if(!b)return;
  if(b.dataset.w!=null){const w=opsW[+b.dataset.w];if(!w)return;
    if(w.do&&live){b.disabled=true;hostAct(w.do,'brain').then(()=>{opsKey=''})}else if(w.run)w.run();else{const id=w.sel||(ownerOf[w.ai]&&ownerOf[w.ai].id);if(id){stopTour();select(id,true)}}}
  else if(b.dataset.s!=null){const r=ownerOf[b.dataset.s];if(r){stopTour();select(r.id,true)}}
});
$('quick').addEventListener('submit',ev=>{ev.preventDefault();const r=R[quickWho.value],t=quickIn.value.trim();if(!r||t.length<8){quickErr.hidden=false;return}quickErr.hidden=true;quickIn.value='';giveStaff(r,t,quickVai.value)});
quickIn.addEventListener('input',()=>{quickErr.hidden=true});
function updOps(){
  /* vai công ty soạn sẵn: chọn một vai thì chỉ tác nhân giữ vai đó nhận việc */
  {const vs=live?(LIVE.vai||[]):[],kv=vs.map(v=>v.name).join('|');if(kv!==quickVai.dataset.k){quickVai.dataset.k=kv;const cu=quickVai.value;
    quickVai.innerHTML='<option value="">Vai: bất kỳ</option>'+vs.map(v=>'<option value="'+esc(v.name)+'" title="'+esc(v.desc+' Kỹ năng: '+v.skills.join(', '))+'">Vai: '+esc(v.name)+'</option>').join('');quickVai.value=cu;quickVai.hidden=!vs.length}}
  const k=ROOMS.map(r=>r.staff).join('|');if(k!==whoKey){whoKey=k;const v=quickWho.value;quickWho.innerHTML=ROOMS.map(r=>'<option value="'+r.id+'">'+esc(r.staff)+'</option>').join('');if(R[v])quickWho.value=v}
  renderOps(live?(LIVE.watch||[]):demoWatch(),live?(LIVE.tasks||[]):DEMO_T);
}

/* ================= vòng lặp ================= */
const still=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;
ready3d=true;resize();{const hv=homeView();cam.position.copy(hv.pos);ctl.target.copy(hv.tgt)}
if(still&&!live){setSpeed(0);hint.textContent='Mô phỏng đang dừng. Bấm 1× để chạy.'}
if(live){
  $('console').hidden=true;const tg=$('mode-tag');tg.textContent='Trực tiếp';tg.classList.add('live');
  $('sub').textContent='Dữ liệu thật từ máy host, cập nhật mỗi 2 giây: thư mục C:\\Kho, Syncthing, Claude CLI và các phiên trong Agent Orchestrator. Mỗi thư mục trong Nhan-vien là một bàn trong khu làm việc; có thư mục mới thì công ty kê thêm một bàn. Bấm một tủ máy trong AI Lab để giao việc thật cho model đó. Phòng ban nào chưa chạy ngoài đời thật thì tắt đèn.';
  $('note').textContent='Trang này chạy trên máy host và chỉ hiện những gì đo được thật: file trong C:\\Kho, trạng thái Syncthing, phiên Claude CLI, phiên trong Agent Orchestrator. Bàn sáng đèn và có người ngồi khi máy của người đó đang kết nối Syncthing. Mỗi gói dữ liệu bay về kho hồ sơ diễn lại một file thật vừa xuất hiện hoặc vừa được sửa. Trang chỉ đọc tên file, không đọc nội dung. Các nút trong thẻ hồ sơ làm việc thật trên máy host: mở thư mục, lập báo cáo, quét lại đồng bộ, giao việc cho model. Thư Ký tự lập báo cáo mỗi sáng 7h35.';
  askNote.textContent='Claude trên máy host trả lời thật và chỉ có quyền đọc C:\\Kho. Mỗi câu hỏi tính vào gói Ultra, thường mất 10 đến 60 giây.';askIn.placeholder='Ví dụ: hôm nay có file gì mới?';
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
  shT-=rdt;if(shT<=0){shT=.12;renderer.shadowMap.needsUpdate=true}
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
  renderer.render(scene,cam);requestAnimationFrame(loop);
}
/* ---- ba xấp phiếu việc: mỗi lần xem một xấp ---- */
const board=$('board');
function setTab(k){board.dataset.tab=k;Array.prototype.forEach.call(board.querySelectorAll('[data-tab]'),b=>b.setAttribute('aria-selected',String(b.dataset.tab===k)))}
board.addEventListener('click',ev=>{const b=ev.target.closest('[data-tab]');if(b)setTab(b.dataset.tab)});
$('seg').addEventListener('click',ev=>{const b=ev.target.closest('[data-mode]');if(b)setCmd(b.dataset.mode)});
$('attn').addEventListener('click',()=>$('ops').scrollIntoView({behavior:'smooth',block:'center'}));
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
  ROOMS.forEach(r=>L.push({t:'Giao việc cho '+r.staff,s:'Mở ô giao việc với người này đã chọn sẵn',run:()=>{setCmd('giao');quickWho.value=r.id;quickIn.focus()}}));
  [['cho','Xem việc chờ nhận'],['lam','Xem việc đang làm'],['xong','Xem việc đã xong']].forEach(x=>L.push({t:x[1],s:'',run:()=>{setCmd('giao');setTab(x[0]);board.scrollIntoView({block:'nearest'})}}));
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
function palOpen(){if(pal.open||!pal.showModal)return;palIn.value='';palI=0;pal.showModal();palDraw();palIn.focus()}
$('pal-open').addEventListener('click',palOpen);
palIn.addEventListener('input',()=>{palI=0;palDraw()});
palIn.addEventListener('keydown',ev=>{if(ev.key==='ArrowDown'||ev.key==='ArrowUp'){ev.preventDefault();palI=(palI+(ev.key==='ArrowDown'?1:palL.length-1))%Math.max(1,palL.length);palDraw()}else if(ev.key==='Enter'){ev.preventDefault();palRun(palI)}});
palLs.addEventListener('click',ev=>{const li=ev.target.closest('[data-i]');if(li)palRun(+li.dataset.i)});
pal.addEventListener('click',ev=>{if(ev.target===pal)pal.close()});
document.addEventListener('keydown',ev=>{const t=ev.target,go=t&&(/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName)||t.isContentEditable);
  if((ev.ctrlKey||ev.metaKey)&&(ev.key==='k'||ev.key==='K')){ev.preventDefault();palOpen()}else if(ev.key==='/'&&!go&&!ev.ctrlKey&&!ev.metaKey&&!ev.altKey){ev.preventDefault();palOpen()}});
requestAnimationFrame(loop);
}
(async()=>{
  const local=/^https?:$/.test(location.protocol)&&/^(localhost|127\.0\.0\.1)$/.test(location.hostname);let s=null;
  if(local&&location.hash!=='#mo-phong'){try{const r=await fetch('/api/state?since=0',{cache:'no-store'});if(r.ok)s=await r.json()}catch(e){}}
  main(s,local);
})();
