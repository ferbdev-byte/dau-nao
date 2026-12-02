/* ================= Bản đồ công ty (B38): màn mặc định mới của máy chủ, sau cờ GIAO_DIEN_HOST_MOI (du-lieu.js) =================
   Cả công ty trên một tấm, ngôn ngữ DNA (css/dna.css): Đầu vào ở trên; giữa là đồ thị toả tia, đầu não ở tâm, mỗi nút là một nhóm trợ lý theo vai
   (vai do công ty soạn) và nút KB là kho tri thức, chùm điểm quanh nút là các trợ lý (sáng: bàn đang trực, mờ: vắng, đỏ: lỗi); hai bên là thẻ từng nhóm;
   dưới là số liệu, Cần anh duyệt, nhật ký, cây kho tri thức. Chỉ số đo được từ /api/state, thiếu thì ghi chưa có; không số mẫu.
   Vẽ lại DOM khi số liệu đổi (so chuỗi trước khi ghi); chuyển động nền chạy trong một vòng vẽ riêng (khối 38e bên dưới). Máy yếu (≤ 2 nhân, ?giam=1) bỏ chùm điểm
   và chuyển động. Bản tin sáng có địa chỉ riêng /#ban-tin để mở hay in. */
const bdCu={},bdEv=[],bdNhe=(navigator.hardwareConcurrency||4)<=2||/[?&]giam=1/.test(location.search);
/* trạng thái chuyển động (38e): vòng vẽ, đám hạt, chữ mờ, nút đang được soi, toạ độ nút, số đang đếm lên */
const bdA={ve:0,ds:[],chay:0,yeu:bdNhe,hat:[],chu:[],N:0,pos:[],tieu:-1,luc:0,giu:-1,hang:-1,so:{},dem:[],doTu:0,khung:0,nk:0,zoom:-1};
function bdDat(id,h){if(bdCu[id]===h)return;bdCu[id]=h;const el=$(id);if(!el)return;
  const f=document.activeElement,k=f&&el.contains(f)&&f.dataset?f.dataset.bdKhoa:'';el.innerHTML=h;      /* vẽ lại không làm mất chỗ đang chọn bằng bàn phím */
  if(k){const b=el.querySelector('[data-bd-khoa="'+(window.CSS&&CSS.escape?CSS.escape(k):k)+'"]');if(b)b.focus({preventScroll:true})}}
const bdLop=st=>st==='ready'?'ok':st==='loi'?'loi':st==='wait'?'cho':'tat';
const bdMau=i=>'var(--dna-p'+(i%8+1)+')';
const bdSo=v=>Number(v)||0;
/* mốc bản tin sáng: 7 giờ sáng gần nhất đã qua; bản tin là 24 giờ trước mốc đó */
function bdMoc(now){const d=new Date(now*1000);d.setHours(7,0,0,0);if(d.getTime()>now*1000)d.setDate(d.getDate()-1);return d.getTime()/1000}
const bdNgay=t=>{const d=new Date(t*1000);return p2(d.getDate())+'/'+p2(d.getMonth()+1)};
function bdBan(u){
  const rm=ownerOf[u.name];if((u.may_nay&&u.may_nay.van_de||[]).length)return'loi';
  return(rm&&LS[rm.id]&&LS[rm.id].online)||(u.agents||[]).some(a=>a.active)?'ready':'off';
}
/* nhóm trợ lý theo vai: mỗi vai công ty soạn một nhóm, trợ lý chưa có vai vào nhóm chung */
/* tên bàn cho người đọc: thư mục của đội trợ lý máy chủ là tên kỹ thuật, gọi là Trợ lý máy chủ */
const bdTenBan=(s,n)=>s.doi_may&&s.doi_may.nguoi&&n===s.doi_may.nguoi?'Trợ lý máy chủ':n;
function bdNhom(s){
  const ds=(s.vai||[]).map(v=>({ma:v.name,ten:v.ten||String(v.name).replace(/-/g,' '),mo_ta:v.desc||'',ky:v.skills||[],tl:[]})),theo={};
  ds.forEach(g=>{theo[g.ma]=g});
  const T=s.tasks||[];
  (s.staff||[]).forEach(u=>{const tt=bdBan(u);(u.agents||[]).forEach(a=>{const m=a.vai||'';
    if(!theo[m]){theo[m]={ma:m,ten:m?m.replace(/-/g,' '):'Trợ lý chung',mo_ta:m?'':'Trợ lý chưa nhận vai nào',ky:[],tl:[]};ds.push(theo[m])}
    const viec=T.find(t=>t.state==='dang-lam'&&t.staff===u.name&&(!t.agent||t.agent===a.name));
    theo[m].tl.push({goc:u.name,ban:bdTenBan(s,u.name),ten:a.name,tt:tt==='loi'?'loi':a.active&&tt==='ready'?'ready':'off',viec:viec?String(viec.title||''):'',cho:a.viec||'',ky:a.ky_nang||[]})})});
  return ds;
}
function bdSao(s,G){
  const W=640,H=560,cx=W/2,cy=H/2,R=176,N=G.length+1,f=n=>n.toFixed(1),ml=s.muc_luc||{};
  let o='<defs><radialGradient id="bd-tam-sang"><stop offset="0" stop-color="#fff" stop-opacity=".9"/><stop offset=".35" stop-color="#ffd9a8" stop-opacity=".35"/><stop offset="1" stop-color="#ff9f43" stop-opacity="0"/></radialGradient></defs>';
  const nut=G.concat([{ma:'kb',ten:'Kho tri thức',kb:true,tl:Array.from({length:Math.min(18,Object.keys(ml.muc||{}).length+(s.vai||[]).length+(s.skills||[]).length)},()=>({tt:'kb'}))}]);
  bdA.N=nut.length;bdA.pos=[];
  nut.forEach((g,i)=>{const a=-Math.PI/2+i*2*Math.PI/N,x=cx+R*Math.cos(a),y=cy+R*Math.sin(a),mau=g.kb?'var(--dna-chu2)':bdMau(i),chay=!bdNhe&&g.tl.some(t=>t.viec);
    bdA.pos.push([x,y]);o+='<g class="bd-nut'+(chay?' dong':'')+'" data-i="'+i+'" style="--mau:'+mau+'"><line class="bd-tia" x1="'+cx+'" y1="'+cy+'" x2="'+f(x)+'" y2="'+f(y)+'"/>';
    if(!bdNhe){const n=g.tl.length,sp=Math.min(.2,1.3/Math.max(1,n));
      g.tl.forEach((t,j)=>{const b=a+(j-(n-1)/2)*sp,d=44+(j%3)*15,px=x+d*Math.cos(b),py=y+d*Math.sin(b);
        o+='<line class="bd-soi" x1="'+f(x)+'" y1="'+f(y)+'" x2="'+f(px)+'" y2="'+f(py)+'"/><circle class="bd-diem '+bdLop(t.tt)+'" cx="'+f(px)+'" cy="'+f(py)+'" r="4"><title>'+esc(t.ban||'')+'</title></circle>'});
      const k=(g.ky||[]).length,ks=Math.min(.16,1.6/Math.max(1,k));      /* kỹ năng thật của vai: điểm nhỏ ở vòng ngoài */
      for(let j=0;j<k;j++){const b=a+(j-(k-1)/2)*ks,px=x+(n?82:46)*Math.cos(b),py=y+(n?82:46)*Math.sin(b);o+='<circle class="bd-ky" cx="'+f(px)+'" cy="'+f(py)+'" r="1.8"/>'}}
    o+='<circle class="bd-vong" cx="'+f(x)+'" cy="'+f(y)+'" r="17"/><text class="bd-so-nut" x="'+f(x)+'" y="'+f(y+4)+'">'+(g.kb?'KB':p2(i+1))+'</text>';
    const c=Math.cos(a),ngang=Math.abs(c)>.5,lx=ngang?x-26*Math.sign(c):x,ly=ngang?y+4:y-34*Math.sin(a)+4;   /* tên nút ở phía trong (về tâm): chùm điểm toả ra ngoài, tên không bị điểm đè hay tràn sang thẻ */
    o+='<text class="bd-ten-nut" x="'+f(lx)+'" y="'+f(ly)+'" text-anchor="'+(ngang?(c<0?'start':'end'):'middle')+'">'+esc(String(g.ten).toUpperCase())+'</text></g>'});
  /* tâm: đầu não, mỗi bàn một điểm quanh tâm */
  o+='<circle cx="'+cx+'" cy="'+cy+'" r="58" fill="url(#bd-tam-sang)"/>';
  (s.staff||[]).forEach((u,i,A)=>{const a=i*2*Math.PI/Math.max(1,A.length)+.4,r=24+(i%2)*10;o+='<circle class="bd-diem '+bdLop(bdBan(u))+'" cx="'+f(cx+r*Math.cos(a))+'" cy="'+f(cy+r*Math.sin(a))+'" r="4.5"><title>'+esc(bdTenBan(s,u.name))+'</title></circle>'});
  o+='<text class="bd-tam-chu" x="'+cx+'" y="'+(cy+62)+'">ĐẦU NÃO</text>';
  return o;
}
/* lỗi ở bản đồ: báo ngay trong bản đồ và ghi nhật ký trang, không làm hỏng các màn khác, không rời về màn cũ */
function bdLoi(e){try{log('sys','Bản đồ công ty gặp lỗi: '+String(e&&e.message||e))}catch(x){}const el=$('bd-loi');if(el){el.hidden=false;el.textContent='Bản đồ gặp lỗi khi vẽ: '+String(e&&e.message||e)+'. Các màn khác vẫn dùng được; báo lại cho người phụ trách máy chủ.'}}
function veBanDo(){
  const s=LIVE,el=$('bd');if(!live||!s||s.tram||s.cong_khai||!el||el.hidden)return;
  el.classList.toggle('nhe',bdA.yeu);
  /* nhật ký: gom sự kiện qua các lượt hỏi (mỗi lượt máy chủ chỉ gửi sự kiện mới) */
  (s.events||[]).forEach(e=>{if(!bdEv.length||e.id>bdEv[bdEv.length-1].id)bdEv.push(e)});if(bdEv.length>60)bdEv.splice(0,bdEv.length-60);
  const vuaCo=ma=>bdEv.some(e=>e.kind==='phong'&&e.phong===ma&&(s.now||0)-e.t<60);      /* phòng vừa có việc thật trong một phút */
  const T=s.tasks||[],lam=T.filter(t=>t.state==='dang-lam').length,cho=T.filter(t=>t.state==='cho').length,b=s.brain||{},g=s.goi_ai||{},ml=s.muc_luc||{};
  /* ---- đầu vào: Bàn Việc, Claude, rồi các toà và phòng ban máy chủ khai (không viết cứng phòng nào) ---- */
  const banTruc=(s.staff||[]).filter(u=>bdBan(u)==='ready').length,ph=(s.tu_phat_hanh||{}).luot||{},banPB=ph.dang||(s.tai_ban_viec&&s.tai_ban_viec.phien_ban)||0;
  const vao=[{ma:'ban-viec',ten:'Bàn Việc',st:banTruc?'ready':'wait',phu:banTruc+'/'+(s.staff||[]).length+' bàn trực'+(banPB?' · bản '+bdSo(banPB):''),the:'nv'},
    {ma:'brain',ten:'Claude',st:!b.cli?'off':g.tran&&g.so>=g.tran?'loi':'ready',phu:!b.cli?'chưa cài':g.tran?bdSo(g.so)+'/'+bdSo(g.tran)+' lượt hôm nay':(b.busy?'đang trả lời':'chờ lệnh'),the:'pb',chon:'brain',chay:!!(b.busy||b.active)}]
    .concat((s.toa||[]).concat(phongLoc(s.phong)).filter(d=>E[d.ma]&&LS[d.ma]).map(d=>{const l=LS[d.ma];return{ma:d.ma,ten:E[d.ma].name,st:l.off?'off':l.st,phu:l.pill||l.text||'',the:'pb',chon:d.ma,chay:vuaCo(d.ma)}}));
  bdDat('bd-vao',vao.map(v=>'<li><button type="button" class="dna-chip'+(v.st==='off'?' tat':'')+(v.chay?' dang':'')+'" data-bd-khoa="v-'+esc(v.ma)+'" data-bd-the="'+v.the+'"'+(v.chon?' data-bd-chon="'+esc(v.chon)+'"':'')+' title="'+esc(v.ten+': '+v.phu)+'">'
    +'<i class="dna-cham '+bdLop(v.st)+(v.chay&&!bdNhe?' chay':'')+'" aria-hidden="true"></i>'+esc(v.ten)+(v.phu?'<small>'+esc(short(v.phu,34))+'</small>':'')+'</button></li>').join(''));
  /* ---- đồ thị toả tia và thẻ nhóm hai bên ---- */
  const G=bdNhom(s);
  bdDat('bd-sao',bdSao(s,G));
  const the=(g,i)=>{const dang=g.tl.filter(t=>t.viec),ban=[...new Set(g.tl.map(t=>t.goc))],chon=ban.length&&ownerOf[ban[0]]?ownerOf[ban[0]].id:'';
    return'<li><button type="button" class="dna-the bam bd-pb" style="--mau:'+bdMau(i)+'" data-bd-i="'+i+'" data-bd-khoa="g-'+esc(g.ma)+'" data-bd-the="'+(chon?'nv':'pb')+'" data-bd-chon="'+esc(chon||'brain')+'">'
      +'<span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><span class="dna-nhan">'+p2(i+1)+' '+esc(g.ten)+'</span><em>'+g.tl.length+' trợ lý</em></span>'
      +(g.mo_ta?'<span class="bd-pb-mo">'+esc(short(g.mo_ta,70))+'</span>':'')
      +'<span class="bd-pb-ds">'+(g.tl.length?g.tl.slice(0,4).map(t=>'<span><i class="dna-cham '+bdLop(t.tt)+'" aria-hidden="true"></i>'+esc(t.ban)+' · '+esc(t.viec?short(t.viec,40):t.cho||'chờ việc')+'</span>').join(''):'<span class="bd-mo">Chưa bàn nào có trợ lý giữ vai này</span>')+'</span>'
      +'<span class="bd-pb-mo">'+(g.ky.length?g.ky.length+' kỹ năng':'Chưa có kỹ năng')+(ban.length?' · '+ban.length+' bàn':'')+(dang.length?' · '+dang.length+' việc đang làm':'')+'</span></button></li>'};
  bdDat('bd-trai',G.map((g,i)=>i%2?'':the(g,i)).join(''));
  bdDat('bd-phai',G.map((g,i)=>i%2?the(g,i):'').join(''));
  /* ---- số liệu ---- */
  const W=s.watch||[],k=s.kho||{};
  bdDat('bd-so',[['Tệp trong kho',bdSo(k.files),'hôm nay thêm '+bdSo(k.today)],['Việc đang chạy',lam,cho+' việc chờ nhận'],
    ['Lượt AI hôm nay',bdSo(g.so),g.tran?'trần '+bdSo(g.tran):'không đặt trần'],['Tài liệu trong mục lục',bdSo(ml.tong),ml.quet?'quét '+ago(ml.quet):'chưa quét'],
    ['Bàn đang trực',banTruc,'trên '+(s.staff||[]).length+' bàn'],['Cần để ý',W.filter(w=>w.muc==='cao'||w.muc==='vua').length,W.filter(w=>w.muc==='cao').length+' mức cao']]
    .map((x,i)=>{const cu=bdA.so[i];if(cu!==undefined&&cu!==x[1]&&bdA.chay)bdA.dem.push({i,tu:cu,den:x[1],t:0});bdA.so[i]=x[1];      /* số đổi: đếm lên trong vòng vẽ */
      return'<div class="dna-so"><small>'+esc(x[0])+'</small><b data-bd-so="'+i+'">'+x[1]+'</b><em>'+esc(x[2])+'</em></div>'}).join(''));
  /* ---- cần anh duyệt: mọi nút mở trang Cần để ý, nơi có nút xử lý ---- */
  const tl=W.filter(w=>w.do&&/^tl-/.test(w.ma||'')),cao=W.filter(w=>w.muc==='cao'),may=W.filter(w=>w.do&&w.do.do==='dev_ok'),tin=bdTin(s);
  const can=(ma,ten,ds,phu,mo)=>'<button type="button" class="dna-the bam bd-can'+(ds&&ds.length?' co':'')+'" data-bd-khoa="c-'+ma+'" '+(mo||'data-bd-the="ops"')+'><span class="bd-can-dau"><b>'+ten+'</b><em>'+(ds?ds.length:'')+'</em></span><span class="bd-mo">'+esc(phu)+'</span></button>';
  bdDat('bd-can',can('tl','Tài liệu chờ duyệt',tl,tl.length?short(tl[0].text,70):'Không có phiếu xin tài liệu nào chờ')
    +can('su-co','Sự cố',cao,cao.length?short(cao[0].text,70):'Không có sự cố mức cao')
    +can('may','Máy mới chờ xác minh',may,may.length?short(may[0].text,70):'Không có máy nào chờ')
    +can('tin','Bản tin sáng',null,(tin.xongThieu&&!tin.xongDs.length?'Chưa đủ dữ liệu việc xong':tin.xong+' việc xong')+', '+(tin.layThieu&&!tin.layDs.length?'chưa đủ dữ liệu lấy tài liệu':tin.lay+' lần lấy tài liệu')+', '+tin.loi+' sự cố','data-bd-tin'));
  /* ---- nhật ký: gom sự kiện qua các lượt hỏi (mỗi lượt máy chủ chỉ gửi sự kiện mới) ---- */
  const ai=e=>{let w='';try{w=evWho(e)}catch(x){}return E[w]?E[w].name:'Máy chủ'};      /* cùng cách gán sự kiện cho phòng như sân khấu cũ */
  const nkCu=bdA.nk;bdA.nk=bdEv.length?bdEv[bdEv.length-1].id:0;      /* dòng mới từ lần vẽ trước: trượt vào từ trên */
  bdDat('bd-nk',bdEv.slice(-8).reverse().map(e=>'<tr'+(nkCu&&e.id>nkCu?' class="moi"':'')+'><td>'+tstr(e.t)+'</td><td class="ai">'+esc(ai(e))+'</td><td>'+esc(short(String(e.text||''),90))+'</td></tr>').join('')||'<tr><td></td><td colspan="2" class="bd-mo">Chưa có sự kiện nào từ lúc mở trang.</td></tr>');
  /* ---- cây kho tri thức: thư mục và tệp thật máy chủ đang giữ ---- */
  const cay=(ten,ds,them)=>'<li><span class="bd-thu-muc">'+esc(ten)+'</span>'+(them?'<em>'+esc(them)+'</em>':'')+(ds.length?'<ul>'+ds.slice(0,5).map(x=>'<li>'+esc(x)+'</li>').join('')+(ds.length>5?'<li class="bd-mo">… còn '+(ds.length-5)+'</li>':'')+'</ul>':'')+'</li>',kn=s.kinh_nghiem||{};
  bdDat('bd-cay',cay('muc-luc/',Object.entries(ml.muc||{}).sort((a,b)=>b[1]-a[1]).map(x=>x[0]+'/  '+x[1]+' tệp'),bdSo(ml.tong)+' tài liệu')
    +cay('vai/',(s.vai||[]).map(v=>v.name+'/VAI.md'),(s.vai||[]).length+' vai')
    +cay('ky-nang/',(s.skills||[]).map(x=>x.name+'/'),(s.skills||[]).length+' kỹ năng chung')
    +cay('kinh-nghiem/',[],kn.bat?(kn.ds||[]).length+' bài học':'đang tắt'));
  veBanTin(s,tin);
  bdA.chu=T.map(t=>String(t.title||'')).concat(...(s.vai||[]).map(v=>v.skills||[])).filter(Boolean).slice(0,16).map(x=>short(x,30));      /* chữ mờ nền: tên việc và kỹ năng thật */
  if(bdA.tieu>=0)bdDanh(bdA.tieu);if(bdA.zoom>=0)bdZoom(bdA.zoom);bdChay();
}
/* bản tin sáng: 24 giờ trước mốc 7 giờ. Máy chủ chỉ giữ 15 việc xong và 500 lần lấy tài liệu gần nhất: danh sách đầy mà dòng cũ nhất còn mới hơn
   đầu khung giờ thì số đếm là "ít nhất", không ghi số chắc */
function bdTin(s){
  const moc=bdMoc(s.now||Date.now()/1000),tu=moc-86400,trong=t=>t>=tu&&t<moc;
  const XG=(s.tasks||[]).filter(t=>t.state==='xong'),SL=s.so_lay||[],thieu=(ds,tran,luc)=>ds.length>=tran&&Math.min(...ds.map(luc))>tu;
  const xong=XG.filter(t=>trong(t.updated)),lay=SL.filter(d=>trong(d.luc)),W=s.watch||[];
  const tx=thieu(XG,15,t=>t.updated),tl=thieu(SL,500,d=>d.luc);
  return{moc,tu,xong:tx?(xong.length?'ít nhất '+xong.length:'chưa đủ dữ liệu về'):xong.length,xongThieu:tx,xongDs:xong,lay:tl?(lay.length?'ít nhất '+lay.length:'chưa đủ dữ liệu về'):lay.length,layThieu:tl,layDs:lay,
    duyet:W.filter(w=>w.do&&/^tl-/.test(w.ma||'')),loiDs:W.filter(w=>w.muc==='cao'),qd:bdSo(s.quan_ly&&s.quan_ly.cho_chu),loi:W.filter(w=>w.muc==='cao').length};
}
function veBanTin(s,t){
  const muc=(ten,n,ds,rong)=>'<section><h4>'+ten+' <b>'+n+'</b></h4>'+(ds.length?'<ul>'+ds.map(x=>'<li>'+x+'</li>').join('')+'</ul>':'<p>'+rong+'</p>')+'</section>';
  bdDat('bd-tin-noi','<p class="bd-tin-moc">Từ 7:00 '+bdNgay(t.tu)+' tới 7:00 '+bdNgay(t.moc)+'. Số liệu lấy thẳng từ máy chủ.</p>'
    +muc('Việc đã xong',t.xong,t.xongDs.slice(0,6).map(x=>esc(bdTenBan(s,x.staff))+': '+esc(short(String(x.title||''),70))),t.xongThieu?'Máy chủ chỉ còn giữ 15 việc xong gần nhất, không đủ để đếm khung giờ này.':'Không có việc nào xong trong khung giờ này.')
    +muc('Chờ anh duyệt',t.duyet.length+t.qd,t.duyet.slice(0,6).map(w=>esc(w.text)).concat(t.qd?[t.qd+' quyết định của quản lý chờ anh']:[]),'Không có gì chờ duyệt.')
    +muc('Ai lấy tài liệu nào',t.lay,t.layDs.slice(0,8).map(d=>esc(d.ban)+' lấy '+esc(d.ten)+' lúc '+tstr(d.luc)),t.layThieu?'Máy chủ chỉ còn giữ 500 lần lấy gần nhất, không đủ để đếm khung giờ này.':'Không ai lấy tài liệu.')
    +muc('Sự cố đang mở',t.loi,t.loiDs.slice(0,6).map(w=>esc(w.text)),'Không có sự cố mức cao.'));
}
/* ---- chuyển động (38e, theo clip mẫu): một vòng requestAnimationFrame vẽ đám hạt ấm ở tâm và chữ mờ tên việc thật trên canvas,
   soi lần lượt từng nút 5 giây một (nút đặc màu, thẻ sáng, các thẻ khác mờ, từng dòng trợ lý sáng lên), đếm số lên khi số đổi.
   Vòng dừng khi bản đồ không hiện hay trang bị ẩn; không chạy khi người dùng xin bớt chuyển động; máy không giữ nổi 30 khung/giây
   trong 2 giây thì tự hạ về ảnh tĩnh (#bd.nhe). Ảnh tĩnh vẫn vẽ đủ đám hạt một lần. ---- */
const bdIt=matchMedia('(prefers-reduced-motion: reduce)');
for(let i=0;i<420;i++){const u=Math.random();bdA.hat.push({r:Math.sqrt(-2*Math.log(1-u*.995))*50,a:Math.random()*6.283,v:(Math.random()-.5)*.06,
  s:.6+Math.random()*1.3,o:.25+Math.random()*.6,n:.6+Math.random()*2.2,f:Math.random()*6.283,m:['#fff4e6','#ffd9a8','#ff9f43','#ffb86b'][i%4]})}
function bdVe(t){const c=$('bd-hat');if(!c)return;const w=c.clientWidth,h=c.clientHeight;if(!w||!h)return;
  const dp=Math.min(2,window.devicePixelRatio||1);if(c.width!==Math.round(w*dp)||c.height!==Math.round(h*dp)){c.width=Math.round(w*dp);c.height=Math.round(h*dp)}
  const x=c.getContext('2d'),k=w/540,cx=270*k,cy=240*k,q=t/1000;x.setTransform(dp,0,0,dp,0,0);x.clearRect(0,0,w,h);
  x.font='10px ui-monospace,Consolas,monospace';x.fillStyle='rgba(255,255,255,.08)';      /* chữ mờ trôi lên chậm, hai dải hai bên */
  bdA.chu.forEach((s,i)=>{x.fillText(s,(i%2?w*.66:w*.02)+(i*29%36),((i*61-q*5)%h+h)%h)});
  bdA.hat.forEach(p=>{const a=p.a+q*p.v,r=p.r*k;x.globalAlpha=p.o*(.5+.5*Math.sin(q*p.n+p.f));x.fillStyle=p.m;x.fillRect(cx+r*Math.cos(a)-p.s/2,cy+r*Math.sin(a)-p.s/2,p.s,p.s)});
  x.globalAlpha=1}
function bdDanh(i){const el=$('bd');if(!el)return;
  el.querySelectorAll('.tieu').forEach(n=>n.classList.remove('tieu'));el.querySelectorAll('.bd-pb-ds>.sang').forEach(n=>n.classList.remove('sang'));
  const g=el.querySelector('#bd-sao .bd-nut[data-i="'+i+'"]'),b=el.querySelector('.bd-pb[data-bd-i="'+i+'"]');if(g)g.classList.add('tieu');if(b)b.classList.add('tieu');
  el.querySelector('.bd2-giua').classList.toggle('co-tieu',!!b);bdA.hang=-1;bdA.ds=b?[].slice.call(b.querySelectorAll('.bd-pb-ds>span:not(.bd-mo)')):[]}      /* nút KB không có thẻ: không làm mờ thẻ nào */
function bdTieu(t){if(!bdA.N)return;const i=bdA.giu>=0?bdA.giu:Math.floor(t/5000)%bdA.N;
  if(i!==bdA.tieu){bdA.tieu=i;bdA.luc=t;bdDanh(i)}
  const ds=bdA.ds;if(!ds.length)return;      /* từng dòng trợ lý sáng lên, mỗi dòng một giây */
  const h=Math.floor((t-bdA.luc)/1000)%ds.length;if(h!==bdA.hang){bdA.hang=h;ds.forEach((d,j)=>d.classList.toggle('sang',j===h))}}
function bdDem(t){bdA.dem=bdA.dem.filter(d=>{if(!d.t)d.t=t;const b=document.querySelector('#bd-so [data-bd-so="'+d.i+'"]'),p=Math.min(1,(t-d.t)/800);
  if(b)b.textContent=String(Math.round(d.tu+(d.den-d.tu)*(1-Math.pow(1-p,3))));return p<1&&!!b})}
const bdXongDem=()=>{bdA.dem.forEach(d=>{const b=document.querySelector('#bd-so [data-bd-so="'+d.i+'"]');if(b)b.textContent=String(d.den)});bdA.dem=[]};      /* vòng dừng giữa lúc đếm: ghi luôn số cuối */
function bdVong(t){bdA.chay=0;const el=$('bd');
  if(!el||el.hidden||!el.offsetParent||document.hidden||bdA.yeu||bdIt.matches){bdXongDem();el&&(el.dataset.chuyenDong=bdA.yeu&&!bdIt.matches?'nhe':'dung');return}
  if(!el.dataset.daChay)el.dataset.daChay='1';      /* dấu cho bài kiểm: vòng đã chạy ít nhất một khung */
  if(t-bdA.ve>=33){bdA.ve=t;bdVe(t)}bdTieu(t);bdDem(t);      /* đám hạt trôi chậm: 30 lần mỗi giây là đủ */
  if(!bdA.doTu){bdA.doTu=t;bdA.khung=0}else if(t-bdA.doTu>=2000){      /* đo khung hình từng 2 giây: dưới 30 thì hạ về ảnh tĩnh */
    if(bdA.khung*1000/(t-bdA.doTu)<30){bdA.yeu=true;bdXongDem();el.classList.add('nhe');el.dataset.chuyenDong='nhe';log('sys','Bản đồ công ty: máy vẽ dưới 30 khung/giây, tắt chuyển động');return}
    bdA.doTu=t;bdA.khung=0}
  bdA.khung++;bdA.chay=requestAnimationFrame(bdVong)}
function bdChay(){const el=$('bd');if(bdA.chay||!el)return;
  if(bdA.yeu||bdIt.matches||document.hidden){bdVe(0);el.dataset.chuyenDong=bdA.yeu&&!bdIt.matches?'nhe':'dung';return}      /* xin bớt chuyển động đứng trước máy yếu: báo dung */
  bdA.doTu=0;el.dataset.chuyenDong='chay';bdA.chay=requestAnimationFrame(bdVong)}
document.addEventListener('visibilitychange',()=>{bdA.doTu=0;if(!document.hidden)bdChay()});      /* lúc trang ẩn không tính vào số khung hình */
$('ben').addEventListener('click',()=>bdChay());      /* quay lại thẻ Bản đồ: chạy vòng ngay, không chờ lượt hỏi máy chủ */
if(bdIt.addEventListener)bdIt.addEventListener('change',bdChay);
/* phóng to một nút (0,7 giây, qua transition của CSS): nút về giữa khung đồ thị; Esc hay bấm nền thì thu lại */
function bdZoom(i){const z=document.querySelector('#bd .bd2-zoom'),p=bdA.pos[i];if(!z)return;bdA.zoom=p?i:-1;if(p)z.parentNode.classList.add('zoom');
  if(!p){z.style.transform='';if(bdA.yeu||bdIt.matches)z.parentNode.classList.remove('zoom');return}const px=(p[0]-50)/5.4,py=(p[1]-40)/4.8;
  z.style.transformOrigin=px.toFixed(2)+'% '+py.toFixed(2)+'%';z.style.transform='translate('+(50-px).toFixed(2)+'%,'+(50-py).toFixed(2)+'%) scale(1.9)'}
const bdSoi=i=>{bdA.giu=i;if(!bdA.chay){bdA.tieu=i;bdDanh(i)}};      /* rê chuột lên nút hay thẻ: soi nhóm đó, thôi rê thì vòng tự soi tiếp */
$('bd').addEventListener('mouseover',ev=>{const n=ev.target.closest('#bd-sao .bd-nut,.bd-pb');if(n)bdSoi(+(n.dataset.i||n.dataset.bdI))});
$('bd').addEventListener('mouseout',ev=>{const n=ev.target.closest('#bd-sao .bd-nut,.bd-pb');if(n&&!n.contains(ev.relatedTarget))bdSoi(bdA.zoom>=0?bdA.zoom:-1)});
$('bd').addEventListener('focusin',ev=>{const n=ev.target.closest('.bd-pb');if(n)bdSoi(+n.dataset.bdI)});      /* bàn phím soi như chuột */
$('bd').addEventListener('focusout',ev=>{if(ev.target.closest('.bd-pb'))bdSoi(bdA.zoom>=0?bdA.zoom:-1)});
document.querySelector('#bd .bd2-zoom').addEventListener('transitionend',ev=>{if(bdA.zoom<0&&ev.propertyName==='transform')ev.currentTarget.parentNode.classList.remove('zoom')});      /* thu xong mới bỏ khung cắt, đồ thị không tràn đè thẻ lúc thu */
document.addEventListener('keydown',ev=>{if(ev.key==='Escape'&&bdA.zoom>=0){bdZoom(-1);bdSoi(-1)}});
$('bd-sao').addEventListener('click',ev=>{const n=ev.target.closest('.bd-nut');const i=n?+n.dataset.i:-1;bdZoom(i===bdA.zoom?-1:i);bdSoi(bdA.zoom)});
/* bấm trên bản đồ: mở đúng màn đã có (tạm trong khung cũ), chọn sẵn bàn hay phòng; thẻ Bản tin mở trang riêng */
$('bd').addEventListener('click',ev=>{
  if(ev.target.closest('[data-bd-tin]')){window.open('#ban-tin','_blank','noopener');return}
  const b=ev.target.closest('[data-bd-the]');if(!b||!window.moThe)return;const id=b.dataset.bdChon;
  moThe(b.dataset.bdThe);if(id&&E[id]){stopTour();select(id,true);pbKey=nvKey='';veTrang()}});
$('bd-in').addEventListener('click',()=>window.print());
/* /#ban-tin: chỉ bản tin, để mở riêng hay in (chỉ khi bản đồ đang bật) */
function bdTinRieng(){const r=location.hash==='#ban-tin'&&!$('bd').hidden,el=$('bd-tin');document.documentElement.classList.toggle('in-tin',r);
  $('bd-ve').href=location.pathname+location.search;const noi=r?document.body:$('bd-tin-cho');if(el&&el.parentNode!==noi)noi.appendChild(el)}
window.addEventListener('hashchange',bdTinRieng);bdTinRieng();
try{veBanDo()}catch(e){bdLoi(e)}
