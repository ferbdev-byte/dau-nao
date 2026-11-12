
/* ================= trực tiếp: dữ liệu thật từ máy host ================= */
let lastEv=0,pollFail=0,VER=0;const liveUpd=$('live-upd');
const dur=s=>s<3600?Math.max(1,Math.round(s/60))+' phút':s<172800?(s/3600).toFixed(1).replace('.',',')+' giờ':Math.round(s/86400)+' ngày';
function calcLS(s){
  const sy=s.sync,dv=sy.devices||[],conn=dv.filter(d=>d.connected).length;
  LS.sync={st:!sy.running?'off':conn?'ready':'wait',off:!sy.running,
    text:!sy.running?'Syncthing không chạy':sy.syncing?'Đang đồng bộ '+sy.syncing+' thư mục':dv.length?conn+'/'+dv.length+' máy nhân viên đang kết nối':'Syncthing chạy, chưa ghép máy nhân viên nào',
    detail:!sy.running?'Không gọi được Syncthing trên máy host. Mở Syncthing để đồng bộ chạy lại.':'Syncthing đang chạy với '+(sy.folders||[]).length+' thư mục đồng bộ, '+conn+'/'+dv.length+' máy nhân viên kết nối.'+(dv.length?'':' Cần Device ID của một máy nhân viên để ghép.')};
  const b=s.brain;
  LS.brain={st:b.cli?'ready':'off',off:false,busy:b.busy,active:b.active,
    text:b.busy?'Đang trả lời anh Cường bằng Claude trên máy host':b.active?'Đang chạy một phiên Claude trong C:\\Kho':'Chờ lệnh',
    detail:b.cli?'Claude CLI đã cài trên máy host.'+(b.last?' Phiên gần nhất trong C:\\Kho: '+ago(b.last)+'.':' Chưa có phiên nào trong C:\\Kho.'):'Chưa tìm thấy Claude CLI trên máy host.'};
  const k=s.backup;
  LS.backup={st:k.installed?'ready':'off',off:!k.installed,text:k.installed?(k.last?'Sao lưu gần nhất '+ago(k.last):'Đã cài rclone, chưa có lần sao lưu nào'):'Chưa cài rclone',
    detail:k.installed?'rclone đã cài.'+(k.last?' Nhật ký sao lưu cập nhật '+ago(k.last)+'.':' Chưa có nhật ký sao lưu.'):'Chưa cài rclone nên kho chưa được sao lưu lên cloud. Cho Claude biết cloud của anh là hãng nào.'};
  LS.cloud={st:k.installed&&k.last?'ready':'off',text:k.last?'Nhận bản sao lưu gần nhất '+ago(k.last):'Chưa có bản sao lưu nào',detail:LS.backup.detail};
  const r=s.report;
  LS.report={st:r.today?'ready':'wait',off:false,text:r.today?'Đã có báo cáo hôm nay':'Chưa có báo cáo hôm nay',
    detail:r.last?'Báo cáo gần nhất: '+r.last+' ('+ago(r.last_t)+').':'Chưa có báo cáo nào trong _DAU-NAO\\Bao-cao. Thư Ký tự lập báo cáo sau 7h35 mỗi sáng, hoặc bấm Lập báo cáo ngay.'};
  LS.screen={st:'ready',off:false,text:'Chờ lệnh',detail:'Điều khiển màn hình chạy theo lệnh trong chat Claude. Trang này không đo được hoạt động của nó.'};
  const c=s.cookie;
  LS.vault={st:c.count?'wait':'off',off:!c.count,text:c.count?'Cảnh báo: '+c.count+' file tên có chữ cookie nằm trong kho':'Chưa cài kho cookie',
    detail:c.count?'Có '+c.count+' file tên chứa chữ "cookie" trong kho giấy tờ. Nên chuyển sang kho mật khẩu riêng.':'Chưa cài kho cookie riêng. Trang này chỉ kiểm tra tên file, không đọc nội dung.'};
  LS.kho={st:'ready',text:s.kho.files+' file giấy tờ · '+fmtB(s.kho.bytes),detail:'Kho có '+s.kho.files+' file giấy tờ, hôm nay thêm hoặc sửa '+s.kho.today+'. Ổ còn trống '+fmtB(s.kho.free)+'.'};
  s.staff.forEach(u=>{const rm=ownerOf[u.name];if(!rm)return;const d=u.devices||[],on=d.filter(x=>x.connected);rm.today=u.today||0;
    LS[rm.id]={st:on.length?'ready':'wait',online:!!on.length,text:(on.length?'Máy '+on[0].name+' đang kết nối':d.length?'Máy '+d[0].name+' ngoại tuyến':'Chưa ghép máy')+' · '+u.files+' file',
      detail:'Thư mục Nhan-vien\\'+u.name+' có '+u.files+' file'+(u.last?', file mới nhất '+ago(u.last):'')+'. '+(d.length?'Máy đã ghép: '+d.map(x=>x.name+(x.connected?' (đang kết nối)':' (ngoại tuyến)')).join(', ')+'.':'Chưa có máy nhân viên nào ghép vào thư mục này.')}});
}
const evRoom=e=>e.owner&&ownerOf[e.owner];
const evWho=e=>e.kind==='model'?(MD['m-'+e.model]?'m-'+e.model:'brain'):e.kind==='report'?'report':e.kind==='backup'?'backup':e.kind==='cookie'?'vault':e.kind==='brain_on'?'brain':e.kind==='ask'?'me':e.kind.indexOf('device')===0?'sync':(evRoom(e)&&evRoom(e).id)||'kho';
function handleEvent(e){
  log(evWho(e),e.text,tstr(e.t));const rm=evRoom(e);
  if(e.kind==='file_add'||e.kind==='file_mod'){if(rm&&rm.g&&!LS.sync.off)spawnDoc(rm,true,e.name);else coreBoost=1}
  else if(e.kind==='device_on'||e.kind==='device_off'){say(A.sync,e.kind==='device_on'?'Có máy vừa kết nối':'Một máy vừa ngắt',4);ROOMS.forEach(r=>{r.pulse=1})}
  else if(e.kind==='report')interrupt(A.report,[{act:'Dán báo cáo mới lên bảng tin'},{go:BOARD},{face:PI},{wait:1},{say:'Có báo cáo mới'},{wait:2}]);
  else if(e.kind==='backup')backupRun();
  else if(e.kind==='cookie')say(A.vault,'Có file cookie trong kho',5);
  else if(e.kind==='brain_on')say(A.brain,'Bắt đầu phiên làm việc',4);
  else if(e.kind==='model'){const m=MD['m-'+e.model];if(m)m.pulse=1}
}
function applyLive(s,first){
  const names=s.staff.map(u=>u.name),ms=(s.models||[]).slice(0,7);
  if(first)VER=s.ver||0;
  if(!first&&(ROOMS.some(r=>names.indexOf(r.staff)<0)||(s.ver&&s.ver!==VER)||ms.length!==MODELS.length||ms.some(x=>!MD['m-'+x.id]))){location.reload();return}
  ms.forEach(x=>{const m=MD['m-'+x.id];m.auth=x.auth;m.sessions=x.sessions||[]});
  s.staff.forEach(u=>{if(!ownerOf[u.name]){log('sys','Có thư mục nhân viên mới trong kho: '+u.name);addRoom({name:u.name,owner:norm(u.name)==='cuong'})}});
  LIVE=s;calcLS(s);
  ENT.forEach(e=>{const l=LS[e.id];if(!l)return;const ch=e.st!==l.st;e.st=l.st;e.next=l.detail;
    if(e.kind!=='agent')actText[e.id]=l.text;
    const pl=rosterPill[e.id];if(pl&&(ch||first)){pl.className='pill '+l.st;pl.textContent=ST[l.st]}
    if(e.id===selected){if(ch||first)renderCard();else{const cr=$('card-real');if(cr&&cr.textContent!==l.detail)cr.textContent=l.detail}}});
  agents.forEach(a=>{const off=!!LS[a.id].off;if(off!==!!a.off){a.off=off;setSleep(a,off,a.id==='sync'?'Chưa chạy':'Chưa cài');if(a.id===selected)renderCard()}});
  ROOMS.forEach(r=>{const l=LS[r.id];setOnline(r,!!(l&&l.online),true,first)});
  sim.hourly=s.hourly;
  (s.events||[]).forEach(e=>{if(e.id<=lastEv)return;lastEv=e.id;if(first)log(evWho(e),e.text,tstr(e.t));else handleEvent(e)});
  if(first)lastEv=Math.max(lastEv,s.last_event||0);
  updStats();drawBoard();liveUpd.textContent='Cập nhật lúc '+new Date().toLocaleTimeString('vi-VN')+' · máy chủ chạy liên tục '+dur(s.now-s.started)+(s.guard?' · lính canh đang trực':' · chưa có lính canh');
}
async function poll(){
  try{const r=await fetch('/api/state?since='+lastEv,{cache:'no-store'});if(!r.ok)throw 0;const s=await r.json();pollFail=0;applyLive(s,false)}
  catch(e){if(++pollFail>=3)liveUpd.textContent='Mất kết nối với máy chủ của thành, đang thử lại…'}
  setTimeout(poll,2000);
}

/* ================= cập nhật giao diện ================= */
const sToday=$('s-today'),sPend=$('s-pending'),sBack=$('s-backed'),clock=$('clock'),dateEl=$('date'),roomsCount=$('rooms-count');
function updStats(){if(live){sToday.textContent=LIVE.kho.today;sPend.textContent=LIVE.kho.files;sBack.textContent=fmtB(LIVE.kho.free);return}sToday.textContent=sim.filedToday;sPend.textContent=pending();sBack.textContent=sim.backed+'/'+sim.filedTotal}
let lastWall='';
function updUI(){
  const t=hhmm(),ds=dateStr();if(clock.textContent!==t)clock.textContent=t;if(dateEl.textContent!==ds)dateEl.textContent=ds;
  if(!live&&!sliding){const v=String(Math.floor(sim.min/5)*5);if(timeIn.value!==v)timeIn.value=v;if(timeOut.textContent!==t)timeOut.textContent=t}
  MODELS.forEach(m=>{const k=m.auth+'|'+m.sessions.map(x=>x.id+x.activity+x.status+(x.pr||'')).join(',');if(k!==m.key){m.key=k;refreshModel(m)}});
  {const mc=MODELS.length+' bia · '+MODELS.filter(m=>m.e.st==='ready').length+' model sẵn sàng · '+MODELS.reduce((a,m)=>a+m.busy,0)+' phiên đang chạy',el=$('models-count');if(el.textContent!==mc)el.textContent=mc}
  let on=0;const open=railOpen();
  ROOMS.forEach(r=>{if(r.online)on++;if(!r.g)return;const w=waitAt(r);
    if(!live)actText[r.id]=netDown>0?'Mất mạng · '+w+' hồ sơ dồn trên bệ hạc':r.online?(r.owner?'Máy đang mở':'Đang làm việc')+' · hôm nay gửi '+r.today+' hồ sơ':r.owner?'Máy tắt':'Vắng, đèn tắt';
    const want=r.tag+(w?' · '+w+' chờ':'');if(r.label.userData.text!==want)r.label.userData.set(want);
    const h=clamp(r.today*.045,0,.9);r.pile.visible=h>0;if(h>0){r.pile.scale.y=h;r.pile.position.y=1.3+h/2}
    r.lampM.color.setHex(!open?LAMPC.down:r.online?LAMPC.on:LAMPC.off);r.pool.visible=r.online&&nightK>.05;
    r.tM.color.setHex(!open?LAMPC.down:r.e.col);r.tM.opacity=!open?.5:r.online?.45+.3*nightK:.1;r.gemM.emissiveIntensity=r.online?.5+.8*nightK:.06});
  const rc=ROOMS.length+' đảo phòng · '+on+' đang sáng đèn · đảo xa nhất cách Chính điện '+Math.round(isletPos(Math.max(0,ROOMS.length-1)).r)+' m';if(roomsCount.textContent!==rc)roomsCount.textContent=rc;
  if(!live){actText.kho=sim.filedTotal+' hồ sơ, hôm nay thêm '+sim.filedToday;
  actText.cloud='Đã nhận '+sim.backed+'/'+sim.filedTotal+' hồ sơ · gần nhất '+sim.lastBackup}
  actText.me=me.fly?'Đang cưỡi mây':me.moving?'Đang đi bộ':me.region==='keep'?'Đang đứng trong thành mẹ':'Đang ở '+(R[me.region]?R[me.region].e.name:'trên mây');
  agents.forEach(a=>{const want=mode==='god'?a.e.name+' · '+short(actOf(a.id),22):a.e.name;if(a.label.userData.text!==want)a.label.userData.set(want)});
  ENT.forEach(e=>{const s=actOf(e.id),el=rosterAct[e.id];if(el.textContent!==s)el.textContent=s});
  const ca=$('card-act');if(ca){const s=actOf(selected);if(ca.textContent!==s)ca.textContent=s}
  if(!live&&sPend.textContent!==String(pending()))updStats();
  sprites.forEach(s=>{const rg=s.userData.range;if(rg){s.getWorldPosition(tmp);s.visible=cam.position.distanceTo(tmp)<rg}});
  const key=live?t+LIVE.kho.today+'|'+LIVE.kho.files+'|'+LIVE.kho.free+'|'+on:t+sim.filedToday+'|'+pending()+'|'+sim.backed+'|'+on+'|'+ROOMS.length;if(key!==lastWall){lastWall=key;drawWall()}
}

/* ================= vòng lặp ================= */
const still=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;
ready3d=true;camLimits();setMode('orbit');{const hv=homeView();cam.position.copy(hv.pos);ctl.target.copy(hv.tgt);camFly=null}
if(still&&!live){setSpeed(0);hint.textContent='Mô phỏng đang dừng. Bấm 1× để chạy.'}
if(live){
  $('powers').hidden=true;$('speed').hidden=true;$('timebox').hidden=true;liveUpd.hidden=false;const tg=$('mode-tag');tg.textContent='Trực tiếp';tg.classList.add('live');
  $('sub').textContent='Dữ liệu thật từ máy host, cập nhật mỗi 2 giây: thư mục C:\\Kho, Syncthing, Claude CLI và các phiên trong Agent Orchestrator. Bấm vào bia trên Tường Model để giao việc thật cho model đó. Mỗi thư mục trong Nhan-vien là một hòn đảo phòng; có thư mục mới thì một hòn đảo mới trồi lên từ biển mây. Agent nào chưa chạy ngoài đời thật thì ngồi im.';
  $('l-today').textContent='File hôm nay';$('l-pending').textContent='Tổng file giấy tờ';$('l-backed').textContent='Ổ còn trống';
  $('note').textContent='Trang này chạy trên máy host và chỉ hiện những gì đo được thật: file trong C:\\Kho, trạng thái Syncthing, phiên Claude CLI. Đảo phòng sáng đèn và dây neo sáng lên khi máy của người đó đang kết nối Syncthing. Mỗi con hạc giấy bay về Chính điện diễn lại một file thật vừa xuất hiện hoặc vừa được sửa. Rồng Mây chỉ xuất hiện khi rclone đã cài. Trang chỉ đọc tên file, không đọc nội dung. Các nút trong thẻ hồ sơ làm việc thật trên máy host: mở thư mục, lập báo cáo, quét lại đồng bộ, giao việc cho model. Thư Ký tự lập báo cáo mỗi sáng 7h35.';
  askNote.textContent='Claude trên máy host trả lời thật và chỉ có quyền đọc C:\\Kho. Mỗi câu hỏi tính vào gói Ultra, thường mất 10 đến 60 giây.';askIn.placeholder='Ví dụ: hôm nay có file gì mới?';
  applyLive(LIVE,true);setTimeout(poll,2000);
}
if(LOCAL){const ml=$('mode-link');ml.hidden=false;if(!live){ml.textContent='Về bản trực tiếp';ml.href='#'}
  ml.addEventListener('click',e=>{e.preventDefault();location.hash=live?'mo-phong':'';location.reload()})}
agents.forEach(a=>{actText[a.id]='Vào vị trí';a.g.position.set(a.x,0,a.z);a.g.rotation.y=a.yaw;a.body.position.y=.12});
env();drawBoard();updStats();updUI();renderCard();drawMini();
let last=performance.now(),uiT=0,mmT=0,RT=0;
function loop(now){
  const rdt=Math.min((now-last)/1000,.05);last=now;RT+=rdt;const dt=rdt*sim.speed;
  for(let r=dt;r>1e-6;r-=.1)stepSim(Math.min(r,.1));
  runTweens(rtw,rdt);env();
  /* người dùng: cưỡi mây giữa các đảo, đi bộ trong một đảo */
  const fw=keys.f-keys.b,sd=keys.r-keys.l;
  if(me.fly){const f=me.fly;f.t+=rdt/f.d;const k=Math.min(1,f.t),e=k*k*(3-2*k),y1=f.rm?f.rm.g.position.y:0;
    me.x=lerp(f.x0,f.x1,e);me.z=lerp(f.z0,f.z1,e);me.h=lerp(f.y0,y1,e)+Math.sin(k*PI)*(4.5+f.d*1.7);me.tyaw=Math.atan2(f.x1-f.x0,f.z1-f.z0);me.moving=false;
    if(k>=1){me.region=f.rm?f.rm.id:'keep';me.h=y1;me.fly=null;me.puff.visible=false;marker.visible=false;if(f.rm&&mode==='me')select(f.rm.id)}}
  else{
    if(fw||sd){me.path=[];me.pi=0;marker.visible=false;const az=ctl.getAzimuthalAngle(),fx=-Math.sin(az),fz=-Math.cos(az);
      let dx=fx*fw-fz*sd,dz=fz*fw+fx*sd;const L=Math.hypot(dx,dz),st=me.speed*rdt;dx/=L;dz/=L;
      if(!meBlocked(me.x+dx*st,me.z))me.x+=dx*st;if(!meBlocked(me.x,me.z+dz*st))me.z+=dz*st;me.tyaw=Math.atan2(dx,dz);me.moving=true}
    else if(me.pi<me.path.length){if(moveAlong(me,rdt))marker.visible=false}else me.moving=false;
    me.h=me.region==='keep'||!R[me.region]?0:R[me.region].g.position.y}
  {let d=me.tyaw-me.yaw;d=Math.atan2(Math.sin(d),Math.cos(d));me.yaw+=d*Math.min(1,rdt*12);me.g.rotation.y=me.yaw;
   if(me.moving)me.walkT+=rdt*10;const sw=me.moving?Math.sin(me.walkT)*.7:0,k=Math.min(1,rdt*14);
   me.legs[0].rotation.x=lerp(me.legs[0].rotation.x,sw,k);me.legs[1].rotation.x=lerp(me.legs[1].rotation.x,-sw,k);
   me.arms[0].rotation.x=lerp(me.arms[0].rotation.x,me.fly?-.5:-sw*.7,k);me.arms[1].rotation.x=lerp(me.arms[1].rotation.x,me.fly?-.5:sw*.7,k);
   me.g.position.set(me.x,me.h+(me.moving?Math.abs(Math.sin(me.walkT))*.05:0),me.z);marker.scale.setScalar(1+Math.sin(RT*6)*.15)}
  /* agent */
  for(const a of agents){
    let d=a.tyaw-a.yaw;d=Math.atan2(Math.sin(d),Math.cos(d));a.yaw+=d*Math.min(1,dt*9);
    a.g.position.set(a.x,0,a.z);a.g.rotation.y=a.yaw;a.body.position.y=.12+(a.sleep?-.06:Math.sin(T*2.4+a.ph)*.035);
    const k=Math.min(1,dt*12),kr=Math.min(1,rdt*10);a.tilt=lerp(a.tilt,a.moving?.14:0,k);a.body.rotation.x=a.tilt;
    const dist=Math.hypot(me.x-a.x,me.z-a.z),near=dist<2.5&&!a.sleep&&me.region==='keep';
    if(near&&!a.near&&!a.moving&&RT>a.greetT&&me.moving){a.greetT=RT+25;a.wave=1.2;say(a,'Chào anh Cường',2.5);if(mode!=='orbit'||selected==='me')select(a.id)}
    a.near=near;
    let t0=0,t1=0;
    if(a.carry.length)t0=t1=-1.3;else if(a.moving){t0=Math.sin(T*7+a.ph)*.3;t1=-t0}
    else if(a.anim==='type'&&!a.sleep){t0=-1.05+Math.sin(T*15+a.ph)*.13;t1=-1.05+Math.sin(T*15+a.ph+2)*.13}
    if(a.wave>0){a.wave-=rdt;t1=-2.7;a.arms[1].rotation.z=Math.sin(RT*14)*.35;a.arms[1].rotation.x=lerp(a.arms[1].rotation.x,t1,kr)}
    else{a.arms[1].rotation.z=lerp(a.arms[1].rotation.z,0,kr);a.arms[1].rotation.x=lerp(a.arms[1].rotation.x,t1,k)}
    a.arms[0].rotation.x=lerp(a.arms[0].rotation.x,t0,k);
    if(near&&!a.moving){let h=Math.atan2(me.x-a.x,me.z-a.z)-a.yaw;h=clamp(Math.atan2(Math.sin(h),Math.cos(h)),-1.3,1.3);a.head.rotation.y=lerp(a.head.rotation.y,h,kr)}
    else a.head.rotation.y=(a.moving||a.sleep||a.anim==='type')?lerp(a.head.rotation.y,0,kr):lerp(a.head.rotation.y,Math.sin(T*.9+a.ph)*.45,kr);
    a.head.rotation.x=lerp(a.head.rotation.x,a.sleep?.4:0,k);
    if(a.bubT>0&&a.bubT<1e8){a.bubT-=rdt;if(a.bubT<=0)a.bub.visible=false}
    if(mode==='god')updDots(a);
  }
  if(mode==='god')updDots(me);
  /* đảo phòng bồng bềnh và người trong từng phòng */
  for(const r of ROOMS){
    if(!r.g)continue;r.pulse=Math.max(0,r.pulse-rdt*1.4);r.floorM.emissiveIntensity=(r.online?.05+.2*nightK:0)+r.pulse*.4;
    if(r.tether.visible)r.g.position.y=r.y+Math.sin(RT*.6+r.ph)*.14;
    const f=r.f;if(!f||f.state==='off')continue;
    let d=f.tyaw-f.yaw;d=Math.atan2(Math.sin(d),Math.cos(d));f.yaw+=d*Math.min(1,rdt*10);const lift=1-f.t*f.t*(3-2*f.t);f.g.position.set(f.x,lift*9,f.z);f.g.rotation.y=f.yaw;
    if(f.moving)f.walkT+=dt*10;const sw=f.moving?Math.sin(f.walkT)*.7:0,k=Math.min(1,rdt*14);
    f.legs[0].rotation.x=lerp(f.legs[0].rotation.x,sw,k);f.legs[1].rotation.x=lerp(f.legs[1].rotation.x,-sw,k);
    let a0=-sw*.7,a1=sw*.7;
    if(f.docs.length)a0=a1=-1.2;else if(f.state==='work'&&!f.moving){a0=-1.1+Math.sin(T*14+r.i)*.12;a1=-1.1+Math.sin(T*14+r.i+2)*.12}
    if(f.wave>0){f.wave-=rdt;a1=-2.8;f.arms[1].rotation.z=Math.sin(RT*14)*.35}else f.arms[1].rotation.z=lerp(f.arms[1].rotation.z,0,k);
    f.arms[0].rotation.x=lerp(f.arms[0].rotation.x,a0,k);f.arms[1].rotation.x=lerp(f.arms[1].rotation.x,a1,k);
    const near=me.region===r.id&&Math.hypot(me.x-r.cx,me.z-r.cz)<IR;
    if(near&&!f.near&&RT>f.greetT&&f.state==='work'){f.greetT=RT+25;f.wave=1.6;const l=toLocal(r,me.x,me.z);f.tyaw=Math.atan2(l[0]-f.x,l[1]-f.z);log(r.id,r.staff+' chào anh Cường ghé đảo')}
    f.near=near;
  }
  /* đồ vật, rồng, tinh thể, thác, mây */
  for(const m of MODELS){if(!m.g)continue;m.pulse=Math.max(0,m.pulse-rdt*.45);const sel=selected===m.id?.3:0;m.g.position.y=WALLM.y+Math.sin(RT*.7+m.ph)*.12;m.gem.rotation.y+=rdt*(.6+m.busy*2.5+m.pulse*7);
    m.frameM.emissiveIntensity=.12+(m.busy?.35+.2*Math.sin(RT*4+m.ph):0)+m.pulse*.9+nightK*.15+sel;m.beam.material.opacity=.1+(m.busy?.22:0)+m.pulse*.5+sel*.4}
  coreBoost=Math.max(0,coreBoost-dt*.8);coreSpin.rotation.y+=dt*(.25+coreBoost*2.5);
  const vis=Math.min(48,16+sim.filedToday);
  coreDocs.forEach((d,i)=>{d.m.visible=i<vis;d.a+=dt*d.sp;d.m.position.set(Math.cos(d.a)*d.r,d.y+Math.sin(T*.8+d.a)*.08,Math.sin(d.a)*d.r);d.m.rotation.y=-d.a});
  holo.rotation.y+=dt*2.2;holoChart.rotation.y+=dt*1.2;
  plants.forEach((p,i)=>{p.rotation.z=Math.sin(T*.8+i)*.04;p.rotation.x=Math.cos(T*.6+i*2)*.03});
  flags.forEach((f,i)=>{f.rotation.y=Math.sin(RT*2.2+i*1.7)*.35});
  bellT=Math.max(0,bellT-rdt);bell.rotation.z=Math.sin(RT*10)*.5*Math.min(1,bellT);
  doorPivot.rotation.y=lerp(doorPivot.rotation.y,doorOpen?-1.25:0,Math.min(1,dt*6));
  beamOn=Math.max(0,beamOn-dt);cloudPulse=Math.max(0,cloudPulse-dt*.7);
  upBeam.material.opacity=.05+Math.min(1,beamOn)*.3;uplinkLight.intensity=Math.min(1,beamOn)*1.2;
  cloud.scale.setScalar(1.8*(1+cloudPulse*.18));cloud.position.y=24+Math.sin(T*.7)*.3;
  drG.visible=!live||!(LS.backup&&LS.backup.off);
  if(dragon.job||dragon.queue.length){for(let r=Math.min(dt,.6);r>1e-6;r-=.05)tickDragon(Math.min(r,.05))}else if(drG.visible)tickDragon(Math.min(.1,rdt*Math.min(sim.speed,3)));
  think=lerp(think,asking?1:A.brain.anim==='type'&&!A.brain.sleep?.55:.12,Math.min(1,rdt*3));
  crystal.rotation.y+=rdt*(.3+think*2.2);crystal.position.y=11.6+Math.sin(RT*.9)*.25;cryRings[0].rotation.z+=rdt*(.5+think*2);cryRings[1].rotation.z-=rdt*(.35+think*1.6);
  cryM.emissiveIntensity=.55+think*1.3+Math.sin(RT*6)*.12*think;cryBeam.material.opacity=.1+think*.35;cryLight.intensity=.25+think*.9+nightK*.3;
  fallTex.offset.y+=rdt*.55;sea.rotation.y+=rdt*.0035;
  drift.forEach(c=>{c.a+=rdt*c.sp;c.g.position.set(Math.cos(c.a)*c.r,c.y,KC[1]+Math.sin(c.a)*c.r)});
  ghost.position.y=isletPos(ROOMS.length).y+Math.sin(RT*.8)*.25;ghost.rotation.y+=rdt*.25;
  entPos(selected,tmp);ring.position.set(tmp.x,tmp.y-.93,tmp.z);ring.visible=selected!=='cloud'&&!MD[selected];ring.scale.setScalar(selected==='me'?.7:A[selected]?.75:selected==='kho'?2.2:R[selected]?IR+.5:1.3);
  /* camera */
  if(camFly){const k=Math.min(1,rdt*3.4);cam.position.lerp(camFly.pos,k);ctl.target.lerp(camFly.tgt,k);cam.lookAt(ctl.target);
    if(cam.position.distanceTo(camFly.pos)<.2)camFly=null}
  else{
    const fid=mode==='me'?'me':(followId||focusId);
    if(fid){entPos(fid,tmp);dlt.copy(tmp).sub(ctl.target);const far=dlt.length();dlt.multiplyScalar(Math.min(1,rdt*5));ctl.target.add(dlt);cam.position.add(dlt);
      if(fid===focusId&&!followId&&mode!=='me'&&far<.08)focusId=null;
      if(tourTimer){dlt.copy(cam.position).sub(ctl.target);dlt.setLength(lerp(dlt.length(),fid==='cloud'?46:R[fid]?22:15,Math.min(1,rdt*1.5)));cam.position.copy(ctl.target).add(dlt)}}
    ctl.update();
  }
  {const tx=Math.round(ctl.target.x/4)*4,tz=Math.round(ctl.target.z/4)*4;sun.target.position.set(tx,0,tz);sun.position.set(tx+sunOff.x,sunOff.y,tz+sunOff.z)}
  uiT+=rdt;if(uiT>.25){uiT=0;updUI()}
  mmT+=rdt;if(mmT>.12){mmT=0;drawMini()}
  renderer.render(scene,cam);requestAnimationFrame(loop);
}
requestAnimationFrame(loop);
}
(async()=>{
  const local=/^https?:$/.test(location.protocol)&&/^(localhost|127\.0\.0\.1)$/.test(location.hostname);let s=null;
  if(local&&location.hash!=='#mo-phong'){try{const r=await fetch('/api/state?since=0',{cache:'no-store'});if(r.ok)s=await r.json()}catch(e){}}
  main(s,local);
})();
