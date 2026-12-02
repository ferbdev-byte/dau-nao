/* ================= việc lớn: đầu não lập kế hoạch, người điều hành duyệt, trung tâm giao lần lượt ================= */
const khDs=$('kh-ds'),khSua={},khMo={};let khKey='',DEMO_KH=[];
khDs.addEventListener('toggle',ev=>{const d=ev.target;if(d.dataset&&d.dataset.khmo)khMo[d.dataset.khmo]=d.open},true);
const KH_TT={'dang-lap':'Đầu não đang lập','cho-duyet':'Chờ duyệt','dang-chay':'Đang chạy','xong':'Xong','bo':'Đã bỏ','loi':'Chưa lập được'};
const B_TT={'cho':'Chờ bước trước','da-giao':'Đã giao, chờ nhận','dang-lam':'Đang làm','xong':'Xong','tra-lai':'Bị trả lại'};
const khList=()=>(live?(LIVE.ke_hoach||[]):DEMO_KH).filter(p=>p.tt!=='bo');
/* quản lý thường trực: đang trực hay không, và các quyết định gần nhất kèm lý do */
var qlKey='',opsNhap={},knKey='';
/* kinh nghiệm đã rút: bàn nào, vai nào, từ việc gì, ai góp ý, đã dặn lại mấy lần; dòng nào không đúng thì bỏ */
/* tài khoản Bàn Việc của từng bàn: cấp mật khẩu tạm, chọn loại văn phòng hay kế toán, khoá. Ô mật khẩu đang có chữ thì không vẽ lại, để không mất chữ đang gõ */
var tkKey='',tkTam={},tkLai={ten:'',luc:0};
/* dòng Claude của thẻ tài khoản bàn: lời theo trạng thái Bàn Việc ở bàn đó tự kể (staff[i].claude), cảnh báo chỉ để biết, không chặn */
const CL_TT={'khong-ro':'không rõ (Bàn Việc chưa báo gần đây)','chua-cai':'chưa cài','dang-cai':'đang cài','khong-ho-tro':'máy này không chạy được','da-dang-nhap':'đã đăng nhập',
    'chua-dang-nhap':'chưa đăng nhập tài khoản Claude','chua-kiem-duoc':'chưa kiểm tra được đăng nhập','tro-ly-nghi':'bị lỗi khi chạy, trợ lý tạm nghỉ'},
  CL_LOI={'mat-mang':'mất mạng','bi-chan':'mạng bị chặn','mang-cham':'mạng chậm','sai-tep':'tệp cài không đúng','o-day':'ổ đĩa đầy','cai-hong':'lỗi khi cài'};
function claudeDong(c){c=c||{tt:'khong-ro'};const cb=c.canh_bao||[];
  return'Claude Code'+(c.ban?' bản '+esc(c.ban):'')+': '+(c.tt==='loi-cai'?'chưa cài được ('+(CL_LOI[c.loi]||'lỗi khác')+')':CL_TT[c.tt]||CL_TT['khong-ro'])
    +(c.email?' · '+esc(c.email):'')+(c.xac_minh==='chua'?' · bản cài chưa xác minh':'')+(c.co_email&&c.gmail_khop==='khong-so'?' · chưa có Gmail chuẩn để so':'')
    +(cb.indexOf('lech-gmail')>=0?' · <span class="tk-cb">⚠ email khác Gmail chuẩn của bàn</span>':'')+(cb.indexOf('khong-phai-tai-khoan-claude')>=0?' · <span class="tk-cb">⚠ không dùng tài khoản Claude</span>':'')
    +' · '+(c.da_cap?'Đã cấp tài khoản Claude':'Chưa cấp tài khoản Claude')}
function renderTk(){
  const el=$('tk-hop');if(!el)return;if(!live||tramOn){el.hidden=true;return}
  const dm=(LIVE.doi_may||{}).nguoi,ds=(LIVE.staff||[]).filter(u=>u.name!==dm),k=JSON.stringify([ds.map(u=>[u.name,u.tai_khoan,u.gmail,u.claude,(u.devices||[]).map(d=>d.name)]),Object.keys(tkTam),Math.floor((LIVE.now||0)/60)]);el.hidden=false;if(k===tkKey)return;tkKey=k;
  const co=ds.filter(u=>(u.tai_khoan||{}).co).length;$('tk-dem').textContent=ds.length?'('+co+'/'+ds.length+' bàn đã có)':'';
  $('tk-ds').innerHTML=ds.map(u=>{const t=u.tai_khoan||{},g=u.gmail||{},kt=(t.quyen||[]).indexOf('ke-toan')>=0,n=esc(u.name),may=(u.devices||[]).map(d=>d.name).filter(Boolean).join(', ');
    return'<li class="'+(t.co&&!t.khoa?'':'tat')+'"><b>Bàn '+n+(may?', máy '+esc(may):', chưa ghép máy nào')+'</b>'
      +(!t.co?'Chưa có tài khoản: Bàn Việc trên máy này chưa vào được.':t.khoa?'Tài khoản đang khoá.'+(t.ten?' Người dùng: '+esc(t.ten)+'.':''):t.tam?'Đã cấp mật khẩu tạm '+ago(t.luc)+'. Người dùng chưa đặt tên và mật khẩu mới.':'Người dùng: '+esc(t.ten||'chưa ghi tên')+'. Đã đặt mật khẩu riêng '+ago(t.doi_luc)+'.')+(t.co?(kt?' Tài khoản kế toán: Bàn Việc mở ra màn hình bỏ sổ sách.':' Tài khoản văn phòng.'):'')
      +'<br>'+(g.tt==='co'?'Họ và tên trên bảng: '+esc(g.ho_ten)+' · Gmail chuẩn: '+esc(g.gmail):g.tt==='khong-chuan'?'Họ và tên trên bảng không tạo được Gmail chuẩn.':g.tt==='thieu-ho-ten'?'Bảng nhân sự chưa có họ và tên cho bàn này.':'Máy chủ chưa đọc thư mục Drive của bàn này nên chưa tính được Gmail chuẩn.')
      +'<br>'+claudeDong(u.claude)
      +(tkTam[u.name]?'<p class="tk-tam">Mật khẩu tạm của bàn '+n+':<br><code>'+esc(tkTam[u.name])+'</code><button type="button" class="btn" data-tk-chep="'+n+'">Chép</button><button type="button" class="btn" data-tk-an="'+n+'">Đã đưa xong</button><br>Chỉ hiện lần này. Đưa cho người dùng bàn này; lần đầu mở Bàn Việc họ phải đặt tên và mật khẩu mới.</p>':'')
      +'<div class="tk-o"><fieldset class="tk-loai"><legend>Loại tài khoản</legend><label><input type="radio" name="tk-loai-'+n+'" value="vp" data-tk-loai="'+n+'"'+(kt?'':' checked')+'> Văn phòng</label><label><input type="radio" name="tk-loai-'+n+'" value="kt" data-tk-loai="'+n+'"'+(kt?' checked':'')+'> Kế toán</label></fieldset>'
      +'<button type="button" class="btn" data-tk-cap="'+n+'">'+(t.co?'Cấp lại mật khẩu tạm':'Cấp mật khẩu tạm')+'</button>'+(t.co?'<button type="button" class="btn" data-tk-khoa="'+n+'">'+(t.khoa?'Mở khoá':'Khoá')+'</button>':'')
      +((u.claude||{}).da_cap?'<button type="button" class="btn" data-tk-claude="'+n+'" data-cap="0">Bỏ đánh dấu đã cấp</button>'
        :'<button type="button" class="btn" data-tk-claude="'+n+'" data-cap="1">Đánh dấu đã cấp Claude</button><small class="tk-c10">Chỉ bấm khi người ở bàn này đã có tài khoản Claude. Sau khi bấm, người ở bàn này phải đăng nhập Claude mới dùng được Bàn Việc.</small>')+'</div></li>'}).join('')
    ||'<li class="none">Chưa có bàn nhân viên nào trong kho.</li>';
}
function renderKn(){
  const el=$('kn-hop');if(!el)return;if(!live||tramOn){el.hidden=true;return}
  const kn=LIVE.kinh_nghiem||{},ds=kn.ds||[],k=JSON.stringify([kn.bat,ds.map(x=>[x.id,x.dat,x.dung]),Math.floor((LIVE.now||0)/60)]);if(k===knKey)return;knKey=k;
  el.hidden=false;$('kn-dem').textContent=ds.length?'('+ds.length+')':'';
  $('kn-ds').innerHTML=ds.map(x=>'<li><b>Bàn '+esc(x.ban)+(x.vai?', vai '+esc(x.vai):'')+'</b>Việc “'+esc(short(x.viec||'',80))+'”: '+esc(x.chu)
    +'<small>'+(x.nguon==='chu'?'Người điều hành góp ý':x.nguon==='xem-lai'?'Quản lý tự rút khi xem lại việc':'Quản lý góp ý')+' '+ago(x.luc)+(x.dat?', làm lại thì đạt':'')+'. '+(x.dung?'Đã dặn lại '+x.dung+' lần.':'Chưa dặn lại lần nào.')+'</small><button type="button" class="btn" data-kn="'+esc(x.id)+'">Bỏ</button></li>').join('')
    ||'<li class="none">'+(kn.bat===false?'Sổ kinh nghiệm đang tắt trong cấu hình.':'Chưa có kinh nghiệm nào. Mỗi ngày, lúc máy một bàn mở lên, quản lý xem lại việc bàn đó đã làm xong và ghi điều đáng nhớ ở đây; kết quả bị trả lại kèm góp ý cũng vào đây.')+'</li>';
}
$('watch').addEventListener('input',ev=>{const t=ev.target;if(t.dataset&&t.dataset.nhap)opsNhap[t.dataset.nhap]=t.value});
function renderQl(){
  const el=$('ql');if(!el)return;if(!live){el.hidden=true;return}
  const q=LIVE.quan_ly||{},now=LIVE.now||Date.now()/1000,k=JSON.stringify([q.bat,q.tu_quyet,q.claude,now-q.nhip>200,q.dieu_le,q.so_tay,q.tien_le,q.cho_chu,(q.qd||[]).map(d=>d.luc+(d.hoan?'x':'')),q.hom_nay,Math.floor(now/60)]);if(k===qlKey)return;qlKey=k;
  const yeu=!q.bat||!q.claude||!q.nhip||now-q.nhip>200,n=$('ql-noi');n.className='noi'+(yeu?' yeu':'');
  n.innerHTML='<span>'+(!q.bat?'Quản lý đang tắt trong cấu hình.':!q.claude?'Chưa tìm thấy Claude Code trên máy chủ nên quản lý chưa trực được.':!q.nhip||now-q.nhip>200?'Quản lý không trực hơn ba phút. Thử khởi động lại máy chủ.':q.tu_quyet?'Đang trực và tự quyết hết theo điều lệ, không chờ ai duyệt. Việc không chắc thì chọn cách an toàn.':'Đang trực, mỗi phút xem một lần có việc gì cần quyết.')
    +'<small>'+(q.hom_nay?'Hôm nay tự quyết '+q.hom_nay[0]+' việc, '+(q.tu_quyet?'để nguyên ':'chuyển lên người điều hành ')+q.hom_nay[1]+' việc. ':'')+(q.lan_cuoi?'Lần quyết gần nhất: '+ago(q.lan_cuoi)+'. ':'Từ lúc máy chủ chạy chưa có việc nào cần quyết. ')+(q.cho_chu?q.cho_chu+(q.tu_quyet?' việc đang để nguyên. ':' việc đã chuyển lên người điều hành. '):'')+(q.so_tay?'Sổ tay: '+esc(q.so_tay)+'. ':'')+(q.tien_le?'Đang theo '+q.tien_le+' tiền lệ đã quyết. ':'')+(q.dieu_le?'Điều lệ: '+esc(q.dieu_le):'Chưa có điều lệ; quản lý sẽ tạo bản mẫu ở lần quyết đầu.')+'</small></span>';
  const goDuoc=d=>!d.hoan&&((d.ma||'').indexOf('khd:')===0&&d.quyet==='duyet'||(d.ma||'').indexOf('khs:')===0&&d.quyet==='dat');
  $('ql-ds').innerHTML=(q.qd||[]).slice(0,8).map(d=>'<li class="'+(d.quyet==='hoi-chu'?'hoi':'')+(d.hoan?' go':'')+'"><b>'+esc(d.hoan?'Đã gỡ: '+d.nghia:d.quyet==='hoi-chu'?(q.tu_quyet?'Để nguyên':'Chuyển lên người điều hành'):'Đã quyết: '+d.nghia)+'</b>'+esc(short(d.viec,150))+'<small>'+esc(d.ly_do||'không ghi lý do')+' '+ago(d.luc)+'</small>'
    +(goDuoc(d)?'<button type="button" class="btn" data-go="'+d.luc+'">Gỡ quyết định này</button>':'')+'</li>').join('')
    ||'<li class="none">Chưa có quyết định nào. Khi có phiếu xin tài liệu cần duyệt, kế hoạch chờ duyệt hay bước việc bị trả lại, quyết định hiện ở đây.</li>';
}
/* thẻ Tài liệu: đếm theo loại, tìm, mở file trên màn hình máy chủ */
var tlKey='',tlLoai='',tlLan=0;
async function tlTim(){
  const q=$('tl-q').value.trim(),lan=++tlLan,ds=$('tl-ds');
  if(!q&&!tlLoai){ds.innerHTML='<li class="none">Gõ tên khách, số hợp đồng hay địa chỉ rồi bấm Tìm, hoặc chọn một loại ở trên.</li>';return}
  let j;try{const r=await fetch('/api/act',{method:'POST',headers:{'Content-Type':'application/json','X-DauNao':'1'},body:JSON.stringify({do:'doc_tim',q,loai:tlLoai})});j=await r.json()}catch(e){j={error:'Không gọi được máy chủ.'}}
  if(lan!==tlLan)return;
  if(j.error){ds.innerHTML='<li class="none">'+esc(j.error)+'</li>';return}
  ds.innerHTML=(j.ds||[]).map(d=>'<li><b>'+esc(d.ten)+'</b>'+(d.ten!==d.file?esc(d.file):'')+'<small>'+esc((d.loai?d.loai+', ':'')+d.o+', '+d.ngay+', '+d.kb+' KB')+(d.ban_sao?', có '+d.ban_sao+' bản giống hệt ở chỗ khác':'')+'</small>'
    +'<span class="nut2"><button type="button" class="btn" data-mo="'+d.id+'">Mở</button><button type="button" class="btn" data-mo="'+d.id+'" data-tm="1">Mở thư mục</button><button type="button" class="btn" data-sua="'+d.id+'" data-loai="'+esc(d.loai||'')+'" data-ten="'+esc(d.co_ten?d.ten:'')+'">Xếp lại</button></span></li>').join('')
    ||'<li class="none">Không thấy tài liệu nào khớp. Thử ít chữ hơn, hoặc bỏ chọn loại.</li>';
}
function renderTl(){
  const el=$('khotl');if(!el)return;if(!live||tramOn){el.hidden=true;return}el.hidden=false;
  const m=LIVE.muc_luc||{},k=JSON.stringify([m,tlLoai]);if(k===tlKey)return;tlKey=k;
  /* tiến độ đặt tên: máy chủ chỉ gửi số đo thật (dat_ten.con_phut null khi chưa đo được lần gọi nào) */
  {const d=m.dat_ten,p=d&&d.con_phut,da=d&&(d.xong+'/'+d.tong+' tệp');
    $('tl-dem').textContent=(m.tong||0)+' tài liệu trong sổ'+(!d?(m.cho_ten?', '+m.cho_ten+' đang chờ đặt tên':'')
      :d.nghi==='tat'?', '+d.tong+' đang chờ đặt tên (việc đặt tên đang tắt hoặc máy chủ chưa có Claude)'
      :d.nghi==='tran'?'. Đã đặt tên '+da+', hôm nay hết hạn mức gọi AI nên mai làm tiếp'
      :d.nghi==='loi'?'. Đã đặt tên '+da+', Claude trên máy chủ đang lỗi nên tạm nghỉ rồi thử lại'
      :'. Đang đặt tên và xếp mục '+da+(p?', còn khoảng '+(p>=90?Math.round(p/60)+' giờ':p+' phút'):''))}
  const muc=Object.keys(m.muc||{}).filter(x=>x).map(x=>[x,x,m.muc[x]]);if(m.cho_ten)muc.push(['chua','Chưa đặt tên',m.cho_ten]);
  {const c=m.chot||{},e=$('tl-chot'),g=m.goi||[],t=(c.ngay&&c.tong?'Chốt ngày '+c.ngay.split('-').reverse().slice(0,2).join('/')+': nhận '+c.tong+' file từ '+c.so_ban+' bàn, đã xếp '+c.co_ten+(c.khong_doc?', '+c.khong_doc+' file không đọc được':'')+(c.cho?', '+c.cho+' file còn chờ':'')+'. ':'')
    +(m.mau?'Máy đang giữ '+m.mau+' mẫu bạn đã tự tay xếp. ':'')+(g[0]?'Hôm nay đã gọi đầu não '+g[0]+' lần để đặt tên'+(g[1]?' (trần '+g[1]+')':'')+'.':'');e.textContent=t;e.hidden=!t}
  $('tl-muc').innerHTML=muc.map(x=>'<button type="button" data-loai="'+esc(x[0])+'" aria-pressed="'+(tlLoai===x[0])+'">'+esc(x[1])+'<b>'+x[2]+'</b></button>').join('');
  if(!$('tl-ds').childElementCount)tlTim();
}
if($('khotl')){
  $('tl-f').addEventListener('submit',ev=>{ev.preventDefault();tlTim()});
  $('tl-muc').addEventListener('click',ev=>{const b=ev.target.closest('[data-loai]');if(!b)return;tlLoai=tlLoai===b.dataset.loai?'':b.dataset.loai;tlKey='';renderTl();tlTim()});
  $('tl-ds').addEventListener('click',async ev=>{const b=ev.target.closest('[data-mo]');if(!b)return;b.disabled=true;await hostAct({do:'doc_mo',id:+b.dataset.mo,thu_muc:b.dataset.tm?1:0},'kho');b.disabled=false});
  /* xếp lại: người điều hành tự chọn mục và đặt tên; máy giữ làm mẫu cho tài liệu cùng kiểu về sau */
  $('tl-ds').addEventListener('click',async ev=>{const b=ev.target.closest('[data-sua],[data-luu],[data-thoi]');if(!b)return;const li=b.closest('li');
    if(b.dataset.thoi!==undefined){li.querySelector('.tl-sua').remove();return}
    if(b.dataset.sua){if(li.querySelector('.tl-sua'))return;const f=document.createElement('div');f.className='tl-sua';
      f.innerHTML='<label class="vh" for="tl-sl-'+b.dataset.sua+'">Mục</label><select id="tl-sl-'+b.dataset.sua+'">'+((LIVE.muc_luc||{}).loai||[]).map(x=>'<option'+(x===b.dataset.loai?' selected':'')+'>'+esc(x)+'</option>').join('')+'</select>'
        +'<label class="vh" for="tl-st-'+b.dataset.sua+'">Tên rõ ràng</label><input id="tl-st-'+b.dataset.sua+'" maxlength="100" placeholder="Loại giấy tờ - bên liên quan - số hoặc ngày" value="'+esc(b.dataset.ten||'')+'">'
        +'<button type="button" class="btn go" data-luu="'+b.dataset.sua+'">Lưu</button><button type="button" class="btn" data-thoi>Thôi</button>';li.appendChild(f);f.querySelector('input').focus();return}
    const f=li.querySelector('.tl-sua');b.disabled=true;const j=await hostAct({do:'doc_sua',id:+b.dataset.luu,loai:f.querySelector('select').value,ten:f.querySelector('input').value},'kho');b.disabled=false;if(!j.error){tlKey='';tlTim()}});
}
/* cột việc: một hàng thẻ, mỗi lúc mở một bảng, mở trang luôn là thẻ đầu. Bảng nào trang đang ẩn (chưa có ở chế độ này) thì thẻ của nó cũng ẩn.
   Dùng cho cả cột giao việc của máy chủ lẫn cột của Bàn Việc trên máy nhân viên. Trả về hàm mở một bảng theo mã */
function dungThe(ben,dau){
  const nut=[].slice.call(ben.querySelectorAll('[data-the]')),gach=ben.querySelector('.gach');let dang=dau;
  function ve(hieu){
    nut.forEach(b=>{const an=$(b.dataset.the).hidden;if(b.hidden!==an)b.hidden=an});   /* chỉ ghi khi đổi: ghi lại cùng giá trị cũng đánh thức bộ theo dõi và trang quay vòng mãi */
    const mo_=$(dang).hidden?dau:dang;
    nut.forEach(b=>{const p=$(b.dataset.the),mo=b.dataset.the===mo_;b.setAttribute('aria-selected',mo);b.tabIndex=mo?0:-1;p.classList.toggle('an',!mo);if(mo&&hieu){p.classList.remove('mo');void p.offsetWidth;p.classList.add('mo')}
      if(mo){gach.style.width=Math.max(8,b.offsetWidth-20)+'px';gach.style.transform='translateX('+(b.offsetLeft+10)+'px)'}});
    const bt=nut.find(b=>b.dataset.the===mo_);if(bt&&window.doiTrang)window.doiTrang(bt,$(mo_));
  }
  /* đổi bảng khi đang cuộn sâu thì đưa đầu cột về ngay dưới thanh trên */
  /* đổi trang thì về đầu trang: mỗi trang đọc từ trên xuống */
  const len=()=>{if(window.cuonMuot)window.cuonMuot.scrollTo(0,{immediate:true});else window.scrollTo(0,0)};
  ben.querySelector('.the').addEventListener('click',ev=>{const b=ev.target.closest('[data-the]');if(!b||b.dataset.the===dang)return;dang=b.dataset.the;ve(true);len()});
  ben.querySelector('.the').addEventListener('keydown',ev=>{const toi=ev.key==='ArrowRight'||ev.key==='ArrowDown',lui=ev.key==='ArrowLeft'||ev.key==='ArrowUp';if(!toi&&!lui)return;const mo=nut.filter(b=>!b.hidden),i=mo.findIndex(b=>b.getAttribute('aria-selected')==='true'),b=mo[(i+(toi?1:mo.length-1))%mo.length];ev.preventDefault();b.click();b.focus()});
  {const mo=new MutationObserver(()=>ve(false));nut.forEach(b=>mo.observe($(b.dataset.the),{attributes:true,attributeFilter:['hidden']}))}
  window.addEventListener('resize',()=>ve(false));if(document.fonts&&document.fonts.ready)document.fonts.ready.then(()=>ve(false));
  ve(false);return t=>{if($(t)&&!$(t).hidden&&dang!==t){dang=t;ve(true)}};
}
if(!(live&&LIVE.tram)){const bd=HOST_MOI&&live&&!LIVE.cong_khai;$('bd').hidden=!bd;window.moThe=dungThe($('ben'),bd?'bd':'tq')}   /* cờ B38 bật: máy chủ trực tiếp mở Bản đồ công ty trước; bản mô phỏng không có bản đồ (chỉ số thật) */   /* Bàn Việc có danh sách trang riêng (cb); trang Sơ đồ chuyển sang đó */
new MutationObserver(()=>{const n=$('watch').querySelectorAll(':scope>li.cao,:scope>li.vua').length;$('the-n').textContent=n?String(n):''}).observe($('watch'),{childList:true});
/* bảng và biểu đồ trong kết quả: máy chủ đã kiểm dữ liệu, trang chỉ dựng từ dữ liệu, không nhận mã nào từ trợ lý */
const hienMo=new Set(),boKhoi=s=>String(s||'').replace(/```[ \t]*(bang|bieu-do|bảng|biểu đồ)[\s\S]*?```/gi,' ');
function hienKhoi(hs,ma){
  if(!hs||!hs.length)return'';
  const so=v=>Number(v).toLocaleString('vi-VN',{maximumFractionDigits:2});
  const mot=h=>{const ten=h.ten?'<b>'+esc(h.ten)+'</b>':'';
    if(h.kieu==='bang')return'<div class="hb">'+ten+'<div class="hcuon"><table><thead><tr>'+h.cot.map(c=>'<th scope="col">'+esc(c)+'</th>').join('')+'</tr></thead><tbody>'+h.dong.map(r=>'<tr>'+r.map(c=>'<td>'+esc(c)+'</td>').join('')+'</tr>').join('')+'</tbody></table></div></div>';
    const mx=Math.max.apply(null,h.so.map(Math.abs))||1;
    return'<div class="hb">'+ten+'<dl class="hc">'+h.nhan.map((n,i)=>'<dt>'+esc(n)+'</dt><dd'+(h.so[i]<0?' class="am"':'')+'><i style="width:'+Math.max(1,Math.round(Math.abs(h.so[i])/mx*100))+'%"></i><span>'+so(h.so[i])+'</span></dd>').join('')+'</dl></div>'};
  const co=k=>hs.some(h=>h.kieu===k),nhan=co('bang')&&co('cot')?'Xem bảng và biểu đồ':co('bang')?'Xem bảng':'Xem biểu đồ';
  return'<details class="hien" data-hien="'+esc(ma)+'"'+(hienMo.has(ma)?' open':'')+'><summary>'+nhan+'</summary>'+hs.map(mot).join('')+'</details>'}
document.addEventListener('toggle',ev=>{const d=ev.target;if(d.dataset&&d.dataset.hien){if(d.open)hienMo.add(d.dataset.hien);else hienMo.delete(d.dataset.hien)}
  if(d.dataset&&d.dataset.lai){if(d.open){laiMo.add(d.dataset.lai);const o=d.querySelector('textarea');if(o&&document.activeElement!==o)o.focus()}else laiMo.delete(d.dataset.lai)}},true);
/* trả lại một việc đã xong kèm góp ý: máy chủ giao lại cho đúng bàn đó, và bàn đó nhớ góp ý cho các lần sau */
const laiMo=new Set(),laiChu={};
function laiKhoi(t){return'<details class="hien lai" data-lai="'+esc(t.id)+'"'+(laiMo.has(t.id)?' open':'')+'><summary>Làm lại kèm góp ý</summary><div class="lai-o"><textarea data-lai-chu="'+esc(t.id)+'" rows="2" maxlength="600" placeholder="Chỗ nào chưa đạt, cần sửa gì" aria-label="Góp ý cho việc này">'+esc(laiChu[t.id]||'')+'</textarea><button type="button" class="btn" data-lai-gui="'+esc(t.id)+'" data-nv="'+esc(t.staff)+'">Giao lại</button></div></details>'}
$('board').addEventListener('input',ev=>{const o=ev.target;if(o.dataset&&o.dataset.laiChu)laiChu[o.dataset.laiChu]=o.value});
/* việc định kỳ: danh sách, lần chạy tới, và số lần máy chủ đã gọi AI hôm nay so với trần */
var lichKey='';
function renderLich(){
  const el=$('lich');if(!el)return;if(!live||tramOn){el.hidden=true;return}el.hidden=false;
  const ds=LIVE.lich||[],ai=LIVE.goi_ai||{},vs=(LIVE.vai||[]).map(v=>v.name),ng=ROOMS.map(r=>r.staff);
  const dm=LIVE.doi_may||{};const k=JSON.stringify([ds.map(l=>[l.id,l.bat,l.toi,l.so_lan,l.loi]),ai.so,ai.tran,vs,ng,dm]);if(k===lichKey)return;lichKey=k;
  $('doi-may').textContent=dm.bat?'Đội máy chủ đang bật: '+((dm.vai||[]).length?(dm.vai||[]).length+' trợ lý giữ các vai '+dm.vai.join(', ')+', làm việc trong Nhan-vien\\'+dm.nguoi+'.':'đang mở trợ lý.')+((dm.thieu||[]).length?' Vai chưa ghi kỹ năng nên chưa có trợ lý: '+dm.thieu.join(', ')+'.':''):'Đội máy chủ đang tắt. Bật lên thì mỗi vai có một trợ lý chạy ngay trên máy chủ, nhận việc như một nhân viên.';
  const dn=$('doi-may-nut');dn.dataset.doi=dm.bat?'doi_may_tat':'doi_may_bat';dn.textContent=dm.bat?'Tắt đội máy chủ':'Bật đội máy chủ';
  $('lich-ai').textContent='AI hôm nay: '+(ai.so||0)+(ai.tran?' / '+ai.tran+' lần':' lần');
  $('lich-ds').innerHTML=ds.map(l=>'<li class="'+(l.bat?'':'tat')+'"><b>'+esc(l.ten)+'</b>'+esc(l.mo_ta)+(l.kieu==='lon'?', đầu não lập kế hoạch':', giao '+esc(l.nguoi)+(l.vai?' (vai '+esc(l.vai)+')':''))
    +'<small>'+(l.bat?(l.toi?'Lần tới: '+esc(l.toi)+'. ':''):'Đang tạm dừng. ')+'Đã chạy '+(l.so_lan||0)+' lần.'+(l.loi?' Kỳ gần nhất không giao được: '+esc(l.loi):'')+'</small>'
    +'<span class="nut2"><button type="button" class="btn" data-lich="lich_bat" data-id="'+esc(l.id)+'">'+(l.bat?'Tạm dừng':'Chạy lại')+'</button><button type="button" class="btn" data-lich="lich_del" data-id="'+esc(l.id)+'">Xoá</button></span></li>').join('')
    ||'<li class="none">Chưa có việc định kỳ nào. Đặt một việc, trung tâm tự giao đúng giờ mỗi kỳ.</li>';
  const sn=$('lich-nguoi'),sv=$('lich-vai'),cn=sn.value,cv=sv.value;
  sn.innerHTML='<option value="">Đầu não lập kế hoạch</option>'+ng.map(n=>'<option>'+esc(n)+'</option>').join('');sn.value=ng.indexOf(cn)>=0?cn:(ng[0]||'');
  sv.innerHTML='<option value="">Không cần vai</option>'+vs.map(n=>'<option>'+esc(n)+'</option>').join('');sv.value=vs.indexOf(cv)>=0?cv:'';
}
if($('lich')){
  const nh=$('lich-nhip'),doi=()=>{$('lich-thu-l').hidden=nh.value!=='tuan';$('lich-ngay-l').hidden=nh.value!=='thang';$('lich-muc-l').hidden=nh.value!=='tai-lieu';$('lich-gio-l').hidden=nh.value==='tai-lieu'};nh.addEventListener('change',doi);doi();
  $('lich-f').addEventListener('submit',async ev=>{ev.preventDefault();const f=ev.target,d=Object.fromEntries(new FormData(f)),b=f.querySelector('button');
    d.do='lich_add';d.kieu=d.nguoi?'viec':'lon';b.disabled=true;const j=await hostAct(d,'brain');b.disabled=false;if(!j.error){f.ten.value='';f.viec.value='';f.closest('details').open=false}});
  $('lich').addEventListener('click',async ev=>{const b=ev.target.closest('button');if(!b)return;
    if(b.dataset.lich){b.disabled=true;await hostAct({do:b.dataset.lich,id:b.dataset.id},'brain');b.disabled=false}
    else if(b.dataset.doi){b.disabled=true;await hostAct({do:b.dataset.doi},'brain');b.disabled=false}});
}
$('tk-ds').addEventListener('click',async ev=>{if(!live)return;const b=ev.target.closest('button');if(!b)return;   /* mô phỏng: thẻ ẩn, nút cũ không phát lệnh */const li=b.closest('li'),kt=li.querySelector('[data-tk-loai][value=kt]').checked,d=b.dataset;let j;
  if(d.tkChep){try{await navigator.clipboard.writeText(tkTam[d.tkChep]||'');toast('Đã chép mật khẩu tạm.')}catch(e){toast('Không chép được, bôi đen rồi chép tay.',true)}return}
  if(d.tkAn){delete tkTam[d.tkAn];tkKey='';renderTk();return}
  if(d.tkCap){const u=(LIVE.staff||[]).find(x=>x.name===d.tkCap);   /* bàn đã có tài khoản: cấp lại làm mật khẩu người dùng đang dùng hết hiệu lực, nên phải bấm hai lần */
    if(u&&(u.tai_khoan||{}).co&&!(tkLai.ten===d.tkCap&&Date.now()-tkLai.luc<6000)){tkLai={ten:d.tkCap,luc:Date.now()};toast('Bấm lần nữa để cấp lại. Mật khẩu bàn '+d.tkCap+' đang dùng sẽ hết hiệu lực, người dùng phải đặt lại.');return}
    tkLai={ten:'',luc:0};b.disabled=true;j=await hostAct({do:'tk_cap',staff:d.tkCap,ke_toan:kt},'brain');if(j.mat_khau_tam)tkTam[d.tkCap]=j.mat_khau_tam}
  else if(d.tkKhoa){b.disabled=true;j=await hostAct({do:'tk_khoa',staff:d.tkKhoa},'brain')}
  else if(d.tkClaude){b.disabled=true;j=await hostAct({do:'claude_cap',ban:d.tkClaude,cap:d.cap==='1'},'brain')}
  b.disabled=false;await poll();tkKey='';renderTk()});   /* hỏi lại trạng thái ngay, để dòng tài khoản đổi theo luôn */
$('tk-ds').addEventListener('change',async ev=>{const c=ev.target;if(!c.dataset||!c.dataset.tkLoai)return;const u=(LIVE.staff||[]).find(x=>x.name===c.dataset.tkLoai);if(!u||!(u.tai_khoan||{}).co)return;   /* chưa có tài khoản thì loại đi cùng lúc cấp mật khẩu */
  await hostAct({do:'tk_quyen',staff:c.dataset.tkLoai,ke_toan:c.value==='kt'},'brain');await poll();tkKey='';renderTk()});
$('kn-ds').addEventListener('click',async ev=>{const b=ev.target.closest('[data-kn]');if(!b)return;b.disabled=true;const j=await hostAct({do:'kn_xoa',id:b.dataset.kn},'brain');if(j.error)b.disabled=false;else{const li=b.closest('li');if(li)li.remove()}knKey=''});
$('ql-ds').addEventListener('click',async ev=>{const b=ev.target.closest('[data-go]');if(!b)return;b.disabled=true;const j=await hostAct({do:'ql_undo',luc:+b.dataset.go},'brain');if(j.error)b.disabled=false;else qlKey=''});
function renderKh(force){
  const ds=khList().filter(p=>p.tt!=='xong'&&p.tt!=='bo'),k=JSON.stringify(ds.map(p=>[p.id,p.tt,p.buoc.map(b=>b.so+b.tt+b.nguoi+(b.ket_qua||'').length+(b.hien||[]).length).join()]))+'|'+ROOMS.map(r=>r.staff).join();
  if(k===khKey&&!force)return;khKey=k;
  const n=ds.filter(p=>p.tt==='cho-duyet').length;$('kh-n').textContent=n?String(n):'';
  $('lon').hidden=!ds.length;if(!ds.length){khDs.innerHTML='';return}
  khDs.innerHTML=ds.slice(0,8).map(p=>{
    const duyet=p.tt==='cho-duyet',xong=p.buoc.filter(b=>b.tt==='xong').length,sua=khSua[p.id]||{};
    const nguoi=b=>{const v=(sua[b.so]&&sua[b.so].nguoi)||b.nguoi;return'<label><span class="vh">Người làm bước '+b.so+'</span><select data-kh="'+esc(p.id)+'" data-so="'+b.so+'">'
      +ROOMS.map(r=>'<option'+(r.staff===v?' selected':'')+'>'+esc(r.staff)+'</option>').join('')+'</select></label>'};
    const buoc=b=>'<li class="'+esc(b.tt)+'"><span class="no" aria-hidden="true">'+b.so+'</span><div><p>'+esc(b.viec)+'</p><p class="m">'
      +(duyet?nguoi(b):'<span>'+esc(b.nguoi)+'</span>')+(b.vai?'<span>vai '+esc(b.vai)+'</span>':'')+(b.sau.length?'<span>sau bước '+b.sau.join(', ')+'</span>':'')+(b.han?'<span>hạn '+esc(b.han.split('-').reverse().join('/'))+'</span>':'')
      +(duyet?'<label class="bo"><input type="checkbox" data-kh="'+esc(p.id)+'" data-bo="'+b.so+'"'+(sua[b.so]&&sua[b.so].bo?' checked':'')+'>Bỏ bước này</label>':'<b class="bt">'+(B_TT[b.tt]||'')+'</b>')+'</p>'
      +(b.ket_qua&&(b.tt==='xong'||b.tt==='tra-lai')?'<p class="kq">'+esc(short(boKhoi(b.ket_qua).replace(/\s+/g,' '),240))+'</p>':'')+(b.tt==='xong'?hienKhoi(b.hien,'k'+p.id+b.so):'')+'</div></li>';
    const nut=duyet?'<div class="kh-nut"><button type="button" class="btn go" data-ok="'+esc(p.id)+'">Duyệt và giao</button><button type="button" class="btn" data-drop="'+esc(p.id)+'">Bỏ kế hoạch</button></div>'
      :(p.tt==='dang-chay'||p.tt==='loi')?'<div class="kh-nut"><button type="button" class="btn" data-drop="'+esc(p.id)+'">'+(p.tt==='loi'?'Bỏ khỏi danh sách':'Dừng kế hoạch')+'</button></div>':'';
    const mo=khMo[p.id]!=null?khMo[p.id]:duyet,hat=p.buoc.length?p.buoc.map(b=>'<i class="'+(b.tt==='xong'?'xong':b.tt==='tra-lai'?'loi':b.tt==='cho'?'':'dang')+'"></i>').join(''):'<i class="dang"></i>';
    return'<li class="kh '+esc(p.tt)+'"><details data-khmo="'+esc(p.id)+'"'+(mo?' open':'')+'><summary><span class="kh-t">'+esc(short(p.muc_tieu,160))+'</span><span class="hat" aria-hidden="true">'+hat+'</span><span class="chip '+esc(p.tt)+'">'+(KH_TT[p.tt]||p.tt)+(p.tt==='dang-chay'?' '+xong+'/'+p.buoc.length:'')+'</span></summary><div class="than">'
      +(p.ghi_chu?'<p class="kh-g">'+esc(p.ghi_chu)+'</p>':'')+(p.bao_cao?'<p class="kh-g">Báo cáo cuối: <b>'+esc(p.bao_cao)+'</b> trong thư mục báo cáo.</p><div class="kh-nut"><button type="button" class="btn" data-mobc>Mở thư mục báo cáo</button></div>':'')+(p.loi||[]).map(x=>'<p class="kh-loi">'+esc(x)+'</p>').join('')+(duyet?(p.canh_bao||[]).map(x=>'<p class="kh-cb">'+esc(x)+'</p>').join(''):'')
      +(p.buoc.length?'<ol class="kh-b">'+p.buoc.map(buoc).join('')+'</ol>':'')+nut+'</div></details></li>'}).join('');
}
khDs.addEventListener('change',ev=>{const t=ev.target,id=t.dataset.kh;if(!id)return;const s=khSua[id]||(khSua[id]={}),so=t.dataset.so||t.dataset.bo;s[so]=s[so]||{};
  if(t.dataset.so)s[so].nguoi=t.value;else s[so].bo=t.checked});
khDs.addEventListener('click',async ev=>{const b=ev.target.closest('button');if(!b)return;
  if(b.dataset.ok){const id=b.dataset.ok,s=khSua[id]||{},buoc=Object.keys(s).map(so=>({so:+so,nguoi:s[so].nguoi||'',bo:!!s[so].bo}));b.disabled=true;
    if(live){const j=await hostAct({do:'plan_ok',id,buoc},'brain');b.disabled=false;if(!j.error){delete khSua[id];LIVE.ke_hoach.forEach(p=>{if(p.id===id)p.tt='dang-chay'});renderKh(true)}}
    else{demoDuyet(id,buoc);delete khSua[id]}}
  else if('mobc' in b.dataset){if(live)hostAct({do:'open',target:'bao-cao'},'report');else toast('Bản mô phỏng không có thư mục báo cáo.')}
  else if(b.dataset.drop){const id=b.dataset.drop;b.disabled=true;
    if(live){const j=await hostAct({do:'plan_drop',id},'brain');b.disabled=false;if(!j.error){LIVE.ke_hoach.forEach(p=>{if(p.id===id)p.tt='bo'});renderKh(true)}}
    else{const p=DEMO_KH.find(x=>x.id===id);if(p){p.tt='bo';log('brain','Người điều hành bỏ kế hoạch “'+short(p.muc_tieu,60)+'”');toast('Đã bỏ kế hoạch.')}renderKh(true)}}
});
/* mô phỏng: đầu não lập một kế hoạch ba bước nối nhau, rồi các bước lần lượt chạy */
function demoLap(t){
  const p={id:'kh-mo-phong-'+Date.now(),muc_tieu:t,tt:'dang-lap',ghi_chu:'',buoc:[],loi:[],canh_bao:[]};DEMO_KH.unshift(p);
  flare('brain',1.5);setAct('brain','Lập kế hoạch: '+short(t,40),6);log('brain','Người điều hành giao việc lớn cho đầu não: “'+short(t,70)+'”');renderKh(true);
  setTimeout(()=>{const a=ROOMS[0],b=ROOMS[1]||a,c=ROOMS[2]||a;if(!a){p.tt='loi';p.loi=['Công ty chưa có ai để giao.'];renderKh(true);return}
    p.buoc=[{so:1,viec:'Gom số liệu và giấy tờ cần cho việc: '+short(t,90),vai:'',nguoi:b.staff,sau:[],han:'',tt:'cho',ket_qua:''},
      {so:2,viec:'Soạn bản chính dựa trên số liệu của bước 1',vai:'bao-gia',nguoi:a.staff,sau:[1],han:'',tt:'cho',ket_qua:''},
      {so:3,viec:'Rà lại bản chính, ghi rõ chỗ cần sửa trước khi gửi',vai:'',nguoi:c.staff,sau:[2],han:'',tt:'cho',ket_qua:''}];
    p.ghi_chu='Chia ba bước nối nhau: gom số liệu, soạn bản chính, rà lại. Đây là kế hoạch mô phỏng.';p.tt='cho-duyet';
    log('brain','Đầu não lập xong kế hoạch: 3 bước, chờ duyệt');say('brain','Kế hoạch chờ duyệt',5);renderKh(true)},2600);
}
function demoDuyet(id,thay){
  const p=DEMO_KH.find(x=>x.id===id);if(!p||p.tt!=='cho-duyet')return;const m={},so={},giu=[];thay.forEach(x=>{m[x.so]=x});
  p.buoc.forEach(b=>{const x=m[b.so]||{};if(x.bo)return;so[b.so]=giu.length+1;if(x.nguoi)b.nguoi=x.nguoi;giu.push(b)});
  if(!giu.length){toast('Kế hoạch không còn bước nào. Bỏ kế hoạch nếu không cần nữa.',true);return}
  giu.forEach(b=>{b.sau=b.sau.filter(s=>so[s]).map(s=>so[s])});giu.forEach(b=>{b.so=so[b.so]});
  p.buoc=giu;p.tt='dang-chay';log('brain','Người điều hành duyệt kế hoạch “'+short(p.muc_tieu,60)+'” ('+giu.length+' bước)');toast('Đã duyệt. Trung tâm giao lần lượt từng bước.');renderKh(true);demoBuoc(p);
}
function demoBuoc(p){
  if(p.tt!=='dang-chay')return;const xong=p.buoc.filter(b=>b.tt==='xong').map(b=>b.so),b=p.buoc.find(b=>b.tt!=='xong');
  if(!b){p.tt='xong';log('brain','Kế hoạch “'+short(p.muc_tieu,60)+'” xong cả '+p.buoc.length+' bước');say('brain','Xong việc lớn',5);renderKh(true);return}
  const r=ownerOf[b.nguoi],ai=r?r.id:'brain';
  if(b.tt==='cho'&&b.sau.every(s=>xong.indexOf(s)>=0)){b.tt='da-giao';log(ai,'Trung tâm giao bước '+b.so+' cho '+b.nguoi);if(r)meteor('brain',r.id,E.brain.col,1.8)}
  else if(b.tt==='da-giao'){b.tt='dang-lam';log(ai,b.nguoi+' nhận bước '+b.so);if(r)r.star.flare=1.2}
  else if(b.tt==='dang-lam'){b.tt='xong';b.ket_qua='Đã làm xong bước '+b.so+' và ghi kết quả vào hộp thư.';log(ai,b.nguoi+' làm xong bước '+b.so);
    if(p.buoc.every(x=>x.tt==='xong')){p.tt='xong';log('brain','Kế hoạch “'+short(p.muc_tieu,60)+'” xong cả '+p.buoc.length+' bước');say('brain','Xong việc lớn',5);renderKh(true);return}}
  renderKh(true);setTimeout(()=>demoBuoc(p),3200);
}

