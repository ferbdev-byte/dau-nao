
/* ================= camera, bấm chọn, bàn điều khiển ================= */
let camFly=null;
const HOME={pos:V(-20,33,48),tgt:V(4,2,2)};
/* khung hình càng hẹp thì máy quay lùi ra và ngẩng cao hơn: toà ngoài rìa không bị cắt mà khuôn viên vẫn lấp đầy chiều cao */
const homeView=()=>{const t=clamp((1.5/cam.aspect-1)/.6,0,1),d=HOME.pos.clone().sub(HOME.tgt);d.set(d.x*(1-.3*t),d.y*(1+.3*t),d.z*(1-.08*t)).multiplyScalar(1+.22*t);return{pos:HOME.tgt.clone().add(d),tgt:HOME.tgt.clone()}};
function entPos(id,v){const s=STAR[id];return s?v.copy(s.g.position):v.copy(HOME.tgt)}
const tmp=V(0,0,0);
function flyTo(id){if(!STAR[id])return;entPos(id,tmp);tmp.y+=MD[id]?6:id==='brain'?7:2;const d=id==='kho'?30:R[id]?16:MD[id]?24:id==='brain'?34:26;camFly=MD[id]?{pos:V(tmp.x-d*.55,tmp.y+d*.5,tmp.z+d*.62),tgt:tmp.clone()}:{pos:V(tmp.x-d*.35,tmp.y+d*.55,tmp.z+d*.8),tgt:tmp.clone()}}
const btnTour=$('btn-tour'),btnHome=$('btn-home');
btnHome.addEventListener('click',()=>{stopTour();camFly=homeView()});
let TOUR=[],tourI=0;
function tourStep(){const id=TOUR[tourI++%TOUR.length];selected=id;flyTo(id);flare(id,1.5);renderCard()}
btnTour.addEventListener('click',()=>{
  if(tourTimer){stopTour();return}
  tourI=0;TOUR=['brain','sync','kho'].concat(ROOMS.slice(0,2).map(r=>r.id),['backup','cloud','report'].concat(PHONG.map(d=>d.ma),['vault']),MODELS.filter(m=>m.e.st==='ready').slice(0,2).map(m=>m.id));
  tourStep();tourTimer=setInterval(tourStep,6500);btnTour.setAttribute('aria-pressed','true');btnTour.textContent='Dừng tham quan'});
const ray=new THREE.Raycaster();let down=null;
canvas.addEventListener('pointerdown',e=>{down=[e.clientX,e.clientY];if(tourTimer)stopTour();camFly=null});
canvas.addEventListener('wheel',()=>{camFly=null},{passive:true});
canvas.addEventListener('pointerup',e=>{if(!down||Math.abs(e.clientX-down[0])+Math.abs(e.clientY-down[1])>6)return;down=null;
  const r=canvas.getBoundingClientRect();ray.setFromCamera({x:(e.clientX-r.left)/r.width*2-1,y:-((e.clientY-r.top)/r.height)*2+1},cam);
  const hit=ray.intersectObjects(pickables,false)[0];if(hit){const id=hit.object.userData.id;flare(id,1.5);select(id)}});
canvas.addEventListener('dblclick',()=>{if(STAR[selected])flyTo(selected)});
canvas.addEventListener('keydown',e=>{if(e.key==='Enter'&&STAR[selected])flyTo(selected);if(e.key==='Home')camFly=homeView()});
Array.prototype.forEach.call($('speed').querySelectorAll('button'),b=>b.addEventListener('click',()=>setSpeed(+b.dataset.s)));
function setSpeed(s){sim.speed=s;Array.prototype.forEach.call($('speed').querySelectorAll('button'),b=>b.setAttribute('aria-pressed',String(+b.dataset.s===s)))}
const timeIn=$('time'),timeOut=$('time-out');let sliding=false;
timeIn.addEventListener('pointerdown',()=>{sliding=true});window.addEventListener('pointerup',()=>{sliding=false});
timeIn.addEventListener('input',()=>{timeOut.textContent=fmt(+timeIn.value)});
timeIn.addEventListener('change',()=>{jumpTo(+timeIn.value);sliding=false});
$('pw-room').addEventListener('click',()=>{stopTour();doAction('build_room')});
$('pw-burst').addEventListener('click',()=>{const on=ROOMS.filter(r=>r.online),src=on.length?on:ROOMS;for(let i=0;i<8;i++)setTimeout(()=>spawnDoc(pick(src),true),i*180);log('sys','Giờ cao điểm: 8 hồ sơ cùng đổ về trung tâm dữ liệu')});
$('pw-net').addEventListener('click',()=>netOutage());
function resize(){const w=view.clientWidth,h=view.clientHeight;if(!w||!h)return;renderer.setSize(w,h,false);cam.aspect=w/h;cam.updateProjectionMatrix();
  cam.fov=w/h<1?64:46;cam.updateProjectionMatrix();labelK=clamp(600/h,1,1.7);rescaleSprites()}
if(window.ResizeObserver)new ResizeObserver(resize).observe(view);else window.addEventListener('resize',resize);
resize();
if(document.fonts&&document.fonts.ready)document.fonts.ready.then(()=>{sprites.forEach(s=>s.userData.set(s.userData.text));MODELS.forEach(drawStele);drawOrg()});
hint.textContent='Kéo để xoay, cuộn để phóng. Bấm một toà nhà, bàn hay tủ máy để xem; bấm đúp để tới gần.';

/* ================= nói chuyện với Toà Điều hành (Claude thật nếu trang được phép, không thì trả lời theo mẫu) ================= */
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
  return 'Bạn là AI điều hành của "'+ORG+'", một trang mô phỏng 3D hệ thống quản lý hồ sơ nội bộ của anh Cường vẽ thành khuôn viên công ty: Toà Điều hành (bạn), Phòng Hạ tầng mạng (Giao Liên), Phòng Vận hành (Thủ Kho), Phòng Phân tích (Thư Ký), Phòng Tự động hoá (Tay Máy), Phòng Bảo mật (Két Sắt) và Cloud; kho hồ sơ là trung tâm dữ liệu ở giữa; mỗi nhân viên có một bàn trong khu làm việc; hồ sơ là gói dữ liệu bay từ bàn về trung tâm dữ liệu, bản sao lưu bay lên Cloud; mỗi model AI là một tủ máy trong AI Lab, anh bấm vào đó để giao việc. Trả lời bằng tiếng Việt, tối đa 3 câu ngắn, không dùng markdown, xưng "em", gọi người hỏi là "anh".\n'+
    'Chỉ dùng số liệu trong TRẠNG THÁI bên dưới. Đó là số liệu mô phỏng, không phải hồ sơ thật. Từ trang này bạn không đọc được file thật trên máy host; nếu anh hỏi về file thật, hãy nói rõ và bảo anh hỏi Claude trên máy host. Không bao giờ đọc hay nói nội dung cookie: cookie do Két Sắt giữ.\n'+
    (toolsOK?'Khi anh ra lệnh cho công ty (họp giao ban, sao lưu, báo cáo, kiểm kê, xin cookie, gọi một agent lại, gửi hồ sơ thử, tuyển thêm một nhân viên, giả lập mất mạng), hãy gọi công cụ office_action rồi báo lại kết quả trong một câu.\n':'')+
    'TRẠNG THÁI MÔ PHỎNG: '+JSON.stringify(st)+'\n'+
    'TÌNH TRẠNG THẬT ngoài mô phỏng (ghi lúc 03:15 ngày 13/11/2026): '+ENT.filter(e=>e.st&&e.kind!=='room').map(e=>e.name+': '+ST[e.st]+'. '+e.next).join(' | ')+
    ' | Các bàn nhân viên: chỉ bàn của Cường có thật và đã ghép máy; các nhân viên khác là người ví dụ.';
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
  return 'Hôm nay kho nhận '+sim.filedToday+' hồ sơ, còn '+pending()+' hồ sơ chưa vào kho, đã sao lưu '+sim.backed+'/'+sim.filedTotal+'. Công ty có '+ROOMS.length+' nhân viên, '+ROOMS.filter(r=>r.online).length+' người đang trong ca. Anh có thể bảo em gọi họp giao ban, sao lưu ngay, tuyển thêm một người hoặc gọi một phòng ban.';
}
async function askBrain(q){
  if(asking)return;
  asking=true;askBtn.disabled=true;addMsg('u',q);const out=addMsg('b',live?'Đang tra cứu trong C:\\Kho…':'Đang nghĩ…');
  flare('brain',1.5);setAct('brain',live?'Tra cứu trong kho cho anh Cường':'Nghe anh Cường dặn',8);if(live)beam('brain','kho');
  let ans;
  if(live){
    try{const r=await fetch('/api/ask',{method:'POST',headers:{'Content-Type':'application/json','X-DauNao':'1'},body:JSON.stringify({q})});const j=await r.json();ans=j.answer||j.error||'Claude trên máy host không trả lời.'}
    catch(e){ans='Không gọi được Claude trên máy host. Kiểm tra máy chủ còn chạy không.'}
  }else if(sampleFn&&!sampleOff){
    try{
      const opts={modelTier:'quick',cache:false,onText:u=>{out.textContent=u.text;msgs.scrollTop=msgs.scrollHeight}};
      if(toolsOK)opts.tools=[{name:'office_action',
        description:'Ra lệnh cho công ty mô phỏng, trả về một câu kết quả. action: standup = họp giao ban; backup = sao lưu lên cloud; report = Thư Ký mang báo cáo tới; inventory = kiểm kê kho; cookie = Két Sắt mang cookie tới cho anh Cường; send_docs = các phòng gửi count hồ sơ thử; build_room = kê thêm một bàn cho một nhân viên mới; come = gọi và hướng camera tới phòng ban target ('+agents.map(a=>a.id).join(', ')+'); net_down = giả lập mất mạng 15 giây.',
        inputSchema:{type:'object',properties:{action:{type:'string',enum:['standup','backup','report','inventory','cookie','send_docs','build_room','come','net_down']},target:{type:'string'},count:{type:'number'}},required:['action']},
        execute:inp=>doAction(String(inp.action),{target:String(inp.target||''),count:Number(inp.count)||3})}];
      const res=await sampleFn([{role:'user',content:rules()}].concat(turns.slice(-6),[{role:'user',content:q}]),opts);
      ans=res.text;turns.push({role:'user',content:q},{role:'assistant',content:ans});
    }catch(e){
      const c=e&&e.code;
      if(['not_granted','sampling_disabled','not_declared','capability_disabled','capability_removed','session_expired'].indexOf(c)>=0){sampleOff=true;
        askNote.textContent='Trang chưa được phép gọi Claude nên câu trả lời lấy theo mẫu có sẵn. Số liệu là của mô phỏng.';ans=localAnswer(q)}
      else if(c==='rate_limited')ans='Em đang bị giới hạn lượt hỏi, anh thử lại sau ít phút.';
      else if(c==='refused')ans='Câu này em không trả lời được, anh hỏi cách khác giúp em.';
      else ans=(e&&e.text)||localAnswer(q);
    }
  }else ans=localAnswer(q);
  out.textContent=ans;msgs.scrollTop=msgs.scrollHeight;say('brain',short(ans,46),7);log('brain','Toà Điều hành trả lời anh Cường: '+short(ans,90));
  asking=false;askBtn.disabled=false;
}
$('ask').addEventListener('submit',e=>{e.preventDefault();const q=askIn.value.trim();if(!q){askErr.hidden=false;return}if(asking)return;askErr.hidden=true;askIn.value='';askBrain(q)});
askIn.addEventListener('input',()=>{askErr.hidden=true});
