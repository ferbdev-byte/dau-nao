/* ================= host-moi/man/quan-ly.js: màn Quản lý (nhóm C) =================
   Quản lý tự quyết theo điều lệ: tình trạng trực, số quyết hôm nay, các quyết định gần đây (gỡ được: ql_undo);
   tài khoản Bàn Việc của từng bàn (tk_cap, tk_khoa, tk_quyen, claude_cap); sổ kinh nghiệm (kn_xoa). Dữ liệu từ /api/state: quan_ly, staff, doi_may, kinh_nghiem.
   Mật khẩu tạm máy chủ trả về chỉ giữ trong bộ nhớ của trang, hiện một lần cho người điều hành đưa tận tay, không ghi đâu khác. */
const QL_CL={'khong-ro':'không rõ (Bàn Việc chưa báo gần đây)','chua-cai':'chưa cài','dang-cai':'đang cài','khong-ho-tro':'máy này không chạy được','da-dang-nhap':'đã đăng nhập',
  'chua-dang-nhap':'chưa đăng nhập tài khoản Claude','chua-kiem-duoc':'chưa kiểm tra được đăng nhập','tro-ly-nghi':'bị lỗi khi chạy, trợ lý tạm nghỉ'};
const QL_CL_LOI={'mat-mang':'mất mạng','bi-chan':'mạng bị chặn','mang-cham':'mạng chậm','sai-tep':'tệp cài không đúng','o-day':'ổ đĩa đầy','cai-hong':'lỗi khi cài'};
const QL_TAM={},QL_LAI={ten:'',luc:0},QL_LOAI={};   /* mật khẩu tạm vừa cấp (theo tên bàn, mất khi tải lại trang); lần bấm cấp lại đầu tiên (phải bấm hai lần); loại tài khoản đã chọn cho bàn chưa có tài khoản */
const qlE=HM.esc;
function qlClaude(c){c=c||{tt:'khong-ro'};const cb=c.canh_bao||[];
  return'Claude Code'+(c.ban?' bản '+qlE(c.ban):'')+': '+qlE(c.tt==='loi-cai'?'chưa cài được ('+(QL_CL_LOI[c.loi]||'lỗi khác')+')':QL_CL[c.tt]||QL_CL['khong-ro'])
    +(c.email?' · '+qlE(c.email):'')+(c.xac_minh==='chua'?' · bản cài chưa xác minh':'')+(c.co_email&&c.gmail_khop==='khong-so'?' · chưa có Gmail chuẩn để so':'')
    +(cb.indexOf('lech-gmail')>=0?' · <span class="canh">email khác Gmail chuẩn của bàn</span>':'')+(cb.indexOf('khong-phai-tai-khoan-claude')>=0?' · <span class="canh">không dùng tài khoản Claude</span>':'')
    +' · '+(c.da_cap?'Đã cấp tài khoản Claude':'Chưa cấp tài khoản Claude')}
function qlTinh(q,now){
  return!q.bat?['off','Quản lý đang tắt trong cấu hình.']:!q.claude?['loi','Chưa tìm thấy Claude Code trên máy chủ nên quản lý chưa trực được.']
    :!q.nhip||now-q.nhip>200?['loi','Quản lý không trực hơn ba phút. Thử khởi động lại máy chủ.']
    :q.tu_quyet?['ready','Đang trực và tự quyết hết theo điều lệ, không chờ ai duyệt. Việc không chắc thì chọn cách an toàn.']:['ready','Đang trực, mỗi phút xem một lần có việc gì cần quyết.']}
function qlVe(s){
  const q=s.quan_ly||{},now=s.now||Date.now()/1000,[tt,cau]=qlTinh(q,now),hn=q.hom_nay||[0,0],ag=t=>t?HM.truoc(t,now):'chưa rõ lúc nào';
  let h='<header class="m-dau"><h3>Quản lý</h3>'+HM.ui.chip({ten:tt==='ready'?'Đang trực':tt==='off'?'Đang tắt':'Không trực',tt,icon:'nguoi'})+'<p>'+qlE(cau)+'</p></header>'
    +'<div class="m-so">'+HM.ui.so('Tự quyết hôm nay',String(hn[0]||0),'','viec')+HM.ui.so(q.tu_quyet?'Để nguyên hôm nay':'Chuyển lên hôm nay',String(hn[1]||0),'','chuong')
    +HM.ui.so('Đang chờ người điều hành',String(q.cho_chu||0),'','tim')+HM.ui.so('Tiền lệ đã quyết',String(q.tien_le||0),q.lan_cuoi?'quyết gần nhất '+ag(q.lan_cuoi):'chưa quyết việc nào','sach')+'</div>';
  const goDuoc=d=>!d.hoan&&((d.ma||'').indexOf('khd:')===0&&d.quyet==='duyet'||(d.ma||'').indexOf('khs:')===0&&d.quyet==='dat');
  const qd=(q.qd||[]).slice(0,8).map(d=>'<li class="'+(d.hoan?'tat':'')+'"><b><i class="dna-cham '+(d.hoan?'':d.quyet==='hoi-chu'?'cho':'ok')+'" aria-hidden="true"></i>'
    +qlE(d.hoan?'Đã gỡ: '+d.nghia:d.quyet==='hoi-chu'?(q.tu_quyet?'Để nguyên':'Chuyển lên người điều hành'):'Đã quyết: '+d.nghia)+'</b>'+qlE(HM.ngan(d.viec,150))
    +'<small>'+qlE((d.ly_do||'không ghi lý do')+' · '+ag(d.luc))+'</small>'+(goDuoc(d)?'<div class="m-nut">'+HM.ui.nut('Gỡ quyết định này',{khoa:'ql-go-'+d.luc,du:{go:d.luc}})+'</div>':'')+'</li>').join('');
  const so=[q.so_tay?'Sổ tay: '+q.so_tay:'',q.dieu_le?'Điều lệ: '+q.dieu_le:'Chưa có điều lệ; quản lý sẽ tạo bản mẫu ở lần quyết đầu.'].filter(Boolean);
  const trai=HM.ui.the({tieu:'Quyết định gần đây',phai:(q.qd||[]).length?String((q.qd||[]).length):'',
      noi:qd?'<ul class="m-ds">'+qd+'</ul>':HM.ui.rong('Chưa có quyết định nào. Khi có phiếu xin tài liệu cần duyệt, kế hoạch chờ duyệt hay bước việc bị trả lại, quyết định hiện ở đây.')})
    +HM.ui.the({tieu:'Điều lệ và sổ tay',noi:'<div class="m-dong">'+so.map(x=>'<span>'+qlE(x)+'</span>').join('')+'</div>'});
  /* tài khoản Bàn Việc: mọi bàn trừ bàn của đội máy chủ */
  const dm=(s.doi_may||{}).nguoi,ds=(s.staff||[]).filter(u=>u.name!==dm),co=ds.filter(u=>(u.tai_khoan||{}).co).length;
  const tk=ds.map(u=>{const t=u.tai_khoan||{},g=u.gmail||{},kt=t.co?(t.quyen||[]).indexOf('ke-toan')>=0:QL_LOAI[u.name]==='kt',may=(u.devices||[]).map(d=>d.name).filter(Boolean).join(', '),n=u.name;
    return'<li class="'+(t.co&&!t.khoa?'':'tat')+'" data-ban="'+qlE(n)+'"><b><i class="dna-cham '+(t.co&&!t.khoa?'ok':t.co?'loi':'')+'" aria-hidden="true"></i>Bàn '+qlE(n)+'<small>'+qlE(may?'máy '+may:'chưa ghép máy nào')+'</small></b>'
      +'<span>'+qlE(!t.co?'Chưa có tài khoản: Bàn Việc trên máy này chưa vào được.':t.khoa?'Tài khoản đang khoá.'+(t.ten?' Người dùng: '+t.ten+'.':''):t.tam?'Đã cấp mật khẩu tạm '+ag(t.luc)+'. Người dùng chưa đặt tên và mật khẩu mới.':'Người dùng: '+(t.ten||'chưa ghi tên')+'. Đã đặt mật khẩu riêng '+ag(t.doi_luc)+'.')
      +qlE(t.co?(kt?' Tài khoản kế toán: Bàn Việc mở ra màn hình bỏ sổ sách.':' Tài khoản văn phòng.'):'')+'</span>'
      +'<small>'+qlE(g.tt==='co'?'Họ và tên trên bảng: '+g.ho_ten+' · Gmail chuẩn: '+g.gmail:g.tt==='khong-chuan'?'Họ và tên trên bảng không tạo được Gmail chuẩn.':g.tt==='thieu-ho-ten'?'Bảng nhân sự chưa có họ và tên cho bàn này.':'Máy chủ chưa đọc thư mục Drive của bàn này nên chưa tính được Gmail chuẩn.')+'</small>'
      +'<small>'+qlClaude(u.claude)+'</small>'
      /* B64: chuyến đi cầm tay lần đầu của Bàn Việc ở bàn đó (máy tự kể); bản Bàn Việc cũ không kể thì không có dòng này */
      +(u.cam_tay?'<small>'+qlE(u.cam_tay.xong?'Hướng dẫn lần đầu: đã đi xong '+ag(u.cam_tay.xong)+' ('+new Date(u.cam_tay.xong*1000).toLocaleString('vi-VN',{day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'})+').'
        :u.cam_tay.buoc>=8?'Hướng dẫn lần đầu: đã đi xong.':'Hướng dẫn lần đầu: đang ở bước '+(u.cam_tay.buoc+1)+'/8.')+'</small>':'')
      +(QL_TAM[n]?'<div class="m-tam" role="status"><span>Mật khẩu tạm của bàn '+qlE(n)+'. Hiện tới khi bấm Đã đưa xong, tải lại trang là mất: đưa tận tay người dùng bàn này, lần đầu mở Bàn Việc họ phải đặt tên và mật khẩu mới.</span><code>'+qlE(QL_TAM[n])+'</code><div class="m-nut">'
        +HM.ui.nut('Chép',{khoa:'tk-chep-'+n,du:{'tk-chep':n}})+HM.ui.nut('Đã đưa xong',{khoa:'tk-an-'+n,du:{'tk-an':n}})+'</div></div>':'')
      +'<fieldset><legend>Loại tài khoản</legend><label><input type="radio" name="tk-loai-'+qlE(n)+'" value="vp" data-khoa="tk-vp-'+qlE(n)+'" data-tk-loai="'+qlE(n)+'"'+(kt?'':' checked')+'> Văn phòng</label>'
      +'<label><input type="radio" name="tk-loai-'+qlE(n)+'" value="kt" data-khoa="tk-kt-'+qlE(n)+'" data-tk-loai="'+qlE(n)+'"'+(kt?' checked':'')+'> Kế toán</label></fieldset>'
      +'<div class="m-nut">'+HM.ui.nut(t.co?'Cấp lại mật khẩu tạm':'Cấp mật khẩu tạm',{khoa:'tk-cap-'+n,du:{'tk-cap':n},icon:'khoa'})
      +(t.co?HM.ui.nut(t.khoa?'Mở khoá':'Khoá',{khoa:'tk-khoa-'+n,du:{'tk-khoa':n},loai:t.khoa?'':'nguy'}):'')
      +((u.claude||{}).da_cap?HM.ui.nut('Bỏ đánh dấu đã cấp Claude',{khoa:'tk-cl-'+n,du:{'tk-claude':n,cap:'0'}}):HM.ui.nut('Đánh dấu đã cấp Claude',{khoa:'tk-cl-'+n,du:{'tk-claude':n,cap:'1'},icon:'claude'}))+'</div>'
      +((u.claude||{}).da_cap?'':'<small>Chỉ đánh dấu khi người ở bàn này đã có tài khoản Claude. Sau đó họ phải đăng nhập Claude mới dùng được Bàn Việc.</small>')+'</li>'}).join('');
  const kn=s.kinh_nghiem||{},kd=kn.ds||[];
  const knH=kd.map(x=>'<li><b>Bàn '+qlE(x.ban)+(x.vai?' · vai '+qlE(x.vai):'')+'</b><span>Việc “'+qlE(HM.ngan(x.viec||'',80))+'”: '+qlE(x.chu)+'</span>'
    +'<small>'+qlE((x.nguon==='chu'?'Người điều hành góp ý':x.nguon==='xem-lai'?'Quản lý tự rút khi xem lại việc':'Quản lý góp ý')+' '+ag(x.luc)+(x.dat?', làm lại thì đạt':'')+'. '+(x.dung?'Đã dặn lại '+x.dung+' lần.':'Chưa dặn lại lần nào.'))+'</small>'
    +'<div class="m-nut">'+HM.ui.nut('Bỏ',{khoa:'kn-'+x.id,du:{kn:x.id},loai:'nguy'})+'</div></li>').join('');
  const phai=HM.ui.the({tieu:'Tài khoản Bàn Việc',phai:ds.length?co+'/'+ds.length+' bàn đã có':'',noi:tk?'<ul class="m-ds">'+tk+'</ul>':HM.ui.rong('Chưa có bàn nhân viên nào trong kho.')})
    +HM.ui.the({tieu:'Sổ kinh nghiệm',phai:kd.length?String(kd.length):'',noi:knH?'<ul class="m-ds">'+knH+'</ul>':HM.ui.rong(kn.bat===false?'Sổ kinh nghiệm đang tắt trong cấu hình.'
      :'Chưa có kinh nghiệm nào. Mỗi ngày, lúc máy một bàn mở lên, quản lý xem lại việc bàn đó đã làm xong và ghi điều đáng nhớ ở đây; kết quả bị trả lại kèm góp ý cũng vào đây.')});
  return h+'<div class="m-hai"><div class="m-cot">'+trai+'</div><div class="m-cot">'+phai+'</div></div>';
}
HM.dangKy({ten:'quan-ly',nhan:'Quản lý',nhom:'Điều hành',tu:'quan ly quyet dinh dieu le tai khoan ban viec mat khau tam kinh nghiem claude',
  mount(goc,api){
    const ac=this.ac=new AbortController();
    goc.innerHTML='<div class="m-c m-quan-ly"><p class="m-bao" role="status" aria-live="polite" data-bao></p><div data-ve></div></div>';
    const ve=()=>{const s=api.trang();if(s&&!ac.signal.aborted)HM.dat(goc.querySelector('[data-ve]'),qlVe(s))},
      bao=(j)=>{const p=goc.querySelector('[data-bao]');if(!p||ac.signal.aborted)return;p.textContent=j.error||j.msg||'Đã gửi.';p.className='m-bao '+(j.error?'loi':'ok')},
      gui=async(body,b)=>{if(b)b.disabled=true;const j=await api.lam(body);if(b)b.disabled=false;bao(j);return j};
    goc.addEventListener('click',async e=>{const b=e.target.closest('button');if(!b)return;const d=b.dataset,s=api.trang()||{};
      if(d.go)return gui({do:'ql_undo',luc:+d.go},b);
      if(d.kn)return gui({do:'kn_xoa',id:d.kn},b);
      if(d.tkChep){try{await navigator.clipboard.writeText(QL_TAM[d.tkChep]||'');bao({msg:'Đã chép mật khẩu tạm.'})}catch(x){bao({error:'Không chép được, bôi đen rồi chép tay.'})}return}
      if(d.tkAn){delete QL_TAM[d.tkAn];return ve()}
      if(d.tkCap){const u=(s.staff||[]).find(x=>x.name===d.tkCap),li=b.closest('li'),kt=!!(li&&li.querySelector('[data-tk-loai][value=kt]:checked'));
        /* bàn đã có tài khoản: cấp lại làm mật khẩu đang dùng hết hiệu lực, nên phải bấm hai lần trong 6 giây */
        if(u&&(u.tai_khoan||{}).co&&!(QL_LAI.ten===d.tkCap&&Date.now()-QL_LAI.luc<6000)){QL_LAI.ten=d.tkCap;QL_LAI.luc=Date.now();
          return bao({msg:'Bấm lần nữa để cấp lại. Mật khẩu bàn '+d.tkCap+' đang dùng sẽ hết hiệu lực, người dùng phải đặt lại.'})}
        QL_LAI.ten='';const j=await gui({do:'tk_cap',staff:d.tkCap,ke_toan:kt},b);if(j.mat_khau_tam){QL_TAM[d.tkCap]=j.mat_khau_tam;ve()}return}
      if(d.tkKhoa)return gui({do:'tk_khoa',staff:d.tkKhoa},b);
      if(d.tkClaude)return gui({do:'claude_cap',ban:d.tkClaude,cap:d.cap==='1'},b)},{signal:ac.signal});
    /* đổi loại tài khoản: bàn chưa có tài khoản thì loại đi cùng lúc cấp mật khẩu */
    goc.addEventListener('change',e=>{const c=e.target;if(!c.dataset||!c.dataset.tkLoai)return;const u=((api.trang()||{}).staff||[]).find(x=>x.name===c.dataset.tkLoai);
      if(!u||!(u.tai_khoan||{}).co){QL_LOAI[c.dataset.tkLoai]=c.value;return ve()}
      gui({do:'tk_quyen',staff:c.dataset.tkLoai,ke_toan:c.value==='kt'}).then(()=>{if(ac.signal.aborted)return;goc.querySelector('[data-ve]').__h=null;ve()})},{signal:ac.signal});   /* lỗi thì vẽ lại theo trạng thái thật */
    this.bo=api.nghe(ve);
  },
  unmount(){this.bo&&this.bo();this.ac&&this.ac.abort()},
  lenh(s,api,dh){const n=((s.quan_ly||{}).qd||[]).length;return n?[{nhan:'Xem quyết định của quản lý',phu:n+' quyết định gần đây',chay:()=>dh.mo('quan-ly')}]:[]}
});
