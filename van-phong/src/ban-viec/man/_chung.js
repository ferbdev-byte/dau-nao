/* ================= man/_chung.js: cách đọc /api/state dùng chung cho các màn của Bàn Việc (B45) =================
   Một nguồn cho mỗi con số: trang chính, màn Việc của tôi, màn Tìm đều gọi các hàm ở đây. Không gọi máy, không dựng HTML. */
HM.bv={
  /* việc được giao: đang chờ, trợ lý đang làm, đã xong. /api/state chỉ gửi đoạn đầu danh sách, tổng nằm ở .so */
  viec(t){const v=t.viec||{},n=k=>{const o=v[k]||{},d=(o.ds||[]).length;return typeof o.so==='number'&&o.so>d?o.so:d},ds=k=>((v[k]||{}).ds||[]).filter(x=>x&&x.ten);
    const cho=n('cho'),lam=n('lam');return{cho,lam,xong:n('xong'),mo:cho+lam,dsCho:ds('cho'),dsLam:ds('lam'),dsXong:ds('xong')}},
  /* tên việc cho người đọc: phiếu chỉ có gạch ngang thì gọi là việc chưa đặt tên */
  tenViec:x=>{const s=String((x&&x.ten)||'').trim();return/^[-\s]*$/.test(s)?'Việc chưa đặt tên':s},
  /* mọi file của bàn trên Drive mà máy chủ đã kể: [{ma, ten, o: lam|cho|xong|duyet, tu}] */
  tep(t){const h=t.ho_so||{},ra=[],co={},them=(f,o)=>{if(f&&f.ma&&!co[f.ma]){co[f.ma]=1;ra.push({ma:f.ma,ten:String(f.ten||''),o:o||f.o||'',tu:f.tu||0})}};
    (h.ho||[]).forEach(x=>(x.tep||[]).forEach(f=>them(f)));(h.le||[]).forEach(f=>them(f));
    (h.ho||[]).forEach(x=>(x.duyet||[]).forEach(f=>them(f,'duyet')));(h.ke||[]).forEach(f=>them(f,'duyet'));return ra},
  NGAN:{lam:'Đang làm',cho:'Chờ duyệt',xong:'Đã xong',duyet:'Đã duyệt'},
  NHAC:{cho:'chờ duyệt đã hơn 3 ngày. Nhắc người duyệt giúp em.',ten:'tên file chưa đúng cách đặt tên. Đổi tên lại giúp em.',ngan:'đang nằm ngoài ba thư mục Đang làm, Chờ duyệt, Đã xong. Kéo vào đúng thư mục giúp em.'},
  /* Cần bạn làm: chỉ việc người dùng phải tự làm, tối đa n dòng; mỗi dòng {cau, nut, den (màn) hay tep (mã file mở trên Drive)} */
  canLam(t,n){const ra=[],B=HM.bv,tep=B.tep(t),v=B.viec(t);
    (t.van_de||[]).forEach(x=>{if(x&&x.text)ra.push({cau:String(x.text),nut:'Xem cách làm',den:'may-nay'})});
    (((t.ho_so||{}).nhac)||[]).forEach(x=>{const f=tep.find(y=>y.ma===x.ma);if(B.NHAC[x.loai])ra.push({cau:(f&&f.ten?f.ten:'Một file trên Drive')+': '+B.NHAC[x.loai],nut:'Mở file',tep:x.ma})});
    const moi=v.dsXong.find(x=>x.ket_qua&&x.luc&&Date.now()/1000-x.luc<86400);
    if(moi)ra.push({cau:'Trợ lý đã làm xong: '+B.tenViec(moi),nut:'Xem kết quả',den:'viec'});
    return ra.slice(0,n||3)},
  /* chữ để so khi tìm: bỏ dấu, chữ thường, gạch ngang gạch dưới dấu chấm như dấu cách */
  kd:s=>String(s==null?'':s).normalize('NFD').replace(/[̀-ͯ]/g,'').replace(/[đĐ]/g,'d').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim(),
  /* câu gõ có khớp tên file không: gõ như nói cũng ra. Tên tắt quen dùng (HD, BG, PC) khớp chữ viết đủ; từ đệm của câu hỏi thì bỏ qua;
     mọi từ còn lại phải có trong tên. Câu chỉ toàn từ đệm thì không khớp gì. */
  khop(q,ten){const B=HM.bv,t=' '+B.kd(ten)+' ';let c=' '+B.kd(q)+' ',co=false;
    [['hop dong','hd'],['bao gia','bg'],['phieu can','pc']].forEach(x=>{if(c.indexOf(' '+x[0]+' ')>=0&&t.indexOf(' '+x[1])>=0){c=c.replace(' '+x[0]+' ',' ');co=true}});
    const tu=c.split(' ').filter(w=>w&&!/^(o|dau|thang|nam|ngay|cua|la|nao|tim|file|giay|to|tai|lieu|cho|toi|lay|xem|co|khong|voi|cai|nam o)$/.test(w));
    return(co||tu.length>0)&&tu.every(w=>t.indexOf(w)>=0)},
  /* cảnh bản đồ của một màn (trang chính, màn Chuẩn bị máy): một vòng vẽ chừng 30 khung/giây bằng bộ vẽ dùng chung HM.cd. Đứng yên (một khung
     tĩnh) khi cửa sổ ẩn, khi người dùng đã tắt hiệu ứng, khi nghi() đúng. k: {W, H, CX, CY} của khung vẽ. goc.dataset.chuyenDong: chay | dung. */
  canh(goc,D,k,nghi){let id=0,luc=0;const hat=()=>goc.querySelector('#bd-hat,.bd-hat'),yen=()=>(nghi&&nghi())||document.hidden||!HM.cd.bat();
    const vong=t=>{id=0;if(!goc.isConnected)return;if(yen()||!goc.offsetParent){goc.dataset.chuyenDong='dung';return}
      if(t-luc>=33){luc=t;HM.cd.tho(D,t,k.CX,k.CY);HM.cd.veHat(D,hat(),t,k.W,k.H,k.CX,k.CY)}id=requestAnimationFrame(vong)};
    return{chay(){if(id||!goc.isConnected)return;goc.firstElementChild.classList.toggle('bat-tay',HM.cd.bat());
        if(yen()){HM.cd.veHat(D,hat(),0,k.W,k.H,k.CX,k.CY);goc.dataset.chuyenDong='dung';return}
        goc.dataset.chuyenDong='chay';id=requestAnimationFrame(vong)},
      huy(){if(id)cancelAnimationFrame(id);id=0}}},
  /* dòng chữ dưới mỗi nút là HTML (chữ 16 px dù đồ thị co giãn): đặt theo toạ độ nút mỗi khi khung đổi cỡ. vt(i) trả {x, y} trong khung vẽ */
  datNhan(goc,k,vt){const z=goc&&goc.querySelector('.bd-zoom');if(!z||!z.clientWidth)return;const K=HM.cd.vua(z.clientWidth,z.clientHeight,k.W,k.H);
    z.querySelectorAll('.m-chinh-nhan').forEach(e=>{const p=vt(+e.dataset.i);e.style.left=(K.ox+p.x*K.k).toFixed(1)+'px';e.style.top=(K.oy+p.y*K.k).toFixed(1)+'px'})}
};
