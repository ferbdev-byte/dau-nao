/* ================= man/so-sach.js: màn Sổ sách của Bàn Việc, chỉ tài khoản kế toán thấy (B45) =================
   Ba khối, mỗi khối một việc: (1) chỗ bỏ sổ sách: một câu, nút mở thư mục sổ sách, số file hôm nay và bảy ngày qua; (2) các khoản tiền qua
   ngân hàng chờ giải trình: mỗi khoản một câu một nút, phần nhập mở ra ngay tại khoản đó; (3) mẫu sổ và tờ hướng dẫn của công ty.
   Trang không có chỗ gửi file: hệ thống chỉ lấy file người dùng tự bỏ vào thư mục. Bàn Việc chỉ đếm file, không đọc nội dung.
   Dữ liệu: api.doc('ke-toan') khi mở màn, sau mỗi việc, và 15 giây một lần. Chỉ in đúng các trường màn cũ đã in (tiền, giờ, ngân hàng,
   đuôi tài khoản, nội dung, loại, ghi chú; tên file, giờ, cỡ). Khung dựng một lần; trong lúc phần nhập đang mở thì hai danh sách khoản
   tiền không vẽ lại (khoá vẽ), nên chữ đang gõ không mất. */
const DUOC=t=>((t.khoa&&t.khoa.quyen)||[]).indexOf('ke-toan')>=0;
const NHAN={Thu:'Tiền vào (Thu)'};              /* nhãn cho người đọc; giá trị gửi đi vẫn là Thu */
const TAT=['CN','T2','T3','T4','T5','T6','T7'],THU=['Chủ nhật','Thứ hai','Thứ ba','Thứ tư','Thứ năm','Thứ sáu','Thứ bảy'];
const tien=x=>(x.chieu==='vao'?'+':'−')+Number(x.tien).toLocaleString('vi-VN')+' đ';
const luc=s=>{const m=/^(\d{4})-(\d\d)-(\d\d) (\d\d):(\d\d)/.exec(s||'');return m?m[4]+':'+m[5]+' ngày '+m[3]+'/'+m[2]:''};
/* tờ hướng dẫn Markdown đơn giản (##, danh sách số, gạch đầu dòng, **đậm**, `mã`): thoát hết chữ trước, rồi mới dựng thẻ */
const chuMd=s=>HM.esc(s).replace(/\*\*([^*]+)\*\*/g,'<b>$1</b>').replace(/`([^`]+)`/g,'<code>$1</code>');
const to=md=>{let h='',muc='';const doi=k=>{if(muc!==k){h+=(muc?'</'+muc+'>':'')+(k?'<'+k+'>':'');muc=k}};
  String(md||'').split('\n').forEach(l=>{let m;
    if(/^#\s/.test(l))return;                                                                      /* tên tờ đã có ở dòng trên */
    if((m=/^##+\s+(.*)/.exec(l))){doi('');h+='<h3>'+chuMd(m[1])+'</h3>'}
    else if((m=/^\s{2,}-\s+(.*)/.exec(l))&&muc&&h.endsWith('</li>'))h=h.slice(0,-5)+'<br>– '+chuMd(m[1])+'</li>';   /* ý con: nằm trong bước cha, không làm số thứ tự chạy lại */
    else if((m=/^(\d+\.|-)\s+(.*)/.exec(l))){doi(m[1]==='-'?'ul':'ol');h+='<li>'+chuMd(m[2])+'</li>'}
    else if(l.trim()){doi('');h+='<p>'+chuMd(l.trim())+'</p>'}});
  doi('');return h};
const KHUNG='<div class="m-so-sach bv-cot"><p class="bv-loi" id="ss-loi" role="status" hidden></p>'
  +'<section class="dna-the" aria-labelledby="ss-t1"><h2 class="bv-t" id="ss-t1">Bỏ sổ sách vào thư mục</h2>'
    +'<p>Làm xong sổ sách thì lưu vào thư mục sổ sách trên máy này (tên là Ke-toan). Thư mục này chỉ nằm trên máy bạn: sổ cần nộp thì bỏ vào Drive của bạn (nút Mở Drive của tôi ở trang chính).</p>'
    +'<button type="button" class="dna-nut hm-nut-chinh" data-lam="thu-muc">Mở thư mục sổ sách</button>'
    +'<p class="bv-phu" id="ss-dem"></p><ol class="m-so-sach-tuan" id="ss-tuan" aria-label="Số file sổ sách từng ngày trong bảy ngày qua"></ol>'
    +'<details id="ss-nay" hidden><summary>Xem các file hôm nay</summary><ul class="bv-ds" id="ss-nay-ds"></ul></details></section>'
  +'<section class="dna-the" aria-labelledby="ss-t2"><h2 class="bv-t" id="ss-t2">Tiền qua ngân hàng chờ giải trình</h2>'
    +'<p class="bv-phu">Bạn chỉ cần nói mỗi khoản là khoản gì. Ngày giờ và số tiền là của ngân hàng, không sửa được. <span id="ss-nh-dem"></span></p>'
    +'<ul class="bv-ds" id="ss-cho"></ul>'
    +'<details id="ss-xong" hidden><summary id="ss-xong-t"></summary><ul class="bv-ds" id="ss-xong-ds"></ul></details></section>'
  +'<section class="dna-the" aria-labelledby="ss-t3"><h2 class="bv-t" id="ss-t3">Mẫu sổ và hướng dẫn của công ty</h2><ul class="bv-ds" id="ss-qt"></ul></section></div>';
HM.dangKy({ten:'so-sach',nhan:'Sổ sách',them:true,duoc:DUOC,
  mount(goc,api){
    this.bo=null;
    if(!DUOC(api.ban())){goc.innerHTML='<div class="m-so-sach">'+HM.ui.rong('Mục này chỉ dành cho tài khoản kế toán.')+'</div>';return}
    goc.innerHTML=KHUNG;
    const $=id=>goc.querySelector('#'+id),moHd=new Map();
    let d0=null,lan=0,song=true,mo='',loai={ra:[],vao:[],can:[]};       /* mo: mã khoản đang mở phần nhập */
    /* ---- khối 1: số file hôm nay, bảy ngày qua ---- */
    const veSo=()=>{const d=d0,n=HM.so(d.so_hom_nay),dem={},nay=new Date(d.ngay+'T00:00:00');let h='',tong=0;
      (d.gan_day||[]).forEach(x=>{dem[x.ngay]=x.so});dem[d.ngay]=n;
      for(let i=6;i>=0;i--){const x=new Date(nay);x.setDate(nay.getDate()-i);
        const so=HM.so(dem[x.getFullYear()+'-'+HM.p2(x.getMonth()+1)+'-'+HM.p2(x.getDate())]);tong+=so;
        h+='<li'+(i?'':' class="nay"')+' aria-label="'+(i?THU[x.getDay()]:'Hôm nay')+' ngày '+x.getDate()+': '+(so?so+' file':'chưa có file')+'">'
          +'<span aria-hidden="true">'+(i?TAT[x.getDay()]:'Nay')+'</span><b aria-hidden="true">'+(so||'–')+'</b></li>'}
      $('ss-dem').textContent=(n?'Hôm nay bạn đã bỏ vào '+n+' file.':'Hôm nay chưa có file nào.')+' Bảy ngày qua: '+(tong?tong+' file.':'chưa có file nào.');
      HM.dat($('ss-tuan'),h);
      const ds=d.hom_nay||[];$('ss-nay').hidden=!ds.length;
      HM.dat($('ss-nay-ds'),ds.map(x=>'<li><span>'+HM.esc(String(x.ten).split('/').pop().replace(/\.[0-9a-z]+$/i,''))
        +'<small>lúc '+HM.gio(x.luc)+', '+HM.esc(Number(x.kb).toLocaleString('vi-VN'))+' KB</small></span></li>').join(''))};
    /* ---- khối 2: khoản tiền chờ giải trình; phần nhập mở tại chỗ ---- */
    const chon=(x,san)=>(loai[x.chieu]||[]).map(l=>'<option value="'+HM.esc(l)+'"'+(l===san?' selected':'')+'>'+HM.esc(NHAN[l]||l)+'</option>').join('');
    const dong=(x,xong)=>{const vao=x.chieu==='vao',id=HM.esc(x.id),dang=mo===x.id;
      return'<li'+(dang?' class="mo"':'')+'><span><b'+(vao?' class="bv-tot"':'')+'>'+HM.esc(tien(x))+'</b> '+(vao?'tiền vào':'tiền ra')+' lúc '+HM.esc(luc(x.luc))
        +(x.nh||x.tk?', '+HM.esc(x.nh||'tài khoản')+(x.tk?' đuôi '+HM.esc(x.tk):''):'')
        +'<small>'+HM.esc(xong?(NHAN[x.loai]||x.loai)+': '+(x.ghi_chu||x.nd||''):x.nd||'Ngân hàng không ghi nội dung cho khoản này.')+'</small></span>'
        +(dang?'<form class="m-so-sach-f" id="ss-f" data-id="'+id+'"><label class="bv-nhan">Khoản này là gì?<select class="bv-o" name="loai"><option value="">Bấm để chọn</option>'+chon(x,xong?x.loai:x.goi_y||'')+'</select></label>'
            +'<label class="bv-nhan">Ghi chú: cho ai, việc gì<input class="bv-o" name="ghi" type="text" maxlength="300" autocomplete="off" value="'+HM.esc(xong?x.ghi_chu||'':'')+'"></label>'
            +'<div class="bv-hang"><button type="button" class="dna-nut" data-lam="thoi">Thôi</button><button type="submit" class="dna-nut hm-nut-chinh">Ghi</button></div></form>'
          :'<button type="button" class="dna-nut" data-lam="mo" data-id="'+id+'">'+(xong?'Sửa':'Giải trình')+'</button>')+'</li>'};
    const veNh=ep=>{if(!d0||(!ep&&mo&&$('ss-f')))return;                 /* khoá vẽ: đang gõ dở thì giữ nguyên hai danh sách */
      const n=d0.ngan_hang||{},cho=n.cho||[],xong=n.xong||[];loai=n.loai||loai;
      $('ss-nh-dem').textContent=n.co&&n.so_cho?'Đang chờ: '+n.so_cho+' khoản'+(n.so_cho>cho.length?', đang hiện '+cho.length+' khoản cũ nhất.':'.'):'';
      HM.dat($('ss-cho'),cho.length?cho.map(x=>dong(x)).join(''):'<li><span class="bv-phu">'+(n.co?'Mọi khoản đã được giải trình. Có khoản mới là nó hiện ở đây.'
        :'Chưa có khoản nào. Khi công ty nối tài khoản ngân hàng, mỗi khoản tiền vào, ra sẽ tự hiện ở đây.')+'</span></li>');
      $('ss-xong').hidden=!xong.length;$('ss-xong-t').textContent='Đã giải trình trong bảy ngày qua ('+xong.length+' khoản)';
      HM.dat($('ss-xong-ds'),xong.map(x=>dong(x,true)).join(''));
      if(mo&&!$('ss-f'))mo=''};
    /* ---- khối 3: mẫu sổ và tờ hướng dẫn ---- */
    const veQt=()=>{if(!d0)return;const ds=d0.quy_trinh||[];
      HM.dat($('ss-qt'),ds.length?ds.map(q=>{const ma=HM.esc(q.ma),hd=moHd.get(q.ma),co=hd!=null;
        return'<li'+(co?' class="mo"':'')+'><span>'+HM.esc(q.ten)+'<small>'+HM.esc(q.mo_ta||'')+'</small></span><div class="bv-hang">'
          +(q.so?'<button type="button" class="dna-nut" data-lam="so" data-ma="'+ma+'" data-khoa="so-'+ma+'">'+(q.co?'Mở sổ tháng này':'Tạo sổ tháng này')+'</button>':'')
          +'<button type="button" class="dna-nut" data-lam="hd" data-ma="'+ma+'" data-khoa="hd-'+ma+'" aria-expanded="'+co+'">'+(co?'Đóng hướng dẫn':'Xem hướng dẫn')+'</button></div>'
          +(co?'<div class="m-so-sach-hd">'+to(hd)+'</div>':'')+'</li>'}).join('')
        :'<li><span class="bv-phu">Công ty chưa soạn mẫu sổ và tờ hướng dẫn nào. Khi có, chúng tự hiện ở đây, bạn không phải cài gì.</span></li>')};
    /* ---- hỏi dữ liệu: chỉ lời của lần hỏi sau cùng được vẽ ---- */
    const tai=async()=>{const k=++lan,d=await api.doc('ke-toan');if(!song||k!==lan)return;
      const hong=!d||d.loi||!d.ngay;$('ss-loi').hidden=!hong;
      if(hong)$('ss-loi').textContent=d&&d.loi?HM.loiDoc(d.loi):'Chưa lấy được sổ sách. Thử lại sau vài giây.';else d0=d;
      if(d0){veSo();veNh();veQt()}};
    HM.bam(goc,{
      'thu-muc':b=>HM.lam(b,'mo',{noi:'ke-toan'},'Đã mở thư mục sổ sách.'),
      mo:b=>{mo=b.dataset.id;veNh(true);const f=$('ss-f');if(f)f.elements.loai.focus()},
      thoi:()=>{const id=mo;mo='';veNh();const b=[].find.call(goc.querySelectorAll('[data-lam="mo"]'),x=>x.dataset.id===id);if(b)b.focus()},
      so:async b=>{const j=await HM.lam(b,'ke-toan/so',{ma:b.dataset.ma});if(!j)return;
        HM.bao(j.moi?'Đã tạo '+j.ten+' từ mẫu của công ty, nằm trong thư mục sổ sách.'+(j.mo?' Đang mở bằng Excel.':''):j.mo?'Đang mở '+j.ten+'.':'Sổ nằm trong thư mục sổ sách: '+j.ten,!j.mo&&!j.moi);tai()},
      hd:async b=>{const ma=b.dataset.ma;if(moHd.has(ma)){moHd.delete(ma);return veQt()}
        const j=await api.doc('ke-toan/huong-dan',ma);if(!song)return;
        if(!j||j.loi)return HM.bao(j&&j.loi?HM.loiDoc(j.loi):'Chưa lấy được tờ hướng dẫn. Thử lại sau vài giây.',true);
        moHd.set(ma,String(j.chu||''));veQt()}
    });
    goc.addEventListener('submit',async e=>{e.preventDefault();const f=e.target,o=f.elements,l=o.loai.value,g=o.ghi.value.trim();
      if(!l){HM.bao('Chọn khoản này là gì rồi bấm Ghi.',true);return o.loai.focus()}
      if((loai.can||[]).indexOf(l)>=0&&g.length<3){HM.bao('Loại "'+(NHAN[l]||l)+'" cần ghi chú: tiền đi đâu, cho ai, việc gì.',true);return o.ghi.focus()}
      if(await HM.lam(f.querySelector('[type=submit]'),'ke-toan/giai-trinh',{id:f.dataset.id,loai:l,ghi_chu:g},'Đã ghi.')){mo='';tai()}});
    const hen=setInterval(tai,15000);
    this.bo=()=>{song=false;clearInterval(hen)};
    tai();
  },
  unmount(){this.bo&&this.bo()}
});
