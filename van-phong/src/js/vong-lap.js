/* ================= vòng lặp ================= */
const still=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;
ready3d=true;resize();{const hv=homeView();cam.position.copy(hv.pos);ctl.target.copy(hv.tgt);
  /* mở trang: máy quay bắt đầu từ xa và lệch một góc, rồi lướt về toàn cảnh */
  if(!still&&window.gsap){cam.position.copy(hv.tgt).add(hv.pos.clone().sub(hv.tgt).applyAxisAngle(V(0,1,0),-.55).multiplyScalar(1.6));cam.lookAt(ctl.target);camFly=hv;camMo=performance.now()+2600}}
if(still&&!live){setSpeed(0);hint.textContent='Mô phỏng đang dừng. Bấm 1× để chạy.'}
if(live){
  $('console').hidden=true;const tg=$('mode-tag');tg.textContent='Trực tiếp';tg.classList.add('live');
  $('sub').textContent='Dữ liệu thật từ máy host, cập nhật mỗi 2 giây: thư mục C:\\Kho, Syncthing, Claude CLI và các phiên trong Agent Orchestrator. Mỗi thư mục trong Nhan-vien là một bàn trong khu làm việc; có thư mục mới thì công ty kê thêm một bàn. Bấm một tủ máy trong AI Lab để giao việc thật cho model đó. Phòng ban nào chưa chạy ngoài đời thật thì tắt đèn.';
  $('note').textContent='Trang này chạy trên máy host và chỉ hiện những gì đo được thật: file trong C:\\Kho, trạng thái Syncthing, phiên Claude CLI, phiên trong Agent Orchestrator. Bàn sáng đèn và có người ngồi khi máy của người đó đang kết nối Syncthing. Mỗi gói dữ liệu bay về kho hồ sơ diễn lại một file thật vừa xuất hiện hoặc vừa được sửa. Trang chỉ đọc tên file, không đọc nội dung. Các nút trong thẻ hồ sơ làm việc thật trên máy host: mở thư mục, lập báo cáo, quét lại đồng bộ, giao việc cho model. Phòng Báo Cáo tự lập báo cáo mỗi sáng 7h35.';
  askNote.textContent='Claude trên máy host trả lời thật và chỉ có quyền đọc C:\\Kho. Mỗi câu hỏi tính vào gói Ultra, thường mất 10 đến 60 giây.';
  applyLive(LIVE,true);setTimeout(poll,2000);
  if(!LIVE.tram)$('dn-link').hidden=false;      /* mật khẩu trang điều hành chỉ có trên máy host, không có trên Bàn Việc */
}
if(LOCAL){const ml=$('mode-link');ml.hidden=false;if(!live){ml.textContent='Về bản trực tiếp';ml.href='#'}
  ml.addEventListener('click',e=>{e.preventDefault();location.hash=live?'mo-phong':'';location.reload()})}
if(!live)ROOMS.forEach(r=>{if(sim.min>=r.on&&sim.min<r.off)setOnline(r,true,true)});
if(!live&&ROOMS.length>3){demoViec(ROOMS[1],'Tổng hợp công nợ tháng 10 theo từng khách',9000,24000);demoViec(ROOMS[2],'Rà hợp đồng thuê kho, đánh dấu điều khoản phạt',16000,40000);demoViec(ROOMS[3],'Soạn báo giá cho công ty Minh Long',30000,35000)}
stepSim(0);updUI();renderCard();
let last=performance.now(),uiT=0;
const tA=V(0,0,0);
let shT=0;
function loop(now){
  const rdt=Math.min((now-last)/1000,.05);last=now;RT+=rdt;const dt=rdt*sim.speed,fx=live?rdt:rdt*Math.min(sim.speed,3);
  for(let r=dt;r>1e-6;r-=.1)stepSim(Math.min(r,.1));
  tickMeteors(fx);tickFlow(fx);tickWalk(fx*(netDown>0?.3:1)||rdt*.2,RT);SCRT.offset.y+=rdt*.35;
  PLANTS.forEach((p,i)=>{p.rotation.z=Math.sin(RT*.9+i)*.03;p.rotation.x=Math.cos(RT*.7+i*2)*.025});BLINK.forEach((m,i)=>{m.visible=Math.sin(RT*(2+i%3)+i*1.9)>-.3});
  shT-=rdt;if(shT<=0&&view.offsetParent!==null){shT=.12;renderer.shadowMap.needsUpdate=true}
  const down_=netDown>0;
  for(const id in STAR){const s=STAR[id];s.flare=Math.max(0,s.flare-rdt*.9);s.k=lerp(s.k,s.kt,Math.min(1,rdt*2.5));s.born=Math.min(1,s.born+rdt*.6);
    /* đèn trạng thái đổi màu theo mức hoạt động; mỗi lần phòng có việc, một vòng màu loang ra trên sàn */
    const lit=s.k>.8?'ready':s.k>.45?'wait':'off',f=Math.min(1,s.flare);
    if(lit!==s.lit){s.lit=lit;s.core.material.color.setHex(STC[lit]);s.label.userData.dot(STC[lit]);if(s.scr&&!R[id])s.scr.color.setHex(lit==='off'?PAL.dim:s.col)}
    s.core.scale.setScalar(s.size*.19*(1+(lit==='ready'?.14*Math.sin(RT*2.4+s.ph):0)+f*.5)*s.born);
    s.halo.scale.setScalar(s.foot*(1.25-.75*f));s.halo.material.opacity=s.flare>0?Math.min(.75,s.flare*.6):0;
    if(s.orb)s.orb.scale.setScalar(.42*(1+.08*Math.sin(RT*2)+f*.35));
    /* người trong phòng: đang chạy thì gõ phím, đang chờ thì ngồi nhìn quanh, chưa có thì ghế trống; được gọi thì vẫy tay */
    if(s.P&&!R[id]){s.fig.visible=lit!=='off';if(!s.fig.visible&&s.P.tip)s.P.tip.visible=false;if(s.fig.visible){if(s.flare>1.3&&s.P.wave<=0)s.P.wave=1.6;animP(s.P,RT,lit==='off'?'idle':'type',rdt)}}
    if(s.puff)s.puff.position.y=Math.sin(RT*.7+s.ph)*.14;
    if(s.bubT>0){s.bubT-=rdt;if(s.bubT<=0)s.bub.visible=false}}
  for(const r of ROOMS){if(!r.star)continue;roomPos(r,r.star.g.position);const p=r.tether.geometry.attributes.position;p.setXYZ(0,r.star.g.position.x,FY,r.star.g.position.z);p.needsUpdate=true;
    (r.orbs||[]).forEach((o,i)=>{o.position.set(-1.5+(i%3)*.5,.46+Math.sin(RT*2.2+i*1.7)*.06,1.25+Math.floor(i/3)*.5);o.rotation.y=Math.sin(RT*.8+i*1.3)*.5;const e=Math.sin(RT*1.3+i*2.1)>.96?.15:1;o.userData.eyes[0].scale.y=o.userData.eyes[1].scale.y=.026*e});
    if(r.fig){r.fig.visible=r.online;if(!r.online&&r.P.tip)r.P.tip.visible=false;if(r.online){if(r.star.flare>1.3&&r.P.wave<=0)r.P.wave=1.6;animP(r.P,RT,'type',rdt)}r.scr.color.setHex(r.online?r.e.col:PAL.dim)}r.tether.material.color.setHex(down_?0xe5484d:ink(r.e.col).getHex());r.tether.material.opacity=down_?.6:r.online?.4+r.star.flare*.3:.1}
  for(const m of MODELS){if(!m.star)continue;m.moons.forEach((o,i)=>{const a=RT*(o.userData.busy?2.6:.5)+i*2.1,rr=1.7+i*.2;o.position.set(Math.cos(a)*rr,1.3+Math.sin(a*1.3+i)*.35,.3+Math.sin(a)*rr*.8)});
    m.panel.material.opacity=selected===m.id?1:.92}
  khoFill(live?24+(LIVE.cong_khai?0:LIVE.kho.files):40+Math.round(sim.filedTotal*.7));   /* bàn nhân viên không biết số file trong kho */
  lineBoost=Math.max(0,lineBoost-rdt*.35);bdLine.material.opacity=.26+lineBoost*.45;pointer.material.opacity=.3+lineBoost*.4;
  for(let i=beams.length-1;i>=0;i--){const b=beams[i];b.t-=rdt*.9;b.l.material.opacity=Math.max(0,b.t)*.9;const p=b.l.geometry.attributes.position,A=posOf(b.a),B_=posOf(b.b);p.setXYZ(0,A.x,A.y,A.z);p.setXYZ(1,B_.x,B_.y,B_.z);p.needsUpdate=true;
    if(b.t<=0){scene.remove(b.l);b.l.geometry.dispose();beams.splice(i,1)}}
  {const s=STAR[selected];selRing.visible=!!s;if(s){selRing.position.set(s.g.position.x,.4,s.g.position.z);selRing.scale.setScalar(s.foot*(1+Math.sin(RT*3)*.03))}}
  if(camFly){const k=Math.min(1,rdt*3.2);cam.position.lerp(camFly.pos,k);ctl.target.lerp(camFly.tgt,k);cam.lookAt(ctl.target);if(cam.position.distanceTo(camFly.pos)<.25)camFly=null}
  else{if(R[selected]&&R[selected].star&&followId===selected){tA.copy(R[selected].star.g.position).sub(ctl.target);ctl.target.add(tA);cam.position.add(tA)}ctl.update()}
  uiT+=rdt;if(uiT>.25){uiT=0;updUI()}
  if(view.offsetParent!==null)renderer.render(scene,cam);   /* trang Sơ đồ đang đóng thì không vẽ: máy host khỏi tốn sức vẽ một cảnh không ai nhìn */
  requestAnimationFrame(loop);
}
/* ---- đường việc: đưa một ga vào tầm mắt ---- */
const board=$('board');
function setTab(k){if(window.moThe)moThe('viec');const el=board.querySelector('[data-col="'+k+'"]');if(el)el.scrollIntoView({behavior:'smooth',block:'start'})}
$('attn').addEventListener('click',()=>{if(window.moThe)moThe('ops');$('desk').scrollIntoView({behavior:'smooth',block:'start'})});
/* ---- tờ báo kết quả ---- */
const toastEl=$('toast');let toastT=0;
function toast(t,bad){toastEl.textContent=t;toastEl.className='toast show'+(bad?' bad':'');clearTimeout(toastT);toastT=setTimeout(()=>{toastEl.className='toast'},5200)}
/* ---- bảng lệnh (Ctrl K): gõ là tìm, Enter là làm; "tên người: việc" là giao việc ngay ---- */
const pal=$('pal'),palIn=$('pal-in'),palLs=$('pal-ls');let palL=[],palI=0;
function palAll(){
  const L=[{t:'Tải kỹ năng lên',s:'Chọn một thư mục có file SKILL.md, thành kỹ năng chung cho cả công ty',run:()=>{select('brain',true);pickSkill('dir')}}];
  ENT.forEach(e=>{if(e.kind==='me')return;const r=R[e.id];L.push({t:'Xem '+e.name,s:e.role,run:()=>{stopTour();select(e.id,true)}});
    const acts=r?roomActs(r):(live&&LS[e.id]&&LS[e.id].off)?[]:(ACT[e.id]||[]);
    acts.forEach(a=>L.push({t:e.name+': '+a[0],s:'',run:()=>{select(e.id,false);a[1]()}}))});
  L.push({t:'Giao việc lớn cho đầu não',s:'Viết mục tiêu; đầu não chia thành từng bước cho từng người, duyệt rồi mới giao',run:()=>setCmd('giao')});
  ROOMS.forEach(r=>L.push({t:'Giao việc cho '+r.staff,s:'Mở ô giao việc với người này đã chọn sẵn',run:()=>{quickWho.value=r.id;setCmd('giao')}}));
  [['cho','Xem việc chờ nhận'],['lam','Xem việc đang làm'],['xong','Xem việc đã xong']].forEach(x=>L.push({t:x[1],s:'',run:()=>setTab(x[0])}));
  if(HOST_MOI)$('ben').querySelectorAll('[data-the]').forEach(b=>{if(!b.hidden)L.push({t:'Mở trang '+(b.querySelector('.nhan')||b).textContent.trim(),s:'',run:()=>{if(window.moThe)moThe(b.dataset.the)}})});      /* giao diện máy chủ mới: mọi trang trong thanh bên đều có trong bảng lệnh */
  L.push({t:'Toàn cảnh',s:'Đưa camera về nhìn cả văn phòng',run:()=>$('btn-home').click()},{t:'Tham quan',s:'Camera tự đi một vòng qua các phòng ban',run:()=>$('btn-tour').click()});
  return L;
}
function palDraw(){
  const q=palIn.value.trim(),i=q.indexOf(':'),w=norm(q).split(/\s+/).filter(Boolean);palL=[];
  if(i>0){const ai=norm(q.slice(0,i)),viec=q.slice(i+1).trim(),r=ROOMS.filter(r=>norm(r.staff)===ai||norm(r.staff).indexOf(ai)===0)[0];
    if(r)palL.push(viec.length>=8?{t:'Giao cho '+r.staff+': '+viec,s:'Enter để đặt việc vào hộp thư của '+r.staff,run:()=>giveStaff(r,viec)}:{t:'Giao cho '+r.staff+': …',s:'Viết rõ việc cần giao, ít nhất 8 ký tự',run:null})}
  palL=palL.concat(palAll().filter(x=>{const h=norm(x.t+' '+x.s);return w.every(k=>h.indexOf(k)>=0)})).slice(0,14);palI=Math.min(palI,Math.max(0,palL.length-1));
  palLs.innerHTML=palL.length?palL.map((x,k)=>'<li role="option" data-i="'+k+'" aria-selected="'+(k===palI)+'"><b>'+esc(x.t)+'</b>'+(x.s?'<span>'+esc(short(x.s,110))+'</span>':'')+'</li>').join(''):'<li><span>Không có lệnh nào khớp.</span></li>';
  const c=palLs.querySelector('[aria-selected="true"]');if(c&&c.scrollIntoView)c.scrollIntoView({block:'nearest'});
}
function palRun(k){const x=palL[k];if(!x||!x.run)return;pal.close();x.run()}
function palOpen(){if(tramOn||pal.open||!pal.showModal)return;palIn.value='';palI=0;pal.showModal();palDraw();palIn.focus()}
$('pal-open').addEventListener('click',palOpen);
palIn.addEventListener('input',()=>{palI=0;palDraw()});
palIn.addEventListener('keydown',ev=>{if(ev.key==='ArrowDown'||ev.key==='ArrowUp'){ev.preventDefault();palI=(palI+(ev.key==='ArrowDown'?1:palL.length-1))%Math.max(1,palL.length);palDraw()}else if(ev.key==='Enter'){ev.preventDefault();palRun(palI)}});
palLs.addEventListener('click',ev=>{const li=ev.target.closest('[data-i]');if(li)palRun(+li.dataset.i)});
pal.addEventListener('click',ev=>{if(ev.target===pal)pal.close()});
document.addEventListener('keydown',ev=>{const t=ev.target,go=t&&(/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName)||t.isContentEditable);
  if((ev.ctrlKey||ev.metaKey)&&(ev.key==='k'||ev.key==='K')){ev.preventDefault();palOpen()}else if(ev.key==='/'&&!go&&!ev.ctrlKey&&!ev.metaKey&&!ev.altKey){ev.preventDefault();palOpen()}});
