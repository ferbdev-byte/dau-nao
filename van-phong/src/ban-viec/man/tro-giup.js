/* ================= man/tro-giup.js: màn "Trợ giúp" trong nút Thêm (B45) =================
   Năm khối (B53 thêm "Lỡ xoá file": mở Thùng rác Drive của chính người dùng, #/man/tro-giup/xoa cuộn tới đó): ba việc hay làm (xem lại hướng dẫn ba bước), cách đặt tên file (#/man/tro-giup/ten-file cuộn thẳng tới đây; B52: bảng hướng dẫn tên chuẩn), bỏ file ở thư mục
   nào, góp ý cho người điều hành (gửi qua /api/gop-y; câu trả lời của người điều hành hiện ngay dưới). Khung dựng một lần: chữ đang gõ không mất. */
const KHOI=(mau,ten,trong,id)=>'<section class="dna-the bd-pb" style="--mau:var(--dna-'+mau+')"'+(id?' id="'+id+'"':'')+'><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">'+ten+'</h2></span>'+trong+'</section>';
/* B52: bảng hướng dẫn tên chuẩn, vẽ từ bảng công ty phát (HM.bv.tc): mã loại | nghĩa | ví dụ tên đầy đủ | Chép mẫu; hai quy tắc khách và ngày;
   ba ví dụ sai kèm cách viết đúng, dựng từ dòng đầu của bảng. Bảng chưa về tới máy thì nói thật là chưa có. */
function BANG(dm){const B=HM.bv,e=HM.esc;
  if(!dm)return'<p class="bv-phu">Bảng mã loại của công ty chưa về tới máy này. Bàn Việc tự lấy lại; bạn mở lại mục này sau ít phút.</p>';
  const mau=x=>{const p=B.tach(x);return p?B.tenMau(p):e(x)},l=dm.loai[0],p=B.tach(l.vi_du),n=p&&p.ngay.split('-');
  const sai=p?[[B.kd(l.ten)+' '+B.kd(B.tachTu(p.doi)),'thiếu ngày, có dấu cách'],[l.ma+'_'+p.doi+'_'+n[2]+'-'+n[1]+'-'+n[0],'ngày viết ngược'],[l.ma+'_'+p.ngay,'thiếu tên khách']]:[];
  return'<table class="m-tg-bang"><thead><tr><th scope="col">Mã</th><th scope="col">Nghĩa</th><th scope="col">Ví dụ tên đầy đủ</th><th scope="col" aria-label="Chép mẫu"></th></tr></thead><tbody>'
    +dm.loai.map(x=>'<tr><td><span class="bv-tc"><b class="l">'+e(x.ma)+'</b></span></td><td>'+e(x.ten)+'</td><td>'+mau(x.vi_du)+'</td><td><button type="button" class="dna-nut" data-lam="chep" data-chu="'+e(x.vi_du)+'">Chép mẫu</button></td></tr>').join('')+'</tbody></table>'
    +'<ul class="m-tg-ds">'+[dm.doi_tac,dm.ngay].filter(Boolean).map(x=>'<li>'+e(x)+'</li>').join('')+'</ul>'
    +(sai.length?'<h3 class="dna-nhan">Ba ví dụ sai và cách viết đúng</h3><ul class="m-tg-ds">'+sai.map(x=>'<li><span class="bv-loi">Sai:</span> <span class="m-tg-sai">'+e(x[0])+'</span> ('+x[1]+'). <span class="bv-tot">Đúng:</span> '+mau(l.vi_du)+'</li>').join('')+'</ul>':'')}
HM.dangKy({ten:'tro-giup',nhan:'Trợ giúp',them:true,thu:45,
  mount(goc,api,dh,tham){
    goc.innerHTML='<div class="bv-cot m-tg">'
      +KHOI('p2','Ba việc hay làm','<ol class="m-tg-ds"><li><b>Bỏ file vào Drive.</b> Kéo file vào thư mục Drive của bạn. Hệ thống tự lấy về công ty, bạn không phải gửi đi đâu.</li>'
        +'<li><b>Tìm tài liệu.</b> Gõ tên khách hay tên giấy tờ vào ô Tìm tài liệu. Gõ không dấu cũng được.</li>'
        +'<li><b>Hỏi trợ lý.</b> Bấm ô Hỏi trợ lý ở trên cùng rồi chọn một câu gợi ý.</li></ol>'
        +'<div class="bv-hang"><button type="button" class="dna-nut" data-lam="huong-dan">Xem lại hướng dẫn ba bước</button></div>')
      +KHOI('p6','Cách đặt tên file','<p>Đặt tên theo mẫu: loại giấy tờ, tên khách, ngày. Đặt đúng tên thì ai tìm cũng ra và trợ lý xếp đúng chỗ.</p><div class="bv-cot" id="tg-tc"></div>','tg-ten-file')
      +KHOI('p8','Bỏ file ở thư mục nào','<ul class="m-tg-ds"><li><b>Đang làm:</b> file bạn còn đang soạn.</li><li><b>Chờ duyệt:</b> soạn xong, cần người xem thì kéo sang đây.</li>'
        +'<li><b>Đã duyệt:</b> người duyệt xem xong sẽ chuyển sang đây.</li></ul>')
      +KHOI('p5','Lỡ xoá file','<p>File bạn xoá trên Drive nằm trong Thùng rác của Google Drive 30 ngày rồi mới mất hẳn. Lấy lại như sau:</p>'
        +'<ol class="m-tg-ds"><li>Bấm nút dưới đây để mở Thùng rác.</li><li>Bấm chuột phải vào file, chọn Khôi phục.</li><li>File trở về đúng thư mục cũ.</li></ol>'
        +'<div class="bv-hang"><button type="button" class="dna-nut" data-lam="thung-rac">Mở Thùng rác của Drive</button></div>'
        +'<p class="bv-phu">Không thấy file trong Thùng rác thì kể cho người điều hành ở phần Góp ý ngay dưới.</p>','tg-xoa')
      +KHOI('p3','Góp ý cho người điều hành','<form id="tg-f"><label class="bv-nhan"><span>Chuyện gì?</span><select class="bv-o" id="tg-loai"></select></label>'
        +'<label class="bv-nhan"><span>Kể ngắn gọn</span><textarea class="bv-o" id="tg-nd" placeholder="Ví dụ: phiếu cân hôm qua bị xếp nhầm chỗ."></textarea></label>'
        +'<div class="bv-hang"><button type="submit" class="dna-nut hm-nut-chinh">Gửi góp ý</button></div></form><ul class="bv-ds" id="tg-ds"></ul>')+'</div>';
    const $=id=>goc.querySelector('#'+id),e=HM.esc;
    HM.bam(goc,{'huong-dan':()=>HM.huongDan(),'thung-rac':b=>HM.lam(b,'mo-thung-rac',{},'Đã mở Thùng rác của Drive trong trình duyệt.'),
      chep:b=>(navigator.clipboard?navigator.clipboard.writeText(b.dataset.chu):Promise.reject()).then(()=>HM.bao('Đã chép mẫu '+b.dataset.chu+'. Dán vào tên file rồi sửa tên khách và ngày.'),()=>HM.bao('Chưa chép được. Bôi đen tên mẫu rồi bấm chuột phải, chọn Sao chép.',true))});
    $('tg-f').addEventListener('submit',async ev=>{ev.preventDefault();const nd=$('tg-nd'),chu=nd.value.trim();if(chu.length<3)return nd.focus();
      if(await HM.lam($('tg-f').querySelector('[type=submit]'),'gop-y',{loai:$('tg-loai').value,noi_dung:chu},'Đã gửi góp ý. Người điều hành trả lời thì hiện ở ngay đây.'))nd.value=''});
    this.bo=api.nghe(s=>{const t=(s&&s.tram)||{},G=t.gop_y||{},now=t.now||Date.now()/1000;
      HM.dat($('tg-tc'),BANG(HM.bv.tc(t)));
      HM.dat($('tg-loai'),(G.loai||[]).filter(x=>typeof x==='string').map(x=>'<option>'+e(x)+'</option>').join(''));
      if(G.dai>0)$('tg-nd').maxLength=G.dai;
      HM.dat($('tg-ds'),(G.ds||[]).filter(x=>x&&x.nd).map(x=>'<li><span>'+e(x.nd)+'<small>'+e([x.loai,x.luc?'gửi '+HM.truoc(x.luc,now):'',x.tra?'':x.xem?'người điều hành đã xem':'chưa ai xem'].filter(Boolean).join(' · '))+'</small>'
        +(x.tra?'<small class="bv-tot">Trả lời: '+e(HM.loiDoc(x.tra))+'</small>':'')+'</span></li>').join(''))});
    const den=tham==='ten-file'?'tg-ten-file':tham==='xoa'?'tg-xoa':'';if(den)$(den).scrollIntoView({block:'start'});
  },
  unmount(){this.bo&&this.bo()}
});
