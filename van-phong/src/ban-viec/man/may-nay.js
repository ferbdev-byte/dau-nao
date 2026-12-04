/* ================= man/may-nay.js: màn "Máy này" trong nút Thêm (B45) =================
   Trả lời một câu hỏi: máy này có đang nối với công ty không, có chuyện gì cần xem không. Kèm hai khối Drive và trợ lý của màn Chuẩn bị máy
   (HM.bv.cai), để xem lại hay làm lại một bước mà không bị chặn. */
HM.dangKy({ten:'may-nay',nhan:'Máy này',them:true,thu:10,
  mount(goc,api){
    goc.innerHTML='<div class="bv-cot"><div id="mn-noi"></div><div id="mn-vd"></div><div class="bv-cot" id="mn-cai"></div><div class="bv-hang"><button type="button" class="dna-nut" data-lam="kiem-lai">Kiểm tra lại</button></div></div>';
    const $=id=>goc.querySelector('#'+id),e=HM.esc;
    HM.bam(goc,HM.bv.cai.lam);
    this.bo=api.nghe(s=>{const t=(s&&s.tram)||{},noi=HM.daNoi(s),vd=(t.van_de||[]).filter(x=>x&&x.text);
      HM.dat($('mn-noi'),'<section class="dna-the bd-pb" style="--mau:var(--dna-'+(noi?'ok':'tat')+')"><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">Kết nối</h2><em>'+(noi?'Đã kết nối':HM.chuaNoi(s)?'Chưa kết nối được máy chủ':'Đang kết nối lại…')+'</em></span>'
        +'<p>'+(noi?'Máy này đang nối với công ty. Mọi thứ chạy bình thường.':HM.chuaNoi(s)?'Máy này chưa tìm thấy máy chủ trong mạng nội bộ. Kiểm tra máy đang nối mạng của công ty; vẫn vậy thì báo người điều hành.'
          :'Máy này đang kết nối lại với công ty. Bạn cứ làm việc; em tự nối lại, bạn không cần làm gì.')+'</p>'
        +'<p class="bv-phu">'+e([t.nguoi_dung||t.ten?'Tên của bạn: '+(t.nguoi_dung||t.ten):'',t.may?'Máy tính: '+t.may:'',t.phien_ban?'Bàn Việc '+HM.banHien(t.phien_ban):''].filter(Boolean).join(' · '))+'</p></section>');
      HM.dat($('mn-vd'),vd.length?'<section class="dna-the bd-pb" style="--mau:var(--dna-cho)"><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">Chuyện cần xem</h2><em>'+vd.length+'</em></span><ul class="bv-ds">'
        +vd.map(x=>'<li><span>'+e(HM.loiDoc(x.text))+(x.lam?'<small>'+e(HM.loiDoc(x.lam))+'</small>':'')+'</span></li>').join('')+'</ul></section>':'');
      HM.dat($('mn-cai'),HM.bv.cai.ve(t))});
  },
  unmount(){this.bo&&this.bo()}
});
