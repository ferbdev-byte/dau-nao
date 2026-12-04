/* ================= man/phien-ban.js: màn "Phiên bản" trong nút Thêm (B45) =================
   Bàn Việc đang chạy phiên bản nào (số hiển thị, B58: HM.banHien) và mỗi bản gần đây đổi gì (tram.thay_doi, do Bàn Việc trên máy soạn bằng lời thường). Có bản mới thì màn Cập nhật
   tự hiện, ở đây không có nút cập nhật. */
HM.dangKy({ten:'phien-ban',nhan:'Phiên bản',them:true,thu:40,
  mount(goc,api){goc.innerHTML='<div class="bv-cot"></div>';
    this.bo=api.nghe(s=>{const t=(s&&s.tram)||{},td=t.thay_doi||{},e=HM.esc,ds=Object.keys(td).map(Number).filter(n=>n>HM.GOC_HIEN_THI&&Array.isArray(td[n])).sort((a,b)=>b-a);
      HM.dat(goc.firstElementChild,'<section class="dna-the bd-pb" style="--mau:var(--dna-p3)"><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">Bản đang chạy</h2><em>'+(t.phien_ban?e(HM.banHien(t.phien_ban)):'chưa có')+'</em></span>'
        +'<p class="bv-phu">Bàn Việc tự báo khi có bản mới; lúc đó bạn chỉ cần bấm Cập nhật.</p></section>'
        +(ds.length?'<section class="dna-the bd-pb" style="--mau:var(--dna-p6)"><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">Mỗi bản đổi gì</h2></span><ul class="bv-ds">'
          +ds.map(n=>'<li><span><b>'+e(HM.banHien(n))+'</b>'+td[n].filter(x=>typeof x==='string'&&x).map(x=>'<small>'+e(x)+'</small>').join('')+'</span></li>').join('')+'</ul></section>':''))});
  },
  unmount(){this.bo&&this.bo()}
});
