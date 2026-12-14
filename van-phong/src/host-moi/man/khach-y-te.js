/* ================= host-moi/man/khach-y-te.js: màn Khách y tế (B100, đổi ở B102), trong khu Website & SEO =================
   Khách y tế tự tìm đến: khách gửi form Nhận báo giá trên website tự vào đầu danh sách (Mới, khách tự liên hệ), kèm câu trả lời và báo giá khung
   Claude soạn sẵn. Chủ xem, sửa nếu cần, bấm Gửi qua Zalo: câu trả lời được chép sẵn và Zalo của khách mở ra (nút ngoài đi qua cầu nối của app).
   Máy chủ không gửi gì. Cơ sở thêm tay chỉ là danh sách mẫu để nhắm nội dung: không có nút liên hệ cơ sở chưa tự liên hệ (B102, Nghị định 91/2020).
   Dữ liệu qua lệnh ky_xem của phòng website (thienkhu/phong/khach_y_te.py); lấy lại mỗi 30 giây khi màn mở. Chữ trong danh sách là dữ liệu ngoài: mọi chữ qua HM.esc. */
(()=>{
  let w=null,api=null,hen=0,D=null,loi='',loc='',tim='',mo='';
  const E=HM.esc,TOI_DA=200;
  const lam=(lenh,gia)=>api.lam(Object.assign({do:'phong',ma:'website',lenh},gia!=null?{gia_tri:gia}:{}));
  const luc=t=>t?HM.gio(t)+' '+HM.ngay(t):'chưa có';
  const https=u=>/^https:\/\/[^\s"'<>]+$/.test(u||'');
  const sach=s=>String(s||'').replace(/\|/g,'/').trim();
  const bao=chu=>w&&HM.dat(w.querySelector('.ky-tt'),E(chu));

  function tongQuan(){const d=D.dem||{};
    return HM.ui.the({tieu:'Theo trạng thái',phai:(D.ds||[]).length+' dòng',lop:'ky-the',mau:'var(--dna-p3)',
      phu:'Bấm một trạng thái để lọc danh sách. Khách tự liên hệ luôn nằm đầu danh sách.',
      noi:'<div class="ky-nut">'+HM.ui.chip({ten:'Tất cả',tt:loc?'off':'ready',du:{ky:'loc',tt:''}})
        +Object.keys(D.tt||{}).map(k=>HM.ui.chip({ten:D.tt[k]+' '+(d[k]||0),tt:loc===k?'ready':k==='moi'&&d[k]?'wait':'off',du:{ky:'loc',tt:k}})).join('')+'</div>'})}

  function nguon(c){const l=https(c.link)?'<a href="'+E(c.link)+'" target="_blank" rel="noopener">'+E(c.nguon)+'</a>':E(c.nguon||'');
    return l+(https(c.web)?' · <a href="'+E(c.web)+'" target="_blank" rel="noopener">trang của cơ sở</a>':'')}

  function dong(c){
    const chon='<label class="vh" for="ky-tt-'+E(c.ma)+'">Trạng thái</label><select id="ky-tt-'+E(c.ma)+'" data-ky-tt="'+E(c.ma)+'">'
      +Object.keys(D.tt).filter(k=>k!=='moi'||c.tt==='moi').map(k=>'<option value="'+k+'"'+(c.tt===k?' selected':'')+'>'+E(D.tt[k])+'</option>').join('')+'</select>';
    const them=[c.dich_vu&&'Dịch vụ: '+c.dich_vu,c.khoi_luong&&'Khối lượng: '+c.khoi_luong].filter(Boolean).join(' · ');
    const tl=c.ma.startsWith('web-')?HM.ui.nut(c.tra_loi?'Câu trả lời':'Đang soạn…',{tat:!c.tra_loi,du:{ky:'mo',ma:c.ma}}):'';
    return ['<b>'+E(c.ten)+'</b>'+(c.tt==='moi'?' '+HM.ui.chip({ten:'Khách tự liên hệ',tt:'wait'}):'')+(them?'<small class="hm-mo">'+E(them)+'</small>':''),
      E(c.loai||''),E(c.dia_chi||''),c.sdt?E(c.sdt):'',nguon(c),chon,tl]}

  function bangDs(){const q=tim.toLowerCase();
    const ds=(D.ds||[]).filter(c=>(!loc||c.tt===loc)&&(!q||(c.ten+' '+c.dia_chi+' '+c.loai+' '+c.sdt).toLowerCase().includes(q)));
    return '<p class="hm-mo">'+E(ds.length+' dòng'+(ds.length>TOI_DA?'. Đang hiện '+TOI_DA+' dòng đầu: lọc theo trạng thái hay gõ ô tìm để xem dòng khác.':'.'))+'</p>'
      +'<div class="ky-bang">'+HM.ui.bang(['Cơ sở','Loại','Địa chỉ','SĐT','Nguồn','Trạng thái',''],ds.slice(0,TOI_DA).map(dong),
        loc||tim?'Không có dòng nào khớp.':'Chưa có khách nào. Khách gửi form Nhận báo giá trên website sẽ tự hiện ở đây.')+'</div>'}

  /* thẻ danh sách và thẻ thêm tay dựng một lần: lượt lấy lại 30 giây chỉ vẽ lại phần bảng, chữ đang gõ không mất */
  function khung(){
    return HM.ui.the({tieu:'Danh sách',lop:'ky-the',mau:'var(--dna-p4)',phu:D.luu_y||'',
      noi:'<label class="hm-o ky-tim"><span>Tìm trong danh sách</span><input type="search" data-ky-tim maxlength="80" placeholder="Tên, địa chỉ, loại, số điện thoại"></label><div class="ky-bang-o"></div>'})
      +themTay()}

  function themTay(){
    return HM.ui.the({tieu:'Thêm một cơ sở mẫu',lop:'ky-the',mau:'var(--dna-p2)',
      phu:'Cơ sở mẫu giúp nhắm nội dung video và bài blog. Chỉ chép thông tin chính cơ sở đã đăng, kèm đường dẫn nguồn. Không ghi tên hay số riêng của bác sĩ, nhân viên.',
      noi:'<form class="ky-form" data-ky-form>'+HM.ui.o({id:'ky-ten',nhan:'Tên cơ sở',bat:true})
        +'<label class="hm-o"><span>Loại</span><select id="ky-loai">'+(D.loai||[]).map(l=>'<option>'+E(l)+'</option>').join('')+'</select></label>'
        +HM.ui.o({id:'ky-dc',nhan:'Địa chỉ'})+HM.ui.o({id:'ky-sdt',nhan:'Số điện thoại công khai',kieu:'tel'})
        +HM.ui.o({id:'ky-link',nhan:'Đường dẫn nguồn',kieu:'url',goiY:'https://maps.google.com/… hay trang Facebook của cơ sở',bat:true})
        +'<div class="ky-nut">'+HM.ui.nut('Thêm vào danh sách',{loai:'chinh',du:{ky:'them'}})+'</div></form>'})}

  /* thẻ câu trả lời vẽ khi mở, không vẽ lại theo lượt 30 giây: chữ chủ đang sửa không mất */
  function theTraLoi(){const c=(D.ds||[]).find(x=>x.ma===mo);if(!c||!c.tra_loi)return '';
    const zalo=c.sdt?'<a class="dna-nut chinh" href="https://zalo.me/'+E(c.sdt)+'" target="_blank" rel="noopener" data-ky="gui" data-ma="'+E(c.ma)+'">Gửi qua Zalo</a>':'';
    return HM.ui.the({tieu:'Câu trả lời cho '+c.ten,lop:'ky-the ky-tl',mau:'var(--dna-cho)',
      phu:(c.tra_loi_nguon==='claude'?'Claude soạn sẵn. ':'Câu trả lời mẫu (Claude chưa soạn được). ')
        +(D.co_bang_gia?'Giá trong câu lấy từ bảng giá của chủ.':'Chưa có bảng giá nên câu không ghi số tiền.')
        +' Sửa nếu cần. Bấm Gửi qua Zalo: câu được chép sẵn và Zalo của khách mở ra, dán (Ctrl V) rồi bấm gửi.',
      noi:'<label class="hm-o"><span>Câu trả lời</span><textarea data-ky-chu rows="6" maxlength="1500">'+E(c.tra_loi)+'</textarea></label>'
        +'<div class="ky-nut">'+zalo+(c.sdt?'<a class="dna-nut" href="tel:'+E(c.sdt)+'">Gọi '+E(c.sdt)+'</a>':'')
        +HM.ui.nut('Chép câu trả lời',{du:{ky:'chep'}})+HM.ui.nut('Soạn lại',{du:{ky:'soan',ma:c.ma}})+HM.ui.nut('Đóng',{du:{ky:'dong'}})+'</div>'})}

  function moTraLoi(){HM.dat(w.querySelector('.ky-tl-o'),theTraLoi());const t=w.querySelector('.ky-tl');if(t)t.scrollIntoView({block:'nearest'})}

  function ve(){if(!w)return;const tt=w.querySelector('.ky-tt');
    if(!D){HM.dat(tt,E(loi||'Đang lấy dữ liệu từ máy chủ…'));tt.classList.toggle('loi',!!loi);return}
    HM.dat(tt,E(loi||[D.noi?'Lấy khách từ website lần cuối: '+luc(D.keo_luc)+'.':'Chưa nối hệ thống quản trị website: chưa lấy được khách tự liên hệ.',
      D.loi?'Lỗi: '+D.loi:'',D.dang?'Đang soạn câu trả lời…':''].filter(Boolean).join(' ')));
    tt.classList.toggle('loi',!!loi);
    HM.dat(w.querySelector('.ky-dau-nut'),HM.ui.nut('Lấy khách mới từ website',{tat:!D.noi,du:{ky:'keo'}}));
    HM.dat(w.querySelector('.ky-tren'),tongQuan());
    if(!w.querySelector('[data-ky-form]'))HM.dat(w.querySelector('.ky-duoi'),khung());
    HM.dat(w.querySelector('.ky-bang-o'),bangDs())}

  async function nap(){clearTimeout(hen);const j=await lam('ky_xem');if(!w)return;
    if(j.error)loi=j.error;else{loi='';D=j.ky||null}ve();hen=setTimeout(nap,30000)}

  async function xong(j){if(!w)return;loi=j.error||'';await nap();if(!j.error&&j.msg)bao(j.msg)}

  async function chep(){const t=w.querySelector('[data-ky-chu]');if(!t)return false;
    try{await navigator.clipboard.writeText(t.value);return true}catch(_){return false}}

  async function bam(e){const b=e.target.closest('[data-ky]');if(!b||!w)return;const k=b.dataset.ky;
    if(k==='loc'){loc=b.dataset.tt||'';return ve()}
    if(k==='mo'){mo=b.dataset.ma;return moTraLoi()}
    if(k==='dong'){mo='';return HM.dat(w.querySelector('.ky-tl-o'),'')}
    if(k==='chep')return bao(await chep()?'Đã chép câu trả lời. Dán vào Zalo hay tin nhắn rồi tự gửi.':'Không chép được. Bôi đen chữ trong ô rồi bấm Ctrl C.');
    if(k==='gui'){const ok=await chep();     /* không chặn link: Zalo của khách mở qua cầu nối của app */
      bao(ok?'Đã chép câu trả lời và mở Zalo của khách. Dán (Ctrl V) rồi bấm gửi.':'Zalo đang mở. Chưa chép được: bôi đen chữ trong ô rồi Ctrl C.');
      const j=await lam('ky_tt',b.dataset.ma+':da-lh');if(!w)return;if(!j.error)await nap();return}
    if(k==='them'){e.preventDefault();const f=id=>sach((w.querySelector('#'+id)||{}).value);
      if(!f('ky-ten')||!f('ky-link'))return bao('Ghi tên cơ sở và đường dẫn nguồn.');
      b.disabled=true;const j=await lam('ky_them',[f('ky-ten'),f('ky-loai'),f('ky-dc'),f('ky-sdt'),f('ky-link')].join(' | '));if(!w)return;b.disabled=false;
      if(!j.error)w.querySelector('[data-ky-form]').reset();return xong(j)}
    const L={keo:['ky_keo'],soan:['ky_soan',b.dataset.ma]}[k];if(!L)return;
    b.disabled=true;const j=await lam(L[0],L[1]);if(!w)return;b.disabled=false;
    if(k==='soan'&&!j.error){mo='';HM.dat(w.querySelector('.ky-tl-o'),'')}
    xong(j)}

  async function doi(e){const s=e.target.closest('[data-ky-tt]');if(!s||!w)return;
    s.disabled=true;const j=await lam('ky_tt',s.dataset.kyTt+':'+s.value);if(!w)return;xong(j)}

  HM.dangKy({ten:'khach-y-te',nhan:'Khách y tế',nhom:'Phòng ban',tu:'khach y te chat thai y te phong kham nha khoa benh vien hop dong thu gom bao gia tra loi khach',
    mount(noi,a){api=a;w=document.createElement('div');w.className='m-c m-khach-y-te';
      w.innerHTML='<header class="m-dau"><i class="dna-cham" aria-hidden="true"></i><h3>Khách y tế</h3><span class="ky-dau-nut"></span>'
        +'<a class="dna-nut" href="#/man/website-seo">Website &amp; SEO</a><p class="ky-tt" role="status"></p></header>'
        +'<div class="ky-ds"><div class="ky-tl-o"></div><div class="ky-tren"></div><div class="ky-duoi"></div></div>';
      w.addEventListener('click',bam);w.addEventListener('change',doi);
      w.addEventListener('submit',e=>e.preventDefault());
      w.addEventListener('input',e=>{if(e.target.matches('[data-ky-tim]')&&D){tim=e.target.value;HM.dat(w.querySelector('.ky-bang-o'),bangDs())}});
      noi.append(w);nap()},
    unmount(){clearTimeout(hen);w=null;D=null;mo=''}
  });
})();
