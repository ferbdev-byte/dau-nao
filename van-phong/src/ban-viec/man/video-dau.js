/* ================= man/video-dau.js: video hướng dẫn lần đầu mở Bàn Việc (B133) =================
   Máy chủ chọn video cho bàn (bản đầy đủ cho người quyền cao nhất, bản nhân viên cho các bàn khác, bàn người điều hành không cần) và gửi qua
   kênh bàn; Bàn Việc tải về rồi phát ở /huong-dan-ban-viec.mp4 (tram/video_dau.py). Trạng thái ở t.video_dau = {can, co, xong, vi_tri}.
   Lần đầu (can, co, chưa xong): lớp phủ toàn màn hình, phần còn lại của trang khoá (inert). Không thanh tua, không đóng, không xem nhanh;
   phát tiếp từ chỗ đã xem; xem hết thì báo máy (het) và mở trang. Video lỗi hay không tải được: không khoá, báo máy chủ (loi).
   Xem lại: màn #/man/video-ban-viec, thanh phát của trình duyệt, tua thoải mái. Nút trên thẻ Bỏ file vào Drive hiện khi tệp đã có. */
let vdLop=null,vdHong=false;      /* vdHong: phiên trang này đã gặp video lỗi, không mở lại lớp phủ */
function vdKhoa(bat){[...document.body.children].forEach(e=>{if(e!==vdLop)e.inert=bat})}
function vdMo(v){
  const d=vdLop=document.createElement('div');d.className='dna bv-vd';d.setAttribute('role','dialog');d.setAttribute('aria-modal','true');d.setAttribute('aria-labelledby','vd-t');
  d.innerHTML='<h2 id="vd-t">Video hướng dẫn dùng Bàn Việc</h2><p class="bv-phu" id="vd-p" role="status">Xem hết một lần rồi vào Bàn Việc. Lần sau xem lại và tua thoải mái.</p>'
    +'<video playsinline muted preload="auto" src="/huong-dan-ban-viec.mp4" aria-label="Video hướng dẫn dùng Bàn Việc"></video>'
    +'<div class="bv-hang"><button type="button" class="dna-nut hm-nut-chinh" data-lam="phat">Tạm dừng</button><button type="button" class="dna-nut" data-lam="tieng">Bật tiếng</button>'
    +'<span class="bv-phu" id="vd-con"></span></div>';
  document.body.appendChild(d);vdKhoa(true);
  const vi=d.querySelector('video'),np=d.querySelector('[data-lam=phat]'),nt=d.querySelector('[data-lam=tieng]'),con=d.querySelector('#vd-con');
  let xa=Math.max(0,+v.vi_tri||0),luu=xa,da=false,chay=false;
  const dong=()=>{vdKhoa(false);vi.pause();vi.removeAttribute('src');vi.load();d.remove();vdLop=null};
  const loi=async ly=>{if(da)return;da=true;vdHong=true;dong();HM.bao('Không phát được video hướng dẫn. Bạn cứ dùng Bàn Việc, máy chủ đã được báo.',true);await HM.api.lam('video-dau',{loi:ly},false,true)};
  const phat=()=>{const p=vi.play();if(p&&p.catch)p.catch(()=>{np.textContent='Phát'})};
  vi.addEventListener('loadedmetadata',()=>{chay=true;if(xa>0&&xa<vi.duration-1)vi.currentTime=xa;phat()},{once:true});
  vi.addEventListener('seeking',()=>{if(vi.currentTime>xa+1)vi.currentTime=xa});
  vi.addEventListener('ratechange',()=>{if(vi.playbackRate>1)vi.playbackRate=1});
  vi.addEventListener('timeupdate',()=>{if(vi.seeking||vi.currentTime>xa+1.5)return;xa=Math.max(xa,vi.currentTime);
    if(vi.duration)con.textContent='Còn '+Math.max(1,Math.ceil((vi.duration-xa)/60))+' phút';
    if(xa-luu>=5){luu=xa;HM.api.lam('video-dau',{vi_tri:Math.round(xa*10)/10},false,true)}});
  vi.addEventListener('play',()=>{np.textContent='Tạm dừng'});vi.addEventListener('pause',()=>{np.textContent='Phát'});
  vi.addEventListener('volumechange',()=>{nt.textContent=vi.muted?'Bật tiếng':'Tắt tiếng'});
  vi.addEventListener('ended',async()=>{if(da)return;da=true;const j=await HM.api.lam('video-dau',{het:true});dong();HM.bao((j&&j.msg)||'Đã xem hết video.')});
  vi.addEventListener('error',()=>loi('Không phát được tệp video (mã '+((vi.error&&vi.error.code)||0)+').'));
  setTimeout(()=>{if(!chay)loi('Video không tải được sau 30 giây.')},30000);      /* tệp hỏng không báo error: không giữ người dùng chờ mãi */
  d.addEventListener('keydown',e=>{if(e.key==='Escape')e.preventDefault()});
  d.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;if(b.dataset.lam==='tieng')vi.muted=!vi.muted;else if(vi.paused)phat();else vi.pause()});
  np.focus()}
HM.api.nghe(s=>{const v=s&&s.tram&&s.tram.video_dau,n=document.getElementById('c-video-bv');
  if(n)n.hidden=!(v&&v.co);
  if(v&&v.can&&v.co&&!v.xong&&!vdLop&&!vdHong&&!s.tram.ban_moi)vdMo(v)});
HM.dangKy({ten:'video-ban-viec',nhan:'Video hướng dẫn Bàn Việc',luon:true,
  mount(goc,api){const vd=((api.trang()||{}).tram||{}).video_dau||{};
    goc.innerHTML='<div class="bv-cot m-video"><section class="dna-the bd-pb" style="--mau:var(--dna-p2)"><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">Video hướng dẫn dùng Bàn Việc</h2></span>'
      +(vd.co?'<div class="m-video-khung"><video controls playsinline preload="metadata" src="/huong-dan-ban-viec.mp4" aria-label="Video hướng dẫn dùng Bàn Việc"></video></div>'
        +'<p class="bv-phu">Kéo thanh dưới video để tua tới đoạn cần xem.</p>'
        :'<p>Máy này chưa có video. Video tự tải về khi Bàn Việc nối được máy chủ.</p>')+'</section></div>';
    this.v=goc.querySelector('video')},
  unmount(){if(this.v){this.v.pause();this.v.removeAttribute('src');this.v.load();this.v=null}}
});
