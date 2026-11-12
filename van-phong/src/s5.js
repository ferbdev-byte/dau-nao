
/* ================= lịch trong ngày và bước mô phỏng ================= */
const SCHED=[
  [120,inventory],[390,()=>log('sys','Mặt trời lên trên biển mây, các agent rời trạm sạc')],[455,()=>reportJob(false)],[480,startStandup],
  [720,()=>lunch('sync')],[732,()=>lunch('screen')],[744,()=>lunch('report')],[1020,eveningReminder],[1140,()=>nightMode()],[1175,()=>log('sys','Đêm xuống: đèn trời được thả lên từ sân thành và các đảo còn sáng đèn')],
  [1320,()=>backupRun(()=>'Thủ Kho sao lưu đêm: toàn bộ '+sim.backed+' hồ sơ đã lên cloud')]];
function newDay(){
  sim.date.setDate(sim.date.getDate()+1);
  sim.yest={n:sim.filedToday,top:ROOMS.filter(r=>r.today).sort((a,b)=>b.today-a.today).slice(0,3).map(r=>r.staff+' '+r.today).join(' · ')};
  sim.filedToday=0;sim.classified=0;ROOMS.forEach(r=>{r.today=0});sim.hourly.fill(0);updStats();
}
function jumpTo(min){sim.min=min;ROOMS.forEach(r=>setOnline(r,min>=r.on&&min<r.off,true,true));if(min>=1140||min<390)nightMode(true);log('sys','Chúa vặn đồng hồ sang '+fmt(min))}
if(!live)ROOMS.forEach(r=>setOnline(r,sim.min>=r.on&&sim.min<r.off,true,true));
const tm={arr:6,ck:48,bk:26,sl:2};
const vac={x:-6,z:-2,path:[],pi:0,speed:1.5,tyaw:0,moving:false,m:cyl(scene,.3,.3,.1,M(0x39424f,0x5be08a,.25),-6,.07,-2,20)};vac.m.visible=false;
function stepSim(dt){
  T+=dt;
  if(live){const d=new Date();sim.date=d;sim.min=d.getHours()*60+d.getMinutes()+d.getSeconds()/60}else{
  const prev=sim.min,night=sim.min>=1170||sim.min<360;sim.min+=dt*1.5*(night?4:1);
  let p0=prev;if(sim.min>=1440){sim.min-=1440;p0=prev-1440;newDay()}
  for(const s of SCHED)if(p0<s[0]&&sim.min>=s[0])s[1]();
  for(const r of ROOMS){if(p0<r.on&&sim.min>=r.on)setOnline(r,true);if(p0<r.off&&sim.min>=r.off)setOnline(r,false)}
  if(netDown>0){netDown-=dt;if(netDown<=0){netDown=0;log('sys','Có mạng lại: '+ROOMS.reduce((n,r)=>n+r.docs.length+r.queue.length,0)+' hồ sơ dồn trên bệ hạc được hạc giấy mang đi')}}
  tm.arr-=dt;if(tm.arr<=0){const on=ROOMS.filter(r=>r.online),st=on.filter(r=>!r.owner),own=on.filter(r=>r.owner)[0];let r=null;
    if(st.length)r=own&&Math.random()<.08?own:pick(st);else if(own&&sim.min<1170&&Math.random()<.2)r=own;
    if(r)spawnDoc(r,st.length>6&&Math.random()>6/st.length);
    tm.arr=clamp(rnd(9,18)/Math.max(1,st.length),1.2,9)*(sim.min>=720&&sim.min<780?2.4:1)}}
  for(const r of ROOMS)tickRoom(r,dt);
  tickCranes(dt);tickSkyLanterns(dt);
  if(!live){tm.ck-=dt;if(tm.ck<=0){if(!A.vault.jobs.length)cookieReq();tm.ck=rnd(70,120)}
  tm.bk-=dt;if(tm.bk<=0){if(sim.filedTotal>sim.backed&&!A.backup.jobs.length&&!dragon.job&&!dragon.queue.length&&!sim.standup&&netDown<=0)backupRun();tm.bk=26}}
  for(const a of agents)tickAgent(a,dt);
  const su=sim.standup;
  if(su){su.t+=dt;
    if(!su.started&&(su.n>=5||su.t>26)){su.started=true;su.t0=su.t;holoChart.visible=true;say(A.brain,'Hôm nay ưu tiên hợp đồng',5)}
    if(su.started&&su.t-su.t0>6){holoChart.visible=false;sim.standup=null;log('brain','Giao ban xong: ưu tiên hợp đồng, sao lưu theo từng lô')}}
  runTweens(tweens,dt);
  if(!live&&nightK>.6){vac.m.visible=true;if(vac.pi>=vac.path.length){let x,z,n=0;do{x=rnd(-12.5,12.5);z=rnd(-8.5,6)}while(isB(x,z)&&++n<20);vac.path=findPath(vac.x,vac.z,x,z);vac.pi=0}
    moveAlong(vac,dt);vac.m.position.set(vac.x,.07,vac.z);vac.m.rotation.y+=dt*2}else vac.m.visible=false;
}

/* ================= ánh sáng, bầu trời, sao và mây theo giờ ================= */
const C_N=new THREE.Color(0x15203a),C_D=new THREE.Color(0x9cc8ec),C_W=new THREE.Color(0xf5ae7c),Z_N=new THREE.Color(0x04060d),Z_D=new THREE.Color(0x2f78c8),WHITE=new THREE.Color(0xffffff);
function env(){
  const h=sim.min/60,k=sstep(5.5,7.2,h)-sstep(17.6,19.4,h),w=Math.max(0,1-Math.abs(h-6.4)/1.4,1-Math.abs(h-18.5)/1.4),n=1-k;
  sky.copy(C_N).lerp(C_D,k).lerp(C_W,w*.7);zen.copy(Z_N).lerp(Z_D,k).lerp(C_W,w*.2);scene.fog.color.copy(sky);paintSky();glassMat.emissive.copy(sky);glassMat.color.copy(sky);
  sun.intensity=.55*k;sun.castShadow=k>.04;sun.color.setRGB(1,lerp(1,.78,w),lerp(1,.55,w));
  const a=clamp((h-5.5)/14,0,1)*PI;sunOff.set(Math.cos(a)*40,16+Math.sin(a)*44,22);
  hemi.intensity=.4+.16*k;hemi.color.setRGB(lerp(.55,1,k),lerp(.66,1,k),lerp(.95,1,k));
  lamps.forEach(l=>{l.light.intensity=n;l.mat.emissiveIntensity=.15+n*.9});
  deskLight.intensity=.35+n*.75;coreLight.intensity=.5+n*.7;nightK=n;
  lanOn.emissiveIntensity=.25+n*1.1;flameM.emissiveIntensity=.5+n*.9;poolM.opacity=n*.2;winM.emissiveIntensity=n*1.3;
  cloudM.color.copy(WHITE).lerp(C_W,w*.5);cloudM.emissiveIntensity=.16+.1*k;starM.opacity=n*.95;moonM.opacity=n;fallM.opacity=.82-n*.35;
  if((n>.55)!==labelDark){labelDark=n>.55;sprites.forEach(s=>s.userData.set(s.userData.text))}
}

/* ================= camera, chế độ nhìn, bản đồ nhỏ, thao tác ================= */
const btnTour=$('btn-tour'),hint=$('hint'),pad=$('pad'),modeBtns=$('tools').querySelectorAll('[data-mode]');
const HINTS={orbit:'Kéo để xoay · cuộn để phóng · chuột phải để trượt · bấm nền để đi · bấm một đảo phòng để cưỡi mây sang đó',
  god:'Kéo để trượt bản đồ · cuộn để phóng · chấm màu là đường đi sắp tới của từng agent',
  me:'W A S D hoặc bấm nền để đi · bấm đảo khác hay bản đồ nhỏ để cưỡi mây tới đó · kéo để xoay góc nhìn'};
let camFly=null;
/* hướng nhìn chuẩn: từ phía đông nhìn sang, bắc nằm bên phải */
const homeView=()=>{const R=Math.min(worldR(),70),D=clamp((R*2.1+12)/(.768*Math.min(cam.aspect,1.7)),66,220);return{pos:V(.74*D,.58*D,KC[1]+.34*D),tgt:V(1,-1,KC[1]+1)}};
function camLimits(){ctl.maxDistance=Math.max(320,worldR()*5)}
function setMode(m){
  mode=m;focusId=null;Array.prototype.forEach.call(modeBtns,b=>b.setAttribute('aria-pressed',String(b.dataset.mode===m)));
  hint.textContent=HINTS[m];pad.hidden=m!=='me';
  ctl.minPolarAngle=0;ctl.maxPolarAngle=PI/1.9;ctl.mouseButtons.LEFT=THREE.MOUSE.ROTATE;ctl.touches.ONE=THREE.TOUCH.ROTATE;ctl.enablePan=m!=='me';ctl.screenSpacePanning=false;
  if(m==='god'){followId=null;const d=Math.min(ctl.maxDistance-4,2*(worldR()+3)/(.768*Math.min(1,cam.aspect))+6);
    camFly={pos:V(d*.03,d,KC[1]),tgt:V(0,0,KC[1])};ctl.maxPolarAngle=.5;ctl.mouseButtons.LEFT=THREE.MOUSE.PAN;ctl.touches.ONE=THREE.TOUCH.PAN}
  else if(m==='me'){followId=null;camFly={pos:V(me.x-Math.sin(me.yaw)*7.5,me.h+5.4,me.z-Math.cos(me.yaw)*7.5),tgt:V(me.x,me.h+1,me.z)};select('me')}
  else camFly=homeView();
  agents.forEach(a=>{a.dots.visible=m==='god'});me.dots.visible=m==='god';renderCard();
}
Array.prototype.forEach.call(modeBtns,b=>b.addEventListener('click',()=>{stopTour();setMode(b.dataset.mode)}));
let TOUR=[],tourI=0;
function tourStep(){const id=TOUR[tourI++%TOUR.length];selected=id;followId=id;renderCard()}
btnTour.addEventListener('click',()=>{
  if(tourTimer){stopTour();return}
  if(mode!=='orbit')setMode('orbit');camFly=null;tourI=0;TOUR=['brain','sync','kho'].concat(MODELS.filter(m=>m.e.st==='ready').slice(0,1).map(m=>m.id),['backup','report','screen','vault'],ROOMS.slice(0,3).map(r=>r.id),['cloud']);
  tourStep();tourTimer=setInterval(tourStep,7000);btnTour.setAttribute('aria-pressed','true');btnTour.textContent='Dừng tham quan'});
let keys={f:0,b:0,l:0,r:0};
const KEYMAP={KeyW:'f',ArrowUp:'f',KeyS:'b',ArrowDown:'b',KeyA:'l',ArrowLeft:'l',KeyD:'r',ArrowRight:'r'};
window.addEventListener('keydown',e=>{const k=KEYMAP[e.code];if(!k||e.ctrlKey||e.metaKey||e.altKey)return;const t=e.target&&e.target.tagName;if(t==='INPUT'||t==='TEXTAREA'||t==='SELECT')return;
  if(e.code.indexOf('Arrow')===0&&mode!=='me')return;keys[k]=1;e.preventDefault()});
window.addEventListener('keyup',e=>{if(KEYMAP[e.code])keys[KEYMAP[e.code]]=0});
window.addEventListener('blur',()=>{keys={f:0,b:0,l:0,r:0}});
Array.prototype.forEach.call(pad.querySelectorAll('button'),b=>{const k=b.dataset.k;
  b.addEventListener('pointerdown',e=>{keys[k]=1;e.preventDefault()});
  ['pointerup','pointerleave','pointercancel'].forEach(ev=>b.addEventListener(ev,()=>{keys[k]=0}));
  b.addEventListener('keydown',e=>{if(e.key===' '||e.key==='Enter')keys[k]=1});b.addEventListener('keyup',()=>{keys[k]=0})});
const ray=new THREE.Raycaster();let down=null;
const shown=o=>{for(;o;o=o.parent)if(!o.visible)return false;return true};
canvas.addEventListener('pointerdown',e=>{down=[e.clientX,e.clientY];if(tourTimer)stopTour()});
canvas.addEventListener('pointerup',e=>{if(!down||Math.abs(e.clientX-down[0])+Math.abs(e.clientY-down[1])>6)return;down=null;
  const r=canvas.getBoundingClientRect();ray.setFromCamera({x:(e.clientX-r.left)/r.width*2-1,y:-((e.clientY-r.top)/r.height)*2+1},cam);
  const hit=ray.intersectObjects(pickables,true).find(h=>h.object.userData.id&&shown(h.object));
  if(hit){const id=hit.object.userData.id,rm=R[id];
    if(rm&&hit.object.userData.floor){goTo(hit.point.x,hit.point.z,rm);if(selected!=='me')select(id);return}
    select(id);return}
  const o=ray.ray.origin,d=ray.ray.direction;if(d.y<-1e-4){const t=-o.y/d.y,x=o.x+d.x*t,z=o.z+d.z*t;if(inKeep(x,z))goTo(x,z,null)}});
Array.prototype.forEach.call($('speed').querySelectorAll('button'),b=>b.addEventListener('click',()=>setSpeed(+b.dataset.s)));
function setSpeed(s){sim.speed=s;Array.prototype.forEach.call($('speed').querySelectorAll('button'),b=>b.setAttribute('aria-pressed',String(+b.dataset.s===s)))}
const timeIn=$('time'),timeOut=$('time-out');let sliding=false;
timeIn.addEventListener('pointerdown',()=>{sliding=true});window.addEventListener('pointerup',()=>{sliding=false});
timeIn.addEventListener('input',()=>{timeOut.textContent=fmt(+timeIn.value)});
timeIn.addEventListener('change',()=>{jumpTo(+timeIn.value);sliding=false});
$('pw-room').addEventListener('click',()=>{stopTour();doAction('build_room')});
$('pw-burst').addEventListener('click',()=>{const on=ROOMS.filter(r=>r.online&&!r.owner),src=on.length?on:ROOMS;for(let i=0;i<8;i++)spawnDoc(pick(src),true);log('sys','Chúa dồn 8 hồ sơ xuống các phòng cùng lúc')});
$('pw-net').addEventListener('click',()=>netOutage());
const ring=new THREE.Mesh(new THREE.TorusGeometry(1,.03,8,56),Bm(0xffd54a,{fog:false}));ring.rotation.x=PI/2;ring.position.y=.07;scene.add(ring);
const tmp=V(0,0,0),dlt=V(0,0,0);
function entPos(id,v){if(id==='me')return v.set(me.x,me.h+1,me.z);const a=A[id];if(a)return v.set(a.x,1,a.z);const r=R[id];if(r&&r.g)return v.set(r.cx,r.g.position.y+1,r.cz);const md=MD[id];if(md&&md.g)return v.copy(md.g.position);
  return id==='cloud'?v.copy(cloud.position):v.set(0,1.2,0)}
function resize(){const w=view.clientWidth,h=view.clientHeight;if(!w||!h)return;renderer.setSize(w,h,false);cam.aspect=w/h;cam.updateProjectionMatrix();
  labelK=clamp(600/h,1,1.7);rescaleSprites()}
if(window.ResizeObserver)new ResizeObserver(resize).observe(view);else window.addEventListener('resize',resize);
resize();
if(document.fonts&&document.fonts.ready)document.fonts.ready.then(()=>{drawFloor();sprites.forEach(s=>s.userData.set(s.userData.text));drawWall();drawBoard()});

const mini=$('mini'),mg=mini.getContext('2d');let mmS=1;
function drawMini(){
  const W=mini.width,H=mini.height,cs=getComputedStyle(document.documentElement),c=n=>cs.getPropertyValue(n).trim()||'#888888',fg=c('--fg');
  mmS=Math.min(W,H)/(2*(worldR()+2));
  const X=(x,z)=>W/2-(z-KC[1])*mmS,Y=(x,z)=>H/2+(x-KC[0])*mmS;
  const rc=(x0,za,x1,zb,st)=>{const a=X(0,zb),b=Y(x0,0),w=(zb-za)*mmS,h=(x1-x0)*mmS;if(st)mg.strokeRect(a,b,w,h);else mg.fillRect(a,b,w,h)};
  const dot=(x,z,r)=>{mg.beginPath();mg.arc(X(x,z),Y(x,z),r,0,7);mg.fill()};
  mg.fillStyle=c('--panel');mg.fillRect(0,0,W,H);
  ROOMS.forEach(r=>{if(!r.g)return;mg.strokeStyle=r.online&&railOpen()?hex(r.e.col):c('--line');mg.lineWidth=2;mg.beginPath();mg.moveTo(X(0,KC[1]),Y(0,KC[1]));mg.lineTo(X(r.cx,r.cz),Y(r.cx,r.cz));mg.stroke()});
  mg.fillStyle=c('--well');rc(-17.5,-13.5,17.5,ZS);mg.fillStyle=c('--panel2');rc(-14,-10,14,10);mg.strokeStyle=c('--accent');mg.lineWidth=3;rc(-14,-10,14,10,1);mg.strokeStyle=fg;rc(-17.5,-13.5,17.5,ZS,1);
  ROOMS.forEach(r=>{if(!r.g)return;mg.fillStyle=hex(r.e.col);mg.globalAlpha=r.online?1:.3;dot(r.cx,r.cz,IR*mmS);mg.globalAlpha=1;
    if(r.id===selected){mg.strokeStyle=fg;mg.lineWidth=3;mg.beginPath();mg.arc(X(r.cx,r.cz),Y(r.cx,r.cz),IR*mmS+2,0,7);mg.stroke()}
    if(waitAt(r)){mg.fillStyle=fg;mg.fillRect(X(r.cx,r.cz)-4,Y(r.cx,r.cz)-4,8,8)}});
  mg.strokeStyle=c('--brass');mg.lineWidth=2;mg.setLineDash([5,4]);mg.beginPath();mg.arc(X(ghost.position.x,ghost.position.z),Y(ghost.position.x,ghost.position.z),IR*mmS,0,7);mg.stroke();mg.setLineDash([]);
  mg.fillStyle='#57c7ff';dot(0,0,Math.max(4,1.8*mmS));
  mg.fillStyle=c('--brass');cranes.forEach(k=>mg.fillRect(X(k.g.position.x,k.g.position.z)-3,Y(k.g.position.x,k.g.position.z)-3,6,6));
  if(drG.visible){mg.fillStyle='#2f9aa0';for(let i=0;i<5;i++){const p=dragon.hist[i*14];dot(p.x,p.z,5-i*.8)}}
  agents.forEach(a=>{mg.fillStyle=hex(a.e.col);dot(a.x,a.z,5)});
  mg.fillStyle='#ffffff';mg.strokeStyle='#d1497a';mg.lineWidth=4;mg.beginPath();mg.arc(X(me.x,me.z),Y(me.x,me.z),6,0,7);mg.fill();mg.stroke();
  const tx=X(ctl.target.x,ctl.target.z),tz=Y(ctl.target.x,ctl.target.z);mg.strokeStyle=fg;mg.lineWidth=2;mg.beginPath();mg.moveTo(tx-11,tz);mg.lineTo(tx+11,tz);mg.moveTo(tx,tz-11);mg.lineTo(tx,tz+11);mg.stroke();
}
mini.addEventListener('pointerdown',e=>{e.preventDefault();stopTour();
  const r=mini.getBoundingClientRect(),z=KC[1]-((e.clientX-r.left)/r.width*mini.width-mini.width/2)/mmS,x=KC[0]+((e.clientY-r.top)/r.height*mini.height-mini.height/2)/mmS,rm=isletAt(x,z,1.5);
  if(mode==='me'){if(rm)goTo(x,z,rm);else if(inKeep(x,z))goTo(x,z,null);return}
  followId=null;focusId=null;if(rm){select(rm.id);focusId=rm.id;return}
  camFly={pos:cam.position.clone().add(V(x-ctl.target.x,0,z-ctl.target.z)),tgt:V(x,ctl.target.y,z)}});

/* ================= nói chuyện với Thiên Khu (Claude thật nếu trang được phép, không thì trả lời theo mẫu) ================= */
let sampleFn=null,sampleOff=false,toolsOK=false;const turns=[];
const askIn=$('ask-in'),askBtn=$('ask-btn'),askErr=$('ask-err'),askNote=$('ask-note');
if(window.claude&&typeof window.claude.use==='function')window.claude.use('sample').then(fn=>{if(!fn)return;sampleFn=fn;
  askNote.textContent='Claude trả lời thật, tính vào lượng dùng Claude của người xem. Số liệu là của mô phỏng.';
  if(fn.limits)fn.limits().then(l=>{toolsOK=!!(l&&l.tools)}).catch(()=>{})}).catch(()=>{});
function rules(){
  const st={gio:hhmm(),ngay:dateStr(),ho_so_hom_nay:sim.filedToday,da_doc:sim.classified,chua_vao_kho:pending(),tong_ho_so:sim.filedTotal,da_sao_luu:sim.backed,sao_luu_gan_nhat:sim.lastBackup,
    so_phong:ROOMS.length,phong_dang_mo:ROOMS.filter(r=>r.online).length,tuong_model:MODELS.map(m=>({ten:m.e.name,trang_thai:actOf(m.id)})),
    phong:ROOMS.slice(0,14).map(r=>({ten:r.e.name,mo_cua:r.online,gui_hom_nay:r.today,cho_tren_be_hac:waitAt(r)})),
    mat_mang:netDown>0,dang_hop:!!sim.standup,agent:agents.map(a=>({ten:a.e.name,id:a.id,dang_lam:actOf(a.id)}))};
  return 'Bạn là Thiên Khu, agent điều phối trong "Thành Thiên Khu", một trang mô phỏng 3D hệ thống quản lý hồ sơ của anh Cường: một thành trì lơ lửng trên biển mây; Chính điện giữ kho và sáu agent; mỗi nhân viên có một hòn đảo phòng riêng neo vào thành bằng dây sáng, xếp xoắn ốc quanh thành; hồ sơ gấp thành hạc giấy bay về sân hạc; Rồng Mây chở bản sao lưu lên cloud; thêm người thì một hòn đảo mới trồi lên từ biển mây; trên Tường Model phía tây mỗi model AI có một tấm bia, anh bấm vào bia để giao việc cho model đó. Trả lời bằng tiếng Việt, tối đa 3 câu ngắn, không dùng markdown, xưng "em", gọi người hỏi là "anh".\n'+
    'Chỉ dùng số liệu trong TRẠNG THÁI bên dưới. Đó là số liệu mô phỏng, không phải hồ sơ thật. Từ trang này bạn không đọc được file thật trên máy host; nếu anh hỏi về file thật, hãy nói rõ và bảo anh hỏi Claude trên máy host. Không bao giờ đọc hay nói nội dung cookie: cookie do Két Sắt giữ.\n'+
    (toolsOK?'Khi anh ra lệnh cho thành (họp giao ban, sao lưu, báo cáo, kiểm kê, xin cookie, gọi một agent lại, gửi hồ sơ thử, thêm một đảo phòng, giả lập mất mạng), hãy gọi công cụ office_action rồi báo lại kết quả trong một câu.\n':'')+
    'TRẠNG THÁI MÔ PHỎNG: '+JSON.stringify(st)+'\n'+
    'TÌNH TRẠNG THẬT ngoài mô phỏng (ghi lúc 03:12 ngày 12/11/2026): '+ENT.filter(e=>e.st&&e.kind!=='room').map(e=>e.name+': '+ST[e.st]+'. '+e.next).join(' | ')+
    ' | Các phòng: chỉ thư mục của Cường có thật trên máy host và chưa ghép máy; các nhân viên khác là người ví dụ.';
}
function localAnswer(q){
  const s=norm(q);
  if(/giao ban|goi hop|hop ngay|hop di/.test(s))return doAction('standup')+'.';
  if(/sao luu|backup/.test(s))return doAction('backup')+'.';
  if(/bao cao/.test(s))return doAction('report')+'.';
  if(/kiem ke/.test(s))return doAction('inventory')+'.';
  if(/cookie/.test(s))return doAction('cookie')+'. Em không chạm vào cookie.';
  if(/mat mang/.test(s))return doAction('net_down')+'.';
  if(/(xay|them|mo rong|goi)/.test(s)&&/(phong|thanh|dao)/.test(s))return doAction('build_room')+'.';
  if(/gui/.test(s)&&/ho so/.test(s))return doAction('send_docs',{count:(s.match(/\d+/)||[3])[0]})+'.';
  for(const k in NAME2ID)if(k.indexOf(' ')>0&&s.indexOf(k)>=0&&/goi|lai day|den day|toi day/.test(s))return callOver(NAME2ID[k])+'.';
  return 'Hôm nay kho nhận '+sim.filedToday+' hồ sơ, còn '+pending()+' hồ sơ chưa vào kho, đã sao lưu '+sim.backed+'/'+sim.filedTotal+'. Thành có '+ROOMS.length+' phòng, '+ROOMS.filter(r=>r.online).length+' phòng đang mở cửa. Anh có thể bảo em gọi họp giao ban, sao lưu ngay, thêm một đảo phòng hoặc gọi một agent lại đây.';
}
async function askBrain(q){
  if(asking)return;
  asking=true;askBtn.disabled=true;addMsg('u',q);const out=addMsg('b',live?'Đang tra cứu trong C:\\Kho…':'Đang nghĩ…');
  interrupt(A.brain,live?[{act:'Tra cứu trong kho cho anh Cường'},{go:KHO.N},{face:0},{until:()=>!asking},{act:'Mang câu trả lời tới chỗ anh Cường'},{go:()=>nearMe(A.brain)},{call:()=>faceMe(A.brain)},{wait:4}]
    :[{act:'Nghe anh Cường dặn'},{go:()=>nearMe(A.brain)},{call:()=>faceMe(A.brain)},{until:()=>!asking},{wait:3}]);
  let ans;
  if(live){
    try{const r=await fetch('/api/ask',{method:'POST',headers:{'Content-Type':'application/json','X-DauNao':'1'},body:JSON.stringify({q})});const j=await r.json();ans=j.answer||j.error||'Claude trên máy host không trả lời.'}
    catch(e){ans='Không gọi được Claude trên máy host. Kiểm tra máy chủ của thành còn chạy không.'}
  }else if(sampleFn&&!sampleOff){
    try{
      const opts={modelTier:'quick',cache:false,onText:u=>{out.textContent=u.text;msgs.scrollTop=msgs.scrollHeight}};
      if(toolsOK)opts.tools=[{name:'office_action',
        description:'Ra lệnh cho thành mô phỏng, trả về một câu kết quả. action: standup = họp giao ban; backup = sao lưu lên cloud; report = Thư Ký mang báo cáo tới; inventory = kiểm kê kho; cookie = Két Sắt mang cookie tới cho anh Cường; send_docs = các phòng gửi count hồ sơ thử; build_room = gọi thêm một hòn đảo phòng cho một nhân viên mới; come = gọi agent target (brain, sync, backup, report, screen, vault) lại chỗ anh Cường; net_down = giả lập mất mạng 15 giây.',
        inputSchema:{type:'object',properties:{action:{type:'string',enum:['standup','backup','report','inventory','cookie','send_docs','build_room','come','net_down']},target:{type:'string'},count:{type:'number'}},required:['action']},
        execute:inp=>doAction(String(inp.action),{target:String(inp.target||''),count:Number(inp.count)||3})}];
      const res=await sampleFn([{role:'user',content:rules()}].concat(turns.slice(-6),[{role:'user',content:q}]),opts);
      ans=res.text;turns.push({role:'user',content:q},{role:'assistant',content:ans});
    }catch(e){
      const c=e&&e.code;
      if(['not_granted','sampling_disabled','not_declared','capability_disabled','capability_removed','session_expired'].indexOf(c)>=0){sampleOff=true;
        askNote.textContent='Trang chưa được phép gọi Claude nên Thiên Khu trả lời theo mẫu có sẵn. Số liệu là của mô phỏng.';ans=localAnswer(q)}
      else if(c==='rate_limited')ans='Em đang bị giới hạn lượt hỏi, anh thử lại sau ít phút.';
      else if(c==='refused')ans='Câu này em không trả lời được, anh hỏi cách khác giúp em.';
      else ans=(e&&e.text)||localAnswer(q);
    }
  }else ans=localAnswer(q);
  out.textContent=ans;msgs.scrollTop=msgs.scrollHeight;say(A.brain,short(ans,46),7);log('brain','Thiên Khu trả lời anh Cường: '+short(ans,90));
  asking=false;askBtn.disabled=false;
}
$('ask').addEventListener('submit',e=>{e.preventDefault();const q=askIn.value.trim();if(!q){askErr.hidden=false;return}if(asking)return;askErr.hidden=true;askIn.value='';askBrain(q)});
askIn.addEventListener('input',()=>{askErr.hidden=true});
