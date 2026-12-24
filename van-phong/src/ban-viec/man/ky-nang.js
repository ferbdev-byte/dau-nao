/* ================= man/ky-nang.js: màn "Kỹ năng của trợ lý" (B47) =================
   Kỹ năng là lời dặn cho trợ lý làm một loại việc. Dữ liệu do Bàn Việc trên máy kể trong tram.ky_nang (chưa có thì ghi "chưa có"):
     dang: [{ma, ten, mo_ta, nguon: cong-ty | vai | toi, bat}]   kỹ năng đang có trên máy này
     kho:  [{ma, ten, mo_ta, ly_do, da_cai}]                     thư viện của công ty, đã lọc theo việc của bàn
   Hai thẻ chọn: "Đang dùng" (của công ty và theo việc của bạn thì luôn bật, không tắt hay xoá được; của tôi thì bật, tắt, xoá, đề xuất cho công ty)
   và "Lấy từ công ty" (nút Cài). Lệnh: POST /api/ky-nang {lenh: cai | bat | tat | xoa | de-xuat | xin-xem, ma}.
   B63: kỹ năng của tôi bị chặn (quet, chưa duyet) dẫn từng bước: 1 vì sao (giai_thich.vi_sao), 2 sửa thế nào (giai_thich.sua, nút Thêm bản
   đã sửa), 3 gửi người điều hành xem (nút xin-xem; xem.tt: cho → đang chờ, tu-choi → lý do). Không có nút Bật khi còn chặn.
   "Thêm kỹ năng của tôi": chọn hay kéo thả một thư mục (hay tệp .zip) có tệp SKILL.md. Trang chỉ đọc tệp chữ (.md .txt .csv), tự bung zip bằng
   DecompressionStream của trình duyệt (không thư viện), gửi POST /api/ky-nang-them {ten, tep: {đường dẫn: chữ}}. B86: nút Chọn thư mục, Chọn tệp .zip
   không dùng ô chọn tệp của trình duyệt (hộp xám "Tải lên trang web này?"): POST /api/chon-ky-nang {kieu: muc | zip}, Bàn Việc trên máy mở hộp chọn
   của Windows (chọn nhiều), đọc tệp chữ trên máy, trả {muc, tep: [[đường dẫn, chữ]], bo} hay {thoi} (đóng hộp); trang hỏi bằng hộp của mình (hoiNhan:
   Nhận, Thôi; bàn sếp chọn luôn Chỉ máy tôi hay Đưa vào kho) rồi đi đúng đường như khi thả. Bàn Việc trên máy rà trước;
   có chỗ đáng ngờ (quet) thì không bật và màn kể lại từng chỗ. Đây là chỗ duy nhất của trang nhận tệp: giấy tờ thì vẫn chỉ bỏ vào Drive.
   B76: thêm luat: [{...}] (quy tắc công ty, luôn theo) và tong (số mục cả thư viện công ty đang phát; 0 thì ghi "Công ty chưa đưa kỹ năng nào lên").
   Mỗi mục công ty phát kèm tang, phien_ban, nguoi_duyet, luc, cap_nhat: màn ghi tác dụng một dòng (câu đầu của mo_ta), tầng, bản, ai duyệt, ngày nào,
   và "Vừa cập nhật lên bản n" trong 7 ngày sau khi máy nhận bản mới. Kỹ năng của tôi kèm ban (bản thứ mấy) và dx: {tt: cho | duyet | bo, tang,
   phien_ban}: thẻ có ba bước (Bàn Việc rà, bật cho riêng bạn, cả công ty dùng) kèm trạng thái từng bước.
   B77: thêm vai: [mã vai] máy chủ đang chọn cho bàn này theo việc người dùng làm; nhóm "Theo việc của bạn" ghi ra một dòng.
   B78: thêm duong: {kenh: lan | hop-thu | chua-noi, luc}: màn ghi đang nhận qua mạng nội bộ hay qua hộp thư và lần nhận cuối. Kỹ năng sạch Bàn Việc
   tự gửi lên công ty: dx.tt gui (đã gửi qua hộp thư, chờ công ty nhận), cho (công ty đã nhận), loi (kèm ly_do, bấm Đề xuất để gửi lại).
   Thả thư mục ở đâu trên màn này cũng nhận, và lần thả nào cũng có lời báo.
   B78 phần 2: thả (hay chọn) nhiều kỹ năng một lần, tới TRAN_MUC mục: mỗi thư mục có SKILL.md là một kỹ năng, tệp .zip bung như một thư mục cùng tên;
   thư mục không có SKILL.md nào ghi "bỏ qua". Trang gửi lần lượt từng mục (ky-nang-them, gui: false), thanh tiến độ "Đã nhận X/Y", xong thì bảng kết quả
   và lệnh de-xuat-lo (Bàn Việc gửi lên công ty theo lô). Mục của tôi nhiều hơn BANG thì "Của tôi" là bảng: Trên máy này, Ở công ty (dx.tt; cho_gui:
   đang chờ gửi), lọc Tất cả / Đã lên công ty / Trùng / Lỗi (lỗi lên đầu), mỗi trang TRANG mục, nút Gửi lại và Đề xuất tất cả cho công ty (de-xuat-het).
   B78: bàn sếp (người duyệt) có thêm cho_duyet: [{ma, ten, nguon, mo_ta, ly_do, quet, skill, so_tep}] và vai_cong_ty: thẻ "Chờ bạn duyệt" đầu thẻ
   Đang dùng, mỗi mục một khung: chọn tầng (mọi bàn hay một vai) rồi Duyệt (lenh duyet, tang), hay gõ lý do rồi Không duyệt (lenh khong-duyet, ly_do).
   Bàn thường có cho_duyet null: không có thẻ này.
   B78 (chủ 11:35): sếp đẩy lên là lưu vào thư viện công ty, không phát bắt buộc. kho có thêm mục thư viện {thu_vien: true, nguoi, phien_ban, keo}:
   thẻ "Lấy từ công ty" là bảng có ô tìm, chọn nhiều, "Kéo về các mục đã chọn", "Kéo về tất cả" (lệnh keo, ds từng 100 mục), tiến độ "Đã kéo về X/Y"
   và bảng kết quả; mục đã kéo về nằm ở nhóm "Kéo từ thư viện" (nguon thu-vien, nút Bỏ: bo-keo). Bàn sếp đổi được tầng một mục (doi-tang).
   Mục trùng hay giống (dx.tt trung, dx.trung {ten, giong, o, mo_ta}) không phải lỗi: bảng kết quả thả nhiều có nhóm "Trùng, bỏ qua" màu xám,
   dòng tổng "Đã lên công ty A - Trùng bỏ qua B - Lỗi C", và cập nhật theo câu trả lời của công ty.
   B78 làm gọn (chủ 12:54, màn quá dài): bỏ bản đồ đầu màn; một dòng tóm tắt và năm thẻ THE (Của tôi, Thư viện, Công ty, Theo việc, Thêm), chỉ vẽ thẻ
   đang chọn; mặc định Của tôi, chưa có kỹ năng của riêng mình thì Thêm; thả hay chọn tệp thì sang Thêm. Mỗi kỹ năng một dòng, bấm mở chi tiết
   (tầng, bản, người duyệt, ba bước, nút). Công ty gom theo nguồn, Theo việc gom theo vai, nhóm gập có số đếm; ô tìm trên đầu danh sách.
   B79: thêm tu_tao: [{ma, ten, viec, n, mo_ta, tt, hq, chu, da_dung}] (kỹ năng trợ lý soạn sẵn theo việc người dùng hay làm, chỉ của riêng họ) và
   tu_tao_tat (công tắc của riêng họ). Đầu thẻ Của tôi là phần "Trợ lý đề xuất" cho mục chưa dùng: Dùng thử (lệnh tro-ly-dung), Sửa (ô chữ,
   Lưu và dùng thử gửi kèm chu), Bỏ (tro-ly-bo). Có đề xuất thì thẻ mặc định là Của tôi. Dùng thử chỉ bật cho riêng bạn; dòng kỹ năng đó ghi
   "Trợ lý đề xuất" (tro_ly) và kết quả đo hq {du, tot, giam}: tốt thì có nút Lưu lên thư viện công ty (lệnh de-xuat). Cuối thẻ Của tôi có
   nút tắt hay bật lại gợi ý.
   B81: thẻ kho đổi tên "Kho kỹ năng công ty", ba nhóm gập: Hợp với việc của bạn (gợi ý B78 và gợi ý theo vai), Hệ thống soạn (mục kho có he_thong;
   cho_sep: chờ sếp xem, chỉ bàn sếp thấy, nút Giữ, Sửa, Bỏ: lệnh he-thong {ma, hanh, chu}), Sếp đưa lên (gom theo tiền tố tên). Kho trống thì ghi cách
   thêm. Bàn sếp (cho_duyet là mảng) thả kỹ năng thì hỏi một lần mỗi lần thả: Chỉ máy tôi (mặc định; ky-nang-them rieng: true, không gửi gì lên
   công ty) hay Đưa vào kho công ty. Kỹ năng của tôi có rieng: sếp có ô chọn, nút Đưa vào kho và "Đưa các mục đã chọn vào kho" (lệnh dua-kho, ds);
   bàn khác thấy Đề xuất cho công ty. Mục của sếp đã ở kho có nút Gỡ khỏi kho (lệnh go-kho; máy đã kéo về vẫn giữ). Nút Video hướng dẫn mở
   #/man/xem-video/ky-nang. */
const DUOI=/\.(md|txt|csv)$/i,TRAN=300*1024,TRAN_TEP=60,TRAN_MUC=1000,TRAN_DOC=60000,BANG=8,TRANG=50;
const NGUON={'quy-tac':['Quy tắc công ty','p8'],'cong-ty':['Của công ty','p2'],vai:['Theo việc của bạn','p6'],'thu-vien':['Kéo từ thư viện','p4'],toi:['Của tôi','p3']};
const LO_KEO=100,SONG=4,THU_VIEN=/Thư viện/;      /* SONG: số kỹ năng rà cùng lúc khi nhận nhiều (B86) */
const THE=[['toi','Của tôi'],['kho','Kho kỹ năng công ty'],['cong-ty','Công ty'],['vai','Theo việc'],['them','Thêm']];      /* B81: thẻ Gợi ý đổi tên Kho kỹ năng công ty, đứng sau Của tôi (mã kho giữ) */
/* B86: hộp của Bàn Việc trước khi nhận, thay hộp xám "Tải lên trang web này?" của trình duyệt. chon: {so, zip} khi chọn bằng hộp của Windows, null khi thả.
   Bàn sếp chọn luôn trong hộp này (B81, một hộp): Chỉ máy tôi (mặc định) hay Đưa vào kho công ty. Trả 'rieng', 'kho', hay '' (Thôi, Esc: không nhận gì) */
const hoiNhan=(ten,chon,sep)=>new Promise(xong=>{const d=document.createElement('dialog'),n=ten.length;d.className='bv-hop dna m-kn-hoi';d.style.setProperty('--mau','var(--dna-p3)');d.setAttribute('aria-labelledby','kn-hoi-t');
  d.innerHTML='<span class="bd-pb-dau m-kn-hoi-dau"><i class="dna-cham" aria-hidden="true"></i><span class="dna-nhan">Thêm kỹ năng</span></span>'
    +'<h2 id="kn-hoi-t">Nhận '+n+' kỹ năng?</h2>'
    +'<p>Bàn Việc rà trên máy bạn trước, không gửi đi đâu cho tới khi bạn chọn.</p>'
    +'<details class="m-kn-hoi-ds"><summary>Xem tên '+n+' kỹ năng'+(chon?' (từ '+chon.so+' '+(chon.zip?'tệp .zip':'thư mục')+')':'')+'</summary><ul>'+ten.map(t=>'<li>'+HM.esc(t)+'</li>').join('')+'</ul></details>'
    +(sep?'<fieldset class="m-kn-noi"><legend>Để ở đâu?</legend><label><input type="radio" name="kn-noi" value="rieng" checked><span><b>Chỉ máy tôi</b>Bật trên máy bạn, không gửi lên công ty.</span></label>'
        +'<label><input type="radio" name="kn-noi" value="kho"><span><b>Đưa vào kho công ty</b>Các bàn khác thấy và kéo về được.</span></label></fieldset>'
        +'<p class="bv-phu">Sau này vẫn đổi được ở thẻ Của tôi.</p>'
      :'<p class="bv-phu">Kỹ năng không có gì lạ thì bật cho bạn và gửi lên công ty.</p>')
    +'<div class="bv-hang"><button type="button" class="dna-nut" value="">Thôi</button><button type="button" class="dna-nut hm-nut-chinh" value="nhan" autofocus>Nhận</button></div>';
  d.addEventListener('click',e=>{const b=e.target.closest('button'),r=d.querySelector('[name=kn-noi]:checked');if(b){d.returnValue=b.value&&(r?r.value:'kho');d.close()}});
  d.addEventListener('close',()=>{d.remove();xong(d.returnValue==='kho'||d.returnValue==='rieng'?d.returnValue:'')});HM.$('bv').appendChild(d);d.showModal()});
/* tệp zip thành [[đường dẫn, chữ]]: đọc mục lục ở cuối tệp, chỉ lấy tệp chữ đủ nhỏ; kiểu nén 0 (để nguyên) và 8 (deflate) */
async function bungZip(buf,tran=TRAN_TEP){const v=new DataView(buf),u=new Uint8Array(buf),td=new TextDecoder(),ra=[];let e=buf.byteLength-22;
  while(e>=0&&v.getUint32(e,true)!==0x06054b50)e--;if(e<0)throw new Error('zip');
  let p=v.getUint32(e+16,true);
  for(let i=v.getUint16(e+10,true);i>0&&ra.length<tran;i--){if(p+46>buf.byteLength||v.getUint32(p,true)!==0x02014b50)throw new Error('zip');
    const cach=v.getUint16(p+10,true),nen=v.getUint32(p+20,true),that=v.getUint32(p+24,true),dai=v.getUint16(p+28,true),o=v.getUint32(p+42,true),ten=td.decode(u.subarray(p+46,p+46+dai));
    p+=46+dai+v.getUint16(p+30,true)+v.getUint16(p+32,true);if(ten.endsWith('/')||!DUOI.test(ten)||that>TRAN||o+30>buf.byteLength)continue;
    const d0=o+30+v.getUint16(o+26,true)+v.getUint16(o+28,true),khuc=u.subarray(d0,d0+nen);
    if(cach===0)ra.push([ten,td.decode(khuc)]);
    else if(cach===8&&window.DecompressionStream)ra.push([ten,await new Response(new Blob([khuc]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).text()])}
  return ra}
/* một mục được kéo thả (tệp hay thư mục) thành [[đường dẫn, File]] */
const docMuc=(en,goc,ra)=>new Promise(xong=>{if(ra.length>TRAN_DOC)return xong();
  if(en.isFile)en.file(f=>{ra.push([goc+en.name,f]);xong()},()=>xong());
  else{const r=en.createReader(),lay=()=>r.readEntries(async ds=>{if(!ds.length)return xong();for(const x of ds)await docMuc(x,goc+en.name+'/',ra);lay()},()=>xong());lay()}});
/* gom [[đường dẫn, File]] thành {ten, tep} đúng khuôn một kỹ năng, hay ném lời báo cho người dùng */
async function gom(ds){let cap=[],ten='';
  const zip=ds.length===1&&/\.zip$/i.test(ds[0][0])?ds[0]:null;
  if(zip){ten=zip[0].replace(/^.*\//,'').replace(/\.zip$/i,'');if(zip[1].size>20*1024*1024)throw new Error('Tệp zip này lớn quá 20 MB. Kỹ năng chỉ gồm vài tệp chữ.');
    try{cap=await bungZip(await zip[1].arrayBuffer())}catch(e){throw new Error('Không đọc được tệp zip này.')}}
  else for(const x of ds.filter(x=>DUOI.test(x[0])&&x[1].size<=TRAN).slice(0,TRAN_TEP))cap.push([x[0],await x[1].text()]);
  cap=cap.map(x=>[String(x[0]).replace(/\\/g,'/').replace(/^\/+/,''),x[1]]);
  const goc=cap.map(x=>x[0]).filter(d=>/(^|\/)SKILL\.md$/i.test(d)).sort((a,b)=>a.length-b.length)[0];
  if(goc==null)throw new Error('Trong đó không có tệp SKILL.md nên chưa phải là một kỹ năng.');
  const dau=goc.slice(0,goc.length-8),tep={};let tong=0;
  cap.forEach(x=>{if(x[0].indexOf(dau)===0&&!/(^|\/)\.\.?(\/|$)/.test(x[0])){tep[x[0].slice(dau.length)]=x[1];tong+=x[1].length}});
  if(tong>TRAN)throw new Error('Kỹ năng này dài quá (hơn 300 KB chữ). Bỏ bớt tệp không cần rồi thử lại.');
  ten=HM.bv.kd(dau.replace(/\/$/,'').split('/').pop()||ten).replace(/ /g,'-').slice(0,40)||'ky-nang';
  return{ten,tep}}
const sach=d=>String(d).replace(/\\/g,'/').replace(/^\/+/,'');
/* B78: [[đường dẫn, File]] thành {nhom: [{ten, ds: [[đường dẫn trong kỹ năng, File hay chữ]]}], bo: [[thư mục, vì sao bỏ qua]]} */
async function chia(ds){const all=[],bo=[];
  for(const x of ds){const p=sach(x[0]);
    if(!/\.zip$/i.test(p)){all.push([p,x[1]]);continue}
    if(x[1].size>20*1024*1024){bo.push([p,'tệp zip lớn quá 20 MB']);continue}
    try{(await bungZip(await x[1].arrayBuffer(),TRAN_MUC*TRAN_TEP)).forEach(y=>all.push([p.slice(0,-4)+'/'+sach(y[0]),y[1]]))}catch(e){bo.push([p,'không đọc được tệp zip này'])}}
  const goc=[...new Set(all.map(x=>x[0]).filter(d=>/(^|\/)SKILL\.md$/i.test(d)).map(d=>d.slice(0,d.length-8)))].sort((a,b)=>b.length-a.length).slice(0,TRAN_MUC);
  const nhom=new Map(goc.map(g=>[g,[]])),chua=new Set();
  goc.forEach(g=>{const s=g.split('/');for(let i=1;i<s.length-1;i++)chua.add(s.slice(0,i).join('/')+'/')});      // thư mục chứa kỹ năng ở trong
  const thay=new Set();
  all.forEach(x=>{const g=goc.find(g=>x[0].indexOf(g)===0);
    if(g!=null){if(DUOI.test(x[0])&&!/(^|\/)\.\.?(\/|$)/.test(x[0]))nhom.get(g).push([x[0].slice(g.length),x[1]]);return}
    const s=x[0].split('/');      // tệp ngoài mọi kỹ năng: thư mục đầu tiên không chứa kỹ năng nào là thư mục bỏ qua
    for(let i=1;i<s.length;i++){const d=s.slice(0,i).join('/')+'/';if(!chua.has(d)){thay.add(d);break}}});
  thay.forEach(d=>bo.push([d.slice(0,-1),'không có tệp SKILL.md']));
  return{nhom:goc.slice().sort((a,b)=>a.localeCompare(b)).map(g=>({ten:HM.bv.kd(g.replace(/\/$/,'').split('/').pop()||'ky-nang').replace(/ /g,'-').slice(0,40)||'ky-nang',ds:nhom.get(g)})),bo}}
/* một nhóm thành {ten, tep}: chỉ tệp chữ đủ nhỏ, tối đa TRAN_TEP tệp, cả kỹ năng không quá TRAN */
async function docNhom(g){const tep={};let tong=0,n=0;
  for(const x of g.ds){if(n>=TRAN_TEP)break;const c=typeof x[1]==='string'?x[1]:x[1].size>TRAN?null:await x[1].text();if(c==null)continue;tep[x[0]]=c;tong+=c.length;n++}
  if(tong>TRAN)throw new Error('Dài quá 300 KB chữ. Bỏ bớt tệp không cần rồi thử lại.');
  return{ten:g.ten,tep}}
HM.dangKy({ten:'ky-nang',nhan:'Kỹ năng của trợ lý',them:true,thu:30,luon:true,
  ghi(t){const v=t&&t.ky_nang&&t.ky_nang.video;return v&&v.xong===false?'Cần xem hết video hướng dẫn':''},      /* B83: ghi chú nhỏ ở lối vào (Thêm, gợi ý của ô hỏi) khi chưa xem hết video */      /* B68 phần 2: thêm kỹ năng của tôi không chờ bước Drive */
  mount(goc,api){let the=null,loc='tat',trang=0,lan=null,tim='',keo=null,locTv='tat',den='',kqTim='',timDs='',sua='',suaHt='',sep=false;const chon=new Set(),chonToi=new Set(),giu=new Set(),mo=new Set(),daDong=new Set(),them={},ctMo=new Set();
    /* B78 làm gọn (chủ 12:54): một dòng tóm tắt, năm thẻ, chỉ hiện nội dung thẻ đang chọn; khối Thêm chỉ ở thẻ Thêm */
    goc.innerHTML='<div class="bv-cot m-kn"><div class="bv-hang m-kn-dau"><p class="bv-phu" id="kn-duong" role="status"></p><a class="dna-nut m-chinh-video" id="kn-video" style="--mau:var(--dna-p2)" href="#/man/xem-video/ky-nang">Xem video hướng dẫn</a></div>'
      +'<div class="bv-hang m-kn-the" role="tablist" aria-label="Xem kỹ năng nào">'+THE.map(t=>'<button type="button" class="dna-chip" role="tab" id="kn-t-'+t[0]+'" data-lam="the" data-the="'+t[0]+'" aria-controls="kn-noi"></button>').join('')+'</div>'
      +'<div class="bv-cot" id="kn-noi" role="tabpanel"></div><div id="kn-p-them" role="tabpanel" aria-labelledby="kn-t-them" hidden>'
      +'<section class="dna-the bd-pb" style="--mau:var(--dna-p3)" id="kn-them" hidden><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">Thêm kỹ năng của tôi</h2></span>'
        +'<p>Một kỹ năng là một thư mục, bên trong có tệp tên SKILL.md ghi lời dặn. Kéo thư mục đó (hay tệp .zip của nó) thả vào ô dưới, hoặc bấm chọn. Thả lại thư mục cùng tên là cập nhật lên bản mới.</p>'
        +'<p>Có nhiều kỹ năng? Thả một thư mục chứa tất cả, tới 1.000 kỹ năng một lần. Bàn Việc kiểm từng cái rồi gửi lên công ty.</p>'
        +'<ol class="m-kn-tb"><li><strong>Bàn Việc rà</strong>Đọc trước từng dòng, tìm chỗ lạ.</li><li><strong>Bật cho riêng bạn</strong>Không có gì lạ thì bật ngay.</li>'
          +'<li><strong>Cả công ty dùng</strong>Bàn Việc tự gửi lên công ty. Sếp duyệt rồi kỹ năng vào kho công ty, bàn nào cần thì kéo về. Mỗi lần sửa là một bản mới.</li></ol>'
        +'<div class="m-kn-tha" id="kn-tha"><span>Thả một thư mục chứa nhiều kỹ năng, hoặc chọn nhiều thư mục cùng lúc. Không cần nén zip.</span><div class="bv-hang"><button type="button" class="dna-nut" data-lam="chon" data-kieu="muc">Chọn thư mục</button><button type="button" class="dna-nut" data-lam="chon" data-kieu="zip">Chọn tệp .zip</button></div></div><div id="kn-kq" role="status"></div></section></div></div>';
    const $=id=>goc.querySelector('#'+id),e=HM.esc;
    /* B81 (chủ 16:34): lần đầu (và mỗi khi video đổi bản) màn xem-video nằm trên đầu màn này, phần dưới khoá (inert) tới khi xem hết phần của mình */
    let khoa=null;const V=()=>HM.man['xem-video'],man=goc.querySelector('.m-kn');
    const moKhoa=()=>{if(!khoa)return;V().unmount();khoa.remove();khoa=null;man.inert=false};
    const luuVt=x=>api.lam('ky-nang',{lenh:'video',vi_tri:Math.round(x*10)/10},false,true);
    const batXem=vd=>{if(khoa||!V())return;
      khoa=document.createElement('div');khoa.className='m-kn-bat';khoa.setAttribute('role','region');khoa.setAttribute('aria-labelledby','kn-bat-t');
      khoa.innerHTML='<p class="m-kn-bat-dau"><b id="kn-bat-t">Xem hết video hướng dẫn mới vào được màn Kỹ năng.</b><span class="m-kn-doan" id="kn-bat-doan" role="status"></span>'      /* B83 (chủ 18:00): ghi chú rõ, kèm số đoạn đã xem */
        +'<span class="bv-phu">Tạm dừng được. Đóng giữa chừng thì lần sau xem tiếp từ chỗ đó.</span></p><div></div>';
      man.inert=true;goc.prepend(khoa);
      V().mount(khoa.lastChild,api,HM.dh,'ky-nang',{vi_tri:+vd.vi_tri||0,luu:luuVt,loi:moKhoa,doan:(x,y)=>{const o=khoa&&khoa.querySelector('#kn-bat-doan');if(o)o.textContent='Đã xem '+x+'/'+y+' đoạn'},
        het:async()=>{const j=await api.lam('ky-nang',{lenh:'video',het:true});if(j&&j.ok){moKhoa();HM.bao(j.msg)}else HM.bao((j&&j.loi)||'Chưa ghi được. Mở lại màn Kỹ năng giúp em.',true)}})};
    this.thoi=()=>{if(!khoa)return;const x=V().xa&&V().xa();if(x)luuVt(x);V().unmount();khoa=null};
    /* B76: tác dụng một dòng là câu đầu của mô tả; ngày duyệt viết ngày/tháng/năm */
    const tacDung=t=>{t=String(t||'');const m=/^.*?[.!?](?=\s|$)/.exec(t);return m?m[0]:t};
    const ngay=s=>{const d=new Date(s*1000);return s>0&&!isNaN(d)?('0'+d.getDate()).slice(-2)+'/'+('0'+(d.getMonth()+1)).slice(-2)+'/'+d.getFullYear():''};
    const dong=(x,phai,sau,duoi)=>'<li><span>'+e(x.ten||x.ma)+(x.mo_ta?'<small>'+e(tacDung(x.mo_ta))+'</small>':'')+(x.ly_do?'<small>Hợp với bạn vì: '+e(x.ly_do)+'</small>':'')+(sau||'')+'</span>'+phai+(duoi||'')+'</li>';
    /* mục công ty phát: tầng, bản, ai duyệt, ngày nào; máy vừa nhận bản mới (7 ngày) thì ghi thêm một dòng */
    const duyetBoi=x=>{const n=ngay(x.luc);
      return(x.phien_ban?'<small>'+e((x.tang?'Tầng: '+x.tang+'. ':'')+'Bản '+x.phien_ban+(x.nguoi_duyet?', '+x.nguoi_duyet+' duyệt'+(n?' ngày '+n:''):'')+'.')+'</small>':'')
        +(x.cap_nhat>0&&Date.now()/1000-x.cap_nhat<7*86400?'<small class="bv-tot">Vừa cập nhật lên bản '+e(x.phien_ban)+'.</small>':'')};
    /* kỹ năng của tôi: ba bước kèm trạng thái từng bước */
    const tienDo=x=>{const d=x.dx||{};
      const b3=d.tt==='gui'?['cho','Đã gửi lên công ty. Chờ công ty nhận.']
        :d.tt==='trung'?['','Công ty đã có kỹ năng này nên bỏ qua: '+e(d.ly_do)]
        :d.tt==='duyet'&&THU_VIEN.test(d.tang||'')?['xong','Đã vào kho công ty'+(d.phien_ban?', bản '+e(d.phien_ban):'')+'. Xem trong thẻ Kho kỹ năng công ty. '+nutXemKho(d.khoa)]
        :d.tt==='loi'&&/^(Trùng|Giống)/.test(d.ly_do||'')?['loi','Công ty không nhận: '+e(d.ly_do)]
        :d.tt==='loi'?['loi','Chưa gửi được: '+e(d.ly_do||'')+' Bấm Đề xuất cho công ty để gửi lại.']
        :d.tt==='cho'?['cho','Công ty đã nhận, chờ sếp duyệt.']
        :d.tt==='chan'?['loi',e(d.ly_do||'Bị chặn. Mục đã vào hàng Chờ duyệt.')]
        :d.tt==='duyet'?['xong','Công ty đã nhận và đã phát'+(d.phien_ban?' bản '+e(d.phien_ban):'')+(d.tang?', tầng '+e(d.tang):'')+'. Các bàn tự nhận.']
        :d.tt==='bo'?['loi','Sếp không duyệt'+(d.ly_do?': '+e(d.ly_do):'.')+' Sửa rồi thả lại bản mới nếu muốn gửi lại.']
        :x.rieng?['','Chỉ trên máy bạn. Chưa đưa lên công ty.']
        :x.duyet?['','Kỹ năng này chỉ bật cho riêng bạn.']:['','Chưa gửi. Muốn cả công ty dùng thì bấm Đề xuất cho công ty.'];
      return'<ol class="m-kn-tb" aria-label="Ba bước của kỹ năng này"><li class="xong"><strong>Bàn Việc rà</strong>'+(x.duyet?'Người điều hành đã xem và cho bật.':'Không thấy gì lạ.')+'</li>'
        +'<li'+(x.bat?' class="xong"':'')+'><strong>Bật cho riêng bạn</strong>'+(x.bat?'Đang bật.':'Đang tắt.')+'</li>'
        +'<li'+(b3[0]?' class="'+b3[0]+'"':'')+'><strong>Cả công ty dùng</strong>'+b3[1]+'</li></ol>'};
    const chan=x=>Array.isArray(x.quet)&&x.quet.length>0&&!x.duyet;
    const nutXemKho=k=>'<button type="button" class="dna-nut" data-lam="xem-kho" data-ma="'+e(k||'')+'">Xem trong kho</button>';      /* B86: mở thẻ Kho, cuộn tới mục */
    const oKho=x=>!!x.dx&&x.dx.tt==='duyet'&&THU_VIEN.test(x.dx.tang||'');      /* B81: kỹ năng của tôi đang nằm trong kho công ty */
    const nutKho=x=>sep&&x.rieng&&x.bat&&!chan(x)?N('dua-kho',x.ma,'Đưa vào kho',true):sep&&oKho(x)?N('go-kho',x.ma,'Gỡ khỏi kho'):'';
    /* B86: khung cho người ít rành máy: một câu lý do, nút nên bấm; chữ kỹ thuật gập trong "Chi tiết cho người rành máy" (đóng sẵn) */
    const khung=(lop,cau,nut,ct)=>'<div class="m-kn-khung '+lop+'"><p class="m-kn-khung-cau">'+cau+'</p>'+(nut?'<div class="bv-hang">'+nut+'</div>':'')
      +(ct?'<details class="m-kn-rh"><summary>Chi tiết cho người rành máy</summary>'+ct+'</details>':'')+'</div>';
    const buoc=x=>{const g=x.giai_thich||{},v=x.xem||{},q=(x.quet||[]).filter(y=>typeof y==='string');
      return khung('chan',e(g.chan||'Kỹ năng này bị chặn vì có chỗ cần người duyệt xem trước. Bàn Việc chặn để bảo vệ dữ liệu của bạn.'),
        (v.tt==='cho'?'<em class="bv-canh">Đang chờ người duyệt xem.</em>':v.tt==='tu-choi'?'<em class="bv-loi">Người duyệt không cho bật: '+e(v.ly_do||'')+'</em>':'')
          +N('xoa',x.ma,'Xoá kỹ năng này',true)+(v.tt==='cho'||v.tt==='tu-choi'?'':N('xin-xem',x.ma,'Nhờ người duyệt xem')),
        '<p>'+e(g.vi_sao||'')+'</p>'+(q.length?'<p><b>Các dòng bị chặn ('+q.length+')</b></p><ul class="m-tg-ds">'+q.map(y=>'<li>'+e(y)+'</li>').join('')+'</ul>':'')
          +'<p><b>Tự sửa</b> '+e(g.sua||'')+'</p><button type="button" class="dna-nut" data-lam="chon" data-kieu="muc">Thêm bản đã sửa</button>')};
    /* B79: kỹ năng trợ lý soạn theo việc bạn hay làm. Chưa bấm Dùng thử thì không bật gì */
    const hieuQua=h=>!h||!h.du?'Đang đo. Sau 7 ngày dùng thử, Bàn Việc so số lần bạn bấm Chưa đúng trước và sau.'
      :h.giam>0?'Ít bị sửa hơn '+h.giam+'% so với trước khi dùng.':h.tot?'Không bị sửa nhiều hơn trước.':'Chưa thấy tốt hơn trước. Bạn sửa lời dặn hay xoá kỹ năng này.';
    const deXuat=ds=>!ds.length?'':'<section class="dna-the bd-pb" style="--mau:var(--dna-p3)" id="kn-dx"><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">Trợ lý đề xuất</h2><em>'+ds.length+'</em></span>'
      +'<p class="bv-phu">Trợ lý soạn sẵn kỹ năng theo việc bạn hay làm. Chỉ bạn thấy. Bạn bấm Dùng thử thì kỹ năng mới bật, và chỉ bật cho riêng bạn.</p>'
      +'<ul class="bv-ds">'+ds.map(x=>dong({ten:'Trợ lý thấy bạn hay làm '+x.viec+' ('+x.n+' lần). Thử kỹ năng '+x.ten+'?',mo_ta:x.mo_ta},
          N('tro-ly-dung',x.ma,'Dùng thử',true)+'<button type="button" class="dna-nut" data-lam="sua" data-ma="'+e(x.ma)+'">Sửa</button>'+N('tro-ly-bo',x.ma,'Bỏ'),'',
          sua===x.ma?'<div class="m-kn-sua"><label class="bv-nhan">Lời dặn của kỹ năng<textarea class="bv-o" id="kn-sua-o" rows="14" spellcheck="false">'+e(x.chu||'')+'</textarea></label>'
            +'<div class="bv-hang"><button type="button" class="dna-nut hm-nut-chinh" data-lam="luu-sua" data-ma="'+e(x.ma)+'">Lưu và dùng thử</button><button type="button" class="dna-nut" data-lam="sua" data-ma="">Thôi</button></div></div>':'')).join('')+'</ul></section>';
    /* B78: sếp duyệt kỹ năng bàn khác gửi. Chữ trong mục là của bàn khác: chỉ hiện như chữ (e) */
    const duyetSep=K=>{const ds=Array.isArray(K.cho_duyet)?K.cho_duyet.filter(x=>x&&x.ma):null;if(!ds)return'';
      const vai=(Array.isArray(K.vai_cong_ty)?K.vai_cong_ty:[]).filter(v=>typeof v==='string'&&v);
      return'<section class="dna-the bd-pb m-kn-duyet" style="--mau:var(--dna-p5)"><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">Chờ bạn duyệt</h2><em>'+ds.length+'</em></span>'
        +(ds.length?'<p class="bv-phu">Kỹ năng các bàn khác gửi lên công ty. Duyệt vào thư viện thì bàn nào cần tự kéo về. Chọn mọi bàn hay một vai thì các bàn đó tự nhận.</p><ul class="bv-ds">'+ds.map((x,i)=>{const q=(x.quet||[]).filter(y=>typeof y==='string'),id='kn-sd-'+i;
            return'<li data-ma="'+e(x.ma)+'"><span>'+e(x.ten)+'<small>Bàn '+e(x.nguon)+' gửi.'+(x.so_tep>1?' '+e(x.so_tep)+' tệp.':'')+'</small>'
              +(x.mo_ta?'<small>Dùng để: '+e(x.mo_ta)+'</small>':'')
              +(q.length?'<small class="bv-loi">Bị chặn: '+e(q[0])+' Chỉ bấm được Không duyệt.</small>':'<small class="bv-tot">Bàn Việc rà không thấy gì lạ.</small>')
              +'<details><summary>Xem tệp SKILL.md</summary><pre class="m-kn-chu">'+e(x.skill||'')+'</pre></details></span>'
              +'<div class="m-kn-quyet">'+(q.length?'':'<label for="'+id+'-t">Phát cho</label><select class="bv-o" id="'+id+'-t" data-tang><option value="thu vien">Kho công ty (ai cần thì kéo về)</option><option value="moi ban">Mọi bàn</option>'
                +vai.map(v=>'<option value="vai '+e(v)+'">Bàn theo vai '+e(v)+'</option>').join('')+'</select>'
                +'<button type="button" class="dna-nut hm-nut-chinh" data-lam="quyet" data-lenh="duyet">Duyệt</button>')
              +'<label for="'+id+'-l">Lý do nếu không duyệt</label><input class="bv-o" id="'+id+'-l" data-ly-do maxlength="200" autocomplete="off">'
              +'<button type="button" class="dna-nut" data-lam="quyet" data-lenh="khong-duyet">Không duyệt</button></div></li>'}).join('')+'</ul>'
          :'<p class="bv-phu">Không có kỹ năng nào chờ bạn duyệt.</p>')+'</section>'};
    /* B78 làm gọn: mỗi kỹ năng một dòng (tên, tác dụng một dòng, trạng thái); bấm dòng mới mở chi tiết. ctMo giữ dòng đang mở qua mỗi lần vẽ lại */
    const dongCt=(x,tt,than)=>'<li class="m-kn-ct"><details data-ct="'+e(x.ma)+'"'+(ctMo.has(x.ma)?' open':'')+'><summary><span class="m-kn-ten"><strong>'+e(x.ten||x.ma)+'</strong>'
      +(x.mo_ta?'<span class="m-kn-mt">'+e(tacDung(x.mo_ta))+'</span>':'')+'</span><span class="m-kn-tt bv-'+tt[0]+'">'+tt[1]+'</span></summary><div class="m-kn-ct-noi">'+than+'</div></details></li>';
    const ttCt=x=>x.nguon==='quy-tac'?['phu','Luôn theo']:x.nguon==='thu-vien'?['tot','Đã kéo về']:x.nguon!=='toi'?['phu','Luôn bật']:chan(x)?['loi','Bị chặn']:x.bat?['tot','Đang bật']:['phu','Đang tắt'];
    const veCt=x=>dongCt(x,ttCt(x),x.nguon==='toi'?(chan(x)?'':'<div class="bv-hang m-kn-viec">'
        +N(x.bat?'tat':'bat',x.ma,x.bat?'Tắt':'Bật',!x.bat)+nutKho(x)+(x.duyet||x.dx&&x.dx.tt!=='loi'||x.tro_ly&&!(x.hq&&x.hq.tot)||sep&&x.rieng?''
          :N('de-xuat',x.ma,x.tro_ly?'Lưu lên thư viện công ty':'Đề xuất cho công ty',!!x.tro_ly))+N('xoa',x.ma,'Xoá')+'</div>')
        +(x.tro_ly?'<small class="bv-canh">Trợ lý đề xuất</small><small>'+e(hieuQua(x.hq))+'</small>':'')      /* B79: kỹ năng trợ lý soạn, kết quả đo */
        +(x.ban>1?'<small>Bản '+e(x.ban)+' của bạn.</small>':'')+(chan(x)?buoc(x):x.tro_ly&&!x.dx?'':tienDo(x))
      :(duyetBoi(x)||'<small>Công ty phát kỹ năng này cho máy bạn.</small>')+(x.nguon==='thu-vien'?'<div class="bv-hang m-kn-viec">'+N('bo-keo',x.ma,'Bỏ')+'</div>':''));
    const khopDs=x=>{const q=HM.bv.kd(timDs);return!q||HM.bv.kd((x.ten||x.ma)+' '+(x.mo_ta||'')).indexOf(q)>=0};
    const oTim=()=>'<div class="bv-hang"><label class="vh" for="kn-tim">Tìm kỹ năng</label><input class="bv-o m-kn-tim" id="kn-tim" data-khoa="kn-tim" type="search" placeholder="Tìm theo tên hay việc" autocomplete="off" value="'+e(timDs)+'"></div>';
    const the_=(mau,ten,n,noi)=>'<section class="dna-the bd-pb" style="--mau:var(--dna-'+mau+')"><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">'+ten+'</h2><em>'+n+'</em></span>'+noi+'</section>';
    const khongKhop=()=>'<p class="bv-phu">Không có kỹ năng nào khớp “'+e(timDs)+'”.</p>';
    /* nhóm gập có số đếm (theo nguồn hay theo vai); ít mục (tới BANG) hay đang tìm thì mở sẵn. Nhóm đóng không vẽ dòng nào: 1.000 kỹ năng vẫn nhẹ */
    const nhomCt=(tien,nhom,tong)=>nhom.filter(g=>g[1].length).map(g=>nhomKhoi(tien+g[0],e(g[2]||g[0]),'',g[1],'',tong<=BANG||!!HM.bv.kd(timDs),veCt)).join('');
    const veToi=(K,ds)=>{const c=ds.filter(khopDs);
      return duyetSep(K)+the_('p3','Của tôi',ds.length,ds.length?oTim()+(c.length>BANG||ds.length>BANG||sep&&ds.some(x=>x.rieng)?bangToi(c):c.length?'<ul class="m-kn-ds m-kn-phang">'+c.map(veCt).join('')+'</ul>':khongKhop())
        :'<p class="bv-phu">Bạn chưa thêm kỹ năng nào của riêng mình. Bấm thẻ Thêm để thêm.</p>')
        +(Array.isArray(K.tu_tao)?'<p class="bv-phu">'+(K.tu_tao_tat?'Đang tắt gợi ý kỹ năng theo việc bạn hay làm. '+N('tro-ly-bat','','Bật lại gợi ý')      /* B79 */
          :'Trợ lý tự gợi ý kỹ năng theo việc bạn hay làm, chỉ bạn thấy. '+N('tro-ly-tat','','Tắt gợi ý'))+'</p>':'')};
    const veCongTy=(L,D,rong)=>{const ds=L.concat(D).filter(x=>x.nguon==='quy-tac'||x.nguon==='cong-ty'||x.nguon==='thu-vien'),c=ds.filter(khopDs);
      return the_('p2','Của công ty',ds.length,rong&&!ds.length?'<p>Công ty chưa đưa kỹ năng nào lên.</p><p class="bv-phu">Khi người điều hành duyệt kỹ năng đầu tiên, máy bạn tự nhận về trong 15 phút.</p>'
        :!ds.length?'<p class="bv-phu">Máy bạn chưa có kỹ năng nào của công ty. Xem thẻ Kho kỹ năng công ty để kéo về.</p>'
        :oTim()+(c.length?nhomCt('ct:',['quy-tac','cong-ty','thu-vien'].map(k=>[k,c.filter(x=>x.nguon===k),NGUON[k][0]]),c.length):khongKhop()))};
    const veVai=(D,vai)=>{const ds=D.filter(x=>x.nguon==='vai'),c=ds.filter(khopDs),M=new Map();
      c.forEach(x=>{const v=(/vai (.+)$/.exec(x.tang||'')||[])[1]||'Khác';if(!M.has(v))M.set(v,[]);M.get(v).push(x)});
      return the_('p6','Theo việc của bạn',ds.length,(vai.length?'<p class="bv-phu">Công ty tự chọn theo việc bạn làm: '+e(vai.join(', '))+'.</p>':'')
        +(!ds.length?'<p class="bv-phu">Chưa có kỹ năng nào theo việc của bạn.</p>'
          :oTim()+(c.length?nhomCt('vai:',[...M.keys()].sort((a,b)=>(a==='Khác')-(b==='Khác')||a.localeCompare(b)).map(v=>[v,M.get(v)]),c.length):khongKhop())))};
    const NH=(hanh,ma,chu,chinh)=>'<button type="button" class="dna-nut'+(chinh?' hm-nut-chinh':'')+'" data-lam="ht" data-hanh="'+hanh+'" data-ma="'+e(ma)+'">'+chu+'</button>';
    const N=(lenh,ma,chu,chinh)=>'<button type="button" class="dna-nut'+(chinh?' hm-nut-chinh':'')+'" data-lam="lenh" data-lenh="'+lenh+'" data-ma="'+e(ma)+'">'+chu+'</button>';
    /* B78: một nhóm thu gọn: nút mở (aria-expanded) kèm số đếm, nút việc của nhóm; mở ra thì từng TRANG dòng, "Xem thêm" cho phần còn lại.
       Hàng nghìn mục vẫn nhẹ: nhóm đóng không vẽ dòng nào. mo: nhóm người dùng mở; daDong: nhóm tự mở (Lỗi) mà người dùng đã đóng. */
    const moNhom=(id,tu)=>mo.has(id)||!!tu&&!daDong.has(id);
    const nhomKhoi=(id,ten,lop,ds,nut,tu,veDong)=>{const m=moNhom(id,tu),n=them[id]||TRANG;
      return'<div class="m-kn-nhom"><div class="m-kn-nhom-dau"><button type="button" class="m-kn-mo'+(lop?' bv-'+lop:'')+'" data-lam="mo-nhom" data-nhom="'+e(id)+'" data-khoa="mo-'+e(id)+'" aria-expanded="'+m+'">'
          +ten+' <em>('+ds.length+')</em></button>'+(nut||'')+'</div>'
        +(m&&ds.length?'<ul class="m-kn-ds">'+ds.slice(0,n).map(veDong).join('')+'</ul>'
          +(ds.length>n?'<button type="button" class="dna-nut m-kn-them" data-lam="them-nhom" data-nhom="'+e(id)+'">Xem thêm '+Math.min(TRANG,ds.length-n)+' mục (còn '+(ds.length-n)+')</button>':''):'')+'</div>'};
    /* B78: thẻ Lấy từ công ty. Gợi ý theo việc (nút Cài) như trước; thư viện (sếp lưu lên, ai cần thì kéo về): lọc mặc định "Chưa có trên máy này",
       nhóm "Hợp với việc của bạn" đầu tiên (lý do từng dòng), rồi các nhóm theo tiền tố tên (gsap-core, gsap-timeline vào nhóm gsap) */
    const khop=x=>{const q=HM.bv.kd(tim);return!q||HM.bv.kd(x.ten+' '+(x.mo_ta||'')).indexOf(q)>=0};
    const vua=x=>x.cua_toi&&(x.ma===den||x.dua_luc>0&&Date.now()/1000-x.dua_luc<86400);      /* B86: mục bàn này vừa đưa lên (24 giờ) hay vừa bấm Xem trong kho */
    const coMay=x=>!!(x.da_cai||x.cua_toi),chuaKeo=x=>!coMay(x)&&!x.keo&&!x.cho_sep;      /* B81: mục chờ sếp xem chưa kéo về được */
    const LOC_TV={chua:['Chưa có trên máy này',x=>!coMay(x)],da:['Đã có',coMay],tat:['Tất cả',()=>true]};
    const nhomTen=tv=>{const dem=new Map(),M=new Map(),p=x=>String(x.ten).split('-');
      tv.forEach(x=>{const s=p(x);for(let k=1;k<s.length;k++){const t=s.slice(0,k).join('-');dem.set(t,(dem.get(t)||0)+1)}});
      tv.forEach(x=>{const s=p(x);let g='';for(let k=s.length-1;k>=1&&!g;k--){const t=s.slice(0,k).join('-');if(dem.get(t)>=2)g=t}M.set(x.ma,g)});return M};
    const veKho=(K,kho)=>{const goi=kho.filter(x=>!x.thu_vien),tv=kho.filter(x=>x.thu_vien);
      return goi.length||tv.length?bangTv(K,tv,goi):the_('p4','Kho kỹ năng công ty',0,'<p>Kho chưa có kỹ năng nào. Cách thêm:</p>'
        +'<ol class="m-kn-tb"><li><strong>Sếp</strong>Mở thẻ Thêm, thả thư mục kỹ năng, chọn Đưa vào kho công ty.</li>'
        +'<li><strong>Người khác</strong>Thêm kỹ năng ở thẻ Thêm, rồi bấm Đề xuất cho công ty ở thẻ Của tôi. Sếp duyệt là kỹ năng vào kho.</li></ol>')};
    /* B81: nhóm gập chứa các nhóm con (Sếp đưa lên gom theo tiền tố tên): nhóm đóng không vẽ gì bên trong */
    const nhomBoc=(id,ten,n,nut,tu,noi)=>{const m=moNhom(id,tu);
      return'<div class="m-kn-nhom"><div class="m-kn-nhom-dau"><button type="button" class="m-kn-mo" data-lam="mo-nhom" data-nhom="'+e(id)+'" data-khoa="mo-'+e(id)+'" aria-expanded="'+m+'">'
        +ten+' <em>('+n+')</em></button>'+(nut||'')+'</div>'+(m&&n?'<div class="m-kn-nhom-con">'+noi()+'</div>':'')+'</div>'};
    const veKeo=tv=>{if(!keo)return'';const M=new Map(tv.map(x=>[x.ma,x])),n=keo.ds.length,co=k=>!!(M.get(k)||{}).da_cai,da=keo.ds.filter(co).length,
        con=keo.ds.filter(k=>!co(k)),xong=keo.gui>=n||!!keo.loi;
      return'<div class="m-kn-lo"><progress max="'+n+'" value="'+da+'" aria-labelledby="kn-keo-so"></progress><p class="bv-phu" id="kn-keo-so" aria-live="polite">Đã kéo về '+da+'/'+n
          +(!xong?'. Đang gửi yêu cầu '+keo.gui+'/'+n+'.':con.length?'. Còn '+con.length+' mục đang về, Bàn Việc nhận trong vài phút.':'. Xong.')+'</p>'
        +(keo.loi?'<p class="bv-loi">'+e(keo.loi)+'</p>':'')
        +(xong?nhomKhoi('keo:con','Đang về','canh',con,'',false,k=>'<li class="m-kn-dong1"><b>'+e(k.split('/').pop())+'</b>'+(M.get(k)?'':' → không còn trong thư viện')+'</li>')
          +nhomKhoi('keo:da','Đã về máy','tot',keo.ds.filter(co),'',false,k=>'<li class="m-kn-dong1"><b>'+e(k.split('/').pop())+'</b></li>'):'')+'</div>'};
    const bangTv=(K,tv,goi)=>{const la=Array.isArray(K.cho_duyet),vai=(Array.isArray(K.vai_cong_ty)?K.vai_cong_ty:[]).filter(v=>typeof v==='string'&&v),
        c=tv.filter(LOC_TV[locTv][1]).filter(khop),G=nhomTen(tv.filter(x=>!x.he_thong)),tim_=!!HM.bv.kd(tim),dc=tv.filter(x=>!coMay(x)&&chon.has(x.ma)).length,
        tatCa=tv.filter(x=>chuaKeo(x)&&khop(x)).length,dang=!!keo&&keo.gui<keo.ds.length&&!keo.loi;
      const dongTv=(x,ly)=>!x.thu_vien?dongGoi(x):'<li class="m-kn-dong" data-ma="'+e(x.ma)+'">'+(coMay(x)||x.cho_sep?'<span class="m-kn-o"></span>':'<input type="checkbox" class="m-kn-o" data-chon="'+e(x.ma)+'" aria-label="Chọn '+e(x.ten)+'"'+(chon.has(x.ma)?' checked':'')+'>')
        +'<span class="m-kn-ten"><b>'+e(x.ten)+'</b>'+(x.mo_ta?'<span class="m-kn-mt">'+e(tacDung(x.mo_ta))+'</span>':'')+(ly&&x.goi_y?'<span class="m-kn-ly">'+e(x.goi_y)+'</span>':'')
          +(x.cho_sep&&x.skill?'<details class="m-kn-xem"><summary>Xem lời dặn</summary><pre class="m-kn-chu">'+e(x.skill)+'</pre></details>':'')+'</span>'
        +'<span class="m-kn-tt bv-'+(x.cho_sep?'canh">Chờ sếp xem':x.da_cai?'tot">Đã kéo về':x.cua_toi?'tot">Của tôi':x.keo?'canh">Đang về':'phu">Chưa có')+'</span>'
        +'<span class="m-kn-viec">'+(x.cho_sep?(la?NH('giu',x.ma,'Giữ',true)+NH('sua',x.ma,'Sửa')+NH('bo',x.ma,'Bỏ'):'')      /* B81: sếp xem kỹ năng hệ thống soạn */
          :(x.da_cai||x.keo?N('bo-keo',x.ma,'Bỏ'):x.cua_toi?'':N('cai',x.ma,'Kéo về',true))+(ly&&x.goi_y?N('bo-goi-y',x.ma,'Bỏ gợi ý'):'')+(la?N('go-kho',x.ma,'Gỡ khỏi kho'):''))
        +(la&&!x.cho_sep?'<details class="m-kn-doi"><summary>Đổi tầng</summary><select class="bv-o" data-tang aria-label="Tầng mới của '+e(x.ten)+'"><option value="moi ban">Mọi bàn</option>'
          +vai.map(v=>'<option value="vai '+e(v)+'">Bàn theo vai '+e(v)+'</option>').join('')+'</select><button type="button" class="dna-nut" data-lam="doi-tang" data-ma="'+e(x.ma)+'">Đổi</button></details>':'')+'</span></li>'
        +(suaHt===x.ma?'<li class="m-kn-sua"><label class="bv-nhan">Lời dặn của kỹ năng<textarea class="bv-o" id="kn-ht-o" rows="14" spellcheck="false">'+e(x.skill||'')+'</textarea></label>'
          +'<div class="bv-hang"><button type="button" class="dna-nut hm-nut-chinh" data-lam="ht-luu" data-ma="'+e(x.ma)+'">Lưu và giữ</button><button type="button" class="dna-nut" data-lam="ht" data-hanh="thoi" data-ma="">Thôi</button></div></li>':'');
      /* B47: gợi ý theo vai (nút Cài), cùng khuôn dòng với kho */
      const dongGoi=x=>'<li class="m-kn-dong"><span class="m-kn-o"></span><span class="m-kn-ten"><b>'+e(x.ten||x.ma)+'</b>'+(x.mo_ta?'<span class="m-kn-mt">'+e(tacDung(x.mo_ta))+'</span>':'')
        +(x.ly_do?'<span class="m-kn-ly">Hợp với bạn vì: '+e(x.ly_do)+'</span>':'')+'</span><span class="m-kn-tt bv-'+(x.da_cai?'tot">Đã cài':'phu">Chưa có')+'</span>'
        +'<span class="m-kn-viec">'+(x.da_cai?'':N('cai',x.ma,'Cài',true))+'</span></li>';
      const vd=c.filter(vua),cv=c.filter(x=>!vua(x));
      const gy=cv.filter(x=>x.goi_y).sort((a,b)=>a.goi_y_hang-b.goi_y_hang).concat(goi.filter(khop)),ht=cv.filter(x=>x.he_thong),sd=cv.filter(x=>!x.he_thong),nhom=new Map(),
        choSep=ht.filter(x=>x.cho_sep).length;
      sd.slice().sort((a,b)=>String(a.ten).localeCompare(String(b.ten))).forEach(x=>{const g=G.get(x.ma)||'';if(!nhom.has(g))nhom.set(g,[]);nhom.get(g).push(x)});
      const ten=[...nhom.keys()].sort((a,b)=>!a-!b||a.localeCompare(b));
      return'<section class="dna-the bd-pb m-kn-tv" style="--mau:var(--dna-p4)"><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">Kho kỹ năng công ty</h2><em>'+(tv.length+goi.length)+'</em></span>'
        +'<p class="bv-phu">Kỹ năng dùng chung của công ty. Kéo về thì trợ lý của bạn dùng được từ việc kế tiếp.</p>'+veKeo(tv)
        +'<div class="bv-hang" role="group" aria-label="Lọc thư viện">'+Object.keys(LOC_TV).map(k=>'<button type="button" class="dna-chip'+(locTv===k?' dang':'')+'" aria-pressed="'+(locTv===k)+'" data-lam="loc-tv" data-loc="'+k+'">'
            +LOC_TV[k][0]+' ('+tv.filter(LOC_TV[k][1]).length+')</button>').join('')+'</div>'
        +'<div class="bv-hang"><label class="vh" for="kn-tv-tim">Tìm trong thư viện</label><input class="bv-o m-kn-tim" id="kn-tv-tim" data-khoa="kn-tv-tim" type="search" placeholder="Tìm theo tên hay việc" autocomplete="off" value="'+e(tim)+'">'
          +'<button type="button" class="dna-nut hm-nut-chinh" data-lam="keo-het"'+(tatCa&&!dang?'':' disabled')+'>Kéo về tất cả chưa có ('+tatCa+')</button>'
          +'<button type="button" class="dna-nut" data-lam="keo-chon"'+(dc&&!dang?'':' disabled')+'>Kéo về các mục đã chọn ('+dc+')</button></div>'
        +(c.length||gy.length?(vd.length?nhomKhoi('tv:vua','Bạn vừa đưa lên','tot',vd,'',true,x=>dongTv(x,false)):'')
            +(gy.length?nhomKhoi('tv:goi-y','Hợp với việc của bạn','tot',gy,gy.some(x=>x.thu_vien&&chuaKeo(x))?'<button type="button" class="dna-nut" data-lam="keo-goi-y"'+(dang?' disabled':'')+'>Kéo về tất cả gợi ý ('+gy.filter(x=>x.thu_vien&&chuaKeo(x)).length+')</button>':'',tim_,x=>dongTv(x,true)):'')      /* nhóm rỗng không hiện */
            +(ht.length?nhomKhoi('tv:he-thong','Hệ thống soạn','',ht,la&&choSep?'<em class="bv-canh">'+choSep+' chờ bạn xem</em>':'',tim_,x=>dongTv(x,false)):'')
            +(sd.length?nhomBoc('tv:sep','Sếp đưa lên',sd.length,'',tim_,()=>ten.map(g=>{const ds=nhom.get(g),n=ds.filter(chuaKeo).length;
              return nhomKhoi('tv:'+g,g?e(g):'Khác','',ds,n?'<button type="button" class="dna-nut" data-lam="keo-nhom" data-nhom="'+e(g)+'"'+(dang?' disabled':'')+'>Kéo về cả nhóm ('+n+')</button>':'',tim_||ten.length===1,x=>dongTv(x,false))}).join('')):'')      /* một nhóm con thì mở sẵn */
          :'<p class="bv-phu">'+(tim_?'Không có kỹ năng nào khớp “'+e(tim)+'”. Gõ ít chữ hơn, ví dụ “báo giá”, hay xoá chữ trong ô tìm để xem hết.':locTv==='chua'?'Máy này đã có mọi kỹ năng trong thư viện.':'Chưa có kỹ năng nào ở đây. Bấm sang nhóm khác ở hàng trên để xem kỹ năng công ty có sẵn.')+'</p>')+'</section>'};
    const ve=s=>{const K=((s&&s.tram)||{}).ky_nang,co=!!K&&typeof K==='object',D=co?(K.dang||[]).filter(x=>x&&x.ma):[],kho=co?(K.kho||[]).filter(x=>x&&x.ma):[];
      const L=co?(K.luat||[]).filter(x=>x&&x.ma):[],rong=co&&K.tong===0;      /* rong: cả thư viện công ty chưa có mục nào */
      const vai=co&&Array.isArray(K.vai)?K.vai.filter(v=>typeof v==='string'&&v):[];      /* B77: các vai công ty đang chọn cho bàn này */
      const toi=D.filter(x=>x.nguon==='toi'),cd=co&&Array.isArray(K.cho_duyet)?K.cho_duyet.length:0;sep=co&&Array.isArray(K.cho_duyet);
      const TT=co&&Array.isArray(K.tu_tao)?K.tu_tao.filter(x=>x&&x.ma&&x.tt==='moi'&&!x.da_dung):[];      /* B79: đề xuất chưa dùng */
      const vd=co&&K.video&&typeof K.video==='object'?K.video:null;if(vd&&vd.xong===false)batXem(vd);else if(vd)moKhoa();
      if(sua&&!TT.some(x=>x.ma===sua))sua='';if(suaHt&&!kho.some(x=>x.ma===suaHt&&x.cho_sep))suaHt='';
      chonToi.forEach(m=>{if(!toi.some(x=>x.ma===m&&x.rieng))chonToi.delete(m)});
      if(co&&the==null)the=toi.length||cd||TT.length?'toi':'them';      /* mặc định Của tôi; máy chưa có kỹ năng nào của riêng mình thì thẻ Thêm */
      const dem={toi:toi.length,'cong-ty':L.length+D.filter(x=>x.nguon==='cong-ty'||x.nguon==='thu-vien').length,vai:D.filter(x=>x.nguon==='vai').length,kho:kho.filter(x=>!x.da_cai&&!x.cua_toi).length};
      THE.forEach(t=>{const b=$('kn-t-'+t[0]);b.textContent=t[1]+(t[0] in dem?' ('+dem[t[0]]+')':'')+(t[0]==='toi'&&cd?' · '+cd+' chờ duyệt':'');
        b.setAttribute('aria-selected',String(the===t[0]));b.classList.toggle('dang',the===t[0])});
      $('kn-them').hidden=!co;$('kn-p-them').hidden=the!=='them';$('kn-noi').hidden=the==='them';
      const du=co&&K.duong||{},luc=du.luc>0?new Date(du.luc*1000):null;      /* B78: đường đang dùng, lần nhận cuối */
      $('kn-duong').innerHTML=!co?'':(K.tong<0||du.kenh==='chua-noi'&&!luc?'<span class="bv-canh">Chưa lấy được kỹ năng từ công ty. Bàn Việc đang thử lại.</span>'
        :'Trợ lý đang dùng '+(L.length+D.filter(x=>x.bat!==false).length)+' kỹ năng. Nhận từ công ty'+(du.kenh==='hop-thu'?' qua hộp thư':du.kenh==='lan'?' qua mạng nội bộ':'')
          +(luc?', lần cuối '+('0'+luc.getHours()).slice(-2)+':'+('0'+luc.getMinutes()).slice(-2)+' ngày '+ngay(du.luc):'')+'.');
      if(lan)HM.dat($('kn-kq'),bangKq(lan,D));      /* B78: bảng kết quả lần thả vừa rồi theo câu trả lời mới của công ty */
      if(!co)return HM.dat($('kn-noi'),'<section class="dna-the"><p class="bv-phu">Chưa có. Máy này chưa nhận được danh sách kỹ năng từ công ty.</p></section>');
      HM.dat($('kn-noi'),the==='kho'?veKho(K,kho):the==='toi'?deXuat(TT)+veToi(K,toi):the==='cong-ty'?veCongTy(L,D,rong):the==='vai'?veVai(D,vai):'')};
    const XONG={'tro-ly-dung':'Đã bật cho riêng bạn. Trợ lý dùng từ việc kế tiếp.','tro-ly-bo':'Đã bỏ đề xuất này.','tro-ly-tat':'Đã tắt gợi ý kỹ năng.',
      'tro-ly-bat':'Đã bật lại gợi ý kỹ năng.',cai:'Đã cài. Trợ lý dùng được từ việc kế tiếp.',bat:'Đã bật.',tat:'Đã tắt.',xoa:'Đã xoá.','de-xuat':'Đã gửi đề xuất về công ty.','xin-xem':'Đã gửi. Đang chờ người duyệt xem.',
      'de-xuat-het':'Đã xếp các kỹ năng chưa gửi để gửi lên công ty.','gui-lai':'Đã xếp các mục lỗi để gửi lại.','bo-keo':'Đã bỏ khỏi máy này.','bo-goi-y':'Đã bỏ gợi ý. Bàn Việc không gợi ý lại kỹ năng này.',
      'dua-kho':'Đã xếp để đưa vào kho công ty. Công ty nhận trong vài phút.','go-kho':'Đã gỡ khỏi kho. Máy đã kéo về vẫn giữ.'};
    /* B78: cột Trên máy này, Ở công ty của bảng Của tôi: [lớp chữ, chữ]. B221: chữ trên màn gọi máy chủ là "công ty", không "Host" */
    const may=x=>chan(x)?['loi','Bị chặn']:x.bat?['tot','Đang bật']:['phu','Đang tắt'];
    const host=x=>{const d=x.dx||{};return x.rieng&&!d.tt?['phu','Chỉ máy tôi']:d.tt==='gui'?['canh','Đang gửi']:d.tt==='cho'?['canh','Công ty đã nhận, chờ duyệt']
      :d.tt==='trung'?['phu','Trùng, bỏ qua: '+(d.ly_do||'')]:d.tt==='duyet'&&THU_VIEN.test(d.tang||'')?['tot','Đã lưu lên công ty'+(d.phien_ban?', bản '+e(d.phien_ban):'')]
      :d.tt==='duyet'?['tot','Đã duyệt'+(d.phien_ban?', bản '+e(d.phien_ban):'')]:d.tt==='chan'?['loi','Bị chặn: '+(d.ly_do||'')]:d.tt==='bo'?['loi','Công ty từ chối'+(d.ly_do?': '+d.ly_do:'')]
      :d.tt==='loi'?['loi',(/^(Trùng|Giống)/.test(d.ly_do||'')?'Công ty không nhận: ':'Gửi lỗi: ')+(d.ly_do||'')]:chan(x)?['phu','Không gửi khi còn bị chặn']:x.cho_gui?['phu','Sắp gửi']:['phu','Chưa gửi']};
    const laLoi=x=>chan(x)||host(x)[0]==='loi',daLen=x=>!!x.dx&&(x.dx.tt==='cho'||x.dx.tt==='duyet');
    const LOC={tat:['Tất cả',()=>true],len:['Đã lên công ty',daLen],trung:['Trùng',x=>!!x.dx&&x.dx.tt==='trung'],loi:['Lỗi',laLoi]};
    const bangToi=ds=>{const c=ds.filter(LOC[loc][1]).sort((a,b)=>laLoi(b)-laLoi(a)||String(a.ten).localeCompare(String(b.ten))),so=Math.max(1,Math.ceil(c.length/TRANG));
      trang=Math.max(0,Math.min(trang,so-1));
      const chuaGui=ds.some(x=>x.bat&&!chan(x)&&!x.dx&&!x.cho_gui&&!x.tro_ly&&!x.rieng),dc=sep?ds.filter(x=>chonToi.has(x.ma)).length:0,guiLai=ds.some(x=>x.dx&&x.dx.tt==='loi'&&x.bat&&!chan(x));
      return'<div class="bv-hang" role="group" aria-label="Lọc kỹ năng của tôi">'+Object.keys(LOC).map(k=>'<button type="button" class="dna-chip'+(loc===k?' dang':'')+'" aria-pressed="'+(loc===k)+'" data-lam="loc" data-loc="'+k+'">'
          +LOC[k][0]+' ('+ds.filter(LOC[k][1]).length+')</button>').join('')
        +(chuaGui?N('de-xuat-het','','Đề xuất tất cả cho công ty',true):'')+(guiLai?N('gui-lai','','Gửi lại các mục lỗi'):'')
        +(sep&&ds.some(x=>x.rieng)?'<button type="button" class="dna-nut hm-nut-chinh" data-lam="dua-chon"'+(dc?'':' disabled')+'>Đưa các mục đã chọn vào kho ('+dc+')</button>':'')+'</div>'
        +(c.length?'<div class="m-kn-bang-o"><table class="m-kn-bang"><thead><tr>'+(sep?'<th scope="col"><span class="vh">Chọn</span></th>':'')+'<th scope="col">Kỹ năng</th><th scope="col">Trên máy này</th><th scope="col">Ở công ty</th><th scope="col"><span class="vh">Việc</span></th></tr></thead><tbody>'
          +c.slice(trang*TRANG,trang*TRANG+TRANG).map(x=>{const m=may(x),h=host(x);
            const o=x.rieng&&x.bat&&!chan(x);
            return'<tr>'+(sep?'<td>'+(o?'<input type="checkbox" class="m-kn-o" data-chon-toi="'+e(x.ma)+'" aria-label="Chọn '+e(x.ten||x.ma)+'"'+(chonToi.has(x.ma)?' checked':'')+'>':'')+'</td>':'')+'<th scope="row">'+e(x.ten||x.ma)+(chan(x)?'<details><summary>Vì sao bị chặn</summary>'+buoc(x)+'</details>':'')+'</th><td class="bv-'+m[0]+'">'+m[1]+'</td><td class="bv-'+h[0]+'">'+e(h[1])+'</td><td>'
              +(x.dx&&x.dx.tt==='loi'&&!/^(Trùng|Giống)/.test(x.dx.ly_do||'')&&x.bat&&!chan(x)?N('de-xuat',x.ma,'Gửi lại'):'')+nutKho(x)+(oKho(x)?nutXemKho(x.dx.khoa):'')+N('xoa',x.ma,'Xoá')+'</td></tr>'}).join('')+'</tbody></table></div>'
          +(so>1?'<div class="bv-hang m-kn-trang"><button type="button" class="dna-nut" data-lam="trang" data-d="-1"'+(trang?'':' disabled')+'>Trang trước</button><span>Trang '+(trang+1)+'/'+so+'</span>'
            +'<button type="button" class="dna-nut" data-lam="trang" data-d="1"'+(trang<so-1?'':' disabled')+'>Trang sau</button></div>':'')
          :'<p class="bv-phu">Không có mục nào ở đây.</p>')};
    /* B78: kết quả một lần thả nhiều kỹ năng, theo câu trả lời của công ty: dòng tổng rồi các nhóm thu gọn có số đếm. Lỗi và Bị chặn tự mở
       (cần người làm gì đó). Mục trùng (xám, không phải lỗi) mỗi mục một dòng "tên → trùng với X". Nhiều mục thì có ô tìm trong kết quả. */
    const KQ={loi:['loi','Lỗi'],chan:['loi','Bị chặn'],trung:['phu','Trùng bỏ qua'],dang:['canh','Đang gửi'],luu:['tot','Đã lưu vào thư viện'],len:['tot','Đã lên công ty'],rieng:['tot','Chỉ trên máy tôi'],bo:['canh','Bỏ qua, không phải kỹ năng']},THU=Object.keys(KQ);
    const NOI={'cong-ty':'Đã có trong kho công ty.',cho:'Đã gửi lên công ty, đang chờ duyệt. Có thể nằm ngay trong lần thả này.',may:'Đã có trên máy này, trong nhóm Của tôi.'};
    const theo=(x,M,rieng)=>{if(x.kq==='co')return{ten:x.ten,kq:'trung',tr:{ten:x.ten,giong:100,o:'may'}};if(x.kq!=='bat')return x;const toi=M.get(x.ma)||{};
      const d=(M.get(x.ma)||{}).dx||{};if(rieng||(M.get(x.ma)||{}).rieng)return{ten:x.ten,kq:'rieng'};      /* lần thả Chỉ máy tôi: không chờ trạng thái mới */
      return d.tt==='trung'?{ten:x.ten,kq:'trung',tr:d.trung||{},ma:x.ma,mo_ta:toi.mo_ta}:d.tt==='loi'||d.tt==='bo'?{ten:x.ten,kq:'loi',ly_do:d.ly_do}:d.tt==='chan'?{ten:x.ten,kq:'chan',ly_do:d.ly_do}
        :d.tt==='duyet'&&THU_VIEN.test(d.tang||'')?{ten:x.ten,kq:'luu'}:d.tt==='cho'||d.tt==='duyet'?{ten:x.ten,kq:'len',ly_do:d.tt==='cho'?'chờ sếp duyệt':'đã duyệt'}:{ten:x.ten,kq:'dang'}};
    /* B86: mỗi mục trùng một câu lý do và một nút nên bấm. o 'may': đúng kỹ năng đã có trên máy, không có gì để làm */
    const oTrung=(t,x)=>t.o==='may'?'Máy này đã có đúng kỹ năng này. Bàn Việc không thêm lần nữa.'
      :t.giong>0&&t.giong<100?'Giống '+e(t.giong)+'% với <b>'+e(t.ten||'')+'</b> đã có, nên công ty không nhận.'
        +'<details class="m-kn-xem"><summary>Xem khác nhau chỗ nào</summary><span>Bản của bạn: '+e(x.mo_ta||'không có mô tả')+'</span><span>Bản đã có: '+e(t.mo_ta||'không có mô tả')+(NOI[t.o]?' '+NOI[t.o]:'')+'</span></details>'
      :(t.o==='cho'?'Trùng với <b>'+e(t.ten||'')+'</b> vừa gửi lên công ty':'Công ty đã có <b>'+e(t.ten||'')+'</b>')+', nên không gửi nữa.'+(x.ma&&!giu.has(x.ma)?'<span class="bv-hang">'+N('xoa',x.ma,'Xoá bản của tôi',true)+(sep?'<button type="button" class="dna-nut" data-lam="giu" data-ma="'+e(x.ma)+'">Vẫn giữ</button>':'')+'</span>':'');
    const bangKq=(l,D)=>{const M=new Map(D.filter(x=>x.nguon==='toi').map(x=>[x.ma,x])),
        c=l.ra.map(x=>theo(x,M,l.rieng)).concat(l.bo.map(b=>({ten:b[0],kq:'bo',ly_do:b[1]}))),dem=k=>c.filter(x=>x.kq===k).length,g=l.g,q=HM.bv.kd(kqTim);
      const so=dem('len')+dem('luu'),nhan=dem('luu')&&!dem('len')?'Đã lưu vào thư viện':'Đã lên công ty';
      const n=l.ra.length,bat=l.ra.filter(x=>x.kq==='bat'||x.kq==='co').length,di=l.ra.filter(x=>x.kq==='bat').map(x=>theo(x,M,l.rieng)),ve_=di.filter(x=>x.kq!=='dang').length;
      return'<p class="bv-tot">Đã rà xong '+n+'/'+n+' trên máy bạn, đã bật '+(bat===n?'':bat+' kỹ năng ')+'cho bạn dùng.</p>'      /* B86: dùng được ngay, không chờ công ty */
        +(!l.rieng&&di.length&&g&&g.ok?'<div class="m-kn-lo"><progress max="'+di.length+'" value="'+ve_+'" aria-labelledby="kn-gui-so"></progress><p class="bv-phu" id="kn-gui-so">Gửi lên công ty: '
          +(ve_<di.length?'đang gửi… ':'')+'Công ty đã nhận '+ve_+'/'+di.length+'.</p></div>':'')
        +'<p class="m-kn-tong">'+(l.rieng?'Chỉ trên máy tôi '+dem('rieng'):nhan+' '+so)+' - Trùng bỏ qua '+dem('trung')+' - Lỗi '+dem('loi')+'</p>'
        +(dem('luu')?'<p class="bv-tot">Đã vào kho công ty. Xem trong thẻ Kho kỹ năng công ty. '+nutXemKho('')+'</p>':'')
        +(dem('chan')?'<p class="bv-loi">Bị chặn '+dem('chan')+': mở nhóm Bị chặn để xem vì sao.</p>':'')
        +(g&&g.loi?'<p class="bv-loi">'+e(HM.loiDoc(g.loi))+'</p>':'')
        +(c.length>BANG?'<div class="bv-hang"><label class="vh" for="kn-kq-tim">Tìm trong kết quả</label><input class="bv-o m-kn-tim" id="kn-kq-tim" data-khoa="kn-kq-tim" type="search" placeholder="Tìm trong kết quả" autocomplete="off" value="'+e(kqTim)+'"></div>':'')
        +THU.map(k=>{const ds=c.filter(x=>x.kq===k&&(!q||HM.bv.kd(x.ten).indexOf(q)>=0)).sort((a,b)=>String(a.ten).localeCompare(String(b.ten)));
          if(!ds.length&&k!=='loi'&&!(k==='len'&&!dem('luu')&&!l.rieng)&&!(k==='trung'))return'';      /* B81: lần thả Chỉ máy tôi không có nhóm Đã lên công ty rỗng */
          return nhomKhoi('kq:'+k,KQ[k][1],KQ[k][0],ds,'',(k==='loi'||k==='chan')&&ds.length||!!q&&ds.length,
            x=>'<li class="m-kn-dong1"><b>'+e(x.ten)+'</b>'+(x.kq==='trung'?' → '+oTrung(x.tr,x):x.ly_do?' → '+e(x.ly_do):'')
              +(x.kq==='chan'&&x.ma?'<span class="bv-hang">'+N('xoa',x.ma,'Xoá kỹ năng này',true)+N('xin-xem',x.ma,'Nhờ người duyệt xem')+'</span>':'')+'</li>')}).join('')};
    const guiNhieu=async(c,noi)=>{const kq=$('kn-kq'),n=c.nhom.length,ra=[],rieng=noi==='rieng';
      kq.innerHTML='<div class="m-kn-lo"><p id="kn-lo-chu"></p><progress id="kn-lo-tien" max="'+n+'" value="0" aria-labelledby="kn-lo-so"></progress><p class="bv-phu" id="kn-lo-so" aria-live="polite">Đã rà 0/'+n+' trên máy bạn</p></div>';
      let ke=0,xong=0;const lam=async()=>{while(ke<n){const i=ke++,g=c.nhom[i];$('kn-lo-chu').textContent='Đang rà: '+g.ten;let j;      /* B86: SONG mục một lúc */
        try{j=await api.lam('ky-nang-them',Object.assign(await docNhom(g),{gui:false},rieng?{rieng:true}:{}),false,true)}catch(err){j={loi:err.message}}
        const q=(j&&Array.isArray(j.quet)?j.quet:[]).filter(x=>typeof x==='string');
        ra[i]=!j||j.loi?{ten:g.ten,kq:'loi',ly_do:HM.loiDoc(j&&j.loi)}:j.giong?{ten:g.ten,kq:'co',ma:j.ma}:q.length?{ten:g.ten,kq:'chan',ly_do:(j.giai_thich||{}).chan||q[0],ma:j.ma}:{ten:g.ten,kq:'bat',ma:j.ma};
        xong++;$('kn-lo-tien').value=xong;$('kn-lo-so').textContent='Đã rà '+xong+'/'+n+' trên máy bạn ('+Math.floor(xong*100/n)+'%)'}};
      await Promise.all(Array.from({length:Math.min(SONG,n)},lam));
      const lo=!rieng&&ra.some(x=>x.kq==='bat')?await api.lam('ky-nang',{lenh:'de-xuat-lo',ma:''}):null;
      lan={ra,bo:c.bo,g:lo,rieng};kqTim='';THU.map(k=>'kq:'+k).forEach(k=>{mo.delete(k);daDong.delete(k);delete them[k]});kq.__h=null;const s=api.trang(),K=((s&&s.tram)||{}).ky_nang;HM.dat(kq,bangKq(lan,(K&&K.dang||[]).filter(x=>x&&x.ma)))};
    const sangThem=()=>{if(the!=='them'){the='them';ve(api.trang())}};
    /* chon, boThem: lần chọn bằng hộp của Windows (B86) và các mục Bàn Việc đã bỏ qua khi đọc. Thả thì không có hai thứ này: chỉ bàn sếp được hỏi như trước */
    const nhan=async(ds,chon,boThem)=>{sangThem();const kq=$('kn-kq');lan=null;kq.innerHTML='<p class="bv-phu">Đang đọc thư mục…</p>';let c;
      try{c=await chia(ds)}catch(err){c={nhom:[],bo:[]}}
      if(boThem)c.bo=c.bo.concat(boThem);
      if(!c.nhom.length&&boThem&&boThem.length){kq.innerHTML='<p class="bv-loi">'+e(boThem[0][0])+': '+e(boThem[0][1])+'.</p>';return}
      const noi=c.nhom.length&&(chon||sep)?await hoiNhan(c.nhom.map(g=>g.ten),chon,sep):'kho';      /* B81: bàn sếp chọn một lần cho cả lần thả */
      if(!noi){kq.innerHTML='<p class="bv-phu">Đã thôi. Chưa nhận kỹ năng nào.</p>';return}
      if(c.nhom.length>1||c.nhom.length===1&&c.bo.length)return guiNhieu(c,noi);
      gui(ds,noi)};
    const gui=async(ds,noi)=>{const kq=$('kn-kq'),rieng=noi==='rieng';lan=null;kq.innerHTML='<p class="bv-phu">Đang đọc…</p>';let k;
      try{k=await gom(ds)}catch(err){kq.innerHTML=khung('loi',e(err.message),'<button type="button" class="dna-nut hm-nut-chinh" data-lam="chon" data-kieu="muc">Chọn thư mục khác</button>');return}
      if(rieng)k.rieng=true;
      const j=await api.lam('ky-nang-them',k),q=(j&&Array.isArray(j.quet)?j.quet:[]).filter(x=>typeof x==='string');
      kq.innerHTML=!j||j.loi?'<p class="bv-loi">'+e(HM.loiDoc(j&&j.loi))+'</p>'
        :q.length?buoc({ma:j.ma,quet:q,giai_thich:j.giai_thich})
        :j.giong?khung('phu','Máy này đã có đúng kỹ năng "'+e(k.ten)+'" rồi. Bàn Việc không thêm lần nữa.')
        :'<p class="bv-tot">'+(j.ban>1?'Đã cập nhật kỹ năng "'+e(k.ten)+'" lên bản '+e(j.ban)+'.':'Đã thêm và bật kỹ năng "'+e(k.ten)+'" '+(rieng?'chỉ trên máy bạn.':'cho riêng bạn.'))
          +(j.dx&&j.dx.tt!=='loi'?' Đã gửi lên công ty.':'')+'</p>'+tienDo({bat:true,dx:j.dx,rieng})};
    HM.bam(goc,{
      the:b=>{the=b.dataset.the;ve(api.trang())},
      /* B86: hộp chọn của Windows (Bàn Việc trên máy mở và đọc), không còn ô chọn tệp của trình duyệt. Đóng hộp thì không làm gì */
      chon:async b=>{const kieu=b.dataset.kieu==='zip'?'zip':'muc';sangThem();const kq=$('kn-kq');lan=null;b.disabled=true;
        kq.innerHTML='<p class="bv-phu">Đang mở hộp chọn của Windows. Chọn xong thì bấm Chọn.</p>';
        const j=await api.lam('chon-ky-nang',{kieu},false,true);b.disabled=false;
        if(!j||j.loi){kq.innerHTML='<p class="bv-loi">'+e(HM.loiDoc(j&&j.loi))+'</p>';return}
        if(j.thoi){kq.innerHTML='';return}
        nhan((Array.isArray(j.tep)?j.tep:[]).filter(Array.isArray).map(x=>[String(x[0]),new Blob([String(x[1])])]),{so:+j.muc||0,zip:kieu==='zip'},
          (Array.isArray(j.bo)?j.bo:[]).filter(Array.isArray).map(x=>[String(x[0]),String(x[1])]))},
      sua:b=>{sua=b.dataset.ma||'';ve(api.trang());const o=$('kn-sua-o');if(o)o.focus()},
      'luu-sua':b=>{const o=$('kn-sua-o');HM.lam(b,'ky-nang',{lenh:'tro-ly-dung',ma:b.dataset.ma,chu:o?o.value:''},XONG['tro-ly-dung']).then(j=>{if(j){sua='';ve(api.trang())}})},
      loc:b=>{loc=b.dataset.loc;trang=0;ve(api.trang())},
      trang:b=>{trang+=+b.dataset.d;ve(api.trang());const t=goc.querySelector('.m-kn-bang');t&&t.scrollIntoView({block:'nearest'})},
      quyet:b=>{const li=b.closest('li'),t=li.querySelector('[data-tang]'),l=li.querySelector('[data-ly-do]');
        HM.lam(b,'ky-nang',b.dataset.lenh==='duyet'?{lenh:'duyet',ma:li.dataset.ma,tang:t?t.value:''}:{lenh:'khong-duyet',ma:li.dataset.ma,ly_do:l?l.value.trim():''},
          b.dataset.lenh!=='duyet'?'Đã báo bàn gửi là không duyệt.':t&&t.value==='thu vien'?'Đã duyệt. Kỹ năng vào kho công ty.':'Đã duyệt. Công ty phát cho các bàn trong ít phút.')},
      lenh:async b=>{const l=b.dataset.lenh;if(!XONG[l])return;if(l==='xoa'&&!await HM.hoi('Xoá kỹ năng này khỏi máy của bạn?','Xoá'))return;
        if(l==='go-kho'&&!await HM.hoi('Gỡ kỹ năng này khỏi kho công ty? Máy đã kéo về vẫn giữ.','Gỡ khỏi kho'))return;
        const j=await HM.lam(b,'ky-nang',l==='dua-kho'?{lenh:l,ma:'',ds:[b.dataset.ma]}:{lenh:l,ma:b.dataset.ma},l==='cai'?'':XONG[l]);if(j&&l==='cai')HM.bao(j.msg||XONG.cai)},
      'mo-nhom':b=>{const id=b.dataset.nhom;if(b.getAttribute('aria-expanded')==='true'){mo.delete(id);daDong.add(id)}else{mo.add(id);daDong.delete(id)}ve(api.trang())},
      'them-nhom':b=>{const id=b.dataset.nhom;them[id]=(them[id]||TRANG)+TRANG;ve(api.trang())},
      'loc-tv':b=>{locTv=b.dataset.loc;ve(api.trang())},
      'xem-kho':b=>{den=b.dataset.ma||'';the='kho';locTv='tat';tim='';ve(api.trang());
        const d=den&&goc.querySelector('.m-kn-tv li[data-ma="'+CSS.escape(den)+'"]')||goc.querySelector('.m-kn-tv');if(d){d.scrollIntoView({block:'center'});d.classList.add('m-kn-den')}},
      giu:b=>{giu.add(b.dataset.ma);ve(api.trang())},
      /* B81: sếp xem kỹ năng hệ thống soạn: Giữ, Sửa (ô chữ, Lưu và giữ), Bỏ; đưa nhiều kỹ năng chỉ máy tôi vào kho */
      ht:async b=>{const h=b.dataset.hanh,ma=b.dataset.ma;if(h==='sua'||h==='thoi'){suaHt=h==='sua'?ma:'';ve(api.trang());const o=$('kn-ht-o');if(o)o.focus();return}
        if(h==='bo'&&!await HM.hoi('Bỏ kỹ năng hệ thống soạn này? Hệ thống không soạn lại nó.','Bỏ'))return;
        HM.lam(b,'ky-nang',{lenh:'he-thong',ma,hanh:h},h==='giu'?'Đã giữ. Mọi bàn thấy kỹ năng này trong kho.':'Đã bỏ.')},
      'ht-luu':b=>{const o=$('kn-ht-o');HM.lam(b,'ky-nang',{lenh:'he-thong',ma:b.dataset.ma,hanh:'sua',chu:o?o.value:''},'Đã sửa và giữ. Mọi bàn thấy bản này trong kho.').then(j=>{if(j){suaHt='';ve(api.trang())}})},
      'dua-chon':b=>{const ds=[...chonToi];if(ds.length)HM.lam(b,'ky-nang',{lenh:'dua-kho',ma:'',ds},XONG['dua-kho']).then(j=>{if(j){chonToi.clear();ve(api.trang())}})},
      'keo-goi-y':b=>keoNhieu(tvDs().filter(x=>x.goi_y&&chuaKeo(x)).map(x=>x.ma)),
      'keo-nhom':b=>{const ds=tvDs(),G=nhomTen(ds.filter(x=>!x.he_thong));keoNhieu(ds.filter(x=>(G.get(x.ma)||'')===b.dataset.nhom&&chuaKeo(x)&&khop(x)&&LOC_TV[locTv][1](x)).map(x=>x.ma))},
      'keo-chon':b=>keoNhieu(tvDs().filter(x=>!coMay(x)&&chon.has(x.ma)).map(x=>x.ma)),
      'keo-het':b=>keoNhieu(tvDs().filter(x=>chuaKeo(x)&&khop(x)).map(x=>x.ma)),
      'doi-tang':async b=>{const t=b.parentNode.querySelector('[data-tang]');const j=await HM.lam(b,'ky-nang',{lenh:'doi-tang',ma:b.dataset.ma,tang:t?t.value:''});if(j)HM.bao(j.msg||'Đã đổi tầng.')}
    });
    /* B78: thư viện trên bàn này; kéo về nhiều mục: mỗi lệnh LO_KEO mục, tiến độ theo số mục đã về máy */
    const tvDs=()=>{const s=api.trang(),K=((s&&s.tram)||{}).ky_nang;return((K&&K.kho)||[]).filter(x=>x&&x.ma&&x.thu_vien)};
    const keoNhieu=async ds=>{if(!ds.length)return;keo={ds,gui:0,loi:''};ve(api.trang());
      for(let i=0;i<ds.length;i+=LO_KEO){const j=await api.lam('ky-nang',{lenh:'keo',ma:'',ds:ds.slice(i,i+LO_KEO)},false,true);
        if(!j||j.loi){keo.loi=HM.loiDoc(j&&j.loi);break}keo.gui=Math.min(ds.length,i+LO_KEO);ve(api.trang())}
      chon.clear();await api.hoiNgay();ve(api.trang())};
    goc.addEventListener('input',ev=>{const o=ev.target;if(o.id==='kn-tv-tim')tim=o.value;else if(o.id==='kn-kq-tim')kqTim=o.value;else if(o.id==='kn-tim'){timDs=o.value;trang=0}else return;ve(api.trang());
      const m=$(o.id);if(m&&m!==o){m.focus();m.setSelectionRange(m.value.length,m.value.length)}});
    goc.addEventListener('toggle',ev=>{const d=ev.target;if(!d.dataset||!d.dataset.ct)return;if(d.open)ctMo.add(d.dataset.ct);else ctMo.delete(d.dataset.ct)},true);
    goc.addEventListener('change',ev=>{const o=ev.target;
      if(o.dataset&&o.dataset.chonToi){if(o.checked)chonToi.add(o.dataset.chonToi);else chonToi.delete(o.dataset.chonToi);ve(api.trang());return}
      if(o.dataset&&(o.dataset.chon||o.hasAttribute('data-chon-het'))){const ds=o.dataset.chon?[o]:[].slice.call(goc.querySelectorAll('[data-chon]'));
        ds.forEach(x=>{if(o.checked)chon.add(x.dataset.chon);else chon.delete(x.dataset.chon)});ve(api.trang())}});
    const tha=$('kn-tha'),coTep=ev=>ev.dataTransfer&&[].indexOf.call(ev.dataTransfer.types||[],'Files')>=0;
    /* B78: cả màn nhận thả (trước chỉ ô nhỏ; thả lệch ra ngoài thì trang chung bắt mà không báo gì) */
    ['dragenter','dragover'].forEach(k=>goc.addEventListener(k,ev=>{if(khoa)return ev.preventDefault();if(!coTep(ev)||$('kn-them').hidden)return;ev.preventDefault();tha.classList.add('tren')}));
    goc.addEventListener('dragleave',ev=>{if(!goc.contains(ev.relatedTarget))tha.classList.remove('tren')});
    goc.addEventListener('drop',async ev=>{if(khoa)return ev.preventDefault();if(!coTep(ev)||$('kn-them').hidden)return;ev.preventDefault();tha.classList.remove('tren');
      const kq=$('kn-kq'),ra=[],muc=[].map.call(ev.dataTransfer.items||[],i=>i.webkitGetAsEntry&&i.webkitGetAsEntry()).filter(Boolean);
      sangThem();lan=null;kq.innerHTML='<p class="bv-phu">Đang đọc…</p>';tha.scrollIntoView({block:'nearest'});
      for(const en of muc)await docMuc(en,'',ra);
      if(ra.length)nhan(ra);else kq.innerHTML='<p class="bv-loi">Không thấy tệp nào trong đó. Thả thư mục kỹ năng (có tệp SKILL.md) hay tệp .zip của nó.</p>'});
    this.bo=api.nghe(ve);
  },
  unmount(){this.bo&&this.bo();this.thoi&&this.thoi()}
});
