/* ================= man/viec.js: màn "Việc của tôi" (B45) =================
   Ba khối theo đúng ba trạng thái Bàn Việc trên máy kể: trợ lý đang làm, chờ tới lượt, đã xong. Mỗi việc một câu; việc đã xong có kết quả thì
   bấm "Xem kết quả" để mở ngay tại dòng; mỗi việc đã xong có nút "Chưa đúng" để báo công ty khi trợ lý làm sai (B53). /api/state chỉ gửi đoạn đầu mỗi danh sách: còn bao nhiêu việc chưa kể thì ghi rõ. */
const KHOI=(mau,ten,so,dong,rong)=>'<section class="dna-the bd-pb" style="--mau:var(--dna-'+mau+')"><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">'+ten+'</h2><em>'+so+' việc</em></span>'
  +(dong.length?'<ul class="bv-ds">'+dong.join('')+'</ul>':'<p class="bv-phu">'+rong+'</p>')+(dong.length&&so>dong.length?'<p class="bv-phu">Còn '+(so-dong.length)+' việc nữa chưa kể ở đây.</p>':'')+'</section>';
HM.dangKy({ten:'viec',nhan:'Việc của tôi',
  mount(goc,api){goc.innerHTML='<div class="bv-cot m-viec"></div>';HM.bam(goc,{'chua-dung':b=>HM.chuaDung('Việc được giao: '+b.dataset.viec)});      /* B53: trợ lý làm chưa đúng thì báo công ty (vòng học) */
    this.bo=api.nghe(s=>{const t=(s&&s.tram)||{},B=HM.bv,v=B.viec(t),now=t.now||Date.now()/1000,e=HM.esc,luc=(chu,x)=>x.luc?'<small>'+chu+' '+e(HM.truoc(x.luc,now))+'</small>':'';
      HM.dat(goc.firstElementChild,
        KHOI('p8','Trợ lý đang làm',v.lam,v.dsLam.map(x=>'<li><i class="dna-cham ok chay" aria-hidden="true"></i><span>'+e(B.tenViec(x))+luc('Bắt đầu',x)+'</span></li>'),'Trợ lý chưa làm việc nào.')
        +KHOI('p5','Chờ tới lượt',v.cho,v.dsCho.map(x=>'<li><i class="dna-cham cho" aria-hidden="true"></i><span>'+e(B.tenViec(x))+luc('Giao',x)+'</span></li>'),'Không có việc nào đang chờ.')
        +KHOI('p6','Đã xong',v.xong,v.dsXong.map(x=>'<li><span>'+e(B.tenViec(x))+luc('Xong',x)+(x.ket_qua?'<details><summary>Xem kết quả</summary><p>'+e(HM.loiDoc(x.ket_qua))+'</p></details>':'')+'</span>'
          +'<button type="button" class="dna-nut bv-sai" data-lam="chua-dung" data-viec="'+e(B.tenViec(x))+'">Chưa đúng</button></li>'),'Chưa có việc nào xong.'))});
  },
  unmount(){this.bo&&this.bo()}
});
