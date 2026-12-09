/* ================= man/huong-dan.js: màn "Hướng dẫn" (B56; B66 sắp lại theo việc) =================
   Chữ và ảnh của các mục không viết ở đây: build.py dựng HM.hdMuc = [{ma, ten, nhom, vai, html}] từ docs/huong-dan-ban-viec/NN-<mã>.md (một
   nguồn; sửa hướng dẫn là sửa tệp .md rồi dựng lại). Mỗi mục là một việc người dùng muốn làm ("Tôi muốn...").
   Trang đầu (#/man/huong-dan): ô tìm và danh sách các việc, xếp theo nhóm (tên nhóm lấy từ dòng nhom của mục). Bấm một việc thì mở đúng mục đó
   (#/man/huong-dan/<mã>), các mục khác ẩn; nút "Tất cả hướng dẫn" quay về danh sách. Gõ vào ô tìm (bỏ dấu) thì danh sách nhường chỗ cho các
   mục khớp, lọc tới từng mục con (m-hd-doan); lớp Kỹ thuật (details.m-hd-kt, mặc định thu gọn) tự mở khi chữ tìm nằm trong đó.
   Theo vai: mục vai "sep" chỉ bàn người duyệt (tram.duyet) thấy, và vì đứng đầu thư mục nên lên đầu danh sách của họ; mục vai "nhan-vien"
   thì bàn người duyệt không thấy; mục vai "quan-ly" chỉ bàn có màn Giao việc (B65: giao.ds.cao_nhat) thấy. Mục ten-chuan (kèm bảng mã loại công ty phát: mã | nghĩa | ví dụ | Chép mẫu, ba ví dụ sai kèm cách viết
   đúng) chỉ hiện khi có bảng tên chuẩn (HM.bv.tc). Địa chỉ tới một mục đang ẩn thì về mục gần nhất còn hiện, không có thì về danh sách.
   Cuối danh sách là Góp ý (gửi qua /api/gop-y; câu trả lời của người điều hành hiện ngay dưới). luon:true: mở được cả khi một màn chặn đang
   đứng (vo.js). Khung dựng một lần mỗi lần mở: chữ đang gõ không mất khi trạng thái về. */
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
  mount(goc,api,dh,tham){const M=HM.hdMuc||[],e=HM.esc,B=HM.bv,$=id=>goc.querySelector('#'+id),tat={},NH=[...new Set(M.map(m=>m.nhom))],GY='Góp ý cho người điều hành';let chon='';
    const CAU=(ma,ten)=>'<li data-ma="'+ma+'"><a class="dna-nut" href="#/man/huong-dan/'+ma+'">'+e(ten)+'</a></li>';
    goc.innerHTML='<div class="bv-cot m-hd"><label class="bv-nhan"><span>Tìm trong hướng dẫn</span><input class="bv-o" id="hd-o" type="search" autocomplete="off" maxlength="60" placeholder="Ví dụ: duyệt, drive, quên mật khẩu"></label>'
      +'<div class="bv-hang" id="hd-ve" hidden><button type="button" class="dna-nut" data-lam="ve"><span aria-hidden="true">←</span> Tất cả hướng dẫn</button></div>'
      +'<p class="dna-the" id="hd-rong" role="status" hidden>Không có mục nào chứa chữ đó. Gõ ít chữ hơn, hoặc bấm Tất cả hướng dẫn rồi kể cho người điều hành ở phần Góp ý.</p>'
      +'<nav class="bv-cot" id="hd-ml" aria-label="Các việc có hướng dẫn"><h2 class="bv-t">Bạn muốn làm gì?</h2>'
        +NH.map((n,i)=>'<section class="m-hd-nhom" style="--mau:var(--dna-'+MAU[i%5]+')"><h3 class="dna-nhan">'+e(n)+'</h3><ul>'+M.filter(m=>m.nhom===n).map(m=>CAU(m.ma,m.ten)).join('')+'</ul></section>').join('')
        +'<section class="m-hd-nhom" style="--mau:var(--dna-p3)"><h3 class="dna-nhan">Chưa thấy điều bạn cần</h3><ul>'+CAU('gop-y',GY)+'</ul></section></nav>'
      +'<div class="bv-cot m-hd-nd">'+M.map(m=>KHOI(NH.indexOf(m.nhom),m.ma,e(m.ten),m.html+(m.ma==='ten-chuan'?'<div class="bv-cot" id="hd-tc"></div>':''))).join('')
      +KHOI(3,'gop-y',GY,'<p>Hướng dẫn chưa có điều bạn cần, hay Bàn Việc chỗ nào chưa ổn: kể ở đây. Người điều hành đọc và trả lời.</p>'
        +'<form id="hd-f" class="bv-cot"><label class="bv-nhan"><span>Chuyện gì?</span><select class="bv-o" id="hd-loai"></select></label>'
        +'<label class="bv-nhan"><span>Kể ngắn gọn</span><textarea class="bv-o" id="hd-nd" placeholder="Ví dụ: phiếu cân hôm qua bị xếp nhầm chỗ."></textarea></label>'
        +'<div class="bv-hang"><button type="submit" class="dna-nut hm-nut-chinh">Gửi góp ý</button></div></form><ul class="bv-ds" id="hd-ds"></ul>')+'</div></div>';
    /* mục cần mở theo địa chỉ: mã cũ (xoa: câu Lỡ xoá file; ten-file: cách đặt tên) vẫn tới đúng chỗ; mục đang ẩn thì về mục gần nhất còn hiện */
    const mo=()=>{let m=/^[a-z-]+$/.test(tham||'')?tham:'';m={xoa:'hoi-dap','ten-file':'ten-chuan'}[m]||m;
      if(tat[m])m={'gui-duyet':'duyet','ten-chuan':'bo-file'}[m]||'';return m&&!tat[m]&&$('hd-'+m)?m:''};
    /* không gõ gì: danh sách việc, hay đúng một mục đang chọn. Có gõ: mọi từ (đã bỏ dấu) phải là đầu một từ trong mục; mục có mục con khớp thì chỉ bày các mục con đó */
    const loc=go=>{const q=B.kd($('hd-o').value).split(' ').filter(Boolean),hop=x=>{const c=' '+B.kd(x.innerHTML.replace(/<[^>]*>/g,' '));      /* thẻ thành dấu cách: chữ đầu một đoạn không dính vào tiêu đề đứng trước */return q.every(w=>c.indexOf(' '+w)>=0)};let n=0;
      goc.querySelectorAll('.m-hd-muc').forEach(s=>{const ma=s.dataset.ma,ds=[...s.querySelectorAll('.m-hd-doan')],con=q.length?ds.filter(hop):[],hien=!tat[ma]&&(q.length?hop(s):ma===chon);
        ds.forEach(d=>{d.hidden=con.length>0&&con.indexOf(d)<0});s.hidden=!hien;$('hd-ml').querySelector('[data-ma="'+ma+'"]').hidden=!!tat[ma];n+=hien;
        if(go)s.querySelectorAll('.m-hd-kt').forEach(d=>{d.open=q.length>0&&hop(d)})});      /* chỉ khi vừa gõ: trạng thái về không đóng lớp người dùng tự mở */
      goc.querySelectorAll('.m-hd-nhom').forEach(g=>{g.hidden=!g.querySelector('li:not([hidden])')});
      $('hd-ml').hidden=q.length>0||!!chon;$('hd-ve').hidden=!q.length&&!chon;$('hd-rong').hidden=!q.length||n>0};
    $('hd-o').addEventListener('input',()=>{loc(1);HM.$('hm-man').scrollTop=0});
    HM.bam(goc,{ve:()=>{$('hd-o').value='';if(chon)location.hash='#/man/huong-dan';else loc(1)},'thung-rac':b=>HM.lam(b,'mo-thung-rac',{},'Đã mở Thùng rác của Drive trong trình duyệt.'),
      chep:b=>(navigator.clipboard?navigator.clipboard.writeText(b.dataset.chu):Promise.reject()).then(()=>HM.bao('Đã chép mẫu '+b.dataset.chu+'. Dán vào tên file rồi sửa tên khách và ngày.'),()=>HM.bao('Chưa chép được. Bôi đen tên mẫu rồi bấm chuột phải, chọn Sao chép.',true))});
    $('hd-f').addEventListener('submit',async ev=>{ev.preventDefault();const nd=$('hd-nd'),chu=nd.value.trim();if(chu.length<3)return nd.focus();
      if(await HM.lam($('hd-f').querySelector('[type=submit]'),'gop-y',{loai:$('hd-loai').value,noi_dung:chu},'Đã gửi góp ý. Người điều hành trả lời thì hiện ở ngay đây.'))nd.value=''});
    const ve=s=>{const t=(s&&s.tram)||{},G=t.gop_y||{},now=t.now||Date.now()/1000,dm=B.tc(t);
      M.forEach(m=>{tat[m.ma]=!!m.vai&&(m.vai==='quan-ly'?!((HM.gv&&HM.gv.ds(t))||{}).cao_nhat:(m.vai==='sep')!==!!t.duyet)});tat['ten-chuan']=!dm;chon=mo();
      if(dm&&$('hd-tc'))HM.dat($('hd-tc'),BANG(dm));
      HM.dat($('hd-loai'),(G.loai||[]).filter(x=>typeof x==='string').map(x=>'<option>'+e(x)+'</option>').join(''));
      if(G.dai>0)$('hd-nd').maxLength=G.dai;
      HM.dat($('hd-ds'),(G.ds||[]).filter(x=>x&&x.nd).map(x=>'<li><span>'+e(x.nd)+'<small>'+e([x.loai,x.luc?'gửi '+HM.truoc(x.luc,now):'',x.tra?'':x.xem?'người điều hành đã xem':'chưa ai xem'].filter(Boolean).join(' · '))+'</small>'
        +(x.tra?'<small class="bv-tot">Trả lời: '+e(HM.loiDoc(x.tra))+'</small>':'')+'</span></li>').join(''));
      loc()};
    ve(api.trang());this.bo=api.nghe(ve);
  },
  unmount(){this.bo&&this.bo()}
});
