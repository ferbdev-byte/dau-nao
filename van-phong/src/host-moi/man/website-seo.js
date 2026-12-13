/* ================= host-moi/man/website-seo.js: màn Website & SEO (B94) =================
   Chỉ trên trang điều hành Host. Dữ liệu lấy bằng lệnh seo_xem của phòng website (thienkhu/phong/website.py): bài nháp, bộ từ khoá khu vực,
   Search Console, việc ngoài website. Lấy lại mỗi phút khi màn đang mở và ngay sau mỗi lần bấm.
   Bài nháp: Duyệt đăng (bài vào hàng chờ chép sang trang quản trị website, chủ đăng ở đó), Nhờ viết lại (một lượt Claude), Bỏ.
   Máy chủ không ghi sang website: bài chỉ lên site khi chủ đăng trong trang quản trị; sitemap có bài thì máy chủ tự ghi "Đã lên site".
   Chữ của bài là dữ liệu do Claude viết: mọi chữ đều qua HM.esc, bài hiện dạng chữ thường (không dựng HTML từ Markdown). */
(()=>{
  let w=null,api=null,hen=0,D=null,loi='',sua='';
  const E=HM.esc;
  const TT={nhap:'wait',duyet:'wait','da-len':'ready',bo:'off'};
  const lam=(lenh,gia)=>api.lam(Object.assign({do:'phong',ma:'website',lenh},gia!=null?{gia_tri:gia}:{}));
  const luc=t=>t?HM.gio(t)+' '+HM.ngay(t):'';
  const an=u=>/^https:\/\/[^\s"'<>]+$/.test(u||'');

  function gsc(g){return HM.ui.the({tieu:'Theo dõi thứ hạng (Google Search Console)',phai:g&&g.noi?'Đã nối':'Chưa nối',lop:'ws-the',mau:'var(--dna-cho)',
    phu:'Chưa có số liệu thứ hạng. Máy chủ không tự tạo khoá hay đăng nhập thay chủ.',
    noi:'<ol class="ws-buoc">'+((g&&g.buoc)||[]).map(b=>'<li>'+E(b)+'</li>').join('')+'</ol>'})}

  function bai(n){const dang=n.tt==='nhap',chep=n.tt==='duyet',con=dang||chep;
    const nut=(dang?HM.ui.nut('Duyệt đăng',{du:{ws:'dang',ma:n.ma}}):'')
      +(chep?HM.ui.nut('Chép bài',{du:{ws:'chep',ma:n.ma}})+(an(D.quan_tri)?'<a class="dna-nut" href="'+E(D.quan_tri)+'" target="_blank" rel="noopener">Mở trang quản trị</a>':''):'')
      +(con&&(n.sua||0)<3?HM.ui.nut('Nhờ viết lại',{du:{ws:'mo-sua',ma:n.ma}}):'')
      +(con?HM.ui.nut('Bỏ',{du:{ws:'bo',ma:n.ma}}):'');
    const o=sua===n.ma?'<div class="ws-sua">'+HM.ui.o({id:'ws-sua-chu',nhan:'Cần sửa gì trong bài này?',kieu:'nhieu',dong:3,goiY:'Ví dụ: bỏ đoạn cuối, nói thêm về khu vực Phú Quốc'})
      +HM.ui.nut('Gửi',{du:{ws:'sua',ma:n.ma}})+HM.ui.nut('Thôi',{du:{ws:'thoi'}})+'</div>':'';
    return '<article class="ws-bai tt-'+E(n.tt)+'"><header><h4>'+E(n.tieu_de)+'</h4>'
      +HM.ui.chip({ten:n.tt_chu||n.tt,tt:TT[n.tt]||'off'})+'</header>'
      +'<p class="hm-mo">'+E('Cụm: '+n.cum+' · mã '+n.ma+' · viết '+luc(n.luc)+(n.sua?' · đã viết lại '+n.sua+' lần':''))+'</p>'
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
    const cho=(D.nhap||[]).filter(n=>n.tt==='nhap'||n.tt==='duyet'),xong=(D.nhap||[]).filter(n=>n.tt==='da-len'||n.tt==='bo');
    const nhap=HM.ui.the({tieu:'Bài blog nháp',phai:cho.length+' chờ chủ',lop:'ws-the',mau:'var(--dna-p3)',phu:D.lich||'',
      noi:(D.goc?'<div class="ws-nut">'+HM.ui.nut('Viết một bài nháp ngay',{du:{ws:'viet'}})+'</div>':'')
        +(cho.length?cho.map(bai).join(''):HM.ui.rong('Chưa có bài nháp nào chờ duyệt.'))
        +(xong.length?'<details class="ws-cu"><summary>'+E('Bài đã lên site hay đã bỏ ('+xong.length+')')+'</summary>'+xong.map(bai).join('')+'</details>':'')});
    HM.dat(w.querySelector('.ws-ds'),gsc(D.gsc)+nhap+tuKhoa(D.tu_khoa||[],D.ke)+ngoai(D.ngoai_site||[]))}

  async function nap(){clearTimeout(hen);const j=await lam('seo_xem');if(!w)return;
    if(j.error)loi=j.error;else{loi='';D=j.seo||null}ve();hen=setTimeout(nap,60000)}

  async function bam(e){const b=e.target.closest('[data-ws]');if(!b||!w)return;const k=b.dataset.ws,ma=b.dataset.ma||'';
    if(k==='mo-sua'){sua=ma;ve();const o=w.querySelector('#ws-sua-chu');o&&o.focus();return}
    if(k==='thoi'){sua='';ve();return}
    if(k==='chep'){const n=((D&&D.nhap)||[]).find(x=>x.ma===ma);if(!n)return;
      const chu='Tiêu đề: '+n.tieu_de+'\nMô tả: '+n.mo_ta+'\nĐường dẫn: '+n.slug+'\nẢnh: '+(n.anh||'')+'\nThẻ: '+(n.the||[]).join(', ')+'\n\n'+n.noi_dung;
      try{await navigator.clipboard.writeText(chu);loi='';HM.dat(w.querySelector('.ws-tt'),E('Đã chép bài "'+n.tieu_de+'" vào bộ nhớ tạm.'))}
      catch(_){loi='Trình duyệt không cho chép. Mở Đọc bài rồi chép tay.';ve()}return}
    let gia=null;
    if(k==='dang'||k==='bo')gia=ma;
    else if(k==='sua'){const o=w.querySelector('#ws-sua-chu'),chu=(o&&o.value||'').trim();if(chu.length<4){loi='Ghi điều cần sửa trước khi gửi.';ve();return}gia=ma+': '+chu}
    else if(k!=='viet')return;
    b.disabled=true;if(k==='viet'||k==='sua'){loi='';HM.dat(w.querySelector('.ws-tt'),E('Claude đang viết bài, mất vài phút…'))}
    const j=await lam({viet:'seo_viet',dang:'seo_dang',bo:'seo_bo',sua:'seo_sua'}[k],gia);if(!w)return;b.disabled=false;
    loi=j.error||'';if(!j.error)sua='';await nap();if(!j.error&&j.msg)HM.dat(w.querySelector('.ws-tt'),E(j.msg))}

  HM.dangKy({ten:'website-seo',nhan:'Website & SEO',nhom:'Phòng ban',tu:'website seo blog bai viet tu khoa search console thu hang google',
    mount(noi,a){api=a;w=document.createElement('div');w.className='m-c m-website-seo';
      w.innerHTML='<header class="m-dau"><i class="dna-cham" aria-hidden="true"></i><h3>Website &amp; SEO</h3><a class="dna-nut" href="#/man/truyen-thong">Truyền thông Facebook</a><p class="ws-tt" role="status"></p></header><div class="ws-ds"></div>';
      w.addEventListener('click',bam);noi.append(w);nap()},
    unmount(){clearTimeout(hen);w=null;D=null;sua=''}
  });
})();
