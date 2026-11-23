
/* ================= Báo cáo điều hành: tổng quan, vấn đề cần chú ý, biến động, báo cáo chi tiết theo công trình, dự án, khách hàng =================
   Máy chủ tự lập sau mỗi lượt đồng bộ (thienkhu/dieu_hanh.py), chỉ quản trị viên có phiên xem được (/api/tai-lieu xét ở máy chủ). Trang chỉ bày
   đúng dữ liệu máy chủ gửi, mọi chữ từ tài liệu đi qua textContent. Không có tài liệu thì ghi chưa có dữ liệu, không vẽ số liệu mẫu. */
var dhMo=false,dhDang=false,dhR=null,dhLoc='tat_ca',dhSan;    /* dhSan: đã gắn xong các nút (cuối tệp) */
const DH_NANG={cao:'dh-cao',vua:'dh-vua',thap:'dh-thap'};
function renderDh(){
  const el=$('bcdh');if(!el||!dhSan)return;const an=!live||!!tramOn;if(el.hidden!==an)el.hidden=an;
  if(!an&&!dhMo&&!el.classList.contains('an')){dhMo=true;dhNap()}       /* mở thẻ lần đầu: lấy báo cáo; sau đó chỉ lấy khi bấm Làm mới */
}
async function dhNap(){
  if(dhDang)return;dhDang=true;$('dh-moi').disabled=true;
  const t=$('dh-tt');t.classList.remove('ai-xau');t.textContent='Đang lấy báo cáo từ máy chủ…';
  const j=await aiPost({viec:'dieu_hanh'});dhDang=false;$('dh-moi').disabled=false;
  if(j.error){t.textContent=j.error;t.classList.add('ai-xau');$('dh-ai').disabled=true;return}
  dhR=j;dhVe();
}
function dhChip(chu,cls){return aiEl('span','dh-chip'+(cls?' '+cls:''),chu)}
function dhRong(chu){return aiEl('p','dh-rong',chu)}
function dhVe(){
  const j=dhR,tq=j.tong_quan||{},db=j.dong_bo||{};
  $('dh-tt').textContent=j.luu?'Báo cáo máy lập sau lượt đồng bộ, đã lưu; dữ liệu chưa đổi từ lúc đó.':'Dữ liệu vừa đổi: máy lập báo cáo ngay khi xem (vòng đồng bộ sẽ lưu ở lượt sau).';
  $('dh-moc').replaceChildren(
    dhChip(db.xong?'Đồng bộ Drive thành công lúc '+db.xong:'Chưa có lượt đồng bộ Drive nào thành công trọn',db.xong?'':'dh-xau'),
    dhChip('Báo cáo tạo lúc '+j.luc),
    dhChip(j.trong?'Chưa có dữ liệu':j.day_du?'Kết quả đầy đủ':'Chưa đầy đủ: '+(j.ly_do||[]).join('; '),j.trong||!j.day_du?'dh-vang':'dh-tot'));
  if(db.loi)$('dh-moc').append(dhChip('Lượt kéo gần nhất lúc '+db.keo+' không xong','dh-xau'));
  $('dh-ai').disabled=j.trong||!(j.van_de||[]).length;
  dhVeNx(j.nhan_xet?Object.assign({luu:true},j.nhan_xet):null);
  if(j.trong){
    const m='Chưa có dữ liệu: chưa có tài liệu Google Drive nào trong sổ phiên bản. Máy chỉ lập báo cáo từ tài liệu thật, không tạo báo cáo hay số liệu mẫu. '+(j.du_lieu||'');
    $('dh-tq').replaceChildren(dhRong(m));$('dh-vd').replaceChildren(aiEl('li','none','Chưa có dữ liệu.'));$('dh-bd').replaceChildren(dhRong('Chưa có dữ liệu.'));
    $('dh-ct').replaceChildren(dhRong('Chưa có dữ liệu.'));$('dh-vd-dem').textContent='';return;
  }
  /* tổng quan */
  const so=aiEl('div','dh-so');
  for(const [n,ten,phu,cls] of [[tq.tai_lieu,'Tài liệu đang có',tq.mat?tq.mat+' không còn trong nguồn':'',''],[tq.van_de,'Vấn đề cần chú ý',tq.cao+' mức cao · '+tq.moi+' mới',tq.cao?'dh-cao':''],
    [tq.xac_minh,'Máy xác minh',tq.nghi_van+' nghi vấn cần kiểm tra',''],[tq.bien_dong,'Biến động '+(j.bien_dong||{}).ngay+' ngày',(tq.da_phan_tich||0)+'/'+tq.tai_lieu+' đã phân tích','']]){
    const o=aiEl('div','dh-o'+(cls?' '+cls:''));o.append(aiEl('b','',String(n||0)),aiEl('span','',ten),aiEl('small','',phu));so.append(o)}
  const luoi=aiEl('div','dh-luoi');
  for(const [ten,ds] of [['Theo loại',tq.nhom],['Theo bàn làm việc',tq.ban],['Theo ngăn (trạng thái tài liệu)',tq.trang_thai],['Phê duyệt thực tế (bằng chứng trong sổ phiên bản)',tq.duyet],
    ['Cập nhật trên Drive',tq.cap_nhat],['Cách máy nhận biết loại',tq.cach_loai]]){
    const k=aiEl('div','dh-bang'),ul=aiEl('ul'),max=Math.max(1,...(ds||[]).map(x=>x[1]));k.append(aiEl('h4','',ten));
    for(const [x,n] of ds||[]){const li=aiEl('li'),thanh=aiEl('i');thanh.style.width=Math.round(n*100/max)+'%';li.append(aiEl('span','',x),aiEl('b','',String(n)),thanh);ul.append(li)}
    if(!(ds||[]).length)ul.append(aiEl('li','none','Không có'));k.append(ul);luoi.append(k)}
  const ghi=aiEl('p','ai-tt','“Đã xong” là ngăn tài liệu, không phải đã duyệt. Máy chỉ ghi đã duyệt khi sổ phiên bản có bằng chứng: phiên bản được đặt vào ngăn đã duyệt, hay trùng nội dung một bản như vậy.');
  $('dh-tq').replaceChildren(so,luoi,ghi);
  dhVeVd();dhVeBd();dhVeCt();dhQdNapDs();
}
function dhNguon(ds){
  const ul=aiEl('ul','ai-nguon'),theo=new Map();
  for(const s of ds||[]){const k=s.fid+'#'+s.n;if(!theo.has(k))theo.set(k,Object.assign({},s,{cac:[]}));if(s.dong)theo.get(k).cac.push(s)}
  for(const s of theo.values()){
    const li=aiEl('li');li.append(aiEl('b','',s.ten),document.createTextNode(' · phiên bản '+s.n+'/'+s.tong+' · sửa trên Drive '+s.luc+' · '+s.chu_tt+' · '+s.noi+' · File ID '+(s.fid||'không có')));
    if(s.fid){const lk=aiEl('span','ai-lk');lk.append(aiDrive(s.fid),aiNut('Lịch sử phiên bản','dhLs',s.fid));li.append(lk)}
    for(const d of s.cac)li.append(aiEl('q','dh-dong','dòng '+d.dong+': '+d.chu));
    ul.append(li)}
  return ul;
}
function dhVeVd(){
  const vd=dhR.van_de||[],ra=[];
  const loc=x=>dhLoc==='tat_ca'||(dhLoc==='moi'?x.moi:x.muc===dhLoc);
  $('bcdh').querySelectorAll('[data-dh-loc]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.dhLoc===dhLoc)));
  for(const x of vd){
    if(!loc(x))continue;
    const li=aiEl('li','dh-vd-o '+(DH_NANG[x.nang]||'')),dau=aiEl('div','dh-the');
    dau.append(dhChip(x.chu_nang,DH_NANG[x.nang]),dhChip(x.chu_muc,x.muc==='xac_minh'?'dh-tot':'dh-vang'),dhChip(x.moi?'Mới':'Đã báo từ '+x.tu,x.moi?'dh-moi':''),dhChip(x.ten_kieu));
    for(const g of x.nhom||[])dau.append(dhChip(g,'dh-nhom'));
    const ct=aiEl('details');ct.append(aiEl('summary','','Nguồn và bằng chứng ('+(x.nguon||[]).length+')'),dhNguon(x.nguon));
    const nut=aiEl('div','dh-nut');nut.append(dhQdNut(x));
    li.append(dau,aiEl('p','dh-chu',x.chu),ct,nut);ra.push(li)}
  if(!ra.length)ra.push(aiEl('li','none',vd.length?'Không có vấn đề nào khớp bộ lọc.':'Không thấy vấn đề nào theo các luật của máy.'));
  $('dh-vd').replaceChildren(...ra);$('dh-vd-dem').textContent=vd.length+' vấn đề';
}
function dhVeBd(){
  const bd=dhR.bien_dong||{},o=$('dh-bd'),dem=aiEl('div','dh-the'),ten={moi:'Tài liệu mới',noi_dung:'Nội dung thay đổi',chuyen:'Di chuyển, đổi tên, chuyển ngăn',duyet:'Đặt vào ngăn đã duyệt',rut:'Rút khỏi ngăn đã duyệt',mat:'Không còn trong nguồn'};
  for(const [k,n] of Object.entries(bd.dem||{}))if(n)dem.append(dhChip(ten[k]+': '+n,k==='mat'||k==='rut'?'dh-vang':''));
  if(!bd.tong){o.replaceChildren(dhRong('Không có thay đổi nào trong '+(bd.ngay||7)+' ngày qua.'));return}
  const ul=aiEl('ul','dh-bd-ds');
  for(const x of bd.ds||[]){const li=aiEl('li');li.append(aiEl('time','',x.luc),dhChip(x.chu_loai,x.loai==='mat'||x.loai==='rut'?'dh-vang':''),aiEl('b','',x.ten),
    aiEl('small','',x.viec+' · phiên bản '+x.n+'/'+x.tong+' · '+x.noi+' · File ID '+x.fid));const lk=aiEl('span','ai-lk');lk.append(aiDrive(x.fid),aiNut('Lịch sử','dhLs',x.fid));li.append(lk);ul.append(li)}
  o.replaceChildren(dem,ul);if(bd.tong>(bd.ds||[]).length)o.append(aiEl('p','ai-tt','Còn '+(bd.tong-bd.ds.length)+' thay đổi cũ hơn không hiện.'));
}
function dhVeCt(){
  const j=dhR,o=$('dh-ct'),ra=[];
  ra.push(aiEl('p','ai-tt','Nhóm theo khách hàng, đối tác, dự án, công trình máy thấy nguyên văn trong chữ tài liệu. '+(j.chua_nhom?j.chua_nhom+' tài liệu chưa xác định được nhóm.':'')));
  for(const g of j.nhom||[]){
    const d=aiEl('details','dh-nhom-o'),s=aiEl('summary');s.append(aiEl('b','',g.ten),document.createTextNode(' · '+g.chu_kieu+' · '+g.tai_lieu.length+' tài liệu · '+g.so_van_de+' vấn đề'+(g.cao?' ('+g.cao+' mức cao)':'')));
    const ul=aiEl('ul','ai-nguon');
    for(const t of g.tai_lieu){const li=aiEl('li');li.append(aiEl('b','',t.ten),document.createTextNode(' · '+t.loai+' · '+t.chu_tt+' · '+t.chu_duyet+' · phiên bản '+t.n+'/'+t.tong+' · sửa '+t.luc));
      const lk=aiEl('span','ai-lk');lk.append(aiDrive(t.fid),aiNut('Lịch sử','dhLs',t.fid));li.append(lk);ul.append(li)}
    d.append(s,ul);ra.push(d)}
  if(!(j.nhom||[]).length)ra.push(dhRong('Chưa xác định được công trình, dự án hay khách hàng nào từ chữ tài liệu.'));
  if((j.chua_xet||[]).length){const d=aiEl('details'),ul=aiEl('ul','ai-nguon');d.append(aiEl('summary','','Chưa phân tích được ('+j.chua_xet.length+')'));
    for(const x of j.chua_xet)ul.append(aiEl('li','',x.ten+' · phiên bản '+x.n+'/'+x.tong+' · '+x.chu_ly_do+' · File ID '+x.fid));d.append(ul);ra.push(d)}
  const d=aiEl('details'),pre=aiEl('pre','dh-chu-bc',j.chu||''),chep=aiEl('button','btn','Chép bản chữ');chep.type='button';
  chep.addEventListener('click',()=>{navigator.clipboard&&navigator.clipboard.writeText(j.chu||'').then(()=>toast('Đã chép báo cáo.'),()=>toast('Không chép được.',true))});
  d.append(aiEl('summary','','Bản báo cáo chữ (máy lập, có nguồn từng nhận định)'),chep,pre);ra.push(d);
  o.replaceChildren(...ra);
}
function dhVeNx(nx){
  const o=$('dh-nx');if(!nx){o.hidden=true;o.replaceChildren();return}o.hidden=false;
  if(nx.error){o.replaceChildren(aiEl('h3','','Nhận xét của AI'),aiEl('p','ai-tt ai-xau',nx.error));return}
  if(nx.dang){o.replaceChildren(aiEl('h3','','Nhận xét của AI'),aiEl('p','ai-tt','Claude đang viết nhận xét từ báo cáo máy lập, máy kiểm từng câu… Có thể mất vài phút.'));return}
  const ra=[aiEl('h3','','Nhận xét của AI')];
  if(nx.xac_minh){ra.push(aiEl('span','ai-the ai-dat','Đã qua bước kiểm của máy: mỗi câu có mã bằng chứng, con số đúng phiên bản được dẫn'),aiEl('pre','ai-tl',nx.tra_loi||''));
    if((nx.nguon||[]).length){const ul=aiEl('ul','ai-nguon');nx.nguon.forEach(x=>ul.append(aiEl('li','',x)));ra.push(aiEl('h4','','Nguồn máy ghi theo mã'),ul)}}
  else ra.push(aiEl('span','ai-the ai-khong','Không đạt bước kiểm của máy sau '+(nx.lan||0)+' lần: máy không đưa chữ nào của Claude ra. Báo cáo máy lập bên dưới vẫn đúng.'));
  ra.push(aiEl('p','ai-tt','Viết lúc '+nx.luc+(nx.luu?'; đã lưu cho đúng dữ liệu này, bấm lại không gọi Claude lần nữa.':'.')));
  o.replaceChildren(...ra);
}
async function dhNhanXet(){
  const b=$('dh-ai');if(b.disabled)return;b.disabled=true;dhVeNx({dang:true});$('dh-nx').scrollIntoView({behavior:'smooth',block:'nearest'});
  const j=await aiPost({viec:'nhan_xet_dh'});b.disabled=false;dhVeNx(j);
}
if($('bcdh')){
  $('dh-moi').addEventListener('click',dhNap);
  $('dh-ai').addEventListener('click',dhNhanXet);
  $('bcdh').addEventListener('click',ev=>{
    const l=ev.target.closest('[data-dh-loc]');if(l){dhLoc=l.dataset.dhLoc;if(dhR&&!dhR.trong)dhVeVd();return}
    const h=ev.target.closest('[data-dh-ls]');if(h&&$('the-aitl')){$('the-aitl').click();aiLichSu(h.dataset.dhLs)}});
  dhSan=true;
}
