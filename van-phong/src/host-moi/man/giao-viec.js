/* ================= App Host mới (B38-3A): màn Giao việc =================
   Một ô viết việc, bốn cách gửi: qua quản lý (lệnh plan, đầu não chia bước), giao một người (assign, chọn người và vai), hỏi hệ thống và hỏi tài liệu Drive
   (/api/ask, hai chế độ máy chủ tách riêng). Dưới là số đếm và ba cột việc (chờ nhận, đang làm, đã xong) từ /api/state, việc xong có bảng/biểu đồ và
   "Làm lại kèm góp ý" (task_lai). Kế hoạch quản lý đang chia: duyệt và giao (plan_ok, đổi người hay bỏ bước), bỏ hay dừng (plan_drop).
   Dùng chung host-moi/man/cv-chung.js; chữ từ máy chủ chỉ qua textContent. */
(function(){
'use strict';
const CV=window.HM_CV,h=CV.h;
const KIEU={kh:['Qua quản lý','Giao cho quản lý','Quản lý chia việc, chọn người, duyệt theo điều lệ và soát kết quả. Việc ngoài điều lệ mới chuyển lên người điều hành.'],
  giao:['Giao một người','Giao việc','Một người làm trọn việc này. Chọn người, và chọn vai nếu chỉ trợ lý giữ vai đó được nhận.'],
  hoi:['Hỏi hệ thống','Hỏi hệ thống','Hỏi về máy chủ, đồng bộ, sao lưu, tiến độ, báo cáo. Toà Điều hành trả lời ngay bên dưới, không đọc tài liệu công việc.'],
  tl:['Hỏi tài liệu Drive','Hỏi tài liệu Drive','Trả lời từ tài liệu Google Drive máy chủ đã kéo về, có nguồn từng câu. Không có bằng chứng thì báo chưa đủ dữ liệu.']};
const KH_TT={'dang-lap':'Đầu não đang lập','cho-duyet':'Chờ duyệt','dang-chay':'Đang chạy','xong':'Xong','bo':'Đã bỏ','loi':'Chưa lập được'};
const B_TT={'cho':'Chờ bước trước','da-giao':'Đã giao, chờ nhận','dang-lam':'Đang làm','xong':'Xong','tra-lai':'Bị trả lại'};
const COT=[['cho','Chờ nhận','Chưa có việc nào chờ.'],['dang-lam','Đang làm','Chưa ai đang làm.'],['xong','Đã xong','Việc xong sẽ về đây, kèm kết quả.']];
let G=null,HOI=false;   /* G: trạng thái của lần mount đang mở; HOI: một câu hỏi đang chờ trả lời (giữ qua lần mở lại màn, không gửi song song) */

function mount(goc,apiVo,dh,ts){   /* ts: tham số sau #/man/giao-viec/: kh, giao, hoi, tl chọn sẵn cách gửi */
  const A=CV.api(apiVo,goc);
  G={goc,A,dh,kieu:'kh',hoi:false,laiChu:{},laiMo:new Set(),khSua:{},khMo:{},xongHet:false,khoa:'',huy:null};
  const o=G.o={};
  o.vao=h('textarea',{id:'gv-in',rows:3,maxlength:1200,placeholder:'Viết việc cần làm, ví dụ: soạn báo giá 20 tấn sắt vụn cho công ty A trước thứ Sáu',
    oninput:()=>{o.loi.hidden=true},onkeydown:ev=>{if(ev.key==='Enter'&&(ev.ctrlKey||ev.metaKey)){ev.preventDefault();gui()}}});
  o.loi=h('p.cv-loi',{role:'alert',hidden:true});
  o.kieu=h('div.cv-chips',{role:'radiogroup','aria-label':'Gửi việc này theo cách nào'},Object.keys(KIEU).map(k=>h('label.dna-chip',h('input',{type:'radio',name:'gv-kieu',value:k,checked:k==='kh',onchange:()=>datKieu(k)}),KIEU[k][0])));
  o.giai=h('p.cv-giai',KIEU.kh[2]);
  o.ai=h('select',{id:'gv-ai','aria-label':'Giao thẳng cho',onchange:tenNut});o.vai=h('select',{id:'gv-vai','aria-label':'Vai nhận việc',hidden:true});
  o.chon=h('div.cv-hang',{hidden:true},o.ai,o.vai);
  o.nut=h('button.dna-nut.cv-chinh',{type:'submit'},h('span',KIEU.kh[1]),h('kbd','Ctrl ↵'));
  const form=h('form.dna-the.cv-giao',{novalidate:true,onsubmit:ev=>{ev.preventDefault();gui()}},h('label.dna-nhan',{for:'gv-in'},'Cần giao việc gì?'),o.vao,o.loi,o.kieu,o.giai,h('div.cv-hang.cv-cuoi',o.chon,o.nut));
  o.msgs=h('div.cv-msgs',{'aria-live':'polite'});o.dap=h('section.dna-the.cv-dap',{hidden:true},h('h3.dna-nhan','Toà Điều hành trả lời'),o.msgs);
  o.kh=h('section.dna-the.cv-kh',{hidden:true,onclick:bamKh,onchange:doiKh},h('h3.dna-nhan','Quản lý đang chia việc',o.khN=h('b.cv-dem')),o.khDs=h('ul.cv-kh-ds'));
  o.so={};o.ds={};
  const cot=COT.map(c=>h('section.cv-cot-viec',{dataset:{cot:c[0]}},h('header',o.so[c[0]]=h('b.cv-so-lon','0'),h('h3.dna-nhan',c[1])),o.ds[c[0]]=h('ul.cv-viec')));
  o.them=h('button.dna-nut.cv-them',{type:'button',hidden:true,onclick:()=>{G.xongHet=!G.xongHet;G.khoa='';ve()}});cot[2].append(o.them);
  o.rong=h('p.cv-mo');
  const bang=h('div.cv-bang',{'aria-label':'Đường việc',onclick:bamViec,oninput:ev=>{const t=ev.target;if(t.dataset.laiChu)G.laiChu[t.dataset.laiChu]=t.value}},cot);
  goc.replaceChildren(h('div.cv-man.cv-giao-viec',CV.dau('Đầu não chia việc cho trợ lý; phiếu đi từ chờ nhận tới đã xong.'),form,o.dap,o.kh,o.rong,bang));
  G.huy=A.nghe(()=>ve());ve();
  if(KIEU.hasOwnProperty(ts)){o.kieu.querySelector('input[value="'+ts+'"]').checked=true;datKieu(ts)}
  o.vao.focus({preventScroll:true});
}
function unmount(){if(G&&G.huy)G.huy();if(G)G.goc.replaceChildren();G=null}

function tenNut(){const o=G.o;o.nut.firstChild.textContent=G.kieu==='giao'&&o.ai.value?'Giao cho '+o.ai.value:KIEU[G.kieu][1]}
function datKieu(k){G.kieu=k;const o=G.o;o.chon.hidden=k!=='giao';o.giai.textContent=KIEU[k][2];tenNut()}
function loi(t){const o=G.o;o.loi.textContent=t;o.loi.hidden=false;o.vao.focus()}
function xong(){const o=G.o;o.vao.value='';o.loi.hidden=true}
async function gui(){
  const g=G,o=g.o,t=o.vao.value.trim();
  if(g.kieu==='giao'){const ai=o.ai.value;
    if(!ai)return loi('Chưa có ai để giao việc.');
    if(t.length<8)return loi('Viết rõ việc cần giao, ít nhất 8 ký tự.');
    if(t.length>600)return loi('Việc giao cho một người dài tối đa 600 ký tự. Việc dài hơn thì chọn “Qua quản lý”.');
    if(g.gui)return;g.gui=o.nut.disabled=true;const j=await g.A.lam({do:'assign',staff:ai,text:t,can:o.vai.value||''});g.gui=false;if(G!==g)return;o.nut.disabled=false;if(!j.error)xong()}
  else if(g.kieu==='kh'){
    if(t.length<15)return loi('Viết rõ mục tiêu, ít nhất 15 ký tự: cần làm gì, cho ai, hạn khi nào.');
    if(g.gui)return;g.gui=o.nut.disabled=true;const j=await g.A.lam({do:'plan',muc_tieu:t});g.gui=false;if(G!==g)return;o.nut.disabled=false;
    if(!j.error){xong();g.khMoi={id:j.id,muc_tieu:t,tt:'dang-lap',ghi_chu:'',buoc:[],loi:[],canh_bao:[]};lai()}}
  else{
    if(!t)return loi('Viết câu hỏi trước khi gửi.');
    if(t.length>300)return loi('Câu hỏi dài tối đa 300 ký tự.');
    if(HOI)return loi('Toà Điều hành đang trả lời câu trước, chờ một chút.');
    xong();hoi(t,g.kieu==='tl'?'tai-lieu':'he-thong')}
}
async function hoi(q,cheDo){
  const g=G,o=g.o;HOI=true;o.dap.hidden=false;
  o.msgs.append(h('p.cv-hoi',q));const ra=h('p.cv-tra',cheDo==='tai-lieu'?'Đang tra tài liệu Drive…':'Đang xem tình trạng hệ thống…');o.msgs.append(ra);
  const j=await g.A.goi('/api/ask',{q,che_do:cheDo});HOI=false;
  ra.textContent=j.answer||j.error||'Claude trên máy chủ không trả lời.';if(j.error)ra.classList.add('cv-xau');
  if(G===g)o.msgs.scrollTop=o.msgs.scrollHeight;
}

/* ---- vẽ lại khi dữ liệu đổi (so khoá trước khi đụng DOM) ---- */
function ve(){
  const g=G;if(!g)return;const s=g.A.trangThai(),o=g.o;
  if(!g.A.co()){o.rong.textContent='Đang đọc dữ liệu từ máy chủ…';o.rong.hidden=false;return}   /* chưa có lần đọc nào: không bày số 0 giả */
  const ban=(s.staff||[]).filter(u=>!u.an).map(u=>u.name),vai=s.vai||[];
  {const k=ban.join('|');if(o.ai.dataset.k!==k){o.ai.dataset.k=k;const cu=o.ai.value;o.ai.replaceChildren(...ban.map(n=>h('option',{value:n},n)));if(ban.includes(cu))o.ai.value=cu;tenNut()}}
  {const k=vai.map(v=>v.name).join('|');if(o.vai.dataset.k!==k){o.vai.dataset.k=k;const cu=o.vai.value;
    o.vai.replaceChildren(h('option',{value:''},'Vai: bất kỳ'),...vai.map(v=>h('option',{value:v.name,title:(v.desc||'')+' Kỹ năng: '+(v.skills||[]).join(', ')},'Vai: '+(v.ten||v.name))));o.vai.value=cu;o.vai.hidden=!vai.length}}
  const T=s.tasks||[],KH=(s.ke_hoach||[]).slice();
  if(g.khMoi&&!KH.some(p=>p.id===g.khMoi.id))KH.unshift(g.khMoi);
  /* kế hoạch chỉ vẽ lại khi kế hoạch đổi (ô chọn người đang mở không bị đóng); đường việc vẽ lại thêm mỗi phút cho chữ "x phút trước" */
  {const k=JSON.stringify([KH.map(p=>[p.id,p.tt,p.ghi_chu,p.bao_cao,(p.loi||[]).length,(p.buoc||[]).map(b=>b.so+b.tt+b.nguoi+(b.ket_qua||'').length)]),ban]);
    if(k!==g.khoaKh){g.khoaKh=k;veKh(KH.filter(p=>p.tt!=='xong'&&p.tt!=='bo'),ban)}}
  const khoa=JSON.stringify([T.map(t=>[t.id,t.state,t.agent,(t.ket_qua||'').length,(t.hien||[]).length,t.updated]),g.xongHet,Math.floor(Date.now()/60000)]);
  if(khoa===g.khoa)return;g.khoa=khoa;
  /* giữ chỗ đang gõ góp ý khi vẽ lại */
  const dg=document.activeElement,dgMa=dg&&dg.dataset&&g.goc.contains(dg)?(dg.dataset.laiChu||''):'',dgCho=dgMa?[dg.selectionStart,dg.selectionEnd]:null;
  o.rong.textContent=T.length?'':'Chưa có phiếu nào. Viết việc ở trên rồi bấm giao.';o.rong.hidden=!!T.length;
  COT.forEach(c=>{const ds=T.filter(t=>t.state===c[0]);if(c[0]==='xong')ds.reverse();
    CV.dem(o.so[c[0]],ds.length);o.so[c[0]].closest('section').classList.toggle('co',ds.length>0);
    const hien=c[0]==='xong'&&!g.xongHet?ds.slice(0,4):ds.slice(0,30);
    o.ds[c[0]].replaceChildren(...(hien.length?hien.map(phieu):[h('li.cv-mo',c[2])]));
    if(c[0]==='xong'){const du=Math.min(ds.length,30)-4;o.them.hidden=du<=0;o.them.textContent=g.xongHet?'Thu gọn':'Xem thêm '+du+' việc đã xong'}});
  if(dgMa){const t=g.goc.querySelector('[data-lai-chu="'+CSS.escape(dgMa)+'"]');if(t){t.focus();try{t.setSelectionRange(dgCho[0],dgCho[1])}catch(e){}}}
}
const lai=()=>{if(G){G.khoa=G.khoaKh='';ve()}};
function phieu(t){
  const st=t.state==='dang-lam'?'lam':t.state==='xong'?'xong':'cho',luc=t.state==='xong'?'xong '+CV.truoc(t.updated):'giao '+CV.truoc(t.created),ai=t.agent?' ('+t.agent+')':'';
  const li=h('li.cv-phieu.'+st,{dataset:{pv:t.id}},
    h('button.cv-pv',{type:'button',dataset:{ban:t.staff||''},title:'Xem bàn của '+(t.staff||'')},
      h('i.cv-nguoi',{'aria-hidden':'true'},String(t.staff||'?').charAt(0).toUpperCase()),
      h('span.cv-nd',h('span.cv-tt',t.title||''),h('span.cv-tm',st==='cho'?'Chờ '+t.staff+' nhận, '+luc:st==='lam'?t.staff+ai+' đang làm, '+luc:t.staff+ai+', '+luc),
        t.ket_qua?h('span.cv-kq',CV.ngan(CV.boKhoi(t.ket_qua).replace(/\s+/g,' '),120)):null)),
    CV.hien(t.hien,'v'+t.id));
  if(st==='xong'){const d=h('details.cv-lai',{open:G.laiMo.has(t.id)},h('summary','Làm lại kèm góp ý'),
      h('div.cv-hang',h('textarea',{rows:2,maxlength:600,placeholder:'Chỗ nào chưa đạt, cần sửa gì','aria-label':'Góp ý cho việc này',dataset:{laiChu:t.id}},G.laiChu[t.id]||''),
        h('button.dna-nut',{type:'button',dataset:{laiGui:t.id,nv:t.staff||''}},'Giao lại')));
    d.addEventListener('toggle',()=>{if(!G||d.open===G.laiMo.has(t.id))return;if(d.open){   /* toggle cũng bắn khi vẽ lại một khung đang mở: bỏ qua, không giật con trỏ */G.laiMo.add(t.id);const o=d.querySelector('textarea');if(o&&document.activeElement!==o)o.focus()}else G.laiMo.delete(t.id)});li.append(d)}
  return li;
}
async function bamViec(ev){
  const g=G,gb=ev.target.closest('[data-lai-gui]');
  if(gb){const id=gb.dataset.laiGui,chu=(g.laiChu[id]||'').trim();if(chu.length<8){g.A.bao('Viết rõ chỗ nào chưa đạt, ít nhất 8 ký tự.',true);return}
    gb.disabled=true;const j=await g.A.lam({do:'task_lai',staff:gb.dataset.nv,id,gop_y:chu});if(G!==g)return;gb.disabled=false;
    if(!j.error){delete g.laiChu[id];g.laiMo.delete(id)}lai();return}
  if(ev.target.closest('.cv-them,.cv-lai,.cv-hien'))return;
  const b=ev.target.closest('[data-ban]');if(b&&b.dataset.ban)CV.mo(g.dh,'ban-lam-viec',b.dataset.ban);
}
/* ---- kế hoạch quản lý đang chia ---- */
function veKh(ds,ban){
  const o=G.o;o.kh.hidden=!ds.length;const n=ds.filter(p=>p.tt==='cho-duyet').length;o.khN.textContent=n?n+' chờ duyệt':'';
  o.khDs.replaceChildren(...ds.slice(0,8).map(p=>{
    const duyet=p.tt==='cho-duyet',buoc=p.buoc||[],xg=buoc.filter(b=>b.tt==='xong').length,sua=G.khSua[p.id]||{},mo=G.khMo[p.id]!=null?G.khMo[p.id]:duyet;
    const dong=b=>h('li.cv-buoc.'+b.tt,h('span.cv-no',{'aria-hidden':'true'},b.so),h('div',h('p',b.viec),
      h('p.cv-tm',duyet?h('label',h('span.vh','Người làm bước '+b.so),h('select',{dataset:{kh:p.id,so:b.so}},ban.map(n=>h('option',{selected:n===((sua[b.so]&&sua[b.so].nguoi)||b.nguoi)},n)))):h('span',b.nguoi),
        b.vai?h('span','vai '+b.vai):null,(b.sau||[]).length?h('span','sau bước '+b.sau.join(', ')):null,b.han?h('span','hạn '+b.han.split('-').reverse().join('/')):null,
        duyet?h('label.cv-bo',h('input',{type:'checkbox',checked:!!(sua[b.so]&&sua[b.so].bo),dataset:{kh:p.id,bo:b.so}}),'Bỏ bước này'):h('b',B_TT[b.tt]||'')),
      b.ket_qua&&(b.tt==='xong'||b.tt==='tra-lai')?h('p.cv-kq',CV.ngan(CV.boKhoi(b.ket_qua).replace(/\s+/g,' '),240)):null,b.tt==='xong'?CV.hien(b.hien,'k'+p.id+b.so):null));
    const nut=duyet?[h('button.dna-nut.cv-chinh',{type:'button',dataset:{ok:p.id}},'Duyệt và giao'),h('button.dna-nut',{type:'button',dataset:{drop:p.id}},'Bỏ kế hoạch')]
      :p.tt==='dang-chay'||p.tt==='loi'?[h('button.dna-nut',{type:'button',dataset:{drop:p.id}},p.tt==='loi'?'Bỏ khỏi danh sách':'Dừng kế hoạch')]:[];
    const d=h('details',{open:mo},h('summary',h('span.cv-kh-t',CV.ngan(p.muc_tieu,160)),h('span.dna-chip.cv-tt-'+p.tt,(KH_TT[p.tt]||p.tt)+(p.tt==='dang-chay'?' '+xg+'/'+buoc.length:''))),
      p.ghi_chu?h('p.cv-giai',p.ghi_chu):null,
      p.bao_cao?[h('p.cv-giai','Báo cáo cuối: ',h('b',p.bao_cao),' trong thư mục báo cáo.'),h('button.dna-nut',{type:'button',dataset:{mobc:'1'}},'Mở thư mục báo cáo')]:null,
      (p.loi||[]).map(x=>h('p.cv-loi',x)),duyet?(p.canh_bao||[]).map(x=>h('p.cv-cb',x)):null,
      buoc.length?h('ol.cv-buoc-ds',buoc.map(dong)):null,nut.length?h('div.cv-hang',nut):null);
    d.addEventListener('toggle',()=>{if(G)G.khMo[p.id]=d.open});
    return h('li.cv-kh-mot.'+p.tt,d)}));
}
function doiKh(ev){const t=ev.target,id=t.dataset.kh;if(!id)return;const s=G.khSua[id]||(G.khSua[id]={}),so=t.dataset.so||t.dataset.bo;s[so]=s[so]||{};
  if(t.dataset.so)s[so].nguoi=t.value;else s[so].bo=t.checked}
async function bamKh(ev){
  const g=G,b=ev.target.closest('button');if(!b)return;
  if(b.dataset.ok){const id=b.dataset.ok,s=g.khSua[id]||{},buoc=Object.keys(s).map(so=>({so:+so,nguoi:s[so].nguoi||'',bo:!!s[so].bo}));
    b.disabled=true;const j=await g.A.lam({do:'plan_ok',id,buoc});if(G!==g)return;b.disabled=false;if(!j.error){delete g.khSua[id];lai()}}
  else if(b.dataset.mobc)g.A.lam({do:'open',target:'bao-cao'});
  else if(b.dataset.drop){b.disabled=true;const j=await g.A.lam({do:'plan_drop',id:b.dataset.drop});if(G!==g)return;b.disabled=false;if(!j.error)lai()}
}
CV.dang({ten:'giao-viec',nhan:'Giao việc',nhom:'Điều hành',tu:'giao viec ke hoach quan ly hoi he thong tai lieu drive phieu cho nhan dang lam da xong',mount,unmount,
  lenh:()=>[['kh','Giao việc qua quản lý','Quản lý chia bước, chọn người'],['hoi','Hỏi hệ thống','Máy chủ, đồng bộ, sao lưu, tiến độ'],['tl','Hỏi tài liệu Drive','Trả lời có nguồn từng câu']]
    .map(x=>({nhan:x[1],phu:x[2],tu:'giao viec',chay:()=>CV.mo(HM.dh,'giao-viec',x[0])}))});
})();
