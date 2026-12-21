/* ================= man/video.js: video hướng dẫn màn Kỹ năng (B81) =================
   B81: #/man/xem-video/ky-nang phát video màn Kỹ năng (van-phong/vendor/huong-dan-ky-nang.mp4): nhạc nền nhẹ và tiếng bấm tự tổng hợp, chữ nằm sẵn
   trong hình, nguồn và cách dựng lại ở cong-cu/video-ky-nang/README.md. Mốc chương khớp tổng dur các cảnh trong cong-cu/video-ky-nang/src/scenes.json
   (tests/test_b81_kho_ky_nang.py giữ). Từ giây HET_KN là đoạn cho người duyệt (sep_day.sep). Video mở ở chế độ tắt tiếng; nút Bật tiếng ngay trên
   hình, máy nhớ lựa chọn ở TIENG.
   B134: video bỏ file cũ (B74) đã bỏ. #/man/xem-video và #/man/xem-video/sep (link cũ trong bài hướng dẫn, nhật ký) chuyển sang
   video hướng dẫn dùng Bàn Việc mới (man/video-dau.js, #/man/video-ban-viec). */
const TIENG='bv-video-tieng';
const CHUONG_KN=[[0,'Kỹ năng là gì'],[18,'Năm thẻ trên màn Kỹ năng'],[42,'Cách thả kỹ năng'],[68,'Chỉ máy tôi hay Đưa vào kho'],[92,'Kho kỹ năng công ty'],[118,'Lỗi hay gặp'],[149,'Dành cho người duyệt']];
const HET_KN=149;
const laSep=t=>!!(t&&t.sep_day&&t.sep_day.sep);
/* B81: chế độ bắt buộc (bb = {vi_tri, luu(giây), het()}): màn Kỹ năng gắn màn này lên trên chính nó ở lần đầu. Phát tiếp từ vi_tri, tạm dừng và tua lui
   được, không tua tới quá chỗ đã xem, không xem nhanh. Lưu chỗ đang xem mỗi 5 giây và khi tạm dừng; xem tới hết phần của mình thì gọi het(). */
HM.dangKy({ten:'xem-video',nhan:'Video màn Kỹ năng',luon:true,duoc:()=>false,      /* B135: không thành mục riêng trong khu Hướng dẫn (trùng tên với video mới); mở từ màn Kỹ năng */
  mount(goc,api,dh,tham,bb){
    if(tham!=='ky-nang'){goc.innerHTML='';location.replace('#/man/video-ban-viec');return}      /* B134: link cũ của video bỏ file */
    const sep=laSep((api.trang()||{}).tram);
    goc.innerHTML='<div class="bv-cot m-video"><section class="dna-the bd-pb" style="--mau:var(--dna-p2)"><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">Kỹ năng của trợ lý</h2></span>'
      +'<div class="bv-hang"><button type="button" class="dna-nut hm-nut-chinh" data-lam="v-tieng">Bật tiếng</button></div>'
      +'<div class="m-video-khung"><video controls muted playsinline preload="metadata" src="/huong-dan-ky-nang.mp4" aria-label="Video hướng dẫn màn Kỹ năng. Có nhạc nền nhẹ, chữ nằm sẵn trong hình."></video></div>'
      +'<p class="bv-phu">Video có nhạc nền nhẹ. Chữ nằm sẵn trong hình nên tắt tiếng vẫn xem được. Bấm tên một đoạn để nhảy tới đoạn đó.</p>'
      +'<ol class="m-video-ch">'+CHUONG_KN.filter(c=>sep||c[0]<HET_KN).map(c=>'<li><button type="button" class="dna-nut" data-lam="v-nhay" data-t="'+c[0]+'">'+HM.esc(c[1])+'</button></li>').join('')+'</ol></section></div>';
    const v=this.v=goc.querySelector('video'),nt=goc.querySelector('[data-lam=v-tieng]');let nho=true;
    /* trình duyệt không cho tự phát có tiếng thì phát tắt tiếng, và lần tắt đó không ghi đè lựa chọn đã nhớ */
    const phat=()=>{const p=v.play();if(p&&p.catch)p.catch(e=>{if(e&&e.name==='NotAllowedError'&&!v.muted){nho=false;v.muted=true;phat()}})};
    v.addEventListener('volumechange',()=>{if(nho)HM.nho.ghi(TIENG,v.muted?'0':'1');nho=true;nt.textContent=v.muted?'Bật tiếng':'Tắt tiếng'});      /* nút loa của trình duyệt cũng đi qua đây */
    if(HM.nho.doc(TIENG)==='1')v.muted=false;
    if(!sep)v.addEventListener('timeupdate',()=>{if(v.currentTime>HET_KN-.4){v.pause();v.currentTime=HET_KN-.5;if(bb)xong()}});
    let xa=0,luuLuc=0,da=false;
    const xong=()=>{if(da)return;da=true;bb.het()};
    const ds=CHUONG_KN.filter(c=>sep||c[0]<HET_KN),cuoi=i=>i+1<ds.length?ds[i+1][0]:(sep?(v.duration||1e9):HET_KN);
    const doan=()=>{if(bb&&bb.doan)bb.doan(ds.filter((c,i)=>cuoi(i)<=xa+1).length,ds.length)};      /* B83: "Đã xem x/y đoạn" trên lớp video bắt buộc */
    const moCh=()=>{goc.querySelectorAll('[data-lam=v-nhay]').forEach(b=>{b.disabled=+b.dataset.t>xa+1});doan()};      /* lần đầu: chỉ nhảy tới đoạn đã xem */
    if(bb){xa=Math.max(0,+bb.vi_tri||0);luuLuc=xa;
      v.addEventListener('loadedmetadata',()=>{if(xa>0&&xa<v.duration-1)v.currentTime=xa},{once:true});
      v.addEventListener('seeking',()=>{if(v.currentTime>xa+1){v.currentTime=xa;HM.bao('Lần đầu chưa tua tới được. Xem hết một lần rồi tua thoải mái.')}});
      v.addEventListener('ratechange',()=>{if(v.playbackRate>1)v.playbackRate=1});
      v.addEventListener('timeupdate',()=>{if(v.seeking||v.currentTime>xa+1.5)return;xa=Math.max(xa,v.currentTime);moCh();if(xa-luuLuc>=5){luuLuc=xa;bb.luu(xa)}});
      v.addEventListener('pause',()=>{if(!da&&xa>luuLuc){luuLuc=xa;bb.luu(xa)}});
      v.addEventListener('ended',xong);
      moCh();this.xa=()=>xa}
    v.addEventListener('error',()=>{HM.bao('Không phát được video. Đóng Bàn Việc rồi mở lại.',true);if(bb&&bb.loi)bb.loi()});      /* bắt buộc mà video hỏng: không khoá màn */
    HM.bam(goc,{'v-nhay':b=>{if(bb&&+b.dataset.t>xa+1)return HM.bao('Lần đầu chưa tua tới được. Xem hết một lần rồi tua thoải mái.');v.currentTime=+b.dataset.t;phat();v.focus()},'v-tieng':()=>{v.muted=!v.muted}});
    phat();      /* người dùng vừa bấm để tới đây; chưa từng bấm Bật tiếng thì video phát tắt tiếng */
  },
  unmount(){this.xa=null;if(this.v){this.v.pause();this.v.removeAttribute('src');this.v.load();this.v=null}}
});
