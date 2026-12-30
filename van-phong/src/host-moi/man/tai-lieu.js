/* ================= App Host mới (B38-3A): màn Tài liệu (kho tài liệu và sổ ai lấy tài liệu nào) =================
   Mục lục máy chủ đọc từ kho (/api/state muc_luc: số đếm, tiến độ đặt tên, dòng chốt ngày); tìm và xem theo loại bằng lệnh doc_tim,
   mở tệp hay thư mục (doc_mo), xếp lại loại và tên (doc_sua). Sổ lấy (so_lay) chỉ có khi đã vào trang điều hành; trang lọc theo bàn, ngày, tên tệp.
   B59: nhật ký duyệt (nk_duyet: ai duyệt hay trả lại tệp nào của bàn nào, lúc nào, lý do), cũng chỉ khi đã vào trang điều hành; lọc theo chữ.
   B124: thẻ Sử dụng Bàn Việc hôm nay (su_dung: theo bàn số lần tìm, tìm không ra, tìm ra mà không mở, tệp mở, màn mở), chỉ khi đã vào trang điều hành.
   B72: thẻ Tìm không ra và từ cùng nghĩa (hoc_tim: câu tìm không ra 7 và 30 ngày, các cặp từ cùng nghĩa), cũng chỉ khi đã vào trang điều hành;
   duyệt, xoá, thêm cặp bằng lệnh dn_duyet, dn_xoa, dn_them. */
(function(){
'use strict';
const CV=window.HM_CV,h=CV.h;
const SL_CACH={'tu-dong':'Tự động','duoc-duyet':'Được duyệt','link':'Theo link',zalo:'Qua Zalo'};
const ngay=t=>{const d=new Date(t*1000);return d.getFullYear()+'-'+CV.p2(d.getMonth()+1)+'-'+CV.p2(d.getDate())};
let G=null;

function mount(goc,apiVo,dh,ts){   /* ts 'so-lay': mở sẵn sổ ai lấy tài liệu nào */
  const A=CV.api(apiVo,goc);
  G={goc,A,dh,loai:'',lan:0,khoa:'',slKhoa:'',daTim:false,huy:null,kr:'7'};const o=G.o={};
  o.dem=h('h3.cv-tl-dem',{id:'tl-dem'});o.chot=h('p.cv-giai',{hidden:true});o.suc=h('p.cv-giai',{id:'tl-suc',hidden:true});o.canh=h('div',{role:'status'});
  o.q=h('input',{id:'tl-q',type:'search',maxlength:200,placeholder:'Tên khách, số hợp đồng, địa chỉ'});
  const tim=h('form.cv-hang.cv-tim',{role:'search',onsubmit:ev=>{ev.preventDefault();timTl()}},h('label.vh',{for:'tl-q'},'Tìm tài liệu'),o.q,h('button.dna-nut.cv-chinh',{type:'submit'},'Tìm'));
  o.muc=h('div.cv-chips',{role:'group','aria-label':'Xem theo loại',onclick:ev=>{const b=ev.target.closest('[data-loai]');if(!b)return;G.loai=G.loai===b.dataset.loai?'':b.dataset.loai;G.khoa='';ve();timTl()}});
  o.ds=h('ul.cv-tl-ds',{'aria-live':'polite',onclick:bamTl});
  o.slBan=h('select',{id:'sl-ban',oninput:veSl});o.slNgay=h('input',{id:'sl-ngay',type:'date',oninput:veSl});o.slTen=h('input',{id:'sl-ten',type:'search',maxlength:100,placeholder:'Tên tệp',oninput:veSl});
  o.slDs=h('tbody');o.slRong=h('p.cv-mo');
  o.sl=h('details.dna-the.cv-sl',{id:'sl'},h('summary.dna-nhan','Ai lấy tài liệu nào'),
    h('p.cv-giai','Mỗi lần máy chủ giao tài liệu cho một bàn: tự động, được duyệt hay theo link. Tên giống bí mật chỉ hiện dạng che.'),
    h('form.cv-hang',{role:'search',onsubmit:ev=>ev.preventDefault()},h('label.vh',{for:'sl-ban'},'Bàn'),o.slBan,h('label.vh',{for:'sl-ngay'},'Ngày'),o.slNgay,h('label.vh',{for:'sl-ten'},'Tên tệp'),o.slTen),
    h('div.cv-cuon',h('table.dna-bang.cv-sl-bang',h('thead',h('tr',['Tên tệp','Bàn','Lúc','Cách'].map(c=>h('th',{scope:'col'},c)))),o.slDs)),o.slRong);
  o.nkTen=h('input',{id:'nk-dv-ten',type:'search',maxlength:100,placeholder:'Tên tệp, bàn hay người duyệt',oninput:veNk});o.nkDs=h('tbody');o.nkRong=h('p.cv-mo');
  o.nk=h('details.dna-the.cv-sl',{id:'nk-dv'},h('summary.dna-nhan','Nhật ký duyệt'),
    h('p.cv-giai','Mỗi lần người duyệt duyệt hay trả lại một tệp ở ngăn Chờ duyệt, lấy từ sổ phiên bản trên máy chủ. Tên giống bí mật chỉ hiện dạng che.'),
    h('form.cv-hang',{role:'search',onsubmit:ev=>ev.preventDefault()},h('label.vh',{for:'nk-dv-ten'},'Lọc nhật ký duyệt'),o.nkTen),
    h('div.cv-cuon',h('table.dna-bang.cv-sl-bang',h('thead',h('tr',['Tên tệp','Của bàn','Người xét','Quyết định','Lý do','Lúc'].map(c=>h('th',{scope:'col'},c)))),o.nkDs)),o.nkRong);
  o.krNgay=h('div.cv-chips',{role:'group','aria-label':'Xem trong bao nhiêu ngày',onclick:ev=>{const b=ev.target.closest('[data-kr]');if(!b)return;G.kr=b.dataset.kr;G.hocKhoa='';veHoc()}});
  o.krDs=h('tbody',{id:'hoc-kr',onclick:ev=>{const b=ev.target.closest('[data-ghep]');if(!b)return;o.dnA.value=b.dataset.ghep;o.dnB.focus()}});o.krRong=h('p.cv-mo',{id:'hoc-kr-rong'});
  o.dnDs=h('tbody',{id:'hoc-dn',onclick:bamDn});o.dnRong=h('p.cv-mo',{id:'hoc-dn-rong'});
  o.dnA=h('input',{id:'dn-a',maxlength:40,placeholder:'Ví dụ: hđmb'});o.dnB=h('input',{id:'dn-b',maxlength:40,placeholder:'Ví dụ: hợp đồng mua bán'});
  const cot=ds=>h('thead',h('tr',ds.map(c=>h('th',{scope:'col'},c)),h('th',{scope:'col'},h('span.vh','Nút bấm'))));
  o.hoc=h('details.dna-the.cv-sl',{id:'hoc-tim'},h('summary.dna-nhan','Tìm không ra và từ cùng nghĩa'),
    h('p.cv-giai','Các câu mọi người gõ vào ô tìm mà máy không tìm ra tài liệu nào. Máy ghi chữ không dấu.'),o.krNgay,
    h('div.cv-cuon',h('table.dna-bang.cv-sl-bang',cot(['Câu tìm không ra','Số lần','Số bàn']),o.krDs)),o.krRong,
    h('p.cv-giai','Từ cùng nghĩa là hai cách gọi của cùng một thứ. Đã ghép thành cặp thì gõ cách nào máy cũng tìm cả hai. Máy tự gợi ý cặp mới từ cách mọi người tìm. Ví dụ gõ cách này không ra, gõ cách kia thì lấy được tài liệu.'),
    h('div.cv-cuon',h('table.dna-bang.cv-sl-bang',cot(['Cách gọi thứ nhất','Cách gọi thứ hai','Tình trạng']),o.dnDs)),o.dnRong,
    h('form.cv-hang',{id:'hoc-them',onsubmit:ev=>{ev.preventDefault();themDn()}},h('label.vh',{for:'dn-a'},'Cách gọi thứ nhất'),o.dnA,h('label.vh',{for:'dn-b'},'Cách gọi thứ hai'),o.dnB,
      h('button.dna-nut.cv-chinh',{type:'submit'},'Thêm cặp')));
  o.sdDs=h('tbody',{id:'sd-ban'});o.sdRong=h('p.cv-mo',{id:'sd-rong'});o.sdKr=h('tbody',{id:'sd-kr'});o.sdRk=h('tbody',{id:'sd-rk'});
  o.sd=h('details.dna-the.cv-sl',{id:'su-dung'},h('summary.dna-nhan','Sử dụng Bàn Việc hôm nay'),
    h('p.cv-giai','Mỗi bàn hôm nay tìm gì, mở tệp nào, mở màn nào. Tìm ra mà không mở: có kết quả nhưng 30 phút sau người tìm vẫn chưa mở tệp nào trong đó. Chỉ máy chủ giữ sổ này.'),
    h('div.cv-cuon',h('table.dna-bang.cv-sl-bang',h('thead',h('tr',['Bàn','Lần tìm','Tìm không ra','Ra mà không mở','Tệp mở, được giao','Mở nhiều nhất','Màn đã mở','Lần cuối'].map(c=>h('th',{scope:'col'},c)))),o.sdDs)),o.sdRong,
    h('h4','Tìm không ra'),h('div.cv-cuon',h('table.dna-bang.cv-sl-bang',h('thead',h('tr',['Câu tìm','Bàn','Ở đâu','Lúc'].map(c=>h('th',{scope:'col'},c)))),o.sdKr)),
    h('h4','Tìm ra mà không mở'),h('div.cv-cuon',h('table.dna-bang.cv-sl-bang',h('thead',h('tr',['Câu tìm','Số kết quả','Bàn','Ở đâu','Lúc'].map(c=>h('th',{scope:'col'},c)))),o.sdRk)));
  goc.replaceChildren(h('div.cv-man.cv-tai-lieu',CV.dau('Kho tri thức mọi trợ lý cùng đọc: mục lục máy chủ đọc từ kho và sổ ai lấy tài liệu nào.'),o.dem,o.chot,o.suc,o.canh,tim,o.muc,o.ds,o.sl,o.nk,o.hoc,o.sd));
  G.huy=A.nghe(()=>{ve();veSl();veNk();veHoc();veSd()});ve();veSl();veNk();veHoc();veSd();
  if(ts==='su-dung'){o.sd.open=true;o.sd.scrollIntoView({block:'start'})}
  if(ts==='hoc-tim'){o.hoc.open=true;o.hoc.scrollIntoView({block:'start'})}
  if(ts==='so-lay'){o.sl.open=true;o.slBan.focus({preventScroll:true});o.sl.scrollIntoView({block:'start'})}
  if(ts==='nk-duyet'){o.nk.open=true;o.nkTen.focus({preventScroll:true});o.nk.scrollIntoView({block:'start'})}
}
function unmount(){if(G&&G.huy)G.huy();if(G)G.goc.replaceChildren();G=null}

function ve(){
  const g=G;if(!g)return;const m=g.A.trangThai().muc_luc||{},o=g.o,k=JSON.stringify([m,g.loai]);
  if(!g.A.co()){o.dem.textContent='Đang đọc mục lục từ máy chủ…';return}
  if(k===g.khoa)return;g.khoa=k;
  /* tiến độ đặt tên: máy chủ chỉ gửi số đo thật (dat_ten.con_phut null khi chưa đo được lần gọi nào) */
  {const d=m.dat_ten,p=d&&d.con_phut,da=d&&(d.xong+'/'+d.tong+' tệp');
    o.dem.textContent=(m.tong||0)+' tài liệu trong sổ'+(!d?(m.cho_ten?', '+m.cho_ten+' đang chờ đặt tên':'')
      :d.nghi==='tat'?', '+d.tong+' đang chờ đặt tên (việc đặt tên đang tắt hoặc máy chủ chưa có Claude)'
      :d.nghi==='tran'?'. Đã đặt tên '+da+', hôm nay hết hạn mức gọi AI nên mai làm tiếp'
      :d.nghi==='loi'?'. Đã đặt tên '+da+', Claude trên máy chủ đang lỗi nên tạm nghỉ rồi thử lại'
      :'. Đang đặt tên và xếp mục '+da+(p?', còn khoảng '+(p>=90?Math.round(p/60)+' giờ':p+' phút'):''))}
  {const c=m.chot||{},gq=m.goi||[],t=(c.ngay&&c.tong?'Chốt ngày '+c.ngay.split('-').reverse().slice(0,2).join('/')+': nhận '+c.tong+' file từ '+c.so_ban+' bàn, đã xếp '+c.co_ten+(c.khong_doc?', '+c.khong_doc+' file không đọc được':'')+(c.cho?', '+c.cho+' file còn chờ':'')+'. ':'')
    +(m.mau?'Máy đang giữ '+m.mau+' mẫu bạn đã tự tay xếp. ':'')+(gq[0]?'Hôm nay đã gọi đầu não '+gq[0]+' lần để đặt tên'+(gq[1]?' (trần '+gq[1]+')':'')+'.':'');o.chot.textContent=t;o.chot.hidden=!t}
  /* B72: cỡ sổ và độ trễ là số máy chủ đo được; câu cảnh báo do máy chủ soạn khi vượt mức đã đo thử */
  {const p=m.tre,t=(m.so_mb?'Sổ mục lục nặng '+String(m.so_mb).replace('.',',')+' MB. ':'')+(p!=null?'File mới vào kho tìm được sau khoảng '+(p>=5400?Math.round(p/3600)+' giờ':Math.max(1,Math.round(p/60))+' phút')+'.':'');
    o.suc.textContent=t.trim();o.suc.hidden=!t;o.canh.replaceChildren(...(m.vuot||[]).map(x=>h('p.cv-cb',x)))}
  const muc=Object.keys(m.muc||{}).filter(x=>x).map(x=>[x,x,m.muc[x]]);if(m.cho_ten)muc.push(['chua','Chưa đặt tên',m.cho_ten]);
  const km=JSON.stringify([muc,g.loai]);if(km!==g.khoaMuc){g.khoaMuc=km;o.muc.replaceChildren(...muc.map(x=>h('button.dna-chip',{type:'button','aria-pressed':String(g.loai===x[0]),dataset:{loai:x[0]}},x[1],h('b.dna-so',String(x[2])))))}   /* chip chỉ dựng lại khi loại hay số đổi, không theo tiến độ đặt tên */
  if(!g.daTim){g.daTim=true;timTl()}
}
async function timTl(){
  const g=G,o=g.o,q=o.q.value.trim(),lan=++g.lan;
  if(!q&&!g.loai){o.ds.replaceChildren(h('li.cv-mo','Gõ tên khách, số hợp đồng hay địa chỉ rồi bấm Tìm, hoặc chọn một loại ở trên.'));return}
  const j=await g.A.hoi({do:'doc_tim',q,loai:g.loai});if(G!==g||lan!==g.lan)return;
  if(j.error){o.ds.replaceChildren(h('li.cv-mo.cv-xau',j.error));return}
  const ds=j.ds||[];
  o.ds.replaceChildren(...(ds.length?ds.map(d=>h('li.cv-tl-mot',{dataset:{ma:d.id}},
    h('div.cv-nd',h('b',d.ten),d.ten!==d.file?h('span.cv-tep',d.file):null,
      h('small',(d.loai?d.loai+', ':'')+d.o+', '+d.ngay+', '+d.kb+' KB'+(d.ban_sao?', có '+d.ban_sao+' bản giống hệt ở chỗ khác':''))),
    h('span.cv-nut2',h('button.dna-nut',{type:'button',dataset:{mo:d.id}},'Mở'),h('button.dna-nut',{type:'button',dataset:{mo:d.id,tm:'1'}},'Mở thư mục'),
      h('button.dna-nut',{type:'button',dataset:{sua:d.id,loai:d.loai||'',ten:d.co_ten?d.ten:''}},'Xếp lại'))))
    :[h('li.cv-mo','Không thấy tài liệu nào khớp. Thử ít chữ hơn, hoặc bỏ chọn loại.')]));
}
async function bamTl(ev){
  const g=G,b=ev.target.closest('button');if(!b)return;const li=b.closest('li');
  if(b.dataset.mo){b.disabled=true;await g.A.lam({do:'doc_mo',id:+b.dataset.mo,thu_muc:b.dataset.tm?1:0});b.disabled=false;return}
  if(b.dataset.thoi!==undefined){li.querySelector('.cv-tl-sua').remove();return}
  if(b.dataset.sua){if(li.querySelector('.cv-tl-sua'))return;const id=b.dataset.sua,loai=(g.A.trangThai().muc_luc||{}).loai||[];
    const o=h('input',{id:'tl-st-'+id,maxlength:100,placeholder:'Loại giấy tờ - bên liên quan - số hoặc ngày',value:b.dataset.ten||''});
    li.append(h('div.cv-hang.cv-tl-sua',h('label.vh',{for:'tl-sl-'+id},'Mục'),h('select',{id:'tl-sl-'+id},loai.map(x=>h('option',{selected:x===b.dataset.loai},x))),
      h('label.vh',{for:'tl-st-'+id},'Tên rõ ràng'),o,h('button.dna-nut.cv-chinh',{type:'button',dataset:{luu:id}},'Lưu'),h('button.dna-nut',{type:'button',dataset:{thoi:''}},'Thôi')));
    o.focus();return}
  if(b.dataset.luu){const f=li.querySelector('.cv-tl-sua');b.disabled=true;
    const j=await g.A.lam({do:'doc_sua',id:+b.dataset.luu,loai:f.querySelector('select').value,ten:f.querySelector('input').value});if(G!==g)return;b.disabled=false;
    if(!j.error){g.khoa='';timTl()}}
}
function veSl(){
  const g=G;if(!g)return;const o=g.o,ds=g.A.trangThai().so_lay||[],b=o.slBan.value,n=o.slNgay.value,q=CV.norm(o.slTen.value),k=JSON.stringify([ds,b,n,q]);
  if(!g.A.co()){o.slRong.textContent='Đang đọc sổ lấy từ máy chủ…';o.slRong.hidden=false;return}
  if(k===g.slKhoa)return;g.slKhoa=k;
  const bs=[...new Set(ds.map(x=>x.ban))].sort(),kb=JSON.stringify(bs);
  if(o.slBan.dataset.k!==kb){o.slBan.dataset.k=kb;o.slBan.replaceChildren(h('option',{value:''},'Mọi bàn'),...bs.map(x=>h('option',{selected:x===b},x)))}
  const ra=ds.filter(x=>(!b||x.ban===b)&&(!n||ngay(x.luc)===n)&&(!q||CV.norm(x.ten).indexOf(q)>=0)).slice(0,200);
  o.slDs.replaceChildren(...ra.map(x=>h('tr',h('td',x.ten),h('td',x.ban),h('td.dna-so',new Date(x.luc*1000).toLocaleString('vi-VN')),h('td',SL_CACH[x.cach]||x.cach))));
  o.slRong.textContent=ra.length?'':ds.length?'Không có lượt lấy nào khớp bộ lọc.':'Chưa có lượt lấy nào, hoặc bạn chưa đăng nhập trang điều hành.';o.slRong.hidden=!!ra.length;
}
function veNk(){
  const g=G;if(!g)return;const o=g.o,ds=g.A.trangThai().nk_duyet||[],q=CV.norm(o.nkTen.value),k=JSON.stringify([ds,q]);
  if(!g.A.co()){o.nkRong.textContent='Đang đọc nhật ký duyệt từ máy chủ…';o.nkRong.hidden=false;return}
  if(k===g.nkKhoa)return;g.nkKhoa=k;
  const ra=ds.filter(x=>!q||CV.norm(x.ten+' '+x.ban+' '+x.ai).indexOf(q)>=0).slice(0,200);
  o.nkDs.replaceChildren(...ra.map(x=>h('tr',h('td',x.ten),h('td',x.ban||'—'),h('td',x.ai),h('td',x.q==='duyet'?'Duyệt':x.q==='thu'?'Thu hồi':'Trả lại'),h('td',x.ly||''),h('td.dna-so',new Date(x.luc*1000).toLocaleString('vi-VN')))));
  o.nkRong.textContent=ra.length?'':ds.length?'Không có dòng nào khớp.':'Chưa có lần duyệt nào, hoặc bạn chưa đăng nhập trang điều hành.';o.nkRong.hidden=!!ra.length;
}
function veHoc(){
  const g=G;if(!g)return;const o=g.o,m=g.A.trangThai().hoc_tim||{},kr=(m.khong_ra||{})[g.kr]||[],tu=m.tu||[],k=JSON.stringify([m,g.kr]);
  if(!g.A.co()){o.krRong.textContent='Đang đọc từ máy chủ…';o.krRong.hidden=false;return}
  if(k===g.hocKhoa)return;g.hocKhoa=k;
  o.krNgay.replaceChildren(...[['7','7 ngày qua'],['30','30 ngày qua']].map(x=>h('button.dna-chip',{type:'button','aria-pressed':String(g.kr===x[0]),dataset:{kr:x[0]}},x[1])));
  o.krDs.replaceChildren(...kr.map(x=>h('tr',h('td',x.cau),h('td.dna-so',String(x.lan)),h('td.dna-so',String(x.ban)),h('td',h('button.dna-nut',{type:'button',dataset:{ghep:x.cau}},'Ghép với cách gọi khác')))));
  o.krRong.textContent=kr.length?'':m.tu?'Không có câu tìm nào không ra trong khoảng này.':'Chưa có gì để xem, hoặc bạn chưa đăng nhập trang điều hành.';o.krRong.hidden=!!kr.length;
  o.dnDs.replaceChildren(...tu.map(x=>h('tr',h('td',x.a),h('td',x.b),h('td',x.tt==='cho'?'Chờ bạn duyệt. Máy đã thấy '+x.lan+' lần.':x.nguon==='tay'?'Đang dùng. Bạn tự thêm.':'Đang dùng. Máy tự học.'),
    h('td',h('span.cv-nut2',x.tt==='cho'?h('button.dna-nut.cv-chinh',{type:'button',dataset:{dn:'dn_duyet',a:x.a,b:x.b}},'Duyệt'):null,h('button.dna-nut',{type:'button',dataset:{dn:'dn_xoa',a:x.a,b:x.b}},'Xoá'))))));
  o.dnRong.textContent=tu.length?'':'Chưa có cặp nào.';o.dnRong.hidden=!!tu.length;
}
/* B124: su_dung chỉ có khi đã vào trang điều hành (web.py bỏ trống cho người chưa đăng nhập) */
function veSd(){
  const g=G;if(!g)return;const o=g.o,m=g.A.trangThai().su_dung||{},ds=m.ban||[],k=JSON.stringify(m);
  if(!g.A.co()){o.sdRong.textContent='Đang đọc từ máy chủ…';o.sdRong.hidden=false;return}
  if(k===g.sdKhoa)return;g.sdKhoa=k;
  const gio=t=>new Date(t*1000).toLocaleTimeString('vi-VN',{hour:'2-digit',minute:'2-digit'}),ke=a=>(a||[]).map(x=>x[0]+(x[1]>1?' ('+x[1]+')':'')).join(', ')||'—';
  o.sdDs.replaceChildren(...ds.map(x=>h('tr',h('td',x.ban),h('td.dna-so',String(x.tim)),h('td.dna-so',String(x.khong_ra)),h('td.dna-so',String(x.ra_khong_mo)),
    h('td.dna-so',x.mo+' / '+x.giao),h('td',ke(x.mo_nhieu)),h('td',ke(x.man)),h('td.dna-so',x.cuoi?gio(x.cuoi):'—'))));
  o.sdRong.textContent=ds.length?'':m.ban?'Hôm nay chưa bàn nào tìm hay mở gì trên Bàn Việc.':'Chưa có gì để xem, hoặc bạn chưa đăng nhập trang điều hành.';o.sdRong.hidden=!!ds.length;
  o.sdKr.replaceChildren(...(m.khong_ra||[]).map(x=>h('tr',h('td',x.cau),h('td',x.ban),h('td',x.noi),h('td.dna-so',gio(x.luc)))));
  o.sdRk.replaceChildren(...(m.ra_khong_mo||[]).map(x=>h('tr',h('td',x.cau),h('td.dna-so',String(x.so)),h('td',x.ban),h('td',x.noi),h('td.dna-so',gio(x.luc)))));
}
async function bamDn(ev){const g=G,b=ev.target.closest('[data-dn]');if(!b)return;b.disabled=true;await g.A.lam({do:b.dataset.dn,a:b.dataset.a,b:b.dataset.b});if(G===g)b.disabled=false}
async function themDn(){const g=G,o=g.o,j=await g.A.lam({do:'dn_them',a:o.dnA.value,b:o.dnB.value});if(G===g&&!j.error){o.dnA.value='';o.dnB.value=''}}
CV.dang({ten:'tai-lieu',nhan:'Tài liệu',nhom:'Kho tri thức',tu:'kho tai lieu tim muc luc loai so lay tu cung nghia',mount,unmount,
  lenh:()=>[{nhan:'Xem ai lấy tài liệu nào',phu:'Sổ lấy tài liệu: lọc theo bàn, ngày, tên tệp',tu:'so lay',chay:()=>CV.mo(HM.dh,'tai-lieu','so-lay')},
    {nhan:'Xem nhật ký duyệt',phu:'Ai duyệt hay trả lại tệp nào, lúc nào',tu:'nhat ky duyet tra lai',chay:()=>CV.mo(HM.dh,'tai-lieu','nk-duyet')},
    {nhan:'Xem sử dụng Bàn Việc hôm nay',phu:'Mỗi bàn tìm gì, mở tệp nào, mở màn nào; tìm không ra, tìm ra mà không mở',tu:'su dung ban viec tim mo man',chay:()=>CV.mo(HM.dh,'tai-lieu','su-dung')},
    {nhan:'Xem câu tìm không ra',phu:'Câu mọi người tìm mà không ra, và các cặp từ cùng nghĩa',tu:'tim khong ra tu cung nghia dong nghia',chay:()=>CV.mo(HM.dh,'tai-lieu','hoc-tim')}]});
})();
