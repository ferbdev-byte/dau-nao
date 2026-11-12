
/* ================= người dùng: đi bộ trong một đảo, cưỡi mây giữa các đảo ================= */
const me=Object.assign(mkFigure(M(0xd1497a)),{id:'me',x:2.5,z:5.3,h:0,yaw:PI,tyaw:PI,speed:3.8,region:'keep',fly:null,dots:mkDots(0xd1497a)});
{const g=me.g;scene.add(g);const r=new THREE.Mesh(new THREE.TorusGeometry(.5,.04,8,32),Bm(0xffffff));r.rotation.x=PI/2;r.position.y=.05;g.add(r);
 labelAt(g,'Bạn',0xd1497a,0,2.2,0);g.traverse(o=>{o.userData.id='me'});pickables.push(g)}
const marker=new THREE.Mesh(new THREE.TorusGeometry(.35,.05,8,28),Bm(0xd1497a));marker.rotation.x=PI/2;marker.position.y=.07;marker.visible=false;scene.add(marker);
const isletAt=(x,z,pad)=>{for(const r of ROOMS)if(r.g&&Math.hypot(x-r.cx,z-r.cz)<IR+(pad||0))return r;return null};
function isletFree(r,x,z){const l=toLocal(r,x,z);return Math.hypot(l[0],l[1])<4.55&&!(Math.abs(l[0])<1.75&&l[1]<-2.45)&&!(l[0]<-3&&l[1]>-2.3&&l[1]<1.1)&&!(Math.abs(l[0])<.85&&l[1]>3.4)}
const meBlocked=(x,z)=>me.region==='keep'?isB(x,z):!R[me.region]||!isletFree(R[me.region],x,z);
function goTo(x,z,rm){
  if(me.fly)return;
  if(rm){let l=toLocal(rm,x,z);const d=Math.hypot(l[0],l[1]);if(d>4.3)l=[l[0]/d*4.3,l[1]/d*4.3];let w=toWorld(rm,l[0],l[1]);if(!isletFree(rm,w[0],w[1]))w=toWorld(rm,1.7,1.3);x=w[0];z=w[1]}
  else if(isB(x,z)){const c=nearFree(cix(x),ciz(z));x=ccx(c[0]);z=ccz(c[1])}
  const y=rm?rm.y:0;marker.position.set(x,y+.07,z);marker.visible=true;
  if((rm?rm.id:'keep')===me.region){me.path=rm?[[x,z]]:findPath(me.x,me.z,x,z);me.pi=0;const e=me.path[me.path.length-1];marker.position.set(e[0],y+.07,e[1]);return}
  me.path=[];me.pi=0;me.fly={x0:me.x,y0:me.h,z0:me.z,x1:x,z1:z,rm:rm||null,t:0,d:clamp(Math.hypot(x-me.x,z-me.z)/22,1.6,6)};me.region='air';me.puff.visible=true;
  log('me','Anh Cường cưỡi mây '+(rm?'sang '+rm.e.name:'về Chính điện'));
}
function nearMe(a){
  if(me.region!=='keep'){const c=nearFree(cix(me.x),ciz(me.z));return[ccx(c[0]),ccz(c[1])]}
  let best=null,bd=1e9;for(let i=0;i<8;i++){const ang=i*PI/4,x=me.x+Math.sin(ang)*1.5,z=me.z+Math.cos(ang)*1.5;if(isB(x,z))continue;
  const d=Math.hypot(x-a.x,z-a.z);if(d<bd){bd=d;best=[x,z]}}return best||[me.x,me.z]}
const faceMe=a=>{a.tyaw=Math.atan2(me.x-a.x,me.z-a.z)};

/* ================= agent ================= */
const HOME={brain:[0,-7.9,0],sync:[-3.6,5.3,PI],backup:[8.9,-7.8,PI],report:[6.2,-7.7,0],screen:[-12.3,-1.8,-PI/2],vault:[-10.4,-6.4,0]};
const OPT={brain:{s:1.25,dome:1,speed:2.6},sync:{cap:1,speed:3.6},backup:{s:1.12,stripe:1,speed:2.5},report:{s:.95,clip:1,speed:2.9},screen:{arm:.72,hands:1,speed:2.7},vault:{s:1.15,visor:1,pads:1,speed:2.7}};
const A={},agents=[];
ENT.filter(e=>e.kind==='agent').forEach(e=>{
  const o=OPT[e.id],s=o.s||1,g=new THREE.Group(),body=new THREE.Group();g.add(body);scene.add(g);
  const col=new THREE.Color(e.col),cm=new THREE.MeshLambertMaterial({color:col}),hm=new THREE.MeshLambertMaterial({color:col.clone().lerp(new THREE.Color(0xffffff),.22)});
  cyl(g,.42*s,.42*s,.04,Bm(0x8fe6ff,{transparent:true,opacity:.7}),0,.05,0,24,false);
  cyl(body,.36*s,.24*s,.3*s,dark,0,.3*s,0);box(body,.72*s,.8*s,.5*s,cm,0,.88*s,0);box(body,.22*s,.1*s,.02,M(0xffffff,0xffffff,.8),0,1.02*s,.255*s,false);
  const head=new THREE.Group();head.position.y=1.56*s;body.add(head);
  box(head,.6*s,.46*s,.48*s,hm,0,0,0);box(head,.5*s,.28*s,.02,dark,0,0,.245*s,false);
  const eyeM=o.visor?M(0xffb454,0xffb454,1):M(0xffffff,0xffffff,1);
  if(o.visor)box(head,.4*s,.07*s,.02,eyeM,0,.02*s,.26*s,false);
  else{box(head,.1*s,.1*s,.02,eyeM,-.13*s,.02*s,.26*s,false);box(head,.1*s,.1*s,.02,eyeM,.13*s,.02*s,.26*s,false)}
  let bulbM;
  if(o.dome){sph(head,.27*s,new THREE.MeshLambertMaterial({color:0xffe2c8,transparent:true,opacity:.4,depthWrite:false}),0,.3*s,0,false);bulbM=M(0xff7a2e,0xff5a10,1);sph(head,.13*s,bulbM,0,.3*s,0,false)}
  else{bulbM=M(0x2fbf87,0x2fbf87,1);box(head,.04,.24*s,.04,dark,0,.35*s,0);sph(head,.085*s,bulbM,0,.5*s,0,false)}
  const al=(o.arm||.55)*s,arms=[-1,1].map(sd=>{const ag=new THREE.Group();ag.position.set(sd*.45*s,1.2*s,0);box(ag,.14*s,al,.14*s,cm,0,-al/2+.04,0);
    if(o.hands)box(ag,.22*s,.2*s,.22*s,dark,0,-al+.02,0);body.add(ag);return ag});
  if(o.cap){const cp=M(0x1c4fae);box(head,.64*s,.1*s,.52*s,cp,0,.27*s,0);box(head,.5*s,.04,.22*s,cp,0,.23*s,.34*s);box(body,.5*s,.5*s,.2*s,cp,0,.92*s,-.35*s)}
  if(o.stripe)box(body,.74*s,.12*s,.52*s,M(0xf2c14e),0,.68*s,0);
  if(o.clip)box(arms[0],.3,.38,.03,M(0xffffff),0,-al+.1,.12);
  if(o.pads){box(body,.26*s,.12*s,.56*s,dark,-.48*s,1.3*s,0);box(body,.26*s,.12*s,.56*s,dark,.48*s,1.3*s,0)}
  const label=labelAt(g,e.name,e.col,0,2.35*s,0,58);
  const bub=textSprite('...',{dark:true,lift:-1.2,h:.036});bub.position.set(0,2.35*s,0);bub.visible=false;g.add(bub);
  const h=HOME[e.id];
  const a={e,id:e.id,s,g,body,head,arms,eyeM,bulbM,bub,label,x:h[0],z:h[1],yaw:h[2],tyaw:h[2],home:[h[0],h[1]],speed:o.speed,
    job:null,si:0,st:null,jobs:[],anim:'idle',carry:[],sleep:false,nightQ:false,moving:false,ph:Math.random()*6,path:[],pi:0,bubT:0,tilt:0,wave:0,near:false,greetT:0,idle:null,dots:mkDots(e.col)};
  A[e.id]=a;agents.push(a);g.traverse(o2=>{o2.userData.id=e.id});pickables.push(g);
});
kho.traverse(o=>{o.userData.id='kho'});cloud.traverse(o=>{o.userData.id='cloud'});pickables.push(kho,cloud);

const assign=(a,job,front)=>front?a.jobs.unshift(job):a.jobs.push(job);
function say(a,t,d){a.bub.userData.set(t);a.bub.visible=true;a.bubT=d||3}
function setSleep(a,on,txt){a.sleep=on;a.eyeM.emissiveIntensity=on?.05:1;a.bulbM.emissiveIntensity=on?.1:1;
  if(on){a.bub.userData.set(txt||'z z z');a.bub.visible=true;a.bubT=1e9}else{a.bubT=0;a.bub.visible=false}}
const nightTime=()=>sim.min>=1140||sim.min<390;
const dockBusy=()=>DOCKS.some(q=>q.docs.length>0);
function sleepJob(a){a.nightQ=true;return[{act:'Về trạm sạc qua đêm'},{go:PADS[a.id]},{face:PI},{call:()=>setSleep(a,true)},{act:'Đang sạc qua đêm'},
  {until:()=>!nightTime()||(a.id==='sync'&&dockBusy())},{call:()=>{setSleep(a,false);a.nightQ=false}}]}
/* chen việc do người dùng giao: agent rảnh thì bỏ việc vặt làm ngay, đang bận thì xong việc dở mới tới */
function interrupt(a,job){
  const start=()=>{a.job=job;a.si=0;a.st=null};
  if(a.sleep){setSleep(a,false);const rest=a.job?a.job.slice(a.si):[];
    a.jobs.unshift([{act:'Về lại trạm sạc'},{go:PADS[a.id]},{face:PI},{call:()=>setSleep(a,true)},{act:'Đang sạc'}].concat(rest));start();return false}
  if(a.nightQ&&!a.carry.length){a.jobs.unshift(sleepJob(a));start();return false}
  if((!a.job||a.job._idle)&&!a.carry.length){if(a===A.brain)holo.visible=false;start();return false}
  a.jobs.unshift(job);return true;
}
function tickAgent(a,dt){
  a.moving=false;
  for(let guard=0;guard<40;guard++){
    if(!a.job||a.si>=a.job.length){a.job=a.jobs.shift();if(!a.job){a.job=a.idle();a.job._idle=true}a.si=0;a.st=null}
    const s=a.job[a.si];if(!s){a.job=null;continue}
    if(s.go){if(a.st==null){const t=typeof s.go==='function'?s.go():s.go;a.path=findPath(a.x,a.z,t[0],t[1]);a.pi=0;a.st=1}
      if(!moveAlong(a,dt))return;a.si++;a.st=null;dt=0;continue}
    if(s.wait!=null){if(a.st==null)a.st=s.wait;a.st-=dt;if(a.st>0)return;a.si++;a.st=null;dt=0;continue}
    if(s.until){if(!s.until())return;a.si++;continue}
    if(s.skipIf){if(s.skipIf())a.si=a.job.length;else a.si++;continue}
    if(s.act!=null){actText[a.id]=s.act;a.anim=s.anim||'idle'}
    if(s.face!=null)a.tyaw=s.face;
    if(s.say)say(a,typeof s.say==='function'?s.say():s.say,4);
    if(s.call)s.call();
    a.si++;
  }
}
const tweens=[],rtw=[];
const tween=(d,fn,done)=>tweens.push({t:0,d,fn,done});
function rtween(d,fn,done){rtw.push({t:0,d,fn,done})}
function runTweens(list,dt){for(let i=list.length-1;i>=0;i--){const w=list[i];w.t+=dt;const k=Math.min(1,w.t/w.d);w.fn(k);if(k>=1){list.splice(i,1);if(w.done)w.done()}}}
function attach(a,m){a.g.add(m);m.visible=true;m.position.set(0,(1.02+.075*a.carry.length)*a.s,.52*a.s);m.rotation.set(0,0,0);m.scale.setScalar(1);a.carry.push(m)}
function detach(a,m){const v=V(0,0,0);m.getWorldPosition(v);a.g.remove(m);scene.add(m);m.position.copy(v);const i=a.carry.indexOf(m);if(i>=0)a.carry.splice(i,1)}
function fly(m,to,dur,arc,done,shrink){const from=m.position.clone();
  tween(dur,k=>{m.position.lerpVectors(from,to,k);m.position.y+=Math.sin(k*PI)*arc;if(shrink)m.scale.setScalar(1-k*.8)},done)}

/* ================= hồ sơ: người làm trong phòng, bệ hạc, hạc giấy bay về sân hạc ================= */
const DOCT=[{k:'Hợp đồng',ext:'docx',folder:'Chung/Kinh-doanh',c:0x5aa9ff},{k:'Hóa đơn',ext:'pdf',folder:'Chung/Ke-toan',c:0xffc857},
  {k:'Bảng kê',ext:'xlsx',folder:'Chung/Ke-toan',c:0x58c98b},{k:'Biên bản',ext:'pdf',folder:'Chung/Hanh-chinh',c:0xf08fb0},{k:'Báo giá',ext:'docx',folder:'Chung/Kinh-doanh',c:0xb49cf2}];
DOCT.forEach(t=>{t.mat=M(t.c,t.c,.35);t.cm=new THREE.MeshLambertMaterial({color:t.c,emissive:t.c,emissiveIntensity:.5,side:THREE.DoubleSide})});
const goldCm=new THREE.MeshLambertMaterial({color:0xffc94a,emissive:0xffb020,emissiveIntensity:.9,side:THREE.DoubleSide});
const crateMat=M(0xc58b3a,0x6b4410,.3),capMat=M(0xffb454,0xffb454,1),toRead=[],cranes=[];
let netDown=0,nightK=0,T=0,asking=false;
const railOpen=()=>netDown<=0&&!(live&&LS.sync&&LS.sync.off);
const dockOf=r=>DOCKS[r.cx<0?0:1];
const waitAt=r=>r.docs.length+r.queue.length+r.jobs.length+(r.f?r.f.docs.length:0);
const pending=()=>ROOMS.reduce((n,r)=>n+waitAt(r),0)+cranes.reduce((n,c)=>n+(c.doc?1:0),0)+DOCKS.reduce((n,d)=>n+d.docs.length,0);
const docType=n=>{const x=(n.split('.').pop()||'').toLowerCase();return DOCT[/^docx?$/.test(x)?0:x==='pdf'?1:/^(xlsx?|csv)$/.test(x)?2:/^(png|jpe?g|gif|webp)$/.test(x)?3:4]};
const restack=r=>r.docs.forEach((d,i)=>d.m.position.set(0,.79+i*.07,4.05));
const restackDock=d=>d.docs.forEach((x,i)=>{x.m.visible=i<12;x.m.position.set(d.x,.45+i*.07,d.z);x.m.scale.setScalar(1)});
function trayPut(r,d){
  if(r.docs.length>=5){if(d.m){if(d.m.parent)d.m.parent.remove(d.m);d.m=null}r.queue.push(d);return}
  if(d.m){r.g.add(d.m);d.m.rotation.set(0,0,0);d.m.scale.setScalar(1)}
  else{const m=d.m=new THREE.Mesh(docGeo,d.t.mat);m.castShadow=true;r.g.add(m);m.scale.setScalar(.01);rtween(.3,k=>{if(m.scale.x<1)m.scale.setScalar(Math.max(.01,k))})}
  d.m.position.set(0,.79+r.docs.length*.07,4.05);if(!r.docs.length)r.sendT=Math.max(r.sendT,.5);r.docs.push(d);r.pulse=1;
}
function spawnDoc(r,quiet,real){
  const t=real?docType(real):pick(DOCT);let name=real;if(!real){sim.seq++;name=t.k+' '+String(sim.seq).padStart(3,'0')+'.'+t.ext}
  const d={name,t,from:r.id,m:null},f=r.f;r.today++;
  if(!quiet)log(r.id,r.short+' gửi lên “'+name+'”');
  if(f&&(f.state==='work'||f.state==='back'||f.state==='carry'))r.jobs.push(d);else trayPut(r,d);
  updStats();
}
/* hạc giấy: mỗi hồ sơ gấp thành một con hạc, bay vòng cung từ bệ hạc của phòng về sân hạc trong Chính điện */
const craneWing=(()=>{const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(new Float32Array([0,0,-.16,0,0,.22,.62,0,-.02]),3));g.computeVertexNormals();return g})(),craneBody=new THREE.OctahedronGeometry(1,0);
function mkCrane(mat){const g=new THREE.Group(),b=new THREE.Mesh(craneBody,mat);b.scale.set(.09,.07,.34);g.add(b);
  const nk=new THREE.Mesh(craneBody,mat);nk.scale.set(.04,.16,.05);nk.position.set(0,.14,.3);nk.rotation.x=.5;g.add(nk);
  const wl=new THREE.Mesh(craneWing,mat),wr=new THREE.Mesh(craneWing,mat);wr.scale.x=-1;g.add(wl);g.add(wr);g.scale.setScalar(1.6);return{g,wl,wr}}
function sendCrane(r,d,rev,done){
  const dk=dockOf(r),w=toWorld(r,0,4.05),a=V(w[0],r.g.position.y+1,w[1]),b=V(dk.x,.55+dk.docs.length*.07,dk.z),p0=rev?b:a,p2=rev?a:b,L=p0.distanceTo(p2);
  const c=mkCrane(d?d.t.cm:goldCm);Object.assign(c,{p0,p2,p1:p0.clone().lerp(p2,.5),t:0,d:clamp(L/19,1.6,5.5),doc:d,r,done,ph:Math.random()*6});c.p1.y=Math.max(p0.y,p2.y)+5+L*.1;
  if(d&&d.m&&d.m.parent)d.m.parent.remove(d.m);
  c.g.position.copy(p0);scene.add(c.g);cranes.push(c);
}
const bez=(c,k,v)=>{const u=1-k;return v.set(u*u*c.p0.x+2*u*k*c.p1.x+k*k*c.p2.x,u*u*c.p0.y+2*u*k*c.p1.y+k*k*c.p2.y,u*u*c.p0.z+2*u*k*c.p1.z+k*k*c.p2.z)};
function tickCranes(dt){
  for(let i=cranes.length-1;i>=0;i--){const c=cranes[i];c.t+=dt/c.d;const k=Math.min(1,c.t);
    bez(c,k,c.g.position);if(k<.97)c.g.lookAt(bez(c,Math.min(1,k+.03),tmpE));
    const fl=Math.sin(T*20+c.ph)*.75;c.wl.rotation.z=fl;c.wr.rotation.z=-fl;
    if(k>=1){cranes.splice(i,1);scene.remove(c.g);if(c.doc){const dk=dockOf(c.r);scene.add(c.doc.m);c.doc.m.rotation.set(0,0,0);dk.docs.push(c.doc);restackDock(dk)}if(c.done)c.done()}}
}
/* đèn trời: ban đêm các đảo đang sáng đèn và sân thành thả đèn lên trời */
const skyL=[],skyLG=new THREE.BoxGeometry(.34,.46,.34),skyLM=Bm(0xffb65c);
function tickSkyLanterns(dt){
  if(nightK>.6){tm.sl-=dt;if(tm.sl<=0){tm.sl=rnd(1,2.6);const on=ROOMS.filter(r=>r.online&&r.g);let x=rnd(-10,10),y=1.4,z=rnd(11.5,15.5);
    if(on.length&&Math.random()<.7){const r=pick(on),w=toWorld(r,rnd(-2,2),rnd(-1,2));x=w[0];z=w[1];y=r.y+1.2}
    if(skyL.length<28){const m=new THREE.Mesh(skyLG,skyLM);m.position.set(x,y,z);m.scale.setScalar(.01);scene.add(m);skyL.push({m,t:0,dx:rnd(-.3,.3),dz:rnd(-.3,.3),ph:rnd(0,6)})}}}
  for(let i=skyL.length-1;i>=0;i--){const l=skyL[i];l.t+=dt;l.m.position.y+=dt*1.15;l.m.position.x+=(l.dx+Math.sin(l.t*.7+l.ph)*.18)*dt;l.m.position.z+=l.dz*dt;
    l.m.scale.setScalar(Math.max(.01,l.t>17?1-(l.t-17)/3:Math.min(1,l.t*2)));if(l.t>20){scene.remove(l.m);skyL.splice(i,1)}}
}
function tickRoom(r,dt){
  r.sendT-=dt;r.spT-=dt;
  if(r.docs.length&&r.sendT<=0&&railOpen()){const d=r.docs.shift();restack(r);sendCrane(r,d,false);r.sendT=.6}
  if(r.queue.length&&r.docs.length<5&&r.spT<=0){trayPut(r,r.queue.shift());r.spT=.3}
  const f=r.f;if(!f||f.state==='off')return;
  if(f.state==='in'){f.t+=dt/1.5;if(f.t>=1){f.t=1;f.state='work';f.puff.visible=false}return}
  if(f.state==='out'){f.t-=dt/1.5;if(f.t<=0){f.g.visible=false;f.state='off'}return}
  if(f.pi<f.path.length&&!moveAlong(f,dt))return;
  f.moving=false;
  if(f.state==='back'){f.state='work';f.tyaw=PI}
  else if(f.state==='work'){if(r.jobs.length){const n=Math.min(3,r.jobs.length);
      for(let i=0;i<n;i++){const d=r.jobs.shift();d.m=new THREE.Mesh(docGeo,d.t.mat);f.g.add(d.m);d.m.position.set(0,1.1+i*.07,.32);f.docs.push(d)}
      f.path=[[0,3]];f.pi=0;f.state='carry'}else if(f.wave<=0)f.tyaw=PI}
  else if(f.state==='carry'){f.tyaw=0;f.docs.splice(0).forEach(d=>trayPut(r,d));f.path=[[0,-2.2]];f.pi=0;f.state='back'}
}
function setOnline(r,on,quiet,snap){
  if(r.online===on)return;r.online=on;r.lan.material=on?lanOn:lanOff;r.scr.emissiveIntensity=on?.9:0;
  const f=r.f;
  if(f){f.docs.splice(0).forEach(d=>trayPut(r,d));f.path=[];f.pi=0;f.moving=false;
    if(on){f.g.visible=true;f.x=0;f.z=-2.2;f.yaw=f.tyaw=PI;f.t=snap?1:0;f.state=snap?'work':'in';f.puff.visible=!snap}
    else{r.jobs.splice(0).forEach(d=>trayPut(r,d));if(snap||f.state==='off'){f.g.visible=false;f.state='off'}else{f.state='out';f.puff.visible=true}}}
  if(!quiet)log(r.id,r.owner?r.short+(on?' trực tuyến':' ngoại tuyến'):r.staff+(on?' cưỡi mây tới phòng, bắt đầu làm việc':' tắt máy, cưỡi mây ra về'));
  if(selected===r.id)renderCard();
}

/* ================= công việc của agent ================= */
function fileDocs(list){
  coreBoost=1;if(live)return;
  const from={};list.forEach(d=>{sim.filedToday++;sim.filedTotal++;sim.hourly[Math.floor(sim.min/60)%24]++;toRead.push(d);from[R[d.from].short]=1});
  log('sync','Giao Liên cất '+list.length+' hồ sơ của '+Object.keys(from).join(', ')+' vào kho');updStats();
}
A.sync.idle=function(){
  if(live&&LS.sync.off)return[{go:this.home},{face:PI},{act:LS.sync.text},{wait:3}];
  const a=this,d=DOCKS.filter(q=>q.docs.length).sort((x,y)=>y.docs.length-x.docs.length)[0];
  if(!d)return[{go:a.home},{face:PI},{act:live?LS.sync.text:'Chờ hạc giấy mang hồ sơ về'},{wait:1}];
  let taken=[];
  return[{act:'Ra sân hạc nhận hồ sơ'},{go:d.access},{face:0},{call:()=>{taken=d.docs.splice(0,d.docs.length>8?8:4);taken.forEach(x=>attach(a,x.m));restackDock(d);updStats()}},{wait:.35},
    {act:'Mang hồ sơ về kho'},{go:KHO.S},{face:PI},
    {call:()=>{if(!taken.length)return;taken.forEach((x,i)=>{detach(a,x.m);fly(x.m,V(0,1.5+i*.25,0),.55,.6,()=>scene.remove(x.m),true)});fileDocs(taken)}},{wait:.5}];
};
A.brain.idle=function(){
  const a=this;
  if(live){if(LS.brain.busy||LS.brain.active)return[{go:a.home},{face:0},{act:LS.brain.text,anim:'type'},{wait:2}];
    if(Math.random()<.08)return[{act:LS.brain.text},{go:KHO.N},{face:0},{wait:2}];
    return[{go:a.home},{face:0},{act:LS.brain.text},{wait:3}]}
  if(toRead.length>6){const lot=toRead.splice(0,5);return[{go:a.home},{face:0},{act:'Đọc một lô '+lot.length+' hồ sơ',anim:'type'},{call:()=>{holo.visible=true;holo.material.color.set(lot[0].t.c)}},{wait:1.6},
    {call:()=>{holo.visible=false;sim.classified+=lot.length;log('brain','Thiên Khu đọc xong lô '+lot.length+' hồ sơ, xếp vào các thư mục chung')}}]}
  if(toRead.length){const d=toRead.shift();return[{go:a.home},{face:0},{act:'Đọc “'+d.name+'”',anim:'type'},{call:()=>{holo.visible=true;holo.material.color.set(d.t.c)}},{wait:1.3},
    {call:()=>{holo.visible=false;sim.classified++;log('brain','Thiên Khu đọc “'+d.name+'”, xếp vào '+d.t.folder)}}]}
  const r=Math.random();
  if(r<.12)return[{act:'Ra kiểm tra kho'},{go:KHO.N},{face:0},{wait:1.8}];
  if(r<.2)return[{act:'Xem bảng điều phối'},{go:[2.9,-8.6]},{face:PI},{wait:2}];
  return[{go:a.home},{face:0},{act:nightK>.5?'Sắp xếp kho ban đêm':'Rà soát và sắp xếp kho',anim:'type'},{wait:rnd(1.5,3)}];
};
A.backup.idle=function(){if(live)return[{go:this.home},{face:PI},{act:LS.backup.text},{wait:3}];return[{go:this.home},{face:PI},{act:'Theo dõi dung lượng kho',anim:'type'},{wait:rnd(2,4)}]};
A.report.idle=function(){
  if(live)return[{go:this.home},{face:0},{act:LS.report.text},{wait:3}];
  if(Math.random()<.1)return[{act:'Báo việc cho Thiên Khu'},{go:[1.2,-5.2]},{face:PI},{wait:1.6}];
  return[{go:this.home},{face:0},{act:'Ghi sổ công việc',anim:'type'},{wait:rnd(2.5,4.5)}];
};
const TAYLOG=['Tay Máy nhập bảng kê vào bảng tính','Tay Máy gửi tin nhắc lịch qua app nhắn tin','Tay Máy lưu ghi chú cuộc họp','Tay Máy đối chiếu số liệu trên bảng tính'];
A.screen.idle=function(){if(live)return[{go:this.home},{face:-PI/2},{act:LS.screen.text},{wait:3}];const i=Math.floor(Math.random()*3);
  return[{go:[-12.3,CZ[i]]},{face:-PI/2},{act:'Thao tác trên màn hình '+APPS[i],anim:'type'},{call:()=>appScr[i].color.setHex(0xffffff)},{wait:rnd(2.5,5)},
    {call:()=>{appScr[i].color.setHex(0x8c8c8c);if(Math.random()<.3)log('screen',pick(TAYLOG))}}]};
let patI=0;
A.vault.idle=function(){
  if(live)return[{go:this.home},{face:0},{act:LS.vault.text},{wait:3}];
  if(nightK>.5){const P=[[0,7.6],[0,12.7],[0,ZS+7.4],[0,12.7],[12.4,5.4],[12.4,-4.6],[-6,-4.6],[-11.8,1.6]],w=P[patI++%P.length];
    return[{act:patI%P.length===3?'Ra bến mây canh trời đêm':'Đi tuần đêm quanh thành'},{go:w},{wait:patI%P.length===3?2.5:.8}]}
  return[{go:this.home},{face:0},{act:'Canh két cookie'},{wait:3}];
};
/* ba agent này về trạm sạc khi hết việc ban đêm; Giao Liên vẫn dậy nếu có hạc đáp xuống sân hạc */
['sync','report','screen'].forEach(id=>{const a=A[id],base=a.idle;
  a.idle=function(){if(!live&&nightTime()&&!(id==='sync'&&dockBusy()))return sleepJob(a);return base.call(a)}});
function backupRun(label){
  const a=A.backup;let c;
  assign(a,[{act:'Lấy lô hồ sơ ở kho'},{go:KHO.E},{face:-PI/2},{wait:.9},{call:()=>{c=new THREE.Mesh(new THREE.BoxGeometry(.55,.42,.55),crateMat);c.castShadow=true;scene.add(c);attach(a,c)}},
    {act:'Đặt lô sao lưu lên bệ rồng'},{go:UP.access},{face:PI},
    {call:()=>{detach(a,c);const n=sim.filedTotal;fly(c,V(UP.x,.45,UP.z),.45,.5,()=>{beamOn=7;dragonFetch(c,()=>{cloudPulse=1;if(live)return;
      sim.backed=Math.max(sim.backed,n);sim.lastBackup=hhmm();log('backup',label?label():'Rồng Mây chở lô sao lưu lên cloud: '+sim.backed+'/'+sim.filedTotal+' hồ sơ đã an toàn');updStats()})})}},{act:'Gọi Rồng Mây tới chở lô sao lưu'},{wait:2.2}],true);
}
const capsule=()=>new THREE.Mesh(new THREE.CylinderGeometry(.09,.09,.3,12),capMat);
function cookieReq(){
  const ps=ROOMS.filter(r=>r.online&&!r.owner);if(!ps.length||netDown>0)return;const r=pick(ps),a=A.vault,d=dockOf(r);let c;r.pulse=1;log(r.id,r.staff+' xin cookie đăng nhập');
  assign(a,[{act:'Mở két lấy cookie'},{go:VA},{face:PI},{call:()=>{doorOpen=1}},{wait:1.1},{call:()=>{c=capsule();scene.add(c);attach(a,c);doorOpen=0}},
    {act:'Thả hạc vàng mang cookie tới '+r.e.name},{go:d.access},{face:0},
    {call:()=>{detach(a,c);scene.remove(c);sendCrane(r,null,true,()=>{r.pulse=1;log('vault','Két Sắt thả hạc vàng mang cookie tới '+r.e.name+'. Thiên Khu không chạm vào cookie')})}},{wait:.6}]);
}
function cookieToMe(){
  const a=A.vault;let c;
  return interrupt(a,[{act:'Mở két lấy cookie cho anh Cường'},{go:VA},{face:PI},{call:()=>{doorOpen=1}},{wait:1.1},{call:()=>{c=capsule();scene.add(c);attach(a,c);doorOpen=0}},
    {act:'Mang cookie đến tận tay anh Cường'},{go:()=>nearMe(a)},
    {call:()=>{faceMe(a);detach(a,c);fly(c,V(me.x,1.2,me.z),.5,.4,()=>scene.remove(c),true);log('vault','Két Sắt giao cookie tận tay anh Cường. Thiên Khu không chạm vào cookie')}},
    {say:'Cookie của anh đây ạ'},{wait:2.5}]);
}
function reportJob(manual){
  const a=A.report,y=sim.yest;
  const deliver=[{act:'Mang báo cáo đến cho anh Cường'},{go:()=>nearMe(a)},{call:()=>{faceMe(a);a.wave=1.2}},
    {say:()=>manual?'Hôm nay '+sim.filedToday+' hồ sơ, sao lưu '+sim.backed+'/'+sim.filedTotal:'Báo cáo sáng đây ạ'},
    {call:()=>log('report',manual?'Thư Ký báo nhanh cho anh Cường: hôm nay '+sim.filedToday+' hồ sơ, đã sao lưu '+sim.backed+'/'+sim.filedTotal
      :'Thư Ký đưa báo cáo sáng tận tay anh Cường: hôm qua '+y.n+' hồ sơ'+(y.top?' ('+y.top+')':''))},{wait:3}];
  const read=[{act:'Đọc hồ sơ mới trong kho'},{go:KHO.W},{face:PI/2},{wait:1.4}];
  if(manual)return interrupt(a,read.concat(deliver));
  assign(a,read.concat([{act:'Dán báo cáo sáng lên bảng tin'},{go:BOARD},{face:PI},{wait:1.2},{call:()=>drawBoard(sim.date.getDate()+'/'+(sim.date.getMonth()+1),y)}],deliver),true);
}
function eveningReminder(){
  assign(A.report,[{act:'Ra cổng Chính điện đánh chuông nhắc việc'},{go:[1.3,8.3]},{face:0},{call:()=>{bellT=2.6}},{say:'Nộp hồ sơ trước 17h30 nhé'},
    {call:()=>{let n=0;ROOMS.forEach(r=>{if(r.online&&!r.owner){spawnDoc(r,true);spawnDoc(r,true);n++}});log('report','Thư Ký đánh chuông nhắc việc: '+n+' phòng nộp nốt hồ sơ trước 17h30')}},{wait:2}],true);
}
function startStandup(){
  sim.standup={t:0,n:0,started:false,t0:0};log('brain','Thiên Khu gọi họp giao ban');
  ['brain','sync','backup','report','screen'].forEach((id,i)=>{const s=SEATS[i],a=A[id];if(a.sleep||a.nightQ)return;
    assign(a,[{skipIf:()=>!sim.standup},{act:'Vào họp giao ban'},{go:s},{face:Math.atan2(8.5-s[0],1.5-s[1])},{call:()=>{if(sim.standup)sim.standup.n++}},{act:'Họp giao ban'},{until:()=>!sim.standup}],true)});
}
function lunch(id){const a=A[id];if(id==='sync')log('sys','Giờ nghỉ trưa: các agent thay nhau về trạm sạc');
  assign(a,[{act:'Nghỉ trưa, sạc pin'},{go:PADS[id]},{face:PI},{call:()=>setSleep(a,true)},{wait:9},{call:()=>setSleep(a,false)}],true)}
function nightMode(quiet){
  if(!quiet)log('sys','Hết giờ làm. Thành chuyển sang chế độ đêm');
  ['sync','report','screen'].forEach(id=>{const a=A[id];if(!a.nightQ)assign(a,sleepJob(a),true)});
}
function inventory(){
  assign(A.backup,[{act:'Kiểm kê kho'},{go:KHO.E},{wait:1},{go:KHO.S},{wait:1},{go:KHO.W},{wait:1},{go:KHO.N},{wait:1},
    {call:()=>log('backup','Thủ Kho kiểm kê kho: đủ '+sim.filedTotal+' hồ sơ, khớp với cloud')}],true);
}
function netOutage(){if(netDown>0)return'Đang mất mạng rồi';netDown=15;log('sys','Mất mạng: dây neo tắt sáng, hạc giấy không cất cánh được. Các phòng vẫn làm việc, hồ sơ dồn lại trên bệ hạc');return'Đã giả lập mất mạng 15 giây'}
function addRoom(def,quiet){
  const r=mkRoomEnt(def);ownerOf[r.staff]=r;buildRoom(r);placeGhost();camLimits();
  r.tether.visible=false;r.g.position.y=r.y-24;rtween(2,k=>{const e=1-Math.pow(1-k,3);r.g.position.y=r.y-24*(1-e)},()=>{r.tether.visible=true;r.pulse=1});
  if(!quiet)log(r.id,'Một hòn đảo trồi lên từ biển mây: '+r.e.name+'. Thành hiện có '+ROOMS.length+' phòng');
  if(!live&&sim.min>=r.on&&sim.min<r.off)setOnline(r,true,quiet);
  return r;
}
function callOver(id){
  const a=A[id];if(!a)return'Không có agent tên đó';
  if(live&&LS[id]&&LS[id].off){say(a,'Chưa chạy ngoài đời thật',3);return a.e.name+' chưa chạy ngoài đời thật nên chưa gọi được'}
  const busy=interrupt(a,[{act:'Đến chỗ anh Cường'},{go:()=>nearMe(a)},{call:()=>{faceMe(a);a.wave=1.3}},{say:'Dạ, anh cần gì ạ?'},{wait:3.5}]);
  if(busy)say(a,'Xong việc này em tới ngay',3);
  return a.e.name+(busy?' sẽ tới sau khi xong việc đang làm':' đang tới chỗ anh');
}
const NAME2ID={'thien khu':'brain','dau nao':'brain','giao lien':'sync','thu kho':'backup','thu ky':'report','tay may':'screen','ket sat':'vault',brain:'brain',sync:'sync',backup:'backup',report:'report',screen:'screen',vault:'vault'};
function doAction(act,arg){
  arg=arg||{};
  switch(act){
    case'standup':if(sim.standup)return'Chính điện đang họp giao ban rồi';startStandup();return'Đã gọi họp giao ban ở bàn tròn';
    case'backup':if(netDown>0)return'Đang mất mạng nên chưa sao lưu lên cloud được';backupRun();return'Thủ Kho đang mang lô sao lưu lên cloud';
    case'report':reportJob(true);return'Thư Ký đang mang báo cáo tới chỗ anh';
    case'inventory':inventory();return'Thủ Kho bắt đầu kiểm kê kho';
    case'cookie':cookieToMe();return'Két Sắt đang mở két và mang cookie tới tận tay anh';
    case'send_docs':{const n=clamp(Math.round(+arg.count||3),1,8),on=ROOMS.filter(r=>r.online&&!r.owner),src=on.length?on:ROOMS;for(let i=0;i<n;i++)spawnDoc(pick(src),true);
      log('sys','Các phòng gửi lên '+n+' hồ sơ thử theo lệnh');return'Các phòng đang gửi lên '+n+' hồ sơ thử'}
    case'build_room':{const r=addRoom(nextStaff());select(r.id,true);return'Đã gọi một hòn đảo mới trồi lên cho '+r.e.name+', thành hiện có '+ROOMS.length+' phòng'}
    case'come':return callOver(NAME2ID[norm(arg.target||'')]||'');
    case'net_down':return netOutage();
    default:return'Không có lệnh đó';
  }
}
const come=id=>['Gọi lại đây',()=>callOver(id)];
/* việc thật trên máy host: mở thư mục, lập báo cáo, quét đồng bộ, giao việc cho model */
async function hostAct(body,who){
  try{const r=await fetch('/api/act',{method:'POST',headers:{'Content-Type':'application/json','X-DauNao':'1'},body:JSON.stringify(body)});const j=await r.json();
    const t=j.msg||j.error||'Máy host không trả lời.';log(j.error?'sys':who,t);if(A[who])say(A[who],short(t,44),5);return j}
  catch(e){const t='Không gọi được máy chủ của thành.';log('sys',t);return{error:t}}
}
function refreshModel(m){
  const e=m.e,n=m.sessions.length,busy=m.sessions.filter(sessBusy).length;m.busy=busy;
  const st=m.auth==='authorized'?'ready':m.auth==='unknown'?'off':'wait';e.st=st;
  actText[m.id]=st==='off'?'Chưa cài trên máy host':st==='wait'?'Đã cài, chưa xác nhận đăng nhập':busy?'Đang chạy '+busy+' phiên':n?n+' phiên đang chờ lệnh':'Sẵn sàng, chưa có phiên nào';
  e.next=st==='off'?'Agent Orchestrator chưa thấy '+e.name+' trên máy host. Cài và đăng nhập xong thì bia tự sáng.'
    :st==='wait'?(m.hid==='gemini'?'Gemini CLI đã cài nhưng ngày 12/11/2026 Google từ chối đăng nhập bằng tài khoản cá nhân và hướng sang Antigravity, tức bia Agy.':'Đã cài nhưng Agent Orchestrator chưa xác nhận được đăng nhập.')
    :(live?'Đã cài và đã đăng nhập trên máy host. ':'Ngoài đời thật đã cài và đăng nhập trên máy host. ')+(n?n+' phiên đang mở, '+busy+' phiên đang chạy.':'Chưa có phiên nào đang mở.');
  const pl=rosterPill[m.id];if(pl){pl.className='pill '+st;pl.textContent=ST[st]}
  if(m.cv)drawStele(m);if(selected===m.id)renderCard();
}
let demoSeq=1;
async function giveTask(m,text){
  m.pulse=1;interrupt(A.brain,[{act:'Giao việc cho '+m.e.name},{go:KHO.W},{face:-PI/2},{say:'Giao cho '+m.e.name},{wait:3}]);
  log('me','Anh Cường giao cho '+m.e.name+': “'+short(text,80)+'”');
  if(live){m.note='Đang mở phiên trên máy host…';if(selected===m.id)renderCard();
    const j=await hostAct({do:'task',model:m.hid,text},m.id);m.note=j.msg||j.error||'';if(selected===m.id)renderCard();return}
  const x={id:'thu-'+(demoSeq++),name:short(text,44),role:'worker',activity:'working'};m.sessions.unshift(x);m.note='Phiên thử đang chạy trong mô phỏng.';
  setTimeout(()=>{x.activity='idle';x.pr=demoSeq+6;m.pulse=1;m.note='Phiên thử đã xong và mở PR #'+x.pr+' trong mô phỏng.';log(m.id,m.e.name+' làm xong “'+x.name+'”, mở PR #'+x.pr+' chờ anh duyệt')},22000);
}
Object.assign(ACT,{
  brain:[['Gọi họp giao ban',()=>doAction('standup')],come('brain')],
  sync:[['Gửi 3 hồ sơ thử',()=>doAction('send_docs',{count:3})],come('sync')],
  backup:[['Sao lưu ngay',()=>doAction('backup')],['Kiểm kê kho',()=>doAction('inventory')],come('backup')],
  report:[['Báo cáo ngay',()=>doAction('report')],come('report')],
  screen:[come('screen')],
  vault:[['Xin cookie',()=>doAction('cookie')],come('vault')],
  kho:[['Kiểm kê kho',()=>doAction('inventory')]],cloud:[['Sao lưu ngay',()=>doAction('backup')]]
});
function liveReport(){
  if(asking)return;
  interrupt(A.report,[{act:'Nhờ Thiên Khu tổng hợp báo cáo'},{go:[1.2,-5.2]},{face:PI},{until:()=>!asking},{go:()=>nearMe(A.report)},{call:()=>faceMe(A.report)},{say:'Báo cáo nằm trong khung chat ạ'},{wait:3}]);
  askBrain('Tóm tắt các file mới hoặc được sửa trong 24 giờ qua trong kho, theo từng người, tối đa 5 dòng. Nếu không có file nào thì nói rõ.');
}
if(live){for(const k in ACT)delete ACT[k];
  Object.assign(ACT,{brain:[come('brain')],sync:[['Quét lại đồng bộ ngay',()=>hostAct({do:'rescan'},'sync')],come('sync')],backup:[come('backup')],
    report:[['Lập báo cáo ngay',()=>hostAct({do:'report'},'report')],['Mở thư mục báo cáo',()=>hostAct({do:'open',target:'bao-cao'},'report')],['Nhờ Thiên Khu tóm tắt',liveReport],come('report')],screen:[come('screen')],vault:[come('vault')],
    kho:[['Mở kho trên máy host',()=>hostAct({do:'open',target:'kho'},'kho')],['Kiểm kê kho',()=>{const k=LIVE.kho;log('kho','Kiểm kê: kho có '+k.files+' file giấy tờ, nặng '+fmtB(k.bytes)+', ổ còn trống '+fmtB(k.free))}]]})}
roomActs=r=>{
  const a=[['Cưỡi mây tới phòng này',()=>{const p=toWorld(r,1.7,1.3);goTo(p[0],p[1],r);if(mode!=='me')focusId=r.id}]];
  if(live)a.push(['Mở thư mục này trên máy host',()=>hostAct({do:'open',target:'staff:'+r.staff},r.id)],['Hỏi Thiên Khu về phòng này',()=>askBrain('Liệt kê các file mới nhất trong thư mục Nhan-vien\\'+r.staff+', tối đa 5 dòng, kèm thời gian sửa.')]);
  else{a.unshift(['Gửi một hồ sơ từ đây',()=>spawnDoc(r)]);if(!r.owner)a.push([r.online?'Cho nghỉ':'Gọi vào làm',()=>setOnline(r,!r.online)])}
  return a;
};
