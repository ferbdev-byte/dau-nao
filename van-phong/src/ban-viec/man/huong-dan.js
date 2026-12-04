/* ================= man/huong-dan.js: màn "Hướng dẫn" (B56), thay màn Trợ giúp của B45 =================
   Chữ và ảnh của các mục không viết ở đây: build.py dựng HM.hdMuc = [{ma, ten, html}] từ docs/huong-dan-ban-viec/NN-<mã>.md (một nguồn; sửa
   hướng dẫn là sửa tệp .md rồi dựng lại). Màn này chỉ bày: cột trái là ô tìm và mục lục, cột phải là các mục xếp dọc, cuối cùng là phần Góp ý
   (gửi qua /api/gop-y; câu trả lời của người điều hành hiện ngay dưới). Mở thẳng một mục: #/man/huong-dan/<mã> (nút "? Hướng dẫn" ở thanh
   trên, dấu ? nhỏ ở mỗi khối của trang chính, chữ "Xem hướng dẫn" ở màn Chuẩn bị máy). luon:true: mở được cả khi một màn chặn đang đứng (vo.js).
   Mục ten-chuan (cách đặt tên file, kèm bảng mã loại công ty phát: mã | nghĩa | ví dụ | Chép mẫu, ba ví dụ sai kèm cách viết đúng) chỉ hiện
   khi có bảng tên chuẩn (HM.bv.tc: bảng chưa về hay công tắc ten_chuan_hien tắt thì null). Ô tìm bỏ dấu, lọc tới từng mục con (m-hd-doan:
   một câu hỏi của mục Câu hỏi thường gặp). Khung dựng một lần: chữ đang gõ không mất. */
const MAU=['p2','p6','p8','p3','p5'];
const KHOI=(i,ma,ten,trong)=>'<section class="dna-the m-hd-muc" style="--mau:var(--dna-'+MAU[i%5]+')" id="hd-'+ma+'" data-ma="'+ma+'"><h2 class="bv-t">'+ten+'</h2>'+trong+'</section>';
function BANG(dm){const B=HM.bv,e=HM.esc;
  const mau=x=>{const p=B.tach(x);return p?B.tenMau(p):e(x)},l=dm.loai[0],p=B.tach(l.vi_du),n=p&&p.ngay.split('-');
  const sai=p?[[B.kd(l.ten)+' '+B.kd(B.tachTu(p.doi)),'thiếu ngày, có dấu cách'],[l.ma+'_'+p.doi+'_'+n[2]+'-'+n[1]+'-'+n[0],'ngày viết ngược'],[l.ma+'_'+p.ngay,'thiếu tên khách']]:[];
  return'<table class="m-tg-bang"><thead><tr><th scope="col">Mã</th><th scope="col">Nghĩa</th><th scope="col">Ví dụ tên đầy đủ</th><th scope="col" aria-label="Chép mẫu"></th></tr></thead><tbody>'
    +dm.loai.map(x=>'<tr><td><span class="bv-tc"><b class="l">'+e(x.ma)+'</b></span></td><td>'+e(x.ten)+'</td><td>'+mau(x.vi_du)+'</td><td><button type="button" class="dna-nut" data-lam="chep" data-chu="'+e(x.vi_du)+'">Chép mẫu</button></td></tr>').join('')+'</tbody></table>'
    +'<ul class="m-tg-ds">'+[dm.doi_tac,dm.ngay].filter(Boolean).map(x=>'<li>'+e(x)+'</li>').join('')+'</ul>'
    +(sai.length?'<h3>Ba ví dụ sai và cách viết đúng</h3><ul class="m-tg-ds">'+sai.map(x=>'<li><span class="bv-loi">Sai:</span> <span class="m-tg-sai">'+e(x[0])+'</span> ('+x[1]+'). <span class="bv-tot">Đúng:</span> '+mau(l.vi_du)+'</li>').join('')+'</ul>':'')}
HM.dangKy({ten:'huong-dan',nhan:'Hướng dẫn',them:true,thu:45,luon:true,
  mount(goc,api,dh,tham){const M=HM.hdMuc||[],e=HM.esc,B=HM.bv,$=id=>goc.querySelector('#'+id),tat={};
    goc.innerHTML='<div class="m-hd"><div class="m-hd-ml"><label class="bv-nhan"><span>Tìm trong hướng dẫn</span><input class="bv-o" id="hd-o" type="search" autocomplete="off" maxlength="60" placeholder="Ví dụ: quên mật khẩu"></label>'
      +'<ul id="hd-ml">'+M.map((m,i)=>'<li data-ma="'+m.ma+'"><button type="button" class="dna-nut" data-lam="muc">'+(i+1)+'. '+e(m.ten)+'</button></li>').join('')
      +'<li data-ma="gop-y"><button type="button" class="dna-nut" data-lam="muc">Góp ý cho người điều hành</button></li></ul></div>'
      +'<div class="bv-cot m-hd-nd"><p class="dna-the" id="hd-rong" role="status" hidden>Không có mục nào chứa chữ đó. Gõ ít chữ hơn, hoặc xoá ô tìm rồi kể cho người điều hành ở phần Góp ý cuối trang.</p>'
      +M.map((m,i)=>KHOI(i,m.ma,(i+1)+'. '+e(m.ten),m.html+(m.ma==='ten-chuan'?'<div class="bv-cot" id="hd-tc"></div>':''))).join('')
      +KHOI(3,'gop-y','Góp ý cho người điều hành','<p>Hướng dẫn chưa có điều bạn cần, hay Bàn Việc chỗ nào chưa ổn: kể ở đây, người điều hành đọc và trả lời.</p>'
        +'<form id="hd-f" class="bv-cot"><label class="bv-nhan"><span>Chuyện gì?</span><select class="bv-o" id="hd-loai"></select></label>'
        +'<label class="bv-nhan"><span>Kể ngắn gọn</span><textarea class="bv-o" id="hd-nd" placeholder="Ví dụ: phiếu cân hôm qua bị xếp nhầm chỗ."></textarea></label>'
        +'<div class="bv-hang"><button type="submit" class="dna-nut hm-nut-chinh">Gửi góp ý</button></div></form><ul class="bv-ds" id="hd-ds"></ul>')+'</div></div>';
    /* tới một mục (hay câu hỏi Lỡ xoá file); mục đặt tên file đang ẩn thì tới mục Bỏ file vào Drive */
    const den=ma=>{if(!/^[a-z-]+$/.test(ma||''))return;const k=ma==='xoa'?goc.querySelector('[data-lam=thung-rac]'):$('hd-'+(ma==='ten-file'?'ten-chuan':ma));
      let d=k&&(k.closest('.m-hd-doan')||k);if(d&&d.closest('[hidden]'))d=$('hd-bo-file');if(d)d.scrollIntoView({block:'start'})};
    /* ô tìm: mọi từ gõ vào (đã bỏ dấu) phải là đầu một từ trong mục; mục có mục con khớp thì chỉ bày các mục con đó */
    const loc=()=>{const q=B.kd($('hd-o').value).split(' ').filter(Boolean),hop=x=>{const c=' '+B.kd(x.textContent);return q.every(w=>c.indexOf(' '+w)>=0)};let n=0;
      goc.querySelectorAll('.m-hd-muc').forEach(s=>{const ds=[...s.querySelectorAll('.m-hd-doan')],con=q.length?ds.filter(hop):[],hien=!tat[s.dataset.ma]&&hop(s);
        ds.forEach(d=>{d.hidden=con.length>0&&con.indexOf(d)<0});s.hidden=!hien;$('hd-ml').querySelector('[data-ma="'+s.dataset.ma+'"]').hidden=!hien;n+=hien});
      $('hd-rong').hidden=n>0};
    $('hd-o').addEventListener('input',()=>{loc();HM.$('hm-man').scrollTop=0});
    HM.bam(goc,{muc:b=>den(b.parentNode.dataset.ma),'thung-rac':b=>HM.lam(b,'mo-thung-rac',{},'Đã mở Thùng rác của Drive trong trình duyệt.'),
      chep:b=>(navigator.clipboard?navigator.clipboard.writeText(b.dataset.chu):Promise.reject()).then(()=>HM.bao('Đã chép mẫu '+b.dataset.chu+'. Dán vào tên file rồi sửa tên khách và ngày.'),()=>HM.bao('Chưa chép được. Bôi đen tên mẫu rồi bấm chuột phải, chọn Sao chép.',true))});
    $('hd-f').addEventListener('submit',async ev=>{ev.preventDefault();const nd=$('hd-nd'),chu=nd.value.trim();if(chu.length<3)return nd.focus();
      if(await HM.lam($('hd-f').querySelector('[type=submit]'),'gop-y',{loai:$('hd-loai').value,noi_dung:chu},'Đã gửi góp ý. Người điều hành trả lời thì hiện ở ngay đây.'))nd.value=''});
    this.bo=api.nghe(s=>{const t=(s&&s.tram)||{},G=t.gop_y||{},now=t.now||Date.now()/1000,dm=B.tc(t);
      tat['ten-chuan']=!dm;if(dm&&$('hd-tc'))HM.dat($('hd-tc'),BANG(dm));
      HM.dat($('hd-loai'),(G.loai||[]).filter(x=>typeof x==='string').map(x=>'<option>'+e(x)+'</option>').join(''));
      if(G.dai>0)$('hd-nd').maxLength=G.dai;
      HM.dat($('hd-ds'),(G.ds||[]).filter(x=>x&&x.nd).map(x=>'<li><span>'+e(x.nd)+'<small>'+e([x.loai,x.luc?'gửi '+HM.truoc(x.luc,now):'',x.tra?'':x.xem?'người điều hành đã xem':'chưa ai xem'].filter(Boolean).join(' · '))+'</small>'
        +(x.tra?'<small class="bv-tot">Trả lời: '+e(HM.loiDoc(x.tra))+'</small>':'')+'</span></li>').join(''));
      loc()});
    loc();Promise.all([...goc.querySelectorAll('img')].map(i=>i.decode().catch(()=>{}))).then(()=>den(tham));      /* ảnh vẽ xong mới cuộn: mục ở dưới không bị ảnh phía trên đẩy lệch */
  },
  unmount(){this.bo&&this.bo()}
});
