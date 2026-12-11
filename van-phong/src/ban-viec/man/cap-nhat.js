/* ================= man/cap-nhat.js: dải "Có phiên bản mới" (B60, thay màn chặn của B45) =================
   Có bản mới (tram.ban_moi) mà cửa sổ đang mở thì một dải nhẹ trên cùng: Cập nhật ngay, Để sau. Không che màn hình, không hộp thoại.
   Cập nhật ngay: Bàn Việc tự thay bản mới rồi chạy lại; api.js thấy phiên bản đổi thì tải lại cùng địa chỉ, nên mở lại đúng màn đang xem.
   Bàn Việc trên máy sắp tự cập nhật (tram.tu_sau giây, bạn rời máy 10 phút, Để sau quá 24 giờ hay ngoài giờ làm) thì dải đếm ngược, có nút Huỷ.
   Không phải màn đăng ký (HM.dangKy): chỉ nghe trạng thái và vẽ vào #bv-moi. */
{
  const C={dang:false,het:0,hen:0};
  const dai=()=>HM.$('bv-moi');
  /* B83: màn Đang cập nhật che hết trang, không bấm được gì tới khi xong (bản mới lên thì api.js tự tải lại trang).
     tram.cap: khoa, so (bản mới), buoc (tai: bản mới đang tải về; cho: chờ việc đang chạy xong; thay: đang thay), cho (việc gì). */
  function khoa(t){const c=t.cap||{};let o=document.getElementById('bv-cap');
    if(!c.khoa){if(o){o.remove();[...document.body.children].forEach(x=>x.inert=false)}return}
    if(!o){o=document.createElement('div');o.id='bv-cap';o.className='bv-cap';o.setAttribute('role','alertdialog');o.setAttribute('aria-modal','true');
      o.setAttribute('aria-labelledby','bv-cap-t');o.tabIndex=-1;document.body.appendChild(o);[...document.body.children].forEach(x=>{if(x!==o)x.inert=true});o.focus()}
    const so=c.so?' '+HM.banHien(c.so):'';
    HM.dat(o,'<div class="bv-cap-hop"><h2 id="bv-cap-t">'+(c.buoc==='tai'?'Đang tải bản mới'+so+'…':'Đang cập nhật lên bản'+so)+'</h2>'
      +'<div class="bv-cap-thanh" role="progressbar" aria-label="Đang cập nhật"><i></i></div>'
      +'<p role="status">'+(c.buoc==='tai'?'Tải xong thì Bàn Việc tự cập nhật.':c.buoc==='thay'?'Đang thay bản mới. Xong thì trang tự mở lại.'
        :c.cho?'Chờ '+HM.esc(c.cho)+' xong rồi mới cập nhật.':'Đang chuẩn bị cập nhật.')+'</p>'
      +'<p class="bv-phu">Bạn chờ một chút, không cần bấm gì.</p></div>')}
  function ve(s){khoa((s&&s.tram)||{});ve1(s);HM.co()}      /* B62: dải hiện, ẩn hay đổi số dòng thì màn phủ dời theo */
  function ve1(s){
    const t=(s&&s.tram)||{},d=dai();if(!d||C.dang)return;
    const so=t.ban_moi_so?' ('+HM.banHien(t.ban_moi_so)+')':'';
    if(t.ban_moi&&t.tu_sau>0){C.het=Date.now()+t.tu_sau*1000;
      HM.dat(d,'<span id="bv-moi-chu">Bàn Việc tự cập nhật lên phiên bản mới'+so+' sau <b id="bv-moi-so">'+t.tu_sau+'</b> giây.</span>'
        +(t.bat_buoc?'':'<button type="button" class="dna-nut" data-lam="de-sau">Huỷ</button>'));d.hidden=false;dem();return}     /* B83: bản bắt buộc không có Huỷ */
    clearTimeout(C.hen);
    if(t.bat_buoc){d.classList.add('bv-moi-chan');      /* B78: dưới bản tối thiểu mà chưa thay được: dải chặn to, không có Để sau; máy tự thử lại 5 phút một lần */
      HM.dat(d,'<span><b>Cần cập nhật Bàn Việc để dùng kỹ năng và làm việc ở mọi mạng.</b> '+((t.cap||{}).hong>=3?'Chưa cập nhật được. Bạn dùng tiếp bản này, công ty đã được báo.':'Bàn Việc tự thử lại sau một phút.')+'</span>'
      +'<button type="button" class="dna-nut hm-nut-chinh" data-lam="cap-nhat">Cập nhật ngay</button>');d.hidden=false;return}
    d.classList.remove('bv-moi-chan');
    if(t.ban_moi&&!t.ban_de_sau){HM.dat(d,'<span>Có phiên bản mới'+so+'.</span>'
      +'<button type="button" class="dna-nut hm-nut-chinh" data-lam="cap-nhat">Cập nhật ngay</button><button type="button" class="dna-nut" data-lam="de-sau">Để sau</button>');d.hidden=false;return}
    if((t.noi||{}).tt==='mat'){HM.dat(d,'<span>Chưa nối được công ty để kiểm bản mới. Bạn dùng tiếp bản đang có.</span>');d.hidden=false;return}   /* B83: nối lại là kiểm ngay */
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
