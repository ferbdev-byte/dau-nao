/* ================= Nhóm màn Công ty và Điều hành theo DNA (B38-2C), sau cờ GIAO_DIEN_HOST_MOI (du-lieu.js) =================
   Sáu màn Phòng ban, Bàn làm việc, Sơ đồ văn phòng, Quản lý, Định kỳ, Nhật ký vào ngôn ngữ của Bản đồ công ty (css/dna.css, css/h2-cong-ty.css):
   giữ nguyên mọi nút, ô, danh sách và lệnh của màn (bảng kê B38-0), chỉ thêm lớp DNA, một dải đầu (nhãn HOA, ô số đo thật từ /api/state, số đếm lên khi đổi)
   và lối vào: một hàng nút trên bản đồ xếp theo tầng (PHÒNG BAN, ĐIỀU HÀNH) cùng mục trong bảng lệnh Ctrl K. Chỉ đọc dữ liệu trang đã có, không gọi máy chủ.
   Vẽ lại khi số đổi (so khoá trước khi ghi), không vẽ theo nhịp. Lỗi ở đây chỉ báo trong nhật ký trang, không rời về màn cũ. */
const H2C={pb:{ten:'Phòng ban',mo:'Mỗi phòng một hàng; bấm để xem chi tiết, giao việc, gọi lệnh của phòng.',mau:'var(--dna-p1)'},
  nv:{ten:'Bàn làm việc',mo:'Mỗi bàn một nhân viên và trợ lý trên máy của họ.',mau:'var(--dna-p4)'},
  sodo:{ten:'Sơ đồ văn phòng',mo:'Văn phòng nhìn từ trên xuống; sơ đồ chính nay là Bản đồ công ty.',mau:'var(--dna-p3)'},
  ql:{ten:'Quản lý',mo:'Claude trên máy chủ chia việc, chọn người, duyệt theo điều lệ và soát kết quả.',mau:'var(--dna-p2)'},
  lich:{ten:'Định kỳ',mo:'Việc lặp lại theo giờ, ngày, tuần, tháng hay khi có tài liệu mới.',mau:'var(--dna-p5)'},
  nk:{ten:'Nhật ký',mo:'Chuyện xảy ra trên máy chủ từ lúc mở trang, mới nhất ở trên.',mau:'var(--dna-p6)'}},
  h2cCu={},h2cNhe=(navigator.hardwareConcurrency||4)<=2||/[?&]giam=1/.test(location.search)||matchMedia('(prefers-reduced-motion: reduce)').matches;
const h2cBat=()=>HOST_MOI&&live&&LIVE&&!LIVE.tram&&!LIVE.cong_khai;
/* số đếm lên từ giá trị cũ tới giá trị mới (máy yếu hay xin bớt chuyển động: đặt thẳng) */
function h2cDem(b,toi){const tu=+b.textContent||0;b.dataset.so=toi;if(h2cNhe||tu===toi||!window.requestAnimationFrame){b.textContent=toi;return}
  let t0=0,chot=false;const buoc=t=>{if(chot)return;if(!t0)t0=t;const k=Math.min(1,Math.max(0,(t-t0)/600))   /* mốc là khung đầu: đồng hồ của khung có thể lệch performance.now() */,v=Math.round(tu+(toi-tu)*(1-Math.pow(1-k,3)));b.textContent=v;if(k<1&&+b.dataset.so===toi)requestAnimationFrame(buoc)};requestAnimationFrame(buoc)
  setTimeout(()=>{chot=true;if(+b.dataset.so===toi)b.textContent=toi},700)}   /* khung bị hãm (tab ẩn, máy bận) thì số vẫn về đúng giá trị */
function h2cSo(k){
  const s=LIVE,W=s.watch||[];
  if(k==='pb'){const ids=nhomPb().reduce((a,x)=>a.concat(x[1]),[]),st=ids.map(id=>stCua(E[id]));
    return[['Phòng và toà',ids.length,'trên máy chủ'],['Đang chạy',st.filter(x=>x==='ready').length,'sẵn sàng'],['Chờ hay lỗi',st.filter(x=>x!=='ready'&&x!=='off').length,W.filter(w=>w.muc==='cao').length+' việc mức cao']]}
  if(k==='nv'){const on=ROOMS.filter(r=>r.online).length,ag=ROOMS.reduce((a,r)=>a+(r.agents||[]).filter(x=>x.active).length,0);
    return[['Bàn',ROOMS.length,'nối vào kho'],['Đang kết nối',on,'trên '+ROOMS.length+' bàn'],['Trợ lý đang làm',ag,'trên mọi bàn']]}
  if(k==='ql'){const q=s.quan_ly||{},h=q.hom_nay||[0,0];return[['Tự quyết hôm nay',+h[0]||0,q.bat?'đang bật':'đang tắt'],[q.tu_quyet?'Để nguyên hôm nay':'Chuyển lên anh',+h[1]||0,'hôm nay'],[q.tu_quyet?'Đang để nguyên':'Đang chờ anh',+q.cho_chu||0,'quyết định']]}
  if(k==='lich'){const l=s.lich||[],ai=s.goi_ai||{};return[['Việc định kỳ',l.length,l.filter(x=>x.bat).length+' đang bật'],['Lỗi lần chạy',l.filter(x=>x.loi).length,'cần xem'],['Lượt AI hôm nay',+ai.so||0,ai.tran?'trần '+ai.tran:'không đặt trần']]}
  if(k==='nk'){const li=[].slice.call(logEl.children);return[['Dòng trên trang',li.length,'giữ 60 dòng gần nhất'],['Cảnh báo',li.filter(x=>x.dataset.l==='canh').length,'mất kết nối, lỗi, quá hạn']]}
  return[];
}
const h2cDaBao=new Set();
function h2cLoi(e){const m=String(e&&e.message||e);if(h2cDaBao.has(m))return;h2cDaBao.add(m);try{log('sys','Màn công ty gặp lỗi: '+m)}catch(x){}}
function h2cVe(){
  if(!h2cBat())return;
  Object.keys(H2C).forEach(k=>{const sec=$(k);if(!sec)return;const m=H2C[k];
    if(!sec.classList.contains('h2c')){sec.classList.add('dna','h2c');sec.classList.toggle('nhe',h2cNhe);sec.style.setProperty('--h2c-mau',m.mau);
      sec.insertAdjacentHTML('afterbegin','<header class="h2c-dau" id="h2c-dau-'+k+'"><div><h2 class="dna-nhan">'+esc(m.ten)+'</h2><p>'+esc(m.mo)+'</p>'
        +(k==='sodo'?'<button type="button" class="h2c-mo" data-mo-the="bd">Mở Bản đồ công ty</button>':'')+'</div><div class="h2c-so"></div></header>')}
    const so=h2cSo(k),o=sec.querySelector('.h2c-so');      /* ô dựng một lần; sau đó chỉ ghi chữ đã đổi, số thì đếm lên từ giá trị đang hiện */
    if(h2cCu[k]!==so.map(x=>x[0]).join('|')){h2cCu[k]=so.map(x=>x[0]).join('|');o.innerHTML=so.map(x=>'<div class="dna-so"><small>'+esc(x[0])+'</small><b data-so="0">0</b><em></em></div>').join('')}
    so.forEach((x,i)=>{const c=o.children[i],b=c.querySelector('b'),em=c.querySelector('em');if(em.textContent!==x[2])em.textContent=x[2];if(+b.dataset.so!==x[1])h2cDem(b,x[1])})});
  /* màu phòng lên cả hàng để viền sáng khi chọn: chép --c của chấm hay hình đại diện ra nút */
  document.querySelectorAll('.h2c .hang-nut').forEach(b=>{const c=b.querySelector('[style*="--c"]');if(c&&!b.style.getPropertyValue('--c'))b.style.setProperty('--c',c.style.getPropertyValue('--c'))});
  /* lối vào trên bản đồ: chỉ vẽ một lần, nút mở màn qua data-mo-the như mọi nút khác trong trang */
  const bd=$('bd');if(bd&&!$('h2c-loi')){const nut=ks=>ks.map(k=>'<button type="button" class="dna-nut" data-mo-the="'+k+'">'+esc(H2C[k].ten)+'</button>').join('');
    (bd.querySelector('.bd2')||bd).insertAdjacentHTML('beforeend','<nav class="h2c-loi" id="h2c-loi" aria-label="Màn công ty và điều hành"><div><span class="dna-nhan">Phòng ban</span>'+nut(['pb','nv','sodo'])+'</div><div><span class="dna-nhan">Điều hành</span>'+nut(['ql','lich','nk'])+'</div></nav>')}
}
/* gọi sau mỗi lượt cập nhật trang (renderLich chạy trong updOps ở mọi lượt): gói lại thay vì sửa tệp của màn khác */
{const cu=renderLich;renderLich=function(){cu();try{h2cVe()}catch(e){h2cLoi(e)}}}
/* bảng lệnh Ctrl K: thêm lối mở sáu màn khi giao diện mới bật */
{const cu=palAll;palAll=function(){const L=cu();if(h2cBat()&&window.moThe)L.splice(1,0,...Object.keys(H2C).filter(k=>!$(k).hidden).map(k=>({t:'Mở '+H2C[k].ten,s:H2C[k].mo,run:()=>moThe(k)})));return L}}   /* đầu danh sách: bảng lệnh chỉ hiện 14 dòng khi chưa gõ */
