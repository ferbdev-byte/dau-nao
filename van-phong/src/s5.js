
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
    text:b.busy?'Đang trả lời anh Cường bằng Claude trên máy host':b.active?'Đang chạy một phiên Claude trong C:\\Kho':'Chờ lệnh',
    detail:b.cli?'Claude CLI đã cài trên máy host.'+(b.last?' Phiên gần nhất trong C:\\Kho: '+ago(b.last)+'.':' Chưa có phiên nào trong C:\\Kho.'):'Chưa tìm thấy Claude CLI trên máy host.'};
  const k=s.backup;
  const stale=k.installed&&(!k.last||Date.now()/1000-k.last>93600);
  LS.backup={st:!k.installed?'off':stale?'wait':'ready',off:!k.installed,text:k.installed?(k.last?(stale?'Bản sao lưu đã cũ: ':'Sao lưu gần nhất ')+ago(k.last):'Đã cài rclone, chưa có lần sao lưu nào'):'Chưa cài rclone',
    detail:k.installed?'rclone đã cài.'+(k.last?' Nhật ký sao lưu cập nhật '+ago(k.last)+'.':' Chưa có nhật ký sao lưu.'):'Chưa cài rclone nên kho chưa được sao lưu lên cloud. Cho Claude biết cloud của anh là hãng nào.'};
  if(k.installed){LS.backup.detail+=' Nơi nhận: '+(k.cloud?'cloud đã nối':'cloud chưa nối, cần anh đăng nhập một lần theo HUONG-DAN-SAO-LUU.md')+'; '+(k.ext?'ổ ngoài '+k.ext+' đang cắm':'chưa cắm ổ ngoài nhãn SAOLUU')+'. Máy chủ tự sao lưu lúc 22h.';
    if(!k.cloud&&!k.ext){LS.backup.st='wait';LS.backup.text='Đã cài rclone, chưa có nơi nhận bản sao lưu'}if(k.running)LS.backup.text='Đang sao lưu'}
  LS.cloud={st:k.cloud?(k.last?'ready':'wait'):'off',text:k.last?'Nhận bản sao lưu gần nhất '+ago(k.last):'Chưa có bản sao lưu nào',detail:LS.backup.detail};
  const r=s.report;
  LS.report={st:r.today?'ready':'wait',off:false,text:(r.today?'Đã có báo cáo hôm nay':'Chưa có báo cáo hôm nay')+(s.notify?', Telegram đã nối':', chưa nối Telegram'),
    detail:r.last?'Báo cáo gần nhất: '+r.last+' ('+ago(r.last_t)+').':'Chưa có báo cáo nào trong _DAU-NAO\\Bao-cao. Thư Ký tự lập báo cáo sau 7h35 mỗi sáng, hoặc bấm Lập báo cáo ngay.'};
  const kt=s.ketoan||{},kw=kt.web,ka=kt.api,kv=kt.tasks,kd=[kw&&!kw.ok?'trang web':'',ka&&!ka.ok?'máy chủ':''].filter(Boolean);
  LS.ketoan=!kt.configured?{st:'off',off:true,pill:'Chưa nối',text:'Chưa nối hệ thống kế toán',detail:'Chưa có địa chỉ hệ thống kế toán trong cấu hình của máy host (khoá ke_toan_web và ke_toan_api, xem KET-NOI-KE-TOAN.md).'}
    :!kt.checked?{st:'wait',off:false,text:'Đang hỏi thăm hệ thống kế toán',detail:'Đang hỏi thăm hệ thống kế toán lần đầu…'}
    :{st:kd.length?(kt.fails>=2?'off':'wait'):'ready',off:false,pill:kd.length?(kt.fails>=2?'Không trả lời':'Đang hỏi lại'):'',
      text:kd.length?'Không trả lời: '+kd.join(' và ')+(kt.down_since?', đã '+dur(Date.now()/1000-kt.down_since):''):kv&&kv.ok?(kv.total?kv.total+' việc kế toán đang chờ':'Đang chạy, không có việc nào chờ'):'Đang chạy',
      detail:(kd.length?'Hệ thống kế toán không trả lời ('+kd.join(' và ')+').':'Trang web và máy chủ của hệ thống kế toán đều trả lời'+(ka&&ka.ok?' (máy chủ '+(ka.ms<1000?ka.ms+' ms':(ka.ms/1000).toFixed(1).replace('.',',')+' giây')+')':'')+'.')+' Hỏi thăm lần cuối '+ago(kt.checked)+'. '+
        (kv&&kv.ok?(kv.total?'Việc đang chờ: '+kv.groups.map(g=>g.title+' ('+g.total+')').join(', ')+'.':'Không có việc kế toán nào đang chờ.')
          :kv&&(kv.code===401||kv.code===403)?'Hệ thống kế toán từ chối khoá đọc của trung tâm nên chưa đếm được việc đang chờ.'
          :kv&&kv.code===404?'Đã có khoá đọc, nhưng bên hệ thống kế toán chưa có cổng đếm việc cho trung tâm.'
          :kt.key?'Chưa đếm được việc đang chờ.':'Chưa đếm việc đang chờ: máy host chưa có khoá đọc (xem KET-NOI-KE-TOAN.md).')+' Trung tâm chỉ đọc số đếm, không lấy số tiền hay nội dung sổ sách.'};
  const tm=s.screen||{};
  LS.screen=tm.installed?{st:'ready',off:false,text:tm.last&&Date.now()/1000-tm.last<300?'Vừa đọc màn hình một ứng dụng':'Chờ lệnh',
      detail:'Công cụ điều khiển ứng dụng (agent-desktop '+tm.version+') đã cài trên máy host: đọc và bấm ứng dụng qua cây trợ năng của Windows, không cần chụp màn hình.'+(tm.last?' Lần gần nhất đọc màn hình: '+ago(tm.last)+'.':' Chưa dùng lần nào.')+' Chỉ phiên do anh giao việc mới được dùng; Trạm và khung hỏi đáp không có công cụ này.'}
    :{st:'off',off:true,pill:'Chưa cài',text:'Chưa cài công cụ điều khiển ứng dụng',detail:'Chưa thấy agent-desktop trên máy host. Khi chưa có, điều khiển màn hình chỉ chạy theo lệnh trong chat Claude và trang này không đo được.'};
  const c=s.cookie;
  LS.vault={st:c.count?'wait':'off',off:!c.count,text:c.count?'Cảnh báo: '+c.count+' file tên nghi chứa cookie, mật khẩu hoặc token nằm trong kho':'Chưa cài kho cookie',
    detail:c.count?'Có '+c.count+' file tên nghi chứa cookie, mật khẩu hoặc token trong kho giấy tờ. Nên chuyển sang kho mật khẩu riêng.':'Chưa cài kho cookie riêng. Trang này chỉ kiểm tra tên file, không đọc nội dung.'};
  LS.cloud.off=false;
  LS.kho={st:'ready',text:s.kho.files+' file giấy tờ, '+fmtB(s.kho.bytes),detail:'Kho có '+s.kho.files+' file giấy tờ, hôm nay thêm hoặc sửa '+s.kho.today+'. Ổ còn trống '+fmtB(s.kho.free)+'.'};
  s.staff.forEach(u=>{const rm=ownerOf[u.name];if(!rm)return;const d=u.devices||[],on=d.filter(x=>x.connected);rm.today=u.today||0;
    LS[rm.id]={st:on.length?'ready':'wait',online:!!on.length,text:(on.length?'Máy '+on[0].name+' đang kết nối':d.length?'Máy '+d[0].name+' ngoại tuyến':'Chưa ghép máy')+', '+u.files+' file',
      detail:'Thư mục Nhan-vien\\'+u.name+' có '+u.files+' file'+(u.last?', file mới nhất '+ago(u.last):'')+'. '+(d.length?'Máy đã ghép: '+d.map(x=>x.name+(x.connected?' (đang kết nối)':' (ngoại tuyến)')).join(', ')+'.':'Chưa có máy nhân viên nào ghép vào thư mục này.')}});
}
