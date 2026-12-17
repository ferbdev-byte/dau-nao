/* ================= host-moi/man/nhom-facebook.js: màn Nhóm Facebook (B96), duyệt bài chờ của nhóm, trong khu Website & SEO =================
   Chỉ trên trang điều hành Host. Dữ liệu lấy bằng lệnh nh_xem của phòng website (thienkhu/phong/nhom_fb.py); lấy lại mỗi 20 giây khi màn mở.
   Chế độ đề xuất (mặc định): máy chủ chỉ đề xuất; người bấm Làm theo đề xuất hay Duyệt/Từ chối từng bài thì máy chủ mới bấm trên Facebook.
   Chế độ tự động bật được khi đã chạy 7 ngày hay khi đề xuất đúng từ 90% trên 10 bài chủ đã quyết (máy chủ kiểm). Nhật ký: mỗi bài đã xử lý có ảnh chụp, quyết định, lý do.
   Chữ bài là dữ liệu người ngoài viết: mọi chữ qua HM.esc; ảnh chỉ nhận data:image/jpeg;base64, lấy qua lệnh nh_anh khi cần.
   Ô Đăng nhập Facebook: hình trang đăng nhập trong Chrome ẩn của máy host (nh_dn_anh mỗi giây), cú bấm và phím người gõ chuyển thẳng sang Chrome
   (nh_dn_bam, nh_dn_go, nh_dn_phim) theo đúng thứ tự. Trang không giữ chữ gõ: gửi xong là bỏ. */
(()=>{
  let w=null,api=null,hen=0,D=null,loi='',dangLay=false,dnMo=false,henDn=0,hang='',henGo=0,xep=Promise.resolve();
  const E=HM.esc,ANH={},MO=new Set();
  const QC={duyet:'Duyệt','tu-choi':'Từ chối',xem:'Để người xem'};
  const QT={duyet:'ready','tu-choi':'loi',xem:'wait'};
  const TC={cho:'Đang chờ','da-duyet':'Đã duyệt','da-tu-choi':'Đã từ chối',het:'Không còn chờ',loi:'Bấm lỗi'};
  const lam=(lenh,gia,im)=>api.lam(Object.assign({do:'phong',ma:'website',lenh},gia!=null?{gia_tri:gia}:{}),im);
  const PHIM=['Enter','Backspace','Tab','Delete','ArrowLeft','ArrowRight'];
  const luc=t=>t?HM.gio(t)+' '+HM.ngay(t):'';
  const anhOk=u=>/^data:image\/jpeg;base64,[A-Za-z0-9+/=]+$/.test(u||'');
  const loai=l=>l==='ca-nhan'?'cá nhân':l==='trang'?'Trang':'';

  function anh(b){const u=ANH[b.ma];if(!b.co_anh)return '<p class="nh-khong">Không chụp được bài này.</p>';
    return u?'<img class="nh-anh" src="'+u+'" alt="'+E('Ảnh chụp bài của '+(b.tac_gia||'người đăng'))+'">':'<p class="nh-khong">'+(u===''?'Không lấy được ảnh.':'Đang lấy ảnh…')+'</p>'}

  function dau(b){return '<header><h4>'+E(b.tac_gia||'Không rõ tác giả')+'</h4>'+HM.ui.chip({ten:QC[b.de_xuat]+(b.de_xuat==='xem'?'':' '+(b.do_chac||0)+'%'),tt:QT[b.de_xuat]||'off'})+'</header>'
    +'<p class="hm-mo">'+E([loai(b.loai),b.gio,b.so_anh?b.so_anh+' ảnh':'',b.nguon==='luat'?'luật cứng':b.nguon==='loi'?'Claude chưa chấm':'Claude chấm','mã '+b.ma].filter(Boolean).join(' · '))+'</p>'
    +'<p class="nh-ly">'+E(b.ly_do||'')+'</p>'}

  function baiCho(b){const ban=!!D.dang;
    return '<article class="nh-bai">'+dau(b)+(b.tt==='loi'?'<p class="nh-loi">'+E('Lần bấm trước lỗi: '+(b.loi||''))+'</p>':'')
      +'<p class="nh-chu">'+E(HM.ngan(b.chu||'(bài không có chữ)',600))+'</p>'+anh(b)
      +'<div class="nh-nut">'+HM.ui.nut('Duyệt',{loai:b.de_xuat==='duyet'?'chinh':'',tat:ban,du:{nh:'duyet',ma:b.ma}})
      +HM.ui.nut('Từ chối',{loai:b.de_xuat==='tu-choi'?'nguy':'',tat:ban,du:{nh:'tu-choi',ma:b.ma}})+'</div></article>'}

  function baiXong(b){const mo=MO.has(b.ma);
    return '<details class="nh-xong" data-ma="'+E(b.ma)+'"'+(mo?' open':'')+'><summary>'+E(luc(b.luc_lam||b.luc)+' · '+(b.tac_gia||'')+' · '+(TC[b.tt]||b.tt)
      +(b.ai_lam?' ('+(b.ai_lam==='tu-dong'?'máy chủ tự làm':'anh bấm')+')':'')+' · đề xuất '+(QC[b.de_xuat]||''))+'</summary>'
      +dau(b)+'<p class="nh-chu">'+E(HM.ngan(b.chu||'',600))+'</p>'+(mo?anh(b):'')+'</details>'}

  function chuaDat(){return HM.ui.the({tieu:'Chưa đặt nhóm cần duyệt',lop:'nh-the',mau:'var(--dna-cho)',
    phu:'Thêm dòng "facebook_nhom_duyet": "<mã nhóm>" vào cau-hinh.json rồi khởi động lại máy chủ. Mã nhóm là dãy số sau facebook.com/groups/.'})}

  function cachChay(){const td=D.che_do==='tu-dong';
    return HM.ui.the({tieu:'Cách chạy',phai:td?'Tự động':'Đề xuất',lop:'nh-the',mau:'var(--dna-p3)',
      phu:'Mỗi 2 giờ, 7h tới 21h, máy chủ đọc bài chờ trong Chrome riêng chạy ẩn trên máy host. Mỗi lượt bấm tối đa '+D.toi_da+' bài. '
        +(td?'Máy chủ tự bấm bài chắc từ '+D.nguong+'%, bài không chắc để anh xem.':'Máy chủ chỉ đề xuất. Anh bấm thì máy chủ mới làm trên Facebook.'),
      noi:(D.dang_nhap?'<p class="nh-loi">Cần đăng nhập lại Facebook. Lịch đọc bài dừng tới khi anh đăng nhập. Bấm Đăng nhập Facebook rồi đăng nhập ngay trên hình hiện ra (nên dùng tài khoản phụ).</p>'
          :D.tai_khoan?'<p class="hm-mo">'+E('Đã đăng nhập: '+D.tai_khoan)+'</p>':'')
        +(D.loi?'<p class="nh-loi">'+E('Lượt trước dừng: '+D.loi)+'</p>':'')
        +'<p class="hm-mo">'+E('Đề xuất đúng '+D.dung+'/'+D.tong+' bài anh đã quyết. Lượt đọc gần nhất: '+(D.lan_cuoi?luc(D.lan_cuoi):'chưa có')+'.')+'</p>'
        +'<div class="nh-nut">'+HM.ui.nut('Đọc bài chờ ngay',{tat:!!D.dang||D.tam_dung,du:{nh:'luot'}})+HM.ui.nut(D.tai_khoan||D.dang_nhap?'Đăng nhập lại Facebook':'Đăng nhập Facebook',{tat:!!D.dang||D.dn,du:{nh:'dang-nhap'}})
        +(td?HM.ui.nut('Về chế độ đề xuất',{du:{nh:'che-do',ma:'de-xuat'}}):HM.ui.nut('Bật tự động',{tat:!D.tu_dong_duoc,du:{nh:'che-do',ma:'tu-dong'}}))+'</div>'
        +(td?'':'<p class="hm-mo">'+E(D.tu_dong_ly||'')+'</p>')})}

  function ve(){if(!w)return;const tt=w.querySelector('.nh-tt');
    if(!D){HM.dat(tt,E(loi||'Đang lấy dữ liệu từ máy chủ…'));tt.classList.toggle('loi',!!loi);return}
    HM.dat(tt,E(loi||(!D.co?'Chưa đặt nhóm.':D.dang?'Máy chủ đang làm việc trong Chrome…':D.tam_dung?'Duyệt nhóm đang tạm dừng.':'Duyệt nhóm đang chạy theo lịch.')));
    tt.classList.toggle('loi',!!loi);
    HM.dat(w.querySelector('.nh-dung'),D.co?(D.tam_dung?HM.ui.nut('Chạy lại',{loai:'chinh',du:{nh:'dung'}}):HM.ui.nut('Tạm dừng',{loai:'nguy',du:{nh:'dung'}})):'');
    if(!D.co){HM.dat(w.querySelector('.nh-ds'),chuaDat());return}
    const ds=D.bai||[],cho=ds.filter(b=>b.tt==='cho'||b.tt==='loi'),xong=ds.filter(b=>b.tt!=='cho'&&b.tt!=='loi');
    const deXuat=cho.filter(b=>b.tt==='cho'&&(b.de_xuat==='duyet'||b.de_xuat==='tu-choi')).length;
    const choThe=HM.ui.the({tieu:'Bài đang chờ',phai:cho.length+' bài',lop:'nh-the',mau:'var(--dna-p4)',
      phu:'Mỗi bài: người đăng, chữ, ảnh chụp, đề xuất và lý do. Trước mỗi cú bấm máy chủ đọc lại tên người đăng và đầu bài.',
      noi:(deXuat?'<div class="nh-nut">'+HM.ui.nut('Làm theo đề xuất ('+deXuat+' bài)',{loai:'chinh',tat:!!D.dang,du:{nh:'theo'}})+'</div>':'')
        +(cho.length?cho.map(baiCho).join(''):HM.ui.rong('Không có bài nào đang chờ.'))});
    const nk=HM.ui.the({tieu:'Nhật ký bài đã xử lý',phai:xong.length+' bài',lop:'nh-the',mau:'var(--dna-p2)',
      phu:'Bấm vào một dòng để xem ảnh chụp, quyết định và lý do.',noi:xong.length?xong.map(baiXong).join(''):HM.ui.rong('Chưa xử lý bài nào.')});
    const cs=D.chia_se||[];          // B104: video Reel của page chia sẻ vào nhóm này
    const chiaSe=HM.ui.the({tieu:'Chia sẻ video vào nhóm',phai:D.chia_se_bat?'Đang bật':'Đang tắt',lop:'nh-the',mau:'var(--dna-p6)',
      phu:D.chia_se_bat?'Video Reel đã lên page thì máy chủ chia sẻ vào nhóm này kèm một câu dẫn ngắn. Mỗi ngày tối đa một lần, từ 7 giờ tới 21 giờ, chỉ nhóm này. Tạm dừng cũng dừng việc này.'
        :'Đang tắt: video Reel chỉ đăng lên page, máy chủ không chia sẻ vào nhóm.',
      noi:'<div class="nh-nut">'+HM.ui.nut(D.chia_se_bat?'Tắt chia sẻ vào nhóm':'Bật chia sẻ vào nhóm',{loai:D.chia_se_bat?'nguy':'',tat:!!D.dang,du:{nh:'chia-se'}})+'</div>'
        +HM.ui.bang(['Lúc','Video','Kết quả'],cs.map(x=>[E(HM.gio(x.luc)+' '+HM.ngay(x.luc)),E(HM.ngan(x.tieu_de||'',80)),E(x.kq==='ok'?'Đã chia sẻ':'Không được. '+(x.ly||''))]),
        'Chưa chia sẻ video nào.')});
    const T=D.td;                   // B126: tin tuyển dụng vào nhóm việc làm
    const KQ={ok:'Đã đăng',cho:'Bỏ qua: còn bài chờ duyệt',thay:'Bỏ qua: đã có bài 7 ngày qua',loi:'Không đăng được',chan:'Facebook chặn'};
    const tuyen=!T?'':HM.ui.the({tieu:'Tin tuyển dụng vào nhóm việc làm',phai:T.bat?'Hôm nay '+T.hom_nay+'/'+T.toi_da+' nhóm':'Đang tắt',lop:'nh-the',mau:'var(--dna-p5)',
      phu:(T.dung?'Facebook chặn hôm nay: '+T.dung+' ':T.thieu?'Còn thiếu '+T.thieu+'. Đặt tệp vào '+T.thu_muc+'. ':'')
        +(T.bat?'Mỗi sáng 7 giờ 30 tới 10 giờ 30, tối đa '+T.toi_da+' nhóm, cách nhau 15 phút. Mỗi nhóm một lần mỗi 7 ngày. Đang có '+T.so_nhom+' nhóm việc làm.'
          :'Đang tắt: máy chủ không đăng tin tuyển dụng vào nhóm nào.'),
      noi:'<div class="nh-nut">'+HM.ui.nut(T.bat?'Tắt tin tuyển dụng':'Bật tin tuyển dụng',{loai:T.bat?'nguy':'',tat:!!D.dang,du:{nh:'td'}})+'</div>'
        +HM.ui.bang(['Lúc','Nhóm','Kết quả'],(T.dang||[]).map(x=>[E(HM.gio(x.luc)+' '+HM.ngay(x.luc)),E(HM.ngan(x.ten||'',60)),
          E((KQ[x.kq]||x.kq)+(x.mo?' (câu mở '+x.mo+')':'')+'. '+(x.ly||''))]),'Chưa đăng tin tuyển dụng nào.')});
    HM.dat(w.querySelector('.nh-ds'),cachChay()+choThe+chiaSe+tuyen+nk);
    layAnh()}

  async function layAnh(){if(dangLay||!w||!D)return;
    const b=(D.bai||[]).find(b=>b.co_anh&&!(b.ma in ANH)&&(b.tt==='cho'||b.tt==='loi'||MO.has(b.ma)));if(!b)return;
    dangLay=true;const j=await lam('nh_anh',b.ma);dangLay=false;if(!w)return;
    ANH[b.ma]=anhOk(j.anh)?j.anh:'';ve()}

  async function nap(){clearTimeout(hen);const j=await lam('nh_xem');if(!w)return;
    if(j.error)loi=j.error;else{loi='';D=j.nhom||null}ve();dnTheo(!!(D&&D.dn));hen=setTimeout(nap,20000)}

  /* ---------- ô Đăng nhập Facebook ---------- */
  function dnTheo(mo){if(!w||mo===dnMo)return;dnMo=mo;const o=w.querySelector('.nh-dn');o.hidden=!mo;clearTimeout(henDn);
    if(mo){HM.dat(o.querySelector('.nh-dn-tt'),'Đang lấy hình trang đăng nhập…');dnHinh()}else{hang='';o.querySelector('img').removeAttribute('src')}}
  async function dnHinh(){clearTimeout(henDn);if(!w||!dnMo)return;const j=await lam('nh_dn_anh',null,true);if(!w||!dnMo)return;
    const tt=w.querySelector('.nh-dn-tt');
    if(j.xong){dnTheo(false);await nap();HM.dat(w.querySelector('.nh-tt'),E(j.msg||j.error||''));return}
    if(j.error&&/đã đóng/.test(j.error)){dnTheo(false);nap();return}
    if(anhOk(j.anh))w.querySelector('.nh-dn img').src=j.anh;
    HM.dat(tt,E(j.error||'Hình cập nhật mỗi giây.'));tt.classList.toggle('loi',!!j.error);henDn=setTimeout(dnHinh,1000)}
  /* mọi thao tác đi theo một hàng để Chrome nhận đúng thứ tự gõ */
  const gui=(lenh,gia)=>{xep=xep.then(async()=>{const j=await lam(lenh,gia,true);if(!w)return;
    if(j.xong){dnTheo(false);await nap();HM.dat(w.querySelector('.nh-tt'),E(j.msg||j.error||''));return}
    if(j.error){const tt=w.querySelector('.nh-dn-tt');HM.dat(tt,E(j.error));tt.classList.add('loi')}});return xep};
  function xa(){clearTimeout(henGo);if(!hang)return;const t=hang;hang='';gui('nh_dn_go',t)}
  function hinhSom(){clearTimeout(henDn);henDn=setTimeout(dnHinh,350)}
  function dnBam(e){if(!dnMo)return;const i=e.target.closest('.nh-dn-man img');if(!i)return;const r=i.getBoundingClientRect();if(!r.width||!r.height)return;
    const f=v=>Math.min(1,Math.max(0,v)).toFixed(4);xa();gui('nh_dn_bam',f((e.clientX-r.left)/r.width)+','+f((e.clientY-r.top)/r.height));
    w.querySelector('.nh-dn-man').focus();hinhSom()}
  function dnPhim(e){if(!dnMo||!e.target.closest('.nh-dn-man')||e.ctrlKey||e.metaKey||e.altKey||e.isComposing)return;
    if(e.key.length===1){e.preventDefault();e.stopPropagation();hang+=e.key;clearTimeout(henGo);henGo=setTimeout(()=>{xa();hinhSom()},150);return}
    if(PHIM.includes(e.key)){e.preventDefault();e.stopPropagation();xa();gui('nh_dn_phim',e.key);hinhSom()}}
  function dnDan(e){if(!dnMo||!e.target.closest('.nh-dn-man'))return;e.preventDefault();
    const t=((e.clipboardData&&e.clipboardData.getData('text'))||'').replace(/[\r\n]+/g,'').slice(0,200);if(t){xa();gui('nh_dn_go',t);hinhSom()}}

  function mo(e){const d=e.target.closest&&e.target.closest('details.nh-xong');if(!d)return;
    const ma=d.dataset.ma;if(d.open)MO.add(ma);else MO.delete(ma);ve()}

  async function bam(e){const b=e.target.closest('[data-nh]');if(!b||!w)return;const k=b.dataset.nh,ma=b.dataset.ma||'';
    if(k==='dn-dong'){b.disabled=true;await gui('nh_dn_dong');if(!w)return;b.disabled=false;dnTheo(false);return nap()}
    const L={dung:['nh_tam_dung'],luot:['nh_luot'],'dang-nhap':['nh_dang_nhap'],theo:['nh_lam_theo'],duyet:['nh_duyet',ma],'tu-choi':['nh_tu_choi',ma],'che-do':['nh_che_do',ma],'chia-se':['nh_chia_se_bat'],td:['nh_td_bat']}[k];
    if(!L)return;b.disabled=true;
    const j=await lam(L[0],L[1]);if(!w)return;b.disabled=false;
    loi=j.error||'';await nap();if(!j.error&&j.msg)HM.dat(w.querySelector('.nh-tt'),E(j.msg))}

  HM.dangKy({ten:'nhom-facebook',nhan:'Nhóm Facebook',nhom:'Phòng ban',tu:'nhom facebook duyet bai cho kiem duyet tu choi do cu thanh ly',
    mount(noi,a){api=a;w=document.createElement('div');w.className='m-c m-nhom-facebook';
      w.innerHTML='<header class="m-dau"><i class="dna-cham" aria-hidden="true"></i><h3>Nhóm Facebook</h3><span class="nh-dung"></span>'
        +'<a class="dna-nut" href="#/man/truyen-thong">Truyền thông Facebook</a><p class="nh-tt" role="status"></p></header>'
        +'<section class="nh-dn" hidden aria-labelledby="nh-dn-tieu"><header><h4 id="nh-dn-tieu">Đăng nhập Facebook</h4>'+HM.ui.nut('Đóng',{du:{nh:'dn-dong'}})+'</header>'
        +'<p class="hm-mo">Bấm vào ô trên hình rồi gõ phím như bình thường. Mã xác nhận hay câu hỏi kiểm tra của Facebook cũng làm ngay ở đây. Máy chủ không lưu chữ anh gõ.</p>'
        +'<div class="nh-dn-man" tabindex="0" role="application" aria-label="Hình trang đăng nhập Facebook. Bấm để chọn ô, gõ phím để nhập."><img alt=""></div>'
        +'<p class="nh-dn-tt" role="status"></p></section><div class="nh-ds"></div>';
      w.addEventListener('click',bam);w.addEventListener('click',dnBam);w.addEventListener('keydown',dnPhim);w.addEventListener('paste',dnDan);
      w.addEventListener('toggle',mo,true);noi.append(w);nap()},
    unmount(){clearTimeout(hen);clearTimeout(henDn);clearTimeout(henGo);hang='';dnMo=false;w=null;D=null}
  });
})();
