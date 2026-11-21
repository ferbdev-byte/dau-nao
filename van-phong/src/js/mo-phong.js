
/* ================= mô phỏng một ngày và các mệnh lệnh ================= */
let netDown=0,asking=false,inflight=0,backing=false,readT=0;sim.abs=0;
const readQ=[],actUntil={};
const agents=['brain','sync','backup','report'].concat(PHONG.map(d=>d.ma),['vault']).map(id=>({id,e:E[id]}));
const IDLE={brain:'Điều hành cả công ty',sync:'Chờ hồ sơ từ các bàn',backup:'Canh lịch sao lưu',report:'Soạn báo cáo ngày',screen:'Chờ lệnh điều khiển màn hình',vault:'Giữ cookie trong két',ketoan:'Giữ sổ sách trên hệ thống kế toán'};
agents.forEach(a=>{actText[a.id]=IDLE[a.id]||(IDLE[a.id]='Đang trực')});
function setAct(id,text,mins){actText[id]=text;actUntil[id]=sim.abs+(mins||4)}
const pending=()=>inflight+ROOMS.reduce((a,r)=>a+(r.wait||0),0);
const waitAt=r=>r.wait||0;
const DOCT=[['Hợp đồng','docx','Chung/Kinh-doanh'],['Báo giá','docx','Chung/Kinh-doanh'],['Bảng kê','xlsx','Chung/Ke-toan'],['Biên bản','pdf','Chung/Hanh-chinh']];
function newDoc(){const t=pick(DOCT);sim.seq++;return{name:t[0]+' '+String(sim.seq).padStart(3,'0')+'.'+t[1],folder:t[2]}}
function arrive(r,d){
  inflight=Math.max(0,inflight-1);flare('kho',.7);flare('sync',.6);if(live)return;
  sim.filedToday++;sim.filedTotal++;sim.hourly[Math.floor(sim.min/60)%24]++;setAct('sync','Đón “'+d.name+'” từ '+r.staff,2);readQ.push(d);
}
function spawnDoc(r,quiet,name){
  const d=name?{name,folder:''}:newDoc();if(!live){r.today++;if(!quiet)log(r.id,r.staff+' gửi lên “'+d.name+'”')}
  r.star.flare=1;if(netDown>0){r.wait++;return}
  inflight++;meteor(r.id,'kho',r.e.col,2.4,()=>arrive(r,d));
}
if(!live)ROOMS.forEach((r,i)=>{const n=[1,2,5,1,3][i%5];r.agents=[];for(let k=0;k<n;k++)r.agents.push({name:'claude-'+(k+1),viec:pick(['Soạn báo giá','Đối chiếu bảng kê','Viết biên bản họp','Rà hợp đồng','Tổng hợp số liệu tuần']),active:false});r.inbox=0;r.doing=0;r.done=0});
function setOnline(r,on,quiet){if(!live&&r.agents)r.agents.forEach((a,k)=>{a.active=on&&(k===0||Math.random()<.6)});
  if(r.online===on)return;r.online=on;r.star.kt=on?1:.3;r.star.flare=on?1:0;r.sendT=rnd(4,30);
  if(!quiet&&!live)log(r.id,on?r.staff+' vào ca, bàn '+r.staff+' sáng đèn':r.staff+' tan ca, bàn '+r.staff+' tắt đèn');
}
function addRoom(def,quiet){
  const r=mkRoomEnt(def);ownerOf[r.staff]=r;buildRoom(r);r.star.born=0;r.star.flare=2;
  if(!quiet)log(r.id,'Công ty kê thêm một bàn mới: '+r.e.name+'. Hiện có '+ROOMS.length+' nhân viên');
  if(!live&&sim.min>=r.on&&sim.min<r.off)setOnline(r,true,true);
  return r;
}
function backupRun(){
  if(backing)return'Phòng Sao Lưu đang chép dở, chờ gói dữ liệu tới Cloud đã';
  backing=true;setAct('backup','Gom bản sao lưu từ trung tâm dữ liệu',5);flare('backup',1);const n=sim.filedTotal;
  meteor('kho','backup',E.backup.col,1.8,()=>{flare('backup',1.2);meteor('backup','cloud',E.backup.col,2.6,()=>{backing=false;flare('cloud',1.6);
    if(!live){sim.backed=Math.max(sim.backed,n);sim.lastBackup=hhmm();log('backup','Phòng Sao Lưu chép xong: '+sim.backed+'/'+sim.filedTotal+' hồ sơ đã lên Cloud')}},.3)},.3);
  return'Phòng Sao Lưu đang đẩy bản sao lưu lên Cloud';
}
function sweep(ids,gap){ids.forEach((id,i)=>setTimeout(()=>flare(id,1.4),i*(gap||260)));lineBoost=1}
const SEVEN=agents.map(a=>a.id).concat(['cloud']);
function report(){
  sweep(['report','brain','kho']);beam('report','brain',0x7ee0a8);setAct('report','Gửi báo cáo cho người điều hành',5);
  const t='Báo cáo: hôm nay '+sim.filedToday+' hồ sơ, đã đọc '+sim.classified+', sao lưu '+sim.backed+'/'+sim.filedTotal;log('report','Phòng Báo Cáo gửi '+t.toLowerCase());say('report',short(t,44),6);return'Phòng Báo Cáo đã gửi báo cáo';
}
function standup(){
  if(sim.standup)return'Các phòng ban đang họp giao ban rồi';
  sim.standup={t:0};sweep(SEVEN,330);setTimeout(()=>sweep(SEVEN.slice().reverse(),200),2800);setTimeout(()=>{sim.standup=null},6500);
  agents.forEach(a=>setAct(a.id,'Họp giao ban',6));log('brain','Toà Điều hành gọi họp giao ban: các phòng ban lần lượt báo cáo');say('brain','Họp giao ban',5);return'Đã gọi họp giao ban';
}
function inventory(){sweep(['backup','kho','cloud']);beam('backup','kho',0x7fd6dc);setAct('backup','Kiểm kê kho',5);
  log('backup','Phòng Sao Lưu kiểm kê: kho có '+sim.filedTotal+' hồ sơ, trên Cloud có '+sim.backed);return'Phòng Sao Lưu bắt đầu kiểm kê kho'}
function cookieToMe(){const r=ROOMS[0];flare('vault',1.5);setAct('vault','Mở két, gửi cookie',5);
  if(r)meteor('vault',r.id,0xffd54a,2.6,()=>{r.star.flare=1.5;log('vault','Phòng Bảo Mật gửi gói mã hoá mang cookie tới '+r.e.name+'. Toà Điều hành không chạm vào cookie')},.35);
  return'Phòng Bảo Mật đang mở két và gửi cookie tới bàn điều hành'}
function netOutage(){if(netDown>0)return'Đang mất mạng rồi';netDown=15;log('sys','Mất mạng: cáp về kho hồ sơ đỏ đèn, hồ sơ dồn lại ở các bàn');return'Đã giả lập mất mạng 15 giây'}
function netBack(){let n=0;ROOMS.forEach(r=>{const w=r.wait;r.wait=0;for(let i=0;i<w;i++){inflight++;const d=newDoc();setTimeout(()=>meteor(r.id,'kho',r.e.col,2.2,()=>arrive(r,d)),(n++)*220)}});
  log('sys','Có mạng lại: '+n+' hồ sơ dồn lại cùng đổ về kho hồ sơ')}
function callOver(id){if(!STAR[id])return'Không có phòng ban đó';flare(id,2);flyTo(id);say(id,'Có mặt',3);return E[id].name+' đã nghe, camera đang hướng tới'}
const NAME2ID={[norm(SYS)]:'brain','dieu hanh':'brain','toa dieu hanh':'brain','thien khu':'brain','dau nao':'brain','giao lien':'sync','thu kho':'backup','thu ky':'report','ket sat':'vault',brain:'brain',sync:'sync',backup:'backup',report:'report',vault:'vault'};
PHONG.forEach(d=>{NAME2ID[d.ma]=d.ma;NAME2ID[norm(d.ten)]=d.ma;NAME2ID['phong '+norm(d.ten)]=d.ma});
function doAction(name,arg){
  arg=arg||{};
  switch(name){
    case'standup':return standup();
    case'backup':return backupRun();
    case'report':return report();
    case'inventory':return inventory();
    case'cookie':return cookieToMe();
    case'send_docs':{const n=clamp(Math.round(+arg.count||3),1,8),on=ROOMS.filter(r=>r.online),src=on.length?on:ROOMS;for(let i=0;i<n;i++)spawnDoc(pick(src),true);
      log('sys','Các bàn gửi '+n+' hồ sơ thử theo lệnh');return'Các bàn đang gửi '+n+' hồ sơ thử'}
    case'build_room':{const r=addRoom(nextStaff());select(r.id,true);return'Đã kê một bàn mới cho '+r.staff+', công ty hiện có '+ROOMS.length+' nhân viên'}
    case'come':return callOver(NAME2ID[norm(arg.target||'')]||'');
    case'net_down':return netOutage();
    default:return'Không có lệnh đó';
  }
}
const come=id=>['Gọi phòng này',()=>callOver(id)];
/* nút của một phòng ban trên bản trực tiếp: đúng những lệnh phòng đó đang nhận, gửi về đúng phòng đó */
const lenhPhong=d=>(d.lenh||[]).map(l=>[String(l.nut),()=>{if(!l.hoi)return hostAct({do:'phong',ma:d.ma,lenh:l.ma},d.ma);
  const v=prompt(String(l.hoi));if(v!==null&&v.trim())return hostAct({do:'phong',ma:d.ma,lenh:l.ma,gia_tri:v.trim().slice(0,900)},d.ma)}]).concat([come(d.ma)]);   /* lệnh có câu hỏi: người điều hành gõ một giá trị, phòng ban tự kiểm */
Object.assign(ACT,{
  brain:[['Gọi họp giao ban',()=>doAction('standup')],come('brain')],
  sync:[['Gửi 3 hồ sơ thử',()=>doAction('send_docs',{count:3})],come('sync')],
  backup:[['Sao lưu ngay',()=>doAction('backup')],['Kiểm kê kho',()=>doAction('inventory')],come('backup')],
  report:[['Báo cáo ngay',()=>doAction('report')],come('report')],
  screen:[come('screen')],vault:[['Xin cookie',()=>doAction('cookie')],come('vault')],
  ketoan:[['Đếm việc đang chờ',()=>{const n=3+Math.floor(Math.random()*9);flare('ketoan',1.5);beam('ketoan','report',0xe3a008);setAct('ketoan','Báo số việc đang chờ',5);say('ketoan',n+' việc đang chờ',5);log('ketoan','Kế Toán báo còn '+n+' việc đang chờ: duyệt phiếu, đối chiếu ngân hàng, công nợ tới hạn')}],come('ketoan')],
  kho:[['Kiểm kê kho',()=>doAction('inventory')]],cloud:[['Sao lưu ngay',()=>doAction('backup')]]
});
/* việc thật trên máy host: mở thư mục, lập báo cáo, quét đồng bộ, giao việc cho model */
async function hostAct(body,who){
  flare(who,1.2);
  try{const r=await fetch('/api/act',{method:'POST',headers:{'Content-Type':'application/json','X-DauNao':'1'},body:JSON.stringify(body)});const j=await r.json();
    const t=j.msg||j.error||'Máy host không trả lời.';log(j.error?'sys':who,t);say(who,short(t,44),5);toast(t,!!j.error);return j}
  catch(e){const t='Không gọi được máy chủ.';log('sys',t);toast(t,true);return{error:t}}
}
/* tải kỹ năng lên: chọn cả thư mục (có SKILL.md) hoặc vài file; trang đọc phần chữ rồi gửi một lần lên máy host */
let skNote='';
function pickSkill(k){if(!live){toast('Tải kỹ năng lên chỉ có ở bản trực tiếp trên máy host.',true);return}const i=$(k==='dir'?'sk-dir':'sk-files');i.value='';i.click()}
async function upSkill(list){
  const fs=Array.prototype.slice.call(list||[]);if(!fs.length)return;
  const rel=f=>{const p=(f.webkitRelativePath||f.name).split('/');return p.length>1?p.slice(1).join('/'):p[0]},goc=(fs[0].webkitRelativePath||'').split('/')[0]||'';
  const chu=fs.filter(f=>/\.(md|txt|csv)$/i.test(f.name)&&f.size<=300000),bo=fs.length-chu.length;
  if(!chu.length){toast('Không có file chữ nào (.md, .txt, .csv) trong những gì vừa chọn.',true);return}
  let files=await Promise.all(chu.slice(0,40).map(async f=>({path:rel(f),text:await f.text()})));
  if(!files.some(f=>/^skill\.md$/i.test(f.path))){const md=files.filter(f=>/\.md$/i.test(f.path));if(md.length===1)md[0].path='SKILL.md'}
  skNote='Đang gửi '+files.length+' file lên máy host…';if(selected==='brain')renderCard();flare('brain',1.5);
  try{const r=await fetch('/api/skill',{method:'POST',headers:{'Content-Type':'application/json','X-DauNao':'1'},body:JSON.stringify({ten:goc||(chu[0].name.replace(/\.[^.]+$/,'')),files})});const j=await r.json();
    const t=(j.msg||j.error||'Máy host không trả lời.')+(bo&&j.msg?' Bỏ qua '+bo+' file không phải chữ.':'');skNote=t;toast(t,!!j.error);log(j.error?'sys':'brain',t);if(j.msg)say('brain','Có kỹ năng mới: '+j.ten,5)}
  catch(e){skNote='Không gọi được máy chủ.';toast(skNote,true)}
  if(selected==='brain')renderCard();
}
$('sk-dir').addEventListener('change',e=>upSkill(e.target.files));$('sk-files').addEventListener('change',e=>upSkill(e.target.files));
/* ngắt Google Drive phải bấm hai lần trong sáu giây: một lần bấm nhầm không làm mất chỗ sao lưu */
let cloudKhoa='',ngatLuc=0;
function ngatDrive(){if(Date.now()-ngatLuc<6000){ngatLuc=0;hostAct({do:'cloud_ngat'},'cloud')}else{ngatLuc=Date.now();toast('Bấm Ngắt Google Drive lần nữa để ngắt. Các bản sao lưu đã có trên Drive vẫn nằm đó.')}}
function liveReport(){if(asking)return;flare('report',1);askBrain('Đọc báo cáo mới nhất trong Bao-cao: tóm tắt các file mới hoặc được sửa trong 24 giờ qua, theo từng người, tối đa 5 dòng. Chưa có báo cáo thì nói rõ.','he-thong')}
if(live){for(const k in ACT)delete ACT[k];
  Object.assign(ACT,{brain:[come('brain')],sync:[['Quét lại đồng bộ ngay',()=>hostAct({do:'rescan'},'sync')],come('sync')],backup:[['Sao lưu ngay',()=>hostAct({do:'backup'},'backup')],come('backup')],
    report:[['Lập báo cáo ngay',()=>hostAct({do:'report'},'report')],['Mở thư mục báo cáo',()=>hostAct({do:'open',target:'bao-cao'},'report')],['Gửi thử thông báo',()=>hostAct({do:'notify_test'},'report')],['Nhờ Toà Điều hành tóm tắt',liveReport],come('report')],vault:[come('vault')],
    kho:[['Mở kho trên máy host',()=>hostAct({do:'open',target:'kho'},'kho')],['Kiểm kê kho',()=>{const k=LIVE.kho;flare('kho',1.5);log('kho','Kiểm kê: kho có '+k.files+' file giấy tờ, nặng '+fmtB(k.bytes)+', ổ còn trống '+fmtB(k.free))}]]});
  PHONG.forEach(d=>{ACT[d.ma]=lenhPhong(d)})}
roomActs=r=>{
  const a=[['Hướng camera tới bàn này',()=>flyTo(r.id)]];
  if(live)a.push(['Mở thư mục này trên máy host',()=>hostAct({do:'open',target:'staff:'+r.staff},r.id)],['Hỏi Toà Điều hành về người này',()=>askBrain('Đọc báo cáo mới nhất trong Bao-cao: '+r.staff+' có những file mới hay vừa sửa nào, tối đa 5 dòng. Báo cáo không nhắc tới thì nói rõ.','he-thong')]);
  else{a.unshift(['Gửi một hồ sơ từ đây',()=>spawnDoc(r)]);a.push([r.online?'Cho nghỉ':'Gọi vào làm',()=>{r.manual=true;setOnline(r,!r.online);renderCard()}])}
  return a;
};
function refreshModel(m){
  const e=m.e,n=m.sessions.length,busy=m.sessions.filter(sessBusy).length;m.busy=busy;
  const st=m.auth==='authorized'?'ready':m.auth==='unknown'?'off':'wait';e.st=st;
  actText[m.id]=st==='off'?'Chưa cài trên máy host':st==='wait'?'Đã cài, chưa xác nhận đăng nhập':busy?'Đang chạy '+busy+' phiên':n?n+' phiên đang chờ lệnh':'Sẵn sàng, chưa có phiên nào';
  e.next=st==='off'?'Agent Orchestrator chưa thấy '+e.name+' trên máy host. Cài và đăng nhập xong thì tủ máy tự sáng.'
    :st==='wait'?(m.hid==='gemini'?'Gemini CLI đã cài nhưng ngày 12/11/2026 Google từ chối đăng nhập bằng tài khoản cá nhân và hướng sang Antigravity, tức tủ Agy.':'Đã cài nhưng Agent Orchestrator chưa xác nhận được đăng nhập.')
    :(live?'Đã cài và đã đăng nhập trên máy host. ':'Ngoài đời thật đã cài và đăng nhập trên máy host. ')+(n?n+' phiên đang mở, '+busy+' phiên đang chạy.':'Chưa có phiên nào đang mở.');
  const pl=rosterPill[m.id];if(pl){pl.className='pill '+st;pl.textContent=ST[st]}
  if(m.star){m.star.kt=st==='ready'?1:st==='wait'?.55:.3;drawStele(m);syncMoons(m)}if(selected===m.id)renderCard();
}
let demoSeq=1;
/* việc đã giao trong mô phỏng: cùng hình dạng với danh sách việc máy chủ trả về ở bản trực tiếp */
const DEMO_T=[];
function demoViec(r,text,nhan,lam){
  const t={id:'mp-'+(demoSeq++),staff:r.staff,title:short(text,90),state:'cho',agent:'',at:hhmm(),ket_qua:''};DEMO_T.push(t);r.inbox=(r.inbox||0)+1;
  const thu=()=>{if(t.state!=='cho')return;if(!r.online){setTimeout(thu,4000);return}
    const a=(r.agents=r.agents||[]).find(x=>!x.active)||(r.agents.push({name:'claude-'+(r.agents.length+1)}),r.agents[r.agents.length-1]);
    a.active=true;a.viec=short(text,60);t.state='dang-lam';t.agent=a.name;r.inbox--;r.doing=(r.doing||0)+1;r.note='';log(r.id,a.name+' của '+r.staff+' nhận việc “'+short(text,50)+'”');if(selected===r.id)renderCard();
    setTimeout(()=>{a.active=false;t.state='xong';t.at=hhmm();t.ket_qua='Đã xong, kết quả nằm trong thư mục của '+r.staff+'.';r.doing--;r.done=(r.done||0)+1;r.star.flare=2;meteor(r.id,'kho',r.e.col,2.2,null);
      log(r.id,a.name+' của '+r.staff+' làm xong “'+short(text,50)+'”');if(selected===r.id)renderCard()},lam)};
  setTimeout(thu,nhan);return t;
}
/* giao việc cho một người: việc bay tới bàn, Claude trên máy người đó nhận qua hộp thư */
async function giveStaff(r,text,can){
  flare('brain',1.2);setAct('brain','Giao việc cho '+r.staff,5);meteor('brain',r.id,0xffb070,1.8,()=>{r.star.flare=2},.25);
  log('me','Người điều hành giao cho '+r.staff+(can?' (vai '+can+')':'')+': “'+short(text,80)+'”');
  if(live){r.note='Đang đặt việc vào hộp thư…';if(selected===r.id)renderCard();const j=await hostAct({do:'assign',staff:r.staff,text,can:can||''},r.id);r.note=j.msg||j.error||'';if(selected===r.id)renderCard();return}
  r.note=r.online?'Việc đang chờ trong hộp thư (mô phỏng).':'Người này chưa trong ca, việc chờ trong hộp thư tới khi họ vào ca.';demoViec(r,text,5000,16000);if(selected===r.id)renderCard();
}
/* đưa kỹ năng của một người thành kỹ năng chung: chỉ chủ bấm, chỉ phần chữ được chép sang Chung\Claude\ky-nang */
async function shareSkill(r,k){
  if(!k)return;flare('brain',1.2);meteor(r.id,'brain',0xffd98a,1.8,()=>flare('brain',2),.25);
  if(live){r.sknote='Đang chép sang phần chung…';if(selected===r.id)renderCard();const j=await hostAct({do:'skill_share',staff:r.staff,skill:k.name},r.id);r.sknote=j.msg||j.error||'';if(selected===r.id)renderCard();return}
  k.chung=true;r.sknote='Đã đưa “'+k.name+'” thành kỹ năng chung (mô phỏng).';log('me','Người điều hành đưa kỹ năng “'+k.name+'” của '+r.staff+' thành kỹ năng chung của công ty');if(selected===r.id)renderCard();
}
async function giveTask(m,text){
  m.pulse=1;flare('brain',1.2);setAct('brain','Giao việc cho '+m.e.name,5);meteor('brain',m.id,0xffb070,1.8,()=>{m.star.flare=2},.25);
  log('me','Người điều hành giao cho '+m.e.name+': “'+short(text,80)+'”');
  if(live){m.note='Đang mở phiên trên máy host…';if(selected===m.id)renderCard();
    const j=await hostAct({do:'task',model:m.hid,text,project:m.proj||''},m.id);m.note=j.msg||j.error||'';if(selected===m.id)renderCard();return}
  const x={id:'thu-'+(demoSeq++),name:short(text,44),role:'worker',activity:'working',project:m.proj};m.sessions.unshift(x);m.note='Phiên thử đang chạy trong mô phỏng.';
  setTimeout(()=>{x.activity='idle';x.pr=demoSeq+6;m.star.flare=2;m.note='Phiên thử đã xong và mở PR #'+x.pr+' trong mô phỏng.';log(m.id,m.e.name+' làm xong “'+x.name+'”, mở PR #'+x.pr+' chờ duyệt')},22000);
}
const SCHED=[[120,inventory],[455,report],[510,standup],[720,backupRun],[1020,()=>{sweep(['report']);say('report','17h: nhắc việc',6);log('report','Phòng Báo Cáo đánh chuông 17h, nhắc mọi người gửi nốt hồ sơ')}],[1080,backupRun],[1320,backupRun]];
const SCREEN=['Đối chiếu số liệu trên bảng tính','Gửi tin nhắc lịch qua app nhắn tin','Nhập bảng kê vào bảng tính','Chép ghi chú cuộc họp'];
let screenT=40;
function newDay(){sim.date=new Date(sim.date.getTime()+86400000);sim.filedToday=0;sim.classified=0;sim.hourly.fill(0);ROOMS.forEach(r=>{r.today=0;r.manual=false})}
function jumpTo(m){sim.min=m;ROOMS.forEach(r=>{r.manual=false})}
function stepSim(dt){
  T+=dt;
  if(live){const d=new Date();sim.min=d.getHours()*60+d.getMinutes()+d.getSeconds()/60;sim.date=d;sim.abs+=dt;for(const id in actUntil)if(actUntil[id]&&sim.abs>actUntil[id]){actUntil[id]=0;actText[id]=IDLE[id]||'Đang chờ'}return}
  const night=sim.min<390||sim.min>=1200,adv=dt*(night?4:1),m0=sim.min,m1=m0+adv;sim.abs+=adv;
  SCHED.forEach(s=>{if(m0<s[0]&&m1>=s[0])s[1]()});
  sim.min=m1;if(sim.min>=1440){sim.min-=1440;newDay()}
  if(netDown>0){netDown-=dt;if(netDown<=0){netDown=0;netBack()}}
  ROOMS.forEach(r=>{if(!r.star)return;if(!r.manual){const want=sim.min>=r.on&&sim.min<r.off;if(want!==r.online)setOnline(r,want)}
    if(r.online){r.sendT-=adv;if(r.sendT<=0){r.sendT=rnd(18,60);spawnDoc(r)}}});
  if(readQ.length){readT-=adv;if(readT<=0){readT=rnd(1.5,3.5);const d=readQ.shift();sim.classified++;flare('brain',.8);beam('brain','kho');setAct('brain','Đọc “'+d.name+'”',3);log('brain','Toà Điều hành đọc “'+d.name+'”, xếp vào '+d.folder)}}
  if(sim.filedTotal-sim.backed>=12&&!backing)backupRun();
  screenT-=adv;if(screenT<=0&&!night&&E.screen){screenT=rnd(35,80);const t=pick(SCREEN);setAct('screen',t,6);flare('screen',.8);log('screen','Tự Động: '+t.toLowerCase())}
  for(const id in actUntil)if(actUntil[id]&&sim.abs>actUntil[id]){actUntil[id]=0;actText[id]=IDLE[id]||'Đang chờ'}
}
