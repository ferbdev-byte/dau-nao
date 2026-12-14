/* ================= host-moi/man/mo-phong.js: bản mô phỏng của app Host mới (B38-3 nhóm D) =================
   Mở bằng /host-moi?mo-phong=1 (hay /#mo-phong như trang cũ). Khi bật, api.js lấy trạng thái từ HM.moPhong.trang() thay cho /api/state,
   và api.lam trả lời bằng HM.moPhong.lam(): không lệnh nào tới máy chủ. Mọi số liệu ở đây là ví dụ, mọi tên là tên mẫu;
   dải "Bản mô phỏng" luôn hiện dưới thanh trên. Trạng thái giữ khuôn /api/state để các màn khác vẽ như thật.
   Màn `mo-phong` có các việc chỉ bản mô phỏng có: họp giao ban, gửi hồ sơ thử, kiểm kê, thêm bàn, giả lập mất mạng. */
(()=>{
  if(location.hash==='#mo-phong')history.replaceState(null,'',location.pathname+'?mo-phong=1#/');
  const BAT=/[?&]mo-phong(=1)?(&|$)/.test(location.search);
  const now=()=>Date.now()/1000,T0=now();
  let id=1,matDen=0,lanSao=0;
  const VIEC=['Gửi báo giá cho khách','Đối chiếu phiếu cân','Soạn hợp đồng mua phế liệu','Quét web khách mới','Lập bảng công nợ','Viết caption bản tin','Rà hồ sơ xe vào bãi','Chấm công tuần'];
  const LOAI=['Hợp đồng','Báo giá','Phiếu cân','Chấm công','Khác'];
  const ban=(i,ten)=>({name:ten,files:20+i*7,bytes:(3+i)*4200000,today:i%3,last:T0-600*(i+1),inbox:0,doing:0,done:0,skills:[],quay_ve:null,inbox_old:null,doing_old:null,
    agents:[{name:'claude-1',viec:'Đang chờ việc',t:T0,active:true,tram:60+i,vai:'',nguon:'claude',ky_nang:[]}],devices:[{name:'May-mau-'+(i+1),connected:i!==2,lien_lac:T0}],
    tai_khoan:{co:true,khoa:false,quyen:i===1?['ke-toan']:[],luc:T0-86400,tam:false,ten:ten,doi_luc:T0-80000},gmail:{tt:'thieu-ho-ten',ho_ten:'',gmail:''},
    claude:{tt:'da-dang-nhap',da_cap:true,co_email:false,gmail_khop:'khong-so',canh_bao:[]},may_nay:null});
  const M={org:'Công ty mẫu (mô phỏng)',mo_phong:true,started:T0,ver:1,conf:{bao_cao:'07:35',sao_luu:'22:00',nhac_viec:'17:00',tu_cap_nhat:false},
    staff:['Bàn mẫu An','Bàn mẫu Bình','Bàn mẫu Chi','Bàn mẫu Dũng'].map((t,i)=>ban(i,t)),tasks:[],watch:[],events:[],ke_hoach:[],so_lay:[],lich:[],phong:[],models:[],
    toa:[['backup','Sao Lưu','#3b82f6'],['report','Báo Cáo','#e3a008']].map(([ma,ten,mau])=>({ma,ten,vai_tro:'Phòng '+ten+' (mô phỏng)',mau,noi:'brain',st:'ready',off:false,pill:'',text:'Mô phỏng: đang chạy bình thường',detail:'Số liệu ví dụ.',lenh:[]})),
    kho:{files:96,bytes:3.1e8,today:0,free:4.2e11},cookie:{count:0},hourly:Array(24).fill(0),
    backup:{installed:true,cloud:true,goc:true,running:false,noi:'',noi_link:'',tu_dong:true,tiep:null,ma_hoa:true,ma_tt:'',ung_dung:'dung',ban_ro:[],lac:[],thu:{luc:T0-3600*8,dich:'cloud',chu:'đạt, hai tệp lấy về khớp mã băm (mẫu)'},
      dich:{cloud:{ok:T0-3600*9,thu_dat:true,chep:96,hong_gan_nhat:false,loi:null,chu_loi:'',lich:true}}},
    brain:{cli:true,active:false,busy:false,last:T0-1800},update:{ok:true,branch:'main',head:'mo-phong',behind:0,dirty:false,auto:false,checked:T0},notify:false,
    ao:{installed:false,ok:false,project:'',projects:[],loi:''},guard:true,tin_hieu_song:{tt:'tat',ly_do:'bản mô phỏng',lan_cuoi:null,lan_duoc:null},
    vai:[{name:'bao-gia',ten:'Báo giá',desc:'Soạn báo giá (mẫu)',skills:[]}],skills:[],kinh_nghiem:{bat:true,ds:[]},doi_may:{bat:false,vai:[],nguoi:'',thieu:[]},
    quan_ly:{bat:true,tu_quyet:false,claude:true,nhip:T0,lan_cuoi:0,qd:[],hom_nay:[0,0],cho_chu:0,tien_le:0},
    muc_luc:{tong:96,co_ten:90,cho_ten:6,muc:{'Hợp đồng':30,'Báo giá':24,'Phiếu cân':22,'Chấm công':10,'Khác':4},loai:LOAI,mau:0,goi:[0,300],so_mb:1.2,tre:62,vuot:[]},
    goi_ai:{so:0,tran:300},report:{last:'',last_t:null,today:false}};
  const ngau=a=>a[Math.floor(Math.random()*a.length)];
  function su(kind,text,them){const e=Object.assign({id:id++,t:now(),kind,text:'(mô phỏng) '+text},them||{});M.events.push(e);if(M.events.length>200)M.events.shift();M.last_event=e.id;return e}
  function giao(u,title){const t={id:'mp-'+id,title,staff:u.name,state:'cho',created:now(),updated:now(),ket_qua:'',hien:[],tu:'trung-tam',cho:'',v:1};M.tasks.push(t);u.inbox++;su('task','Trung tâm giao “'+title+'” cho '+u.name,{staff:u.name});return t}
  function dem(){M.staff.forEach(u=>{const ds=M.tasks.filter(t=>t.staff===u.name);u.inbox=ds.filter(t=>t.state==='cho').length;u.doing=ds.filter(t=>t.state==='dang-lam').length;u.done=ds.filter(t=>t.state==='xong').length;
    u.agents[0].viec=u.doing?ds.find(t=>t.state==='dang-lam').title:'Đang chờ việc'});
    M.watch=M.staff.filter(u=>!u.devices[0].connected).map(u=>({muc:'vua',ma:'mp-'+u.name,text:'(mô phỏng) Máy của '+u.name+' đang ngoại tuyến.',goi_y:'Đây là số liệu ví dụ.',do:null,nut:'',ai:''}))}
  /* mỗi lượt hỏi (2 giây) nhích công ty mẫu một chút: hồ sơ về kho, việc chuyển bước */
  let lanCuoi=T0,traLoi='';const TRAM=[['hoi','hỏi trợ lý'],['tim','tìm tài liệu'],['drive','mở Drive'],['phan-hoi','báo chưa đúng'],['ky-nang','cài kỹ năng']];
  function nhich(){const t=now();if(t-lanCuoi<5)return;lanCuoi=t;
    const r=Math.random(),u=ngau(M.staff);
    if(r<.35){M.kho.files++;M.kho.today++;M.muc_luc.tong++;u.files++;u.today++;u.last=t;su('file_new','Hồ sơ mới từ '+u.name+' vào kho',{staff:u.name})}
    else if(r<.55)giao(u,ngau(VIEC));
    else{const v=M.tasks.find(x=>x.state==='dang-lam')||M.tasks.find(x=>x.state==='cho');
      if(v){v.state=v.state==='cho'?'dang-lam':'xong';v.updated=t;if(v.state==='xong')v.ket_qua='Đã làm xong (kết quả mẫu).';su('task',v.staff+(v.state==='xong'?' làm xong “':' nhận “')+v.title+'”',{staff:v.staff})}}
    if(M.tasks.length>40)M.tasks.splice(0,M.tasks.length-40);dem();
    /* trạm tương tác (mô phỏng): một bàn đang nối vừa hỏi, tìm, mở Drive...; lượt kế thì máy chủ trả lời bàn đó */
    const b=ngau(M.staff.filter(x=>x.devices[0].connected)),tv=ngau(TRAM);
    if(b)HM.api.baoTram(traLoi?{loai:'host-gui',ban:traLoi,viec:'tra-loi',nhan:'(mô phỏng) nhận câu trả lời',luc:t}:{loai:'tram-gui',ban:b.name,viec:tv[0],nhan:'(mô phỏng) '+tv[1],luc:t});
    traLoi=traLoi||!b?'':b.name}
  /* lệnh: các lệnh thật không tới máy chủ; trả lời ghi rõ là mô phỏng */
  function lam(b){b=b||{};const d=String(b.do||''),u=M.staff.find(x=>x.name===b.staff);
    if(d==='mp_giao_ban'){M.staff.forEach(x=>su('standup',x.name+' báo việc trong ngày',{staff:x.name}));return{msg:'Bản mô phỏng: đã họp giao ban, mỗi bàn báo một dòng.'}}
    if(d==='mp_gui_ho_so'){const n=Math.max(1,Math.min(9,b.so|0||3));for(let i=0;i<n;i++){const x=ngau(M.staff);M.kho.files++;M.kho.today++;x.files++;su('file_new','Hồ sơ thử từ '+x.name,{staff:x.name})}return{msg:'Bản mô phỏng: các bàn gửi '+n+' hồ sơ thử vào kho.'}}
    if(d==='mp_kiem_ke')return{msg:'Bản mô phỏng: kho có '+M.kho.files+' tệp ví dụ, hôm nay thêm '+M.kho.today+'.'};
    if(d==='mp_them_ban'){if(M.staff.length>=12)return{error:'Bản mô phỏng chỉ giữ tối đa 12 bàn.'};const x=ban(M.staff.length,'Bàn mẫu '+(M.staff.length+1));M.staff.push(x);su('device','Kê thêm '+x.name);dem();return{msg:'Bản mô phỏng: đã kê thêm '+x.name+'.'}}
    if(d==='mp_mat_mang'){matDen=now()+15;return{msg:'Bản mô phỏng: giả lập mất mạng 15 giây.'}}
    if(d==='backup'){lanSao++;M.backup.dich.cloud.ok=now();M.backup.dich.cloud.chep=M.kho.files;su('backup','Phòng Sao Lưu chép '+M.kho.files+' tệp lên Drive (mẫu)');return{msg:'Bản mô phỏng: đã sao lưu (lần '+lanSao+'). Không có gì được chép thật.'}}
    if(d==='report'){M.report.last='Bao-cao-mau';M.report.last_t=now();M.report.today=true;su('report','Phòng Báo Cáo lập báo cáo mẫu');return{msg:'Bản mô phỏng: đã lập báo cáo mẫu.'}}
    if(d==='assign'){if(!u)return{error:'Không có bàn đó trong bản mô phỏng.'};const txt=String(b.text||'').trim();if(txt.length<8)return{error:'Viết rõ việc cần giao, ít nhất 8 ký tự.'};giao(u,txt.slice(0,120));dem();return{msg:'Bản mô phỏng: đã giao việc cho '+u.name+'.'}}
    if(d==='phong'&&b.lenh==='ky_xem')return{msg:'Bản mô phỏng: danh sách khách y tế ví dụ.',ky:KY};      /* B100: màn Khách y tế xem thử được, link nguồn bấm thử được */
    if(d==='phong'&&b.lenh==='ky_mau')return{msg:'Bản mô phỏng: mẫu tin ví dụ, không gửi đi đâu.',mau:{zalo:'(Mô phỏng) Chào cơ sở mẫu. Bên em thu gom chất thải y tế theo hợp đồng, báo giá theo khối lượng.',nhac:'(Mô phỏng) Tin nhắc lại sau một tuần.',sau_bao_gia:'(Mô phỏng) Tin sau khi đã báo giá.',thu_tieu_de:'(Mô phỏng) Thu gom chất thải y tế theo hợp đồng',thu:'(Mô phỏng) Thư ví dụ.'}};
    return{msg:'Bản mô phỏng: lệnh này không gửi tới máy chủ.'}}
  const KY={ds:[{ma:'web-00000000-0000-0000-0000-000000000001',ten:'Nha khoa mẫu (mô phỏng)',loai:'Nha khoa',dia_chi:'Địa chỉ ví dụ',sdt:'',nguon:'Form Nhận báo giá (mô phỏng)',link:'',tt:'moi',khoi_luong:'khoảng 5 kg mỗi tuần'},
      {ma:'osm-n-1',ten:'Phòng khám mẫu (mô phỏng)',loai:'Phòng khám',dia_chi:'Địa chỉ ví dụ',sdt:'',nguon:'OpenStreetMap',link:'https://www.openstreetmap.org/copyright',web:'https://www.google.com/maps',tt:'chua'}],
    dem:{moi:1,chua:1,'da-lh':0,'bao-gia':0,ky:0,khong:0},tt:{moi:'Mới, khách tự liên hệ',chua:'Chưa liên hệ','da-lh':'Đã liên hệ','bao-gia':'Đã báo giá',ky:'Đã ký',khong:'Không quan tâm'},
    loai:['Phòng khám','Nha khoa','Khác'],tim_luc:0,tim_kq:'',keo_luc:0,loi:'',noi:false,dang:false,dot:50,luu_y:'Bản mô phỏng: hai dòng ví dụ, không phải cơ sở thật.',
    lich:[{khu:'Rạch Giá',tu:1797181200},{khu:'Long Xuyên',tu:1797786000},{khu:'Châu Đốc',tu:1798390800}],nap:{'Rạch Giá':1797250000}};
  HM.moPhong={bat:BAT,lam,
    /* trạng thái theo khuôn /api/state; since như máy chủ: chỉ gửi sự kiện mới hơn. Đang giả lập mất mạng thì ném lỗi như lần hỏi hỏng */
    trang(since){if(now()<matDen)throw new Error('mất mạng (mô phỏng)');nhich();M.now=now();
      return Object.assign({},M,{events:M.events.filter(e=>e.id>(since|0))})}};
  if(BAT){for(let i=0;i<3;i++)giao(M.staff[i],VIEC[i]);dem();
    const tren=document.querySelector('.hm-tren');
    document.documentElement.classList.add('hm-mp');
    if(tren)tren.insertAdjacentHTML('afterend','<p class="hm-mo-phong" role="status"><b>Bản mô phỏng</b> Mọi số liệu và tên trên trang là ví dụ; lệnh không tới máy chủ. <a href="'+HM.esc(location.pathname)+'">Về bản trực tiếp</a></p>')}
  const VIEC_MP=[{do:'mp_giao_ban',chu:'Họp giao ban'},{do:'mp_gui_ho_so',chu:'Gửi 3 hồ sơ thử'},{do:'mp_kiem_ke',chu:'Kiểm kê kho'},{do:'mp_them_ban',chu:'Kê thêm một bàn'},{do:'backup',chu:'Sao lưu (mẫu)'},{do:'report',chu:'Lập báo cáo (mẫu)'},{do:'mp_mat_mang',chu:'Giả lập mất mạng 15 giây'}];      /* do: lệnh gửi qua api.lam (bản mô phỏng tự trả lời) */
  let w=null;
  HM.dangKy({ten:'mo-phong',nhan:'Mô phỏng',nhom:'Điều hành',tu:'mo phong demo vi du thu',
    mount(noi,api){w=document.createElement('div');w.className='m-mo-phong';
      w.innerHTML=BAT?'<p class="hm-mo">Đang ở bản mô phỏng: công ty mẫu tự chạy, hồ sơ và việc nhích dần mỗi vài giây. Các nút dưới đây chỉ có ở bản mô phỏng.</p>'
          +'<p class="mp-nut">'+VIEC_MP.map(({do:ma,chu})=>HM.ui.nut(chu,{khoa:'mp-'+ma,du:{mp:ma}})).join('')+'</p><p class="mp-kq" role="status" aria-live="polite"></p>'
          +'<p><a class="dna-nut" href="'+HM.esc(location.pathname)+'">Về bản trực tiếp</a></p>'
        :'<p class="hm-mo">Bản mô phỏng dựng một công ty mẫu để xem thử trang mà không đụng máy chủ: số liệu và tên đều là ví dụ, lệnh không gửi đi đâu. Bản đang mở là bản trực tiếp, số liệu thật.</p>'
          +'<p><a class="dna-nut hm-nut-chinh" href="'+HM.esc(location.pathname)+'?mo-phong=1#/">Mở bản mô phỏng</a></p>';
      noi.append(w);
      w.addEventListener('click',async e=>{const b=e.target.closest('button[data-mp]');if(!b)return;b.disabled=true;
        const j=await api.lam({do:b.dataset.mp,so:3});b.disabled=false;if(!w)return;const kq=w.querySelector('.mp-kq');kq.textContent=j.error||j.msg;kq.classList.toggle('loi',!!j.error)})},
    unmount(){w=null},
    lenh(s,api,dh){return BAT?VIEC_MP.map(({do:ma,chu})=>({nhan:chu,phu:'Mô phỏng',chay:async()=>{dh.mo('mo-phong');const j=await api.lam({do:ma,so:3}),kq=w&&w.querySelector('.mp-kq');if(kq){kq.textContent=j.error||j.msg;kq.classList.toggle('loi',!!j.error)}}})):[]}
  });
})();
