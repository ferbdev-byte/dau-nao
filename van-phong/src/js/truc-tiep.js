
/* ================= trực tiếp: dữ liệu thật từ máy host ================= */
let lastEv=0,pollFail=0,VER=0,connLost=false,updBusy=false;
const dur=s=>s<3600?Math.max(1,Math.round(s/60))+' phút':s<172800?(s/3600).toFixed(1).replace('.',',')+' giờ':Math.round(s/86400)+' ngày';
function calcLS(s){
  const sy=s.sync,dv=sy.devices||[],conn=dv.filter(d=>d.connected).length;
  LS.sync={st:!sy.running?'off':conn?'ready':'wait',off:!sy.running,
    text:!sy.running?'Syncthing không chạy':sy.syncing?'Đang đồng bộ '+sy.syncing+' thư mục':dv.length?conn+'/'+dv.length+' máy nhân viên đang kết nối':'Syncthing chạy, chưa ghép máy nhân viên nào',
    detail:!sy.running?'Không gọi được Syncthing trên máy host. Mở Syncthing để đồng bộ chạy lại.':'Syncthing đang chạy với '+(sy.folders||[]).length+' thư mục đồng bộ, '+conn+'/'+dv.length+' máy nhân viên kết nối.'+(dv.length?'':' Cần Device ID của một máy nhân viên để ghép.')};
  if((sy.unsafe||[]).length){LS.sync.st='wait';LS.sync.text='NGUY HIỂM: đang chia sẻ nhầm cả kho hoặc mã';LS.sync.detail='Thư mục Syncthing “'+sy.unsafe.join(', ')+'” chia sẻ cả kho, cả Nhan-vien hoặc mã của trung tâm. Máy nhân viên có thể sửa được mã máy chủ. Chỉ chia sẻ từng thư mục Nhan-vien\\<Tên> và Chung\\<Phòng-ban>.'}
  const b=s.brain;
  LS.brain={st:b.cli?'ready':'off',off:false,busy:b.busy,active:b.active,
    text:b.busy?'Đang trả lời người điều hành bằng Claude trên máy host':b.active?'Đang chạy một phiên Claude trong C:\\Kho':'Chờ lệnh',
    detail:b.cli?'Claude CLI đã cài trên máy host.'+(b.last?' Phiên gần nhất trong C:\\Kho: '+ago(b.last)+'.':' Chưa có phiên nào trong C:\\Kho.'):'Chưa tìm thấy Claude CLI trên máy host.'};
  const k=s.backup;
  const stale=k.installed&&(!k.last||Date.now()/1000-k.last>93600);
  LS.backup={st:!k.installed?'off':stale?'wait':'ready',off:!k.installed,text:k.installed?(k.last?(stale?'Bản sao lưu đã cũ: ':'Sao lưu gần nhất ')+ago(k.last):'Đã cài rclone, chưa có lần sao lưu nào'):'Chưa cài rclone',
    detail:k.installed?'rclone đã cài.'+(k.last?' Nhật ký sao lưu cập nhật '+ago(k.last)+'.':' Chưa có nhật ký sao lưu.'):'Chưa cài rclone nên kho chưa được sao lưu lên cloud. Cho Claude biết cloud đang dùng là hãng nào.'};
  if(k.installed){LS.backup.detail+=' Nơi nhận: '+(k.cloud?'Google Drive đã nối':'cloud chưa nối, đăng nhập Google Drive ở toà Cloud')+'; '+(k.ext?'ổ ngoài '+k.ext+' đang cắm':'chưa cắm ổ ngoài nhãn SAOLUU')+'. Máy chủ tự sao lưu lúc 22h.';
    if(!k.cloud&&!k.ext){LS.backup.st='wait';LS.backup.text='Đã cài rclone, chưa có nơi nhận bản sao lưu'}if(k.running)LS.backup.text='Đang sao lưu'}
  /* toà Cloud là chỗ đăng nhập Google Drive: bấm nút thì trình duyệt trên máy host mở trang đăng nhập của Google, người điều hành tự đăng nhập ở đó */
  {const dn=k.noi==='dang-cho';
    LS.cloud={st:k.cloud?(k.last?'ready':'wait'):dn?'wait':'off',pill:k.cloud?(k.last?'':'Đã nối'):dn?'Chờ đăng nhập':k.installed?'Chưa đăng nhập':'',
      text:k.cloud?(k.last?'Nhận bản sao lưu gần nhất '+ago(k.last):'Đã nối Google Drive, chưa có bản sao lưu nào'):dn?'Đang chờ đăng nhập Google trên máy host':k.installed?'Chưa đăng nhập Google Drive':'Chưa cài rclone',
      detail:k.cloud?'Google Drive đã nối. Máy chủ sao lưu kho lên đó lúc 22h mỗi ngày, và chỉ thấy những file do chính nó đưa lên.'
        :dn?'Trình duyệt trên máy host đang mở trang đăng nhập của Google. Đăng nhập rồi bấm cho phép. Quá 5 phút chưa xong thì máy chủ dừng chờ, bấm đăng nhập lại là được.'
        :k.installed?'Bấm Đăng nhập Google Drive: trình duyệt trên máy host mở trang đăng nhập của Google, người điều hành tự đăng nhập ở đó. Xong thì máy chủ sao lưu kho lên Drive lúc 22h mỗi ngày. Máy chủ không thấy mật khẩu, và chỉ thấy những file do chính nó đưa lên.'+(k.noi_loi?' Lần thử gần nhất: '+k.noi_loi:'')
        :LS.backup.detail};
    const kh=[k.installed,k.cloud,k.noi,k.noi_link].join('|');
    if(kh!==cloudKhoa){cloudKhoa=kh;const link=k.noi_link;
      ACT.cloud=k.cloud?[['Sao lưu ngay',()=>hostAct({do:'backup'},'backup')],['Ngắt Google Drive',ngatDrive]]
        :dn?(link?[['Mở lại trang đăng nhập',()=>window.open(link,'_blank','noopener')]]:[])
        :k.installed?[['Đăng nhập Google Drive',()=>hostAct({do:'cloud_noi'},'cloud')]]:[];
      if(selected==='cloud')renderCard()}}
  const r=s.report;
  LS.report={st:r.today?'ready':'wait',off:false,text:(r.today?'Đã có báo cáo hôm nay':'Chưa có báo cáo hôm nay')+(s.notify?', Telegram đã nối':', chưa nối Telegram'),
    detail:r.last?'Báo cáo gần nhất: '+r.last+' ('+ago(r.last_t)+').':'Chưa có báo cáo nào trong _DAU-NAO\\Bao-cao. Phòng Báo Cáo tự lập báo cáo sau 7h35 mỗi sáng, hoặc bấm Lập báo cáo ngay.'};
  /* phòng ban mô-đun: máy chủ đã soạn sẵn thẻ và danh sách lệnh, trang chỉ việc bày ra */
  phongLoc(s.phong).forEach(d=>{if(!E[d.ma]||!E[d.ma].dept)return;
    LS[d.ma]={st:d.st==='ready'||d.st==='wait'?d.st:'off',off:!!d.off,pill:String(d.pill||''),text:String(d.text||''),detail:String(d.detail||'')};ACT[d.ma]=lenhPhong(d)});
  const c=s.cookie;
  LS.vault={st:c.count?'wait':'off',off:!c.count,text:c.count?'Cảnh báo: '+c.count+' file tên nghi chứa cookie, mật khẩu hoặc token nằm trong kho':'Chưa cài kho cookie',
    detail:c.count?'Có '+c.count+' file tên nghi chứa cookie, mật khẩu hoặc token trong kho giấy tờ. Nên chuyển sang kho mật khẩu riêng.':'Chưa cài kho cookie riêng. Trang này chỉ kiểm tra tên file, không đọc nội dung.'};
  LS.cloud.off=false;
  LS.kho={st:'ready',text:s.kho.files+' file giấy tờ, '+fmtB(s.kho.bytes),detail:'Kho có '+s.kho.files+' file giấy tờ, hôm nay thêm hoặc sửa '+s.kho.today+'. Ổ còn trống '+fmtB(s.kho.free)+'.'};
  s.staff.forEach(u=>{const rm=ownerOf[u.name];if(!rm)return;const d=u.devices||[],on=d.filter(x=>x.connected);rm.today=u.today||0;
    LS[rm.id]={st:on.length?'ready':'wait',online:!!on.length,text:(on.length?'Máy '+on[0].name+' đang kết nối':d.length?'Máy '+d[0].name+' ngoại tuyến':'Chưa ghép máy')+', '+u.files+' file',
      detail:'Thư mục Nhan-vien\\'+u.name+' có '+u.files+' file'+(u.last?', file mới nhất '+ago(u.last):'')+'. '+(d.length?'Máy đã ghép: '+d.map(x=>x.name+(x.connected?' (đang kết nối)':' (ngoại tuyến)')).join(', ')+'.':'Chưa có máy nhân viên nào ghép vào thư mục này.')}});
}
const evRoom=e=>e.owner&&ownerOf[e.owner];
const evWho=e=>e.kind==='model'?(MD['m-'+e.model]?'m-'+e.model:'brain'):e.kind==='update'?'brain':e.kind==='hub'?((evRoom(e)&&evRoom(e).id)||'kho'):e.kind==='report'||e.kind==='remind'?'report':e.kind==='backup'?'backup':e.kind==='cookie'?'vault':e.kind==='phong'?(E[e.phong]&&E[e.phong].dept?e.phong:'brain'):e.kind==='brain_on'?'brain':e.kind==='ask'?'me':e.kind.indexOf('device')===0?'sync':(evRoom(e)&&evRoom(e).id)||'kho';
function handleEvent(e){
  log(evWho(e),e.text,tstr(e.t));const rm=evRoom(e);
  if(e.kind==='file_add'||e.kind==='file_mod'){if(rm&&rm.star&&!LS.sync.off)spawnDoc(rm,true,e.name);else flare('kho',1.5)}
  else if(e.kind==='device_on'||e.kind==='device_off'){say('sync',e.kind==='device_on'?'Có máy vừa kết nối':'Một máy vừa ngắt',4);flare('sync',1.5)}
  else if(e.kind==='report'){sweep(['report','brain','kho']);say('report','Có báo cáo mới',5)}
  else if(e.kind==='remind'){sweep(['report']);say('report','17h: nhắc việc',6)}
  else if(e.kind==='backup')backupRun();
  else if(e.kind==='cookie'){flare('vault',2);say('vault','Có file cookie trong kho',5)}
  else if(e.kind==='phong'){const id=e.phong;if(E[id]&&E[id].dept&&STAR[id]){flare(id,2);beam(id,noiCua(id),E[id].col);say(id,short(e.text,44),6)}}
  else if(e.kind==='brain_on'){flare('brain',2);say('brain','Bắt đầu phiên làm việc',4)}
  else if(e.kind==='hub'||e.kind==='skill'){if(rm&&rm.star)rm.star.flare=2}
  else if(e.kind==='model'){const m=MD['m-'+e.model];if(m&&m.star)m.star.flare=2}
}
let skKey='';
function applyLive(s,first){
  const names=s.staff.map(u=>u.name),ms=(s.models||[]).slice(0,7);
  if(first)VER=s.ver||0;
  if(!first&&(ROOMS.some(r=>names.indexOf(r.staff)<0)||(s.ver&&s.ver!==VER)||ms.length!==MODELS.length||ms.some(x=>!MD['m-'+x.id])||phongLoc(s.phong).map(d=>d.ma).join()!==PHONG_KEY)){location.reload();return}
  ms.forEach(x=>{const m=MD['m-'+x.id];m.auth=x.auth;m.sessions=x.sessions||[]});
  s.staff.forEach(u=>{if(!ownerOf[u.name]){log('sys','Có thư mục nhân viên mới trong kho: '+u.name);addRoom({name:u.name,owner:norm(u.name)==='cuong'})}});
  if(s.org&&(s.org!==ORG||(s.name&&s.name!==SYS)))setOrg(s.org,s.name);
  {const k=JSON.stringify(s.skills||[]);if(k!==skKey){skKey=k;if(selected==='brain'&&!first)setTimeout(renderCard,0)}}
  LIVE=s;calcLS(s);
  ENT.forEach(e=>{const l=LS[e.id];if(!l)return;const ch=e.st!==l.st||(e.stt||'')!==(l.pill||'');e.st=l.st;e.stt=l.pill||'';e.next=l.detail;
    if(e.kind!=='agent'||!actUntil[e.id])actText[e.id]=l.text;
    const pl=rosterPill[e.id];if(pl&&(ch||first)){pl.className='pill '+l.st;pl.textContent=l.pill||ST[l.st]}
    const st=STAR[e.id];if(st&&e.kind!=='room')st.kt=l.st==='ready'?1:l.st==='wait'?.6:.28;
    if(e.id===selected){if(ch||first)renderCard();else{const cr=$('card-real');if(cr&&cr.textContent!==l.detail)cr.textContent=l.detail}}});
  agents.forEach(a=>{if(LS[a.id])IDLE[a.id]=LS[a.id].text});
  ROOMS.forEach(r=>{const l=LS[r.id];setOnline(r,!!(l&&l.online),true)});
  s.staff.forEach(u=>{const rm=ownerOf[u.name];if(!rm)return;const k=JSON.stringify([u.agents,u.inbox,u.doing,u.done,u.skills]);rm.agents=u.agents||[];rm.skills=u.skills||[];rm.inbox=u.inbox;rm.doing=u.doing;rm.done=u.done;if(k!==rm.hubKey){rm.hubKey=k;if(selected===rm.id)renderCard()}});
  (s.events||[]).forEach(e=>{if(e.id<=lastEv)return;lastEv=e.id;if(first)log(evWho(e),e.text,tstr(e.t));else handleEvent(e)});
  if(first)lastEv=Math.max(lastEv,s.last_event||0);
  connLost=false;updStats();
  /* cập nhật chữ và bảng điều hành ngay tại đây: khi cửa sổ bị che, vòng lặp vẽ hình ngừng nhưng số liệu vẫn phải đúng */
  if(!first){stepSim(0);updUI()}
}
async function poll(){
  try{const r=await fetch('/api/state?since='+lastEv,{cache:'no-store'});if(!r.ok)throw 0;const s=await r.json();pollFail=0;applyLive(s,false)}
  catch(e){if(++pollFail>=3&&!connLost){connLost=true;updStats()}}
  setTimeout(poll,2000);
}

