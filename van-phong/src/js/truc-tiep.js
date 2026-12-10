
/* ================= trực tiếp: dữ liệu thật từ máy host ================= */
let lastEv=0,pollFail=0,VER=0,connLost=false,updBusy=false;
const dur=s=>s<3600?Math.max(1,Math.round(s/60))+' phút':s<172800?(s/3600).toFixed(1).replace('.',',')+' giờ':Math.round(s/86400)+' ngày';
const DRIVE_NAC=['chưa cài','chưa chạy','sai tài khoản','chưa chia sẻ thư mục','chờ lối tắt','chưa bỏ thử file'];
/* B69: sáu nấc Drive của bàn (máy chủ đọc chẩn đoán của máy và quyền thư mục bàn) kèm lần cuối máy báo */
const driveChu=d=>!d||d.nac6==null?'':' Google Drive: '+(d.nac6>=DRIVE_NAC.length?'sẵn sàng':DRIVE_NAC[d.nac6])+' ('+Math.min(d.nac6,DRIVE_NAC.length)+'/'+DRIVE_NAC.length+' nấc)'+(d.luc?', máy báo lần cuối '+ago(d.luc):'')+'.';
function calcLS(s){
  if(s.cong_khai){calcLSChung(s);return}
  /* Đồng Bộ, Sao Lưu, Báo Cáo: máy chủ soạn sẵn thẻ như mọi phòng ban (khoá toa), trang chỉ bày ra; toà vẫn đứng đúng lô cũ */
  ['sync','backup','report'].forEach(m=>{LS[m]=LS[m]||{st:'wait',off:false,pill:'',text:'',detail:''}});
  (s.toa||[]).forEach(d=>{if(CO_SAN[d.ma])LS[d.ma]={st:d.st==='ready'||d.st==='wait'?d.st:'off',off:!!d.off,pill:String(d.pill||''),text:String(d.text||''),detail:String(d.detail||'')}});
  const b=s.brain;
  LS.brain={st:b.cli?'ready':'off',off:false,busy:b.busy,active:b.active,
    text:b.busy?'Đang trả lời người điều hành bằng Claude trên máy host':b.active?'Đang chạy một phiên Claude trong C:\\Kho':'Chờ lệnh',
    detail:b.cli?'Claude CLI đã cài trên máy host.'+(b.last?' Phiên gần nhất trong C:\\Kho: '+ago(b.last)+'.':' Chưa có phiên nào trong C:\\Kho.'):'Chưa tìm thấy Claude CLI trên máy host.'};
  const k=s.backup,dsl=k.dich||{},dc=dsl.cloud,gioSL=(s.conf&&s.conf.sao_luu)||'22:00',
    hm=t=>{const d=new Date(t*1000);return p2(d.getHours())+':'+p2(d.getMinutes())+' '+p2(d.getDate())+'/'+p2(d.getMonth()+1)};
  /* toà Cloud là chỗ đăng nhập Google Drive: bấm nút thì trình duyệt trên máy host mở trang đăng nhập của Google, người điều hành tự đăng nhập ở đó.
     Chỉ nối bằng ứng dụng Google riêng của công ty (google-oauth.json); nối xong còn phải tạo khoá mã hoá (k.ma_tt): Drive chỉ nhận dữ liệu đã mã hoá.
     Mỗi nơi nhận có sổ riêng (k.dich): lần đạt, lần hỏng và vì sao, đã thử khôi phục chưa; sao lưu tự động chỉ chạy sau khi thử khôi phục đạt */
  {const dn=k.noi==='dang-cho',goc=!!(k.goc||k.cloud),thieuKhoa=goc&&!k.cloud,banRo=k.ban_ro||[],
    ud={dung:'Đã thấy ứng dụng Google riêng của công ty (google-oauth.json): lần nối sẽ dùng ứng dụng này.',
      thieu:'Chưa có tệp ứng dụng Google riêng của công ty (%APPDATA%\\TrungTam\\google-oauth.json), nên chưa nối được: làm theo docs\\HUONG-DAN-SAO-LUU.md, mục Chuẩn bị.',
      'sai-loai':'Tệp google-oauth.json không phải của loại ứng dụng Desktop app: tạo client loại Desktop app rồi tải lại JSON.',
      hong:'Tệp google-oauth.json đọc không được hoặc thiếu client_id, client_secret: tải lại JSON từ Google Auth Platform.'}[k.ung_dung]||'',
    kn=k.noi_luc?'Nối từ '+hm(k.noi_luc)+(k.truy_cap_ok?', vào được Drive lần gần nhất '+hm(k.truy_cap_ok)+(k.truy_cap_ok-k.noi_luc>=7.25*86400?
      ' (đã qua mốc 7 ngày: ứng dụng Google không ở chế độ Testing)':' (chưa qua mốc 7 ngày của chế độ Testing)'):'')+'.'
      +(k.noi_kiem&&k.noi_kiem.luc&&!k.noi_kiem.dat?' Lần hỏi Drive hằng ngày lúc '+hm(k.noi_kiem.luc)+' không đạt.':''):'',
    khoa='Trên máy host mở cửa sổ cmd thường (không mở trong ứng dụng Claude), vào C:\\Kho\\_DAU-NAO và chạy: python cong-cu\\khoa-sao-luu.py tao. Máy sinh một khoá ngẫu nhiên và chỉ hiện trên màn hình đó: chép ra giấy cất két và vào trình quản lý mật khẩu, gõ lại để xác nhận. Mất khoá là mất mọi bản sao lưu trên Drive. Chi tiết: docs\\HUONG-DAN-SAO-LUU.md, mục Mã hoá.';
    LS.cloud={st:k.cloud?(dc&&dc.ok&&dc.thu_dat&&!dc.hong_gan_nhat&&!banRo.length?'ready':'wait'):goc||dn?'wait':'off',
      pill:k.cloud?(banRo.length?'Bản rõ':dc&&dc.hong_gan_nhat?'Lỗi':dc&&dc.ok?'':'Đã nối'):thieuKhoa?(k.ma_tt==='sai-loai'?'Sai loại':'Chưa có khoá'):dn?'Chờ đăng nhập':k.installed?'Chưa đăng nhập':'',
      text:k.cloud?(banRo.length?'Gốc Drive có thư mục chép không mã hoá':dc&&dc.hong_gan_nhat?'Lần sao lưu gần nhất hỏng: '+dc.chu_loi:dc&&dc.ok?(dc.thu_dat?'Bản sao lưu đạt gần nhất '+ago(dc.ok):'Đã chép gần nhất '+ago(dc.ok)+', '+(dc.thu_chu||'chưa thử khôi phục')):'Đã nối Google Drive, chưa có bản sao lưu nào')
        :thieuKhoa?(k.ma_tt==='sai-loai'?'Remote mã hoá không phải loại crypt, chưa chép gì lên Drive':'Đã nối Google Drive, chưa tạo khoá mã hoá')
        :dn?'Đang chờ đăng nhập Google trên máy host':k.installed?'Chưa đăng nhập Google Drive':'Chưa cài rclone',
      detail:k.cloud?['Google Drive đã nối, mọi thứ chép lên đều được mã hoá trước. Quyền drive.file: máy chủ chỉ thấy và sửa được tệp do chính nó tạo trên tài khoản này.',
          /* nơi chưa thử khôi phục đạt: lượt chép xong không được đọc là có bản sao lưu (dc.thu_chu do máy chủ soạn, như dòng báo cáo sáng) */
          dc&&dc.ok?(dc.thu_dat?'Đạt gần nhất '+hm(dc.ok)+', chép '+dc.chep+' tệp.':'Chép xong gần nhất '+hm(dc.ok)+', chép '+dc.chep+' tệp; '+(dc.thu_chu||'chưa thử khôi phục')+', chưa tính là có bản sao lưu.'):'',dc&&dc.loi?'Hỏng gần nhất '+hm(dc.loi)+': '+dc.chu_loi+'.':'',
          dc&&dc.giu_lai?dc.giu_lai+' tệp hay thư mục tên giống bí mật không được chép.':'',
          k.thu&&k.thu.dich==='cloud'?'Thử khôi phục gần nhất '+hm(k.thu.luc)+': '+k.thu.chu+'.':dc&&dc.ok?'Chưa thử khôi phục.':'',
          dc&&dc.lich&&k.tiep?'Lần tự động kế tiếp '+hm(k.tiep)+'.':'Sao lưu tự động lúc '+gioSL+' '+(k.tu_dong?'chờ thử khôi phục đạt.':dc&&dc.thu_dat?'đang tắt: bấm Bật sao lưu tự động.':'đang tắt; bật được sau khi thử khôi phục đạt.'),
          kn,banRo.length?'Gốc Google Drive có thư mục chép KHÔNG mã hoá: '+banRo.join(', ')+'. Không phải do máy chủ bản này; xem docs\\SO-TAY-SU-CO.md.':'',
          k.noi_voi==='chung'?'Đang nối qua ứng dụng chung của rclone, sắp bị Google ngừng: nên ngắt rồi nối lại bằng ứng dụng Google riêng của công ty.':''].filter(Boolean).join(' ')
        :thieuKhoa?(k.ma_tt==='sai-loai'?'Đã nối Google Drive, nhưng remote mã hoá trong rclone không phải loại crypt, nên máy chủ không chép gì lên Drive. Tạo đúng bằng python cong-cu\\khoa-sao-luu.py tao (docs\\HUONG-DAN-SAO-LUU.md, mục Mã hoá).'
          :'Đã nối Google Drive. Drive chỉ nhận dữ liệu đã mã hoá, nên chưa chép gì cho tới khi có khoá. '+khoa)+(kn?' '+kn:'')
        :dn?'Trình duyệt trên máy host đang mở trang đăng nhập của Google. Chọn tài khoản Google dành riêng cho sao lưu rồi bấm cho phép. Quá 5 phút chưa xong thì máy chủ dừng chờ, bấm đăng nhập lại là được.'
        :k.installed?'Bấm Đăng nhập Google Drive: trình duyệt trên máy host mở trang đăng nhập của Google, người điều hành tự đăng nhập bằng tài khoản Google dành riêng cho sao lưu. Máy chủ không thấy mật khẩu, và chỉ thấy những tệp do chính nó đưa lên. Nối xong chưa sao lưu gì: tạo khoá mã hoá, bấm Sao lưu ngay, rồi Thử khôi phục. '
          +ud+(k.noi_loi?' Lần thử gần nhất: '+k.noi_loi:'')
        :LS.backup.detail};
    const coOk=Object.values(dsl).some(d=>d.ok),coThu=Object.values(dsl).some(d=>d.thu_dat),
      tuDong=k.tu_dong?[['Tắt sao lưu tự động',()=>hostAct({do:'backup_tu_dong',bat:false},'backup')]]:coThu?[['Bật sao lưu tự động',()=>hostAct({do:'backup_tu_dong',bat:true},'backup')]]:[];
    const kh=[k.installed,k.cloud,goc,k.noi,k.noi_link,k.tu_dong,coOk,coThu,!!(dc&&dc.ok),k.ma_tt,k.ung_dung].join('|');
    if(kh!==cloudKhoa){cloudKhoa=kh;const link=k.noi_link;
      ACT.cloud=k.cloud?[['Sao lưu ngay',()=>hostAct({do:'backup'},'backup')]].concat(dc&&dc.ok?[['Thử khôi phục',()=>hostAct({do:'backup_thu',dich:'cloud'},'backup')]]:[],tuDong,[['Ngắt Google Drive',ngatDrive]])
        :goc?[['Ngắt Google Drive',ngatDrive]]
        :dn?(link?[['Mở lại trang đăng nhập',()=>window.open(link,'_blank','noopener')]]:[])
        :k.installed&&k.ung_dung==='dung'?[['Đăng nhập Google Drive',()=>hostAct({do:'cloud_noi'},'cloud')]]:[];
      ACT.backup=[['Sao lưu ngay',()=>hostAct({do:'backup'},'backup')]].concat(coOk?[['Thử khôi phục',()=>hostAct({do:'backup_thu'},'backup')]]:[],tuDong,[come('backup')]);
      if(selected==='cloud'||selected==='backup')renderCard()}}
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
      detail:'Thư mục Nhan-vien\\'+u.name+' có '+u.files+' file'+(u.last?', file mới nhất '+ago(u.last):'')+'. '+(d.length?'Máy đã ghép: '+d.map(x=>x.name+(x.connected?' (đang kết nối)':' (ngoại tuyến)')).join(', ')+'.':'Chưa có máy nhân viên nào ghép vào thư mục này.')+driveChu(u.drive)}});
}
/* bàn nhân viên, bản 59: bản chung chỉ cho biết ai đang kết nối, bàn nào đang hoạt động, bao nhiêu trợ lý đang làm việc. Thứ máy chủ không chia sẻ
   thì ghi là không chia sẻ, không đoán. Bản chung cũ quá năm phút thì kết nối của bàn khác là Không rõ, không phải Mất kết nối;
   bàn của máy này đi theo lần hỏi thẳng máy chủ từ máy này (t.noi) */
function calcLSChung(s){
  const an={st:'an',off:false,pill:'',text:'Không chia sẻ',detail:'Máy chủ không chia sẻ thông tin này với các bàn nhân viên.'};
  ['sync','backup','report','brain','cloud','vault','kho'].concat(phongLoc(s.phong).map(d=>d.ma)).forEach(id=>{LS[id]=Object.assign({},an);ACT[id]=[]});
  const t=s.tram||{},noi=t.noi||{},kr=t.tuoi==null||t.tuoi>300,cn=t.tuoi==null?' Chưa nhận được bản trạng thái nào của máy chủ.':' Bản trạng thái máy chủ cập nhật lúc '+tstr(Date.now()/1000-t.tuoi)+'.';
  s.staff.forEach(u=>{const rm=ownerOf[u.name];if(!rm)return;rm.today=u.today||0;
    const minh=u.name===t.ten,ag=(u.agents||[]).filter(a=>a.active).length,
      st=minh&&noi.tt?(noi.tt==='noi'?'ready':'mat'):kr?'kr':u.online?'ready':'wait',
      ll=minh&&noi.tt==='mat'?noi.lien_lac:u.lien_lac,lan=ll?' Liên lạc lần cuối '+ago(ll)+'.':'',
      tt={ready:'Đang kết nối',wait:'Không kết nối',kr:'Không rõ',mat:'Mất kết nối'}[st];
    if(!u.an){const d=u.devices||[];
      LS[rm.id]={st,online:st==='ready',text:tt+', '+u.files+' file',
        detail:(st==='mat'?'Máy này không nối được máy chủ.'+lan+' ':st==='kr'?'Bản trạng thái máy chủ đã cũ hơn năm phút. ':'')
          +'Thư mục Nhan-vien\\'+u.name+' có '+u.files+' file'+(u.last?', file mới nhất '+ago(u.last):'')+'.'
          +(d.length?' Máy của bàn này: '+d.map(x=>x.name+(x.connected?' (đang kết nối)':x.lien_lac?' (liên lạc lần cuối '+ago(x.lien_lac)+')':' (chưa kết nối)')).join(', ')+'.':'')+cn};
      return}
    LS[rm.id]={st,online:st==='ready',text:tt+(ag&&st==='ready'?', '+ag+' trợ lý đang làm việc':''),
      detail:(st==='kr'?'Không rõ bàn này còn kết nối không: bản trạng thái máy chủ đã cũ hơn năm phút. Không rõ không có nghĩa là đã ngắt.'
        :st==='ready'?'Đang kết nối với máy chủ.'+(ag?' '+ag+' trợ lý đang làm việc.':''):'Máy chủ không thấy máy nào của bàn này đang kết nối.'+lan)
        +(st!=='kr'&&u.hoat_dong?' Bàn Việc đang mở.':'')+cn+' Máy chủ không chia sẻ file, việc và tên máy của bàn khác.'}});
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
  s.staff.forEach(u=>{const rm=ownerOf[u.name];if(!rm)return;const k=JSON.stringify([u.agents,u.inbox,u.doing,u.done,u.skills]);rm.agents=u.agents||[];rm.skills=u.skills||[];rm.an=!!u.an;rm.inbox=u.inbox;rm.doing=u.doing;rm.done=u.done;if(k!==rm.hubKey){rm.hubKey=k;if(selected===rm.id)renderCard()}});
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

