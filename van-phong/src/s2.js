
/* ================= cảnh 3D: khuôn viên công ty ================= */
const view=$('view'),canvas=$('c'),hint=$('hint');
let renderer,RT=0,T=0;
try{renderer=new THREE.WebGLRenderer({canvas,antialias:true})}catch(e){$('nogl').hidden=false;canvas.hidden=true;return}
renderer.setPixelRatio(Math.min(window.devicePixelRatio||1,2));
const scene=new THREE.Scene();scene.background=new THREE.Color(0x0b1322);scene.fog=new THREE.Fog(0x0b1322,120,260);
const cam=new THREE.PerspectiveCamera(46,1,.1,600);
const ctl=new THREE.OrbitControls(cam,canvas);ctl.enableDamping=true;ctl.dampingFactor=.08;ctl.minDistance=10;ctl.maxDistance=150;ctl.maxPolarAngle=PI*.47;
const V=(x,y,z)=>new THREE.Vector3(x,y,z);
const FONT='"Barlow Condensed","Arial Narrow",sans-serif',FONT2='"Be Vietnam Pro","Segoe UI",sans-serif';
const SG=new THREE.SphereGeometry(1,16,12),UB=new THREE.BoxGeometry(1,1,1),pickables=[],STAR={};
const ADD={transparent:true,blending:THREE.AdditiveBlending,depthWrite:false};
const L=(c,o)=>new THREE.MeshLambertMaterial(Object.assign({color:c},o||{}));
function box(p,w,h,d,mat,x,y,z){const m=new THREE.Mesh(UB,mat);m.scale.set(w,h,d);m.position.set(x,y,z);p.add(m);return m}
function cvTex(w,h,draw){const c=document.createElement('canvas');c.width=w;c.height=h;draw(c.getContext('2d'));return new THREE.CanvasTexture(c)}
const GLOW=cvTex(128,128,g=>{const r=g.createRadialGradient(64,64,0,64,64,64);r.addColorStop(0,'rgba(255,255,255,1)');r.addColorStop(.12,'rgba(255,255,255,.9)');r.addColorStop(.35,'rgba(255,255,255,.25)');r.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=r;g.fillRect(0,0,128,128)});
const SOFT=cvTex(64,64,g=>{const r=g.createRadialGradient(32,32,0,32,32,32);r.addColorStop(0,'rgba(255,255,255,.9)');r.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=r;g.fillRect(0,0,64,64)});
/* cửa sổ sáng đèn của toà nhà và dải đèn của tủ máy chủ */
function winTex(cols,rows,lit){return cvTex(64,128,g=>{g.fillStyle='#000';g.fillRect(0,0,64,128);const cw=64/cols,rh=128/rows;
  for(let r=0;r<rows;r++)for(let c=0;c<cols;c++){if(Math.random()>lit)continue;g.fillStyle='rgba(255,255,255,'+rnd(.45,1).toFixed(2)+')';g.fillRect(c*cw+cw*.18,r*rh+rh*.22,cw*.64,rh*.56)}})}
const WIN=[winTex(4,10,.72),winTex(4,10,.6),winTex(5,8,.8)];WIN.forEach(t=>{t.wrapT=THREE.RepeatWrapping});
const RACKT=cvTex(64,128,g=>{g.fillStyle='#000';g.fillRect(0,0,64,128);for(let r=0;r<16;r++){g.fillStyle='rgba(255,255,255,'+(r%3?'.35':'.95')+')';g.fillRect(8,r*8+2,Math.random()<.5?30:46,3)}});RACKT.wrapT=THREE.RepeatWrapping;
scene.add(new THREE.AmbientLight(0x9fb4e0,.62));
{const d=new THREE.DirectionalLight(0xffe2c0,.75);d.position.set(-30,60,40);scene.add(d)}

/* nền khuôn viên: sân lát, lưới và vài ngôi sao xa */
{const gt=cvTex(256,256,g=>{g.fillStyle='#101a2c';g.fillRect(0,0,256,256);g.strokeStyle='rgba(120,160,230,.22)';g.lineWidth=2;g.strokeRect(0,0,256,256);g.strokeStyle='rgba(120,160,230,.08)';g.beginPath();g.moveTo(128,0);g.lineTo(128,256);g.moveTo(0,128);g.lineTo(256,128);g.stroke()});
 gt.wrapS=gt.wrapT=THREE.RepeatWrapping;gt.repeat.set(40,40);
 const p=new THREE.Mesh(new THREE.PlaneGeometry(400,400),new THREE.MeshLambertMaterial({map:gt}));p.rotation.x=-PI/2;scene.add(p);
 box(scene,60,.16,34,L(0x18243a),0,.08,-6);
 const N=500,pos=new Float32Array(N*3);for(let i=0;i<N;i++){const a=Math.random()*PI*2,r=rnd(250,400);pos.set([Math.cos(a)*r,rnd(30,260),Math.sin(a)*r],i*3)}
 const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(pos,3));
 scene.add(new THREE.Points(g,new THREE.PointsMaterial({size:1.8,sizeAttenuation:false,color:0xb9c8ee,map:SOFT,transparent:true,depthWrite:false,fog:false})))}

/* nhãn chữ luôn hướng về camera */
const sprites=[];let labelK=1;
function textSprite(text,o){
  o=o||{};const cv=document.createElement('canvas'),tex=new THREE.CanvasTexture(cv);tex.minFilter=THREE.LinearFilter;tex.generateMipmaps=false;
  const sp=new THREE.Sprite(new THREE.SpriteMaterial({map:tex,depthTest:false,transparent:true,sizeAttenuation:false,fog:false}));
  sp.renderOrder=10;sp.center.set(.5,o.lift==null?0:o.lift);sp.userData.h=o.h||.03;
  sp.userData.set=t=>{sp.userData.text=t;let g=cv.getContext('2d');g.font='600 30px '+FONT2;
    const w=Math.min(760,Math.ceil(g.measureText(t).width)+(o.dot!=null?62:36));cv.width=w;cv.height=64;g=cv.getContext('2d');
    g.fillStyle=o.bub?'rgba(247,246,241,.96)':'rgba(10,16,30,.84)';g.fillRect(2,2,w-4,60);g.strokeStyle=o.bub?'#1b221e':'rgba(190,205,235,.55)';g.lineWidth=2;g.strokeRect(2,2,w-4,60);
    let x=18;if(o.dot!=null){g.fillStyle=hex(o.dot);g.fillRect(18,22,20,20);x=50}
    g.fillStyle=o.bub?'#1b221e':'#f2f5fb';g.font='600 30px '+FONT2;g.textBaseline='middle';g.fillText(t,x,34,w-x-12);
    tex.needsUpdate=true;sp.userData.w=w;sp.scale.set(sp.userData.h*labelK*w/64,sp.userData.h*labelK,1)};
  sp.userData.set(text);sprites.push(sp);return sp;
}
function rescaleSprites(){sprites.forEach(s=>s.scale.set(s.userData.h*labelK*s.userData.w/64,s.userData.h*labelK,1))}

/* một điểm trong công ty: khối nhà (hoặc bàn, tủ máy), đèn hiệu trạng thái trên nóc, nhãn tên và bong bóng lời nói */
function mkStar(id,col,x,z,name,o){
  const g=new THREE.Group();g.position.set(x,0,z);scene.add(g);const h=o.h,top=o.top==null?h:o.top;
  const s={id,g,size:o.beacon||1,foot:Math.max(o.w,o.d)*.78+1,k:1,kt:1,flare:0,ph:Math.random()*6.28,born:1,bubT:0,at:V(x,o.at==null?h*.55:o.at,z)};
  if(o.build)o.build(g,s);
  else{s.win=L(0x1b2740,{emissive:col,emissiveMap:o.tex||WIN[0],emissiveIntensity:1});box(g,o.w,h,o.d,s.win,0,h/2,0);box(g,o.w+.3,.22,o.d+.3,L(col),0,h+.11,0);box(g,o.w+.5,.3,o.d+.5,L(0x24324e),0,.15,0)}
  s.core=new THREE.Mesh(SG,new THREE.MeshBasicMaterial({color:0xffffff}));s.core.position.y=top+.7;g.add(s.core);
  s.halo=new THREE.Sprite(new THREE.SpriteMaterial(Object.assign({map:GLOW,color:col},ADD)));s.halo.position.y=top+.7;g.add(s.halo);
  const hit=new THREE.Mesh(UB,new THREE.MeshBasicMaterial({visible:false}));hit.scale.set(o.w+.8,top+1.4,o.d+.8);hit.position.y=(top+1.4)/2;hit.userData.id=id;g.add(hit);pickables.push(hit);
  s.label=textSprite(name,{dot:col});s.label.position.y=top+1.5;g.add(s.label);
  s.bub=textSprite('',{bub:true,h:.028});s.bub.position.y=top+3.3;s.bub.visible=false;g.add(s.bub);
  STAR[id]=s;return s;
}
const flare=(id,v)=>{const s=STAR[id];if(s)s.flare=Math.max(s.flare,v==null?1:v)};
function say(id,t,d){const s=STAR[id];if(!s)return;s.bub.userData.set(t);s.bub.visible=true;s.bubT=d||3}

/* sơ đồ khuôn viên: toà điều hành ở giữa phía bắc, trung tâm dữ liệu ở giữa, các phòng ban hai bên */
const PLAN={brain:[0,-12,{w:5.2,d:5.2,h:13,beacon:1.5,tex:WIN[0]}],sync:[-11,-3,{w:4.4,d:4.4,h:6.5,tex:WIN[1]}],backup:[11,-3,{w:4.4,d:4.4,h:6.5,tex:WIN[1]}],
  report:[-13,-15,{w:4.6,d:4,h:8,tex:WIN[2]}],vault:[-22,-7,{w:4.2,d:4.2,h:3.6,tex:RACKT}]};
/* phòng ban mô-đun: hai phòng đầu giữ lô quen, phòng mới nhận lô trống kế tiếp quanh toà điều hành */
{const LO={screen:[13,-15,{w:4.6,d:4,h:8,tex:WIN[2]}],ketoan:[-20,-13.5,{w:4.4,d:4,h:5.2,tex:WIN[1]}]},TRONG=[[19.5,-15.5],[-6.6,-20],[6.6,-20],[26,-16],[19.5,-21.5],[-14,-21.5],[26,-22],[-21,-20.5]];
 PHONG.forEach((d,i)=>{PLAN[d.ma]=LO[d.ma]||TRONG.shift().concat([{w:4.2,d:3.8,h:4.6+(i%3)*1.5,tex:WIN[1+i%2]}])})}
for(const id in PLAN){const p=PLAN[id];mkStar(id,E[id].col,p[0],p[1],E[id].name,p[2])}
{const a=new THREE.Mesh(new THREE.CylinderGeometry(.06,.06,3.2,6),L(0xc9d2e4));a.position.y=14.8;STAR.brain.g.add(a);STAR.brain.core.position.y=STAR.brain.halo.position.y=16.6;STAR.brain.label.position.y=17.6;STAR.brain.bub.position.y=19.4}
const KHO=V(0,0,5);
mkStar('kho',E.kho.col,KHO.x,KHO.z,'Trung tâm dữ liệu',{w:10,d:6,h:3.6,beacon:1.4,tex:RACKT});
mkStar('cloud',E.cloud.col,24,-9,'Cloud',{w:5,d:4,h:11,top:11.6,at:10,build:g=>{const m=L(0xe9eefb,{emissive:0x8fa8e0,emissiveIntensity:.35});
  [[0,10,0,2.1],[-1.9,9.6,.3,1.5],[1.9,9.7,-.2,1.6],[.6,10.9,.2,1.4],[-.8,10.7,-.3,1.2]].forEach(p=>{const s=new THREE.Mesh(SG,m);s.scale.setScalar(p[3]);s.position.set(p[0],p[1],p[2]);g.add(s)});
  const b=new THREE.Mesh(new THREE.CylinderGeometry(.05,.05,8.4,6),new THREE.MeshBasicMaterial({color:0x8fa8e0,transparent:true,opacity:.35}));b.position.y=4.2;g.add(b);box(g,2.2,.3,2.2,L(0x24324e),0,.15,0)}});
function mkLine(pts,col,op,dash,seg){const g=new THREE.BufferGeometry().setFromPoints(pts);
  const m=dash?new THREE.LineDashedMaterial({color:col,transparent:true,opacity:op,dashSize:.8,gapSize:.6,depthWrite:false}):new THREE.LineBasicMaterial({color:col,transparent:true,opacity:op,depthWrite:false});
  const l=seg?new THREE.LineSegments(g,m):new THREE.Line(g,m);if(dash)l.computeLineDistances();scene.add(l);return l}
const gp=id=>{const p=STAR[id].g.position;return V(p.x,.22,p.z)};
/* cáp của một phòng ban chạy về toà mà nó khai (noi); khai sai thì về toà điều hành */
const noiCua=id=>{const n=E[id]&&E[id].noi;return n&&n!==id&&STAR[n]&&!(E[n]&&E[n].dept)?n:'brain'};
/* cáp mạng nội bộ chạy trên mặt sân, nối các phòng ban về toà điều hành và trung tâm dữ liệu */
const bdLine=mkLine([['brain','sync'],['brain','backup'],['brain','report']].concat(PHONG.map(d=>[noiCua(d.ma),d.ma]),[['sync','vault'],['sync','kho'],['backup','kho'],['backup','cloud']]).reduce((a,p)=>a.concat([gp(p[0]),gp(p[1])]),[]),0x7fb0ff,.5,false,true);
const pointer=mkLine([gp('brain'),gp('kho')],0xffb070,.4,true);
let lineBoost=0;

/* luồng dữ liệu xoay trên nóc trung tâm dữ liệu */
const khoRing=new THREE.Group();khoRing.position.set(KHO.x,5.2,KHO.z);scene.add(khoRing);
{const N=220,pos=new Float32Array(N*3);for(let i=0;i<N;i++){const a=Math.random()*PI*2,r=rnd(2.2,4.6);pos.set([Math.cos(a)*r,rnd(-.25,.25),Math.sin(a)*r],i*3)}
 const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(pos,3));khoRing.add(new THREE.Points(g,new THREE.PointsMaterial(Object.assign({size:.3,map:SOFT,color:0x9fdcff},ADD))))}
const khoDocs=khoRing.children[0];

/* dòng dữ liệu: những đốm sáng chạy dọc cáp, nhanh và sáng hơn khi nơi đó đang bận */
const FLOW=[],FCAP=900,flowGeo=new THREE.BufferGeometry();
flowGeo.setAttribute('position',new THREE.BufferAttribute(new Float32Array(FCAP*3),3));flowGeo.setAttribute('color',new THREE.BufferAttribute(new Float32Array(FCAP*3),3));flowGeo.setDrawRange(0,0);
{const p=new THREE.Points(flowGeo,new THREE.PointsMaterial(Object.assign({size:1.15,map:GLOW,vertexColors:true},ADD)));p.frustumCulled=false;scene.add(p)}
function addFlow(a,b,col,n,act){const L=Math.max(3,a.distanceTo(b));for(let i=0;i<n&&FLOW.length<FCAP;i++)FLOW.push({a,b,c:new THREE.Color(col),t:Math.random(),sp:rnd(3.5,6.5)/L,act})}
function tickFlow(dt){
  const P=flowGeo.attributes.position.array,C=flowGeo.attributes.color.array;
  for(let i=0;i<FLOW.length;i++){const f=FLOW[i],k=f.act();f.t+=dt*f.sp*(.35+k);if(f.t>1)f.t-=1;const j=i*3,e=Math.sin(f.t*PI);
    P[j]=lerp(f.a.x,f.b.x,f.t);P[j+1]=lerp(f.a.y,f.b.y,f.t);P[j+2]=lerp(f.a.z,f.b.z,f.t);const b=Math.min(1.6,k)*(.55+.45*e);C[j]=f.c.r*b;C[j+1]=f.c.g*b;C[j+2]=f.c.b*b}
  flowGeo.setDrawRange(0,FLOW.length);flowGeo.attributes.position.needsUpdate=true;flowGeo.attributes.color.needsUpdate=true;
}
const fp=id=>{const p=STAR[id].g.position;return V(p.x,.3,p.z)},lv=id=>STAR[id].k*(.5+STAR[id].flare);
[['sync','brain'],['backup','brain'],['report','brain']].concat(PHONG.map(d=>[d.ma,noiCua(d.ma)]),[['vault','sync'],['sync','kho'],['kho','backup']]).forEach(p=>addFlow(fp(p[0]),fp(p[1]),E[p[0]].col,9,()=>Math.min(lv(p[0])+.15,lv(p[1])+.15)));
addFlow(fp('brain'),fp('kho'),0xffb070,8,()=>lv('brain'));addFlow(fp('kho'),fp('brain'),0x8fd3ff,8,()=>lv('kho')*.8);
addFlow(fp('backup'),fp('cloud'),E.backup.col,6,()=>backing?1.5:lv('backup')*.25);addFlow(V(24,.4,-9),V(24,8.6,-9),0xe6ecff,7,()=>backing?1.5:STAR.cloud.k*.25);
mkLine([V(-14,.22,9.4),V(14,.22,9.4)],0x7fb0ff,.3);mkLine([V(0,.22,9.4),V(0,.22,8)],0x7fb0ff,.3);addFlow(V(0,.3,9.4),V(0,.3,8),0x8fd3ff,3,()=>ROOMS.some(r=>r.online)&&netDown<=0?1:.1);

/* biểu đồ nổi trên nóc trung tâm dữ liệu: số hồ sơ theo từng giờ từ 7h tới 18h */
const holoBars=[];{const m0=new THREE.MeshBasicMaterial(Object.assign({color:0x57c7ff,opacity:.75},ADD)),m1=new THREE.MeshBasicMaterial(Object.assign({color:0xffb070,opacity:.95},ADD));
  for(let i=0;i<12;i++){const b=box(scene,.42,1,.42,m0,KHO.x-3.85+i*.7,6.4,KHO.z);b.userData={m0,m1};holoBars.push(b)}}
function drawHolo(hr){const d=live?LIVE.hourly:sim.hourly,mx=Math.max(4,Math.max.apply(null,d));holoBars.forEach((b,i)=>{const h=.08+d[7+i]/mx*3.2;b.scale.y=h;b.position.y=6.2+h/2;b.material=7+i===hr?b.userData.m1:b.userData.m0})}

/* cây và đèn sân cho khuôn viên */
{const leaf=L(0x2f7a5a),trunk=L(0x5a4632),pole=L(0x3a4660),bulb=new THREE.MeshBasicMaterial({color:0xffe2a8});
 [[-6,-4],[6,-4],[-16,-8.5],[17,-11],[-7,-19],[7,-19],[-27,-2],[19,2],[-17,9],[17,9],[-25,-17],[20,-18]].forEach(p=>{const c=new THREE.Mesh(new THREE.ConeGeometry(.9,2.2,7),leaf);c.position.set(p[0],2,p[1]);scene.add(c);box(scene,.25,.9,.25,trunk,p[0],.45,p[1])});
 [[-5,10.6],[5,10.6],[-15,10.6],[15,10.6],[-4,-6],[4,-6],[20,-3],[-18,-2]].forEach(p=>{box(scene,.1,2.4,.1,pole,p[0],1.2,p[1]);const b=new THREE.Mesh(SG,bulb);b.scale.setScalar(.16);b.position.set(p[0],2.5,p[1]);scene.add(b);
   const h=new THREE.Sprite(new THREE.SpriteMaterial(Object.assign({map:GLOW,color:0xffd9a0,opacity:.55},ADD)));h.position.set(p[0],2.5,p[1]);h.scale.setScalar(2.2);scene.add(h)})}

/* biển tên công ty gắn trên mặt tiền trung tâm dữ liệu */
const orgCv=document.createElement('canvas');orgCv.width=2048;orgCv.height=256;
const orgTex=new THREE.CanvasTexture(orgCv);orgTex.anisotropy=8;
function drawOrg(){const g=orgCv.getContext('2d'),t=SYS.toUpperCase();g.fillStyle='#0b1424';g.fillRect(0,0,2048,256);g.strokeStyle='rgba(143,211,255,.5)';g.lineWidth=6;g.strokeRect(9,9,2030,238);
  g.textAlign='center';g.textBaseline='middle';let px=158;for(;;){g.font='700 '+px+'px '+FONT;if('letterSpacing' in g)g.letterSpacing=Math.round(px*.12)+'px';if(g.measureText(t).width<=1860||px<=40)break;px-=6}
  g.shadowColor='rgba(110,170,255,.9)';g.shadowBlur=22;g.fillStyle='#f1f6ff';g.fillText(t,1024,136);g.shadowBlur=0;orgTex.needsUpdate=true}
{const m=new THREE.Mesh(new THREE.PlaneGeometry(9.6,1.2),new THREE.MeshBasicMaterial({map:orgTex}));m.position.set(0,2.86,3.09);STAR.kho.g.add(m);box(STAR.kho.g,9.84,1.44,.16,L(0x24324e),0,2.86,3)}
function setOrg(t,n){ORG=String(t).slice(0,60);SYS=String(n||gon(ORG)).slice(0,40);document.title=ORG;$('org').textContent=ORG;E.brain.name=SYS;STAR.brain.label.userData.set(SYS);drawOrg()}
setOrg(ORG,SYS);

/* khu làm việc mở: mỗi nhân viên một bàn, hết chỗ thì thêm một dãy bàn mới */
const orbits=[],PER=6;
function roomPos(r,v){return v.set((r.i%PER-(PER-1)/2)*5.2,0,16+Math.floor(r.i/PER)*5.4)}
const deskM=L(0xb98f62),padM=L(0x1c2a44),figHead=L(0xf1d2b6);
function buildRoom(r){
  const s=mkStar(r.id,r.e.col,0,0,r.tag,{w:3.2,d:2.6,h:1.2,top:2.3,at:1.2,beacon:.8,build:g=>{
    box(g,3.6,.2,3,padM,0,.1,0);box(g,2.2,.12,1,deskM,0,.95,-.3);box(g,.12,.9,.9,deskM,-1,.5,-.3);box(g,.12,.9,.9,deskM,1,.5,-.3);
    r.scr=new THREE.MeshBasicMaterial({color:r.e.col});box(g,1.1,.7,.06,r.scr,0,1.5,-.6);box(g,.1,.25,.1,L(0x2b3342),0,1.1,-.6);
    r.fig=new THREE.Group();const b=new THREE.Mesh(new THREE.CylinderGeometry(.26,.3,.9,10),L(r.e.col));b.position.y=.75;r.fig.add(b);const hd=new THREE.Mesh(SG,figHead);hd.scale.setScalar(.24);hd.position.y=1.45;r.fig.add(hd);r.fig.position.z=.55;g.add(r.fig)}});
  roomPos(r,s.g.position);s.at.set(s.g.position.x,1.3,s.g.position.z);r.star=s;s.k=s.kt=.3;
  const bx=V(s.g.position.x,.22,9.4);r.tether=mkLine([gp(r.id),bx],r.e.col,.12);r.wait=0;r.manual=false;
  const on=()=>r.online&&netDown<=0?1:0;addFlow(V(s.g.position.x,.3,s.g.position.z),V(bx.x,.3,9.4),r.e.col,5,on);if(Math.abs(bx.x)>.5)addFlow(V(bx.x,.3,9.4),V(0,.3,9.4),r.e.col,4,on);
}
ROOMS.forEach(buildRoom);

/* AI Lab: mỗi model một tủ máy có màn hình trạng thái, mỗi phiên đang mở là một đốm sáng quay quanh tủ */
const NDC=[27,-2];
function drawStele(m){
  const g=m.cv.getContext('2d'),c=hex(m.e.col),W=384,H=608,st=m.e.st,on=st==='ready';
  g.clearRect(0,0,W,H);g.fillStyle='rgba(8,13,24,.94)';g.fillRect(0,0,W,H);g.fillStyle=c;g.fillRect(0,0,W,12);g.strokeStyle=on?c:'#3a4660';g.lineWidth=4;g.strokeRect(2,2,W-4,H-4);
  g.textAlign='left';g.textBaseline='alphabetic';g.fillStyle='#ffffff';g.font='700 46px '+FONT;g.fillText(m.e.name,30,92,W-60);
  g.fillStyle='#a9b6d0';g.font='500 23px '+FONT2;g.fillText(m.sub,30,128,W-60);
  g.fillStyle=st==='ready'?'#56d39a':st==='wait'?'#f0ba4e':'#6d7686';g.beginPath();g.arc(44,182,11,0,7);g.fill();
  g.font='600 26px '+FONT2;g.fillText(st==='ready'?'Sẵn sàng':st==='wait'?'Chưa xác nhận':'Chưa cài',66,191);
  g.fillStyle=on?'#ffffff':'#59647c';g.font='700 150px '+FONT;g.fillText(String(m.busy),28,366);
  g.fillStyle='#a9b6d0';g.font='500 23px '+FONT2;g.fillText('phiên đang chạy',34,402);g.fillText(m.sessions.length+' phiên đang mở',34,434);
  g.fillStyle='#ffd98a';g.font='500 21px '+FONT2;m.sessions.slice(0,2).forEach((x,i)=>g.fillText('· '+short(x.name||x.id,26),30,486+i*30,W-56));
  if(on){g.fillStyle=c;g.fillRect(30,552,W-60,3);g.fillStyle='#e7ebf5';g.font='600 20px '+FONT2;g.fillText('BẤM ĐỂ GIAO VIỆC',30,586)}
  m.tex.needsUpdate=true;
}
function buildModel(m){
  const s=mkStar(m.id,m.e.col,NDC[0]+Math.floor(m.i/4)*6,NDC[1]+(m.i%4)*5.6,m.e.name,{w:2.4,d:1.8,h:4.2,top:9.6,at:2.4,tex:RACKT});m.star=s;m.g=s.g;m.moons=[];
  m.cv=document.createElement('canvas');m.cv.width=384;m.cv.height=608;m.tex=new THREE.CanvasTexture(m.cv);
  m.panel=new THREE.Sprite(new THREE.SpriteMaterial({map:m.tex,transparent:true,depthWrite:false}));m.panel.center.set(.5,0);m.panel.scale.set(3.2,5.07,1);m.panel.position.y=4.6;m.panel.userData.id=m.id;s.g.add(m.panel);pickables.push(m.panel);
  s.label.visible=false;drawStele(m);
}
MODELS.forEach(buildModel);
let ndLine=null;
if(MODELS.length){addFlow(fp('backup'),V(NDC[0]-3,.3,-3),0xffd98a,4,()=>.25+MODELS.reduce((a,m)=>a+m.busy,0));addFlow(V(NDC[0]-3,.3,-3),V(NDC[0]-3,.3,NDC[1]+(Math.min(4,MODELS.length)-1)*5.6),0xffd98a,6,()=>.25+MODELS.reduce((a,m)=>a+m.busy,0));ndLine=mkLine([gp('backup')].concat([V(NDC[0]-3,.22,-3),V(NDC[0]-3,.22,NDC[1]+(Math.min(4,MODELS.length)-1)*5.6)]),0xffd98a,.4);
  box(scene,10+Math.floor((MODELS.length-1)/4)*6,.16,Math.min(4,MODELS.length)*5.6+3,L(0x18243a),NDC[0]+Math.floor((MODELS.length-1)/4)*3,.08,NDC[1]+(Math.min(4,MODELS.length)-1)*2.8);
  const l=textSprite('AI Lab · các model',{h:.026});l.position.set(NDC[0],.4,NDC[1]-5);scene.add(l)}
{const l=textSprite('Khu làm việc',{h:.026});l.position.set(-19,.4,16);scene.add(l)}
/* mỗi Claude đang chạy của một người là một đốm sáng quay quanh bàn */
function syncOrbs(r,n){
  if(!r.star)return;r.orbs=r.orbs||[];n=Math.min(6,n);
  while(r.orbs.length<n){const o=new THREE.Sprite(new THREE.SpriteMaterial(Object.assign({map:GLOW,color:0xffb070},ADD)));o.scale.setScalar(.75);r.star.g.add(o);r.orbs.push(o)}
  while(r.orbs.length>n)r.star.g.remove(r.orbs.pop());
}
function syncMoons(m){
  const n=Math.min(6,m.sessions.length);
  while(m.moons.length<n){const o=new THREE.Mesh(SG,new THREE.MeshBasicMaterial({color:0xffffff}));o.scale.setScalar(.2);m.g.add(o);m.moons.push(o)}
  while(m.moons.length>n)m.g.remove(m.moons.pop());
  m.moons.forEach((o,i)=>{o.userData.busy=sessBusy(m.sessions[i]);o.material.color.setHex(o.userData.busy?0xffd98a:0x9fb0d0)});
}

/* gói dữ liệu: hồ sơ, bản sao lưu và mệnh lệnh bay giữa các toà nhà */
const meteors=[],TR=14,tmpA=V(0,0,0);
function meteor(from,to,col,dur,done,arc){
  const head=new THREE.Sprite(new THREE.SpriteMaterial(Object.assign({map:GLOW,color:col},ADD)));head.scale.setScalar(1.9);scene.add(head);
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(TR*3),3));
  const tr=new THREE.Line(g,new THREE.LineBasicMaterial({color:col,transparent:true,opacity:.8,depthWrite:false,blending:THREE.AdditiveBlending}));tr.frustumCulled=false;scene.add(tr);
  meteors.push({from,to,head,tr,t:0,d:dur,done,arc:arc==null?.22:arc,n:0});
}
const posOf=x=>typeof x==='string'?STAR[x].at:x;
function tickMeteors(dt){
  for(let i=meteors.length-1;i>=0;i--){const m=meteors[i];m.t+=dt/m.d;const k=Math.min(1,m.t),e=k*k*(3-2*k),a=posOf(m.from),b=posOf(m.to);
    tmpA.lerpVectors(a,b,e);tmpA.y+=Math.sin(e*PI)*a.distanceTo(b)*m.arc;m.head.position.copy(tmpA);
    const arr=m.tr.geometry.attributes.position.array;if(!m.n){for(let j=0;j<TR;j++)arr.set([tmpA.x,tmpA.y,tmpA.z],j*3);m.n=1}
    else{arr.copyWithin(3,0,(TR-1)*3);arr[0]=tmpA.x;arr[1]=tmpA.y;arr[2]=tmpA.z}m.tr.geometry.attributes.position.needsUpdate=true;
    if(k>=1){scene.remove(m.head);scene.remove(m.tr);m.tr.geometry.dispose();meteors.splice(i,1);if(m.done)m.done()}}
}
/* tia sáng nối hai nơi trong chốc lát */
const beams=[];
function beam(a,b,col){const l=mkLine([posOf(a).clone(),posOf(b).clone()],col||0xffb070,.9);l.material.blending=THREE.AdditiveBlending;beams.push({l,a,b,t:1})}
const selRing=new THREE.Mesh(new THREE.RingGeometry(.965,1,64),new THREE.MeshBasicMaterial({color:0xffd54a,transparent:true,opacity:.95,side:THREE.DoubleSide,depthWrite:false}));selRing.rotation.x=-PI/2;scene.add(selRing);
