/* ================= man/tin-nhan.js: Tin nhắn giữa các Bàn Việc (B73) =================
   Mọi tin đi qua công ty, bàn không nói thẳng với bàn. Trang chỉ gọi cổng tin-nhan của Bàn Việc trên máy này (HM.api.tin):
   {loai: tin_ds|tin_gui|tin_doc|bo, d} -> {ds (bản công ty gửi lần cuối: nguoi, hoi), cho (tin đang gửi), hong (tin bị từ chối kèm lý do), kenh}.
   /api/state `tram.tin` = {chua, moi: {so, tu, hoi}}: chấm số trên nút Thêm và dòng báo "vừa nhắn tin" ở mọi màn; không có chữ của tin.
   Chỉ chữ: chữ của tin luôn qua HM.esc, không thành đường bấm. Đổi cuộc trò chuyện không dựng lại màn (không chớp): chỉ thay địa chỉ
   bằng history.replaceState. Ô gõ nằm trong khối riêng (#tn-chan) nên lượt hỏi lại 3 giây một lần không đụng chữ đang gõ. */
const TE=HM.esc,TP=n=>String(n).padStart(2,'0');
const TN={x:null,mo:'',nhap:{},doc:{},tam:[],hen:0,day:false,goc:null};
const tGio=s=>{const d=new Date(s*1000);return TP(d.getHours())+':'+TP(d.getMinutes())};
const tNgay=s=>{const d=new Date(s*1000),n=new Date(),k=x=>new Date(x.getFullYear(),x.getMonth(),x.getDate()).getTime(),c=Math.round((k(n)-k(d))/864e5);
  return c===0?'Hôm nay':c===1?'Hôm qua':TP(d.getDate())+'/'+TP(d.getMonth()+1)+(d.getFullYear()!==n.getFullYear()?'/'+d.getFullYear():'')};
const tLuc=s=>tNgay(s)==='Hôm nay'?tGio(s):tNgay(s);
const tChua=(h,ten)=>h?h.tin.filter(t=>t.tu!==ten&&t.so>h.doc).length:0;
/* tên một việc bàn này đang thấy (để mở luồng tin của việc chưa có tin nào) */
function tTenViec(ma,t){const g=(t&&t.giao)||{},d=g.ds||{},v=['cua_toi','cung_lam','da_giao','theo_doi'].map(k=>d[k]||[]).flat().concat((g.ql||{}).viec||[]).find(x=>x.ma===ma);
  return v?(v.tieu_de||v.ten||String(v.noi_dung||'').split('\n')[0].slice(0,80)||'Việc được giao'):'Việc được giao'}
/* các dòng của danh sách: người (ai vừa nhắn lên đầu, người chưa có Bàn Việc xuống cuối), luồng theo việc, thông báo chung */
function tDong(x,t){const ds=x.ds,H=m=>ds.hoi.find(h=>h.ma===m),cuoi=r=>r.h&&r.h.tin.length?r.h.tin[r.h.tin.length-1].so:0;
  const ng=ds.nguoi.filter(p=>p.ten!==ds.ten).map(p=>({ma:'n:'+p.ten,loai:'n',ten:p.ten,p,h:H('n:'+p.ten)})).sort((a,b)=>cuoi(b)-cuoi(a)||b.p.co_ban-a.p.co_ban||a.ten.localeCompare(b.ten,'vi'));
  const viec=ds.hoi.filter(h=>h.loai==='v').map(h=>({ma:h.ma,loai:'v',ten:h.ten||'Việc được giao',h}));
  if(TN.mo.slice(0,2)==='v:'&&!viec.some(r=>r.ma===TN.mo))viec.unshift({ma:TN.mo,loai:'v',ten:tTenViec(TN.mo.slice(2),t),h:null});
  return{ng,viec,chung:H('c')||ds.cao_nhat?[{ma:'c',loai:'c',ten:'Thông báo chung',h:H('c')}]:[]}}
function tHang(r,ds){const h=r.h,c=h&&h.tin[h.tin.length-1],chua=tChua(h,ds.ten),p=r.p;
  const vai=r.loai==='n'?(p.vai_tro?p.vai_tro+' · ':'')+(!p.co_ban?'Chưa có Bàn Việc':p.mo?'Đang mở':'Đang tắt'):r.loai==='v'?'Nhắn theo việc':'Cả công ty đọc được';
  return'<li><button type="button" class="m-tn-dong'+(r.loai==='n'&&!p.co_ban?' chua':'')+'" data-lam="tn-mo" data-ma="'+TE(r.ma)+'" data-khoa="tn:'+TE(r.ma)+'"'+(r.ma===TN.mo?' aria-current="true"':'')+'>'
    +'<i class="m-tn-cham '+(r.loai==='n'?(p.co_ban?(p.mo?'mo':'tat'):'chua'):'nhom')+'" aria-hidden="true"></i>'
    +'<span class="m-tn-giua"><b>'+TE(r.ten)+'</b><small class="m-tn-vai">'+TE(vai)+'</small>'+(c?'<small class="m-tn-xt">'+TE((c.tu===ds.ten?'Bạn: ':'')+HM.ngan(c.chu.replace(/\s+/g,' '),48))+'</small>':'')+'</span>'
    +'<span class="m-tn-phai">'+(c?'<small>'+tLuc(c.luc)+'</small>':'')+(chua?'<b class="m-tn-dem">'+(chua>99?'99+':chua)+'</b><span class="vh"> tin chưa đọc</span>':'')+'</span></button></li>'}
/* dòng trạng thái của tin cuối mình gửi: Đã gửi, rồi Đã xem (luồng nhiều người thì kèm tên người đã xem) */
function tDaXem(h,so){if(h.loai==='n')return h.xem>=so?'Đã xem':'Đã gửi';
  const ai=Object.keys(h.xem||{}).filter(k=>h.xem[k]>=so);return!ai.length?'Đã gửi':'Đã xem: '+ai.slice(0,3).join(', ')+(ai.length>3?' và '+(ai.length-3)+' người khác':'')}
function tBong(t,o){return'<li class="m-tn-b'+(o.toi?' toi':'')+(o.lop?' '+o.lop:'')+'">'+(o.ai?'<b class="m-tn-ai">'+TE(t.tu)+'</b>':'')
  +'<p class="m-tn-chu">'+TE(t.chu)+'</p>'+(Array.isArray(t.den)&&t.den.length?'<small class="m-tn-duoi">Gửi riêng: '+TE(t.den.join(', '))+'</small>':'')
  +'<small class="m-tn-duoi"><span>'+tGio(t.luc)+'</span>'+(o.tt?'<span class="m-tn-tt">'+TE(o.tt)+'</span>':'')+'</small>'
  +(o.lop==='hong'?'<span class="bv-hang"><button type="button" class="dna-nut" data-lam="tn-lai" data-id="'+TE(t.id)+'">Sửa rồi gửi lại</button><button type="button" class="dna-nut" data-lam="tn-bo" data-id="'+TE(t.id)+'">Bỏ tin này</button></span>':'')+'</li>'}
function tTin(r,x){const ds=x.ds,h=r.h,tin=h?h.tin:[],da=new Set(tin.map(t=>t.id)),ra=[];let ngay='',cuoiToi=0;
  tin.forEach(t=>{if(t.tu===ds.ten)cuoiToi=t.so});
  tin.forEach(t=>{const n=tNgay(t.luc),toi=t.tu===ds.ten;if(n!==ngay){ngay=n;ra.push('<li class="m-tn-ngay">'+n+'</li>')}
    ra.push(tBong(t,{toi,ai:!toi&&r.loai!=='n',tt:toi&&t.so===cuoiToi?tDaXem(h,t.so):''}))});
  const cho=(x.cho||[]).concat(TN.tam.filter(c=>!(x.cho||[]).some(y=>y.id===c.id)&&!(x.hong||[]).some(y=>y.id===c.id))).filter(c=>c.hoi===r.ma&&!da.has(c.id));
  cho.forEach(c=>ra.push(tBong({tu:ds.ten,chu:c.chu,luc:c.luc,id:c.id},{toi:true,lop:'cho',tt:Date.now()/1000-c.luc>60?'Chưa gửi được. Máy đang chờ nối với công ty, nối được là tự gửi.':'Đang gửi…'})));
  (x.hong||[]).filter(c=>c.hoi===r.ma).forEach(c=>ra.push(tBong({tu:ds.ten,chu:c.chu,luc:c.luc,id:c.id},{toi:true,lop:'hong',tt:'Chưa gửi được: '+c.loi})));
  return ra.join('')||'<li class="m-tn-chon">Chưa có tin nào.'+(r.loai==='n'&&!r.p.co_ban||r.loai==='c'&&!ds.cao_nhat?'':' Gõ ở ô bên dưới để bắt đầu.')+'</li>'}
function tDau(r){const p=r.p;
  const phu=r.loai==='n'?(!p.co_ban?'Chưa có Bàn Việc':(p.mo?'Đang mở Bàn Việc.':'Bàn Việc đang tắt, tin tới khi họ mở lại.')+' Chỉ bạn và '+p.ten+' đọc được.')
    :r.loai==='v'?'Nhắn theo việc. Người giao, người làm và người quyền cao nhất đọc được.':'Cả công ty đọc được. Chỉ người quyền cao nhất gửi.';
  return'<div class="m-tn-dau"><button type="button" class="dna-nut m-tn-ve" data-lam="tn-ve">Danh sách</button><span><h2 id="tn-ten" tabindex="-1">'+TE(r.ten)+'</h2><small>'+TE(phu)+'</small></span></div>'}
function tChan(r,ds){
  if(r.loai==='n'&&!r.p.co_ban)return'<p class="m-tn-khong" id="tn-khong"><b>'+TE(r.ten)+' chưa cài Bàn Việc</b> nên chưa nhận tin nhắn được. Nhờ người điều hành cài Bàn Việc cho máy của họ. Cài xong, bạn nhắn được ngay ở đây.</p>';
  if(r.loai==='c'&&!ds.cao_nhat)return'<p class="m-tn-khong" id="tn-khong">Chỉ người quyền cao nhất gửi được thông báo chung. Bạn đọc ở đây.</p>';
  return'<form class="m-tn-go" id="tn-go"><label class="vh" for="tn-o">Tin nhắn'+(r.loai==='n'?' cho '+TE(r.ten):'')+'</label>'
    +'<textarea class="bv-o" id="tn-o" rows="1" maxlength="'+(ds.chu_dai||1000)+'" placeholder="'+TE(r.loai==='n'?'Nhắn cho '+r.ten:r.loai==='v'?'Nhắn về việc này':'Viết thông báo cho cả công ty')+'"></textarea>'
    +'<button type="submit" class="dna-nut hm-nut-chinh" id="tn-gui">Gửi</button><small class="m-tn-meo" id="tn-meo">Enter để gửi, Shift + Enter để xuống dòng. Chỉ gửi chữ.</small></form>'}
function tVe(){const goc=TN.goc,x=TN.x;if(!goc||!goc.isConnected)return;const ds=x&&x.ds,t=HM.api.ban();
  HM.dat(goc.querySelector('#tn-tat'),!x?'<p class="bv-phu">Đang mở tin nhắn…</p>':!ds?'<p class="bv-canh">Đang lấy tin nhắn từ công ty… Lâu quá thì kiểm tra máy có Internet, rồi báo người điều hành.</p>'
    :!ds.ten?'<p class="bv-canh">Bàn này chưa có trong sơ đồ người nên chưa nhắn tin được. Nhờ người điều hành thêm.</p>':!ds.bat?'<p class="bv-canh">Công ty chưa có hai người cài Bàn Việc nên chưa nhắn cho ai được.</p>':'');
  const than=goc.querySelector('#tn');than.hidden=!ds||!ds.ten;if(than.hidden)return;
  const d=tDong(x,t),tat=d.ng.concat(d.viec,d.chung),r=tat.find(y=>y.ma===TN.mo),K=(ten,ds2)=>ds2.length?'<h2 class="dna-nhan">'+ten+'</h2><ul>'+ds2.map(y=>tHang(y,ds)).join('')+'</ul>':'';
  than.classList.toggle('co-hoi',!!r);
  HM.dat(goc.querySelector('#tn-ds'),K('Người',d.ng)+K('Theo việc',d.viec)+K('Cả công ty',d.chung));
  HM.dat(goc.querySelector('#tn-dau'),r?tDau(r):'');
  const o0=goc.querySelector('#tn-tin'),day=TN.day||o0.scrollHeight-o0.scrollTop-o0.clientHeight<80;TN.day=false;
  const doi=HM.dat(o0,r?tTin(r,x):'<li class="m-tn-chon">Chọn một người ở danh sách để nhắn tin.</li>')!==false;
  if(HM.dat(goc.querySelector('#tn-chan'),r?tChan(r,ds):'')!==false){const o=goc.querySelector('#tn-o');if(o){o.value=TN.nhap[TN.mo]||'';tCao(o)}}
  if(doi&&day)o0.scrollTop=o0.scrollHeight;      /* cuộn sau khi ô gõ đã vào chỗ: ô gõ làm khung tin thấp lại */
  /* đang nhìn cuộc trò chuyện này thì báo đã xem tới tin mới nhất của người khác (một lần cho mỗi tin) */
  if(r&&r.h&&document.visibilityState==='visible'){const so=Math.max(0,...r.h.tin.filter(y=>y.tu!==ds.ten).map(y=>y.so));
    if(so>r.h.doc&&TN.doc[r.ma]!==so){TN.doc[r.ma]=so;HM.api.tin('tin_doc',{hoi:r.ma,so}).then(tNhan)}}}
const tCao=o=>{o.style.height='auto';o.style.height=Math.min(o.scrollHeight+2,160)+'px'};
function tNhan(j){if(j&&j.ok){TN.x=j;TN.tam=TN.tam.filter(c=>Date.now()/1000-c.luc<30);tVe()}else if(!TN.x&&j&&j.loi&&TN.goc)HM.dat(TN.goc.querySelector('#tn-tat'),'<p class="bv-canh">'+TE(HM.loiDoc(j.loi))+'</p>')}
function tChon(ma,tieu){TN.mo=ma;TN.day=true;history.replaceState(null,'','#/man/tin-nhan'+(ma?'/'+encodeURIComponent(ma):''));tVe();
  if(tieu===false)return;const g=TN.goc,e=ma?g.querySelector('#tn-o')||g.querySelector('#tn-ten'):g.querySelector('.m-tn-dong');if(e)e.focus({preventScroll:true})}
async function tGui(){const g=TN.goc,o=g.querySelector('#tn-o'),x=TN.x,ma=TN.mo;if(!o||!x||!x.ds)return;const chu=o.value.trim();if(!chu)return o.focus();
  const d={chu,id:HM.gv.id()};if(ma==='c')d.chung=true;else d[ma[0]==='v'?'viec':'den']=ma.slice(2);
  TN.tam.push({id:d.id,hoi:ma,chu,luc:Date.now()/1000});o.value='';delete TN.nhap[ma];delete o.dataset.go;tCao(o);TN.day=true;tVe();
  const j=await HM.api.tin('tin_gui',d);if(j&&j.ok)return tNhan(j);
  /* Bàn Việc không nhận (tin trống, dài quá, máy chưa trả lời): chữ quay về ô gõ, không mất */
  TN.tam=TN.tam.filter(c=>c.id!==d.id);if(TN.mo===ma&&o.isConnected&&!o.value){o.value=chu;TN.nhap[ma]=chu;tCao(o)}tVe();HM.bao(HM.loiDoc(j&&j.loi),j&&j.mang?'cho':true)}
HM.dangKy({ten:'tin-nhan',nhan:'Tin nhắn',them:true,thu:5,dem:t=>((t&&t.tin)||{}).chua||0,
  mount(goc,api,dh,tham){TN.goc=goc;TN.mo=tham||'';TN.day=true;
    goc.innerHTML='<div id="tn-tat"></div><div class="m-tn" id="tn" hidden><aside class="m-tn-ds" id="tn-ds" aria-label="Người và cuộc trò chuyện"></aside>'
      +'<section class="m-tn-hoi" id="tn-hoi" aria-labelledby="tn-ten"><div id="tn-dau"></div><ul class="m-tn-tin" id="tn-tin" role="log" aria-label="Các tin nhắn" tabindex="0"></ul><div id="tn-chan"></div></section></div>';
    const lay=()=>{if(document.visibilityState==='visible')api.tin('tin_ds').then(tNhan)};
    HM.bam(goc,{'tn-mo':b=>tChon(b.dataset.ma),'tn-ve':()=>tChon(''),
      'tn-bo':b=>api.tin('bo',{id:b.dataset.id}).then(tNhan),
      'tn-lai':b=>{const c=((TN.x||{}).hong||[]).find(y=>y.id===b.dataset.id),o=goc.querySelector('#tn-o');if(c&&o){o.value=TN.nhap[TN.mo]=c.chu;tCao(o);o.focus()}api.tin('bo',{id:b.dataset.id}).then(tNhan)}});
    goc.addEventListener('submit',e=>{e.preventDefault();tGui()});
    goc.addEventListener('keydown',e=>{if(e.target.id==='tn-o'&&e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();tGui()}});
    goc.addEventListener('input',e=>{const o=e.target;if(o.id!=='tn-o')return;TN.nhap[TN.mo]=o.value;tCao(o);const con=o.maxLength-o.value.length;
      goc.querySelector('#tn-meo').textContent=con<=100?'Còn '+con+' ký tự. Dài hơn thì chia làm hai tin.':'Enter để gửi, Shift + Enter để xuống dòng. Chỉ gửi chữ.'});
    tVe();lay();TN.hen=setInterval(lay,3000);this.bo=()=>document.removeEventListener('visibilitychange',lay);document.addEventListener('visibilitychange',lay);
    if(TN.mo)setTimeout(()=>{const o=goc.querySelector('#tn-o');if(o)o.focus({preventScroll:true})},0)},
  unmount(){clearInterval(TN.hen);this.bo&&this.bo();TN.goc=null}
});
/* ở mọi màn: chấm số tin chưa đọc trên nút Thêm; có tin mới thì báo một dòng (chỉ tên người gửi), trừ khi đang mở màn Tin nhắn */
let tnTruoc=null;
HM.api.nghe(s=>{const t=(s&&s.tram&&s.tram.tin)||null,b=HM.$('bv-them');if(!t||!b)return;
  if(t.chua)b.dataset.dem=t.chua>99?'99+':t.chua;else delete b.dataset.dem;
  b.title=t.chua?'Có '+t.chua+' tin nhắn chưa đọc':'';
  const so=t.moi?t.moi.so:0;if(tnTruoc!==null&&so>tnTruoc&&HM.dh.hien()!=='tin-nhan')HM.bao(t.moi.tu+' vừa nhắn tin cho bạn. Bấm Thêm, chọn Tin nhắn để đọc.',false,9000);
  tnTruoc=Math.max(so,tnTruoc||0)});
