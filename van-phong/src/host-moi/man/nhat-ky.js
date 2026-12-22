/* ================= host-moi/man/nhat-ky.js: màn Nhật ký (nhóm C) =================
   Mọi sự kiện máy chủ gom từ lúc mở trang (HM.api.suKien), mới trên cũ dưới, dạng nhật ký chữ đơn cách của DNA.
   Lọc theo loại (chip) và theo chữ (không cần dấu). Chỉ đọc: màn này không gửi lệnh nào. */
const NK_LOAI={sys:'Hệ thống',update:'Cập nhật',plan:'Kế hoạch',manager:'Quản lý',ask:'Hỏi đáp',hub:'Đầu não',brain_on:'Đầu não',device:'Máy nhân viên',doc:'Tài liệu',
  skill:'Kỹ năng',model:'Trợ lý',claude:'Claude',lay_lai:'Lấy lại',drive_chia:'Drive',phuc_hoi:'Phục hồi',remind:'Nhắc việc',duyet:'Duyệt',cookie:'Tên nhạy cảm',
  chong_pha:'Chống phá',bulk:'Hàng loạt',xoa_nhieu:'Xoá nhiều',act:'Lệnh',phong:'Phòng ban',me:'Người điều hành',
  file_add:'Kho',file_mod:'Kho',file_del:'Kho',file_new:'Kho',an_giang:'An Giang',kenh_ban:'Kênh bàn',task:'Giao việc',standup:'Giao ban'};
const nkBo=s=>String(s).normalize('NFD').replace(/[̀-ͯ]/g,'').replace(/đ/g,'d').replace(/Đ/g,'D').toLowerCase();
/* tên hiện ở cột "ai": phòng ban hay toà lấy tên từ trạng thái (không viết cứng), loại khác theo bảng trên */
function nkAi(e,s){const ma=e.phong||e.kind,p=(s.toa||[]).concat(s.phong||[]).find(x=>x.ma===ma);return p?p.ten:NK_LOAI[e.kind]||e.kind||'Máy chủ'}
HM.dangKy({ten:'nhat-ky',nhan:'Nhật ký',nhom:'Điều hành',tu:'nhat ky su kien lich su hoat dong log',
  mount(goc,api){
    const st={loai:'',q:'',thay:0},ac=this.ac=new AbortController();
    goc.innerHTML='<div class="m-c m-nhat-ky"><header class="m-dau"><h3>Nhật ký</h3><p>Mọi việc máy chủ ghi lại từ lúc mở trang này, mới nhất ở trên. Chỉ để xem, không thao tác gì.</p></header>'
      +'<div data-so></div><div class="m-hang">'+HM.ui.o({id:'nk-tim',nhan:'Tìm trong nhật ký',kieu:'search',goiY:'Gõ chữ cần tìm, không cần dấu'})+'</div>'
      +'<div class="m-chip" data-loc role="group" aria-label="Lọc theo loại"></div><section class="dna-the" data-ds></section></div>';
    const q=k=>goc.querySelector('[data-'+k+']');
    const ve=()=>{const s=api.trang();if(!s)return;const ev=api.suKien(),bay=Date.now()/1000,dem={};let gio=0,moiNhat=0;
      ev.forEach(e=>{dem[e.kind]=(dem[e.kind]||0)+1;if(bay-e.t<3600)gio++;if(e.id>moiNhat)moiNhat=e.id});
      HM.dat(q('so'),'<div class="m-so">'+HM.ui.so('Sự kiện đã gom',String(ev.length),'từ lúc mở trang','so')+HM.ui.so('Trong một giờ qua',String(gio),'','lich')
        +HM.ui.so('Loại việc',String(Object.keys(dem).length),'','viec')+HM.ui.so('Mới nhất',ev.length?HM.gio(ev[ev.length-1].t):'chưa có',ev.length?HM.truoc(ev[ev.length-1].t):'','chuong')+'</div>');
      const loai=Object.keys(dem).sort((a,b)=>dem[b]-dem[a]);if(st.loai&&!dem[st.loai])st.loai='';
      HM.dat(q('loc'),[['','Tất cả',ev.length]].concat(loai.map(k=>[k,NK_LOAI[k]||nkAi({kind:k},s),dem[k]])).map(([k,ten,n])=>
        HM.ui.chip({ten,phu:String(n),dang:st.loai===k,khoa:'nk-'+(k||'tat'),du:{loai:k}}).replace('<button ','<button aria-pressed="'+(st.loai===k)+'" ')).join(''));
      const tu=nkBo(st.q.trim()),ds=[];
      for(let i=ev.length-1;i>=0&&ds.length<200;i--){const e=ev[i],ai=nkAi(e,s);if(st.loai&&e.kind!==st.loai)continue;if(tu&&nkBo(ai+' '+e.text).indexOf(tu)<0)continue;
        ds.push({t:e.t,ai,viec:e.text,moi:st.thay>0&&e.id>st.thay&&!HM.botCD.matches})}
      HM.dat(q('ds'),HM.ui.nhatKy(ds,ev.length?'Không có dòng nào khớp. Bỏ bớt bộ lọc.':'Chưa có sự kiện nào từ lúc mở trang. Máy chủ ghi gì mới thì hiện ở đây ngay.'));
      st.thay=Math.max(st.thay,moiNhat)};
    goc.addEventListener('click',e=>{const b=e.target.closest('[data-loai]');if(b){st.loai=b.dataset.loai;ve()}},{signal:ac.signal});
    goc.addEventListener('input',e=>{if(e.target.id==='nk-tim'){st.q=e.target.value;ve()}},{signal:ac.signal});
    this.bo=api.nghe(ve);
  },
  unmount(){this.bo&&this.bo();this.ac&&this.ac.abort()}
});
