/* ================= man/_tp.js: thành phần giao diện chung của các màn phụ (B88) ================= */
/* ---- B88: thành phần giao diện chung của các màn phụ, theo kiểu trang chính: thẻ vạch màu có chấm và nhãn chữ hoa (bd-pb), chip trạng thái màu,
   hàng bước nối nhau, biểu tượng loại tệp, vòng chữ cái đầu tên, trang rỗng. Kiểu ở man/_tp.css (lớp tp-). Chữ truyền vào là chữ thường,
   hàm tự thoát; riêng dau() và the() nhận HTML đã dựng (người gọi tự thoát dữ liệu). ---- */
HM.tp={
  MAU:['var(--dna-p6)','var(--dna-p4)','var(--dna-p2)','var(--dna-p3)','var(--dna-p7)','var(--dna-p8)','var(--dna-p5)','var(--dna-p1)'],
  /* màu cố định theo một chuỗi (tên người): cùng tên luôn cùng màu */
  mau(s){let h=0;for(const c of String(s||''))h=(h*31+c.charCodeAt(0))>>>0;return HM.tp.MAU[h%HM.tp.MAU.length]},
  /* dòng mở đầu màn: biểu tượng trong vòng sáng, một câu chính, một dòng phụ */
  dau:(ic,chu,phu,mau)=>'<div class="tp-dau"'+(mau?' style="--mau:'+mau+'"':'')+'>'+HM.icon(ic,'tp-dau-ic')+'<p><b>'+chu+'</b>'+(phu?'<span>'+phu+'</span>':'')+'</p></div>',
  /* thẻ: vạch màu trái, chấm (song: chấm thở), nhãn chữ hoa, phai: chữ bên phải nhãn */
  the:(mau,nhan,than,o)=>{o=o||{};return'<section class="dna-the bd-pb tp-the'+(o.lop?' '+o.lop:'')+'" style="--mau:'+mau+'"'+(o.id?' id="'+o.id+'"':'')+'>'
    +'<span class="bd-pb-dau"><i class="dna-cham'+(o.song?' tp-song':'')+'" aria-hidden="true"></i><h2 class="dna-nhan">'+HM.esc(nhan)+'</h2>'+(o.phai?'<em>'+o.phai+'</em>':'')+'</span>'+than+'</section>'},
  /* chip trạng thái: lop ok | cho | loi | moi | '' (xám) */
  tt:(lop,chu)=>'<i class="tp-tt '+(lop||'')+'">'+HM.esc(chu)+'</i>',
  /* hàng bước nối nhau: [{chu, phu, tt: xong | dang | loi | ''}]; bước xong sáng màu, đường nối tới bước sau cũng sáng */
  buoc:(ds,nhan)=>'<ol class="tp-buoc"'+(nhan?' aria-label="'+HM.esc(nhan)+'"':'')+'>'+ds.map((b,i)=>'<li class="'+(b.tt||'')+'"><i aria-hidden="true">'+(b.tt==='xong'?'✓':b.tt==='loi'?'!':i+1)+'</i>'
    +'<span>'+HM.esc(b.chu)+'<span class="vh bv-vh">'+({xong:': xong',dang:': đang làm',loi:': cần xem'}[b.tt]||': chưa tới')+'</span></span>'+(b.phu?'<small>'+HM.esc(b.phu)+'</small>':'')+'</li>').join('')+'</ol>',
  rong:(ic,chu)=>'<div class="tp-rong">'+HM.icon(ic,'tp-rong-ic')+'<p>'+HM.esc(chu)+'</p></div>',
  /* biểu tượng loại tệp theo đuôi tên: tờ giấy có dải màu và chữ DOC, XLS, PDF... (vẽ bằng SVG, chỉ để nhìn) */
  loai(ten){const d=(/\.([a-z0-9]{1,5})$/i.exec(String(ten||''))||['',''])[1].toLowerCase(),
      k=/^(docx?|odt|rtf|txt|md)$/.test(d)?'doc':/^(xlsx?|csv|ods)$/.test(d)?'xls':d==='pdf'?'pdf':/^(jpe?g|png|webp|heic|gif)$/.test(d)?'anh':'khac',
      chu={doc:'DOC',xls:'XLS',pdf:'PDF',anh:'ẢNH'}[k]||(d?d.slice(0,4).toUpperCase():'TỆP');
    return'<svg class="tp-loai '+k+'" viewBox="0 0 32 38" aria-hidden="true"><path class="g" d="M4 2h17l7 7v27H4z"/><path class="g" d="M21 2v7h7"/><rect class="d" x="1" y="20" width="27" height="11" rx="2"/>'
      +'<text x="14.5" y="28.6" text-anchor="middle">'+HM.esc(chu)+'</text></svg>'},
  /* vòng chữ cái đầu: n người đầu, còn lại "+n"; tên đầy đủ đọc được qua dòng ẩn */
  chuDau:t=>{const w=String(t||'').trim().split(/\s+/);return(w[w.length-1]||'?').charAt(0).toUpperCase()},
  vong(ds,n,nhan){ds=ds||[];n=n||2;if(!ds.length)return'';return'<span class="tp-vong" title="'+HM.esc(ds.join(', '))+'"><span class="vh bv-vh">'+HM.esc((nhan?nhan+': ':'')+ds.join(', '))+'</span>'
    +ds.slice(0,n).map(t=>'<i aria-hidden="true" style="--mau:'+HM.tp.mau(t)+'">'+HM.esc(HM.tp.chuDau(t))+'</i>').join('')+(ds.length>n?'<i class="them" aria-hidden="true">+'+(ds.length-n)+'</i>':'')+'</span>'}
};
