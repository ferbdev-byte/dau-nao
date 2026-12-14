/* ================= host-moi/man/khach-y-te.js: màn Khách y tế (B100), trong khu Website & SEO =================
   Danh sách cơ sở y tế trong tỉnh để chào hợp đồng thu gom chất thải y tế: tên, loại, địa chỉ, số điện thoại công khai, nguồn, trạng thái.
   Dữ liệu qua lệnh ky_xem của phòng website (thienkhu/phong/khach_y_te.py); lấy lại mỗi 30 giây khi màn mở.
   Khách gửi form Nhận báo giá trên website tự vào đầu danh sách (Mới, khách tự liên hệ). Nút Tìm thêm cơ sở: một đợt tối đa 50, mỗi ngày một đợt.
   Mẫu tin chỉ để chép: người trong công ty tự gửi qua Zalo hay thư; màn này không gửi gì. Chữ trong danh sách là dữ liệu ngoài: mọi chữ qua HM.esc. */
(()=>{
  let w=null,api=null,hen=0,D=null,loi='',loc='',tim='',mau=null;
  const E=HM.esc,TOI_DA=200;
  const lam=(lenh,gia)=>api.lam(Object.assign({do:'phong',ma:'website',lenh},gia!=null?{gia_tri:gia}:{}));
  const luc=t=>t?HM.gio(t)+' '+HM.ngay(t):'chưa có';
  const https=u=>/^https:\/\/[^\s"'<>]+$/.test(u||'');
  const sach=s=>String(s||'').replace(/\|/g,'/').trim();

  function tongQuan(){const d=D.dem||{};
    return HM.ui.the({tieu:'Theo trạng thái',phai:(D.ds||[]).length+' cơ sở',lop:'ky-the',mau:'var(--dna-p3)',
      phu:'Bấm một trạng thái để lọc danh sách. Khách tự liên hệ luôn nằm đầu danh sách.',
      noi:'<div class="ky-nut">'+HM.ui.chip({ten:'Tất cả',tt:loc?'off':'ready',du:{ky:'loc',tt:''}})
        +Object.keys(D.tt||{}).map(k=>HM.ui.chip({ten:D.tt[k]+' '+(d[k]||0),tt:loc===k?'ready':k==='moi'&&d[k]?'wait':'off',du:{ky:'loc',tt:k}})).join('')+'</div>'})}

  function nguon(c){const l=https(c.link)?'<a href="'+E(c.link)+'" target="_blank" rel="noopener">'+E(c.nguon)+'</a>':E(c.nguon||'');
    return l+(https(c.web)?' · <a href="'+E(c.web)+'" target="_blank" rel="noopener">trang của cơ sở</a>':'')}

  function dong(c){
    const chon='<label class="vh" for="ky-tt-'+E(c.ma)+'">Trạng thái</label><select id="ky-tt-'+E(c.ma)+'" data-ky-tt="'+E(c.ma)+'">'
      +Object.keys(D.tt).filter(k=>k!=='moi'||c.tt==='moi').map(k=>'<option value="'+k+'"'+(c.tt===k?' selected':'')+'>'+E(D.tt[k])+'</option>').join('')+'</select>';
    const them=[c.dich_vu&&'Dịch vụ: '+c.dich_vu,c.khoi_luong&&'Khối lượng: '+c.khoi_luong].filter(Boolean).join(' · ');
    return ['<b>'+E(c.ten)+'</b>'+(c.tt==='moi'?' '+HM.ui.chip({ten:'Khách tự liên hệ',tt:'wait'}):'')+(them?'<small class="hm-mo">'+E(them)+'</small>':''),
      E(c.loai||''),E(c.dia_chi||''),c.sdt?'<a href="tel:'+E(c.sdt)+'">'+E(c.sdt)+'</a>':'',nguon(c),chon,HM.ui.nut('Mẫu tin',{du:{ky:'mau',ma:c.ma}})]}

  function bangDs(){const q=tim.toLowerCase();
    const ds=(D.ds||[]).filter(c=>(!loc||c.tt===loc)&&(!q||(c.ten+' '+c.dia_chi+' '+c.loai+' '+c.sdt).toLowerCase().includes(q)));
    return '<p class="hm-mo">'+E(ds.length+' dòng'+(ds.length>TOI_DA?'. Đang hiện '+TOI_DA+' dòng đầu: lọc theo trạng thái hay gõ ô tìm để xem dòng khác.':'.'))+'</p>'
      +'<div class="ky-bang">'+HM.ui.bang(['Cơ sở','Loại','Địa chỉ','SĐT','Nguồn','Trạng thái',''],ds.slice(0,TOI_DA).map(dong),
        loc||tim?'Không có cơ sở nào khớp.':'Chưa có cơ sở nào. Bấm Tìm thêm cơ sở, hay thêm tay ở thẻ dưới.')+'</div>'}

  /* thẻ danh sách và thẻ thêm tay dựng một lần: lượt lấy lại 30 giây chỉ vẽ lại phần bảng, chữ đang gõ không mất */
  function khung(){
    return HM.ui.the({tieu:'Danh sách cơ sở',lop:'ky-the',mau:'var(--dna-p4)',phu:D.luu_y||'',
      noi:'<label class="hm-o ky-tim"><span>Tìm trong danh sách</span><input type="search" data-ky-tim maxlength="80" placeholder="Tên, địa chỉ, loại, số điện thoại"></label><div class="ky-bang-o"></div>'})
      +themTay()}

  function themTay(){
    return HM.ui.the({tieu:'Thêm một cơ sở',lop:'ky-the',mau:'var(--dna-p2)',
      phu:'Chỉ chép thông tin của cơ sở mà chính cơ sở đã đăng trên Google Maps, website hay trang Facebook của họ. Không ghi tên hay số riêng của bác sĩ, nhân viên.',
      noi:'<form class="ky-form" data-ky-form>'+HM.ui.o({id:'ky-ten',nhan:'Tên cơ sở',bat:true})
        +'<label class="hm-o"><span>Loại</span><select id="ky-loai">'+(D.loai||[]).map(l=>'<option>'+E(l)+'</option>').join('')+'</select></label>'
        +HM.ui.o({id:'ky-dc',nhan:'Địa chỉ'})+HM.ui.o({id:'ky-sdt',nhan:'Số điện thoại công khai',kieu:'tel'})
        +HM.ui.o({id:'ky-link',nhan:'Đường dẫn nguồn',kieu:'url',goiY:'https://maps.google.com/… hay trang Facebook của cơ sở',bat:true})
        +'<div class="ky-nut">'+HM.ui.nut('Thêm vào danh sách',{loai:'chinh',du:{ky:'them'}})+'</div></form>'})}

  function mauTin(){if(!mau)return '';
    return HM.ui.the({tieu:'Mẫu tin cho '+mau.ten,lop:'ky-the ky-mau',mau:'var(--dna-cho)',
      phu:'Chép rồi tự gửi qua Zalo hay thư, hoặc đọc theo khi gọi. Máy chủ không gửi tin cho ai.',
      noi:[['zalo','Lần đầu: chào và giới thiệu'],['nhac','Nhắc lại sau một tuần'],['sau_bao_gia','Sau khi đã báo giá']].filter(x=>mau[x[0]]).map(x=>
          '<h4>'+E(x[1])+'</h4><p class="ky-chu">'+E(mau[x[0]])+'</p><div class="ky-nut">'+HM.ui.nut('Chép tin này',{du:{ky:'chep',k:x[0]}})+'</div>').join('')
        +'<h4>Thư</h4><p class="ky-chu"><b>'+E(mau.thu_tieu_de)+'</b></p><p class="ky-chu">'+E(mau.thu)+'</p>'
        +'<div class="ky-nut">'+HM.ui.nut('Chép thư',{du:{ky:'chep',k:'thu'}})+HM.ui.nut('Đóng',{du:{ky:'dong-mau'}})+'</div>'})}

  function lichNap(){const l=D.lich||[];if(!l.length)return '';const nap=D.nap||{};
    return HM.ui.the({tieu:'Lịch nạp thêm cơ sở',lop:'ky-the',mau:'var(--dna-p1)',
      phu:'Mỗi tuần một khu, 30 tới 50 cơ sở, chỉ lấy thông tin chính cơ sở đăng. Có lọc trùng.',
      noi:HM.ui.bang(['Tuần từ','Khu','Lần nạp cuối'],l.map(x=>[E(HM.ngay(x.tu)),E(x.khu),E(nap[x.khu]?luc(nap[x.khu]):'chưa nạp')]),'')})}

  function ve(){if(!w)return;const tt=w.querySelector('.ky-tt');
    if(!D){HM.dat(tt,E(loi||'Đang lấy dữ liệu từ máy chủ…'));tt.classList.toggle('loi',!!loi);return}
    HM.dat(tt,E(loi||[D.noi?'Lấy khách từ website lần cuối: '+luc(D.keo_luc)+'.':'Chưa nối hệ thống quản trị website: chưa lấy được khách tự liên hệ.',
      D.loi?'Lỗi: '+D.loi:'',D.dang?'Đang tìm cơ sở trên bản đồ…':D.tim_kq||''].filter(Boolean).join(' ')));
    tt.classList.toggle('loi',!!loi);
    HM.dat(w.querySelector('.ky-dau-nut'),HM.ui.nut('Lấy khách mới từ website',{tat:!D.noi,du:{ky:'keo'}})
      +HM.ui.nut('Tìm thêm cơ sở (tối đa '+D.dot+')',{tat:!!D.dang,du:{ky:'tim'}}));
    HM.dat(w.querySelector('.ky-tren'),mauTin()+tongQuan()+lichNap());
    if(!w.querySelector('[data-ky-form]'))HM.dat(w.querySelector('.ky-duoi'),khung());
    HM.dat(w.querySelector('.ky-bang-o'),bangDs())}

  async function nap(){clearTimeout(hen);const j=await lam('ky_xem');if(!w)return;
    if(j.error)loi=j.error;else{loi='';D=j.ky||null}ve();hen=setTimeout(nap,30000)}

  async function bao(j){if(!w)return;loi=j.error||'';await nap();if(!j.error&&j.msg)HM.dat(w.querySelector('.ky-tt'),E(j.msg))}

  async function bam(e){const b=e.target.closest('[data-ky]');if(!b||!w)return;const k=b.dataset.ky;
    if(k==='loc'){loc=b.dataset.tt||'';return ve()}
    if(k==='dong-mau'){mau=null;return ve()}
    if(k==='chep'){if(!mau)return;const chu=b.dataset.k==='thu'?mau.thu_tieu_de+'\n\n'+mau.thu:mau[b.dataset.k]||'';
      try{await navigator.clipboard.writeText(chu);HM.dat(w.querySelector('.ky-tt'),E('Đã chép vào bộ nhớ tạm. Dán vào Zalo hay thư rồi tự gửi.'))}
      catch(_){HM.dat(w.querySelector('.ky-tt'),E('Không chép được. Bôi đen chữ trong thẻ mẫu tin rồi bấm Ctrl C.'))}return}
    if(k==='them'){e.preventDefault();const f=id=>sach((w.querySelector('#'+id)||{}).value);
      if(!f('ky-ten')||!f('ky-link'))return HM.dat(w.querySelector('.ky-tt'),E('Ghi tên cơ sở và đường dẫn nguồn.'));
      b.disabled=true;const j=await lam('ky_them',[f('ky-ten'),f('ky-loai'),f('ky-dc'),f('ky-sdt'),f('ky-link')].join(' | '));if(!w)return;b.disabled=false;
      if(!j.error)w.querySelector('[data-ky-form]').reset();return bao(j)}
    const L={keo:['ky_keo'],tim:['ky_tim'],mau:['ky_mau',b.dataset.ma]}[k];if(!L)return;
    b.disabled=true;const j=await lam(L[0],L[1]);if(!w)return;b.disabled=false;
    if(k==='mau'&&j.mau){const c=(D.ds||[]).find(x=>x.ma===b.dataset.ma);mau=Object.assign({ten:c?c.ten:''},j.mau);loi='';ve();
      w.querySelector('.ky-mau').scrollIntoView({block:'nearest'});return}
    bao(j)}

  async function doi(e){const s=e.target.closest('[data-ky-tt]');if(!s||!w)return;
    s.disabled=true;const j=await lam('ky_tt',s.dataset.kyTt+':'+s.value);if(!w)return;bao(j)}

  HM.dangKy({ten:'khach-y-te',nhan:'Khách y tế',nhom:'Phòng ban',tu:'khach y te chat thai y te phong kham nha khoa benh vien hop dong thu gom bao gia',
    mount(noi,a){api=a;w=document.createElement('div');w.className='m-c m-khach-y-te';
      w.innerHTML='<header class="m-dau"><i class="dna-cham" aria-hidden="true"></i><h3>Khách y tế</h3><span class="ky-dau-nut"></span>'
        +'<a class="dna-nut" href="#/man/website-seo">Website &amp; SEO</a><p class="ky-tt" role="status"></p></header><div class="ky-ds"><div class="ky-tren"></div><div class="ky-duoi"></div></div>';
      w.addEventListener('click',bam);w.addEventListener('change',doi);
      w.addEventListener('submit',e=>e.preventDefault());
      w.addEventListener('input',e=>{if(e.target.matches('[data-ky-tim]')&&D){tim=e.target.value;HM.dat(w.querySelector('.ky-bang-o'),bangDs())}});
      noi.append(w);nap()},
    unmount(){clearTimeout(hen);w=null;D=null;mau=null}
  });
})();
