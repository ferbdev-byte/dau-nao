/* ================= cập nhật giao diện ================= */
const railEl=$('rail'),clock=$('clock'),dateEl=$('date'),roomsCount=$('rooms-count');let railKey='',rdNow=[];
/* bốn hình động của bốn ô tình hình: bìa hồ sơ có tờ giấy nhún, đám mây đẩy mũi tên lên, hai gương mặt, nhịp tim máy chủ */
const HINH=['<svg class="hinh" viewBox="0 0 48 48" aria-hidden="true"><g class="nhun"><rect class="to" x="13" y="6" width="22" height="26" rx="3"/><path d="M18 13h12M18 19h12"/></g><path class="va" d="M5 18h14l4 5h20v19a3 3 0 0 1-3 3H8a3 3 0 0 1-3-3z"/></svg>',
  '<svg class="hinh" viewBox="0 0 48 48" aria-hidden="true"><path class="to" d="M13 38a9 9 0 0 1-1-18 12 12 0 0 1 23-3 10 10 0 0 1 1 21z"/><g class="len"><path d="M24 33V22M19 26l5-5 5 5"/></g></svg>',
  '<svg class="hinh" viewBox="0 0 48 48" aria-hidden="true"><g class="nhun"><circle class="va" cx="15" cy="24" r="11"/><circle class="mu" cx="11.5" cy="22" r="1.7"/><circle class="mu" cx="18.5" cy="22" r="1.7"/><path d="M11 28q4 3 8 0"/></g><g class="nhun2"><path class="tr" d="M35 12l9 5v11l-9 5-9-5V17z"/><circle class="mu" cx="32" cy="22" r="1.6"/><circle class="mu" cx="38" cy="22" r="1.6"/><path d="M32 27h6"/></g></svg>',
  '<svg class="hinh" viewBox="0 0 48 48" aria-hidden="true"><rect class="to" x="4" y="9" width="40" height="30" rx="7"/><path class="ve-nhip" d="M9 25h8l3-8 5 15 4-10 2 3h8"/><circle class="xa tho" cx="38" cy="15" r="3"/></svg>'];
/* dải số đo dưới biển tên: hồ sơ ở đâu và an toàn không, ai đang chạy, máy chủ có ổn không */
/* số đứng đầu một câu trả lời được viết to: "12 file trong kho" thành số 12 và phần còn lại */
const numV=v=>{const m=/^(\d+(?:[\/,.]\d+)?)\s+(.+)$/.exec(v);return m?'<b>'+esc(m[1])+'</b><span>'+esc(m[2])+'</span>':'<span>'+esc(v)+'</span>'};
/* Tổng quan kiểu trụ sở: bốn thẻ số liệu dưới văn phòng và thẻ Trạng thái hệ thống. Cùng số liệu với dải số đo (rd) và tình trạng từng toà (LS):
   bản trực tiếp chỉ có số đo được thật, bản mô phỏng ghi rõ là mô phỏng. Không có con số nào tự đặt ra (không có "uptime %"). */
let hqKey='',agKey='';
/* khung mới, khối "Agent đang chạy tác vụ". Ba con số khác nhau, không gộp:
     đang chạy tác vụ = trợ lý đang có việc ở trạng thái đang làm (mỗi việc đang làm một dòng: bàn, trợ lý, việc, đã chạy bao lâu);
     đang bật         = trợ lý còn báo tín hiệu (active), có thể đang chờ việc;
     đang online      = con số của thẻ "AI-Assistant đang online" (trợ lý ở các bàn có máy đang kết nối), tính như trước, không nhắc lại ở đây.
   Dưới các dòng là bàn có trợ lý đang bật mà chưa có tác vụ, bàn chưa bật trợ lý, bàn chưa kết nối. Không có con số nào tự đặt ra. */
function veAg(T){const ds=$('tq-ag-ds');if(!ds)return;const dl=T.filter(t=>t.state==='dang-lam'),coViec={},bat=[],chua=[],tat=[];let cl=0;dl.forEach(t=>{coViec[t.staff]=1});
  ROOMS.forEach(r=>{const a=(r.agents||[]).filter(x=>x.active).length;cl+=a;if(coViec[r.staff])return;if(a)bat.push([r,a]);else if(r.online)chua.push([r,0]);else tat.push(r)});
  const lau=t=>{const p=Math.max(0,Math.round((Date.now()/1000-t)/60));return p<1?'vừa nhận':p<60?p+' phút':Math.floor(p/60)+' giờ '+(p%60)+' phút'},
    chay=new Set(dl.map(t=>t.staff+'/'+(t.agent||''))).size,nut=x=>'<button type="button" data-ban="'+esc(x[0].id)+'">'+esc(x[0].staff)+(x[1]>1?' ('+x[1]+')':'')+'</button>',
    hang=dl.map(t=>{const r=ROOMS.find(x=>x.staff===t.staff)||{};
      return'<li><button type="button" data-ban="'+esc(r.id||'')+'" title="Xem bàn '+esc(t.staff)+' trên sân khấu"><i class="av" aria-hidden="true">'+esc(String(t.staff||'?').charAt(0).toUpperCase())+'</i><span class="ten">'+esc(t.staff)+(t.agent?'<small>'+esc(t.agent)+'</small>':'')+'</span>'+
        '<time>'+(live&&t.updated?lau(t.updated):'')+'</time><span class="viec">'+esc(t.title)+'</span></button></li>'}).join('')||'<li><p class="trong">Chưa có tác vụ nào đang chạy.</p></li>',
    nghi=[bat.length?'Trợ lý đang bật, chờ việc: '+bat.map(nut).join(', '):'',chua.length?'Chưa bật trợ lý: '+chua.map(nut).join(', '):'',tat.length?(live?'Chưa kết nối: ':'Vắng: ')+tat.map(r=>'<span>'+esc(r.staff)+'</span>').join(', '):''].filter(Boolean).join('. '),
    dem='<b>'+chay+'</b> đang chạy tác vụ, <b>'+cl+'</b> trợ lý đang bật',k=hang+nghi+dem;
  if(k===agKey)return;agKey=k;ds.innerHTML=hang;$('tq-ag-nghi').innerHTML=nghi?nghi+'.':'';const d=$('tq-ag-dem');d.innerHTML=dem;d.title='Đang chạy tác vụ: trợ lý có việc ở trạng thái đang làm. Đang bật: trợ lý còn báo tín hiệu, có thể đang chờ việc.'}
function veHq(rd){
  const kp=$('tq-kpi'),tt=$('hq-tt');if(!kp||!tt)return;
  if(TC){let T=[];try{T=opsT||[]}catch(e){}veAg(T)}
  const muc=rd.some(x=>x.c==='bad')?'bad':rd.some(x=>x.c==='warn')?'warn':'ok',chu={ok:'Rất tốt',warn:'Cần để ý',bad:'Cần xử lý'},
    TICH='<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M8 12.500l2.800 2.800L16 9.500"/></svg>',CAM='<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7.500v5.500M12 16.500v.010"/></svg>',
    dong=['backup','sync','brain'].filter(id=>LS[id]&&LS[id].text).map(id=>{const e=LS[id],c=e.st==='ready'?'ok':e.st==='an'||e.st==='off'||e.st==='kr'?'':e.st==='wait'?'warn':'bad';
      return'<li class="'+c+'">'+(c==='ok'?TICH:CAM)+'<span>'+({backup:'Hạ tầng & Cloud',sync:'Đồng bộ dữ liệu',brain:'Các AI-Agent'})[id]+'</span><b title="'+esc(e.text)+'">'+esc(e.text)+'</b></li>'}).join(''),
    may=rd[3]||{},chay=live&&!LIVE.cong_khai&&!connLost,
    h='<div class="hq-tt-dau '+muc+'"><i aria-hidden="true">'+(muc==='ok'?TICH:CAM)+'</i><b>'+(muc==='ok'?'Ổn định':chu[muc])+'</b>'+
      '<small>'+(chay?'Chạy liên tục<br><b>'+esc(dur(LIVE.now-LIVE.started))+'</b>':!live?'Bản<br><b>mô phỏng</b>':esc(may.g||''))+'</small></div><ul>'+dong+'</ul>',
    H1='<svg class="hinh tim" viewBox="0 0 48 48" aria-hidden="true"><path d="M24 41S7 31 7 18.500A9.500 9.500 0 0124 13a9.500 9.500 0 0117 5.500C41 31 24 41 24 41z"/><path d="M12 24h6l3-6 5 11 3-5h7"/></svg>',
    H2='<svg class="hinh" viewBox="0 0 48 48" aria-hidden="true"><path d="M6 15v-4h13l4 5h19v22H6z"/><path d="M6 21h36"/></svg>',
    H3='<svg class="hinh" viewBox="0 0 48 48" aria-hidden="true"><circle cx="18" cy="17" r="6.500"/><path d="M6 39c1-8 6-11.500 12-11.500S29 31 30 39"/><circle cx="34" cy="19" r="5"/><path d="M33 28c5 .500 8.500 4 9.500 10"/></svg>',
    H4='<svg class="hinh" viewBox="0 0 48 48" aria-hidden="true"><rect x="7" y="9" width="34" height="32" rx="7"/><path d="M16 25l6 6 11-13"/></svg>',
    tbvLink=()=>{const t=live&&LIVE.tai_ban_viec;return t&&t.link?'<p class="kpi-phu">Máy mới cài Bàn Việc: <a class="lnk" href="'+esc(t.link)+'" target="_blank" rel="noopener" title="'+esc(t.link)+' (bấm chuột phải để chép link gửi nhân viên; link giữ nguyên khi có bản mới)">link tải '+esc((t.phien_ban>GOC_HIEN_THI_TU_MIEN?'phiên bản '+(t.phien_ban-GOC_HIEN_THI_TU_MIEN):'bản cũ')+' (mã '+t.phien_ban+')')+'</a></p>':''},
    the=(c,hinh,ten,so,phu,them)=>'<article class="kpi '+c+'">'+hinh+'<div><h4>'+ten+'</h4><p class="kpi-so">'+so+'</p><p class="kpi-phu">'+esc(phu)+'</p>'+(them||'')+'</div></article>';
  let k;
  if(live&&LIVE.cong_khai)k=rd.map((x,i)=>the(x.c,[H2,H2,H3,H1][i],x.k,esc(x.g),x.s)).join('');     /* bàn nhân viên: máy chủ không chia sẻ số liệu */
  else{   /* bốn thẻ như bản thiết kế. Bản trực tiếp: toàn số đo được thật; bản mô phỏng: số của mô phỏng, ghi rõ */
    let T=[],W=[];try{T=opsT||[];W=opsW||[]}catch(e){}
    const kho=live?LIVE.kho||{}:{files:sim.filedTotal,today:sim.filedToday},on=ROOMS.filter(r=>r.online),tl=ROOMS.reduce((a,r)=>a.concat(r.agents||[]),[]),tlOn=on.reduce((a,r)=>a+(r.agents||[]).length,0),
      dl=T.filter(t=>t.state==='dang-lam').length,cho=T.filter(t=>t.state!=='dang-lam'&&t.state!=='xong').length,u=live?LIVE.update||{}:{},pt=dl+cho?Math.round(dl/(dl+cho)*100):0,
      chay=new Set(T.filter(t=>t.state==='dang-lam').map(t=>t.staff+'/'+(t.agent||''))).size,so=(n,dv)=>'<span>'+esc(n)+'</span><span class="dv">'+esc(dv)+'</span>';
    k=the(muc,H1,'Sức khỏe hệ thống','<i class="kpi-cham" aria-hidden="true"></i>'+chu[muc]+'<svg class="kpi-nhip" viewBox="0 0 126 32" aria-hidden="true"><path d="M0 20h22c7 0 8-9 14-9s7 11 13 11 4-4 8-4c7 0 7-14 15-14s8 13 15 13c5 0 5-5 10-5s5 5 10 5h19"/></svg>',
        W.length?W.length+' việc ở mục Cần để ý.':'Mọi thành phần đang hoạt động ổn định.',(live&&u.ok&&u.behind?'<button type="button" class="lnk" data-act="update"'+(updBusy?' disabled':'')+'>'+esc(updBusy?'Đang kiểm tra…':'Cập nhật ngay, có '+u.behind+' thay đổi mới')+'</button>':'')+tbvLink())
      +(TC?   /* khung mới: số to kèm đơn vị nhỏ. Cùng những con số của bản cũ; thẻ AI-Assistant ghi thêm bao nhiêu trợ lý đang chạy tác vụ để không lẫn với số đang online */
        the('',H2,'Tổng số tệp',so((kho.files||0).toLocaleString('vi-VN'),'tệp')+(kho.today?'<em>+'+kho.today+' hôm nay</em>':''),(live?'Kho '+fmtB(kho.bytes||0)+', ':'Mô phỏng, ')+'đồng bộ '+on.length+'/'+ROOMS.length+' máy')
        +the('',H3,'<span title="Số trợ lý ở các bàn có máy đang kết nối, trên tổng số trợ lý">AI-Assistant đang online</span>',so(tlOn,'/ '+tl.length+' trợ lý')+'<span class="kpi-av">'+on.slice(0,4).map(r=>'<i title="'+esc(r.staff)+'">'+esc(String(r.staff||'?').charAt(0).toUpperCase())+'</i>').join('')+'</span>',(chay?chay+' đang chạy tác vụ':'Chưa trợ lý nào chạy tác vụ')+', '+on.length+'/'+ROOMS.length+' bàn kết nối')
        +the('',H4,'Công việc đang hoạt động',so(dl+cho,'việc mở')+(dl+cho?'<span class="kpi-thanh" title="'+pt+'% đang làm"><i style="width:'+pt+'%"></i></span>':''),dl+' đang làm, '+cho+' chờ xử lý')
       :the('',H2,'Tổng số tệp',esc((kho.files||0)+' tệp')+(kho.today?'<em>+'+kho.today+' hôm nay</em>':''),(live?'Dung lượng: '+fmtB(kho.bytes||0)+' • ':'Mô phỏng • ')+'Đồng bộ: '+on.length+'/'+ROOMS.length+' kết nối')
        +the('',H3,'AI-Assistant đang online',esc(tlOn+' / '+tl.length)+'<span class="kpi-av">'+on.slice(0,4).map(r=>'<i title="'+esc(r.staff)+'">'+esc(String(r.staff||'?').charAt(0).toUpperCase())+'</i>').join('')+'</span>',on.length?on.map(r=>r.staff).join(', ')+' đang trực tuyến.':'Chưa bàn nào kết nối.')
        +the('',H4,'Công việc đang hoạt động',esc((dl+cho)+' việc')+(dl+cho?'<span class="kpi-thanh"><i style="width:'+pt+'%"></i></span><small>'+pt+'%</small>':''),dl+' đang làm • '+cho+' chờ xử lý'))}
  if(TC){const dl=$('may-dl');let W=[];try{W=opsW||[]}catch(e){}       /* khung mới: tình trạng máy chủ ở chân thanh bên, cùng số liệu với thẻ Trạng thái hệ thống */
    if(dl){const on=ROOMS.filter(r=>r.online).length,nw=W.filter(w=>w.muc==='cao'||w.muc==='vua').length,m='<dt'+(chay?'':' class="tat"')+'>'+(chay?'Đã chạy':'Máy chủ')+'</dt><dd>'+(chay?esc(dur(LIVE.now-LIVE.started)):!live?'Bản mô phỏng':esc(may.g||'Chưa rõ'))+'</dd>'+
        '<dt class="'+(on===ROOMS.length?'':on?'warn':'tat')+'">Đồng bộ</dt><dd>'+on+'/'+ROOMS.length+' máy</dd>'+
        '<dt class="'+(W.some(w=>w.muc==='cao')?'bad':nw?'warn':'')+'">Cần để ý</dt><dd><button type="button" data-mo-the="ops">'+(nw?nw+' việc':'Không có')+'</button></dd>';
      if(dl.dataset.k!==m){dl.dataset.k=m;dl.innerHTML=m}}}
  const khoa=h+k;
  if(khoa===hqKey)return;hqKey=khoa;kp.innerHTML=k;tt.innerHTML=h;
  const t=$('hq-ten'),p=$('hq-phu'),ph=$('tieu-phu');if(t){t.textContent=SYS+' HQ';p.textContent='Trung tâm vận hành AI-Agent của '+ORG}if(ph)ph.textContent=TC?'Trung tâm điều hành AI Agent':'Trung tâm điều hành AI-Agent • '+ORG;
  {const o=$('org'),m=/^(Công Ty)\s+(.+)$/i.exec(ORG),d=$('desk-ten'),md=document.querySelector('.nav-chan .mode');   /* thương hiệu hai dòng và dòng tình hình ở chân thanh bên, như bản thiết kế */
    if(TC){if(o&&m&&o.textContent!==m[2]){o.textContent=m[2];o.title=ORG}}else if(o&&m&&!o.querySelector('br'))o.innerHTML=esc(m[1])+'<br>'+esc(m[2]);if(d&&d.textContent!=='AI Agent Company')d.textContent='AI Agent Company';
    if(md){let e=$('hq-on');if(!e){e=document.createElement('small');e.id='hq-on';md.insertBefore(e,md.children[1]||null)}const c=muc==='ok'?'Hệ thống ổn định':muc==='warn'?'Có việc cần để ý':'Có việc cần xử lý';if(e.textContent!==c)e.textContent=c}}}
/* tín hiệu sống trên thẻ Máy chủ (chỉ bản trực tiếp không công khai, còn kết nối): một câu theo tt, rồi câu lần gửi gần nhất.
   Máy chủ chỉ trả tình trạng và lời thường (ly_do, loi), không bao giờ trả địa chỉ; không có LIVE.tin_hieu_song thì thẻ như cũ. */
function tshThe(m){const t=LIVE.tin_hieu_song;if(!t||typeof t!=='object'||Array.isArray(t))return m;
  const B={bat:'Tín hiệu sống: bật.',tat:t.ly_do?'Tín hiệu sống: tắt ('+t.ly_do+').':'Tín hiệu sống: tắt.','chua-chay':'Tín hiệu sống: chưa chạy, cần chạy lại lính canh.',
      'gui-loi':'Tín hiệu sống: bật, chưa gửi được lần nào.','chua-biet':'Tín hiệu sống: chưa biết.'},l=t.lan_cuoi;
  if(!Object.prototype.hasOwnProperty.call(B,t.tt))return m;const dau=B[t.tt];
  const lan=l&&typeof l==='object'&&typeof l.luc==='number'?'Lần gửi gần nhất'+(l.loai==='hong'?' (báo hỏng)':'')+' '+ago(l.luc)+': '+(l.duoc?'được.':l.loi?'lỗi, '+l.loi+'.':'lỗi.'):t.tt==='bat'?'Chưa gửi lần nào.':'';
  m.s+=dau+(lan?' '+lan:'');if((t.tt==='chua-chay'||t.tt==='gui-loi')&&m.c==='ok')m.c='warn';return m}
/* lần khởi động có phục hồi gần nhất (B22) trên thẻ Máy chủ, còn trong 24 giờ: chỉ tình trạng và số đếm, không có nội dung sổ.
   Không có LIVE.phuc_hoi thì thẻ như cũ; còn sổ chưa lấy lại được hay bước nạp hỏng thì thẻ vàng. */
function phThe(m){const p=LIVE.phuc_hoi;if(!p||typeof p!=='object'||Array.isArray(p))return m;
  const moi=x=>typeof x==='number'&&LIVE.now-x<=86400,co=x=>Array.isArray(x)&&x.length>0;
  if(!moi(p.luc)){if(!moi(p.luc_bao)||!(co(p.chua_lay_lai)||co(p.lay_bak)))return m;   /* máy chủ đã chạy quá 24 giờ: chỉ báo phần lúc đang chạy */
    m.s+=' Lúc đang chạy: '+(co(p.chua_lay_lai)?'còn sổ chưa lấy lại được, xem mục Cần để ý.':'đã lấy bản dự phòng cho sổ hỏng.');
    if(co(p.chua_lay_lai)&&m.c==='ok')m.c='warn';return m}
  const chua=co(p.chua_lay_lai)||co(p.nap_loi)||p.cho_tam===false;   /* cho_tam false: không tạo được .dang-ghi */
  if(p.truoc!=='khong-sach'&&!chua&&!co(p.lay_bak))return m;
  const luc=typeof p.nhip_cuoi==='number'?' lúc '+new Date(p.nhip_cuoi*1000).toLocaleTimeString('vi-VN',{hour:'2-digit',minute:'2-digit'}):'';
  m.s+=' Lần khởi động gần nhất: '+(p.truoc==='khong-sach'?'tắt không sạch'+luc+', ':'')+(chua?'còn phần chưa lấy lại được, xem mục Cần để ý.':p.dang?'đang dọn tệp tạm.':'đã tự phục hồi.');
  if(chua&&m.c==='ok')m.c='warn';return m}
function updStats(){
  const on=ROOMS.filter(r=>r.online).length,cl=ROOMS.reduce((a,r)=>a+(r.agents||[]).filter(x=>x.active).length,0),mr=MODELS.filter(m=>m.e.st==='ready').length;
  const who={k:'Người và AI',g:on+'/'+ROOMS.length+(live?' kết nối':' trong ca'),v:on+'/'+ROOMS.length+(live?' nhân viên đang kết nối':' người trong ca'),s:(cl?cl+' trợ lý AI đang làm việc':'chưa trợ lý AI nào đang làm')+', '+mr+'/'+MODELS.length+' AI sẵn sàng',c:on?'ok':'warn'};
  let rd;
  if(live&&LIVE.cong_khai){const kc={g:'Không chia sẻ',v:'Máy chủ không chia sẻ',s:'chỉ người điều hành xem được',c:''};   /* bàn nhân viên, bản 59 */
    rd=[Object.assign({k:'Hồ sơ'},kc),Object.assign({k:'Sao lưu'},kc),who,
      connLost?{k:'Máy chủ',g:'Mất kết nối',v:'Mất kết nối',s:'đang thử nối lại',c:'bad'}:Object.assign({k:'Máy chủ'},kc)];
  }else if(live){const k=LIVE.kho,b=LIVE.backup||{},u=LIVE.update||{};
    rd=[{k:'Hồ sơ',g:k.files+' file',v:k.files+' file trong kho',s:k.today?'hôm nay thêm hoặc sửa '+k.today+' file':'hôm nay chưa có file mới',c:'ok'},
      {k:'Sao lưu',g:b.running?'Đang chạy':b.last?ago(b.last):'Chưa có',v:b.running?'Đang sao lưu':b.last?'Gần nhất '+ago(b.last):'Chưa sao lưu lần nào',s:'ổ đĩa còn trống '+fmtB(k.free),c:b.running?'ok':!b.last?'bad':LS.backup&&LS.backup.st==='ready'?'ok':'warn'},
      who,
      connLost?{k:'Máy chủ',g:'Mất kết nối',v:'Mất kết nối',s:'đang thử nối lại',c:'bad'}:
      phThe(tshThe({k:'Máy chủ',g:LIVE.guard?'Bình thường':'Thiếu lính canh',v:LIVE.guard?'Hoạt động bình thường':'Đang chạy, chưa có lính canh',s:'chạy liên tục '+dur(LIVE.now-LIVE.started)+'. ',c:LIVE.guard?'ok':'warn',
       act:u.ok&&u.behind?'Cập nhật ngay, có '+u.behind+' thay đổi mới':'Kiểm tra cập nhật'}))];
  }else{const no=sim.filedTotal-sim.backed,p=pending();
    rd=[{k:'Hồ sơ',g:sim.filedTotal+' hồ sơ',v:sim.filedTotal+' hồ sơ trong kho',s:'hôm nay thêm '+sim.filedToday+(p?', '+p+' đang bay về':''),c:'ok'},
      {k:'Sao lưu',g:sim.backed+'/'+sim.filedTotal,v:sim.backed+'/'+sim.filedTotal+' đã lên cloud',s:'lần gần nhất lúc '+sim.lastBackup,c:no>=6?'warn':'ok'},
      who,
      {k:'Máy chủ',g:'Mô phỏng',v:'Bản mô phỏng',s:'số liệu là ví dụ, không nối máy host',c:''}];
  }
  rdNow=rd;
  {const sg=$('tq-song');if(sg&&live){const t=connLost?'Mất kết nối':'Trực tiếp';if(sg.textContent!==t){sg.textContent=t;sg.classList.toggle('mat',connLost)}}}
  veHq(rd);
  const key=JSON.stringify(rd)+updBusy+sparkH;if(key===railKey)return;railKey=key;
  railEl.innerHTML=rd.map((x,i)=>'<div class="'+x.c+'" tabindex="0">'+HINH[i]+'<dt>'+x.k+'</dt><dd class="v">'+esc(x.g)+'</dd><dd class="s"><b>'+esc(x.v)+'</b>'+esc(x.s)+(i?'':sparkH)+(x.act?'<button type="button" class="lnk" data-act="update"'+(updBusy?' disabled':'')+'>'+esc(updBusy?'Đang kiểm tra…':x.act)+'</button>':'')+'</dd></div>').join('');
  /* số đo vừa đổi thì loé lên; số đứng đầu (12 file thành 13 file) thì đếm lên dần tới số mới */
  if(railCu)rd.forEach((x,i)=>{if(railCu[i]===x.g)return;const v=railEl.children[i]&&railEl.children[i].querySelector('.v');if(v)demDoi(v,railCu[i],x.g)});
  railCu=rd.map(x=>x.g);
}
let railCu=null;
function demDoi(el,cu,moi){
  el.classList.add('doi');setTimeout(()=>el.classList.remove('doi'),1500);
  const a=/^(\d+)(.*)$/.exec(cu||''),b=/^(\d+)(.*)$/.exec(moi);if(!a||!b||a[2]!==b[2]||matchMedia('(prefers-reduced-motion:reduce)').matches)return;
  const x0=+a[1],x1=+b[1],t0=performance.now(),dai=Math.min(1200,300+Math.abs(x1-x0)*60);if(x0===x1)return;
  const buoc=now=>{if(!el.isConnected)return;const k=Math.min(1,(now-t0)/dai),e=1-Math.pow(1-k,3);el.textContent=Math.round(x0+(x1-x0)*e)+b[2];if(k<1)requestAnimationFrame(buoc)};
  el.textContent=x0+b[2];requestAnimationFrame(buoc);
}
railEl.addEventListener('click',async ev=>{const b=ev.target.closest('[data-act="update"]');if(!b||updBusy)return;updBusy=true;updStats();await hostAct({do:'update'},'brain');updBusy=false;updStats()});
function updUI(){
  const t=hhmm(),ds=dateStr();if(clock.textContent!==t){clock.textContent=t;clock.classList.remove('doi');void clock.offsetWidth;clock.classList.add('doi')}if(dateEl.textContent!==ds)dateEl.textContent=ds;
  if(!live&&!sliding){const v=String(Math.floor(sim.min/5)*5);if(timeIn.value!==v)timeIn.value=v;if(timeOut.textContent!==t)timeOut.textContent=t}
  MODELS.forEach(m=>{const k=m.auth+'|'+m.sessions.map(x=>x.id+x.activity+x.status+(x.pr||'')).join(',');if(k!==m.key){m.key=k;refreshModel(m)}});
  {const mc=MODELS.filter(m=>m.e.st==='ready').length+'/'+MODELS.length+' sẵn sàng'+(MODELS.some(m=>m.busy)?', '+MODELS.reduce((a,m)=>a+m.busy,0)+' việc đang làm':''),el=$('models-count');if(el.textContent!==mc)el.textContent=mc}
  let on=0;
  ROOMS.forEach(r=>{if(r.online)on++;if(!r.star)return;const w=waitAt(r);
    if(!live)actText[r.id]=netDown>0?'Mất mạng, '+w+' hồ sơ dồn lại':r.online?(r.owner?'Máy đang mở':'Đang làm việc')+', hôm nay gửi '+r.today+' hồ sơ':r.owner?'Máy tắt':'Vắng, bàn tắt đèn';
    const na=(r.agents||[]).filter(a=>a.active).length;syncOrbs(r,na);
    const want=r.tag+(na?' · '+na+' Claude':'')+(w?' · '+w+' chờ':'');if(r.star.label.userData.text!==want)r.star.label.userData.set(want)});
  const rc=ROOMS.length+' người, '+on+(live?' đang kết nối':' đang trong ca');if(roomsCount.textContent!==rc)roomsCount.textContent=rc;
  if(!live){actText.kho=sim.filedTotal+' hồ sơ, hôm nay thêm '+sim.filedToday;actText.cloud='Đã nhận '+sim.backed+'/'+sim.filedTotal+' hồ sơ, gần nhất '+sim.lastBackup}
  ENT.forEach(e=>{const el=rosterAct[e.id];if(!el)return;const s=actOf(e.id);if(el.textContent!==s){el.textContent=s;rosterBtn[e.id].setAttribute('aria-label',E[e.id].name+': '+s)}});
  const ca=$('card-act');if(ca){const s=actOf(selected);if(ca.textContent!==s)ca.textContent=s}
  drawHolo(Math.floor(sim.min/60));
  {const kt=live&&LIVE.cong_khai?'Kho hồ sơ':live?'Kho hồ sơ · '+LIVE.kho.files+' file':'Kho hồ sơ · '+sim.filedTotal+' hồ sơ',kl=STAR.kho.label;if(kl.userData.text!==kt)kl.userData.set(kt);
   if(!live){const ct='Cloud · '+sim.backed+'/'+sim.filedTotal,cl=STAR.cloud.label;if(cl.userData.text!==ct)cl.userData.set(ct)}}
  updStats();updOps();veTrang();
}

/* ================= bảng điều hành: điều cần để ý và việc đã giao ================= */
const quickVai=$('quick-vai'),watchEl=$('watch'),quickWho=$('quick-who'),lenhIn=$('lenh-in'),lenhErr=$('lenh-err'),veSeen=new Set();let veFirst=true;
let opsKey='',whoKey='',opsW=[],opsT=[];const SEV={cao:'Cần làm ngay',vua:'Nên xem',thap:'Ghi nhận'};
/* mô phỏng tự rút ra điều cần để ý từ trạng thái của nó; bản trực tiếp nhận danh sách từ máy chủ */
function demoWatch(){
  const W=[],cho=ROOMS.reduce((a,r)=>a+(r.wait||0),0),no=sim.filedTotal-sim.backed;
  if(netDown>0)W.push({muc:'cao',ma:'mat-mang',text:'Mất mạng: '+cho+' hồ sơ đang dồn lại ở các bàn.',goi_y:'Có mạng lại thì chúng tự đổ về kho hồ sơ.'});
  if(no>=6)W.push({muc:'vua',ma:'chua-sao-luu',text:no+' hồ sơ mới chưa được sao lưu.',goi_y:'',nut:'Sao lưu ngay',run:()=>doAction('backup')});
  ROOMS.forEach(r=>{if(!r.online&&r.inbox)W.push({muc:'vua',ma:'viec-cho-'+r.id,text:r.staff+' có '+r.inbox+' việc chờ trong hộp thư nhưng chưa vào ca.',goi_y:'Claude của '+r.staff+' sẽ nhận khi máy bật.',sel:r.id})});
  if(readQ.length>=6)W.push({muc:'thap',ma:'doc-cham',text:'Toà Điều hành còn '+readQ.length+' hồ sơ chưa đọc.',goi_y:''});
  return W;
}
let watchOpen=false;
function renderOps(W,T){
  const key=JSON.stringify([W.map(w=>w.ma+w.text),T.map(t=>t.id+t.state+t.agent+(t.ket_qua||'').length),live?Math.floor(Date.now()/60000):0]);
  if(key===opsKey)return;opsKey=key;opsW=W;opsT=T;
  const nang=W.filter(w=>w.muc==='cao').length;
  $('watch-count').textContent=nang?nang+' cần làm ngay':'';
  {const n=W.filter(w=>w.muc==='cao'||w.muc==='vua').length,a=$('attn');a.hidden=!n;a.className='attn'+(nang?' cao':'');a.textContent=n+' việc cần để ý'}
  /* việc nặng và vừa hiện đủ; ghi chú nhẹ gập lại thành một dòng, ai cần mới mở */
  /* ô nhập dài (trả lời góp ý, điều lệ soạn sẵn) thành ô nhiều dòng chiếm cả bề ngang */
  const one=(w,i)=>{const nut=(w.do&&live)||w.run?w.nut:w.kh?'Xem kế hoạch':w.ai&&ownerOf[w.ai]?'Xem bàn '+w.ai:w.sel?'Xem':'',dai=(w.nhap_dai||30)>60,gt=esc(opsNhap[w.ma]!=null?opsNhap[w.ma]:w.nhap);
    return'<li class="'+esc(w.muc)+'"><p><b class="sev">'+(SEV[w.muc]||SEV.thap)+'</b>'+esc(w.text)+(w.goi_y?'<span class="g">'+esc(w.goi_y)+'</span>':'')+'</p>'+(w.nhap!=null&&live?'<label class="nhap'+(dai?' dai':'')+'"><span>'+esc(w.nhap_ten||'Tên nhân viên')+'</span>'+(dai?'<textarea data-nhap="'+esc(w.ma)+'" maxlength="'+w.nhap_dai+'" rows="3">'+gt+'</textarea>':'<input data-nhap="'+esc(w.ma)+'" maxlength="'+(w.nhap_dai||30)+'" value="'+gt+'">')+'</label>':'')+(nut?'<button type="button" class="btn" data-w="'+i+'">'+esc(nut)+'</button>':'')+'</li>'};
  const chinh=W.map((w,i)=>w.muc==='thap'?'':one(w,i)).join(''),nhe=W.map((w,i)=>w.muc==='thap'?one(w,i):'').join(''),soNhe=W.filter(w=>w.muc==='thap').length;
  watchEl.innerHTML=(chinh||'<li class="ok"><p><b class="sev">Ổn</b>Không có gì cần xử lý.</p></li>')
    +(soNhe?'<li class="more"><details'+(watchOpen?' open':'')+'><summary>'+soNhe+' ghi chú khác</summary><ul class="watch">'+nhe+'</ul></details></li>':'');
  {const d=watchEl.querySelector('.more details');if(d)d.addEventListener('toggle',()=>{watchOpen=d.open})}
  /* mỗi phiếu là một dòng trong ga của nó. Phiếu mới thì rơi vào chỗ; phiếu đổi ga thì trượt từ chỗ cũ sang chỗ mới và loé một vòng màu của ga */
  const mauCua=ten=>{const r=ownerOf[ten];return r?hex(r.e.col):''};
  const the=t=>{const luc=live?(t.state==='xong'?'xong '+ago(t.updated):'giao '+ago(t.created)):(t.state==='xong'?'xong lúc ':'giao lúc ')+t.at,st=t.state==='dang-lam'?'lam':t.state==='xong'?'xong':'cho',c=mauCua(t.staff),ai=t.agent?' ('+t.agent+')':'';
    return'<li data-pv="'+esc(t.id)+'"><button type="button" class="pv '+st+'" data-s="'+esc(t.staff)+'" title="Xem bàn của '+esc(t.staff)+'"><i class="nguoi" aria-hidden="true"'+(c?' style="--c:'+c+'"':'')+'>'+esc(String(t.staff||'?').charAt(0).toUpperCase())+'</i><span class="nd"><span class="tt">'+esc(t.title)+'</span><span class="tm">'
      +esc(st==='cho'?'Chờ '+t.staff+' nhận, '+luc:st==='lam'?t.staff+ai+' đang làm, '+luc:t.staff+ai+', '+luc)+'</span>'+(t.ket_qua?'<span class="tk">'+esc(short(t.ket_qua,120))+'</span>':'')+'</span></button>'+hienKhoi(t.hien,'v'+t.id)+(live&&st==='xong'?laiKhoi(t):'')+'</li>'};
  const bd=$('board');let dangLam=0;
  const dg=document.activeElement,dgMa=dg&&dg.dataset&&bd.contains(dg)?dg.dataset.laiChu:'',dgCho=dgMa?[dg.selectionStart,dg.selectionEnd]:null;   /* đang gõ góp ý thì vẽ lại không làm mất chỗ gõ */
  truotPhieu(bd,()=>{
    [['cho','t-cho','n-cho','Chưa có việc nào chờ.'],['dang-lam','t-lam','n-lam','Chưa ai đang làm.'],['xong','t-xong','n-xong','Việc xong sẽ về đây, kèm kết quả.']].forEach(c=>{
      const ds=T.filter(t=>t.state===c[0]),ul=$(c[1]),nb=$(c[2]);if(c[0]==='xong')ds.reverse();if(c[0]==='dang-lam')dangLam=ds.length;ul.parentNode.classList.toggle('co',ds.length>0);
      if(nb.textContent!==String(ds.length)){nb.textContent=ds.length;if(!veFirst){nb.classList.remove('nay');void nb.offsetWidth;nb.classList.add('nay')}}
      ul.innerHTML=ds.length?ds.slice(0,30).map(the).join(''):'<li class="none">'+c[3]+'</li>';
      if(c[0]==='xong'){const b=$('xong-them'),du=Math.min(ds.length,30)-4,an=du<=0;if(b.hidden!==an)b.hidden=an;if(!an)b.textContent=ul.classList.contains('het')?'Thu gọn':'Xem thêm '+du+' việc đã xong'}});
    bd.classList.toggle('chay',dangLam>0);bd.style.setProperty('--dai',Math.max(120,bd.offsetHeight-120)+'px')},veFirst);
  if(dgMa){const o=bd.querySelector('[data-lai-chu="'+dgMa+'"]');if(o){o.focus();try{o.setSelectionRange(dgCho[0],dgCho[1])}catch(e){}}}
  T.forEach(t=>veSeen.add(t.id+t.state));veFirst=false;
  $('tasks-count').textContent=T.length?'':'Chưa có phiếu nào. Viết việc ở trên rồi bấm giao.';
}
$('ops').addEventListener('click',ev=>{
  const b=ev.target.closest('button');if(!b)return;
  if(b.dataset.w!=null){const w=opsW[+b.dataset.w];if(!w)return;
    if(w.do&&live){b.disabled=true;const inp=watchEl.querySelector('[data-nhap="'+w.ma+'"]');hostAct(inp?Object.assign({},w.do,{ten:inp.value.trim()}):w.do,'brain').then(()=>{opsKey=''})}else if(w.run)w.run();else if(w.kh)setCmd('kh');else{const id=w.sel||(ownerOf[w.ai]&&ownerOf[w.ai].id);if(id){stopTour();select(id,true)}}}
});
/* phiếu việc trên đường việc: bấm vào thì bay tới bàn của người nhận */
$('xong-them').addEventListener('click',()=>{$('t-xong').classList.toggle('het');opsKey='';renderOps(opsW,opsT)});
$('board').addEventListener('click',ev=>{const g=ev.target.closest('[data-lai-gui]');
  if(g){const id=g.dataset.laiGui,chu=(laiChu[id]||'').trim();if(chu.length<8){toast('Viết rõ chỗ nào chưa đạt, ít nhất 8 ký tự.',true);return}
    g.disabled=true;hostAct({do:'task_lai',staff:g.dataset.nv,id,gop_y:chu},(ownerOf[g.dataset.nv]||{}).id||'brain').then(j=>{if(!j.error){delete laiChu[id];laiMo.delete(id);knKey=''}opsKey='';renderOps(opsW,opsT)});return}
  const b=ev.target.closest('[data-s]');if(!b)return;const r=ownerOf[b.dataset.s];if(r){stopTour();select(r.id,true)}});
/* một tờ phiếu, ba cách gửi: giao cho một người, để đầu não chia việc, hoặc chỉ hỏi */
function lenhLoi(t){lenhErr.textContent=t;lenhErr.hidden=false;lenhIn.focus()}
/* vẽ lại một danh sách phiếu: phiếu mới thì rơi vào chỗ; phiếu đổi chỗ thì trượt từ chỗ cũ sang chỗ mới, đổi ga thì loé một vòng màu của ga */
function truotPhieu(goc,veLai,dau){
  const dong=!dau&&window.gsap&&!document.hidden&&!matchMedia('(prefers-reduced-motion:reduce)').matches,cu={};
  if(dong)goc.querySelectorAll('li[data-pv]').forEach(li=>{if(li.offsetParent){const r=li.getBoundingClientRect();cu[li.dataset.pv]=[r.left,r.top,li.parentNode.id]}});
  veLai();
  if(dong)goc.querySelectorAll('li[data-pv]').forEach(li=>{if(!li.offsetParent)return;const o=cu[li.dataset.pv],r=li.getBoundingClientRect();
    if(!o){gsap.from(li,{y:-24,opacity:0,scale:.95,duration:.65,ease:'back.out(1.7)',clearProps:'all'});return}
    const dx=o[0]-r.left,dy=o[1]-r.top;if(Math.abs(dx)<2&&Math.abs(dy)<2)return;const doiGa=o[2]!==li.parentNode.id;
    gsap.fromTo(li,{x:dx,y:dy,position:'relative',zIndex:3},{x:0,y:0,duration:doiGa?.85:.5,ease:doiGa?'expo.out':'power3.out',clearProps:'all'});
    if(doiGa){const p=li.firstChild;p.classList.remove('pv-vua');void p.offsetWidth;p.classList.add('pv-vua')}});
}
function lenhXong(dich){const chu=lenhIn.value.trim();lenhIn.value='';lenhIn.style.height='';lenhErr.hidden=true;bayPhieu(chu,dich||'brain')}
/* giao xong một việc: tia lửa bắn ra ở nút bấm, tấm phiếu bay theo đường vồng tới đúng phòng hay đúng bàn trong văn phòng 3D, tới nơi thì loang một vòng sáng */
const tmpB=V(0,0,0);
function diemTren(id){   /* chỗ của một phòng hay một bàn trên màn hình; không thấy văn phòng thì trả về rỗng */
  if(!ready3d||!STAR[id])return null;const r=canvas.getBoundingClientRect();if(r.width<240||r.bottom<120||r.top>innerHeight-120)return null;
  entPos(id,tmpB);tmpB.y=2.4;tmpB.project(cam);if(tmpB.z>1)return null;
  const x=r.left+(tmpB.x+1)/2*r.width,y=r.top+(1-tmpB.y)/2*r.height;return x<r.left+8||x>r.right-8||y<r.top+8||y>r.bottom-8?null:{x,y}}
/* nút ga đầu của đường việc trên trang Giao việc: việc qua quản lý thì ga kế hoạch, còn lại ga Chờ nhận. Chỉ hỏi thì không bay */
function diemGa(){if(lenhKieu==='hoi'||lenhKieu==='tl')return null;const n=lenhKieu==='kh'&&!$('lon').hidden?$('lon').querySelector('.nut'):$('n-cho');if(!n||!n.offsetParent)return null;
  const r=n.getBoundingClientRect();return r.bottom<0||r.top>innerHeight?null:{n,d:{x:r.left+r.width/2,y:r.top+r.height/2}}}
function tiaLua(x,y){
  for(let i=0;i<14;i++){const e=document.createElement('i');e.className='tia';document.body.appendChild(e);
    const a=-PI/2+rnd(-1.25,1.25),v=rnd(90,230),vx=Math.cos(a)*v,vy=Math.sin(a)*v,o={t:0};
    gsap.to(o,{t:1,duration:rnd(.45,.8),ease:'power1.out',onUpdate(){const t=o.t;gsap.set(e,{x:x+vx*t,y:y+vy*t+190*t*t,rotation:Math.atan2(vy+380*t,vx)*180/PI,opacity:1-t*t,scaleX:1-.5*t})},onComplete(){e.remove()}})}}
function vongLan(x,y){for(let i=0;i<2;i++){const e=document.createElement('i');e.className='gon';document.body.appendChild(e);gsap.fromTo(e,{x,y,scale:.15,opacity:.95},{scale:1,opacity:0,duration:.9,delay:i*.16,ease:'power2.out',onComplete(){e.remove()}})}}
/* một tấm phiếu bay theo đường vồng từ a tới b, để lại vệt sáng. nho: bay vào văn phòng thì nhỏ dần, bay ra thì lớn dần */
function bayGiua(a,b,chu,nho,xong){
  const p=document.createElement('div');p.className='bay';p.innerHTML='<i></i><span></span>';p.lastChild.textContent=short(chu,36);document.body.appendChild(p);
  const cx=(a.x+b.x)/2,cy=Math.min(a.y,b.y)-Math.max(110,Math.abs(a.x-b.x)*.2),tt={t:0},s0=nho?1:.3,s1=nho?.3:1;let dem=0;
  gsap.set(p,{x:a.x-12,y:a.y-17,transformOrigin:'12px 50%',opacity:0,scale:s0*.9});
  gsap.timeline()
    .to(p,{opacity:1,scale:s0,duration:.22,ease:'back.out(2)'})
    .to(tt,{t:1,duration:1,ease:'power2.inOut',onUpdate(){const t=tt.t,u=1-t,x=u*u*a.x+2*u*t*cx+t*t*b.x,y=u*u*a.y+2*u*t*cy+t*t*b.y;gsap.set(p,{x:x-12,y:y-17,scale:s0+(s1-s0)*t});
      if(++dem%3===0&&t>.08&&t<.95){const v=document.createElement('i');v.className='vet';document.body.appendChild(v);gsap.fromTo(v,{x,y,opacity:.8,scale:.5+.5*(s0+(s1-s0)*t)},{opacity:0,scale:.1,duration:.55,ease:'power1.out',onComplete(){v.remove()}})}}},'+=.12')
    .to(p,{opacity:0,duration:.16},'-=.14')
    .add(()=>{p.remove();if(xong)xong()});
}
function bayPhieu(chu,id){
  if(!window.gsap||matchMedia('(prefers-reduced-motion:reduce)').matches){flare(id,1.6);return}
  const nut=$('kh-btn').getBoundingClientRect();tiaLua(nut.left+nut.width/2,nut.top+6);
  const ga=diemTren(id)?null:diemGa(),d=diemTren(id)||(ga&&ga.d);if(!d){flare(id,1.6);return}
  const o=lenhIn.getBoundingClientRect();bayGiua({x:o.left+28,y:o.top+22},d,chu,true,()=>{vongLan(d.x,d.y);flare(id,1.8);if(ga){ga.n.classList.remove('nay');void ga.n.offsetWidth;ga.n.classList.add('nay')}});
}
/* ba cách gửi một việc: để quản lý chia, giao thẳng một người, hoặc chỉ hỏi. Chọn cách nào thì lời giải thích và chữ trên nút đổi theo */
const KIEU={kh:['Giao cho quản lý','Quản lý chia việc, chọn người, duyệt theo điều lệ và soát kết quả. Việc ngoài điều lệ mới chuyển lên người điều hành.'],
  giao:['Giao việc','Một người làm trọn việc này. Chọn người, và chọn vai nếu chỉ trợ lý giữ vai đó được nhận.'],
  hoi:['Hỏi hệ thống','Hỏi về máy chủ, đồng bộ, sao lưu, tiến độ, báo cáo. Toà Điều hành trả lời ngay bên dưới, không đọc tài liệu công việc.'],
  tl:['Hỏi tài liệu Drive','Trả lời từ tài liệu Google Drive máy chủ đã kéo về, có nguồn từng câu. Không có bằng chứng thì báo chưa đủ dữ liệu.']};
let lenhKieu='kh';
function tenNut(){const r=R[quickWho.value];$('lenh-nut').textContent=lenhKieu==='giao'&&r?'Giao cho '+r.staff:KIEU[lenhKieu][0]}
function datKieu(k){if(!KIEU[k])return;lenhKieu=k;const r=$('lenh-kieu').querySelector('input[value="'+k+'"]');if(r&&!r.checked)r.checked=true;
  const c=$('lenh-chon'),an=k!=='giao';if(c.hidden!==an)c.hidden=an;$('lenh-giai').textContent=KIEU[k][1];tenNut()}
$('lenh-kieu').addEventListener('change',ev=>{if(ev.target.name==='kieu')datKieu(ev.target.value)});
/* duyệt một kế hoạch cũng bắn tia lửa ở nút, như lúc giao việc */
$('kh-ds').addEventListener('click',ev=>{const b=ev.target.closest('[data-ok]');if(b&&window.gsap&&!matchMedia('(prefers-reduced-motion:reduce)').matches){const r=b.getBoundingClientRect();tiaLua(r.left+r.width/2,r.top+4)}});
quickWho.addEventListener('change',tenNut);
async function guiLenh(kieu){
  const t=lenhIn.value.trim();
  if(kieu==='giao'){const r=R[quickWho.value];
    if(!r)return lenhLoi('Chưa có ai để giao việc.');
    if(t.length<8)return lenhLoi('Viết rõ việc cần giao, ít nhất 8 ký tự.');
    if(t.length>600)return lenhLoi('Việc giao cho một người dài tối đa 600 ký tự. Việc dài hơn thì bấm “Giao cho quản lý”.');
    lenhXong(r.id);giveStaff(r,t,quickVai.value)}
  else if(kieu==='kh'){
    if(t.length<15)return lenhLoi('Viết rõ mục tiêu, ít nhất 15 ký tự: cần làm gì, cho ai, hạn khi nào.');
    if(!live){lenhXong('brain');demoLap(t);return}
    const btn=$('kh-btn');btn.disabled=true;const j=await hostAct({do:'plan',muc_tieu:t},'brain');btn.disabled=false;
    if(!j.error){lenhXong('brain');LIVE.ke_hoach=[{id:j.id,muc_tieu:t,tt:'dang-lap',ghi_chu:'',buoc:[],loi:[],canh_bao:[]}].concat(LIVE.ke_hoach||[]);renderKh(true);setCmd('kh')}}
  else{
    if(!t)return lenhLoi('Viết câu hỏi trước khi gửi.');
    if(t.length>300)return lenhLoi('Câu hỏi dài tối đa 300 ký tự.');
    if(asking)return lenhLoi('Toà Điều hành đang trả lời câu trước, chờ một chút.');
    lenhXong('brain');askBrain(t,kieu==='tl'?'tai-lieu':'he-thong')}
}
$('lenh').addEventListener('submit',ev=>{ev.preventDefault();guiLenh(lenhKieu)});
lenhIn.addEventListener('input',()=>{lenhErr.hidden=true;lenhIn.style.height='auto';lenhIn.style.height=Math.min(lenhIn.scrollHeight,260)+'px'});
lenhIn.addEventListener('keydown',ev=>{if(ev.key==='Enter'&&(ev.ctrlKey||ev.metaKey)){ev.preventDefault();guiLenh(lenhKieu)}});
function updOps(){
  /* vai công ty soạn sẵn: chọn một vai thì chỉ tác nhân giữ vai đó nhận việc */
  {const vs=live?(LIVE.vai||[]):[],kv=vs.map(v=>v.name).join('|');if(kv!==quickVai.dataset.k){quickVai.dataset.k=kv;const cu=quickVai.value;
    quickVai.innerHTML='<option value="">Vai: bất kỳ</option>'+vs.map(v=>'<option value="'+esc(v.name)+'" title="'+esc(v.desc+' Kỹ năng: '+v.skills.join(', '))+'">Vai: '+esc(v.name)+'</option>').join('');quickVai.value=cu;quickVai.hidden=!vs.length}}
  const k=ROOMS.map(r=>r.staff).join('|');if(k!==whoKey){whoKey=k;const v=quickWho.value;quickWho.innerHTML=ROOMS.map(r=>'<option value="'+r.id+'">'+esc(r.staff)+'</option>').join('');if(R[v])quickWho.value=v;tenNut()}
  renderOps(live?(LIVE.watch||[]):demoWatch(),live?(LIVE.tasks||[]):DEMO_T);
  renderKh();
  renderQl();renderKn();renderTk();
  renderLich();
  renderTl();
  renderAiTl();
  renderSl();
  renderDh();
  renderAg();
}

