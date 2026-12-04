/* ================= man/cap-nhat.js: màn "Có bản Bàn Việc mới" (B45) =================
   Có bản mới (tram.ban_moi) thì màn này thay trang chính, kể cả lúc chưa đăng nhập: một câu, một nút Cập nhật. Bấm một lần, Bàn Việc tự thay
   bản mới rồi chạy lại; trang hỏi /api/ping tới khi bản mới lên thì mở lại. Không phải tải hay cài gì. */
HM.dangKy({ten:'cap-nhat',nhan:'Cập nhật',uu:1,
  chan(t){return this.dang||!!t.ban_moi},
  mount(goc,api){
    const ds=(api.ban().ban_moi_gi||[]).filter(x=>typeof x==='string'&&x),cu=api.ban().phien_ban,man=this;
    goc.innerHTML='<div class="m-khoa"><section class="dna-the"><h1 id="cn-ten" tabindex="-1">Có bản Bàn Việc mới</h1>'
      +(api.ban().ban_moi_so?'<p class="bv-phu">Phiên bản mới: '+(api.ban().ban_moi_so-HM.GOC_HIEN_THI)+'</p>':'')
      +'<p id="cn-dan">Bấm Cập nhật để dùng tiếp. Mất chừng nửa phút; không phải tải hay cài gì, và việc đang làm không mất.</p>'
      +(ds.length?'<ul class="m-khoa-gi" id="cn-gi">'+ds.map(x=>'<li>'+HM.esc(x)+'</li>').join('')+'</ul>':'')
      +'<button type="button" class="dna-nut hm-nut-chinh" data-lam="cap-nhat">Cập nhật</button><p class="bv-loi" id="cn-loi" role="alert" hidden></p></section></div>';
    const $=id=>goc.querySelector('#'+id);
    HM.bam(goc,{'cap-nhat':async b=>{
      b.disabled=true;$('cn-loi').hidden=true;const j=await api.lam('cap-nhat');
      if(!j||j.loi){b.disabled=false;$('cn-loi').textContent=HM.loiDoc(j&&j.loi);$('cn-loi').hidden=false;return}
      man.dang=true;b.hidden=true;if($('cn-gi'))$('cn-gi').hidden=true;
      $('cn-ten').textContent='Đang cập nhật Bàn Việc';$('cn-dan').textContent='Chờ chừng nửa phút. Trang này tự mở lại khi bản mới chạy lên.';$('cn-ten').focus();
      let tat=false;const t0=Date.now();
      const hoi=async()=>{const p=await api.song();
        if(!p)tat=true;                                         /* bản cũ đã thoát */
        if(p&&(tat||p.phien_ban!==cu)&&Date.now()-t0>3000){location.replace('/');return}
        if(Date.now()-t0>150000){$('cn-ten').textContent='Chưa thấy Bàn Việc chạy lại';$('cn-dan').textContent='Bấm đúp biểu tượng Bàn Việc trên màn hình để mở lại. Bản mới đã được thay xong.';return}
        setTimeout(hoi,1500)};
      setTimeout(hoi,2000)}});
    goc.querySelector('[data-lam]').focus();
  }
});
