/* ================= host-moi/man/may-chu.js: màn Máy chủ (B38-3 nhóm D) =================
   Ô "Máy chủ" của dải Đầu vào mở màn này: Claude trên máy host, sao lưu và Google Drive, tín hiệu sống, mã máy chủ,
   đồng bộ, kho giấy tờ, thông báo, Agent Orchestrator. Chỉ bày số đo thật trong /api/state; thiếu thì ghi "chưa có".
   Lệnh chỉ là những lệnh /api/act có sẵn, gửi qua api.lam; không nhận đường dẫn hay tham số tự do từ trang. */
(()=>{
  let w=null,api=null,bo=null,kqCho=null,ngatLuc=0,dangCapNhat=false;
  /* lệnh của màn: mã nút → thân /api/act. Ngắt Google Drive phải bấm hai lần trong sáu giây */
  const LENH={'sao-luu':{do:'backup'},'thu':{do:'backup_thu'},'thu-cloud':{do:'backup_thu',dich:'cloud'},'bat-tu-dong':{do:'backup_tu_dong',bat:true},
    'tat-tu-dong':{do:'backup_tu_dong',bat:false},'noi-drive':{do:'cloud_noi'},'ngat-drive':{do:'cloud_ngat'},'tin-thu':{do:'notify_test'},
    'cap-nhat':{do:'update'},'mo-kho':{do:'open',target:'kho'},'mo-bao-cao':{do:'open',target:'bao-cao'},'bao-cao':{do:'report'}};
  const lucNgay=t=>HM.gio(t)+' '+HM.ngay(t);
  const dungLuong=b=>{b=HM.so(b);const u=['B','KB','MB','GB','TB'];let i=0;while(b>=1024&&i<4){b/=1024;i++}return(i?b.toFixed(1).replace('.',','):b)+' '+u[i]};
  const nut=(ma,chu,loai)=>HM.ui.nut(chu,{khoa:'mc-'+ma,du:{mc:ma},loai,tat:dangCapNhat&&ma==='cap-nhat'});
  const dong=ds=>ds.filter(Boolean).map(x=>'<p class="hm-mo">'+HM.esc(x)+'</p>').join('');
  const the=(tieu,tt,chu,noi,nuts)=>HM.ui.the({tieu,phai:tt[1],lop:'mc-the '+HM.ui.lop(tt[0]),
    noi:'<p class="mc-chu"><i class="dna-cham '+HM.ui.lop(tt[0])+'" aria-hidden="true"></i>'+HM.esc(chu)+'</p>'+(noi||'')+(nuts&&nuts.length?'<p class="mc-nut">'+nuts.join('')+'</p>':'')});

  function claude(s){const b=s.brain;if(!b)return the('Claude trên máy host',['off','Chưa có'],'Máy chủ chưa báo tình trạng Claude.');
    return the('Claude trên máy host',b.cli?['ready',b.busy||b.active?'Đang chạy':'Sẵn sàng']:['off','Chưa cài'],
      b.busy?'Đang trả lời người điều hành bằng Claude trên máy host':b.active?'Đang chạy một phiên Claude trong kho':b.cli?'Chờ lệnh':'Chưa tìm thấy Claude CLI trên máy host.',
      dong([b.cli?'Claude CLI đã cài trên máy host.'+(b.last?' Phiên gần nhất trong kho: '+HM.truoc(b.last,s.now)+'.':' Chưa có phiên nào trong kho.'):'',
        s.goi_ai&&s.goi_ai.so!=null?'Hôm nay máy chủ đã gọi AI '+s.goi_ai.so+(s.goi_ai.tran?' / '+s.goi_ai.tran:'')+' lần.':'']))}

  /* sao lưu: cùng bảng quyết định với thẻ Drive của trang cũ (truc-tiep.js) nhưng viết lại cho màn mới */
  function saoLuu(s){const k=s.backup;if(!k)return the('Sao lưu và Google Drive',['off','Chưa có'],'Máy chủ chưa báo tình trạng sao lưu.');
    const ds=k.dich||{},dc=ds.cloud,goc=!!(k.goc||k.cloud),thieuKhoa=goc&&!k.cloud,dn=k.noi==='dang-cho',banRo=k.ban_ro||[],
      coOk=Object.values(ds).some(d=>d&&d.ok),coThu=Object.values(ds).some(d=>d&&d.thu_dat),gio=(s.conf&&s.conf.sao_luu)||'22:00';
    const tt=k.cloud?(banRo.length?['loi','Bản rõ']:dc&&dc.hong_gan_nhat?['loi','Lỗi']:dc&&dc.ok&&dc.thu_dat?['ready','Ổn']:['wait','Đã nối'])
      :thieuKhoa?['wait',k.ma_tt==='sai-loai'?'Sai loại':'Chưa có khoá']:dn?['wait','Chờ đăng nhập']:k.installed?['off','Chưa đăng nhập']:['off','Chưa cài rclone'];
    const chu=k.running?'Phòng Sao Lưu đang chép.':k.cloud?(banRo.length?'Gốc Drive có thư mục chép không mã hoá':dc&&dc.hong_gan_nhat?'Lần sao lưu gần nhất hỏng: '+(dc.chu_loi||'không rõ lý do')
        :dc&&dc.ok?(dc.thu_dat?'Bản sao lưu đạt gần nhất '+HM.truoc(dc.ok,s.now):'Đã chép gần nhất '+HM.truoc(dc.ok,s.now)+', '+(dc.thu_chu||'chưa thử khôi phục')):'Đã nối Google Drive, chưa có bản sao lưu nào')
      :thieuKhoa?(k.ma_tt==='sai-loai'?'Remote mã hoá không phải loại crypt, chưa chép gì lên Drive':'Đã nối Google Drive, chưa tạo khoá mã hoá')
      :dn?'Đang chờ đăng nhập Google trên máy host':k.installed?'Chưa đăng nhập Google Drive':'Chưa cài rclone';
    const UD={dung:'Đã thấy ứng dụng Google riêng của công ty (google-oauth.json): lần nối sẽ dùng ứng dụng này.',
      thieu:'Chưa có tệp ứng dụng Google riêng của công ty (%APPDATA%\\TrungTam\\google-oauth.json), nên chưa nối được: làm theo docs\\HUONG-DAN-SAO-LUU.md, mục Chuẩn bị.',
      'sai-loai':'Tệp google-oauth.json không phải loại ứng dụng Desktop app: tạo client loại Desktop app rồi tải lại JSON.',
      hong:'Tệp google-oauth.json đọc không được hoặc thiếu client_id, client_secret: tải lại JSON từ Google Auth Platform.'};
    const lac=(k.lac||[]).length;
    const chiTiet=dong([k.cloud?'Mọi thứ chép lên Drive đều được mã hoá trước. Máy chủ chỉ thấy và sửa được tệp do chính nó tạo.':'',
      thieuKhoa?'Drive chỉ nhận dữ liệu đã mã hoá. Người điều hành tự tạo khoá trong cửa sổ cmd thường: python cong-cu\\khoa-sao-luu.py tao (docs\\HUONG-DAN-SAO-LUU.md, mục Mã hoá).':'',
      dn?'Trình duyệt trên máy host đang mở trang đăng nhập của Google. Quá 5 phút chưa xong thì máy chủ dừng chờ, bấm đăng nhập lại là được.':'',
      !goc&&!dn&&k.installed?(UD[k.ung_dung]||'')+(k.noi_loi?' Lần thử gần nhất: '+k.noi_loi:''):'',
      k.noi_luc?'Nối từ '+lucNgay(k.noi_luc)+(k.truy_cap_ok?', vào được Drive lần gần nhất '+lucNgay(k.truy_cap_ok):'')+'.':'',
      k.thu&&k.thu.luc?'Thử khôi phục gần nhất '+lucNgay(k.thu.luc)+': '+(k.thu.chu||'')+'.':coOk?'Chưa thử khôi phục.':'',
      k.tu_dong?(k.tiep?'Sao lưu tự động, lần kế tiếp '+lucNgay(k.tiep)+'.':'Sao lưu tự động lúc '+gio+' đang bật, chờ thử khôi phục đạt mới chạy.'):'Sao lưu tự động lúc '+gio+' đang tắt'+(coThu?': bấm Bật sao lưu tự động.':'; bật được sau khi thử khôi phục đạt.'),
      banRo.length?'Gốc Google Drive có thư mục chép KHÔNG mã hoá: '+banRo.join(', ')+'. Xem docs\\SO-TAY-SU-CO.md.':'',
      k.noi_voi==='chung'?'Đang nối qua ứng dụng chung của rclone: nên ngắt rồi nối lại bằng ứng dụng Google riêng của công ty.':'',
      lac?'Có '+lac+' chỗ giữ cấu hình rclone không phải của máy chủ; cách dọn ở mục Cần để ý.':'']);
    /* sổ từng nơi nhận: lần đạt, thử khôi phục, lần hỏng */
    const noi=Object.keys(ds).map(m=>{const d=ds[m]||{};return[HM.esc(d.nhan||(m==='cloud'?'Google Drive':m)),HM.esc(d.ok?lucNgay(d.ok)+(d.chep!=null?', '+d.chep+' tệp':''):'chưa có'),
      HM.esc(d.thu_dat?'đạt':d.thu_chu||'chưa thử'),HM.esc(d.loi?lucNgay(d.loi)+': '+(d.chu_loi||''):'không')]});
    const n=[];if(!k.running)n.push(nut('sao-luu','Sao lưu ngay','chinh'));
    if(dc&&dc.ok)n.push(nut('thu-cloud','Thử khôi phục từ Drive'));
    if(Object.keys(ds).some(m=>m!=='cloud'&&ds[m]&&ds[m].ok))n.push(nut('thu',dc&&dc.ok?'Thử khôi phục nơi khác':'Thử khôi phục'));
    if(k.tu_dong)n.push(nut('tat-tu-dong','Tắt sao lưu tự động'));else if(coThu)n.push(nut('bat-tu-dong','Bật sao lưu tự động'));
    if(goc)n.push(nut('ngat-drive',Date.now()-ngatLuc<6000?'Bấm lần nữa để ngắt':'Ngắt Google Drive','nguy'));
    else if(dn&&/^http:\/\/127\.0\.0\.1:53682\/auth\?state=[A-Za-z0-9_-]+$/.test(k.noi_link||''))n.push('<a class="dna-nut" href="'+HM.esc(k.noi_link)+'" target="_blank" rel="noopener noreferrer">Mở lại trang đăng nhập</a>');
    else if(k.installed&&k.ung_dung==='dung')n.push(nut('noi-drive','Đăng nhập Google Drive'));
    return the('Sao lưu và Google Drive',tt,chu,chiTiet+(noi.length?HM.ui.bang(['Nơi nhận','Đạt gần nhất','Thử khôi phục','Hỏng gần nhất'],noi):''),n)}

  function tinHieuSong(s){const t=s.tin_hieu_song;
    if(!t||typeof t!=='object')return the('Tín hiệu sống',['off','Chưa có'],'Máy chủ chưa báo tín hiệu sống.');
    const B={bat:['ready','Bật','Dịch vụ canh ngoài sẽ báo khi cả máy host im lặng.'],tat:['off','Tắt','Tín hiệu sống đang tắt'+(t.ly_do?' ('+t.ly_do+')':'')+'.'],
      'chua-chay':['wait','Chưa chạy','Đã đặt địa chỉ nhưng lính canh đang chạy là bản cũ: cần chạy lại lính canh.'],'gui-loi':['wait','Chưa gửi được','Đã bật, chưa gửi được lần nào.'],
      'chua-biet':['wait','Chưa biết','Chưa đọc được tình trạng tín hiệu sống.']}[t.tt]||['off','Không rõ','Tình trạng tín hiệu sống không rõ.'];
    const l=t.lan_cuoi&&typeof t.lan_cuoi.luc==='number'?t.lan_cuoi:null;
    return the('Tín hiệu sống',B,B[2],dong([l?'Lần gửi gần nhất'+(l.loai==='hong'?' (báo hỏng)':'')+' '+HM.truoc(l.luc,s.now)+': '+(l.duoc?'được.':'lỗi'+(l.loi?', '+l.loi:'')+'.'):t.tt==='bat'?'Chưa gửi lần nào.':'',
      'Cách đặt: docs\\HUONG-DAN-TIN-HIEU-SONG.md.']))}

  function maMayChu(s){const u=s.update;if(!u)return the('Mã máy chủ',['off','Chưa có'],'Máy chủ chưa kiểm bản mã.');
    const tt=!u.ok?['wait','Chưa kiểm được']:u.dirty?['wait','Có sửa dở']:u.behind?['wait','Có bản mới']:['ready','Mới nhất'];
    return the('Mã máy chủ',tt,!u.ok?'Chưa kiểm được bản mã trên máy chủ.':u.behind?'Kém bản trên nhánh '+(u.branch||'chính')+' '+u.behind+' lần sửa.':'Đang chạy bản mới nhất của nhánh '+(u.branch||'chính')+'.',
      dong([u.head?'Bản đang chạy: '+u.head+'.':'',u.dirty?'Thư mục mã trên máy chủ có sửa chưa lưu nên không tự cập nhật.':'',u.auto?'Tự cập nhật đang bật.':'Tự cập nhật đang tắt.',
        u.checked?'Kiểm lần cuối '+HM.truoc(u.checked,s.now)+'.':'']),u.ok&&u.behind&&!u.dirty?[nut('cap-nhat',dangCapNhat?'Đang cập nhật…':'Cập nhật ngay','chinh')]:[])}

  function kho(s){const k=s.kho;if(!k)return the('Kho giấy tờ',['off','Chưa có'],'Máy chủ chưa đếm kho.');const c=(s.cookie||{}).count|0;
    return the('Kho giấy tờ',c?['wait',c+' tên đáng ngờ']:['ready','Ổn'],k.files+' tệp, '+dungLuong(k.bytes)+'.',
      '<div class="mc-so">'+HM.ui.so('Tệp',''+k.files,'','tep')+HM.ui.so('Hôm nay thêm hay sửa',''+(k.today|0),'','lich')+HM.ui.so('Ổ còn trống',dungLuong(k.free),'','may')+'</div>'
        +dong([c?'Có '+c+' tệp tên nghi chứa cookie, mật khẩu hay token trong kho. Máy chủ chỉ xét tên, không đọc nội dung; nên chuyển sang kho mật khẩu riêng.':'']),
      [nut('mo-kho','Mở kho trên máy host'),nut('bao-cao','Lập báo cáo ngay'),nut('mo-bao-cao','Mở thư mục báo cáo')])}

  function thongBao(s){return the('Thông báo',s.notify?['ready','Đã nối']:['off','Chưa nối'],s.notify?'Máy chủ gửi tin qua Telegram khi có việc cần để ý.':'Chưa nối Telegram. Xem docs\\SO-TAY-SU-CO.md, mục Thông báo.',
    '',s.notify?[nut('tin-thu','Gửi thử thông báo')]:[])}

  function dieuPhoi(s){const a=s.ao;if(!a)return'';const m=(s.models||[]).length;
    return the('Agent Orchestrator',a.ok?['ready','Đang chạy']:a.installed?['wait','Không chạy']:['off','Chưa cài'],
      a.ok?'Đang chạy, dự án '+(a.project||'chưa chọn')+'.':a.installed?'Đã cài nhưng không chạy: mở ứng dụng Orchestrator trên máy host.':'Chưa cài Agent Orchestrator trên máy host.',
      dong([m?m+' model đăng ký trên máy host.':'Chưa có model nào.',a.loi||'']))}

  /* B48, B51: link cài Bàn Việc lần đầu, tải thẳng từ máy chủ trong mạng nội bộ (kênh bàn), không qua Drive.
     Bản đang phát cho mọi bàn; bản đang thử chỉ gửi cho bàn thử (chỉ hiện khi lượt thử còn chạy) */
  function taiBanViec(s){const t=s.tai_ban_viec;if(!t)return'';const th=t.thu||{};
    const lk=(u,chu)=>'<p class="hm-mo"><a class="mc-lnk" href="'+HM.esc(u)+'" target="_blank" rel="noopener" title="'+HM.esc(u)+'">'+HM.esc(chu)+'</a></p>';
    return the('Link tải Bàn Việc',t.link?['ready',HM.banMa(t.phien_ban)]:['wait','Chưa có'],
      t.link?'Gửi link này cho nhân viên cài Bàn Việc lần đầu. Chỉ tải được từ máy trong mạng nội bộ của công ty; link giữ nguyên khi có bản mới.':'Chưa có link tải'+(t.loi?': '+t.loi:'.'),
      '<img src="/ban-viec-512.png" width="56" height="56" alt="" loading="lazy">'   /* B54: biểu tượng người cài sẽ thấy trên máy */
        +(t.link?lk(t.link,'Link tải '+HM.banMa(t.phien_ban).toLowerCase()+' cho mọi bàn'):'')
        +(th.link?lk(th.link,'Link tải '+HM.banMa(th.phien_ban).toLowerCase()+' đang thử, chỉ gửi cho bàn '+th.ban_thu):'')
        +dong([th.ban_thu&&!th.link?'Bản đang thử ở bàn '+th.ban_thu+' chưa có link tải'+(th.loi?': '+th.loi:'.'):'',
          t.link?'Trình duyệt sẽ cảnh báo chứng chỉ (chứng chỉ do máy chủ tự ký): chọn Nâng cao rồi Tiếp tục. Mã SHA-256 tệp cài: '+t.sha.slice(0,16)+'…':'',
          'Bấm chuột phải vào link để chép.']))}

  function ve(s){if(!w||!s)return;
    HM.dat(w.querySelector('.mc-ds'),[claude,saoLuu,tinHieuSong,maMayChu,taiBanViec,kho,thongBao,dieuPhoi].map(f=>f(s)).join(''))}
  function hien(j){if(!w){kqCho={j,luc:Date.now()};return}const kq=w.querySelector('.mc-kq');kq.textContent=j.error||j.msg||'Đã gửi.';kq.classList.toggle('loi',!!j.error)}
  async function gui(ma){const b=LENH[ma];if(!b)return;
    if(ma==='ngat-drive'&&Date.now()-ngatLuc<400)return;   /* bấm đúp không tính là xác nhận */
    if(ma==='ngat-drive'&&Date.now()-ngatLuc>=6000){ngatLuc=Date.now();hien({msg:'Bấm Ngắt Google Drive lần nữa trong sáu giây để ngắt. Các bản sao lưu đã có trên Drive vẫn nằm đó.'});ve(api.trang());return}
    if(ma==='ngat-drive')ngatLuc=0;
    if(ma==='cap-nhat'){if(dangCapNhat)return;dangCapNhat=true;ve(api.trang())}
    if(w)w.querySelector('.mc-kq').textContent='Đang gửi lệnh…';
    const j=await api.lam(b);if(ma==='cap-nhat'){dangCapNhat=false;if(w)ve(api.trang())}hien(j)}

  HM.dangKy({ten:'may-chu',nhan:'Máy chủ',nhom:'Đầu vào',tu:'claude sao luu drive cap nhat ma thong bao telegram kho tin hieu song orchestrator link tai ban viec',
    mount(noi,a){api=a;w=document.createElement('div');w.className='m-may-chu';
      w.innerHTML='<p class="hm-mo">Tình trạng của chính máy host: số đo do máy chủ tự kiểm. Nút chỉ gửi những lệnh máy chủ đã có.</p><div class="mc-ds"></div><p class="mc-kq" role="status" aria-live="polite"></p>';
      noi.append(w);if(kqCho&&Date.now()-kqCho.luc<10000)hien(kqCho.j);kqCho=null;
      w.addEventListener('click',e=>{const b=e.target.closest('button[data-mc]');if(b)gui(b.dataset.mc)});
      bo=a.nghe(ve)},
    unmount(){bo&&bo();bo=null;w=null},
    /* bảng lệnh: các việc hay làm; chạy xong thì mở màn này để thấy kết quả */
    lenh(s,a,dh){const chay=ma=>async()=>{api=a;dh.mo('may-chu');hien(await a.lam(LENH[ma]))};
      const ds=[{nhan:'Sao lưu ngay',phu:'Máy chủ',chay:chay('sao-luu')},{nhan:'Mở kho trên máy host',phu:'Máy chủ',chay:chay('mo-kho')}];
      if(s.notify)ds.push({nhan:'Gửi thử thông báo',phu:'Máy chủ',chay:chay('tin-thu')});
      return ds}
  });
})();
