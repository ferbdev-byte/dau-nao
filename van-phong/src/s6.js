const evRoom=e=>e.owner&&ownerOf[e.owner];
const evWho=e=>e.kind==='model'?(MD['m-'+e.model]?'m-'+e.model:'brain'):e.kind==='update'?'brain':e.kind==='hub'?((evRoom(e)&&evRoom(e).id)||'kho'):e.kind==='report'||e.kind==='remind'?'report':e.kind==='backup'?'backup':e.kind==='cookie'?'vault':e.kind==='brain_on'?'brain':e.kind==='ask'?'me':e.kind.indexOf('device')===0?'sync':(evRoom(e)&&evRoom(e).id)||'kho';
function handleEvent(e){
  log(evWho(e),e.text,tstr(e.t));const rm=evRoom(e);
  if(e.kind==='file_add'||e.kind==='file_mod'){if(rm&&rm.star&&!LS.sync.off)spawnDoc(rm,true,e.name);else flare('kho',1.5)}
  else if(e.kind==='device_on'||e.kind==='device_off'){say('sync',e.kind==='device_on'?'Có máy vừa kết nối':'Một máy vừa ngắt',4);flare('sync',1.5)}
  else if(e.kind==='report'){sweep(['report','brain','kho']);say('report','Có báo cáo mới',5)}
  else if(e.kind==='remind'){sweep(['report']);say('report','17h: nhắc việc',6)}
  else if(e.kind==='backup')backupRun();
  else if(e.kind==='cookie'){flare('vault',2);say('vault','Có file cookie trong kho',5)}
  else if(e.kind==='brain_on'){flare('brain',2);say('brain','Bắt đầu phiên làm việc',4)}
  else if(e.kind==='hub'){if(rm&&rm.star)rm.star.flare=2}
  else if(e.kind==='model'){const m=MD['m-'+e.model];if(m&&m.star)m.star.flare=2}
}
function applyLive(s,first){
  const names=s.staff.map(u=>u.name),ms=(s.models||[]).slice(0,7);
  if(first)VER=s.ver||0;
  if(!first&&(ROOMS.some(r=>names.indexOf(r.staff)<0)||(s.ver&&s.ver!==VER)||ms.length!==MODELS.length||ms.some(x=>!MD['m-'+x.id]))){location.reload();return}
  ms.forEach(x=>{const m=MD['m-'+x.id];m.auth=x.auth;m.sessions=x.sessions||[]});
  s.staff.forEach(u=>{if(!ownerOf[u.name]){log('sys','Có thư mục nhân viên mới trong kho: '+u.name);addRoom({name:u.name,owner:norm(u.name)==='cuong'})}});
  if(s.org&&(s.org!==ORG||(s.name&&s.name!==SYS)))setOrg(s.org,s.name);
  LIVE=s;calcLS(s);
  ENT.forEach(e=>{const l=LS[e.id];if(!l)return;const ch=e.st!==l.st;e.st=l.st;e.next=l.detail;
    if(e.kind!=='agent'||!actUntil[e.id])actText[e.id]=l.text;
    const pl=rosterPill[e.id];if(pl&&(ch||first)){pl.className='pill '+l.st;pl.textContent=ST[l.st]}
    const st=STAR[e.id];if(st&&e.kind!=='room')st.kt=l.st==='ready'?1:l.st==='wait'?.6:.28;
    if(e.id===selected){if(ch||first)renderCard();else{const cr=$('card-real');if(cr&&cr.textContent!==l.detail)cr.textContent=l.detail}}});
  agents.forEach(a=>{IDLE[a.id]=LS[a.id].text});
  ROOMS.forEach(r=>{const l=LS[r.id];setOnline(r,!!(l&&l.online),true)});
  s.staff.forEach(u=>{const rm=ownerOf[u.name];if(!rm)return;const k=JSON.stringify([u.agents,u.inbox,u.doing,u.done]);rm.agents=u.agents||[];rm.inbox=u.inbox;rm.doing=u.doing;rm.done=u.done;if(k!==rm.hubKey){rm.hubKey=k;if(selected===rm.id)renderCard()}});
  (s.events||[]).forEach(e=>{if(e.id<=lastEv)return;lastEv=e.id;if(first)log(evWho(e),e.text,tstr(e.t));else handleEvent(e)});
  if(first)lastEv=Math.max(lastEv,s.last_event||0);
  updStats();liveUpd.textContent='Cập nhật lúc '+new Date().toLocaleTimeString('vi-VN')+' · máy chủ chạy liên tục '+dur(s.now-s.started)+(s.guard?' · lính canh đang trực':' · chưa có lính canh')+(s.update&&s.update.ok?' · bản '+s.update.head+(s.update.branch!=='main'?' (nhánh '+s.update.branch+')':'')+(s.update.behind?' · có '+s.update.behind+' thay đổi mới trên main':''):'');
  {const ub=$('btn-update'),n=s.update&&s.update.behind;ub.textContent=n?'Cập nhật ngay':'Kiểm tra cập nhật'}
  /* cập nhật chữ và bảng điều hành ngay tại đây: khi cửa sổ bị che, vòng lặp vẽ hình ngừng nhưng số liệu vẫn phải đúng */
  if(!first){stepSim(0);updUI()}
}
async function poll(){
  try{const r=await fetch('/api/state?since='+lastEv,{cache:'no-store'});if(!r.ok)throw 0;const s=await r.json();pollFail=0;applyLive(s,false)}
  catch(e){if(++pollFail>=3)liveUpd.textContent='Mất kết nối với máy chủ, đang thử lại…'}
  setTimeout(poll,2000);
}

/* ================= cập nhật giao diện ================= */
const sToday=$('s-today'),sPend=$('s-pending'),sBack=$('s-backed'),clock=$('clock'),dateEl=$('date'),roomsCount=$('rooms-count');
function updStats(){if(live){sToday.textContent=LIVE.kho.today;sPend.textContent=LIVE.kho.files;sBack.textContent=fmtB(LIVE.kho.free);return}sToday.textContent=sim.filedToday;sPend.textContent=pending();sBack.textContent=sim.backed+'/'+sim.filedTotal}
function updUI(){
  const t=hhmm(),ds=dateStr();if(clock.textContent!==t)clock.textContent=t;if(dateEl.textContent!==ds)dateEl.textContent=ds;
  if(!live&&!sliding){const v=String(Math.floor(sim.min/5)*5);if(timeIn.value!==v)timeIn.value=v;if(timeOut.textContent!==t)timeOut.textContent=t}
  MODELS.forEach(m=>{const k=m.auth+'|'+m.sessions.map(x=>x.id+x.activity+x.status+(x.pr||'')).join(',');if(k!==m.key){m.key=k;refreshModel(m)}});
  {const mc=MODELS.length+' tủ máy · '+MODELS.filter(m=>m.e.st==='ready').length+' model sẵn sàng · '+MODELS.reduce((a,m)=>a+m.busy,0)+' phiên đang chạy',el=$('models-count');if(el.textContent!==mc)el.textContent=mc}
  let on=0;
  ROOMS.forEach(r=>{if(r.online)on++;if(!r.star)return;const w=waitAt(r);
    if(!live)actText[r.id]=netDown>0?'Mất mạng · '+w+' hồ sơ dồn lại':r.online?(r.owner?'Máy đang mở':'Đang làm việc')+' · hôm nay gửi '+r.today+' hồ sơ':r.owner?'Máy tắt':'Vắng, bàn tắt đèn';
    const na=(r.agents||[]).filter(a=>a.active).length;syncOrbs(r,na);
    const want=r.tag+(na?' · '+na+' Claude':'')+(w?' · '+w+' chờ':'');if(r.star.label.userData.text!==want)r.star.label.userData.set(want)});
  const rc=ROOMS.length+' bàn · '+on+' người đang trong ca · '+Math.ceil(ROOMS.length/PER)+' dãy bàn';if(roomsCount.textContent!==rc)roomsCount.textContent=rc;
  if(!live){actText.kho=sim.filedTotal+' hồ sơ, hôm nay thêm '+sim.filedToday;actText.cloud='Đã nhận '+sim.backed+'/'+sim.filedTotal+' hồ sơ · gần nhất '+sim.lastBackup}
  ENT.forEach(e=>{const el=rosterAct[e.id];if(!el)return;const s=actOf(e.id);if(el.textContent!==s)el.textContent=s});
  const ca=$('card-act');if(ca){const s=actOf(selected);if(ca.textContent!==s)ca.textContent=s}
  drawHolo(Math.floor(sim.min/60));
  {const kt=live?'Trung tâm dữ liệu · '+LIVE.kho.files+' file':'Trung tâm dữ liệu · '+sim.filedTotal+' hồ sơ',kl=STAR.kho.label;if(kl.userData.text!==kt)kl.userData.set(kt);
   if(!live){const ct='Cloud · '+sim.backed+'/'+sim.filedTotal,cl=STAR.cloud.label;if(cl.userData.text!==ct)cl.userData.set(ct)}}
  updStats();updOps();
}

/* ================= bảng điều hành: điều cần để ý và việc đã giao ================= */
const watchEl=$('watch'),quickWho=$('quick-who'),quickIn=$('quick-in'),quickErr=$('quick-err');
let opsKey='',whoKey='',opsW=[],opsT=[];
/* mô phỏng tự rút ra điều cần để ý từ trạng thái của nó; bản trực tiếp nhận danh sách từ máy chủ */
function demoWatch(){
  const W=[],cho=ROOMS.reduce((a,r)=>a+(r.wait||0),0),no=sim.filedTotal-sim.backed;
  if(netDown>0)W.push({muc:'cao',ma:'mat-mang',text:'Mất mạng: '+cho+' hồ sơ đang dồn lại ở các bàn.',goi_y:'Có mạng lại thì chúng tự đổ về trung tâm dữ liệu.'});
  if(no>=6)W.push({muc:'vua',ma:'chua-sao-luu',text:no+' hồ sơ mới chưa được sao lưu.',goi_y:'',nut:'Sao lưu ngay',run:()=>doAction('backup')});
  ROOMS.forEach(r=>{if(!r.online&&r.inbox)W.push({muc:'vua',ma:'viec-cho-'+r.id,text:r.staff+' có '+r.inbox+' việc chờ trong hộp thư nhưng chưa vào ca.',goi_y:'Claude của '+r.staff+' sẽ nhận khi máy bật.',sel:r.id})});
  if(readQ.length>=6)W.push({muc:'thap',ma:'doc-cham',text:'Toà Điều hành còn '+readQ.length+' hồ sơ chưa đọc.',goi_y:''});
  return W;
}
function renderOps(W,T){
  const key=JSON.stringify([W.map(w=>w.ma+w.text),T.map(t=>t.id+t.state+t.agent+(t.ket_qua||'').length),live?Math.floor(Date.now()/60000):0]);
  if(key===opsKey)return;opsKey=key;opsW=W;opsT=T;
  const nang=W.filter(w=>w.muc==='cao').length;
  $('watch-count').textContent=W.length?(nang?nang+' việc nặng · ':'')+W.length+' mục':'';
  watchEl.innerHTML=W.length?W.map((w,i)=>{const nut=(w.do&&live)||w.run?w.nut:w.ai&&ownerOf[w.ai]?'Xem bàn '+w.ai:w.sel?'Xem':'';
    return'<li class="'+esc(w.muc)+'"><span class="t">'+esc(w.text)+'</span>'+(w.goi_y?'<span class="g">'+esc(w.goi_y)+'</span>':'')+(nut?'<button type="button" class="btn" data-w="'+i+'">'+esc(nut)+'</button>':'')+'</li>'}).join('')
    :'<li class="ok"><span class="t">Không có gì bất thường.</span></li>';
  const the=t=>'<li><button type="button" data-s="'+esc(t.staff)+'"><span class="tt">'+esc(t.title)+'</span><span class="tm">'+esc(t.staff+(t.agent?' · '+t.agent:'')+' · '+(live?(t.state==='xong'?'xong '+ago(t.updated):'giao '+ago(t.created)):(t.state==='xong'?'xong lúc ':'giao lúc ')+t.at))+'</span>'+(t.ket_qua?'<span class="tk">'+esc(short(t.ket_qua,120))+'</span>':'')+'</button></li>';
  [['cho','t-cho','n-cho','Chưa có việc nào chờ.'],['dang-lam','t-lam','n-lam','Chưa Claude nào đang làm việc được giao.'],['xong','t-xong','n-xong','Chưa có việc nào xong.']].forEach(c=>{
    const ds=T.filter(t=>t.state===c[0]);if(c[0]==='xong')ds.reverse();$(c[2]).textContent=ds.length;$(c[1]).innerHTML=ds.length?ds.slice(0,30).map(the).join(''):'<li class="none">'+c[3]+'</li>'});
  $('tasks-count').textContent=T.length?T.filter(t=>t.state==='cho').length+' chờ · '+T.filter(t=>t.state==='dang-lam').length+' đang làm · '+T.filter(t=>t.state==='xong').length+' đã xong':'';
}
$('ops').addEventListener('click',ev=>{
  const b=ev.target.closest('button');if(!b)return;
  if(b.dataset.w!=null){const w=opsW[+b.dataset.w];if(!w)return;
    if(w.do&&live){b.disabled=true;hostAct(w.do,'brain').then(()=>{opsKey=''})}else if(w.run)w.run();else{const id=w.sel||(ownerOf[w.ai]&&ownerOf[w.ai].id);if(id){stopTour();select(id,true)}}}
  else if(b.dataset.s!=null){const r=ownerOf[b.dataset.s];if(r){stopTour();select(r.id,true)}}
});
$('quick').addEventListener('submit',ev=>{ev.preventDefault();const r=R[quickWho.value],t=quickIn.value.trim();if(!r||t.length<8){quickErr.hidden=false;return}quickErr.hidden=true;quickIn.value='';giveStaff(r,t)});
quickIn.addEventListener('input',()=>{quickErr.hidden=true});
function updOps(){
  const k=ROOMS.map(r=>r.staff).join('|');if(k!==whoKey){whoKey=k;const v=quickWho.value;quickWho.innerHTML=ROOMS.map(r=>'<option value="'+r.id+'">'+esc(r.staff)+'</option>').join('');if(R[v])quickWho.value=v}
  renderOps(live?(LIVE.watch||[]):demoWatch(),live?(LIVE.tasks||[]):DEMO_T);
}

/* ================= vòng lặp ================= */
const still=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;
ready3d=true;resize();{const hv=homeView();cam.position.copy(hv.pos);ctl.target.copy(hv.tgt)}
if(still&&!live){setSpeed(0);hint.textContent='Mô phỏng đang dừng. Bấm 1× để chạy.'}
if(live){
  $('powers').hidden=true;$('speed').hidden=true;$('timebox').hidden=true;liveUpd.hidden=false;const tg=$('mode-tag');tg.textContent='Trực tiếp';tg.classList.add('live');
  $('sub').textContent='Dữ liệu thật từ máy host, cập nhật mỗi 2 giây: thư mục C:\\Kho, Syncthing, Claude CLI và các phiên trong Agent Orchestrator. Mỗi thư mục trong Nhan-vien là một bàn trong khu làm việc; có thư mục mới thì công ty kê thêm một bàn. Bấm một tủ máy trong AI Lab để giao việc thật cho model đó. Phòng ban nào chưa chạy ngoài đời thật thì tắt đèn.';
  $('l-today').textContent='File hôm nay';$('l-pending').textContent='Tổng file giấy tờ';$('l-backed').textContent='Ổ còn trống';
  $('note').textContent='Trang này chạy trên máy host và chỉ hiện những gì đo được thật: file trong C:\\Kho, trạng thái Syncthing, phiên Claude CLI, phiên trong Agent Orchestrator. Bàn sáng đèn và có người ngồi khi máy của người đó đang kết nối Syncthing. Mỗi gói dữ liệu bay về trung tâm dữ liệu diễn lại một file thật vừa xuất hiện hoặc vừa được sửa. Trang chỉ đọc tên file, không đọc nội dung. Các nút trong thẻ hồ sơ làm việc thật trên máy host: mở thư mục, lập báo cáo, quét lại đồng bộ, giao việc cho model. Thư Ký tự lập báo cáo mỗi sáng 7h35.';
  {const ub=$('btn-update');ub.hidden=false;ub.addEventListener('click',async()=>{ub.disabled=true;await hostAct({do:'update'},'brain');ub.disabled=false})}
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
function loop(now){
  const rdt=Math.min((now-last)/1000,.05);last=now;RT+=rdt;const dt=rdt*sim.speed,fx=live?rdt:rdt*Math.min(sim.speed,3);
  for(let r=dt;r>1e-6;r-=.1)stepSim(Math.min(r,.1));
  tickMeteors(fx);tickFlow(fx);RACKT.offset.y-=rdt*.22;{const w=Math.floor(RT/1.3);WIN[0].offset.y=(w%10)/10;WIN[1].offset.y=(Math.floor(w/2)%10)/10;WIN[2].offset.y=(Math.floor(w/3)%8)/8}
  const down_=netDown>0;
  for(const id in STAR){const s=STAR[id];s.flare=Math.max(0,s.flare-rdt*.9);s.k=lerp(s.k,s.kt,Math.min(1,rdt*2.5));s.born=Math.min(1,s.born+rdt*.6);
    const tw=1+Math.sin(RT*(1.3+s.ph*.2)+s.ph)*.07,b=(s.k*tw+s.flare*.7)*s.born,sel=id===selected?1.12:1;
    s.halo.scale.setScalar(s.size*3.6*(.45+.55*b)*sel);if(s.win)s.win.emissiveIntensity=.12+.9*Math.min(1.4,b);s.halo.material.opacity=clamp(.18+.82*b,0,1);s.core.scale.setScalar(s.size*.2*(.5+.5*Math.min(b,1.6)));
    if(s.bubT>0){s.bubT-=rdt;if(s.bubT<=0)s.bub.visible=false}}
  for(const r of ROOMS){if(!r.star)continue;roomPos(r,r.star.g.position);const p=r.tether.geometry.attributes.position;p.setXYZ(0,r.star.g.position.x,.22,r.star.g.position.z);p.needsUpdate=true;
    (r.orbs||[]).forEach((o,i)=>{const a=RT*1.8+i*PI*2/Math.max(1,r.orbs.length);o.position.set(Math.cos(a)*1.25,2.5+Math.sin(RT*2+i)*.12,Math.sin(a)*1.25)});if(r.fig){r.fig.visible=r.online;r.fig.position.y=Math.abs(Math.sin(RT*3+r.i))*.05;r.scr.color.setHex(r.online?r.e.col:0x1a2233)}r.tether.material.color.setHex(down_?0xe5484d:r.e.col);r.tether.material.opacity=down_?.5:r.online?.42+r.star.flare*.3:.08}
  for(const m of MODELS){if(!m.star)continue;m.moons.forEach((o,i)=>{const a=RT*(o.userData.busy?2.6:.5)+i*2.1,rr=1.5+i*.28;o.position.set(Math.cos(a)*(rr+.5),2.2+Math.sin(a*1.3+i)*.9,Math.sin(a)*(rr+.5))});
    m.panel.material.opacity=selected===m.id?1:.86}
  khoRing.rotation.y+=rdt*(.12+STAR.kho.flare*.9);khoDocs.geometry.setDrawRange(0,live?Math.min(220,30+LIVE.kho.files):Math.min(220,60+sim.filedToday*3));
  lineBoost=Math.max(0,lineBoost-rdt*.35);bdLine.material.opacity=.42+lineBoost*.5+Math.sin(RT*.8)*.05;pointer.material.opacity=.25+lineBoost*.3;if(ndLine)ndLine.material.opacity=.34+Math.sin(RT*.7+2)*.05;
  for(let i=beams.length-1;i>=0;i--){const b=beams[i];b.t-=rdt*.9;b.l.material.opacity=Math.max(0,b.t)*.9;const p=b.l.geometry.attributes.position,A=posOf(b.a),B=posOf(b.b);p.setXYZ(0,A.x,A.y,A.z);p.setXYZ(1,B.x,B.y,B.z);p.needsUpdate=true;
    if(b.t<=0){scene.remove(b.l);b.l.geometry.dispose();beams.splice(i,1)}}
  {const s=STAR[selected];selRing.visible=!!s;if(s){selRing.position.set(s.g.position.x,.3,s.g.position.z);selRing.scale.setScalar(s.foot*(1+Math.sin(RT*3)*.04))}}
  if(camFly){const k=Math.min(1,rdt*3.2);cam.position.lerp(camFly.pos,k);ctl.target.lerp(camFly.tgt,k);cam.lookAt(ctl.target);if(cam.position.distanceTo(camFly.pos)<.25)camFly=null}
  else{if(R[selected]&&R[selected].star&&followId===selected){tA.copy(R[selected].star.g.position).sub(ctl.target);ctl.target.add(tA);cam.position.add(tA)}ctl.update()}
  uiT+=rdt;if(uiT>.25){uiT=0;updUI()}
  renderer.render(scene,cam);requestAnimationFrame(loop);
}
requestAnimationFrame(loop);
}
(async()=>{
  const local=/^https?:$/.test(location.protocol)&&/^(localhost|127\.0\.0\.1)$/.test(location.hostname);let s=null;
  if(local&&location.hash!=='#mo-phong'){try{const r=await fetch('/api/state?since=0',{cache:'no-store'});if(r.ok)s=await r.json()}catch(e){}}
  main(s,local);
})();
