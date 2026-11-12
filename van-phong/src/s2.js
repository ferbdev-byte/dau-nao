
/* ================= cảnh 3D: chòm Bắc Đẩu, sao Bắc Cực và chòm Nam Đẩu ================= */
const view=$('view'),canvas=$('c'),hint=$('hint');
let renderer,RT=0,T=0;
try{renderer=new THREE.WebGLRenderer({canvas,antialias:true})}catch(e){$('nogl').hidden=false;canvas.hidden=true;return}
renderer.setPixelRatio(Math.min(window.devicePixelRatio||1,2));
const scene=new THREE.Scene();scene.background=new THREE.Color(0x060a15);
const cam=new THREE.PerspectiveCamera(46,1,.1,1200);
const ctl=new THREE.OrbitControls(cam,canvas);ctl.enableDamping=true;ctl.dampingFactor=.08;ctl.minDistance=12;ctl.maxDistance=210;ctl.maxPolarAngle=PI*.7;
const V=(x,y,z)=>new THREE.Vector3(x,y,z);
const FONT='"Roboto Slab",Georgia,serif',FONT2='"Be Vietnam Pro","Segoe UI",sans-serif';
const SG=new THREE.SphereGeometry(1,16,12),pickables=[],STAR={};
const ADD={transparent:true,blending:THREE.AdditiveBlending,depthWrite:false};
function cvTex(w,h,draw){const c=document.createElement('canvas');c.width=w;c.height=h;draw(c.getContext('2d'));return new THREE.CanvasTexture(c)}
const GLOW=cvTex(128,128,g=>{const r=g.createRadialGradient(64,64,0,64,64,64);r.addColorStop(0,'rgba(255,255,255,1)');r.addColorStop(.1,'rgba(255,255,255,.95)');r.addColorStop(.28,'rgba(255,255,255,.3)');r.addColorStop(.6,'rgba(255,255,255,.07)');r.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=r;g.fillRect(0,0,128,128);
  g.globalCompositeOperation='lighter';[0,PI/2].forEach(a=>{g.save();g.translate(64,64);g.rotate(a);const l=g.createLinearGradient(-64,0,64,0);l.addColorStop(0,'rgba(255,255,255,0)');l.addColorStop(.5,'rgba(255,255,255,.6)');l.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=l;g.fillRect(-64,-1.1,128,2.2);g.restore()})});
const SOFT=cvTex(64,64,g=>{const r=g.createRadialGradient(32,32,0,32,32,32);r.addColorStop(0,'rgba(255,255,255,.9)');r.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=r;g.fillRect(0,0,64,64)});
const RINGT=cvTex(128,128,g=>{g.strokeStyle='#fff';g.lineWidth=3;g.beginPath();g.arc(64,64,58,0,7);g.stroke()});

/* nền trời: sao xa và tinh vân */
{const N=1700,pos=new Float32Array(N*3),col=new Float32Array(N*3);
 for(let i=0;i<N;i++){const u=Math.random()*2-1,a=Math.random()*PI*2,r=rnd(330,520),s=Math.sqrt(1-u*u);pos.set([r*s*Math.cos(a),r*u,r*s*Math.sin(a)],i*3);
   const k=rnd(.35,1),t=Math.random();col.set([k*(t<.2?1:.82),k*.88,k*(t>.75?1:.84)],i*3)}
 const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(pos,3));g.setAttribute('color',new THREE.BufferAttribute(col,3));
 scene.add(new THREE.Points(g,new THREE.PointsMaterial({size:2.1,sizeAttenuation:false,vertexColors:true,map:SOFT,transparent:true,depthWrite:false})));
 [[0x2a3f9e,-150,-60,-260,330],[0x7a2c8a,190,-90,-190,290],[0x1c6f7a,40,-140,210,310],[0x8a4a1c,-230,-40,120,240]].forEach(n=>{
   const s=new THREE.Sprite(new THREE.SpriteMaterial(Object.assign({map:SOFT,color:n[0],opacity:.2},ADD)));s.position.set(n[1],n[2],n[3]);s.scale.setScalar(n[4]);scene.add(s)})}

/* nhãn chữ luôn hướng về camera */
const sprites=[];let labelK=1;
function textSprite(text,o){
  o=o||{};const cv=document.createElement('canvas'),tex=new THREE.CanvasTexture(cv);tex.minFilter=THREE.LinearFilter;tex.generateMipmaps=false;
  const sp=new THREE.Sprite(new THREE.SpriteMaterial({map:tex,depthTest:false,transparent:true,sizeAttenuation:false,fog:false}));
  sp.renderOrder=10;sp.center.set(.5,o.lift==null?1.9:o.lift);sp.userData.h=o.h||.03;
  sp.userData.set=t=>{sp.userData.text=t;let g=cv.getContext('2d');g.font='600 30px '+FONT2;
    const w=Math.min(760,Math.ceil(g.measureText(t).width)+(o.dot!=null?62:36));cv.width=w;cv.height=64;g=cv.getContext('2d');
    g.fillStyle=o.bub?'rgba(247,246,241,.96)':'rgba(10,15,28,.82)';g.fillRect(2,2,w-4,60);g.strokeStyle=o.bub?'#1b221e':'rgba(190,205,235,.55)';g.lineWidth=2;g.strokeRect(2,2,w-4,60);
    let x=18;if(o.dot!=null){g.fillStyle=hex(o.dot);g.beginPath();g.arc(30,32,10,0,7);g.fill();x=50}
    g.fillStyle=o.bub?'#1b221e':'#f2f5fb';g.font='600 30px '+FONT2;g.textBaseline='middle';g.fillText(t,x,34,w-x-12);
    tex.needsUpdate=true;sp.userData.w=w;sp.scale.set(sp.userData.h*labelK*w/64,sp.userData.h*labelK,1)};
  sp.userData.set(text);sprites.push(sp);return sp;
}
function rescaleSprites(){sprites.forEach(s=>s.scale.set(s.userData.h*labelK*s.userData.w/64,s.userData.h*labelK,1))}

/* một ngôi sao: lõi trắng, quầng màu, vùng bấm, nhãn tên và bong bóng lời nói */
function mkStar(id,col,size,x,y,z,name){
  const g=new THREE.Group();g.position.set(x,y,z);scene.add(g);
  const core=new THREE.Mesh(SG,new THREE.MeshBasicMaterial({color:0xffffff}));g.add(core);
  const halo=new THREE.Sprite(new THREE.SpriteMaterial(Object.assign({map:GLOW,color:col},ADD)));g.add(halo);
  const hit=new THREE.Mesh(SG,new THREE.MeshBasicMaterial({visible:false}));hit.scale.setScalar(Math.max(1.5,size*1.1));hit.userData.id=id;g.add(hit);pickables.push(hit);
  const label=textSprite(name,{dot:col});g.add(label);
  const bub=textSprite('',{bub:true,lift:-1.5,h:.028});bub.visible=false;g.add(bub);
  const s={id,g,core,halo,label,bub,bubT:0,size,k:1,kt:1,flare:0,ph:Math.random()*6.28,born:1};STAR[id]=s;return s;
}
const flare=(id,v)=>{const s=STAR[id];if(s)s.flare=Math.max(s.flare,v==null?1:v)};
function say(id,t,d){const s=STAR[id];if(!s)return;s.bub.userData.set(t);s.bub.visible=true;s.bubT=d||3}

/* toạ độ thật của chòm Bắc Đẩu (xích kinh, xích vĩ) trải lên mặt phẳng: x sang đông, z xuống nam */
const SC=2.2,P2=(x,y,h)=>V(x*SC,h||0,-y*SC);
const BD={brain:P2(10.4,5.75,1.2),sync:P2(10.65,.38,-.6),backup:P2(3.36,-2.31,.4),report:P2(.34,1.03,1),screen:P2(-5.03,-.04,-.5),vault:P2(-9.23,-1.07,.7),cloud:P2(-12.5,-6.69,-.3)};
const KHO=P2(9.8,18.1,2.5);
const BDSIZE={brain:3.3,sync:2.5,backup:2.5,report:2.1,screen:2.6,vault:2.5,cloud:2.5};
for(const id in BD){const p=BD[id];mkStar(id,E[id].col,BDSIZE[id],p.x,p.y,p.z,E[id].name)}
mkStar('kho',E.kho.col,4.2,KHO.x,KHO.y,KHO.z,'Bắc Cực · Kho');
function mkLine(pts,col,op,dash){const g=new THREE.BufferGeometry().setFromPoints(pts);
  const m=dash?new THREE.LineDashedMaterial({color:col,transparent:true,opacity:op,dashSize:.9,gapSize:.9,depthWrite:false}):new THREE.LineBasicMaterial({color:col,transparent:true,opacity:op,depthWrite:false});
  const l=new THREE.Line(g,m);if(dash)l.computeLineDistances();scene.add(l);return l}
const bdLine=mkLine(['cloud','vault','screen','report','brain','sync','backup','report'].map(k=>BD[k]),0xbfd0ff,.5);
const pointer=mkLine([BD.sync,BD.brain,KHO],0xffd98a,.3,true);
let lineBoost=0;

/* quầng hồ sơ quay quanh sao Bắc Cực */
const khoRing=new THREE.Group();khoRing.position.copy(KHO);khoRing.rotation.x=.35;scene.add(khoRing);
{const N=220,pos=new Float32Array(N*3);for(let i=0;i<N;i++){const a=Math.random()*PI*2,r=rnd(3.2,5.2);pos.set([Math.cos(a)*r,rnd(-.18,.18),Math.sin(a)*r],i*3)}
 const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(pos,3));khoRing.add(new THREE.Points(g,new THREE.PointsMaterial(Object.assign({size:.34,map:SOFT,color:0x9fdcff},ADD))))}
const khoDocs=khoRing.children[0];

/* tinh tú nhân viên: mỗi người một ngôi sao quay quanh Bắc Cực, có dây sáng nối về kho */
const GOLD=PI*(3-Math.sqrt(5)),orbits=[];
const ringOf=n=>Math.floor(n/7),orbR=k=>11+k*4;
function roomPos(r,v){const k=ringOf(r.i),a=r.i*GOLD+RT*(.035/(1+k*.6)),R0=orbR(k);return v.set(KHO.x+Math.cos(a)*R0,KHO.y+Math.sin(a*2+r.i)*.9,KHO.z+Math.sin(a)*R0)}
function buildRoom(r){
  const k=ringOf(r.i);while(orbits.length<=k){const R0=orbR(orbits.length),pts=[];for(let i=0;i<=96;i++){const a=i/96*PI*2;pts.push(V(KHO.x+Math.cos(a)*R0,KHO.y,KHO.z+Math.sin(a)*R0))}orbits.push(mkLine(pts,0x8fa6d8,.14))}
  const s=mkStar(r.id,r.e.col,1.6,0,0,0,r.tag);roomPos(r,s.g.position);r.star=s;s.k=s.kt=.3;
  r.tether=mkLine([s.g.position.clone(),KHO.clone()],r.e.col,.12);r.wait=0;r.manual=false;
}
ROOMS.forEach(buildRoom);

/* chòm Nam Đẩu: mỗi model một ngôi sao, có bảng trạng thái và các vệ tinh là phiên đang mở */
const ND=[[-9,0],[-4.6,1.6],[0,.2],[4.2,2.3],[9,1],[7.4,-3.3],[2.6,-3.9]],NDC=[-17,-35];
function drawStele(m){
  const g=m.cv.getContext('2d'),c=hex(m.e.col),W=384,H=608,st=m.e.st,on=st==='ready';
  g.clearRect(0,0,W,H);g.fillStyle='rgba(8,13,24,.9)';g.fillRect(0,0,W,H);g.fillStyle=c;g.fillRect(0,0,W,12);g.strokeStyle=on?c:'#3a4660';g.lineWidth=4;g.strokeRect(2,2,W-4,H-4);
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
  const p=ND[m.i%ND.length],s=mkStar(m.id,m.e.col,2.3,NDC[0]+p[0]*2,(m.i%2?-.8:.9),NDC[1]-p[1]*2,m.e.name);m.star=s;m.g=s.g;m.moons=[];
  m.cv=document.createElement('canvas');m.cv.width=384;m.cv.height=608;m.tex=new THREE.CanvasTexture(m.cv);
  m.panel=new THREE.Sprite(new THREE.SpriteMaterial({map:m.tex,transparent:true,depthWrite:false}));m.panel.center.set(.5,0);m.panel.scale.set(4.6,7.3,1);m.panel.position.y=2.4;m.panel.userData.id=m.id;s.g.add(m.panel);pickables.push(m.panel);
  s.label.visible=false;drawStele(m);
}
MODELS.forEach(buildModel);
let ndLine=null;
if(MODELS.length>1)ndLine=mkLine(MODELS.map(m=>m.g.position),0xffd98a,.4);
if(MODELS.length){const l=textSprite('Nam Đẩu · các model',{lift:.5,h:.026});l.position.set(NDC[0],-3.5,NDC[1]+9);scene.add(l)}
{const l=textSprite('Bắc Đẩu thất tinh',{lift:.5,h:.026});l.position.set(-8,-3,9);scene.add(l)}
function syncMoons(m){
  const n=Math.min(6,m.sessions.length);
  while(m.moons.length<n){const o=new THREE.Mesh(SG,new THREE.MeshBasicMaterial({color:0xffffff}));o.scale.setScalar(.2);m.g.add(o);m.moons.push(o)}
  while(m.moons.length>n)m.g.remove(m.moons.pop());
  m.moons.forEach((o,i)=>{o.userData.busy=sessBusy(m.sessions[i]);o.material.color.setHex(o.userData.busy?0xffd98a:0x9fb0d0)});
}

/* sao băng: hồ sơ, bản sao lưu và mệnh lệnh bay giữa các vì sao */
const meteors=[],TR=16,tmpA=V(0,0,0),tmpB=V(0,0,0);
function meteor(from,to,col,dur,done,arc){
  const head=new THREE.Sprite(new THREE.SpriteMaterial(Object.assign({map:GLOW,color:col},ADD)));head.scale.setScalar(2.4);scene.add(head);
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(TR*3),3));
  const tr=new THREE.Line(g,new THREE.LineBasicMaterial({color:col,transparent:true,opacity:.75,depthWrite:false,blending:THREE.AdditiveBlending}));tr.frustumCulled=false;scene.add(tr);
  meteors.push({from,to,head,tr,t:0,d:dur,done,arc:arc==null?.22:arc,n:0});
}
const posOf=x=>typeof x==='string'?STAR[x].g.position:x;
function tickMeteors(dt){
  for(let i=meteors.length-1;i>=0;i--){const m=meteors[i];m.t+=dt/m.d;const k=Math.min(1,m.t),e=k*k*(3-2*k),a=posOf(m.from),b=posOf(m.to);
    tmpA.lerpVectors(a,b,e);tmpA.y+=Math.sin(e*PI)*a.distanceTo(b)*m.arc;m.head.position.copy(tmpA);
    const arr=m.tr.geometry.attributes.position.array;if(!m.n){for(let j=0;j<TR;j++)arr.set([tmpA.x,tmpA.y,tmpA.z],j*3);m.n=1}
    else{arr.copyWithin(3,0,(TR-1)*3);arr[0]=tmpA.x;arr[1]=tmpA.y;arr[2]=tmpA.z}m.tr.geometry.attributes.position.needsUpdate=true;
    if(k>=1){scene.remove(m.head);scene.remove(m.tr);m.tr.geometry.dispose();meteors.splice(i,1);if(m.done)m.done()}}
}
/* tia sáng nối hai sao trong chốc lát */
const beams=[];
function beam(a,b,col){const l=mkLine([posOf(a).clone(),posOf(b).clone()],col||0xffb070,.9);l.material.blending=THREE.AdditiveBlending;beams.push({l,a,b,t:1})}
const selRing=new THREE.Sprite(new THREE.SpriteMaterial({map:RINGT,color:0xffd54a,transparent:true,depthWrite:false,depthTest:false}));scene.add(selRing);
