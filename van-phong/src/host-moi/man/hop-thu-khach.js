/* ================= host-moi/man/hop-thu-khach.js: màn Hộp thư khách (B107), trong khu Website & SEO =================
   Một chỗ cho mọi khách tự tìm đến: bình luận page, form báo giá trên web, bài đã duyệt trong nhóm Facebook của công ty. Mỗi khách một trạng thái
   (mới, đã trả lời, đã báo giá, đã chốt, không chốt), đổi bằng ô chọn; số phút từ lúc khách hỏi tới lúc trả lời. Nút Trả lời mở màn soạn sẵn câu
   trả lời (Truyền thông, Khách y tế) hay mở nhóm. Máy chủ không nhắn gì cho khách. Dữ liệu qua lệnh ht_xem của phòng website
   (thienkhu/phong/hop_thu_khach.py); lấy lại mỗi 30 giây khi màn mở. Chữ khách là dữ liệu ngoài: mọi chữ qua HM.esc.
   Xếp hạng do máy chủ làm (thienkhu/hop_thu_khach.hang): khách hỏi chưa được trả lời lên đầu, chờ lâu nhất trước. Câu trả lời soạn sẵn mở ra ngay
   trong dòng, có nút Chép; gửi vẫn do chủ bấm (dán vào Zalo, hay nút Gửi trên màn Truyền thông). */
(()=>{
  let w=null,api=null,hen=0,D=null,loi='',loc='',nguon='',V=[];
  const E=HM.esc,TOI_DA=200;
  const lam=(lenh,gia)=>api.lam(Object.assign({do:'phong',ma:'website',lenh},gia!=null?{gia_tri:gia}:{}));
  const https=u=>/^https:\/\/[^\s"'<>]+$/.test(u||'');
  const phut=p=>p==null?'':p<60?p+' phút':p<1440?Math.floor(p/60)+' giờ'+(p%60?' '+p%60+' phút':''):Math.floor(p/1440)+' ngày';
  const bao=chu=>w&&HM.dat(w.querySelector('.htk-tt'),E(chu));

  function tongQuan(){const t=D.tk||{},d=t.dem||{},n=t.nguon||{};
    const chip=(ten,ky,gt,bat,cho)=>HM.ui.chip({ten,tt:bat?'ready':cho?'wait':'off',du:{htk:ky,gt}});
    return HM.ui.the({tieu:'Tổng quan',phai:(t.tong||0)+' khách',lop:'htk-the',mau:'var(--dna-p3)',
      phu:t.tl_tb!=null?'Trả lời trung bình sau '+phut(t.tl_tb)+' ('+t.tl_n+' khách hỏi trong 30 ngày).':'Chưa đo được thời gian trả lời: chưa có khách nào được trả lời.',
      noi:(t.cho_lau?'<p class="htk-cho">'+E(t.cho_lau+' khách hỏi chờ trả lời quá 1 giờ, lâu nhất '+phut(t.cho_lau_nhat)+'.')+'</p>':'')
        +'<div class="htk-nut" aria-label="Lọc theo trạng thái">'+chip('Mọi trạng thái','loc','',!loc)
        +Object.keys(D.tt||{}).map(k=>chip(D.tt[k]+' '+(d[k]||0),'loc',k,loc===k,k==='moi'&&d[k])).join('')+'</div>'
        +'<div class="htk-nut" aria-label="Lọc theo nguồn">'+chip('Mọi nguồn','nguon','',!nguon)
        +Object.keys(D.nguon||{}).map(k=>chip(D.nguon[k]+' '+(n[k]||0),'nguon',k,nguon===k)).join('')+'</div>'})}

  function traLoi(x){
    if(x.man)return '<a class="dna-nut" href="#/man/'+E(x.man)+'">Trả lời</a>'+(https(x.link)?' <a href="'+E(x.link)+'" target="_blank" rel="noopener">Xem bình luận</a>':'');
    return https(x.link)?'<a class="dna-nut" href="'+E(x.link)+'" target="_blank" rel="noopener">Mở nhóm</a>':''}

  function dong(x,i){
    const chon='<label class="vh" for="htk-'+E(x.ma)+'">Trạng thái</label><select id="htk-'+E(x.ma)+'" data-htk-tt="'+E(x.ma)+'">'
      +Object.keys(D.tt).map(k=>'<option value="'+k+'"'+(x.tt===k?' selected':'')+'>'+E(D.tt[k])+'</option>').join('')+'</select>';
    const nhap=x.nhap?'<details class="htk-nhap"><summary>Câu trả lời soạn sẵn</summary><p>'+E(x.nhap)+'</p>'+HM.ui.nut('Chép câu trả lời',{du:{htk:'chep',i:i}})+'</details>':'';
    const cho=x.tt==='moi'&&x.hoi&&x.luc?HM.ui.chip({ten:'Chờ '+(phut(Math.max(0,Math.round((Date.now()/1000-x.luc)/60)))||'0 phút'),tt:'wait'}):'';
    return [E((D.nguon||{})[x.nguon]||''),(x.ai?'<b>'+E(x.ai)+'</b>':'')+'<small class="hm-mo">'+E(x.chu||'')+'</small>'+nhap,
      x.luc?E(HM.gio(x.luc)+' '+HM.ngay(x.luc)):'',x.phut_tl!=null?E(phut(x.phut_tl)):cho,chon,traLoi(x)]}

  function bangDs(){const ds=(D.ds||[]).filter(x=>(!loc||x.tt===loc)&&(!nguon||x.nguon===nguon));V=ds;
    return HM.ui.the({tieu:'Khách',phai:ds.length+' dòng',lop:'htk-the',mau:'var(--dna-p4)',
      phu:'Khách hỏi chưa được trả lời xếp đầu, chờ lâu nhất trước. Máy không tự gửi: chép câu soạn sẵn hay bấm Trả lời để gửi. '+(D.nhan_tin||''),
      noi:(ds.length>TOI_DA?'<p class="hm-mo">'+E('Đang hiện '+TOI_DA+' dòng đầu: lọc theo trạng thái hay nguồn để xem dòng khác.')+'</p>':'')
        +'<div class="htk-bang">'+HM.ui.bang(['Nguồn','Khách','Lúc hỏi','Trả lời sau','Trạng thái',''],ds.slice(0,TOI_DA).map(dong),
          loc||nguon?'Không có khách nào khớp.':'Chưa có khách nào. Bình luận page, form báo giá và bài đã duyệt trong nhóm sẽ tự hiện ở đây.')+'</div>'})}

  function ve(){if(!w)return;const tt=w.querySelector('.htk-tt');
    if(!D){HM.dat(tt,E(loi||'Đang lấy dữ liệu từ máy chủ…'));tt.classList.toggle('loi',!!loi);return}
    tt.classList.toggle('loi',!!loi);if(loi)HM.dat(tt,E(loi));
    HM.dat(w.querySelector('.htk-tren'),tongQuan());HM.dat(w.querySelector('.htk-duoi'),bangDs())}

  async function nap(){clearTimeout(hen);const j=await lam('ht_xem');if(!w)return;
    if(j.error)loi=j.error;else{loi='';D=j.ht||null}ve();hen=setTimeout(nap,30000)}

  async function bam(e){const b=e.target.closest('[data-htk]');if(!b||!w)return;
    if(b.dataset.htk==='chep'){const x=V[+b.dataset.i];if(!x)return;
      try{await navigator.clipboard.writeText(x.nhap);bao('Đã chép câu trả lời. Dán vào Zalo hay ô trả lời rồi tự gửi.')}
      catch(_){bao('Không chép được. Bôi đen chữ rồi bấm Ctrl C.')}return}
    if(b.dataset.htk==='loc')loc=b.dataset.gt||'';else nguon=b.dataset.gt||'';ve()}

  async function doi(e){const s=e.target.closest('[data-htk-tt]');if(!s||!w)return;
    s.disabled=true;const j=await lam('ht_tt',s.dataset.htkTt+':'+s.value);if(!w)return;loi=j.error||'';await nap();if(!j.error&&j.msg)bao(j.msg)}

  HM.dangKy({ten:'hop-thu-khach',nhan:'Hộp thư khách',nhom:'Phòng ban',tu:'hop thu khach tin nhan binh luan form bao gia nhom facebook trang thai chot thoi gian tra loi',
    mount(noi,a){api=a;w=document.createElement('div');w.className='m-c m-hop-thu-khach';
      w.innerHTML='<header class="m-dau"><i class="dna-cham" aria-hidden="true"></i><h3>Hộp thư khách</h3>'
        +'<a class="dna-nut" href="#/man/website-seo">Website &amp; SEO</a><p class="htk-tt" role="status"></p></header>'
        +'<div class="htk-ds"><div class="htk-tren"></div><div class="htk-duoi"></div></div>';
      w.addEventListener('click',bam);w.addEventListener('change',doi);noi.append(w);nap()},
    unmount(){clearTimeout(hen);w=null;D=null}
  });
})();
