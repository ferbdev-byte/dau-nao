/* ================= host-moi/ui.js: khối giao diện dùng chung của app Host mới (B38-3) =================
   Mọi màn dựng chữ HTML bằng các hàm ở đây, theo DNA (css/dna.css): thẻ, ô số, chip, nút, bảng, nhật ký chữ đơn cách, ô nhập, chỗ trống.
   Hàm trả chuỗi HTML đã thoát ký tự; ghi vào trang bằng HM.dat(el, html) (chỉ ghi khi chuỗi đổi, giữ chỗ đang chọn bằng bàn phím).
   Không gọi máy chủ ở đây: dữ liệu đi qua HM.api (api.js). Hợp đồng màn: host-moi/README.md. */
'use strict';
const HM=window.HM={man:{},loi:[]};
HM.$=id=>document.getElementById(id);
HM.esc=s=>String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
HM.ngan=(s,n)=>{s=String(s==null?'':s);return s.length>n?s.slice(0,n-1)+'…':s};
HM.so=v=>Number(v)||0;
HM.GOC_HIEN_THI=GOC_HIEN_THI_TU_MIEN;     /* B58: build.py điền mốc từ thienkhu/mien.py (chỗ duy nhất); số hiển thị = số nội bộ trừ mốc */
HM.banHien=n=>'Phiên bản '+(HM.so(n)-HM.GOC_HIEN_THI);   /* Bàn Việc: người dùng chỉ thấy số mới, bản 96 là Phiên bản 1 */
HM.banMa=n=>(n=HM.so(n),(n>HM.GOC_HIEN_THI?'Phiên bản '+(n-HM.GOC_HIEN_THI):'Bản cũ')+' (mã '+n+')');   /* Host: kèm mã nội bộ để đối chiếu nhật ký */
HM.p2=n=>String(n).padStart(2,'0');
HM.gio=t=>{const d=new Date(t*1000);return HM.p2(d.getHours())+':'+HM.p2(d.getMinutes())};
HM.ngay=t=>{const d=new Date(t*1000);return HM.p2(d.getDate())+'/'+HM.p2(d.getMonth()+1)};
HM.truoc=(t,now)=>{const g=Math.max(0,(now||Date.now()/1000)-t);return g<60?'vừa xong':g<3600?Math.floor(g/60)+' phút trước':g<86400?Math.floor(g/3600)+' giờ trước':Math.floor(g/86400)+' ngày trước'};
HM.dai=g=>{g=Math.max(0,g|0);return g<3600?Math.floor(g/60)+' phút':g<86400?Math.floor(g/3600)+' giờ '+Math.floor(g%3600/60)+' phút':Math.floor(g/86400)+' ngày'};
HM.mau=i=>'var(--dna-p'+(((i%8)+8)%8+1)+')';
/* ghi HTML vào phần tử: chỉ khi đổi; phần tử có data-khoa đang được chọn bằng bàn phím thì chọn lại sau khi ghi */
HM.dat=(el,h)=>{if(typeof el==='string')el=HM.$(el);if(!el||el.__h===h)return false;el.__h=h;
  const f=document.activeElement,k=f&&el.contains(f)&&f.dataset?f.dataset.khoa:'';el.innerHTML=h;
  if(k){const b=el.querySelector('[data-khoa="'+(window.CSS&&CSS.escape?CSS.escape(k):k)+'"]');if(b)b.focus({preventScroll:true})}return true};
/* biểu tượng đơn sắc 20x20, nét theo màu chữ; tên lạ thì ra chấm tròn */
const HM_IC={ban:'M3 8h14M5 8v8M15 8v8M6 4h8l1 4H5z',claude:'M10 2.5v15M2.5 10h15M4.7 4.7l10.6 10.6M15.3 4.7L4.7 15.3',may:'M3.5 4h13v5h-13zM3.5 11h13v5h-13zM6 6.5h.01M6 13.5h.01',
  dong_bo:'M4 10a6 6 0 0 1 10.3-4.2L16 7.5M16 4v3.5h-3.5M16 10a6 6 0 0 1-10.3 4.2L4 12.5M4 16v-3.5h3.5',sao_luu:'M3 5h14v3H3zM4.5 8v8h11V8M8 11.5h4',bao_cao:'M5 2.5h7l3 3v12H5zM8 9h5M8 12h5M8 15h3',
  khoa:'M5 9h10v8H5zM7 9V6.5a3 3 0 0 1 6 0V9',ke_toan:'M4 3.5h12v13H4zM7 7h6M7 10h6M7 13h3',tay:'M6 3l9 6-4 1 3 5-2 1-3-5-3 3z',sach:'M4 4.5c2-1 4-1 6 .5 2-1.5 4-1.5 6-.5v11c-2-1-4-1-6 .5-2-1.5-4-1.5-6-.5zM10 5v11',
  chuong:'M5.5 14V9a4.5 4.5 0 0 1 9 0v5l1.5 1.5h-12zM8.5 17.5h3',tim:'M8.5 3.5a5 5 0 1 1 0 10 5 5 0 0 1 0-10zM12.2 12.2L16.5 16.5',nguoi:'M10 3.5a3.2 3.2 0 1 1 0 6.4 3.2 3.2 0 0 1 0-6.4zM3.5 17c1-3.3 3.6-5 6.5-5s5.5 1.7 6.5 5',
  so:'M3.5 16.5h13M6 13v-3M10 13V6M14 13V8.5',viec:'M4 5.5h12M4 10h12M4 14.5h7',tep:'M5.5 2.5h6l3 3v12h-9zM11.5 2.5v3h3',lich:'M3.5 5h13v11.5h-13zM3.5 8.5h13M7 3v3.5M13 3v3.5',
  mui:'M4 10h11M11 6l4 4-4 4',ve:'M16 10H5M9 6l-4 4 4 4',dong:'M5 5l10 10M15 5L5 15',in:'M5.5 8V3.5h9V8M5.5 14h-2v-6h13v6h-2M6 12h8v5H6z',
  moi:'M9 2.5l1.6 4.4 4.4 1.6-4.4 1.6L9 14.5l-1.6-4.4L3 8.5l4.4-1.6zM15.5 12.5v5M13 15h5',sua:'M12.5 3a4 4 0 0 0-3.8 5.3L3.5 13.5l3 3 5.2-5.2A4 4 0 0 0 17 7.5l-2.5 2.5L12 7.5 14.5 5z',nhanh:'M11 2.5L4.5 11h5l-1 6.5L15 9h-5z'};
HM.icon=(ten,lop)=>{const d=Object.prototype.hasOwnProperty.call(HM_IC,ten)?HM_IC[ten]:'';return'<svg class="dna-ic'+(lop?' '+lop:'')+'" viewBox="0 0 20 20" aria-hidden="true">'+(d?'<path d="'+d+'"/>':'<circle cx="10" cy="10" r="3.5"/>')+'</svg>'};
const tt2lop=tt=>tt==='ready'||tt==='ok'||tt==='xong'?'ok':tt==='loi'||tt==='bad'?'loi':tt==='wait'||tt==='cho'||tt==='dang'?'cho':'';
/* các khối: mọi tham số chữ được thoát ở đây; tham số noi là HTML đã dựng bằng các hàm này */
HM.ui={
  lop:tt2lop,
  nhan:(chu,phu,id)=>'<h3 class="dna-nhan"'+(id?' id="'+HM.esc(id)+'"':'')+'>'+HM.esc(chu)+(phu?'<small>'+HM.esc(phu)+'</small>':'')+'</h3>',
  /* thẻ: {tieu, phai, phu, noi (HTML), mau (màu phòng), bam:true → nút, lop, khoa, du (thuộc tính data-*: {ten:giá trị})} */
  the(o){const the=o.bam?'button type="button"':'section',dong=o.bam?'button':'section';
    return'<'+the+' class="dna-the hm-the'+(o.bam?' bam':'')+(o.lop?' '+o.lop:'')+'"'+(o.mau?' style="--mau:'+o.mau+'"':'')+(o.khoa?' data-khoa="'+HM.esc(o.khoa)+'"':'')+HM.ui.du(o.du)+'>'
      +(o.tieu?'<span class="hm-the-dau">'+(o.mau?'<i class="dna-cham" style="background:var(--mau)" aria-hidden="true"></i>':'')+'<span class="dna-nhan">'+HM.esc(o.tieu)+'</span>'+(o.phai?'<em>'+HM.esc(o.phai)+'</em>':'')+'</span>':'')
      +(o.phu?'<span class="hm-mo">'+HM.esc(o.phu)+'</span>':'')+(o.noi||'')+'</'+dong+'>'},
  /* ô số lớn: nhan, gia, phu, icon; khoa thì số đổi được đếm lên (data-hm-so) */
  so:(nhan,gia,phu,icon,khoa)=>'<div class="dna-so hm-so">'+(icon?HM.icon(icon,'hm-so-ic'):'')+'<small>'+HM.esc(nhan)+'</small><b'+(khoa!=null?' data-hm-so="'+HM.esc(khoa)+'"':'')+'>'+HM.esc(gia)+'</b>'+(phu?'<em>'+HM.esc(phu)+'</em>':'')+'</div>',
  /* chip: {ten, phu, tt (ready|wait|loi|off), icon, dang (có việc thật: viền sáng), mau, khoa, du} */
  chip:o=>'<button type="button" class="dna-chip hm-chip'+(o.tt==='off'?' tat':'')+(o.dang?' dang':'')+'"'+(o.khoa?' data-khoa="'+HM.esc(o.khoa)+'"':'')+HM.ui.du(o.du)+' title="'+HM.esc(o.ten+(o.phu?': '+o.phu:''))+'"'+(o.mau?' style="--mau:'+o.mau+'"':'')+'>'
    +(o.icon?HM.icon(o.icon):'')+'<i class="dna-cham '+tt2lop(o.tt)+'" aria-hidden="true"></i>'+HM.esc(o.ten)+(o.phu?'<small>'+HM.esc(HM.ngan(o.phu,34))+'</small>':'')+'</button>',
  nut:(chu,o)=>{o=o||{};return'<button type="button" class="dna-nut'+(o.loai?' hm-nut-'+o.loai:'')+'"'+(o.khoa?' data-khoa="'+HM.esc(o.khoa)+'"':'')+HM.ui.du(o.du)+(o.tat?' disabled':'')+'>'+(o.icon?HM.icon(o.icon):'')+HM.esc(chu)+'</button>'},
  /* bảng: cot = ['Tên', ...] (rỗng thì không có dòng đầu), dong = [[ô HTML đã thoát, ...], ...] */
  bang:(cot,dong,rong)=>dong.length?'<table class="dna-bang">'+(cot&&cot.length?'<thead><tr>'+cot.map(c=>'<th scope="col">'+HM.esc(c)+'</th>').join('')+'</tr></thead>':'')+'<tbody>'+dong.map(r=>'<tr>'+r.map(c=>'<td>'+c+'</td>').join('')+'</tr>').join('')+'</tbody></table>':HM.ui.rong(rong||'Chưa có gì.'),
  /* nhật ký chữ đơn cách: [{t, ai, viec, tt: xong|dang|cho|loi|'', ttChu, moi}] → giờ xám | ai màu cam | việc | trạng thái màu */
  nhatKy:(ds,rong)=>ds.length?'<table class="dna-bang hm-nk"><tbody>'+ds.map(d=>'<tr'+(d.moi?' class="moi"':'')+'><td>'+HM.gio(d.t)+'</td><td class="ai">'+HM.esc(d.ai)+'</td><td>'+HM.esc(d.viec)+'</td><td class="tt '+tt2lop(d.tt)+'">'+HM.esc(d.ttChu||'')+'</td></tr>').join('')+'</tbody></table>':HM.ui.rong(rong||'Chưa có dòng nào.'),
  /* ô nhập có nhãn: {id, nhan, kieu ('nhieu' là ô nhiều dòng), gia, goiY, bat (bắt buộc), dong} */
  o:o=>'<label class="hm-o"><span>'+HM.esc(o.nhan)+'</span>'+(o.kieu==='nhieu'?'<textarea id="'+HM.esc(o.id)+'" rows="'+(o.dong||3)+'" placeholder="'+HM.esc(o.goiY||'')+'"'+(o.bat?' required':'')+'>'+HM.esc(o.gia||'')+'</textarea>'
    :'<input id="'+HM.esc(o.id)+'" type="'+HM.esc(o.kieu||'text')+'" value="'+HM.esc(o.gia||'')+'" placeholder="'+HM.esc(o.goiY||'')+'"'+(o.bat?' required':'')+'>')+'</label>',
  rong:chu=>'<p class="hm-rong">'+HM.esc(chu)+'</p>',
  du:du=>du?Object.keys(du).map(k=>' data-'+k.replace(/[^a-z0-9-]/g,'')+'="'+HM.esc(du[k])+'"').join(''):''
};
/* lỗi: hiện ngay trong vỏ (dải đỏ dưới thanh trên) và giữ trong HM.loi; không bao giờ rời về giao diện cũ */
HM.baoLoi=(e,noi)=>{const t=(noi?noi+': ':'')+String(e&&e.message||e);HM.loi.push({t:Date.now()/1000,chu:t});if(HM.loi.length>50)HM.loi.shift();
  const el=HM.$('hm-loi');if(el){el.hidden=false;el.textContent='Có lỗi ở '+t+'. Các phần khác vẫn dùng được; báo lại cho người phụ trách máy chủ.'}};
HM.botCD=matchMedia('(prefers-reduced-motion: reduce)');
