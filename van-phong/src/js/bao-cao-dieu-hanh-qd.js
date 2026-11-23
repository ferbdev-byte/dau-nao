
/* ================= Hỗ trợ ra quyết định, trong thẻ Báo cáo điều hành: phân tích sâu một vấn đề khi quản trị viên bấm =================
   Máy chủ (thienkhu/quyet_dinh.py) gọi Claude, kiểm cấu trúc, mã và con số, lưu theo dữ liệu; bấm lại khi dữ liệu chưa đổi thì trả bản đã lưu. Bản
   phân tích chỉ để tham khảo, không phải quyết định đã phê duyệt; trang không có nút làm việc nào trong các phương án. */
var dhQdDang=false,dhQdHien=null;
const DH_QD_PHAN=[['du_kien','Dữ kiện có chứng cứ: AI nêu, có dẫn mã; máy chỉ kiểm mã và con số, đối chiếu dòng bằng chứng bên dưới','dh-moi'],
  ['nguyen_nhan','Nguyên nhân AI nêu, có dẫn chứng cứ: máy chỉ kiểm mã và con số, chưa xác minh quan hệ nhân quả','dh-moi'],
  ['nhan_dinh','Nhận định của AI: suy luận, chưa xác minh','dh-vang'],['anh_huong','Ảnh hưởng có thể xảy ra: suy luận của AI, chưa xác minh','dh-vang']];
const DH_QD_PA=[['uu_diem','Ưu điểm'],['han_che','Hạn chế'],['rui_ro','Rủi ro'],['dieu_kien','Điều kiện áp dụng']];
function dhQdNut(x){const c=(dhR&&dhR.qd||{})[x.khoa];return aiNut(c?'Xem phân tích AI đã lưu ('+c.luc+')':'Phân tích sâu (AI)',c?'dhQdXem':'dhQd',c?c.id:x.khoa)}
function dhQdDs(ten,ds,cls){const k=aiEl('div','dh-qd-muc');k.append(dhChip(ten,cls));const ul=aiEl('ul');for(const c of ds||[])ul.append(aiEl('li','',c));
  if(!(ds||[]).length)ul.append(aiEl('li','none','Không có'));k.append(ul);return k}
function dhQdVe(j){
  const o=$('dh-qd');o.hidden=false;const ra=[aiEl('h3','','Phân tích hỗ trợ quyết định')];
  if(j.dang){ra.push(aiEl('p','ai-tt','Claude đang phân tích vấn đề từ bằng chứng, máy kiểm từng câu… Có thể mất vài phút.'));o.replaceChildren(...ra);return}
  if(j.error){ra.push(aiEl('p','ai-tt ai-xau',j.error));o.replaceChildren(...ra);return}
  dhQdHien=j;const vd=j.van_de||{},the=aiEl('div','dh-the');
  the.append(dhChip(vd.chu_nang||'',DH_NANG[vd.nang]),dhChip(vd.chu_muc||'',vd.muc==='xac_minh'?'dh-tot':'dh-vang'),dhChip(vd.ten_kieu||''),
    dhChip(j.chu_trang||'',j.trang==='hien_hanh'?'dh-tot':'dh-vang'),dhChip(j.luu?'Bản đã lưu lúc '+j.luc:'Vừa phân tích lúc '+j.luc,'dh-moi'));
  ra.push(aiEl('span','ai-the ai-may',j.tham_khao||'Bản phân tích tham khảo, không phải quyết định đã phê duyệt.'),aiEl('p','dh-chu','Vấn đề: '+(vd.chu||'')),the);
  const k=j.ket;
  if(!j.xac_minh||!k){ra.push(aiEl('span','ai-the ai-khong','Không đạt bước kiểm của máy sau '+(j.lan||0)+' lần gọi: máy không đưa chữ nào của Claude ra.'));
    if((j.loi_kiem||[]).length){const d=aiEl('details');d.append(aiEl('summary','','Loại lỗi máy thấy'));const ul=aiEl('ul','ai-nguon');j.loi_kiem.forEach(x=>ul.append(aiEl('li','',x)));d.append(ul);ra.push(d)}}
  else{
    if(!k.du_co_so)ra.push(aiEl('span','ai-the ai-khong','Không đủ cơ sở để đề xuất phương án: xem thông tin còn thiếu bên dưới. Máy không tự đặt số liệu, chi phí hay kết luận.'));
    ra.push(aiEl('p','ai-tt','Máy chỉ kiểm mã bằng chứng có thật và mọi con số có trong đúng phiên bản được dẫn; điều đó KHÔNG có nghĩa nội dung AI diễn giải đã được xác minh. '
      +'Phần có chứng cứ (xanh dương) cần đối chiếu dòng bằng chứng; phần suy luận (vàng) chưa được xác minh.'));
    const luoi=aiEl('div','dh-qd-luoi');for(const [khoa,ten,cls] of DH_QD_PHAN)luoi.append(dhQdDs(ten,k[khoa],cls));ra.push(luoi);
    if((k.phuong_an||[]).length){const pa=aiEl('div','dh-pa');
      k.phuong_an.forEach((p,i)=>{const c=aiEl('div','dh-pa-o');c.append(aiEl('h4','','Phương án '+(i+1)+': '+p.ten),aiEl('p','dh-chu',p.mo_ta||''));
        for(const [khoa,ten] of DH_QD_PA)c.append(dhQdDs(ten,p[khoa],khoa==='rui_ro'?'dh-cao':''));pa.append(c)});
      ra.push(aiEl('h4','','Phương án tham khảo do AI đề xuất, chưa xác minh: người điều hành cân nhắc và tự quyết định (máy không làm việc nào trong đây)'),pa)}
    ra.push(dhQdDs('Thông tin còn thiếu',k.thieu,'dh-vang'))}
  const bc=j.bang_chung||[];
  if(bc.length){const d=aiEl('details');d.open=!!j.xac_minh;d.append(aiEl('summary','','Bằng chứng: tài liệu, File ID, phiên bản, nội dung ('+bc.length+')'));const ul=aiEl('ul','ai-nguon');
    for(const m of bc){const li=aiEl('li',m.dan?'ai-dan':'');li.append(aiEl('b','','['+m.ma+'] '+m.ten),document.createTextNode(' · phiên bản '+m.n+'/'+m.tong+' · sửa trên Drive '+m.luc+' · '+m.chu_tt+' · '+m.noi+' · File ID '+(m.fid||'không có')));
      if(m.fid){const lk=aiEl('span','ai-lk');lk.append(aiDrive(m.fid),aiNut('Lịch sử phiên bản','dhLs',m.fid));li.append(lk)}
      const dd=aiEl('details');dd.append(aiEl('summary','',(m.toan_van?'Toàn văn máy đưa Claude':'Các dòng máy đưa Claude')+' ('+m.dong.length+' dòng)'));
      for(const x of m.dong)dd.append(aiEl('q','dh-dong',x));li.append(dd);ul.append(li)}
    d.append(ul);ra.push(d)}
  const cuoi=aiEl('div','dh-nut');
  if(j.trang!=='khong_con'){const b=aiNut('Phân tích lại (gọi Claude)','dhQdLai',j.khoa);b.title='Tính vào trần lần gọi mỗi ngày';cuoi.append(b)}
  ra.push(cuoi,aiEl('p','ai-tt',(j.du_lieu||'')+' '+dhQdTran()));
  o.replaceChildren(...ra);
}
function dhQdTran(){const t=dhR&&dhR.qd_tran;return t?'Hôm nay đã gọi Claude '+t.goi+(t.tran?'/'+t.tran:'')+' lần cho phân tích quyết định.':''}
async function dhQd(b,cuon){
  if(dhQdDang)return;dhQdDang=true;dhQdVe({dang:true});if(cuon)$('dh-qd').scrollIntoView({behavior:'smooth',block:'start'});
  const j=await aiPost(b);dhQdDang=false;
  if(!j.error&&j.id&&dhR){dhR.qd=dhR.qd||{};dhR.qd[j.khoa]={id:j.id,luc:j.luc,xac_minh:j.xac_minh};if(!j.luu&&dhR.qd_tran)dhR.qd_tran.goi+=(j.lan||0);dhVeVd();dhQdNapDs()}
  dhQdVe(j);if(cuon)$('dh-qd').scrollIntoView({behavior:'smooth',block:'start'});
}
async function dhQdNapDs(){
  const o=$('dh-qd-ds');if(!o)return;const j=await aiPost({viec:'qd_ds'});
  if(j.error){o.replaceChildren(aiEl('li','none',j.error));return}
  $('dh-qd-dem').textContent=(j.ds||[]).length+' bản · hôm nay gọi Claude '+j.goi+(j.tran?'/'+j.tran:'')+' lần';
  const ra=(j.ds||[]).map(x=>{const li=aiEl('li'),t=aiEl('div','dh-the');
    t.append(aiEl('time','',x.luc),dhChip(x.xac_minh?(x.du_co_so?x.so_pa+' phương án':'Không đủ cơ sở'):'Không đạt bước kiểm',x.xac_minh?'dh-tot':'dh-xau'),
      dhChip(x.chu_trang,x.trang==='hien_hanh'?'':'dh-vang'),dhChip((x.van_de||{}).ten_kieu||''));
    li.append(t,aiEl('p','dh-chu',(x.van_de||{}).chu||''),aiNut('Xem','dhQdXem',x.id));return li});
  o.replaceChildren(...(ra.length?ra:[aiEl('li','none','Chưa có bản phân tích nào. Bấm "Phân tích sâu (AI)" ở một vấn đề để bắt đầu.')]));
}
if($('bcdh')){
  $('bcdh').addEventListener('click',ev=>{
    const a=ev.target.closest('[data-dh-qd]');if(a){dhQd({viec:'qd_phan_tich',khoa:a.dataset.dhQd},true);return}
    const l=ev.target.closest('[data-dh-qd-lai]');if(l){dhQd({viec:'qd_phan_tich',khoa:l.dataset.dhQdLai,ep:true},false);return}
    const x=ev.target.closest('[data-dh-qd-xem]');if(x)dhQd({viec:'qd_xem',id:x.dataset.dhQdXem},true)});
}
