/* ================= man/_chung.js: cách đọc /api/state dùng chung cho các màn của Bàn Việc (B45) =================
   Một nguồn cho mỗi con số: trang chính, màn Việc của tôi, màn Tìm đều gọi các hàm ở đây. Không gọi máy, trừ lamDv (B59); không dựng HTML, trừ tenMau (B52) và dvHtml (B59). */
HM.bv={
  /* việc được giao: đang chờ, trợ lý đang làm, đã xong. /api/state chỉ gửi đoạn đầu danh sách, tổng nằm ở .so */
  viec(t){const v=t.viec||{},n=k=>{const o=v[k]||{},d=(o.ds||[]).length;return typeof o.so==='number'&&o.so>d?o.so:d},ds=k=>((v[k]||{}).ds||[]).filter(x=>x&&x.ten);
    const cho=n('cho'),lam=n('lam');return{cho,lam,xong:n('xong'),mo:cho+lam,dsCho:ds('cho'),dsLam:ds('lam'),dsXong:ds('xong')}},
  /* tên việc cho người đọc: phiếu chỉ có gạch ngang thì gọi là việc chưa đặt tên */
  tenViec:x=>{const s=String((x&&x.ten)||'').trim();return/^[-\s]*$/.test(s)?'Việc chưa đặt tên':s},
  /* mọi file của bàn trên Drive mà máy chủ đã kể: [{ma, ten, o: lam|cho|xong|duyet, tu, kq}] (kq: kết quả duyệt bản mới nhất, B35/B59) */
  tep(t){const h=t.ho_so||{},ra=[],co={},them=(f,o)=>{if(f&&f.ma&&!co[f.ma]){co[f.ma]=1;ra.push({ma:f.ma,ten:String(f.ten||''),o:o||f.o||'',tu:f.tu||0,kq:f.kq&&typeof f.kq==='object'?f.kq:null})}};
    (h.ho||[]).forEach(x=>(x.tep||[]).forEach(f=>them(f)));(h.le||[]).forEach(f=>them(f));
    (h.ho||[]).forEach(x=>(x.duyet||[]).forEach(f=>them(f,'duyet')));(h.ke||[]).forEach(f=>them(f,'duyet'));return ra},
  NGAN:{lam:'Đang làm',cho:'Chờ duyệt',xong:'Đã xong',duyet:'Đã duyệt'},
  NHAC:{cho:'chờ duyệt đã hơn 3 ngày. Nhắc người duyệt giúp em.',ten:'tên file chưa đúng cách đặt tên. Đổi tên lại giúp em.',ngan:'đang nằm ngoài ba thư mục Đang làm, Chờ duyệt, Đã xong. Kéo vào đúng thư mục giúp em.'},
  /* Cần bạn làm: chỉ việc người dùng phải tự làm, tối đa n dòng; mỗi dòng {cau, nut, den (màn) hay tep (mã file mở trên Drive)} */
  canLam(t,n){const ra=[],B=HM.bv,tep=B.tep(t),v=B.viec(t);
    (t.van_de||[]).forEach(x=>{if(x&&x.text)ra.push({cau:String(x.text),nut:'Xem cách làm',den:'may-nay'})});
    (((t.ho_so||{}).nhac)||[]).forEach(x=>{const f=tep.find(y=>y.ma===x.ma);if(B.NHAC[x.loai])ra.push({cau:(f&&f.ten?f.ten:'Một file trên Drive')+': '+B.NHAC[x.loai],nut:'Mở file',tep:x.ma})});
    (((t.giao||{}).ds||{}).cua_toi||[]).filter(v=>v.tt==='cho'&&!(v.kieu==='ai_truoc'&&v.den)||v.phai_xem).slice(0,2)      /* B65 */
      .forEach(v=>ra.push({cau:(v.phai_xem?v.tu+' vừa sửa việc: ':v.tu+' giao việc cho bạn: ')+(v.tieu_de||String(v.noi_dung||'').slice(0,80)),nut:'Xem việc',den:'viec'}));
    (((t.sep_day||{}).nhan)||[]).filter(x=>!x.da_xem).slice(0,2).forEach(x=>ra.push({cau:x.tu+' gửi cho bạn: '+x.ten+(x.viec?'. Việc: '+x.viec:''),nut:'Xem file được gửi',den:'viec'}));      /* B59 phần 2 */
    tep.filter(f=>f.kq&&f.kq.q==='tra'&&f.o==='cho').slice(0,2).forEach(f=>ra.push({cau:f.ten+': sếp trả lại. Lý do: '+(f.kq.ly||'không ghi'),nut:'Sửa và gửi lại',dv:f.ma}));      /* B59 */
    const moi=v.dsXong.find(x=>x.ket_qua&&x.luc&&Date.now()/1000-x.luc<86400);
    if(moi)ra.push({cau:'Trợ lý đã làm xong: '+B.tenViec(moi),nut:'Xem kết quả',den:'viec'});
    return ra.slice(0,n||3)},
  /* ---- B73: màn Việc của tôi xếp theo "tôi cần làm gì bây giờ". Một nguồn cho màn đó và thẻ Việc của tôi ở trang chính, nên số đếm hai nơi không lệch.
     Mỗi việc một mục: {k (khoá), loai: g (người giao) | t (trợ lý), ten (không quá 80 ký tự), phu (dòng phụ), chip: [lớp, chữ], chinh: [lệnh, chữ] hay null,
     menu (việc phụ, chỉ loại g), hang}. can = việc trễ hạn (hạng 0), việc chờ bạn nhận hay đọc lại (1), việc bạn đang giữ (2), kết quả trợ lý mới chưa xem (3);
     trong một hạng thì hạn gần đứng trước. Kết quả đã xem nhớ trên máy này (bv-v-xem), 80 khoá gần nhất. ---- */
  vcXem(){try{const d=JSON.parse(HM.nho.doc('bv-v-xem')||'[]');return Array.isArray(d)?d.filter(x=>typeof x==='string'):[]}catch(e){return[]}},
  vcDaXem(k){const cu=HM.bv.vcXem();if(cu.indexOf(k)<0)HM.nho.ghi('bv-v-xem',JSON.stringify(cu.concat(k).slice(-80)))},
  vc(t,now){const B=HM.bv,G=HM.gv,v=B.viec(t),ds=(G&&G.ds(t))||{},toi=ds.ten,xem=B.vcXem(),TUAN=7*86400;now=now||t.now||Date.now()/1000;
    const bam=s=>{let h=0;for(const c of s)h=(h*31+c.charCodeAt(0))>>>0;return h.toString(36)},dm=s=>s.slice(8,10)+'/'+s.slice(5,7);
    const g=(x,vai)=>{const nut=G.nut(x,toi,vai),ch=nut.find(n=>n[2]),mo=['cho','nhan','nop','xem'].indexOf(x.tt)>=0,cho=!!ch&&(ch[0]==='nhan'||ch[0]==='da-xem');
      const tre=!!(ch&&x.han&&new Date(x.han+'T23:59:59').getTime()/1000<now),khac=vai==='cua_toi'&&x.kieu==='ai_truoc'&&x.den&&x.den!==toi,roi=vai==='cung_lam'&&(x.phan||{})[toi];
      return{k:'g:'+x.ma,loai:'g',v:x,vai,ten:HM.ngan(G.tenViec(x),80),tre,han:x.han||'',lan:1,hang:!ch?9:tre?0:cho?1:2,chinh:ch?[ch[0],ch[1]]:null,menu:nut.filter(n=>n!==ch),
        phu:[x.tu+' giao',x.han?'hạn '+dm(x.han):'',vai==='cung_lam'?'làm cùng '+x.den:'',x.khach?'khách '+x.khach:'',HM.truoc(x.luc,now)].filter(Boolean).join(' · '),      /* hạn đứng sớm: dòng bị cắt ở cột hẹp thì hạn vẫn còn */
        chip:tre?['loi','Trễ hạn']:khac?['',x.den+' đã nhận']:ch&&ch[0]==='da-xem'?['cho','Vừa sửa, đọc lại']:cho?['cho','Chờ nhận']:roi?['','Đã nộp phần của bạn']
          :ch&&mo?['ok','Đang làm']:['',x.tt==='nop'?'Đã nộp':(G.TT[x.tt]||x.tt)]}};
    const tl=(x,tt)=>{const day=B.tenViec(x),k='t:'+tt+(x.luc||0)+':'+bam(day),moi=tt==='x'&&!!x.ket_qua&&!!x.luc&&now-x.luc<TUAN&&xem.indexOf(k)<0;
      return{k,loai:'t',x,tt,day,moi,luc:x.luc||0,lan:1,ten:HM.ngan(day.split('\n')[0],80),hang:moi?3:9,chinh:tt==='x'&&x.ket_qua?['v-mo','Xem kết quả']:null,
        phu:'Trợ lý'+(x.luc?' · '+(tt==='l'?'bắt đầu ':tt==='c'?'giao ':'xong ')+HM.truoc(x.luc,now):''),
        chip:tt==='l'?['ok','Trợ lý đang làm']:tt==='c'?['cho','Chờ tới lượt']:moi?['moi','Kết quả mới']:['','Đã xong']}};
    const xep=(a,b)=>a.hang-b.hang||(a.han||'9').localeCompare(b.han||'9');
    const giao=ds.bat&&toi?(ds.cua_toi||[]).map(x=>g(x,'cua_toi')).concat((ds.cung_lam||[]).map(x=>g(x,'cung_lam'))).sort(xep):[];
    const troLy=v.dsLam.map(x=>tl(x,'l')).concat(v.dsCho.map(x=>tl(x,'c'))),xg=[];
    v.dsXong.forEach(x=>{const i=tl(x,'x'),p=xg[xg.length-1];if(p&&p.day===i.day)p.lan++;else xg.push(i)});      /* cùng một việc làm liền nhau: một thẻ, ghi ×n */
    const d0=new Date(now*1000),khoa=d=>d.getFullYear()+'-'+d.getMonth()+'-'+d.getDate(),nay=khoa(d0);d0.setDate(d0.getDate()-1);const qua=khoa(d0),P2=n=>String(n).padStart(2,'0');
    const ngay=i=>{if(!i.luc)return'Gần đây';const d=new Date(i.luc*1000),k=khoa(d);return k===nay?'Hôm nay':k===qua?'Hôm qua':P2(d.getDate())+'/'+P2(d.getMonth()+1)};
    const gan=xg.filter(i=>!i.luc||now-i.luc<TUAN),cu=xg.filter(i=>i.luc&&now-i.luc>=TUAN),dem=a=>a.reduce((s,i)=>s+i.lan,0),nhom=[];
    gan.forEach(i=>{const n=ngay(i),p=nhom[nhom.length-1];if(p&&p.ngay===n)p.ds.push(i);else nhom.push({ngay:n,ds:[i]})});
    const soCu=Math.max(0,v.xong-dem(gan));      /* /api/state chỉ kể vài việc xong mới nhất: phần còn lại tính là việc cũ, ghi rõ còn bao nhiêu chưa kể */
    return{can:giao.concat(xg).filter(i=>i.hang<9).sort(xep),giao,troLy,nhom,cu,soCu,conCu:Math.max(0,soCu-dem(cu)),conTroLy:Math.max(0,v.lam+v.cho-troLy.length),
      so:{giao:giao.length,'tro-ly':v.lam+v.cho,xong:v.xong},tim:k=>giao.concat(troLy,xg).find(i=>i.k===k)}},
  /* ---- B59: gửi duyệt. Người dùng tự bấm "Gửi sếp duyệt" trên một file của mình: máy chuyển file sang ngăn Chờ duyệt trên Drive của họ (cổng
     gui-duyet, chỉ theo mã file máy chủ đã kể). Người duyệt (t.duyet) không có nút này: file của họ không vào hàng chờ của ai.
     dvCho: file vừa bấm gửi mà danh sách công ty chưa thấy ở Chờ duyệt (nhớ trong trang 10 phút). ---- */
  dvCho:{},
  /* file chờ duyệt người duyệt đã xem trên máy này ("mã:sha"); màn Duyệt ghi, thẻ Chờ duyệt ở trang chính đọc */
  dvThay(){try{const d=JSON.parse(HM.nho.doc('bv-dv-thay')||'[]');return new Set(Array.isArray(d)?d.filter(x=>typeof x==='string'):[])}catch(e){return new Set()}},
  dv(f,t){const k=f.kq,cho=f.o==='cho',vua=HM.bv.dvCho[f.ma]&&Date.now()-HM.bv.dvCho[f.ma]<600000&&!cho,sep=!!(t&&t.duyet);
    if(f.o==='duyet'||f.o==='mat')return null;
    if(vua)return{chu:'Đang chuyển sang Chờ duyệt. Sếp thấy file sau chừng một phút.',lop:'bv-canh'};
    if(k&&k.q==='duyet')return{chu:'Đã duyệt ✓'+(k.ai?' ('+k.ai+')':''),lop:'bv-tot'};
    if(k&&k.q==='tra')return{chu:'Bị từ chối: '+(k.ly||'không ghi lý do'),lop:'bv-loi',nut:cho?['dv-sua','Sửa và gửi lại']:sep?null:['dv-gui','Gửi sếp duyệt']};
    if(k&&k.q==='sua')return cho?{chu:'Đã sửa sau khi duyệt, đang chờ duyệt lại.',lop:'bv-canh'}:{chu:'Sửa sau khi duyệt, chưa duyệt lại.',lop:'bv-canh',nut:sep?null:['dv-gui','Gửi sếp duyệt lại']};
    if(cho)return{chu:'Đang chờ sếp duyệt.',lop:'bv-canh'};
    return sep?null:{chu:'',nut:['dv-gui','Gửi sếp duyệt']}},
  /* dòng trạng thái (small) và nút của một file; '' khi không có gì */
  dvHtml(f,t){const d=HM.bv.dv(f,t),e=HM.esc;if(!d)return{chu:'',nut:''};
    return{chu:d.chu?'<small class="'+d.lop+'">'+e(d.chu)+'</small>':'',nut:d.nut?'<button type="button" class="dna-nut" data-lam="'+d.nut[0]+'" data-tep="'+e(f.ma)+'" data-khoa="'+d.nut[0]+':'+e(f.ma)+'" aria-label="'+e(d.nut[1]+': '+f.ten)+'">'+d.nut[1]+'</button>':''}},
  /* bấm nút gửi duyệt hay sửa và gửi lại; trả true khi máy đã làm */
  async lamDv(b,api){const f=HM.bv.tep(api.ban()).find(x=>x.ma===b.dataset.tep),ten=f?'“'+f.ten+'”':'file này';
    if(b.dataset.lam==='dv-sua')return!!await HM.lam(b,'gui-duyet',{lenh:'sua',tep:b.dataset.tep},'Đã mở '+ten+'. Sửa xong bấm Lưu là file tự gửi lại cho sếp.');
    if(!await HM.hoi('Gửi '+ten+' cho sếp duyệt? File sẽ chuyển sang thư mục Chờ duyệt trên Drive của bạn.','Gửi duyệt'))return false;
    const j=await HM.lam(b,'gui-duyet',{lenh:'gui',tep:b.dataset.tep},'Đã chuyển '+ten+' sang Chờ duyệt. Sếp thấy file sau chừng một phút.');
    if(j)HM.bv.dvCho[b.dataset.tep]=Date.now();return!!j},
  /* chữ để so khi tìm: bỏ dấu, chữ thường, gạch ngang gạch dưới dấu chấm như dấu cách */
  kd:s=>String(s==null?'':s).normalize('NFD').replace(/[̀-ͯ]/g,'').replace(/[đĐ]/g,'d').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim(),
  /* câu gõ có khớp tên file không: gõ như nói cũng ra. Tên tắt quen dùng (HD, BG, PC) khớp chữ viết đủ; từ đệm của câu hỏi thì bỏ qua;
     mọi từ còn lại phải có trong tên. Câu chỉ toàn từ đệm thì không khớp gì. */
  khop(q,ten){const B=HM.bv,t=' '+B.kd(ten)+' ';let c=' '+B.kd(q)+' ',co=false;
    [['hop dong','hd'],['bao gia','bg'],['phieu can','pc']].forEach(x=>{if(c.indexOf(' '+x[0]+' ')>=0&&t.indexOf(' '+x[1])>=0){c=c.replace(' '+x[0]+' ',' ');co=true}});
    const tu=c.split(' ').filter(w=>w&&!/^(o|dau|thang|nam|ngay|cua|la|nao|tim|file|giay|to|tai|lieu|cho|toi|lay|xem|co|khong|voi|cai|nam o)$/.test(w));
    return(co||tu.length>0)&&tu.every(w=>t.indexOf(w)>=0)},
  /* ---- B52: tên chuẩn Loai_DoiTac_Ngay. Bảng mã loại do công ty phát (t.ten_chuan); chưa nhận được thì null, trang ẩn mọi phần tên chuẩn.
     B56: công tắc t.ten_chuan_hien === false (công ty tắt tên chuẩn) cũng là null: một chỗ tắt cho cả trang ---- */
  tc(t){const d=t&&t.ten_chuan_hien!==false&&t.ten_chuan,l=d&&Array.isArray(d.loai)?d.loai.filter(x=>x&&x.ma&&x.ten&&x.vi_du):[];return l.length?{loai:l,doi_tac:String(d.doi_tac||''),ngay:String(d.ngay||'')}:null},
  /* tách một tên file đúng chuẩn thành {loai, doi, ngay, duoi}; sai chuẩn thì null. Cùng luật với công ty: cho thêm phần ở giữa (HD_KhachA_PL01_2026-11-20) */
  tach(ten){const m=/^([^_\s][^_]*)((?:_[^_]+)+?)_(\d{4}-\d{2}-\d{2})(.*)$/.exec(String(ten==null?'':ten));return m?{loai:m[1],doi:m[2].slice(1),ngay:m[3],duoi:m[4]}:null},
  /* chữ viết liền thành từng từ cho dễ đọc: ThepTuanPhat → Thep Tuan Phat */
  /* một tên chuẩn đã tách, mỗi phần một màu (lớp bv-tc ở vo.css): loại, khách, ngày. Hàm duy nhất ở đây dựng HTML, để trang chính và màn Hướng dẫn tô cùng một kiểu */
  tenMau:p=>'<span class="bv-tc"><b class="l">'+HM.esc(p.loai)+'</b>_<b class="d">'+HM.esc(p.doi)+'</b>_<b class="n">'+HM.esc(p.ngay)+'</b>'+HM.esc(p.duoi)+'</span>',
  tachTu:s=>String(s==null?'':s).replace(/_/g,' ').replace(/([a-z0-9])([A-Z])/g,'$1 $2'),
  lien:s=>HM.bv.kd(s).replace(/ /g,''),
  /* gợi ý tên chuẩn cho một tên chưa đúng chuẩn: nhận ra loại (mã hay tên đầy đủ trong bảng), ngày trong tên (không có thì lấy ngay: yyyy-mm-dd),
     phần còn lại là đối tác. Không nhận ra loại hay không còn chữ nào làm đối tác thì '' (không đoán bừa). Chỉ là gợi ý: người dùng bấm mới dùng. */
  goiYTen(ten,dm,ngay){const B=HM.bv;ten=String(ten==null?'':ten);if(!dm||B.tach(ten))return'';const i=ten.lastIndexOf('.'),duoi=i>0?ten.slice(i):'';
    let c=' '+B.kd(B.tachTu(i>0?ten.slice(0,i):ten))+' ',d='';const so=(y,m,n)=>+m>=1&&+m<=12&&+n>=1&&+n<=31?y+'-'+('0'+m).slice(-2)+'-'+('0'+n).slice(-2):'';
    c=c.replace(/ (20\d\d) (\d\d?) (\d\d?) /,(a,y,m,n)=>(d=so(y,m,n))?' ':a);if(!d)c=c.replace(/ (\d\d?) (\d\d?) (20\d\d) /,(a,n,m,y)=>(d=so(y,m,n))?' ':a);
    const l=dm.loai.find(x=>c.indexOf(' '+B.kd(x.ten)+' ')>=0||c.indexOf(' '+B.kd(x.ma)+' ')>=0);if(!l||!(d=d||ngay))return'';
    const doi=c.replace(' '+B.kd(l.ten)+' ',' ').replace(' '+B.kd(l.ma)+' ',' ').trim().split(' ').filter(Boolean).map(w=>w[0].toUpperCase()+w.slice(1)).join('').slice(0,40);
    return doi?l.ma+'_'+doi+'_'+d+duoi:''},
  /* tìm trong ds file theo bo = {q (chữ gõ tự do), loai (mã), doi (đối tác), tu, den (tháng yyyy-mm)}. File đúng chuẩn so từng phần và đứng trước
     (mới nhất trước, kèm .chuan); file tên tự do so theo chữ và đứng sau, có lọc tháng thì bỏ vì tên không cho biết ngày. */
  tim(ds,bo,dm){const B=HM.bv,lo=dm&&bo.loai?dm.loai.find(x=>x.ma===bo.loai):null,doi=B.lien(bo.doi),dung=[],khac=[];
    ds.forEach(f=>{const p=B.tach(f.ten);if(bo.q&&!B.khop(bo.q,f.ten))return;
      if(p){const th=p.ngay.slice(0,7);if(lo&&B.lien(p.loai)!==B.lien(lo.ma)&&B.lien(p.loai)!==B.lien(lo.ten))return;
        if(doi&&B.lien(p.doi).indexOf(doi)<0||bo.tu&&th<bo.tu||bo.den&&th>bo.den)return;dung.push(Object.assign({chuan:p},f))}
      else if(!(bo.tu||bo.den||lo&&!B.khop(lo.ten,f.ten)&&!B.khop(lo.ma,f.ten)||doi&&B.lien(f.ten).indexOf(doi)<0))khac.push(f)});
    return dung.sort((a,b)=>a.chuan.ngay<b.chuan.ngay?1:a.chuan.ngay>b.chuan.ngay?-1:0).concat(khac)},
  /* cảnh bản đồ của một màn (trang chính, màn Chuẩn bị máy): một vòng vẽ chừng 30 khung/giây bằng bộ vẽ dùng chung HM.cd. Đứng yên (một khung
     tĩnh) khi cửa sổ ẩn, khi người dùng đã tắt hiệu ứng, khi nghi() đúng. k: {W, H, CX, CY} của khung vẽ. goc.dataset.chuyenDong: chay | dung.
     B53: máy chậm thì tự bớt hạt. Đo khoảng cách giữa hai khung liên tiếp ngay trong vòng này: chậm hơn chừng 18 khung/giây suốt một lúc (25 khung chậm
     nhiều hơn khung nhanh) thì hạ D.muc xuống 1 (một phần ba số hạt, tia đứng yên bớt) và giữ vậy tới khi mở lại; goc.dataset.hat = 'giam'. */
  canh(goc,D,k,nghi){let id=0,luc=0,tr=0,cham=0;const hat=()=>goc.querySelector('#bd-hat,.bd-hat'),yen=()=>(nghi&&nghi())||document.hidden||!HM.cd.bat();
    const vong=t=>{id=0;if(!goc.isConnected)return;if(yen()||!goc.offsetParent){goc.dataset.chuyenDong='dung';return}
      const g=t-tr;tr=t;if(D.muc>1&&g<400){cham=Math.max(0,cham+(g>55?1:-1));if(cham>=25){D.muc=1;goc.dataset.hat='giam'}}      /* khoảng trên 0,4 giây là vừa quay lại cửa sổ, không tính */
      if(t-luc>=33){luc=t;HM.cd.tho(D,t,k.CX,k.CY);HM.cd.veHat(D,hat(),t,k.W,k.H,k.CX,k.CY)}id=requestAnimationFrame(vong)};
    return{chay(){if(id||!goc.isConnected)return;goc.firstElementChild.classList.toggle('bat-tay',HM.cd.bat());
        if(yen()){HM.cd.veHat(D,hat(),0,k.W,k.H,k.CX,k.CY);goc.dataset.chuyenDong='dung';return}
        goc.dataset.chuyenDong='chay';id=requestAnimationFrame(vong)},
      huy(){if(id)cancelAnimationFrame(id);id=0}}},
  /* dòng chữ dưới mỗi nút là HTML (chữ 16 px dù đồ thị co giãn): đặt theo toạ độ nút mỗi khi khung đổi cỡ. vt(i) trả {x, y, tren} trong khung vẽ; tren: nhãn nằm trên điểm đó thay vì dưới */
  datNhan(goc,k,vt){const z=goc&&goc.querySelector('.bd-zoom');if(!z||!z.clientWidth)return;const K=HM.cd.vua(z.clientWidth,z.clientHeight,k.W,k.H);
    z.style.setProperty('--bd-k',K.k.toFixed(3));      /* B62: hình co bao nhiêu thì cỡ chữ của nhãn co theo (CSS, không dưới 13 px) */
    z.querySelectorAll('.m-chinh-nhan').forEach(e=>{const p=vt(+e.dataset.i);e.classList.toggle('tren',!!p.tren);e.style.left=(K.ox+p.x*K.k).toFixed(1)+'px';e.style.top=(K.oy+p.y*K.k).toFixed(1)+'px'})}
};
/* ---- B88: thành phần giao diện chung của các màn phụ, theo kiểu trang chính: thẻ vạch màu có chấm và nhãn chữ hoa (bd-pb), chip trạng thái màu,
   hàng bước nối nhau, biểu tượng loại tệp, vòng chữ cái đầu tên, trang rỗng. Kiểu ở man/_chung.css (lớp tp-). Chữ truyền vào là chữ thường,
   hàm tự thoát; riêng dau() và the() nhận HTML đã dựng (người gọi tự thoát dữ liệu). ---- */
HM.tp={
  MAU:['var(--dna-p6)','var(--dna-p4)','var(--dna-p2)','var(--dna-p3)','var(--dna-p7)','var(--dna-p8)','var(--dna-p5)','var(--dna-p1)'],
  /* màu cố định theo một chuỗi (tên người): cùng tên luôn cùng màu */
  mau(s){let h=0;for(const c of String(s||''))h=(h*31+c.charCodeAt(0))>>>0;return HM.tp.MAU[h%HM.tp.MAU.length]},
  /* dòng mở đầu màn: biểu tượng trong vòng sáng, một câu chính, một dòng phụ */
  dau:(ic,chu,phu,mau)=>'<div class="tp-dau"'+(mau?' style="--mau:'+mau+'"':'')+'>'+HM.icon(ic,'tp-dau-ic')+'<p><b>'+chu+'</b>'+(phu?'<span>'+phu+'</span>':'')+'</p></div>',
  /* thẻ: vạch màu trái, chấm (song: chấm thở), nhãn chữ hoa, phai: chữ bên phải nhãn */
  the:(mau,nhan,than,o)=>{o=o||{};return'<section class="dna-the bd-pb tp-the'+(o.lop?' '+o.lop:'')+'" style="--mau:'+mau+'"'+(o.id?' id="'+o.id+'"':'')+'>'
    +'<span class="bd-pb-dau"><i class="dna-cham'+(o.song?' tp-song':'')+'" aria-hidden="true"></i><h2 class="dna-nhan">'+HM.esc(nhan)+'</h2>'+(o.phai?'<em>'+o.phai+'</em>':'')+'</span>'+than+'</section>'},
  /* chip trạng thái: lop ok | cho | loi | moi | '' (xám) */
  tt:(lop,chu)=>'<i class="tp-tt '+(lop||'')+'">'+HM.esc(chu)+'</i>',
  /* hàng bước nối nhau: [{chu, phu, tt: xong | dang | loi | ''}]; bước xong sáng màu, đường nối tới bước sau cũng sáng */
  buoc:(ds,nhan)=>'<ol class="tp-buoc"'+(nhan?' aria-label="'+HM.esc(nhan)+'"':'')+'>'+ds.map((b,i)=>'<li class="'+(b.tt||'')+'"><i aria-hidden="true">'+(b.tt==='xong'?'✓':b.tt==='loi'?'!':i+1)+'</i>'
    +'<span>'+HM.esc(b.chu)+'<span class="vh bv-vh">'+({xong:': xong',dang:': đang làm',loi:': cần xem'}[b.tt]||': chưa tới')+'</span></span>'+(b.phu?'<small>'+HM.esc(b.phu)+'</small>':'')+'</li>').join('')+'</ol>',
  rong:(ic,chu)=>'<div class="tp-rong">'+HM.icon(ic,'tp-rong-ic')+'<p>'+HM.esc(chu)+'</p></div>',
  /* biểu tượng loại tệp theo đuôi tên: tờ giấy có dải màu và chữ DOC, XLS, PDF... (vẽ bằng SVG, chỉ để nhìn) */
  loai(ten){const d=(/\.([a-z0-9]{1,5})$/i.exec(String(ten||''))||['',''])[1].toLowerCase(),
      k=/^(docx?|odt|rtf|txt|md)$/.test(d)?'doc':/^(xlsx?|csv|ods)$/.test(d)?'xls':d==='pdf'?'pdf':/^(jpe?g|png|webp|heic|gif)$/.test(d)?'anh':'khac',
      chu={doc:'DOC',xls:'XLS',pdf:'PDF',anh:'ẢNH'}[k]||(d?d.slice(0,4).toUpperCase():'TỆP');
    return'<svg class="tp-loai '+k+'" viewBox="0 0 32 38" aria-hidden="true"><path class="g" d="M4 2h17l7 7v27H4z"/><path class="g" d="M21 2v7h7"/><rect class="d" x="1" y="20" width="27" height="11" rx="2"/>'
      +'<text x="14.5" y="28.6" text-anchor="middle">'+HM.esc(chu)+'</text></svg>'},
  /* vòng chữ cái đầu: n người đầu, còn lại "+n"; tên đầy đủ đọc được qua dòng ẩn */
  chuDau:t=>{const w=String(t||'').trim().split(/\s+/);return(w[w.length-1]||'?').charAt(0).toUpperCase()},
  vong(ds,n,nhan){ds=ds||[];n=n||2;if(!ds.length)return'';return'<span class="tp-vong" title="'+HM.esc(ds.join(', '))+'"><span class="vh bv-vh">'+HM.esc((nhan?nhan+': ':'')+ds.join(', '))+'</span>'
    +ds.slice(0,n).map(t=>'<i aria-hidden="true" style="--mau:'+HM.tp.mau(t)+'">'+HM.esc(HM.tp.chuDau(t))+'</i>').join('')+(ds.length>n?'<i class="them" aria-hidden="true">+'+(ds.length-n)+'</i>':'')+'</span>'}
};
