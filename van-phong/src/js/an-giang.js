/* trang An Giang: gửi email và chốt hợp đồng với 105 xã, phường, đặc khu của tỉnh (đem từ angiang-checker vào máy chủ).
   Máy chủ giữ sổ: trang máy chủ sửa thẳng (lệnh ag_sua), Bàn Việc ghi phiếu cho máy chủ và hiện ngay lần sửa của mình.
   Danh sách gốc (tên, email, sáp nhập) và bản đồ đã rút gọn nằm trong /an-giang.json; trang chỉ vẽ đường SVG có sẵn.
   Phân loại từng xã (pl) và đề xuất (dx) do máy chủ tính; trang chỉ hiện, lọc theo đề xuất, và trên máy chủ thì giao đề xuất cho bàn phụ trách. */
var AG={nen:null,dang:false,dung:'',key:'',loc:'tat',tim:'',chon:'',tam:{},vb:null,keo:null,anh:{},nhan:{},khung:0};
const AG_NHAN_RONG=1000;   /* khung nhìn hẹp hơn chừng này (đơn vị bản đồ, cả tỉnh là 2000) thì hiện tên xã như app cũ */
const AG_LOC=[['tat','Tất cả'],['cho','Chưa gửi'],['gui','Đã gửi'],['chot','Đã chốt'],['thieu','Thiếu email']];
const AG_MUC={cho:'Chưa gửi',gui:'Đã gửi email',chot:'Đã chốt hợp đồng'};
const agChuan=s=>String(s||'').normalize('NFD').replace(/[̀-ͯ]/g,'').replace(/đ/gi,'d').toLowerCase();
function agO(){return $(tramOn?'bag':'ag')}
function agDL(){if(tramOn){const a=LIVE&&LIVE.tram&&LIVE.tram.an_giang;return a&&a.duoc?a:null}return live&&LIVE&&LIVE.an_giang?LIVE.an_giang:null}
function agXa(ma){return((AG.nen&&AG.nen.xa)||[]).find(x=>x.ma===ma)}
function agTT(ma){const d=agDL(),t=Object.assign({},(d&&d.tt&&d.tt[ma])||{}),m=AG.tam[ma];
  if(m){if(t.luc&&t.luc>=m.luc)delete AG.tam[ma];else Object.assign(t,m.thay)}return t}
function agMuc(x){const t=agTT(x.ma);return t.hop_dong?'chot':t.gui?'gui':'cho'}
function agPl(ma){const d=agDL(),t=agTT(ma);return AG.tam[ma]||t.cho?null:(d&&d.pl&&d.pl[ma])||null}   /* đang chờ máy chủ ghi: phân loại cũ không còn đúng */
function agDxLoc(){const d=agDL();return AG.loc.indexOf('dx-')===0?((d&&d.dx)||[]).find(z=>'dx-'+z.ma===AG.loc)||null:null}
function agEmail(x){return(agTT(x.ma).email||'').trim()||(x.email||[]).join(', ')}
function agKhop(x,loc,tim){const m=agMuc(x);
  if(loc.indexOf('dx-')===0){const z=agDxLoc();if(!z||z.xa.indexOf(x.ma)<0)return false}
  if(loc==='cho'&&m!=='cho'||loc==='gui'&&m!=='gui'||loc==='chot'&&m!=='chot'||loc==='thieu'&&agEmail(x))return false;
  const q=agChuan(tim==null?AG.tim:tim).trim();return!q||agChuan(x.ten+' '+agEmail(x)+' '+(x.sap_nhap||'')+' '+(agTT(x.ma).ghi||'')).indexOf(q)>=0}
/* khung trang, dựng một lần khi đã có file nền */
function agDung(o){
  const n=AG.nen,k=n.khung||[2000,1600],rg=n.rach_gia;AG.vb=[0,0,k[0],k[1]];
  o.innerHTML='<div class="ag"><header class="ag-dau"><div class="ag-loc" role="group" aria-label="Lọc theo trạng thái"></div>'
    +'<form class="ag-tim" role="search"><label class="vh" for="'+o.id+'-q">Tìm xã</label><input id="'+o.id+'-q" type="search" maxlength="80" placeholder="Tên xã, phường, email, ghi chú"></form>'
    +'<small class="ag-cu" aria-live="polite"></small><button type="button" class="btn" data-ag-csv>Xuất CSV</button></header><section class="ag-dx" aria-label="Máy chủ đề xuất"></section>'
    +'<div class="ag-than"><figure class="ag-bd"><svg viewBox="0 0 '+k[0]+' '+k[1]+'" role="img" aria-label="Bản đồ các xã, phường, đặc khu tỉnh An Giang"><g class="ag-nen" aria-hidden="true"></g>'
    +n.xa.filter(x=>x.d).map(x=>'<path data-ag-ma="'+esc(x.ma)+'" d="'+esc(x.d)+'"><title>'+esc(x.ten)+'</title></path>').join('')
    +(rg?'<g class="ag-rg" aria-hidden="true"><circle cx="'+rg[0]+'" cy="'+rg[1]+'" r="9"/><text x="'+(rg[0]+14)+'" y="'+(rg[1]+5)+'">Rạch Giá</text></g>':'')+'</svg>'
    +'<div class="ag-zoom"><button type="button" class="btn ico" data-ag-z="1" aria-label="Phóng to">+</button><button type="button" class="btn ico" data-ag-z="-1" aria-label="Thu nhỏ">−</button><button type="button" class="btn ico" data-ag-z="0" aria-label="Xem cả tỉnh">⤢</button></div>'
    +'<div class="ag-nhan-lop" aria-hidden="true"></div><small class="ag-osm">© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a></small>'
    +'<figcaption class="ag-chu"><span class="cho">Chưa gửi</span><span class="gui">Đã gửi email</span><span class="chot">Đã chốt hợp đồng</span></figcaption></figure>'
    +'<div class="ag-ben"><div class="ag-ct" aria-live="polite"></div><ul class="ag-ds" aria-label="Danh sách xã"></ul></div></div>'
    +'<details class="ag-ls"><summary>Ai vừa sửa gì</summary><ol></ol></details>'
    +(tramOn?'':'<details class="ag-ls ag-q"><summary>Bàn được dùng An Giang</summary><p class="ag-phu">Chưa cho thì bàn đó không thấy trang. Chỉ xem: thấy mà không sửa được gì.</p><ul></ul></details>')+'</div>';
  AG.dung=o.id;AG.anh={};AG.nhan={};const svg=o.querySelector('svg');
  if(window.ResizeObserver)new ResizeObserver(()=>agVb()).observe(svg);
  o.addEventListener('click',ev=>{
    const b=ev.target.closest('[data-ag-loc]');if(b){AG.loc=b.dataset.agLoc;agVe(true);return}
    const dx=ev.target.closest('[data-ag-dx]');if(dx){AG.loc=AG.loc==='dx-'+dx.dataset.agDx?'tat':'dx-'+dx.dataset.agDx;agVe(true);return}
    const gi=ev.target.closest('[data-ag-giao]');if(gi){agGiao(gi.dataset.agGiao,gi);return}
    if(ev.target.closest('[data-ag-hn]')&&AG.chon&&agSua()){agLuu(AG.chon,{lien_he:new Date().toLocaleDateString('sv-SE')});return}
    const mo=ev.target.closest('[data-ag-mo]');if(mo){agMo(+mo.dataset.agMo);return}
    if(ev.target.closest('[data-ag-noi-mo]')){const h=o.querySelector('.ag-dau');if(!o.querySelector('[data-ag-noi]')){h.insertAdjacentHTML('afterend',agNoiO());o.querySelector('[data-ag-noi] input').focus()}return}
    if(ev.target.closest('[data-ag-noi-dong]')){const f=o.querySelector('[data-ag-noi]');if(f)f.remove();return}
    const z=ev.target.closest('[data-ag-z]');if(z){const v=+z.dataset.agZ;if(!v)agNhin();else{const w=AG.vb[2]*(v>0?.6:1.6);agNhin(AG.vb[0]+AG.vb[2]/2,AG.vb[1]+AG.vb[3]/2,w)}return}
    if(ev.target.closest('[data-ag-csv]')){agCsv();return}
    if(ev.target.closest('[data-ag-dong]')){AG.chon='';agVe(true);return}
    if(ev.target.closest('[data-ag-luu]')){agLuuTay();return}
    const c=ev.target.closest('[data-ag-chep]');if(c){const t=c.dataset.agChep;(navigator.clipboard?navigator.clipboard.writeText(t):Promise.reject()).then(()=>toast('Đã chép '+t),()=>toast('Không chép được, bôi đen rồi Ctrl C.',true));return}
    const m=ev.target.closest('[data-ag-ma]');if(m&&!(AG.keo&&AG.keo.di)){AG.chon=AG.chon===m.dataset.agMa?'':m.dataset.agMa;agVe(true);if(AG.chon&&m.tagName!=='path'){const x=agXa(AG.chon);if(x&&x.tam)agNhin(x.tam[0],x.tam[1],Math.min(AG.vb[2],520))}}});
  o.addEventListener('change',ev=>{const f=ev.target.closest('[data-ag-f]');if(f&&f.type==='checkbox'&&AG.chon){const th={};th[f.dataset.agF]=f.checked;agLuu(AG.chon,th);return}
    const q=ev.target.closest('[data-ag-q]');if(q)agQuyen(q.dataset.agQ,q.value,q)});
  o.querySelector('.ag-tim').addEventListener('submit',ev=>ev.preventDefault());
  o.addEventListener('submit',ev=>{const f=ev.target.closest('[data-ag-noi]');if(f){ev.preventDefault();agNoi(f)}});
  o.querySelector('.ag-tim input').addEventListener('input',ev=>{AG.tim=ev.target.value;agVe(true)});
  /* kéo để dời, lăn chuột để phóng: đổi viewBox của bản đồ */
  svg.addEventListener('wheel',ev=>{ev.preventDefault();const r=svg.getBoundingClientRect(),v=AG.vb,px=v[0]+(ev.clientX-r.left)/r.width*v[2],py=v[1]+(ev.clientY-r.top)/r.height*v[3],s=ev.deltaY<0?.8:1.25,w=Math.max(120,Math.min(k[0]*1.2,v[2]*s)),h=w*v[3]/v[2];
    AG.vb=[px-(px-v[0])*w/v[2],py-(py-v[1])*h/v[3],w,h];agVb()},{passive:false});
  svg.addEventListener('pointerdown',ev=>{AG.keo={x:ev.clientX,y:ev.clientY,vb:AG.vb.slice(),di:false}});
  svg.addEventListener('pointermove',ev=>{const g=AG.keo;if(!g)return;const dx=ev.clientX-g.x,dy=ev.clientY-g.y;if(!g.di&&Math.abs(dx)+Math.abs(dy)<6)return;
    if(!g.di){g.di=true;try{svg.setPointerCapture(ev.pointerId)}catch(e){}}const r=svg.getBoundingClientRect();AG.vb=[g.vb[0]-dx/r.width*g.vb[2],g.vb[1]-dy/r.height*g.vb[3],g.vb[2],g.vb[3]];agVb()});
  const tha=()=>{setTimeout(()=>{AG.keo=null},0)};svg.addEventListener('pointerup',tha);svg.addEventListener('pointercancel',tha);
}
function agVb(){const o=agO(),s=o&&o.querySelector('.ag-bd svg');if(!s)return;s.setAttribute('viewBox',AG.vb.map(v=>Math.round(v)).join(' '));
  if(!AG.khung)AG.khung=requestAnimationFrame(()=>{AG.khung=0;try{agNenBd();agNhanDat()}catch(e){}})}
/* nền bản đồ như app cũ: ô ảnh OpenStreetMap đặt đúng chỗ theo phép chiếu của file nền; không có mạng thì chỉ còn các xã */
function agNenBd(){const o=agO(),s=o&&o.querySelector('.ag-bd svg'),g=s&&s.querySelector('.ag-nen'),c=AG.nen&&AG.nen.chieu;if(!g||!c)return;
  const r=s.getBoundingClientRect();if(!r.width||!r.height)return;
  const v=AG.vb,dv=Math.max(v[2]/r.width,v[3]/r.height),lon=X=>(X/c.tl+c.x0)/c.k,lat=Y=>c.y1-Y/c.tl,X=a=>(a*c.k-c.x0)*c.tl,Y=b=>(c.y1-b)*c.tl;
  const z=Math.max(8,Math.min(17,Math.round(Math.log2(360*c.tl*c.k/(256*dv)))+((window.devicePixelRatio||1)>1.4?1:0))),n=2**z;
  const tx=a=>Math.floor((a+180)/360*n),ty=b=>{const q=b*Math.PI/180;return Math.floor((1-Math.log(Math.tan(q)+1/Math.cos(q))/Math.PI)/2*n)};
  const lo=x=>x/n*360-180,la=y=>180/Math.PI*Math.atan(Math.sinh(Math.PI-2*Math.PI*y/n));
  const x0=tx(lon(v[0])),x1=tx(lon(v[0]+v[2])),y0=ty(lat(v[1])),y1=ty(lat(v[1]+v[3]));if((x1-x0+1)*(y1-y0+1)>90)return;
  const can={};for(let x=x0;x<=x1;x++)for(let y=y0;y<=y1;y++)can[z+'/'+x+'/'+y]=[x,y];
  Object.keys(AG.anh).forEach(k=>{if(!can[k]){AG.anh[k].remove();delete AG.anh[k]}});
  Object.keys(can).forEach(k=>{if(AG.anh[k])return;const [x,y]=can[k],e=document.createElementNS('http://www.w3.org/2000/svg','image'),a=X(lo(x)),b=Y(la(y));
    e.setAttribute('x',a);e.setAttribute('y',b);e.setAttribute('width',X(lo(x+1))-a);e.setAttribute('height',Y(la(y+1))-b);e.setAttribute('preserveAspectRatio','none');
    e.addEventListener('load',()=>{const f=s.closest('.ag-bd');if(f&&!f.classList.contains('nen'))f.classList.add('nen')});e.addEventListener('error',()=>e.remove());
    e.setAttribute('href','https://tile.openstreetmap.org/'+k+'.png');g.appendChild(e);AG.anh[k]=e})}
/* tên xã trên bản đồ như app cũ: thẻ nhỏ tên xã và việc nên làm, hiện khi phóng đủ gần (xã đang chọn thì luôn hiện) */
function agNhanDat(){const o=agO(),s=o&&o.querySelector('.ag-bd svg'),lop=o&&o.querySelector('.ag-nhan-lop');if(!lop||!AG.nen)return;
  const m=s.getScreenCTM(),rf=lop.getBoundingClientRect();if(!m||!rf.width)return;const gan=AG.vb[2]<=AG_NHAN_RONG,pt=s.createSVGPoint();s.closest('.ag-bd').classList.toggle('gan',gan);
  AG.nen.xa.forEach(x=>{const p=x.nhan||x.tam;if(!p||!x.d)return;let e=AG.nhan[x.ma];
    if(!e){e=document.createElement('div');e.className='ag-nhan';lop.appendChild(e);AG.nhan[x.ma]=e}
    const pl=agPl(x.ma),mu=agMuc(x),nd='<b>'+esc(x.ten.replace(/^(Xã|Phường|Đặc khu)\s+/,''))+'</b><small>'+esc(pl&&pl.ten||AG_MUC[mu])+'</small>',lop2='ag-nhan '+mu+(AG.chon===x.ma?' chon':'');
    if(e.dataset.nd!==nd){e.innerHTML=nd;e.dataset.nd=nd}if(e.className!==lop2)e.className=lop2;
    pt.x=p[0];pt.y=p[1];const q=pt.matrixTransform(m),a=q.x-rf.left,b=q.y-rf.top,hien=(gan||AG.chon===x.ma)&&agKhop(x,AG.loc)&&a>-40&&b>-20&&a<rf.width+40&&b<rf.height+20;
    e.hidden=!hien;if(hien)e.style.transform='translate('+a.toFixed(1)+'px,'+b.toFixed(1)+'px) translate(-50%,-50%)'})}
function agNhin(cx,cy,w){const k=AG.nen.khung;if(cx==null){AG.vb=[0,0,k[0],k[1]];agVb();return}const h=w*k[1]/k[0];AG.vb=[cx-w/2,cy-h/2,w,h];agVb()}
function agLs(d){const ds=((d&&d.ls)||[]).slice().sort((a,b)=>b.luc-a.luc).slice(0,30),ch=x=>Object.keys(x.thay||{}).map(f=>({gui:x.thay.gui?'đánh dấu đã gửi email':'bỏ đánh dấu đã gửi',hop_dong:x.thay.hop_dong?'chốt hợp đồng':'huỷ chốt hợp đồng',dt:'sửa số điện thoại',email:'sửa email',ghi:'sửa ghi chú',
    lien_he:'ghi lần liên hệ',hen:x.thay.hen?'hẹn ngày '+x.thay.hen.split('-').reverse().join('/'):'bỏ hẹn',tu_choi:x.thay.tu_choi?'đánh dấu xã từ chối':'bỏ dấu từ chối'})[f]).filter(Boolean).join(', ');
  return ds.length?ds.map(x=>'<li><b>'+esc(x.ai||'')+'</b> '+esc(ch(x))+' cho <button type="button" class="lnk" data-ag-ma="'+esc(x.ma)+'">'+esc(x.ten||x.ma)+'</button><small>'+esc(ago(x.luc))+'</small></li>').join(''):'<li class="none">Chưa ai sửa gì.</li>'}
function agDx(d){const dx=(d&&d.dx)||[];if(!dx.length)return'';
  return'<h2>Máy chủ đề xuất</h2><ol>'+dx.map(x=>{const g=d.giao&&d.giao[x.ma],ten=m=>{const a=agXa(m);return a?a.ten:m};
    return'<li class="'+esc(x.muc)+'"><button type="button" class="ag-dx-n" data-ag-dx="'+esc(x.ma)+'" aria-pressed="'+(AG.loc==='dx-'+x.ma)+'"><b>'+esc(x.tieu)+'</b><span>'+esc(x.goi_y)+'</span></button>'
      +'<p class="ag-dx-x">'+x.xa.slice(0,6).map((m,i,a)=>'<span><button type="button" class="lnk" data-ag-ma="'+esc(m)+'">'+esc(ten(m))+'</button>'+(i<a.length-1?',':'')+'</span>').join(' ')+(x.xa.length>6?' và '+(x.xa.length-6)+' xã khác':'')+'</p>'
      +(!tramOn&&d.ban?'<p class="ag-dx-g"><button type="button" class="btn" data-ag-giao="'+esc(x.ma)+'">'+(g?'Giao lại cho ':'Giao cho ')+esc(d.ban)+'</button>'+(g?'<small>Đã giao '+esc(g.ban)+' '+esc(ago(g.luc))+'</small>':'')+'</p>':'')+'</li>'}).join('')+'</ol>'}
async function agMo(id){let j;   /* mở file hợp đồng trên màn hình máy chủ */
  try{j=await(await fetch('/api/act',{method:'POST',headers:{'Content-Type':'application/json','X-DauNao':'1'},body:JSON.stringify({do:'doc_mo',id})})).json()}catch(e){j={error:'Không gọi được máy chủ.'}}
  toast(j.error||j.msg||'Đã mở.',!!j.error)}
function agCu(d){const c=d&&d.cu;if(tramOn||!c)return'';
  return c.bat?(c.loi?'<span class="loi">Không đồng bộ được với app cũ: '+esc(c.loi)+'</span> <button type="button" class="lnk" data-ag-noi-mo>Nối lại</button>':'Đồng bộ với app cũ'+(c.luc?' '+esc(ago(c.luc)):''))
    :'Chưa nối app cũ. <button type="button" class="lnk" data-ag-noi-mo>Nối app cũ</button>'}
function agNoiO(){return'<form class="ag-noi" data-ag-noi><p>Gõ email và mật khẩu tài khoản đang dùng app An Giang cũ, một lần. Máy chủ đăng nhập rồi chỉ giữ mã gia hạn, không giữ mật khẩu.</p>'
  +'<label class="ag-o"><span>Email</span><input name="email" type="email" autocomplete="username" required></label>'
  +'<label class="ag-o"><span>Mật khẩu</span><input name="mat_khau" type="password" autocomplete="current-password" required></label>'
  +'<p class="ag-nut"><button type="submit" class="btn go">Nối</button><button type="button" class="btn" data-ag-noi-dong>Thôi</button></p></form>'}
async function agNoi(f){const b=f.querySelector('[type=submit]'),e=f.elements.email.value.trim(),m=f.elements.mat_khau.value;b.disabled=true;let j;
  try{j=await(await fetch('/api/act',{method:'POST',headers:{'Content-Type':'application/json','X-DauNao':'1'},body:JSON.stringify({do:'ag_cu_noi',email:e,mat_khau:m})})).json()}catch(x){j={error:'Không gọi được máy chủ.'}}
  f.elements.mat_khau.value='';b.disabled=false;toast(j.error||j.msg,!!j.error);if(!j.error)f.remove()}
function agSua(){const d=agDL();return!tramOn||!!(d&&d.sua)}     /* máy chủ luôn sửa được; bàn chỉ khi người điều hành cho */
function agQ(d){const ds=(d&&d.quyen)||[];return ds.length?ds.map(x=>'<li><label><span>'+esc(x.ban)+'</span>'+(x.cau_hinh?'<b>Xem và sửa (theo cau-hinh.json)</b>'
  :'<select data-ag-q="'+esc(x.ban)+'">'+[['','Không dùng'],['xem','Chỉ xem'],['sua','Xem và sửa']].map(([v,t])=>'<option value="'+v+'"'+(x.muc===v?' selected':'')+'>'+t+'</option>').join('')+'</select>')+'</label></li>').join(''):'<li class="none">Chưa có bàn nào.</li>'}
async function agQuyen(ban,muc,s){s.disabled=true;let j;
  try{j=await(await fetch('/api/act',{method:'POST',headers:{'Content-Type':'application/json','X-DauNao':'1'},body:JSON.stringify({do:'ag_quyen',ban,muc})})).json()}catch(e){j={error:'Không gọi được máy chủ.'}}
  s.disabled=false;toast(j.error||j.msg,!!j.error)}
async function agGiao(loai,nut){if(nut)nut.disabled=true;let j;
  try{j=await(await fetch('/api/act',{method:'POST',headers:{'Content-Type':'application/json','X-DauNao':'1'},body:JSON.stringify({do:'ag_giao',loai})})).json()}catch(e){j={error:'Không gọi được máy chủ.'}}
  if(nut)nut.disabled=false;toast(j.error||j.msg||'Đã giao.',!!j.error)}
function agThe(x){const d=agDL(),sua=agSua(),kh=sua?'':' disabled',t=agTT(x.ma),m=agMuc(x),p=agPl(x.ma),em=agEmail(x),so=[x.km!=null?'cách Rạch Giá khoảng '+x.km+' km (chim bay)':'',x.dan_so?Number(x.dan_so).toLocaleString('vi-VN')+' người':'',x.dtich?x.dtich+' km²':''].filter(Boolean);
  const o=(f,nhan,kieu,dai,goi)=>'<label class="ag-o"><span>'+nhan+'</span>'+(kieu==='ta'?'<textarea data-ag-f="'+f+'" maxlength="'+dai+'" rows="3" placeholder="'+goi+'"'+kh+'>'+esc(t[f]||'')+'</textarea>':'<input data-ag-f="'+f+'" type="'+kieu+'" maxlength="'+dai+'" value="'+esc(t[f]||'')+'" placeholder="'+goi+'"'+kh+'>')+'</label>';
  return'<article class="ag-the '+m+'"><header><h3>'+esc(x.ten)+'</h3><span class="nhan '+m+'">'+AG_MUC[m]+'</span><button type="button" class="btn ico" data-ag-dong aria-label="Đóng">×</button></header>'
    +(p&&p.nhom!=='chot'?'<p class="ag-pl '+esc(p.nhom)+'"><b>'+esc(p.ten)+'.</b> '+esc(p.loi)+'</p>':'')
    +(so.length?'<p class="ag-phu">'+esc(so.join(', '))+'</p>':'')+(x.sap_nhap?'<p class="ag-phu">Sáp nhập từ: '+esc(x.sap_nhap)+'</p>':'')
    +'<p class="ag-em">'+(em?em.split(/[\s,;]+/).filter(Boolean).map(e=>'<a href="mailto:'+esc(e)+'">'+esc(e)+'</a><button type="button" class="lnk" data-ag-chep="'+esc(e)+'">Chép</button>').join(' '):'<span class="thieu">Chưa có email. Ghi vào ô Email bên dưới khi tìm được.</span>')+'</p>'
    +(!tramOn&&d&&d.hd&&d.hd[x.ma]?'<p class="ag-em">File hợp đồng trong kho: '+d.hd[x.ma].map(f=>'<button type="button" class="lnk" data-ag-mo="'+(+f.id)+'">'+esc(f.ten)+'</button>').join(', ')+'</p>':'')
    +'<div class="ag-hop"><label><input type="checkbox" data-ag-f="gui"'+(t.gui?' checked':'')+kh+'> Đã gửi email</label><label><input type="checkbox" data-ag-f="hop_dong"'+(t.hop_dong?' checked':'')+kh+'> Đã chốt hợp đồng</label><label><input type="checkbox" data-ag-f="tu_choi"'+(t.tu_choi?' checked':'')+kh+'> Xã từ chối</label></div>'
    +'<div class="ag-ngay"><label class="ag-o"><span>Liên hệ lần cuối</span><span class="ag-o-h"><input data-ag-f="lien_he" type="date" value="'+esc(t.lien_he||'')+'"'+kh+'>'+(sua?'<button type="button" class="btn" data-ag-hn>Hôm nay</button>':'')+'</span></label>'
    +'<label class="ag-o"><span>Hẹn liên hệ lại</span><input data-ag-f="hen" type="date" value="'+esc(t.hen||'')+'"'+kh+'></label></div>'
    +o('dt','Số điện thoại liên hệ','tel',40,'Ví dụ 0296 3841 234')+o('email','Email (khi danh sách thiếu hay sai)','text',200,'ten@angiang.gov.vn')+o('ghi','Ghi chú','ta',1000,'Ai đã nghe máy, hẹn gì, cần gửi gì')
    +'<div class="ag-nut">'+(sua?'<button type="button" class="btn go" data-ag-luu>Lưu</button>':'<small>Bàn này chỉ được xem. Muốn sửa thì nhờ người điều hành cho phép.</small>')+(t.luc?'<small>Sửa lần cuối: '+esc(t.ai||'')+', '+esc(ago(t.luc))+(t.cho?' (đang chờ máy chủ ghi)':'')+'</small>':'')+'</div></article>'}
function agVe(ep){
  const o=agO(),d=agDL();if(!o||!AG.nen||AG.dung!==o.id)return;
  const ct=o.querySelector('.ag-ct'),dg=document.activeElement,go=dg&&ct.contains(dg)&&dg.dataset&&dg.dataset.agF&&dg.type!=='checkbox';
  if(AG.loc.indexOf('dx-')===0&&!agDxLoc())AG.loc='tat';           /* đề xuất đang lọc đã hết: về tất cả */
  const k=JSON.stringify([d&&d.tt,AG.tam,AG.loc,AG.tim,AG.chon,d&&d.ls&&d.ls.length,d&&d.pl,d&&d.dx,d&&d.giao,d&&d.ban,d&&d.hd,d&&d.cu,d&&d.quyen,d&&d.sua]);if(k===AG.key&&!ep)return;AG.key=k;
  o.querySelector('.ag-dx').innerHTML=agDx(d);o.querySelector('.ag-cu').innerHTML=agCu(d);
  const xa=AG.nen.xa,dem={};AG_LOC.forEach(([l])=>dem[l]=xa.filter(x=>agKhop(x,l,'')).length);     /* số trên nút lọc: không tính chữ đang tìm */
  o.querySelector('.ag-loc').innerHTML=AG_LOC.map(([l,t])=>'<button type="button" class="ag-c '+l+'" data-ag-loc="'+l+'" aria-pressed="'+(AG.loc===l)+'">'+t+'<b>'+dem[l]+'</b></button>').join('');
  o.querySelectorAll('.ag-bd path').forEach(p=>{const x=agXa(p.dataset.agMa);if(!x)return;const c=agMuc(x)+(agKhop(x,AG.loc)?'':' mo')+(AG.chon===x.ma?' chon':'');if(p.getAttribute('class')!==c)p.setAttribute('class',c)});
  try{agNhanDat()}catch(e){}
  const z=agDxLoc(),ds=(z?z.xa.map(agXa).filter(Boolean):xa).filter(x=>agKhop(x,AG.loc));   /* lọc theo đề xuất: giữ thứ tự ưu tiên của máy chủ */
  o.querySelector('.ag-ds').innerHTML=ds.length?ds.map(x=>{const m=agMuc(x),em=agEmail(x),p=agPl(x.ma),phu=p&&p.ngay!=null&&m==='gui'?p.ten+', gửi email '+(p.ngay?p.ngay+' ngày trước':'hôm nay'):em||'Chưa có email';return'<li><button type="button" class="ag-h '+m+'" data-ag-ma="'+esc(x.ma)+'"'+(AG.chon===x.ma?' aria-current="true"':'')+'><i class="cham" aria-hidden="true"></i><span class="nd"><span class="ten">'+esc(x.ten)+'</span><span class="phu">'+esc(phu)+'</span></span><span class="nhan '+m+'">'+AG_MUC[m]+'</span></button></li>'}).join(''):'<li class="none">Không có xã nào khớp.</li>';
  if(!go){const x=AG.chon&&agXa(AG.chon);ct.innerHTML=x?agThe(x):'<p class="ag-goi">Bấm một xã trên bản đồ hay trong danh sách để ghi đã gửi email, chốt hợp đồng, số điện thoại và ghi chú.</p>'}
  o.querySelector('.ag-ls ol').innerHTML=agLs(d);
  const q=o.querySelector('.ag-q ul');if(q&&!q.contains(document.activeElement))q.innerHTML=agQ(d)}
async function agLuu(ma,thay){
  if(!agSua()){toast('Bàn này chỉ được xem trang An Giang. Muốn sửa thì nhờ người điều hành cho phép.',true);agVe(true);return false}
  AG.tam[ma]={thay:Object.assign({},(AG.tam[ma]||{}).thay,thay),luc:Date.now()/1000};agVe(true);
  let j;const x=agXa(ma);
  if(tramOn)j=await tramPost('/api/an-giang/sua',{ma,thay,ten:x?x.ten:ma});
  else try{j=await(await fetch('/api/act',{method:'POST',headers:{'Content-Type':'application/json','X-DauNao':'1'},body:JSON.stringify({do:'ag_sua',ma,thay})})).json()}catch(e){j={error:'Không gọi được máy chủ.'}}
  const loi=j&&(j.loi||j.error);if(loi){delete AG.tam[ma];toast(loi,true);agVe(true);return false}
  toast(tramOn?'Đã lưu. Máy chủ ghi vào sổ trong vài giây.':'Đã lưu.');return true}
function agLuuTay(){const o=agO(),ma=AG.chon,t=agTT(ma),th={};if(!ma||!agSua())return;
  o.querySelectorAll('.ag-ct [data-ag-f]').forEach(f=>{if(f.type==='checkbox')return;const v=f.value.trim();if(v!==(t[f.dataset.agF]||'').trim())th[f.dataset.agF]=v});
  if(!Object.keys(th).length){toast('Không có gì thay đổi.');return}document.activeElement&&document.activeElement.blur&&document.activeElement.blur();agLuu(ma,th)}
function agCsv(){const xa=AG.nen.xa.filter(x=>agKhop(x,AG.loc)),c=v=>'"'+String(v==null?'':v).replace(/"/g,'""')+'"',
    h=['Tên','Loại','Email','Đã gửi email','Đã chốt hợp đồng','Số điện thoại','Ghi chú','Liên hệ lần cuối','Hẹn liên hệ lại','Từ chối','Phân loại','Việc nên làm','Cách Rạch Giá (km)','Sửa lần cuối','Người sửa'];
  const ds=xa.map(x=>{const t=agTT(x.ma),p=agPl(x.ma)||{};return[x.ten,x.loai,agEmail(x),t.gui||t.hop_dong?'Có':'Chưa',t.hop_dong?'Có':'Chưa',t.dt||'',t.ghi||'',t.lien_he||'',t.hen||'',t.tu_choi?'Có':'',p.ten||'',p.loi||'',x.km==null?'':x.km,t.luc?new Date(t.luc*1000).toLocaleString('vi-VN'):'',t.ai||'']});
  const b=new Blob(['﻿'+[h].concat(ds).map(r=>r.map(c).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}),a=document.createElement('a');
  a.href=URL.createObjectURL(b);a.download='An Giang '+((AG_LOC.find(l=>l[0]===AG.loc)||[])[1]||(agDxLoc()||{}).tieu||'')+' '+new Date().toISOString().slice(0,10)+'.csv';document.body.appendChild(a);a.click();setTimeout(()=>{URL.revokeObjectURL(a.href);a.remove()},500)}
function renderAg(){
  if(!AG)return;                       /* trang vẽ lần đầu trước khi tới đoạn mã này: lần cập nhật sau sẽ vẽ */
  const o=agO(),d=agDL(),kia=$(tramOn?'ag':'bag');if(kia&&!kia.hidden)kia.hidden=true;if(!o)return;
  if(!d){if(!o.hidden)o.hidden=true;return}if(o.hidden)o.hidden=false;
  if(!AG.nen){if(!AG.dang){AG.dang=true;fetch('/an-giang.json').then(r=>r.json()).then(j=>{AG.nen=j;AG.dang=false;renderAg()}).catch(()=>{AG.dang=false})}return}
  if(AG.dung!==o.id)agDung(o);agVe(false)}
try{renderAg()}catch(e){}   /* bản trạng thái đầu có thể về trước khi tới đoạn mã này */
