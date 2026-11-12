/* ================= cảnh 3D: một tầng văn phòng sáng, nhìn chéo từ trên xuống ================= */
const view=$('view'),canvas=$('c'),hint=$('hint');
let renderer,RT=0,T=0;
try{renderer=new THREE.WebGLRenderer({canvas,antialias:true})}catch(e){$('nogl').hidden=false;canvas.hidden=true;return}
renderer.setPixelRatio(Math.min(window.devicePixelRatio||1,2));
const DARK=document.documentElement.dataset.theme==='dark';
/* bảng màu của cảnh đi theo nền trang */
const PAL=DARK?{bg:0x0d131b,slab:0x1b2531,edge:0x2b3848,base:0x334256,wall:0x5a93f2,wallOp:.2,cable:0x5a93f2,wood:0xb98a55,white:0x415066,dim:0x2a3544,chip:'rgba(22,30,41,.96)',chipLine:'rgba(150,164,183,.45)',ink:'#e6ebf2',sub:'#96a4b7',bub:'rgba(230,235,242,.97)',bubInk:'#0f1b2d'}
  :{bg:0xeef1f6,slab:0xffffff,edge:0xcdd6e2,base:0xdfe5ee,wall:0x2f6fe4,wallOp:.2,cable:0x2f6fe4,wood:0xdcaa6c,white:0xf4f6fa,dim:0xb7c0cd,chip:'rgba(255,255,255,.97)',chipLine:'rgba(15,27,45,.18)',ink:'#0f1b2d',sub:'#586981',bub:'rgba(15,27,45,.94)',bubInk:'#ffffff'};
const STC={ready:0x1fa463,wait:0xe3a008,off:0x9aa6b1};
const scene=new THREE.Scene();scene.background=new THREE.Color(PAL.bg);
/* góc nhìn hẹp, đứng xa: gần như hình chiếu trục đo, phòng nào cũng thấy rõ bên trong */
const cam=new THREE.PerspectiveCamera(24,1,1,1400);
const ctl=new THREE.OrbitControls(cam,canvas);ctl.enableDamping=true;ctl.dampingFactor=.08;ctl.minDistance=26;ctl.maxDistance=520;ctl.maxPolarAngle=PI*.44;ctl.autoRotateSpeed=.8;
const V=(x,y,z)=>new THREE.Vector3(x,y,z);
const FONT='"Lexend","Be Vietnam Pro","Segoe UI",sans-serif',FONT2='"Be Vietnam Pro","Segoe UI",sans-serif';
const SG=new THREE.SphereGeometry(1,18,14),UB=new THREE.BoxGeometry(1,1,1),CG=new THREE.CylinderGeometry(1,1,1,16),BODY=new THREE.CylinderGeometry(.23,.3,.95,12),RING=new THREE.RingGeometry(.9,1,56),pickables=[],STAR={};
const L=(c,o)=>new THREE.MeshLambertMaterial(Object.assign({color:c},o||{}));
const B=c=>new THREE.MeshBasicMaterial({color:c});
const mix=(c,k)=>new THREE.Color(c).lerp(new THREE.Color(PAL.slab),k);
/* màu vẽ trên nền sáng phải đủ đậm mới thấy: hạ độ sáng của màu nhạt xuống */
const ink=c=>{const k=new THREE.Color(c);if(DARK)return k;const h={h:0,s:0,l:0};k.getHSL(h);return k.setHSL(h.h,Math.min(1,h.s*1.15),Math.min(h.l,.5))};
function box(p,w,h,d,mat,x,y,z){const m=new THREE.Mesh(UB,mat);m.scale.set(w,h,d);m.position.set(x,y,z);p.add(m);return m}
function cyl(p,r,h,mat,x,y,z){const m=new THREE.Mesh(CG,mat);m.scale.set(r,h,r);m.position.set(x,y,z);p.add(m);return m}
function ball(p,r,mat,x,y,z){const m=new THREE.Mesh(SG,mat);m.scale.setScalar(r);m.position.set(x,y,z);p.add(m);return m}
function cvTex(w,h,draw){const c=document.createElement('canvas');c.width=w;c.height=h;draw(c.getContext('2d'));return new THREE.CanvasTexture(c)}
const DOT=cvTex(64,64,g=>{const r=g.createRadialGradient(32,32,0,32,32,32);r.addColorStop(0,'rgba(255,255,255,1)');r.addColorStop(.62,'rgba(255,255,255,1)');r.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=r;g.fillRect(0,0,64,64)});
scene.add(new THREE.AmbientLight(0xffffff,DARK?.66:.8));
{const d=new THREE.DirectionalLight(0xffffff,DARK?.5:.4);d.position.set(-40,90,60);scene.add(d)}

/* đồ đạc dùng chung */
const M={wood:L(PAL.wood),white:L(PAL.white),dark:L(0x27303d),leaf:L(0x3fb56b),pot:L(PAL.base),stem:L(0x7a5a3a)};
const SKIN=[0xf1d2b6,0xe8b98f,0xcf9a6c],HAIR=[0x1f2630,0x3a2a1c,0x12161d];
function person(col,seed){const g=new THREE.Group(),i=Math.abs(seed|0),b=new THREE.Mesh(BODY,L(col));b.position.y=.5;g.add(b);
  ball(g,.25,L(SKIN[i%3]),0,1.2,0);ball(g,.26,L(HAIR[(i>>1)%3]),0,1.28,-.03).scale.set(.265,.19,.265);return g}
function desk(g,x,z,w){w=w||1.9;box(g,w,.1,.9,M.wood,x,.92,z);box(g,.08,.88,.8,M.white,x-w/2+.12,.44,z);box(g,.08,.88,.8,M.white,x+w/2-.12,.44,z)}
function monitor(g,x,z,mat,w){w=w||.9;box(g,w,.58,.06,M.dark,x,1.42,z);box(g,w-.1,.48,.02,mat,x,1.42,z+.04);box(g,.08,.2,.08,M.dark,x,1.07,z)}
function plant(p,x,z,s,y){s=s||1;y=y||0;cyl(p,.24*s,.34*s,M.pot,x,y+.17*s,z);cyl(p,.045*s,.6*s,M.stem,x,y+.6*s,z);ball(p,.5*s,M.leaf,x,y+1.2*s,z)}

/* nhãn chữ luôn hướng về camera: một viên thuốc trắng, chấm màu là trạng thái, phần sau dấu chấm giữa viết nhạt hơn */
const sprites=[];let labelK=1;
function rr(g,x,y,w,h,r){g.beginPath();g.moveTo(x+r,y);g.arcTo(x+w,y,x+w,y+h,r);g.arcTo(x+w,y+h,x,y+h,r);g.arcTo(x,y+h,x,y,r);g.arcTo(x,y,x+w,y,r);g.closePath()}
function textSprite(text,o){
  o=o||{};const cv=document.createElement('canvas'),tex=new THREE.CanvasTexture(cv);tex.minFilter=THREE.LinearFilter;tex.generateMipmaps=false;
  const sp=new THREE.Sprite(new THREE.SpriteMaterial({map:tex,depthTest:false,transparent:true,sizeAttenuation:false}));
  sp.renderOrder=10;sp.center.set(.5,o.lift==null?0:o.lift);sp.userData.h=o.h||.034;sp.userData.col=o.dot;
  sp.userData.set=t=>{sp.userData.text=t;const i=o.bub?-1:t.indexOf(' · '),a=i<0?t:t.slice(0,i),b=i<0?'':t.slice(i),dot=sp.userData.col!=null;let g=cv.getContext('2d');
    g.font='600 30px '+FONT2;const wa=g.measureText(a).width;g.font='500 27px '+FONT2;const wb=b?g.measureText(b).width:0;
    const w=Math.min(860,Math.ceil(wa+wb)+(dot?70:44));cv.width=w;cv.height=68;g=cv.getContext('2d');
    rr(g,3,5,w-6,58,o.bub?16:29);g.fillStyle=o.bub?PAL.bub:PAL.chip;g.fill();if(!o.bub){g.strokeStyle=PAL.chipLine;g.lineWidth=2;g.stroke()}
    let x=22;if(dot){g.fillStyle=hex(sp.userData.col);g.beginPath();g.arc(32,34,10,0,7);g.fill();x=52}
    g.textBaseline='middle';g.fillStyle=o.bub?PAL.bubInk:PAL.ink;g.font='600 30px '+FONT2;g.fillText(a,x,36,w-x-18);
    if(b){g.fillStyle=PAL.sub;g.font='500 27px '+FONT2;g.fillText(b,x+wa,36,Math.max(10,w-x-wa-18))}
    tex.needsUpdate=true;sp.userData.w=w;sp.scale.set(sp.userData.h*labelK*w/68,sp.userData.h*labelK,1)};
  sp.userData.dot=c=>{if(sp.userData.col===c)return;sp.userData.col=c;sp.userData.set(sp.userData.text)};
  sp.userData.set(text);sprites.push(sp);return sp;
}
function rescaleSprites(){sprites.forEach(s=>s.scale.set(s.userData.h*labelK*s.userData.w/68,s.userData.h*labelK,1))}

/* vỏ một phòng: sàn nhuốm màu phòng ban, hai vách kính ở phía xa để nhìn thấy bên trong */
function roomShell(g,w,d,col){
  box(g,w,.06,d,L(mix(col,.82)),0,.33,0);
  const gl=new THREE.MeshLambertMaterial({color:PAL.wall,transparent:true,opacity:PAL.wallOp,depthWrite:false}),fr=L(PAL.wall),bs=L(PAL.base);
  const wall=(len,x,z,rot)=>{const k=new THREE.Group();k.position.set(x,.3,z);k.rotation.y=rot;g.add(k);box(k,len,.4,.12,bs,0,.2,0);box(k,len,1.7,.05,gl,0,1.25,0);box(k,len,.08,.12,fr,0,2.14,0);box(k,.12,2.18,.12,fr,-len/2,1.09,0);box(k,.12,2.18,.12,fr,len/2,1.09,0)};
  wall(w,0,-d/2,0);wall(d,w/2,0,PI/2);
  box(g,w,.05,.12,L(col),0,.37,d/2-.06);
}
/* đồ riêng của từng phòng. Phòng không có tên ở đây vẫn có bàn, màn hình, người và chậu cây */
const PROP={
  brain:(g,w,d,col)=>{cyl(g,1.2,.1,M.wood,1.5,.8,.8);cyl(g,.14,.76,M.white,1.5,.38,.8);[[.25,.8],[2.75,.8],[1.5,-.45],[1.5,2.05]].forEach(p=>cyl(g,.27,.46,L(mix(col,.35)),p[0],.23,p[1]));
    cyl(g,.2,1.3,M.white,-2.7,.65,2);return{orb:ball(g,.42,B(0xffa24a),-2.7,1.75,2)}},
  sync:(g,w,d)=>{[0,1].forEach(i=>{box(g,.8,1.9,.7,M.dark,.9+i*.95,.95,-d/2+.75);for(let k=0;k<5;k++)box(g,.56,.05,.02,B(k%2?0x5a9cff:0x6fe0a0),.9+i*.95,.4+k*.32,-d/2+1.11)})},
  backup:g=>{const c=L(0xd9b27c);box(g,.9,.7,.9,c,1.4,.35,-1);box(g,.9,.7,.9,c,1.4,.35,0);box(g,.8,.6,.8,c,1.4,1,-.5);box(g,.7,.5,.7,c,.4,.25,1)},
  report:(g,w,d,col)=>{box(g,.9,.62,.7,M.white,1.6,.31,-.3);box(g,.7,.1,.5,M.dark,1.6,.67,-.3);box(g,.5,.14,.36,L(0xffffff),1.6,.79,-.3);
    box(g,2.2,1.1,.05,L(0xffffff),.9,1.5,-d/2+.12);[0,1,2].forEach(i=>box(g,1.5-i*.4,.07,.02,L(i?0x9aa6b1:col),.75+i*.2,1.78-i*.26,-d/2+.16))},
  vault:g=>{box(g,1.5,1.5,1.2,L(0x4a5566),.9,.75,-.7);cyl(g,.28,.08,L(0xe3a008),.9,.8,-.07).rotation.x=PI/2},
  ketoan:(g,w,d)=>{box(g,1.7,.9,.5,M.white,1.4,.45,-d/2+.5);[0x1f4fd8,0xc5362c,0x14804a,0xe3a008,0x7a5af5].forEach((c,i)=>box(g,.17,.6,.42,L(c),.85+i*.21,1.2,-d/2+.5))},
  screen:(g,w,d,col)=>{box(g,2.5,1.3,.08,M.dark,1.2,1.5,-d/2+.2);box(g,2.3,1.1,.02,B(col),1.2,1.5,-d/2+.26)}
};
function furnish(id,g,s,col,o){
  const w=o.w,d=o.d,dx=-w/2+1.7,dz=-d/2+1.5;
  desk(g,dx,dz,2);s.scr=B(col);monitor(g,dx,dz-.22,s.scr,1);
  s.fig=person(col,id.length*7+id.charCodeAt(0));s.fig.position.set(dx,0,dz+.78);g.add(s.fig);
  plant(g,w/2-.65,d/2-.65,.8);
  const p=PROP[id]&&PROP[id](g,w,d,col);if(p)Object.assign(s,p);
}

/* một điểm trong văn phòng: phòng kính (hoặc bàn, tủ model), đèn trạng thái, nhãn tên và bong bóng lời nói */
function mkStar(id,col,x,z,name,o){
  const g=new THREE.Group();g.position.set(x,0,z);scene.add(g);const top=o.top==null?3:o.top,st=E[id]&&E[id].st;
  const s={id,g,col,hw:o.w/2,hd:o.d/2,size:o.beacon||1,foot:Math.max(o.w,o.d)*.62+.7,k:1,kt:1,flare:0,ph:Math.random()*6.28,born:1,bubT:0,lit:'',at:V(x,o.at==null?1.5:o.at,z)};
  s.k=s.kt=st==='wait'?.6:st==='off'?.28:1;
  const inn=new THREE.Group();inn.position.y=.36;g.add(inn);
  if(o.build)o.build(inn,s,g);else{roomShell(g,o.w,o.d,col);furnish(id,inn,s,col,o)}
  /* đèn trạng thái ở góc phòng: xanh là đang chạy, vàng là đang chờ, xám là chưa có */
  const lp=o.lamp||[o.w/2,2.75,-o.d/2];
  s.core=new THREE.Mesh(SG,B(STC.ready));s.core.position.set(lp[0],lp[1],lp[2]);g.add(s.core);
  s.halo=new THREE.Mesh(RING,new THREE.MeshBasicMaterial({color:ink(col),transparent:true,opacity:0,side:THREE.DoubleSide,depthWrite:false}));s.halo.rotation.x=-PI/2;s.halo.position.y=.44;g.add(s.halo);
  const hit=new THREE.Mesh(UB,new THREE.MeshBasicMaterial({visible:false}));hit.scale.set(o.w+.4,top+.6,o.d+.4);hit.position.y=(top+.6)/2;hit.userData.id=id;g.add(hit);pickables.push(hit);
  /* nhãn của một phòng treo trên vách sau, để không che người và đồ trong phòng */
  const lz=o.lz==null?(o.build?0:-o.d/2):o.lz;
  s.label=textSprite(name,{dot:STC.ready});s.label.position.set(0,top+.25,lz);g.add(s.label);
  s.bub=textSprite('',{bub:true,h:.03});s.bub.position.set(0,top+1.7,lz);s.bub.visible=false;g.add(s.bub);
  STAR[id]=s;return s;
}
const flare=(id,v)=>{const s=STAR[id];if(s)s.flare=Math.max(s.flare,v==null?1:v)};
function say(id,t,d){const s=STAR[id];if(!s)return;s.bub.userData.set(t);s.bub.visible=true;s.bubT=d||3}

/* mặt bằng: phòng điều hành ở cuối tầng, kho hồ sơ ở giữa, các phòng ban hai bên */
const PLAN={brain:[0,-12,{w:7.4,d:6.2,beacon:1.3}],sync:[-11,-3,{w:5.8,d:5.4}],backup:[11,-3,{w:5.8,d:5.4}],
  report:[-13,-15,{w:6,d:5.4}],vault:[-22,-7,{w:5,d:4.6}]};
/* phòng ban mô-đun: hai phòng đầu giữ chỗ quen, phòng mới nhận ô trống kế tiếp quanh phòng điều hành */
{const LO={screen:[13,-15,{w:6,d:5.4}],ketoan:[-20,-13.5,{w:5.8,d:5.4}]},TRONG=[[19.5,-15.5],[-6.6,-20],[6.6,-20],[26,-16],[19.5,-21.5],[-14,-21.5],[26,-22],[-21,-20.5]];
 PHONG.forEach(d=>{PLAN[d.ma]=LO[d.ma]||TRONG.shift().concat([{w:5.6,d:5.2}])})}
for(const id in PLAN){const p=PLAN[id];mkStar(id,E[id].col,p[0],p[1],E[id].name,p[2])}

/* kho hồ sơ: ba dãy kệ, mỗi bìa màu là một phần hồ sơ trong kho */
const KHO=V(0,0,5),khoDocs=[];
const orgCv=document.createElement('canvas');orgCv.width=2048;orgCv.height=256;
const orgTex=new THREE.CanvasTexture(orgCv);orgTex.anisotropy=8;
function drawOrg(){const g=orgCv.getContext('2d'),t=SYS;g.fillStyle='#0f1b2d';g.fillRect(0,0,2048,256);g.fillStyle='#e3a008';g.fillRect(70,84,88,88);
  g.textAlign='left';g.textBaseline='middle';let px=150;for(;;){g.font='600 '+px+'px '+FONT;if(g.measureText(t).width<=1740||px<=40)break;px-=6}
  g.fillStyle='#ffffff';g.fillText(t,210,134);orgTex.needsUpdate=true}
mkStar('kho',E.kho.col,KHO.x,KHO.z,'Kho hồ sơ',{w:11,d:7,top:3.5,lz:-3.5,at:1.6,beacon:1.3,lamp:[5.5,2.75,-3.5],build:(g,s,root)=>{
  roomShell(root,11,7,E.kho.col);const FC=[0x1f4fd8,0xe3a008,0x1fa463,0xd1497a,0x7a5af5,0x12a5b8];
  for(let r=0;r<3;r++){const z=-2.4+r*1.6;[.04,.92,1.72].forEach(y=>box(g,8.3,.06,.62,M.white,-.9,y,z));[-5.05,-2.3,.5,3.25].forEach(x=>box(g,.08,1.76,.62,M.white,x,.88,z));
    for(let t=0;t<2;t++)for(let i=0;i<26;i++)khoDocs.push(box(g,.2,.6,.46,L(FC[(i*5+r*3+t)%6]),-4.85+i*.31,t?1.25:.37,z))}
  for(let i=khoDocs.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1)),t=khoDocs[i];khoDocs[i]=khoDocs[j];khoDocs[j]=t}
  desk(g,4.1,2.2,1.9);s.scr=B(E.kho.col);monitor(g,4.1,1.98,s.scr,1);s.fig=person(0x4a90d9,3);s.fig.position.set(4.1,0,2.98);g.add(s.fig);
  const m=new THREE.Mesh(new THREE.PlaneGeometry(8,1),new THREE.MeshBasicMaterial({map:orgTex}));m.position.set(0,2.6,-3.42);g.add(m);box(g,8.2,1.16,.1,M.dark,0,2.6,-3.5)}});
let khoN=-1;
function khoFill(n){n=clamp(n,6,khoDocs.length);if(n===khoN)return;khoN=n;khoDocs.forEach((m,i)=>{m.visible=i<n})}
function setOrg(t,n){ORG=String(t).slice(0,60);SYS=String(n||gon(ORG)).slice(0,40);document.title=ORG;$('org').textContent=ORG;E.brain.name=SYS;STAR.brain.label.userData.set(SYS);drawOrg()}
setOrg(ORG,SYS);
/* cloud: nơi nhận bản sao lưu ở bên ngoài, vẽ thành một đám mây trên cột */
mkStar('cloud',E.cloud.col,24,-9,'Cloud',{w:4,d:3.4,top:7.6,at:5.4,lamp:[1.3,.55,1.1],build:(g,s,root)=>{box(root,4,.06,3.4,L(mix(0x5a9cff,.8)),0,.33,0);
  const m=L(DARK?0xcfdcf5:0xd3e3ff);[[0,5.2,0,1.6],[-1.4,4.9,.2,1.15],[1.4,5,-.1,1.2],[.5,5.9,.1,1.05],[-.6,5.8,-.2,.9]].forEach(p=>ball(g,p[3],m,p[0],p[1],p[2]));
  cyl(g,.06,4.4,L(PAL.wall),0,2.2,0);box(g,1.6,.24,1.6,M.white,0,.12,0)}});

function mkLine(pts,col,op,dash,seg){const g=new THREE.BufferGeometry().setFromPoints(pts);
  const m=dash?new THREE.LineDashedMaterial({color:ink(col),transparent:true,opacity:op,dashSize:.8,gapSize:.6,depthWrite:false}):new THREE.LineBasicMaterial({color:ink(col),transparent:true,opacity:op,depthWrite:false});
  const l=seg?new THREE.LineSegments(g,m):new THREE.Line(g,m);if(dash)l.computeLineDistances();scene.add(l);return l}
const FY=.34,gp=id=>{const p=STAR[id].g.position;return V(p.x,FY,p.z)};
/* cáp của một phòng ban chạy về phòng mà nó khai (noi); khai sai thì về phòng điều hành */
const noiCua=id=>{const n=E[id]&&E[id].noi;return n&&n!==id&&STAR[n]&&!(E[n]&&E[n].dept)?n:'brain'};
/* cáp mạng nội bộ chạy trên mặt sàn, nối các phòng ban về phòng điều hành và kho */
const bdLine=mkLine([['brain','sync'],['brain','backup'],['brain','report']].concat(PHONG.map(d=>[noiCua(d.ma),d.ma]),[['sync','vault'],['sync','kho'],['backup','kho'],['backup','cloud']]).reduce((a,p)=>a.concat([gp(p[0]),gp(p[1])]),[]),PAL.cable,.3,false,true);
const pointer=mkLine([gp('brain'),gp('kho')],0xe2762a,.4,true);
let lineBoost=0;

/* dòng dữ liệu: những chấm màu chạy dọc cáp, nhanh và đậm hơn khi nơi đó đang bận */
const FLOW=[],FCAP=900,flowGeo=new THREE.BufferGeometry(),BGC=new THREE.Color(PAL.slab);
flowGeo.setAttribute('position',new THREE.BufferAttribute(new Float32Array(FCAP*3),3));flowGeo.setAttribute('color',new THREE.BufferAttribute(new Float32Array(FCAP*3),3));flowGeo.setDrawRange(0,0);
{const p=new THREE.Points(flowGeo,new THREE.PointsMaterial({size:.5,map:DOT,vertexColors:true,transparent:true,alphaTest:.5}));p.frustumCulled=false;scene.add(p)}
function addFlow(a,b,col,n,act){const L=Math.max(3,a.distanceTo(b));for(let i=0;i<n&&FLOW.length<FCAP;i++)FLOW.push({a,b,c:ink(col),t:Math.random(),sp:rnd(3.5,6.5)/L,act})}
function tickFlow(dt){
  const P=flowGeo.attributes.position.array,C=flowGeo.attributes.color.array;
  for(let i=0;i<FLOW.length;i++){const f=FLOW[i],k=f.act();f.t+=dt*f.sp*(.35+k);if(f.t>1)f.t-=1;const j=i*3,e=Math.sin(f.t*PI);
    P[j]=lerp(f.a.x,f.b.x,f.t);P[j+1]=lerp(f.a.y,f.b.y,f.t);P[j+2]=lerp(f.a.z,f.b.z,f.t);const b=clamp(k*(.5+.5*e),0,1);C[j]=lerp(BGC.r,f.c.r,b);C[j+1]=lerp(BGC.g,f.c.g,b);C[j+2]=lerp(BGC.b,f.c.b,b)}
  flowGeo.setDrawRange(0,FLOW.length);flowGeo.attributes.position.needsUpdate=true;flowGeo.attributes.color.needsUpdate=true;
}
const fp=id=>{const p=STAR[id].g.position;return V(p.x,.42,p.z)},lv=id=>STAR[id].k*(.5+STAR[id].flare);
[['sync','brain'],['backup','brain'],['report','brain']].concat(PHONG.map(d=>[d.ma,noiCua(d.ma)]),[['vault','sync'],['sync','kho'],['kho','backup']]).forEach(p=>addFlow(fp(p[0]),fp(p[1]),E[p[0]].col,9,()=>Math.min(lv(p[0])+.15,lv(p[1])+.15)));
addFlow(fp('brain'),fp('kho'),0xe2762a,8,()=>lv('brain'));addFlow(fp('kho'),fp('brain'),0x2f6fe4,8,()=>lv('kho')*.8);
addFlow(fp('backup'),fp('cloud'),E.backup.col,6,()=>backing?1.5:lv('backup')*.25);addFlow(V(24,.6,-9),V(24,4.6,-9),0x5a9cff,6,()=>backing?1.5:STAR.cloud.k*.25);
mkLine([V(-14,FY,9.4),V(14,FY,9.4)],PAL.cable,.3);mkLine([V(0,FY,9.4),V(0,FY,8.5)],PAL.cable,.3);addFlow(V(0,.42,9.4),V(0,.42,8.5),0x2f6fe4,3,()=>ROOMS.some(r=>r.online)&&netDown<=0?1:.1);

/* hồ sơ theo giờ: mười hai cột từ 7h tới 18h, vẽ trong thẻ bên dưới văn phòng */
const hoursEl=$('hours');let hoursKey='';
function drawHolo(hr){const d=(live?LIVE.hourly:sim.hourly).slice(7,19),k=d.join()+'|'+hr;if(k===hoursKey)return;hoursKey=k;const mx=Math.max(4,Math.max.apply(null,d));
  hoursEl.innerHTML=d.map((n,i)=>'<li class="'+(7+i===hr?'nay':n?'co':'')+'" title="'+(7+i)+' giờ: '+n+' hồ sơ">'+(n?'<b>'+n+'</b>':'')+'<i style="height:'+Math.round(n/mx*68)+'%"></i><span>'+(7+i)+'h</span></li>').join('')}

/* cây cảnh và góc nghỉ */
[[-5.6,-4.6],[5.6,-4.6],[-16.6,-8.6],[17.2,-9],[-25.6,-1],[19.6,4],[-17.6,10.6],[17.6,10.6],[-25.4,9.4],[21.8,-4.6],[-8,-9.2],[8,-9.2]].forEach(p=>plant(scene,p[0],p[1],1,.3));
{const g=new THREE.Group();g.position.set(-23.5,.3,3.6);scene.add(g);const c=L(0x5a9cff);box(g,3,.06,3.6,L(mix(0x5a9cff,.86)),0,.03,0);
 box(g,.9,.5,2.6,c,-1,.25,0);box(g,.3,.9,2.6,c,-1.3,.45,0);box(g,1.8,.5,.9,c,.1,.25,-1.3);cyl(g,.55,.08,M.wood,.3,.5,.3);cyl(g,.08,.46,M.white,.3,.23,.3)}

/* khu làm việc mở: mỗi nhân viên một bàn, hết chỗ thì thêm một dãy bàn mới */
const orbits=[],PER=6,NDC=[27,-2];
function roomPos(r,v){return v.set((r.i%PER-(PER-1)/2)*5.2,0,16+Math.floor(r.i/PER)*5.4)}
/* tấm sàn của cả tầng và hai tấm thảm khu vực: tự nới theo số bàn và số model */
const boxOf=ids=>{let x0=1e9,x1=-1e9,z0=1e9,z1=-1e9;ids.forEach(id=>{const s=STAR[id];if(!s)return;const p=s.g.position;x0=Math.min(x0,p.x-s.hw);x1=Math.max(x1,p.x+s.hw);z0=Math.min(z0,p.z-s.hd);z1=Math.max(z1,p.z+s.hd)});return x0>x1?{x0:-10,x1:10,z0:-10,z1:10}:{x0,x1,z0,z1}};
const span=()=>{const b=boxOf(Object.keys(STAR));return{x0:b.x0-2.6,x1:b.x1+2.6,z0:b.z0-2.6,z1:b.z1+2.6,rows:Math.max(1,Math.ceil(ROOMS.length/PER)),cols:Math.max(1,Math.ceil(MODELS.length/4))}};
const slab=box(scene,1,.3,1,L(PAL.slab),0,.15,0),slabEdge=box(scene,1,.16,1,L(PAL.edge),0,.05,0),rugLV=box(scene,1,.03,1,L(mix(0xe3a008,.9)),0,.315,0),rugAI=box(scene,1,.03,1,L(mix(0x7a5af5,.9)),0,.315,0);
function fitSlab(){const s=span(),cx=(s.x0+s.x1)/2,cz=(s.z0+s.z1)/2;slab.scale.set(s.x1-s.x0,.3,s.z1-s.z0);slab.position.set(cx,.15,cz);slabEdge.scale.set(s.x1-s.x0+.7,.16,s.z1-s.z0+.7);slabEdge.position.set(cx,.05,cz);
  rugLV.scale.set(PER*5.2+1.6,.03,s.rows*5.4+.4);rugLV.position.set(0,.315,16+(s.rows-1)*2.7);
  rugAI.visible=!!MODELS.length;rugAI.scale.set((s.cols-1)*6+5.4,.03,Math.min(4,Math.max(1,MODELS.length))*5.6+.6);rugAI.position.set(NDC[0]+(s.cols-1)*3,.315,NDC[1]+(Math.min(4,Math.max(1,MODELS.length))-1)*2.8)}
const chair=L(0x3a4658);
function buildRoom(r){
  const s=mkStar(r.id,r.e.col,0,0,r.tag,{w:3.6,d:3.2,top:2.1,at:1.3,beacon:.8,lamp:[1.25,1.52,-.62],build:(g,s,root)=>{
    box(root,3.9,.06,3.5,L(mix(r.e.col,.8)),0,.33,0);desk(g,0,-.5,2.3);r.scr=B(r.e.col);monitor(g,0,-.74,r.scr,1.1);
    box(g,.52,.08,.5,chair,0,.46,.42);box(g,.52,.5,.08,chair,0,.72,.68);cyl(g,.05,.42,chair,0,.21,.42);
    r.fig=person(r.e.col,r.i*3+1);r.fig.scale.setScalar(.92);r.fig.position.set(0,.06,.36);g.add(r.fig)}});
  roomPos(r,s.g.position);s.at.set(s.g.position.x,1.3,s.g.position.z);r.star=s;s.k=s.kt=.3;
  const bx=V(s.g.position.x,FY,9.4);r.tether=mkLine([gp(r.id),bx],r.e.col,.2);r.wait=0;r.manual=false;
  const on=()=>r.online&&netDown<=0?1:0;addFlow(V(s.g.position.x,.42,s.g.position.z),V(bx.x,.42,9.4),r.e.col,5,on);if(Math.abs(bx.x)>.5)addFlow(V(bx.x,.42,9.4),V(0,.42,9.4),r.e.col,4,on);
  fitSlab();
}
ROOMS.forEach(buildRoom);

/* AI Lab: mỗi model một tủ máy thấp và một bảng trạng thái dựng đứng, mỗi phiên đang mở là một viên bi quay quanh tủ */
function drawStele(m){
  const g=m.cv.getContext('2d'),c=hex(m.e.col),W=384,H=608,st=m.e.st,on=st==='ready',bg=DARK?'#161e29':'#ffffff',inkc=PAL.ink,sub=PAL.sub;
  g.clearRect(0,0,W,H);rr(g,3,3,W-6,H-6,26);g.fillStyle=bg;g.fill();g.strokeStyle=on?c:PAL.chipLine;g.lineWidth=5;g.stroke();g.save();rr(g,3,3,W-6,H-6,26);g.clip();g.fillStyle=c;g.fillRect(0,0,W,16);g.restore();
  g.textAlign='left';g.textBaseline='alphabetic';g.fillStyle=inkc;g.font='600 44px '+FONT;g.fillText(m.e.name,30,96,W-60);
  g.fillStyle=sub;g.font='500 23px '+FONT2;g.fillText(m.sub,30,132,W-60);
  g.fillStyle=st==='ready'?'#1fa463':st==='wait'?'#e3a008':'#9aa6b1';g.beginPath();g.arc(44,184,11,0,7);g.fill();
  g.fillStyle=inkc;g.font='600 26px '+FONT2;g.fillText(st==='ready'?'Sẵn sàng':st==='wait'?'Chưa xác nhận':'Chưa cài',66,193);
  g.fillStyle=on?c:sub;g.font='600 150px '+FONT;g.fillText(String(m.busy),26,366);
  g.fillStyle=sub;g.font='500 23px '+FONT2;g.fillText('phiên đang chạy',34,402);g.fillText(m.sessions.length+' phiên đang mở',34,434);
  g.fillStyle=inkc;g.font='500 21px '+FONT2;m.sessions.slice(0,2).forEach((x,i)=>g.fillText('· '+short(x.name||x.id,26),30,486+i*30,W-56));
  if(on){g.fillStyle=c;g.fillRect(30,548,W-60,3);g.fillStyle=inkc;g.font='600 21px '+FONT2;g.fillText('Bấm để giao việc',30,584)}
  m.tex.needsUpdate=true;
}
function buildModel(m){
  const s=mkStar(m.id,m.e.col,NDC[0]+Math.floor(m.i/4)*6,NDC[1]+(m.i%4)*5.6,m.e.name,{w:3,d:2.4,top:5.8,at:1.6,lamp:[1.25,1.6,.3],build:(g,s,root)=>{
    box(root,3.4,.06,2.8,L(mix(m.e.col,.8)),0,.33,0);box(g,2.2,1.2,1,M.white,0,.6,.3);box(g,2.2,.1,1,L(m.e.col),0,1.25,.3);for(let i=0;i<3;i++)box(g,1.7,.07,.02,B(m.e.col),0,.3+i*.3,.81)}});
  m.star=s;m.g=s.g;m.moons=[];
  m.cv=document.createElement('canvas');m.cv.width=384;m.cv.height=608;m.tex=new THREE.CanvasTexture(m.cv);
  m.panel=new THREE.Sprite(new THREE.SpriteMaterial({map:m.tex,transparent:true,depthWrite:false}));m.panel.center.set(.5,0);m.panel.scale.set(2.6,4.12,1);m.panel.position.set(0,1.75,-.5);m.panel.userData.id=m.id;s.g.add(m.panel);pickables.push(m.panel);
  s.label.visible=false;drawStele(m);
}
MODELS.forEach(buildModel);
let ndLine=null;
if(MODELS.length){const zb=NDC[1]+(Math.min(4,MODELS.length)-1)*5.6,busy=()=>.25+MODELS.reduce((a,m)=>a+m.busy,0);
  addFlow(fp('backup'),V(NDC[0]-3,.42,-3),0xe2762a,4,busy);addFlow(V(NDC[0]-3,.42,-3),V(NDC[0]-3,.42,zb),0xe2762a,6,busy);ndLine=mkLine([gp('backup'),V(NDC[0]-3,FY,-3),V(NDC[0]-3,FY,zb)],0xe2762a,.3);
  const l=textSprite('AI Lab · các model',{h:.028});l.position.set(NDC[0],.5,NDC[1]-3.6);scene.add(l)}
{const l=textSprite('Khu làm việc',{h:.028});l.position.set(-19,.5,14.6);scene.add(l)}
fitSlab();
/* mỗi Claude đang chạy của một người là một chú máy nhỏ đứng cạnh bàn */
const BOT=L(0xe2762a),BOTF=B(0xffffff);
function syncOrbs(r,n){
  if(!r.star)return;r.orbs=r.orbs||[];n=Math.min(6,n);
  while(r.orbs.length<n){const o=new THREE.Group();box(o,.34,.34,.3,BOT,0,.17,0);box(o,.24,.1,.02,BOTF,0,.22,.16);box(o,.03,.14,.03,M.dark,0,.41,0);ball(o,.06,BOT,0,.5,0);r.star.g.add(o);r.orbs.push(o)}
  while(r.orbs.length>n)r.star.g.remove(r.orbs.pop());
}
function syncMoons(m){
  const n=Math.min(6,m.sessions.length);
  while(m.moons.length<n){const o=new THREE.Mesh(SG,B(0xffffff));o.scale.setScalar(.17);m.g.add(o);m.moons.push(o)}
  while(m.moons.length>n)m.g.remove(m.moons.pop());
  m.moons.forEach((o,i)=>{o.userData.busy=sessBusy(m.sessions[i]);o.material.color.setHex(o.userData.busy?0xe2762a:0x9aa6b1)});
}

/* gói dữ liệu: hồ sơ, bản sao lưu và mệnh lệnh bay giữa các phòng */
const meteors=[],TR=14,tmpA=V(0,0,0);
function meteor(from,to,col,dur,done,arc){
  const c=ink(col),head=new THREE.Mesh(SG,new THREE.MeshBasicMaterial({color:c}));head.scale.setScalar(.3);scene.add(head);
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(TR*3),3));
  const tr=new THREE.Line(g,new THREE.LineBasicMaterial({color:c,transparent:true,opacity:.7,depthWrite:false}));tr.frustumCulled=false;scene.add(tr);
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
/* đường nối hai nơi trong chốc lát */
const beams=[];
function beam(a,b,col){const l=mkLine([posOf(a).clone(),posOf(b).clone()],col||0xe2762a,.9);beams.push({l,a,b,t:1})}
const selRing=new THREE.Mesh(new THREE.RingGeometry(.955,1,72),new THREE.MeshBasicMaterial({color:0xe3a008,transparent:true,opacity:.95,side:THREE.DoubleSide,depthWrite:false}));selRing.rotation.x=-PI/2;scene.add(selRing);
