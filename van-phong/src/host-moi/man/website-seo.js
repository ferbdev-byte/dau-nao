/* ================= host-moi/man/website-seo.js: màn Website & SEO (B94) =================
   Chỉ trên trang điều hành Host. Dữ liệu lấy bằng lệnh seo_xem của phòng website (thienkhu/phong/website.py): bài nháp, từ khoá theo dõi (B214: chính, phụ) và chủ đề blog,
   Search Console, việc ngoài website. Lấy lại mỗi phút khi màn đang mở và ngay sau mỗi lần bấm.
   Bài nháp: Duyệt đăng (bài vào hàng chờ chép sang trang quản trị website, chủ đăng ở đó), Nhờ viết lại (một lượt Claude), Bỏ.
   Chưa nối cổng ghi: bài chỉ lên site khi chủ đăng trong trang quản trị; sitemap có bài thì máy chủ tự ghi "Đã lên site".
   B97: nối được cổng ghi thì bài nháp tự đăng sau 24 giờ trên màn (Đăng ngay, Nhờ viết lại, Bỏ vẫn bấm được trước giờ đó); thẻ Tự đăng blog có
   Tạm dừng, ba bước nối khoá và lối mở trang Render; bài đã đăng có Ẩn bài hay Hiện lại.
   B98: thẻ Search Console có nút Nối Search Console (Chrome trên máy host mở trang đồng ý của Google) và bảng vị trí 7/28 ngày theo bộ từ khoá
   và theo trang; thẻ Hồ sơ Google có thông tin soạn sẵn từ website, mỗi mục một nút Chép.
   B99: thẻ SEO hằng ngày (lệnh seo_ngay): báo cáo tuần, việc máy chủ đã làm kèm số đo trước và sau 7 ngày, việc chủ cần làm, bản đồ từ khoá
   (mỗi cụm một trang đích, bài trùng cụm), gợi ý tiêu đề và mô tả video Reel có nút Chép.
   B105: thẻ Khách hỏi hôm nay (bình luận hỏi giá, form Nhận báo giá từ 0 giờ; lượt kiểm câu trả lời đã gửi, lời dặn chỉnh mẫu bỏ được từng lời)
   và thẻ Hồ sơ Facebook (rà từng mục, máy chủ tự sửa phần được phép, nhật ký trước và sau, việc chủ cần bấm). Chữ khách là dữ liệu ngoài.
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
      +((b.tu_khoa_phu||[]).length?'<h4 class="ws-nhom">Từ khoá phụ, chỉ theo dõi hạng</h4>'+HM.ui.bang(['Cụm tìm kiếm'].concat(COT),b.tu_khoa_phu.map(r=>r.map(E))):'')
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

  /* B105: khách hỏi từ 0 giờ hôm nay và lượt kiểm câu trả lời đã gửi */
  function khachHoi(h){if(!h)return'';const l=h.luot,ds=h.hom_nay||[];
    const kq=l?'Lượt kiểm '+luc(h.kiem_luc)+': '+l.so+' câu, '+(l.dat||0)+' đạt, '+(l['sai-y']||0)+' sai ý, '+(l.cung||0)+' cứng nhắc.':'Chưa có lượt kiểm nào.';
    return HM.ui.the({tieu:'Khách hỏi hôm nay',phai:ds.length+' câu',lop:'ws-the',mau:ds.some(x=>x.cho)?'var(--dna-cho)':'var(--dna-p2)',
      phu:'Bình luận hỏi giá trên page và form Nhận báo giá từ 0 giờ hôm nay. Bấm Mở để trả lời. '+kq+(h.chua_kiem?' Còn '+h.chua_kiem+' câu đã gửi chờ kiểm.':''),
      noi:(ds.length?HM.ui.bang(['Giờ','Nguồn','Khách hỏi','Trạng thái',''],ds.map(x=>[E(HM.gio(x.luc)),E(x.nguon),E(x.chu),
          x.cho?HM.ui.chip({ten:x.tt,tt:'wait'}):E(x.tt),'<a class="dna-nut" href="#/man/'+(x.man==='khach-y-te'?'khach-y-te':'truyen-thong')+'">Mở</a>'])):HM.ui.rong('Hôm nay chưa có khách hỏi.'))
        +((h.cham||[]).length?'<details class="ws-cu"><summary>'+E('Câu trả lời đã kiểm gần đây ('+h.cham.length+')')+'</summary>'
          +HM.ui.bang(['Lúc','Nguồn','Câu đã gửi','Kết quả'],h.cham.map(c=>[E(luc(c.luc)),E(c.nguon),E(c.cau),E(c.danh_gia_chu+(c.ly?': '+c.ly:''))]))+'</details>':'')
        +'<h4 class="ws-nhom">Lời dặn chỉnh mẫu trả lời</h4>'
        +((h.loi_dan||[]).length?'<ol class="ws-buoc">'+h.loi_dan.map((d,i)=>'<li>'+E(d)+' '+HM.ui.nut('Bỏ',{du:{ws:'hd-bo',i:i+1}})+'</li>').join('')+'</ol>'
          :HM.ui.rong('Chưa có lời dặn. Mỗi ngày máy chủ đọc lại các câu đã gửi; câu nào sai ý hay cứng nhắc thì thêm lời dặn ở đây.'))
        +(h.co_claude?'<div class="ws-nut">'+HM.ui.nut('Kiểm câu trả lời ngay',{du:{ws:'hd-kiem'}})+'</div>':'')})}

  /* B105: hồ sơ page Facebook: máy chủ tự sửa Giới thiệu, Mô tả, Website; mục còn lại là việc chủ bấm trên page */
  const HS={ok:['Đúng','ready'],sua:['Máy chủ sửa','wait'],chu:['Chủ cần bấm','wait']},TEN_HS={about:'Giới thiệu',description:'Mô tả',website:'Website'};
  function hoSoFb(f){if(!f)return'';const dx=Object.keys(f.de_xuat||{});
    return HM.ui.the({tieu:'Hồ sơ Facebook',phai:(f.muc||[]).filter(m=>m.tt!=='ok').length+' mục cần sửa',lop:'ws-the',mau:'var(--dna-p5)',
      phu:'Máy chủ đọc hồ sơ page 6 giờ một lần, lần cuối '+luc(f.luc)+'. Mỗi bản đề xuất máy chủ tự sửa một lần và ghi chữ trước và sau. Không đổi địa chỉ, không ghi giấy phép hay giờ mở cửa.',
      noi:HM.ui.bang(['Mục','Tình trạng','Chi tiết'],(f.muc||[]).map(m=>[E(m.ten),HM.ui.chip({ten:(HS[m.tt]||HS.chu)[0],tt:(HS[m.tt]||HS.chu)[1]}),E(m.chu)]))
        +(dx.length?'<h4 class="ws-nhom">Chữ đề xuất còn chưa lên page</h4><dl class="ws-gbp">'+dx.map(k=>'<div><dt>'+E(TEN_HS[k]||k)+'</dt><dd>'+E(f.de_xuat[k])+'</dd>'+HM.ui.nut('Chép',{du:{ws:'chep-hs',k:k}})+'</div>').join('')+'</dl>':'')
        +((f.viec_chu||[]).length?'<h4 class="ws-nhom">Việc chủ cần bấm trên page</h4><ol class="ws-buoc">'+f.viec_chu.map(x=>'<li>'+E(x)+'</li>').join('')+'</ol>':'')
        +((f.nhat_ky||[]).length?'<details class="ws-cu"><summary>Nhật ký sửa hồ sơ page</summary><ul class="ws-ngoai">'+f.nhat_ky.map(x=>'<li><b>'+E(luc(x.luc)+(x.hoan?' (hoàn lại)':''))+'</b><span>'
          +Object.keys(x.sau||{}).map(k=>E((TEN_HS[k]||k)+': '+((x.kq||{})[k]?(x.kq||{})[k]:'đã sửa')+'. Trước: "'+String((x.truoc||{})[k]||'trống').slice(0,120)+'". Sau: "'+String(x.sau[k]).slice(0,120)+'".')).join('<br>')+'</span></li>').join('')+'</ul></details>':'')
        +'<div class="ws-nut">'+(dx.length?HM.ui.nut('Sửa hồ sơ page ngay',{du:{ws:'hs-sua'}}):'')+((f.nhat_ky||[]).length?HM.ui.nut('Hoàn lại trước lần sửa',{du:{ws:'hs-hoan'}}):'')
        +(an(f.link)?'<a class="dna-nut" href="'+E(f.link)+'" target="_blank" rel="noopener">Mở page</a>':'')+'</div>'})}

  /* B99: vòng SEO hằng ngày: báo cáo tuần, việc máy chủ đã làm (số đo trước, sau 7 ngày), việc chủ cần làm, bản đồ từ khoá, gợi ý chữ cho Reel */
  const vt=v=>v==null?'—':String(v).replace('.',',');
  const so=d=>d&&d.hien!=null?'vị trí '+vt(d.vt7)+', '+d.hien+' lượt hiện, '+d.nhap+' lượt bấm':'';
  function ngay(n){if(!n)return'';const t=n.tuan||{};
    const viec=(n.viec||[]).map(v=>'<li><b>'+E(v.ngay||'')+'</b><span>'+E(v.chu+(v.kq?' '+v.kq:'')+(so(v.truoc)?' Trước: '+so(v.truoc)+'.':'')+(so(v.sau)?' Sau 7 ngày: '+so(v.sau)+'.':''))+'</span></li>').join('');
    return HM.ui.the({tieu:'SEO hằng ngày',phai:n.chay?(n.ngay?'Chạy lần cuối '+n.ngay:'Chưa chạy'):'Chờ nối Search Console',lop:'ws-the',mau:'var(--dna-p1)',
      phu:'Mỗi sáng máy chủ đọc Search Console và chọn một việc có tác động lớn nhất. Sửa trang của website thì máy chủ ghi đề xuất cho chủ.',
      noi:(t.tuan?'<h4 class="ws-nhom">'+E('Tuần từ '+t.tuan+': '+t.hien+' lượt hiện, '+t.nhap+' lượt bấm trong 28 ngày')+'</h4>'
          +HM.ui.bang(['Cụm tìm kiếm','Trang đích','Vị trí 7 ngày','Vị trí 28 ngày','Xu hướng','Hiển thị','Nhấp'],(t.tu_khoa||[]).map(c=>[c.cum,c.dich||'chưa có',vt(c.vt7),vt(c.vt28),c.xu_huong,String(c.hien),String(c.nhap)].map(E)))
          +((t.tu_khoa_phu||[]).length?'<h4 class="ws-nhom">Từ khoá phụ, chỉ theo dõi hạng</h4>'
            +HM.ui.bang(['Cụm tìm kiếm','Trang đích','Vị trí 7 ngày','Vị trí 28 ngày','Xu hướng','Hiển thị','Nhấp'],t.tu_khoa_phu.map(c=>[c.cum,c.dich||'chưa có',vt(c.vt7),vt(c.vt28),c.xu_huong,String(c.hien),String(c.nhap)].map(E))):''):'')
        +(viec?'<h4 class="ws-nhom">Việc gần đây</h4><ul class="ws-ngoai">'+viec+'</ul>':'')
        +((t.viec_chu||[]).length?'<h4 class="ws-nhom">Việc chủ cần làm</h4><ul class="ws-ngoai">'+t.viec_chu.map(x=>'<li><span>'+E(x)+'</span></li>').join('')+'</ul>':'')
        +((n.ban_do||[]).length?'<details><summary>Bản đồ từ khoá: mỗi cụm một trang đích</summary>'+HM.ui.bang(['Cụm tìm kiếm','Trang đích','Bài trùng cụm','Vị trí 28 ngày','Hiển thị'],n.ban_do.map(r=>r.map(E)))+'</details>':'')
        +((n.reel||[]).length?'<details><summary>Gợi ý tiêu đề và mô tả video Reel</summary><dl class="ws-gbp">'+n.reel.map((r,i)=>'<div><dt>'+E(r.tieu_de)+'</dt><dd>'+E(r.mo_ta)+'</dd>'+HM.ui.nut('Chép',{du:{ws:'chep-reel',i:i}})+'</div>').join('')+'</dl></details>':'')
        +(n.chay?'<div class="ws-nut">'+HM.ui.nut('Chạy vòng SEO ngay',{du:{ws:'ngay'}})+'</div>':'')})}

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

  /* B214: từ khoá chính hai nhóm (mỗi nhóm một trang đích), từ khoá phụ chỉ theo dõi; bài blog viết theo danh sách chủ đề */
  function tuKhoa(ds,cd,ke){return HM.ui.the({tieu:'Từ khoá theo dõi',phai:ds.reduce((a,g)=>a+g.cum.length,0)+' cụm',lop:'ws-the',mau:'var(--dna-p4)',
    phu:'Mỗi nhóm có một trang đích. Bài blog viết theo chủ đề, không nhắm các cụm này.'+(ke?' Chủ đề kế tiếp: '+ke+'.':''),
    noi:ds.map(g=>'<h4 class="ws-nhom">'+E((g.phu?'Từ khoá phụ, chỉ theo dõi hạng: ':'Từ khoá chính: ')+g.dich_vu+' · '+g.trang)+'</h4>'
      +HM.ui.bang(['Cụm tìm kiếm','Theo dõi'],g.cum.map(c=>[E(c.cum),E(c.theo_doi?'chỉ theo dõi hạng':'có làm nội dung')]))).join('')
      +((cd||[]).length?'<h4 class="ws-nhom">Chủ đề bài blog tự động</h4>'+HM.ui.bang(['Chủ đề','Trang đích','Bài đã viết'],cd.map(c=>[E(c.cum),E(c.dich),E(String(c.bai))])):'')})}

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
    HM.dat(w.querySelector('.ws-ds'),khachHoi(D.hd)+blog(D.blog)+gsc(D.gsc)+ngay(D.ngay)+hoSo(D.gbp)+hoSoFb(D.fb_hs)+nhap+tuKhoa(D.tu_khoa||[],D.chu_de,D.ke)+ngoai(D.ngoai_site||[]))}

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
    if(k==='chep-reel'){const r=((D&&D.ngay&&D.ngay.reel)||[])[+b.dataset.i];if(!r)return;
      try{await navigator.clipboard.writeText(r.tieu_de+'\n\n'+r.mo_ta);loi='';HM.dat(w.querySelector('.ws-tt'),E('Đã chép tiêu đề và mô tả cho video Reel.'))}
      catch(_){loi='Trình duyệt không cho chép. Bôi đen chữ rồi chép tay.';ve()}return}
    if(k==='chep-hs'){const c=((D&&D.fb_hs&&D.fb_hs.de_xuat)||{})[b.dataset.k];if(!c)return;
      try{await navigator.clipboard.writeText(c);loi='';HM.dat(w.querySelector('.ws-tt'),E('Đã chép. Dán vào đúng mục trên page Facebook.'))}
      catch(_){loi='Trình duyệt không cho chép. Bôi đen chữ rồi chép tay.';ve()}return}
    let gia=null;
    if(k==='hd-bo')gia=b.dataset.i;
    else if(k==='dang'||k==='bo'||k==='an'||k==='hien')gia=ma;
    else if(k==='sua'){const o=w.querySelector('#ws-sua-chu'),chu=(o&&o.value||'').trim();if(chu.length<4){loi='Ghi điều cần sửa trước khi gửi.';ve();return}gia=ma+': '+chu}
    else if(!['viet','dung','kiem','gsc-noi','gsc-keo','gbp-co','ngay','hd-kiem','hs-sua','hs-hoan'].includes(k))return;
    b.disabled=true;if(k==='viet'||k==='sua'){loi='';HM.dat(w.querySelector('.ws-tt'),E('Claude đang viết bài, mất vài phút…'))}
    const j=await lam({viet:'seo_viet',dang:'seo_dang',bo:'seo_bo',sua:'seo_sua',dung:'seo_tam_dung',kiem:'seo_kiem',an:'seo_an',hien:'seo_hien','gsc-noi':'gsc_noi','gsc-keo':'gsc_keo','gbp-co':'gbp_co',ngay:'seo_ngay','hd-kiem':'hd_kiem','hd-bo':'hd_bo_dan','hs-sua':'fb_hs_sua','hs-hoan':'fb_hs_hoan'}[k],gia);if(!w)return;b.disabled=false;
    loi=j.error||'';if(!j.error)sua='';await nap();if(!j.error&&j.msg)HM.dat(w.querySelector('.ws-tt'),E(j.msg))}

  HM.dangKy({ten:'website-seo',nhan:'Website & SEO',nhom:'Phòng ban',tu:'website seo blog bai viet tu khoa search console thu hang google khach hoi hom nay ho so facebook page',
    mount(noi,a){api=a;w=document.createElement('div');w.className='m-c m-website-seo';
      w.innerHTML='<header class="m-dau"><i class="dna-cham" aria-hidden="true"></i><h3>Website &amp; SEO</h3><a class="dna-nut" href="#/man/truyen-thong">Truyền thông Facebook</a><a class="dna-nut" href="#/man/khach-y-te">Khách y tế</a><a class="dna-nut" href="#/man/hop-thu-khach">Hộp thư khách</a><p class="ws-tt" role="status"></p></header><div class="ws-ds"></div>';
      w.addEventListener('click',bam);noi.append(w);nap()},
    unmount(){clearTimeout(hen);w=null;D=null;sua=''}
  });
})();
