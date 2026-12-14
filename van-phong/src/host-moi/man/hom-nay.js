/* ================= host-moi/man/hom-nay.js: màn Hôm nay (B106) =================
   Mở app là thấy các việc chủ cần bấm hôm nay, chia năm nhóm: khách mới hỏi, chờ duyệt, sắp đăng, lỗi cần xử lý, việc văn phòng tới hạn.
   Nguồn, đều từ /api/state: s.hom_nay (việc mỗi phòng tự khai, chỉ số đếm và giờ), s.watch (mục Cần để ý: nặng thành lỗi, có nút thành chờ duyệt),
   s.lich (việc định kỳ chạy trong hôm nay). Mỗi việc đúng một nút: chạy lệnh máy chủ soạn sẵn hay mở màn xử lý. Việc xong thì máy chủ không trả
   nữa và màn tự bỏ ở lượt trạng thái kế (2 giây).
   Xếp hạng (chủ duyệt 14/12/2026): một danh sách, việc nên làm trước lên đầu. Khách đang chờ trước hết, chờ lâu hơn xếp trước (trả lời khách càng
   sớm càng dễ chốt); rồi lỗi (mục nặng trước), chờ duyệt, việc văn phòng tới hạn, bài sắp đăng. Máy chủ không tự gửi gì: nút chỉ mở chỗ đã soạn sẵn. */
(()=>{
  let w=null,api=null,bo=null,khoa='',V=[];
  const E=HM.esc;
  const NHOM=[['khach','Khách mới hỏi'],['duyet','Chờ duyệt'],['dang','Sắp đăng'],['loi','Lỗi cần xử lý'],['han','Việc văn phòng tới hạn']];
  const TRONG={khach:400,loi:300,duyet:200,han:150,dang:100},TEN=Object.fromEntries(NHOM);
  /* điểm xếp hạng: nhóm, mục nặng, mỗi 10 phút khách chờ thêm 1 điểm (tối đa 99, chừng 16 giờ: không vượt nhóm trên) */
  const diem=(x,now)=>TRONG[x.nhom]+(x.cao?50:0)+(x.luc&&now>x.luc?Math.min(99,(now-x.luc)/600):0);
  const cho=(x,now)=>{if(!x.luc||now<=x.luc)return '';const p=Math.floor((now-x.luc)/60);
    return 'đã chờ '+(p<60?p+' phút':p<1440?Math.floor(p/60)+' giờ':Math.floor(p/1440)+' ngày')};

  /* mục Cần để ý thành việc hôm nay: ghi nhận (thap) không vào; mục trùng việc phòng đã khai thì bỏ; cần gõ chữ thì mở màn Cần để ý */
  function tuWatch(s,co){const ban=new Set((s.staff||[]).map(u=>u.name));
    return (s.watch||[]).filter(x=>x.muc!=='thap'&&!co.has(x.ma)).map(x=>{
      const go=x.nhap!=null,nut=!go&&x.do?{do:x.do,nut:x.nut||'Làm'}:!go&&x.kh?{man:'giao-viec',tham:'kh',nut:'Xem kế hoạch'}
        :!go&&x.ai&&ban.has(x.ai)?{man:'ban-lam-viec',tham:x.ai,nut:'Xem bàn '+x.ai}:{man:'can-de-y',nut:go?'Mở để trả lời':'Xem cách xử lý'};
      return Object.assign({nhom:x.muc==='cao'?'loi':x.do||x.kh||go?'duyet':'loi',cao:x.muc==='cao',ma:'w-'+x.ma,text:x.text,phong:''},nut)})}

  function viec(s){const hn=(s.hom_nay||[]).filter(x=>NHOM.some(n=>n[0]===x.nhom)),co=new Set(hn.map(x=>x.ma));
    const lich=(s.lich||[]).filter(l=>l.bat&&/hôm nay|trong phút tới/.test(l.toi||'')).map(l=>({nhom:'han',ma:'lich-'+l.id,
      text:'Việc định kỳ “'+l.ten+'” chạy '+l.toi.replace(/ \d\d\/\d\d$/,''),phong:'',man:'dinh-ky',nut:'Xem lịch'}));
    const now=s.now||Date.now()/1000;
    return hn.concat(tuWatch(s,co),lich).map((x,i)=>[x,diem(x,now),i]).sort((a,b)=>b[1]-a[1]||a[2]-b[2]).map(p=>p[0])}

  function mot(x,i,now){const nut=x.do?HM.ui.nut(x.nut,{loai:'chinh',du:{hn:i}})
      :'<a class="dna-nut hm-nut-chinh" href="#/man/'+E(x.man)+(x.tham?'/'+encodeURIComponent(x.tham):'')+'">'+E(x.nut)+'</a>';
    const phu=[TEN[x.nhom],x.phong,cho(x,now)].filter(Boolean).join(' · ');
    return '<li class="hn-viec hn-'+E(x.nhom)+(i?'':' hn-dau')+'" data-ma="'+E(x.ma)+'"><p>'+(i?'':'<b class="hn-truoc">Làm trước</b>')+E(x.text)
      +'<small class="hm-mo">'+E(phu)+'</small></p>'+nut+'</li>'}

  function ve(s){if(!w||!s)return;const ds=viec(s),k=JSON.stringify(ds);if(k===khoa)return;khoa=k;V=ds;
    HM.dat(w.querySelector('.hn-dem'),E(ds.length?ds.length+' việc cần bấm':'Không có việc cần bấm'));
    const now=s.now||Date.now()/1000,dem=NHOM.map(n=>[n[1],ds.filter(x=>x.nhom===n[0]).length]).filter(n=>n[1]);
    HM.dat(w.querySelector('.hn-ds'),ds.length?HM.ui.the({tieu:'Làm theo thứ tự này',phai:dem.map(n=>n[1]+' '+n[0].toLowerCase()).join(' · '),lop:'hn-the',
        phu:'Khách đang chờ xếp đầu, chờ lâu hơn xếp trước. Máy chủ không tự gửi gì: nút mở chỗ đã soạn sẵn để anh xem rồi gửi.',
        noi:'<ol class="hn-ul">'+ds.map((x,i)=>mot(x,i,now)).join('')+'</ol>'})
      :HM.ui.rong('Hôm nay chưa có việc nào cần bấm. Việc mới sẽ tự hiện ở đây.'))}

  async function bam(e){const b=e.target.closest('[data-hn]');if(!b||!w)return;const x=V[+b.dataset.hn];if(!x||!x.do)return;
    b.disabled=true;const j=await api.lam(x.do);if(!w)return;
    HM.dat(w.querySelector('.hn-tt'),E(j.error||j.msg||'Đã làm.'));if(j.error)b.disabled=false}

  HM.dangKy({ten:'hom-nay',nhan:'Hôm nay',nhom:'Điều hành',tu:'hom nay viec can bam khach moi cho duyet sap dang loi viec den han',
    mount(noi,a){api=a;khoa='';w=document.createElement('div');w.className='m-c m-hom-nay';
      w.innerHTML='<header class="m-dau"><i class="dna-cham" aria-hidden="true"></i><h3>Hôm nay</h3><span class="hn-dem"></span>'
        +'<a class="dna-nut" href="#/man/can-de-y">Cần để ý</a><p class="hn-tt" role="status"></p></header><div class="hn-ds" aria-live="polite"></div>';
      w.addEventListener('click',bam);noi.append(w);bo=api.nghe(ve)},
    unmount(){if(bo)bo();bo=null;w=null;V=[]}
  });
})();
