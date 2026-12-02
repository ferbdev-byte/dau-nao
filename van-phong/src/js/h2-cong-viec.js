/* ================= B38-2 nhóm A: Giao việc, Cần để ý, Tài liệu (kho và sổ lấy), AI tài liệu theo DNA =================
   Chỉ chạy khi giao diện máy chủ mới bật (HOST_MOI ở du-lieu.js). Không vẽ lại, không gọi máy chủ: gắn lớp DNA lên bốn màn (kiểu ở css/h2-cong-viec.css),
   thêm lối mở bốn màn vào bảng lệnh Ctrl K (window.palMan, vong-lap.js), giấu nút trên bản đồ khi màn đích đang ẩn (chưa đăng nhập quản trị),
   số đếm đầu cột đếm lên khi đổi, dòng mới trong danh sách mờ dần vào từ trên. Mã cũ của các màn giữ nguyên nên mọi chức năng trong bảng kê còn đủ. */
const H2A_MAN=[['viec','Giao việc','Viết việc, giao qua quản lý hay giao một người; xem việc chờ nhận, đang làm, đã xong'],
  ['ops','Cần để ý','Sự cố, máy mới chờ xác minh, tài liệu chờ duyệt và mọi việc cần anh xem'],
  ['khotl','Tài liệu','Tìm trong kho tài liệu, xem theo loại, xem ai lấy tài liệu nào'],
  ['aitl','AI tài liệu','Hỏi, so sánh, đối chiếu phiên bản tài liệu Drive được phép đọc']];
if(HOST_MOI&&!(live&&LIVE.tram)){
  /* máy yếu (≤ 2 nhân, ?giam=1, cùng cách bdNhe ở ban-do.js) thì bốn màn đứng yên; người dùng xin bớt chuyển động thì CSS tự dừng */
  const giam=matchMedia('(prefers-reduced-motion: reduce)'),yeu=(navigator.hardwareConcurrency||4)<=2||/[?&]giam=1/.test(location.search),nhe=()=>yeu||giam.matches;
  H2A_MAN.forEach(m=>{const el=$(m[0]);if(el)el.classList.add('dna','h2a',...(yeu?['h2a-nhe']:[]))});
  /* Ctrl K: mở từng màn (màn đang ẩn vì chưa đăng nhập quản trị thì không hiện trong bảng lệnh) */
  (window.palMan=window.palMan||[]).push(L=>H2A_MAN.forEach(m=>{if($(m[0])&&!$(m[0]).hidden&&window.moThe)L.push({t:'Mở '+m[1],s:m[2],run:()=>moThe(m[0])})}),
    L=>{if($('khotl')&&!$('khotl').hidden&&window.moThe)L.push({t:'Xem ai lấy tài liệu nào',s:'Sổ lấy tài liệu: lọc theo bàn, ngày, tên tệp',run:()=>{moThe('khotl');const d=$('sl');if(d){d.open=true;d.scrollIntoView({block:'start'});$('sl-ban').focus()}}})});
  /* nút trên bản đồ trỏ tới màn đang ẩn thì ẩn theo, không để nút bấm không ăn */
  const bdNut=()=>document.querySelectorAll('#bd [data-mo-the],#bd [data-bd-the]').forEach(b=>{const t=$(b.dataset.moThe||b.dataset.bdThe);if(t&&H2A_MAN.some(m=>m[0]===t.id)&&b.hidden!==t.hidden)b.hidden=t.hidden});
  {const mo=new MutationObserver(bdNut);H2A_MAN.forEach(m=>{if($(m[0]))mo.observe($(m[0]),{attributes:true,attributeFilter:['hidden']})});bdNut()}
  /* số đếm đầu cột đếm lên: chữ thật của ô luôn là số mã cũ ghi (máy đọc màn hình và mã cũ đọc đúng); số chạy từ số trước tới số đó trong 0,6 giây
     chỉ vẽ ở lớp phủ ::after (data-dem), xong thì bỏ lớp phủ */
  ['n-cho','n-lam','n-xong'].forEach(id=>{const el=$(id);if(!el)return;let hien=+el.textContent||0,raf=0,het=0;
    new MutationObserver(()=>{const v=Number(el.textContent);if(el.textContent===''||!isFinite(v)||v===hien)return;const tu=hien,t0=performance.now();hien=v;cancelAnimationFrame(raf);clearTimeout(het);
      if(nhe()||document.hidden){el.classList.remove('h2a-dem');return}
      el.classList.add('h2a-dem');het=setTimeout(()=>{cancelAnimationFrame(raf);el.classList.remove('h2a-dem')},700);   /* khung hình bị dừng (cửa sổ ẩn giữa chừng) thì vẫn bỏ lớp phủ, không để số cũ */
      const b=now=>{const k=Math.min(1,(now-t0)/600);el.dataset.dem=Math.round(tu+(v-tu)*(1-Math.pow(1-k,3)));if(k<1)raf=requestAnimationFrame(b);else el.classList.remove('h2a-dem')};b(t0)})
      .observe(el,{childList:true,characterData:true,subtree:true})});
  /* dòng mới trong danh sách: lần đầu chỉ ghi nhớ, sau đó dòng chưa thấy mang lớp h2a-moi (mờ dần vào) */
  ['watch','tl-ds','sl-ds','ai-ds'].forEach(id=>{const ul=$(id);if(!ul)return;let da=null;
    const khoa=li=>li.dataset.pv||li.dataset.ma||li.textContent.slice(0,120);
    const xem=()=>{const ds=[...ul.children].filter(li=>li.tagName==='LI'&&!li.classList.contains('none'));
      if(da)ds.forEach(li=>{if(!da.has(khoa(li))&&!nhe())li.classList.add('h2a-moi')});
      if(!da||da.size>600)da=new Set();ds.forEach(li=>da.add(khoa(li)))};   /* cộng dồn: lọc rồi bỏ lọc thì dòng cũ hiện lại không mờ dần vào lần nữa */
    xem();new MutationObserver(xem).observe(ul,{childList:true})});
}
