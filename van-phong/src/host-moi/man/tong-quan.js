/* ================= host-moi/man/tong-quan.js: màn Tổng quan (B38-3 nhóm B) =================
   Bản đồ công ty đã là màn chính; màn này gom những gì bản đồ không bày đủ: bốn số liệu chính, trạng thái từng toà và máy chủ,
   trợ lý đang chạy tác vụ, dòng việc, việc đang diễn ra. Chỉ số đo thật từ /api/state, không có con số nào tự đặt ra. */
(()=>{
  let bo=null,w=null,api=null;
  const TT={ready:'ready',wait:'wait',off:'off'};
  const AI_SK=e=>e.kind==='phong'?'Phòng ban':/^file_/.test(e.kind)?'Kho':/^device/.test(e.kind)?'Đồng bộ':e.kind==='backup'?'Sao lưu':e.kind==='report'||e.kind==='remind'?'Báo cáo':e.kind==='cookie'?'Bảo mật':'Máy chủ';
  function ve(s){
    if(!w||!s)return;
    const T=s.tasks||[],dl=T.filter(t=>t.state==='dang-lam'),xong=T.filter(t=>t.state==='xong'),cho=T.length-dl.length-xong.length,
      W=s.watch||[],cao=W.filter(x=>x.muc==='cao').length,vua=W.filter(x=>x.muc==='vua').length,
      NV=s.staff||[],on=NV.filter(u=>(u.devices||[]).some(d=>d.connected)),tl=NV.reduce((a,u)=>a.concat(u.agents||[]),[]),bat=tl.filter(x=>x.active).length,kho=s.kho||{};
    HM.dat(w.querySelector('.tq-so'),HM.ui.so('Sức khoẻ hệ thống',cao?'Cần xử lý':vua?'Cần để ý':'Ổn định',W.length?W.length+' việc ở mục Cần để ý':'Không có việc cần để ý','so')
      +HM.ui.so('Tổng số tệp',(kho.files||0).toLocaleString('vi-VN'),(kho.today?kho.today+' tệp thêm hay sửa hôm nay, ':'')+'đồng bộ '+on.length+'/'+NV.length+' máy','tep','tq-tep')
      +HM.ui.so('Trợ lý đang bật',bat+' / '+tl.length,new Set(dl.map(t=>t.staff+'/'+(t.agent||''))).size+' đang chạy tác vụ','claude')
      +HM.ui.so('Việc đang mở',String(dl.length+cho),dl.length+' đang làm, '+cho+' chờ nhận','viec','tq-viec'));
    const may=!api.mat()&&s.started&&s.now?'Chạy liên tục '+HM.dai(s.now-s.started):'',
      chip=(s.toa||[]).map(p=>HM.ui.chip({ten:p.ten,phu:p.text,tt:TT[p.st]||'off',mau:p.mau,khoa:'tq-'+p.ma,du:{'tq-mo':'phong-ban','tq-tham':p.ma}}))
        .concat(HM.ui.chip({ten:'Máy chủ',phu:may||'Đang chạy',tt:api.mat()?'loi':'ready',icon:'may',khoa:'tq-may'}),
          HM.ui.chip({ten:'Claude',phu:s.brain&&s.brain.cli?(s.brain.busy?'Đang làm việc':'Sẵn sàng'):'Chưa thấy Claude trên máy chủ',tt:s.brain&&s.brain.cli?'ready':'wait',icon:'claude',khoa:'tq-claude'}));
    HM.dat(w.querySelector('.tq-tt'),chip.join(''));
    const tr=w.querySelector('.tq-truc'),mat=api.mat();tr.textContent=mat?'Mất kết nối':'Trực tiếp';tr.classList.toggle('mat',mat);
    HM.dat(w.querySelector('.tq-ag'),HM.ui.nhatKy(dl.map(t=>({t:t.updated||s.now,ai:t.staff+(t.agent?' · '+t.agent:''),viec:t.title,tt:'dang',ttChu:'Đang làm'})),'Chưa có tác vụ nào đang chạy.'));
    HM.dat(w.querySelector('.tq-dong'),HM.ui.so('Chờ nhận',String(cho))+HM.ui.so('Đang làm',String(dl.length))+HM.ui.so('Đã xong',(xong.length>=15?'≥ ':'')+xong.length,xong.length>=15?'máy chủ chỉ gửi 15 việc xong gần nhất':''));
    HM.dat(w.querySelector('.tq-song'),HM.ui.nhatKy(api.suKien().slice(-12).reverse().map(e=>({t:e.t,ai:AI_SK(e),viec:e.text,tt:''})),'Chưa có việc gì từ lúc mở trang.'));
  }
  HM.dangKy({ten:'tong-quan',nhan:'Tổng quan',nhom:'Điều hành',tu:'suc khoe trang thai he thong so lieu dong viec agent',
    mount(noi,a,dh){api=a;w=document.createElement('div');w.className='m-tong-quan';
      const k=(t,lop,them)=>'<section class="dna-the hm-the tq-k" aria-label="'+HM.esc(t)+'"><span class="hm-the-dau"><span class="dna-nhan">'+HM.esc(t)+'</span>'+(them||'')+'</span><div class="'+lop+'"></div></section>';
      w.innerHTML='<div class="tq-so" aria-label="Số liệu chính"></div>'
        +k('Trạng thái hệ thống','tq-tt')+k('Agent đang chạy tác vụ','tq-ag')
        +k('Dòng việc','tq-dong',HM.ui.nut('Giao việc',{du:{'tq-mo':'giao-viec'}})+HM.ui.nut('Cần để ý',{du:{'tq-mo':'can-de-y'}}))
        +k('Đang diễn ra','tq-song','<em class="tq-truc">Trực tiếp</em>');
      noi.append(w);
      w.addEventListener('click',e=>{const b=e.target.closest('[data-tq-mo]');if(b)dh.mo(b.dataset.tqMo,b.dataset.tqTham||'')});
      bo=api.nghe(ve)},
    unmount(){if(bo)bo();bo=null;w=null;api=null}
  });
})();
