/* ================= bàn của nhân viên trên Bàn Việc =================
   Trang này cũng chạy trên máy nhân viên, do Bàn Việc phục vụ. Khi đó trạng thái có thêm khoá "tram": bàn lệnh của chủ ẩn đi,
   thay bằng bàn của nhân viên: lấy tài liệu, tài liệu đã lấy, việc được giao. Văn phòng 3D ở trên chỉ để xem. */
var tramOn=!!(live&&LIVE&&LIVE.tram),thaDang=[],tramKey='',xinMa=null,xinHet=0,tveSeen={},tveFirst=true;
function tramPost(u,b){return fetch(u,{method:'POST',headers:{'Content-Type':'application/json','X-Tram':'1'},body:JSON.stringify(b||{})}).then(r=>r.json().then(j=>{if(r.status===423)j.loi=j.loi||CL_CAU.chan;return j})).catch(()=>({loi:'Bàn Việc không trả lời. Bấm đúp BanViec.exe để mở lại.'}))}
function tramAgo(t){const d=Math.max(0,Date.now()/1000-t);return d<90?'vừa xong':d<3600?Math.round(d/60)+' phút trước':d<86400?Math.round(d/3600)+' giờ trước':Math.round(d/86400)+' ngày trước'}
function xinBao(cls,html){$('xin-kq').hidden=false;const p=$('xin-tra');p.className='tra '+cls;p.innerHTML=html}
function loaiTep(ten){const d=(/\.([0-9a-z]+)$/i.exec(ten)||[0,''])[1].toLowerCase();
  return{docx:['W','DOC'],doc:['W','DOC'],xlsx:['X','XLS'],xls:['X','XLS'],csv:['X','CSV'],pdf:['P','PDF'],pptx:['S','PPT'],ppt:['S','PPT'],png:['A','ẢNH'],jpg:['A','ẢNH'],jpeg:['A','ẢNH']}[d]||['',d.slice(0,4).toUpperCase()||'FILE']}
/* cục nam châm trên ô gửi: mỗi trạng thái một nét mặt và một câu nói */
var chamHen=0;const CHAM={ranh:'Thả giấy tờ vào đây, còn lại để máy chủ lo!',keo:'Ô, có hàng! Thả ra đi!',gui:'Đang hút về máy chủ…',xong:'Xong! Máy chủ sẽ tự đặt tên và xếp đúng mục.'},
  CHAM_KT={ranh:'Sổ sách hôm nay đâu? Thả vào đây nào!',keo:'Ô, có sổ! Thả ra đi!',gui:'Đang cất vào thư mục Ke-toan…',xong:'Xong! Máy tự đưa về công ty.'};
function cham(tt,loi){const th=$('tha'),b=$('cham-noi');if(!th||(th.dataset.tt===tt&&!loi))return;th.dataset.tt=tt;clearTimeout(chamHen);
  const moi=b.cloneNode(false);moi.textContent=tt==='loi'?'Ối, chưa gửi được: '+loi:(ktBan?CHAM_KT:CHAM)[tt];b.replaceWith(moi);   /* thay nút để bong bóng nảy lại */
  if(tt==='xong'||tt==='loi')chamHen=setTimeout(()=>cham('ranh'),tt==='loi'?7000:4200)}
function phao(el){   /* vụn sắt, vụn đồng, vụn nhôm tung lên rồi rơi */
  if(!el||!window.gsap||matchMedia('(prefers-reduced-motion:reduce)').matches)return;const r=el.getBoundingClientRect?el.getBoundingClientRect():{left:el.x,top:el.y,width:0,height:0},x=r.left+r.width/2,y=r.top+r.height/3;
  const mau=['#e5484d','#ffb224','#30c48d','#5b8def','#c9d1dc','#c9773b'];
  for(let i=0;i<22;i++){const e=document.createElement('i');e.className='vun';e.style.setProperty('--c',mau[i%mau.length]);if(i%3===0)e.style.borderRadius='50%';document.body.appendChild(e);
    const a=rnd(0,PI*2),v=rnd(90,260),vx=Math.cos(a)*v,vy=Math.sin(a)*v-120,o={t:0},q=rnd(-540,540);
    gsap.to(o,{t:1,duration:rnd(.7,1.15),ease:'power1.out',onUpdate(){const t=o.t;gsap.set(e,{x:x+vx*t,y:y+vy*t+330*t*t,rotation:q*t,opacity:1-t*t*t})},onComplete(){e.remove()}})}}
/* gửi xong: mỗi file một tấm phiếu bay từ ô thả về kho hồ sơ trong văn phòng. Lấy được một file: tấm phiếu bay từ kho về kệ giấy */
function bayVeKho(ds,noi){noi=noi||'kho';
  if(!window.gsap||matchMedia('(prefers-reduced-motion:reduce)').matches)return;const th=$('tha').getBoundingClientRect(),a={x:th.left+70,y:th.top+th.height/2},d=diemTren(noi);phao($('tha'));
  if(!d){flare(noi,1.6);return}
  ds.forEach((ten,i)=>setTimeout(()=>bayGiua(a,d,ten,true,()=>{vongLan(d.x,d.y);flare(noi,1.8)}),i*190))}
function bayTuKho(ten){
  if(!window.gsap||matchMedia('(prefers-reduced-motion:reduce)').matches)return;const k=$('nhan-ds').getBoundingClientRect(),b={x:k.left+34,y:clamp(k.top+24,100,innerHeight-50)},d=diemTren('kho');
  if(!d){phao(b);return}
  flare('kho',1.6);bayGiua(d,b,ten,false,()=>phao(b))}
/* trợ lý là một con ốc sáu cạnh có mặt: đang làm thì nhún và cười, đang chờ thì chớp mắt, đã dừng hay chưa có thì ngủ */
function ocSvg(st,co){co=co||44;const mieng=st==='lam'?'M16.5 27q5.5 4.6 11 0':'M17.5 28.5h9',
  mat=st==='ngu'?'<path class="mat-nham" d="M13.5 21q2.5 2.2 5 0M25.5 21q2.5 2.2 5 0"/>':'<g class="mat"><circle cx="16" cy="21" r="2.5"/><circle cx="28" cy="21" r="2.5"/></g>';
  return'<svg class="oc '+st+'" viewBox="0 0 44 44" width="'+co+'" height="'+co+'" aria-hidden="true"><path class="vo" d="M22 3.5l16.5 9.5v19L22 41.5 5.5 32V13z"/>'+mat+'<path class="mieng" d="'+mieng+'"/>'+(st==='ngu'?'<text class="z" x="32" y="13">z</text>':'')+'</svg>'}
/* trợ lý đang làm khi có việc của nó trong hộp Đang làm, hay lời gần nhất của nó là nhận việc */
function tlLam(t,a){const v=((t.viec||{}).lam||{}).ds||[],cua=v.find(x=>x.ai===a.ten);return cua?cua.ten:/^(Đang làm|Nhận việc):\s*/.test(a.viec||'')?String(a.viec).replace(/^(Đang làm|Nhận việc):\s*/,''):''}
function tlTt(t){const kt0=t.tro_ly===false,dung=!t.song&&!kt0,ds=t.tac_nhan||[];
  if(kt0)return{st:'ngu',ten:'Chưa có trợ lý',chu:'Máy này chưa cài Claude Code. Gửi và lấy giấy tờ vẫn dùng bình thường.'};
  if(dung)return{st:'ngu',ten:'Trợ lý đã dừng',chu:'Mở trang Máy này, bấm Thoát Bàn Việc rồi mở lại BanViec.exe.'};
  const lam=ds.map(a=>[a,tlLam(t,a)]).filter(x=>x[1]);
  if(lam.length)return{st:'lam',ten:lam[0][0].ten,chu:'Đang làm “'+lam[0][1]+'”',them:ds.length-1};
  return{st:'cho',ten:ds.length?ds[0].ten:'Trợ lý',chu:'Đang chờ việc. Có việc giao là tự nhận.',them:ds.length-1}}
/* đầu trang Giấy tờ: đèn nối máy chủ, trợ lý đang làm gì, ba con số. Số đổi thì loé và đếm lên dần */
let banSoCu=null,ktSo=null;
function veBanSo(){const t=LIVE.tram||{},el=$('ban-so');if(!el)return;const v=t.viec||{cho:{so:0},lam:{so:0},xong:{so:0}};
  const o=ktBan?[['Sổ hôm nay',ktSo?ktSo.nay+' file':'…',ktSo&&ktSo.nay?'đã bỏ vào thư mục Ke-toan':'chưa có file nào'],['Bảy ngày qua',ktSo?ktSo.tuan+' file':'…','sổ sách đã nộp'],['Chờ giải trình',ktSo?ktSo.cho+' khoản':'…',ktSo&&ktSo.cho?'tiền qua ngân hàng':'không còn khoản nào']]
    :[['Đã gửi lên',(t.so_gui||0)+' file',t.gui&&t.gui[0]?'gần nhất '+tramAgo(t.gui[0].luc):'chưa gửi file nào'],['Đã lấy về',(t.so_nhan||0)+' file',t.nhan&&t.nhan[0]?'gần nhất '+tramAgo(t.nhan[0].luc):'kệ còn trống'],
      ['Việc được giao',v.lam.so?v.lam.so+' đang làm':v.cho.so?v.cho.so+' đang chờ':'0 việc',(v.cho.so&&v.lam.so?v.cho.so+' chờ, ':'')+v.xong.so+' việc đã xong']];
  const k=JSON.stringify(o);if(el.dataset.k===k)return;el.dataset.k=k;
  el.innerHTML=o.map(x=>'<div><dt>'+esc(x[0])+'</dt><dd class="v">'+esc(x[1])+'</dd><dd class="s">'+esc(x[2])+'</dd></div>').join('');
  if(banSoCu)o.forEach((x,i)=>{if(banSoCu[i]!==x[1]){const d=el.children[i].querySelector('.v');if(d)demDoi(d,banSoCu[i],x[1])}});banSoCu=o.map(x=>x[1])}
/* máy chủ nhìn từ máy này (bản 59): hỏi thẳng Syncthing trên máy này trước (t.noi). Không hỏi được thì theo tuổi bản trạng thái chung: quá năm phút
   là Không rõ, không phải Mất kết nối. Mất kết nối chỉ khi Syncthing trên máy này nói không nối được máy chủ */
function mayChuTt(t){const n=t.noi||{},tu=t.tuoi,cn=tu==null?'':'cập nhật lúc '+tstr(Date.now()/1000-tu),
    chung=['xau','Chưa thấy thư mục Chung của công ty.','Nhờ người điều hành chia sẻ thư mục Chung cho máy này trong Syncthing, hay tự chỉ chỗ ở dòng cuối khung này.'];
  if((t.vang||{}).tt==='tam')return{st:'vua',chu:'Máy chủ đang khởi động lại',gia:'Đang nối lại',phu:cn,     // Bàn Việc bản 68: máy chủ tạm vắng, tự nối lại
    viec:['vua','Máy chủ đang khởi động lại.','Máy này tự nối lại khi máy chủ lên, bạn không cần bấm gì. File vẫn nằm trên máy này, không mất.']};
  if(n.tt==='mat')return{st:'xau',chu:'Mất kết nối máy chủ',gia:'Mất kết nối',phu:n.lien_lac?'liên lạc lần cuối '+tramAgo(n.lien_lac):'',
    viec:['xau','Mất kết nối với máy chủ.','Syncthing trên máy này không nối được máy chủ'+(n.lien_lac?' từ '+tstr(n.lien_lac):'')+'. Kiểm tra mạng và Syncthing. File vẫn nằm trên máy này, không mất.']};
  if(n.tt==='noi')return tu==null?{st:'xau',chu:'Đã nối máy chủ, chưa có thư mục Chung',gia:'Đã kết nối',phu:'chưa có thư mục Chung',viec:chung}
    :tu>600?{st:'vua',chu:'Máy chủ im lặng '+Math.round(tu/60)+' phút',gia:'Đã kết nối',phu:cn,viec:['vua','Máy chủ im lặng '+Math.round(tu/60)+' phút.','Máy này vẫn nối được máy chủ nhưng máy chủ chưa ghi trạng thái mới. Báo người điều hành xem máy chủ.']}
    :{st:'ok',chu:'Đã nối máy chủ',gia:'Đã kết nối',phu:cn,viec:null};
  if(tu==null)return{st:'xau',chu:'Chưa thấy máy chủ',gia:'Chưa kết nối',phu:'',viec:chung.slice(0,1).concat(['Chưa thấy máy chủ.',chung[2]])};
  if(tu>300)return{st:'vua',chu:'Không rõ kết nối máy chủ',gia:'Không rõ',phu:cn,viec:['vua','Không rõ máy chủ còn kết nối không.','Bản trạng thái máy chủ '+cn+', đã quá năm phút, và chưa hỏi được Syncthing trên máy này. Kiểm tra Syncthing đang chạy và máy có mạng. File vẫn nằm trên máy này, không mất.']};
  return{st:'ok',chu:'Đã nối máy chủ',gia:'Đã kết nối',phu:cn,viec:null}}
function veBanDau(t){
  {const m=mayChuTt(t),yeu=m.st,chu=m.chu,b=$('ban-tt');
    if(b.className!=='ban-tt '+yeu)b.className='ban-tt '+yeu;if(b.lastChild.textContent!==chu)b.lastChild.textContent=chu}
  {const x=tlTt(t),b=$('ban-tl'),k=JSON.stringify(x)+ktBan;if(b.dataset.k!==k){b.dataset.k=k;
    b.innerHTML=ocSvg(x.st)+'<span class="nd"><b>'+esc(x.ten)+(x.them>0?' <small>và '+x.them+' trợ lý nữa</small>':'')+'</b><span>'+esc(x.chu)+'</span></span>'+(x.st==='lam'?'<i class="cham3" aria-hidden="true"><u></u><u></u><u></u></i>':'')+'<span class="them">'+(ktBan?'Việc của bàn':'Xem việc')+'</span>';
    b.setAttribute('aria-label',x.ten+': '+x.chu)}}
  veBanSo()}
/* trang Máy này: đầu trang một dòng thấp, máy có ổn không. Có chuyện thì ngay dưới dòng đó là từng chuyện kèm cách xử lý, gọn một đoạn mỗi chuyện
   (chuyện máy tự kiểm ở #vd). Ba ô bên dưới chỉ tóm tắt máy chủ, trợ lý, file chờ gửi: ô đang có chuyện thì đổi màu, cách xử lý không nhắc lại ở ô */
function veMayTt(t){const kt0=t.tro_ly===false,ds=t.tac_nhan||[],x=tlTt(t),vd=(t.van_de||[]).length,viec=[],hg=t.hop_gui,
    mc=mayChuTt(t),may=mc.st,tl=kt0?'tat':x.st==='ngu'?'xau':!ds.length?'tat':'ok',lam=ds.filter(a=>tlLam(t,a)).length;
  if(mc.viec)viec.push(mc.viec);
  if(tl==='xau')viec.push(['xau','Các trợ lý đã dừng.','Bấm Thoát Bàn Việc ở cuối trang, rồi mở lại BanViec.exe.']);
  if(t.ban_moi)viec.push(['vua','Có bản Bàn Việc mới.','Bàn Việc tự cập nhật khi trợ lý rảnh, hay bấm cập nhật ngay.','<button type="button" class="btn go" id="tram-cn">Cập nhật ngay</button>']);
  const n=viec.length+vd,muc=viec.some(v=>v[0]==='xau')?'xau':n?'vua':'ok',
    h='<div class="mt-dau"><b><i class="mt-den" aria-hidden="true"></i>'+(n?'Cần bạn xem '+n+' việc':'Hoạt động tốt')+'</b>'+
      '<button type="button" class="btn" id="tram-mo" title="'+esc(t.thu_muc)+'">Mở thư mục làm việc</button></div>'+
      (viec.length?'<ul class="mt-viec">'+viec.map(v=>'<li class="'+v[0]+'"><p><b>'+v[1]+'</b> '+v[2]+'</p>'+(v[3]||'')+'</li>').join('')+'</ul>':'');
  const k=$('may-tinh');if(k.className!=='may-tinh '+muc)k.className='may-tinh '+muc;
  const el=$('may-tt');if(el.dataset.k!==h){el.dataset.k=h;el.innerHTML=h}
  const o=(lop,ten,gia,phu)=>'<li class="'+lop+'"><span>'+ten+'</span><b>'+gia+'</b>'+(phu?'<small>'+phu+'</small>':'')+'</li>',
    so=o(may,'Máy chủ',mc.gia,esc(mc.phu))
      +o(tl,'Trợ lý',kt0?'Chưa có':tl==='xau'?'Đã dừng':!ds.length?'Chưa mở':ds.length+' đang trực',kt0?'máy chưa cài Claude Code':tl==='ok'?(lam?lam+' đang làm việc':'đang chờ việc'):'')
      +o(hg&&hg.so_cho?'cho':'ok','Chờ gửi',hg?hg.so_cho+' file':'Không rõ',!hg?'':hg.so_cho?(hg.tu_gui?'tự gửi lúc '+esc(hg.gio):'chờ bạn bấm Gửi ngay'):(hg.luc?'lần gửi gần nhất '+tramAgo(hg.luc):'chưa gửi lần nào'));
  const s2=$('may-so');if(s2.dataset.k!==so){s2.dataset.k=so;s2.innerHTML=so}}
/* việc của một trợ lý dài quá hai dòng thì cắt ở dòng thứ hai, có nút Xem cả việc; bấm thì mở đủ, bấm lần nữa thì thu.
   Đo sau mỗi lần vẽ và mỗi khi khung đổi cỡ (thẻ vừa mở, cửa sổ kéo hẹp); vẽ lại vẫn nhớ trợ lý nào đang mở */
const tnMo=new Set();let tnRaf=0;
function tnCat(){document.querySelectorAll('.tn li[data-tn]').forEach(li=>{const p=li.querySelector('.tn-viec'),nut=li.querySelector('.tn-mo');if(!p||!nut)return;
  li.classList.remove('mo');const dai=p.scrollHeight>p.clientHeight+1,mo=dai&&tnMo.has(li.dataset.tn);li.classList.toggle('mo',mo);
  if(nut.hidden!==!dai)nut.hidden=!dai;const ch=mo?'Thu gọn':'Xem cả việc';if(nut.textContent!==ch)nut.textContent=ch;nut.setAttribute('aria-expanded',String(mo))})}
if(tramOn&&window.ResizeObserver){const ro=new ResizeObserver(()=>{cancelAnimationFrame(tnRaf);tnRaf=requestAnimationFrame(tnCat)});ro.observe($('tram-tn'));ro.observe($('tv-tl'))}
/* nhật ký của máy này: dòng mới trượt vào từ trên */
let tlogCu=null;
function veTlog(t){const ds=(t.nhat_ky||[]).slice(0,30),moi=new Set(),k=n=>n.luc+'|'+n.ai+'|'+n.loi;
  $('tram-log').innerHTML=ds.map(n=>{const kk=k(n);moi.add(kk);return'<li'+(tlogCu&&!tlogCu.has(kk)?' class="moi"':'')+'><time>'+esc(n.luc)+'</time><span class="dot'+(n.ai!=='tram'?' tl':'')+'" aria-hidden="true"></span><span>'+(n.ai!=='tram'?'<b>'+esc(n.ai)+'</b> ':'')+esc(n.loi)+'</span></li>'}).join('')||'<li class="none">Chưa có gì xảy ra trên máy này.</li>';
  tlogCu=moi}
/* gửi file lên: Bàn Việc chép file vào thư mục Gui-len trong thư mục làm việc (tài khoản kế toán: vào Ke-toan, theo ngày), Syncthing đưa về máy chủ */
const THA_MAX=20000,THA_LON=300*1048576,THA_SONG=4;let thaTien=null;   /* THA_SONG: số file gửi cùng lúc */
async function thaGui(files,them){
  const kt=ktBan,tat=Array.prototype.slice.call(files).map(f=>f&&f.f?f:{f:f,duong:String(f.webkitRelativePath||'').split('/').slice(0,-1).join('/')}),ds=tat.slice(0,THA_MAX),da=[],hong=[];   /* giữ danh sách ngay: ô chọn file bị xoá trắng sau khi gọi */
  thaDang=thaDang.filter(x=>x.tt==='dang').concat(them||[],tat.length>THA_MAX?[{ten:'Còn '+(tat.length-THA_MAX)+' file chưa gửi',tt:'loi',loi:'Mỗi lần gửi tối đa '+THA_MAX+' file. Thả tiếp phần còn lại.'}]:[]);   /* lời báo của lần thả trước không còn đúng nữa */
  if(ds.length)cham('gui');
  const tien=thaTien={tong:ds.length,xong:0,loi:0};let ve=0,i=0;
  const veLai=()=>{const n=Date.now();if(n-ve>250||tien.xong===tien.tong){ve=n;tramKey='';renderTram()}};   /* hàng nghìn file: vẽ lại bốn lần một giây, không vẽ lại mỗi file */
  veLai();
  async function tho(){while(i<ds.length){const {f,duong}=ds[i++];let j;
    if(!f.size)j={loi:'File rỗng (0 byte), không có gì để gửi.'};
    else if(/\.(gdoc|gsheet|gslides|gdraw|gform|gmap|gsite|gjam|gscript|gtable|gnote)$/i.test(f.name))j={loi:'Lối tắt Google Docs, không có nội dung. File trong thư mục Drive của công ty thì không cần gửi: máy chủ tự lấy về; cần lấy thì dán link của nó vào ô Cần lấy giấy gì.'};
    else if(/\.(lnk|url)$/i.test(f.name))j={loi:'Đây là lối tắt, không phải tài liệu. Tìm file thật rồi gửi file đó.'};
    else if(f.size>THA_LON)j={loi:'File lớn hơn 300 MB. Lưu thẳng file vào thư mục làm việc, máy tự đưa về máy chủ.'};
    else try{j=await (await fetch(kt?'/api/ke-toan/gui':'/api/gui',{method:'POST',headers:{'X-Tram':'1','X-Ten':encodeURIComponent(f.name),'X-Duong':encodeURIComponent(duong||''),'Content-Type':'application/octet-stream'},body:f})).json()}catch(e){j={loi:'Không đọc được file này. Đóng file nếu đang mở ở chương trình khác rồi gửi lại.'}}
    if(j.loi){tien.loi++;hong.push({ten:(duong?duong+'/':'')+f.name,tt:'loi',loi:j.loi})}else da.push(f.name);
    tien.xong++;veLai()}}
  await Promise.all(Array.from({length:Math.min(THA_SONG,ds.length)},tho));
  thaTien=null;
  thaDang=thaDang.concat(hong.slice(0,50),hong.length>50?[{ten:'Và '+(hong.length-50)+' file khác',tt:'loi',loi:'cũng không gửi được.'}]:[]);
  const loi=thaDang.filter(x=>x.tt==='loi');
  if(da.length){bayVeKho(da.slice(0,3),kt&&STAR.sosach?'sosach':'kho');toast((kt?'Đã bỏ '+da.length+' file vào sổ sách. Máy tự đưa về máy chủ.':'Đã gửi '+da.length+' file. Máy chủ nhận đủ thì cạnh file ghi “máy chủ đã nhận”.')+(loi.length?' '+hong.length+' file không gửi được, xem lý do ở từng mục.':''))}
  if(loi.length)cham('loi',loi.length>1||da.length?hong.length+' file, lý do ghi ở từng mục.':loi[0].loi);else if(da.length)cham('xong');else cham('ranh');
  tramKey='';renderTram();if(kt)ktTai()}
/* thả cả thư mục: lấy mọi file bên trong, kể cả trong thư mục con. Phải lấy các mục ngay trong lúc thả; đọc bên trong thì làm sau được */
function thaMo(e,ra,sau){
  if(ra.length>=THA_MAX)return Promise.resolve(0);
  if(e.isFile){if(sau&&/^(\.|~\$|thumbs\.db$|desktop\.ini$)/i.test(e.name))return Promise.resolve(0);   /* file ẩn của hệ điều hành, file khoá của Word và Excel: không phải giấy tờ */
    const duong=String(e.fullPath||'').replace(/^\/+/,'').split('/').slice(0,-1).join('/');    /* giữ cây thư mục đã thả: hai file cùng tên ở hai thư mục không đè nhau */
    return new Promise(r=>e.file(f=>{ra.push({f:f,duong:duong});r(1)},()=>r(0)))}
  if(!e.isDirectory||sau>5)return Promise.resolve(0);
  const rd=e.createReader();let n=0;
  const lo=()=>new Promise(r=>rd.readEntries(async ds=>{if(!ds.length)return r(n);for(const c of ds)n+=await thaMo(c,ra,sau+1);r(lo())},()=>r(n)));   /* mỗi lượt đọc chỉ trả một phần: đọc tới khi hết */
  return lo()}
async function thaMuc(en){
  const ra=[],bao=[];cham('gui');
  for(const e of en){const n=await thaMo(e,ra,0);if(e.isDirectory&&!n)bao.push({ten:e.name,tt:'loi',loi:'Thư mục không có file nào.'})}
  thaGui(ra,bao)}
async function xinGui(b){
  if(window.gsap&&!matchMedia('(prefers-reduced-motion:reduce)').matches){const r=$('xin-btn').getBoundingClientRect();tiaLua(r.left+r.width/2,r.top+6)}
  $('xin-btn').disabled=true;$('xin-ds').innerHTML='';xinBao('cho','Đã gửi về máy chủ, đang chờ trả lời. Thường mất 10 đến 30 giây; gõ khác tên file thì máy chủ phải đoán theo ý, có thể tới 2 phút. Không cần bấm lại.');
  const j=await tramPost('/api/xin',b);if(j.loi){xinBao('xau',esc(j.loi));$('xin-btn').disabled=false;return}
  xinMa=j.ma;xinHet=Date.now()+180000}
async function xinXem(){
  if(!xinMa)return;let j={};try{j=await (await fetch('/api/tra?ma='+xinMa,{cache:'no-store'})).json()}catch(e){}
  if(!j.tt){if(Date.now()>xinHet){xinMa=null;$('xin-btn').disabled=false;xinBao('xau','Máy chủ chưa trả lời. Kiểm tra Syncthing đang chạy và máy chủ đang bật, rồi thử lại.')}return}
  xinMa=null;$('xin-btn').disabled=false;const ds=j.ds||[];
  if(j.tt==='da-giao'){const ten=String(j.file||'').split('/').pop();xinBao('tot','Đã lấy về: '+esc(ten)+' <button type="button" class="btn" data-mo="'+esc(ten)+'">Mở file</button>');$('xin-in').value='';tramKey='';bayTuKho(ten)}
  else if(j.tt==='chon'){xinBao('',j.loi||('Có '+ds.length+' tài liệu khớp. Bấm Lấy ở tài liệu bạn cần.'));
    $('xin-ds').innerHTML=ds.map(x=>{const l=loaiTep(x.ten);return'<li><div class="pv ba"><i class="loai '+l[0]+'" aria-hidden="true">'+esc(l[1])+'</i><span class="nd"><span class="tt">'+esc(x.ten)+'</span><span class="tm">'+(x.loai?'<em>'+esc(x.loai)+'</em>':'')+esc(x.thu_muc)+', '+esc(x.ngay)+', '+x.kb+' KB'+(x.quyen==='duyet'?', cần người điều hành duyệt':'')+'</span></span><button type="button" class="btn go" data-chon="'+x.id+'">Lấy</button></div></li>'}).join('')}
  else xinBao(j.tt==='cho-duyet'?'':'xau',esc(j.loi||'Máy chủ chưa trả lời được.'))}
/* giao diện của tài khoản kế toán: kế toán làm số liệu bằng công cụ của mình, cuối ngày bỏ file vào thư mục Ke-toan, Syncthing tự đưa về máy chủ.
   Màn hình này chỉ nhận file thả vào, mở thư mục, và kể lại hôm nay đã bỏ vào gì. Loại tài khoản do máy chủ chọn lúc cấp */
var ktBan=false,ktLuc=0,ktHd={},ktQtKhoa='',ktNay=null;
/* tờ hướng dẫn của công ty viết bằng Markdown đơn giản: tiêu đề ##, danh sách đánh số, gạch đầu dòng. Mã hoá hết rồi mới dựng thẻ, nên chữ trong tờ không thành mã */
function ktMd(t){const kh=[],chu=s=>esc(s).replace(/`([^`]+)`/g,'<code>$1</code>').replace(/\*\*([^*]+)\*\*/g,'<b>$1</b>');let muc=null;
  String(t||'').split('\n').forEach(l=>{let m;if(/^#\s/.test(l))return;
    if((m=l.match(/^##+\s+(.*)/))){muc=null;kh.push('<h3>'+chu(m[1])+'</h3>')}
    else if((m=l.match(/^(\d+\.|-)\s+(.*)/))){const k=m[1]==='-'?'ul':'ol';if(!muc||muc.k!==k){muc={k:k,ds:[]};kh.push(muc)}muc.ds.push({c:chu(m[2]),con:[]})}
    else if((m=l.match(/^\s{2,}-\s+(.*)/))&&muc&&muc.ds.length){muc.ds[muc.ds.length-1].con.push(chu(m[1]))}
    else if(l.trim()){muc=null;kh.push('<p>'+chu(l.trim())+'</p>')}});
  return kh.map(x=>typeof x==='string'?x:'<'+x.k+'>'+x.ds.map(i=>'<li>'+i.c+(i.con.length?'<ul>'+i.con.map(c=>'<li>'+c+'</li>').join('')+'</ul>':'')+'</li>').join('')+'</'+x.k+'>').join('')}
/* các việc công ty đã soạn quy trình cho bàn kế toán: tạo hoặc mở sổ tháng này từ mẫu, xem tờ hướng dẫn. Chỉ vẽ lại khi danh sách đổi, để tờ hướng dẫn đang mở không bị đóng.
   Con số trên thẻ là số sổ tháng này chưa tạo */
function ktQt(ds,coChung){ds=ds||[];const khoa=JSON.stringify([ds,!!coChung]);
  {const n=ds.filter(q=>q.so&&!q.co).length+nhCho,b=$('kq-so'),c=n?String(n):'';if(b.textContent!==c)b.textContent=c}
  if(khoa===ktQtKhoa)return;ktQtKhoa=khoa;const tr=$('kt-trong');tr.hidden=!!ds.length;
  if(!ds.length)tr.innerHTML='<b>Chưa có mẫu sổ và tờ hướng dẫn nào cho bàn kế toán.</b> Khi người điều hành cài một quy trình trên máy chủ (ví dụ sổ quỹ), mẫu và tờ hướng dẫn tự về bàn này sau chừng một phút, không phải cài gì trên máy.';
  $('kt-qt').innerHTML=ds.map(q=>'<li><i class="kt-ic" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M5 4.5h11a2 2 0 0 1 2 2v13H7a2 2 0 0 1-2-2z"/><path d="M5 17.5a2 2 0 0 1 2-2h11M9 8.5h5M9 11.5h3"/></svg></i><div class="ten"><b>'+esc(q.ten)+'</b><span>'+esc(q.mo_ta)+'</span></div><div class="nut">'
    +(q.so?'<button type="button" class="btn go" data-kt-so="'+esc(q.ma)+'">'+(q.co?'Mở sổ tháng này':'Tạo sổ tháng này từ mẫu')+'</button>':'')
    +'<button type="button" class="btn" data-kt-hd="'+esc(q.ma)+'" aria-expanded="'+(ktHd[q.ma]?'true':'false')+'" aria-controls="kt-hd-'+esc(q.ma)+'">'+(ktHd[q.ma]?'Đóng hướng dẫn':'Xem hướng dẫn')+'</button></div>'
    +'<div class="kt-hd" id="kt-hd-'+esc(q.ma)+'"'+(ktHd[q.ma]?'':' hidden')+'>'+(ktHd[q.ma]||'')+'</div></li>').join('')}
/* tiền qua ngân hàng chờ giải trình: máy chủ đã ghi sẵn ngày giờ, số tiền, nội dung; kế toán chọn loại và ghi chú rồi bấm Ghi.
   Chỉ vẽ lại khi danh sách đổi, và giữ lại chữ đang gõ dở, để một khoản mới về không xoá mất dòng người dùng đang điền */
var nhKhoa='',nhSua={},nhCho=0,nhLoai={ra:[],vao:[],can:[]};
function nhTien(x){return(x.chieu==='vao'?'+':'−')+Number(x.tien).toLocaleString('vi-VN')+' đ'}
function nhLuc(s){const m=/^(\d{4})-(\d\d)-(\d\d) (\d\d):(\d\d)/.exec(s||'');return m?m[4]+':'+m[5]+' ngày '+m[3]+'/'+m[2]:''}
function nhDong(x,sua){const ds=nhLoai[x.chieu]||[],chon=sua?x.loai:(x.goi_y||'');
  return'<li data-nh="'+esc(x.id)+'"><div class="nh-dau"><b class="nh-tien '+x.chieu+'">'+nhTien(x)+'</b><span>'+(x.chieu==='vao'?'tiền vào':'tiền ra')+' lúc '+nhLuc(x.luc)+(x.nh||x.tk?', '+esc((x.nh||'tài khoản')+(x.tk?' đuôi '+x.tk:'')):'')+'</span></div>'
    +'<p class="nh-nd">'+(x.nd?esc(x.nd):'Ngân hàng không ghi nội dung cho khoản này.')+'</p>'
    +'<div class="nh-o"><select aria-label="Khoản này là gì"><option value="">Khoản này là gì?</option>'+ds.map(l=>'<option'+(l===chon?' selected':'')+'>'+esc(l)+'</option>').join('')+'</select>'
    +'<input type="text" maxlength="300" value="'+esc(sua?x.ghi_chu||'':'')+'" placeholder="Ghi chú: cho ai, việc gì" aria-label="Ghi chú"><button type="button" class="btn go" data-nh-ghi>Ghi</button></div></li>'}
function nhVe(d){d=d||{};const hop=$('nh'),cho=d.cho||[],xong=d.xong||[];nhCho=d.co?(d.so_cho||0):0;if(hop.hidden)hop.hidden=false;
  if(!d.co){   /* máy chủ chưa đặt khoản nào xuống (công ty chưa nối ngân hàng, hoặc chưa có giao dịch): vẫn bày mục này và nói rõ, để người ngồi bàn biết việc đó làm ở đây */
    if(nhKhoa!=='trong'){nhKhoa='trong';$('nh-dem').textContent='';$('nh-xong').hidden=true;
      $('nh-ds').innerHTML='<li class="none">Chưa có khoản nào. Khi công ty nối tài khoản ngân hàng với máy chủ, mỗi khoản tiền vào, ra sẽ tự hiện ở đây; bạn chỉ chọn nó là khoản gì (lương, ứng lương, chi hoạt động, rút tiền mặt...) rồi bấm Ghi.</li>'}
    return}
  nhLoai=d.loai||nhLoai;const sua=xong.filter(x=>nhSua[x.id]),con=xong.filter(x=>!nhSua[x.id]),khoa=JSON.stringify([cho.map(x=>x.id),xong.map(x=>[x.id,x.loai,x.ghi_chu]),Object.keys(nhSua)]);
  if(khoa===nhKhoa)return;nhKhoa=khoa;const ds=$('nh-ds'),giu={},dang=document.activeElement&&document.activeElement.closest?document.activeElement.closest('#nh-ds li[data-nh]'):null,o=dang&&document.activeElement.tagName;
  ds.querySelectorAll('li[data-nh]').forEach(li=>{giu[li.dataset.nh]=[li.querySelector('select').value,li.querySelector('input').value]});
  $('nh-dem').textContent=d.so_cho?d.so_cho+' khoản'+(d.so_cho>cho.length?', đang hiện '+cho.length+' khoản cũ nhất':''):'';
  ds.innerHTML=sua.map(x=>nhDong(x,true)).join('')+cho.map(x=>nhDong(x)).join('')||'<li class="none">Mọi khoản đã được giải trình. Có khoản mới là nó hiện ở đây.</li>';
  ds.querySelectorAll('li[data-nh]').forEach(li=>{const g=giu[li.dataset.nh];if(g){if(g[0])li.querySelector('select').value=g[0];li.querySelector('input').value=g[1]}
    if(dang&&li.dataset.nh===dang.dataset.nh){const e=li.querySelector(o==='SELECT'?'select':o==='INPUT'?'input':'button');if(e)e.focus()}});
  $('nh-xong').hidden=!con.length;$('nh-xong-dem').textContent=con.length?con.length+' khoản':'';
  $('nh-xong-ds').innerHTML=con.map(x=>'<li><b class="nh-tien '+x.chieu+'">'+nhTien(x)+'</b><em>'+esc(x.loai)+'</em><span>'+esc(x.ghi_chu||x.nd||'')+', lúc '+nhLuc(x.luc)+'</span><button type="button" class="lnk" data-nh-sua="'+esc(x.id)+'">Sửa</button></li>').join('')}
async function nhGhi(li){const loai=li.querySelector('select').value,chu=li.querySelector('input').value.trim(),nut=li.querySelector('[data-nh-ghi]');
  if(!loai){toast('Chọn khoản này là gì rồi bấm Ghi.',true);li.querySelector('select').focus();return}
  if(nhLoai.can.indexOf(loai)>=0&&chu.length<3){toast('Loại “'+loai+'” cần ghi chú: tiền đi đâu, cho ai, việc gì.',true);li.querySelector('input').focus();return}
  nut.disabled=true;const j=await tramPost('/api/ke-toan/giai-trinh',{id:li.dataset.nh,loai:loai,ghi_chu:chu});nut.disabled=false;
  if(j.loi)return toast(j.loi,true);delete nhSua[li.dataset.nh];li.remove();nhKhoa='';toast('Đã ghi. Lời giải trình tự về máy chủ.');ktTai()}
/* bảng Sổ sách: file hôm nay đã bỏ vào, và dải bảy ngày để thấy ngày nào đã nộp. Bàn Việc chỉ đếm file trong thư mục Ke-toan, không đọc nội dung */
function ktVe(d){
  nhVe(d.ngan_hang);ktQt(d.quy_trinh,d.co_chung);
  const gio=t=>{const x=new Date(t*1000);return String(x.getHours()).padStart(2,'0')+':'+String(x.getMinutes()).padStart(2,'0')};
  $('kt-dem').textContent=d.so_hom_nay?d.so_hom_nay+' file':'';
  $('kt-ds').innerHTML=d.hom_nay.map(x=>{const l=loaiTep(x.ten),ten=x.ten.split('/').pop();
    return'<li><div class="pv tep" style="cursor:default"><i class="loai '+l[0]+'" aria-hidden="true">'+esc(l[1])+'</i><span class="nd"><span class="tt">'+esc(ten.replace(/\.[0-9a-z]+$/i,''))+'</span><span class="tm">lúc '+gio(x.luc)+', '+x.kb.toLocaleString('vi-VN')+' KB</span></span></div></li>'}).join('')
    ||'<li class="none">Hôm nay chưa có file nào. Làm xong sổ sách thì thả vào ô ở trên.</li>';
  const dem={},nay=new Date(d.ngay+'T00:00:00'),thu=['Chủ nhật','Thứ hai','Thứ ba','Thứ tư','Thứ năm','Thứ sáu','Thứ bảy'],tat=['CN','T2','T3','T4','T5','T6','T7'];let h='',tong=0;
  d.gan_day.forEach(x=>{dem[x.ngay]=x.so});dem[d.ngay]=d.so_hom_nay;
  const ngay7=[];for(let i=6;i>=0;i--){const x=new Date(nay);x.setDate(nay.getDate()-i);const k=x.getFullYear()+'-'+String(x.getMonth()+1).padStart(2,'0')+'-'+String(x.getDate()).padStart(2,'0');ngay7.push([i,x,dem[k]||0])}
  const lon=Math.max(1,...ngay7.map(y=>y[2]));   /* mỗi ngày một cột, cao theo số file so với ngày nhiều nhất */
  ngay7.forEach(([i,x,n])=>{tong+=n;
    h+='<li class="'+(n?'co':'')+(i?'':' nay')+(!i&&ktNay!=null&&n>ktNay?' vua':'')+'" aria-label="'+(i?thu[x.getDay()]:'Hôm nay')+' ngày '+x.getDate()+': '+(n?n+' file':'chưa có file')+'"><i class="cot" style="--h:'+(n?Math.max(6,Math.round(n/lon*60)):3)+'px" aria-hidden="true"></i><span aria-hidden="true">'+(i?tat[x.getDay()]:'Hôm nay')+'</span><b aria-hidden="true">'+x.getDate()+'</b><small aria-hidden="true">'+(n?n+' file':'–')+'</small></li>'});
  ktNay=d.so_hom_nay;{const kk=h;if($('kt-tuan').dataset.k!==kk){$('kt-tuan').dataset.k=kk;$('kt-tuan').innerHTML=h}}$('kt-tong').textContent=tong?tong+' file':'chưa có file nào';
  ktSo={nay:d.so_hom_nay||0,tuan:tong,cho:nhCho};veBanSo();
  const t=LIVE.tram||{},m=mayChuTt(t),yeu=m.st!=='ok',n=$('kt-noi');n.hidden=!yeu;
  if(yeu)n.textContent=m.viec[1]+' File bạn bỏ vào vẫn nằm yên trong thư mục và tự về máy chủ khi nối được.'+(t.tuoi==null?' Mở thẻ Máy này để chỉ chỗ thư mục Chung.':'')}
async function ktTai(){if(!ktBan)return;ktLuc=Date.now();let j;try{j=await (await fetch('/api/ke-toan',{cache:'no-store'})).json()}catch(e){return}if(j&&j.hom_nay)ktVe(j)}
/* loại tài khoản: kế toán thì cột việc đổi sang Sổ sách và Việc của bàn; văn phòng, cục nam châm, đường bay của file vẫn là của Bàn Việc */
function ktDat(co){document.documentElement.toggleAttribute('data-kt',co);$('tv').hidden=co;$('kq').hidden=!co;
  $('the-giay').querySelector('.nhan').textContent=co?'Sổ sách':'Giấy tờ';
  $('chao-phu').textContent=co?'Sổ sách làm xong thì bỏ vào đây, máy tự đưa về công ty.':'Gửi giấy tờ lên hay lấy giấy tờ về, làm ngay ở đây.';
  $('tha-ten').textContent=co?'Bỏ sổ sách vào đây':'Gửi giấy tờ lên máy chủ';
  $('tha-mo-ta').textContent=co?'Làm số liệu như bạn vẫn làm. Cuối ngày kéo file hay cả thư mục thả vào đây, hoặc bấm để chọn.':'Kéo file hay cả thư mục thả vào đây, hoặc bấm để chọn. Tên file để sao cũng được.';
  $('cham-noi').textContent=(co?CHAM_KT:CHAM).ranh;if(co){ktTai();setTimeout(()=>$('the-kq').click(),0)}}   /* tài khoản kế toán mở ra là thấy ngay việc của bàn: sổ quỹ, tiền ngân hàng chờ giải trình */
/* khoá của Bàn Việc: chưa đăng nhập thì máy chủ giao diện chỉ đưa một văn phòng trống, trang chỉ bày ô mật khẩu. Đổi trạng thái khoá thì tải lại trang để không sót dữ liệu cũ trên màn hình */
var khoaDang=null,khoaDoi=false;
function khoaXem(){
  const t=LIVE.tram||{},k=t.khoa||{},can=!!k.can,m=$('khoa-man');if(can&&t.trang==='moi'){location.replace('/');return}   /* B34: màn đăng nhập nằm ở trang mới; trang cũ chỉ còn cho bàn kế toán và nút tự bấm */
  if(khoaDang!==null&&khoaDang!==can){location.reload();return}
  khoaDang=can;if(m.hidden===can)m.hidden=!can;if(!can)return;
  const doi=!!k.doi,an=!doi&&(!k.co_tk||!!k.bi_khoa),nut=$('khoa-nut'),mk=$('khoa-mk');
  const dan=doi?'Mật khẩu được cấp chỉ dùng để vào lần đầu. Viết tên của bạn và đặt một mật khẩu mới, ít nhất 8 ký tự. Từ lần sau chỉ mật khẩu mới dùng được.'
    :!k.co_tk?'Bàn này chưa có tài khoản. Báo người điều hành tên bàn và tên máy ở trên để được cấp mật khẩu. Máy này nhận sau khi đồng bộ, không cần mở lại.':k.bi_khoa?'Tài khoản của bàn này đang bị khoá. Hỏi người điều hành.'
    :k.ten?'Gõ mật khẩu của bạn để vào.':'Gõ mật khẩu người điều hành cấp cho bàn này.';
  $('khoa-ten').textContent=doi?'Đặt tên và mật khẩu của bạn':'Bàn Việc'+(k.ten?' của '+k.ten:'');
  {const b='Bàn '+(t.ten||'chưa rõ tên')+(t.may?', máy '+t.may:'');if($('khoa-ban').textContent!==b)$('khoa-ban').textContent=b}
  if($('khoa-dan').textContent!==dan)$('khoa-dan').textContent=dan;
  if(mk.hidden!==an||khoaDoi!==doi||nut.hidden!==an){khoaDoi=doi;mk.hidden=nut.hidden=an;$('khoa-ten-o').hidden=$('khoa-mk2').hidden=!doi;mk.placeholder=doi?'Mật khẩu mới':'Mật khẩu';mk.autocomplete=doi?'new-password':'current-password';
    nut.textContent=doi?'Lưu và vào':'Đăng nhập';if(!an)(doi?$('khoa-ten-o'):mk).focus()}}
/* có bản Bàn Việc mới: che màn hình bằng một nút. Bấm một lần, Bàn Việc tự thay bản mới rồi chạy lại, trang tự tải lại khi bản mới lên */
var cnDang=false,cnVua=false,cnKey='',cnDaHieu=0;
function cnXem(){const m=$('cn-man'),t=LIVE.tram||{},moi=!!t.ban_moi,td=t.thay_doi||{},cu=cnDaHieu>=t.phien_ban?cnDaHieu:(t.ban_da_xem||t.phien_ban);   /* bản người dùng máy này đã được báo: Bàn Việc nhớ cạnh file cài, không nhớ trong trình duyệt */
  const vua=Object.keys(td).map(Number).filter(b=>b>cu&&b<=t.phien_ban).sort((a,b)=>b-a).reduce((a,b)=>a.concat(td[b]||[]),[]).slice(0,10);   /* mọi thứ mới từ bản người này thấy lần trước */
  cnVua=!moi&&!cnDang&&!!t.phien_ban&&cu<t.phien_ban&&vua.length>0;
  const co=cnDang||moi||cnVua,ds=moi?t.ban_moi_gi||[]:cnVua?vua:[],k=JSON.stringify([moi,cnVua,ds,t.phien_ban]);
  if(k!==cnKey&&!cnDang){cnKey=k;const g=$('cn-gi');g.innerHTML=ds.map(x=>'<li>'+esc(x)+'</li>').join('');g.hidden=!ds.length;
    if(moi){$('cn-ten').textContent='Có bản Bàn Việc mới';$('cn-dan').textContent='Bấm Cập nhật để dùng tiếp. Mất chừng nửa phút; không phải tải hay cài gì, và việc đang làm không mất.'+(ds.length?' Bản mới có:':'');$('cn-nut').textContent='Cập nhật'}
    else if(cnVua){$('cn-ten').textContent='Bàn Việc vừa lên bản '+t.phien_ban;$('cn-dan').textContent='Có gì mới:';$('cn-nut').textContent='Đã hiểu'}}
  if(m.hidden===co){m.hidden=!co;if(co&&(moi||cnDang))$('cn-nut').focus()}}   /* bảng "vừa lên bản" không lấy tiêu điểm vào nút: người đang gõ mật khẩu nhấn Enter là tắt mất bảng mà chưa kịp đọc */
async function cnBam(ev){if(cnDang)return;if(cnVua&&!(LIVE.tram||{}).ban_moi){if(ev&&ev.detail===0)return;   /* chỉ nhận bấm chuột thật, không nhận Enter hay phím cách */
  cnDaHieu=(LIVE.tram||{}).phien_ban;cnXem();tramPost('/api/da-hieu');return}
  const n=$('cn-nut'),e=$('cn-err'),d=$('cn-dan'),cu=(LIVE.tram||{}).phien_ban;n.disabled=true;e.hidden=true;
  const j=await tramPost('/api/cap-nhat');if(j.loi){n.disabled=false;e.textContent=j.loi;e.hidden=false;return}
  cnDang=true;n.hidden=true;$('cn-ten').textContent='Đang cập nhật Bàn Việc';d.textContent='Chờ chừng nửa phút. Trang này tự mở lại khi bản mới chạy lên.';
  let tat=false;const t0=Date.now(),hoi=async()=>{let p=null;try{p=await (await fetch('/api/ping',{cache:'no-store'})).json()}catch(x){}
    if(!p)tat=true;   /* bản cũ đã thoát */
    if(p&&(tat||p.phien_ban!==cu)&&Date.now()-t0>3000){location.replace('/');return}   /* B34: cập nhật xong về trang đầu (trang mới, trừ bàn kế toán) */
    if(Date.now()-t0>150000){$('cn-ten').textContent='Chưa thấy Bàn Việc chạy lại';d.textContent='Bấm đúp BanViec.exe để mở lại. Bản mới đã được thay xong.';return}
    setTimeout(hoi,1500)};setTimeout(hoi,2000)}
const xoaMo=new Set();let xoaVua=[];
function ngayBan(s){const d=new Date(s*1000),h=new Date(),hq=new Date(h-864e5),g=String(d.getHours()).padStart(2,'0')+':'+String(d.getMinutes()).padStart(2,'0');
  return d.toDateString()===h.toDateString()?'Hôm nay '+g:d.toDateString()===hq.toDateString()?'Hôm qua '+g:['Chủ nhật','Thứ Hai','Thứ Ba','Thứ Tư','Thứ Năm','Thứ Sáu','Thứ Bảy'][d.getDay()]+' '+d.getDate()+'/'+(d.getMonth()+1)+' '+g}   /* các file đang mở danh sách bản cũ */
let ctmDs=null,ctmKhoa='',ctmCho=null,ctmLoai='',ctmXep='moi';   /* ctmCho: {id, p} thư mục đang mở; null là danh sách các mục */
const khongDau=x=>String(x).normalize('NFD').replace(/[̀-ͯ]/g,'').replace(/đ/g,'d').replace(/Đ/g,'D').toLowerCase();
const CTM_LOAI=[['','Tất cả'],['w','Word'],['x','Excel'],['p','PowerPoint'],['pdf','PDF'],['a','Ảnh'],['k','Khác']];
function ctmLoaiCua(ten){const d=(/\.([^.\/]+)$/.exec(ten)||[])[1];const e=(d||'').toLowerCase();
  return/^(docx?|odt|rtf)$/.test(e)?'w':/^(xlsx?|xlsm|ods|csv)$/.test(e)?'x':/^(pptx?|odp)$/.test(e)?'p':e==='pdf'?'pdf':/^(jpe?g|png|gif|webp|heic|bmp|tiff?|svg)$/.test(e)?'a':'k'}
function veChung(t){   /* thư mục được chia sẻ: máy chủ giữ bản; mở thư mục, lọc theo loại file, xếp mới sửa trước, hay gõ tên để tìm; rồi Lấy về */
  const c=t.chung||{so_muc:0,so_tep:0},k=c.so_muc+'|'+c.so_tep;$('ctm').hidden=!c.so_muc;if(!c.so_muc)return;
  $('ctm-so').textContent=c.so_tep+' file';
  if(k!==ctmKhoa){ctmKhoa=k;fetch('/api/thu-muc-chung',{cache:'no-store'}).then(r=>r.json()).then(j=>{ctmDs=j.muc||[];veChungDs()}).catch(()=>{})}}
function veChungDs(){
  if(!ctmDs)return;
  const q=khongDau($('ctm-tim').value.trim()),m0=ctmCho&&ctmDs.find(m=>m.id===ctmCho.id);if(ctmCho&&!m0)ctmCho=null;
  const p=ctmCho?ctmCho.p:'',tien=p?p+'/':'';
  /* phạm vi: thư mục đang mở (cả thư mục con), hay tất cả các mục */
  const pv=[];(m0?[m0]:ctmDs).forEach(m=>m.ds.forEach(x=>{if(!tien||x.duong.startsWith(tien))pv.push([m,x])}));
  const dem={};pv.forEach(([,x])=>{const l=ctmLoaiCua(x.duong);dem[l]=(dem[l]||0)+1});
  const xep=(a,b)=>ctmXep==='moi'?b[1].luc-a[1].luc:a[1].duong.localeCompare(b[1].duong,'vi');
  const dong=([m,x],tu)=>{const r=x.duong.slice(tu.length),i=r.lastIndexOf('/'),ten=r.slice(i+1),cho=i>0?r.slice(0,i):'';
    return'<li><span class="nd"><span class="tt" title="'+esc(ten)+'">'+esc(ten)+'</span><span class="tm">'+esc([m0?cho:m.ten+(cho?'/'+cho:''),x.kb+' KB','sửa '+ngayBan(x.luc)].filter(Boolean).join(', '))+'</span></span><button type="button" class="btn" data-lay-chung="'+esc(m.id)+'" data-duong="'+esc(x.duong)+'">Lấy về</button></li>'};
  let h='<div class="ctm-loc" role="group" aria-label="Loại file">'+CTM_LOAI.map(([v,t])=>v&&!dem[v]?'':'<button type="button" class="ctm-chip" data-ctm-loai="'+v+'" aria-pressed="'+(ctmLoai===v)+'">'+t+' <small>'+(v?dem[v]:pv.length)+'</small></button>').join('')+
    '<label class="ctm-xep">Xếp <select id="ctm-xep"><option value="moi"'+(ctmXep==='moi'?' selected':'')+'>Mới sửa trước</option><option value="ten"'+(ctmXep==='ten'?' selected':'')+'>Tên A–Z</option></select></label></div>';
  if(ctmCho){const ph=p?p.split('/'):[];
    h+='<nav class="ctm-dg" aria-label="Đang ở"><button type="button" data-ctm-di="">Tất cả</button>'+'<span>›</span><button type="button" data-ctm-di="'+esc(m0.id)+'|"'+(ph.length?'':' aria-current="true"')+'>'+esc(m0.ten)+'</button>'+
      ph.map((x,i)=>'<span>›</span><button type="button" data-ctm-di="'+esc(m0.id)+'|'+esc(ph.slice(0,i+1).join('/'))+'"'+(i===ph.length-1?' aria-current="true"':'')+'>'+esc(x)+'</button>').join('')+
      '<button type="button" class="btn ctm-ca" data-lay-chung="'+esc(m0.id)+'" data-thu-muc="'+esc(p)+'">Lấy cả thư mục này ('+pv.length+' file)</button></nav>'}
  const khop=([m,x])=>(!ctmLoai||ctmLoaiCua(x.duong)===ctmLoai)&&(!q||khongDau(m0?x.duong.slice(tien.length):m.ten+'/'+x.duong).includes(q));
  if(q||ctmLoai){   /* tìm hay lọc loại: một danh sách phẳng trong phạm vi đang mở */
    const ra=pv.filter(khop).sort(xep);
    h+=ra.length?'<ul>'+ra.slice(0,300).map(v=>dong(v,m0?tien:'')).join('')+'</ul>'+(ra.length>300?'<p class="het">Còn '+(ra.length-300)+' file nữa; gõ thêm chữ cho gọn.</p>':''):'<p class="het">Không có file nào khớp.</p>'}
  else if(!ctmCho){   /* các mục được chia sẻ, mỗi mục như một thư mục */
    h+='<ul class="ctm-tm">'+ctmDs.map(m=>'<li><button type="button" data-ctm-di="'+esc(m.id)+'|"><span class="nd"><span class="tt">'+esc(m.ten)+'</span><span class="tm">'+m.ds.length+' file, máy chủ giữ qua bàn '+esc(m.ban)+'</span></span></button></li>').join('')+'</ul>'}
  else{   /* trong một thư mục: thư mục con trước, rồi file */
    const con={},tep=[];pv.forEach(v=>{const r=v[1].duong.slice(tien.length),i=r.indexOf('/');if(i>0)con[r.slice(0,i)]=(con[r.slice(0,i)]||0)+1;else tep.push(v)});
    const ten=Object.keys(con).sort((a,b)=>a.localeCompare(b,'vi'));
    h+=(ten.length?'<ul class="ctm-tm">'+ten.map(t=>'<li><button type="button" data-ctm-di="'+esc(m0.id)+'|'+esc(tien+t)+'"><span class="nd"><span class="tt">'+esc(t)+'</span><span class="tm">'+con[t]+' file</span></span></button></li>').join('')+'</ul>':'')+
      (tep.length?'<ul>'+tep.sort(xep).slice(0,300).map(v=>dong(v,tien)).join('')+'</ul>'+(tep.length>300?'<p class="het">Còn '+(tep.length-300)+' file nữa; gõ tên vào ô tìm.</p>':''):'')+
      (!ten.length&&!tep.length?'<p class="het">Thư mục trống.</p>':'')}
  $('ctm-ds').innerHTML=h}
function veDrive(t){   /* Google Drive của người dùng: nối, lấy về, ngắt. Chỉ bàn người điều hành bật (bàn giao tài liệu người nghỉ việc) mới thấy */
  const d=t.drive,o=$('dr-tt');$('may-dr').hidden=!(d&&d.duoc);if(!d||!d.duoc)return;
  const dang=d.dang==='noi'?'Đang chờ bạn đăng nhập Google trong trình duyệt vừa mở. Chọn đúng tài khoản rồi bấm Cho phép.':d.dang==='keo'?'Đang lấy Drive về…':'';
  const tt=dang||(d.xong?'Tài liệu công ty đã chuyển hết từ Drive lên máy chủ. Bàn Việc thôi lấy từ Drive; tìm tài liệu trên máy chủ ở mục Lấy tài liệu.':'')||(d.noi?(d.luc?'Đã nối. Lần lấy gần nhất '+tramAgo(d.luc)+', '+d.so+' file trong thư mục '+d.thu_muc+'.':'Đã nối, đang chờ lượt lấy đầu.'):d.loi?'':d.rclone?'Chưa nối.':'Máy này chưa có công cụ lấy Drive; máy chủ sẽ đặt sẵn trong vài phút.'),lon=d.lon||[];
  o.className='dr-tt';
  o.innerHTML=esc(tt)+(d.dang==='noi'&&d.link?' <a href="'+esc(d.link)+'" target="_blank" rel="noopener">Trình duyệt chưa mở thì bấm vào đây.</a>':'')+
    (d.loi&&!dang?(tt?'<br>':'')+'<span class="loi">'+esc(d.loi)+'</span>':'')+
    ((d.ban_khac||[]).length&&!dang?'<br>Mục được chia sẻ mà bàn khác đã lấy về máy chủ, bàn này không lấy lại cho khỏi trùng: '+d.ban_khac.slice(0,8).map(x=>esc(x.ten)+' ('+esc(x.ban)+')').join(', ')+(d.ban_khac.length>8?' và '+(d.ban_khac.length-8)+' mục khác':'')+'.':'')+
    (lon.length&&!dang?'<br>File lớn hơn 1 GB không tự lấy về, tải tay từ Drive rồi bỏ vào thư mục làm việc: '+lon.slice(0,5).map(esc).join(', ')+(lon.length>5?' và '+(lon.length-5)+' file khác':'')+'.':'')+
    (d.noi&&!dang&&(d.theo_link||(d.chon_link||[]).length)?'<br>Chỉ lấy đúng các thư mục chọn theo link bên dưới; mục khác trong Drive, kể cả mục cùng người đó chia sẻ, không lấy.':'')+
    (d.noi&&!dang&&!d.theo_link&&!(d.chon_link||[]).length&&Array.isArray(d.chu_duoc)?'<br>'+(d.chu_duoc.length?'Đang lấy mục do '+d.chu_duoc.map(esc).join(', ')+' chia sẻ'+(d.cua_toi?', và Drive của tôi.':'; Drive riêng của bạn và mục người khác chia sẻ thì không lấy.'):'Chưa lấy gì: bấm Lấy cạnh tài khoản của người giao lại tài liệu cho bạn ở danh sách dưới.'):'');
  /* lấy đúng thư mục theo link: chọn theo link thì không lấy theo người chia sẻ nữa */
  const lk=d.chon_link||[];$('dr-lk').hidden=!d.noi||d.xong;
  $('dr-lk-ds').innerHTML=lk.map(m=>'<li><span class="nd"><span class="tt">Thư mục …'+esc(m.slice(-6))+'</span><span class="tm">'+esc(m)+'</span></span><small class="dr-dang">Đang lấy</small><button type="button" class="btn" data-dr-link="'+esc(m)+'">Thôi lấy</button></li>').join('');
  /* ai đã chia sẻ gì cho bàn này: bấm Lấy cạnh đúng người (không cần biết trước email). Tài khoản công ty đã chọn sẵn thì không bỏ được ở đây */
  const ng=d.noi&&!d.theo_link&&!lk.length?d.nguoi_chia||[]:[],chon=d.chon_chu||[],cty=d.chu_cty||[];
  $('dr-ng').innerHTML=ng.map(x=>{const c=x.chu,co=chon.includes(c)||cty.includes(c);
    return'<li><span class="nd"><span class="tt">'+esc(c||'Không rõ chủ')+'</span><span class="tm">'+x.so+' mục: '+x.ten.map(esc).join(', ')+(x.so>x.ten.length?'…':'')+'</span></span>'+
      (!c?'':cty.includes(c)?'<small class="dr-dang">Đang lấy (công ty chọn)</small>':co?'<small class="dr-dang">Đang lấy</small><button type="button" class="btn" data-dr-chu="'+esc(c)+'" data-dr-lay="0">Thôi lấy</button>':'<button type="button" class="btn go" data-dr-chu="'+esc(c)+'" data-dr-lay="1">Lấy</button>')+'</li>'}).join('');
  $('dr-noi').hidden=d.noi||!!d.dang;$('dr-keo').hidden=!d.noi||!!d.dang;$('dr-ngat').hidden=!d.noi||!!d.dang}
function veVanDe(t){   /* máy này đang gặp chuyện gì, việc cần làm (Bàn Việc tự kiểm mỗi phút) */
  const v=t.van_de||[];$('vd').hidden=!v.length;
  $('vd-ds').innerHTML=v.map(x=>'<li class="vua"><p><b>'+esc(String(x.text||'').replace(/[.!?…]*$/,'')+(x.so>1?' ('+x.so+')':''))+'.</b> '+esc(x.lam)+((x.ten||[]).length?' File: '+x.ten.map(esc).join(', '):'')+'</p></li>').join('')}
function veHopGui(t){   /* thư mục Gửi lên máy chủ: file chờ gửi, tự gửi lúc 16:30 hay bấm Gửi ngay */
  const h=t.hop_gui;$('hg').hidden=!h;if(!h)return;
  $('hg-tt').innerHTML='<b>'+(h.so_cho?h.so_cho+' file đang chờ gửi':'Không có file nào đang chờ gửi')+'</b><span>'+
    esc((h.so_cho?(h.tu_gui?'Tự gửi lúc '+h.gio+' (máy tắt lúc đó thì gửi khi mở lại).':'Bấm Gửi ngay khi muốn gửi.')+' ':'')+(h.luc?'Lần gửi gần nhất: '+h.so+' file, '+tramAgo(h.luc)+'.':'Chưa gửi lần nào.'))+'</span>';
  $('hg-ds').innerHTML=(h.cho||[]).map(x=>'<li><span class="nd"><span class="tt" title="'+esc(x.ten)+'">'+esc(x.ten)+'</span><span class="tm">'+x.kb+' KB</span></span></li>').join('');
  $('hg-tu').checked=!!h.tu_gui;$('hg-gio').textContent=h.gio;$('hg-gui').disabled=!h.so_cho;$('hg-gui').dataset.giu=h.giu||'';
  {const c='btn '+(h.so_cho?'go':'em');if($('hg-gui').className!==c)$('hg-gui').className=c}   /* chỉ nổi bật khi có file chờ gửi */
  $('hg-giu').hidden=!h.giu||!h.so_cho;$('hg-giu').textContent=h.giu?'Không tự gửi lượt này vì '+h.giu+'. Mở thư mục xem lại, bỏ bớt những gì không phải giấy tờ công việc; đúng là cần gửi thì bấm Gửi ngay.':'';
  const da=h.da_gui||[];$('hg-da-k').hidden=!da.length;$('hg-da-so').textContent=da.length?'('+da.length+')':'';
  /* bản 59: máy chủ ký biên nhận từng file; chưa có biên nhận thì không nói máy chủ đã nhận. Rút lại chỉ xong khi máy chủ xác nhận đã thu hồi */
  const dong=x=>({'cho-nhan':'Gửi '+tramAgo(x.luc)+', đang chờ máy chủ nhận','da-nhan':'Gửi '+tramAgo(x.luc)+', máy chủ đã nhận',
    'khac':'Gửi '+tramAgo(x.luc)+'. Máy chủ đang giữ một bản khác bản này','dang-rut':'Đang rút lại, chờ máy chủ xác nhận',
    'cho-thu-hoi':'Đang rút lại: máy chủ chưa nhận xong file, file tới là máy chủ thu hồi ngay','da-rut':'Đã rút lại '+tramAgo(x.xong)+'. File của bạn ở thư mục _Đã rút lại'})[x.tt]||tramAgo(x.luc);
  $('hg-da').innerHTML=da.map(x=>'<li><span class="nd"><span class="tt" title="'+esc(x.ten)+'">'+esc(x.ten)+'</span><span class="tm">'+esc(dong(x))+'</span>'+(x.loi?'<span class="tm hg-loi">Chưa rút lại được: '+esc(x.loi)+'</span>':'')+'</span>'+   /* rút lại hỏng: lời máy chủ hiện đỏ, nút Rút lại ở đó để thử lần nữa */
    (x.tt==='dang-rut'||x.tt==='cho-thu-hoi'?'<small class="dr-dang">Đang rút lại…</small>':x.tt==='da-rut'?'<small class="dr-dang">Đã rút lại</small>':'<button type="button" class="btn" data-hg-rut="'+esc(x.ten)+'">Rút lại</button>')+'</li>').join('')}
function veXoa(t){   /* file đã xoá mà máy chủ còn giữ bản cũ: lấy lại từng file, cả loạt hay tất cả; từ giờ nhắc việc chiều, nhắc số file đã xoá hôm nay */
  const x=t.lay_lai||{ds:[],so:0,hom_nay:0,loat:[],vua:[]},gio=s=>{const d=new Date(s*1000);return String(d.getHours()).padStart(2,'0')+':'+String(d.getMinutes()).padStart(2,'0')+(d.toDateString()===new Date().toDateString()?'':' ngày '+d.getDate()+'/'+(d.getMonth()+1))},
    cho=v=>v.cho?'trong '+v.cho:'ở thư mục làm việc';
  $('xoa').hidden=!x.so&&!x.vua.length;$('xoa-so').textContent=x.so?x.so+' file':'';
  $('xoa-loat').hidden=!x.loat.length;
  $('xoa-loat').innerHTML=x.loat.map(g=>'<div><p><b>Lúc '+gio(g.tu)+', bàn này mất '+g.so+' file một lúc.</b> Không cố ý xoá thì lấy lại cả loạt một lần.</p>'+(g.dang?'<small>Đang lấy lại…</small>':'<button type="button" class="btn go" data-loat="'+esc(g.bao[0])+'">Lấy lại cả loạt</button>')+'</div>').join('');
  $('xoa-ds').innerHTML=x.ds.map(v=>{const k=v.bao+'|'+v.duong,ban=v.ban||[],mo=xoaMo.has(k)&&ban.length>1;
    return'<li class="'+v.tt+(mo?' mo':'')+'"><span class="nd"><span class="tt" title="'+esc(v.ten)+'">'+esc(v.ten)+'</span><span class="tm">Xoá '+tramAgo(v.luc)+', '+esc(cho(v))+(v.tt==='loi'?'. '+esc(v.loi):'')+'</span></span>'+
    (v.tt==='dang'?'<small>Đang lấy lại…</small>':(ban.length>1?'<button type="button" class="btn" data-xem-ban="'+esc(k)+'" aria-expanded="'+mo+'">Chọn bản</button>':'')+
      '<button type="button" class="btn" data-lay="'+esc(v.bao)+'" data-duong="'+esc(v.duong)+'"'+(v.nguon==='may'?' data-may="1"':'')+'>'+(v.tt==='loi'?'Thử lại':'Lấy lại')+'</button>')+
    (mo?'<div class="xoa-ban"><p>Máy chủ còn giữ các bản này. Chọn bản muốn lấy; Lấy lại là bản cuối, lúc xoá.</p>'+ban.map((b,i)=>'<button type="button" class="btn" data-lay="'+esc(v.bao_chu)+'" data-duong="'+esc(v.duong)+'" data-ban="'+b.luc+'">'+ngayBan(b.luc)+(i===0?' (lúc xoá)':'')+'</button>').join('')+'</div>':'')+'</li>'}).join('');
  $('xoa-them').hidden=x.so<=x.ds.length;$('xoa-them').textContent='Còn '+(x.so-x.ds.length)+' file nữa chưa bày ra. Lấy lại tất cả thì lấy cả những file đó.';
  $('xoa-vua').hidden=!x.vua.length;$('xoa-vua').innerHTML=x.vua.map(v=>'<li>Đã lấy lại <b>'+esc(v.ten)+'</b> '+esc(cho(v))+'</li>').join('');
  $('xoa-nut').hidden=x.so-x.ds.filter(v=>v.tt==='dang').length<2;
  const nh=/^(\d{1,2}):(\d{2})$/.exec(String((LIVE.conf||{}).nhac_viec||''))||[0,17,0],d=new Date(),toi=d.getHours()*60+d.getMinutes()>=+nh[1]*60+ +nh[2];
  let an=0,anVua=0;try{an=+localStorage.getItem('bls-xoa-'+d.toDateString())||0;anVua=+localStorage.getItem('bls-xoa-vua')||0}catch(e){}
  /* vừa xoá trong mười phút: báo ngay đầu trang, một nút Lấy lại là xong, không phải đi tìm */
  const vua=x.ds.filter(v=>Date.now()/1000-v.luc<600&&v.tt!=='dang'&&v.luc>anVua),nut=$('xoa-lay-vua');
  xoaVua=vua;nut.hidden=!vua.length;
  if(vua.length){$('xoa-nhac').hidden=false;$('xoa-nhac').dataset.vua=String(Math.max(...vua.map(v=>v.luc)));
    $('xoa-nhac-chu').textContent=vua.length===1?'Bạn vừa xoá “'+vua[0].ten+'”. Xoá nhầm thì bấm Lấy lại.':'Bạn vừa xoá '+vua.length+' file. Xoá nhầm thì bấm Lấy lại cả '+vua.length+' file.';
    nut.textContent=vua.length===1?'Lấy lại':'Lấy lại cả '+vua.length+' file';return}
  $('xoa-nhac').dataset.vua='';
  const hien=toi&&x.hom_nay>an;$('xoa-nhac').hidden=!hien;
  if(hien)$('xoa-nhac-chu').textContent='Hôm nay bạn đã xoá '+x.hom_nay+' file. Xoá nhầm file nào thì lấy lại trước khi nghỉ.'}
function gdMoi(t){   /* B34: trang đầu của bàn này là trang mới (t.trang, mọi bàn trừ kế toán): ở địa chỉ gốc thì sang trang mới; ở /cu (người dùng tự bấm) thì bày đường về */
  if(t.trang!=='moi'||!t.khoa||t.khoa.can||t.ban_moi)return;
  if(location.pathname!=='/cu'){location.replace('/');return}
  if(!$('ve-moi')){const a=document.createElement('a');a.id='ve-moi';a.href='/';a.textContent='Về giao diện mới';a.style.cssText='position:fixed;right:16px;bottom:16px;z-index:9999;padding:10px 18px;border-radius:99px;background:#1f6feb;color:#fff;font-weight:600;text-decoration:none;box-shadow:0 6px 20px rgba(0,0,0,.3)';document.body.appendChild(a)}}
var clKhoa='';
function claudeXem(){   /* chạy cả khi màn khoá đang che: tiến trình cài và thanh nhắc vẫn hiện, chỉ không có nút */
  const v=claudeVe((LIVE.tram||{}).claude,{nut:!khoaDang,the:false}),k=JSON.stringify(v);if(k===clKhoa)return;clKhoa=k;
  const m=$('claude-man'),n=$('claude-nhac'),h=(v.nhac?'<div class="cl-do">'+v.nhac+'</div>':'')+(!v.man&&v.tin?'<div class="cl-tin">'+v.tin+'</div>':'');
  m.innerHTML=v.man;m.hidden=!v.man;n.innerHTML=h;n.hidden=!h}
function renderTram(){
  if(!tramOn||!LIVE||!LIVE.tram)return;
  cnXem();khoaXem();claudeXem();if(khoaDang)return;
  gdMoi(LIVE.tram);
  {const co=((LIVE.tram.khoa||{}).quyen||[]).indexOf('ke-toan')>=0;   /* loại tài khoản do máy chủ chọn lúc cấp: kế toán thì Bàn Việc là màn hình sổ sách, văn phòng thì là bàn làm việc */
    if(co!==ktBan){ktBan=co;ktDat(co)}else if(co&&Date.now()-ktLuc>15000)ktTai()}
  const t=LIVE.tram,k=JSON.stringify([t.tac_nhan,t.viec,t.nhan,t.gui,thaDang,t.nhat_ky[0],t.song,mayChuTt(t),t.ban_moi,t.gop_y,t.lay_lai,t.drive,t.hop_gui,t.van_de,t.chung,t.phien_ban,Math.floor(Date.now()/60000)]);if(k===tramKey)return;tramKey=k;
  const kt0=t.tro_ly===false,yeu=mayChuTt(t).st!=='ok'||(!t.song&&!kt0);
  veMayTt(t);veBanDau(t);
  {const mb=$('may-bao'),c=yeu?'!':'';if(mb.textContent!==c)mb.textContent=c}
  {const td=t.thay_doi||{},ks=Object.keys(td).map(Number).sort((a,b)=>b-a);$('tram-moi-ten').textContent='Bàn Việc bản '+t.phien_ban;$('tram-moi').classList.toggle('trong',!ks.length);   /* xem lại được bất cứ lúc nào từng bản đã thay đổi gì */
    $('tram-moi-ds').innerHTML=ks.map(b=>'<b>Bản '+b+(b===t.phien_ban?' (đang dùng)':'')+'</b><ul>'+(td[b]||[]).map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul>').join('')}
  {const g=t.gop_y||{ds:[],loai:[]},sl=$('gy-loai');if(sl&&!sl.childElementCount)sl.innerHTML=g.loai.map(x=>'<option>'+esc(x)+'</option>').join('');   /* góp ý đã gửi và lời đáp của người điều hành */
    {const tra=g.ds.filter(x=>x.tra).length;$('gy-so').textContent=tra?tra+' trả lời':''}
    $('gy-ds').innerHTML=g.ds.map(x=>'<li class="'+(x.xem?'':'cho')+'"><b>'+esc(x.loai)+'</b>'+esc(x.nd)+'<small>'+tramAgo(x.luc)+(x.xem?', người điều hành đã xem':', chưa có ai xem')+'</small>'+(x.tra?'<i>Người điều hành trả lời: '+esc(x.tra)+'</i>':'')+'</li>').join('')}
  {const ct=$('chung-tay'),an=t.tuoi!=null;if(ct.hidden!==an)ct.hidden=an}   /* chưa thấy thư mục Chung: cho người dùng chỉ chỗ bằng tay */
  {const kt0_=t.tro_ly===false,dung=!t.song&&!kt0_,the=a=>{const lam=dung?'':tlLam(t,a),st=dung?'ngu':lam?'lam':'cho';
      return'<li class="'+st+'" data-tn="'+esc(a.ten)+'">'+ocSvg(st,40)+'<div><b>'+esc(a.ten)+'</b><small>'+(a.vai?'vai '+esc(a.vai):'việc chung')+'</small>'+(st==='lam'?'<span class="cham3" aria-hidden="true"><u></u><u></u><u></u></span>':'')
        +'<p class="tn-viec">'+esc(dung?'Đã dừng':lam?'Đang làm “'+lam+'”':a.viec&&!/^Nhận việc/.test(a.viec)?a.viec:'Đang chờ việc')+'</p><button type="button" class="tn-mo" aria-expanded="false" hidden>Xem cả việc</button></div></li>'},
      h=t.tac_nhan.length?t.tac_nhan.map(the).join(''):'<li class="ngu">'+ocSvg('ngu',40)+'<div><b>'+(kt0_?'Chưa có trợ lý':'Chưa có trợ lý nào')+'</b><p>'+(kt0_?'Máy này chưa có Claude Code. Bàn Việc đang tự cài; cài xong và đăng nhập Claude thì trợ lý tự vào ca. Gửi và lấy giấy tờ vẫn dùng bình thường.':'Bàn Việc chưa mở trợ lý nào trên máy này.')+'</p></div></li>';
    if($('tram-tn').dataset.k!==h){$('tram-tn').dataset.k=h;$('tram-tn').innerHTML=h;$('tv-tl').innerHTML='<ul class="tn tn-ngang">'+h+'</ul>';tnCat()}}
  const ve=(v,st)=>'<li data-pv="'+esc(v.ten)+'"><div class="pv '+st+'" style="cursor:default">'+(v.ai?'<i class="nguoi oc-o" aria-hidden="true">'+ocSvg(st==='lam'?'lam':'cho',30)+'</i>':'<i class="nguoi cho-o" aria-hidden="true">…</i>')+'<span class="nd"><span class="tt" title="'+esc(v.ten)+'">'+esc(v.ten)+'</span><span class="tm">'+esc((v.ai?v.ai+', ':'')+tramAgo(v.luc))+'</span>'+(v.ket_qua?'<span class="tk">'+esc(short(v.ket_qua,140))+'</span>':'')+'</span></div></li>';
  {const bd=$('tv-board');truotPhieu(bd,()=>{
    [['cho','Chưa có việc nào chờ. Thảnh thơi!'],['lam','Trợ lý đang làm việc nào thì phiếu nằm ở đây.'],['xong','Việc xong về đây, kèm kết quả.']].forEach(c=>{
      const o=t.viec[c[0]],ul=$('tv-'+c[0]),nb=$('tv-n-'+c[0]);if(nb.textContent!==String(o.so)){nb.textContent=o.so;if(!tveFirst){nb.classList.remove('nay');void nb.offsetWidth;nb.classList.add('nay')}}
      ul.parentNode.classList.toggle('co',o.so>0);ul.innerHTML=o.ds.length?o.ds.map(v=>ve(v,c[0])).join(''):'<li class="none">'+c[1]+'</li>'});
    bd.classList.toggle('chay',t.viec.lam.so>0);bd.style.setProperty('--dai',Math.max(120,bd.offsetHeight-120)+'px')},tveFirst)}
  {const n=t.viec.cho.so+t.viec.lam.so,b=$('tv-so'),c=n?String(n):'';if(b.textContent!==c)b.textContent=c}
  $('tv-ghi').textContent=t.viec.cho.so+t.viec.lam.so+t.viec.xong.so?'':'Trợ lý tự nhận và làm, bạn không phải làm gì.';
  $('nhan-so').textContent=t.so_nhan?t.so_nhan+' file trong thư mục Tai-lieu-nhan':'';
  truotPhieu($('nhan-ds'),()=>{$('nhan-ds').innerHTML=t.nhan.length?t.nhan.map(x=>{const l=x.muc?['khac','TM']:loaiTep(x.ten);return'<li data-pv="'+esc(x.ten)+'"><button type="button" class="pv tep" data-mo="'+esc(x.ten)+'" title="Mở '+esc(x.ten)+'"><i class="loai '+l[0]+'" aria-hidden="true">'+esc(l[1])+'</i><span class="nd"><span class="tt">'+esc(x.muc?x.ten:x.ten.replace(/\.[0-9a-z]+$/i,''))+'</span><span class="tm">'+(x.muc?'thư mục, lấy '+tramAgo(x.luc):'lấy '+tramAgo(x.luc)+', '+x.kb+' KB')+'</span></span></button></li>'}).join('')+'<li class="het"><button type="button" class="btn" data-mo="">Mở thư mục tài liệu đã lấy</button></li>'
    :'<li class="none">Kệ còn trống. Gõ tên giấy tờ vào ô ở trên; file lấy về sẽ nằm ở đây.</li>'},tveFirst);
  tveFirst=false;
  $('tha-ds').innerHTML=(thaTien?'<li class="dang"><span>Đang gửi '+thaTien.xong+'/'+thaTien.tong+' file'+(thaTien.loi?' <small>'+thaTien.loi+' file không gửi được</small>':'')+'</span></li>':'')+thaDang.map(x=>'<li class="'+x.tt+'"><span>'+esc(x.ten)+' <small>'+(x.tt==='dang'?'đang gửi':esc(x.loi||''))+'</small></span></li>').join('')+(ktBan?[]:(t.gui||[])).map(x=>'<li><span>'+esc(x.ten)+' <small>đã gửi '+tramAgo(x.luc)+({'cho-nhan':', chờ máy chủ nhận','da-nhan':', máy chủ đã nhận','khac':', máy chủ giữ bản khác','dang-rut':', đang rút lại','cho-thu-hoi':', đang rút lại','da-rut':', đã rút lại','loi':', chưa rút lại được'}[x.tt]||'')+'</small></span></li>').join('');
  veXoa(t);veDrive(t);veVanDe(t);veHopGui(t);veChung(t);
  veTlog(t);
}
if(tramOn){
  document.documentElement.dataset.tram='1';$('desk').hidden=true;$('ban').hidden=false;document.title='Bàn Việc '+ORG;
  document.querySelectorAll('.khoa-org').forEach(e=>{e.textContent=ORG});
  {const so=$('sodo'),nb=$('the-sodo'),the=$('cb').querySelector('.the');$('cb').appendChild(so);the.insertBefore(nb,the.querySelector('.gach'))}
  const moBan=dungThe($('cb'),'giay');resize();
  {let thay='';try{thay=localStorage.getItem('bls-tram-hd')||''}catch(e){}$('chi-dan').hidden=!!thay}
  {const th=$('tha'),ti=$('tha-in');th.addEventListener('click',ev=>{if(ev.target!==ti)ti.click()});th.addEventListener('keydown',ev=>{if(ev.key==='Enter'||ev.key===' '){ev.preventDefault();ti.click()}});
    ti.addEventListener('change',()=>{if(ti.files.length)thaGui(ti.files);ti.value=''});
    ['dragenter','dragover'].forEach(n=>th.addEventListener(n,ev=>{ev.preventDefault();th.classList.add('keo');if(th.dataset.tt!=='gui')cham('keo')}));['dragleave','drop'].forEach(n=>th.addEventListener(n,ev=>{ev.preventDefault();th.classList.remove('keo');if(th.dataset.tt==='keo')cham('ranh')}));
    th.addEventListener('drop',ev=>{const dt=ev.dataTransfer;if(!dt)return;
      const en=Array.prototype.map.call(dt.items||[],x=>x.kind==='file'&&x.webkitGetAsEntry?x.webkitGetAsEntry():null).filter(Boolean);
      if(en.some(e=>e.isDirectory))thaMuc(en);else if(dt.files.length)thaGui(dt.files)});
    ['dragover','drop'].forEach(n=>window.addEventListener(n,ev=>ev.preventDefault()))}
  {const p=$('desk-ten');if(p)p.textContent='Bàn Việc của '+LIVE.tram.ten}
  {const g=new Date().getHours();$('chao-loi').textContent='Chào buổi '+(g<11?'sáng':g<13?'trưa':g<18?'chiều':'tối')+', '+(LIVE.tram.nguoi_dung||LIVE.tram.ten)+'!'}
  const xi=$('xin-in');
  $('xin').addEventListener('submit',ev=>{ev.preventDefault();const q=xi.value.trim();if(q.length<2){$('xin-err').textContent='Gõ tên khách, số hợp đồng hoặc địa chỉ của giấy tờ cần lấy.';$('xin-err').hidden=false;xi.focus();return}$('xin-err').hidden=true;xinGui({hoi:q})});
  xi.addEventListener('keydown',ev=>{if(ev.key==='Enter'&&!ev.shiftKey){ev.preventDefault();$('xin').requestSubmit()}});
  xi.addEventListener('input',()=>{$('xin-err').hidden=true});
  $('ban').addEventListener('click',async ev=>{const b=ev.target.closest('button');if(!b)return;
    if(b.classList.contains('tn-mo')){const ten=b.closest('li').dataset.tn;if(tnMo.has(ten))tnMo.delete(ten);else tnMo.add(ten);tnCat()}
    else if(b.dataset.chon)xinGui({chon:+b.dataset.chon});
    else if(b.dataset.mo!=null){const j=await tramPost('/api/mo',{ten:b.dataset.mo});if(j.loi)toast(j.loi,true)}
    else if(b.dataset.xemBan!=null){const k=b.dataset.xemBan;if(xoaMo.has(k))xoaMo.delete(k);else xoaMo.add(k);veXoa(LIVE.tram)}
    else if(b.dataset.lay!=null||b.dataset.loat!=null||b.id==='xoa-het'){b.disabled=true;
      const j=await tramPost('/api/lay-lai',b.dataset.lay!=null?Object.assign({bao:b.dataset.lay,duong:b.dataset.duong},b.dataset.may?{may:true}:{},b.dataset.ban?{ban:+b.dataset.ban}:{}):b.dataset.loat!=null?{loat:b.dataset.loat}:{tat_ca:true});b.disabled=false;
      if(j.loi){toast(j.loi,true);return}tramKey='';
      toast(j.ngay&&!j.ma?(j.ngay>1?'Đã lấy lại '+j.ngay+' file về đúng chỗ cũ.':'Đã lấy lại, file đã về đúng chỗ cũ.'):j.so>1?'Đã xin lấy lại '+j.so+' file. File về đúng chỗ cũ sau ít giây.':'Đã xin lấy lại. File về đúng chỗ cũ sau ít giây.')}
    else if(b.id==='dr-lk-them'||b.dataset.drLink!=null){const lay=b.id==='dr-lk-them',url=lay?$('dr-lk-in').value.trim():b.dataset.drLink;if(!url)return;
      if(!lay&&!confirm('Thôi lấy thư mục này? Bản đã về máy chủ vẫn giữ.'))return;b.disabled=true;
      const j=await tramPost('/api/drive',{lam:'link',url:url,lay:lay});b.disabled=false;if(j.loi){toast(j.loi,true);return}tramKey='';if(lay)$('dr-lk-in').value='';
      toast(lay?'Đã chọn. Bàn Việc lấy đúng thư mục này về máy chủ, không lấy gì khác.':'Đã thôi lấy thư mục này.')}
    else if(b.dataset.drChu!=null){const lay=b.dataset.drLay==='1';if(!lay&&!confirm('Thôi lấy các mục do '+b.dataset.drChu+' chia sẻ? Bản đã về máy chủ vẫn giữ.'))return;b.disabled=true;
      const j=await tramPost('/api/drive',{lam:'chon',chu:b.dataset.drChu,lay:lay});b.disabled=false;if(j.loi){toast(j.loi,true);return}tramKey='';
      toast(lay?'Đã chọn. Bàn Việc đang lấy các mục người này chia sẻ về máy chủ.':'Đã thôi lấy các mục người này chia sẻ.')}
    else if(b.id==='dr-noi'||b.id==='dr-keo'||(b.id==='dr-ngat'&&confirm('Ngắt Google Drive khỏi máy này? File đã lấy về vẫn giữ nguyên.'))){b.disabled=true;
      const j=await tramPost('/api/drive',{lam:b.id.slice(3)});b.disabled=false;if(j.loi){toast(j.loi,true);return}tramKey='';
      toast(b.id==='dr-noi'?'Trình duyệt sẽ mở trang đăng nhập Google.':b.id==='dr-keo'?'Đang lấy Drive về.':'Đã ngắt Google Drive.')}
    else if(b.dataset.hgRut!=null){if(!confirm('Rút lại “'+b.dataset.hgRut+'”? Máy chủ thu hồi bản của lần gửi này: cất vào khu cách ly, không còn trong tìm kiếm. Máy chủ xác nhận xong thì file của bạn cất về thư mục _Đã rút lại.'))return;b.disabled=true;
      const j=await tramPost('/api/hop-gui',{lam:'rut',ten:b.dataset.hgRut});b.disabled=false;if(j.loi){toast(j.loi,true);return}tramKey='';toast('Đã gửi yêu cầu rút lại. File của bạn chỉ cất đi khi máy chủ xác nhận đã thu hồi.')}
    else if(b.dataset.phu){const mo=b.getAttribute('aria-expanded')!=='true';   /* phần phụ của Máy này: bấm mở, bấm lại thu; mỗi lúc một phần */
      document.querySelectorAll('#may [data-phu]').forEach(x=>{const m=mo&&x===b;x.setAttribute('aria-expanded',String(m));$('phu-'+x.dataset.phu).hidden=!m})}
    else if(b.id==='hg-gui'&&b.dataset.giu&&!confirm('Lượt này có '+b.dataset.giu+'. Chắc là gửi hết lên máy chủ?'))return;
    else if(b.id==='hg-gui'||b.id==='hg-mo'){b.disabled=true;const j=await tramPost('/api/hop-gui',{lam:b.id.slice(3)});b.disabled=false;if(j.loi){toast(j.loi,true);return}tramKey='';
      if(b.id==='hg-gui')toast(j.so?'Đã gửi '+j.so+' file. File lên máy chủ trong ít phút.':'Không có file nào để gửi.')}
    else if(b.dataset.layChung!=null){b.disabled=true;const ca=b.dataset.thuMuc!=null,j=await tramPost('/api/lay-chung',ca?{id:b.dataset.layChung,thu_muc:b.dataset.thuMuc}:{id:b.dataset.layChung,duong:b.dataset.duong});
      if(j.loi){b.disabled=false;toast(j.loi,true);return}toast(ca?'Đã xin máy chủ cả thư mục. File về Kệ giấy tờ đã lấy về.':'Đã xin máy chủ. File về Kệ giấy tờ đã lấy về sau ít giây.');
      for(let i=0;i<90;i++){await new Promise(r=>setTimeout(r,2000));const r=await fetch('/api/tra-chung?ma='+j.ma,{cache:'no-store'}).then(r=>r.json()).catch(()=>({}));
        if(r.tt){b.disabled=false;if(r.tt==='da-giao'){tramKey='';toast(r.so?'Đã lấy về '+r.so+' file, trong thư mục '+String(r.file||'').split('/').pop()+' ở Kệ giấy tờ đã lấy về. File về máy này dần trong ít phút.':'Đã lấy về: '+String(r.file||'').split('/').pop())}else toast(r.loi||'Máy chủ không đưa được file này.',true);return}}b.disabled=false}
    else if(b.id==='xoa-xem'){$('xoa').scrollIntoView({behavior:'smooth',block:'start'})}
    else if(b.id==='xoa-an'){try{const v=$('xoa-nhac').dataset.vua;if(v)localStorage.setItem('bls-xoa-vua',v);else localStorage.setItem('bls-xoa-'+new Date().toDateString(),String((LIVE.tram.lay_lai||{}).hom_nay||0))}catch(e){}$('xoa-nhac').hidden=true}
    else if(b.id==='xoa-lay-vua'){b.disabled=true;let n=0,loi='';
      for(const v of xoaVua){const j=await tramPost('/api/lay-lai',Object.assign({bao:v.bao,duong:v.duong},v.nguon==='may'?{may:true}:{}));if(j.loi)loi=j.loi;else n++}
      b.disabled=false;tramKey='';if(loi&&!n){toast(loi,true);return}toast(n>1?'Đã lấy lại '+n+' file về đúng chỗ cũ.':'Đã lấy lại, file về đúng chỗ cũ.')}
    else if(b.id==='chi-dan-ok'){$('chi-dan').hidden=true;try{localStorage.setItem('bls-tram-hd','1')}catch(e){}$('xin-in').focus()}
    else if(b.id==='tram-cn'){cnBam()}
    else if(b.id==='ban-san-mo'){moBan('sodo')}
    else if(b.id==='ban-tl'){moBan(ktBan?'kq':'tv')}
    else if(b.id==='tram-hd'){if(ktBan)moBan('kq');else{moBan('giay');$('chi-dan').hidden=false;$('chi-dan').scrollIntoView({behavior:'smooth',block:'nearest'})}}
    else if(b.id==='tram-thoat'){await tramPost('/api/dang-xuat');location.replace('/')}
    else if(b.id==='tram-mo'){const j=await tramPost('/api/mo',{noi:'lam'});if(j.loi)toast(j.loi,true)}
    else if(b.id==='tram-dung'&&confirm('Thoát Bàn Việc? Máy này sẽ thôi chạy nền: thôi giữ tạm file, thôi lấy Google Drive, trợ lý thôi nhận việc, cho tới khi mở lại BanViec.exe. File đã lưu vẫn đồng bộ về máy chủ như thường.')){await tramPost('/api/dung');document.body.innerHTML='<p style="padding:48px;font-size:18px">Đã thoát Bàn Việc. Đóng cửa sổ này; bấm đúp BanViec.exe để chạy lại.</p>'}});
  {
    $('ctm-tim').addEventListener('input',veChungDs);
    $('ctm-ds').addEventListener('click',ev=>{const b=ev.target.closest('button');if(!b)return;
      if(b.dataset.ctmLoai!=null){ctmLoai=ctmLoai===b.dataset.ctmLoai?'':b.dataset.ctmLoai;veChungDs()}
      else if(b.dataset.ctmDi!=null){const v=b.dataset.ctmDi,i=v.indexOf('|');ctmCho=v?{id:v.slice(0,i),p:v.slice(i+1)}:null;ctmLoai='';veChungDs();$('ctm').scrollIntoView({block:'nearest'})}});
    $('ctm-ds').addEventListener('change',ev=>{if(ev.target.id==='ctm-xep'){ctmXep=ev.target.value;veChungDs()}});
    $('hg-tu').addEventListener('change',async ev=>{const bat=ev.target.checked,j=await tramPost('/api/hop-gui',{lam:'tu_gui',bat:bat});if(j.loi){toast(j.loi,true);return}tramKey='';
      toast(bat?'Bàn Việc tự gửi mỗi ngày lúc '+$('hg-gio').textContent+'.':'Đã tắt tự gửi. File chỉ lên máy chủ khi bạn bấm Gửi ngay.')});
    $('kt-mo').addEventListener('click',async()=>{const j=await tramPost('/api/mo',{noi:'ke-toan'});if(j.loi)toast(j.loi,true)});
    $('gy-f').addEventListener('submit',async ev=>{ev.preventDefault();const o=$('gy-nd'),n=$('gy-nut');if(!o.value.trim()){o.focus();return}n.disabled=true;
      const j=await tramPost('/api/gop-y',{loai:$('gy-loai').value,noi_dung:o.value});n.disabled=false;if(j.loi){toast(j.loi,true);return}o.value='';tramKey='';toast('Đã gửi. Người điều hành sẽ thấy trên trang điều hành sau vài chục giây.')});
    {const gui=async()=>{const o=$('chung-o'),n=$('chung-nut');if(!o.value.trim()){o.focus();return}n.disabled=true;const j=await tramPost('/api/chon-chung',{duong:o.value});n.disabled=false;
        if(j.loi)return toast(j.loi,true);o.value='';tramKey='';ktQtKhoa='';toast('Đã nhận thư mục Chung. Thoát Bàn Việc rồi mở lại BanViec.exe để trợ lý nạp vai và kỹ năng của công ty.')};
      $('chung-nut').addEventListener('click',gui);$('chung-o').addEventListener('keydown',ev=>{if(ev.key==='Enter'){ev.preventDefault();gui()}})}
    $('nh').addEventListener('click',ev=>{const g=ev.target.closest('[data-nh-ghi]'),s=ev.target.closest('[data-nh-sua]');
      if(g)nhGhi(g.closest('li'));if(s){nhSua[s.dataset.nhSua]=1;nhKhoa='';ktTai()}});
    $('nh-ds').addEventListener('keydown',ev=>{if(ev.key==='Enter'&&ev.target.tagName==='INPUT'){ev.preventDefault();nhGhi(ev.target.closest('li'))}});
    $('kt-qt').addEventListener('click',async ev=>{const so=ev.target.closest('[data-kt-so]'),hd=ev.target.closest('[data-kt-hd]');
      if(so){so.disabled=true;const j=await tramPost('/api/ke-toan/so',{ma:so.dataset.ktSo});so.disabled=false;
        if(j.loi)return toast(j.loi,true);toast(j.moi?'Đã tạo '+j.ten+' từ mẫu của công ty, nằm trong thư mục Ke-toan.'+(j.mo?' Đang mở bằng Excel.':''):j.mo?'Đang mở '+j.ten+'.':'Sổ nằm trong thư mục Ke-toan: '+j.ten,!j.mo&&!j.moi);ktQtKhoa='';ktTai()}
      if(hd){const ma=hd.dataset.ktHd;if(ktHd[ma]){delete ktHd[ma]}else{let j;try{j=await (await fetch('/api/ke-toan/huong-dan?ma='+encodeURIComponent(ma),{cache:'no-store'})).json()}catch(e){j={loi:'Bàn Việc không trả lời.'}}
          if(j.loi)return toast(j.loi,true);ktHd[ma]=ktMd(j.chu)}ktQtKhoa='';ktTai()}});
  }
  $('cn-nut').addEventListener('click',cnBam);
  document.addEventListener('click',async ev=>{const b=ev.target.closest('[data-cl]');if(!b||b.disabled)return;   /* nút Claude chỉ gửi tên lệnh */
    b.disabled=true;const j=await tramPost('/api/claude',{lenh:b.dataset.cl});b.disabled=false;if(j.loi)return toast(j.loi,true);if(j.cau)toast(j.cau)});
  $('khoa-f').addEventListener('submit',async ev=>{ev.preventDefault();const o=$('khoa-mk'),o2=$('khoa-mk2'),ten=$('khoa-ten-o'),e=$('khoa-err'),n=$('khoa-nut'),bao=(c,cho)=>{e.textContent=c;e.hidden=false;(cho||o).focus()};
    if(khoaDoi){if(ten.value.trim().length<2)return bao('Viết tên của bạn.',ten);if(o.value.length<8)return bao('Mật khẩu mới cần ít nhất 8 ký tự.');if(o.value!==o2.value)return bao('Hai lần gõ mật khẩu mới chưa giống nhau.',o2);
      n.disabled=true;const j=await tramPost('/api/doi-mat-khau',{ten:ten.value,mat_khau:o.value});n.disabled=false;if(j.ok){o.value=o2.value='';location.reload();return}return bao(j.loi||'Chưa lưu được.')}
    if(!o.value){o.focus();return}
    n.disabled=true;const j=await tramPost('/api/dang-nhap',{mat_khau:o.value});o.value='';n.disabled=false;
    if(j.ok){location.reload();return}bao(j.loi||'Chưa đăng nhập được.')});
  ['khoa-mk','khoa-mk2','khoa-ten-o'].forEach(i=>$(i).addEventListener('input',()=>{$('khoa-err').hidden=true}));
  setInterval(xinXem,1500);
  {const toi=ownerOf[LIVE.tram.ten];if(toi)setTimeout(()=>{selected=toi.id;renderCard()},600)}
  renderTram();
}
