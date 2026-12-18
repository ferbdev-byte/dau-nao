/* ================= man/viec.js: màn "Việc của tôi" (B45, xếp lại ở B73) =================
   B73: màn trả lời một câu "tôi cần làm gì bây giờ". Đầu màn là khối Cần bạn làm; dưới là ba tab có số đếm: Người giao, Trợ lý, Đã xong.
   Mỗi việc một thẻ gọn: tên một dòng, dòng phụ, nhãn trạng thái, nhiều nhất một nút chính; việc phụ nằm trong menu ba chấm. Bấm thẻ mở ngăn bên phải
   có lời dặn đầy đủ, lịch sử, kết quả. Cách xếp việc ở HM.bv.vc (_chung.js); thẻ đầy đủ và lệnh của việc người giao ở HM.gv (giao.js).
   Ba tab luôn nằm trong trang: đổi tab, đóng mở ngăn hay menu chỉ bật tắt hidden, không vẽ lại màn (bài kiểm giữ).
   /api/state chỉ gửi đoạn đầu mỗi danh sách: còn bao nhiêu việc chưa kể thì ghi rõ. */
/* B59: giấy tờ gửi sếp duyệt: file đang chờ, đã có kết quả (Đã duyệt ✓, Bị từ chối kèm lý do và nút Sửa và gửi lại), rồi vài file đang làm mới nhất
   có nút Gửi sếp duyệt. Người duyệt không có khối này (file của họ không vào hàng chờ của ai). */
const DUYET=(t,e)=>{const B=HM.bv,tep=B.tep(t);if(t.duyet||!tep.length)return'';
  const co=tep.filter(f=>f.o==='cho'||f.kq||B.dvCho[f.ma]).filter(f=>B.dv(f,t)).slice(0,8),lam=tep.filter(f=>f.o==='lam'&&co.indexOf(f)<0).slice(0,Math.max(0,8-co.length));
  const dong=co.concat(lam).map(f=>{const d=B.dvHtml(f,t);return'<li><span>'+e(f.ten)+'<small>'+e(B.NGAN[f.o]||'Ngoài ba thư mục')+'</small>'+d.chu+'</span>'+d.nut+'</li>'});
  return'<section class="dna-the bd-pb" style="--mau:var(--dna-p3)"><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">Gửi sếp duyệt</h2><em>'
    +tep.filter(f=>f.o==='cho').length+' file đang ở Chờ duyệt</em></span><p class="bv-phu">Bấm Gửi sếp duyệt là file chuyển sang thư mục Chờ duyệt trên Drive của bạn. Sếp duyệt hay trả lại thì hiện ngay ở đây.</p>'
    +(dong.length?'<ul class="bv-ds">'+dong.join('')+'</ul>':'<p class="bv-phu">Chưa có file nào để gửi duyệt.</p>')+'</section>'};
/* B59 phần 2: file sếp gửi cho bàn này. Xem trước là đoạn đầu bản trên máy chủ (không chép file về máy); Mở trên Drive mở bằng quyền Drive của
   chính người dùng, không mở được thì bấm Nhờ sếp chia sẻ thư mục (máy không tự đổi quyền Drive). Mở xem là báo đã xem; có việc kèm thì có nút Đã làm xong. */
const NGAY=s=>s?s.slice(8,10)+'/'+s.slice(5,7)+'/'+s.slice(0,4):'',QUA=(x,now)=>x.han&&!x.da_lam&&new Date(x.han+'T23:59:59').getTime()/1000<now;
const NHAN=(t,e,now)=>{const ds=((t.sep_day||{}).nhan)||[];if(!ds.length)return'';
  return'<section class="dna-the bd-pb" style="--mau:var(--dna-p7)" id="v-nhan"><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">File được gửi cho bạn</h2><em>'+ds.length+' file</em></span>'
    +'<ul class="bv-ds m-viec-nhan">'+ds.map(x=>'<li><span>'+e(x.ten)+'<small>'+e(x.tu)+' gửi '+e(HM.truoc(x.luc,now))+(x.han?' · Hạn '+e(NGAY(x.han)):'')+'</small>'
      +(x.viec?'<b class="m-viec-lam">Việc: '+e(x.viec)+'</b>':'')
      +'<small class="'+(x.da_lam?'bv-tot':QUA(x,now)?'bv-loi':x.da_xem?'':'bv-canh')+'">'+(x.da_lam?'Đã làm xong ✓':QUA(x,now)?'Quá hạn, chưa làm xong':x.da_xem?'Đã xem':'Chưa xem')+(x.nho?' · Đã nhờ sếp chia sẻ thư mục':'')+'</small>'
      +(x.xem.length?'<details data-ma="'+e(x.ma)+'"><summary>Xem trước</summary><pre class="m-viec-xem">'+e(x.xem.join('\n'))+'</pre></details>':'<small>Không có bản xem trước cho file này. Bấm Mở trên Drive.</small>')+'</span>'
      +'<span class="bv-hang"><button type="button" class="dna-nut" data-lam="sd-mo" data-ma="'+e(x.ma)+'">Mở trên Drive</button>'
      +(x.nho?'':'<button type="button" class="dna-nut" data-lam="sd-nho" data-ma="'+e(x.ma)+'">Nhờ sếp chia sẻ thư mục</button>')
      +(x.viec&&!x.da_lam?'<button type="button" class="dna-nut hm-nut-chinh" data-lam="sd-lam" data-ma="'+e(x.ma)+'">Đã làm xong</button>':'')+'</span></li>').join('')+'</ul>'
    +'<p class="bv-phu">Mở trên Drive không được thì bấm Nhờ sếp chia sẻ thư mục: sếp sẽ thấy lời nhờ của bạn.</p></section>'};
const sd=(api,lenh,ma,ok)=>b=>HM.lam(b,'sep-day',{lenh,goc:ma||b.dataset.ma},ok).then(r=>{if(r)api.hoiNgay();return r});
/* ---- B73 ---- */
const TAB=[['giao','Người giao'],['tro-ly','Trợ lý'],['xong','Đã xong']];
const CHIP=(i,e)=>'<span class="m-v-chip '+i.chip[0]+'">'+e(i.chip[1])+'</span>';
/* thẻ gọn một việc (mục của HM.bv.vc). Vòng tròn đầu thẻ cho biết việc của ai: chữ cái đầu tên người giao, hay dấu của trợ lý */
const THE=(i,e)=>{const G=HM.gv,k=e(i.k),g=i.loai==='g',ten=e(i.ten);
  const chinh=!i.chinh?'':g?'<button type="button" class="dna-nut hm-nut-chinh" data-lam="gv" data-gv="'+i.chinh[0]+'" data-ma="'+e(i.v.ma)+'" data-khoa="gv:'+i.chinh[0]+':'+e(i.v.ma)+'" aria-label="'+i.chinh[1]+': '+ten+'">'+i.chinh[1]+'</button>'
    :'<button type="button" class="dna-nut hm-nut-chinh" data-lam="v-mo" data-k="'+k+'" data-khoa="v-kq:'+k+'" aria-label="'+i.chinh[1]+': '+ten+'">'+i.chinh[1]+'</button>';
  const ba=(g?i.menu.length||G.lien(i.v,i.vai):i.tt==='x')?'<button type="button" class="dna-nut m-v-ba" data-lam="v-menu" data-k="'+k+'" data-khoa="v-menu:'+k+'" aria-expanded="false" aria-controls="v-menu" aria-label="Việc khác: '+ten+'">⋯</button>':'';
  return'<li class="m-v-the'+(i.tre?' tre':'')+'" data-k="'+k+'"><button type="button" class="m-v-mo" data-lam="v-mo" data-k="'+k+'" data-khoa="v-mo:'+k+'">'
    +(g?'<span class="m-ql-av nho" style="--mau:'+G.mauNg(i.v.tu)+'" aria-hidden="true">'+e(G.chu1(i.v.tu))+'</span>':'<span class="m-ql-av nho m-v-tl" aria-hidden="true">'+HM.icon('claude')+'</span>')
    +'<span class="m-v-chu"><span class="m-v-dong">'+(g&&i.v.uu_tien==='gap'?'<em class="m-ql-gap">Gấp</em>':'')+'<span class="m-v-ten">'+ten+'</span>'+(i.lan>1?'<span class="m-v-lan" title="Làm '+i.lan+' lần liền nhau">×'+i.lan+'</span>':'')+'</span>'
    +'<span class="m-v-dong">'+CHIP(i,e)+'<span class="m-v-phu">'+e(i.phu)+'</span></span></span></button>'
    +(chinh||ba?'<span class="m-v-nut">'+chinh+ba+'</span>':'')+'</li>'};
/* việc phụ của một thẻ, hiện khi bấm ba chấm */
const MENU=(i,e)=>i.loai==='g'?i.menu.map(n=>'<button type="button" data-lam="gv" data-gv="'+n[0]+'" data-ma="'+e(i.v.ma)+'">'+n[1]+'</button>').join('')+HM.gv.lien(i.v,i.vai,'m-v-muc')
  :'<button type="button" data-lam="chua-dung" data-viec="'+e(i.day.slice(0,200))+'">Chưa đúng</button>';
/* ngăn bên phải: việc người giao dùng lại thẻ đầy đủ của HM.gv (lời dặn, ghi chú, file, lịch sử, mọi nút); việc trợ lý có lời dặn đầy đủ và kết quả */
const NGAN=(i,toi,e)=>{const G=HM.gv,x=i.x;
  if(i.loai==='g')return'<p class="m-ql-ngan-dau">'+e(i.v.tu)+' giao'+(i.vai==='cung_lam'?', bạn làm cùng '+e(i.v.den):'')+'</p><h2 id="v-ngan-t" tabindex="-1">'+e(G.tenViec(i.v))+'</h2><p class="m-v-dong">'+CHIP(i,e)+'</p>'
    +'<ul class="bv-ds m-giao-ds m-v-ct">'+G.the(i.v,toi,i.vai)+'</ul>';
  return'<p class="m-ql-ngan-dau">Việc trợ lý làm</p><h2 id="v-ngan-t" tabindex="-1">'+e(i.ten)+'</h2><p class="m-v-dong">'+CHIP(i,e)+'</p><h3>Lời dặn</h3><p class="m-giao-nd">'+e(i.day)+'</p>'
    +(x.luc?'<h3>Lịch sử</h3><p class="bv-phu">'+(i.tt==='l'?'Trợ lý bắt đầu lúc ':i.tt==='c'?'Giao lúc ':'Xong lúc ')+e(G.gio(x.luc))+'.'+(i.lan>1?' Việc này làm '+i.lan+' lần liền nhau, đây là lần mới nhất.':'')+'</p>':'')
    +(i.tt==='l'?'<p class="bv-phu">Trợ lý đang làm việc này. Xong thì kết quả hiện ở đây.</p>':i.tt==='c'?'<p class="bv-phu">Việc này đang chờ. Trợ lý làm xong việc trước thì làm tới.</p>'
      :'<h3>Kết quả</h3><p class="m-giao-nd">'+(x.ket_qua?e(HM.loiDoc(x.ket_qua)):'Việc này không để lại kết quả bằng chữ.')+'</p><p class="bv-phu">Kết quả sai thì bấm Chưa đúng để báo công ty.</p>'
        +((x.goi_y_kn||[]).filter(g=>g&&g.ma).map(g=>'<p class="bv-canh">Công ty có kỹ năng '+e(g.ten)+' hợp việc này. '
          +'<button type="button" class="dna-nut" data-lam="keo-kn" data-ma="'+e(g.ma)+'">Kéo về</button></p>').join(''))      /* B78: nhắc, không tự kéo */
        +'<div class="bv-hang"><button type="button" class="dna-nut bv-sai" data-lam="chua-dung" data-viec="'+e(i.day.slice(0,200))+'">Chưa đúng</button></div>')};
HM.dangKy({ten:'viec',nhan:'Việc của tôi',
  mount(goc,api){const M=this,e=HM.esc,$=s=>goc.querySelector(s),P=s=>'<p class="bv-phu">'+s+'</p>',UL=ds=>'<ul class="m-v-ds">'+ds.map(i=>THE(i,e)).join('')+'</ul>';
    Object.assign(M,{da:new Set(),mo:new Set(),thay:new Set(),tab:'giao',tabDat:false,ngan:'',moi:false,ve:null,menu:null,vc:null});document.body.classList.add('bao-goc');      /* dùng hết bề ngang như màn Quản lý */
    goc.innerHTML='<div class="m-viec"><div class="bv-cot" id="v-than">'
      +'<section class="m-ql-khoi" id="v-can" style="--mau:var(--dna-p4)" aria-labelledby="v-can-t"><div class="m-ql-khoi-dau"><h2 class="dna-nhan" id="v-can-t">Cần bạn làm</h2><span class="bv-phu" id="v-can-dem"></span></div>'
      +'<p class="bv-phu" id="v-can-loi" hidden>Việc gấp nhất đứng đầu. Bấm vào một việc để đọc lời dặn đầy đủ.</p><div id="v-can-ds"></div></section>'
      +'<div class="m-v-tab" id="v-tab" role="tablist" aria-label="Xem việc theo nhóm">'+TAB.map((x,j)=>'<button type="button" role="tab" id="v-t-'+x[0]+'" data-lam="v-tab" data-k="'+x[0]+'" aria-controls="v-p-'+x[0]+'" aria-selected="'+!j+'" tabindex="'+(j?-1:0)+'">'+x[1]+' (0)</button>').join('')+'</div>'
      +TAB.map((x,j)=>'<div class="m-v-p" id="v-p-'+x[0]+'" role="tabpanel" aria-labelledby="v-t-'+x[0]+'"'+(j?' hidden':'')+'></div>').join('')+'</div>'
      +'<div class="bv-cot" id="v-duoi"></div><div class="m-v-menu" id="v-menu" hidden></div><div class="m-ql-nen" id="v-nen" data-lam="v-dong" hidden></div>'
      +'<aside class="m-ql-ngan m-v-ngan" id="v-ngan" role="dialog" aria-modal="false" aria-label="Chi tiết việc" hidden><button type="button" class="dna-nut m-ql-dong" data-lam="v-dong">Đóng</button><div id="v-ngan-than"></div></aside></div>';
    const chonTab=k=>{M.tab=k;TAB.forEach(x=>{const on=x[0]===k,b=$('#v-t-'+x[0]);b.setAttribute('aria-selected',on);b.tabIndex=on?0:-1;$('#v-p-'+x[0]).hidden=!on})};
    const dongMenu=ve=>{const b=M.menu;if(!b)return;M.menu=null;$('#v-menu').hidden=true;if(b.isConnected){b.setAttribute('aria-expanded','false');if(ve)b.focus({preventScroll:true})}};
    const moMenu=b=>{const i=M.vc&&M.vc.tim(b.dataset.k),m=$('#v-menu'),khung=goc.firstElementChild;dongMenu();if(!i)return;M.menu=b;b.setAttribute('aria-expanded','true');m.innerHTML=MENU(i,e);m.hidden=false;
      let x=0,y=0;for(let o=b;o&&o!==khung;o=o.offsetParent){x+=o.offsetLeft;y+=o.offsetTop}      /* đặt theo khung của màn, không theo cửa sổ: bật Chữ to (zoom) hay cuộn trang không làm menu lệch */
      m.style.top=(y+b.offsetHeight+4)+'px';m.style.right=Math.max(0,khung.clientWidth-x-b.offsetWidth)+'px';m.firstElementChild.focus({preventScroll:true});m.scrollIntoView({block:'nearest'})};
    const veNgan=()=>{const o=$('#v-ngan'),i=M.ngan&&M.vc&&M.vc.tim(M.ngan);
      if(!i){M.ngan='';if(o.hidden)return;o.hidden=true;$('#v-nen').hidden=true;      /* đóng: tiêu điểm về nút đã mở ngăn; nút đó đã được vẽ lại thì về nút cùng khoá còn thấy được, không thì về tab đang chọn */
        const c=M.ve,b=c&&(c.isConnected?c:[].find.call(goc.querySelectorAll('#v-than [data-khoa]'),n=>n.dataset.khoa===c.dataset.khoa&&n.offsetParent));M.ve=null;(b||$('#v-t-'+M.tab)).focus({preventScroll:true});return}
      HM.dat($('#v-ngan-than'),NGAN(i,(HM.gv.ds(api.ban())||{}).ten,e));
      /* gỡ lớp hoạt cảnh vào màn của vỏ: nó để lại transform làm ngăn position:fixed trôi theo trang (như màn Quản lý) */
      if(M.moi){M.moi=false;HM.$('hm-man').classList.remove('vao');o.hidden=false;$('#v-nen').hidden=false;o.scrollTop=0;$('#v-ngan-t').focus({preventScroll:true})}};
    const ve=()=>{const t=api.ban()||{},now=t.now||Date.now()/1000,G=HM.gv,ds=G.ds(t),c=M.vc=HM.bv.vc(t,now);
      /* B73: bày việc được giao lên màn là báo công ty "người này đã thấy", mỗi việc một lần, để người giao biết ai đã xem (GIAO-THUC mục 23).
         Việc chưa mang dấu `thay` là từ máy chủ bản cũ: không gửi. Việc người khác đã nhận trước không còn chờ mình: không gửi. */
      if(ds&&ds.ten&&!document.hidden)(ds.cua_toi||[]).concat(ds.cung_lam||[]).forEach(x=>{
        if(!x.thay||x.thay[ds.ten]||M.thay.has(x.ma)||['cho','nhan','nop','xem'].indexOf(x.tt)<0||(x.kieu==='ai_truoc'&&x.den&&x.den!==ds.ten))return;
        M.thay.add(x.ma);api.lam('giao-viec',{loai:'giao_bam',d:{ma:x.ma,lenh:'thay'}})});
      $('#v-can-dem').textContent=c.can.length?c.can.length+' việc':'';$('#v-can-loi').hidden=!c.can.length;
      HM.dat($('#v-can-ds'),c.can.length?UL(c.can):P('Không có gì cần làm lúc này. Có việc mới thì trang chính báo và việc hiện ở đây.'));
      TAB.forEach(x=>{const b=$('#v-t-'+x[0]),chu=x[1]+' ('+c.so[x[0]]+')';if(b.textContent!==chu)b.textContent=chu});
      HM.dat($('#v-p-giao'),(ds&&ds.nhieu_nguoi?'<p class="bv-canh">'+e(ds.nhieu_nguoi)+'</p>':'')+G.cho(t)
        +(c.giao.length?P('Việc người khác giao cho bạn. Bạn nhận, làm, rồi bấm Đã làm xong.')+UL(c.giao):P('Chưa có việc nào người khác giao cho bạn. Sếp hay đồng nghiệp giao việc thì việc hiện ở đây, kèm nút Nhận việc.')));
      HM.dat($('#v-p-tro-ly'),c.troLy.length?P('Việc trợ lý tự làm lần lượt. Bạn không phải bấm gì.')+UL(c.troLy)+(c.conTroLy?P('Còn '+c.conTroLy+' việc nữa chưa kể ở đây.'):'')
        :P(c.so['tro-ly']?'Trợ lý đang có '+c.so['tro-ly']+' việc, chưa kể được ở đây.':'Trợ lý không có việc nào đang làm hay đang chờ.'));
      HM.dat($('#v-p-xong'),(c.nhom.length?P('Việc trợ lý làm xong trong 7 ngày qua. Kết quả sai thì bấm ba chấm, chọn Chưa đúng.')+c.nhom.map(n=>'<h3 class="m-v-ngay">'+n.ngay+'</h3>'+UL(n.ds)).join('')
          :P(c.soCu?'Bảy ngày qua chưa có việc nào xong. Việc cũ hơn vẫn được giữ, bấm Xem việc cũ hơn ở dưới.':'Chưa có việc nào xong. Làm xong một việc thì bấm Đã làm xong, việc chuyển sang đây.'))
        +(c.soCu?'<details class="m-v-cu" data-ma="v-cu"><summary>Xem việc cũ ('+c.soCu+')</summary>'+(c.cu.length?UL(c.cu):'')+(c.conCu?P('Còn '+c.conCu+' việc cũ hơn chưa kể ở đây.'):'')+'</details>':''));
      veNgan();if(M.menu&&!M.menu.isConnected)dongMenu();
      HM.dat($('#v-duoi'),NHAN(t,e,now)+DUYET(t,e));
      goc.querySelectorAll('details[data-ma]').forEach(d=>{if(M.mo.has(d.dataset.ma))d.open=true});      /* vẽ lại không gập phần đang mở */
      /* lần đầu có dữ liệu: không ai giao việc mà trợ lý có việc thì mở sẵn tab có việc, khỏi phải bấm */
      if(!M.tabDat&&(t.now||t.viec)){M.tabDat=true;if(!c.so.giao&&(c.so['tro-ly']||c.so.xong))chonTab(c.so['tro-ly']?'tro-ly':'xong')}};
    const dongNgan=()=>{M.ngan='';veNgan()};
    /* mở ngăn: kết quả trợ lý đã mở xem thì thôi là "kết quả mới"; việc người giao mở sẵn phần Lịch sử */
    const moNgan=(k,b)=>{const i=M.vc&&M.vc.tim(k);if(!i)return;dongMenu();if(!M.ngan)M.ve=b;M.ngan=k;M.moi=true;if(i.loai==='g')M.mo.add(i.v.ma+':lich');else if(i.moi)HM.bv.vcDaXem(k);ve()};
    HM.bam(goc,{'v-tab':b=>chonTab(b.dataset.k),'v-mo':b=>moNgan(b.dataset.k,b),'v-dong':dongNgan,'v-menu':b=>M.menu===b?dongMenu(true):moMenu(b),
      'chua-dung':b=>HM.chuaDung('Việc được giao: '+b.dataset.viec,true),
      'keo-kn':async b=>{const j=await HM.lam(b,'ky-nang',{lenh:'cai',ma:b.dataset.ma});if(j)HM.bao(j.msg||'Đã gửi yêu cầu kéo về.')},      /* B53: trợ lý làm chưa đúng thì báo công ty (vòng học) */
      'dv-gui':async b=>{if(await HM.bv.lamDv(b,api))api.hoiNgay()},'dv-sua':b=>HM.bv.lamDv(b,api),
      'sd-mo':sd(api,'mo',null,'Đã mở file trên Drive. Không mở được thì bấm Nhờ sếp chia sẻ thư mục.'),
      'sd-nho':sd(api,'nho',null,'Đã nhờ sếp chia sẻ thư mục.'),
      gv:b=>HM.gv.bam(b,api),
      'sd-lam':async b=>{if(await HM.hoi('Báo với sếp là bạn đã làm xong việc kèm file này?','Đã làm xong','Chưa'))sd(api,'lam',null,'Đã báo sếp là bạn làm xong.')(b)}});
    /* menu: bấm một mục là đóng menu trước, tiêu điểm về nút ba chấm (hộp hỏi mở sau đó đóng lại thì tiêu điểm còn chỗ về); bấm ra ngoài hay Tab ra ngoài cũng đóng */
    $('#v-menu').addEventListener('click',ev=>{if(ev.target.closest('a,button'))dongMenu(true)});
    $('#v-menu').addEventListener('focusout',ev=>{if(M.menu&&ev.relatedTarget&&ev.relatedTarget!==M.menu&&!$('#v-menu').contains(ev.relatedTarget))dongMenu()});
    M.ngoai=ev=>{if(M.menu&&!ev.target.closest('#v-menu,[data-lam=v-menu]'))dongMenu()};document.addEventListener('click',M.ngoai);
    /* bàn phím, ở pha bắt để chạy trước Esc của vỏ (về trang chính): Esc đóng menu rồi mới tới ngăn; lên xuống đi giữa các thẻ đang thấy, Enter mở ngăn;
       trái phải đổi tab; lên xuống trong menu đi giữa các mục */
    M.phim=ev=>{if(document.querySelector('dialog[open]'))return;const a=document.activeElement,k=ev.key,len=k==='ArrowUp'||k==='ArrowLeft'?-1:1;
      if(k==='Escape'){if(M.menu){ev.preventDefault();dongMenu(true)}else if(M.ngan){ev.preventDefault();dongNgan()}return}
      if(!a||!goc.contains(a))return;const di=ds=>{const o=ds[ds.indexOf(a)+len];if(o){ev.preventDefault();o.focus()}return o};
      if(a.classList.contains('m-v-mo')){if(k==='Enter'){ev.preventDefault();moNgan(a.dataset.k,a)}
        else if(k==='ArrowDown'||k==='ArrowUp')di([].filter.call(goc.querySelectorAll('#v-than .m-v-mo'),n=>n.offsetParent))}
      else if(a.getAttribute('role')==='tab'){if(k==='ArrowRight'||k==='ArrowLeft'){const o=di([].slice.call(goc.querySelectorAll('#v-tab [role=tab]')));if(o)chonTab(o.dataset.k)}}
      else if($('#v-menu').contains(a)&&(k==='ArrowDown'||k==='ArrowUp'))di([].slice.call($('#v-menu').children))};
    document.addEventListener('keydown',M.phim,true);
    /* mở Xem trước lần đầu là báo đã xem (mỗi file một lần) */
    goc.addEventListener('toggle',ev=>{const d=ev.target;if(!d.dataset||!d.dataset.ma)return;M.mo[d.open?'add':'delete'](d.dataset.ma);if(!d.open)return;const x=(((api.ban().sep_day||{}).nhan)||[]).find(y=>y.ma===d.dataset.ma);
      if(x&&!x.da_xem&&!M.da.has(x.ma)){M.da.add(x.ma);api.lam('sep-day',{lenh:'xem',goc:x.ma})}},true);
    M.bo=api.nghe(ve);
  },
  unmount(){document.body.classList.remove('bao-goc');this.bo&&this.bo();document.removeEventListener('keydown',this.phim,true);document.removeEventListener('click',this.ngoai)}
});
