/* ================= man/tro-ly-zalo.js: màn Trợ lý Zalo của bàn người điều hành (B265b) =================
   Phần Tình trạng (#/man/tro-ly-zalo) có ở mọi bàn được xem. Hai phần có nút chính, hỏi về các nhóm (/hoi) và kích hoạt xã (/kich-hoat), chỉ có khi
   công ty kể tên phần đó trong tram.tro_ly_zalo.lenh. Chỉ bàn công ty cho phép mới thấy màn (tram.tro_ly_zalo.duoc).
   Dữ liệu thật: công ty ghi tro-ly-zalo.json vào hộp thư của bàn, Bàn Việc lọc rồi đưa vào /api/state (tram/tro_ly_zalo.py, docs/GIAO-THUC.md mục 32):
   tram.tro_ly_zalo = {duoc, luc, tt: nghe | mat | tat | '' (chưa rõ), tu, kiem (giây), lam (câu chỉ việc cần làm), han_muc, chat_luong}.
   Công ty chưa gửi lenh, canh, nhom, hoat_dong, nên với dữ liệu thật màn chỉ có phần Tình trạng với ba thẻ, không có mục Cần để ý và không gửi lệnh nào.
   Dữ liệu mẫu của bài kiểm có thêm: mau (đúng khi là dữ liệu mẫu), lenh: ['hoi', 'kich-hoat'], canh: [{muc: loi | canh, text, goi_y, luc}],
   nhom: [{ma, ten, xa}] (xa rỗng: nhóm chưa kích hoạt). Chữ của từng mục do công ty soạn, màn chỉ vẽ.
   Gửi, khi bàn có phần đó: cổng tro-ly-zalo {lenh: 'hoi', q} -> {ok, tl, nguon}; {lenh: 'kich-hoat', nhom, xa} -> {ok}. Tên xã gợi ý từ api.doc('an-giang'),
   tải một lần. Màn không gửi tin vào nhóm và không có phần duyệt tiền.
   Thiếu trường nào thì phần đó không vẽ, hay ghi "chưa có":
   han_muc (thẻ Hạn mức API): {co, con_lai, so_du_moc, muc: ok | bao | ngung_het, bao_duoi, ngung_duoi, hom_nay (USD), hom_nay_viec: [{ten, usd}],
   hom_nay_khoa: [{ten, lan, usd}] (số lần gọi và tiền hôm nay của từng khoá), du_bao_het_sau_ngay, het_han (giây; công ty chưa ghi thì không có), luc,
   khoa_thu: {con_lai, muc}}. Công ty chỉ gửi han_muc cho bàn được xem chi phí (GIAO-THUC mục 32): bàn khác không có thẻ này, không có dòng báo tiền,
   và thẻ Trợ lý Zalo rộng hết hàng.
   hoat_dong (số của trợ lý): {tra_ma (câu trả lời không gọi AI), goi_mo_hinh, tran_mo_hinh, sai_roi (ba số trong ngày), chay_lai, vang, vang_dai (giây)}.
   Hai thẻ chỉ vẽ số, giờ và tên việc có trong ZVIEC, nên khoá API và số điện thoại không có đường lên thẻ; tên khoá và chữ công ty soạn thì qua zChe.
   chat_luong (thẻ Chất lượng trợ lý) = {luc, ngay, tuan}; mỗi kỳ: so: {cau_hoi, tra_dung, chua_co, nghi_sot, sai_roi, may_sap, phut_tat, loi_mo,
   loi_sua}, cau: [{luc, kq: tra_dung | chua_co | nghi_sot | sai_roi, dk, ma}] mới nhất trước, sap: [{luc, phut}], loi: [{ma, dk, mo, sua}] (sua lớn hơn 0:
   đã sửa). Câu nghi sót nằm trong số câu trả "chưa có". Trợ lý chưa ghi từng câu trả lời nên dữ liệu thật chưa có cau_hoi, tra_dung, chua_co.
   Danh sách chỉ đọc các trường vừa kể: dk là điều kiện (một chuỗi hay mảng chuỗi), ma là mã mục; nguyên văn câu hỏi không có đường lên màn,
   còn dk và ma là chữ công ty soạn nên qua zChe. */
const ZE=HM.esc,PHAN=[['','Tình trạng'],['hoi','Hỏi về các nhóm'],['kich-hoat','Kích hoạt xã']];
const ZTT={nghe:['ok','Đang nghe tin nhắn'],mat:['loi','Mất đăng nhập'],tat:['loi','Đang tắt']};
const ZMAU=['Hôm nay các nhóm báo bao nhiêu kg?','Hôm nay nhóm nào đã báo?','Xã nào còn ấp chưa kích hoạt?'];
const ZVIEC=['Trợ lý','Chấm đêm','Đọc hợp đồng','Thử'];      /* tên việc cổng công ty phát; tên nào khác đều ghi là Khác */
const Z_HAN=3*86400;      /* số dư hết hạn trong ba ngày tới: thẻ đổi màu và có dòng báo, như lúc tiền sắp hết */
const ZMOI=20;      /* số dòng danh sách của thẻ Chất lượng dựng mỗi lần; còn nữa thì có nút Xem thêm */
/* các mục của thẻ Chất lượng: [mã (cũng là tên số đếm và giá trị kq), nhãn, lớp chấm (màu đoạn của mục trên thanh; null: không có chấm), câu nói danh sách là gì] */
const ZCL=[['cau_hoi','Câu hỏi',null,'Mọi câu người dùng hỏi trợ lý.'],['tra_dung','Trả đúng','ok','Câu có trả dữ liệu và chưa ai báo sai.'],
  ['chua_co','Trả “chưa có”','','Câu trợ lý trả lời là chưa có dữ liệu, gồm cả câu nghi sót.'],
  ['nghi_sot','Nghi sót','cho','Trợ lý đã trả “chưa có”, rồi tự tìm lại rộng hơn và thấy mục có thể khớp.'],['sai_roi','Bị báo “sai rồi”','loi','Câu người hỏi nhắn lại là “sai rồi”.'],
  ['may_sap','Máy công ty sập',null,'Mỗi dòng là một lần máy công ty sập.'],['loi_mo','Lỗi đang mở',null,'Lỗi của trợ lý đã ghi nhận, chưa sửa xong.'],['loi_sua','Lỗi đã sửa',null,'Lỗi của trợ lý đã sửa xong.']];
/* hoi: các câu vừa hỏi, mới nhất đứng đầu; xa: tên xã để gợi ý; ky, muc, gioi: kỳ (ngay | tuan), mục đang mở danh sách và số dòng đang hiện của thẻ Chất lượng */
const Z={goc:null,phan:'',ve:null,hoi:[],xa:null,ky:'ngay',muc:'',gioi:ZMOI};
const zl=t=>t&&t.tro_ly_zalo&&t.tro_ly_zalo.duoc?t.tro_ly_zalo:null;
/* các phần bàn này có: Tình trạng luôn có, phần gửi lệnh chỉ có khi công ty kể tên nó trong lenh */
const zPhan=z=>PHAN.filter(p=>!p[0]||z&&Array.isArray(z.lenh)&&z.lenh.indexOf(p[0])>=0);
/* mức của tiền API: 0 ổn; 1 còn dưới mức báo hay sắp hết hạn; 2 đã dưới mức ngừng hay đã hết hạn. Chưa có số liệu thì 0 */
const zTien=(z,now)=>{const h=z&&z.han_muc;if(!h||!h.co)return 0;const con=h.het_han>0?h.het_han-now:Infinity;
  return h.muc==='ngung_het'||con<=0?2:h.muc==='bao'||con<Z_HAN?1:0};
const zSo=(z,now)=>z?(z.canh||[]).length+(z.tt==='nghe'?0:1)+(zTien(z,now)?1:0):0;
const zLuc=(s,now)=>HM.gio(s)+(HM.ngay(s)===HM.ngay(now)?'':' ngày '+HM.ngay(s));
/* thời gian còn lại tới hạn: từ một ngày thì kể cả giờ lẻ (HM.dai bỏ giờ lẻ, "còn 1 ngày" có khi là gần hai ngày) */
const zCon=g=>g<86400?HM.dai(g):Math.floor(g/86400)+' ngày'+(g%86400>=3600?' '+Math.floor(g%86400/3600)+' giờ':'');
const zUsd=(x,gon)=>(+x||0).toLocaleString('vi-VN',{minimumFractionDigits:gon?0:2,maximumFractionDigits:2})+' USD';
const zDem=(x,don)=>typeof x==='number'&&x>=0&&isFinite(x)?x.toLocaleString('vi-VN')+' '+don:'chưa có';
/* chữ công ty soạn: che chuỗi giống khoá API và số điện thoại (còn ba số cuối), phòng khi phía công ty lọc sót.
   shortcut: dãy 10, 11 chữ số bắt đầu bằng 0 hay 84 nào cũng bị che, còn số tách kiểu khác nhóm 3 và 4 số (ví dụ từng cặp hai số) thì lọt;
   phía công ty phải lọc trước, lọc chắc rồi thì bỏ hàm này */
const zChe=s=>ZE(String(s==null?'':s).replace(/sk-[\w-]{8,}/g,'(khoá đã che)')
  .replace(/(^|[^\d.,])(?:\+?84[ .-]?|0)\d{2,3}[ .-]?\d{3}[ .-]?\d{3,4}(?!\d)/g,(m,a)=>a+'•••• ••• '+m.replace(/\D/g,'').slice(-3)));
/* tên xã khớp chữ gõ, gõ không dấu cũng ra, không tính chữ Xã, Phường, Đặc khu ở đầu: trùng cả tên thì chỉ lấy tên đó, không thì các tên có chứa chữ gõ */
const zBo=x=>HM.bv.kd(x).replace(/^(xa|phuong|dac khu) /,'');
const zXa=chu=>{const k=zBo(chu),ds=Z.xa||[],dung=ds.filter(x=>zBo(x)===k);return!k?[]:dung.length?dung:ds.filter(x=>zBo(x).indexOf(k)>=0)};
/* thanh ngang chỉ để nhìn, số đã có bằng chữ ngay cạnh: ti 0..1 là phần đầy, hay các đoạn nối nhau [[tỉ lệ, lớp màu]]; moc là các vạch mốc [tỉ lệ, lớp màu] */
const zThanh=(ti,lop,moc)=>{const pt=x=>Math.round(Math.max(0,Math.min(1,+x||0))*1000)/10+'%';
  return'<div class="m-tro-ly-zalo-thanh '+lop+'" aria-hidden="true">'+(Array.isArray(ti)?ti:[[ti]]).map(d=>'<i'+(d[1]?' class="'+d[1]+'"':'')+' style="width:'+pt(d[0])+'"></i>').join('')
    +(moc||[]).map(m=>'<b class="'+m[1]+'" style="left:'+pt(m[0])+'"></b>').join('')+'</div>'};
/* một dòng số: nhãn bên trái, số bên phải; lop: cho | loi (màu của số), con (dòng con, thụt vào); them: thanh hay câu ghi dưới dòng */
const zDong=(nhan,gt,lop,them)=>'<li'+(lop?' class="'+lop+'"':'')+'><span>'+nhan+'</span><b>'+gt+'</b>'+(them||'')+'</li>';
/* trong thẻ Trợ lý Zalo: lần khởi động lại và lần mất đăng nhập gần nhất, rồi ba số trong ngày (lượt gọi AI có thanh so với trần của ngày) */
const zHoat=(d,now)=>{if(!d)return'';const goi=d.goi_mo_hinh,tran=d.tran_mo_hinh>0?d.tran_mo_hinh:0,co=typeof goi==='number'&&goi>=0&&tran>0,du=co&&goi>=tran;
  return'<ul class="m-tro-ly-zalo-so">'+zDong('Khởi động lại gần nhất',d.chay_lai>0?zLuc(d.chay_lai,now):'chưa có')
    +zDong('Mất đăng nhập gần nhất',d.vang>0?zLuc(d.vang,now)+(d.vang_dai>0?', trong '+HM.dai(d.vang_dai):''):'chưa có')+'</ul>'
    +'<h3 class="dna-nhan">Hôm nay</h3><ul class="m-tro-ly-zalo-so">'+zDong('Trả lời không gọi AI',zDem(d.tra_ma,'câu'))
    +zDong('Trả lời có gọi AI',co?goi.toLocaleString('vi-VN')+' trên '+tran+' lượt':zDem(goi,'lượt'),du?'cho':'',
      co?zThanh(goi/tran,du?'cho':'')+(du?'<small>Hôm nay đã đủ '+tran+' lượt nên trợ lý không gọi AI thêm. Câu không cần gọi AI vẫn được trả lời.</small>':''):'')
    +zDong('Bị báo “sai rồi”',zDem(d.sai_roi,'câu'))+'</ul>'};
/* thẻ Hạn mức API: số dư khoá chính chủ và hạn dùng, thanh so với mốc ngừng và mốc báo, tiền hôm nay theo việc, số ngày còn đủ dùng, khoá thử.
   bac (zTien) đổi màu thẻ; mức công ty báo đổi màu số dư, thanh và câu dưới thanh.
   Số dư đã hết hạn mà công ty chưa báo ngừng (het): số dư đỏ, không vẽ thanh và câu về mức báo vì chúng hết nghĩa */
const zHanMuc=(h,bac,now)=>{if(!h.co)return HM.tp.the('var(--dna-tat)','Hạn mức API','<p class="bv-phu">Chưa có số liệu về tiền API.</p>');
  const bao=+h.bao_duoi||10,ngung=+h.ngung_duoi||3,thang=Math.max(+h.so_du_moc||0,+h.con_lai||0,bao*1.25),con=h.het_han>0?h.het_han-now:Infinity,
    het=con<=0&&h.muc!=='ngung_het',lop=het?'loi':{bao:'cho',ngung_het:'loi'}[h.muc]||'ok',kt=h.khoa_thu,ngay=h.du_bao_het_sau_ngay,viec=(Array.isArray(h.hom_nay_viec)?h.hom_nay_viec:[]).filter(v=>v&&v.usd>0),
    cau=h.muc==='ngung_het'?'Còn dưới '+zUsd(ngung,1)+' nên trợ lý đã ngừng gọi AI. Có thêm tiền thì trợ lý tự gọi lại.'
      :(h.muc==='bao'?'Còn dưới ':'Báo khi còn dưới ')+zUsd(bao,1)+'. Dưới '+zUsd(ngung,1)+' thì trợ lý ngừng gọi AI.';
  return HM.tp.the('var(--dna-'+['ok','cho','loi'][bac]+')','Hạn mức API','<p class="bv-phu">Khoá chính chủ còn</p><div class="m-tro-ly-zalo-du '+lop+'"><b>'+zUsd(h.con_lai)+'</b>'
    +(con===Infinity?'':con<=0?HM.tp.tt('loi','Đã hết hạn '+zLuc(h.het_han,now)):HM.tp.tt(con<Z_HAN?'cho':'','Hết hạn '+zLuc(h.het_han,now)+(con<Z_HAN?', còn '+zCon(con):'')))+'</div>'
    +(het?'':zThanh(h.con_lai/thang,lop,[[ngung/thang,'loi'],[bao/thang,'cho']])+'<p class="'+({cho:'bv-canh',loi:'bv-loi'}[lop]||'bv-phu')+'">'+cau+'</p>')
    +'<ul class="m-tro-ly-zalo-so">'+zDong('Hôm nay đã dùng',zUsd(h.hom_nay))+viec.map(v=>zDong(ZVIEC.indexOf(v.ten)<0?'Khác':v.ten,zUsd(v.usd),'con')).join('')
    +(Array.isArray(h.hom_nay_khoa)?h.hom_nay_khoa:[]).filter(k=>k&&k.ten).map(k=>zDong(zChe(k.ten)+' hôm nay',zDem(k.lan,'lần gọi')+', '+zUsd(k.usd))).join('')      /* số lần gọi và tiền hôm nay của từng khoá */
    +(ngay>=1&&ngay*86400<con&&h.muc!=='ngung_het'?zDong('Đủ dùng khoảng',Math.floor(ngay).toLocaleString('vi-VN')+' ngày'):'')      /* số dư hết hạn trước, hay trợ lý đã ngừng gọi AI, thì không nêu số ngày này */
    +(kt&&typeof kt.con_lai==='number'?zDong('Khoá thử còn',zUsd(kt.con_lai),{bao:'cho',ngung_het:'loi'}[kt.muc]):'')+'</ul>',{phai:h.luc>0?'cập nhật '+zLuc(h.luc,now):''})};
/* một dòng của danh sách trong thẻ Chất lượng. Máy sập: số phút trợ lý tắt và giờ sập. Lỗi: điều kiện, mã lỗi, lúc mở, lúc sửa.
   Câu hỏi: điều kiện, kết quả và mã mục, giờ hỏi; không trường nào khác của dòng được đọc */
const zClDong=(r,muc,now)=>{r=r||{};const dk=[].concat(r.dk||[]).map(zChe).join(', ')||'Không ghi điều kiện',gio=r.luc>0?'<small class="m-tro-ly-zalo-luc">'+zLuc(r.luc,now)+'</small>':'',
    cham=l=>'<li><i class="dna-cham '+l+'" aria-hidden="true"></i><span>';
  if(muc==='may_sap')return cham('cho')+(typeof r.phut==='number'?'Trợ lý tắt '+zDem(r.phut,'phút'):'Chưa rõ trợ lý tắt bao lâu')+'</span>'+gio+'</li>';
  if(muc==='loi_mo'||muc==='loi_sua')return cham(r.sua>0?'ok':'loi')+dk+'<small>Mã '+zChe(r.ma)+(r.mo>0?', mở '+zLuc(r.mo,now):'')+(r.sua>0?', sửa '+zLuc(r.sua,now):'')+'</small></span></li>';
  const m=ZCL.find(x=>x[0]===r.kq&&x[2]!=null),lop=m?m[2]:'';
  return cham(lop)+dk+'<small>'+(m?'<b class="'+({ok:'bv-tot',cho:'bv-canh',loi:'bv-loi'}[lop]||'bv-phu')+'">'+m[1]+'</b>':'')+(r.ma?(m?' · ':'')+'mục '+zChe(r.ma):'')+'</small></span>'+gio+'</li>'};
/* thẻ Chất lượng trợ lý: hai nút kỳ, số câu trả đúng trên số câu hỏi và thanh chia đoạn (đúng, chưa có, nghi sót, sai rồi), các mục bấm được có số,
   rồi danh sách của mục đang chọn (Z.muc). Màu thẻ: đỏ khi có câu bị báo sai hay lỗi đang mở, vàng khi có câu nghi sót hay máy sập, còn lại xanh.
   Số đếm công ty không gửi thì ghi "chưa có"; danh sách công ty gửi ít dòng hơn số đếm thì thẻ nói rõ */
const zChatLuong=(c,now)=>{const k=c[Z.ky]||{},s=k.so,tuan=Z.ky==='tuan',vn=x=>x.toLocaleString('vi-VN'),mang=a=>Array.isArray(a)?a:[],
    nut=(lam,ma,chon,chu)=>'<button type="button" class="dna-chip" data-lam="'+lam+'" data-ma="'+ma+'" data-khoa="'+lam+'-'+ma+'" aria-pressed="'+chon+'">'+chu+'</button>',
    ky='<div class="bv-hang" role="group" aria-label="Khoảng thời gian">'+nut('ky','ngay',!tuan,'Hôm nay')+nut('ky','tuan',tuan,'7 ngày')+'</div>';
  if(!s)return HM.tp.the('var(--dna-tat)','Chất lượng trợ lý',ky+'<p class="bv-phu">Chưa có số liệu cho khoảng này.</p>');
  /* co: công ty có gửi số đếm của mục này không. Không gửi thì mục ghi "chưa có" và danh sách của nó nói rõ là chưa có số liệu */
  const co=ma=>typeof s[ma]==='number'&&s[ma]>=0&&isFinite(s[ma]),n=ma=>co(ma)?s[ma]:0,hoi=n('cau_hoi'),dung=Math.min(n('tra_dung'),hoi),sot=n('nghi_sot'),
    doan=[[dung,'ok'],[Math.max(0,n('chua_co')-sot),''],[sot,'cho'],[n('sai_roi'),'loi']].filter(d=>d[0]>0).map(d=>[d[0]/hoi,d[1]]),
    dau=hoi?'<p class="bv-phu">Trả đúng '+(tuan?'trong 7 ngày qua':'hôm nay')+'</p><div class="m-tro-ly-zalo-du"><b>'+vn(dung)+' trên '+vn(hoi)+' câu</b>'+HM.tp.tt('',Math.round(dung/hoi*100)+'%')+'</div>'+zThanh(doan,'chia')
      :'<p class="bv-phu">'+(co('cau_hoi')?(tuan?'Trong 7 ngày qua':'Hôm nay')+' chưa có câu hỏi nào.':'Trợ lý chưa ghi lại từng câu trả lời nên chưa có số câu hỏi, số câu trả đúng.')+'</p>',
    xau=ma=>n(ma)?{may_sap:' class="bv-canh"',loi_mo:' class="bv-loi"'}[ma]||'':'',
    /* chữ và số của mục nằm chung một span: ô là flex, để rời thì khoảng cách của ô tách dấu phẩy khỏi số lần. Máy sập 0 lần và trợ lý tắt 0 phút,
       hay chưa có số lần máy sập hay tổng số phút (có lần sập không rõ trợ lý tắt bao lâu), thì không kể số phút: từng dòng của danh sách nói rõ */
    chip=m=>nut('cl',m[0],Z.muc===m[0],(m[2]==null?'':'<i class="dna-cham '+m[2]+'" aria-hidden="true"></i>')+'<span>'+m[1]+' <b'+xau(m[0])+'>'
      +(m[0]==='may_sap'?zDem(s.may_sap,'lần')+(!co('may_sap')||!co('phut_tat')||s.may_sap===0&&!s.phut_tat?'':'</b>, trợ lý tắt <b>'+zDem(s.phut_tat,'phút')):zDem(s[m[0]],'').trim())+'</b></span>'),
    hang=(tu,den,nhan)=>'<div class="bv-hang" role="group" aria-label="'+nhan+'">'+ZCL.slice(tu,den).map(chip).join('')+'</div>',
    m=ZCL.find(x=>x[0]===Z.muc);let ds='';
  if(m){const cau=m[2]!=null||m[0]==='cau_hoi',tat=m[0]==='may_sap'?mang(k.sap):cau?mang(k.cau).filter(r=>r&&(m[0]==='cau_hoi'||r.kq===m[0]||m[0]==='chua_co'&&r.kq==='nghi_sot'))
        :mang(k.loi).filter(r=>r&&(r.sua>0)===(m[0]==='loi_sua')),hien=tat.slice(0,Z.gioi);
    ds='<div class="m-tro-ly-zalo-cl-ds"><h3 class="dna-nhan">'+m[1]+'</h3>'+(!co(m[0])?'<p class="bv-phu">Chưa có số liệu cho mục này.</p>'
      :'<p class="bv-phu">'+m[3]+(cau?' Mỗi dòng chỉ ghi điều kiện và mã mục.':'')
      +(tat.length<n(m[0])?' Danh sách có '+vn(tat.length)+' mục mới nhất trên '+vn(n(m[0]))+'.':'')+'</p><ul class="bv-ds">'
      +(hien.map(r=>zClDong(r,m[0],now)).join('')||'<li><span class="bv-phu">Không có mục nào.</span></li>')+'</ul>'
      +(tat.length>hien.length?'<button type="button" class="dna-nut" data-lam="cl-them" data-khoa="cl-them">Xem thêm '+vn(tat.length-hien.length)+' mục</button>':''))+'</div>'}
  return HM.tp.the('var(--dna-'+(n('sai_roi')||n('loi_mo')?'loi':sot||n('may_sap')?'cho':'ok')+')','Chất lượng trợ lý',ky+dau+hang(0,5,'Câu hỏi và kết quả trả lời')+hang(5,8,'Máy và lỗi')+ds,
    {phai:c.luc>0?'cập nhật '+zLuc(c.luc,now):''})};
const KHUNG={
  '':'<div class="m-tro-ly-zalo-hai" id="tlz-hai"><div id="tlz-tt"></div><div id="tlz-hm"></div></div><div class="m-tro-ly-zalo-cl" id="tlz-cl"></div><section class="dna-the" aria-labelledby="tlz-canh-t"><h2 class="dna-nhan" id="tlz-canh-t">Cần để ý</h2><ul class="bv-ds" id="tlz-canh"></ul></section>',
  hoi:'<form class="dna-the" id="tlz-hoi-f">'
    +'<div class="m-tro-ly-zalo-hang"><input class="bv-o" id="tlz-q" type="text" maxlength="300" autocomplete="off" aria-label="Câu hỏi về các nhóm Zalo" placeholder="Gõ câu hỏi về các nhóm"><button type="submit" class="dna-nut hm-nut-chinh">Hỏi</button></div>'
    +'<div class="bv-hang" role="group" aria-label="Câu hỏi hay dùng">'+ZMAU.map(c=>'<button type="button" class="dna-chip" data-lam="mau">'+c+'</button>').join('')+'</div></form>'
    +'<section class="dna-the" aria-label="Trả lời của trợ lý Zalo" id="tlz-tra-o" hidden><ul class="m-tro-ly-zalo-tra" id="tlz-tra" role="log"></ul></section>',
  'kich-hoat':'<div id="tlz-kh-rong"></div><form class="dna-the" id="tlz-kh-f" hidden><label class="bv-nhan">Nhóm Zalo chưa kích hoạt<select class="bv-o" id="tlz-nhom"></select></label>'
    +'<label class="bv-nhan">Xã, phường, đặc khu<input class="bv-o" id="tlz-xa" type="text" maxlength="60" autocomplete="off" placeholder="Gõ tên, gõ không dấu cũng được"></label>'
    +'<div class="bv-hang" id="tlz-goi" role="group" aria-label="Chọn đúng xã, phường" hidden></div><p class="bv-canh" id="tlz-kh-loi" role="alert"></p>'
    +'<div class="bv-hang"><button type="submit" class="dna-nut hm-nut-chinh">Kích hoạt</button></div></form>'
    +'<p class="bv-phu" id="tlz-da"></p>'};
const VE={
  /* tình trạng chưa rõ (công ty chưa kiểm được, hay chưa gửi tình trạng mới): chỉ nói điều đó, không nói trợ lý chưa nhận được tin.
     Công ty không gửi canh thì cả mục Cần để ý ẩn đi, không ghi "Không có gì cần để ý" khi chưa ai xét */
  ''(q,z,now){const biet=ZTT[z.tt],tt=biet||['cho','Chưa rõ tình trạng'],mat=z.tt!=='nghe',co=Array.isArray(z.canh),ds=co?z.canh:[],h=z.han_muc,lam=zChe(z.lam);
    HM.dat(q('tlz-tt'),HM.tp.the('var(--dna-'+tt[0]+')','Trợ lý Zalo','<p class="bv-t">'+tt[1]+(mat&&z.tu?' từ '+zLuc(z.tu,now)+', đã '+HM.dai(now-z.tu):'')+'</p>'
      +(mat&&(biet||lam)?'<p>'+(biet?'Trợ lý chưa nhận được tin. ':'')+lam+'</p>':'')+zHoat(z.hoat_dong,now),{song:!mat,phai:z.kiem?'kiểm lúc '+HM.gio(z.kiem):''}));
    HM.dat(q('tlz-hm'),h?zHanMuc(h,zTien(z,now),now):'');
    HM.dat(q('tlz-cl'),z.chat_luong?zChatLuong(z.chat_luong,now):'');
    q('tlz-canh-t').parentNode.hidden=!co;
    HM.dat(q('tlz-canh-t'),'Cần để ý'+(ds.length?' ('+ds.length+')':''));
    HM.dat(q('tlz-canh'),ds.length?ds.map(c=>'<li><i class="dna-cham '+(c.muc==='loi'?'loi':'cho')+'" aria-hidden="true"></i><span>'+zChe(c.text)+(c.goi_y?'<small>'+zChe(c.goi_y)+'</small>':'')+'</span>'
      +(c.luc?'<small class="m-tro-ly-zalo-luc">'+zLuc(c.luc,now)+'</small>':'')+'</li>').join(''):'<li><span class="bv-phu">Không có gì cần để ý.</span></li>')},
  hoi(q){q('tlz-tra-o').hidden=!Z.hoi.length;
    HM.dat(q('tlz-tra'),Z.hoi.map(h=>'<li><b>'+ZE(h.q)+'</b><p>'+zChe(h.tl)+'</p>'+(h.nguon?'<small class="bv-phu">Nguồn: '+zChe(h.nguon)+'</small>':'')+'</li>').join(''))},
  'kich-hoat'(q,z){const nhom=z.nhom||[],cho=nhom.filter(n=>!n.xa),da=nhom.length-cho.length;
    q('tlz-kh-f').hidden=!cho.length;
    HM.dat(q('tlz-kh-rong'),cho.length?'':HM.tp.rong('nguoi','Không có nhóm nào chờ kích hoạt. Trợ lý vào nhóm mới thì nhóm hiện ở đây.'));
    HM.dat(q('tlz-nhom'),cho.map(n=>'<option value="'+ZE(n.ma)+'">'+ZE(n.ten)+'</option>').join(''));
    HM.dat(q('tlz-da'),da?'Đã kích hoạt '+da+' nhóm.':'')}};
function zVe(){const g=Z.goc;if(!g||!g.isConnected)return;const t=HM.api.ban(),z=zl(t),now=t&&t.now||Date.now()/1000,so=zSo(z,now),q=id=>g.querySelector('#'+id),than=q('tlz-than'),
    ds=zPhan(z),phan=ds.some(p=>p[0]===Z.phan)?Z.phan:'',mot=ds.length<2&&!(z&&z.mau);      /* địa chỉ trỏ vào phần bàn này không có thì vẽ phần Tình trạng; chỉ có một phần thì không cần hàng chọn phần */
  q('tlz-the').hidden=mot;
  HM.dat(q('tlz-the'),mot?'':ds.map(p=>'<a class="dna-chip" href="#/man/tro-ly-zalo'+(p[0]?'/'+p[0]:'')+'"'+(p[0]===phan?' aria-current="page"':'')+'>'+p[1]
    +(!p[0]&&so?'<b class="bv-dem">'+so+'</b><span class="bv-vh"> điều cần để ý</span>':'')+'</a>').join('')+(z&&z.mau?HM.tp.tt('cho','Dữ liệu mẫu'):''));
  than.hidden=!z;q('tlz-mat').hidden=!!z;if(!z)return;
  if(Z.ve!==phan){Z.ve=phan;than.innerHTML=KHUNG[phan];      /* khung của một phần dựng một lần, nên chữ đang gõ không mất khi trạng thái về */
    setTimeout(()=>than.querySelectorAll('#tlz-hai,#tlz-cl').forEach(e=>e.classList.add('da')),1200)}      /* các thẻ hiện dần một lần lúc mở; chữ đổi về sau (mỗi phút, mỗi lần bấm một mục) không làm thẻ nháy lại */
  VE[phan](q,z,now)}
async function zHoi(mau){const g=Z.goc,o=g.querySelector('#tlz-q'),nut=g.querySelector('#tlz-hoi-f [type=submit]');
  if(nut.disabled)return;      /* đang chờ câu trước: bấm câu mẫu không gửi thêm câu thứ hai, không đổi chữ đang gõ */
  if(mau)o.value=mau;const c=o.value.trim();if(!c)return o.focus();
  const j=await HM.lam(nut,'tro-ly-zalo',{lenh:'hoi',q:c});if(!j)return;
  Z.hoi.unshift({q:c,tl:String(j.tl||'Trợ lý chưa trả lời được câu này.'),nguon:String(j.nguon||'')});Z.hoi.length=Math.min(Z.hoi.length,5);
  if(o.isConnected&&o.value.trim()===c)o.value='';zVe()}      /* trong lúc chờ đã gõ câu khác thì giữ câu đó */
/* gợi ý dưới ô tên, từ chữ thứ hai: nhiều nhất tám nơi khớp chữ đang gõ, bấm là điền đúng tên */
function zGoi(){const g=Z.goc,o=g.querySelector('#tlz-xa'),goi=g.querySelector('#tlz-goi'),ds=zBo(o.value).length>1?zXa(o.value):[],hien=ds.length>0&&ds[0]!==o.value.trim();
  goi.hidden=!hien;goi.innerHTML=hien?ds.slice(0,8).map(x=>'<button type="button" class="dna-chip" data-lam="xa">'+ZE(x)+'</button>').join('')
    +(ds.length>8?'<span class="bv-phu">và '+(ds.length-8)+' nơi nữa, gõ thêm chữ</span>':''):''}
async function zKichHoat(){const g=Z.goc,q=id=>g.querySelector('#'+id),s=q('tlz-nhom'),o=q('tlz-xa'),loi=q('tlz-kh-loi'),chu=o.value.trim();
  loi.textContent='';if(!chu){loi.textContent='Gõ tên xã, phường của nhóm này.';return o.focus()}
  const ds=Z.xa?zXa(chu):[chu];      /* chưa tải được tên xã thì gửi nguyên chữ gõ, công ty xét */
  if(ds.length!==1){loi.textContent=ds.length?'Có '+ds.length+' xã, phường khớp. Chọn một nơi, hay gõ thêm chữ.':'Không thấy xã, phường nào tên như vậy. Gõ lại tên.';return o.focus()}
  /* ma: nhóm nêu trong câu hỏi lại. Danh sách nhóm có đổi trong lúc hộp hỏi đang mở thì lệnh vẫn mang đúng nhóm đó, công ty xét */
  const xa=ds[0],ma=s.value,ten=s.options[s.selectedIndex].text,nut=q('tlz-kh-f').querySelector('[type=submit]');o.value=xa;zGoi();
  if(!await HM.hoi('Kích hoạt nhóm “'+ten+'” cho '+xa+'? Trợ lý sẽ trả lời trong nhóm này.','Kích hoạt'))return;
  if(await HM.lam(nut,'tro-ly-zalo',{lenh:'kich-hoat',nhom:ma,xa},'Đã kích hoạt nhóm “'+ten+'” cho '+xa+'.')&&o.isConnected&&o.value===xa)o.value=''}
HM.dangKy({ten:'tro-ly-zalo',nhan:'Trợ lý Zalo',them:true,thu:8,duoc:t=>!!zl(t),dem:t=>zSo(zl(t),t&&t.now||Date.now()/1000),
  mount(goc,api,dh,tham){Z.goc=goc;Z.ve=null;
    goc.innerHTML='<div class="m-tro-ly-zalo bv-cot"><nav class="bv-khu" id="tlz-the" aria-label="Các phần của Trợ lý Zalo"></nav><div class="bv-cot" id="tlz-than"></div>'
      +'<p class="bv-phu" id="tlz-mat" hidden>Máy này chưa được mở phần Trợ lý Zalo.</p></div>';
    goc.addEventListener('submit',e=>{e.preventDefault();if(e.target.id==='tlz-hoi-f')zHoi();else zKichHoat()});
    goc.addEventListener('input',e=>{if(e.target.id==='tlz-xa')zGoi()});
    /* thẻ Chất lượng: đổi kỳ, mở hay đóng danh sách của một mục (bấm lại mục đang mở thì đóng), xem thêm dòng; nút Xem thêm hết thì con trỏ về mục đang mở */
    HM.bam(goc,{ky:b=>{Z.ky=b.dataset.ma;Z.gioi=ZMOI;zVe()},cl:b=>{Z.muc=Z.muc===b.dataset.ma?'':b.dataset.ma;Z.gioi=ZMOI;zVe()},
      'cl-them':()=>{Z.gioi+=ZMOI;zVe();const b=goc.querySelector('[data-khoa="cl-them"]')||goc.querySelector('[data-khoa="cl-'+Z.muc+'"]');if(b)b.focus()},
      mau:b=>zHoi(b.textContent),
      xa:b=>{goc.querySelector('#tlz-xa').value=b.textContent;zGoi();goc.querySelector('#tlz-kh-loi').textContent='';goc.querySelector('#tlz-kh-f [type=submit]').focus()}});
    if(!Z.xa)api.doc('an-giang').then(j=>{if(j&&Array.isArray(j.xa)){Z.xa=j.xa.map(x=>String(x.ten||'')).filter(Boolean);if(Z.goc&&Z.goc.querySelector('#tlz-xa'))zGoi()}});
    this.doi(tham);this.bo=api.nghe(zVe)},
  doi(tham){Z.phan=PHAN.some(p=>p[0]===tham)?tham:'';zVe()},
  unmount(){this.bo&&this.bo();Z.goc=null}
});
/* ở mọi màn: trợ lý mất đăng nhập hay tắt, tiền API xuống mức xấu hơn (zTien) thì báo một dòng, kể cả lúc vừa mở trang, trừ khi đang mở màn này
   (xét địa chỉ: lần báo đầu về trước khi vỏ mở màn, nên HM.dh.hien() lúc đó còn rỗng). Chỉ tiền ở mức 1 thì dòng báo màu vàng, còn lại màu đỏ.
   Tình trạng chưa rõ thì không báo: chưa ai kiểm được nên không nói trợ lý mất đăng nhập */
let zTruoc='nghe',zBac=0;
HM.api.nghe(s=>{const t=s&&s.tram,z=zl(t);if(!z)return;
  const now=t.now||Date.now()/1000,h=z.han_muc,bac=zTien(z,now),mat=(z.tt==='mat'||z.tt==='tat')&&z.tt!==zTruoc,cau=mat?['Trợ lý Zalo '+(z.tt==='tat'?'đang tắt':'mất đăng nhập')+'.']:[];
  if(bac>zBac)cau.push('Tiền API của trợ lý Zalo '+(h.muc==='ngung_het'?'còn dưới '+zUsd(+h.ngung_duoi||3,1):h.het_han>0&&h.het_han<=now?'đã hết hạn'
    :h.muc==='bao'?'còn dưới '+zUsd(+h.bao_duoi||10,1):'hết hạn lúc '+zLuc(h.het_han,now))+'.');
  if(cau.length&&!/^#\/man\/tro-ly-zalo/.test(location.hash))HM.bao(cau.join(' ')+' Bấm Thêm, chọn Trợ lý Zalo để xem.',mat||bac>1||'cho',9000);
  zTruoc=z.tt;zBac=bac});
