/* ================= host-moi/man/website-seo.js: màn Website & SEO (B94) =================
   Chỉ trên trang điều hành Host. Dữ liệu lấy bằng lệnh seo_xem của phòng website (thienkhu/phong/website.py): bài nháp, bộ từ khoá khu vực,
   Search Console, việc ngoài website. Lấy lại mỗi phút khi màn đang mở và ngay sau mỗi lần bấm.
   Bài nháp: Duyệt đăng (bài vào hàng chờ chép sang trang quản trị website, chủ đăng ở đó), Nhờ viết lại (một lượt Claude), Bỏ.
   Chưa nối cổng ghi: bài chỉ lên site khi chủ đăng trong trang quản trị; sitemap có bài thì máy chủ tự ghi "Đã lên site".
   B97: nối được cổng ghi thì bài nháp tự đăng sau 24 giờ trên màn (Đăng ngay, Nhờ viết lại, Bỏ vẫn bấm được trước giờ đó); thẻ Tự đăng blog có
   Tạm dừng, ba bước nối khoá và lối mở trang Render; bài đã đăng có Ẩn bài hay Hiện lại.
   B98: thẻ Search Console có nút Nối Search Console (Chrome trên máy host mở trang đồng ý của Google) và bảng vị trí 7/28 ngày theo bộ từ khoá
   và theo trang; thẻ Hồ sơ Google có thông tin soạn sẵn từ website, mỗi mục một nút Chép.
   Chữ của bài là dữ liệu do Claude viết: mọi chữ đều qua HM.esc, bài hiện dạng chữ thường (không dựng HTML từ Markdown). */
(()=>{
  let w=null,api=null,hen=0,D=null,loi='',sua='';
  const E=HM.esc;
  const TT={nhap:'wait',duyet:'wait','da-len':'ready',bo:'off','dang-dang':'wait','da-dang':'wait',truot:'off','khong-ro':'wait',an:'off'};
  const lam=(lenh,gia)=>api.lam(Object.assign({do:'phong',ma:'website',lenh},gia!=null?{gia_tri:gia}:{}));
  const luc=t=>t?HM.gio(t)+' '+HM.ngay(t):'';
  const an=u=>/^https:\/\/[^\s"'<>]+$/.test(u||'');

  const COT=['Vị trí 7 ngày','Vị trí 28 ngày','Xu hướng','Hiển thị 28 ngày','Nhấp 28 ngày'];
  /* B98: nối bằng ứng dụng Google sẵn có của công ty; bấm Nối thì Chrome trên máy host mở trang đồng ý của Google */
  function gsc(g){if(!g)return'';const ok=g.tt==='ok',b=g.bang||{},nut=g.co_nut&&g.ung_dung;
    const phu=ok?(b.tu_khoa?'Lấy mỗi ngày một lần, lần cuối '+luc(g.luc_keo)+'. Vị trí là thứ hạng trung bình trên Google: số càng nhỏ càng đứng cao.':'Đã nối. Máy chủ đang lấy số liệu lần đầu.')
      :g.tt==='dang-cho'?'Đang chờ bấm Cho phép, trong 10 phút. Không thấy trang của Google thì bấm Mở trang đồng ý. Google báo chưa xác minh ứng dụng thì bấm Nâng cao rồi Tiếp tục.'
      :g.tt==='loi'?g.ly
      :nut?'Bấm Nối Search Console. Chrome trên máy host mở trang của Google: chọn tài khoản công ty rồi bấm Cho phép. Máy chủ chỉ xin quyền xem số liệu.'
      :'Máy host chưa có ứng dụng Google của công ty nên chưa nối được.';
    const bang=ok&&b.tu_khoa?'<h4 class="ws-nhom">'+E('Từ khoá, '+(g.tu||'')+' đến '+(g.den||'')+(g.site?' · '+g.site:''))+'</h4>'
      +HM.ui.bang(['Cụm tìm kiếm'].concat(COT),b.tu_khoa.map(r=>r.map(E)))
      +'<h4 class="ws-nhom">Trang</h4>'+HM.ui.bang(['Trang'].concat(COT),(b.trang||[]).map(r=>r.map(E)),'Chưa có trang nào hiện trên Google.'):'';
    return HM.ui.the({tieu:'Theo dõi thứ hạng (Google Search Console)',phai:g.chu||'Chưa nối',lop:'ws-the',mau:g.tt==='loi'?'var(--dna-loi)':'var(--dna-cho)',phu,
      noi:(nut?'':'<ol class="ws-buoc">'+(g.buoc||[]).map(x=>'<li>'+E(x)+'</li>').join('')+'</ol>')+bang
        +'<div class="ws-nut">'+(nut&&(!ok||g.tt==='loi')?HM.ui.nut('Nối Search Console',{loai:'chinh',du:{ws:'gsc-noi'}}):'')
        +(g.co_ma?HM.ui.nut('Lấy số liệu ngay',{du:{ws:'gsc-keo'}}):'')
        +((g.tt==='loi'||g.tt==='dang-cho')&&an(g.link)?'<a class="dna-nut'+(g.tt==='dang-cho'?' hm-nut-chinh':'')+'" href="'+E(g.link)+'" target="_blank" rel="noopener">'+E(g.nut_link||'Mở trang')+'</a>':'')+'</div>'})}

  /* B98: thông tin soạn sẵn cho hồ sơ Google, chép đúng từ website; máy chủ không tự đăng ký hay xác minh hồ sơ */
  function hoSo(h){if(!h||!(h.muc||[]).length)return'';
    return HM.ui.the({tieu:'Hồ sơ Google',phai:h.co?'Đã có hồ sơ':'Chưa có hồ sơ',lop:'ws-the',mau:'var(--dna-p5)',
      phu:'Chép đúng từ website. Mở trang tạo hồ sơ, chép từng mục rồi dán vào. Máy chủ không tự đăng ký hay xác minh.'+(h.co?'':' Chưa có hồ sơ thì máy chủ nhắc mỗi tuần một lần.'),
      noi:'<dl class="ws-gbp">'+h.muc.map((m,i)=>'<div><dt>'+E(m.ten)+'</dt><dd>'+E(m.chu)+'</dd>'+HM.ui.nut('Chép',{du:{ws:'chep-gbp',i:i}})+'</div>').join('')+'</dl>'
        +'<div class="ws-nut">'+(an(h.tao)?'<a class="dna-nut" href="'+E(h.tao)+'" target="_blank" rel="noopener">Mở trang tạo hồ sơ</a>':'')
        +HM.ui.nut(h.co?'Chưa có hồ sơ Google':'Đã có hồ sơ Google',{du:{ws:'gbp-co'}})+'</div>'})}

  function blog(b){if(!b)return'';const ok=b.noi==='ok';
    return HM.ui.the({tieu:'Tự đăng blog',phai:b.chu+(ok&&b.tam_dung?' · đang tạm dừng':''),lop:'ws-the',mau:'var(--dna-p2)',
      phu:ok?'Bài nháp nằm trên màn 24 giờ để sửa hay bỏ. Không ai đụng thì máy chủ tự đăng. Tuần này đã đăng '+b.tuan+'/'+b.toi_da+' bài.'
        :'Chưa nối nên máy chủ chỉ soạn bài nháp như cũ. Làm ba bước dưới đây để máy chủ tự đăng.',
      noi:(ok?'':'<ol class="ws-buoc">'+(b.buoc||[]).map(x=>'<li>'+E(x)+'</li>').join('')+'</ol>')
        +'<div class="ws-nut">'+(ok?(b.tam_dung?HM.ui.nut('Bật lại tự đăng blog',{loai:'chinh',du:{ws:'dung'}}):HM.ui.nut('Tạm dừng tự đăng blog',{loai:'nguy',du:{ws:'dung'}})):
          (an(b.render)?'<a class="dna-nut" href="'+E(b.render)+'" target="_blank" rel="noopener">Mở trang Render</a>':''))
        +HM.ui.nut('Kiểm lại kết nối',{du:{ws:'kiem'}})+'</div>'})}

  function bai(n){const noi=D.blog&&D.blog.noi==='ok',dang=n.tt==='nhap'||(noi&&n.tt==='duyet'),chep=!noi&&n.tt==='duyet',con=n.tt==='nhap'||n.tt==='duyet';
    const da=['da-dang','da-len','khong-ro'].includes(n.tt)&&n.ma_web;
    const nut=(dang?HM.ui.nut(noi?'Đăng ngay':'Duyệt đăng',{du:{ws:'dang',ma:n.ma}}):'')
      +(noi&&da?HM.ui.nut('Ẩn bài',{loai:'nguy',du:{ws:'an',ma:n.ma}}):'')+(noi&&n.tt==='an'?HM.ui.nut('Hiện lại',{du:{ws:'hien',ma:n.ma}}):'')
      +((n.tt==='da-len'||n.tt==='da-dang')&&an(D.goc)?'<a class="dna-nut" href="'+E(D.goc+'/blogs/'+n.slug)+'" target="_blank" rel="noopener">Xem trên site</a>':'')
      +(chep?HM.ui.nut('Chép bài',{du:{ws:'chep',ma:n.ma}})+(an(D.quan_tri)?'<a class="dna-nut" href="'+E(D.quan_tri)+'" target="_blank" rel="noopener">Mở trang quản trị</a>':''):'')
      +(con&&(n.sua||0)<3?HM.ui.nut('Nhờ viết lại',{du:{ws:'mo-sua',ma:n.ma}}):'')
      +(con?HM.ui.nut('Bỏ',{du:{ws:'bo',ma:n.ma}}):'');
    const o=sua===n.ma?'<div class="ws-sua">'+HM.ui.o({id:'ws-sua-chu',nhan:'Cần sửa gì trong bài này?',kieu:'nhieu',dong:3,goiY:'Ví dụ: bỏ đoạn cuối, nói thêm về khu vực Phú Quốc'})
      +HM.ui.nut('Gửi',{du:{ws:'sua',ma:n.ma}})+HM.ui.nut('Thôi',{du:{ws:'thoi'}})+'</div>':'';
    return '<article class="ws-bai tt-'+E(n.tt)+'"><header><h4>'+E(n.tieu_de)+'</h4>'
      +HM.ui.chip({ten:n.tt_chu||n.tt,tt:TT[n.tt]||'off'})+'</header>'
      +'<p class="hm-mo">'+E('Cụm: '+n.cum+' · mã '+n.ma+' · viết '+luc(n.luc)+(n.sua?' · đã viết lại '+n.sua+' lần':'')
        +(n.hen?' · tự đăng lúc '+luc(n.hen):'')+(n.luc_dang?' · đăng '+luc(n.luc_dang):''))+'</p>'
      +(n.ly&&(n.tt==='truot'||n.tt==='khong-ro'||n.tt==='nhap')?'<p class="ws-chu">'+E(n.ly)+'</p>':'')
      +'<p class="ws-mota"><b>Mô tả cho Google:</b> '+E(n.mo_ta)+'</p>'
      +'<p class="hm-mo">'+E('Đường dẫn: /blogs/'+n.slug+(n.anh?' · ảnh gợi ý: '+n.anh:'')+' · liên kết nội bộ: '+((n.lien_ket||[]).join(', ')||'không có'))+'</p>'
      +(chep?'<p class="ws-chu">'+E('Đã duyệt. Bấm Chép bài rồi mở trang quản trị website. Tạo bài mới với đúng tiêu đề, mô tả, đường dẫn, ảnh ở trên rồi đăng. Bài lên site thì máy chủ tự ghi Đã lên site.')+'</p>':'')
      +'<details><summary>Đọc bài</summary><pre class="ws-pre">'+E(n.noi_dung)+'</pre></details>'
      +'<details><summary>Schema Article</summary><pre class="ws-pre">'+E(n.schema||'')+'</pre></details>'
      +(nut?'<div class="ws-nut">'+nut+'</div>':'')+o+'</article>'}

  function tuKhoa(ds,ke){return HM.ui.the({tieu:'Bộ từ khoá khu vực',phai:ds.reduce((a,g)=>a+g.cum.length,0)+' cụm',lop:'ws-the',mau:'var(--dna-p4)',
    phu:'Mỗi dịch vụ nhân với mỗi địa danh. Mỗi bài nháp nhắm một cụm.'+(ke?' Cụm kế tiếp: '+ke+'.':''),
    noi:ds.map(g=>'<h4 class="ws-nhom">'+E(g.dich_vu)+'</h4>'+HM.ui.bang(['Cụm tìm kiếm','Địa danh','Bài đã viết'],
      g.cum.map(c=>[E(c.cum),E(c.dia_danh+' ('+c.nhom.toLowerCase()+')'),E(String(c.bai))]))).join('')})}

  function ngoai(ds){return HM.ui.the({tieu:'Việc ngoài website chủ cần làm',lop:'ws-the',mau:'var(--dna-p6)',
    phu:'Thứ hạng ở khu vực còn tuỳ những việc này. Máy chủ chỉ nhắc, không tự đăng ký gì.',
    noi:'<ul class="ws-ngoai">'+ds.map(x=>'<li><b>'+E(x.ten)+'</b><span>'+E(x.chu)+'</span></li>').join('')+'</ul>'})}

  function ve(){if(!w)return;const tt=w.querySelector('.ws-tt');
    if(!D){HM.dat(tt,E(loi||'Đang lấy dữ liệu từ máy chủ…'));tt.classList.toggle('loi',!!loi);return}
    HM.dat(tt,E(loi||(D.goc?'Website '+D.goc+': '+D.trang+' trang, '+D.bai_site+' bài blog.'+(D.loi_site?' '+D.loi_site:''):'Chưa đặt địa chỉ website: thêm "website_url" vào cau-hinh.json rồi khởi động lại máy chủ.')));
    tt.classList.toggle('loi',!!(loi||D.loi_site));
    const cho=(D.nhap||[]).filter(n=>n.tt==='nhap'||n.tt==='duyet'||n.tt==='dang-dang'),xong=(D.nhap||[]).filter(n=>!cho.includes(n));
    const nhap=HM.ui.the({tieu:'Bài blog nháp',phai:cho.length+' chờ chủ',lop:'ws-the',mau:'var(--dna-p3)',phu:D.lich||'',
      noi:(D.goc?'<div class="ws-nut">'+HM.ui.nut('Viết một bài nháp ngay',{du:{ws:'viet'}})+'</div>':'')
        +(cho.length?cho.map(bai).join(''):HM.ui.rong('Chưa có bài nháp nào chờ duyệt.'))
        +(xong.length?'<details class="ws-cu"'+(D.blog&&D.blog.noi==='ok'?' open':'')+'><summary>'+E('Nhật ký: bài đã đăng, đã ẩn hay đã bỏ ('+xong.length+')')+'</summary>'+xong.map(bai).join('')+'</details>':'')});
    HM.dat(w.querySelector('.ws-ds'),blog(D.blog)+gsc(D.gsc)+hoSo(D.gbp)+nhap+tuKhoa(D.tu_khoa||[],D.ke)+ngoai(D.ngoai_site||[]))}

  async function nap(){clearTimeout(hen);const j=await lam('seo_xem');if(!w)return;
    if(j.error)loi=j.error;else{loi='';D=j.seo||null}ve();hen=setTimeout(nap,60000)}

  async function bam(e){const b=e.target.closest('[data-ws]');if(!b||!w)return;const k=b.dataset.ws,ma=b.dataset.ma||'';
    if(k==='mo-sua'){sua=ma;ve();const o=w.querySelector('#ws-sua-chu');o&&o.focus();return}
    if(k==='thoi'){sua='';ve();return}
    if(k==='chep'){const n=((D&&D.nhap)||[]).find(x=>x.ma===ma);if(!n)return;
      const chu='Tiêu đề: '+n.tieu_de+'\nMô tả: '+n.mo_ta+'\nĐường dẫn: '+n.slug+'\nẢnh: '+(n.anh||'')+'\nThẻ: '+(n.the||[]).join(', ')+'\n\n'+n.noi_dung;
      try{await navigator.clipboard.writeText(chu);loi='';HM.dat(w.querySelector('.ws-tt'),E('Đã chép bài "'+n.tieu_de+'" vào bộ nhớ tạm.'))}
      catch(_){loi='Trình duyệt không cho chép. Mở Đọc bài rồi chép tay.';ve()}return}
    if(k==='chep-gbp'){const m=((D&&D.gbp&&D.gbp.muc)||[])[+b.dataset.i];if(!m)return;
      try{await navigator.clipboard.writeText(m.chu);loi='';HM.dat(w.querySelector('.ws-tt'),E('Đã chép mục '+m.ten+'. Dán vào ô tương ứng trên trang hồ sơ Google.'))}
      catch(_){loi='Trình duyệt không cho chép. Bôi đen chữ rồi chép tay.';ve()}return}
    let gia=null;
    if(k==='dang'||k==='bo'||k==='an'||k==='hien')gia=ma;
    else if(k==='sua'){const o=w.querySelector('#ws-sua-chu'),chu=(o&&o.value||'').trim();if(chu.length<4){loi='Ghi điều cần sửa trước khi gửi.';ve();return}gia=ma+': '+chu}
    else if(!['viet','dung','kiem','gsc-noi','gsc-keo','gbp-co'].includes(k))return;
    b.disabled=true;if(k==='viet'||k==='sua'){loi='';HM.dat(w.querySelector('.ws-tt'),E('Claude đang viết bài, mất vài phút…'))}
    const j=await lam({viet:'seo_viet',dang:'seo_dang',bo:'seo_bo',sua:'seo_sua',dung:'seo_tam_dung',kiem:'seo_kiem',an:'seo_an',hien:'seo_hien','gsc-noi':'gsc_noi','gsc-keo':'gsc_keo','gbp-co':'gbp_co'}[k],gia);if(!w)return;b.disabled=false;
    loi=j.error||'';if(!j.error)sua='';await nap();if(!j.error&&j.msg)HM.dat(w.querySelector('.ws-tt'),E(j.msg))}

  HM.dangKy({ten:'website-seo',nhan:'Website & SEO',nhom:'Phòng ban',tu:'website seo blog bai viet tu khoa search console thu hang google',
    mount(noi,a){api=a;w=document.createElement('div');w.className='m-c m-website-seo';
      w.innerHTML='<header class="m-dau"><i class="dna-cham" aria-hidden="true"></i><h3>Website &amp; SEO</h3><a class="dna-nut" href="#/man/truyen-thong">Truyền thông Facebook</a><p class="ws-tt" role="status"></p></header><div class="ws-ds"></div>';
      w.addEventListener('click',bam);noi.append(w);nap()},
    unmount(){clearTimeout(hen);w=null;D=null;sua=''}
  });
})();
