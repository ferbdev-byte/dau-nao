/* ================= man/chia-se.js: màn Thư mục chia sẻ của Bàn Việc (B45) =================
   Tài liệu người khác chia sẻ cho bạn trên Drive, công ty giữ sẵn một bản. Một ô tìm lớn (gõ không dấu cũng ra) và một danh sách file, file mới
   sửa đứng trước; mỗi file một câu, một nút Lấy về. Danh mục đủ (cổng đọc thu-muc-chung) chỉ hỏi khi mở màn và khi số file đổi; hỏi hỏng thì
   lượt trạng thái sau tự hỏi lại. Lấy về: gửi cổng lay-chung {id, duong}, rồi hỏi cổng đọc tra-chung 2 giây một lần, tối đa 3 phút; file về rồi
   thì nút của dòng đó thành Mở file (cổng mo). Danh sách dựng 60 dòng một lượt, còn nữa thì có nút Xem thêm.
   Khung dựng một lần; chỉ vùng danh sách ghi lại bằng HM.dat nên chữ trong ô tìm không mất. Rời màn thì thôi hỏi (unmount dọn hẹn giờ). */
const E=HM.esc,boDau=s=>String(s==null?'':s).normalize('NFD').replace(/[̀-ͯ]/g,'').replace(/đ/g,'d').replace(/Đ/g,'D').toLowerCase();
const co=kb=>kb>=1024?(kb/1024).toFixed(1).replace('.',',')+' MB':kb+' KB';
const ngay=t=>HM.ngay(t)+'/'+new Date(t*1000).getFullYear();
HM.dangKy({ten:'chia-se',nhan:'Thư mục chia sẻ',them:true,duoc:t=>!!(t.chung&&t.chung.so_muc),
  mount(goc,api){
    goc.innerHTML='<div class="m-chia-se bv-cot"><p class="bv-phu">Đây là tài liệu người khác chia sẻ cho bạn trên Drive. Bấm Lấy về, file sẽ về máy của bạn sau ít giây.</p>'
      +'<section class="dna-the"><label class="bv-t" for="cs-tim">Tìm file</label>'
      +'<input class="bv-o" id="cs-tim" type="text" autocomplete="off" maxlength="200" placeholder="Gõ vài chữ trong tên file hoặc tên thư mục">'
      +'<p class="bv-phu" id="cs-so" aria-live="polite">Đang xem danh sách…</p><ul class="bv-ds" id="cs-ds"></ul></section></div>';
    const $=id=>goc.querySelector('#'+id),o=$('cs-tim'),ds=$('cs-ds'),TT=new Map(),hen=new Set();   /* TT: khoá file → 'dang' (đang lấy) hay {ten} (đã về, tên để mở) */
    let TEP=null,khoa='',lanTai=0,n=60,song=true;
    const dong=x=>{const t=TT.get(x.k0),xong=t&&t!=='dang',chu=xong?'Mở file':t?'Đang lấy về…':'Lấy về';
      return'<li><span>'+E(x.ten)+'<small>'+E(['Trong '+x.noi,co(x.kb),x.luc?'sửa ngày '+ngay(x.luc):''].filter(Boolean).join(', '))+'</small>'
        +(xong?'<small class="bv-tot">Đã lấy về máy bạn. Chưa mở được thì chờ ít phút rồi bấm lại.</small>':'')+'</span>'
        +'<button type="button" class="dna-nut" data-lam="'+(xong?'mo':'lay')+'" data-i="'+x.i+'" data-khoa="'+x.i+'" aria-label="'+E(chu+' '+x.ten)+'"'+(t==='dang'?' aria-disabled="true"':'')+'>'+chu+'</button></li>'};
    const ve=()=>{if(!TEP)return;const q=boDau(o.value.trim()),ra=q?TEP.filter(x=>x.k.indexOf(q)>=0):TEP;
      $('cs-so').textContent=!TEP.length?'':q?(ra.length?'Thấy '+ra.length+' file khớp.':''):'Có '+TEP.length+' file. Gõ không dấu cũng được.';
      HM.dat(ds,ra.length?ra.slice(0,n).map(dong).join('')
        +(ra.length>n?'<li><span class="bv-phu">Còn '+(ra.length-n)+' file nữa. Gõ thêm chữ vào ô tìm cho gọn.</span><button type="button" class="dna-nut" data-lam="them" data-khoa="them">Xem thêm</button></li>':'')
        :'<li><span class="bv-phu">'+(TEP.length?'Không có file nào khớp. Thử gõ ít chữ hơn.':'Chưa có file nào được chia sẻ cho bạn.')+'</span></li>')};
    const tai=async()=>{const lan=++lanTai,j=await api.doc('thu-muc-chung');if(lan!==lanTai||!song)return;   /* chỉ lời của lần hỏi sau cùng được vẽ */
      if(!j||!Array.isArray(j.muc)){khoa='';if(!TEP)$('cs-so').textContent='Chưa xem được danh sách. Đang thử lại…';return}
      TEP=[];j.muc.forEach(m=>(m.ds||[]).forEach(x=>{const d=String(x.duong),c=d.lastIndexOf('/');
        TEP.push({id:m.id,duong:d,k0:m.id+'|'+d,ten:d.slice(c+1),noi:[m.ten].concat(c>0?d.slice(0,c).split('/'):[]).join(' › '),kb:x.kb,luc:x.luc,k:boDau(m.ten+'/'+d)})}));
      TEP.sort((a,b)=>b.luc-a.luc).forEach((x,i)=>{x.i=i});ve()};
    /* hỏi kết quả một lần lấy về: 2 giây một lần, tối đa 90 lần */
    const cho=(ma,x,lan)=>{const h=setTimeout(async()=>{hen.delete(h);const r=await api.doc('tra-chung',ma);if(!song)return;
      if(!r||!r.tt){if(lan<90)return cho(ma,x,lan+1);TT.delete(x.k0);HM.bao('“'+x.ten+'” chưa về kịp. File có thể về sau; cần gấp thì bấm Lấy về lần nữa.',true)}
      else if(r.tt==='da-giao'){TT.set(x.k0,{ten:String(r.file||'').split('/').pop()});HM.bao('Đã lấy về: '+x.ten)}
      else{TT.delete(x.k0);HM.bao(HM.loiDoc(r.loi||'Chưa lấy được file này.'),true)}
      ve()},2000);hen.add(h)};
    HM.bam(goc,{
      lay:async b=>{const x=TEP&&TEP[b.dataset.i];if(!x||TT.has(x.k0))return;
        TT.set(x.k0,'dang');ve();
        const j=await api.lam('lay-chung',{id:x.id,duong:x.duong});if(!song)return;
        if(!j||j.loi||!j.ma){TT.delete(x.k0);ve();return HM.bao(HM.loiDoc(j&&j.loi),true)}
        HM.bao('Đã xin file. File sẽ về máy bạn sau ít giây.');cho(j.ma,x,1)},
      mo:b=>{const x=TEP&&TEP[b.dataset.i],t=x&&TT.get(x.k0);if(t&&t.ten)HM.lam(b,'mo',{ten:t.ten},'Đã mở file.')},
      them:()=>{n+=60;ve()}
    });
    o.addEventListener('input',()=>{n=60;ve()});
    const bo=api.nghe(s=>{const c=((s&&s.tram)||{}).chung||{},k=(c.so_muc||0)+'|'+(c.so_tep||0);if(k!==khoa){khoa=k;tai()}});
    this.bo=()=>{bo();song=false;hen.forEach(clearTimeout);hen.clear()};
  },
  unmount(){this.bo&&this.bo()}
});
