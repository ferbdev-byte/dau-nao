
/* ================= camera, bấm chọn, bàn điều khiển ================= */
let camFly=null;
/* máy quay luôn nhìn chéo từ một hướng; mỗi khung nhìn là "lùi ra bao xa để vừa một vùng sàn" */
const DIR=V(-.376,.6,.706).normalize(),CR=V(0,1,0).cross(DIR).normalize(),CU=DIR.clone().cross(CR).normalize(),cardEl=$('card'),HOME={tgt:V(0,1,0)};
let padR=0,camMo=0;   /* camMo: tới giờ này máy quay còn đang lướt vào lúc mở trang */
const MAT_TROI='<svg viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="3.6"/><path d="M10 2.2v2M10 15.8v2M2.2 10h2M15.8 10h2M4.5 4.5l1.4 1.4M14.1 14.1l1.4 1.4M15.5 4.5l-1.4 1.4M5.9 14.1l-1.4 1.4"/></svg>',MAT_TRANG='<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M16.2 12.2A6.8 6.8 0 0 1 7.8 3.8a6.8 6.8 0 1 0 8.4 8.4z"/></svg>';   /* phần bên phải khung hình bị thẻ đang chọn che, tính bằng điểm ảnh */
function fitView(x0,x1,z0,z1){
  const c=V((x0+x1)/2,1,(z0+z1)/2),t=Math.tan(cam.fov*PI/360),w=canvas.clientWidth||1,h=canvas.clientHeight||1;let hw=0,hh=0;
  [[x0,0,z0],[x1,0,z0],[x0,0,z1],[x1,0,z1],[x0,3.4,z0],[x1,3.4,z0],[x0,3.4,z1],[x1,3.4,z1]].forEach(p=>{const v=V(p[0],p[1],p[2]).sub(c);hw=Math.max(hw,Math.abs(v.dot(CR)));hh=Math.max(hh,Math.abs(v.dot(CU)))});
  const d=Math.max((hh+2.4)/t,(hw+1.6)/(t*Math.max(.3,(w-padR)/h)))*1.04;return{pos:c.clone().add(DIR.clone().multiplyScalar(clamp(d,ctl.minDistance,ctl.maxDistance))),tgt:c}}
const fitIds=ids=>{const b=boxOf(ids);return fitView(b.x0-1.2,b.x1+1.2,b.z0-1.2,b.z1+1.2)};
const ZONE={all:()=>{const s=span();return fitView(s.x0,s.x1,s.z0,s.z1)},dh:()=>fitIds(['brain','report'].concat(PHONG.map(d=>d.ma))),kho:()=>fitIds(['sync','backup','kho','vault','cloud']),
  lv:()=>fitIds(ROOMS.map(r=>r.id)),ai:()=>fitIds(MODELS.length?MODELS.map(m=>m.id):['cloud'])};
const homeView=()=>ZONE.all();
function entPos(id,v){const s=STAR[id];return s?v.copy(s.g.position):v.copy(HOME.tgt)}
const tmp=V(0,0,0);
function flyTo(id){if(window.hq3dBay)hq3dBay(id);if(!STAR[id])return;setZone('');entPos(id,tmp);tmp.y=1;const d=id==='kho'?72:R[id]?46:MD[id]?56:id==='brain'?62:54;camFly={pos:tmp.clone().add(DIR.clone().multiplyScalar(d)),tgt:tmp.clone()}}
const zoneBtns=Array.prototype.slice.call($('zones').querySelectorAll('[data-z]'));
let zoneNow='all';
function setZone(z){zoneNow=z;zoneBtns.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.z===z)))}
zoneBtns.forEach(b=>b.addEventListener('click',()=>{stopTour();ctl.autoRotate=false;$('btn-spin').setAttribute('aria-pressed','false');camFly=ZONE[b.dataset.z]();setZone(b.dataset.z)}));
function zoomBy(k){const d=cam.position.clone().sub(ctl.target);camFly={pos:ctl.target.clone().add(d.setLength(clamp(d.length()*k,ctl.minDistance,ctl.maxDistance))),tgt:ctl.target.clone()}}
$('btn-in').addEventListener('click',()=>zoomBy(.78));$('btn-out').addEventListener('click',()=>zoomBy(1.28));
$('btn-spin').addEventListener('click',ev=>{ctl.autoRotate=!ctl.autoRotate;camFly=null;ev.currentTarget.setAttribute('aria-pressed',String(ctl.autoRotate))});
{const b=$('btn-nen'),ten=DARK?'Đổi sang nền sáng':'Đổi sang nền tối';b.innerHTML=DARK?MAT_TROI:MAT_TRANG;b.setAttribute('aria-label',ten);b.title=ten;
  b.addEventListener('click',()=>{try{localStorage.setItem('bls-nen',DARK?'light':'dark')}catch(e){}document.documentElement.classList.add('doi-nen');setTimeout(()=>location.reload(),200)})}
const btnTour=$('btn-tour'),btnHome=$('btn-home');
let TOUR=[],tourI=0;
function tourStep(){const id=TOUR[tourI++%TOUR.length];selected=id;flyTo(id);flare(id,1.5);renderCard();setZone('')}
btnTour.addEventListener('click',()=>{
  if(tourTimer){stopTour();return}
  tourI=0;TOUR=['brain','sync','kho'].concat(ROOMS.slice(0,2).map(r=>r.id),['backup','cloud','report'].concat(PHONG.map(d=>d.ma),['vault']),MODELS.filter(m=>m.e.st==='ready').slice(0,2).map(m=>m.id));
  tourStep();tourTimer=setInterval(tourStep,6500);btnTour.setAttribute('aria-pressed','true');tourTen(btnTour,'Dừng tham quan')});
const ray=new THREE.Raycaster();let down=null;
canvas.addEventListener('pointerdown',e=>{down=[e.clientX,e.clientY];if(tourTimer)stopTour();camFly=null;setZone('')});
canvas.addEventListener('wheel',()=>{camFly=null},{passive:true});
canvas.addEventListener('pointerup',e=>{if(!down||Math.abs(e.clientX-down[0])+Math.abs(e.clientY-down[1])>6)return;down=null;
  const r=canvas.getBoundingClientRect();ray.setFromCamera({x:(e.clientX-r.left)/r.width*2-1,y:-((e.clientY-r.top)/r.height)*2+1},cam);
  const hit=ray.intersectObjects(pickables,false)[0];if(hit){const id=hit.object.userData.id;flare(id,1.5);select(id)}});
canvas.addEventListener('dblclick',()=>{if(STAR[selected])flyTo(selected)});
canvas.addEventListener('keydown',e=>{if(e.key==='Enter'&&STAR[selected])flyTo(selected);if(e.key==='Home'){camFly=homeView();setZone('all')}});
Array.prototype.forEach.call($('speed').querySelectorAll('button'),b=>b.addEventListener('click',()=>setSpeed(+b.dataset.s)));
function setSpeed(s){sim.speed=s;Array.prototype.forEach.call($('speed').querySelectorAll('button'),b=>b.setAttribute('aria-pressed',String(+b.dataset.s===s)))}
const timeIn=$('time'),timeOut=$('time-out');let sliding=false;
timeIn.addEventListener('pointerdown',()=>{sliding=true});window.addEventListener('pointerup',()=>{sliding=false});
timeIn.addEventListener('input',()=>{timeOut.textContent=fmt(+timeIn.value)});
timeIn.addEventListener('change',()=>{jumpTo(+timeIn.value);sliding=false});
$('pw-room').addEventListener('click',()=>{stopTour();doAction('build_room')});
$('pw-burst').addEventListener('click',()=>{const on=ROOMS.filter(r=>r.online),src=on.length?on:ROOMS;for(let i=0;i<8;i++)setTimeout(()=>spawnDoc(pick(src),true),i*180);log('sys','Giờ cao điểm: 8 hồ sơ cùng đổ về kho hồ sơ')});
$('pw-net').addEventListener('click',()=>netOutage());
function resize(){const w=canvas.clientWidth,h=canvas.clientHeight;if(!w||!h)return;renderer.setSize(w,h,false);cam.aspect=w/h;
  /* thẻ đang chọn nổi bên phải: dời tâm khung hình sang trái nửa bề rộng thẻ để văn phòng nằm giữa phần còn trống */
  {const cs=getComputedStyle(cardEl);padR=cs.position==='absolute'&&w>700&&cs.getPropertyValue('--bu').trim()==='1'?cardEl.offsetWidth+12:0}if(padR)cam.setViewOffset(w,h,padR/2,0,w,h);else cam.clearViewOffset();
  cam.updateProjectionMatrix();labelK=clamp(620/h,.8,1.7)*clamp(w/820,.62,1)*Math.tan(cam.fov*PI/360)/.4245;rescaleSprites();
  /* đang đứng ở một khung nhìn có tên thì khung hình đổi cỡ là lùi lại cho vừa */
  if(ready3d&&ZONE[zoneNow]&&!tourTimer){const v=ZONE[zoneNow]();if(performance.now()<camMo)camFly=v;else{camFly=null;cam.position.copy(v.pos);ctl.target.copy(v.tgt)}}}
if(window.ResizeObserver){const ro=new ResizeObserver(resize);ro.observe(view);ro.observe(canvas)}else window.addEventListener('resize',resize);
resize();
if(document.fonts&&document.fonts.ready)document.fonts.ready.then(()=>{sprites.forEach(s=>{if(s.userData.set)s.userData.set(s.userData.text)});MODELS.forEach(drawStele);drawOrg()});
hint.textContent='Kéo để xoay, cuộn để phóng. Bấm một phòng hay một bàn để xem, bấm đúp để tới gần.';

/* ================= nói chuyện với Toà Điều hành (Claude thật nếu trang được phép, không thì trả lời theo mẫu) ================= */
let sampleFn=null,sampleOff=false,toolsOK=false;const turns=[];
const askBtn=$('ask-btn'),askNote=$('ask-note');
if(window.claude&&typeof window.claude.use==='function')window.claude.use('sample').then(fn=>{if(!fn)return;sampleFn=fn;
  askNote.textContent='Claude trả lời thật, tính vào lượng dùng Claude của người xem. Số liệu là của mô phỏng.';
  if(fn.limits)fn.limits().then(l=>{toolsOK=!!(l&&l.tools)}).catch(()=>{})}).catch(()=>{});
function rules(){
  const st={gio:hhmm(),ngay:dateStr(),ho_so_hom_nay:sim.filedToday,da_doc:sim.classified,chua_vao_kho:pending(),tong_ho_so:sim.filedTotal,da_sao_luu:sim.backed,sao_luu_gan_nhat:sim.lastBackup,
    so_phong:ROOMS.length,phong_dang_mo:ROOMS.filter(r=>r.online).length,tuong_model:MODELS.map(m=>({ten:m.e.name,trang_thai:actOf(m.id)})),
    phong:ROOMS.slice(0,14).map(r=>({ten:r.e.name,mo_cua:r.online,gui_hom_nay:r.today,cho_tren_be_hac:waitAt(r)})),
    mat_mang:netDown>0,dang_hop:!!sim.standup,agent:agents.map(a=>({ten:a.e.name,id:a.id,dang_lam:actOf(a.id)}))};
  return 'Bạn là AI điều hành của "'+ORG+'", một trang mô phỏng 3D hệ thống quản lý hồ sơ nội bộ của người điều hành vẽ thành khuôn viên công ty: Toà Điều hành (bạn), Phòng Đồng Bộ (đã ngừng: hệ thống không tự lấy file, chỉ đọc bản kéo Drive), Phòng Sao Lưu (rclone), Phòng Báo Cáo (báo cáo sáng, nhắc việc), Phòng Tự Động (điều khiển ứng dụng), Phòng Bảo Mật (giữ cookie) và Cloud; kho hồ sơ là trung tâm dữ liệu ở giữa; mỗi nhân viên có một bàn trong khu làm việc; hồ sơ là gói dữ liệu bay từ bàn về kho hồ sơ, bản sao lưu bay lên Cloud; mỗi model AI là một tủ máy trong AI Lab, bấm vào đó để giao việc. Trả lời bằng tiếng Việt, tối đa 3 câu ngắn, không dùng markdown, xưng "em", gọi người hỏi là "anh chị".\n'+
    'Chỉ dùng số liệu trong TRẠNG THÁI bên dưới. Đó là số liệu mô phỏng, không phải hồ sơ thật. Từ trang này bạn không đọc được file thật trên máy host; nếu người hỏi hỏi về file thật, hãy nói rõ và bảo họ hỏi Claude trên máy host. Không bao giờ đọc hay nói nội dung cookie: cookie do phòng Bảo Mật giữ.\n'+
    (toolsOK?'Khi người hỏi ra lệnh cho công ty (họp giao ban, sao lưu, báo cáo, kiểm kê, xin cookie, gọi một agent lại, gửi hồ sơ thử, tuyển thêm một nhân viên, giả lập mất mạng), hãy gọi công cụ office_action rồi báo lại kết quả trong một câu.\n':'')+
    'TRẠNG THÁI MÔ PHỎNG: '+JSON.stringify(st)+'\n'+
    'TÌNH TRẠNG THẬT ngoài mô phỏng (ghi lúc 03:15 ngày 13/11/2026): '+ENT.filter(e=>e.st&&e.kind!=='room').map(e=>e.name+': '+ST[e.st]+'. '+e.next).join(' | ')+
    ' | Các bàn nhân viên: chỉ bàn Điều hành có thật và đã ghép máy; các nhân viên khác là người ví dụ.';
}
function localAnswer(q){
  const s=norm(q);
  if(/giao ban|goi hop|hop ngay|hop di/.test(s))return doAction('standup')+'.';
  if(/sao luu|backup/.test(s))return doAction('backup')+'.';
  if(/bao cao/.test(s))return doAction('report')+'.';
  if(/kiem ke/.test(s))return doAction('inventory')+'.';
  if(/cookie/.test(s))return doAction('cookie')+'. Em không chạm vào cookie.';
  if(/mat mang/.test(s))return doAction('net_down')+'.';
  for(const k in NAME2ID)if(k.indexOf(' ')>0&&s.indexOf(k)>=0&&/goi|soi|lai day|den day|toi day/.test(s))return callOver(NAME2ID[k])+'.';
  if(/(xay|them|mo rong|tuyen|\bke\b(?! toan))/.test(s)&&/(phong|ban|nguoi|nhan vien)/.test(s))return doAction('build_room')+'.';
  if(/gui/.test(s)&&/ho so/.test(s))return doAction('send_docs',{count:(s.match(/\d+/)||[3])[0]})+'.';
  return 'Hôm nay kho nhận '+sim.filedToday+' hồ sơ, còn '+pending()+' hồ sơ chưa vào kho, đã sao lưu '+sim.backed+'/'+sim.filedTotal+'. Công ty có '+ROOMS.length+' nhân viên, '+ROOMS.filter(r=>r.online).length+' người đang trong ca. Có thể bảo em gọi họp giao ban, sao lưu ngay, tuyển thêm một người hoặc gọi một phòng ban.';
}
async function askBrain(q,cheDo){
  if(asking)return;
  cheDo=cheDo==='tai-lieu'?'tai-lieu':'he-thong';     /* hai chế độ tách ở máy chủ: hệ thống không đọc tài liệu, tài liệu chỉ qua kho tri thức */
  asking=true;askBtn.disabled=true;addMsg('u',q);const out=addMsg('b',live?(cheDo==='tai-lieu'?'Đang tra tài liệu Drive…':'Đang xem tình trạng hệ thống…'):'Đang nghĩ…');
  flare('brain',1.5);setAct('brain',live?'Tra cứu trong kho cho người điều hành':'Nghe người điều hành dặn',8);if(live)beam('brain','kho');
  let ans;
  if(live){
    try{const r=await fetch('/api/ask',{method:'POST',headers:{'Content-Type':'application/json','X-DauNao':'1'},body:JSON.stringify({q,che_do:cheDo})});const j=await r.json();ans=j.answer||j.error||'Claude trên máy host không trả lời.'}
    catch(e){ans='Không gọi được Claude trên máy host. Kiểm tra máy chủ còn chạy không.'}
  }else if(sampleFn&&!sampleOff){
    try{
      const opts={modelTier:'quick',cache:false,onText:u=>{out.textContent=u.text;msgs.scrollTop=msgs.scrollHeight}};
      if(toolsOK)opts.tools=[{name:'office_action',
        description:'Ra lệnh cho công ty mô phỏng, trả về một câu kết quả. action: standup = họp giao ban; backup = sao lưu lên cloud; report = phòng Báo Cáo mang báo cáo tới; inventory = kiểm kê kho; cookie = phòng Bảo Mật mang cookie tới cho người điều hành; send_docs = các phòng gửi count hồ sơ thử; build_room = kê thêm một bàn cho một nhân viên mới; come = gọi và hướng camera tới phòng ban target ('+agents.map(a=>a.id).join(', ')+'); net_down = giả lập mất mạng 15 giây.',
        inputSchema:{type:'object',properties:{action:{type:'string',enum:['standup','backup','report','inventory','cookie','send_docs','build_room','come','net_down']},target:{type:'string'},count:{type:'number'}},required:['action']},
        execute:inp=>doAction(String(inp.action),{target:String(inp.target||''),count:Number(inp.count)||3})}];
      const res=await sampleFn([{role:'user',content:rules()}].concat(turns.slice(-6),[{role:'user',content:q}]),opts);
      ans=res.text;turns.push({role:'user',content:q},{role:'assistant',content:ans});
    }catch(e){
      const c=e&&e.code;
      if(['not_granted','sampling_disabled','not_declared','capability_disabled','capability_removed','session_expired'].indexOf(c)>=0){sampleOff=true;
        askNote.textContent='Trang chưa được phép gọi Claude nên câu trả lời lấy theo mẫu có sẵn. Số liệu là của mô phỏng.';ans=localAnswer(q)}
      else if(c==='rate_limited')ans='Em đang bị giới hạn lượt hỏi, thử lại sau ít phút.';
      else if(c==='refused')ans='Câu này em không trả lời được, hỏi cách khác giúp em.';
      else ans=(e&&e.text)||localAnswer(q);
    }
  }else ans=localAnswer(q);
  out.textContent=ans;msgs.scrollTop=msgs.scrollHeight;say('brain',short(ans,46),7);log('brain','Toà Điều hành trả lời người điều hành: '+short(ans,90));
  asking=false;askBtn.disabled=false;
}
