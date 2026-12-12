/* ================= man/phien-ban.js: màn "Phiên bản" trong nút Thêm (B45) =================
   Bàn Việc đang chạy phiên bản nào (số hiển thị, B58: HM.banHien) và mỗi bản gần đây đổi gì (tram.thay_doi, do Bàn Việc trên máy soạn bằng lời thường). Có bản mới thì màn Cập nhật
   tự hiện, ở đây không có nút cập nhật. */
HM.dangKy({ten:'phien-ban',nhan:'Phiên bản',them:true,thu:40,
  mount(goc,api){goc.innerHTML='<div class="bv-cot"></div>';
    this.bo=api.nghe(s=>{const t=(s&&s.tram)||{},td=t.thay_doi||{},e=HM.esc,ds=Object.keys(td).map(Number).filter(n=>n>HM.GOC_HIEN_THI&&Array.isArray(td[n])).sort((a,b)=>b-a);
      /* B88: dòng thời gian dọc: mỗi bản một nút trên trục, bản đang chạy sáng; mỗi thay đổi một dòng có biểu tượng mới / sửa / nhanh hơn
         (đoán theo chữ của dòng); ba bản gần nhất mở sẵn, bản cũ hơn gập lại */
      const LOAI=x=>/sửa|lỗi|hết |không còn|bỏ /i.test(x)?['sua','Sửa']:/nhanh hơn|nhanh gấp|giây/i.test(x)?['nhanh','Nhanh hơn']:['moi','Mới'],
        ban=n=>'<li class="m-pb-ban'+(n===t.phien_ban?' dang':'')+'"><p class="m-pb-ten"><b>'+e(HM.banHien(n))+'</b>'+(n===t.phien_ban?HM.tp.tt('ok','Đang chạy'):n>t.phien_ban?HM.tp.tt('moi','Bản mới'):'')+'</p>'
          +'<ul>'+td[n].filter(x=>typeof x==='string'&&x).map(x=>{const l=LOAI(x);return'<li class="'+l[0]+'">'+HM.icon(l[0],'m-pb-ic')+'<span><span class="vh bv-vh">'+l[1]+': </span>'+e(x)+'</span></li>'}).join('')+'</ul></li>',
        moi=ds.slice(0,3),cu=ds.slice(3);
      HM.dat(goc.firstElementChild,HM.tp.the('var(--dna-p3)','Bản đang chạy','<p class="bv-phu">Bàn Việc tự báo khi có bản mới; lúc đó bạn chỉ cần bấm Cập nhật.</p>',{song:true,phai:t.phien_ban?e(HM.banHien(t.phien_ban)):'chưa có'})
        +(ds.length?HM.tp.the('var(--dna-p6)','Mỗi bản đổi gì','<ol class="m-pb-truc">'+moi.map(ban).join('')+'</ol>'
          +(cu.length?'<details class="m-pb-cu"><summary>Xem '+cu.length+' bản cũ hơn</summary><ol class="m-pb-truc">'+cu.map(ban).join('')+'</ol></details>':'')):''))});
  },
  unmount(){this.bo&&this.bo()}
});
