/* ================= man/da-xoa.js: màn "File đã xoá" trong nút Thêm (B45) =================
   Lỡ tay xoá file thì lấy lại ở đây: mỗi file một câu, một nút Lấy lại. Chỉ gửi /api/lay-lai với mã Bàn Việc trên máy đã kể
   ({bao, duong, may?} hay {tat_ca}); lấy lại tất cả thì hỏi lại trước. */
HM.dangKy({ten:'da-xoa',nhan:'File đã xoá',them:true,thu:20,
  mount(goc,api){
    goc.innerHTML='<div class="bv-cot"><section class="dna-the bd-pb" style="--mau:var(--dna-p1)"><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">Còn lấy lại được</h2><em id="dx-so"></em></span>'
      +'<p class="bv-phu">Lỡ tay xoá file thì lấy lại ở đây. File về đúng chỗ cũ sau ít giây.</p><ul class="bv-ds" id="dx-ds"></ul>'
      +'<div class="bv-hang"><button type="button" class="dna-nut" data-lam="tat" id="dx-tat" hidden>Lấy lại tất cả</button></div></section></div>';
    const $=id=>goc.querySelector('#'+id),e=HM.esc,tim=b=>(((api.ban().lay_lai||{}).ds)||[]).find(v=>v&&v.bao===b.dataset.bao&&v.duong===b.dataset.duong);
    HM.bam(goc,{
      lay:b=>{const v=tim(b);if(v)HM.lam(b,'lay-lai',Object.assign({bao:v.bao,duong:v.duong},v.nguon==='may'?{may:true}:{}),'Đã xin lấy lại. File về đúng chỗ cũ sau ít giây.')},
      tat:async b=>{if(await HM.hoi('Lấy lại tất cả file đã xoá?','Lấy lại tất cả'))HM.lam(b,'lay-lai',{tat_ca:true},'Đã xin lấy lại tất cả.')}
    });
    this.bo=api.nghe(s=>{const t=(s&&s.tram)||{},L=t.lay_lai||{},ds=(L.ds||[]).filter(v=>v&&v.ten&&v.bao),now=t.now||Date.now()/1000;
      $('dx-so').textContent=(L.so>ds.length?L.so:ds.length)+' file';$('dx-tat').hidden=ds.length<2;
      HM.dat($('dx-ds'),ds.length?ds.map(v=>'<li><span>'+e(v.ten)+'<small>Xoá '+e(HM.truoc(v.luc,now))+(v.cho?', trong mục '+e(v.cho):'')+(v.kb?', '+Number(v.kb)+' KB':'')+'</small>'
        +(v.tt==='loi'&&v.loi?'<small class="bv-loi">'+e(HM.loiDoc(v.loi))+'</small>':'')+'</span>'
        +(v.tt==='dang'?'<em class="bv-phu">Đang lấy lại…</em>':'<button type="button" class="dna-nut" data-lam="lay" data-bao="'+e(v.bao)+'" data-duong="'+e(v.duong)+'">'+(v.tt==='loi'?'Thử lại':'Lấy lại')+'</button>')+'</li>').join('')
        :'<li><span class="bv-phu">Không có file nào đã xoá còn lấy lại được.</span></li>')});
  },
  unmount(){this.bo&&this.bo()}
});
