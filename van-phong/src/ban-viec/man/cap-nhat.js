/* ================= man/cap-nhat.js: dải "Có phiên bản mới" (B60, thay màn chặn của B45) =================
   Có bản mới (tram.ban_moi) mà cửa sổ đang mở thì một dải nhẹ trên cùng: Cập nhật ngay, Để sau. Không che màn hình, không hộp thoại.
   Cập nhật ngay: Bàn Việc tự thay bản mới rồi chạy lại; api.js thấy phiên bản đổi thì tải lại cùng địa chỉ, nên mở lại đúng màn đang xem.
   Bàn Việc trên máy sắp tự cập nhật (tram.tu_sau giây, bạn rời máy 10 phút, Để sau quá 24 giờ hay ngoài giờ làm) thì dải đếm ngược, có nút Huỷ.
   Không phải màn đăng ký (HM.dangKy): chỉ nghe trạng thái và vẽ vào #bv-moi. */
{
  const C={dang:false,het:0,hen:0};
  const dai=()=>HM.$('bv-moi');
  function ve(s){ve1(s);HM.co()}      /* B62: dải hiện, ẩn hay đổi số dòng thì màn phủ dời theo */
  function ve1(s){
    const t=(s&&s.tram)||{},d=dai();if(!d||C.dang)return;
    const so=t.ban_moi_so?' ('+HM.banHien(t.ban_moi_so)+')':'';
    if(t.ban_moi&&t.tu_sau>0){C.het=Date.now()+t.tu_sau*1000;
      HM.dat(d,'<span id="bv-moi-chu">Bàn Việc tự cập nhật lên phiên bản mới'+so+' sau <b id="bv-moi-so">'+t.tu_sau+'</b> giây.</span>'
        +'<button type="button" class="dna-nut" data-lam="de-sau">Huỷ</button>');d.hidden=false;dem();return}
    clearTimeout(C.hen);
    if(t.bat_buoc){d.classList.add('bv-moi-chan');      /* B78: dưới bản tối thiểu mà chưa thay được: dải chặn to, không có Để sau; máy tự thử lại 5 phút một lần */
      HM.dat(d,'<span><b>Cần cập nhật Bàn Việc để dùng kỹ năng và làm việc ở mọi mạng.</b> Bàn Việc tự thử lại năm phút một lần.</span>'
      +'<button type="button" class="dna-nut hm-nut-chinh" data-lam="cap-nhat">Cập nhật ngay</button>');d.hidden=false;return}
    d.classList.remove('bv-moi-chan');
    if(t.ban_moi&&!t.ban_de_sau){HM.dat(d,'<span>Có phiên bản mới'+so+'.</span>'
      +'<button type="button" class="dna-nut hm-nut-chinh" data-lam="cap-nhat">Cập nhật ngay</button><button type="button" class="dna-nut" data-lam="de-sau">Để sau</button>');d.hidden=false;return}
    d.hidden=true;HM.dat(d,'');
  }
  /* đếm ngược giữa hai lần hỏi trạng thái (5 giây), theo số giây máy đã báo */
  function dem(){clearTimeout(C.hen);const o=document.getElementById('bv-moi-so');if(!o)return;
    o.textContent=Math.max(1,Math.ceil((C.het-Date.now())/1000));C.hen=setTimeout(dem,1000)}
  HM.moiGan=()=>{      /* vỏ gọi một lần trong HM.chay, khi đã có #bv-moi */const d=dai();
    HM.bam(d,{
      'cap-nhat':async b=>{b.disabled=true;const j=await HM.api.lam('cap-nhat');
        if(!j||j.loi){b.disabled=false;HM.bao(HM.loiDoc(j&&j.loi),true);return}
        C.dang=true;clearTimeout(C.hen);
        HM.dat(d,'<span role="status">Đang cập nhật Bàn Việc, chờ chừng 10 giây. Trang tự mở lại đúng chỗ bạn đang xem.</span>');HM.co();
        setTimeout(()=>{if(C.dang){HM.dat(d,'<span role="status">Chưa thấy Bàn Việc chạy lại. Bấm đúp biểu tượng Bàn Việc trên màn hình để mở lại; bản mới đã thay xong.</span>');HM.co()}},150000)},
      'de-sau':async b=>{b.disabled=true;const j=await HM.api.lam('cap-nhat',{lenh:'de-sau'});b.disabled=false;
        if(j&&j.ok)HM.bao(b.textContent==='Huỷ'?'Đã huỷ. Bàn Việc chưa cập nhật lúc này.':'Được, để sau. Bàn Việc tự cập nhật khi bạn rời máy hay hết giờ làm.');
        else HM.bao(HM.loiDoc(j&&j.loi),true)}});
    HM.api.nghe(ve)};
}
