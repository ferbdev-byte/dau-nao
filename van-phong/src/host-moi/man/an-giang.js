/* ================= host-moi/man/an-giang.js: màn An Giang (B38-3 nhóm B) =================
   Gửi email và chốt hợp đồng với 105 xã, phường, đặc khu của tỉnh. Máy chủ giữ sổ (s.an_giang), màn sửa bằng lệnh ag_sua.
   Danh sách gốc (tên, email, sáp nhập) và bản đồ rút gọn nằm trong /an-giang.json; màn chỉ vẽ đường SVG có sẵn.
   Phân loại (pl) và đề xuất (dx) do máy chủ tính; màn chỉ hiện, lọc, và giao đề xuất cho bàn phụ trách. Logic chép từ js/an-giang.js. */
(()=>{
  const NHAN_RONG=1000;   /* khung nhìn hẹp hơn chừng này (đơn vị bản đồ, cả tỉnh là 2000) thì hiện tên xã */
  const LOC=[['tat','Tất cả'],['cho','Chưa gửi'],['gui','Đã gửi'],['chot','Đã chốt'],['thieu','Thiếu email']];
  const MUC={cho:'Chưa gửi',gui:'Đã gửi email',chot:'Đã chốt hợp đồng'};
  const THAY={gui:t=>t.gui?'đánh dấu đã gửi email':'bỏ đánh dấu đã gửi',hop_dong:t=>t.hop_dong?'chốt hợp đồng':'huỷ chốt hợp đồng',dt:()=>'sửa số điện thoại',email:()=>'sửa email',ghi:()=>'sửa ghi chú',
    lien_he:()=>'ghi lần liên hệ',hen:t=>t.hen?'hẹn ngày '+t.hen.split('-').reverse().join('/'):'bỏ hẹn',tu_choi:t=>t.tu_choi?'đánh dấu xã từ chối':'bỏ dấu từ chối'};
  const E=HM.esc,chuan=s=>String(s||'').normalize('NFD').replace(/[̀-ͯ]/g,'').replace(/đ/gi,'d').toLowerCase();
  let nen=null;                       /* /an-giang.json: tải một lần, giữ qua các lần mở màn */
  let w=null,api=null,bo=null,A=null;
  const moi=()=>({loc:'tat',tim:'',chon:'',tam:{},vb:null,keo:null,anh:{},nhan:{},khung:0,key:''});
  const lay=u=>api.layTep?api.layTep(u):fetch(u).then(r=>{if(!r.ok)throw new Error('mã '+r.status);return r.json()});
  const DL=()=>{const s=api&&api.trang();return s&&s.an_giang||null};
  const xa=ma=>((nen&&nen.xa)||[]).find(x=>x.ma===ma);
  function tt(ma){const d=DL(),t=Object.assign({},(d&&d.tt&&d.tt[ma])||{}),m=A.tam[ma];
    if(m){if(t.luc&&t.luc>=m.luc)delete A.tam[ma];else Object.assign(t,m.thay)}return t}
  const muc=x=>{const t=tt(x.ma);return t.hop_dong?'chot':t.gui?'gui':'cho'};
  const pl=ma=>{const d=DL(),t=tt(ma);return A.tam[ma]||t.cho?null:(d&&d.pl&&d.pl[ma])||null};     /* đang chờ máy chủ ghi: phân loại cũ không còn đúng */
  const dxLoc=()=>{const d=DL();return A.loc.indexOf('dx-')===0?((d&&d.dx)||[]).find(z=>'dx-'+z.ma===A.loc)||null:null};
  const email=x=>(tt(x.ma).email||'').trim()||(x.email||[]).join(', ');
  function khop(x,loc,tim){const m=muc(x);
    if(loc.indexOf('dx-')===0){const z=dxLoc();if(!z||z.xa.indexOf(x.ma)<0)return false}
    if(loc==='cho'&&m!=='cho'||loc==='gui'&&m!=='gui'||loc==='chot'&&m!=='chot'||loc==='thieu'&&email(x))return false;
    const q=chuan(tim==null?A.tim:tim).trim();return!q||chuan(x.ten+' '+email(x)+' '+(x.sap_nhap||'')+' '+(tt(x.ma).ghi||'')).indexOf(q)>=0}
  const bao=(c,loi)=>{if(!w)return;const k=w.querySelector('.ag-kq');k.textContent=c;k.classList.toggle('loi',!!loi)};
  /* ---- khung màn: dựng một lần khi đã có file nền ---- */
  function dung(){
    const k=nen.khung||[2000,1600],rg=nen.rach_gia;A.vb=[0,0,k[0],k[1]];
    w.innerHTML='<header class="ag-dau"><p class="ag-loc" role="group" aria-label="Lọc theo trạng thái"></p>'
      +'<form class="ag-tim" role="search"><label class="hm-o"><span class="vh">Tìm xã</span><input type="search" maxlength="80" placeholder="Tên xã, phường, email, ghi chú"></label></form>'
      +'<small class="ag-cu" aria-live="polite"></small><button type="button" class="dna-nut" data-ag-csv>'+HM.icon('in')+'Xuất CSV</button></header>'
      +'<div class="ag-noi-o"></div><section class="ag-dx" aria-label="Máy chủ đề xuất"></section>'
      +'<div class="ag-than"><figure class="ag-bd dna-the"><svg viewBox="0 0 '+k[0]+' '+k[1]+'" role="img" aria-label="Bản đồ các xã, phường, đặc khu tỉnh An Giang"><g class="ag-nen" aria-hidden="true"></g>'
      +nen.xa.filter(x=>x.d).map(x=>'<path data-ag-ma="'+E(x.ma)+'" d="'+E(x.d)+'"><title>'+E(x.ten)+'</title></path>').join('')
      +(rg?'<g class="ag-rg" aria-hidden="true"><circle cx="'+rg[0]+'" cy="'+rg[1]+'" r="9"/><text x="'+(rg[0]+14)+'" y="'+(rg[1]+5)+'">Rạch Giá</text></g>':'')+'</svg>'
      +'<div class="ag-zoom"><button type="button" class="dna-nut" data-ag-z="1" aria-label="Phóng to">+</button><button type="button" class="dna-nut" data-ag-z="-1" aria-label="Thu nhỏ">−</button><button type="button" class="dna-nut" data-ag-z="0" aria-label="Xem cả tỉnh">⤢</button></div>'
      +'<div class="ag-nhan-lop" aria-hidden="true"></div><small class="ag-osm">© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a></small>'
      +'<figcaption class="ag-chu"><span class="cho">Chưa gửi</span><span class="gui">Đã gửi email</span><span class="chot">Đã chốt hợp đồng</span></figcaption></figure>'
      +'<div class="ag-ben"><div class="ag-ct" aria-live="polite"></div><ul class="ag-ds" aria-label="Danh sách xã"></ul></div></div>'
      +'<p class="ag-kq" role="status" aria-live="polite"></p>'
      +'<details class="ag-ls dna-the"><summary class="dna-nhan">Ai vừa sửa gì</summary><ol></ol></details>'
      +'<details class="ag-ls ag-q dna-the"><summary class="dna-nhan">Bàn được dùng An Giang</summary><p class="hm-mo">Chưa cho thì bàn đó không thấy trang. Chỉ xem: thấy mà không sửa được gì.</p><ul></ul></details>';
    const svg=w.querySelector('.ag-bd svg');     /* không lấy svg đầu tiên: biểu tượng nút Xuất CSV đứng trước bản đồ */
    if(window.ResizeObserver){A.ro=new ResizeObserver(()=>vb());A.ro.observe(svg)}
    w.addEventListener('click',bam);
      w.addEventListener('keydown',e=>{if(e.key==='Escape'&&/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)){e.preventDefault();e.target.blur()}});   /* Esc trong ô nhập chỉ rời ô, không đóng màn mất chữ đang gõ */
    w.addEventListener('change',e=>{const f=e.target.closest('[data-ag-f]');if(f&&f.type==='checkbox'&&A.chon){luu(A.chon,{[f.dataset.agF]:f.checked});return}
      const q=e.target.closest('[data-ag-q]');if(q)quyen(q.dataset.agQ,q.value,q)});
    w.addEventListener('submit',e=>{e.preventDefault();const f=e.target.closest('[data-ag-noi]');if(f)noiCu(f)});
    w.querySelector('.ag-tim input').addEventListener('input',e=>{A.tim=e.target.value;ve(true)});
    /* kéo để dời, lăn chuột để phóng: đổi viewBox của bản đồ */
    svg.addEventListener('wheel',e=>{e.preventDefault();const r=svg.getBoundingClientRect(),v=A.vb,px=v[0]+(e.clientX-r.left)/r.width*v[2],py=v[1]+(e.clientY-r.top)/r.height*v[3],s=e.deltaY<0?.8:1.25,
      W=Math.max(120,Math.min(k[0]*1.2,v[2]*s)),H=W*v[3]/v[2];A.vb=[px-(px-v[0])*W/v[2],py-(py-v[1])*H/v[3],W,H];vb()},{passive:false});
    svg.addEventListener('pointerdown',e=>{A.keo={x:e.clientX,y:e.clientY,vb:A.vb.slice(),di:false}});
    svg.addEventListener('pointermove',e=>{const g=A.keo;if(!g)return;const dx=e.clientX-g.x,dy=e.clientY-g.y;if(!g.di&&Math.abs(dx)+Math.abs(dy)<6)return;
      if(!g.di){g.di=true;try{svg.setPointerCapture(e.pointerId)}catch(x){}}const r=svg.getBoundingClientRect();A.vb=[g.vb[0]-dx/r.width*g.vb[2],g.vb[1]-dy/r.height*g.vb[3],g.vb[2],g.vb[3]];vb()});
    const tha=()=>{setTimeout(()=>{if(A)A.keo=null},0)};svg.addEventListener('pointerup',tha);svg.addEventListener('pointercancel',tha);
  }
  function bam(e){const t=e.target;let b;
    if((b=t.closest('[data-ag-loc]'))){A.loc=b.dataset.agLoc;return ve(true)}
    if((b=t.closest('[data-ag-dx]'))){A.loc=A.loc==='dx-'+b.dataset.agDx?'tat':'dx-'+b.dataset.agDx;return ve(true)}
    if((b=t.closest('[data-ag-giao]')))return giao(b.dataset.agGiao,b);
    if(t.closest('[data-ag-hn]')&&A.chon)return luu(A.chon,{lien_he:new Date().toLocaleDateString('sv-SE')});
    if((b=t.closest('[data-ag-mo]')))return lam({do:'doc_mo',id:+b.dataset.agMo},'Đã mở.');
    if(t.closest('[data-ag-noi-mo]')){const o=w.querySelector('.ag-noi-o');if(!o.firstChild){o.innerHTML=noiO();o.querySelector('input').focus()}return}
    if(t.closest('[data-ag-noi-dong]')){w.querySelector('.ag-noi-o').innerHTML='';return}
    if((b=t.closest('[data-ag-z]'))){const v=+b.dataset.agZ;if(!v)nhin();else nhin(A.vb[0]+A.vb[2]/2,A.vb[1]+A.vb[3]/2,A.vb[2]*(v>0?.6:1.6));return}
    if(t.closest('[data-ag-csv]'))return csv();
    if(t.closest('[data-ag-dong]')){A.chon='';return ve(true)}
    if(t.closest('[data-ag-luu]'))return luuTay();
    if((b=t.closest('[data-ag-chep]'))){const c=b.dataset.agChep;(navigator.clipboard?navigator.clipboard.writeText(c):Promise.reject()).then(()=>bao('Đã chép '+c),()=>bao('Không chép được, bôi đen rồi Ctrl C.',true));return}
    if((b=t.closest('[data-ag-ma]'))&&!(A.keo&&A.keo.di)){A.chon=A.chon===b.dataset.agMa?'':b.dataset.agMa;ve(true);
      if(A.chon&&b.tagName!=='path'){const x=xa(A.chon);if(x&&x.tam)nhin(x.tam[0],x.tam[1],Math.min(A.vb[2],520))}}}
  function vb(){if(!w)return;const s=w.querySelector('.ag-bd svg');if(!s)return;s.setAttribute('viewBox',A.vb.map(v=>Math.round(v)).join(' '));
    if(!A.khung)A.khung=requestAnimationFrame(()=>{if(!A||!w)return;A.khung=0;try{nenBd();nhanDat()}catch(e){}})}
  /* nền bản đồ: ô ảnh OpenStreetMap đặt đúng chỗ theo phép chiếu của file nền; không có mạng thì chỉ còn các xã */
  function nenBd(){const s=w.querySelector('.ag-bd svg'),g=s&&s.querySelector('.ag-nen'),c=nen&&nen.chieu;if(!g||!c)return;
    const r=s.getBoundingClientRect();if(!r.width||!r.height)return;
    const v=A.vb,dv=Math.max(v[2]/r.width,v[3]/r.height),lon=X=>(X/c.tl+c.x0)/c.k,lat=Y=>c.y1-Y/c.tl,X=a=>(a*c.k-c.x0)*c.tl,Y=b=>(c.y1-b)*c.tl;
    const z=Math.max(8,Math.min(17,Math.round(Math.log2(360*c.tl*c.k/(256*dv)))+((window.devicePixelRatio||1)>1.4?1:0))),n=2**z;
    const tx=a=>Math.floor((a+180)/360*n),ty=b=>{const q=b*Math.PI/180;return Math.floor((1-Math.log(Math.tan(q)+1/Math.cos(q))/Math.PI)/2*n)};
    const lo=x=>x/n*360-180,la=y=>180/Math.PI*Math.atan(Math.sinh(Math.PI-2*Math.PI*y/n));
    const x0=tx(lon(v[0])),x1=tx(lon(v[0]+v[2])),y0=ty(lat(v[1])),y1=ty(lat(v[1]+v[3]));if((x1-x0+1)*(y1-y0+1)>90)return;
    const can={};for(let x=x0;x<=x1;x++)for(let y=y0;y<=y1;y++)can[z+'/'+x+'/'+y]=[x,y];
    Object.keys(A.anh).forEach(k=>{if(!can[k]){A.anh[k].remove();delete A.anh[k]}});
    Object.keys(can).forEach(k=>{if(A.anh[k])return;const [x,y]=can[k],e=document.createElementNS('http://www.w3.org/2000/svg','image'),a=X(lo(x)),b=Y(la(y));
      e.setAttribute('x',a);e.setAttribute('y',b);e.setAttribute('width',X(lo(x+1))-a);e.setAttribute('height',Y(la(y+1))-b);e.setAttribute('preserveAspectRatio','none');
      e.addEventListener('load',()=>{const f=s.closest('.ag-bd');if(f)f.classList.add('nen')});e.addEventListener('error',()=>e.remove());
      e.setAttribute('href','https://tile.openstreetmap.org/'+k+'.png');g.appendChild(e);A.anh[k]=e})}
  /* tên xã trên bản đồ: thẻ nhỏ tên xã và việc nên làm, hiện khi phóng đủ gần (xã đang chọn thì luôn hiện) */
  function nhanDat(){const s=w.querySelector('.ag-bd svg'),lop=w.querySelector('.ag-nhan-lop');if(!lop||!nen)return;
    const m=s.getScreenCTM(),rf=lop.getBoundingClientRect();if(!m||!rf.width)return;const gan=A.vb[2]<=NHAN_RONG,pt=s.createSVGPoint();s.closest('.ag-bd').classList.toggle('gan',gan);
    nen.xa.forEach(x=>{const p=x.nhan||x.tam;if(!p||!x.d)return;let e=A.nhan[x.ma];
      if(!e){e=document.createElement('div');e.className='ag-nhan';lop.appendChild(e);A.nhan[x.ma]=e}
      const q0=pl(x.ma),mu=muc(x),nd='<b>'+E(x.ten.replace(/^(Xã|Phường|Đặc khu)\s+/,''))+'</b><small>'+E(q0&&q0.ten||MUC[mu])+'</small>',l2='ag-nhan '+mu+(A.chon===x.ma?' chon':'');
      if(e.dataset.nd!==nd){e.innerHTML=nd;e.dataset.nd=nd}if(e.className!==l2)e.className=l2;
      pt.x=p[0];pt.y=p[1];const q=pt.matrixTransform(m),a=q.x-rf.left,b=q.y-rf.top,hien=(gan||A.chon===x.ma)&&khop(x,A.loc)&&a>-40&&b>-20&&a<rf.width+40&&b<rf.height+20;
      e.hidden=!hien;if(hien)e.style.transform='translate('+a.toFixed(1)+'px,'+b.toFixed(1)+'px) translate(-50%,-50%)'})}
  function nhin(cx,cy,W){const k=nen.khung||[2000,1600];if(cx==null){A.vb=[0,0,k[0],k[1]];return vb()}A.vb=[cx-W/2,cy-W*k[1]/k[0]/2,W,W*k[1]/k[0]];vb()}
  const ls=d=>{const ds=((d&&d.ls)||[]).slice().sort((a,b)=>b.luc-a.luc).slice(0,30);
    return ds.length?ds.map(x=>'<li><b>'+E(x.ai||'')+'</b> '+E(Object.keys(x.thay||{}).map(f=>THAY[f]&&THAY[f](x.thay)).filter(Boolean).join(', '))+' cho <button type="button" class="ag-lnk" data-ag-ma="'+E(x.ma)+'">'+E(x.ten||x.ma)+'</button><small>'+E(HM.truoc(x.luc))+'</small></li>').join(''):'<li class="hm-rong">Chưa ai sửa gì.</li>'};
  function dx(d){const ds=(d&&d.dx)||[];if(!ds.length)return'';const ten=m=>{const a=xa(m);return a?a.ten:m};
    return'<h3 class="dna-nhan">Máy chủ đề xuất</h3><ol>'+ds.map(x=>{const g=d.giao&&d.giao[x.ma];
      return'<li class="dna-the '+E(x.muc)+'"><button type="button" class="ag-dx-n" data-ag-dx="'+E(x.ma)+'" aria-pressed="'+(A.loc==='dx-'+x.ma)+'"><b>'+E(x.tieu)+'</b><span>'+E(x.goi_y)+'</span></button>'
        +'<p class="ag-dx-x">'+x.xa.slice(0,6).map((m,i,a)=>'<button type="button" class="ag-lnk" data-ag-ma="'+E(m)+'">'+E(ten(m))+'</button>'+(i<a.length-1?',':'')).join(' ')+(x.xa.length>6?' và '+(x.xa.length-6)+' xã khác':'')+'</p>'
        +(d.ban?'<p class="ag-dx-g"><button type="button" class="dna-nut" data-ag-giao="'+E(x.ma)+'">'+(g?'Giao lại cho ':'Giao cho ')+E(d.ban)+'</button>'+(g?'<small>Đã giao '+E(g.ban)+' '+E(HM.truoc(g.luc))+'</small>':'')+'</p>':'')+'</li>'}).join('')+'</ol>'}
  const cu=d=>{const c=d&&d.cu;if(!c)return'';
    return c.bat?(c.loi?'<span class="loi">Không đồng bộ được với app cũ: '+E(c.loi)+'</span> <button type="button" class="ag-lnk" data-ag-noi-mo>Nối lại</button>':'Đồng bộ với app cũ'+(c.luc?' '+E(HM.truoc(c.luc)):''))
      :'Chưa nối app cũ. <button type="button" class="ag-lnk" data-ag-noi-mo>Nối app cũ</button>'};
  /* nối app cũ: người điều hành tự gõ tài khoản app cũ một lần; máy chủ đăng nhập rồi chỉ giữ mã gia hạn. Ô mật khẩu xoá ngay sau khi gửi. */
  const noiO=()=>'<form class="ag-noi dna-the" data-ag-noi><p class="hm-mo">Gõ email và mật khẩu tài khoản đang dùng app An Giang cũ, một lần. Máy chủ đăng nhập rồi chỉ giữ mã gia hạn, không giữ mật khẩu.</p>'
    +'<label class="hm-o"><span>Email</span><input name="email" type="email" autocomplete="username" required></label>'
    +'<label class="hm-o"><span>Mật khẩu</span><input name="mat_khau" type="password" autocomplete="current-password" required></label>'
    +'<p class="ag-nut"><button type="submit" class="dna-nut hm-nut-chinh">Nối</button><button type="button" class="dna-nut" data-ag-noi-dong>Thôi</button></p></form>';
  async function noiCu(f){const b=f.querySelector('[type=submit]'),em=f.elements.email.value.trim(),mk=f.elements.mat_khau.value;b.disabled=true;
    const j=await api.lam({do:'ag_cu_noi',email:em,mat_khau:mk});if(!w)return;f.elements.mat_khau.value='';b.disabled=false;bao(j.error||j.msg,!!j.error);if(!j.error)f.remove()}
  const q=d=>{const ds=(d&&d.quyen)||[];return ds.length?ds.map(x=>'<li><label><span>'+E(x.ban)+'</span>'+(x.cau_hinh?'<b>Xem và sửa (theo cau-hinh.json)</b>'
    :'<select data-ag-q="'+E(x.ban)+'">'+[['','Không dùng'],['xem','Chỉ xem'],['sua','Xem và sửa']].map(([v,t])=>'<option value="'+v+'"'+(x.muc===v?' selected':'')+'>'+t+'</option>').join('')+'</select>')+'</label></li>').join(''):'<li class="hm-rong">Chưa có bàn nào.</li>'};
  async function lam(b,mac,nut){if(nut)nut.disabled=true;const j=await api.lam(b);if(nut)nut.disabled=false;bao(j.error||j.msg||mac,!!j.error);return j}
  const quyen=(ban,m,s)=>lam({do:'ag_quyen',ban,muc:m},'Đã lưu.',s);
  const giao=(loai,n)=>lam({do:'ag_giao',loai},'Đã giao.',n);
  function the(x){const d=DL(),t=tt(x.ma),m=muc(x),p=pl(x.ma),em=email(x),so=[x.km!=null?'cách Rạch Giá khoảng '+x.km+' km (chim bay)':'',x.dan_so?Number(x.dan_so).toLocaleString('vi-VN')+' người':'',x.dtich?x.dtich+' km²':''].filter(Boolean);
    const o=(f,nhan,kieu,dai,goi)=>'<label class="hm-o"><span>'+nhan+'</span>'+(kieu==='ta'?'<textarea data-ag-f="'+f+'" maxlength="'+dai+'" rows="3" placeholder="'+goi+'">'+E(t[f]||'')+'</textarea>':'<input data-ag-f="'+f+'" type="'+kieu+'" maxlength="'+dai+'" value="'+E(t[f]||'')+'" placeholder="'+goi+'">')+'</label>';
    return'<article class="ag-the dna-the '+m+'"><header><h3>'+E(x.ten)+'</h3><span class="dna-chip hm-chip ag-m '+m+'">'+MUC[m]+'</span><button type="button" class="dna-nut" data-ag-dong aria-label="Đóng">'+HM.icon('dong')+'</button></header>'
      +(p&&p.nhom!=='chot'?'<p class="ag-pl '+E(p.nhom)+'"><b>'+E(p.ten)+'.</b> '+E(p.loi)+'</p>':'')
      +(so.length?'<p class="hm-mo">'+E(so.join(', '))+'</p>':'')+(x.sap_nhap?'<p class="hm-mo">Sáp nhập từ: '+E(x.sap_nhap)+'</p>':'')
      +'<p class="ag-em">'+(em?em.split(/[\s,;]+/).filter(Boolean).map(e=>'<a href="mailto:'+E(e)+'">'+E(e)+'</a><button type="button" class="ag-lnk" data-ag-chep="'+E(e)+'">Chép</button>').join(' '):'<span class="thieu">Chưa có email. Ghi vào ô Email bên dưới khi tìm được.</span>')+'</p>'
      +(d&&d.hd&&d.hd[x.ma]?'<p class="ag-em">File hợp đồng trong kho: '+d.hd[x.ma].map(f=>'<button type="button" class="ag-lnk" data-ag-mo="'+(+f.id)+'">'+E(f.ten)+'</button>').join(', ')+'</p>':'')
      +'<div class="ag-hop"><label><input type="checkbox" data-ag-f="gui"'+(t.gui?' checked':'')+'> Đã gửi email</label><label><input type="checkbox" data-ag-f="hop_dong"'+(t.hop_dong?' checked':'')+'> Đã chốt hợp đồng</label><label><input type="checkbox" data-ag-f="tu_choi"'+(t.tu_choi?' checked':'')+'> Xã từ chối</label></div>'
      +'<div class="ag-ngay"><label class="hm-o"><span>Liên hệ lần cuối</span><span class="ag-o-h"><input data-ag-f="lien_he" type="date" value="'+E(t.lien_he||'')+'"><button type="button" class="dna-nut" data-ag-hn>Hôm nay</button></span></label>'
      +'<label class="hm-o"><span>Hẹn liên hệ lại</span><input data-ag-f="hen" type="date" value="'+E(t.hen||'')+'"></label></div>'
      +o('dt','Số điện thoại liên hệ','tel',40,'Ví dụ 0296 3841 234')+o('email','Email (khi danh sách thiếu hay sai)','text',200,'ten@angiang.gov.vn')+o('ghi','Ghi chú','ta',1000,'Ai đã nghe máy, hẹn gì, cần gửi gì')
      +'<p class="ag-nut"><button type="button" class="dna-nut hm-nut-chinh" data-ag-luu>Lưu</button>'+(t.luc?'<small>Sửa lần cuối: '+E(t.ai||'')+', '+E(HM.truoc(t.luc))+(t.cho?' (đang chờ máy chủ ghi)':'')+'</small>':'')+'</p></article>'}
  function ve(ep){
    if(!w||!A)return;const d=DL();
    if(!d){HM.dat(w,HM.ui.rong(api.trang()?'Máy chủ chưa bật trang An Giang (chưa có sổ trong /api/state).':'Đang đọc tình trạng máy chủ…'));A.dung=false;return}
    if(!nen){if(!A.dang){A.dang=true;lay('/an-giang.json').then(j=>{nen=j;if(A)A.dang=false;ve(true)},e=>{if(!A)return;A.dang=false;HM.dat(w,HM.ui.rong('Không tải được bản đồ An Giang ('+(e&&e.message||'lỗi mạng')+'). Mở lại màn để thử lại.'))})}
      if(A.dang)HM.dat(w,HM.ui.rong('Đang tải bản đồ An Giang…'));return}
    if(!A.dung){w.__h=null;dung();A.dung=true;ep=true}
    const ct=w.querySelector('.ag-ct'),dg=document.activeElement,go=dg&&ct.contains(dg)&&dg.dataset&&dg.dataset.agF&&dg.type!=='checkbox';
    if(A.loc.indexOf('dx-')===0&&!dxLoc())A.loc='tat';           /* đề xuất đang lọc đã hết: về tất cả */
    const k=JSON.stringify([d.tt,A.tam,A.loc,A.tim,A.chon,d.ls&&d.ls.length,d.pl,d.dx,d.giao,d.ban,d.hd,d.cu,d.quyen]);if(k===A.key&&!ep)return;A.key=k;
    w.querySelector('.ag-dx').innerHTML=dx(d);w.querySelector('.ag-cu').innerHTML=cu(d);
    const X=nen.xa,dem={};LOC.forEach(([l])=>dem[l]=X.filter(x=>khop(x,l,'')).length);     /* số trên nút lọc: không tính chữ đang tìm */
    w.querySelector('.ag-loc').innerHTML=LOC.map(([l,t])=>'<button type="button" class="dna-chip hm-chip ag-c" data-ag-loc="'+l+'" aria-pressed="'+(A.loc===l)+'">'+t+'<b>'+dem[l]+'</b></button>').join('');
    w.querySelectorAll('.ag-bd path').forEach(p=>{const x=xa(p.dataset.agMa);if(!x)return;const c=muc(x)+(khop(x,A.loc)?'':' mo')+(A.chon===x.ma?' chon':'');if(p.getAttribute('class')!==c)p.setAttribute('class',c)});
    try{nhanDat()}catch(e){}
    const z=dxLoc(),ds=(z?z.xa.map(xa).filter(Boolean):X).filter(x=>khop(x,A.loc));   /* lọc theo đề xuất: giữ thứ tự ưu tiên của máy chủ */
    w.querySelector('.ag-ds').innerHTML=ds.length?ds.map(x=>{const m=muc(x),em=email(x),p=pl(x.ma),phu=p&&p.ngay!=null&&m==='gui'?p.ten+', gửi email '+(p.ngay?p.ngay+' ngày trước':'hôm nay'):em||'Chưa có email';
      return'<li><button type="button" class="ag-h '+m+'" data-ag-ma="'+E(x.ma)+'"'+(A.chon===x.ma?' aria-current="true"':'')+'><i class="dna-cham" aria-hidden="true"></i><span class="nd"><span class="ten">'+E(x.ten)+'</span><span class="phu">'+E(phu)+'</span></span><span class="ag-m '+m+'">'+MUC[m]+'</span></button></li>'}).join('')
      :'<li class="hm-rong">Không có xã nào khớp.</li>';
    if(!go){const x=A.chon&&xa(A.chon);ct.innerHTML=x?the(x):'<p class="hm-mo ag-goi">Bấm một xã trên bản đồ hay trong danh sách để ghi đã gửi email, chốt hợp đồng, số điện thoại và ghi chú.</p>'}
    w.querySelector('.ag-ls ol').innerHTML=ls(d);
    const qu=w.querySelector('.ag-q ul');if(!qu.contains(document.activeElement))qu.innerHTML=q(d);
  }
  async function luu(ma,thay){
    A.tam[ma]={thay:Object.assign({},(A.tam[ma]||{}).thay,thay),luc:Date.now()/1000};ve(true);
    const j=await api.lam({do:'ag_sua',ma,thay});if(!A)return false;
    const loi=j&&(j.loi||j.error);if(loi){delete A.tam[ma];bao(loi,true);ve(true);return false}
    bao('Đã lưu.');return true}
  function luuTay(){const ma=A.chon,t=tt(ma),th={};if(!ma)return;
    w.querySelectorAll('.ag-ct [data-ag-f]').forEach(f=>{if(f.type==='checkbox')return;const v=f.value.trim();if(v!==(t[f.dataset.agF]||'').trim())th[f.dataset.agF]=v});
    if(!Object.keys(th).length){bao('Không có gì thay đổi.');return}if(document.activeElement&&document.activeElement.blur)document.activeElement.blur();luu(ma,th)}
  function csv(){const X=nen.xa.filter(x=>khop(x,A.loc)),c=v=>'"'+String(v==null?'':v).replace(/"/g,'""')+'"',
      h=['Tên','Loại','Email','Đã gửi email','Đã chốt hợp đồng','Số điện thoại','Ghi chú','Liên hệ lần cuối','Hẹn liên hệ lại','Từ chối','Phân loại','Việc nên làm','Cách Rạch Giá (km)','Sửa lần cuối','Người sửa'];
    const ds=X.map(x=>{const t=tt(x.ma),p=pl(x.ma)||{};return[x.ten,x.loai,email(x),t.gui||t.hop_dong?'Có':'Chưa',t.hop_dong?'Có':'Chưa',t.dt||'',t.ghi||'',t.lien_he||'',t.hen||'',t.tu_choi?'Có':'',p.ten||'',p.loi||'',x.km==null?'':x.km,t.luc?new Date(t.luc*1000).toLocaleString('vi-VN'):'',t.ai||'']});
    const b=new Blob(['﻿'+[h].concat(ds).map(r=>r.map(c).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}),a=document.createElement('a');
    a.href=URL.createObjectURL(b);a.download='An Giang '+((LOC.find(l=>l[0]===A.loc)||[])[1]||(dxLoc()||{}).tieu||'')+' '+new Date().toISOString().slice(0,10)+'.csv';document.body.appendChild(a);a.click();setTimeout(()=>{URL.revokeObjectURL(a.href);a.remove()},500)}
  HM.dangKy({ten:'an-giang',nhan:'An Giang',nhom:'Điều hành',tu:'xa phuong hop dong email ban do tinh',
    mount(noi,a,dh,tham){api=a;A=moi();if(tham)A.chon=tham;w=document.createElement('div');w.className='m-an-giang';noi.append(w);bo=api.nghe(()=>ve(false));if(!api.trang())ve(false)},
    unmount(){if(bo)bo();bo=null;if(A){if(A.ro)A.ro.disconnect();if(A.khung)cancelAnimationFrame(A.khung)}A=null;w=null;api=null}
  });
})();
