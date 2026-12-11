/* ================= man/video.js: video hướng dẫn bỏ file vào Drive (B74) =================
   Một tệp MP4 đi kèm Bàn Việc (van-phong/vendor/huong-dan-bo-file.mp4, có nhạc nền và tiếng bấm tự tổng hợp, chữ nằm sẵn trong hình; nguồn và cách dựng lại ở
   cong-cu/video-bo-file/README.md). Màn "xem-video" phát tệp đó, có nút chương để nhảy; mở từ nút Xem video hướng dẫn trên thẻ Bỏ file vào Drive
   và từ màn Hướng dẫn, kể cả khi một màn chặn đang đứng (luon). Đoạn từ giây HET chỉ dành cho người có khung "Sau khi bỏ file" (sep_day.sep):
   người khác xem tới HET là hết. Video luôn mở ở chế độ tắt tiếng (văn phòng có người khác); nút Bật tiếng nằm ngay trên hình, không phải cuộn mới thấy, máy nhớ lựa chọn ở TIENG.
   Lần mở Bàn Việc đầu tiên sau khi lên bản này: một thẻ nổi ở cuối trang mời xem (Xem ngay, Xem sau, Bỏ qua). Thẻ không chặn trang, không hiện
   khi đang có màn chặn, dải bản mới, hộp thoại hay việc đang gửi. Máy này nhớ ở KHOA: 'xong' là không mời nữa; Xem sau thì lần mở sau mời lại,
   tối đa ba lần. */
const KHOA='bv-video-bo-file',TIENG='bv-video-tieng',HET=126;
/* mốc chương theo giây: khớp tổng dur các cảnh trong cong-cu/video-bo-file/src/scenes.json (tests/test_b74_video.py giữ) */
const CHUONG=[[0,'Drive là gì'],[16,'Ba thư mục'],[51,'Cách bỏ file'],[85,'Sau khi bỏ file'],[99,'Lỗi hay gặp'],[126,'Dành cho người duyệt']];
const laSep=t=>!!(t&&t.sep_day&&t.sep_day.sep);
/* B81: #/man/xem-video/ky-nang phát video màn Kỹ năng (van-phong/vendor/huong-dan-ky-nang.mp4), dựng cùng cách với video bỏ file: nhạc nền nhẹ và tiếng bấm
   tự tổng hợp, chữ nằm sẵn trong hình, nguồn và cách dựng lại ở cong-cu/video-ky-nang/README.md. Mốc chương khớp tổng dur các cảnh trong
   cong-cu/video-ky-nang/src/scenes.json (tests/test_b81_kho_ky_nang.py giữ). Từ giây HET_KN là đoạn cho người duyệt. */
const CHUONG_KN=[[0,'Kỹ năng là gì'],[18,'Năm thẻ trên màn Kỹ năng'],[42,'Cách thả kỹ năng'],[68,'Chỉ máy tôi hay Đưa vào kho'],[92,'Kho kỹ năng công ty'],[118,'Lỗi hay gặp'],[149,'Dành cho người duyệt']];
const HET_KN=149;
/* B81: chế độ bắt buộc (bb = {vi_tri, luu(giây), het()}): màn Kỹ năng gắn màn này lên trên chính nó ở lần đầu. Phát tiếp từ vi_tri, tạm dừng và tua lui
   được, không tua tới quá chỗ đã xem, không xem nhanh. Lưu chỗ đang xem mỗi 5 giây và khi tạm dừng; xem tới hết phần của mình thì gọi het(). */
HM.dangKy({ten:'xem-video',nhan:'Video hướng dẫn',luon:true,
  mount(goc,api,dh,tham,bb){const sep=laSep((api.trang()||{}).tram),kn=tham==='ky-nang';
    goc.innerHTML='<div class="bv-cot m-video"><section class="dna-the bd-pb" style="--mau:var(--dna-p2)"><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">'+(kn?'Kỹ năng của trợ lý':'Bỏ file vào Drive')+'</h2></span>'
      +'<div class="bv-hang"><button type="button" class="dna-nut hm-nut-chinh" data-lam="v-tieng">Bật tiếng</button></div>'
      +(kn?'<div class="m-video-khung"><video controls muted playsinline preload="metadata" src="/huong-dan-ky-nang.mp4" aria-label="Video hướng dẫn màn Kỹ năng. Có nhạc nền nhẹ, chữ nằm sẵn trong hình."></video></div>'
          +'<p class="bv-phu">Video có nhạc nền nhẹ. Chữ nằm sẵn trong hình nên tắt tiếng vẫn xem được. Bấm tên một đoạn để nhảy tới đoạn đó.</p>'
        :'<div class="m-video-khung"><video controls muted playsinline preload="metadata" src="/huong-dan-bo-file.mp4" aria-label="Video hướng dẫn bỏ file vào Drive. Có nhạc nền nhẹ, chữ nằm sẵn trong hình."></video></div>'
          +'<p class="bv-phu">Video có nhạc nền nhẹ. Chữ nằm sẵn trong hình nên tắt tiếng vẫn xem được. Bấm vào hình để dừng hay phát tiếp. Bấm tên một đoạn để nhảy tới đoạn đó.</p>')
      +'<ol class="m-video-ch">'+(kn?CHUONG_KN.filter(c=>sep||!HET_KN||c[0]<HET_KN):CHUONG.filter(c=>sep||c[0]<HET)).map(c=>'<li><button type="button" class="dna-nut" data-lam="v-nhay" data-t="'+c[0]+'">'+HM.esc(c[1])+'</button></li>').join('')+'</ol></section></div>';
    const v=this.v=goc.querySelector('video'),nt=goc.querySelector('[data-lam=v-tieng]');let nho=true;
    /* trình duyệt không cho tự phát có tiếng thì phát tắt tiếng, và lần tắt đó không ghi đè lựa chọn đã nhớ */
    const phat=()=>{const p=v.play();if(p&&p.catch)p.catch(e=>{if(e&&e.name==='NotAllowedError'&&!v.muted){nho=false;v.muted=true;phat()}})};
    v.addEventListener('volumechange',()=>{if(nho)HM.nho.ghi(TIENG,v.muted?'0':'1');nho=true;nt.textContent=v.muted?'Bật tiếng':'Tắt tiếng'});      /* nút loa của trình duyệt cũng đi qua đây */
    if(HM.nho.doc(TIENG)==='1')v.muted=false;
    if(!sep&&!kn)v.addEventListener('timeupdate',()=>{if(v.currentTime>HET-.4){v.pause();v.currentTime=HET-.5}});      /* dừng ở câu chốt, trước đoạn của người duyệt */
    if(kn&&!sep&&HET_KN)v.addEventListener('timeupdate',()=>{if(v.currentTime>HET_KN-.4){v.pause();v.currentTime=HET_KN-.5;if(bb)xong()}});
    let xa=0,luuLuc=0,da=false;
    const xong=()=>{if(da)return;da=true;bb.het()};
    const ds=(kn?CHUONG_KN.filter(c=>sep||!HET_KN||c[0]<HET_KN):CHUONG.filter(c=>sep||c[0]<HET)),cuoi=i=>i+1<ds.length?ds[i+1][0]:(sep?(v.duration||1e9):kn?HET_KN:HET);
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
    if(tham==='sep'&&sep)v.currentTime=HET;
    phat();      /* người dùng vừa bấm để tới đây; chưa từng bấm Bật tiếng thì video phát tắt tiếng */
  },
  unmount(){this.xa=null;if(this.v){this.v.pause();this.v.removeAttribute('src');this.v.load();this.v=null}}
});
/* lời mời lần đầu: xét đúng một lần mỗi lần mở trang, ở trạng thái đầu tiên máy trả về */
let bo=null,xet=false;
const chan=t=>!!t.ban_moi||Object.values(HM.man).some(o=>{try{return o.chan&&o.chan(t)}catch(e){return false}});
function moi(t){
  const n=HM.nho.doc(KHOA);
  if(n==='xong'||HM.nho.doc('bv-hd')!=='1'||/^#\/man\//.test(location.hash)||HM.dangBan()||chan(t))return;
  const d=document.createElement('section');d.className='dna bv-video-moi';d.setAttribute('aria-label','Video hướng dẫn mới');
  d.innerHTML='<h2>Video 2 phút: bỏ file vào Drive</h2><p>Ba thư mục trong Drive để làm gì, file mới bỏ vào đâu.</p><div class="bv-hang"><button type="button" class="dna-nut" value="bo">Bỏ qua</button>'
    +'<button type="button" class="dna-nut" value="sau">Xem sau</button><button type="button" class="dna-nut hm-nut-chinh" value="xem">Xem ngay</button></div>';
  let thoi=()=>{};
  const rut=()=>{removeEventListener('hashchange',doi);thoi();d.remove()},dong=gt=>{HM.nho.ghi(KHOA,gt);rut()};
  function sau(){const k=(+n||0)+1;dong(k>=3?'xong':String(k))}
  function doi(){if(/^#[/]man[/]/.test(location.hash))sau()}      /* sang màn khác cũng tính là Xem sau: thẻ không đè lên màn đó */
  d.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;if(b.value==='sau')return sau();dong('xong');if(b.value==='xem')HM.dh.mo('xem-video')});
  addEventListener('hashchange',doi);HM.$('bv').appendChild(d);
  thoi=HM.api.nghe(s=>{if(s&&s.tram&&chan(s.tram))rut()})}      /* màn chặn hay dải bản mới vừa tới: thẻ rút, không ghi nhớ gì, lần mở sau mời lại */
bo=HM.api.nghe(s=>{if(xet||!s||!s.tram)return;xet=true;if(bo)bo();moi(s.tram)});
