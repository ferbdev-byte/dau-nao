
/* ================= cảnh 3D ================= */
const view=$('view'),canvas=$('c');
let renderer;
try{renderer=new THREE.WebGLRenderer({canvas,antialias:true})}
catch(err){$('nogl').hidden=false;['tools','hint','mini','console'].forEach(i=>{$(i).hidden=true});
  $('rooms-count').textContent=ROOMS.length+' phòng';
  $('ask').addEventListener('submit',e=>{e.preventDefault();addMsg('b','Cần hiển thị được 3D thì em mới điều phối thành được.')});return}
renderer.setPixelRatio(Math.min(window.devicePixelRatio||1,2));
renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;
const scene=new THREE.Scene(),sky=new THREE.Color(0xcfe2f2);scene.background=sky;scene.fog=new THREE.Fog(0xcfe2f2,170,1300);
const cam=new THREE.PerspectiveCamera(42,1,.5,2400);cam.position.set(34,34,52);
const ctl=new THREE.OrbitControls(cam,canvas);
ctl.target.set(0,0,12);ctl.enableDamping=true;ctl.maxPolarAngle=PI/2.12;ctl.minDistance=5;ctl.maxDistance=300;
const hemi=new THREE.HemisphereLight(0xffffff,0x6f7466,.75);scene.add(hemi);
const sun=new THREE.DirectionalLight(0xffffff,.9);sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);
Object.assign(sun.shadow.camera,{left:-64,right:64,top:64,bottom:-64,near:1,far:220});sun.shadow.camera.updateProjectionMatrix();
sun.shadow.bias=-.0008;scene.add(sun);scene.add(sun.target);
const sunOff=new THREE.Vector3(20,34,16);

const M=(c,em,ei)=>{const m=new THREE.MeshLambertMaterial({color:c});if(em!=null){m.emissive=new THREE.Color(em);m.emissiveIntensity=ei==null?1:ei}return m};
const Bm=(c,o)=>new THREE.MeshBasicMaterial(Object.assign({color:c},o||{}));
const UB=new THREE.BoxGeometry(1,1,1),SG=new THREE.SphereGeometry(1,14,10);
function add(p,m,x,y,z,sh){m.position.set(x,y,z);if(sh!==false){m.castShadow=true;m.receiveShadow=true}p.add(m);return m}
const box=(p,w,h,d,mat,x,y,z,sh)=>{const m=new THREE.Mesh(UB,mat);m.scale.set(w,h,d);return add(p,m,x,y,z,sh)};
const cyl=(p,rt,rb,h,mat,x,y,z,seg,sh)=>add(p,new THREE.Mesh(new THREE.CylinderGeometry(rt,rb,h,seg||24),mat),x,y,z,sh);
const sph=(p,r,mat,x,y,z,sh)=>{const m=new THREE.Mesh(SG,mat);m.scale.setScalar(r);return add(p,m,x,y,z,sh)};
const V=(x,y,z)=>new THREE.Vector3(x,y,z);
/* gộp nhiều hộp cùng chất liệu thành một lưới để mỗi phòng tốn ít lệnh vẽ */
function mergeBoxes(list){
  const P=UB.attributes.position.array,Nn=UB.attributes.normal.array,I=UB.index.array,n=list.length,vp=P.length/3;
  const pos=new Float32Array(n*P.length),nor=new Float32Array(n*P.length),idx=new Uint16Array(n*I.length);
  list.forEach((b,k)=>{const o=k*P.length;for(let i=0;i<vp;i++){pos[o+i*3]=P[i*3]*b[0]+b[3];pos[o+i*3+1]=P[i*3+1]*b[1]+b[4];pos[o+i*3+2]=P[i*3+2]*b[2]+b[5]}
    nor.set(Nn,o);for(let i=0;i<I.length;i++)idx[k*I.length+i]=I[i]+k*vp});
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(pos,3));g.setAttribute('normal',new THREE.BufferAttribute(nor,3));g.setIndex(new THREE.BufferAttribute(idx,1));return g;
}
const OBS=[],ob=(x0,x1,z0,z1)=>OBS.push([x0,x1,z0,z1]);
const dark=M(0x2b3342),wood=M(0xc49a6c),steel=M(0x8793a6),scrMat=M(0x9fd0ff,0x3d7fd9,.9);
const stone=M(0xbdb8a8),stoneD=M(0x8f8a7b),roofM=M(0xa3372a),brassM=M(0xd8a441,0x6b4a10,.35),paveM=M(0xd6cfbc),baseM=M(0xb3ad9a),woodD=M(0x6e4f33);
const FONT='"Roboto Slab",Georgia,serif',FONT2='"Be Vietnam Pro","Segoe UI",sans-serif';

/* ---- sàn Chính điện có vạch kẻ khu vực ---- */
const floorCv=document.createElement('canvas');floorCv.width=1120;floorCv.height=800;
const floorTex=new THREE.CanvasTexture(floorCv);floorTex.anisotropy=renderer.capabilities.getMaxAnisotropy();
function drawFloor(){
  const S=40,g=floorCv.getContext('2d'),X=x=>(x+14)*S,Z=z=>(z+10)*S;
  g.fillStyle='#dcd6c6';g.fillRect(0,0,1120,800);g.strokeStyle='#c8c1ae';g.lineWidth=2;
  for(let x=-14;x<=14;x+=2){g.beginPath();g.moveTo(X(x),0);g.lineTo(X(x),800);g.stroke()}
  for(let z=-10;z<=10;z+=2){g.beginPath();g.moveTo(0,Z(z));g.lineTo(1120,Z(z));g.stroke()}
  g.fillStyle='#a3372a';g.fillRect(X(-1.2),Z(3.2),2.4*S,6.8*S);g.fillRect(X(-1.2),Z(-4.6),2.4*S,1.4*S);
  g.fillStyle='#d8a441';[-1.2,1.08].forEach(x=>{g.fillRect(X(x),Z(3.2),.12*S,6.8*S);g.fillRect(X(x),Z(-4.6),.12*S,1.4*S)});
  g.font='700 22px '+FONT;
  /* chữ trên sàn xoay để đọc xuôi từ hướng nhìn chuẩn (phía đông) */
  const txt=(s,x,z,al)=>{g.save();g.translate(X(x),Z(z));g.rotate(-PI/2);g.textAlign=al;g.fillText(s,0,0);g.restore()};
  const zone=(x0,z0,x1,z1,fill,stroke,label)=>{const a=X(x0),b=Z(z0),w=X(x1)-a,h=Z(z1)-b;
    g.fillStyle=fill;g.fillRect(a,b,w,h);g.strokeStyle=stroke;g.lineWidth=5;g.strokeRect(a,b,w,h);g.fillStyle=stroke;txt(label,x1-.3,z1-.3,'left')};
  const disc=(x,z,r,fill,stroke)=>{g.beginPath();g.arc(X(x),Z(z),r*S,0,7);if(fill){g.fillStyle=fill;g.fill()}g.strokeStyle=stroke;g.lineWidth=5;g.stroke()};
  zone(-4.3,-9.8,4.3,-4.9,'#f1d3b6','#b8500f','BÀN ĐIỀU PHỐI');
  zone(4.7,-9.8,7.7,-5.2,'#d3e3d4','#2c7a4c','BẢNG TIN');
  zone(-12.4,-9.8,-8.4,-5.6,'#cfd0cf','#4a5568','KÉT COOKIE');
  zone(-13.9,-5.4,-11.4,1.9,'#ddd5ee','#6a4cc6','APP');
  zone(-12.8,3.5,-6.2,6.2,'#e8e1bd','#86700a','TRẠM SẠC');
  zone(-5.2,3.3,-2,6,'#d0dcf2','#2b6fe0','PHÂN LOẠI');
  zone(-5.9,7.3,-2.1,9.8,'#d0dcf2','#2b6fe0','SÂN HẠC');
  zone(2.1,7.3,5.9,9.8,'#d0dcf2','#2b6fe0','SÂN HẠC');
  disc(11.6,-7.4,2,'#c4e2ec','#2f8fae');g.fillStyle='#226f88';txt('LÊN CLOUD',9.35,-7.4,'center');
  disc(8.5,1.5,3.2,'#d0dfd2','#5d9c80');g.fillStyle='#3d7a5f';txt('GIAO BAN',12.4,1.5,'center');
  disc(0,0,3.3,'#2f4560','#57c7ff');disc(0,0,2.5,null,'#3f5f86');
  floorTex.needsUpdate=true;
}
drawFloor();
const floor=new THREE.Mesh(new THREE.PlaneGeometry(28,20),new THREE.MeshLambertMaterial({map:floorTex}));
floor.rotation.x=-PI/2;floor.receiveShadow=true;floor.position.y=.012;scene.add(floor);

/* ---- tường Chính điện: bắc và tây cao, đông và nam thấp để nhìn vào trong ---- */
const glassMat=M(0xcfe2f2,0xcfe2f2,.85),frameMat=M(0x3a4558);
box(scene,29.2,6,.6,stone,0,3,-10.3);box(scene,.6,6,21.2,stone,-14.3,3,0);
box(scene,.5,1.2,21.2,stone,14.25,.6,0);
[-1,1].forEach(s=>{box(scene,11.6,1.2,.5,stone,s*8.5,.6,10.25);box(scene,.8,3.6,.8,stone,s*2.7,1.8,10.25);box(scene,1,.25,1,brassM,s*2.7,3.72,10.25,false)});
box(scene,6.6,.6,.9,roofM,0,4.15,10.25);box(scene,7,.14,1.1,brassM,0,4.52,10.25,false);
const bell=new THREE.Group();bell.position.set(0,3.85,10.25);scene.add(bell);
cyl(bell,.16,.42,.6,brassM,0,-.5,0,16);sph(bell,.1,dark,0,-.86,0,false);box(bell,.05,.3,.05,dark,0,-.12,0,false);
let bellT=0;
[-6.3,9.9].forEach(x=>{box(scene,2.9,2.5,.06,frameMat,x,3.3,-9.98,false);box(scene,2.6,2.2,.06,glassMat,x,3.3,-9.95,false);box(scene,.08,2.2,.08,frameMat,x,3.3,-9.92,false)});
[4.3,7.7].forEach(z=>{box(scene,.06,2.5,2.9,frameMat,-13.98,3.3,z,false);box(scene,.06,2.2,2.6,glassMat,-13.95,3.3,z,false);box(scene,.08,2.2,.08,frameMat,-13.92,3.3,z,false)});

/* ---- răng tường (dùng chung một lưới dựng sẵn), tháp và cờ ---- */
const merGeo=new THREE.BoxGeometry(.8,.55,1),flags=[],dm=new THREE.Object3D(),winM=M(0x2c2b26,0xffc470,0);
function merlons(list,x0,z0,x1,z1,y,th){const L=Math.hypot(x1-x0,z1-z0),n=Math.max(1,Math.floor(L/1.6)),ang=Math.atan2(x1-x0,z1-z0);
  for(let i=0;i<n;i++){const t=(i+.5)/n;list.push([lerp(x0,x1,t),y,lerp(z0,z1,t),ang,th])}}
function instMerlons(list,cap){const im=new THREE.InstancedMesh(merGeo,stone,cap||list.length);im.frustumCulled=false;im.castShadow=true;scene.add(im);setMerlons(im,list);return im}
function setMerlons(im,list){list.forEach((m,i)=>{dm.position.set(m[0],m[1],m[2]);dm.rotation.set(0,m[3]+PI/2,0);dm.scale.set(1,1,m[4]);dm.updateMatrix();im.setMatrixAt(i,dm.matrix)});im.count=list.length;im.instanceMatrix.needsUpdate=true}
function tower(x,z,h,r,par){
  const g=new THREE.Group();g.position.set(x,0,z);(par||scene).add(g);
  cyl(g,r,r*1.08,h,stone,0,h/2,0,14);cyl(g,r+.28,r+.28,.5,stoneD,0,h+.25,0,14);
  cyl(g,0,r+.1,r*1.25,roofM,0,h+.5+r*.62,0,10);
  if(h>3){box(g,.1,.62,.36,winM,r*1.02,h*.66,0,false);box(g,.36,.62,.1,winM,0,h*.66,r*1.02,false)}
  const top=h+.5+r*1.25;cyl(g,.04,.04,1.5,dark,0,top+.7,0,6,false);
  const f=new THREE.Group();f.position.set(0,top+1.15,0);g.add(f);box(f,.9,.5,.03,roofM,.47,0,0,false);flags.push(f);
  return g;
}
{const L=[];merlons(L,-14.6,-10.3,14.6,-10.3,6.27,.6);merlons(L,-14.3,-10,-14.3,10.6,6.27,.6);instMerlons(L)}
tower(-14.3,-10.3,8.4,1.5);tower(14.3,-10.3,8.4,1.5);tower(-14.3,10.3,7,1.4);tower(14.3,10.3,2.6,1.3);
ob(-15.8,-12.8,8.8,11.8);ob(12.9,15.7,8.9,11.7);

/* ---- nhãn chữ luôn hướng về camera ---- */
const sprites=[];let labelK=1,labelDark=false;
function textSprite(text,o){
  const cv=document.createElement('canvas'),tex=new THREE.CanvasTexture(cv);tex.minFilter=THREE.LinearFilter;tex.generateMipmaps=false;
  const sp=new THREE.Sprite(new THREE.SpriteMaterial({map:tex,depthTest:false,transparent:true,sizeAttenuation:false,fog:false}));
  sp.renderOrder=10;sp.center.set(.5,o.lift||0);sp.userData.h=o.h||.034;sp.userData.range=o.range||0;
  sp.userData.set=t=>{sp.userData.text=t;let g=cv.getContext('2d');g.font='600 30px '+FONT2;
    const w=Math.min(760,Math.ceil(g.measureText(t).width)+(o.dot!=null?66:40));cv.width=w;cv.height=64;g=cv.getContext('2d');
    const dk=o.dark||labelDark;g.fillStyle=o.dark?'rgba(22,28,24,.93)':dk?'rgba(25,31,28,.9)':'#f7f6f1';g.fillRect(2,2,w-4,60);g.strokeStyle=o.dark?'rgba(22,28,24,.93)':dk?'#9aa69e':'#1b221e';g.lineWidth=3;g.strokeRect(2.5,2.5,w-5,59);
    let x=20;if(o.dot!=null){g.fillStyle=hex(o.dot);g.fillRect(16,20,24,24);x=52}
    g.fillStyle=dk?'#ffffff':'#1b221e';g.font='600 30px '+FONT2;g.textBaseline='middle';g.fillText(t,x,34,w-x-12);
    tex.needsUpdate=true;sp.userData.w=w;sp.scale.set(sp.userData.h*labelK*w/64,sp.userData.h*labelK,1)};
  sp.userData.set(text);sprites.push(sp);return sp;
}
function rescaleSprites(){sprites.forEach(s=>s.scale.set(s.userData.h*labelK*s.userData.w/64,s.userData.h*labelK,1))}
function labelAt(p,text,col,x,y,z,range){const l=textSprite(text,{dot:col,range});l.position.set(x,y,z);p.add(l);return l}
labelAt(scene,'Chính điện',0xa3372a,0,5.3,10.25,190);

/* ---- kho trung tâm: cột kính có hồ sơ bay bên trong ---- */
const kho=new THREE.Group();scene.add(kho);
const navy=M(0x26364d);
cyl(kho,1.75,1.9,.45,navy,0,.225,0,40);cyl(kho,1.2,1.2,.04,Bm(0x57c7ff),0,.47,0,40,false);
add(kho,new THREE.Mesh(new THREE.CylinderGeometry(1.2,1.2,3.3,40,1,true),new THREE.MeshLambertMaterial({color:0x9fe0ff,transparent:true,opacity:.16,side:THREE.DoubleSide,depthWrite:false,emissive:0x2a7fb0,emissiveIntensity:.5})),0,2.12,0,false);
cyl(kho,1.42,1.42,.28,navy,0,3.9,0,40);
{const t=new THREE.Mesh(new THREE.TorusGeometry(1.32,.04,8,48),Bm(0x57c7ff));t.rotation.x=PI/2;t.position.y=3.74;kho.add(t)}
[[1.24,0],[-1.24,0],[0,1.24],[0,-1.24]].forEach(p=>box(kho,.1,3.3,.1,navy,p[0],2.12,p[1]));
const coreSpin=new THREE.Group();kho.add(coreSpin);
const coreDocs=[],coreGeo=new THREE.BoxGeometry(.26,.34,.02),coreMat=M(0xffffff,0xbfe9ff,.55);
for(let i=0;i<48;i++){const m=new THREE.Mesh(coreGeo,coreMat);coreSpin.add(m);coreDocs.push({m,a:Math.random()*7,y:.75+Math.random()*2.8,r:.35+Math.random()*.6,sp:.25+Math.random()*.5})}
const coreLight=new THREE.PointLight(0x57c7ff,.6,11);coreLight.position.set(0,2.2,0);scene.add(coreLight);
let coreBoost=0;
labelAt(kho,'Kho C:\\Kho',0x57c7ff,0,4.5,0,58);
ob(-1.9,1.9,-1.9,1.9);
const KHO={N:[0,-2.7],S:[0,2.7],E:[2.7,0],W:[-2.7,0]};

/* ---- bàn điều phối và màn hình tường ---- */
box(scene,4.4,.1,1,wood,0,.86,-6.6);box(scene,4.2,.62,.06,M(0xe2762a),0,.5,-6.14);
[[-2.1,-7.05],[2.1,-7.05],[-2.1,-6.15],[2.1,-6.15]].forEach(p=>box(scene,.1,.86,.1,dark,p[0],.43,p[1]));
[-1.25,0,1.25].forEach(x=>{box(scene,.92,.56,.05,dark,x,1.3,-6.42);box(scene,.84,.48,.02,scrMat,x,1.3,-6.455,false);box(scene,.1,.2,.1,dark,x,1,-6.42)});
const holo=new THREE.Mesh(new THREE.PlaneGeometry(.8,1.05),Bm(0x57c7ff,{transparent:true,opacity:.6,side:THREE.DoubleSide,depthWrite:false}));
holo.position.set(0,2.25,-6.6);holo.visible=false;scene.add(holo);
ob(-2.2,2.2,-7.1,-6.1);
const deskLight=new THREE.PointLight(0xffc98a,.4,10);deskLight.position.set(0,3.2,-6.6);scene.add(deskLight);
const wallCv=document.createElement('canvas');wallCv.width=1024;wallCv.height=416;const wallTex=new THREE.CanvasTexture(wallCv);
box(scene,6.7,2.9,.08,dark,0,3.75,-9.96,false);
add(scene,new THREE.Mesh(new THREE.PlaneGeometry(6.4,2.6),Bm(0xffffff,{map:wallTex,fog:false})),0,3.75,-9.91,false);
function drawWall(){
  const g=wallCv.getContext('2d');g.fillStyle='#0d1512';g.fillRect(0,0,1024,416);g.textAlign='left';g.textBaseline='alphabetic';
  g.fillStyle='#d8a441';g.font='700 26px '+FONT;g.fillText(live?'THÀNH THIÊN KHU · TRỰC TIẾP':'THÀNH THIÊN KHU · BẢNG ĐIỀU PHỐI',36,52);
  g.fillStyle='#9aa69e';g.font='500 24px '+FONT2;g.textAlign='right';g.fillText(dateStr()+' · '+ROOMS.filter(r=>r.online).length+'/'+ROOMS.length+' phòng mở cửa',988,52);g.textAlign='left';
  g.fillStyle='#ffffff';g.font='700 112px '+FONT;g.fillText(hhmm(),30,182);
  (live?[['File hôm nay',LIVE.kho.today,400],['Máy kết nối',LIVE.sync.devices.filter(d=>d.connected).length+'/'+LIVE.sync.devices.length,606],['Ổ còn trống',fmtB(LIVE.kho.free),790]]
    :[['Hồ sơ hôm nay',sim.filedToday,400],['Chưa vào kho',pending(),606],['Đã sao lưu',sim.backed+'/'+sim.filedTotal,790]]).forEach(s=>{
    g.fillStyle='#9aa69e';g.font='500 22px '+FONT2;g.fillText(s[0],s[2],104);g.fillStyle='#ffffff';g.font='700 44px '+FONT;g.fillText(String(s[1]),s[2],160)});
  const mx=Math.max(4,Math.max.apply(null,sim.hourly)),hr=Math.floor(sim.min/60);
  for(let h=7;h<=18;h++){const x=36+(h-7)*80,bh=sim.hourly[h]/mx*118;g.fillStyle='#1f2a25';g.fillRect(x,234,58,118);
    g.fillStyle=h===hr?'#e2705a':'#d8a441';g.fillRect(x,352-bh,58,bh);g.fillStyle='#9aa69e';g.font='500 20px '+FONT2;g.fillText(h+'h',x+14,384)}
  wallTex.needsUpdate=true;
}

/* ---- bảng tin và bàn Thư Ký ---- */
const boardCv=document.createElement('canvas');boardCv.width=600;boardCv.height=380;const boardTex=new THREE.CanvasTexture(boardCv);
box(scene,3.2,2.1,.08,frameMat,6.2,2.75,-9.96,false);
add(scene,new THREE.Mesh(new THREE.PlaneGeometry(3,1.9),new THREE.MeshLambertMaterial({map:boardTex})),6.2,2.75,-9.91,false);
let boardArgs=['11/11',sim.yest];
function drawBoard(d,y){
  const g=boardCv.getContext('2d');g.fillStyle='#b98b5e';g.fillRect(0,0,600,380);
  if(live){const r=LIVE.report;g.fillStyle='#fffdf5';g.fillRect(28,26,544,328);
    g.fillStyle='#a3372a';g.beginPath();g.arc(300,36,8,0,7);g.fill();g.fillStyle='#1b221e';g.font='700 30px '+FONT;
    g.fillText(r.last?'BÁO CÁO MỚI NHẤT':'CHƯA CÓ BÁO CÁO',46,96);g.font='500 25px '+FONT2;
    if(r.last){g.fillText(short(r.last,34),46,154);g.fillText('Lúc '+tstr(r.last_t)+' · '+ago(r.last_t),46,200);g.fillText(r.today?'Hôm nay đã có báo cáo':'Hôm nay chưa có báo cáo',46,246)}
    else{g.fillText('Thư mục _DAU-NAO\\Bao-cao còn trống',46,154);g.fillText('Bấm "Báo cáo ngay" ở Thư Ký',46,200)}
    boardTex.needsUpdate=true;return}
  if(d)boardArgs=[d,y];else{d=boardArgs[0];y=boardArgs[1]}
  g.fillStyle='#fffdf5';g.fillRect(28,26,330,328);g.fillStyle='#e8f1ff';g.fillRect(388,26,184,150);g.fillStyle='#fff3c4';g.fillRect(388,200,184,154);
  g.fillStyle='#a3372a';[[193,36],[480,36],[480,210]].forEach(p=>{g.beginPath();g.arc(p[0],p[1],8,0,7);g.fill()});
  g.fillStyle='#1b221e';g.font='700 28px '+FONT;g.fillText('BÁO CÁO SÁNG '+d,46,92);
  g.font='500 24px '+FONT2;g.fillText('Hôm qua: '+y.n+' hồ sơ',46,150);g.fillText(short(y.top||'Chưa có phòng nào gửi',24),46,196);
  g.fillText('Sao lưu: đủ',46,242);g.fillText('Ổ C: còn 798GB',46,288);
  g.font='500 20px '+FONT2;g.fillStyle='#3b4a43';g.fillText('Giao ban 8h',404,80);g.fillText('Chuông nhắc 17h',404,116);g.fillText('Sao lưu đêm 22h',404,256);g.fillText('Kiểm kê 2h',404,292);
  boardTex.needsUpdate=true;
}
box(scene,2,.1,.9,wood,6.2,.82,-6.3);[[5.3,-6.65],[7.1,-6.65],[5.3,-5.95],[7.1,-5.95]].forEach(p=>box(scene,.08,.82,.08,dark,p[0],.41,p[1]));
box(scene,.8,.5,.05,dark,6.2,1.22,-6.15);box(scene,.72,.42,.02,scrMat,6.2,1.22,-6.185,false);
ob(5.2,7.2,-6.75,-5.85);
const BOARD=[6.2,-8.9];

/* ---- trạm sao lưu và cloud ---- */
const UP={x:11.6,z:-7.4,access:[11.6,-5.4]};
box(scene,1.2,1.1,.9,steel,8.9,.55,-9.2);box(scene,1,.5,.05,dark,8.9,1.4,-9.5);box(scene,.92,.42,.02,scrMat,8.9,1.4,-9.465,false);
ob(8.3,9.5,-9.7,-8.75);
cyl(scene,1.15,1.25,.14,dark,UP.x,.07,UP.z,32);
{const r=new THREE.Mesh(new THREE.TorusGeometry(.95,.05,8,40),Bm(0x57c7ff));r.rotation.x=PI/2;r.position.set(UP.x,.16,UP.z);scene.add(r)}
const upBeam=add(scene,new THREE.Mesh(new THREE.CylinderGeometry(.6,.6,13,24,1,true),Bm(0x8fe6ff,{transparent:true,opacity:.06,side:THREE.DoubleSide,depthWrite:false})),UP.x,6.6,UP.z,false);
cyl(scene,.05,.05,1.8,dark,13,.9,-9.1,8);{const d=cyl(scene,.55,.05,.3,steel,13,1.9,-9.1,20);d.rotation.set(.7,0,-.5)}
ob(10.5,12.7,-8.5,-6.3);
const cloud=new THREE.Group();cloud.position.set(30,24,-36);cloud.scale.setScalar(1.8);scene.add(cloud);
{const cm=M(0xf4f7fb,0xbcd2e8,.4);[[0,0,0,1.25],[1.2,-.14,0,.95],[-1.2,-.18,0,.9],[.35,.6,0,.85],[-.5,.4,.2,.72]].forEach(p=>sph(cloud,p[3],cm,p[0],p[1],p[2],false))}
labelAt(scene,'Cloud',0xaab6c8,30,28.4,-36,520);
let cloudPulse=0,beamOn=0;
const uplinkLight=new THREE.PointLight(0x8fe6ff,0,9);uplinkLight.position.set(UP.x,2.5,UP.z);scene.add(uplinkLight);

/* ---- két cookie ---- */
box(scene,2.6,2.8,2.2,M(0x4a5568),-10.4,1.4,-8.7);
cyl(scene,.84,.84,.04,Bm(0xffb454),-10.4,1.4,-7.585,28,false).rotation.x=PI/2;
const doorPivot=new THREE.Group();doorPivot.position.set(-11.3,1.4,-7.52);scene.add(doorPivot);
{const d=cyl(doorPivot,.9,.9,.14,M(0x687388),.9,0,0,28);d.rotation.x=PI/2;
 const w=new THREE.Mesh(new THREE.TorusGeometry(.34,.05,8,24),dark);w.position.set(.9,0,.1);doorPivot.add(w);
 box(doorPivot,.7,.06,.06,dark,.9,0,.1);box(doorPivot,.06,.7,.06,dark,.9,0,.1)}
box(scene,.22,.34,.05,M(0x1d2430,0xffb454,.6),-9.35,1.5,-7.57,false);
ob(-11.7,-9.1,-9.9,-7.6);
let doorOpen=0;const VA=[-10.4,-6.5];

/* ---- dãy màn hình app của Tay Máy ---- */
const CZ=[-4.4,-1.8,.8],APPS=['tin nhắn','bảng tính','ghi chú'],appScr=[];
CZ.forEach((z,i)=>{
  box(scene,.8,.85,1.8,steel,-13.55,.425,z);box(scene,.08,1.3,2,dark,-13.95,2.3,z,false);
  const cv=document.createElement('canvas');cv.width=360;cv.height=220;const g=cv.getContext('2d');
  g.fillStyle='#101a2b';g.fillRect(0,0,360,220);g.fillStyle=['#2b6fe0','#2f8553','#b0791a'][i];g.fillRect(0,0,360,34);
  g.fillStyle='#fff';g.font='600 20px sans-serif';g.fillText(['Tin nhắn','Bảng tính','Ghi chú'][i],12,24);
  if(i===1){g.strokeStyle='#39507a';for(let r=0;r<6;r++)for(let c=0;c<5;c++)g.strokeRect(12+c*68,46+r*28,68,28);g.fillStyle='#58c98b';g.fillRect(14,104,64,24)}
  else if(i===0){[['#24344f',14,170],['#2b6fe0',150,196],['#24344f',14,150],['#2b6fe0',120,226]].forEach((b,k)=>{g.fillStyle=b[0];g.fillRect(b[1],48+k*42,b[2],30)})}
  else{g.fillStyle='#8ea3bf';for(let r=0;r<6;r++)g.fillRect(14,54+r*26,[300,240,320,180,280,120][r],8)}
  const mat=Bm(0x8c8c8c,{map:new THREE.CanvasTexture(cv)}),m=new THREE.Mesh(new THREE.PlaneGeometry(1.8,1.1),mat);
  m.rotation.y=PI/2;m.position.set(-13.9,2.3,z);scene.add(m);appScr.push(mat);ob(-14,-13.1,z-1,z+1);
});

/* ---- trạm sạc, bàn phân loại, bàn họp, cây, đèn ---- */
box(scene,5.8,.9,.25,dark,-9.5,.45,5.7);ob(-12.4,-6.6,5.5,5.9);
[-11.6,-10.2,-8.8,-7.4].forEach(x=>{box(scene,1,.05,1,M(0x39424f),x,.04,4.5,false);box(scene,.9,.02,.08,Bm(0x5be08a),x,.075,4.92,false);box(scene,.12,.5,.1,Bm(0x5be08a),x,1,5.56,false)});
const PADS={sync:[-11.6,4.5],report:[-10.2,4.5],screen:[-8.8,4.5],backup:[-7.4,4.5],brain:[-7.4,4.5],vault:[-7.4,4.5]};
cyl(scene,.3,.3,.9,steel,-13,.45,2.6);cyl(scene,.24,.24,.5,new THREE.MeshLambertMaterial({color:0x7cc4ee,transparent:true,opacity:.7}),-13,1.15,2.6,16,false);ob(-13.4,-12.6,2.2,3);
box(scene,1.8,.1,.8,wood,-3.6,.8,4.1);[[-4.4,3.8],[-2.8,3.8],[-4.4,4.4],[-2.8,4.4]].forEach(p=>box(scene,.08,.8,.08,dark,p[0],.4,p[1]));
box(scene,.5,.12,.6,M(0x2b6fe0),-4.1,.91,4.1);box(scene,.5,.12,.6,M(0x8793a6),-3.1,.91,4.1);ob(-4.5,-2.7,3.7,4.5);
cyl(scene,1.3,1.3,.08,wood,8.5,.8,1.5,32);cyl(scene,.15,.32,.8,dark,8.5,.4,1.5);ob(7.2,9.8,.2,2.8);
const holoChart=new THREE.Group();holoChart.position.set(8.5,.95,1.5);holoChart.visible=false;scene.add(holoChart);
[.5,.9,.65].forEach((h,i)=>box(holoChart,.2,h,.2,Bm(0x57c7ff,{transparent:true,opacity:.75}),-.3+i*.3,h/2,0,false));
const SEATS=[-90,-18,54,126,198].map(d=>[8.5+2.6*Math.cos(d*PI/180),1.5+2.6*Math.sin(d*PI/180)]);
const plants=[],leafM=M(0x3f9a5a),potM=M(0xb5653a);
[[13,-9.3],[13,6.6],[-13,9.3],[3.8,-9.3],[-3.8,-9.3],[13,-1]].forEach(p=>{const g=new THREE.Group();g.position.set(p[0],0,p[1]);scene.add(g);
  cyl(g,.38,.28,.6,potM,0,.3,0,16);const top=new THREE.Group();top.position.y=.6;g.add(top);plants.push(top);
  [[0,.6,0,.55],[.3,.35,.15,.4],[-.28,.4,-.1,.42],[.05,1.05,.05,.38]].forEach(s=>sph(top,s[3],leafM,s[0],s[1],s[2]));ob(p[0]-.45,p[0]+.45,p[1]-.45,p[1]+.45)});
const lamps=[];
[[12.7,4.6],[-13,7.4],[-6.2,-9],[7.6,7.6]].forEach(p=>{cyl(scene,.04,.04,2.4,dark,p[0],1.2,p[1],8);cyl(scene,.3,.3,.06,dark,p[0],.03,p[1],16);
  const mat=M(0xfff1d0,0xffd9a0,.2);cyl(scene,.26,.38,.42,mat,p[0],2.5,p[1],16,false);
  const l=new THREE.PointLight(0xffc98a,0,11);l.position.set(p[0],2.4,p[1]);scene.add(l);lamps.push({light:l,mat});ob(p[0]-.2,p[0]+.2,p[1]-.2,p[1]+.2)});
