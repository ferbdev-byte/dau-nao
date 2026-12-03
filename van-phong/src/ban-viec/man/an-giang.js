/* ================= man/an-giang.js: màn An Giang của Bàn Việc, chỉ tài khoản được cho phép mới thấy (B45) =================
   Theo dõi việc gửi email và chốt hợp đồng với các xã, phường, đặc khu của tỉnh. Từ trên xuống: một ô tìm lớn (gõ không dấu cũng ra), mấy con
   số theo trạng thái (bấm để lọc), danh sách mỗi nơi một câu một nút; bấm nút thì phần sửa mở ngay tại dòng đó, một nút Lưu.
   Dữ liệu: trạng thái từ /api/state (tram.an_giang: tt, pl, sua); danh sách gốc (mã, tên, email, sáp nhập từ đâu) từ api.doc('an-giang'),
   tải một lần. Ghi: an-giang/sua {ma, thay, ten}; thay chỉ gồm các ô người dùng vừa đổi (gui, hop_dong, tu_choi, dt, ghi, email, lien_he, hen).
   Khung dựng một lần; chỉ vùng số và vùng danh sách ghi lại bằng HM.dat. Phần sửa là một khối riêng, gắn lại vào dòng của nó sau mỗi lần
   danh sách ghi lại, nên chữ đang gõ không mất; nơi đang sửa luôn nằm trong danh sách dù đổi ô tìm hay bộ lọc. */
const MUC={cho:'Chưa gửi',gui:'Đã gửi email',chot:'Đã chốt hợp đồng'},LOP={cho:'bv-phu',gui:'bv-canh',chot:'bv-tot'};
const LOC=[['tat','Tất cả'],['cho','Chưa gửi'],['gui','Đã gửi'],['chot','Đã chốt'],['thieu','Thiếu email']];
const MOI=60;                                   /* số dòng dựng mỗi lần; còn nữa thì có nút Xem thêm */
const chuan=s=>String(s||'').normalize('NFD').replace(/[̀-ͯ]/g,'').replace(/đ/gi,'d').toLowerCase();
const O=(t,f,nhan,kieu,dai,goi)=>'<label class="bv-nhan">'+nhan+'<input class="bv-o" name="'+f+'" type="'+kieu+'"'+(dai?' maxlength="'+dai+'" autocomplete="off" placeholder="'+goi+'"':'')+' value="'+HM.esc(t[f]||'')+'"></label>';
const HOP=(t,f,nhan)=>'<label class="m-an-giang-hop"><input type="checkbox" name="'+f+'"'+(t[f]?' checked':'')+'>'+nhan+'</label>';
let NEN=null,dangTai=false,hong=false;          /* danh sách gốc: tải một lần, dùng lại cho các lần mở sau */
HM.dangKy({ten:'an-giang',nhan:'An Giang',them:true,
  duoc:t=>!!(t.an_giang&&t.an_giang.duoc),
  mount(goc,api){
    goc.innerHTML='<div class="m-an-giang bv-cot"><p class="bv-phu" id="ag-bao" role="status"></p><div class="bv-cot" id="ag-than" hidden>'
      +'<section class="dna-the"><label class="bv-nhan" for="ag-tim">Tìm xã, phường, đặc khu</label>'
        +'<input class="bv-o" id="ag-tim" type="search" maxlength="80" autocomplete="off" placeholder="Gõ tên, gõ không dấu cũng được">'
        +'<div class="bv-hang" id="ag-so" role="group" aria-label="Lọc theo trạng thái"></div></section>'
      +'<section class="dna-the" aria-label="Danh sách xã, phường, đặc khu"><ul class="bv-ds" id="ag-ds"></ul><div id="ag-them"></div></section></div></div>';
    const $=id=>goc.querySelector('#'+id);
    let d=null,loc='tat',tim='',gioi=MOI,mo='',khung=null;      /* mo: mã nơi đang mở phần sửa; khung: phần sửa của nơi đó */
    const tt=ma=>(d.tt&&d.tt[ma])||{};
    const muc=x=>{const t=tt(x.ma);return t.hop_dong?'chot':t.gui?'gui':'cho'};
    const email=x=>String(tt(x.ma).email||'').trim()||(Array.isArray(x.email)?x.email:[]).join(', ');
    const pl=ma=>tt(ma).cho?null:(d.pl&&d.pl[ma])||null;         /* lần sửa còn đang gửi đi: lời phân loại cũ không còn đúng */
    const khop=(x,l,q)=>(l==='thieu'?!email(x):l==='tat'||l===muc(x))&&(!q||chuan(x.ten+' '+email(x)+' '+(x.sap_nhap||'')+' '+(tt(x.ma).ghi||'')).indexOf(q)>=0);
    const nutCua=ma=>[].find.call($('ag-ds').querySelectorAll('[data-lam="mo"]'),b=>b.dataset.ma===ma);
    const dongSua=()=>{if(khung)khung.remove();khung=null;mo=''};
    const dong=x=>{const m=muc(x),p=pl(x.ma),dang=x.ma===mo,ma=HM.esc(x.ma),nut=dang?'Đóng':d.sua?'Sửa':'Xem',
        phu=p&&p.ngay!=null&&m==='gui'?p.ten+', gửi email '+(p.ngay?p.ngay+' ngày trước':'hôm nay'):email(x)||'Chưa có email';
      return'<li'+(dang?' class="mo"':'')+'><span>'+HM.esc(x.ten)+'<small><b class="'+LOP[m]+'">'+MUC[m]+'</b> · '+HM.esc(phu)+'</small></span>'
        +'<button type="button" class="dna-nut" data-lam="mo" data-ma="'+ma+'" data-khoa="'+ma+'" aria-expanded="'+dang+'" aria-label="'+nut+' '+HM.esc(x.ten)+'">'+nut+'</button></li>'};
    /* phần sửa của một nơi: dựng một lần khi mở; giá trị lúc mở nằm ở defaultValue, defaultChecked để biết ô nào người dùng vừa đổi */
    const phanSua=x=>{const t=tt(x.ma),p=pl(x.ma),em=email(x),f=document.createElement('form');
      f.className='m-an-giang-sua';f.noValidate=true;f.setAttribute('aria-label',(d.sua?'Sửa ':'Xem ')+x.ten);
      f.innerHTML=(p&&p.nhom!=='chot'&&p.ten?'<p><b>'+HM.esc(p.ten)+'.</b> '+HM.esc(p.loi||'')+'</p>':'')
        +(x.sap_nhap?'<p class="bv-phu">Sáp nhập từ: '+HM.esc(x.sap_nhap)+'</p>':'')
        +'<div class="bv-hang">'+(em?'<span>Email: '+HM.esc(em)+'</span><button type="button" class="dna-nut" data-lam="chep" data-chu="'+HM.esc(em)+'">Chép email</button>'
          :'<span class="bv-canh">Chưa có email.'+(d.sua?' Tìm được thì ghi vào ô Email trong mục Ghi thêm.':'')+'</span>')+'</div>'
        +'<fieldset'+(d.sua?'':' disabled')+'>'+HOP(t,'gui','Đã gửi email')+HOP(t,'hop_dong','Đã chốt hợp đồng')+HOP(t,'tu_choi','Nơi này từ chối')
          +O(t,'dt','Số điện thoại liên hệ','tel',40,'Ví dụ 0296 3841 234')
          +'<label class="bv-nhan">Ghi chú<textarea class="bv-o" name="ghi" maxlength="1000" placeholder="Ai đã nghe máy, hẹn gì, cần gửi gì">'+HM.esc(t.ghi||'')+'</textarea></label>'
          +'<details'+(t.email||t.lien_he||t.hen?' open':'')+'><summary>Ghi thêm: email, ngày liên hệ</summary><div>'
            +O(t,'email','Email (khi danh sách thiếu hay sai)','text',200,'ten@angiang.gov.vn')+O(t,'lien_he','Liên hệ lần cuối','date')+O(t,'hen','Hẹn liên hệ lại','date')+'</div></details></fieldset>'
        +'<div class="bv-hang">'+(d.sua?'<button type="submit" class="dna-nut hm-nut-chinh">Lưu</button>':'<span class="bv-phu">Bạn chỉ được xem. Muốn sửa thì nhờ người điều hành cho phép.</span>')
          +(t.luc?'<span class="bv-phu">Sửa lần cuối: '+(t.ai?HM.esc(t.ai)+', ':'')+HM.truoc(t.luc)+(t.cho?' (đang gửi về công ty)':'')+'</span>':'')+'</div>';
      return f};
    const ve=()=>{const co=!!(d&&NEN);
      $('ag-bao').hidden=co;$('ag-than').hidden=!co;
      $('ag-bao').textContent=co?'':!d?'Bạn chưa được dùng trang An Giang. Muốn dùng thì nhờ người điều hành cho phép.':hong?'Chưa tải được danh sách. Em đang thử lại.':'Đang tải danh sách…';
      if(!co)return;
      HM.dat($('ag-so'),LOC.map(l=>'<button type="button" class="dna-chip" data-lam="loc" data-loc="'+l[0]+'" data-khoa="'+l[0]+'" aria-pressed="'+(loc===l[0])+'">'+l[1]
        +' <b>'+NEN.filter(x=>khop(x,l[0],'')).length+'</b></button>').join(''));          /* số trên nút lọc không tính chữ đang tìm */
      const q=chuan(tim).trim(),ds=NEN.filter(x=>x.ma===mo||khop(x,loc,q)),hien=ds.slice(0,gioi),dang=mo&&ds.find(x=>x.ma===mo);
      if(dang&&hien.indexOf(dang)<0)hien.push(dang);
      const f=document.activeElement,giu=khung&&khung.contains(f)?f:null,chon=giu?[giu.selectionStart,giu.selectionEnd]:0;
      if(HM.dat($('ag-ds'),hien.length?hien.map(dong).join(''):'<li><span class="bv-phu">Không có nơi nào khớp. Thử gõ ít chữ hơn.</span></li>')||(khung&&!khung.isConnected)){
        const b=khung&&nutCua(mo);if(b)b.parentNode.appendChild(khung);              /* danh sách vừa ghi lại: gắn phần sửa về dòng của nó, trả con trỏ */
        if(giu&&giu.isConnected){giu.focus({preventScroll:true});try{giu.setSelectionRange(chon[0],chon[1])}catch(e){}}}
      HM.dat($('ag-them'),ds.length>hien.length?'<button type="button" class="dna-nut" data-lam="them" data-khoa="them">Xem thêm '+(ds.length-hien.length)+' nơi</button>':'')};
    HM.bam(goc,{
      loc:b=>{loc=b.dataset.loc;gioi=MOI;ve()},
      them:()=>{const n=gioi;gioi+=MOI;ve();const b=$('ag-ds').querySelectorAll('[data-lam="mo"]')[n];if(b)b.focus()},
      mo:b=>{const ma=b.dataset.ma,x=mo!==ma&&NEN.find(y=>y.ma===ma);dongSua();if(x){mo=ma;khung=phanSua(x)}ve()},
      chep:b=>(navigator.clipboard?navigator.clipboard.writeText(b.dataset.chu):Promise.reject()).then(()=>HM.bao('Đã chép email.'),()=>HM.bao('Chưa chép được. Bôi đen địa chỉ email rồi bấm Ctrl C.',true))
    });
    $('ag-tim').addEventListener('input',e=>{tim=e.target.value;gioi=MOI;ve()});
    goc.addEventListener('submit',async e=>{e.preventDefault();if(e.target!==khung||!d||!d.sua)return;
      const ma=mo,x=NEN.find(y=>y.ma===ma),thay={};
      [].forEach.call(khung.elements,o=>{if(!o.name)return;const hop=o.type==='checkbox',v=hop?o.checked:o.value.trim();
        if(v!==(hop?o.defaultChecked:o.defaultValue.trim()))thay[o.name]=v});
      if(!Object.keys(thay).length)return HM.bao('Bạn chưa đổi gì nên không có gì để lưu.');
      if(await HM.lam(khung.querySelector('[type=submit]'),'an-giang/sua',{ma,thay,ten:x?x.ten:ma},'Đã lưu.')&&mo===ma){dongSua();ve();const b=nutCua(ma);if(b)b.focus()}});
    /* danh sách gốc: hỏi một lần; chưa được thì lượt trạng thái sau (5 giây) hỏi lại */
    const tai=()=>{dangTai=true;api.doc('an-giang').then(j=>{dangTai=false;const xa=j&&Array.isArray(j.xa)?j.xa.filter(x=>x&&x.ma&&x.ten):[];if(xa.length)NEN=xa;else hong=true;ve()})};
    this.bo=api.nghe(s=>{const a=((s&&s.tram)||{}).an_giang;d=a&&a.duoc?a:null;if(d&&!NEN&&!dangTai)tai();ve()});
  },
  unmount(){this.bo&&this.bo()}
});
