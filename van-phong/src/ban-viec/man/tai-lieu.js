/* ================= man/tai-lieu.js: Tài liệu của tôi (B87) =================
   Mọi file bạn đã bỏ vào Drive, mỗi file một dòng gọn với các bước dạng chip: Đã lên Drive → Công ty đã nhận → Vào mục lục → Đặt tên, xếp loại →
   Tìm được, kèm lý do đang chờ và chữ, nút duyệt (B59: Đã duyệt, Gửi sếp duyệt, Sửa và gửi lại). Hai thẻ: Đang xử lý, Lịch sử (nhóm theo ngày,
   rồi theo lần gửi, gập sẵn; lọc, tìm theo tên, chia trang). Trang chính chỉ còn một dòng tóm tắt lần gửi gần nhất (HM.td.lan, HM.td.dong).
   Số liệu từ /api/state: tram.theo_doi (Bàn Việc đọc tệp công ty ghi riêng cho bạn, tram/theo_doi.py; null khi chưa có) và tram.up_drive (B57:
   file bỏ qua Bàn Việc, chặng drive / nhan / tim / mat). Nút Kéo ngay gọi cổng keo-ngay: hai phút một lần. Tên file là dữ liệu: luôn qua HM.esc. */
const TE=HM.esc,TD={goc:null,bo:null,the:'dang',loc:'',loai:'',q:'',trang:0,mo:new Set(),cho:null,bam:0};
const tdGio=s=>{if(!s)return'';const d=new Date(s*1000),p=n=>String(n).padStart(2,'0');return p(d.getHours())+':'+p(d.getMinutes())};
const tdNgay=s=>{const d=new Date(s*1000),p=n=>String(n).padStart(2,'0'),h=new Date();h.setHours(0,0,0,0);const k=Math.round((h-new Date(d).setHours(0,0,0,0))/864e5);
  return k===0?'Hôm nay':k===1?'Hôm qua':p(d.getDate())+'/'+p(d.getMonth()+1)+'/'+d.getFullYear()};
const tdDauNgay=()=>{const d=new Date();d.setHours(0,0,0,0);return d.getTime()/1000};
const TD_TT={drive:'Chờ công ty lấy',nhan:'Công ty đã nhận',ml:'Đã vào mục lục',ten:'Đã đặt tên',tim:'Tìm được',cho_duyet:'Chờ duyệt',chan:'Không đọc',bo:'Không vào mục lục',loi:'Cần đặt tên tay',mat:'Đã rời Drive',nhap:'Bản nháp'};
const TD_LOP={tim:'bv-tot',cho_duyet:'bv-canh',chan:'bv-loi',loi:'bv-loi',mat:'bv-canh',bo:'bv-phu',nhap:'bv-phu'};
const TD_BUOC=['Đã lên Drive','Công ty đã nhận','Vào mục lục','Đặt tên, xếp loại','Tìm được'];
const TD_DANG=['drive','nhan','ml','ten'],TD_DUNG=['cho_duyet','chan','bo','loi','mat','nhap'];
const TD_LOC=[['','Tất cả',()=>true],['cho','Đang chờ',x=>TD_DANG.indexOf(x.tt)>=0||x.tt==='cho_duyet'],['loi','Lỗi',x=>['loi','chan','mat'].indexOf(x.tt)>=0],['duyet','Chờ duyệt',x=>x.tt==='cho_duyet']];
const TD_TRANG=40,TD_GAP=300;      /* 40 file một trang; hai file công ty thấy cách nhau dưới 5 phút là cùng một lần gửi */
HM.td={
  lay:t=>(t&&t.theo_doi&&Array.isArray(t.theo_doi.tep))?t.theo_doi:null,
  /* mọi file, mới nhất trước: file công ty ghi trong theo_doi, cộng file bỏ qua Bàn Việc mà công ty chưa ghi (chặng B57). Mỗi dòng
     {ten, tt, ly, buoc (0..5 bước đã xong của TD_BUOC), luc, ma (mã Drive), ten_moi, loai, gio: [lúc của từng bước]} */
  dong(t){t=t||{};const td=HM.td.lay(t),k=(td&&td.keo)||{},ds=[],co=new Set(),ma=new Set();
    ((td&&td.tep)||[]).forEach(x=>{const b=Math.min(5,(+x.buoc||0)+1);co.add(x.ten);if(x.ma)ma.add(x.ma);
      ds.push({ten:x.ten,tt:x.tt,ly:x.ly||'',buoc:b,luc:+x.luc||0,ma:x.ma||'',ten_moi:x.ten_moi||'',loai:x.loai||'',gio:[0,x.luc,x.ml_luc,x.ten_luc,0]})});
    (t.up_drive||[]).forEach(x=>{if(!x||x.tt!=='xong'||!x.chang||co.has(x.ten)||x.tep&&ma.has(x.tep))return;co.add(x.ten);
      const b={drive:1,nhan:2,tim:5,mat:1}[x.chang]||1,tt=x.chang==='tim'?'tim':x.chang==='nhan'?'nhan':x.chang==='mat'?'mat':'drive';
      ds.push({ten:x.ten,tt,ly:(x.cau||'')+(tt==='drive'&&k.toi?' Lượt lấy kế tiếp khoảng '+tdGio(k.toi)+'.':''),buoc:b,luc:+x.luc||0,ma:x.tep||'',ten_moi:'',loai:'',gio:[x.luc,0,0,0,0]})});
    return ds.sort((a,b)=>b.luc-a.luc)},
  /* thẻ Tài liệu công ty ở màn Quản lý: số tệp theo loại công ty đã xếp, nhiều trước, "Khác" cuối. [[loại, số]] */
  loai(ds){const n={};(ds||[]).forEach(x=>{if(x.loai)n[x.loai]=(n[x.loai]||0)+1});
    return Object.keys(n).map(k=>[k,n[k]]).sort((a,b)=>(a[0]==='Khác')-(b[0]==='Khác')||b[1]-a[1]||(a[0]<b[0]?-1:1))},
  /* nhóm theo lần gửi: các file liền nhau (mới nhất trước) cách nhau dưới TD_GAP giây */
  lanGui(ds){const ra=[];ds.forEach(x=>{const g=ra[ra.length-1];if(g&&g.dau-x.luc<=TD_GAP&&tdNgay(g.dau)===tdNgay(x.luc)){g.ds.push(x);g.dau=x.luc}else ra.push({dau:x.luc,cuoi:x.luc,ds:[x]})});
    return ra.map(g=>Object.assign(g,{khoa:Math.round(g.dau),n:g.ds.length,tim:g.ds.filter(x=>x.tt==='tim').length,
      xong:g.ds.every(x=>TD_DANG.indexOf(x.tt)<0),phan:g.ds.reduce((s,x)=>s+(TD_DUNG.indexOf(x.tt)>=0?5:x.buoc),0)/(5*g.ds.length)}))},
  tomLan:g=>'Lần gửi '+tdGio(g.dau)+': '+g.n+' tệp · '+(g.xong?g.tim+' tìm được'+(g.tim===g.n?' ✓':', '+(g.n-g.tim)+' dừng ở bước khác'):g.tim+' tìm được, '+(g.n-g.tim)+' đang xử lý'),
  /* lần gửi gần nhất cho thẻ Bỏ file ở trang chính; null khi chưa có, hay đã xong, đã xem và quá 10 phút (thu gọn) */
  lan(t){const g=HM.td.lanGui(HM.td.dong(t))[0];if(!g)return null;const now=Date.now()/1000;
    if(g.xong){const k='bv-td-xong',v=String(HM.nho.doc(k)||'').split(':');let tu=+v[1]||0;if(+v[0]!==g.khoa){tu=now;HM.nho.ghi(k,g.khoa+':'+Math.round(now))}
      if(+(HM.nho.doc('bv-td-xem')||0)>=g.dau&&now-tu>600)return null}
    return g},
  dem(ds){const tu=tdDauNgay(),h=ds.filter(x=>x.luc>=tu);
    return{n:h.length,tim:h.filter(x=>x.tt==='tim').length,dang:h.filter(x=>TD_DANG.indexOf(x.tt)>=0).length,duyet:h.filter(x=>x.tt==='cho_duyet').length}},
  tom(td,ds){const k=td.keo||{},d=HM.td.dem(ds);
    return(k.dang?'Công ty đang lấy file từ Drive.':(k.lan?'Công ty lấy file từ Drive lần cuối lúc '+tdGio(k.lan)+'.':'Công ty chưa lấy file từ Drive hôm nay.'))
      +(k.dang?'':k.toi?' Lần tới khoảng '+tdGio(k.toi)+'.':' Lần tới: sắp tới.')
      +' Hôm nay đã nhận '+d.n+' tệp của bạn'+(d.n?': '+d.tim+' tìm được, '+d.dang+' đang xử lý, '+d.duyet+' chờ duyệt.':'.')},
  batDau(){TD.cho={tu:Date.now()/1000};HM.nho.ghi('bv-td-cho',String(Math.round(TD.cho.tu)))},
  /* thẻ Bỏ file ở trang chính: chờ công ty nhận (vòng quay), quá 10 phút chưa thấy gì, hay một dòng tóm tắt lần gửi gần nhất kèm Xem lịch sử */
  the(t){if(!TD.cho){const g=+(HM.nho.doc('bv-td-cho')||0);if(g&&Date.now()/1000-g<1800)TD.cho={tu:g}}
    const td=HM.td.lay(t),c=TD.cho,g=HM.td.lan(t),ls='<a class="bv-lien" href="#/man/tai-lieu-cua-toi/lich-su">Xem lịch sử</a>';
    if(td&&td.keo&&!td.keo.duoc)return'<p class="bv-canh m-td-the">'+TE(td.keo.ly)+'</p>';
    if(c&&!(g&&g.cuoi>=c.tu-60)){const bay=Date.now()/1000-c.tu;
      return bay>600?'<p class="bv-canh m-td-the">Chưa thấy tệp mới. Kiểm bạn đã kéo vào đúng thư mục 1_DangLam của Drive chưa. '+ls+'</p>'
        :'<p class="m-td-the m-td-cho"><i class="m-td-quay" aria-hidden="true"></i>Đang chờ công ty nhận tệp mới…</p>'}
    if(c){TD.cho=null;HM.nho.ghi('bv-td-cho','')}
    if(!g)return'';
    return'<div class="m-td-lan"><p class="m-td-the'+(g.xong&&g.tim===g.n?' bv-tot':'')+'">'+TE(HM.td.tomLan(g))+' '+ls+'</p>'
      +(g.xong?'':'<div class="m-chinh-tt" role="progressbar" aria-label="Công ty đang xử lý lần gửi này" aria-valuenow="'+Math.round(g.phan*100)+'"><i style="width:'+Math.round(g.phan*100)+'%"></i></div>')+'</div>'},
  xem(){HM.nho.ghi('bv-td-xem',String(Math.round(Date.now()/1000)));TD.cho=null;HM.nho.ghi('bv-td-cho','')}
};
/* các bước của một file, dạng chip: xong (✓), đang ở bước kế (viền đậm), chưa tới; file dừng giữa đường thì không có bước "đang" */
function tdBuoc(x){const b=x.buoc,dung=TD_DUNG.indexOf(x.tt)>=0;
  return'<ol class="m-td-buoc" aria-label="Các bước">'+TD_BUOC.map((ten,i)=>{const so=i+1,lop=so<=b?'xong':(so===b+1&&!dung?'dang':''),g=x.gio[i];
    return'<li class="'+lop+'">'+(so<=b?'<span aria-hidden="true">✓ </span>':'')+TE(ten+(g&&so<=b?' '+tdGio(g):''))+(lop==='xong'?'<span class="vh"> (xong)</span>':'')+'</li>'}).join('')+'</ol>'}
function tdDong(x,t){const lop=TD_LOP[x.tt]||'',moi=x.ten_moi&&x.ten_moi!==x.ten&&x.ten_moi!==x.ten.replace(/[.][^.]+$/,''),ten=moi?'Tên mới: '+x.ten_moi+(x.loai?' · '+x.loai:''):x.loai||'';
  const f=x.ma&&HM.bv.tep(t).find(y=>y.ma===x.ma),d=f?HM.bv.dvHtml(f,t):{chu:'',nut:''};
  return'<li class="m-td-dong"><div class="m-td-ten"><b>'+TE(x.ten)+'</b>'+(ten?'<small>'+TE(ten)+'</small>':'')+'</div>'
    +'<span class="m-td-tt '+lop+'">'+TE(TD_TT[x.tt]||x.tt)+'</span>'+tdBuoc(x)
    +(x.ly&&x.tt!=='tim'?'<p class="m-td-ly">'+TE(x.ly)+'</p>':'')+(d.chu||d.nut?'<p class="m-td-dv">'+d.chu+d.nut+'</p>':'')+'</li>'}
/* khung dựng một lần lúc mở (ô tìm đang gõ không bị vẽ lại); tdVe chỉ ghi các vùng đổi */
const TD_KHUNG='<div class="bv-cot m-td"><section class="dna-the m-td-tom" id="td-tom" aria-live="polite"></section>'
  +'<div class="bv-hang m-td-thanh" role="tablist" aria-label="Xem"><button type="button" class="dna-chip" role="tab" id="td-t-dang" data-lam="td-the" data-the="dang"></button>'
  +'<button type="button" class="dna-chip" role="tab" id="td-t-ls" data-lam="td-the" data-the="ls">Lịch sử</button></div>'
  +'<div class="bv-hang m-td-loc" id="td-loc"><div class="bv-hang" role="group" aria-label="Lọc">'+TD_LOC.map(l=>'<button type="button" class="dna-chip" data-lam="td-loc" data-loc="'+l[0]+'">'+l[1]+'</button>').join('')+'</div>'
  +'<input class="bv-o m-td-q" id="td-q" type="search" autocomplete="off" maxlength="120" aria-label="Tìm theo tên file" placeholder="Tìm theo tên file" data-go><span id="td-loai"></span></div>'
  +'<div id="td-ds"></div></div>';
function tdVe(){const g=TD.goc;if(!g)return;const t=HM.api.ban()||{},td=HM.td.lay(t),k=(td&&td.keo)||{},ds=HM.td.dong(t),$=i=>g.querySelector('#'+i);
  const now=Date.now()/1000,con=Math.max(0,Math.round((k.cach||120)-(now-Math.max(k.xin||0,TD.bam)))),dang=ds.filter(x=>TD_DANG.indexOf(x.tt)>=0);
  HM.dat($('td-tom'),!td?'<p class="bv-phu">Chưa có tin từ công ty về file của bạn. Bạn vừa bỏ file thì chờ vài phút.</p>'
    :!k.duoc?'<p class="bv-canh">'+TE(k.ly||'Công ty chưa lấy file từ Drive của bạn.')+'</p>'
    :'<p>'+TE(HM.td.tom(td,ds))+'</p>'+(k.lich?'<p class="bv-phu m-td-lich">Lịch lấy file: '+TE(k.lich)+'</p>':'')+'<div class="bv-hang"><button type="button" class="dna-nut hm-nut-chinh" data-lam="td-keo"'+(con||k.dang?' disabled':'')+'>Kéo ngay</button>'
      +'<span class="bv-phu">'+(k.dang?'Đang lấy, chờ chút.':con?'Bấm lại được sau '+con+' giây.':'Nhờ công ty lấy file của bạn ngay, không chờ tới lượt.')+'</span></div>');
  $('td-t-dang').textContent='Đang xử lý ('+dang.length+')';
  [['td-t-dang','dang'],['td-t-ls','ls']].forEach(([i,v])=>$(i).setAttribute('aria-selected',String(TD.the===v)));
  $('td-loc').hidden=TD.the!=='ls';g.querySelectorAll('[data-lam=td-loc]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.loc===TD.loc)));
  if(TD.the==='dang')return HM.dat($('td-ds'),dang.length?'<ul class="m-td-ds" aria-label="File đang xử lý, mới nhất trước">'+dang.map(x=>tdDong(x,t)).join('')+'</ul>'
    :'<p class="bv-phu">Không có file nào đang xử lý. '+(ds.length?'Xem các lần gửi trước ở thẻ Lịch sử.':'Bỏ file vào thư mục 1_DangLam trên Drive là công ty tự lấy.')+'</p>');
  HM.dat($('td-loai'),TD.loai?'<button type="button" class="dna-chip" data-lam="td-bo-loai" aria-pressed="true">'+TE(TD.loai)+' ✕<span class="vh"> bỏ lọc loại</span></button>':'');
  const loc=(TD_LOC.find(l=>l[0]===TD.loc)||TD_LOC[0])[2],q=TD.q.trim(),hop=ds.filter(x=>loc(x)&&(!TD.loai||x.loai===TD.loai)&&(!q||HM.bv.khop(q,x.ten)||x.ten_moi&&HM.bv.khop(q,x.ten_moi)));
  const so=Math.max(1,Math.ceil(hop.length/TD_TRANG));TD.trang=Math.min(TD.trang,so-1);
  const lan=HM.td.lanGui(hop.slice(TD.trang*TD_TRANG,(TD.trang+1)*TD_TRANG)),ngay=[];
  lan.forEach(l=>{const n=tdNgay(l.dau),c=ngay[ngay.length-1];if(c&&c.ten===n)c.lan.push(l);else ngay.push({ten:n,lan:[l]})});
  HM.dat($('td-ds'),!hop.length?'<p class="bv-phu">'+(ds.length?'Không có file nào khớp. Gõ ít chữ hơn hay bỏ lọc loại để xem hết.':'Công ty chưa nhận file nào của bạn. Về trang chính, bấm Bỏ file vào Drive rồi chọn file; vài phút sau file hiện ở đây.')+'</p>'
    :ngay.map(n=>'<h3 class="dna-nhan m-td-ngay">'+TE(n.ten)+'</h3>'+n.lan.map(l=>{const mo=TD.mo.has(l.khoa)||!!q;
      return'<details class="m-td-lg" data-khoa="'+l.khoa+'"'+(mo?' open':'')+'><summary>'+TE(HM.td.tomLan(l))+'</summary><ul class="m-td-ds">'+l.ds.map(x=>tdDong(x,t)).join('')+'</ul></details>'}).join('')).join('')
    +(so>1?'<div class="bv-hang m-td-trang"><button type="button" class="dna-nut" data-lam="td-trang" data-b="-1"'+(TD.trang?'':' disabled')+'>Trang trước</button><span>Trang '+(TD.trang+1)+' / '+so
      +'</span><button type="button" class="dna-nut" data-lam="td-trang" data-b="1"'+(TD.trang<so-1?'':' disabled')+'>Trang sau</button></div>':''))}
/* tham: lich-su, loai:<loại> (lọc một loại), tim:<chữ> (tìm theo tên); hai cái sau từ thẻ Tài liệu công ty ở màn Quản lý */
const tdTham=p=>{p=String(p||'');const l=/^loai:/.test(p),q=/^tim:/.test(p);TD.loai=l?p.slice(5):'';if(q)TD.q=p.slice(4);
  TD.the=p==='lich-su'||l||q?'ls':'dang';TD.trang=0;const o=TD.goc&&TD.goc.querySelector('#td-q');if(o)o.value=TD.q};
HM.dangKy({ten:'tai-lieu-cua-toi',nhan:'Tài liệu của tôi',them:true,thu:4,
  mount(goc,api,dh,tham){TD.goc=goc;tdTham(tham);if(!tham&&!HM.td.dong(api.ban()).some(x=>TD_DANG.indexOf(x.tt)>=0))TD.the='ls';HM.td.xem();
    goc.innerHTML=TD_KHUNG;goc.querySelector('#td-q').value=TD.q;tdVe();this.bo=api.nghe(tdVe);TD.hen=setInterval(tdVe,1000);
    goc.addEventListener('toggle',e=>{const d=e.target;if(d.classList&&d.classList.contains('m-td-lg')){const k=+d.dataset.khoa;if(d.open)TD.mo.add(k);else TD.mo.delete(k)}},true);
    goc.addEventListener('input',e=>{if(e.target.id==='td-q'){TD.q=e.target.value;TD.trang=0;tdVe()}});
    HM.bam(goc,{'td-keo':async b=>{const j=await HM.lam(b,'keo-ngay',{});if(!j)return;
        const cach=(((api.ban()||{}).theo_doi||{}).keo||{}).cach||120;
        if(j.con){TD.bam=Date.now()/1000-cach+j.con;HM.bao('Vừa nhờ rồi. Bấm lại được sau '+j.con+' giây.','cho')}
        else{TD.bam=Date.now()/1000;HM.bao('Đã nhờ công ty lấy file ngay. Chờ chừng một phút.')}tdVe()},
      'td-the':b=>{TD.the=b.dataset.the;TD.trang=0;tdVe()},
      'td-loc':b=>{TD.loc=b.dataset.loc;TD.trang=0;tdVe()},
      'td-bo-loai':()=>{TD.loai='';TD.trang=0;tdVe()},
      'td-trang':b=>{TD.trang+=+b.dataset.b;tdVe();const d=goc.querySelector('#td-ds');if(d)d.scrollIntoView({block:'start'})},
      'dv-gui':async b=>{if(await HM.bv.lamDv(b,api))tdVe()},      /* B59: nút duyệt chuyển từ trang chính sang đây, cùng một hàm */
      'dv-sua':b=>HM.bv.lamDv(b,api)})},
  doi(tham){tdTham(tham);tdVe()},
  unmount(){this.bo&&this.bo();clearInterval(TD.hen);TD.goc=null;TD.q='';TD.loai=''}});
