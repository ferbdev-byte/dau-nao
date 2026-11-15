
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
    detail:r.last?'Báo cáo gần nhất: '+r.last+' ('+ago(r.last_t)+').':'Chưa có báo cáo nào trong _DAU-NAO\\Bao-cao. Thư Ký tự lập báo cáo sau 7h35 mỗi sáng, hoặc bấm Lập báo cáo ngay.'};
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
