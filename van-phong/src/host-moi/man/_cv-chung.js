/* ================= App Host mới (B38-3), nhóm màn Công việc: phần dùng chung của bốn màn Giao việc, Cần để ý, Tài liệu, AI tài liệu =================
   Ghép sau ui.js, api.js, vo.js (tên bắt đầu bằng _ để đứng trước bốn màn trong man/*.js). Màn đăng ký bằng HM.dangKy (hợp đồng ở host-moi/README.md).
   Bốn màn dựng phần tử bằng h() thay vì chuỗi HM.ui: màn có ô đang gõ (góp ý, ô nhập ở Cần để ý, sửa tên tài liệu) nên chỉ thay đúng phần đổi, không ghi đè cả khung.
   Mọi chữ lấy từ máy chủ hay tài liệu đi qua textContent (hàm h), không dựng HTML từ chuỗi. */
(function(){
'use strict';
const CV=window.HM_CV={};
/* h('div.lop1.lop2', {thuộc tính}, con...) -> phần tử; con là chuỗi (thành chữ), phần tử, mảng, hay null */
CV.h=function(the,tt,...con){
  const [ten,...lop]=the.split('.'),e=document.createElement(ten||'div');if(lop.length)e.className=lop.join(' ');
  if(tt&&(typeof tt!=='object'||tt instanceof Node||Array.isArray(tt))){con.unshift(tt);tt=null}
  /* chỉ hàm mới thành sự kiện; thuộc tính on... dạng chữ bị bỏ; gán thẳng thuộc tính chỉ với số và đúng sai (dữ liệu không bao giờ thành HTML) */
  for(const k in tt||{}){const v=tt[k];if(v==null||v===false)continue;
    if(typeof v==='function'){if(/^on[a-z]/.test(k))e.addEventListener(k.slice(2),v);continue}
    if(/^on/i.test(k))continue;
    if(k==='dataset'&&typeof v==='object')Object.assign(e.dataset,v);
    else if(typeof v==='boolean'||typeof v==='number'){if(k in e)e[k]=v;else e.setAttribute(k,v===true?'':String(v))}
    else if(typeof v==='string')e.setAttribute(k,v)}
  const them=c=>{if(c==null||c===false)return;if(Array.isArray(c))c.forEach(them);else e.append(c instanceof Node?c:document.createTextNode(String(c)))};
  con.forEach(them);return e};
CV.p2=n=>String(n).padStart(2,'0');
CV.ngan=(s,n)=>{s=String(s||'');return s.length>n?s.slice(0,n-1)+'…':s};
CV.norm=s=>String(s||'').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g,'').replace(/đ/g,'d').trim();
CV.truoc=t=>{const s=Date.now()/1000-t;return s<90?'vừa xong':s<3600?Math.round(s/60)+' phút trước':s<86400?Math.round(s/3600)+' giờ trước':Math.round(s/86400)+' ngày trước'};
CV.gio=t=>{const d=new Date(t*1000);return CV.p2(d.getHours())+':'+CV.p2(d.getMinutes())};
/* bộ chuyển api của vỏ (HM.api): lam() báo kết quả ở dòng trạng thái của màn (.cv-bao trong goc) như thông báo nổi của trang cũ */
CV.api=function(api,goc){
  const bao=(chu,loi)=>{const e=goc.querySelector('.cv-bao');if(!e||!chu)return;e.textContent=chu;e.classList.toggle('cv-xau',!!loi);e.hidden=false;
    clearTimeout(e.__h);e.__h=setTimeout(()=>{e.hidden=true},loi?9000:5000)};
  return{trangThai:()=>api.trang()||{},co:()=>!!api.trang(),nghe:fn=>api.nghe(fn),goi:(u,b)=>api.goi(u,b),bao,
    hoi:b=>api.lam(b),   /* lệnh /api/act trả dữ liệu (doc_tim): không báo ở dòng trạng thái */
    /* báo kết quả chỉ khi màn gửi lệnh vẫn đang mở (khung goc dùng chung cho mọi màn; mở màn mới là thay phần tử đầu) */
    lam:async b=>{const dang=goc.firstElementChild,j=await api.lam(b);if(goc.firstElementChild===dang)bao(j.msg||j.error||'Máy chủ không trả lời.',!!j.error);return j}}};
CV.cuon=el=>el.scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth',block:'nearest'});
CV.mo=(dh,ten,ts)=>{if(dh&&dh.mo)dh.mo(ten,ts)};
/* đầu màn: dòng phụ, số đếm bên phải, dòng trạng thái của lệnh vừa gửi (tên màn đã có ở khung của vỏ) */
CV.dau=(phu,so)=>CV.h('header.cv-dau',CV.h('i.dna-cham',{'aria-hidden':'true'}),phu?CV.h('p',phu):null,so||null,CV.h('p.cv-bao',{role:'status',hidden:true}));
/* bảng và biểu đồ trong kết quả (máy chủ đã kiểm dữ liệu, trang chỉ dựng từ dữ liệu), cùng nghĩa hienKhoi của trang cũ */
const moHien=new Set();
CV.hien=function(hs,ma){
  if(!hs||!hs.length)return null;const h=CV.h,so=v=>Number(v).toLocaleString('vi-VN',{maximumFractionDigits:2});
  const mot=x=>{if(x.kieu==='bang')return h('div.cv-hb',x.ten?h('b',x.ten):null,h('div.cv-cuon',h('table.dna-bang',h('thead',h('tr',x.cot.map(c=>h('th',{scope:'col'},c)))),h('tbody',x.dong.map(r=>h('tr',r.map(c=>h('td',c))))))));
    const mx=Math.max.apply(null,x.so.map(Math.abs))||1;
    return h('div.cv-hb',x.ten?h('b',x.ten):null,h('dl.cv-cot',x.nhan.map((n,i)=>[h('dt',n),h('dd'+(x.so[i]<0?'.am':''),h('i',{style:'width:'+Math.max(1,Math.round(Math.abs(x.so[i])/mx*100))+'%'}),h('span',so(x.so[i])))])))};
  const co=k=>hs.some(x=>x.kieu===k),d=h('details.cv-hien',{open:moHien.has(ma)},h('summary',co('bang')&&co('cot')?'Xem bảng và biểu đồ':co('bang')?'Xem bảng':'Xem biểu đồ'),hs.map(mot));
  d.addEventListener('toggle',()=>{if(d.open)moHien.add(ma);else moHien.delete(ma)});return d};
CV.boKhoi=s=>String(s||'').replace(/```[ \t]*(bang|bieu-do|bảng|biểu đồ)[\s\S]*?```/gi,' ');
/* số đếm lên khi đổi (0,6 giây); bớt chuyển động thì đặt thẳng. Chữ thật luôn về số cuối */
CV.dem=function(el,v){const cu=+el.dataset.v||0;el.dataset.v=v;
  if(cu===v||matchMedia('(prefers-reduced-motion: reduce)').matches||document.hidden){el.textContent=v;return}
  const t0=performance.now(),b=now=>{if(+el.dataset.v!==v)return;const k=Math.min(1,(now-t0)/600);el.textContent=Math.round(cu+(v-cu)*(1-Math.pow(1-k,3)));if(k<1)requestAnimationFrame(b)};
  requestAnimationFrame(b);setTimeout(()=>{if(+el.dataset.v===v)el.textContent=v},700)};
/* danh sách có dòng mới: dòng chưa thấy mang lớp cv-moi (mờ dần vào từ trên) */
CV.dongMoi=function(){let da=null;return(ds,khoa)=>{if(da)ds.forEach(li=>{if(!da.has(khoa(li)))li.classList.add('cv-moi')});if(!da||da.size>600)da=new Set();ds.forEach(li=>da.add(khoa(li)))}};
CV.dang=man=>HM.dangKy(man);
})();
