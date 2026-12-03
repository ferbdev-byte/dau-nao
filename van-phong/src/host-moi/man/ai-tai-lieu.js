/* ================= App Host mới (B38-3A): màn AI tài liệu =================
   Hỏi tài liệu Drive, so sánh, phát hiện thiếu và bất thường, lịch sử và đối chiếu phiên bản, lấy lại một phiên bản, kiểm nguồn. Cùng nghĩa js/ai-tai-lieu.js của trang cũ.
   Máy chủ xét quyền ở mỗi lần gọi /api/tai-lieu (chỉ quản trị viên có phiên); màn không giữ quyền nào, chỉ bày đúng kết quả máy chủ gửi; mọi chữ từ tài liệu đi qua textContent. */
(function(){
'use strict';
const CV=window.HM_CV,h=CV.h;
const AI_TT={'dang-lam':'Đang làm','cho-duyet':'Chờ duyệt','da-xong':'Đã xong (chưa phải đã duyệt)','da-duyet':'Đã duyệt','da-rut':'Đã bị rút khỏi ngăn đã duyệt',
  'sua-sau-duyet':'Sửa sau khi duyệt, chưa duyệt lại','ngoai-ngan':'Nằm ngoài ba ngăn','mat':'Không còn trên Drive','':'Không thuộc ngăn nào'};
const NHANH=[['hop_dong','Hợp đồng còn thiếu thông tin'],['bao_gia','So sánh các báo giá'],['thay_doi','Thay đổi giá, số liệu'],['van_de','Bất thường, mâu thuẫn']];
let G=null,DANG=false;const $=id=>G&&G.goc.querySelector('#'+id);
const tt=(chu,xau)=>h('p.cv-giai'+(xau?'.cv-xau':''),chu);
const nut=(chu,data,v,chinh)=>h('button.dna-nut'+(chinh?'.cv-chinh':''),{type:'button',dataset:{[data]:String(v)}},chu);
const drive=fid=>h('a',{href:'https://drive.google.com/open?id='+encodeURIComponent(fid),target:'_blank',rel:'noopener noreferrer'},' Mở trên Drive');

function mount(goc,apiVo,dh){
  const A=CV.api(apiVo,goc);G={goc,A,dh,ds:[],chon:[],toiDa:4,dang:false,ls:null,the:0};
  const post=b=>A.goi('/api/tai-lieu',b);G.post=post;
  goc.replaceChildren(h('div.cv-man.cv-ai',{onclick:bam,onchange:doi},CV.dau('Hỏi, so sánh, đối chiếu phiên bản tài liệu Drive được phép đọc.'),
    h('p.cv-giai',{id:'ai-tt',role:'status'},'Chỉ quản trị viên đã đăng nhập mới dùng được; máy chủ xét quyền ở mỗi lần hỏi.'),
    h('form.dna-the.cv-giao',{id:'ai-f',novalidate:true,onsubmit:ev=>{ev.preventDefault();const q=$('ai-q').value.trim();if(!q){$('ai-q').focus();return}hoi({viec:'hoi',q},'Hỏi: '+q)}},
      h('label.dna-nhan',{for:'ai-q'},'Hỏi về tài liệu Google Drive được phép đọc'),
      h('textarea',{id:'ai-q',rows:2,maxlength:500,placeholder:'Ví dụ: Báo giá mới nhất cho Minh Long là bao nhiêu, đã duyệt chưa? Câu này cũng dùng khi so sánh các tài liệu đã chọn ở dưới.',
        onkeydown:ev=>{if(ev.key==='Enter'&&(ev.ctrlKey||ev.metaKey)){ev.preventDefault();$('ai-f').requestSubmit()}}}),
      h('div.cv-hang.cv-cuoi',h('span.cv-chips',{role:'group','aria-label':'Phân tích nhiều tài liệu'},NHANH.map(x=>h('button.dna-chip',{type:'button',disabled:true,dataset:{kieu:x[0]}},x[1]))),
        h('button.dna-nut.cv-chinh',{type:'submit',id:'ai-hoi',disabled:true},h('span','Hỏi'),h('kbd','Ctrl ↵')))),
    h('section.dna-the.cv-ai-kq',{id:'ai-kq','aria-live':'polite',hidden:true}),
    h('div.cv-ai-chia',
      h('section.dna-the',{'aria-labelledby':'ai-ds-t'},h('header.cv-hang',h('h3.dna-nhan',{id:'ai-ds-t'},'Tài liệu Drive'),h('small',{id:'ai-dem'})),
        h('label.vh',{for:'ai-loc'},'Lọc tài liệu'),h('input',{id:'ai-loc',type:'search',maxlength:120,placeholder:'Lọc theo tên, nơi, trạng thái',oninput:veDs}),
        h('label.cv-bo',h('input',{id:'ai-mat',type:'checkbox'}),' Chỉ tài liệu không còn trên Drive (bị xoá hay chuyển đi; máy chủ còn giữ bản)'),
        h('ul.cv-ai-ds',{id:'ai-ds'}),h('button.dna-nut.cv-chinh',{type:'button',id:'ai-ss',disabled:true},'So sánh tài liệu đã chọn')),
      h('section.dna-the',{id:'ai-ls','aria-labelledby':'ai-ls-t',hidden:true},h('h3.dna-nhan',{id:'ai-ls-t'},'Lịch sử phiên bản'),h('p.cv-giai',{id:'ai-ls-p'}),
        h('ol.cv-ai-ls-ds',{id:'ai-ls-ds'}),h('button.dna-nut.cv-chinh',{type:'button',id:'ai-dc',disabled:true},'Đối chiếu hai phiên bản đã chọn'),h('div',{id:'ai-dc-kq','aria-live':'polite'})))));
  nap();
}
function unmount(){if(G)G.goc.replaceChildren();G=null}

function khoa(chu){const t=$('ai-tt');t.textContent=chu;t.classList.add('cv-xau');['ai-hoi','ai-ss','ai-dc'].forEach(id=>{$(id).disabled=true});G.goc.querySelectorAll('[data-kieu]').forEach(b=>{b.disabled=true})}
function ban(dang){dang=dang||DANG;$('ai-hoi').disabled=dang;G.goc.querySelectorAll('[data-kieu]').forEach(b=>{b.disabled=dang});nutSs()}   /* DANG: một lượt hỏi AI còn chạy (kể cả từ lần mở màn trước): không gửi thêm lượt tốn hạn mức */
async function nap(){
  const g=G,j=await g.post({viec:'trang_thai'});if(G!==g)return;
  if(j.error){khoa(j.error);return}          /* không có quyền: báo, không hỏi lại; mở lại màn sau khi đăng nhập */
  g.toiDa=j.toi_da_chon||4;const ai=j.ai||{};
  if(!j.tri_thuc){khoa('Kho tri thức đang tắt (tri_thuc_hoi trong cau-hinh.json) nên chưa hỏi, so sánh hay xem lịch sử tài liệu được. '+(j.du_lieu||''));return}
  $('ai-tt').textContent='Đã đăng nhập quản trị. '+(j.claude?'':'Chưa thấy Claude CLI trên máy host: chỉ có kết quả máy lập. ')+'Hôm nay đã gọi AI '+(ai.so||0)+(ai.tran?'/'+ai.tran:'')+' lần. '+(j.du_lieu||'');
  g.san=true;ban(false);danhMuc();   /* san: lần mở này đã đọc trạng thái được, mới bật nút */
}
async function danhMuc(){
  const g=G;$('ai-ds').replaceChildren(h('li.cv-mo','Đang đọc sổ phiên bản Drive…'));
  const j=await g.post({viec:'danh_muc'});if(G!==g)return;
  if(j.error){$('ai-ds').replaceChildren(h('li.cv-mo',j.error));return}
  g.ds=j.ds||[];g.chon=g.chon.filter(f=>g.ds.some(x=>x.fid===f));
  $('ai-dem').textContent=(j.tong||0)+' tài liệu'+(j.tong>g.ds.length?', hiện '+g.ds.length+' tài liệu có hoạt động gần nhất':'');veDs();
}
function veDs(){
  const g=G,loc=CV.norm($('ai-loc').value),chiMat=$('ai-mat').checked,ra=[];
  for(const x of g.ds){
    if(chiMat&&x.trang_thai!=='mat')continue;
    if(loc&&CV.norm([x.ten,x.noi,x.chu_tt,x.loai].join(' ')).indexOf(loc)<0)continue;
    ra.push(h('li',{dataset:{ma:x.fid}},h('label',h('input',{type:'checkbox',checked:g.chon.indexOf(x.fid)>=0,'aria-label':'Chọn '+x.ten+' để so sánh',dataset:{chon:x.fid}}),
      h('span',h('span.cv-ai-ten',x.ten),h('small',x.chu_tt+(x.mat?' từ '+x.mat:'')+' · phiên bản '+x.n+'/'+x.tong+' · sửa '+x.luc+' · '+x.noi+(x.loai?' · '+x.loai:'')),
        x.mot_phan?h('small.cv-mp',x.mot_phan+': chưa kết luận thiếu thông tin từ phần chưa đọc'):null)),nut('Lịch sử','ls',x.fid)));
  }
  if(!ra.length)ra.push(h('li.cv-mo',g.ds.length?(chiMat?'Không có tài liệu nào khớp bộ lọc trong số tài liệu không còn trên Drive.':'Không có tài liệu nào khớp bộ lọc.'):'Chưa có tài liệu Drive nào trong sổ phiên bản. Khi máy chủ kéo được tài liệu thật, danh sách hiện ở đây.'));
  $('ai-ds').replaceChildren(...ra);nutSs();
}
function nutSs(){const b=$('ai-ss'),n=G.chon.length;b.disabled=DANG||n<2;b.textContent=n>=2?'So sánh '+n+' tài liệu đã chọn':'Chọn 2 tới '+G.toiDa+' tài liệu để so sánh'}
async function hoi(b,tieu){
  const g=G;if(DANG)return;DANG=true;ban(true);
  const kq=$('ai-kq');kq.hidden=false;kq.replaceChildren(h('h3.dna-nhan',tieu),h('p.cv-giai.chay','Đang xét tài liệu và kiểm câu trả lời… Có thể mất vài phút.'));
  CV.cuon(kq);
  const j=await g.post(b);DANG=false;if(G&&G.san)ban(false);if(G!==g)return;veKq(j,tieu);
}
function veKq(j,tieu){
  const kq=$('ai-kq'),t=j.tri_thuc||{},ra=[h('h3.dna-nhan',tieu)];
  if(j.error){ra.push(tt(j.error,true));kq.replaceChildren(...ra);return}
  let the=['','Chưa đủ dữ liệu: không có tài liệu nào khớp'];
  if(t.phan_tich)the=t.xac_minh?['ok','Kết quả máy lập, nhận xét của Claude đã qua bước kiểm']:['may','Kết quả máy lập từ tài liệu (không có nhận xét Claude đạt bước kiểm)'];
  else if(t.liet_ke)the=['may','Danh sách máy lập thẳng từ sổ phiên bản, không qua Claude'];
  else if(t.xac_minh===true)the=['ok','Đã kiểm chứng: mỗi câu có mã bằng chứng, con số đúng phiên bản được dẫn'];
  else if(t.xac_minh===false&&t.lan)the=['loi','Không đạt bước kiểm: máy không đưa câu trả lời của Claude ra'];
  ra.push(h('span.dna-chip.cv-ai-the'+(the[0]?'.'+the[0]:''),the[1]),h('pre.cv-ai-tl',j.answer||''));
  const dan=(t.kiem&&t.kiem.dan)||[],bc=t.bang_chung||[],lk=t.liet_ke||[];
  if(bc.length||lk.length){
    ra.push(h('h4.dna-nhan','Nguồn máy ghi'+(dan.length?' (viền màu: mã câu trả lời đã dẫn)':'')));
    ra.push(h('ul.cv-ai-nguon',bc.map(m=>h('li'+(dan.indexOf(m.ma)>=0?'.cv-dan':''),h('b','['+m.ma+'] '+m.ten),' · phiên bản '+m.n+'/'+m.tong+(m.hien_tai===false?' (bản cũ)':'')+' · sửa '+(m.luc||'')+' · '+(m.drive||'')
        +' · '+(AI_TT[m.trang_thai]||m.trang_thai||'')+(m.khop?' · trùng nội dung ['+m.khop+']':'')+(m.rut?' · bị rút '+m.rut:'')+(m.mat?' · không còn trên Drive từ '+m.mat:'')+' · File ID '+(m.fid||'không có'),
        m.mot_phan?h('small.cv-mp',' '+m.mot_phan):null,m.fid?h('span.cv-ai-lk',nut('Lịch sử','ls',m.fid),drive(m.fid)):null)),
      lk.map(x=>h('li',h('b','['+x.ma+'] '+x.ten),' · '+(x.chu_tt||x.viec||'')+' · phiên bản '+x.n+'/'+x.tong+' · '+x.luc+' · '+x.noi+' · File ID '+x.fid,h('span.cv-ai-lk',nut('Lịch sử','ls',x.fid),drive(x.fid))))));
  }
  if(t.kiem){const k=t.kiem,loi=[],co=a=>a&&a.length;if(co(k.thieu_dan))loi.push(k.thieu_dan.length+' câu thiếu mã');if(co(k.so_khong_co))loi.push('số không có trong tài liệu: '+k.so_khong_co.join(', '));
    if(co(k.so_sai_nguon))loi.push('số dẫn sai phiên bản: '+k.so_sai_nguon.join(', '));if(co(k.ma_la))loi.push('mã không có thật: '+k.ma_la.join(', '));
    if(co(k.nguon_tu_viet))loi.push(k.nguon_tu_viet.length+' câu tự viết thông tin nguồn');
    ra.push(tt('Bước kiểm của máy'+(t.lan?' ('+t.lan+' lần gọi Claude)':'')+': '+(loi.length?loi.join('; '):'đạt')+(dan.length?'. Mã đã dẫn: '+dan.join(', '):'')+'.'))}
  if(t.chu_bang_chung)ra.push(h('details.cv-hien',h('summary','Bằng chứng máy đưa cho Claude (đúng chữ, để kiểm nguồn)'),h('pre',t.chu_bang_chung)));
  kq.replaceChildren(...ra);
}
async function lichSu(fid){
  const g=G,p=$('ai-ls'),ds=$('ai-ls-ds');p.hidden=false;g.ls=null;$('ai-dc').disabled=true;$('ai-dc-kq').replaceChildren();
  ds.replaceChildren(h('li.cv-mo','Đang đọc sổ phiên bản…'));CV.cuon(p);
  const lan=++g.the,j=await g.post({viec:'lich_su',fid});if(G!==g||lan!==g.the)return;
  if(j.error){$('ai-ls-t').textContent='Lịch sử phiên bản';$('ai-ls-p').textContent='';ds.replaceChildren(h('li.cv-mo',j.error));return}
  g.ls=j;$('ai-ls-t').textContent=j.ten;$('ai-ls-p').replaceChildren(j.chu_tt+' · '+j.noi+' · File ID '+j.fid+(j.mat?' · không còn trên Drive từ '+j.mat:'')+'. ',drive(j.fid));
  const ra=j.ban.map((v,i)=>h('li',h('b','Phiên bản '+v.n+'/'+v.tong+(v.hien_tai?' (đang có)':'')),
    h('small','Sửa trên Drive '+v.luc+' · máy chủ nhận '+v.thay+' · '+v.chu_tt+' · SHA-256 '+v.sha+'…'
      +(v.duyet_luc?' · vào ngăn đã duyệt '+v.duyet_luc:'')+(v.rut?' · bị rút '+v.rut:'')+(v.bi_sua?' · bị sửa trong ngăn đã duyệt '+v.bi_sua:'')+(v.con_ban?'':' · bản chép trên máy chủ hỏng hay mất')),
    v.mot_phan?h('small.cv-mp',v.mot_phan):null,
    h('small',v.lich.map(o=>o.chu_tt+' ('+o.noi+(o.ten!==v.ten?', tên '+o.ten:'')+') từ '+o.luc).join(' → ')),
    h('span.cv-hang.cv-ai-chon',[['ai-a','So từ',i===1],['ai-b','Tới',i===0]].map(([ten,nhan,mac])=>h('label',h('input',{type:'radio',name:ten,value:String(v.n),checked:mac,disabled:!v.con_ban}),' '+nhan)),
      v.con_ban?h('button.dna-nut',{type:'button',dataset:{lay:String(v.n)},title:'Chép đúng phiên bản này ra thư mục trên máy host để tự đưa lại lên Drive (máy chủ không ghi gì lên Drive)'},'Lấy bản này ra'):null)));
  ds.replaceChildren(...(ra.length?ra:[h('li.cv-mo','Tài liệu này chưa có phiên bản nào bạn được đọc.')]));$('ai-dc').disabled=j.ban.length<2;
}
async function layBan(n,b){       /* khôi phục: máy chủ chép phiên bản đã giữ ra thư mục ngoài kho; người điều hành tự kéo lên Drive */
  const g=G;if(!g.ls)return;const o=$('ai-dc-kq');b.disabled=true;o.replaceChildren(tt('Đang lấy phiên bản '+n+' ra…'));
  const lan=g.the,j=await g.post({viec:'lay_ban',fid:g.ls.fid,n});if(G!==g||lan!==g.the)return;b.disabled=false;   /* đã mở lịch sử tài liệu khác: bỏ kết quả cũ */
  o.replaceChildren(...(j.error?[tt(j.error,true)]:[tt(j.msg),nut('Mở thư mục trên máy host','mokp','1')]));
}
async function doiChieu(){
  const g=G;if(!g.ls)return;const a=g.goc.querySelector('input[name="ai-a"]:checked'),b=g.goc.querySelector('input[name="ai-b"]:checked'),o=$('ai-dc-kq');
  if(!a||!b||a.value===b.value){o.replaceChildren(tt('Chọn hai phiên bản khác nhau: một ở cột So từ, một ở cột Tới.',true));return}
  $('ai-dc').disabled=true;o.replaceChildren(tt('Đang đối chiếu…'));
  const lan=g.the,j=await g.post({viec:'doi_chieu',fid:g.ls.fid,a:+a.value,b:+b.value});if(G!==g||lan!==g.the)return;$('ai-dc').disabled=false;
  if(j.error){o.replaceChildren(tt(j.error,true));return}
  const ra=[h('b','Phiên bản '+j.cu.n+'/'+j.cu.tong+' (sửa '+j.cu.luc+', '+j.cu.chu_tt+') → phiên bản '+j.moi.n+'/'+j.moi.tong+' (sửa '+j.moi.luc+', '+j.moi.chu_tt+')')];
  if(j.cung_sha)ra.push(tt('Hai phiên bản giống hệt nhau (cùng SHA-256).'));
  else if(j.giong_chu)ra.push(tt('Chữ bên trong giống hệt nhau; chỉ khác định dạng hay phần không phải chữ.'));
  const sl=j.so_lieu||{},dv=x=>x.don_vi?' '+x.don_vi:'',dong=[];
  for(const x of sl.doi||[])dong.push(x.nhan+': '+x.cu+' → '+x.moi+dv(x)+(x.pt?' ('+x.pt+')':''));
  for(const x of sl.them||[])dong.push(x.nhan+': thêm '+x.so+dv(x));
  for(const x of sl.bo||[])dong.push(x.nhan+': bỏ '+x.so+dv(x));
  if(dong.length)ra.push(h('h4.dna-nhan','Con số có nhãn đã đổi (máy so, % do máy tính)'),h('ul.cv-ai-nguon',dong.map(d=>h('li',d))));
  if((j.dong||[]).length){ra.push(h('h4.dna-nhan','Các dòng khác nhau (− bản cũ, + bản mới)'),
    h('ol.cv-ai-dong',j.dong.map(([k,d])=>h('li'+(k==='-'?'.tru':k==='+'?'.cong':k==='@'?'.cach':''),k==='@'?'…':(k==='-'?'− ':k==='+'?'+ ':'  ')+d))));
    if(j.het)ra.push(tt('Còn dòng khác nữa: chỉ hiện '+j.dong.length+' dòng đầu.'))}
  ra.push(tt(j.du_lieu||''));o.replaceChildren(...ra);
}
function doi(ev){
  const g=G,o=ev.target;if(o.id==='ai-mat'){veDs();return}
  if(!o.dataset||!o.dataset.chon)return;const f=o.dataset.chon;
  if(o.checked){if(g.chon.length>=g.toiDa){o.checked=false;g.A.bao('Mỗi lần so sánh tối đa '+g.toiDa+' tài liệu.',true);return}g.chon.push(f)}else g.chon=g.chon.filter(x=>x!==f);nutSs();
}
function bam(ev){
  const g=G,t=ev.target;
  const k=t.closest('[data-kieu]');if(k){const q=$('ai-q').value.trim();hoi({viec:'phan_tich',kieu:k.dataset.kieu,q},k.textContent+(q?': '+q:''));return}
  if(t.closest('#ai-ss')){const q=$('ai-q').value.trim(),n=g.chon.length;if(n>=2)hoi({viec:'so_sanh',fid:g.chon.slice(),q},'So sánh '+n+' tài liệu'+(q?': '+q:''));return}
  if(t.closest('#ai-dc')){doiChieu();return}
  const lb=t.closest('[data-lay]');if(lb){layBan(+lb.dataset.lay,lb);return}
  if(t.closest('[data-mokp]')){g.A.lam({do:'open',target:'khoi-phuc'});return}
  const l=t.closest('[data-ls]');if(l)lichSu(l.dataset.ls);
}
CV.dang({ten:'ai-tai-lieu',nhan:'AI tài liệu',nhom:'Kho tri thức',tu:'hoi so sanh doi chieu phien ban drive lich su',mount,unmount});
})();
