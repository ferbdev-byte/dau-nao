/* ================= App Host mới (B38-3), nhóm màn Công việc: phần dùng chung của bốn màn Giao việc, Cần để ý, Tài liệu, AI tài liệu =================
   Mỗi màn là một module { ten, mount(goc, api, dieuHuong), unmount() } ghi vào window.HM_MAN. Hợp đồng nhóm này dùng (vỏ cung cấp; thiếu thì có dự phòng):
     api.trangThai()      -> bản /api/state mới nhất (hay null khi chưa có)
     api.nghe(fn)         -> gọi fn(state) mỗi lần trạng thái mới về; trả hàm huỷ
     api.goi(url, body)   -> POST JSON lên máy chủ (kèm X-DauNao), trả Promise kết quả JSON; lỗi mạng thành {error}
     api.bao(chu, loi)    -> thông báo nổi của vỏ
     dieuHuong.mo(ten, thamSo) -> mở một màn khác (vd 'ban' với {ten}, 'quan-ly')
   Mọi chữ lấy từ máy chủ hay tài liệu đi qua textContent (hàm h), không dựng HTML từ chuỗi. */
(function(){
'use strict';
const CV=window.HM_CV={};
/* h('div.lop1.lop2', {thuộc tính}, con...) -> phần tử; con là chuỗi (thành chữ), phần tử, mảng, hay null */
CV.h=function(the,tt,...con){
  const [ten,...lop]=the.split('.'),e=document.createElement(ten||'div');if(lop.length)e.className=lop.join(' ');
  if(tt&&(typeof tt!=='object'||tt instanceof Node||Array.isArray(tt))){con.unshift(tt);tt=null}
  for(const k in tt||{}){const v=tt[k];if(v==null||v===false)continue;
    if(k.startsWith('on'))e.addEventListener(k.slice(2),v);else if(k==='dataset')Object.assign(e.dataset,v);
    else if(k in e&&typeof v!=='string')e[k]=v;else e.setAttribute(k,v===true?'':v)}
  const them=c=>{if(c==null||c===false)return;if(Array.isArray(c))c.forEach(them);else e.append(c instanceof Node?c:document.createTextNode(String(c)))};
  con.forEach(them);return e};
CV.p2=n=>String(n).padStart(2,'0');
CV.ngan=(s,n)=>{s=String(s||'');return s.length>n?s.slice(0,n-1)+'…':s};
CV.norm=s=>String(s||'').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g,'').replace(/đ/g,'d').trim();
CV.truoc=t=>{const s=Date.now()/1000-t;return s<90?'vừa xong':s<3600?Math.round(s/60)+' phút trước':s<86400?Math.round(s/3600)+' giờ trước':Math.round(s/86400)+' ngày trước'};
CV.gio=t=>{const d=new Date(t*1000);return CV.p2(d.getHours())+':'+CV.p2(d.getMinutes())};
/* bộ chuyển api của vỏ, có dự phòng để màn vẫn chạy khi vỏ chưa nối đủ (trang thử, bài kiểm) */
CV.api=function(api){api=api||{};
  const goi=api.goi?(u,b)=>api.goi(u,b):(u,b)=>fetch(u,{method:'POST',headers:{'Content-Type':'application/json','X-DauNao':'1'},body:JSON.stringify(b)})
    .then(r=>r.json()).catch(()=>({error:'Không gọi được máy chủ.'}));
  return{trangThai:()=>(api.trangThai?api.trangThai():null)||{},
    nghe:fn=>api.nghe?api.nghe(fn):()=>{},
    goi,
    bao:(chu,loi)=>{if(api.bao)api.bao(chu,loi)},
    /* lệnh /api/act: báo kết quả bằng thông báo nổi như trang cũ (hostAct) */
    lam:async b=>{const j=await goi('/api/act',b);const t=j.msg||j.error||'Máy chủ không trả lời.';if(api.bao)api.bao(t,!!j.error);return j}}};
CV.mo=(dh,ten,ts)=>{if(dh&&dh.mo)dh.mo(ten,ts)};
/* đầu màn: chấm màu phòng, TÊN VIẾT HOA giãn chữ, dòng phụ, số đếm bên phải */
CV.dau=(ten,phu,so)=>CV.h('header.cv-dau',CV.h('i.dna-cham',{'aria-hidden':'true'}),CV.h('h2.dna-nhan',ten),so||null,phu?CV.h('p',phu):null);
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
CV.dang=(ten,man)=>{(window.HM_MAN=window.HM_MAN||{})[ten]=man};
})();
