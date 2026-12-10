/* ================= man/quan-ly.js: màn Quản lý (B70) =================
   Chỉ bàn người quản lý thấy (giao_ds.quan_ly: người quyền cao nhất trong sơ đồ, hay người duyệt). Bàn Việc trên máy hỏi bảng tổng quan
   (tin giao_ql, GIAO-THUC mục 23) mỗi 15 giây và kể ở /api/state `tram.giao.ql` = {can, chay, nguoi, viec, luc}; trang chỉ vẽ và lọc.
   - Đầu màn là bảng một màn hình: Cần bạn quyết hôm nay, Việc đang chạy (bấm số là lọc danh sách), Từng người.
   - Thao tác đi đúng tin giao_bam của B65 (máy chủ xét quyền và luật): Thu hồi & giao lại, Đổi hạn (sua), Gấp (uu_tien), Nhắc (nhac), Huỷ.
     File chờ duyệt mở ở màn Duyệt (B59). Người duyệt không có quyền cao nhất thì chỉ xem, không có nút trên dòng việc.
   - Bộ lọc dựng một lần lúc mở (chữ đang gõ không mất khi trang vẽ lại): người, khách, loại việc, trạng thái, khoảng ngày giao. */
const QE=HM.esc,QV=HM.gv;
const QL={nguoi:'',khach:'',loai:'',tt:'',tu:'',den:''};
const NAC={cai:'chưa cài Google Drive',chay:'Google Drive chưa chạy','tai-khoan':'Google Drive sai tài khoản','thu-muc':'chưa thấy thư mục công ty','thu-bo':'chưa bỏ thử một file'};
const QTT=[['','Mọi trạng thái'],['mo','Đang chạy'],['sap','Sắp hạn'],['tre','Trễ hạn'],['cho','Chờ nhận'],['nhan','Đang làm'],['xem','Chờ người giao xem'],['tra','Bị trả về'],['chuyen','Bị chuyển nhiều lần'],['xong','Xong'],['huy','Đã huỷ']];
const MO=['cho','nhan','nop','xem'];
const lau=s=>{const g=Math.max(0,Date.now()/1000-s)/3600;return g<1?'chưa tới 1 giờ':g<24?Math.floor(g)+' giờ':Math.floor(g/24)+' ngày'};
const ql=t=>((t&&t.giao)||{}).ql||null;
function qLoc(v){const d=new Date(v.luc*1000),ngay=d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');
  if(QL.nguoi&&[v.den,v.tu].concat(v.phu||[],v.ung||[]).indexOf(QL.nguoi)<0)return false;
  if(QL.khach&&!HM.bv.khop(QL.khach,v.khach||''))return false;
  if(QL.loai&&v.loai!==QL.loai)return false;
  if(QL.tu&&ngay<QL.tu||QL.den&&ngay>QL.den)return false;
  const t=QL.tt;return!t||(t==='mo'?MO.indexOf(v.tt)>=0:t==='sap'||t==='tre'?v.han_tt===t:t==='chuyen'?v.so_chuyen>=2&&MO.indexOf(v.tt)>=0:v.tt===t)}
/* một dòng việc: chữ trạng thái và nút quản lý theo đúng trạng thái (máy chủ vẫn xét lại) */
function qDong(v,lam){const e=QE,N=(l,chu,chinh)=>'<button type="button" class="dna-nut'+(chinh?' hm-nut-chinh':'')+'" data-lam="ql" data-ql="'+l+'" data-ma="'+e(v.ma)+'" data-khoa="ql:'+l+':'+e(v.ma)+'" aria-label="'+e(chu+': '+(v.ten||'việc'))+'">'+chu+'</button>';
  const ai=v.den||(v.ung||[]).join(' hay '),mo=MO.indexOf(v.tt)>=0,nut=[];
  if(lam&&mo)nut.push(N('nhac','Nhắc người làm',v.han_tt==='tre'),N('han','Đổi hạn'),N('gap',v.uu_tien==='gap'?'Bỏ gấp':'Gấp'),N('giao-lai','Thu hồi & giao lại'),N('huy','Huỷ'));
  if(lam&&v.tt==='tra')nut.push(N('giao-lai','Giao lại',1),N('huy','Huỷ'));
  const cau=[[v.tt==='tra'?'bv-loi':v.tt==='xong'?'bv-tot':'',(QV.TT[v.tt]||v.tt)+(ai?' · '+ai:'')]];
  if(v.han_tt==='tre')cau.push(['bv-loi','Trễ hạn '+QV.ngay(v.han)]);else if(v.han_tt==='sap')cau.push(['bv-canh','Sắp hạn '+QV.ngay(v.han)]);
  if(v.tt==='tra'&&v.ly_do)cau.push(['bv-loi','Lý do: '+v.ly_do]);
  if(v.so_chuyen>=2&&mo)cau.push(['bv-canh','Đã bị chuyển '+v.so_chuyen+' lần: nên chốt một người làm.']);
  if(v.nhac_tay&&mo)cau.push(['',v.nhac_tay.ai+' đã nhắc lúc '+QV.gio(v.nhac_tay.luc)]);
  return'<li class="m-giao-the" data-ma="'+e(v.ma)+'"><span><b>'+(v.uu_tien==='gap'?'<em class="m-ql-gap">Gấp</em> ':'')+e(v.ten||'Việc chưa đặt tên')+'</b>'
    +'<small>'+e([v.tu+' giao '+QV.gio(v.luc),v.han&&!v.han_tt?'hạn '+QV.ngay(v.han):'',v.khach?'khách '+v.khach:'',v.loai].filter(Boolean).join(' · '))+'</small>'
    +cau.map(c=>'<small class="'+c[0]+'">'+e(c[1])+'</small>').join('')+'</span><span class="bv-hang">'+nut.join('')+'</span></li>'}
/* nút lọc nhanh trong hai thẻ đầu: bấm là đặt bộ lọc và cuộn xuống danh sách */
const qLoc1=(tt,chu,so,lop)=>'<li><span'+(lop&&so?' class="'+lop+'"':'')+'>'+chu+'</span><button type="button" class="dna-nut" data-lam="ql-loc" data-tt="'+tt+'"'+(so?'':' disabled')+'>'+so+' việc</button></li>';
const qKhoi=(mau,tieu,dem,than)=>'<section class="dna-the bd-pb" style="--mau:var(--dna-'+mau+')"><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">'+tieu+'</h2><em>'+dem+'</em></span>'+than+'</section>';
function qCan(r,t){const c=r.can,e=QE,dv=c.duyet||[],li=[];
  if(dv.length){const cu=dv.reduce((a,x)=>x.tu<a.tu?x:a,dv[0]);
    li.push('<li><span class="bv-canh">'+dv.length+' file chờ duyệt<small>Lâu nhất: “'+e(HM.ngan(cu.ten,50))+'” của '+e(cu.nguoi||cu.ban)+', chờ '+lau(cu.tu)+'</small></span>'
      +(t.duyet?'<a class="dna-nut hm-nut-chinh" href="#/man/duyet">Duyệt / Trả lại</a>':'<small>Người duyệt mở ở màn Duyệt.</small>')+'</li>')}
  li.push(qLoc1('cho','Việc chờ người nhận bấm Nhận',c.cho_nhan.length,'bv-canh'),qLoc1('tra','Việc bị trả về',c.tra.length,'bv-loi'),qLoc1('chuyen','Việc bị chuyển nhiều lần',c.chuyen_nhieu.length,'bv-canh'));
  (c.giup||[]).forEach(g=>li.push('<li><span class="bv-loi">Máy của '+e(g.nguoi||g.ban)+' đang cần giúp<small>'+e(g.cau||'Kẹt ở màn Chuẩn bị máy.')+' ('+e(QV.gio(g.luc))+')</small></span></li>'));
  const so=dv.length+c.cho_nhan.length+c.tra.length+c.chuyen_nhieu.length+(c.giup||[]).length;
  return qKhoi('p3','Cần bạn quyết hôm nay',so+' mục',(so?'':'<p class="bv-tot">Không có gì cần bạn quyết lúc này.</p>')+'<ul class="bv-ds">'+li.join('')+'</ul>')}
function qChay(r){const c=r.chay;
  return qKhoi('p4','Việc đang chạy',c.tong+' việc','<ul class="bv-ds">'+qLoc1('mo','Tất cả việc đang chạy',c.tong)+qLoc1('sap','Sắp hạn (trong một ngày làm việc)',c.sap_han.length,'bv-canh')+qLoc1('tre','Trễ hạn',c.tre_han.length,'bv-loi')+'</ul>')}
function qNguoi(r){const e=QE;
  const dong=r.nguoi.map(p=>{const d=p.drive;
    const may=!p.co_ban?'<small class="bv-canh">Chưa có Bàn Việc</small>'
      :'<small>'+(p.mo?'<b class="bv-tot">Máy đang mở</b>':'Máy đang tắt')+' · hoạt động lần cuối '+e(p.cuoi?QV.gio(p.cuoi):'chưa có')+'</small>'
       +'<small class="'+(!d?'':d.nac>=5?'bv-tot':'bv-canh')+'">'+(!d?'Google Drive: chưa rõ':d.nac>=5?'Google Drive sẵn sàng (5/5)':'Google Drive kẹt ở nấc '+(d.nac+1)+'/5: '+e(NAC[d.ket]||d.ket))+'</small>';
    return'<li><span><b>'+e(p.ten)+'</b>'+(p.vai_tro?'<small>'+e(p.vai_tro)+'</small>':'')+may
      +'<small>'+(p.giu?'Đang giữ '+p.giu+' việc'+(p.gap?'. Gấp nhất: “'+e(HM.ngan(p.gap.ten,50))+'”'+(p.gap.han?' hạn '+QV.ngay(p.gap.han):''):''):'Không giữ việc nào')+'</small></span>'
      +(p.giu?'<button type="button" class="dna-nut" data-lam="ql-nguoi" data-ten="'+e(p.ten)+'">Xem việc</button>':'')+'</li>'});
  return qKhoi('p7','Từng người',r.nguoi.length+' người',dong.length?'<ul class="bv-ds m-ql-ng">'+dong.join('')+'</ul>':'<p class="bv-phu">Sơ đồ người chưa có ai.</p>')}
function qVe(goc,t){const r=ql(t),ds=QV.ds(t)||{};
  HM.dat(goc.querySelector('#ql-tat'),!ds.quan_ly?'<p class="bv-canh">Chỉ người quản lý xem được màn này.</p>':!r?'<p class="bv-canh">Đang lấy số liệu của công ty. Em thử lại mỗi 15 giây.</p>':'');
  goc.querySelector('#ql-viec').hidden=!r;
  if(!r)return;
  HM.dat(goc.querySelector('#ql-dau'),qCan(r,t)+qChay(r));
  HM.dat(goc.querySelector('#ql-nguoi'),qNguoi(r));
  const sel=(id,ds)=>{const o=goc.querySelector(id),g=o.value;if(HM.dat(o,ds.map(x=>'<option value="'+QE(x[0])+'">'+QE(x[1])+'</option>').join('')))o.value=g};
  sel('#ql-l-nguoi',[['','Mọi người']].concat(r.nguoi.map(p=>[p.ten,p.ten])));
  sel('#ql-l-loai',[['','Mọi loại việc']].concat([...new Set(r.viec.map(v=>v.loai).filter(Boolean))].sort().map(x=>[x,x])));
  const v=r.viec.filter(qLoc);
  HM.dat(goc.querySelector('#ql-ds'),'<p class="bv-phu" aria-live="polite">'+v.length+' / '+r.viec.length+' việc'+(Object.values(QL).some(Boolean)?' khớp bộ lọc':'')+'</p>'
    +(v.length?'<ul class="bv-ds m-giao-ds">'+v.map(x=>qDong(x,!!ds.cao_nhat)).join('')+'</ul>':'<p class="bv-phu">Không có việc nào khớp.</p>'))}
/* gửi một thao tác (B65 giao_bam), rồi hỏi lại bảng ngay để số liệu đổi theo */
async function qBam(nut,api){const ma=nut.dataset.ma,l=nut.dataset.ql,t=api.ban(),r=ql(t)||{viec:[]},ds=QV.ds(t)||{},v=r.viec.find(x=>x.ma===ma);
  if(!v)return HM.bao('Việc này không còn trong danh sách.',true);
  const B=(lenh,d,ok)=>QV.gui(nut,'giao_bam',Object.assign({ma,lenh,id:QV.id()},d||{}),ok).then(j=>{if(j)HM.api.lam('giao-viec',{loai:'giao_ql',d:{}}).then(()=>api.hoiNgay());return j});
  let k;
  switch(l){
    case'nhac':k=await QV.hop('Nhắc '+(v.den||(v.ung||[]).join(', '))+' làm việc “'+HM.ngan(v.ten,60)+'”. Họ thấy lời nhắc ngay trên việc của mình.',{ly:{nhan:'Lời nhắc (không bắt buộc)'},nut:'Gửi lời nhắc'});
      return k&&B('nhac',{chu:k.ly},'Đã nhắc '+(v.den||'người làm')+'.');
    case'han':k=await QV.hop('Đổi hạn việc “'+HM.ngan(v.ten,60)+'”. Người làm được báo đọc lại.',{ngay:{nhan:'Hạn mới',gt:v.han},nut:'Lưu hạn'});
      return k&&B('sua',{han:k.han},k.han?'Đã đổi hạn sang '+QV.ngay(k.han)+'.':'Đã bỏ hạn.');
    case'gap':return B('uu_tien',{muc:v.uu_tien==='gap'?'':'gap'},v.uu_tien==='gap'?'Đã bỏ đánh dấu gấp.':'Đã đánh dấu gấp. Việc lên đầu danh sách của người làm.');
    case'huy':k=await QV.hop('Huỷ việc “'+HM.ngan(v.ten,60)+'”? File đã nộp vẫn giữ.',{ly:{nhan:'Lý do',can:1},nut:'Huỷ việc'});return k&&B('huy',{ly_do:k.ly},'Đã huỷ việc.');
    case'giao-lai':{const ng=(ds.nguoi||[]).filter(x=>x.co_ban&&x.ten!==ds.ten).map(x=>x.ten);if(!ng.length)return HM.bao('Chưa có ai khác có Bàn Việc để giao lại.',true);
      k=await QV.hop('Thu hồi việc “'+HM.ngan(v.ten,60)+'” và giao cho ai? Người đang giữ thôi giữ việc này.',{chon:{nhan:'Giao cho',ds:ng.map(n=>[n,n])},nut:'Giao lại'});
      return k&&B('giao_lai',{cho:k.chon},'Đã giao lại cho '+k.chon+'.')}
  }}
HM.dangKy({ten:'quan-ly',nhan:'Quản lý',them:true,thu:14,duoc:t=>{const d=QV.ds(t);return!!(d&&d.quan_ly)},
  mount(goc,api){const e=QE;
    goc.innerHTML='<div class="bv-cot m-ql"><div id="ql-tat"></div><div class="m-ql-dau" id="ql-dau"></div><div id="ql-nguoi"></div>'
      +'<section class="dna-the bd-pb" id="ql-viec" style="--mau:var(--dna-p4)" hidden><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">Tìm và lọc việc</h2></span>'
      +'<form class="m-ql-loc" role="search" aria-label="Lọc việc">'
      +'<label class="bv-nhan"><span>Người</span><select class="bv-o" id="ql-l-nguoi" name="nguoi"></select></label>'
      +'<label class="bv-nhan"><span>Khách</span><input class="bv-o" name="khach" maxlength="80" placeholder="Gõ tên khách"></label>'
      +'<label class="bv-nhan"><span>Loại việc</span><select class="bv-o" id="ql-l-loai" name="loai"></select></label>'
      +'<label class="bv-nhan"><span>Trạng thái</span><select class="bv-o" name="tt">'+QTT.map(x=>'<option value="'+x[0]+'">'+e(x[1])+'</option>').join('')+'</select></label>'
      +'<label class="bv-nhan"><span>Giao từ ngày</span><input class="bv-o" type="date" name="tu"></label>'
      +'<label class="bv-nhan"><span>Đến ngày</span><input class="bv-o" type="date" name="den"></label>'
      +'<div class="bv-hang"><button type="button" class="dna-nut" data-lam="ql-xoa">Bỏ lọc</button></div></form><div id="ql-ds"></div></section></div>';
    const f=goc.querySelector('.m-ql-loc'),ve=()=>qVe(goc,api.ban());
    Object.keys(QL).forEach(k=>{QL[k]=''});
    const dat=o=>{Object.assign(QL,o);Object.keys(o).forEach(k=>{if(f.elements[k])f.elements[k].value=o[k]});ve()};
    f.addEventListener('input',()=>{Object.keys(QL).forEach(k=>{QL[k]=f.elements[k].value.trim()});ve()});
    f.addEventListener('submit',x=>x.preventDefault());
    const cuon=()=>goc.querySelector('#ql-viec').scrollIntoView({behavior:HM.$('bv').classList.contains('tinh')?'auto':'smooth',block:'start'});
    HM.bam(goc,{'ql-loc':b=>{dat({tt:b.dataset.tt,nguoi:''});cuon()},'ql-nguoi':b=>{dat({nguoi:b.dataset.ten,tt:'mo'});cuon()},
      'ql-xoa':()=>dat({nguoi:'',khach:'',loai:'',tt:'',tu:'',den:''}),ql:b=>qBam(b,api)});
    HM.api.lam('giao-viec',{loai:'giao_ql',d:{}}).then(()=>api.hoiNgay());      /* mở màn là lấy số mới, không chờ lượt 15 giây */
    this.bo=api.nghe(s=>qVe(goc,(s&&s.tram)||{}))},
  unmount(){this.bo&&this.bo()}
});
