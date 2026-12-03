/* ================= host-moi/ban-do/ban-do.js: Bản đồ công ty, màn chính của app Host mới (B38-3, theo clip: 38e, 38g) =================
   Trên: dải Đầu vào (máy chủ, Bàn Việc, Claude, các toà và phòng máy chủ khai), mũi tên chạy xuống.
   Giữa: đồ thị lớn. Tâm là đám hạt ấm (trang trí cho đầu não, không phải số liệu); mỗi nút là một nhóm trợ lý theo vai, nút KB là kho tri thức;
   mỗi nút một chùm tia kiểu bồ công anh, mỗi tia là một thứ thật của nhóm: trợ lý, bàn, việc 7 ngày qua, kỹ năng. Thẻ nhóm hai bên,
   tên nhóm đặt xa nút, mũi tên màu nối từ thẻ ra tên.
   Dưới: Bảng điểm, Cần anh duyệt, Nhật ký agent (giờ | ai | việc | trạng thái), Quy trình viết sẵn (kỹ năng theo vai).
   Chuyển động: một vòng requestAnimationFrame (đám hạt, chữ mờ, soi lần lượt từng nhóm 5 giây, dòng trợ lý sáng lần lượt, số đếm lên);
   dừng khi trang ẩn hay có màn khác phủ lên, không chạy khi bớt chuyển động. Máy vẽ chậm thì hạ từng bậc (bdMuc), không tắt hẳn, 60 giây thử lại.
   Chỉ số thật từ /api/state; thiếu thì ghi chưa có. Bấm bất cứ khối nào là mở màn tương ứng (mã màn: host-moi/README.md). */
const BD={goc:null,dh:null,bo:null,G:[],pos:[],N:0,ev:[],nk:0,chay:0,ve:0,dung:false,hat:[],chu:[],tieu:-1,luc:0,giu:-1,hang:-1,ds:[],zoom:-1,so:{},dem:[],
  muc:/[?&]giam=1/.test(location.search)?0:(navigator.hardwareConcurrency||4)<=2?1:3,tran:/[?&]giam=1/.test(location.search)?0:3,batDau:0,tr:0,doTu:0,mau:[],doiLuc:0,fps:0,      /* muc: 3 đủ, 2 ít hạt, 1 ít tia, 0 không trôi; tran: bậc cao nhất được thử lại (?giam=1 giữ 0) */
  nut:[],tia:[],lech:[],loe:{},vh:0,tay:(()=>{try{return localStorage.getItem('hm-hieu-ung')!=='tat'}catch(e){return true}})()};      /* nút và tia đang thở, độ lệch trôi, lúc lóe sáng theo nút.
  tay (B38-6, người điều hành chọn): trang điều hành chạy trên máy chủ, máy mạnh, nên mặc định chạy hiệu ứng dù Windows bớt chuyển động; chip Hiệu ứng
  cho tắt, nhớ theo trình duyệt (localStorage hm-hieu-ung=tat). Máy chậm thì vẫn tự hạ bậc theo số khung đo được, không tắt hẳn */
const BD_W=660,BD_H=600,BD_CX=330,BD_CY=300,BD_R=196;
const bdLop=st=>st==='ready'?'ok':st==='loi'?'loi':st==='wait'?'cho':'tat';
const bdTenBan=(s,n)=>s.doi_may&&s.doi_may.nguoi&&n===s.doi_may.nguoi?'Trợ lý máy chủ':n;     /* thư mục của đội trợ lý máy chủ là tên kỹ thuật */
const bdBan=u=>(u.may_nay&&u.may_nay.van_de||[]).length?'loi':(u.agents||[]).some(a=>a.active)?'ready':'off';
const bdNgau=(i,j)=>{const x=Math.sin(i*78.233+j*12.9898)*43758.5453;return x-Math.floor(x)};      /* số giả ngẫu nhiên cố định theo chỉ số: chùm tia không nhảy giữa các lần vẽ */
/* nhóm trợ lý theo vai (vai do công ty soạn), trợ lý chưa có vai vào nhóm chung; mỗi nhóm kèm bàn, việc 7 ngày qua, kỹ năng */
function bdNhom(s){
  const ds=(s.vai||[]).map(v=>({ma:v.name,ten:v.ten||String(v.name).replace(/-/g,' '),mo_ta:v.desc||'',ky:v.skills||[],tl:[],ban:[],viec:[]})),theo=Object.create(null),now=s.now||Date.now()/1000;
  ds.forEach(g=>{theo[g.ma]=g});
  const T=s.tasks||[];
  (s.staff||[]).forEach(u=>{const tt=bdBan(u);(u.agents||[]).forEach(a=>{const m=a.vai||'';
    if(!theo[m]){theo[m]={ma:m||'chung',ten:m?m.replace(/-/g,' '):'Trợ lý chung',mo_ta:m?'':'Trợ lý chưa nhận vai nào',ky:[],tl:[],ban:[],viec:[]};ds.push(theo[m])}
    const g=theo[m],dang=T.find(t=>t.state==='dang-lam'&&t.staff===u.name&&(!t.agent||t.agent===a.name));
    g.tl.push({goc:u.name,ban:bdTenBan(s,u.name),ten:a.name,tt:tt==='loi'?'loi':a.active&&tt==='ready'?'ready':'off',viec:dang?String(dang.title||''):'',cho:a.viec||''});
    if(g.ban.indexOf(u.name)<0)g.ban.push(u.name);
    T.forEach(t=>{if(t.staff===u.name&&(!t.agent||t.agent===a.name)&&now-(t.updated||t.created||0)<7*86400&&g.viec.indexOf(t)<0)g.viec.push(t)})})});
  return ds;
}
/* ---------- đồ thị: SVG cho nút, tia, chấm; canvas phía sau cho đám hạt ---------- */
function bdSao(s,G){
  const f=n=>n.toFixed(1),ml=s.muc_luc||{},kb={ma:'kb',ten:'Kho tri thức',kb:true,tl:[],ky:[],ban:[],viec:[],
    tia:Object.keys(ml.muc||{}).map(x=>({k:'tep',ten:x})).concat((s.vai||[]).map(v=>({k:'tep',ten:'vai/'+v.name})),(s.skills||[]).map(x=>({k:'ky',ten:x.name})))};
  const nut=G.concat([kb]),N=nut.length;BD.N=N;BD.pos=[];
  let o='<defs><radialGradient id="bd-tam"><stop offset="0" stop-color="#fff" stop-opacity=".85"/><stop offset=".3" stop-color="#ffd9a8" stop-opacity=".28"/><stop offset="1" stop-color="#ff9f43" stop-opacity="0"/></radialGradient></defs><g class="bd-troi">';
  o+='<circle cx="'+BD_CX+'" cy="'+BD_CY+'" r="70" fill="url(#bd-tam)"/>';
  nut.forEach((g,i)=>{const a=-Math.PI/2+i*2*Math.PI/N,x=BD_CX+BD_R*Math.cos(a),y=BD_CY+BD_R*Math.sin(a),mau=g.kb?'var(--dna-chu2)':HM.mau(i);BD.pos.push([x,y]);
    const tia=g.tia||g.tl.map(t=>({k:'tl',tt:t.tt,ten:t.ban+' · '+t.ten})).concat(g.ban.map(b=>({k:'ban',ten:'Bàn '+bdTenBan(s,b)})),g.viec.map(t=>({k:'viec',ten:String(t.title||'')})),g.ky.map(k=>({k:'ky',ten:k})),g.tl.length?(s.skills||[]).filter(x=>g.ky.indexOf(x.name)<0).map(x=>({k:'chung',ten:'Kỹ năng chung: '+x.name})):[]);      /* kỹ năng chung: mọi trợ lý của nhóm dùng được */
    const n=Math.min(30,tia.length),sp=n>1?Math.min(.5,4.4/n):0;
    o+='<g class="bd-nut'+(g.tl.some(t=>t.viec)?' dong':'')+'" data-i="'+i+'" style="--mau:'+mau+'"><line class="bd-tia" x1="'+BD_CX+'" y1="'+BD_CY+'" x2="'+f(x)+'" y2="'+f(y)+'"/>'
      +'<g class="bd-chum">';
    for(let j=0;j<n;j++){const t=tia[j],b=a+(j-(n-1)/2)*sp,d=48+56*bdNgau(i,j),px=x+d*Math.cos(b),py=y+d*Math.sin(b);
      o+='<g class="bd-ra"><line class="bd-soi" x1="'+f(x)+'" y1="'+f(y)+'" x2="'+f(px)+'" y2="'+f(py)+'"/><circle class="bd-diem '+(t.k==='tl'?bdLop(t.tt):t.k)+'" cx="'+f(px)+'" cy="'+f(py)+'" r="'+(t.k==='tl'?3.4:t.k==='ky'?2.2:2.6)+'"><title>'+HM.esc(t.ten)+'</title></circle></g>'}
    o+='</g><circle class="bd-quang" cx="'+f(x)+'" cy="'+f(y)+'" r="30"/><circle class="bd-vong" cx="'+f(x)+'" cy="'+f(y)+'" r="18"/><text class="bd-so-nut" x="'+f(x)+'" y="'+f(y+4)+'">'+(g.kb?'KB':HM.p2(i+1))+'</text></g>'});
  (s.staff||[]).forEach((u,i,A)=>{const a=i*2*Math.PI/Math.max(1,A.length)+.4,r=26+(i%2)*12;
    o+='<circle class="bd-diem '+bdLop(bdBan(u))+'" cx="'+f(BD_CX+r*Math.cos(a))+'" cy="'+f(BD_CY+r*Math.sin(a))+'" r="4.2"><title>'+HM.esc(bdTenBan(s,u.name))+'</title></circle>'});
  return o+'<text class="bd-tam-chu" x="'+BD_CX+'" y="'+(BD_CY+88)+'">ĐẦU NÃO</text></g>';
}
/* thẻ nhóm: tên nhóm đặt ngoài thẻ, phía đồ thị, mũi tên màu nối từ thẻ ra tên (như clip) */
function bdThe(s,g,i,kb){
  const ml=s.muc_luc||{},dang=g.tl.filter(t=>t.viec);
  const ds=kb?Object.entries(ml.muc||{}).sort((a,b)=>b[1]-a[1]).slice(0,4).map(x=>'<span>'+HM.icon('tep')+HM.esc(x[0])+'<em>'+HM.esc(HM.so(x[1]))+' tệp</em></span>').join('')||'<span class="hm-mo">Mục lục chưa có tài liệu</span>'
    :g.tl.length?g.tl.slice(0,4).map(t=>'<span><i class="dna-cham '+bdLop(t.tt)+'" aria-hidden="true"></i>'+HM.esc(t.ban)+' · '+HM.esc(HM.ngan(t.viec||t.cho||'chờ việc',38))+'</span>').join(''):'<span class="hm-mo">Chưa bàn nào có trợ lý giữ vai này</span>';
  const phai=kb?'mọi trợ lý cùng đọc':g.tl.length+' trợ lý',duoi=kb?HM.so(ml.tong)+' tài liệu · '+(s.vai||[]).length+' vai · '+(s.skills||[]).length+' kỹ năng chung'
    :(g.ky.length?g.ky.length+' kỹ năng':'Chưa có kỹ năng')+(g.ban.length?' · '+g.ban.length+' bàn':'')+(g.viec.length?' · '+g.viec.length+' việc 7 ngày':'')+(dang.length?' · '+dang.length+' đang làm':'');
  return'<li style="--mau:'+(kb?'var(--dna-chu2)':HM.mau(i))+'"><button type="button" class="dna-the bam bd-pb" data-i="'+i+'" data-khoa="g-'+HM.esc(g.ma)+'" data-bd-mo="'+(kb?'tai-lieu':'phong-ban')+'"'+(kb?'':' data-bd-tham="'+HM.esc(g.ma)+'"')+'>'
    +'<span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><span class="dna-nhan">'+HM.esc(g.ten)+'</span><em>'+HM.esc(phai)+'</em></span>'
    +(g.mo_ta?'<span class="bd-pb-mo">'+HM.esc(HM.ngan(g.mo_ta,64))+'</span>':'')+'<span class="bd-pb-ds">'+ds+'</span><span class="bd-pb-mo">'+HM.esc(duoi)+'</span></button>'
    +'<span class="bd-ten" aria-hidden="true"><i></i><b>'+HM.esc(String(g.ten).toUpperCase())+'</b></span></li>';
}
/* ---------- vẽ cả màn từ một trạng thái ---------- */
function bdVeTrang(s){
  const goc=BD.goc;if(!goc||!s)return;
  (HM.api.suKien()||[]).forEach(e=>{if(!BD.ev.length||e.id>BD.ev[BD.ev.length-1].id)BD.ev.push(e)});if(BD.ev.length>80)BD.ev.splice(0,BD.ev.length-80);
  const now=s.now||Date.now()/1000,vuaCo=ma=>BD.ev.some(e=>e.kind==='phong'&&e.phong===ma&&now-e.t<60);
  const T=s.tasks||[],lam=T.filter(t=>t.state==='dang-lam').length,cho=T.filter(t=>t.state==='cho').length,b=s.brain||{},g=s.goi_ai||{},ml=s.muc_luc||{},k=s.kho||{},W=s.watch||[];
  const staff=s.staff||[],banTruc=staff.filter(u=>bdBan(u)==='ready').length,sy=(s.sync||{}).devices||[],sOn=sy.filter(d=>d.connected).length;
  /* đầu vào: máy chủ (thay ô Máy chủ ở thanh bên cũ), Bàn Việc, Claude, rồi mọi toà và phòng máy chủ khai, màu và chữ đầu do phòng tự khai */
  const ph=(s.tu_phat_hanh||{}).luot||{},pb=ph.dang||(s.tai_ban_viec&&s.tai_ban_viec.phien_ban)||0;
  const vao=[HM.ui.chip({ten:'Máy chủ',phu:'chạy '+HM.dai(now-(s.started||now))+' · đồng bộ '+sOn+'/'+sy.length+' máy',tt:HM.api.mat()?'loi':'ready',icon:'may',dang:!HM.api.mat(),khoa:'v-may',du:{'bd-mo':'may-chu'}}),
    HM.ui.chip({ten:'Bàn Việc',phu:banTruc+'/'+staff.length+' bàn trực'+(pb?' · bản '+HM.so(pb):''),tt:banTruc?'ready':'wait',icon:'ban',dang:banTruc>0,khoa:'v-ban',du:{'bd-mo':'ban-lam-viec'}}),
    HM.ui.chip({ten:'Claude',phu:!b.cli?'chưa cài':g.tran?HM.so(g.so)+'/'+HM.so(g.tran)+' lượt hôm nay':b.busy?'đang trả lời':'chờ lệnh',tt:!b.cli?'off':g.tran&&g.so>=g.tran?'loi':'ready',icon:'claude',dang:!!(b.busy||b.active),khoa:'v-claude',du:{'bd-mo':'quan-ly'}})]
    .concat((s.toa||[]).concat(s.phong||[]).filter(d=>d&&/^[a-z][a-z0-9-]{1,23}$/.test(d.ma)&&d.ten).map(d=>{const mau=/^#[0-9a-f]{6}$/i.test(d.mau||'')?d.mau:'';
      const c=HM.ui.chip({ten:d.ten,phu:d.pill||d.text||'',tt:d.st||'',icon:d.icon||'',mau,dang:vuaCo(d.ma)||d.st==='ready'&&!d.off,khoa:'v-'+d.ma,du:{'bd-mo':'phong-ban','bd-tham':d.ma}});      /* sáng viền: phòng đang chạy hay vừa có sự kiện */
      return d.icon?c:c.replace('<i class="dna-cham','<b class="bd-chu-dau" aria-hidden="true">'+HM.esc(String(d.ten).charAt(0))+'</b><i class="dna-cham')}));      /* phòng chưa khai biểu tượng: chữ cái đầu */
  HM.dat('bd-vao',vao.map(x=>'<li>'+x+'</li>').join(''));
  goc.firstElementChild.style.setProperty('--bd-vao-h',goc.querySelector('.bd-vao').offsetHeight+'px');      /* đồ thị lấp phần còn lại của màn đầu dù dải đầu vào mấy hàng */
  /* đồ thị và thẻ */
  const G=bdNhom(s);BD.G=G;
  HM.dat('bd-sao',bdSao(s,G));bdGan();
  const the=G.map((x,i)=>bdThe(s,x,i,false)).concat([bdThe(s,{ma:'kb',ten:'Kho tri thức',mo_ta:'',tl:[],ky:[],ban:[],viec:[]},G.length,true)]);
  const ben=t=>the.map((x,i)=>[x,BD.pos[i]]).filter(x=>(x[1][0]<BD_CX-1)===t).sort((a,b)=>a[1][1]-b[1][1]).map(x=>x[0]).join('');      /* thẻ nằm cùng phía và cùng thứ tự từ trên xuống với nút của nó */
  HM.dat('bd-trai',ben(true));HM.dat('bd-phai',ben(false));
  /* bảng điểm: số đổi thì đếm lên trong vòng vẽ */
  const so=[['Tệp trong kho',HM.so(k.files),'hôm nay thêm '+HM.so(k.today),'tep','tai-lieu'],['Việc đang chạy',lam,cho+' việc chờ nhận','viec','giao-viec'],
    ['Lượt AI hôm nay',HM.so(g.so),g.tran?'trần '+HM.so(g.tran):'không đặt trần','claude','quan-ly'],['Tài liệu trong mục lục',HM.so(ml.tong),ml.quet?'quét '+HM.truoc(ml.quet,now):'chưa quét','sach','tai-lieu'],
    ['Bàn đang trực',banTruc,'trên '+staff.length+' bàn','ban','ban-lam-viec'],['Cần để ý',W.filter(w=>w.muc==='cao'||w.muc==='vua').length,W.filter(w=>w.muc==='cao').length+' mức cao','chuong','can-de-y']];
  HM.dat('bd-so',so.map((x,i)=>{const cu=BD.so[i];if(cu!==undefined&&cu!==x[1]&&BD.chay)BD.dem.push({i,tu:cu,den:x[1],t:0});BD.so[i]=x[1];
    return'<button type="button" class="bd-o-so" data-khoa="s-'+i+'" data-bd-mo="'+x[4]+'">'+HM.ui.so(x[0],x[1],x[2],x[3],i)+'</button>'}).join(''));
  /* cần anh duyệt */
  const tl=W.filter(w=>w.do&&/^tl-/.test(w.ma||'')),cao=W.filter(w=>w.muc==='cao'),may=W.filter(w=>w.do&&w.do.do==='dev_ok'),tin=bdTin(s);
  const can=(ma,ten,ds,phu,mo)=>'<button type="button" class="dna-the bam bd-can'+(ds&&ds.length?' co':'')+'" data-khoa="c-'+ma+'" data-bd-mo="'+mo+'"><span class="bd-can-dau"><b>'+HM.esc(ten)+'</b><em>'+(ds?ds.length:'')+'</em></span><span class="hm-mo">'+HM.esc(phu)+'</span></button>';
  HM.dat('bd-can',can('tl','Tài liệu chờ duyệt',tl,tl.length?HM.ngan(tl[0].text,70):'Không có phiếu xin tài liệu nào chờ','can-de-y')
    +can('su-co','Sự cố',cao,cao.length?HM.ngan(cao[0].text,70):'Không có sự cố mức cao','can-de-y')
    +can('may','Máy mới chờ xác minh',may,may.length?HM.ngan(may[0].text,70):'Không có máy nào chờ','can-de-y')
    +can('tin','Bản tin 7 giờ sáng',null,(tin.xongThieu&&!tin.xongDs.length?'Chưa đủ dữ liệu việc xong':tin.xong+' việc xong')+', '+(tin.layThieu&&!tin.layDs.length?'chưa đủ dữ liệu lấy tài liệu':tin.lay+' lần lấy tài liệu')+', '+tin.loi+' sự cố','ban-tin'));
  /* nhật ký agent: việc (có trạng thái) và sự kiện máy chủ, mới nhất trên cùng; dòng mới từ lần vẽ trước trượt vào */
  const TT={xong:['xong','xong'],'dang-lam':['dang','đang làm'],cho:['cho','chờ nhận'],loi:['loi','lỗi']};
  const dong=T.map(t=>({t:t.updated||t.created||0,ai:t.agent||bdTenBan(s,t.staff||'')||'Đầu não',viec:t.title||'',tt:(TT[t.state]||[''])[0],ttChu:(TT[t.state]||['',t.state||''])[1]}))
    .concat(BD.ev.map(e=>({t:e.t,ai:e.owner?bdTenBan(s,e.owner):e.phong||'Máy chủ',viec:e.text||'',tt:'',ttChu:''}))).filter(d=>d.t).sort((a,b)=>b.t-a.t).slice(0,8);
  const nkCu=BD.nk;BD.nk=dong.length?dong[0].t:0;dong.forEach(d=>{d.moi=nkCu&&d.t>nkCu;d.viec=HM.ngan(d.viec,90)});
  if(nkCu){const ai=T.filter(t=>(t.updated||t.created||0)>nkCu).map(t=>t.staff).concat(BD.ev.filter(e=>e.t>nkCu&&e.owner).map(e=>e.owner)),luc=performance.now();      /* việc hay sự kiện mới của bàn nào: nút nhóm có bàn đó lóe sáng, gợn sóng */
    G.forEach((g,i)=>{if(g.ban.some(b=>ai.indexOf(b)>=0))BD.loe[i]=luc})}
  HM.dat('bd-nk',HM.ui.nhatKy(dong,'Chưa có việc hay sự kiện nào từ lúc mở trang.'));
  /* quy trình viết sẵn: kỹ năng thật của từng vai, như cây thư mục */
  HM.dat('bd-qt',(s.vai||[]).slice(0,6).map((v,i)=>'<li style="--mau:'+HM.mau(i)+'"><span class="bd-thu-muc">'+HM.esc(v.name)+'/</span><ul>'+(v.skills||[]).slice(0,5).map(x=>'<li>'+HM.esc(x)+'/SKILL.md</li>').join('')
    +((v.skills||[]).length>5?'<li class="hm-mo">… còn '+((v.skills||[]).length-5)+'</li>':'')+((v.skills||[]).length?'':'<li class="hm-mo">chưa có kỹ năng</li>')+'</ul></li>').join('')||'<li class="hm-mo">Công ty chưa soạn vai nào.</li>');
  BD.chu=T.map(t=>String(t.title||'')).concat(...(s.vai||[]).map(v=>v.skills||[]),...staff.map(u=>(u.agents||[]).map(a=>a.viec||''))).filter(Boolean).slice(0,18).map(x=>HM.ngan(x,30));
  if(BD.tieu>=0)bdDanh(BD.tieu);if(BD.zoom>=0)bdZoom(BD.zoom);bdChay();
}
/* bản tin 7 giờ: 24 giờ trước mốc 7 giờ sáng gần nhất. Máy chủ chỉ giữ 15 việc xong và 500 lần lấy gần nhất: danh sách đầy mà dòng cũ nhất
   còn mới hơn đầu khung giờ thì không đếm chắc được */
function bdMoc(now){const d=new Date(now*1000);d.setHours(7,0,0,0);if(d.getTime()>now*1000)d.setDate(d.getDate()-1);return d.getTime()/1000}
function bdTin(s){
  const moc=bdMoc(s.now||Date.now()/1000),tu=moc-86400,trong=t=>t>=tu&&t<moc;
  const XG=(s.tasks||[]).filter(t=>t.state==='xong'),SL=s.so_lay||[],thieu=(ds,tran,luc)=>ds.length>=tran&&Math.min(...ds.map(luc))>tu;
  const xong=XG.filter(t=>trong(t.updated)),lay=SL.filter(d=>trong(d.luc)),W=s.watch||[],tx=thieu(XG,15,t=>t.updated),tl=thieu(SL,500,d=>d.luc);
  return{moc,tu,xong:tx?(xong.length?'ít nhất '+xong.length:'chưa đủ dữ liệu về'):xong.length,xongThieu:tx,xongDs:xong,lay:tl?(lay.length?'ít nhất '+lay.length:'chưa đủ dữ liệu về'):lay.length,layThieu:tl,layDs:lay,
    duyet:W.filter(w=>w.do&&/^tl-/.test(w.ma||'')),loiDs:W.filter(w=>w.muc==='cao'),qd:HM.so(s.quan_ly&&s.quan_ly.cho_chu),loi:W.filter(w=>w.muc==='cao').length};
}
function bdVeTin(s){const t=bdTin(s),muc=(ten,n,ds,rong)=>'<section><h4>'+HM.esc(ten)+' <b>'+HM.esc(n)+'</b></h4>'+(ds.length?'<ul>'+ds.map(x=>'<li>'+x+'</li>').join('')+'</ul>':'<p class="hm-mo">'+HM.esc(rong)+'</p>')+'</section>';
  return'<div class="bd-tin dna-the"><p class="hm-mo">Từ 7:00 '+HM.ngay(t.tu)+' tới 7:00 '+HM.ngay(t.moc)+'. Số liệu lấy thẳng từ máy chủ.</p>'
    +muc('Việc đã xong',t.xong,t.xongDs.slice(0,6).map(x=>HM.esc(bdTenBan(s,x.staff))+': '+HM.esc(HM.ngan(x.title,70))),t.xongThieu?'Máy chủ chỉ còn giữ 15 việc xong gần nhất, không đủ để đếm khung giờ này.':'Không có việc nào xong trong khung giờ này.')
    +muc('Chờ anh duyệt',t.duyet.length+t.qd,t.duyet.slice(0,6).map(w=>HM.esc(w.text)).concat(t.qd?[t.qd+' quyết định của quản lý chờ anh']:[]),'Không có gì chờ duyệt.')
    +muc('Ai lấy tài liệu nào',t.lay,t.layDs.slice(0,8).map(d=>HM.esc(d.ban)+' lấy '+HM.esc(d.ten)+' lúc '+HM.gio(d.luc)),t.layThieu?'Máy chủ chỉ còn giữ 500 lần lấy gần nhất, không đủ để đếm khung giờ này.':'Không ai lấy tài liệu.')
    +muc('Sự cố đang mở',t.loi,t.loiDs.slice(0,6).map(w=>HM.esc(w.text)),'Không có sự cố mức cao.')+'</div>'}
/* ---------- chuyển động ---------- */
for(let i=0;i<820;i++){const u=Math.random();BD.hat.push({r:Math.sqrt(-2*Math.log(1-u*.997))*72,a:Math.random()*6.283,v:(Math.random()-.5)*.05+.012,
  s:.8+Math.random()*1.8,o:.35+Math.random()*.6,n:.5+Math.random()*2,f:Math.random()*6.283,m:['#fff4e6','#ffd9a8','#ff9f43','#ffb86b','#ffffff'][i%5]})}
function bdKhung(w,h){const k=Math.min(w/BD_W,h/BD_H);return{k,ox:(w-BD_W*k)/2,oy:(h-BD_H*k)/2}}      /* SVG vẽ kiểu "vừa khung": tỉ lệ và lề để canvas khớp toạ độ */
function bdVeHat(t){const c=BD.goc&&BD.goc.querySelector('#bd-hat');if(!c)return;const w=c.clientWidth,h=c.clientHeight;if(!w||!h)return;
  const dp=Math.min(2,window.devicePixelRatio||1);if(c.width!==Math.round(w*dp)||c.height!==Math.round(h*dp)){c.width=Math.round(w*dp);c.height=Math.round(h*dp)}
  const x=c.getContext('2d'),K=bdKhung(w,h),cx=K.ox+BD_CX*K.k,cy=K.oy+BD_CY*K.k,q=t/1000;x.setTransform(dp,0,0,dp,0,0);x.clearRect(0,0,w,h);
  x.font='10px ui-monospace,Consolas,monospace';x.fillStyle='rgba(255,255,255,.075)';      /* chữ mờ tên việc và kỹ năng thật, trôi lên chậm ở hai dải */
  BD.chu.forEach((s,i)=>{x.fillText(s,(i%2?w*.7:w*.03)+(i*29%40),((i*57-q*5)%h+h)%h)});
  const th=.5+.5*Math.sin(q*1.2566);      /* đám mây tâm thở chu kỳ 5 giây: dày lại, nở ra rồi thưa */
  BD.hat.forEach((p,i)=>{if(BD.muc<3&&i%3)return;const a=p.a+q*(p.v+.35/(p.r+10)),r=p.r*K.k*(.9+.12*th)*(1+.05*Math.sin(q*.4+p.f));      /* hạt trong quay nhanh hơn hạt ngoài: xoáy xoắn; hạ bậc: một phần ba số hạt */
    const nh=Math.sin(q*p.n*2.3+p.f*7)>.985,s=nh?p.s*1.8:p.s;      /* thỉnh thoảng một hạt nháy */
    x.globalAlpha=nh?1:p.o*(.45+.55*Math.sin(q*p.n+p.f))*(.55+.45*th);x.fillStyle=p.m;x.fillRect(cx+r*Math.cos(a)-s/2,cy+r*Math.sin(a)-s/2,s,s)});
  /* chốt sáng chạy trên đường: tâm ra nút, nút ra đầu tia khi nhóm có việc đang làm hay vừa có việc, sự kiện; im thì một chốt chậm */
  x.fillStyle='#ffe6c4';const P=(ax,ay,bx,by,u,al,z)=>{x.globalAlpha=al*Math.sin(Math.PI*u);x.beginPath();x.arc(ax+(bx-ax)*u,ay+(by-ay)*u,z,0,6.283);x.fill()};
  BD.nut.forEach((n,i)=>{const l=BD.lech[i]||[0,0],nx=K.ox+(BD.pos[i][0]+l[0])*K.k,ny=K.oy+(BD.pos[i][1]+l[1])*K.k,tuoi=(t-(BD.loe[i]||-1e9))/1400,hd=n.dong||tuoi<4,so=hd?(BD.muc>2?3:1):1;
    for(let k=0;k<so;k++)P(cx,cy,nx,ny,(q/(hd?1.6:4.5)+k/so+i*.37)%1,hd?.95:.45,hd?2.2:1.5);
    if(hd)n.ra.forEach((r,j)=>{if(j%4!==Math.floor(q)%4)return;P(nx,ny,nx+r.dx*r.s*K.k,ny+r.dy*r.s*K.k,(q*1.1+j*.13)%1,.85,1.4)});
    if(tuoi<1){x.globalAlpha=(1-tuoi)*.8;x.strokeStyle='#ffd9a8';x.lineWidth=2*(1-tuoi)+.5;x.beginPath();x.arc(nx,ny,(20+46*tuoi)*K.k,0,6.283);x.stroke()}});      /* gợn sóng lan ra */
  x.globalAlpha=1}
const BD_DO={ky:.7,chung:.45,tep:.75};      /* độ mờ gốc của chấm theo loại (khớp ban-do.css); nhịp nháy nhân lên */
/* gom phần tử để thở sau mỗi lần vẽ đồ thị: mỗi tia một tần số 0,3-0,8 Hz, một pha, một biên độ 8-20% chiều dài (số cố định theo chỉ số) */
function bdGan(){const sao=BD.goc&&BD.goc.querySelector('#bd-sao');BD.nut=[];BD.tia=[];if(!sao)return;
  sao.querySelectorAll('.bd-nut').forEach((g,i)=>{const p=BD.pos[i],n={g,dong:g.classList.contains('dong'),tia:g.querySelector('.bd-tia'),vong:g.querySelector('.bd-vong'),quang:g.querySelector('.bd-quang'),ra:[]};
    g.querySelectorAll('.bd-ra').forEach((e,j)=>{const c=e.lastElementChild,k=/matrix\(([\d.]+)/.exec(e.getAttribute('transform')||''),r={e,c,x:p[0],y:p[1],dx:+c.getAttribute('cx')-p[0],dy:+c.getAttribute('cy')-p[1],s:k?+k[1]:1,
      o:BD_DO[c.classList[1]]||1,
      f:6.283*(.3+.5*bdNgau(i+7,j)),ph:6.283*bdNgau(i,j+31),a:.08+.12*bdNgau(i+3,j+5),f2:6.283*(.2+.6*bdNgau(i+11,j)),ph2:6.283*bdNgau(j,i+13)};n.ra.push(r);BD.tia.push(r)});
    BD.nut.push(n)})}
/* nhịp thở mỗi khung: nút trôi tự nhiên (tổng sóng lệch tần, không quay tròn), vòng nút và quầng sáng phồng xẹp, mỗi tia dài ngắn riêng.
   Hạ bậc: 1 chỉ một phần ba số tia thở, 0 không trôi không thở tia; nút vẫn thở */
function bdTho(t){const q=t/1000,troi=BD.muc>0;
  BD.nut.forEach((n,i)=>{const dx=troi?5*Math.sin(q*.23+i*1.7)+3*Math.sin(q*.61+i*4.1):0,dy=troi?5*Math.sin(q*.19+i*2.9)+3*Math.sin(q*.53+i*.7):0;BD.lech[i]=[dx,dy];
    n.g.setAttribute('transform','translate('+dx.toFixed(2)+' '+dy.toFixed(2)+')');n.tia.setAttribute('x1',(BD_CX-dx).toFixed(2));n.tia.setAttribute('y1',(BD_CY-dy).toFixed(2));
    const tieu=i===BD.tieu,tuoi=(t-(BD.loe[i]||-1e9))/1400,loe=tuoi<1?1-tuoi:0;
    n.vong.setAttribute('r',(18*(1+(tieu?.045:.025)*Math.sin(q*(tieu?2.2:1.5)+i*1.3))+4*loe).toFixed(2));
    n.quang.style.opacity=(Math.min(.9,.1+.08*Math.sin(q*1.05+i*2.1)+(tieu?.14:0)+.6*loe).toFixed(3))});      /* style, không phải thuộc tính: CSS của lớp đè thuộc tính trình bày SVG */
  if(troi)BD.tia.forEach((r,j)=>{if(BD.muc<2&&j%3)return;const s=1+r.a*Math.sin(q*r.f+r.ph);r.s=s;
    r.e.setAttribute('transform','matrix('+s.toFixed(4)+' 0 0 '+s.toFixed(4)+' '+(r.x*(1-s)).toFixed(2)+' '+(r.y*(1-s)).toFixed(2)+')');
    r.c.style.opacity=(r.o*(.55+.45*Math.sin(q*r.f2+r.ph2))).toFixed(2)})}
function bdDanh(i){const goc=BD.goc;if(!goc)return;
  goc.querySelectorAll('.tieu').forEach(n=>n.classList.remove('tieu'));goc.querySelectorAll('.bd-pb-ds>.sang').forEach(n=>n.classList.remove('sang'));
  const g=goc.querySelector('#bd-sao .bd-nut[data-i="'+i+'"]'),b=goc.querySelector('.bd-pb[data-i="'+i+'"]');if(g)g.classList.add('tieu');if(b)b.parentNode.classList.add('tieu');
  goc.querySelector('.bd-giua').classList.toggle('co-tieu',!!b);BD.hang=-1;BD.ds=b?[].slice.call(b.querySelectorAll('.bd-pb-ds>span:not(.hm-mo)')):[]}
function bdTieu(t){if(!BD.N)return;const i=BD.giu>=0?BD.giu:Math.floor(t/5000)%BD.N;
  if(i!==BD.tieu){BD.tieu=i;BD.luc=t;bdDanh(i)}
  const ds=BD.ds;if(!ds.length)return;const h=Math.floor((t-BD.luc)/1000)%ds.length;      /* từng dòng trợ lý sáng lên, mỗi dòng một giây */
  if(h!==BD.hang){BD.hang=h;ds.forEach((d,j)=>d.classList.toggle('sang',j===h))}}
function bdDem(t){BD.dem=BD.dem.filter(d=>{if(!d.t)d.t=t;const b=BD.goc&&BD.goc.querySelector('[data-hm-so="'+d.i+'"]'),p=Math.min(1,(t-d.t)/800);
  if(b)b.textContent=String(Math.round(d.tu+(d.den-d.tu)*(1-Math.pow(1-p,3))));return p<1&&!!b})}
const bdXongDem=()=>{BD.dem.forEach(d=>{const b=BD.goc&&BD.goc.querySelector('[data-hm-so="'+d.i+'"]');if(b)b.textContent=String(d.den)});BD.dem=[]};      /* vòng dừng giữa lúc đếm: ghi luôn số cuối */
const bdTrangThai=v=>{if(BD.goc)BD.goc.dataset.chuyenDong=v};
/* đo khung hình: trung vị thời gian giữa hai khung, bỏ khung trễ quá 250 ms (tab ẩn, chuyển cửa sổ) */
const bdTrungVi=ds=>{const a=ds.filter(d=>d>0&&d<250).sort((x,y)=>x-y);return a.length?a[a.length>>1]:0};
const BD_LY=['không trôi đồ thị','ít tia','ít hạt'];
/* đổi bậc hiệu ứng: lớp trên .bd cho CSS, chip "Hiệu ứng: nhẹ" ở dải Đầu vào (bấm xem lý do); không báo lỗi */
function bdMuc(m,t){const goc=BD.goc;BD.muc=Math.max(0,Math.min(3,m));BD.doiLuc=t;BD.doTu=0;BD.mau=[];if(!goc)return;
  const bd=goc.firstElementChild;bd.classList.toggle('it-tia',BD.muc<=1);bd.classList.toggle('nhe',BD.muc===0);goc.dataset.muc=BD.muc;
  bdChip()}
const bdBot=()=>HM.botCD.matches&&!BD.tay;      /* đứng yên chỉ khi Windows bớt chuyển động và anh đã bấm tắt trên trình duyệt này */
function bdChip(){const c=HM.$('bd-hu');if(!c)return;const os=HM.botCD.matches,tat=os&&!BD.tay,an=BD.muc===3&&!os;
  if(an&&!c.hidden){if(c.contains(document.activeElement))document.activeElement.blur();HM.$('bd-hu-ly').hidden=true;HM.$('bd-hu-nut').setAttribute('aria-expanded','false')}
  if(c.hidden!==an){c.hidden=an;const v=BD.goc.querySelector('.bd-vao');BD.goc.firstElementChild.style.setProperty('--bd-vao-h',v.offsetHeight+'px')}      /* dải Đầu vào đổi cao: đồ thị khớp ngay */
  HM.$('bd-hu-nut').textContent='Hiệu ứng: '+(tat?'tắt':BD.muc<3?'nhẹ':'bật');BD.goc.firstElementChild.classList.toggle('bat-tay',BD.tay);
  HM.$('bd-hu-chu').textContent=tat?'Đã tắt hiệu ứng trên trình duyệt này, theo chế độ bớt chuyển động của Windows.'
    :(BD.muc<3?(BD.fps?'Máy vẽ khoảng '+Math.round(BD.fps)+' khung/giây (cần 27)':'Máy yếu')+' nên bớt hiệu ứng: '+BD_LY.slice(BD.muc).reverse().join(', ')+'. Tự thử lại sau 60 giây; soi nhóm và dòng sáng vẫn chạy. ':'')
    +(os?'Trang điều hành vẫn chạy hiệu ứng dù Windows bật bớt chuyển động (người điều hành chọn); tắt thì chỉ trình duyệt này đứng yên.':'');
  const d=HM.$('bd-hu-doi');d.hidden=!os;d.textContent=BD.tay?'Tắt hiệu ứng (theo Windows)':'Bật lại hiệu ứng'}
function bdDo(t){      /* chỉ đo khi tab hiện và cửa sổ có tiêu điểm, sau 3 giây đầu; mỗi lần đo 5 giây */
  const duoc=document.visibilityState==='visible'&&(!document.hasFocus||document.hasFocus())&&t-BD.batDau>=3000;
  if(!duoc||!BD.tr){BD.tr=t;BD.doTu=0;BD.mau=[];return}
  BD.mau.push(t-BD.tr);BD.tr=t;if(!BD.doTu)BD.doTu=t;
  if(t-BD.doTu>=5000){const m=BD.mau.length>=30?bdTrungVi(BD.mau):0;BD.fps=m?1000/m:BD.mau.length*1000/(t-BD.doTu);BD.doTu=0;BD.mau=[];      /* dưới 6 khung/giây: đếm thẳng */
    if(BD.fps<27&&BD.muc>0)bdMuc(BD.muc-1,t)}      /* 27: máy khoá 30 khung/giây (tiết kiệm pin, màn 30 Hz) không bị hạ nhầm */
  if(BD.muc<BD.tran&&t-BD.doiLuc>=60000)bdMuc(BD.muc+1,t)}      /* thử lại bậc cao hơn; vẫn chậm thì 5 giây sau tự hạ */
function bdVong(t){BD.chay=0;const goc=BD.goc;
  if(!goc||BD.dung||document.hidden||bdBot()||!goc.offsetParent){bdXongDem();bdTrangThai('dung');return}
  if(!goc.dataset.daChay)goc.dataset.daChay='1';      /* dấu cho bài kiểm: vòng đã chạy ít nhất một khung */
  if(t-BD.ve>=33){BD.ve=t;bdTho(t);if(BD.muc||t-BD.vh>=200){BD.vh=t;bdVeHat(t)}}bdTieu(t);bdDem(t);bdDo(t);      /* thở và đám hạt 30 lần mỗi giây; bậc 0 đám hạt năm lần */
  BD.chay=requestAnimationFrame(bdVong)}
function bdChay(){const goc=BD.goc;if(BD.chay||!goc)return;
  if(bdBot()||document.hidden||BD.dung){bdVeHat(0);bdTrangThai('dung');return}
  BD.batDau=performance.now();BD.tr=0;bdTrangThai('chay');BD.chay=requestAnimationFrame(bdVong)}
/* phóng to một nút (0,7 giây qua transition của CSS): nút về giữa khung; Esc, bấm nền hay bấm lại nút thì thu */
function bdZoom(i){const z=BD.goc&&BD.goc.querySelector('.bd-zoom'),p=BD.pos[i];if(!z)return;BD.zoom=p?i:-1;
  if(!p){z.style.transform='';if(!BD.muc||bdBot())z.parentNode.classList.remove('zoom');return}
  z.parentNode.classList.add('zoom');const w=z.clientWidth,h=z.clientHeight,K=bdKhung(w,h),px=K.ox+p[0]*K.k,py=K.oy+p[1]*K.k;
  z.style.transformOrigin=px.toFixed(1)+'px '+py.toFixed(1)+'px';z.style.transform='translate('+(w/2-px).toFixed(1)+'px,'+(h/2-py).toFixed(1)+'px) scale(1.9)'}
const bdSoi=i=>{BD.giu=i;if(!BD.chay){BD.tieu=i;bdDanh(i)}};      /* rê chuột hay Tab lên nút, thẻ: soi nhóm đó; thôi thì vòng tự soi tiếp */
const BD_KHUNG='<div class="bd" id="bd">'
  +'<section class="bd-vao" aria-labelledby="bd-vao-t">'+HM.ui.nhan('Đầu vào','nguồn máy chủ đang đọc','bd-vao-t')+'<ul id="bd-vao" class="bd-vao-ds"></ul>'
  +'<p class="bd-hu" id="bd-hu" hidden><button type="button" class="dna-chip hm-chip" id="bd-hu-nut" aria-expanded="false" aria-controls="bd-hu-ly">Hiệu ứng: nhẹ</button> <span class="hm-mo" id="bd-hu-ly" hidden><span id="bd-hu-chu"></span> <button type="button" class="dna-chip hm-chip" id="bd-hu-doi" hidden></button></span></p>'
  +'<i class="bd-mui" aria-hidden="true"></i></section>'
  +'<div class="bd-giua"><ul class="bd-cot trai" id="bd-trai" aria-label="Nhóm trợ lý bên trái"></ul>'
  +'<div class="bd-sao-o"><div class="bd-zoom"><canvas id="bd-hat" aria-hidden="true"></canvas><svg id="bd-sao" viewBox="0 0 '+BD_W+' '+BD_H+'" role="img" aria-label="Đồ thị công ty: đầu não ở tâm, mỗi nút một nhóm trợ lý theo vai, nút KB là kho tri thức; mỗi tia là một trợ lý, bàn, việc hay kỹ năng thật của nhóm"></svg></div></div>'
  +'<ul class="bd-cot phai" id="bd-phai" aria-label="Nhóm trợ lý bên phải"></ul></div>'
  +'<div class="bd-duoi"><section class="dna-the" aria-labelledby="bd-so-t">'+HM.ui.nhan('Bảng điểm','đo thật từ máy chủ','bd-so-t')+'<div class="bd-so" id="bd-so"></div></section>'
  +'<section class="dna-the" aria-labelledby="bd-can-t">'+HM.ui.nhan('Cần anh duyệt','','bd-can-t')+'<div class="bd-can-ds" id="bd-can"></div></section>'
  +'<section class="dna-the" aria-labelledby="bd-nk-t">'+HM.ui.nhan('Nhật ký agent','việc và sự kiện máy chủ','bd-nk-t')+'<div id="bd-nk"></div>'+HM.ui.nut('Mở nhật ký',{du:{'bd-mo':'nhat-ky'}})+'</section>'
  +'<section class="dna-the" aria-labelledby="bd-qt-t">'+HM.ui.nhan('Quy trình viết sẵn','kỹ năng theo vai','bd-qt-t')+'<ul class="bd-qt" id="bd-qt"></ul>'+HM.ui.nut('Mở kho tài liệu',{du:{'bd-mo':'tai-lieu'}})+'</section></div>'
  /* màn không có ô riêng trên bản đồ: lối vào ở hàng này, chỉ màn đã đăng ký mới hiện */
  +'<p class="bd-mo-them" id="bd-mo-them"></p></div>';
const BD_THEM=[['tong-quan','Tổng quan'],['bao-cao','Báo cáo điều hành'],['an-giang','An Giang'],['ke-toan','Kế toán'],['dinh-ky','Việc định kỳ'],['ai-tai-lieu','AI tài liệu']];
HM.dangKy({ten:'ban-do',nhan:'Bản đồ công ty',goc:true,
  mount(goc,api,dh){BD.goc=goc;BD.dh=dh;goc.innerHTML=BD_KHUNG;const bd=goc.firstElementChild;
    HM.$('bd-mo-them').innerHTML=BD_THEM.filter(x=>HM.man[x[0]]).map(x=>HM.ui.nut(x[1],{du:{'bd-mo':x[0]}})).join('');   /* lúc mount mọi màn đã đăng ký */
    bd.addEventListener('click',e=>{const m=e.target.closest('[data-bd-mo]');if(m){dh.mo(m.dataset.bdMo,m.dataset.bdTham||'');return}
      if(e.target.closest('#bd-sao')){const n=e.target.closest('.bd-nut'),i=n?+n.dataset.i:-1;bdZoom(i===BD.zoom?-1:i);bdSoi(BD.zoom)}});
    bd.addEventListener('mouseover',e=>{const n=e.target.closest('#bd-sao .bd-nut,.bd-pb');if(n)bdSoi(+n.dataset.i)});
    bd.addEventListener('mouseout',e=>{const n=e.target.closest('#bd-sao .bd-nut,.bd-pb');if(n&&!n.contains(e.relatedTarget))bdSoi(BD.zoom>=0?BD.zoom:-1)});
    bd.addEventListener('focusin',e=>{const n=e.target.closest('.bd-pb');if(n)bdSoi(+n.dataset.i)});
    bd.addEventListener('focusout',e=>{if(e.target.closest('.bd-pb'))bdSoi(BD.zoom>=0?BD.zoom:-1)});
    bd.querySelector('.bd-zoom').addEventListener('transitionend',e=>{if(BD.zoom<0&&e.propertyName==='transform')e.currentTarget.parentNode.classList.remove('zoom')});      /* thu xong mới bỏ khung cắt */
    document.addEventListener('keydown',e=>{if(e.key==='Escape'&&BD.zoom>=0&&!BD.dung){e.preventDefault();bdZoom(-1);bdSoi(-1)}});
    const boDo=()=>{BD.tr=0;BD.doTu=0;BD.mau=[]};      /* trang ẩn, cửa sổ mất tiêu điểm: không tính vào số khung hình */
    document.addEventListener('visibilitychange',()=>{boDo();if(!document.hidden)bdChay()});addEventListener('blur',boDo);addEventListener('focus',boDo);
    HM.$('bd-hu-nut').addEventListener('click',e=>{const ly=HM.$('bd-hu-ly');ly.hidden=!ly.hidden;e.currentTarget.setAttribute('aria-expanded',String(!ly.hidden))});
    HM.$('bd-hu-doi').addEventListener('click',()=>{BD.tay=!BD.tay;try{BD.tay?localStorage.removeItem('hm-hieu-ung'):localStorage.setItem('hm-hieu-ung','tat')}catch(e){}bdChip();bdChay()});
    bdMuc(BD.muc,0);
    if(HM.botCD.addEventListener)HM.botCD.addEventListener('change',()=>{bdChip();bdChay()});
    BD.bo=api.nghe(s=>{try{bdVeTrang(s)}catch(e){HM.baoLoi(e,'Bản đồ công ty')}})},
  unmount(){if(BD.bo)BD.bo();BD.bo=null},
  dung(){BD.dung=true},      /* có màn khác phủ lên: vòng tự dừng ở khung kế */
  tiep(){BD.dung=false;bdChay()},
  /* bảng lệnh: mỗi nhóm trợ lý và mỗi bàn mở thẳng màn của nó */
  lenh(s,api,dh){return BD.G.map(g=>({nhan:g.ten,phu:'Nhóm trợ lý',tu:g.ma,chay:()=>dh.mo('phong-ban',g.ma)}))
    .concat((s.staff||[]).map(u=>({nhan:bdTenBan(s,u.name),phu:'Bàn',tu:u.name,chay:()=>dh.mo('ban-lam-viec',u.name)})))}
});
/* bản tin 7 giờ sáng: một màn riêng #/man/ban-tin, in được */
HM.dangKy({ten:'ban-tin',nhan:'Bản tin 7 giờ sáng',nhom:'Điều hành',tu:'ban tin sang bao cao in',
  mount(goc,api){goc.innerHTML='<p>'+HM.ui.nut('In bản tin',{icon:'in',du:{'bd-in':'1'}})+'</p><div id="bd-tin-noi"></div>';
    goc.querySelector('[data-bd-in]').addEventListener('click',()=>window.print());
    this.bo=api.nghe(s=>{try{HM.dat(goc.querySelector('#bd-tin-noi'),bdVeTin(s))}catch(e){HM.baoLoi(e,'Bản tin 7 giờ sáng')}})},
  unmount(){if(this.bo)this.bo()}
});
