
/* ================= thế giới trên mây: đảo mẹ lơ lửng, biển mây, sao trời ================= */
const ZS=17,KC=[0,1.75],IR=5.4,WH=2.6,pickables=[],tmpD=V(0,0,0),tmpE=V(0,0,0);
const facet=g=>{const n=g.toNonIndexed();n.computeVertexNormals();return n};
const jit=(g,a)=>{const p=g.attributes.position;for(let i=0;i<p.count;i++){const x=p.getX(i),y=p.getY(i),z=p.getZ(i);if(y>g.parameters.height/2-.01)continue;
  const s=1+a*Math.sin(Math.atan2(z,x)*3+y*5.1)+a*.6*Math.sin(Math.atan2(z,x)*7-y*3.3);p.setX(i,x*s);p.setZ(i,z*s)}return g};
function mergeGeos(list){let nv=0,ni=0;list.forEach(g=>{nv+=g.attributes.position.count;ni+=g.index.count});
  const pos=new Float32Array(nv*3),nor=new Float32Array(nv*3),idx=new (nv>65535?Uint32Array:Uint16Array)(ni);let vo=0,io=0;
  list.forEach(g=>{pos.set(g.attributes.position.array,vo*3);nor.set(g.attributes.normal.array,vo*3);const I=g.index.array;for(let i=0;i<I.length;i++)idx[io+i]=I[i]+vo;vo+=g.attributes.position.count;io+=I.length});
  const o=new THREE.BufferGeometry();o.setAttribute('position',new THREE.BufferAttribute(pos,3));o.setAttribute('normal',new THREE.BufferAttribute(nor,3));o.setIndex(new THREE.BufferAttribute(idx,1));return o}
const rockM=M(0x7d776b),rockD=M(0x57524b);
const skyCv=document.createElement('canvas');skyCv.width=4;skyCv.height=256;const skyTex=new THREE.CanvasTexture(skyCv);scene.background=skyTex;
const zen=new THREE.Color(0x4f93d4);let skyKey='';
function paintSky(){const a=zen.getHexString(),b=sky.getHexString();if(a+b===skyKey)return;skyKey=a+b;const g=skyCv.getContext('2d'),gr=g.createLinearGradient(0,0,0,256);
  gr.addColorStop(0,'#'+a);gr.addColorStop(.55,'#'+b);gr.addColorStop(1,'#'+b);g.fillStyle=gr;g.fillRect(0,0,4,256);skyTex.needsUpdate=true}
box(scene,39,.6,ZS+17.5,baseM,0,-.34,(ZS-13.5)/2,false).receiveShadow=true;
{const m=new THREE.Mesh(facet(jit(new THREE.CylinderGeometry(1,.14,1,13,4),.09)),rockM);m.scale.set(20.5,27,18.2);m.position.set(0,-14.1,KC[1]);scene.add(m);
 [[-11,-8,8,5,11],[12,-10,-6,4.6,12],[3,-14,11,3.6,9],[-6,-12,-9,4.2,10],[15,-7,9,3,8]].forEach(c=>{const k=new THREE.Mesh(facet(jit(new THREE.CylinderGeometry(c[3],c[3]*.12,c[4],7,2),.12)),rockD);k.position.set(c[0],c[1],c[2]);k.rotation.y=c[0];scene.add(k)})}
box(scene,35,.04,ZS-9.8,paveM,0,-.02,(10.3+ZS+.5)/2,false).receiveShadow=true;
box(scene,5.4,.3,8,woodD,0,-.19,ZS+4.6);[-1,1].forEach(s=>{for(let i=0;i<3;i++)box(scene,.16,1,.16,woodD,s*2.6,.35,ZS+2.2+i*3);box(scene,.08,.08,6.4,brassM,s*2.6,.8,ZS+5.2,false)});
labelAt(scene,'Bến mây',0x8f6510,0,2.3,ZS+8,90);
const cloudM=new THREE.MeshLambertMaterial({color:0xffffff,emissive:0x8ea4c2,emissiveIntensity:.3});
const sea=new THREE.Group();scene.add(sea);
{const n=330,im=new THREE.InstancedMesh(SG,cloudM,n),o=new THREE.Object3D();im.frustumCulled=false;let i=0;
 while(i<n){const a=rnd(0,2*PI),r=16+Math.pow(Math.random(),.8)*620,cx=Math.cos(a)*r,cz=Math.sin(a)*r,cy=-17-rnd(0,7)-r*.012,big=rnd(9,20)*(1+r/700);
   for(let k=0,m=3+Math.floor(rnd(0,3.9));k<m&&i<n;k++,i++){const s=big*(k?rnd(.45,.8):1);o.position.set(cx+(k?rnd(-1,1)*big*.9:0),cy+(k?rnd(-.2,.25)*big:0),cz+(k?rnd(-1,1)*big*.9:0));o.scale.set(s,s*rnd(.5,.66),s*rnd(.8,1));o.rotation.set(0,rnd(0,PI),0);o.updateMatrix();im.setMatrixAt(i,o.matrix)}}
 sea.add(im)}
const drift=[0,1,2,3,4,5,6].map(i=>{const g=new THREE.Group(),s=rnd(2.2,4.2);[[0,0,0,1],[1.1,-.15,.2,.75],[-1.05,-.2,-.1,.7],[.3,.45,0,.6]].forEach(p=>sph(g,p[3]*s,cloudM,p[0]*s,p[1]*s,p[2]*s,false));
  scene.add(g);return{g,a:i*.9+rnd(0,.5),r:70+i*22,y:13+i*3.2,sp:rnd(.006,.014)*(i%2?1:-1)}});
const starM=new THREE.PointsMaterial({color:0xffffff,size:2,sizeAttenuation:false,transparent:true,opacity:0,fog:false,depthWrite:false});
{const n=520,p=new Float32Array(n*3);for(let i=0;i<n;i++){const a=rnd(0,2*PI),e=rnd(.04,1.5);p[i*3]=Math.cos(a)*Math.cos(e)*1700;p[i*3+1]=Math.sin(e)*1700;p[i*3+2]=Math.sin(a)*Math.cos(e)*1700}
 const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(p,3));const s=new THREE.Points(g,starM);s.frustumCulled=false;scene.add(s)}
const moonM=Bm(0xfff4d6,{fog:false,transparent:true,opacity:0});sph(scene,60,moonM,-760,640,-1000,false);
/* thác nước đổ từ mép đảo mẹ xuống biển mây */
const fallCv=document.createElement('canvas');fallCv.width=64;fallCv.height=128;
{const g=fallCv.getContext('2d');g.fillStyle='rgba(190,228,250,.32)';g.fillRect(0,0,64,128);for(let i=0;i<54;i++){g.fillStyle='rgba(255,255,255,'+rnd(.25,.9).toFixed(2)+')';g.fillRect(rnd(0,62),rnd(0,128),rnd(1,3),rnd(14,58))}}
const fallTex=new THREE.CanvasTexture(fallCv);fallTex.wrapS=fallTex.wrapT=THREE.RepeatWrapping;fallTex.repeat.set(1,4);
const fallM=Bm(0xd6f0ff,{map:fallTex,transparent:true,opacity:.82,side:THREE.DoubleSide,depthWrite:false});
[[19.56,5,1],[-19.56,-4,1],[7,19.06,0]].forEach(f=>{const m=new THREE.Mesh(new THREE.PlaneGeometry(3.2,26),fallM);m.position.set(f[0],-13.3,f[1]);m.rotation.y=f[2]?PI/2:0;scene.add(m);
  box(scene,f[2]?1.3:3.8,.5,f[2]?3.8:1.3,stoneD,f[0]-(f[2]?Math.sign(f[0])*.5:0),-.2,f[1]-(f[2]?0:.5),false)});
/* tinh thể Thiên Khu lơ lửng trên Chính điện, sáng lên khi Thiên Khu suy nghĩ */
const crystal=new THREE.Group();crystal.position.set(0,11.6,0);scene.add(crystal);
const cryM=M(0xffb070,0xff6a1a,.9),cryCore=new THREE.Mesh(new THREE.OctahedronGeometry(1.5,0),cryM);cryCore.scale.set(1,1.75,1);crystal.add(cryCore);
const cryRings=[2.4,3].map((r,i)=>{const t=new THREE.Mesh(new THREE.TorusGeometry(r,.05,6,56),brassM);t.rotation.x=PI/2+(i?.55:-.4);crystal.add(t);return t});
const cryBeam=add(scene,new THREE.Mesh(new THREE.CylinderGeometry(.14,.14,5,8,1,true),Bm(0xffb070,{transparent:true,opacity:.25,depthWrite:false,side:THREE.DoubleSide})),0,6.55,0,false);
const cryLight=new THREE.PointLight(0xff9a4a,.5,26);cryLight.position.set(0,10,0);scene.add(cryLight);
crystal.traverse(o=>{o.userData.id='brain'});pickables.push(crystal);let think=0;

/* ---- Tường Model: hàng bia lơ lửng trên tường tây Chính điện, quay mặt về phía đông, mỗi model AI một tấm ---- */
const WALLM={x:-14.6,y:11.4,R:15,k:1.7};
function drawStele(m){
  const g=m.cv.getContext('2d'),c=hex(m.e.col),W=384,H=608,st=m.e.st,on=st==='ready';
  g.fillStyle='#0d1512';g.fillRect(0,0,W,H);g.fillStyle=c;g.fillRect(0,0,W,14);g.strokeStyle=on?c:'#3a4640';g.lineWidth=4;g.strokeRect(10,24,W-20,H-34);
  g.textAlign='left';g.textBaseline='alphabetic';g.fillStyle='#ffffff';g.font='700 46px '+FONT;g.fillText(m.e.name,30,98,W-60);
  g.fillStyle='#9aa69e';g.font='500 23px '+FONT2;g.fillText(m.sub,30,134,W-60);
  g.fillStyle=st==='ready'?'#56d39a':st==='wait'?'#f0ba4e':'#6d7686';g.beginPath();g.arc(44,188,11,0,7);g.fill();
  g.font='600 26px '+FONT2;g.fillText(st==='ready'?'Sẵn sàng':st==='wait'?'Chưa xác nhận':'Chưa cài',66,197);
  const alive=m.sessions.length;g.fillStyle=on?'#ffffff':'#59645c';g.font='700 150px '+FONT;g.fillText(String(m.busy),28,372);
  g.fillStyle='#9aa69e';g.font='500 23px '+FONT2;g.fillText('phiên đang chạy',34,408);g.fillText(alive+' phiên đang mở',34,440);
  g.fillStyle='#d8a441';g.font='500 21px '+FONT2;m.sessions.slice(0,2).forEach((x,i)=>g.fillText('· '+short(x.name||x.id,26),30,490+i*30,W-56));
  if(on){g.fillStyle=c;g.fillRect(30,556,W-60,3);g.fillStyle='#e7ebe5';g.font='600 20px '+FONT2;g.fillText('BẤM ĐỂ GIAO VIỆC',30,588)}
  m.tex.needsUpdate=true;
}
function buildStele(m){
  const n=MODELS.length,a=(m.i-(n-1)/2)*(n>5?.25:.33),z=-Math.sin(a)*WALLM.R,x=WALLM.x+(1-Math.cos(a))*WALLM.R,g=new THREE.Group();
  g.position.set(x,WALLM.y,z);g.rotation.y=PI/2-a;g.scale.setScalar(WALLM.k);scene.add(g);m.g=g;m.ph=m.i*1.7;
  m.frameM=M(0x2a2622,m.e.col,.15);box(g,2.5,3.9,.2,m.frameM,0,0,0,false);
  m.cv=document.createElement('canvas');m.cv.width=384;m.cv.height=608;m.tex=new THREE.CanvasTexture(m.cv);
  [1,-1].forEach(sd=>{const f=new THREE.Mesh(new THREE.PlaneGeometry(2.3,3.64),Bm(0xffffff,{map:m.tex,fog:false}));f.position.z=.105*sd;if(sd<0)f.rotation.y=PI;g.add(f)});
  m.gem=new THREE.Mesh(new THREE.OctahedronGeometry(.3,0),M(m.e.col,m.e.col,.7));m.gem.position.y=2.4;g.add(m.gem);
  const bl=WALLM.y-1.95*WALLM.k;m.beam=add(scene,new THREE.Mesh(new THREE.CylinderGeometry(.05,.05,bl,6,1,true),Bm(m.e.col,{transparent:true,opacity:.15,depthWrite:false,side:THREE.DoubleSide})),x,bl/2,z,false);
  g.traverse(o=>{o.userData.id=m.id});pickables.push(g);drawStele(m);
}
MODELS.forEach(buildStele);
if(MODELS.length)labelAt(scene,'Tường Model',0xd8a441,WALLM.x,WALLM.y+4.6,0,140);

/* ================= thành mẹ: tường ngoài, cổng thành, sân hạc ================= */
box(scene,37,WH,1,stone,0,WH/2,-13.5);
[-1,1].forEach(s=>{box(scene,1,WH,ZS+13.5,stone,s*17.5,WH/2,(ZS-13.5)/2);box(scene,12.4,WH,1,stone,s*11.3,WH/2,ZS)});
tower(-17.5,-13.5,4.4,1.7);tower(17.5,-13.5,4.4,1.7);tower(-17.5,ZS,4.4,1.7);tower(17.5,ZS,3.4,1.7);
const gate=new THREE.Group();gate.position.z=ZS;scene.add(gate);
tower(-4.9,0,4.6,1.7,gate);tower(4.9,0,4.6,1.7,gate);
box(gate,6.8,1.3,1.4,stone,0,3.75,0);[-2.4,-.8,.8,2.4].forEach(x=>box(gate,.8,.55,1.4,stone,x,4.67,0));
for(let i=-3;i<=3;i++)box(gate,.08,1,.08,dark,i*.9,2.62,0,false);
box(gate,6,.08,.1,dark,0,2.2,0,false);box(gate,6,.08,.1,dark,0,2.8,0,false);
box(gate,2.2,1.5,.06,roofM,0,3.7,-.74,false);box(gate,.8,.8,.07,brassM,0,3.75,-.77,false);
labelAt(gate,'Cổng Thành',0xa3372a,0,7.9,0,150);
{const L=[];merlons(L,-18.5,-13.5,18.5,-13.5,WH+.27,1);merlons(L,17.5,-13,17.5,ZS,WH+.27,1);merlons(L,-17.5,-13,-17.5,ZS,WH+.27,1);merlons(L,-17.5,ZS,-6.6,ZS,WH+.27,1);merlons(L,6.6,ZS,17.5,ZS,WH+.27,1);instMerlons(L)}
const DOCKS=[-1,1].map(s=>{const x=s*3.3;box(scene,1.5,.36,1.2,stoneD,x,.18,8.9);box(scene,1.3,.05,1,brassM,x,.385,8.9,false);ob(x-.75,x+.75,8.3,9.6);return{x,z:8.9,side:s,docs:[],access:[x,7.4]}});
const flameM=M(0xffa040,0xff7a1a,.6),poolM=Bm(0xffc98a,{transparent:true,opacity:0,depthWrite:false}),poolGeo=new THREE.CircleGeometry(2.3,24);
[-1,1].forEach(s=>{const x=s*5.2,z=12.7;cyl(scene,.12,.3,1.1,dark,x,.55,z,10);cyl(scene,.5,.3,.3,brassM,x,1.2,z,14);sph(scene,.32,flameM,x,1.5,z,false);
  const p=new THREE.Mesh(poolGeo,poolM);p.rotation.x=-PI/2;p.position.set(x,.03,z);scene.add(p);ob(x-.4,x+.4,z-.4,z+.4)});

/* ---- Rồng Mây: lượn quanh thành, chở lô sao lưu lên cloud ---- */
const drG=new THREE.Group();scene.add(drG);
const drBody=M(0x2f9aa0,0x0f5a60,.45),drGold=M(0xe9c46a,0x8a6a10,.4),drRed=M(0xc8452f,0x7a1d10,.35);
const drHead=new THREE.Group();drG.add(drHead);
box(drHead,.95,.75,1.6,drBody,0,0,.2,false);box(drHead,.72,.3,1.05,drGold,0,-.34,.55,false);sph(drHead,.52,drRed,0,.12,-.62,false);
[-1,1].forEach(s=>{sph(drHead,.12,M(0xffffff,0xfff3a0,1),s*.38,.24,.6,false);cyl(drHead,0,.1,1,drGold,s*.3,.68,-.4,6,false).rotation.x=-.75;box(drHead,.04,.04,1.4,drGold,s*.55,-.15,1.5,false).rotation.y=s*.45});
const DRN=30,drSeg=[];
for(let i=0;i<DRN;i++){const g=new THREE.Group(),r=.9*(1-i/DRN*.76);sph(g,r,i%4===3?drGold:drBody,0,0,0,false).scale.set(r,r,r*1.55);
  if(i%2===0)box(g,.06,r*.9,r*.95,drRed,0,r*.95,0,false);drG.add(g);drSeg.push(g)}
cyl(drSeg[DRN-1],0,.3,1,drRed,0,0,-.55,6,false).rotation.x=-PI/2;
drG.traverse(o=>{o.userData.id='cloud'});pickables.push(drG);
const dragon={pos:V(54,12,KC[1]),dir:V(0,0,1),hist:[],queue:[],job:null,t:0};
for(let i=0;i<DRN*3+5;i++)dragon.hist.push(V(54,12,KC[1]-i*.36));drHead.scale.setScalar(1.45);
function dragonFetch(crate,done){dragon.queue.push({crate,done,st:0})}
function tickDragon(dt){
  const d=dragon;let tgt,spd=9,turn=1.5;
  if(!d.job&&d.queue.length){d.job=d.queue.shift();d.t=0}
  const j=d.job;
  if(j){d.t+=dt;spd=17;turn=3.4;const cp=cloud.position;
    tgt=j.st===0?tmpD.set(UP.x+1,9,UP.z+4):j.st===1?tmpD.set(UP.x,2.4,UP.z):j.st===2?tmpD.set(UP.x+2,10,UP.z-3):tmpD.set(cp.x,cp.y-1.5,cp.z);
    if(d.pos.distanceTo(tgt)<1.7||d.t>9){d.t=0;
      if(j.st===1){drHead.add(j.crate);j.crate.position.set(0,-.8,.6);j.crate.rotation.set(0,0,0);j.crate.scale.setScalar(1)}
      if(j.st>=3){drHead.remove(j.crate);j.done();d.job=null}else j.st++}}
  else{const a=Math.atan2(d.pos.z-KC[1],d.pos.x-KC[0])+.42,Ro=worldR()+13;tgt=tmpD.set(KC[0]+Math.cos(a)*Ro,12+Math.sin(a*2)*4.5,KC[1]+Math.sin(a)*Ro)}
  tmpE.copy(tgt).sub(d.pos).normalize();d.dir.lerp(tmpE,Math.min(1,turn*dt)).normalize();d.pos.addScaledVector(d.dir,spd*dt);
  const h=d.hist;for(let g=0;g<40&&h[0].distanceTo(d.pos)>.36;g++){const p=h.pop();p.copy(h[0]).addScaledVector(tmpE.copy(d.pos).sub(h[0]).normalize(),.36);h.unshift(p)}
  drHead.position.copy(d.pos);tmpE.copy(d.pos).add(d.dir);drHead.lookAt(tmpE);
  for(let i=0;i<DRN;i++){const p=h[(i+1)*3],q=h[(i+1)*3-2],s=drSeg[i];s.position.set(p.x,p.y+Math.sin(RT*5-i*.55)*.24,p.z);s.lookAt(q.x,q.y+Math.sin(RT*5-(i-.7)*.55)*.24,q.z)}
}

/* ================= đảo phòng: mỗi người một hòn đảo, xếp xoắn ốc quanh thành như Loa thành ================= */
const GOLD=PI*(3-Math.sqrt(5));
function isletPos(n){const a=.9+n*GOLD,ca=Math.cos(a),sa=Math.sin(a);
  let r=Math.max(Math.sqrt(29*29+(n+.5)*250/PI),Math.min(19.5/Math.max(1e-6,Math.abs(ca)),17.25/Math.max(1e-6,Math.abs(sa)))+IR+3.4);
  if(sa>0&&Math.abs(ca*r)<8.6)r=Math.max(r,31.2/sa);                    /* tránh bến mây ở phía nam */
  return{r,x:KC[0]+ca*r,z:KC[1]+sa*r,y:1.1*Math.sin(n*2.4)+.5*Math.cos(n*.9)+(r-30)*.045}}
const worldR=()=>isletPos(ROOMS.length).r+IR+1;
const toLocal=(r,x,z)=>{const dx=x-r.cx,dz=z-r.cz;return[dx*r.cs-dz*r.sn,dx*r.sn+dz*r.cs]};
const toWorld=(r,lx,lz)=>[r.cx+lx*r.cs+lz*r.sn,r.cz-lx*r.sn+lz*r.cs];
const docGeo=new THREE.BoxGeometry(.34,.06,.44),rugGeo=new THREE.CylinderGeometry(1.6,1.6,.02,28),poleGeo=new THREE.CylinderGeometry(.05,.05,3.9,6),potGeo=new THREE.CylinderGeometry(.34,.26,.5,10);
const isletTop=new THREE.CylinderGeometry(IR,IR,.5,30),isletRock=facet(jit(new THREE.CylinderGeometry(IR*1.03,.45,7.6,9,3),.11)),gemGeo=new THREE.OctahedronGeometry(.55,0),tetherGeo=new THREE.CylinderGeometry(1,1,1,5,1,true);
const rimGeo=(()=>{const parts=[],t=new THREE.TorusGeometry(IR-.22,.2,5,30);t.rotateX(PI/2);t.translate(0,.16,0);parts.push(t);
  for(let k=0;k<16;k++){const a=k/16*2*PI+PI/16;if(Math.abs(Math.atan2(Math.sin(a-PI/2),Math.cos(a-PI/2)))<.5)continue;
    const b=new THREE.BoxGeometry(.95,.62,.42);b.rotateY(-a-PI/2);b.translate(Math.cos(a)*(IR-.24),.5,Math.sin(a)*(IR-.24));parts.push(b)}
  return mergeGeos(parts)})();
const skinM=M(0xf1c9a5),hairM=M(0x2a2320),pantsM=M(0x2d3a55),paperM=M(0xfffdf5),lanOn=M(0xfff1d0,0xffc470,.3),lanOff=M(0x77756a),leafM2=M(0x3f9a5a),potM2=M(0xb5653a);
const LAMPC={on:0x3ccf7e,off:0x6d7686,down:0xe5484d};
function mkFigure(shirt,scale,sh){
  const g=new THREE.Group();g.scale.setScalar(scale||1);
  const legs=[-1,1].map(sd=>{const p=new THREE.Group();p.position.set(sd*.13,.84,0);box(p,.2,.8,.22,pantsM,0,-.4,0,sh);box(p,.22,.1,.32,dark,0,-.79,.05,sh);g.add(p);return p});
  box(g,.52,.62,.3,shirt,0,1.15,0,sh);
  const arms=[-1,1].map(sd=>{const p=new THREE.Group();p.position.set(sd*.34,1.42,0);box(p,.14,.54,.16,shirt,0,-.25,0,sh);sph(p,.08,skinM,0,-.56,0,sh);g.add(p);return p});
  sph(g,.2,skinM,0,1.7,0,sh);sph(g,.21,hairM,0,1.76,-.03,sh).scale.set(.21,.16,.21);
  const puff=new THREE.Group();[[0,0,0,.5],[.42,-.02,.1,.36],[-.4,-.03,-.08,.34],[.05,.02,-.38,.3]].forEach(p=>sph(puff,p[3],cloudM,p[0],p[1],p[2],false).scale.set(p[3],p[3]*.55,p[3]));puff.position.y=-.12;puff.visible=false;g.add(puff);
  return{g,legs,arms,puff,x:0,z:0,yaw:0,tyaw:0,speed:3,path:[],pi:0,moving:false,walkT:Math.random()*6,state:'off',t:1,docs:[],near:false,greetT:0,wave:0};
}
function buildRoom(r){
  const q=isletPos(r.i),e=r.e,g=new THREE.Group(),psi=Math.atan2(KC[0]-q.x,KC[1]-q.z);g.position.set(q.x,q.y,q.z);g.rotation.y=psi;scene.add(g);
  const col=new THREE.Color(e.col),colM=M(e.col);
  Object.assign(r,{g,cx:q.x,cz:q.z,y:q.y,cs:Math.cos(psi),sn:Math.sin(psi),colM,ph:r.i*1.3});
  r.floorM=new THREE.MeshLambertMaterial({color:col.clone().lerp(new THREE.Color(0xece7d9),.76),emissive:col,emissiveIntensity:0});
  {const f=new THREE.Mesh(isletTop,r.floorM);f.position.y=-.25;f.receiveShadow=true;f.userData.floor=true;g.add(f)}
  add(g,new THREE.Mesh(isletRock,rockM),0,-4.3,0,false);add(g,new THREE.Mesh(rimGeo,stone),0,0,0);
  r.gemM=M(e.col,e.col,.1);add(g,new THREE.Mesh(gemGeo,r.gemM),0,-8.7,0,false).scale.set(1,1.9,1);
  const BT=new Map(),bx=(mat,w,h,d,x,y,z)=>{let l=BT.get(mat);if(!l)BT.set(mat,l=[]);l.push([w,h,d,x,y,z])};
  bx(wood,2.6,.8,1.1,0,.4,-3.3);bx(woodD,2.8,.08,1.3,0,.84,-3.3);bx(dark,1.1,.62,.1,0,1.33,-3.68);bx(dark,.6,.04,.4,0,.9,-3.05);
  r.scr=M(0x1c2430,e.col,0);box(g,.96,.5,.03,r.scr,0,1.33,-3.61,false);
  bx(woodD,.5,1.3,2.8,-3.6,.65,-.6);bx(colM,.42,.34,1.6,-3.6,1.47,-1.1);r.pile=box(g,.36,.1,.5,paperM,-3.6,1.35,.3,false);r.pile.visible=false;
  add(g,new THREE.Mesh(rugGeo,colM),0,.036,0,false);
  add(g,new THREE.Mesh(poleGeo,dark),3.3,1.95,-2.7,false);
  {const f=new THREE.Group();f.position.set(3.3,3.45,-2.7);g.add(f);box(f,1.1,.7,.03,colM,.58,0,0,false);flags.push(f)}
  bx(dark,.1,2,.1,3.2,1,2.5);r.lan=box(g,.3,.36,.3,lanOff,3.2,2.15,2.5,false);
  r.pool=new THREE.Mesh(poolGeo,poolM);r.pool.rotation.x=-PI/2;r.pool.scale.setScalar(.62);r.pool.position.set(2.7,.05,2.2);r.pool.visible=false;g.add(r.pool);
  add(g,new THREE.Mesh(potGeo,potM2),-3.1,.25,2.7,false);sph(g,.5,leafM2,-3.1,1,2.7);sph(g,.36,leafM2,-2.85,1.5,2.8,false);
  bx(stoneD,.9,.7,.9,0,.35,4.05);bx(brassM,1,.06,.8,0,.73,4.05);bx(dark,.06,.6,.06,.72,1,4.3);r.lampM=Bm(LAMPC.off);sph(g,.12,r.lampM,.72,1.38,4.3,false);
  BT.forEach((l,mat)=>{const m=new THREE.Mesh(mergeBoxes(l),mat);m.castShadow=mat===woodD||mat===wood||mat===stoneD;m.receiveShadow=true;g.add(m)});
  r.label=labelAt(g,r.tag,e.col,0,3.6,0,170);
  g.traverse(o=>{o.userData.id=e.id});pickables.push(g);
  if(!r.owner){const f=mkFigure(colM,.94,false);f.g.visible=false;g.add(f.g);f.g.traverse(o=>{o.userData.id=e.id});f.x=0;f.z=-2.2;r.f=f}
  /* dây neo ánh sáng nối đảo phòng vào tường thành */
  const w=toWorld(r,0,IR-.3),ax=clamp(w[0],-17.5,17.5),az=clamp(w[1],-13.5,ZS),p0=V(ax,WH+.4,az),p1=V(w[0],q.y+.45,w[1]),L=p0.distanceTo(p1);
  r.tM=Bm(e.col,{transparent:true,opacity:.12,depthWrite:false});r.tether=new THREE.Mesh(tetherGeo,r.tM);r.tether.scale.set(.09,L,.09);r.tether.position.copy(p0).lerp(p1,.5);
  r.tether.quaternion.setFromUnitVectors(V(0,1,0),p1.clone().sub(p0).normalize());scene.add(r.tether);
  return r;
}
const ghost=new THREE.Group();scene.add(ghost);
{const t=new THREE.Mesh(new THREE.TorusGeometry(IR,.07,6,44),Bm(0xd8a441,{transparent:true,opacity:.75}));t.rotation.x=PI/2;ghost.add(t);
 const d=new THREE.Mesh(new THREE.CircleGeometry(IR,30),Bm(0xd8a441,{transparent:true,opacity:.13,depthWrite:false,side:THREE.DoubleSide}));d.rotation.x=-PI/2;ghost.add(d);labelAt(ghost,'Chỗ đảo kế tiếp',0xd8a441,0,1.3,0,130)}
function placeGhost(){const p=isletPos(ROOMS.length);ghost.position.set(p.x,p.y,p.z)}
ROOMS.forEach(buildRoom);placeGhost();

/* ================= lưới dẫn đường (A*) trên đảo mẹ; đảo phòng thì đi thẳng, giữa các đảo thì cưỡi mây ================= */
const CS=.5,GX0=-18,GZ0=-14,NX=72,NZ=Math.ceil((ZS+9-GZ0)/CS),GZ1=GZ0+NZ*CS,blocked=new Uint8Array(NX*NZ).fill(1);
const gG=new Float32Array(NX*NZ),gCame=new Int32Array(NX*NZ),gSt=new Uint32Array(NX*NZ),gCl=new Uint32Array(NX*NZ);let stampN=0;
const cix=x=>clamp(Math.floor((x-GX0)/CS),0,NX-1),ciz=z=>clamp(Math.floor((z-GZ0)/CS),0,NZ-1);
const ccx=i=>GX0+(i+.5)*CS,ccz=j=>GZ0+(j+.5)*CS;
{const mark=(x0,x1,z0,z1,v)=>{const i0=Math.max(0,Math.ceil((x0-GX0)/CS-.5)),i1=Math.min(NX-1,Math.floor((x1-GX0)/CS-.5)),j0=Math.max(0,Math.ceil((z0-GZ0)/CS-.5)),j1=Math.min(NZ-1,Math.floor((z1-GZ0)/CS-.5));
    for(let j=j0;j<=j1;j++)for(let i=i0;i<=i1;i++)blocked[j*NX+i]=v};
  mark(-13.5,13.5,-9.55,9.6,0);mark(-1.9,1.9,9.4,11.2,0);mark(-16.6,16.6,10.95,ZS-.95,0);mark(-2.1,2.1,ZS-1.2,ZS+8.1,0);
  OBS.concat([[-19,-15.9,ZS-1.7,ZS+2],[15.9,19,ZS-1.7,ZS+2],[-6.6,-3.2,ZS-1.7,ZS+2],[3.2,6.6,ZS-1.7,ZS+2]]).forEach(o=>mark(o[0]-.42,o[1]+.42,o[2]-.42,o[3]+.42,1))}
const isB=(x,z)=>blocked[ciz(z)*NX+cix(x)]===1;
const inKeep=(x,z)=>x>GX0&&x<-GX0&&z>GZ0&&z<GZ1;
function nearFree(i,j){if(!blocked[j*NX+i])return[i,j];
  for(let r=1;r<40;r++)for(let dj=-r;dj<=r;dj++)for(let di=-r;di<=r;di++){if(Math.max(Math.abs(di),Math.abs(dj))!==r)continue;
    const a=i+di,b=j+dj;if(a<0||b<0||a>=NX||b>=NZ)continue;if(!blocked[b*NX+a])return[a,b]}
  return[i,j]}
function los(x0,z0,x1,z1){const n=Math.ceil(Math.hypot(x1-x0,z1-z0)/.2);for(let k=0;k<=n;k++){const t=n?k/n:0;if(isB(lerp(x0,x1,t),lerp(z0,z1,t)))return false}return true}
function findPath(sx,sz,tx,tz){
  const s0=nearFree(cix(sx),ciz(sz)),t0=nearFree(cix(tx),ciz(tz)),st=++stampN,hf=[],hi=[];
  const push=(f,i)=>{let n=hf.length;hf.push(f);hi.push(i);while(n>0){const p=(n-1)>>1;if(hf[p]<=f)break;hf[n]=hf[p];hi[n]=hi[p];n=p}hf[n]=f;hi[n]=i};
  const pop=()=>{const top=hi[0],f=hf.pop(),i=hi.pop(),len=hf.length;if(len){let n=0;for(;;){let c=2*n+1;if(c>=len)break;if(c+1<len&&hf[c+1]<hf[c])c++;if(hf[c]>=f)break;hf[n]=hf[c];hi[n]=hi[c];n=c}hf[n]=f;hi[n]=i}return top};
  const H=(i,j)=>{const dx=Math.abs(i-t0[0]),dz=Math.abs(j-t0[1]);return Math.max(dx,dz)+.414*Math.min(dx,dz)};
  const s=s0[1]*NX+s0[0],t=t0[1]*NX+t0[0];gG[s]=0;gSt[s]=st;gCame[s]=-1;push(H(s0[0],s0[1]),s);
  while(hf.length){const cur=pop();if(gCl[cur]===st)continue;gCl[cur]=st;if(cur===t)break;const ci=cur%NX,cj=(cur/NX)|0;
    for(let dj=-1;dj<=1;dj++)for(let di=-1;di<=1;di++){if(!di&&!dj)continue;const ni=ci+di,nj=cj+dj;if(ni<0||nj<0||ni>=NX||nj>=NZ)continue;
      const n=nj*NX+ni;if(blocked[n]||gCl[n]===st)continue;if(di&&dj&&(blocked[cj*NX+ni]||blocked[nj*NX+ci]))continue;
      const c=gG[cur]+(di&&dj?1.414:1);if(gSt[n]!==st||c<gG[n]){gG[n]=c;gSt[n]=st;gCame[n]=cur;push(c+H(ni,nj),n)}}}
  if(s!==t&&gSt[t]!==st)return[[sx,sz]];
  const cells=[];for(let c=t;c>=0;c=gCame[c]){cells.push(c);if(c===s)break}cells.reverse();
  const pts=cells.map(c=>[ccx(c%NX),ccz((c/NX)|0)]);pts[0]=[sx,sz];if(!isB(tx,tz))pts.push([tx,tz]);
  const out=[];let i=0;while(i<pts.length-1){let j=Math.min(pts.length-1,i+70);while(j>i+1&&!los(pts[i][0],pts[i][1],pts[j][0],pts[j][1]))j--;out.push(pts[j]);i=j}
  return out.length?out:[[sx,sz]];
}
function moveAlong(a,dt){let rem=a.speed*dt;a.moving=true;
  while(a.pi<a.path.length){const p=a.path[a.pi],dx=p[0]-a.x,dz=p[1]-a.z,d=Math.hypot(dx,dz);if(d>1e-4)a.tyaw=Math.atan2(dx,dz);
    if(d<=rem){a.x=p[0];a.z=p[1];rem-=d;a.pi++}else{a.x+=dx/d*rem;a.z+=dz/d*rem;return false}}
  a.moving=false;return true}
function mkDots(col){const geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.BufferAttribute(new Float32Array(100*3),3));geo.setDrawRange(0,0);
  const pts=new THREE.Points(geo,new THREE.PointsMaterial({color:col,size:5,sizeAttenuation:false,depthTest:false,fog:false}));pts.frustumCulled=false;pts.renderOrder=6;pts.visible=false;scene.add(pts);return pts}
function updDots(m){const at=m.dots.geometry.attributes.position,arr=at.array;let n=0,x=m.x,z=m.z;const y=(m.h||0)+.12;
  for(let i=m.pi;i<m.path.length&&n<98;i++){const p=m.path[i],dx=p[0]-x,dz=p[1]-z,d=Math.hypot(dx,dz);
    for(let s=.45;s<d&&n<97;s+=.45){arr[n*3]=x+dx/d*s;arr[n*3+1]=y;arr[n*3+2]=z+dz/d*s;n++}
    arr[n*3]=p[0];arr[n*3+1]=y;arr[n*3+2]=p[1];n++;x=p[0];z=p[1]}
  m.dots.geometry.setDrawRange(0,n);at.needsUpdate=true}
