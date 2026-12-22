/* ================= host-moi/man/bao-cao-tuan.js: màn Báo cáo tuần (B108) =================
   Một trang cho chủ, máy chủ lập lúc 7 giờ sáng thứ Hai cho tuần trước: video Reel và video tốt nhất, khách hỏi và đã chốt, vị trí từ khoá chính trên Google,
   bài nhóm đã duyệt, bài tuyển dụng, ba việc cho tuần này. Dữ liệu qua lệnh bc_xem của phòng website (thienkhu/bao_cao_tuan.py), giữ 12 tuần.
   Chữ tiêu đề video, từ khoá, đường dẫn là dữ liệu ngoài: mọi chữ qua HM.esc. */
(()=>{
  let w=null,api=null,ds=null,chon=0,loi='';
  const E=HM.esc;
  const lam=lenh=>api.lam({do:'phong',ma:'website',lenh});
  const so=v=>v==null?'chưa có':String(v);
  const tuan=b=>HM.ngay(b.tu)+' tới '+HM.ngay(b.den-1);
  const vt=v=>v==null?'chưa có':String(v).replace('.',',');

  function trang(b){const r=b.reel||{},k=b.khach||{},n=b.nhom;
    const o='<div class="m-so">'+HM.ui.so('Video Reel',String(r.so||0),r.so?(r.co_so+' video có số liệu'):'trên page','so')
      +HM.ui.so('Lượt xem 3 giây',so(r.xem_3s),r.xem_het!=null?'xem hết '+r.xem_het:'','so')
      +HM.ui.so('Khách hỏi',String(k.hoi||0),(k.fb||0)+' bình luận, '+(k.web||0)+' form website','viec')
      +HM.ui.so('Đã chốt',String(k.chot||0),(k.bao_gia||0)+' khách đã báo giá','viec')
      +HM.ui.so('Bài nhóm đã duyệt',n?String(n.duyet):'không duyệt nhóm',n?'từ chối '+n.tu_choi:'','viec')+'</div>';
    const tot=r.tot?HM.ui.the({tieu:'Video tốt nhất',lop:'bt-the',mau:'var(--dna-p2)',
      phu:(r.tot.kieu?'Kiểu '+r.tot.kieu.toLowerCase()+'. ':'')+'Xem 3 giây: '+so(r.tot.xem_3s)+'. Tương tác: '+so(r.tot.tuong_tac)+'.',
      noi:'<p class="bt-tieu">'+E(r.tot.tieu_de||'(không có tiêu đề)')+'</p>'}):'';
    const tk=HM.ui.the({tieu:'Từ khoá chính trên Google',phai:b.gsc?'7 ngày gần nhất':'',lop:'bt-the',mau:'var(--dna-p3)',
      phu:b.gsc?'Vị trí càng nhỏ càng đứng cao. '+b.chua_len+' trên '+b.tong_tu_khoa+' cụm chưa có lượt hiển thị.':'Chưa nối Search Console. Nối ở màn Website & SEO.',
      noi:b.gsc?HM.ui.bang(['Từ khoá','Vị trí','So với 28 ngày','Lượt hiển thị 28 ngày'],(b.tu_khoa||[]).map(x=>[E(x.tu_khoa),E(vt(x.vt)),E(x.xu),E(String(x.hien))]),'Chưa từ khoá nào có lượt hiển thị.')
        /* B214: từ khoá phụ (phế liệu) chỉ để theo dõi hạng, bảng riêng sau từ khoá chính */
        +((b.tu_khoa_phu||[]).length?'<p class="hm-mo">Từ khoá phụ, chỉ theo dõi hạng trang phế liệu:</p>'
          +HM.ui.bang(['Từ khoá','Vị trí','So với 28 ngày','Lượt hiển thị 28 ngày'],b.tu_khoa_phu.map(x=>[E(x.tu_khoa),E(vt(x.vt)),E(x.xu),E(String(x.hien))])):''):''});
    const td=HM.ui.the({tieu:'Tin tuyển dụng',lop:'bt-the',mau:'var(--dna-p4)',
      phu:(b.tuyen_dung||[]).length?'Bài tuyển dụng đang có trên website. Số liệu Google tính 28 ngày, chỉ có khi trang vào nhóm 10 trang nhiều lượt hiển thị.':'Website chưa có bài tuyển dụng.',
      noi:HM.ui.bang(['Trang','Lượt hiển thị','Lượt nhấp'],(b.tuyen_dung||[]).map(x=>[E(x.duong),E(so(x.hien)),E(so(x.nhap))]),'')});
    const dx=HM.ui.the({tieu:'Ba việc cho tuần này',lop:'bt-the',mau:'var(--dna-cho)',
      noi:'<ol class="bt-viec">'+(b.de_xuat||[]).map(x=>'<li>'+E(x)+'</li>').join('')+'</ol>'});
    return dx+o+tot+tk+td}

  function ve(){if(!w)return;const tt=w.querySelector('.bt-tt');
    if(!ds){HM.dat(tt,E(loi||'Đang lấy báo cáo từ máy chủ…'));tt.classList.toggle('loi',!!loi);return}
    const b=ds[chon];
    HM.dat(tt,E(loi||(b?'Tuần '+tuan(b)+'. Lập lúc '+HM.gio(b.luc)+' '+HM.ngay(b.luc)+'.':'Chưa có báo cáo nào. Máy chủ lập báo cáo lúc 7 giờ sáng thứ Hai.')));
    tt.classList.toggle('loi',!!loi);
    HM.dat(w.querySelector('.bt-tuan'),ds.map((x,i)=>HM.ui.chip({ten:'Tuần '+tuan(x),tt:i===chon?'ready':'off',du:{bt:'chon',i}})).join(''));
    HM.dat(w.querySelector('.bt-noi'),b?trang(b):'')}

  async function nap(){const j=await lam('bc_xem');if(!w)return;
    if(j.error)loi=j.error;else{loi='';ds=j.bc||[];chon=Math.min(chon,Math.max(ds.length-1,0))}ve()}

  async function bam(e){const b=e.target.closest('[data-bt]');if(!b||!w)return;
    if(b.dataset.bt==='chon'){chon=+b.dataset.i||0;return ve()}
    b.disabled=true;const j=await lam('bc_lap');if(!w)return;b.disabled=false;chon=0;await nap();
    if(j.error||j.msg)HM.dat(w.querySelector('.bt-tt'),E(j.error||j.msg))}

  HM.dangKy({ten:'bao-cao-tuan',nhan:'Báo cáo tuần',nhom:'Phòng ban',tu:'bao cao tuan thu hai reel video khach hoi chot tu khoa google tuyen dung nhom de xuat',
    mount(noi,a){api=a;w=document.createElement('div');w.className='m-c m-bao-cao-tuan';
      w.innerHTML='<header class="m-dau"><i class="dna-cham" aria-hidden="true"></i><h3>Báo cáo tuần</h3>'
        +HM.ui.nut('Lập lại tuần trước ngay',{du:{bt:'lap'}})+'<p class="bt-tt" role="status"></p><div class="bt-tuan"></div></header>'
        +'<div class="bt-noi"></div>';
      w.addEventListener('click',bam);noi.append(w);nap()},
    unmount(){w=null;ds=null}
  });
})();
