
/* ================= AI tài liệu: hỏi tài liệu Drive, so sánh, phát hiện thiếu và bất thường, lịch sử và đối chiếu phiên bản, kiểm nguồn =================
   Máy chủ xét quyền ở mỗi lần gọi /api/tai-lieu: chỉ quản trị viên có phiên (dang_nhap.duoc_quan_tri). Trang không giữ quyền nào, chỉ bày đúng
   kết quả máy chủ gửi; mọi chữ từ tài liệu đi qua textContent. */
var aiDs=[],aiChon=[],aiToiDa=4,aiDang=false,aiMo=false,aiLs=null,aiSan;   /* aiSan: đã gắn xong các nút (cuối tệp) */
const AI_TT={'dang-lam':'Đang làm','cho-duyet':'Chờ duyệt','da-xong':'Đã xong (chưa phải đã duyệt)','da-duyet':'Đã duyệt','da-rut':'Đã bị rút khỏi ngăn đã duyệt',
  'sua-sau-duyet':'Sửa sau khi duyệt, chưa duyệt lại','ngoai-ngan':'Nằm ngoài ba ngăn','mat':'Không còn trên Drive','':'Không thuộc ngăn nào'};
function aiPost(b){return fetch('/api/tai-lieu',{method:'POST',headers:{'Content-Type':'application/json','X-DauNao':'1'},body:JSON.stringify(b)})
  .then(r=>r.json()).catch(()=>({error:'Không gọi được máy chủ.'}))}
function aiEl(tag,cls,chu){const e=document.createElement(tag);if(cls)e.className=cls;if(chu!=null)e.textContent=chu;return e}
function aiNut(chu,data,giaTri){const b=aiEl('button','btn',chu);b.type='button';b.dataset[data]=giaTri;return b}
function aiDrive(fid){const a=aiEl('a','',' Mở trên Drive');a.href='https://drive.google.com/open?id='+encodeURIComponent(fid);a.target='_blank';a.rel='noopener noreferrer';return a}
function renderAiTl(){
  const el=$('aitl');if(!el||!aiSan)return;const an=!live||!!tramOn;if(el.hidden!==an)el.hidden=an;
  if(!an&&!aiMo&&!el.classList.contains('an')){aiMo=true;aiNap()}       /* mở thẻ lần đầu: hỏi máy chủ trạng thái và danh mục */
}
function aiKhoa(chu){const t=$('ai-tt');t.textContent=chu;t.classList.add('ai-xau');
  ['ai-hoi','ai-ss','ai-dc'].forEach(id=>{$(id).disabled=true});$('aitl').querySelectorAll('[data-kieu]').forEach(b=>{b.disabled=true})}
function aiBan(dang){$('ai-hoi').disabled=dang;$('aitl').querySelectorAll('[data-kieu]').forEach(b=>{b.disabled=dang});aiNutSs()}
async function aiNap(){
  const t=$('ai-tt');t.classList.remove('ai-xau');t.textContent='Đang hỏi máy chủ…';
  const j=await aiPost({viec:'trang_thai'});
  if(j.error){aiKhoa(j.error);return}          /* không có quyền: báo, không hỏi lại mỗi nhịp; tải lại trang sau khi đăng nhập */
  aiToiDa=j.toi_da_chon||4;const ai=j.ai||{};
  if(!j.tri_thuc){aiKhoa('Kho tri thức đang tắt (tri_thuc_hoi trong cau-hinh.json) nên chưa hỏi, so sánh hay xem lịch sử tài liệu được. '+(j.du_lieu||''));return}
  t.textContent='Đã đăng nhập quản trị. '+(j.claude?'':'Chưa thấy Claude CLI trên máy host: chỉ có kết quả máy lập. ')+'Hôm nay đã gọi AI '+(ai.so||0)
    +(ai.tran?'/'+ai.tran:'')+' lần. '+(j.du_lieu||'');
  aiBan(false);aiDanhMuc();
}
async function aiDanhMuc(){
  const ds=$('ai-ds');ds.replaceChildren(aiEl('li','none','Đang đọc sổ phiên bản Drive…'));
  const j=await aiPost({viec:'danh_muc'});
  if(j.error){ds.replaceChildren(aiEl('li','none',j.error));return}
  aiDs=j.ds||[];aiChon=aiChon.filter(f=>aiDs.some(x=>x.fid===f));
  $('ai-dem').textContent=(j.tong||0)+' tài liệu'+(j.tong>aiDs.length?', hiện '+aiDs.length+' tài liệu có hoạt động gần nhất':'');aiVeDs();
}
function aiVeDs(){
  const ds=$('ai-ds'),loc=norm($('ai-loc').value||''),chiMat=!!($('ai-mat')&&$('ai-mat').checked),ra=[];
  for(const x of aiDs){
    if(chiMat&&x.trang_thai!=='mat')continue;
    if(loc&&norm([x.ten,x.noi,x.chu_tt,x.loai].join(' ')).indexOf(loc)<0)continue;
    const li=aiEl('li'),lb=aiEl('label'),o=aiEl('input'),c=aiEl('span');
    o.type='checkbox';o.dataset.chon=x.fid;o.checked=aiChon.indexOf(x.fid)>=0;o.setAttribute('aria-label','Chọn '+x.ten+' để so sánh');
    c.append(aiEl('span','ai-ten',x.ten),aiEl('small','',x.chu_tt+(x.mat?' từ '+x.mat:'')+' · phiên bản '+x.n+'/'+x.tong+' · sửa '+x.luc+' · '+x.noi+(x.loai?' · '+x.loai:'')));
    if(x.mot_phan)c.append(aiEl('small','ai-mp',x.mot_phan+': chưa kết luận thiếu thông tin từ phần chưa đọc'));
    lb.append(o,c);li.append(lb,aiNut('Lịch sử','ls',x.fid));ra.push(li);
  }
  if(!ra.length)ra.push(aiEl('li','none',aiDs.length?(chiMat?'Không có tài liệu nào khớp bộ lọc trong số tài liệu không còn trên Drive.':'Không có tài liệu nào khớp bộ lọc.'):'Chưa có tài liệu Drive nào trong sổ phiên bản. Khi máy chủ kéo được tài liệu thật, danh sách hiện ở đây.'));
  ds.replaceChildren(...ra);aiNutSs();
}
function aiNutSs(){const b=$('ai-ss'),n=aiChon.length;b.disabled=aiDang||n<2;b.textContent=n>=2?'So sánh '+n+' tài liệu đã chọn':'Chọn 2 tới '+aiToiDa+' tài liệu để so sánh'}
async function aiHoi(b,tieu){
  if(aiDang)return;aiDang=true;aiBan(true);
  const kq=$('ai-kq');kq.hidden=false;kq.replaceChildren(aiEl('h3','',tieu),aiEl('p','ai-tt','Đang xét tài liệu và kiểm câu trả lời… Có thể mất vài phút.'));
  kq.scrollIntoView({behavior:'smooth',block:'nearest'});
  const j=await aiPost(b);aiDang=false;aiBan(false);aiVeKq(j,tieu);
}
function aiVeKq(j,tieu){
  const kq=$('ai-kq'),t=j.tri_thuc||{},ra=[aiEl('h3','',tieu)];
  if(j.error){ra.push(aiEl('p','ai-tt ai-xau',j.error));kq.replaceChildren(...ra);return}
  let the=['','Chưa đủ dữ liệu: không có tài liệu nào khớp'];
  if(t.phan_tich)the=t.xac_minh?['ai-dat','Kết quả máy lập, nhận xét của Claude đã qua bước kiểm']:['ai-may','Kết quả máy lập từ tài liệu (không có nhận xét Claude đạt bước kiểm)'];
  else if(t.liet_ke)the=['ai-may','Danh sách máy lập thẳng từ sổ phiên bản, không qua Claude'];
  else if(t.xac_minh===true)the=['ai-dat','Đã kiểm chứng: mỗi câu có mã bằng chứng, con số đúng phiên bản được dẫn'];
  else if(t.xac_minh===false&&t.lan)the=['ai-khong','Không đạt bước kiểm: máy không đưa câu trả lời của Claude ra'];
  ra.push(aiEl('span','ai-the '+the[0],the[1]),aiEl('pre','ai-tl',j.answer||''));
  const dan=(t.kiem&&t.kiem.dan)||[],bc=t.bang_chung||[],lk=t.liet_ke||[];
  if(bc.length||lk.length){
    ra.push(aiEl('h4','','Nguồn máy ghi'+(dan.length?' (viền màu: mã câu trả lời đã dẫn)':'')));
    const ul=aiEl('ul','ai-nguon');
    for(const m of bc){const li=aiEl('li',dan.indexOf(m.ma)>=0?'ai-dan':'');
      li.append(aiEl('b','','['+m.ma+'] '+m.ten),document.createTextNode(' · phiên bản '+m.n+'/'+m.tong+(m.hien_tai===false?' (bản cũ)':'')+' · sửa '+(m.luc||'')+' · '+(m.drive||'')
        +' · '+(AI_TT[m.trang_thai]||m.trang_thai||'')+(m.khop?' · trùng nội dung ['+m.khop+']':'')+(m.rut?' · bị rút '+m.rut:'')+(m.mat?' · không còn trên Drive từ '+m.mat:'')
        +' · File ID '+(m.fid||'không có')));
      if(m.mot_phan)li.append(aiEl('small','ai-mp',' '+m.mot_phan));
      if(m.fid){const s=aiEl('span','ai-lk');s.append(aiNut('Lịch sử','ls',m.fid),aiDrive(m.fid));li.append(s)}ul.append(li)}
    for(const x of lk){const li=aiEl('li');li.append(aiEl('b','','['+x.ma+'] '+x.ten),document.createTextNode(' · '+(x.chu_tt||x.viec||'')+' · phiên bản '+x.n+'/'+x.tong
      +' · '+x.luc+' · '+x.noi+' · File ID '+x.fid));const s=aiEl('span','ai-lk');s.append(aiNut('Lịch sử','ls',x.fid),aiDrive(x.fid));li.append(s);ul.append(li)}
    ra.push(ul);
  }
  if(t.kiem){const k=t.kiem,loi=[];if(k.thieu_dan&&k.thieu_dan.length)loi.push(k.thieu_dan.length+' câu thiếu mã');if(k.so_khong_co&&k.so_khong_co.length)loi.push('số không có trong tài liệu: '+k.so_khong_co.join(', '));
    if(k.so_sai_nguon&&k.so_sai_nguon.length)loi.push('số dẫn sai phiên bản: '+k.so_sai_nguon.join(', '));if(k.ma_la&&k.ma_la.length)loi.push('mã không có thật: '+k.ma_la.join(', '));
    if(k.nguon_tu_viet&&k.nguon_tu_viet.length)loi.push(k.nguon_tu_viet.length+' câu tự viết thông tin nguồn');
    ra.push(aiEl('p','ai-tt','Bước kiểm của máy'+(t.lan?' ('+t.lan+' lần gọi Claude)':'')+': '+(loi.length?loi.join('; '):'đạt')+(dan.length?'. Mã đã dẫn: '+dan.join(', '):'')+'.'))}
  if(t.chu_bang_chung){const d=aiEl('details');d.append(aiEl('summary','','Bằng chứng máy đưa cho Claude (đúng chữ, để kiểm nguồn)'),aiEl('pre','',t.chu_bang_chung));ra.push(d)}
  kq.replaceChildren(...ra);
}
async function aiLichSu(fid){
  const p=$('ai-ls'),ds=$('ai-ls-ds');p.hidden=false;aiLs=null;$('ai-dc').disabled=true;$('ai-dc-kq').replaceChildren();
  ds.replaceChildren(aiEl('li','none','Đang đọc sổ phiên bản…'));p.scrollIntoView({behavior:'smooth',block:'nearest'});
  const j=await aiPost({viec:'lich_su',fid});
  if(j.error){$('ai-ls-t').textContent='Lịch sử phiên bản';$('ai-ls-p').textContent='';ds.replaceChildren(aiEl('li','none',j.error));return}
  aiLs=j;$('ai-ls-t').textContent=j.ten;$('ai-ls-p').replaceChildren(document.createTextNode(j.chu_tt+' · '+j.noi+' · File ID '+j.fid+(j.mat?' · không còn trên Drive từ '+j.mat:'')+'. '),aiDrive(j.fid));
  const ra=j.ban.map((v,i)=>{const li=aiEl('li');
    li.append(aiEl('b','','Phiên bản '+v.n+'/'+v.tong+(v.hien_tai?' (đang có)':'')),aiEl('small','','Sửa trên Drive '+v.luc+' · máy chủ nhận '+v.thay+' · '+v.chu_tt+' · SHA-256 '+v.sha+'…'
      +(v.duyet_luc?' · vào ngăn đã duyệt '+v.duyet_luc:'')+(v.rut?' · bị rút '+v.rut:'')+(v.bi_sua?' · bị sửa trong ngăn đã duyệt '+v.bi_sua:'')+(v.con_ban?'':' · bản chép trên máy chủ hỏng hay mất')),
      v.mot_phan?aiEl('small','ai-mp',v.mot_phan):'',
      aiEl('small','',v.lich.map(o=>o.chu_tt+' ('+o.noi+(o.ten!==v.ten?', tên '+o.ten:'')+') từ '+o.luc).join(' → ')));
    const c=aiEl('span','ai-chon');
    for(const [ten,nhan,mac] of [['ai-a','So từ',i===1],['ai-b','Tới',i===0]]){const l=aiEl('label'),r=aiEl('input');r.type='radio';r.name=ten;r.value=v.n;r.checked=mac;r.disabled=!v.con_ban;l.append(r,document.createTextNode(' '+nhan));c.append(l)}
    if(v.con_ban){const lb=aiNut('Lấy bản này ra','lay',v.n);lb.title='Chép đúng phiên bản này ra thư mục trên máy host để tự đưa lại lên Drive (máy chủ không ghi gì lên Drive)';c.append(lb)}
    li.append(c);return li});
  ds.replaceChildren(...(ra.length?ra:[aiEl('li','none','Tài liệu này chưa có phiên bản nào bạn được đọc.')]));$('ai-dc').disabled=j.ban.length<2;
}
async function aiLayBan(n,b){       /* khôi phục: máy chủ chép phiên bản đã giữ ra thư mục ngoài kho; người điều hành tự kéo lên Drive */
  if(!aiLs)return;const o=$('ai-dc-kq');b.disabled=true;o.replaceChildren(aiEl('p','ai-tt','Đang lấy phiên bản '+n+' ra…'));
  const j=await aiPost({viec:'lay_ban',fid:aiLs.fid,n});b.disabled=false;
  if(j.error){o.replaceChildren(aiEl('p','ai-tt ai-xau',j.error));return}
  o.replaceChildren(aiEl('p','ai-tt',j.msg),aiNut('Mở thư mục trên máy host','mokp','1'));
}
async function aiDoiChieu(){
  if(!aiLs)return;const a=$('aitl').querySelector('input[name="ai-a"]:checked'),b=$('aitl').querySelector('input[name="ai-b"]:checked'),o=$('ai-dc-kq');
  if(!a||!b||a.value===b.value){o.replaceChildren(aiEl('p','ai-tt ai-xau','Chọn hai phiên bản khác nhau: một ở cột So từ, một ở cột Tới.'));return}
  $('ai-dc').disabled=true;o.replaceChildren(aiEl('p','ai-tt','Đang đối chiếu…'));
  const j=await aiPost({viec:'doi_chieu',fid:aiLs.fid,a:+a.value,b:+b.value});$('ai-dc').disabled=false;
  if(j.error){o.replaceChildren(aiEl('p','ai-tt ai-xau',j.error));return}
  const ra=[aiEl('b','','Phiên bản '+j.cu.n+'/'+j.cu.tong+' (sửa '+j.cu.luc+', '+j.cu.chu_tt+') → phiên bản '+j.moi.n+'/'+j.moi.tong+' (sửa '+j.moi.luc+', '+j.moi.chu_tt+')')];
  if(j.cung_sha)ra.push(aiEl('p','ai-tt','Hai phiên bản giống hệt nhau (cùng SHA-256).'));
  else if(j.giong_chu)ra.push(aiEl('p','ai-tt','Chữ bên trong giống hệt nhau; chỉ khác định dạng hay phần không phải chữ.'));
  const sl=j.so_lieu||{},dong=[];
  for(const x of sl.doi||[])dong.push(x.nhan+': '+x.cu+' → '+x.moi+(x.don_vi?' '+x.don_vi:'')+(x.pt?' ('+x.pt+')':''));
  for(const x of sl.them||[])dong.push(x.nhan+': thêm '+x.so+(x.don_vi?' '+x.don_vi:''));
  for(const x of sl.bo||[])dong.push(x.nhan+': bỏ '+x.so+(x.don_vi?' '+x.don_vi:''));
  if(dong.length){ra.push(aiEl('h4','','Con số có nhãn đã đổi (máy so, % do máy tính)'));const ul=aiEl('ul','ai-nguon');dong.forEach(d=>ul.append(aiEl('li','',d)));ra.push(ul)}
  if((j.dong||[]).length){ra.push(aiEl('h4','','Các dòng khác nhau (− bản cũ, + bản mới)'));const ol=aiEl('ol','ai-dong');
    for(const [k,d] of j.dong)ol.append(aiEl('li',k==='-'?'ai-tru':k==='+'?'ai-cong':k==='@'?'ai-cach':'',k==='@'?'…':(k==='-'?'− ':k==='+'?'+ ':'  ')+d));ra.push(ol);
    if(j.het)ra.push(aiEl('p','ai-tt','Còn dòng khác nữa: chỉ hiện '+j.dong.length+' dòng đầu.'))}
  ra.push(aiEl('p','ai-tt',j.du_lieu||''));o.replaceChildren(...ra);
}
if($('aitl')){
  $('ai-f').addEventListener('submit',ev=>{ev.preventDefault();const q=$('ai-q').value.trim();if(!q){$('ai-q').focus();return}aiHoi({viec:'hoi',q},'Hỏi: '+q)});
  $('ai-q').addEventListener('keydown',ev=>{if(ev.key==='Enter'&&(ev.ctrlKey||ev.metaKey)){ev.preventDefault();$('ai-f').requestSubmit()}});
  $('ai-loc').addEventListener('input',aiVeDs);
  if($('ai-mat'))$('ai-mat').addEventListener('change',aiVeDs);
  $('ai-ss').addEventListener('click',()=>{const q=$('ai-q').value.trim(),n=aiChon.length;if(n<2)return;aiHoi({viec:'so_sanh',fid:aiChon.slice(),q},'So sánh '+n+' tài liệu'+(q?': '+q:''))});
  $('ai-dc').addEventListener('click',aiDoiChieu);
  $('aitl').addEventListener('change',ev=>{const o=ev.target.closest('[data-chon]');if(!o)return;const f=o.dataset.chon;
    if(o.checked){if(aiChon.length>=aiToiDa){o.checked=false;toast('Mỗi lần so sánh tối đa '+aiToiDa+' tài liệu.',true);return}aiChon.push(f)}else aiChon=aiChon.filter(x=>x!==f);aiNutSs()});
  $('aitl').addEventListener('click',ev=>{const k=ev.target.closest('[data-kieu]');if(k){const q=$('ai-q').value.trim();aiHoi({viec:'phan_tich',kieu:k.dataset.kieu,q},k.textContent+(q?': '+q:''));return}
    const lb=ev.target.closest('[data-lay]');if(lb){aiLayBan(+lb.dataset.lay,lb);return}
    if(ev.target.closest('[data-mokp]')){hostAct({do:'open',target:'khoi-phuc'},'kho');return}
    const l=ev.target.closest('[data-ls]');if(l)aiLichSu(l.dataset.ls)});
  aiSan=true;
}
