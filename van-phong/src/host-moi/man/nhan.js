/* ================= App Host mới (B87): màn Nhật ký nhận =================
   Hôm nào ai đẩy gì lên máy chủ: tài liệu kéo từ Drive và kỹ năng các bàn gửi. Bảng tổng theo người, bấm một người để xem từng tệp.
   Máy chủ lọc và chia trang (lệnh nkn_xem, 50 dòng một trang), nên ngày có 8.000 tệp vẫn nhẹ; trang hỏi lại mỗi 10 giây khi màn đang mở.
   Xuất CSV bằng lệnh nkn_csv. Mọi chữ từ máy chủ đi qua textContent (CV.h). Chỉ đọc tên và trạng thái, không mở nội dung tệp. */
(function(){
'use strict';
const CV=window.HM_CV,h=CV.h;
const LOC_TT=[['','Mọi trạng thái'],['dang','Đang xử lý'],['hong','Lỗi hay bị chặn'],['cho_duyet','Chờ duyệt'],['tim','Tìm được'],['bo','Không vào mục lục'],['nhap','Bản nháp'],
  ['trung','Trùng'],['mat','Đã chuyển hay xoá'],['phat','Kỹ năng đã phát']];
const MAU={tim:'ok',phat:'ok',ten:'dang',ml:'dang',nhan:'dang',cho_duyet:'cho',chan:'loi',loi:'loi',bo:'tat',mat:'tat',trung:'tat',nhap:'tat'};
const co=b=>b>=1073741824?(b/1073741824).toFixed(1)+' GB':b>=1048576?(b/1048576).toFixed(1)+' MB':b>=1024?Math.round(b/1024)+' KB':b?b+' B':'—';
const so=n=>Number(n||0).toLocaleString('vi-VN');
let G=null;

function mount(goc,apiVo){
  const A=CV.api(apiVo,goc);
  G={goc,A,q:{ngay:'',nguoi:'',loai:'',tt:'',q:'',trang:1},j:null,hen:0,lan:0};const o=G.o={};
  o.ngay=h('select',{id:'nkn-ngay',onchange:e=>dat({ngay:e.target.value,nguoi:''})});
  o.nguoi=h('select',{id:'nkn-nguoi',onchange:e=>dat({nguoi:e.target.value})});
  o.tt=h('select',{id:'nkn-tt',onchange:e=>dat({tt:e.target.value})},LOC_TT.map(([v,t])=>h('option',{value:v},t)));
  o.tim=h('input',{id:'nkn-tim',type:'search',maxlength:100,placeholder:'Tên tệp',oninput:e=>{clearTimeout(G.go);G.go=setTimeout(()=>dat({q:e.target.value.trim()}),300)}});
  o.loai=h('div.cv-chips',{role:'group','aria-label':'Loại',onclick:e=>{const b=e.target.closest('[data-loai]');if(b)dat({loai:b.dataset.loai})}});
  o.csv=h('button.dna-nut',{type:'button',onclick:xuat},'Xuất CSV ngày này');
  o.keo=h('p.cv-giai');o.boQua=h('p.cv-giai.nkn-bo',{hidden:true});o.canh=h('div.nkn-canh',{role:'status'});
  o.tien=h('section.dna-the.nkn-tien',{'aria-label':'Tiến trình xử lý trên máy chủ'});
  o.tong=h('tbody',{onclick:e=>{const r=e.target.closest('[data-nguoi]');if(r)dat({nguoi:G.q.nguoi===r.dataset.nguoi?'':r.dataset.nguoi})},
    onkeydown:e=>{if((e.key==='Enter'||e.key===' ')&&e.target.dataset.nguoi!=null){e.preventDefault();e.target.click()}}});
  o.tongRong=h('p.cv-mo',{hidden:true});
  o.ctTen=h('h4.dna-nhan.nkn-ct-ten');o.ds=h('tbody');o.dsRong=h('p.cv-mo',{hidden:true});o.trang=h('div.cv-hang.nkn-trang');
  const bo=h('form.cv-hang.nkn-loc',{role:'search',onsubmit:e=>e.preventDefault()},h('label.vh',{for:'nkn-ngay'},'Ngày'),o.ngay,h('label.vh',{for:'nkn-nguoi'},'Người hay bàn'),o.nguoi,
    o.loai,h('label.vh',{for:'nkn-tt'},'Trạng thái'),o.tt,h('label.vh',{for:'nkn-tim'},'Tìm theo tên'),o.tim,o.csv);
  goc.replaceChildren(h('div.cv-man.cv-nhan',CV.dau('Ai đẩy gì lên máy chủ trong ngày: tài liệu kéo từ Drive và kỹ năng các bàn gửi. Máy chủ chỉ đọc tên và trạng thái, không mở nội dung tệp.'),
    bo,o.keo,o.boQua,o.canh,o.tien,
    h('section.dna-the',h('h4.dna-nhan','Theo người trong ngày'),h('div.cv-cuon',h('table.dna-bang.nkn-bang',h('thead',h('tr',['Người','Tài liệu','Kỹ năng','Đang xử lý','Lỗi, bị chặn','Lần cuối','Tiến trình'].map(c=>h('th',{scope:'col'},c)))),o.tong)),o.tongRong),
    h('section.dna-the',o.ctTen,h('div.cv-cuon',h('table.dna-bang.nkn-bang',h('thead',h('tr',['Giờ','Tên','Thư mục','Dung lượng','Trạng thái','Lý do'].map(c=>h('th',{scope:'col'},c)))),o.ds)),o.dsRong,o.trang)));
  tai();
}
function unmount(){if(G){clearTimeout(G.hen);clearTimeout(G.go);G.goc.replaceChildren()}G=null}
function dat(x){Object.assign(G.q,x,x.trang?{}:{trang:1});tai()}
async function tai(){
  const g=G;if(!g)return;clearTimeout(g.hen);const lan=++g.lan;
  const j=await g.A.hoi(Object.assign({do:'nkn_xem'},g.q));
  if(G!==g||lan!==g.lan)return;
  if(j&&Array.isArray(j.tong)){g.j=j;if(!g.q.ngay)g.q.ngay=j.ngay;ve()}else ve(j&&j.error||(HM.moPhong&&HM.moPhong.bat?'Bản mô phỏng không có nhật ký nhận: màn này chỉ đọc số thật của máy chủ.':'Máy chủ không trả lời.'));
  g.hen=setTimeout(tai,document.hidden?30000:10000);
}
async function xuat(){
  const g=G,j=await g.A.lam({do:'nkn_csv',ngay:g.q.ngay});if(G!==g||!j||j.error||!j.csv)return;
  const a=h('a',{href:URL.createObjectURL(new Blob([j.csv],{type:'text/csv;charset=utf-8'})),download:j.ten||'nhat-ky-nhan.csv'});document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),5000);
}
function nhanTT(x,ten){return h('span.nkn-tt.nkn-'+(MAU[x.tt]||'tat'),(ten[x.tt]||x.tt)+(x.trung?' · trùng':''))}
function thanh(t){   /* thanh tiến trình: phần đã xong, phần đã đặt tên, phần đã vào mục lục; còn lại là mới nhận */
  const n=t.nhan||0,p=v=>n?(v/n*100).toFixed(2)+'%':'0%';
  return h('div.nkn-thanh',{role:'img','aria-label':'Xong '+t.xong+' trên '+n+' tệp'},h('i.x',{style:'width:'+p(t.xong)}),h('i.t',{style:'width:'+p(Math.max(0,t.ten-t.xong))}),h('i.m',{style:'width:'+p(Math.max(0,t.ml-Math.max(t.ten,t.xong)))}))}
function ve(loi){
  const g=G;if(!g)return;const o=g.o,j=g.j;
  if(!j){o.keo.textContent=loi||'Đang đọc nhật ký nhận từ máy chủ…';return}
  const ten=j.tt_ten||{};
  o.ngay.replaceChildren(...(j.ngays||[j.ngay]).map(n=>h('option',{value:n,selected:n===j.ngay},n.split('-').reverse().join('/'))));
  o.nguoi.replaceChildren(h('option',{value:''},'Mọi người'),...(j.tong||[]).map(y=>h('option',{value:y.nguoi,selected:y.nguoi===g.q.nguoi},y.nguoi)));
  o.tt.value=g.q.tt;
  o.loai.replaceChildren(...[['','Tất cả'],['tl','Tài liệu'],['kn','Kỹ năng']].map(([v,t])=>h('button.dna-chip',{type:'button','aria-pressed':String(g.q.loai===v),dataset:{loai:v}},t)));
  const k=j.keo||{};
  o.keo.textContent=(!k.noi&&!k.lan?'Máy chủ chưa nối Google Drive của công ty.':
    'Máy chủ kéo Drive lần cuối '+(k.lan?CV.gio(k.lan)+' ('+CV.truoc(k.lan)+')':'chưa có')+(k.dang?', đang kéo.':', lần tới '+(k.toi?'khoảng '+CV.gio(k.toi):'sắp tới')+'.')+(k.lich?' '+k.lich:''))
    +(loi?' Lần hỏi vừa rồi lỗi: '+loi:'');
  o.boQua.hidden=!(j.bo_qua||[]).length;o.boQua.textContent='Bàn chưa được kéo Drive: '+(j.bo_qua||[]).join(', ')+'. Tệp các bàn này bỏ vào Drive chưa về máy chủ. Bật ở màn Máy chủ, thẻ Tài Liệu Drive.';
  o.canh.replaceChildren(...(j.canh||[]).map(c=>h('p.cv-bao.cv-xau',c)));
  const t=j.tien||{};
  o.tien.replaceChildren(h('h4.dna-nhan',g.q.nguoi?'Tiến trình của '+g.q.nguoi:'Tiến trình cả ngày'),thanh(t),
    h('p.nkn-so',h('span','Đã nhận '+so(t.nhan)+(t.keo?' (đang kéo thêm)':'')),h('span','Vào mục lục '+so(t.ml)),h('span','Đặt tên '+so(t.ten)),h('span','Xong '+so(t.xong)),h('span','Còn '+so(t.con)),
      h('span',t.toc?so(t.toc)+' tệp/phút':'Chưa đo được tốc độ'),t.du_kien?h('span','Dự kiến xong '+CV.gio(t.du_kien)):null,
      t.hong?h('button.dna-nut.nkn-xem-loi',{type:'button',onclick:()=>dat({tt:'hong'})},'Lỗi '+so(t.hong)+': xem'):h('span','Không lỗi')));
  const tong=j.tong||[];
  o.tong.replaceChildren(...tong.map(y=>h('tr'+(g.q.nguoi===y.nguoi?'.dang':''),{tabindex:0,dataset:{nguoi:y.nguoi},'aria-selected':String(g.q.nguoi===y.nguoi)},
    h('td',y.nguoi),h('td.dna-so',so(y.tl)+(y.co?' ('+co(y.co)+')':'')),h('td.dna-so',so(y.kn)),h('td.dna-so',so(y.dang)+(y.cho_duyet?' · '+so(y.cho_duyet)+' chờ duyệt':'')),
    h('td.dna-so'+(y.hong?'.cv-xau':''),so(y.hong)),h('td.dna-so',y.cuoi?CV.gio(y.cuoi):'—'),h('td',y.tien&&y.tien.nhan?thanh(y.tien):'—'))));
  o.tongRong.hidden=!!tong.length;o.tongRong.textContent='Chưa ai đẩy gì lên trong ngày này.';
  o.ctTen.textContent=(g.q.nguoi?'Của '+g.q.nguoi:'Mọi tệp và kỹ năng')+': '+so(j.so_dong)+' dòng';
  o.ds.replaceChildren(...(j.ds||[]).map(x=>h('tr',h('td',CV.gio(x.luc)),
    h('td.nkn-ten',h('span',x.ten+(x.k==='kn'?' · '+x.so+' kỹ năng':'')),x.ten_moi&&x.ten_moi!==x.ten.replace(/[.][^.]+$/,'')?h('small','Tên mới: '+x.ten_moi+(x.loai?' · '+x.loai:'')):x.loai?h('small',x.loai):null,!g.q.nguoi?h('small',x.ban||'Drive chung'):null),
    h('td',x.thu||'—'),h('td.dna-so',x.k==='kn'?'—':co(x.co)),h('td',nhanTT(x,ten)),h('td.nkn-ly',x.ly||''))));
  o.dsRong.hidden=!!(j.ds||[]).length;o.dsRong.textContent=j.so_dong?'':'Không có dòng nào khớp bộ lọc.';
  o.trang.replaceChildren(...(j.so_trang>1?[h('button.dna-nut',{type:'button',disabled:j.trang<=1,onclick:()=>dat({trang:j.trang-1})},'Trang trước'),
    h('span.cv-giai','Trang '+j.trang+' / '+j.so_trang),h('button.dna-nut',{type:'button',disabled:j.trang>=j.so_trang,onclick:()=>dat({trang:j.trang+1})},'Trang sau')]:[]));
}
/* B89: số hôm nay cho nút Nhật ký nhận ở thanh trên và thẻ Hôm nay nhận của bản đồ (ban-do.js đọc HM.nhanHomNay mỗi lần vẽ).
   Hỏi nkn_xem (ngày hôm nay) 30 giây một lần, 90 giây khi trang ẩn. Bản mô phỏng không hỏi. */
function tomTat(j){
  const t={tl:0,kn:0,cho:0,hong:0,tien:j.tien||{},luc:Date.now()/1000,top:(j.tong||[]).slice(0,3).map(y=>({nguoi:String(y.nguoi),so:(y.tl||0)+(y.kn||0)}))};
  (j.tong||[]).forEach(y=>{t.tl+=y.tl||0;t.kn+=y.kn||0;t.cho+=y.cho_duyet||0;t.hong+=y.hong||0});
  t.tt=t.hong?'loi':t.cho?'cho':'';return t}
function veNut(){
  const t=HM.nhanHomNay,b=HM.$('hm-nhan');if(!b)return;const co=t&&t.tl!=null;
  const chu=co?so(t.tl)+' tệp'+(t.kn?' · '+so(t.kn)+' kỹ năng':'')+(t.cho?' · '+so(t.cho)+' chờ duyệt':'')+(t.hong?' · '+so(t.hong)+' lỗi':''):'';
  HM.$('hm-nhan-so').textContent=chu;HM.$('hm-nhan-cham').className='dna-cham'+(co&&t.tt?' '+t.tt:'');b.classList.toggle('cao',!!co&&t.tt==='loi');
  b.setAttribute('aria-label','Nhật ký nhận'+(chu?', hôm nay '+chu:''));b.title=b.getAttribute('aria-label')}
async function hoiTom(){
  if(HM.moPhong&&HM.moPhong.bat)HM.nhanHomNay={moPhong:true};
  else{const j=await HM.api.lam({do:'nkn_xem'});if(j&&Array.isArray(j.tong))HM.nhanHomNay=tomTat(j);else if(!HM.nhanHomNay)HM.nhanHomNay={loi:j&&j.error||'Máy chủ không trả lời.'}}
  veNut();setTimeout(hoiTom,document.hidden?90000:30000)}
const boDau=HM.api.nghe(()=>{boDau();HM.$('hm-nhan').addEventListener('click',()=>HM.dh.mo('nhat-ky-nhan'));hoiTom()});      /* lần đầu máy chủ trả lời: vỏ đã chạy */
CV.dang({ten:'nhat-ky-nhan',nhan:'Nhật ký nhận',nhom:'Đầu vào',tu:'nhat ky nhan tai lieu ky nang ai day len drive tien trinh lo csv hom nay',mount,unmount,
  lenh:()=>[{nhan:'Xem ai đẩy gì lên hôm nay',phu:'Nhật ký nhận: tài liệu và kỹ năng theo người',tu:'nhat ky nhan',chay:()=>CV.mo(HM.dh,'nhat-ky-nhan')}]});
})();
