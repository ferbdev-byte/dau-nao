/* ================= host-moi/man/truyen-thong.js: màn Truyền thông Facebook (B95), trong khu Website & SEO =================
   Chỉ trên trang điều hành Host. Dữ liệu lấy bằng lệnh fb_xem của phòng website (thienkhu/phong/facebook.py); lấy lại mỗi phút khi màn mở và sau mỗi lần bấm.
   Bài page: máy chủ tự soạn và TỰ ĐĂNG đúng giờ hẹn (chủ 13/12/2026), sau cổng kiểm; ai muốn thì Nhờ viết lại, Tạo ảnh khác hay Bỏ trước giờ đăng.
   Nút Tạm dừng tự đăng dừng ngay. Bài đã đăng gỡ được (bấm hai lần). Bình luận: máy chủ chỉ soạn sẵn, người bấm Gửi mới gửi.
   Nhóm: chép bài, mở nhóm, tải ảnh để người tự đăng. Ảnh lấy qua lệnh fb_anh (data URI PNG), nhớ theo tên tệp ảnh.
   Bài video Reel (B101): bấm Xem video thì lấy video qua lệnh fb_video (data URI MP4) và phát ngay trong app, ảnh đầu video làm ảnh chờ.
   Chữ bài và bình luận là dữ liệu do Claude hay người ngoài viết: mọi chữ qua HM.esc; ảnh chỉ nhận data:image/png;base64, video chỉ data:video/mp4;base64. */
(()=>{
  let w=null,api=null,hen=0,D=null,loi='',sua='',go='',dangLay=false;
  const E=HM.esc,ANH={},VID={};
  const TT={nhap:'wait','dang-dang':'wait','da-dang':'ready',truot:'loi','khong-ro':'loi',bo:'off',go:'off'};
  const TC={'dich-vu':'Dịch vụ','kien-thuc':'Kiến thức môi trường','linh-vat':'Kể chuyện'};
  const lam=(lenh,gia)=>api.lam(Object.assign({do:'phong',ma:'website',lenh},gia!=null?{gia_tri:gia}:{}));
  const luc=t=>t?HM.gio(t)+' '+HM.ngay(t):'';
  const thu=t=>['Chủ nhật','Thứ Hai','Thứ Ba','Thứ Tư','Thứ Năm','Thứ Sáu','Thứ Bảy'][new Date(t*1000).getDay()];
  const fb=u=>/^https:\/\/(www\.|m\.)?facebook\.com\/[^\s"'<>]*$/.test(u||'');
  const anhOk=u=>/^data:image\/png;base64,[A-Za-z0-9+/=]+$/.test(u||'');
  const vidOk=u=>/^data:video\/mp4;base64,[A-Za-z0-9+/=]+$/.test(u||'');

  function noi(){return HM.ui.the({tieu:D.can_noi?'Cần nối lại Facebook':'Chưa nối Facebook',phai:'3 bước',lop:'tt-the tt-noi',mau:'var(--dna-cho)',
    phu:(D.loi?D.loi+' ':'')+'Máy chủ không đăng bài khi chưa nối. Không ai phải dán mã vào trang này.',
    noi:'<ol class="tt-buoc">'+(D.buoc||[]).map(b=>'<li>'+E(b)+'</li>').join('')+'</ol><div class="tt-nut">'+HM.ui.nut('Nối lại Facebook',{loai:'chinh',du:{tt:'noi'}})+'</div>'})}

  function nhom(n){const ds=D.nhom||[];
    return (ds.length?ds.map((u,i)=>'<a class="dna-nut" href="'+E(u)+'" target="_blank" rel="noopener" data-tt="chep" data-ma="'+E(n.ma)+'">'+E(ds.length>1?'Chép bài + mở nhóm '+(i+1):'Chép bài + mở nhóm')+'</a>').join('')
      :HM.ui.nut('Chép bài',{du:{tt:'chep',ma:n.ma}}))
      +(ANH[n.anh&&n.anh.tep]?'<a class="dna-nut" href="'+ANH[n.anh.tep]+'" download="'+E(n.ma)+'.png">Tải ảnh</a>':'')}

  function xemTruoc(n){const a=n.anh&&n.anh.tep,u=a&&ANH[a];
    return '<div class="tt-fb" aria-label="Xem trước như trên Facebook"><div class="tt-fb-dau"><i aria-hidden="true"></i><b>'+E(D.page&&D.page.ten||'Page')+'</b><small>'+E(n.luc_dang?luc(n.luc_dang):'Hẹn '+thu(n.cho_luc)+' '+luc(n.cho_luc))+'</small></div>'
      +'<p class="tt-fb-chu">'+E(n.chu||'')+'</p>'
      +(VID[n.ma]?'<video class="tt-fb-anh" src="'+VID[n.ma]+'"'+(u?' poster="'+u+'"':'')+' controls playsinline width="1080" height="1920" aria-label="Video Reel của bài"></video>'
        :u?'<img class="tt-fb-anh" src="'+u+'" alt="'+E('Ảnh của bài: '+(n.video_tt?'ảnh đầu video':n.anh.ai?'ảnh minh họa AI':'thẻ đồ họa'))+'" width="1080" height="'+(n.video_tt?1920:1350)+'">'
        :'<p class="tt-fb-khong">'+E(a?'Đang lấy ảnh…':'Bài chưa có ảnh nên sẽ không được đăng.')+'</p>')+'</div>'}

  function bai(n){const cho=n.tt==='nhap'||n.tt==='truot',da=n.tt==='da-dang',kiem=n.kiem||[];
    const nut=(n.video_tt==='xong'&&!VID[n.ma]?HM.ui.nut('Xem video',{loai:'chinh',du:{tt:'xem-video',ma:n.ma}}):'')
      +(cho&&(n.sua||0)<3?HM.ui.nut('Nhờ viết lại',{du:{tt:'mo-sua',ma:n.ma}}):'')
      +(cho&&(n.anh_lan||0)<3?HM.ui.nut('Tạo ảnh khác ('+(n.anh_lan||0)+'/3)',{du:{tt:'anh',ma:n.ma}}):'')
      +(cho?HM.ui.nut('Bỏ bài này',{du:{tt:'bo',ma:n.ma}}):'')
      +(da&&fb(n.link)?'<a class="dna-nut" href="'+E(n.link)+'" target="_blank" rel="noopener">Mở bài trên Facebook</a>':'')
      +(da?HM.ui.nut(go===n.ma?'Bấm lần nữa để gỡ':'Gỡ bài',{loai:go===n.ma?'nguy':'',du:{tt:'go',ma:n.ma}}):'')
      +(n.tt!=='bo'&&n.tt!=='go'?nhom(n):'');
    const s=n.so||{};
    const o=sua===n.ma?'<div class="tt-sua">'+HM.ui.o({id:'tt-sua-chu',nhan:'Cần sửa gì trong bài này?',kieu:'nhieu',dong:3,goiY:'Ví dụ: ngắn hơn, nói thêm về pin cũ'})
      +'<div class="tt-nut">'+HM.ui.nut('Gửi',{du:{tt:'sua',ma:n.ma}})+HM.ui.nut('Thôi',{du:{tt:'thoi'}})+'</div></div>':'';
    return '<article class="tt-bai tt-'+E(n.tt)+'"><header><h4>'+E(n.tieu_de||'')+'</h4>'+HM.ui.chip({ten:n.tt_chu||n.tt,tt:TT[n.tt]||'off'})+'</header>'
      +'<p class="hm-mo">'+E([TC[n.tru_cot]||n.tru_cot,n.de_tai,'giọng '+(n.giong==='B'?'kể chuyện':'chuyên gia'),'mã '+n.ma,
        n.anh&&n.anh.tep?(n.anh.ai?'ảnh minh họa AI':'thẻ đồ họa'):'',n.sua?'đã viết lại '+n.sua+' lần':''].filter(Boolean).join(' · '))+'</p>'
      +(n.ly?'<p class="tt-ly">'+E('Không đăng: '+n.ly)+'</p>':'')
      +(cho&&kiem.length?'<ul class="tt-kiem">'+kiem.map(k=>'<li>'+E(k)+'</li>').join('')+'</ul>':cho?'<p class="tt-qua">Cổng kiểm: qua. Tới giờ máy chủ tự đăng.</p>':'')
      +(n.anh&&n.anh.ghi_chu?'<p class="hm-mo">'+E(n.anh.ghi_chu)+'</p>':'')
      +(da?'<p class="hm-mo">'+E('Đăng '+luc(n.luc_dang)+' · '+(s.tiep_can!=null?s.tiep_can+' người tiếp cận · ':'')+(s.cam_xuc||0)+' cảm xúc · '+(s.binh_luan||0)+' bình luận · '+(s.chia_se||0)+' chia sẻ')+'</p>':'')
      +'<details'+(cho?' open':'')+'><summary>Xem trước như trên Facebook</summary>'+xemTruoc(n)+'</details>'
      +(nut?'<div class="tt-nut">'+nut+'</div>':'')+o+'</article>'}

  function binhLuan(b){const id='tt-tl-'+b.id.replace(/[^0-9_]/g,'');
    return '<article class="tt-bl">'+'<p class="hm-mo">'+E(luc(b.luc)+(b.bai?' · bài: '+b.bai:''))+(b.khach_hoi?' '+HM.ui.chip({ten:'Khách hỏi',tt:'wait'}):'')+'</p>'
      +'<blockquote>'+E(b.chu)+'</blockquote>'
      +HM.ui.o({id,nhan:b.nhap?'Câu trả lời máy chủ soạn sẵn (sửa được)':'Câu trả lời',kieu:'nhieu',dong:3,gia:b.nhap||'',goiY:'Máy chủ đang soạn, hay tự viết ở đây'})
      +'<div class="tt-nut">'+HM.ui.nut('Gửi',{loai:'chinh',du:{tt:'gui',ma:b.id}})+HM.ui.nut('Bỏ qua',{du:{tt:'bo-bl',ma:b.id}})
      +(fb(b.link)?'<a class="dna-nut" href="'+E(b.link)+'" target="_blank" rel="noopener">Mở trên Facebook</a>':'')+'</div></article>'}

  function thuTai(){const t=D.thu_tai;if(!t)return D.video?' Máy chủ sẽ thử tải một video lên dạng nháp khi dựng xong video đầu.':'';
    return ' Thử tải video lên Facebook lúc '+luc(t.luc)+': '+(t.kq==='ok'?'được ('+(t.kieu==='reel'?'dạng Reel':'dạng video thường')+', bản thử không công khai'+(t.xoa?', đã xoá).':').'):'không được.')+(t.ly?' '+t.ly:'')}

  function soLieu(){const t=D.tuan||{};
    return HM.ui.the({tieu:'Số liệu 7 ngày',phai:(t.bai||0)+' bài',lop:'tt-the',mau:'var(--dna-p4)',
      phu:'Giờ vàng theo số liệu page: '+((D.gio_vang||[]).join(', ')||'chưa đủ số liệu')+(D.video?'. Máy chủ đăng mỗi ngày một video vào giờ đầu; tối đa ':'. Máy chủ đăng thứ Ba, thứ Năm, thứ Bảy vào các giờ này; tối đa ')
        +(D.gioi_han?D.gioi_han.ngay:1)+' bài một ngày, '+(D.gioi_han?D.gioi_han.tuan:4)+' bài một tuần.',
      noi:'<div class="tt-so">'+HM.ui.so('Tiếp cận',t.co_tiep_can?String(t.tiep_can||0):'—')+HM.ui.so('Cảm xúc',String(t.cam_xuc||0))
        +HM.ui.so('Bình luận',String(t.binh_luan||0))+HM.ui.so('Chia sẻ',String(t.chia_se||0))+'</div>'
        +(t.tot?'<p class="hm-mo">'+E('Bài tốt nhất tuần: '+t.tot)+'</p>':'')
        +HM.ui.bang(['Lượt đăng sắp tới','Trụ cột','Bài'],(D.lich||[]).map(x=>[E(thu(x.luc)+' '+luc(x.luc)),E(TC[x.tru_cot]||x.tru_cot),E(x.co?'Đã soạn':'Chưa soạn')]),'Chưa có lượt nào.')})}

  // B104: Reel tuần này. Xếp tốt, kém so với các video khác của page; kiểu kể kém hai lần liền thì máy chủ tạm bỏ hai tuần.
  function reelTuan(){const r=D.reel_tuan;if(!r)return '';const ds=r.bai||[],XEP={tot:'Tốt',kem:'Kém',vua:'Vừa'};
    const so=v=>v==null?'—':String(v),tin=ds.some(b=>b.tin_moi!=null),hu=r.hieu_ung,giay=v=>v==null?'—':(v/1000).toFixed(1).replace('.',',');
    return HM.ui.the({tieu:'Reel tuần này',phai:ds.length+' video',lop:'tt-the',mau:'var(--dna-p1)',
      phu:(r.du_so?'Tốt là từ 1,5 lần mức giữa của các video trước, kém là dưới 0,6 lần.':'Cần số liệu của 3 video trở lên mới xếp tốt, kém.')
        +' Máy chủ đọc số liệu hai lần mỗi ngày.'+(tin?'':' Tin nhắn mới: Facebook chưa cho đọc số này.')
        +(r.dang_tot.length?' Kiểu đang tốt, máy chủ làm thêm biến thể: '+r.dang_tot.join(', ')+'.':'')
        +(r.tam_bo.length?' Đang tạm bỏ: '+r.tam_bo.map(x=>x.kieu+' (tới '+HM.ngay(x.den)+')').join(', ')+'.':''),
      noi:HM.ui.bang(['Ngày','Video','Kiểu kể','Xem 3 giây','Xem hết','Xem TB (giây)','Tương tác','Tin nhắn mới','Xếp'],
        ds.map(b=>[E(HM.ngay(b.luc_dang)),E(HM.ngan(b.tieu_de||'',80)),E(b.kieu||''),E(so(b.xem_3s)),E(so(b.xem_het)),E(giay(b.xem_tb)),E(so(b.tuong_tac)),E(so(b.tin_moi)),
          E(b.diem==null?'Chưa có số':XEP[b.xep]||'Chưa xếp')]),'Tuần này chưa có video nào lên page.')
        +(hu?'<p class="hm-mo">'+E('Bộ hiệu ứng bản '+hu.phien_ban+': '+hu.mo_ta+(hu.con?' Còn '+hu.con+' bậc làm sẵn, mỗi tuần mở một bậc.':' Đã dùng hết bậc làm sẵn, cần thêm bậc mới.'))+'</p>'
          +(hu.tep&&ANH[hu.tep]?'<img class="tt-fb-anh" src="'+ANH[hu.tep]+'" alt="'+E('Khung mẫu của bộ hiệu ứng bản '+hu.phien_ban)+'" width="135" height="240">':''):'')})}

  // B127: Sức khoẻ Facebook, máy chủ tự kiểm mỗi ngày 06:00 (thienkhu/phong/suc_khoe_fb.py). Chỉ cờ và chữ máy chủ viết, không có mã.
  function sucKhoe(){const s=D.suc_khoe;if(!s)return '';const l=(s.luot||[])[0],m=l?l.muc||[]:[],can=m.filter(x=>x.can).length;
    return HM.ui.the({tieu:'Sức khoẻ Facebook',phai:l?m.filter(x=>x.ok).length+'/'+m.length+' mục ổn':'Chưa kiểm',lop:'tt-the',mau:can?'var(--dna-cho)':'var(--dna-p2)',
      phu:'Máy chủ tự kiểm mỗi ngày lúc '+(s.gio||6)+':00: mã robot, ứng dụng, quyền đọc page, phiên Chrome đăng nhóm, hạn mức gọi API. Cái tự sửa được thì máy chủ tự sửa; việc cần người thì báo anh một lần qua tin nhắn.'
        +(l?' Lần kiểm cuối: '+luc(l.luc)+'.':''),
      noi:'<div class="tt-nut">'+HM.ui.nut(s.dang?'Đang kiểm…':'Kiểm ngay',{du:{tt:'sk'}})+'</div>'
        +HM.ui.bang(['Mục','Tình trạng','Ghi chú'],m.map(x=>[E(x.ten),E(x.ok?'Ổn':x.can?'Cần người':'Chưa ổn'),E(x.chu+(x.sua?' '+x.sua:''))]),'Chưa có lần kiểm nào.')
        +((s.luot||[]).length>1?'<p class="tt-ghi">Các ngày trước: '+s.luot.slice(1).map(x=>E(HM.ngay(x.luc))+' '+(x.muc||[]).filter(y=>y.ok).length+'/'+(x.muc||[]).length).join(', ')+'</p>':'')})}

  function nguon(){const n=D.nguon_anh||{co:[]};
    return HM.ui.the({tieu:'Nguồn ảnh',phai:(n.thang||0)+'/'+(n.tran||100)+' ảnh AI tháng này',lop:'tt-the',mau:'var(--dna-p6)',
      phu:'Ảnh AI chỉ để minh họa và luôn có chữ "Ảnh minh họa". Chạm '+(n.tran||100)+' ảnh AI một tháng thì máy chủ tự về thẻ đồ họa. Khoá do chủ tự lưu bằng tệp trên Desktop.',
      noi:'<div class="tt-nut" role="group" aria-label="Chọn nguồn ảnh">'+n.co.map(x=>HM.ui.nut(x.nhan+(x.co_khoa?'':' (chưa có khoá)'),
        {loai:n.chon===x.ma?'chinh':'',tat:!x.co_khoa,du:{tt:'nguon',ma:x.ma}})).join('')+'</div>'})}

  function ve(){if(!w)return;const tt=w.querySelector('.tt-tt');
    if(!D){HM.dat(tt,E(loi||'Đang lấy dữ liệu từ máy chủ…'));tt.classList.toggle('loi',!!loi);return}
    HM.dat(tt,E(loi||(D.noi?'Page '+(D.page.ten||'')+': '+(D.page.theo_doi||0)+' người theo dõi. Tự đăng '+(D.tam_dung?'đang tạm dừng.':'đang bật.'):(D.can_noi?'Cần nối lại Facebook.':'Chưa nối Facebook.'))));
    tt.classList.toggle('loi',!!loi);
    HM.dat(w.querySelector('.tt-dung'),D.tam_dung?HM.ui.nut('Bật lại tự đăng',{loai:'chinh',du:{tt:'dung'}}):HM.ui.nut('Tạm dừng tự đăng',{loai:'nguy',du:{tt:'dung'}}));
    const cho=D.cho||[],xong=D.xong||[],bl=D.bl||[],kh=D.khach_hoi||[];
    const baiCho=HM.ui.the({tieu:'Bài sắp đăng',phai:cho.length+' bài',lop:'tt-the',mau:'var(--dna-p3)',
      phu:(D.video?'Mỗi ngày một video Reel. Máy chủ soạn trước 7 ngày, dựng video, rồi tự đăng đúng giờ nếu qua cổng kiểm. ':'Máy chủ soạn mỗi bài trước giờ đăng chừng một ngày rồi tự đăng đúng giờ nếu qua cổng kiểm. ')+'Không ai bấm thì bài vẫn lên.'+thuTai(),
      noi:(D.noi?'<div class="tt-nut">'+HM.ui.nut('Soạn bài cho lượt kế ngay',{du:{tt:'soan'}})+'</div>':'')+(cho.length?cho.map(bai).join(''):HM.ui.rong('Chưa có bài nào chờ đăng.'))});
    const daDang=HM.ui.the({tieu:'Nhật ký bài đã đăng',phai:xong.filter(n=>n.tt==='da-dang').length+' bài',lop:'tt-the',mau:'var(--dna-p2)',
      phu:'Mỗi bài: giờ đăng, đường dẫn, ảnh. Gỡ bài là xoá bài khỏi page.',noi:xong.length?xong.map(bai).join(''):HM.ui.rong('Chưa đăng bài nào.')});
    const binh=HM.ui.the({tieu:'Bình luận mới',phai:bl.length+' chờ trả lời',lop:'tt-the',mau:'var(--dna-p5)',
      phu:'Máy chủ soạn sẵn câu trả lời; chỉ khi người bấm Gửi câu trả lời mới lên Facebook. '+(D.nhan_tin||''),
      noi:bl.length?bl.map(binhLuan).join(''):HM.ui.rong('Chưa có bình luận mới.')});
    const khach=HM.ui.the({tieu:'Khách hỏi',phai:kh.filter(b=>b.tt==='moi').length+' chưa trả lời',lop:'tt-the',mau:'var(--dna-cho)',
      phu:'Bình luận hỏi giá, hỏi thu mua hay xin liên hệ. Văn phòng gọi lại hay nhắn tin cho khách.',
      noi:HM.ui.bang(['Lúc','Khách viết','Đã trả lời',''],kh.map(b=>[E(luc(b.luc)),E(HM.ngan(b.chu,160)),E(b.tt==='da-gui'?'Rồi':b.tt==='bo'?'Bỏ qua':'Chưa'),
        fb(b.link)?'<a href="'+E(b.link)+'" target="_blank" rel="noopener">Mở</a>':'']),'Chưa có khách hỏi.')});
    const nhomThe=HM.ui.the({tieu:'Nhóm Facebook',phai:(D.nhom||[]).length+' nhóm',lop:'tt-the',mau:'var(--dna-p7)',
      phu:'Meta đã bỏ cách đăng vào nhóm cho ứng dụng (22/4/2024). Ở mỗi bài, bấm Chép bài + mở nhóm, dán vào nhóm, rồi Tải ảnh và thêm ảnh.'
        +(D.video?' Video Reel chỉ đăng lên page. Chia sẻ video vào nhóm công ty mặc định tắt, công tắc ở màn Nhóm Facebook.':'')
        +((D.nhom||[]).length?'':' Muốn có nút mở nhóm thì thêm "facebook_nhom": ["https://www.facebook.com/groups/..."] vào cau-hinh.json.')});
    HM.dat(w.querySelector('.tt-ds'),(D.noi?'':noi())+sucKhoe()+baiCho+binh+khach+reelTuan()+soLieu()+daDang+nguon()+nhomThe);
    layAnh()}

  async function layAnh(){if(dangLay||!w||!D)return;const hu=(D.reel_tuan||{}).hieu_ung,n=[...(D.cho||[]),...(D.xong||[]),...(hu&&hu.ma?[{ma:hu.ma,anh:{tep:hu.tep}}]:[])].find(n=>n.anh&&n.anh.tep&&!(n.anh.tep in ANH));if(!n)return;
    dangLay=true;const j=await lam('fb_anh',n.ma);dangLay=false;if(!w)return;
    ANH[n.anh.tep]=anhOk(j.anh)?j.anh:'';ve()}

  async function nap(){clearTimeout(hen);const j=await lam('fb_xem');if(!w)return;
    if(j.error)loi=j.error;else{loi='';D=j.fb||null}
    if(![...w.querySelectorAll('video')].some(v=>!v.paused))ve();hen=setTimeout(nap,60000)}   // video đang phát thì không vẽ lại kẻo phát lại từ đầu

  async function bam(e){const b=e.target.closest('[data-tt]');if(!b||!w)return;const k=b.dataset.tt,ma=b.dataset.ma||'';
    if(k==='mo-sua'){sua=ma;ve();const o=w.querySelector('#tt-sua-chu');o&&o.focus();return}
    if(k==='thoi'){sua='';ve();return}
    if(k==='chep'){const n=[...(D.cho||[]),...(D.xong||[])].find(x=>x.ma===ma);if(!n)return;
      try{await navigator.clipboard.writeText(n.chu||'');HM.dat(w.querySelector('.tt-tt'),E('Đã chép bài vào bộ nhớ tạm. Dán vào nhóm, rồi bấm Tải ảnh để thêm ảnh.'))}
      catch(_){loi='Trình duyệt không cho chép. Mở Xem trước rồi chép tay.';ve()}return}
    if(k==='go'&&go!==ma){go=ma;ve();return}
    if(k==='xem-video'){b.disabled=true;HM.dat(w.querySelector('.tt-tt'),E('Đang lấy video…'));const j=await lam('fb_video',ma);if(!w)return;
      if(j.error||!vidOk(j.video)){loi=j.error||'Không lấy được video.';ve();return}
      VID[ma]=j.video;loi='';ve();const d=w.querySelector('video.tt-fb-anh');d&&d.closest('details')&&(d.closest('details').open=true);return}
    let lenh='',gia=null;
    if(k==='dung')lenh='fb_tam_dung';else if(k==='sk')lenh='sk_chay';else if(k==='noi')lenh='fb_noi';else if(k==='soan')lenh='fb_soan';
    else if(k==='bo'){lenh='fb_bo';gia=ma}else if(k==='anh'){lenh='fb_anh_khac';gia=ma}else if(k==='go'){lenh='fb_go';gia=ma;go=''}
    else if(k==='nguon'){lenh='fb_nguon';gia=ma}else if(k==='bo-bl'){lenh='fb_bo_bl';gia=ma}
    else if(k==='sua'){const o=w.querySelector('#tt-sua-chu'),c=(o&&o.value||'').trim();if(c.length<4){loi='Ghi điều cần sửa trước khi gửi.';ve();return}lenh='fb_sua';gia=ma+': '+c}
    else if(k==='gui'){const o=w.querySelector('#tt-tl-'+ma.replace(/[^0-9_]/g,'')),c=(o&&o.value||'').trim();if(c.length<2){loi='Viết câu trả lời trước khi gửi.';ve();return}lenh='fb_gui';gia=ma+': '+c}
    else return;
    b.disabled=true;if(k==='soan'||k==='sua'||k==='anh'){loi='';HM.dat(w.querySelector('.tt-tt'),E(k==='anh'?'Máy chủ đang làm ảnh…':'Claude đang viết bài, mất vài phút…'))}
    const j=await lam(lenh,gia);if(!w)return;b.disabled=false;
    loi=j.error||'';if(!j.error)sua='';await nap();if(!j.error&&j.msg)HM.dat(w.querySelector('.tt-tt'),E(j.msg))}

  HM.dangKy({ten:'truyen-thong',nhan:'Truyền thông Facebook',nhom:'Phòng ban',tu:'truyen thong facebook page nhom bai dang binh luan khach hoi anh tam dung tu dang suc khoe ma robot',
    mount(noi,a){api=a;w=document.createElement('div');w.className='m-c m-truyen-thong';
      w.innerHTML='<header class="m-dau"><i class="dna-cham" aria-hidden="true"></i><h3>Truyền thông Facebook</h3><span class="tt-dung"></span>'
        +'<a class="dna-nut" href="#/man/website-seo">Website &amp; SEO</a><a class="dna-nut" href="#/man/nhom-facebook">Duyệt bài nhóm</a><p class="tt-tt" role="status"></p></header><div class="tt-ds"></div>';
      w.addEventListener('click',bam);noi.append(w);nap()},
    unmount(){clearTimeout(hen);w=null;D=null;sua='';go=''}
  });
})();
