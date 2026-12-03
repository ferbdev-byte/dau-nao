/* ================= man/tro-giup.js: màn "Trợ giúp" trong nút Thêm (B45) =================
   Bốn khối: ba việc hay làm (xem lại hướng dẫn ba bước), cách đặt tên file (#/man/tro-giup/ten-file cuộn thẳng tới đây), bỏ file ở thư mục
   nào, góp ý cho người điều hành (gửi qua /api/gop-y; câu trả lời của người điều hành hiện ngay dưới). Khung dựng một lần: chữ đang gõ không mất. */
const KHOI=(mau,ten,trong,id)=>'<section class="dna-the bd-pb" style="--mau:var(--dna-'+mau+')"'+(id?' id="'+id+'"':'')+'><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">'+ten+'</h2></span>'+trong+'</section>';
HM.dangKy({ten:'tro-giup',nhan:'Trợ giúp',them:true,thu:45,
  mount(goc,api,dh,tham){
    goc.innerHTML='<div class="bv-cot m-tg">'
      +KHOI('p2','Ba việc hay làm','<ol class="m-tg-ds"><li><b>Bỏ file vào Drive.</b> Kéo file vào thư mục Drive của bạn. Hệ thống tự lấy về công ty, bạn không phải gửi đi đâu.</li>'
        +'<li><b>Tìm tài liệu.</b> Gõ tên khách hay tên giấy tờ vào ô Tìm tài liệu. Gõ không dấu cũng được.</li>'
        +'<li><b>Hỏi trợ lý.</b> Gõ câu hỏi vào ô Hỏi trợ lý ở trên cùng, như đang nhắn tin.</li></ol>'
        +'<div class="bv-hang"><button type="button" class="dna-nut" data-lam="huong-dan">Xem lại hướng dẫn ba bước</button></div>')
      +KHOI('p6','Cách đặt tên file','<p>Đặt tên theo mẫu: loại giấy tờ, tên khách, ngày. Đặt đúng tên thì ai tìm cũng ra và trợ lý xếp đúng chỗ.</p>'
        +'<ul class="m-tg-ds"><li><b>HD_KhachA_2026-11-20</b> là hợp đồng với khách A, ngày 20/11/2026.</li><li><b>BG_KhachB_2026-12-01</b> là báo giá cho khách B, ngày 01/12/2026.</li>'
        +'<li><b>PC_0457_2026-12-03</b> là phiếu cân số 0457, ngày 03/12/2026.</li></ul><p class="bv-phu">HD là hợp đồng, BG là báo giá, PC là phiếu cân. Ngày viết năm trước, rồi tháng, rồi ngày.</p>','tg-ten-file')
      +KHOI('p8','Bỏ file ở thư mục nào','<ul class="m-tg-ds"><li><b>Đang làm:</b> file bạn còn đang soạn.</li><li><b>Chờ duyệt:</b> soạn xong, cần người xem thì kéo sang đây.</li>'
        +'<li><b>Đã duyệt:</b> người duyệt xem xong sẽ chuyển sang đây.</li></ul>')
      +KHOI('p3','Góp ý cho người điều hành','<form id="tg-f"><label class="bv-nhan"><span>Chuyện gì?</span><select class="bv-o" id="tg-loai"></select></label>'
        +'<label class="bv-nhan"><span>Kể ngắn gọn</span><textarea class="bv-o" id="tg-nd" placeholder="Ví dụ: phiếu cân hôm qua bị xếp nhầm chỗ."></textarea></label>'
        +'<div class="bv-hang"><button type="submit" class="dna-nut hm-nut-chinh">Gửi góp ý</button></div></form><ul class="bv-ds" id="tg-ds"></ul>')+'</div>';
    const $=id=>goc.querySelector('#'+id),e=HM.esc;
    HM.bam(goc,{'huong-dan':()=>HM.huongDan()});
    $('tg-f').addEventListener('submit',async ev=>{ev.preventDefault();const nd=$('tg-nd'),chu=nd.value.trim();if(chu.length<3)return nd.focus();
      if(await HM.lam($('tg-f').querySelector('[type=submit]'),'gop-y',{loai:$('tg-loai').value,noi_dung:chu},'Đã gửi góp ý. Người điều hành trả lời thì hiện ở ngay đây.'))nd.value=''});
    this.bo=api.nghe(s=>{const t=(s&&s.tram)||{},G=t.gop_y||{},now=t.now||Date.now()/1000;
      HM.dat($('tg-loai'),(G.loai||[]).filter(x=>typeof x==='string').map(x=>'<option>'+e(x)+'</option>').join(''));
      if(G.dai>0)$('tg-nd').maxLength=G.dai;
      HM.dat($('tg-ds'),(G.ds||[]).filter(x=>x&&x.nd).map(x=>'<li><span>'+e(x.nd)+'<small>'+e([x.loai,x.luc?'gửi '+HM.truoc(x.luc,now):'',x.tra?'':x.xem?'người điều hành đã xem':'chưa ai xem'].filter(Boolean).join(' · '))+'</small>'
        +(x.tra?'<small class="bv-tot">Trả lời: '+e(HM.loiDoc(x.tra))+'</small>':'')+'</span></li>').join(''))});
    if(tham==='ten-file')$('tg-ten-file').scrollIntoView({block:'start'});
  },
  unmount(){this.bo&&this.bo()}
});
