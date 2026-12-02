/* ================= B38-2 nhóm B: Tổng quan, Báo cáo điều hành, An Giang theo DNA (kiểu ở css/h2-dieu-hanh.css) =================
   Chỉ khi máy chủ dùng giao diện mới (cờ GIAO_DIEN_HOST_MOI hay ?ban-do=1), không đụng Bàn Việc. Giữ nguyên mọi id, nút, hàm của ba màn:
   gắn lớp DNA, đưa tên công ty lên đầu Tổng quan, để sân 3D ở trang Sơ đồ văn phòng (Tổng quan không còn giữ nó: không vẽ khi không ai thấy),
   số lớn đếm lên khi đổi giá trị, khối Số liệu của bản đồ có nút mở ba màn. Chạy trước trang.js để sân 3D không gắn vào Tổng quan. */
const H2B=HOST_MOI&&!(live&&LIVE.tram),H2B_YEN=!!(window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches);
/* số lớn: lần đầu đếm từ 0, sau đó từ số cũ tới số mới trong 0,6 giây; chỉ số nguyên đứng đầu chữ (bỏ qua 1.234, 2,5) */
function h2bDem(hop,chon){if(!hop)return;const cu=[];
  new MutationObserver(()=>hop.querySelectorAll(chon).forEach((el,i)=>{
    const w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT,{acceptNode:n=>/\S/.test(n.nodeValue)?1:3}),t=w.nextNode(),m=t&&/^(\s*)(\d+)(?![\d.,])([\s\S]*)$/.exec(t.nodeValue);      /* chữ đầu tiên của ô, kể cả nằm trong thẻ con */
    if(!m){cu[i]=null;return}
    const moi=+m[2],truoc=cu[i]==null?0:cu[i];cu[i]=moi;if(H2B_YEN||truoc===moi||moi>99999)return;
    const t0=performance.now(),buoc=now=>{if(!t.isConnected)return;const k=Math.max(0,Math.min(1,(now-t0)/600));t.nodeValue=m[1]+Math.round(truoc+(moi-truoc)*(1-Math.pow(1-k,3)))+m[3];if(k<1)requestAnimationFrame(buoc)};
    t.nodeValue=m[1]+truoc+m[3];requestAnimationFrame(buoc);setTimeout(()=>{if(t.isConnected)t.nodeValue=m[1]+moi+m[3]},650)})      /* khung hình bị hoãn (thẻ ẩn, máy bận) vẫn dừng đúng số mới */).observe(hop,{childList:true})}
if(H2B){
  ['tq','bcdh','ag'].forEach(id=>{const p=$(id);if(p)p.classList.add('dna','h2b')});
  const tq=$('tq'),san=tq.querySelector('[data-san]'),ten=tq.querySelector('.hq-ten');
  if(ten){tq.prepend(ten);ten.removeAttribute('aria-hidden')}      /* nay là tên đầu màn, người dùng trình đọc màn hình cũng nghe */
  if(san){san.removeAttribute('data-san');san.hidden=true}
  h2bDem($('tq-kpi'),'.kpi-so');h2bDem($('dh-tq'),'.dh-o b');
  /* Ctrl K: mở từng màn (màn đang ẩn với người này thì không hiện), qua lối chung window.palMan của vong-lap.js */
  (window.palMan=window.palMan||[]).push(L=>[['tq','Tổng quan','Số liệu, dòng việc, trợ lý, hoạt động trực tiếp'],['bcdh','Báo cáo điều hành','Máy chủ tự lập sau mỗi lượt đồng bộ'],['ag','An Giang','Gửi email, chốt hợp đồng với 105 xã']].forEach(m=>{if($(m[0])&&!$(m[0]).hidden&&window.moThe)L.push({t:'Mở '+m[1],s:m[2],run:()=>moThe(m[0])})}));
  /* bản đồ: khối Số liệu mở Tổng quan, Báo cáo điều hành, An Giang (bộ bấm data-bd-the của bản đồ lo việc mở); màn nào đang ẩn với người này thì nút ẩn theo */
  const so=$('bd-so'),hang=document.createElement('div');
  if(so){hang.className='h2b-mo';so.after(hang);
    [['tq','Tổng quan'],['bcdh','Báo cáo điều hành'],['ag','An Giang']].forEach(x=>{const p=$(x[0]);if(!p)return;
      const b=document.createElement('button');b.type='button';b.className='dna-nut';b.dataset.bdThe=x[0];b.textContent=x[1];b.hidden=p.hidden;hang.append(b);
      new MutationObserver(()=>{if(b.hidden!==p.hidden)b.hidden=p.hidden}).observe(p,{attributes:true,attributeFilter:['hidden']})})}
}
