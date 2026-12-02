function main(LIVE,LOCAL){
'use strict';
const live=!!LIVE;
/* B38: giao diện máy chủ mới (bản đồ công ty, DNA) bật cho cả máy chủ khi đổi thành true; ?ban-do=1 xem thử trước khi bật. Cờ chỉ để phát hành
   từng bước: bật rồi thì gỡ hẳn màn cũ và xoá cờ, không có đường quay về giao diện cũ */
const GIAO_DIEN_HOST_MOI=false,HOST_MOI=GIAO_DIEN_HOST_MOI||/[?&]ban-do=1(&|$)/.test(location.search);
/* tên là thứ hiển thị, máy chủ gửi về: org là tên đầy đủ của công ty, name là tên gọi gọn. Không viết cứng tên ở chỗ nào khác */
const gon=t=>t.replace(/^\s*c[oô]ng\s*ty\s+/i,'')||t;
let ORG=(live&&LIVE.org)||'Công Ty Bảo Long Scrap',SYS=(live&&LIVE.name)||gon(ORG);
const $=id=>document.getElementById(id);
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const rnd=(a,b)=>a+Math.random()*(b-a),pick=a=>a[Math.floor(Math.random()*a.length)];
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v)),lerp=(a,b,t)=>a+(b-a)*t;
const sstep=(a,b,x)=>{const t=clamp((x-a)/(b-a),0,1);return t*t*(3-2*t)};
const PI=Math.PI,p2=n=>String(n).padStart(2,'0'),hex=c=>'#'+('000000'+c.toString(16)).slice(-6);
const short=(s,n)=>s.length>n?s.slice(0,n-1)+'…':s;
const norm=s=>String(s).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/đ/g,'d').trim();
const fmtB=n=>n>=1073741824?(n/1073741824).toFixed(n>=107374182400?0:1)+' GB':n>=1048576?(n/1048576).toFixed(1)+' MB':n>=1024?Math.round(n/1024)+' KB':n+' B';
const ago=t=>{const s=Date.now()/1000-t;return s<90?'vừa xong':s<3600?Math.round(s/60)+' phút trước':s<86400?Math.round(s/3600)+' giờ trước':Math.round(s/86400)+' ngày trước'};
const tstr=t=>{const d=new Date(t*1000);return p2(d.getHours())+':'+p2(d.getMinutes())};
const hsl=(h,s,l)=>{const f=n=>{const k=(n+h*12)%12,a=s*Math.min(l,1-l);return Math.round(255*(l-a*Math.max(-1,Math.min(k-3,9-k,1))))};return f(0)<<16|f(8)<<8|f(4)};

/* ================= dữ liệu ================= */
const ST={ready:'Đang chạy',wait:'Chờ một bước',off:'Chưa cài',an:'Không chia sẻ',kr:'Không rõ',mat:'Mất kết nối'};   /* an, kr, mat: bàn nhân viên (bản 59) */
/* phòng ban là mô-đun: bản trực tiếp nhận danh sách từ máy host (s.phong), bản mô phỏng dùng hai phòng mẫu.
   Trang không biết gì riêng về từng phòng: toà nhà, thẻ, nút bấm và dòng nhật ký đều dựng từ danh sách này */
const CO_SAN={me:1,brain:1,sync:1,backup:1,report:1,vault:1,cloud:1,kho:1,sys:1};
const phongLoc=ds=>(Array.isArray(ds)?ds:[]).filter((d,i,a)=>d&&/^[a-z][a-z0-9-]{1,23}$/.test(d.ma)&&!CO_SAN[d.ma]&&d.ten&&a.findIndex(x=>x&&x.ma===d.ma)===i).slice(0,8);
const PHONG=phongLoc(live?LIVE.phong:[
 {ma:'ketoan',ten:'Kế Toán',vai_tro:'Phòng Kế toán: sổ sách, thu chi và công nợ nằm trên hệ thống kế toán riêng của công ty',mau:'#e3a008',noi:'report',st:'ready',
  detail:'Đã nối ngày 13/11/2026: trung tâm hỏi thăm trang web và máy chủ kế toán 5 phút một lần, cả hai đang trả lời. Chưa đếm được việc đang chờ: còn chờ cổng đếm bên hệ thống kế toán và khoá đọc do người điều hành đặt. Số tiền và nội dung sổ sách ở lại bên đó.'},
 {ma:'screen',ten:'Tự Động',vai_tro:'Phòng Tự Động: đọc và bấm ứng dụng trên máy host',mau:'#a98bff',noi:'brain',st:'ready',
  detail:'Đã cài agent-desktop trên máy host ngày 13/11/2026: đọc và bấm ứng dụng qua cây trợ năng của Windows. Đã dùng để tự đọc lại trang điều hành. Chỉ phiên do người điều hành giao việc mới được dùng.'}]);
const PHONG_KEY=PHONG.map(d=>d.ma).join();
const ENT=[
 {id:'me',kind:'me',name:'Người điều hành',role:'Người giao việc và duyệt việc trên trang này',col:0xd1497a},
 {id:'brain',kind:'agent',name:SYS,role:'Toà Điều hành: Claude Ultra điều phối cả công ty và đọc hồ sơ',st:'ready',col:0xffa24a,
  next:'Claude đã cài và đăng nhập trên máy host. Khung chat ở bản trực tiếp chỉ có quyền đọc, và chỉ trong kho.'},
 {id:'sync',kind:'agent',name:'Đồng Bộ',role:'Phòng Đồng Bộ: Syncthing đưa hồ sơ từ bàn nhân viên về trung tâm dữ liệu',st:'ready',col:0x5a9cff,
  next:'Syncthing chạy trên máy host và đã ghép máy đầu tiên, là máy làm việc của người điều hành.'},
 {id:'backup',kind:'agent',name:'Sao Lưu',role:'Phòng Sao Lưu: rclone đẩy bản sao lưu lên Cloud',st:'wait',col:0x4fd0d8,
  next:'rclone đã cài, máy chủ tự sao lưu lúc 22h. Chưa có nơi nhận: chưa nối cloud, chưa cắm ổ ngoài.'},
 {id:'report',kind:'agent',name:'Báo Cáo',role:'Phòng Báo Cáo: báo cáo 7h35 và nhắc việc 17h',st:'ready',col:0x6fe0a0,
  next:'Máy chủ tự lập báo cáo sau 7h35 mỗi sáng vào _DAU-NAO\\Bao-cao và nhắc việc lúc 17h.'},
].concat(PHONG.map(d=>({id:d.ma,kind:'agent',dept:true,name:String(d.ten),role:String(d.vai_tro||''),st:d.st==='ready'||d.st==='wait'?d.st:'off',
  col:/^#[0-9a-f]{6}$/i.test(d.mau||'')?parseInt(d.mau.slice(1),16):0x8899aa,noi:d.noi,next:String(d.detail||'')})),[
 {id:'vault',kind:'agent',name:'Bảo Mật',role:'Phòng Bảo Mật: Bitwarden giữ cookie, Toà Điều hành không được đọc',st:'off',col:0xc9d2e4,
  next:'Chưa cài. Cho Claude biết cookie là của loại tài khoản nào.'},
 {id:'cloud',kind:'agent',name:'Cloud',role:'Hạ tầng đám mây thuê ngoài: nơi nhận bản sao lưu',st:'off',col:0xe6ecff,
  next:'Chưa nối cloud nào.'},
 {id:'kho',kind:'place',name:'Kho C:\\Kho',role:'Kho hồ sơ ở giữa tầng: mọi hồ sơ đổ về đây',st:'ready',col:0x8fd3ff,
  next:'Đã có trên máy host, đang nhận file từ máy làm việc của người điều hành. Chưa có bản sao lưu.'}
]);
if(live){ST.wait='Đang chờ';ENT.forEach(e=>{if(e.st){e.st='wait';e.next='Đang lấy trạng thái từ máy host…'}})}
const E={};ENT.forEach(e=>E[e.id]=e);
const DAYS=['Chủ Nhật','Thứ Hai','Thứ Ba','Thứ Tư','Thứ Năm','Thứ Sáu','Thứ Bảy'];
const sim={min:440,date:new Date(2026,10,12),speed:1,filedToday:0,filedTotal:128,backed:128,classified:0,
  hourly:new Array(24).fill(0),yest:{n:31,top:'A 12, B 9, C 6'},lastBackup:'22:00',seq:14,standup:null};
const fmt=m=>p2(Math.floor(m/60)%24)+':'+p2(Math.floor(m%60));
const hhmm=()=>fmt(sim.min);
const dateStr=()=>DAYS[sim.date.getDay()]+' '+sim.date.getDate()+'/'+(sim.date.getMonth()+1);

/* ================= giao diện ================= */
let selected='brain',followId=null,focusId=null,mode='orbit',tourTimer=null,ready3d=false;
const card=$('card'),logEl=$('log'),actText={me:'Đang đứng xem'},rosterAct={},rosterPill={},rosterBtn={},LS={},ACT={};
/* sơ đồ công ty xếp theo khu của văn phòng: điều hành, kho và hạ tầng, khu làm việc, AI Lab */
const RG_KHO={sync:1,backup:1,kho:1,vault:1,cloud:1},rgOf=e=>$(e.kind==='room'?'r-lv':e.kind==='model'?'r-ai':RG_KHO[e.id]?'r-kho':'r-dh');
const actOf=id=>actText[id]||'Đang chờ';
let roomActs=()=>[];
/* danh sách dài trong thẻ thì gập lại, chỉ để một dòng đếm; thẻ vẽ lại vẫn nhớ cái nào đang mở */
const OPEN={};
const fold=(key,n)=>'<details class="fold" data-o="'+key+'"'+(OPEN[key]?' open':'')+'><summary><b>'+n+'</b> kỹ năng</summary>';
/* một kỹ năng: câu đầu của mô tả làm tên gọi cho người đọc; bấm để mở tên thư mục và phần "dùng khi nào" */
function skItem(k,them){
  const d=String(k.desc||'').trim(),i=d.search(/[.!?](\s|$)/),ten=i>8?d.slice(0,i):d,con=i>8?d.slice(i+1).trim():'',n=String(k.name||'?'),key='sk:'+n;
  return'<li><details data-o="'+esc(key)+'"'+(OPEN[key]?' open':'')+'><summary><i data-c="'+(n.charCodeAt(0)+n.length)%4+'">'+esc(n.charAt(0).toUpperCase())+'</i><b>'+esc(ten||n)+'</b></summary>'
    +'<p><code>'+esc(n)+'</code>'+(con?' '+esc(/[.!?…]$/.test(con)?con:con+'…'):d?'':' Chưa có mô tả.')+'</p>'+(them||'')+'</details></li>'}
function renderCard(){
  const e=E[selected],r=R[e.id];
  const acts=!ready3d?[]:r?roomActs(r):(live&&LS[e.id]&&LS[e.id].off)?[]:(ACT[e.id]||[]);
  const tin0=$('task-in')||$('assign-in'),keep=tin0&&card.dataset.for===e.id?tin0.value:'';card.dataset.for=e.id;
  let h='<div class="chead"><div><h2>'+(e.kind==='model'&&LINH[e.id.slice(2)]?'<i class="lvh">'+LINH[e.id.slice(2)]+'</i>':'<i style="background:'+hex(e.col)+'"></i>')+esc(e.name)+'</h2><p class="role">'+esc(e.role)+'</p></div>'+
    '<div class="cnut">'+(e.kind==='room'&&ready3d?'<button type="button" class="btn" id="btn-follow" aria-pressed="'+(followId===e.id)+'">Theo dõi</button>':'')+'<button type="button" class="thu" id="card-mo" aria-expanded="'+card.classList.contains('mo')+'" aria-label="Mở hoặc thu gọn thẻ" title="Mở hoặc thu gọn thẻ"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M4 6l4 4 4-4"/></svg></button></div></div>'+
    '<div><p class="lbl">'+(live?'Đang làm':'Đang làm trong mô phỏng')+'</p><p id="card-act">'+esc(actOf(e.id))+'</p></div>';
  if(acts.length)h+='<div class="thao"><p class="lbl">'+(r||e.id==='cloud'?'Thao tác':'Giao việc')+'</p><div class="acts">'+acts.map((a,i)=>'<button type="button" class="btn" data-act="'+i+'">'+esc(a[0])+'</button>').join('')+'</div></div>';
  if(e.kind==='model'){const m=MD[e.id];
    h+='<div><p class="lbl">Phiên làm việc</p>'+(m.sessions.length?'<ul class="sess">'+m.sessions.slice(0,5).map(x=>'<li><b>'+esc(short(x.name||x.id,44))+'</b><span>'+esc(sessText(x))+'</span></li>').join('')+'</ul>':'<p>Chưa có phiên nào.</p>')+'</div>';
    const pj=PJ();if(pj.length&&!pj.some(p=>p.id===m.proj))m.proj=(pj.find(p=>p.id===PJ0())||pj[0]).id;
    if(m.auth==='authorized'&&ready3d)h+='<form class="ask'+(pj.length>1?' quick':'')+'" id="task" novalidate>'+(pj.length>1?'<label class="vh" for="task-pj">Dự án</label><select id="task-pj">'+pj.map(p=>'<option value="'+esc(p.id)+'"'+(p.id===m.proj?' selected':'')+'>Dự án: '+esc(p.name)+'</option>').join('')+'</select>':'')+'<input type="text" id="task-in" maxlength="2000" autocomplete="off" placeholder="Việc cần giao cho '+esc(e.name)+'" aria-label="Việc giao cho '+esc(e.name)+'"><button type="submit" class="btn" id="task-btn">Giao việc</button></form><p class="fine" id="task-note">'+esc(m.note||TASKNOTE)+'</p>'}
  if(r&&ready3d&&r.an)h+='<div><p class="lbl">Bàn này</p><p class="fine">Máy chủ chỉ cho các bàn biết bàn này có đang kết nối không, Bàn Việc có đang mở không, và bao nhiêu trợ lý đang làm việc. File, việc và tên máy của bàn khác không chia sẻ.</p></div>';
  else if(r&&ready3d){const ag=r.agents||[];
    h+='<div><p class="lbl">Claude của người này</p>'+(ag.length?'<ul class="sess">'+ag.slice(0,6).map(x=>'<li><b>'+esc(x.name)+(x.vai?' · vai '+esc(x.vai):'')+(x.nguon&&x.nguon!=='claude'?' · '+esc(x.nguon):'')+'</b>'+(x.ky_nang&&x.ky_nang.length?'<span>Kỹ năng: '+esc(x.ky_nang.join(', '))+'</span>':'')+'<span>'+esc((x.active?'Đang làm: ':'Lần cuối: ')+short(x.viec||'không ghi việc',70))+'</span></li>').join('')+'</ul>':'<p>Chưa có Claude nào báo về.</p>')+
      '<p class="fine">Việc: '+(r.inbox||0)+' chờ, '+(r.doing||0)+' đang làm, '+(r.done||0)+' đã xong</p></div>'+
      '<form class="ask" id="assign" novalidate><input type="text" id="assign-in" maxlength="600" autocomplete="off" placeholder="Việc giao cho '+esc(r.staff)+'" aria-label="Việc giao cho '+esc(r.staff)+'"><button type="submit" class="btn">Giao việc</button></form><p class="fine" id="assign-note">'+esc(r.note||ASSIGNNOTE)+'</p>';
    const sk=r.skills||[];
    h+='<div><p class="lbl">Kỹ năng của người này</p>'+(sk.length?fold('sk-rieng',sk.length)+'<ul class="sk skl">'+sk.slice(0,8).map((k,i)=>skItem(k,(k.chay?'<p>Có '+k.chay+' file chạy được, không được chép sang phần chung.</p>':'')+'<button type="button" class="btn" data-skill="'+i+'">'+(k.chung?'Cập nhật bản chung':'Đưa thành kỹ năng chung')+'</button>')).join('')+'</ul></details>'
      :'<p class="fine">Chưa có kỹ năng nào. Người này bỏ thư mục kỹ năng (có file SKILL.md) vào _ky-nang trong thư mục làm việc của mình thì kỹ năng tự hiện ở đây.</p>')+(r.sknote?'<p class="fine">'+esc(r.sknote)+'</p>':'')+'</div>'}
  if(e.id==='brain'&&ready3d){const sk=SKC();
    h+='<div><p class="lbl">Kỹ năng chung của công ty</p>'+(sk.length?fold('sk-chung',sk.length)+'<ul class="sk">'+sk.slice(0,10).map(k=>skItem(k,'')).join('')+'</ul></details>'
      :'<p class="fine">Chưa có. Tải một kỹ năng lên, hoặc mở thẻ của một người rồi bấm “Đưa thành kỹ năng chung”.</p>')
      +'<div class="acts up"><button type="button" class="btn go" data-up="dir">Tải thư mục kỹ năng lên</button><button type="button" class="btn" data-up="files">Chọn file SKILL.md</button></div>'
      +'<p class="fine">Một kỹ năng là một thư mục có file SKILL.md. Chỉ nhận file chữ (.md, .txt, .csv); kỹ năng tải lên thành kỹ năng chung cho cả công ty.'+(skNote?' <b>'+esc(skNote)+'</b>':'')+'</p></div>'}
  if(e.kind==='me')h+='';
  else h+='<div class="real"><p class="lbl">'+(live?'Trạng thái trực tiếp':'Ngoài đời thật')+'</p><span class="pill '+e.st+'">'+esc(e.stt||ST[e.st])+'</span><p id="card-real">'+esc(e.next)+'</p></div>';
  card.innerHTML=h;
  const tp=$('task-pj');if(tp)tp.addEventListener('change',()=>{MD[e.id].proj=tp.value});
  const tf=$('task');if(tf){const ti=$('task-in');ti.value=keep;tf.addEventListener('submit',ev=>{ev.preventDefault();const t=ti.value.trim();if(t.length<8){$('task-note').textContent='Viết rõ việc cần giao, ít nhất 8 ký tự.';return}ti.value='';giveTask(MD[e.id],t)})}
  const af=$('assign');if(af){const ai=$('assign-in');ai.value=keep;af.addEventListener('submit',ev=>{ev.preventDefault();const t=ai.value.trim();if(t.length<8){$('assign-note').textContent='Viết rõ việc cần giao, ít nhất 8 ký tự.';return}ai.value='';giveStaff(R[e.id],t)})}
  Array.prototype.forEach.call(card.querySelectorAll('[data-up]'),b=>b.addEventListener('click',()=>pickSkill(b.dataset.up)));
  Array.prototype.forEach.call(card.querySelectorAll('[data-skill]'),b=>b.addEventListener('click',()=>shareSkill(r,(r.skills||[])[+b.dataset.skill])));
  {const cm=$('card-mo');if(cm)cm.addEventListener('click',()=>cardMo(!card.classList.contains('mo')))}
  const f=$('btn-follow');
  if(f)f.addEventListener('click',()=>{stopTour();followId=followId===e.id?null:e.id;if(followId)flyTo(e.id);f.setAttribute('aria-pressed',String(followId===e.id))});
  Array.prototype.forEach.call(card.querySelectorAll('[data-act]'),b=>b.addEventListener('click',()=>acts[+b.dataset.act][1]()));
  Array.prototype.forEach.call(card.querySelectorAll('details[data-o]'),d=>d.addEventListener('toggle',()=>{OPEN[d.dataset.o]=d.open}));
  for(const k in rosterBtn)rosterBtn[k].setAttribute('aria-pressed',String(k===selected));
}
/* linh vật của từng AI trong AI Lab. Tự vẽ, không dùng logo của hãng nào: nhận ra nhờ màu và một nét riêng.
   Claude Code là gương mặt cam nằm giữa hai dấu ngoặc nhọn; Codex là một cửa sổ dòng lệnh xanh có dấu nhắc; Agy (Antigravity) lơ lửng trên bóng của mình giữa ba quả bóng màu; Gemini là hai anh em sinh đôi */
const LINH={'claude-code':'<svg xmlns="http://www.w3.org/2000/svg" class="lv" viewBox="0 0 40 40" aria-hidden="true"><rect width="40" height="40" rx="12" fill="#fbe9dc"/><path d="M12.5 9.5c-3.2 0-3.6 2.2-3.6 4.6s-.6 4.3-2.9 5.9c2.3 1.6 2.9 3.5 2.9 5.9s.4 4.6 3.6 4.6M27.5 9.5c3.2 0 3.6 2.2 3.6 4.6s.6 4.3 2.9 5.9c-2.3 1.6-2.9 3.5-2.9 5.9s-.4 4.6-3.6 4.6" fill="none" stroke="#b9541a" stroke-width="2.4" stroke-linecap="round"/><rect x="12.5" y="12" width="15" height="16" rx="7" fill="#e2762a"/><circle cx="17.2" cy="19" r="1.7" fill="#fff"/><circle cx="22.8" cy="19" r="1.7" fill="#fff"/><rect class="nhay" x="18.4" y="23" width="3.2" height="1.8" rx=".9" fill="#fff"/></svg>',
 codex:'<svg xmlns="http://www.w3.org/2000/svg" class="lv" viewBox="0 0 40 40" aria-hidden="true"><rect width="40" height="40" rx="12" fill="#0e2a23"/><rect x="6.5" y="9" width="27" height="22" rx="5.5" fill="#19b58c"/><path d="M6.5 15h27" stroke="#0e2a23" stroke-width="1.3"/><circle cx="10.6" cy="12" r="1.05" fill="#0e2a23"/><circle cx="14" cy="12" r="1.05" fill="#0e2a23"/><path d="M12.5 19.5l4.2 3.3-4.2 3.3" fill="none" stroke="#fff" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/><rect class="nhay" x="19.5" y="24.6" width="8.5" height="2.5" rx="1.25" fill="#fff"/></svg>',
 agy:'<svg xmlns="http://www.w3.org/2000/svg" class="lv" viewBox="0 0 40 40" aria-hidden="true"><rect width="40" height="40" rx="12" fill="#e6effe"/><ellipse class="bong" cx="20" cy="33.6" rx="7.5" ry="1.7" fill="#2b6fe0" opacity=".28"/><g class="lo"><rect x="11.5" y="11.5" width="17" height="15" rx="7.5" fill="#2b6fe0"/><circle cx="17" cy="18.4" r="1.8" fill="#fff"/><circle cx="23" cy="18.4" r="1.8" fill="#fff"/><path d="M17.6 22.3q2.4 1.7 4.8 0" fill="none" stroke="#fff" stroke-width="1.5" stroke-linecap="round"/></g><circle class="b1" cx="8" cy="11" r="2.4" fill="#ea4335"/><circle class="b2" cx="31.5" cy="8.5" r="2.4" fill="#fbbc04"/><circle class="b3" cx="33" cy="23.5" r="2.4" fill="#34a853"/></svg>',
 gemini:'<svg xmlns="http://www.w3.org/2000/svg" class="lv" viewBox="0 0 40 40" aria-hidden="true"><rect width="40" height="40" rx="12" fill="#efeafd"/><g class="doi1"><circle cx="14.5" cy="20.5" r="9" fill="#7a5cd6"/><circle cx="11.8" cy="19.4" r="1.4" fill="#fff"/><circle cx="16.4" cy="19.4" r="1.4" fill="#fff"/><path d="M12 23.2q2.1 1.5 4.2 0" fill="none" stroke="#fff" stroke-width="1.3" stroke-linecap="round"/></g><g class="doi2"><circle cx="25.5" cy="20.5" r="9" fill="#3f86ee" fill-opacity=".93"/><circle cx="23.6" cy="19.4" r="1.4" fill="#fff"/><circle cx="28.2" cy="19.4" r="1.4" fill="#fff"/><path d="M23.8 23.2q2.1 1.5 4.2 0" fill="none" stroke="#fff" stroke-width="1.3" stroke-linecap="round"/></g></svg>'};
/* thẻ đang chọn mặc định thu gọn còn tên và việc đang làm; mở ra thì cao dần tới đủ nội dung */
function cardMo(mo){
  if(card.classList.contains('mo')===mo)return;const h0=card.offsetHeight;card.classList.toggle('mo',mo);const b=$('card-mo');if(b)b.setAttribute('aria-expanded',String(mo));
  if(window.gsap&&!matchMedia('(prefers-reduced-motion:reduce)').matches&&getComputedStyle(card).position==='absolute'){const h1=card.offsetHeight;gsap.fromTo(card,{height:h0},{height:h1,duration:.55,ease:'expo.out',clearProps:'height',overwrite:true})}}
const tourTen=(b,t)=>{const s=b.querySelector('span');if(s)s.textContent=t;else b.textContent=t};
/* hình trong sơ đồ: người, kệ hồ sơ, đám mây. Vẽ bằng SVG để từng phần cử động được khi rê chuột tới */
const HINH_NGUOI='<svg class="hng" viewBox="0 0 40 40" aria-hidden="true"><ellipse class="than" cx="20" cy="40" rx="15" ry="12"/><g class="tay"><g class="vay"><path d="M30.4 32c1.7-3 2.1-6.6 1.2-9.8"/><circle cx="31.5" cy="20.4" r="2.8"/></g></g><g class="dau"><circle cx="20" cy="14.8" r="7.7"/><g class="mat"><circle cx="17.3" cy="14.3" r="1.05"/><circle cx="22.7" cy="14.3" r="1.05"/></g><path class="mieng" d="M17.2 17.5q2.8 2.4 5.6 0"/></g></svg>',
  HINH_KHO='<svg class="hke" viewBox="0 0 40 40" aria-hidden="true">'+['#1f4fd8','#e3a008','#1fa463','#d1497a','#7a5af5'].map((m,i)=>'<rect class="gay" style="--i:'+i+'" x="'+(8+i*5.04)+'" y="10" width="3.84" height="20" rx=".9" fill="'+m+'"/>').join('')+'</svg>',
  HINH_MAY='<svg class="hmay" viewBox="0 0 40 40" aria-hidden="true"><g class="m2"><circle cx="30.5" cy="12.5" r="3.4"/><circle cx="34" cy="14" r="2.6"/><rect x="30" y="13" width="5" height="3.6" rx="1.8"/></g><g class="m1"><circle cx="15.2" cy="22.4" r="6"/><circle cx="24" cy="18.4" r="7.4"/><circle cx="28" cy="24" r="5.9"/><rect x="15" y="21.6" width="13.4" height="6.8" rx="3.4"/></g><path class="len" d="M21.6 27.4v-7.2m-3 3l3-3 3 3"/></svg>';
function addRoster(e){
  if(e.kind==='me')return;
  const b=document.createElement('button');b.type='button';b.id='agent-'+e.id;b.dataset.id=e.id;
  /* mỗi mục là một thẻ tên: hình đại diện vẽ bằng màu của chính người hay phòng đó, vòng quanh hình là trạng thái */
  b.dataset.k=e.id==='cloud'?'cloud':e.kind;
  const k=b.dataset.k,hinh=k==='model'?(LINH[e.id.slice(2)]||''):k==='place'?HINH_KHO:k==='cloud'?HINH_MAY:HINH_NGUOI;b.style.setProperty('--c',hex(e.col));
  b.innerHTML='<i class="av'+(k==='model'?'':' co')+'" style="--c:'+hex(e.col)+'">'+hinh+'</i><span class="tip"><span class="n">'+esc(e.name)+'</span><span class="a">Đang chờ</span>'+(e.st?'<span class="pill '+e.st+'">'+ST[e.st]+'</span>':'')+'</span>';b.setAttribute('aria-label',e.name);
  {const tp=b.lastChild;rosterAct[e.id]=tp.children[1];rosterPill[e.id]=tp.children[2]||null;rosterBtn[e.id]=b}
  b.addEventListener('click',()=>{stopTour();select(e.id,true)});rgOf(e).appendChild(b);
}
ENT.forEach(addRoster);
/* thẻ ra lệnh có hai việc: giao việc cho một người, hoặc hỏi Toà Điều hành */
/* đưa mắt tới đúng chỗ trên bàn lệnh: câu trả lời, các việc lớn, hoặc tờ phiếu để viết */
function setCmd(m){if(window.moThe)moThe('viec');if(m==='giao')datKieu('giao');const el=m==='kh'&&!$('lon').hidden?$('lon'):m==='hoi'&&!$('dap').hidden?$('dap'):$('lenh');el.scrollIntoView({behavior:'smooth',block:'nearest'});if(el.id==='lenh')$('lenh-in').focus({preventScroll:true})}
function select(id,focus){if(selected===id&&!focus)return;selected=id;if(window.hq3dChon)hq3dChon(id);if(followId&&followId!==id)followId=null;if(focus&&ready3d)flyTo(id);renderCard();cardMo(true);
  /* thẻ nằm trên văn phòng ở đầu trang: chọn từ danh sách bên dưới thì cuộn lên cho thấy thẻ */
  if(focus){const r=card.getBoundingClientRect();if(r.bottom<60||r.top>innerHeight-60)card.scrollIntoView({behavior:'smooth',block:'center'})}}
/* dòng nhật ký viết cho người đọc: bỏ phần kỹ thuật, và chuyện lặp lại liền nhau thì gộp thành một dòng có số lần */
function logText(t){
  let m=/^Lệnh từ trang: [\w-]+ → (.+)$/.exec(t);if(m)return m[1];
  m=/^(.+?) · “(.+?)”: (.+)$/.exec(t);if(m)return m[1]+' ('+m[2]+') '+m[3];
  m=/^AI Lab: (.+?) mở phiên “(.+?)”$/.exec(t);if(m)return m[1]+' bắt đầu việc “'+m[2]+'”';
  m=/^Có báo cáo mới trong .+?: (.+)$/.exec(t);if(m)return 'Có báo cáo mới: '+m[1];
  return t}
function log(who,text,time){
  text=logText(String(text));const e=E[who],top=logEl.firstChild;
  if(top&&top.dataset.t===text){const n=(+top.dataset.n||1)+1;top.dataset.n=n;top.querySelector('time').textContent=time||hhmm();top.querySelector('em').textContent='×'+n;return}
  const li=document.createElement('li');li.dataset.t=text;li.dataset.n=1;
  try{li.dataset.l=/mất kết nối|lỗi|thất bại|quá hạn/i.test(text)?'canh':/drive/i.test(text)?'drive':who==='brain'||/claude|trợ lý|agent/i.test(text)?'agent':R[who]?'ban':'he'}catch(e){}      /* loại nguồn của dòng: khung mới của trang máy chủ vẽ nút dòng thời gian theo loại này */
  li.innerHTML='<time>'+(time||hhmm())+'</time><span class="dot" style="background:'+(e?hex(e.col):'#8a8f86')+'"></span><span>'+esc(text)+' <em></em></span>';
  logEl.insertBefore(li,logEl.firstChild);
  while(logEl.children.length>60)logEl.removeChild(logEl.lastChild);
}
function stopTour(){if(!tourTimer)return;clearInterval(tourTimer);tourTimer=null;const b=$('btn-tour');b.setAttribute('aria-pressed','false');tourTen(b,'Tham quan');renderCard()}
const msgs=$('msgs');
function addMsg(cls,text){if(cls==='u')$('dap').hidden=false;const p=document.createElement('p');p.className=cls;p.textContent=text;msgs.appendChild(p);msgs.scrollTop=msgs.scrollHeight;return p}

/* ---- phòng riêng: mỗi người một phòng, thêm người là thêm phòng ---- */
const ROOMS=[],R={};
/* kỹ năng mẫu cho bản mô phỏng: [tên, mô tả, đã là kỹ năng chung] */
const DEMO_SK=[[['bao-gia','Cách soạn báo giá sắt vụn theo mẫu của công ty',1],['hop-dong-mua-ban','Soạn hợp đồng mua bán phế liệu, kiểm đủ điều khoản thanh toán']],[['doi-chieu-cong-no','Đối chiếu công nợ theo từng khách, đánh dấu khoản quá hạn']],[],[['bien-ban-can','Lập biên bản cân hàng từ phiếu cân']]];
const SKC=()=>live?(LIVE.skills||[]):ROOMS.reduce((a,r)=>a.concat((r.skills||[]).filter(k=>k.chung&&!a.some(x=>x.name===k.name))),[]);
const CITY=['Hà Nội','TP.HCM','Đà Nẵng','Cần Thơ','Hải Phòng','Huế','Nha Trang','Biên Hòa','Vũng Tàu','Quy Nhơn','Vinh','Đà Lạt','Thái Nguyên','Buôn Ma Thuột'];
function mkRoomEnt(d){
  const i=ROOMS.length,id='r'+i,own=!!d.owner;
  const e={id,kind:'room',name:'Bàn '+d.name,col:own?0xd1497a:hsl((.09+i*.618034)%1,.6,.5),st:live?'wait':own?'ready':'off',
    role:live?'Bàn trong khu làm việc, thư mục Nhan-vien\\'+d.name:own?'Bàn của người điều hành':'Bàn của nhân viên '+d.name+', làm từ xa ở '+d.city+', dùng Claude Pro',
    next:live?'Đang lấy trạng thái từ máy host…':own?'Đã ghép với máy host tối 12/11/2026.':'Người ví dụ. Gửi họ file hướng dẫn kết nối, họ thêm HOST, rồi duyệt ở máy host.'};
  ENT.push(e);E[id]=e;
  const r={e,i,id,owner:own,staff:d.name,short:own&&!live?'Máy điều hành':d.name,tag:short(d.name,14),
    docs:[],queue:[],jobs:[],online:false,pulse:0,sendT:0,spT:0,today:0,
    on:own?420:468+(i*7)%26,off:own?1380:1038+(i*11)%28};
  if(!live)r.skills=(DEMO_SK[i]||[]).map(k=>({name:k[0],desc:k[1],chung:!!k[2],chay:0}));
  ROOMS.push(r);R[id]=r;addRoster(e);return r;
}
function nextStaff(){const k=ROOMS.filter(r=>!r.owner).length;return{name:k<26?String.fromCharCode(65+k):'N'+(k+1),city:CITY[k%CITY.length]}}
if(live)LIVE.staff.forEach(s=>mkRoomEnt({name:s.name,owner:false}));
else{mkRoomEnt({name:'Điều hành',owner:true});for(let i=0;i<4;i++)mkRoomEnt(nextStaff())}
const ownerOf=Object.create(null);ROOMS.forEach(r=>{ownerOf[r.staff]=r});

/* ---- AI Lab: mỗi model AI một tủ máy, giao việc thẳng cho từng model ---- */
const MINFO={'claude-code':['Claude Code','Claude, gói Ultra',0xe2762a],agy:['Agy','Antigravity, Gemini',0x2b6fe0],codex:['Codex','OpenAI',0x3da066],gemini:['Gemini CLI','Google, bản dòng lệnh cũ',0x7a5cd6]};
const TASKNOTE=live?'Việc giao ở đây chạy thật: Agent Orchestrator mở một phiên mới trong dự án, làm trên nhánh riêng rồi mở PR, không tự gộp. Mỗi phiên tính vào gói của model đó.':'Trong mô phỏng, tủ máy sáng lên và một phiên chạy thử. Ở bản trực tiếp trên máy host, việc này mở một phiên thật qua Agent Orchestrator.';
const ASSIGNNOTE=live?'Việc được đặt vào hộp thư _hop-thu\\viec-moi trong thư mục của người này. Claude trên máy họ đọc hộp thư, nhận việc và báo trạng thái về đây.':'Trong mô phỏng, việc bay tới bàn, một Claude của người đó nhận và làm thử.';
const MODELS=[],MD={};
function mkModelEnt(d){
  const inf=MINFO[d.id]||[d.label||d.id,'Model qua Agent Orchestrator',hsl((.5+MODELS.length*.21)%1,.5,.5)];
  const id='m-'+d.id,e={id,kind:'model',name:d.label||inf[0],role:'Tủ máy trong AI Lab: '+inf[1],col:inf[2],st:'wait',next:'Đang lấy trạng thái…'};
  ENT.push(e);E[id]=e;const m={e,id,hid:d.id,sub:inf[1],i:MODELS.length,auth:d.auth||'unknown',sessions:d.sessions||[],pulse:0,busy:0,key:'',note:''};
  MODELS.push(m);MD[id]=m;addRoster(e);return m;
}
const SACT={idle:'đang chờ lệnh',ready:'đang chờ lệnh',working:'đang làm',active:'đang làm',waiting_input:'chờ trả lời',blocked:'đang bị chặn',exited:'đã thoát'};
/* các dự án đã đăng ký trong Agent Orchestrator: có từ hai dự án trở lên thì thẻ model hiện ô chọn dự án */
const PJ=()=>live?((LIVE.ao||{}).projects||[]):[{id:'trung-tam',name:'Trung tâm'},{id:'ke-toan',name:'Hệ thống kế toán'}];
const PJ0=()=>live?(LIVE.ao||{}).project:'trung-tam';
const pjName=id=>{const p=PJ().find(p=>p.id===id);return p?p.name:id};
const sessText=x=>(x.role==='orchestrator'?'Điều phối: ':'Thợ: ')+(x.status==='merged'?'PR đã gộp':SACT[x.activity]||SACT[x.status]||x.activity||'không rõ')+(x.pr?', PR #'+x.pr:'')+(x.project&&PJ().length>1?', dự án '+pjName(x.project):'');
const sessBusy=x=>['working','active','waiting_input'].indexOf(x.activity)>=0;
if(live)(LIVE.models||[]).slice(0,7).forEach(mkModelEnt);
else[{id:'claude-code',auth:'authorized',sessions:[{id:'tk-1',name:'Điều phối chung',role:'orchestrator',activity:'idle',project:'trung-tam'}]},{id:'agy',auth:'authorized'},{id:'codex',auth:'unknown'},{id:'gemini',auth:'configured'}].forEach(mkModelEnt);

if(!live){
log('backup','Phòng Sao Lưu chép đêm: toàn bộ 128 hồ sơ đã lên cloud','22:00');
log('backup','Phòng Sao Lưu kiểm kê kho: đủ 128 hồ sơ, khớp với cloud','02:00');
log('sys','Trời hửng sáng, các phòng ban bật đèn vào ca','06:30');
log('me','Người điều hành tới công ty','07:20');
}
addMsg('b',live?'Em là trợ lý điều hành của '+SYS+', chạy bằng Claude trên máy host. Hỏi về hồ sơ thật trong C:\\Kho ở đây, ví dụ: hôm nay có file gì mới?':'Em là trợ lý điều hành của '+SYS+'. Hỏi tình hình hoặc ra lệnh cho công ty ở đây, ví dụ: gọi họp giao ban, sao lưu ngay, tuyển thêm một người, gọi phòng Báo Cáo. Muốn giao việc cho một model thì bấm vào tủ máy của nó trong AI Lab.');
renderCard();
