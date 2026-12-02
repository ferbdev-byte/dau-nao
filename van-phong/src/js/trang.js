/* ================= chuyển động của giao diện =================
   Mở trang: thanh trên hạ xuống, máy quay lướt vào văn phòng, các tấm kính và cột giao việc vào chỗ lần lượt, đường việc tự vẽ từ trên xuống.
   Thiếu GSAP hoặc người dùng tắt chuyển động thì trang hiện ngay, không thiếu gì. */
{const html=document.documentElement,G=window.gsap,tinh=!matchMedia('(hover:none) and (pointer:coarse)').matches;
  datKieu('kh');
  html.classList.remove('cho-mo');   /* trang hiện ngay, không có màn mở đầu */
  /* sơ đồ công ty ở đáy văn phòng: hình gần con trỏ thì lớn lên, hình bên cạnh lớn theo một chút.
     Độ lớn không nhảy theo từng lần chuột nhúc nhích: mỗi khung hình nó chỉ đi một phần quãng đường tới đích, nên chuyển động trôi đều và êm */
  {const dk=$('zones');let mx=-1,hen=0,truoc=0;
    const buoc=t=>{const dt=Math.min(48,truoc?t-truoc:16);truoc=t;const an=1-Math.exp(-dt/150);let con=false;
      dk.querySelectorAll('.roster button').forEach(b=>{const r=b.getBoundingClientRect(),d=mx-(r.left+r.width/2),dich=mx<0?1:1+.38*Math.exp(-d*d/1849);
        let k=b._k||1;k=Math.abs(dich-k)<.0015?dich:k+(dich-k)*an;if(k!==dich)con=true;if(k!==b._k){b._k=k;b.style.setProperty('--k',k.toFixed(4))}});
      if(con)hen=requestAnimationFrame(buoc);else{hen=0;truoc=0}},goi=()=>{if(!hen)hen=requestAnimationFrame(buoc)};
    if(dk&&tinh&&!still){dk.classList.add('muot');dk.addEventListener('pointermove',e=>{mx=e.clientX;goi()});dk.addEventListener('pointerleave',()=>{mx=-1;goi()})}}
  /* rê chuột tới một hình trong sơ đồ thì đúng chỗ của người hay phòng đó trong văn phòng gợn một vòng sóng: nhìn là biết ai ngồi đâu */
  {const dk=$('zones'),luc={};if(dk&&G&&!still)dk.addEventListener('pointerover',e=>{const b=e.target.closest&&e.target.closest('.roster button');if(!b||(e.relatedTarget&&b.contains(e.relatedTarget)))return;
      const id=b.dataset.id,now=performance.now();if(now-(luc[id]||0)<1800)return;luc[id]=now;const d=diemTren(id);if(!d)return;
      const v=document.createElement('i');v.className='gon';document.body.appendChild(v);G.fromTo(v,{x:d.x,y:d.y,scale:.2,opacity:.5},{scale:1,opacity:0,duration:1.7,ease:'sine.out',onComplete(){v.remove()}})})}
  /* sơ đồ dài quá bề ngang văn phòng thì các hình cùng nhỏ lại cho vừa */
  {const dk=$('zones'),can=()=>{const n=dk.querySelectorAll('.roster button').length,g=[].filter.call(dk.querySelectorAll('.nhom'),x=>x.querySelector('.roster').childElementCount).length;if(!n)return;
      const v=clamp(Math.floor((view.clientWidth-140-g*22)/n)-8,20,38)+'px';if(dk.style.getPropertyValue('--av')!==v)dk.style.setProperty('--av',v)};
    can();if(window.ResizeObserver)new ResizeObserver(can).observe(view);new MutationObserver(can).observe(dk,{childList:true,subtree:true})}
}
/* ================= các trang của khung mới: Tổng quan, Phòng ban, Bàn làm việc =================
   Không có dữ liệu riêng: đọc đúng những gì văn phòng 3D và cột việc đang dùng (số đo, điều cần để ý, phiếu việc, nhật ký, phòng ban, bàn).
   Mỗi phần chỉ vẽ lại khi nội dung đổi. Bấm một dòng phòng ban hay một bàn thì mở trang đó với thẻ chi tiết của nó ở bên phải */
var trangSan=false;
let tqKey='',tqLogKey='',pbKey='',nvKey='',tqbKey='',tqbDau=true,tqLogCu=null;
const stCua=e=>e&&['ready','wait','an','kr','mat'].indexOf(e.st)>=0?e.st:'off';
function hangPb(id){const e=E[id];if(!e)return'';const st=stCua(e);
  return'<li><button type="button" class="hang-nut" data-chon="'+esc(id)+'"'+(selected===id?' aria-current="true"':'')+'><span class="mau '+st+'" style="--c:'+hex(e.col)+'" aria-hidden="true"></span>'
    +'<span><span class="ten">'+esc(e.name)+'</span><span class="phu">'+esc(actOf(id))+'</span></span><span class="pill '+st+'">'+esc(e.stt||ST[st])+'</span></button></li>'}
/* một bàn: chấm xanh khi máy đang kết nối; có trợ lý đang làm thì hình đại diện có vòng quay và ba chấm đang gõ */
function hangNv(r){const on=!!r.online,ag=(r.agents||[]).filter(a=>a.active).length,l=LS[r.id]||{},ben=l.st==='kr'?'Không rõ':l.st==='mat'?'Mất kết nối':ag?ag+' trợ lý đang làm':on?(live?'Đang kết nối':'Trong ca'):(live?'Chưa kết nối':'Vắng');
  return'<li><button type="button" class="hang-nut" data-chon="'+esc(r.id)+'"'+(selected===r.id?' aria-current="true"':'')+'><span class="av'+(on?' on':' tat')+(ag?' lam':'')+'" style="--c:'+hex(r.e.col)+'" aria-hidden="true">'+esc(String(r.staff||'?').charAt(0).toUpperCase())+'</span>'
    +'<span><span class="ten">'+esc(r.staff)+'</span><span class="phu">'+esc(actOf(r.id))+'</span></span><span class="ben">'+esc(ben)+(ag?'<i class="dang-go" aria-hidden="true"><i></i><i></i><i></i></i>':'')+'</span></button></li>'}
const nhomPb=()=>[['Điều hành',['brain','report']],['Phòng ban',PHONG.map(d=>d.ma)],['Kho và hạ tầng',['sync','backup','kho','vault','cloud']],['AI Lab',MODELS.map(m=>m.id)]].map(g=>[g[0],g[1].filter(id=>E[id])]).filter(g=>g[1].length);
/* một phiếu trên dòng việc của Tổng quan: người nhận, việc, ai đang làm và từ lúc nào */
function chipViec(t){const st=t.state==='dang-lam'?'lam':t.state==='xong'?'xong':'cho',r=ownerOf[t.staff],c=r?hex(r.e.col):'',ai=t.agent?' ('+t.agent+')':'',
  luc=live?(st==='xong'?'xong '+ago(t.updated):'giao '+ago(t.created)):(st==='xong'?'xong lúc ':'giao lúc ')+t.at;
  return'<li data-pv="'+esc(t.id)+'"><button type="button" class="pv '+st+'" data-cot="'+st+'" title="'+esc(t.title)+'"><i class="nguoi" aria-hidden="true"'+(c?' style="--c:'+c+'"':'')+'>'+esc(String(t.staff||'?').charAt(0).toUpperCase())+'</i>'
    +'<span class="nd"><span class="tt">'+esc(t.title)+'</span><span class="tm">'+esc((st==='lam'?t.staff+ai+' đang làm, ':st==='cho'?'Chờ '+t.staff+' nhận, ':t.staff+ai+', ')+luc)+'</span></span></button></li>'}
/* dòng việc: ba ga trên một đường ray. Phiếu đổi ga thì trượt sang ga mới và loé màu của ga; có người đang làm thì ray chạy */
function veDong(){
  const T=opsT||[],g={cho:[],lam:[],xong:[]};
  T.forEach(t=>g[t.state==='dang-lam'?'lam':t.state==='xong'?'xong':'cho'].push(t));
  g.cho.sort((a,b)=>(a.created||0)-(b.created||0));g.lam.sort((a,b)=>(b.updated||b.created||0)-(a.updated||a.created||0));g.xong.sort((a,b)=>(b.updated||0)-(a.updated||0));
  const k=JSON.stringify(['cho','lam','xong'].map(c=>[g[c].length,g[c].slice(0,3).map(t=>t.id+t.state+t.title+(t.agent||'')+t.staff)]))+(live?Math.floor(Date.now()/60000):'');
  if(k===tqbKey)return;tqbKey=k;
  const bc=$('tq-bc'),trong={cho:'Không có việc nào đang chờ.',lam:'Chưa ai đang làm.',xong:'Việc xong sẽ về đây.'};
  truotPhieu(bc,()=>{['cho','lam','xong'].forEach(c=>{const ds=g[c],ul=$('tqb-'+c),nb=$('tqb-n-'+c),n=String(ds.length);ul.parentNode.classList.toggle('co',ds.length>0);
      if(nb.textContent!==n){nb.textContent=n;if(!tqbDau){nb.classList.remove('nay');void nb.offsetWidth;nb.classList.add('nay')}}
      ul.innerHTML=ds.length?ds.slice(0,3).map(chipViec).join('')+(ds.length>3?'<li class="them-dong">và '+(ds.length-3)+' việc nữa</li>':''):'<li class="none">'+trong[c]+'</li>'});
    bc.classList.toggle('chay',g.lam.length>0)},tqbDau);
  $('tq-viec-dem').textContent=T.length?(g.lam.length?g.lam.length+' đang làm':'chưa ai đang làm')+', '+g.cho.length+' chờ nhận':'';
  tqbDau=false;
}
/* dòng chuyện bên văn phòng: chép từ nhật ký; chuyện mới trượt vào từ trên và sáng lên một lúc */
function veSong(){
  const lis=[].slice.call(logEl.children,0,40),k=lis.map(li=>li.dataset.t+'|'+li.querySelector('time').textContent+'|'+(li.dataset.n||1)).join('\n');
  if(k===tqLogKey)return;tqLogKey=k;
  const cu=tqLogCu,moi=new Set();
  $('tq-log').innerHTML=lis.length?lis.map(li=>{const kk=li.dataset.t+'|'+li.querySelector('time').textContent+'|'+(li.dataset.n||1);moi.add(kk);return cu&&!cu.has(kk)?li.outerHTML.replace('<li','<li class="moi"'):li.outerHTML}).join('')
    :'<li><time></time><span></span><span>Chưa có chuyện gì.</span></li>';
  tqLogCu=moi;
}
function veTrang(){
  if(!trangSan)return;
  /* tổng quan: điều cần để ý, phòng ban, bàn làm việc; dòng việc; chuyện đang xảy ra */
  if(!tramOn){
    const W=opsW||[],chinh=W.filter(w=>w.muc==='cao'||w.muc==='vua'),pbIds=['brain','report'].concat(PHONG.map(d=>d.ma),['sync','backup','kho','cloud','vault']);
    const k=JSON.stringify([chinh.map(w=>w.muc+w.text),W.length,pbIds.map(id=>{const e=E[id];return e?[e.st,e.stt,actOf(id)]:0}),ROOMS.map(r=>[r.staff,r.online,actOf(r.id),(r.agents||[]).filter(a=>a.active).length])]);
    if(k!==tqKey){tqKey=k;
      $('tq-ops').innerHTML=(chinh.length?chinh.slice(0,6).map(w=>'<li><button type="button" class="hang-nut" data-mo="ops"><span class="cham '+esc(w.muc)+'" aria-hidden="true"></span><span><span class="ten">'+esc(w.text)+'</span>'+(w.goi_y?'<span class="phu">'+esc(w.goi_y)+'</span>':'')+'</span><span class="ben">'+(w.muc==='cao'?'Cần làm ngay':'Nên xem')+'</span></button></li>').join('')
        :'<li class="none">Không có gì cần xử lý.'+(W.length?' '+W.length+' ghi chú nhẹ ở trang Cần để ý.':'')+'</li>')+(chinh.length>6?'<li class="none">Còn '+(chinh.length-6)+' mục nữa ở trang Cần để ý.</li>':'');
      $('tq-pb').innerHTML=pbIds.filter(id=>E[id]).slice(0,8).map(hangPb).join('');
      $('tq-nv').innerHTML=ROOMS.length?ROOMS.slice(0,8).map(hangNv).join('')+(ROOMS.length>8?'<li class="none">Còn '+(ROOMS.length-8)+' bàn ở trang Bàn làm việc.</li>':''):'<li class="none">Chưa có bàn nào nối vào kho.</li>'}
    veDong();veSong();
    /* phòng ban: theo nhóm như sơ đồ công ty */
    const g=nhomPb(),pk=JSON.stringify([selected,g.map(x=>x[1].map(id=>{const e=E[id];return[e.st,e.stt,actOf(id)]}))]);
    if(pk!==pbKey){pbKey=pk;$('pb-ds').innerHTML=g.map(x=>'<section class="nhom-ds"><h3>'+esc(x[0])+' <small>'+x[1].length+'</small></h3><ul class="hang-ds">'+x[1].map(hangPb).join('')+'</ul></section>').join('')}
    const nk=JSON.stringify([selected,ROOMS.map(r=>[r.staff,r.online,actOf(r.id),(r.agents||[]).filter(a=>a.active).length])]);
    if(nk!==nvKey){nvKey=nk;const on=ROOMS.filter(r=>r.online).length;
      $('nv-ds').innerHTML='<section class="nhom-ds"><h3>Khu làm việc <small>'+on+'/'+ROOMS.length+(live?' đang kết nối':' trong ca')+'</small></h3><ul class="hang-ds">'+(ROOMS.length?ROOMS.map(hangNv).join(''):'<li class="none">Chưa có bàn nào nối vào kho.</li>')+'</ul></section>'}
  }
  ve2d();
}
/* sơ đồ phẳng: máy không vẽ được 3D thì văn phòng hiện thành mặt bằng nhìn thẳng từ trên xuống, xếp đúng các khu như cảnh 3D:
   điều hành và các phòng ban trong cùng, kho và hạ tầng ở giữa, khu làm việc ngoài cùng, AI Lab bên phải.
   Mỗi phòng, mỗi bàn là một khối bấm được: mở đúng thẻ chi tiết như khi bấm trong 3D (ở Tổng quan thì mở trang Phòng ban hay Bàn làm việc).
   Không có dữ liệu riêng: đọc đúng những gì văn phòng 3D đang dùng. Chỉ vẽ lại khi có gì đổi, vẽ lại vẫn giữ chỗ con trỏ bàn phím đang đứng */
let k2d='';
function o2d(id){const e=E[id];if(!e)return'';const r=R[id],m=MD[id];let st,tt,hinh='';
  if(r){const ag=(r.agents||[]).filter(a=>a.active).length,l=LS[id]||{};st=l.st==='kr'||l.st==='mat'?l.st:r.online?'ready':'off';   /* kr: không rõ (bản chung cũ), mat: máy này mất kết nối */
    tt=st==='kr'?'Không rõ':st==='mat'?'Mất kết nối':ag?ag+' trợ lý đang làm':r.online?(live?'Đang kết nối':'Trong ca'):(live?(LIVE&&LIVE.cong_khai?'Không kết nối':'Chưa kết nối'):'Vắng');
    hinh='<i class="o2-av" aria-hidden="true">'+esc(String(r.staff||'?').charAt(0).toUpperCase())+'</i>'}
  else{st=stCua(e);tt=e.stt||ST[st];if(m&&LINH[m.hid])hinh='<i class="o2-lv" aria-hidden="true">'+LINH[m.hid]+'</i>'}
  const v=actOf(id),lap=v.toLowerCase().indexOf(String(tt).toLowerCase())===0;   /* việc đang làm chỉ nhắc lại trạng thái ("Đang chờ", "Vắng, bàn tắt đèn") thì thôi viết hai lần */
  return'<li'+(id==='brain'||id==='kho'?' class="lon"':'')+'><button type="button" class="o2 '+st+'" data-so2d="'+esc(id)+'" aria-pressed="'+(selected===id)+'" style="--c:'+hex(e.col)+'">'
    +'<span class="o2-dau">'+hinh+'<span class="o2-ten">'+esc(e.name)+'</span></span><span class="o2-tt"><i aria-hidden="true"></i>'+esc(tt)+'</span>'+(lap?'':'<span class="o2-viec">'+esc(v)+'</span>')+'</button></li>'}
/* Sân khấu ảnh trụ sở: mỗi phòng ban, mỗi bàn một nhãn sống đặt đúng chỗ của nó trên ảnh (toạ độ là phần trăm của ảnh).
   Phòng hay bàn không có chỗ riêng thì vào các chỗ dự phòng theo thứ tự; hết chỗ thì gom vào một nhãn "+n" mở trang danh sách. Bấm nhãn là chọn như bấm trong sơ đồ. */
/* số thứ ba là cỡ chữ của nhãn: nhãn ở gần người xem thì to hơn, như trong ảnh */
const HQ_CHO={ten:{'ke toan':[41.1,16.4,.97],'ngan hang':[57.8,11.3,.97],'tai lieu drive':[83.8,12.5,1.06],'bao cao':[49.8,26.9,1.03],'cloud':[88.5,26.7,1.1],'dong bo':[39.7,51.8,1.17],'kho ho so':[60.2,59.4,1.2]},
  id:{kho:[60.2,59.4,1.2],sync:[39.7,51.8,1.17],cloud:[88.5,26.7,1.1],report:[49.8,26.9,1.03],backup:[85.5,40.5,1.06]},ten_id:{kho:'Kho hồ sơ'},
  cty:[57.8,34.9],phong:[[28.4,25.9,.97],[77.5,31,1.03],[79,45,1.1],[24,57,1.14],[48,46,1.1],[14,40,1.06]],ban:{cuong:[38.3,35.2,1],nhanviena:[83.6,55.4,1.07],admin:[39.4,71.2,1.1]},banThem:[[63,77,1.1],[81,73,1.1],[27,41,1],[52,89,1.14]],ai:[88,88]};
const HQ_HINH={'ngan hang':'<path d="M3 8l7-4 7 4M4.500 8.500v6M8 8.500v6M12 8.500v6M15.500 8.500v6M3 16.500h14"/>','ke toan':'<rect x="4.500" y="2.500" width="11" height="15" rx="2"/><path d="M7.500 6h5M7.500 10h.010M10 10h.010M12.500 10h.010M7.500 13.500h.010M10 13.500h.010M12.500 13.500h.010"/>',
  'tai lieu drive':'<path d="M7.500 3h5l5.500 9.500-2.500 4.500h-11L2 12.500zM7.500 3l5.500 9.500M2 12.500h11"/>',report:'<path d="M4 16V9M8 16V4M12 16v-6M16 16V7"/>',cloud:'<path d="M6 15.500a4 4 0 01-.500-8 5.500 5.500 0 0110.500 1.500 3.300 3.300 0 01-.500 6.500z"/>',
  sync:'<path d="M16 8a6 6 0 00-10.500-2.500L4 7M4 12a6 6 0 0010.500 2.500L16 13M4 3.500V7h3.500M16 16.500V13h-3.500"/>',kho:'<path d="M2.500 6V4.500h5.500l1.500 2h8v9.500h-15z"/>',brain:'<path d="M3.500 17V8l6.500-4 6.500 4v9M3 17h14M7 17v-5h6v5M7 9.500h.010M10 9.500h.010M13 9.500h.010"/>',
  backup:'<path d="M10 3v9M6.500 8.500L10 12l3.500-3.500M4 15.500h12"/>',vault:'<path d="M10 2.500l6 2.500v4.500c0 4-2.600 6.500-6 8-3.400-1.500-6-4-6-8V5z"/>','':'<rect x="3.500" y="3.500" width="13" height="13" rx="3"/><path d="M7 10.500l2.200 2.200L13.500 8"/>'};
const hqKd=s=>String(s).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/đ/g,'d').trim(),hqZ={z:1,x:50,y:50};
function hqTt(id){const e=E[id],r=R[id];if(!r){const st=stCua(e);return[st,e.stt||ST[st]]}
  const ag=(r.agents||[]).filter(a=>a.active).length,l=LS[id]||{},st=l.st==='kr'||l.st==='mat'?l.st:r.online?'ready':'off';
  return[st,st==='kr'?'Không rõ':st==='mat'?'Mất kết nối':ag?ag+' trợ lý đang làm':r.online?(live?'Đang kết nối':'Trong ca'):(live?(LIVE&&LIVE.cong_khai?'Không kết nối':'Chưa kết nối'):'Vắng')]}
function hqNhan(id,cho,lop){const e=E[id],t=hqTt(id),r=R[id];
  return'<button type="button" class="hq-nhan '+t[0]+(lop?' '+lop:'')+'" data-so2d="'+esc(id)+'" aria-pressed="'+(selected===id)+'" style="left:'+cho[0]+'%;top:'+cho[1]+'%'+(cho[2]?';--s:'+cho[2]:'')+'" title="'+esc(e.name+': '+t[1])+'">'
    +'<svg viewBox="0 0 20 20" aria-hidden="true">'+(r?'<circle cx="10" cy="6.500" r="3.300"/><path d="M3.500 17c.600-3.600 3.100-5.300 6.500-5.300s5.900 1.700 6.500 5.300z"/>':HQ_HINH[id]||HQ_HINH[hqKd(e.name)]||HQ_HINH[''])+'</svg>'+'<span>'+esc(r?r.staff||e.name:HQ_CHO.ten_id[id]||e.name)+'</span></button>'}
function veAnh(khu){
  const phong=[],ban=[],ai=[];khu.forEach(x=>x[2].forEach(id=>(x[0]==='lv'?ban:x[0]==='ai'?ai:phong).push(id)));
  if(HQ){const muc=(id,loai,nhom)=>{const t=hqTt(id),r=R[id];return{id:String(id),ten:r?r.staff||E[id].name:HQ_CHO.ten_id[id]||E[id].name,loai,nhom,st:t[0],chu:t[1]}},ds=[];   /* sân khấu 3D dùng đúng danh sách và trạng thái của các nhãn này */
    khu.forEach(x=>x[2].forEach(id=>{if(x[0]==='ai')return;ds.push(muc(id,id==='brain'?'cty':x[0]==='lv'?'ban':'phong',x[0]))}));
    if(ai.length){const sn=ai.filter(id=>stCua(E[id])==='ready').length;ds.push({id:String(ai[0]),ten:'AI Lab',loai:'phong',nhom:'kho',st:sn?'ready':'off',chu:sn+'/'+ai.length+' sẵn sàng'})}HQ3D.ds=ds;hq3dDay()}
  const ra=[],du=[],conP=HQ_CHO.phong.slice(),conB=HQ_CHO.banThem.slice(),daP={},daB={};
  phong.forEach(id=>{const k=hqKd(E[id].name),c=HQ_CHO.id[id]||HQ_CHO.ten[k],kk=c?c.join():'';if(id==='brain')ra.push(hqNhan(id,HQ_CHO.cty,'lon'));else if(c&&!daP[kk]){daP[kk]=1;ra.push(hqNhan(id,c))}else du.push(id)});
  du.forEach(id=>{const c=conP.shift();if(c)ra.push(hqNhan(id,c))});let thua=Math.max(0,du.length-HQ_CHO.phong.length);
  const duB=[];ban.forEach(id=>{const k=hqKd((R[id]||{}).staff||E[id].name);if(HQ_CHO.ban[k]&&!daB[k]){daB[k]=1;ra.push(hqNhan(id,HQ_CHO.ban[k],'ban'))}else duB.push(id)});
  const choB=Object.keys(HQ_CHO.ban).filter(k=>!daB[k]).map(k=>HQ_CHO.ban[k]).concat(conB),nCho=choB.length;   /* bàn không có chỗ riêng thì ngồi vào chỗ có tên còn trống trước (ảnh vốn có bàn ở đó), rồi mới tới chỗ dự phòng */
  duB.forEach(id=>{const c=choB.shift();if(c)ra.push(hqNhan(id,c,'ban'))});const thuaB=Math.max(0,duB.length-nCho);
  if(ai.length){const sn=ai.filter(id=>stCua(E[id])==='ready').length;ra.push('<button type="button" class="hq-nhan '+(sn?'ready':'off')+'" data-so2d="'+esc(ai[0])+'" style="left:'+HQ_CHO.ai[0]+'%;top:'+HQ_CHO.ai[1]+'%" title="AI Lab"><i aria-hidden="true"></i><span>AI Lab · '+sn+'/'+ai.length+' sẵn sàng</span></button>')}
  if(thua)ra.push('<button type="button" class="hq-nhan them" data-mo-the="pb" style="left:50%;top:95%"><span>+'+thua+' phòng ban khác</span></button>');
  if(thuaB)ra.push('<button type="button" class="hq-nhan them" data-mo-the="nv" style="left:68%;top:95%"><span>+'+thuaB+' bàn khác</span></button>');
  return ra.join('')}
function hqCo(){const v=$('view'),el=$('so2d');if(!ANH||!v||!el)return;const W=v.clientWidth,H=v.clientHeight,r=1073/608,gon=HQ&&innerWidth>=1100&&!document.fullscreenElement&&!!v.closest('.tq-san'),   /* Tổng quan của máy chủ: ảnh nằm gọn trong khung, chừa đáy cho thanh chọn khu, như bản thiết kế */
    w=gon?Math.min(W-21,(H-68)*r):Math.max(W,H*r);if(!W||!H)return;
  v.classList.toggle('hq-gan',hqZ.z>1);el.style.setProperty('--k',Math.max(.74,Math.min(1.3,w/1073)).toFixed(3));   /* nhãn to nhỏ theo ảnh, để màn hẹp nhãn không đè lên nhau */
  el.style.width=w+'px';el.style.height=w/r+'px';el.style.transformOrigin=hqZ.x+'% '+hqZ.y+'%';el.style.transform='translate(-50%,-50%) scale('+hqZ.z+')'}
/* Khung của trang máy chủ: khung mới (lớp tc, nền than chì) khi trang ở nền tối; nền sáng, hoặc localStorage bls-khung = cu (mở trang với ?khung=cu), thì dùng lớp hq như trước */
var HQ=ANH&&!tramOn,TC=false;if(HQ){let cu=false;try{cu=localStorage.getItem('bls-khung')==='cu'}catch(e){}TC=DARK&&!cu;
  document.documentElement.classList.add(TC?'tc':'hq');if(!live)document.documentElement.classList.add(TC?'tc-mp':'hq-mp');if(TC)khungMoi()}
/* thanh bên thu gọn của khung mới: nút bấm được bằng chuột, bàn phím và chạm; trình duyệt nhớ lựa chọn. Màn hẹp thì tự thu gọn, mở ra là nổi trên nội dung */
function khungMoi(){const g=document.documentElement,nut=$('btn-gon'),hep=matchMedia('(max-width:1180px)'),muc=[...document.querySelectorAll('#ben .the [data-the]')];let tu=null;try{tu=localStorage.getItem('bls-gon')}catch(e){}
  muc.forEach(b=>{const n=b.querySelector('.nhan');if(n)b.dataset.ten=n.textContent});
  const dat=gon=>{g.classList.toggle('tc-gon',gon);const c=gon?'Mở rộng thanh bên':'Thu gọn thanh bên';nut.setAttribute('aria-expanded',String(!gon));nut.title=c;nut.lastElementChild.textContent=c;
      muc.forEach(b=>{if(gon&&b.dataset.ten)b.setAttribute('aria-label',b.dataset.ten);else b.removeAttribute('aria-label')})},
    theo=()=>{g.classList.toggle('tc-hep',hep.matches);dat(hep.matches?true:tu==='1')};
  if(hep.addEventListener)hep.addEventListener('change',theo);theo();
  nut.addEventListener('click',()=>{const gon=!g.classList.contains('tc-gon');if(!hep.matches){tu=gon?'1':'0';try{localStorage.setItem('bls-gon',tu)}catch(e){}}dat(gon)});
  $('tc-che').addEventListener('click',()=>dat(true));
  document.addEventListener('keydown',ev=>{if(ev.key==='Escape'&&hep.matches&&!g.classList.contains('tc-gon')){dat(true);nut.focus()}});
  const ps=$('pal-open').querySelector('span');if(ps)ps.textContent='Tìm chức năng, bàn, phòng ban hoặc ra lệnh';$('tq-log-t').textContent='Hoạt động trực tiếp';
  /* khối Agent đang chạy tác vụ: bấm một bàn thì sân khấu bay tới bàn đó (không có sân khấu 3D thì mở trang của bàn); rê chuột hoặc bàn phím đi tới thì nhãn của bàn trên sân khấu hiện rõ */
  {const o=$('tq-ag'),ban=ev=>{const b=ev.target.closest('[data-ban]');return b?b.dataset.ban:null},ro=(ev,co)=>{const id=ban(ev),w=hq3dCua();if(id&&w&&w.roNhan)try{w.roNhan(id,co)}catch(e){}};
    o.addEventListener('click',ev=>{const id=ban(ev);if(!id)return;const w=hq3dCua(),b=w&&w.BAN.find(x=>x.hien&&x.id===id);
      if(b){w.toiBan(b);$('zones').querySelectorAll('[data-z]').forEach(x=>x.setAttribute('aria-pressed','false'))}else window.__hq3d.mo(id)});
    o.addEventListener('pointerover',ev=>ro(ev,true));o.addEventListener('pointerout',ev=>ro(ev,false));o.addEventListener('focusin',ev=>ro(ev,true));o.addEventListener('focusout',ev=>ro(ev,false))}
  try{hqKey=''}catch(e){}}
/* Sân khấu 3D của Tổng quan (trang máy chủ, màn rộng): trang /thu-3d nhúng trong một khung, nằm trên sân khấu ảnh. Khung dựng được cảnh thì báo về và sân khấu ảnh ẩn đi;
   không dựng được (máy không có WebGL, quá 12 giây không báo) thì bỏ khung, sân khấu ảnh dùng như cũ. Danh sách phòng ban, bàn và trạng thái do trang này đưa sang. */
var HQ3D={f:null,ok:false,ds:[],t:0};
function hq3dCua(){try{return HQ3D.ok&&HQ3D.f&&HQ3D.f.contentWindow.__thu3d||null}catch(e){return null}}
function hq3dDay(){const w=hq3dCua();if(w)try{w.nhung({ds:HQ3D.ds,snap:live&&LIVE&&!LIVE.cong_khai?LIVE:null,mp:!live})}catch(e){}}
function hq3dBo(){clearTimeout(HQ3D.t);if(HQ3D.f)HQ3D.f.remove();HQ3D.f=null;HQ3D.ok=false;document.querySelectorAll('.tq-san,.o-san').forEach(c=>c.classList.remove('co-3d'))}
/* Một sân khấu cho cả Tổng quan và Sơ đồ văn phòng: chỉ có một khung 3D. Đổi trang thì chuyển chính khung đó sang ô sân khấu của trang kia bằng moveBefore
   (trình duyệt giữ nguyên trang bên trong khung: không tải lại, không dựng cảnh mới), báo sân khấu đổi ngữ cảnh; sang trang khác thì báo sân khấu thôi vẽ, dữ liệu vẫn gửi đều.
   Trình duyệt chưa có moveBefore thì khung ở yên Tổng quan, Sơ đồ dùng sân khấu ảnh như trước. */
const HQ3D_DOI=typeof Element.prototype.moveBefore==='function';
function hq3dNoi(p){return p&&(p.id==='tq'||p.id==='sodo')?p.querySelector('[data-san]'):null}
function hq3dTheo(p){if(p)HQ3D.p=p;p=HQ3D.p;const f=HQ3D.f;if(!f)return;const c=hq3dNoi(p),cu=f.parentNode;
  if(c&&c!==cu&&HQ3D_DOI){if(HQ3D.ok)c.classList.add('co-3d');try{c.moveBefore(f,c.firstChild);if(cu)cu.classList.remove('co-3d')}catch(e){c.classList.remove('co-3d')}}
  const w=hq3dCua(),hien=!!c&&c===f.parentNode,ngu=hien?p.id:'';if(!w||!w.nguCanh)return;
  try{if(hien){const doi=ngu!==HQ3D.ngu;HQ3D.ngu=ngu;w.ngung(false);w.nguCanh(ngu);hq3dGiu();hq3dDay();if(doi&&ngu==='sodo')w.chonId(String(selected),false)}else{HQ3D.ngu='';w.ngung(true)}}catch(e){}}
function hq3dGiu(){const w=hq3dCua(),f=HQ3D.f;if(!w||!w.giuNgoai||!f)return;const o=f.getBoundingClientRect(),ra=[];      /* dải số đo nổi ở góc trên của trang Sơ đồ: báo sân khấu để nhãn không chui xuống dưới */
  if(HQ3D.ngu==='sodo'){const e=$('rail'),r=e&&e.getBoundingClientRect();if(r&&r.width&&r.height)ra.push([r.left-o.left-6,r.top-o.top-6,r.right-o.left+6,r.bottom-o.top+6])}try{w.giuNgoai(ra)}catch(e){}}
window.hq3dChon=id=>{if(HQ3D.ngu==='sodo'){const w=hq3dCua();if(w&&w.chonId)try{w.chonId(String(id))}catch(e){}}};      /* trang chọn một mục ở Sơ đồ (từ thẻ, từ danh sách): sân khấu bay tới mục đó */
window.hq3dBay=id=>{if(HQ3D.ngu==='sodo'){const w=hq3dCua();if(w&&w.chonId)try{w.chonId(String(id),true,true)}catch(e){}}};      /* thao tác "Hướng camera tới bàn này", "Theo dõi" của thẻ chi tiết: máy quay của sân khấu bay lại tới mục đó dù nó đang được chọn sẵn */
function hq3dMo(){const c=(HQ3D_DOI&&hq3dNoi(HQ3D.p))||document.querySelector('[data-san]');if(!HQ||HQ3D.f||!c||innerWidth<1100)return;const f=document.createElement('iframe');f.id='san-3d';f.title='Trụ sở 3D';f.src='thu-3d?nhung=1'+(TC?'&vo=tc':'')+(/[?&]giam=1/.test(location.search)?'&giam=1':'');c.insertBefore(f,c.firstChild);HQ3D.f=f;HQ3D.t=setTimeout(()=>{if(!HQ3D.ok)hq3dBo()},12000)}
window.__hq3d={sanSang(){if(!HQ3D.f)return;HQ3D.ok=true;clearTimeout(HQ3D.t);HQ3D.f.parentNode.classList.add('co-3d');hq3dDay();hq3dTheo()},hong(){hq3dBo()},
  chon(id){if(HQ3D.ngu!=='sodo'||!E[id])return;stopTour();select(String(id));pbKey=nvKey='';veTrang()},      /* Sơ đồ văn phòng: bấm một bàn hay phòng trên sân khấu thì thẻ chi tiết của trang mở mục đó, như bấm nhãn trên ảnh */
  mo(id){const b=$('so2d').querySelector('[data-so2d="'+(window.CSS&&CSS.escape?CSS.escape(id):id)+'"]');if(b)b.click();else if(window.moThe)moThe('pb')},
  khuDoi(kv){const m={all:'all',dh:'dh',kho:'kho',ws:'lv'}[kv]||'';$('zones').querySelectorAll('[data-z]').forEach(x=>x.setAttribute('aria-pressed',String(x.dataset.z===m)))},      /* máy quay của sân khấu sang khu nào thì thanh chọn khu sáng nút đó */
  ve(){$('zones').querySelectorAll('[data-z]').forEach(x=>x.setAttribute('aria-pressed',String(x.dataset.z==='all')))}};
if(HQ){hq3dMo();addEventListener('resize',()=>{hq3dMo();hq3dGiu()});setInterval(hq3dDay,3000)}       /* cửa sổ mở hẹp rồi mới kéo rộng thì lúc đó mới dựng khung */
document.addEventListener('click',ev=>{const d=$('tk');if(d&&d.open&&!d.contains(ev.target))d.open=false});
$('btn-tk').addEventListener('click',()=>{if(window.moThe)moThe('ops')});
if(ANH){if(window.ResizeObserver)new ResizeObserver(hqCo).observe($('view'));addEventListener('resize',hqCo);document.addEventListener('fullscreenchange',hqCo);
  const KHU={all:[1,50,50],dh:[1.55,52,24],kho:[1.55,72,48],lv:[1.5,52,66]};
  $('zones').addEventListener('click',ev=>{const b=ev.target.closest('[data-z]');if(!b||!KHU[b.dataset.z])return;const k=KHU[b.dataset.z];hqZ.z=k[0];hqZ.x=k[1];hqZ.y=k[2];hqCo();{const w=hq3dCua();if(w)w.khu({all:'all',dh:'dh',kho:'kho',lv:'ws'}[b.dataset.z])}
    $('zones').querySelectorAll('[data-z]').forEach(x=>x.setAttribute('aria-pressed',String(x===b)))});
  $('btn-in').addEventListener('click',()=>{const w=hq3dCua();if(w){w.phong(1);return}hqZ.z=Math.min(2.6,hqZ.z+.3);hqCo()});$('btn-out').addEventListener('click',()=>{const w=hq3dCua();if(w){w.phong(-1);return}hqZ.z=Math.max(1,hqZ.z-.3);hqCo()});
  $('btn-full').addEventListener('click',()=>{const v=hq3dCua()&&HQ3D.f.parentNode.classList.contains('co-3d')?HQ3D.f.parentNode:$('view');if(document.fullscreenElement)document.exitFullscreen();else if(v.requestFullscreen)v.requestFullscreen().catch(()=>{})});
  const mk=document.querySelector('.hieu .mk');if(mk)mk.dataset.c=String(SYS||'').trim().charAt(0).toUpperCase();
  const KH={all:'<path d="M2.500 8l1.500-4.500h12L17.500 8M4 8.500v8h12v-8M2.500 8h15M8 16.500v-4.500h4v4.500"/>',dh:'<path d="M2.500 10h3.500l2-5 3.500 10 2-5h4"/>',kho:'<path d="M10 3l7 3.500-7 3.500-7-3.500zM3 10l7 3.500 7-3.500M3 13.500L10 17l7-3.500"/>',lv:'<circle cx="7.500" cy="7" r="2.800"/><path d="M2.500 16c.400-3 2.300-4.500 5-4.500s4.600 1.500 5 4.500"/><circle cx="14" cy="7.500" r="2.200"/><path d="M13.500 11.500c2.200.200 3.600 1.600 4 4.500"/>'};
  $('zones').querySelectorAll('[data-z]').forEach(b=>{if(KH[b.dataset.z])b.insertAdjacentHTML('afterbegin','<svg class="hq-kh" viewBox="0 0 20 20" aria-hidden="true">'+KH[b.dataset.z]+'</svg>')})}
function ve2d(){
  if(!phang)return;const el=$('so2d');
  const on=ids=>ids.filter(id=>R[id]?R[id].online:stCua(E[id])==='ready').length,
    khu=[['dh','Điều hành',['brain','report'].concat(PHONG.map(d=>d.ma)),'đang chạy'],['kho','Kho và hạ tầng',['vault','sync','kho','backup','cloud'],'đang chạy'],
      ['lv','Khu làm việc',ROOMS.map(r=>r.id),live?'đang kết nối':'trong ca'],['ai','AI Lab',MODELS.map(m=>m.id),'sẵn sàng']].map(k=>[k[0],k[1],k[2].filter(id=>E[id]),k[3]]).filter(k=>k[2].length),
    t=tramOn&&LIVE&&LIVE.tram&&LIVE.tram.tuoi!=null?Date.now()/1000-LIVE.tram.tuoi:0,   /* bàn nhân viên: lúc máy chủ ghi bản trạng thái */
    phu=x=>x[2].every(id=>!R[id]&&stCua(E[id])==='an')?'không chia sẻ':x[0]==='lv'&&t?(x[2].some(id=>stCua(E[id])==='kr')?'không rõ':on(x[2])+'/'+x[2].length+' '+x[3])+', cập nhật lúc '+tstr(t):on(x[2])+'/'+x[2].length+' '+x[3],
    k=JSON.stringify([Math.floor(t/60)].concat(khu.map(x=>x[2].map(id=>{const e=E[id],r=R[id];return[e.name,e.st,e.stt,actOf(id),r?[r.staff,r.online,(r.agents||[]).filter(a=>a.active).length]:0]}))));
  if(k!==k2d){k2d=k;
    const a=document.activeElement,dang=a&&el.contains(a)?a.dataset.so2d:null;
    el.classList.toggle('co-ai',khu.some(x=>x[0]==='ai'));
    if(ANH){el.innerHTML=veAnh(khu);hqCo()}else el.innerHTML=khu.map(x=>'<section class="khu2 khu-'+x[0]+'" aria-labelledby="k2-'+x[0]+'"><h3 id="k2-'+x[0]+'">'+esc(x[1])+' <small>'+esc(phu(x))+'</small></h3><ul>'+x[2].map(o2d).join('')+'</ul></section>').join('');
    if(dang){const b=el.querySelector('[data-so2d="'+(window.CSS&&CSS.escape?CSS.escape(dang):dang)+'"]');if(b)b.focus({preventScroll:true})}}
  el.querySelectorAll('[data-so2d]').forEach(b=>{const p=String(b.dataset.so2d===selected);if(b.getAttribute('aria-pressed')!==p)b.setAttribute('aria-pressed',p)})}
$('so2d').addEventListener('click',ev=>{const b=ev.target.closest('[data-so2d]');if(!b)return;const id=b.dataset.so2d;stopTour();
  if(b.closest('#tq')&&window.moThe)moThe(R[id]?'nv':'pb');select(id,true);pbKey=nvKey='';veTrang()});
/* đổi trang: tên trang lên đầu trang. Văn phòng 3D đi theo trang có chỗ cho nó (Tổng quan hay Sơ đồ).
   Ở Tổng quan thẻ của thứ đang chọn nổi trên văn phòng, thu gọn; ở các trang có ô chi tiết thì thẻ nằm trong ô đó */
window.doiTrang=(b,p)=>{
  const t0=(b.querySelector('.nhan')||b).textContent.trim(),t=b.dataset.the==='tq'&&!tramOn&&!TC?t0+' – Agent Company HQ':t0,h=$('tieu-de');if(h&&h.textContent!==t)h.textContent=t;
  const so=p&&p.querySelector('[data-san]'),san=$('san');if(so&&san.parentNode!==so)so.appendChild(san);
  {const cu=HQ3D.p;if(p)p.classList.toggle('lien',!!(HQ3D_DOI&&HQ3D.ok&&cu&&cu!==p&&hq3dNoi(cu)&&hq3dNoi(p)))}      /* Tổng quan sang Sơ đồ hay ngược lại: cùng một sân khấu nên trang hiện ngay, không mờ dần */
  hq3dTheo(p);
  if(so)$('nogl').inert=so.classList.contains('ban-san');   /* Bàn Việc, trang Giấy tờ: văn phòng chỉ là ô xem trước, bấm Xem cả văn phòng mới mở */
  if(p&&p.id==='tq'){if(card.parentNode!==view){view.appendChild(card);card.classList.remove('insp');cardMo(false)}}
  else{const o=p&&p.querySelector('[data-insp]');if(o&&card.parentNode!==o){o.appendChild(card);card.classList.add('insp')}}
  /* mở Bàn làm việc mà thẻ đang là của một phòng ban (hay ngược lại) thì chọn sẵn mục đầu của trang đó */
  if(p&&p.id==='nv'&&!R[selected]&&ROOMS.length)select(ROOMS[0].id);else if(p&&p.id==='pb'&&(R[selected]||selected==='me'))select('brain');
  if(so)requestAnimationFrame(resize)};
{const the=$(tramOn?'cb':'ben').querySelector('[role="tablist"]'),b=the&&the.querySelector('[aria-selected="true"]');if(b)window.doiTrang(b,$(b.dataset.the))}
{const sg=$('tq-song');if(sg){sg.textContent=live?'Trực tiếp':'Mô phỏng';sg.classList.toggle('mp',!live)}}
/* bấm trong các trang mới */
$('desk').addEventListener('click',ev=>{
  const c=ev.target.closest('[data-chon]');if(c){stopTour();const id=c.dataset.chon,ve=c.closest('#tq');if(ve&&window.moThe)moThe(R[id]?'nv':'pb');select(id,true);pbKey=nvKey='';veTrang();return}
  const m=ev.target.closest('[data-mo-the],[data-mo]');if(m&&window.moThe){moThe(m.dataset.moThe||m.dataset.mo);return}
  const k=ev.target.closest('#tq-bc [data-cot]');if(k){setTab(k.dataset.cot);return}});
/* Tổng quan để yên chừng một phút thì máy quay tự lượn chậm quanh văn phòng, như màn hình theo dõi; chạm chuột, cuộn hay gõ phím là dừng */
{let yen=0,troi=false;const dung=()=>{yen=0;if(troi){troi=false;ctl.autoRotate=false;ctl.autoRotateSpeed=.8}};
  ['pointerdown','wheel','keydown'].forEach(n=>window.addEventListener(n,dung,{passive:true,capture:true}));
  setInterval(()=>{const tq=$('tq');if(matchMedia('(prefers-reduced-motion:reduce)').matches||tramOn||!tq||tq.classList.contains('an')||!tq.contains(view)||tourTimer||followId||(ctl.autoRotate&&!troi)){yen=0;return}
    yen+=5;if(yen>=60&&!troi){troi=true;camFly=null;ctl.autoRotateSpeed=.25;ctl.autoRotate=true}},5000)}
trangSan=true;veTrang();
/* cuộn mượt bằng Lenis; vùng tự cuộn bên trong (cột bên, danh sách phiếu, khung 3D, ô nhập) giữ cách cuộn riêng */
if(window.Lenis&&!matchMedia('(prefers-reduced-motion:reduce)').matches){try{
  window.cuonMuot=new Lenis({autoRaf:true,duration:.9,prevent:n=>{for(let e=n;e&&e!==document.body;e=e.parentElement){
    if(e.id==='view'||e.tagName==='CANVAS'||e.tagName==='TEXTAREA'||e.tagName==='SELECT'||e.tagName==='DIALOG')return true;
    const o=getComputedStyle(e).overflowY;if((o==='auto'||o==='scroll')&&e.scrollHeight>e.clientHeight+1)return true}return false}})}catch(e){}}
requestAnimationFrame(loop);
}
/* trang điều hành đã có mật khẩu mà phiên hết hạn hay đã đăng xuất: lệnh bị trả 401 kèm X-Can-Dang-Nhap, trang chuyển sang đăng nhập */
{const f0=window.fetch.bind(window);window.fetch=(...a)=>f0(...a).then(r=>{if(r.status===401&&r.headers.get('X-Can-Dang-Nhap')==='1')location.href='/dang-nhap';return r})}
(async()=>{
  const local=/^https?:$/.test(location.protocol)&&/^(localhost|127\.0\.0\.1)$/.test(location.hostname);let s=null;
  if(local&&location.hash!=='#mo-phong'){try{const r=await fetch('/api/state?since=0',{cache:'no-store'});if(r.ok)s=await r.json()}catch(e){}}
  main(s,local);
})();
