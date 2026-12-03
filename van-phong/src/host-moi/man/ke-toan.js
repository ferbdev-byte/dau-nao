/* ================= host-moi/man/ke-toan.js: màn Kế toán và ngân hàng (B38-3 nhóm B) =================
   Các phòng sổ sách, kế toán, ngân hàng mà máy chủ khai trong /api/state (s.phong). Trang chỉ bày đúng thẻ phòng tự soạn
   (không có số tiền, tên người hay nội dung phiếu: máy chủ đã lọc) và chỉ gửi lệnh mà phòng tự khai trong lenh(). */
(()=>{
  const MA=['ketoan','nganhang','sosach'];
  let bo=null,w=null,api=null,mo='';           /* mo: lệnh đang mở ô hỏi (ma/lenh) */
  const tt=st=>st==='ready'?'ready':st==='wait'?'wait':'off';
  function ve(s){
    if(!w)return;const ds=(s&&s.phong||[]).filter(p=>MA.indexOf(p.ma)>=0);
    HM.dat(w.querySelector('.kt-ds'),ds.length?ds.map(p=>HM.ui.the({tieu:p.ten,phai:p.pill||({ready:'Ổn',wait:'Đang chờ',off:'Tắt'})[tt(p.st)],mau:p.mau,lop:'kt-the '+HM.ui.lop(tt(p.st)),khoa:'kt-'+p.ma,
      noi:'<p class="kt-chu"><i class="dna-cham '+HM.ui.lop(tt(p.st))+'" aria-hidden="true"></i>'+HM.esc(p.text)+'</p>'+(p.detail?'<p class="hm-mo">'+HM.esc(p.detail)+'</p>':'')
        +((p.lenh||[]).length?'<p class="kt-nut">'+p.lenh.map(l=>HM.ui.nut(l.nut,{khoa:p.ma+'/'+l.ma,du:{'kt-ma':p.ma,'kt-lenh':l.ma}})).join('')+'</p>':'')
      })).join('')
      :HM.ui.rong('Máy chủ chưa khai phòng kế toán, ngân hàng hay sổ sách nào.'));
  }
  /* ô hỏi của lệnh cần người điều hành gõ một giá trị: dựng riêng, chỉ khi bấm, để lượt hỏi máy chủ mỗi 2 giây không xoá chữ đang gõ */
  function veHoi(p,l){const o=w.querySelector('.kt-o');
    o.innerHTML=l?'<form class="kt-hoi dna-the" data-kt-ma="'+HM.esc(p.ma)+'" data-kt-lenh="'+HM.esc(l.ma)+'"><span class="dna-nhan">'+HM.esc(p.ten+': '+l.nut)+'</span>'
      +HM.ui.o({id:'kt-gt',nhan:l.hoi,bat:true})+'<p class="kt-nut"><button type="submit" class="dna-nut hm-nut-chinh">Gửi</button><button type="button" class="dna-nut" data-kt-thoi>Thôi</button></p></form>':'';
    const i=o.querySelector('#kt-gt');if(i)i.focus()}
  async function gui(ma,lenh,gia_tri){const kq=w.querySelector('.kt-kq');kq.textContent='Đang gửi lệnh…';kq.classList.remove('loi');
    const j=await api.lam(Object.assign({do:'phong',ma,lenh},gia_tri!=null?{gia_tri}:{}));if(!w)return j;
    kq.textContent=j.error||j.msg||'Đã gửi.';kq.classList.toggle('loi',!!j.error);return j}
  HM.dangKy({ten:'ke-toan',nhan:'Kế toán và ngân hàng',nhom:'Điều hành',tu:'so sach quy ngan hang ke toan kiem ket',
    mount(noi,a){api=a;mo='';w=document.createElement('div');w.className='m-ke-toan';
      w.innerHTML='<p class="hm-mo">Máy chủ chỉ canh sống chết và đếm việc đang chờ; sổ sách nằm trên hệ thống kế toán riêng. Trang không hiện số tiền hay tên người.</p>'
        +'<div class="kt-ds"></div><div class="kt-o"></div><p class="kt-kq" role="status" aria-live="polite"></p>';
      noi.append(w);
      w.addEventListener('click',e=>{if(e.target.closest('[data-kt-thoi]')){mo='';veHoi();return}
        const b=e.target.closest('button[data-kt-lenh]');if(!b)return;
        const p=((api.trang()||{}).phong||[]).find(x=>x.ma===b.dataset.ktMa),l=p&&(p.lenh||[]).find(x=>x.ma===b.dataset.ktLenh);if(!l)return;
        if(l.hoi){mo=mo===p.ma+'/'+l.ma?'':p.ma+'/'+l.ma;veHoi(p,mo?l:null);return}
        b.disabled=true;gui(p.ma,l.ma).then(()=>{b.disabled=false})});
      w.addEventListener('submit',e=>{const f=e.target.closest('.kt-hoi');if(!f)return;e.preventDefault();const n=f.querySelector('[type=submit]');if(n.disabled)return;
        const v=f.querySelector('#kt-gt').value.trim();if(!v)return;n.disabled=true;     /* một lần bấm một lệnh: Enter hai lần không ghi hai lần kiểm két */
        gui(f.dataset.ktMa,f.dataset.ktLenh,v).then(j=>{n.disabled=false;if(w&&j&&!j.error){mo='';veHoi()}})});
      w.addEventListener('keydown',e=>{if(e.key==='Escape'&&/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)){e.preventDefault();e.target.blur()}});   /* Esc trong ô nhập chỉ rời ô, không đóng màn mất chữ đang gõ */
      bo=api.nghe(ve)},
    unmount(){if(bo)bo();bo=null;w=null;api=null}
  });
})();
