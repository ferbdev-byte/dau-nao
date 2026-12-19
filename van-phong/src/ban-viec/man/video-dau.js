/* ================= man/video-dau.js: video hướng dẫn lần đầu mở Bàn Việc (B133) =================
   Máy chủ chọn video cho bàn (bản đầy đủ cho người quyền cao nhất, bản nhân viên cho các bàn khác, bàn người điều hành không cần) và gửi qua
   kênh bàn; Bàn Việc tải về rồi phát ở /huong-dan-ban-viec.mp4 (tram/video_dau.py). Trạng thái ở t.video_dau = {can, co, xong, vi_tri}.
   Lần đầu (can, co, chưa xong): lớp phủ toàn màn hình, phần còn lại của trang khoá (inert). Không thanh tua, không đóng, không xem nhanh;
   phát tiếp từ chỗ đã xem; xem hết thì báo máy (het) và mở trang. Video lỗi hay không tải được: không khoá, báo máy chủ (loi).
   Xem lại: màn #/man/video-ban-viec, thanh phát của trình duyệt và hàng nút chương (B134), tua thoải mái; lớp phủ lần đầu không có nút chương. Nút trên thẻ Bỏ file vào Drive hiện khi tệp đã có. */
/* B134: mốc chương (giây) của hai video, lấy từ moc.json của bộ dựng (độ dài khớp tệp đã xuất: 786,16 và 548,28 giây); tests/test_b74_video.py giữ số chương */
const VD_CHUONG={'day-du':[[18,'Mở Bàn Việc, trang chính'],[47,'Các màn của Bàn Việc'],[107,'Quản lý, theo dõi việc'],[138,'Giao việc và duyệt'],[182,'Tìm và mở tài liệu'],
    [228,'File nằm ở đâu'],[266,'Kiến thức và kỹ năng chung'],[311,'Gửi file lên'],[337,'Nhắn tin'],[359,'Lỗi thường gặp'],[402,'Hỏi đáp nhanh']],
  'nhan-vien':[[19,'Mở Bàn Việc'],[47,'Việc được giao'],[139,'Gửi file cho công ty'],[216,'Gửi sếp duyệt'],[268,'Tìm và xin file'],[326,'File của tôi ai thấy'],
    [374,'Hỏi trợ lý'],[421,'Nhắn tin'],[448,'Hỏi đáp nhanh']]};
let vdLop=null,vdHong=false;      /* vdHong: phiên trang này đã gặp video lỗi, không mở lại lớp phủ */
function vdKhoa(bat){[...document.body.children].forEach(e=>{if(e!==vdLop)e.inert=bat})}
/* thu: B136, người điều hành xem thử như sếp ('day-du') hay như nhân viên ('nhan-vien'): đúng trải nghiệm lần đầu, thêm nút Thoát xem thử;
   không ghi chỗ đang xem, không báo đã xem hết hay lỗi lên máy chủ; xem hết thì sang màn xem lại của bản đó, có nút chương. */
function vdMo(v,thu){
  const d=vdLop=document.createElement('div');d.className='dna bv-vd';d.setAttribute('role','dialog');d.setAttribute('aria-modal','true');d.setAttribute('aria-labelledby','vd-t');
  d.innerHTML='<h2 id="vd-t">Video hướng dẫn dùng Bàn Việc</h2><p class="bv-phu" id="vd-p" role="status">'+(thu?'Xem thử như '+(thu==='day-du'?'sếp':'nhân viên')+' thấy lần đầu. Không ghi vào sổ đã xem của ai.':'Xem hết một lần rồi vào Bàn Việc. Lần sau xem lại và tua thoải mái.')+'</p>'
    +'<video playsinline muted preload="auto" src="/huong-dan-ban-viec.mp4'+(thu?'?loai='+thu:'')+'" aria-label="Video hướng dẫn dùng Bàn Việc"></video>'
    +'<div class="bv-hang"><button type="button" class="dna-nut hm-nut-chinh" data-lam="phat">Tạm dừng</button><button type="button" class="dna-nut" data-lam="tieng">Bật tiếng</button>'
    +'<span class="bv-phu" id="vd-con"></span>'+(thu?'<button type="button" class="dna-nut m-vd-thoat" data-lam="thoat">Thoát xem thử</button>':'')+'</div>';
  document.body.appendChild(d);vdKhoa(true);
  const vi=d.querySelector('video'),np=d.querySelector('[data-lam=phat]'),nt=d.querySelector('[data-lam=tieng]'),con=d.querySelector('#vd-con');
  let xa=thu?0:Math.max(0,+v.vi_tri||0),luu=xa,da=false,chay=false;
  const dong=()=>{vdKhoa(false);vi.pause();vi.removeAttribute('src');vi.load();d.remove();vdLop=null};
  const loi=async ly=>{if(da)return;da=true;if(thu){dong();return HM.bao('Không phát được video xem thử: '+ly,true)}vdHong=true;dong();HM.bao('Không phát được video hướng dẫn. Bạn cứ dùng Bàn Việc, máy chủ đã được báo.',true);await HM.api.lam('video-dau',{loi:ly},false,true)};
  const phat=()=>{const p=vi.play();if(p&&p.catch)p.catch(()=>{np.textContent='Phát'})};
  vi.addEventListener('loadedmetadata',()=>{chay=true;if(xa>0&&xa<vi.duration-1)vi.currentTime=xa;phat()},{once:true});
  vi.addEventListener('seeking',()=>{if(vi.currentTime>xa+1)vi.currentTime=xa});
  vi.addEventListener('ratechange',()=>{if(vi.playbackRate>1)vi.playbackRate=1});
  vi.addEventListener('timeupdate',()=>{if(vi.seeking||vi.currentTime>xa+1.5)return;xa=Math.max(xa,vi.currentTime);
    if(vi.duration)con.textContent='Còn '+Math.max(1,Math.ceil((vi.duration-xa)/60))+' phút';
    if(!thu&&xa-luu>=5){luu=xa;HM.api.lam('video-dau',{vi_tri:Math.round(xa*10)/10},false,true)}});
  vi.addEventListener('play',()=>{np.textContent='Tạm dừng'});vi.addEventListener('pause',()=>{np.textContent='Phát'});
  vi.addEventListener('volumechange',()=>{nt.textContent=vi.muted?'Bật tiếng':'Tắt tiếng'});
  vi.addEventListener('ended',async()=>{if(da)return;da=true;if(thu){dong();location.hash='#/man/video-ban-viec/'+thu;return HM.bao('Hết video. Đây là màn xem lại, có nút chương.')}const j=await HM.api.lam('video-dau',{het:true});dong();HM.bao((j&&j.msg)||'Đã xem hết video.')});
  vi.addEventListener('error',()=>loi('Không phát được tệp video (mã '+((vi.error&&vi.error.code)||0)+').'));
  setTimeout(()=>{if(!chay)loi('Video không tải được sau 30 giây.')},30000);      /* tệp hỏng không báo error: không giữ người dùng chờ mãi */
  d.addEventListener('keydown',e=>{if(e.key==='Escape')e.preventDefault()});
  d.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;if(b.dataset.lam==='thoat'){da=true;return dong()}if(b.dataset.lam==='tieng')vi.muted=!vi.muted;else if(vi.paused)phat();else vi.pause()});
  np.focus()}
HM.api.nghe(s=>{const v=s&&s.tram&&s.tram.video_dau,n=document.getElementById('c-video-bv');
  if(n)n.hidden=!(v&&(v.co||v.loai));      /* B135: đang tải cũng hiện nút, màn mở ra cho thấy phần trăm */
  if(v&&v.can&&v.co&&!v.xong&&!vdLop&&!vdHong&&!s.tram.ban_moi)vdMo(v)});
/* B135: màn xem lại. Chưa có tệp thì báo đang tải bao nhiêu phần trăm (thanh tiến độ) hay vì sao chưa tải được; tệp vừa về thì tự hiện video. */
HM.dangKy({ten:'video-ban-viec',nhan:'Video hướng dẫn',luon:true,
  mount(goc,api,dh,tham){
    const bt=tham==='day-du'||tham==='nhan-vien'?tham:'';      /* B136: #/man/video-ban-viec/<loại>: xem lại bản xem thử của người điều hành */
    goc.innerHTML='<div class="bv-cot m-video"><section class="dna-the bd-pb" style="--mau:var(--dna-p2)"><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">Video hướng dẫn dùng Bàn Việc</h2></span><div class="bv-hang" id="vd-thu" hidden></div><div id="vd-noi"></div></section></div>';
    const noi=goc.querySelector('#vd-noi'),hang=goc.querySelector('#vd-thu');let co=null,thuCu='';
    goc.addEventListener('click',e=>{const b=e.target.closest('[data-thu]');if(b&&!b.disabled&&!vdLop)vdMo({},b.dataset.thu)});
    const ve=vd=>{
      const tk=JSON.stringify(vd.thu||{});
      if(tk!==thuCu){thuCu=tk;const t=vd.thu||{};hang.hidden=!Object.keys(t).length;      /* chỉ bàn người điều hành có thu */
        hang.innerHTML=[['day-du','Xem như sếp'],['nhan-vien','Xem như nhân viên']].filter(x=>x[0] in t)
          .map(x=>'<button type="button" class="dna-nut'+(x[0]==='day-du'?' hm-nut-chinh':'')+'" data-thu="'+x[0]+'"'+(t[x[0]]?'':' disabled')+'>'+x[1]+(t[x[0]]?'':' (đang tải)')+'</button>').join('')}
      if(bt)vd=Object.assign({},vd,{co:!!(vd.thu||{})[bt],loai:bt});
      if(vd.co){if(co)return;co=true;
        noi.innerHTML='<div class="m-video-khung"><video controls playsinline preload="metadata" src="/huong-dan-ban-viec.mp4'+(bt?'?loai='+bt:'')+'" aria-label="Video hướng dẫn dùng Bàn Việc"></video></div>'
          +'<p class="bv-phu">'+(bt?'Bản của '+(bt==='day-du'?'sếp':'nhân viên')+'. ':'')+'Bấm tên một chương để nhảy tới chương đó, hay kéo thanh dưới video để tua.</p>'
          +'<ol class="m-video-ch">'+(VD_CHUONG[vd.loai||vd.can]||[]).map(c=>'<li><button type="button" class="dna-nut" data-lam="v-nhay" data-t="'+c[0]+'">'+HM.esc(c[1])+'</button></li>').join('')+'</ol>';
        const v=this.v=noi.querySelector('video');
        HM.bam(noi,{'v-nhay':b=>{v.currentTime=+b.dataset.t;const p=v.play();if(p&&p.catch)p.catch(()=>{});v.focus()}});return}
      co=false;
      if(typeof vd.tai==='number')noi.innerHTML='<p role="status">Đang tải video về máy này: <b>'+vd.tai+'%</b>. Tải xong video tự hiện ở đây.</p>'
        +'<progress class="m-vd-tai" max="100" value="'+vd.tai+'" aria-label="Đang tải video">'+vd.tai+'%</progress>';
      else noi.innerHTML='<p role="status">'+HM.esc(vd.loi||(vd.loai?'Đang chuẩn bị tải video về máy này. Chờ một phút.':'Đang hỏi máy chủ video cho bàn này. Chờ một phút.'))+'</p>'};
    this.bo=api.nghe(s=>ve(((s||{}).tram||{}).video_dau||{}))},
  unmount(){if(this.bo)this.bo();this.bo=null;if(this.v){this.v.pause();this.v.removeAttribute('src');this.v.load();this.v=null}}
});
