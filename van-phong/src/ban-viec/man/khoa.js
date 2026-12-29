/* ================= man/khoa.js: màn khoá của Bàn Việc (B45) =================
   Chưa đăng nhập (tram.khoa.can) thì chỉ có màn này. Bốn kiểu: gõ mật khẩu để vào; lần đầu đặt tên và mật khẩu mới (khoa.doi); bàn tự đăng ký
   chưa có mật khẩu thì chỉ bấm Vào (khoa.tu_dat); bàn chưa có tài khoản hay đang bị khoá thì chỉ có lời dặn. Bàn Việc trên máy đếm lần sai và
   bắt chờ, trang không đếm gì. Vào được thì tải lại cùng trang. Biểu mẫu chỉ dựng lại khi đổi kiểu, nên chữ đang gõ không mất. */
const MAT=id=>'<button type="button" class="dna-nut m-khoa-mat" data-lam="mat" data-o="'+id+'" aria-pressed="false">Hiện</button>';
const O_MK=(id,nhan,goiY,moi)=>'<label class="bv-nhan" for="'+id+'">'+nhan+'</label><span class="m-khoa-mk"><input class="bv-o" id="'+id+'" type="password" maxlength="200" autocomplete="'+(moi?'new-password':'current-password')+'" placeholder="'+goiY+'">'+MAT(id)+'</span>';
HM.dangKy({ten:'khoa',nhan:'Đăng nhập',uu:2,
  chan:t=>!!(t.khoa&&t.khoa.can),
  mount(goc,api){
    goc.innerHTML='<div class="m-khoa"><section class="dna-the"><h1 id="k-ten" tabindex="-1">Bàn Việc</h1><p class="bv-phu" id="k-ban"></p><p id="k-dan"></p>'
      +'<div class="m-khoa-ma" id="k-ma" hidden><span class="bv-phu">Mã máy</span><b id="k-ma-chu" aria-live="polite"></b><button type="button" class="dna-nut" data-lam="chep-ma">Chép mã</button></div>'
      +'<form id="k-f" novalidate></form><p class="bv-loi" id="k-loi" role="alert" hidden></p></section></div>';
    const $=id=>goc.querySelector('#'+id);let kieu='';
    const loi=(chu,o)=>{$('k-loi').textContent=chu;$('k-loi').hidden=!chu;if(o)o.focus()};
    /* B264: bàn chưa có tài khoản trên máy cài bằng tệp cài: mã máy (7 ký tự đầu mã đồng bộ của máy) để gửi người điều hành duyệt, máy ở đâu cũng được */
    const xinDuyet=nx=>nx.tt==='da_duyet'?'Người điều hành đã duyệt máy này. Bàn Việc đang nhận tài khoản từ máy chủ, thường trong vài phút. Cứ để cửa sổ này mở.'
      :nx.ma?'Máy này chưa nối với công ty. Gửi mã máy dưới đây cho người điều hành (nhắn Zalo cũng được) để được duyệt. Máy ở đâu cũng được, không cần cùng Wi-Fi với công ty. Được duyệt là màn này tự đổi.'
      :nx.tt==='cho_st'?'Bàn Việc đang chuẩn bị mã máy để xin nối với công ty, chờ một chút.'
      :'Bàn này chưa có tài khoản. Báo người điều hành tên bàn và tên máy ở trên để được cấp mật khẩu.';
    const ve=s=>{const t=(s&&s.tram)||{},k=t.khoa||{},nx=t.noi_xa||{},doi=!!k.doi,an=!doi&&(!k.co_tk||!!k.bi_khoa),tu=!doi&&!an&&!!k.tu_dat;
      $('k-ten').textContent=doi?'Đặt tên và mật khẩu của bạn':'Bàn Việc'+(k.ten?' của '+k.ten:'');
      $('k-ban').textContent='Bàn: '+(t.ten||'chưa rõ tên')+(t.may?' · Máy tính: '+t.may:'');
      const ma=!k.co_tk&&nx.ma&&nx.tt!=='da_duyet'?String(nx.ma):'';$('k-ma').hidden=!ma;if($('k-ma-chu').textContent!==ma)$('k-ma-chu').textContent=ma;
      $('k-dan').textContent=doi?'Mật khẩu được cấp chỉ dùng để vào lần đầu. Viết tên của bạn và đặt một mật khẩu mới, ít nhất 8 ký tự.'
        :!k.co_tk?xinDuyet(nx)
        :k.bi_khoa?'Tài khoản của bàn này đang bị khoá. Hỏi người điều hành.'
        :tu?'Bàn này chưa có mật khẩu. Bấm Vào, rồi viết tên của bạn và đặt mật khẩu.'
        :'Gõ mật khẩu của bạn để vào. Máy này nhớ đăng nhập 30 ngày.';
      const moi=an?'an':doi?'doi':tu?'tu':'vao';if(moi===kieu)return;kieu=moi;loi('');
      $('k-f').hidden=an;
      $('k-f').innerHTML=an?'':(doi?'<label class="bv-nhan" for="k-ho-ten">Tên của bạn</label><input class="bv-o" id="k-ho-ten" maxlength="40" autocomplete="name" placeholder="Ví dụ: Nguyễn Văn An">':'')
        +(tu?'':O_MK('k-mk',doi?'Mật khẩu mới':'Mật khẩu',doi?'Ít nhất 8 ký tự':'Mật khẩu',doi))
        +(doi?O_MK('k-mk2','Gõ lại mật khẩu mới','Gõ lại mật khẩu mới',true):'')
        +'<button type="submit" class="dna-nut hm-nut-chinh">'+(doi?'Lưu và vào':tu?'Vào':'Đăng nhập')+'</button>'
        +(doi||tu?'':'<p class="bv-phu">Quên mật khẩu? Nhắn người điều hành cấp mật khẩu tạm.</p>');
      const dau=$('k-f').querySelector('input,button');if(dau)dau.focus()};
    HM.bam(goc,{'chep-ma':()=>{const m=$('k-ma-chu').textContent;(navigator.clipboard&&m?navigator.clipboard.writeText(m):Promise.reject())
        .then(()=>HM.bao('Đã chép mã máy '+m+'. Dán vào tin nhắn gửi người điều hành.'),()=>HM.bao('Chưa chép được. Đọc mã '+m+' cho người điều hành.',true))},
      mat:b=>{const o=$(b.dataset.o),hien=o.type==='password';o.type=hien?'text':'password';b.setAttribute('aria-pressed',String(hien));b.textContent=hien?'Ẩn':'Hiện'}});
    $('k-f').addEventListener('input',()=>loi(''));
    $('k-f').addEventListener('submit',async e=>{e.preventDefault();
      const doi=kieu==='doi',mk=$('k-mk'),nut=$('k-f').querySelector('[type=submit]');let than={mat_khau:mk?mk.value:''};
      if(doi){const ten=$('k-ho-ten'),mk2=$('k-mk2');
        if(ten.value.trim().length<2)return loi('Viết tên của bạn.',ten);
        if(mk.value.length<8)return loi('Mật khẩu mới cần ít nhất 8 ký tự.',mk);
        if(mk.value!==mk2.value)return loi('Hai lần gõ mật khẩu mới chưa giống nhau.',mk2);
        than={ten:ten.value,mat_khau:mk.value}}
      else if(mk&&!mk.value)return mk.focus();
      nut.disabled=true;const j=await api.lam(doi?'doi-mat-khau':'dang-nhap',than);nut.disabled=false;
      if(j&&j.ok){location.reload();return}
      if(!doi&&mk)mk.value='';
      const chu=j&&j.loi?HM.loiDoc(j.loi):doi?'Chưa lưu được mật khẩu mới. Thử lại sau vài giây; vẫn không được thì báo người điều hành.':'Chưa vào được. Gõ lại mật khẩu, để ý phím viết hoa. Quên mật khẩu thì báo người điều hành.';
      loi(chu==='Mật khẩu không đúng.'?'Mật khẩu không đúng. Gõ lại, bấm Hiện để xem chữ vừa gõ, rồi bấm Đăng nhập.':chu,mk)});
    this.bo=api.nghe(ve);
  },
  unmount(){this.bo&&this.bo()}
});
