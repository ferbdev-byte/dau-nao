/* ================= man/tro-ly-zalo.js: màn Trợ lý Zalo của bàn người điều hành (B265b, bản demo) =================
   Ba phần, mỗi phần một địa chỉ và nhiều nhất một nút chính: tình trạng và điều cần để ý (#/man/tro-ly-zalo), hỏi về các nhóm (/hoi),
   kích hoạt xã (/kich-hoat). Chỉ bàn công ty cho phép mới thấy (tram.tro_ly_zalo.duoc).
   Dữ liệu từ /api/state: tram.tro_ly_zalo = {duoc, mau (đúng khi là dữ liệu mẫu), tt: nghe | mat | tat, tu, kiem (giây), lam (câu chỉ việc cần làm),
   canh: [{muc: loi | canh, text, goi_y, luc}], nhom: [{ma, ten, xa}]} (xa rỗng: nhóm chưa kích hoạt). Chữ của từng mục do công ty soạn, màn chỉ vẽ.
   Gửi: cổng tro-ly-zalo {lenh: 'hoi', q} -> {ok, tl, nguon}; {lenh: 'kich-hoat', nhom, xa} -> {ok}. Tên xã gợi ý từ api.doc('an-giang'), tải một lần.
   Màn không gửi tin vào nhóm và không có phần duyệt tiền.
   Demo 2, cũng trong tram.tro_ly_zalo (thiếu trường nào thì phần đó không vẽ, hay ghi "chưa có"):
   han_muc (thẻ Hạn mức API), cùng hình với cổng /api/han-muc-api của công ty: {co, con_lai, so_du_moc, muc: ok | bao | ngung_het, bao_duoi, ngung_duoi,
   hom_nay (USD), du_bao_het_sau_ngay, luc, khoa_thu: {con_lai, muc}}, thêm hai trường cổng chưa có: het_han (giây) và hom_nay_viec: [{ten, usd}].
   hoat_dong (số của trợ lý): {tra_ma (câu trả lời không gọi AI), goi_mo_hinh, tran_mo_hinh, sai_roi (ba số trong ngày), chay_lai, vang, vang_dai (giây)}.
   Hai thẻ chỉ vẽ số, giờ và tên việc có trong ZVIEC, nên khoá API và số điện thoại không có đường lên thẻ; chữ công ty soạn thì qua zChe. */
const ZE=HM.esc,PHAN=[['','Tình trạng'],['hoi','Hỏi về các nhóm'],['kich-hoat','Kích hoạt xã']];
const ZTT={nghe:['ok','Đang nghe tin nhắn'],mat:['loi','Mất đăng nhập'],tat:['loi','Đang tắt']};
const ZMAU=['Hôm nay các nhóm báo bao nhiêu kg?','Hôm nay nhóm nào đã báo?','Xã nào còn ấp chưa kích hoạt?'];
const ZVIEC=['Trợ lý','Chấm đêm','Đọc hợp đồng','Thử'];      /* tên việc cổng công ty phát; tên nào khác đều ghi là Khác */
const Z_HAN=3*86400;      /* số dư hết hạn trong ba ngày tới: thẻ đổi màu và có dòng báo, như lúc tiền sắp hết */
const Z={goc:null,phan:'',ve:null,hoi:[],xa:null};      /* hoi: các câu vừa hỏi, mới nhất đứng đầu; xa: tên xã để gợi ý */
const zl=t=>t&&t.tro_ly_zalo&&t.tro_ly_zalo.duoc?t.tro_ly_zalo:null;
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
/* thanh ngang chỉ để nhìn, số đã có bằng chữ ngay cạnh: ti 0..1 là phần đầy, moc là các vạch mốc [tỉ lệ, lớp màu] */
const zThanh=(ti,lop,moc)=>{const pt=x=>Math.round(Math.max(0,Math.min(1,+x||0))*1000)/10+'%';
  return'<div class="m-tro-ly-zalo-thanh '+lop+'" aria-hidden="true"><i style="width:'+pt(ti)+'"></i>'+(moc||[]).map(m=>'<b class="'+m[1]+'" style="left:'+pt(m[0])+'"></b>').join('')+'</div>'};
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
    +(ngay>=1&&ngay*86400<con&&h.muc!=='ngung_het'?zDong('Đủ dùng khoảng',Math.floor(ngay).toLocaleString('vi-VN')+' ngày'):'')      /* số dư hết hạn trước, hay trợ lý đã ngừng gọi AI, thì không nêu số ngày này */
    +(kt&&typeof kt.con_lai==='number'?zDong('Khoá thử còn',zUsd(kt.con_lai),{bao:'cho',ngung_het:'loi'}[kt.muc]):'')+'</ul>',{phai:h.luc>0?'cập nhật '+zLuc(h.luc,now):''})};
const KHUNG={
  '':'<div class="m-tro-ly-zalo-hai" id="tlz-hai"><div id="tlz-tt"></div><div id="tlz-hm"></div></div><section class="dna-the" aria-labelledby="tlz-canh-t"><h2 class="dna-nhan" id="tlz-canh-t">Cần để ý</h2><ul class="bv-ds" id="tlz-canh"></ul></section>',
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
  ''(q,z,now){const tt=ZTT[z.tt]||['cho','Chưa rõ tình trạng'],mat=z.tt!=='nghe',ds=z.canh||[],h=z.han_muc;
    HM.dat(q('tlz-tt'),HM.tp.the('var(--dna-'+tt[0]+')','Trợ lý Zalo','<p class="bv-t">'+tt[1]+(mat&&z.tu?' từ '+zLuc(z.tu,now)+', đã '+HM.dai(now-z.tu):'')+'</p>'
      +(mat?'<p>Trợ lý chưa nhận được tin. '+zChe(z.lam)+'</p>':'')+zHoat(z.hoat_dong,now),{song:!mat,phai:z.kiem?'kiểm lúc '+HM.gio(z.kiem):''}));
    HM.dat(q('tlz-hm'),h?zHanMuc(h,zTien(z,now),now):'');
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
function zVe(){const g=Z.goc;if(!g||!g.isConnected)return;const t=HM.api.ban(),z=zl(t),now=t&&t.now||Date.now()/1000,so=zSo(z,now),q=id=>g.querySelector('#'+id),than=q('tlz-than');
  HM.dat(q('tlz-the'),PHAN.map(p=>'<a class="dna-chip" href="#/man/tro-ly-zalo'+(p[0]?'/'+p[0]:'')+'"'+(p[0]===Z.phan?' aria-current="page"':'')+'>'+p[1]
    +(!p[0]&&so?'<b class="bv-dem">'+so+'</b><span class="bv-vh"> điều cần để ý</span>':'')+'</a>').join('')+(z&&z.mau?HM.tp.tt('cho','Dữ liệu mẫu'):''));
  than.hidden=!z;q('tlz-mat').hidden=!!z;if(!z)return;
  if(Z.ve!==Z.phan){Z.ve=Z.phan;than.innerHTML=KHUNG[Z.phan];      /* khung của một phần dựng một lần, nên chữ đang gõ không mất khi trạng thái về */
    setTimeout(()=>{const e=than.querySelector('#tlz-hai');e&&e.classList.add('da')},1200)}      /* hai thẻ hiện dần một lần lúc mở; chữ đổi về sau (mỗi phút) không làm thẻ nháy lại */
  VE[Z.phan](q,z,now)}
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
    HM.bam(goc,{mau:b=>zHoi(b.textContent),
      xa:b=>{goc.querySelector('#tlz-xa').value=b.textContent;zGoi();goc.querySelector('#tlz-kh-loi').textContent='';goc.querySelector('#tlz-kh-f [type=submit]').focus()}});
    if(!Z.xa)api.doc('an-giang').then(j=>{if(j&&Array.isArray(j.xa)){Z.xa=j.xa.map(x=>String(x.ten||'')).filter(Boolean);if(Z.goc&&Z.goc.querySelector('#tlz-xa'))zGoi()}});
    this.doi(tham);this.bo=api.nghe(zVe)},
  doi(tham){Z.phan=PHAN.some(p=>p[0]===tham)?tham:'';zVe()},
  unmount(){this.bo&&this.bo();Z.goc=null}
});
/* ở mọi màn: trợ lý mất đăng nhập hay tắt, tiền API xuống mức xấu hơn (zTien) thì báo một dòng, kể cả lúc vừa mở trang, trừ khi đang mở màn này
   (xét địa chỉ: lần báo đầu về trước khi vỏ mở màn, nên HM.dh.hien() lúc đó còn rỗng). Chỉ tiền ở mức 1 thì dòng báo màu vàng, còn lại màu đỏ */
let zTruoc='nghe',zBac=0;
HM.api.nghe(s=>{const t=s&&s.tram,z=zl(t);if(!z)return;
  const now=t.now||Date.now()/1000,h=z.han_muc,bac=zTien(z,now),mat=z.tt!=='nghe'&&z.tt!==zTruoc,cau=mat?['Trợ lý Zalo '+(z.tt==='tat'?'đang tắt':'mất đăng nhập')+'.']:[];
  if(bac>zBac)cau.push('Tiền API của trợ lý Zalo '+(h.muc==='ngung_het'?'còn dưới '+zUsd(+h.ngung_duoi||3,1):h.het_han>0&&h.het_han<=now?'đã hết hạn'
    :h.muc==='bao'?'còn dưới '+zUsd(+h.bao_duoi||10,1):'hết hạn lúc '+zLuc(h.het_han,now))+'.');
  if(cau.length&&!/^#\/man\/tro-ly-zalo/.test(location.hash))HM.bao(cau.join(' ')+' Bấm Thêm, chọn Trợ lý Zalo để xem.',mat||bac>1||'cho',9000);
  zTruoc=z.tt;zBac=bac});
