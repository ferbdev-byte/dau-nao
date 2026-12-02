/* ================= host-moi/man/bao-cao.js: màn Báo cáo điều hành (B38-3 nhóm B) =================
   Máy chủ tự lập báo cáo sau mỗi lượt đồng bộ (thienkhu/dieu_hanh.py); chỉ quản trị viên có phiên xem được, máy chủ xét ở mỗi lần gọi
   /api/tai-lieu. Màn chỉ bày đúng dữ liệu máy chủ gửi (mọi chữ qua HM.esc), không vẽ số liệu mẫu. Phân tích hỗ trợ quyết định
   (thienkhu/quyet_dinh.py) chỉ để tham khảo: không có nút làm việc nào trong các phương án. Logic chép từ js/bao-cao-dieu-hanh*.js. */
(()=>{
  const NANG={cao:'cao',vua:'vang',thap:''};
  const QD_PHAN=[['du_kien','Dữ kiện có chứng cứ: AI nêu, có dẫn mã; máy chỉ kiểm mã và con số, đối chiếu dòng bằng chứng bên dưới','moi'],
    ['nguyen_nhan','Nguyên nhân AI nêu, có dẫn chứng cứ: máy chỉ kiểm mã và con số, chưa xác minh quan hệ nhân quả','moi'],
    ['nhan_dinh','Nhận định của AI: suy luận, chưa xác minh','vang'],['anh_huong','Ảnh hưởng có thể xảy ra: suy luận của AI, chưa xác minh','vang']];
  const QD_PA=[['uu_diem','Ưu điểm'],['han_che','Hạn chế'],['rui_ro','Rủi ro'],['dieu_kien','Điều kiện áp dụng']];
  const BD_TEN={moi:'Tài liệu mới',noi_dung:'Nội dung thay đổi',chuyen:'Di chuyển, đổi tên, chuyển ngăn',duyet:'Đặt vào ngăn đã duyệt',rut:'Rút khỏi ngăn đã duyệt',mat:'Không còn trong nguồn'};
  let w=null,api=null,dh=null,R=null,loc='tat_ca',dang=false,qdDang=false,dong=0;     /* dong: lượt mở màn; câu trả lời về sau khi đã đóng màn thì bỏ */
  const E=HM.esc,$w=c=>w.querySelector(c);
  /* gửi POST /api/tai-lieu như trang cũ (X-DauNao, máy chủ xét phiên quản trị); vỏ có api.goi (cùng cách nhóm A) thì dùng nó */
  const post=b=>api.goi?api.goi('/api/tai-lieu',b):fetch('/api/tai-lieu',{method:'POST',headers:{'Content-Type':'application/json','X-DauNao':'1'},body:JSON.stringify(b)}).then(r=>r.json()).catch(()=>({error:'Không gọi được máy chủ.'}));
  const chip=(c,l)=>'<span class="dna-chip hm-chip dh-c'+(l?' '+l:'')+'">'+E(c)+'</span>';
  const rong=c=>HM.ui.rong(c);
  const tt=(c,xau)=>'<p class="hm-mo'+(xau?' loi':'')+'">'+E(c)+'</p>';
  const nut=(c,k,v,them)=>'<button type="button" class="dna-nut" data-dh-'+k+'="'+E(v)+'"'+(them||'')+'>'+E(c)+'</button>';
  const drive=fid=>'<a class="dh-lk" href="https://drive.google.com/open?id='+encodeURIComponent(fid)+'" target="_blank" rel="noopener noreferrer">Mở trên Drive</a>';
  const lk=fid=>fid?'<span class="dh-lks">'+drive(fid)+nut('Lịch sử phiên bản','ls',fid)+'</span>':'';
  const xong=dau=>dau!==dong||!w;
  async function nap(){
    if(dang)return;dang=true;const d=dong;$w('[data-dh-moi]').disabled=true;const t=$w('.dh-tt');t.classList.remove('loi');t.textContent='Đang lấy báo cáo từ máy chủ…';
    const j=await post({viec:'dieu_hanh'});if(xong(d))return;dang=false;$w('[data-dh-moi]').disabled=false;
    if(j.error){t.textContent=j.error;t.classList.add('loi');$w('[data-dh-ai]').disabled=true;return}
    R=j;$w('.dh-than').hidden=false;ve();
  }
  function ve(){
    const j=R,tq=j.tong_quan||{},db=j.dong_bo||{};
    $w('.dh-tt').textContent=j.luu?'Báo cáo máy lập sau lượt đồng bộ, đã lưu; dữ liệu chưa đổi từ lúc đó.':'Dữ liệu vừa đổi: máy lập báo cáo ngay khi xem (vòng đồng bộ sẽ lưu ở lượt sau).';
    $w('.dh-moc').innerHTML=chip(db.xong?'Đồng bộ Drive thành công lúc '+db.xong:'Chưa có lượt đồng bộ Drive nào thành công trọn',db.xong?'':'xau')+chip('Báo cáo tạo lúc '+j.luc)
      +chip(j.trong?'Chưa có dữ liệu':j.day_du?'Kết quả đầy đủ':'Chưa đầy đủ: '+(j.ly_do||[]).join('; '),j.trong||!j.day_du?'vang':'tot')+(db.loi?chip('Lượt kéo gần nhất lúc '+db.keo+' không xong','xau'):'');
    $w('[data-dh-ai]').disabled=!!j.trong||!(j.van_de||[]).length;
    veNx(j.nhan_xet?Object.assign({luu:true},j.nhan_xet):null);
    if(j.trong){
      $w('.dh-tq').innerHTML=rong('Chưa có dữ liệu: chưa có tài liệu Google Drive nào trong sổ phiên bản. Máy chỉ lập báo cáo từ tài liệu thật, không tạo báo cáo hay số liệu mẫu. '+(j.du_lieu||''));
      ['.dh-vd','.dh-bd','.dh-ct'].forEach(c=>{$w(c).innerHTML=rong('Chưa có dữ liệu.')});$w('.dh-vd-dem').textContent='';return;
    }
    const so=[[tq.tai_lieu,'Tài liệu đang có',tq.mat?tq.mat+' không còn trong nguồn':''],[tq.van_de,'Vấn đề cần chú ý',(tq.cao||0)+' mức cao · '+(tq.moi||0)+' mới'],
      [tq.xac_minh,'Máy xác minh',(tq.nghi_van||0)+' nghi vấn cần kiểm tra'],[tq.bien_dong,'Biến động '+((j.bien_dong||{}).ngay||7)+' ngày',(tq.da_phan_tich||0)+'/'+(tq.tai_lieu||0)+' đã phân tích']]
      .map(([n,ten,phu])=>HM.ui.so(ten,String(n||0),phu)).join('');
    const luoi=[['Theo loại',tq.nhom],['Theo bàn làm việc',tq.ban],['Theo ngăn (trạng thái tài liệu)',tq.trang_thai],['Phê duyệt thực tế (bằng chứng trong sổ phiên bản)',tq.duyet],
      ['Cập nhật trên Drive',tq.cap_nhat],['Cách máy nhận biết loại',tq.cach_loai]].map(([ten,ds])=>{ds=ds||[];const max=Math.max(1,...ds.map(x=>x[1]));
        return'<div class="dh-bang"><h4 class="dna-nhan">'+E(ten)+'</h4><ul>'+(ds.length?ds.map(([x,n])=>'<li><span>'+E(x)+'</span><b>'+E(n)+'</b><i style="width:'+Math.round(n*100/max)+'%"></i></li>').join(''):'<li class="hm-rong">Không có</li>')+'</ul></div>'}).join('');
    $w('.dh-tq').innerHTML='<div class="dh-so">'+so+'</div><div class="dh-luoi">'+luoi+'</div>'
      +tt('“Đã xong” là ngăn tài liệu, không phải đã duyệt. Máy chỉ ghi đã duyệt khi sổ phiên bản có bằng chứng: phiên bản được đặt vào ngăn đã duyệt, hay trùng nội dung một bản như vậy.');
    veVd();veBd();veCt();napQdDs();
  }
  function nguon(ds){const theo=new Map();
    for(const s of ds||[]){const k=s.fid+'#'+s.n;if(!theo.has(k))theo.set(k,Object.assign({},s,{cac:[]}));if(s.dong)theo.get(k).cac.push(s)}
    return'<ul class="dh-nguon">'+[...theo.values()].map(s=>'<li><b>'+E(s.ten)+'</b> · phiên bản '+E(s.n)+'/'+E(s.tong)+' · sửa trên Drive '+E(s.luc)+' · '+E(s.chu_tt)+' · '+E(s.noi)+' · File ID '+E(s.fid||'không có')+lk(s.fid)
      +s.cac.map(d=>'<q class="dh-dong">dòng '+E(d.dong)+': '+E(d.chu)+'</q>').join('')+'</li>').join('')+'</ul>'}
  function qdNut(x){const c=(R&&R.qd||{})[x.khoa];return c?nut('Xem phân tích AI đã lưu ('+c.luc+')','qd-xem',c.id):nut('Phân tích sâu (AI)','qd',x.khoa)}
  function veVd(){
    const vd=R.van_de||[],ok=x=>loc==='tat_ca'||(loc==='moi'?x.moi:x.muc===loc);
    w.querySelectorAll('[data-dh-loc]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.dhLoc===loc)));
    const ra=vd.filter(ok).map(x=>'<li class="dh-vd-o '+(NANG[x.nang]||'')+'"><div class="dh-the">'+chip(x.chu_nang,NANG[x.nang])+chip(x.chu_muc,x.muc==='xac_minh'?'tot':'vang')
      +chip(x.moi?'Mới':'Đã báo từ '+x.tu,x.moi?'moi':'')+chip(x.ten_kieu)+(x.nhom||[]).map(g=>chip(g,'nhom')).join('')+'</div>'
      +'<p class="dh-chu">'+E(x.chu)+'</p><details><summary>Nguồn và bằng chứng ('+(x.nguon||[]).length+')</summary>'+nguon(x.nguon)+'</details><p class="dh-nut">'+qdNut(x)+'</p></li>');
    $w('.dh-vd').innerHTML=ra.length?ra.join(''):'<li class="hm-rong">'+E(vd.length?'Không có vấn đề nào khớp bộ lọc.':'Không thấy vấn đề nào theo các luật của máy.')+'</li>';
    $w('.dh-vd-dem').textContent=vd.length+' vấn đề';
  }
  function veBd(){
    const bd=R.bien_dong||{};
    if(!bd.tong){$w('.dh-bd').innerHTML=rong('Không có thay đổi nào trong '+(bd.ngay||7)+' ngày qua.');return}
    const xau=k=>k==='mat'||k==='rut'?'vang':'';
    $w('.dh-bd').innerHTML='<div class="dh-the">'+Object.entries(bd.dem||{}).filter(([,n])=>n).map(([k,n])=>chip((BD_TEN[k]||k)+': '+n,xau(k))).join('')+'</div>'
      +'<ul class="dh-bd-ds">'+(bd.ds||[]).map(x=>'<li><time>'+E(x.luc)+'</time>'+chip(x.chu_loai,xau(x.loai))+'<b>'+E(x.ten)+'</b><small>'+E(x.viec+' · phiên bản '+x.n+'/'+x.tong+' · '+x.noi+' · File ID '+x.fid)+'</small>'+lk(x.fid)+'</li>').join('')+'</ul>'
      +(bd.tong>(bd.ds||[]).length?tt('Còn '+(bd.tong-(bd.ds||[]).length)+' thay đổi cũ hơn không hiện.'):'');
  }
  function veCt(){
    const j=R;
    $w('.dh-ct').innerHTML=tt('Nhóm theo khách hàng, đối tác, dự án, công trình máy thấy nguyên văn trong chữ tài liệu. '+(j.chua_nhom?j.chua_nhom+' tài liệu chưa xác định được nhóm.':''))
      +((j.nhom||[]).length?(j.nhom||[]).map(g=>'<details class="dh-nhom-o"><summary><b>'+E(g.ten)+'</b> · '+E(g.chu_kieu)+' · '+g.tai_lieu.length+' tài liệu · '+E(g.so_van_de)+' vấn đề'+(g.cao?' ('+E(g.cao)+' mức cao)':'')+'</summary>'
        +'<ul class="dh-nguon">'+g.tai_lieu.map(t=>'<li><b>'+E(t.ten)+'</b> · '+E(t.loai+' · '+t.chu_tt+' · '+t.chu_duyet+' · phiên bản '+t.n+'/'+t.tong+' · sửa '+t.luc)+lk(t.fid)+'</li>').join('')+'</ul></details>').join('')
        :rong('Chưa xác định được công trình, dự án hay khách hàng nào từ chữ tài liệu.'))
      +((j.chua_xet||[]).length?'<details><summary>Chưa phân tích được ('+j.chua_xet.length+')</summary><ul class="dh-nguon">'+j.chua_xet.map(x=>'<li>'+E(x.ten+' · phiên bản '+x.n+'/'+x.tong+' · '+x.chu_ly_do+' · File ID '+x.fid)+'</li>').join('')+'</ul></details>':'')
      +'<details><summary>Bản báo cáo chữ (máy lập, có nguồn từng nhận định)</summary><button type="button" class="dna-nut" data-dh-chep>Chép bản chữ</button><pre class="dh-chu-bc">'+E(j.chu||'')+'</pre></details>';
  }
  function veNx(nx){
    const o=$w('.dh-nx');if(!nx){o.hidden=true;o.innerHTML='';return}o.hidden=false;const h='<h3 class="dna-nhan">Nhận xét của AI</h3>';
    if(nx.error){o.innerHTML=h+tt(nx.error,true);return}
    if(nx.dang){o.innerHTML=h+tt('Claude đang viết nhận xét từ báo cáo máy lập, máy kiểm từng câu… Có thể mất vài phút.');return}
    o.innerHTML=h+(nx.xac_minh?chip('Đã qua bước kiểm của máy: mỗi câu có mã bằng chứng, con số đúng phiên bản được dẫn','tot')+'<pre class="dh-tl">'+E(nx.tra_loi||'')+'</pre>'
        +((nx.nguon||[]).length?'<h4 class="dna-nhan">Nguồn máy ghi theo mã</h4><ul class="dh-nguon">'+nx.nguon.map(x=>'<li>'+E(x)+'</li>').join('')+'</ul>':'')
      :chip('Không đạt bước kiểm của máy sau '+(nx.lan||0)+' lần: máy không đưa chữ nào của Claude ra. Báo cáo máy lập bên dưới vẫn đúng.','xau'))
      +tt('Viết lúc '+nx.luc+(nx.luu?'; đã lưu cho đúng dữ liệu này, bấm lại không gọi Claude lần nữa.':'.'));
  }
  async function nhanXet(){const b=$w('[data-dh-ai]');if(b.disabled)return;b.disabled=true;veNx({dang:true});$w('.dh-nx').scrollIntoView({behavior:'smooth',block:'nearest'});
    const d=dong,j=await post({viec:'nhan_xet_dh'});if(xong(d))return;b.disabled=false;veNx(j)}
  /* ---- phân tích hỗ trợ quyết định ---- */
  const qdDs=(ten,ds,l)=>'<div class="dh-qd-muc">'+chip(ten,l)+'<ul>'+((ds||[]).length?ds.map(c=>'<li>'+E(c)+'</li>').join(''):'<li class="hm-rong">Không có</li>')+'</ul></div>';
  const qdTran=()=>{const t=R&&R.qd_tran;return t?'Hôm nay đã gọi Claude '+t.goi+(t.tran?'/'+t.tran:'')+' lần cho phân tích quyết định.':''};
  function qdVe(j){
    const o=$w('.dh-qd');o.hidden=false;const h='<h3 class="dna-nhan">Phân tích hỗ trợ quyết định</h3>';
    if(j.dang){o.innerHTML=h+tt('Claude đang phân tích vấn đề từ bằng chứng, máy kiểm từng câu… Có thể mất vài phút.');return}
    if(j.error){o.innerHTML=h+tt(j.error,true);return}
    const vd=j.van_de||{},k=j.ket,bc=j.bang_chung||[];let r=h+chip(j.tham_khao||'Bản phân tích tham khảo, không phải quyết định đã phê duyệt.','may')+'<p class="dh-chu">Vấn đề: '+E(vd.chu||'')+'</p>'
      +'<div class="dh-the">'+chip(vd.chu_nang||'',NANG[vd.nang])+chip(vd.chu_muc||'',vd.muc==='xac_minh'?'tot':'vang')+chip(vd.ten_kieu||'')+chip(j.chu_trang||'',j.trang==='hien_hanh'?'tot':'vang')
      +chip(j.luu?'Bản đã lưu lúc '+j.luc:'Vừa phân tích lúc '+j.luc,'moi')+'</div>';
    if(!j.xac_minh||!k){r+=chip('Không đạt bước kiểm của máy sau '+(j.lan||0)+' lần gọi: máy không đưa chữ nào của Claude ra.','xau');
      if((j.loi_kiem||[]).length)r+='<details><summary>Loại lỗi máy thấy</summary><ul class="dh-nguon">'+j.loi_kiem.map(x=>'<li>'+E(x)+'</li>').join('')+'</ul></details>'}
    else{
      if(!k.du_co_so)r+=chip('Không đủ cơ sở để đề xuất phương án: xem thông tin còn thiếu bên dưới. Máy không tự đặt số liệu, chi phí hay kết luận.','xau');
      r+=tt('Máy chỉ kiểm mã bằng chứng có thật và mọi con số có trong đúng phiên bản được dẫn; điều đó KHÔNG có nghĩa nội dung AI diễn giải đã được xác minh. '
        +'Phần có chứng cứ (xanh dương) cần đối chiếu dòng bằng chứng; phần suy luận (vàng) chưa được xác minh.')
        +'<div class="dh-qd-luoi">'+QD_PHAN.map(([kh,ten,l])=>qdDs(ten,k[kh],l)).join('')+'</div>';
      if((k.phuong_an||[]).length)r+='<h4 class="dna-nhan">Phương án tham khảo do AI đề xuất, chưa xác minh: người điều hành cân nhắc và tự quyết định (máy không làm việc nào trong đây)</h4><div class="dh-pa">'
        +k.phuong_an.map((p,i)=>'<div class="dh-pa-o dna-the"><h4>Phương án '+(i+1)+': '+E(p.ten)+'</h4><p class="dh-chu">'+E(p.mo_ta||'')+'</p>'+QD_PA.map(([kh,ten])=>qdDs(ten,p[kh],kh==='rui_ro'?'cao':'')).join('')+'</div>').join('')+'</div>';
      r+=qdDs('Thông tin còn thiếu',k.thieu,'vang')}
    if(bc.length)r+='<details'+(j.xac_minh?' open':'')+'><summary>Bằng chứng: tài liệu, File ID, phiên bản, nội dung ('+bc.length+')</summary><ul class="dh-nguon">'
      +bc.map(m=>'<li'+(m.dan?' class="dan"':'')+'><b>['+E(m.ma)+'] '+E(m.ten)+'</b> · phiên bản '+E(m.n)+'/'+E(m.tong)+' · sửa trên Drive '+E(m.luc)+' · '+E(m.chu_tt)+' · '+E(m.noi)+' · File ID '+E(m.fid||'không có')+lk(m.fid)
        +'<details><summary>'+(m.toan_van?'Toàn văn máy đưa Claude':'Các dòng máy đưa Claude')+' ('+(m.dong||[]).length+' dòng)</summary>'+(m.dong||[]).map(x=>'<q class="dh-dong">'+E(x)+'</q>').join('')+'</details></li>').join('')+'</ul></details>';
    r+='<p class="dh-nut">'+(j.trang!=='khong_con'?nut('Phân tích lại (gọi Claude)','qd-lai',j.khoa,' title="Tính vào trần lần gọi mỗi ngày"'):'')+'</p>'+tt((j.du_lieu||'')+' '+qdTran());
    o.innerHTML=r;
  }
  async function qd(b,cuon){
    if(qdDang)return;qdDang=true;const d=dong;qdVe({dang:true});if(cuon)$w('.dh-qd').scrollIntoView({behavior:'smooth',block:'start'});
    const j=await post(b);if(xong(d))return;qdDang=false;
    if(!j.error&&j.id&&R){R.qd=R.qd||{};R.qd[j.khoa]={id:j.id,luc:j.luc,xac_minh:j.xac_minh};if(!j.luu&&R.qd_tran)R.qd_tran.goi+=(j.lan||0);if(!R.trong)veVd();napQdDs()}
    qdVe(j);if(cuon)$w('.dh-qd').scrollIntoView({behavior:'smooth',block:'start'});
  }
  async function napQdDs(){
    const d=dong,j=await post({viec:'qd_ds'});if(xong(d))return;const o=$w('.dh-qd-ds');
    if(j.error){o.innerHTML='<li class="hm-rong">'+E(j.error)+'</li>';return}
    $w('.dh-qd-dem').textContent=(j.ds||[]).length+' bản · hôm nay gọi Claude '+j.goi+(j.tran?'/'+j.tran:'')+' lần';
    o.innerHTML=(j.ds||[]).length?j.ds.map(x=>{const v=x.van_de||{};return'<li><div class="dh-the"><time>'+E(x.luc)+'</time>'
      +chip(x.xac_minh?(x.du_co_so?x.so_pa+' phương án':'Không đủ cơ sở'):'Không đạt bước kiểm',x.xac_minh?'tot':'xau')+chip(x.chu_trang,x.trang==='hien_hanh'?'':'vang')+chip(v.ten_kieu||'')+'</div>'
      +'<p class="dh-chu">'+E(v.chu||'')+'</p>'+nut('Xem','qd-xem',x.id)+'</li>'}).join('')
      :'<li class="hm-rong">Chưa có bản phân tích nào. Bấm "Phân tích sâu (AI)" ở một vấn đề để bắt đầu.</li>';
  }
  const khoi=(t,lop,them)=>'<section class="dna-the hm-the dh-khoi"><span class="hm-the-dau"><span class="dna-nhan">'+E(t)+'</span>'+(them||'')+'</span><div class="'+lop+'"></div></section>';
  HM.dangKy({ten:'bao-cao',nhan:'Báo cáo điều hành',nhom:'Điều hành',tu:'van de bien dong cong trinh du an khach hang quyet dinh nhan xet ai',
    mount(noi,a,d){api=a;dh=d;dong++;dang=false;qdDang=false;R=null;w=document.createElement('div');w.className='m-bao-cao';
      w.innerHTML='<header class="dh-dau"><p class="hm-mo dh-tt" role="status">Chỉ quản trị viên đã đăng nhập mới xem được; máy chủ xét quyền ở mỗi lần xem.</p>'
        +'<p class="dh-nut"><button type="button" class="dna-nut" data-dh-moi>Làm mới</button><button type="button" class="dna-nut hm-nut-chinh" data-dh-ai disabled>Nhận xét của AI</button></p></header>'
        +'<div class="dh-moc dh-the" aria-label="Thời điểm dữ liệu"></div><section class="dna-the dh-nx" aria-live="polite" hidden></section><section class="dna-the dh-qd" aria-live="polite" hidden></section>'
        +'<div class="dh-than" hidden>'+khoi('Tổng quan','dh-tq')
        +'<section class="dna-the hm-the dh-khoi"><span class="hm-the-dau"><span class="dna-nhan">Vấn đề cần chú ý</span><em class="dh-vd-dem"></em></span>'
          +'<p class="dh-loc" role="group" aria-label="Lọc vấn đề">'+[['tat_ca','Tất cả'],['xac_minh','Máy xác minh'],['nghi_van','Nghi vấn'],['moi','Mới']].map(([k,t])=>'<button type="button" class="dna-chip hm-chip" data-dh-loc="'+k+'" aria-pressed="'+(k===loc)+'">'+t+'</button>').join('')+'</p>'
          +'<ol class="dh-vd"></ol></section>'
        +khoi('Biến động','dh-bd')+khoi('Báo cáo chi tiết','dh-ct')
        +'<section class="dna-the hm-the dh-khoi"><span class="hm-the-dau"><span class="dna-nhan">Phân tích hỗ trợ quyết định đã lưu</span><em class="dh-qd-dem"></em></span>'
          +tt('Bản tham khảo của AI, không phải quyết định đã phê duyệt. Mỗi bản gắn với đúng dữ liệu lúc phân tích; tài liệu đổi thì bản đó ghi đã cũ.')+'<ol class="dh-vd dh-qd-ds"></ol></section></div>';
      noi.append(w);
      w.addEventListener('click',e=>{const t=e.target;let b;
        if(t.closest('[data-dh-moi]'))return nap();
        if(t.closest('[data-dh-ai]'))return nhanXet();
        if((b=t.closest('[data-dh-loc]'))){loc=b.dataset.dhLoc;if(R&&!R.trong)veVd();return}
        if((b=t.closest('[data-dh-qd]')))return qd({viec:'qd_phan_tich',khoa:b.dataset.dhQd},true);
        if((b=t.closest('[data-dh-qd-lai]')))return qd({viec:'qd_phan_tich',khoa:b.dataset.dhQdLai,ep:true},false);
        if((b=t.closest('[data-dh-qd-xem]')))return qd({viec:'qd_xem',id:b.dataset.dhQdXem},true);
        if((b=t.closest('[data-dh-ls]')))return dh.mo('ai-tai-lieu',b.dataset.dhLs);           /* lịch sử phiên bản nằm ở màn AI tài liệu (nhóm A): tham số là File ID */
        if(t.closest('[data-dh-chep]')&&navigator.clipboard)navigator.clipboard.writeText(R&&R.chu||'').then(()=>{t.textContent='Đã chép'},()=>{t.textContent='Không chép được, bôi đen rồi Ctrl C'})});
      nap()},
    unmount(){dong++;w=null;api=null;dh=null}
  });
})();
