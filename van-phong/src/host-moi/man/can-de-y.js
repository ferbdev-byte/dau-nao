/* ================= App Host mới (B38-3A): màn Cần để ý =================
   Danh sách máy chủ gom ở /api/state (watch): việc cần làm ngay và nên xem hiện đủ, ghi nhận gập lại. Mỗi mục có thể có một nút:
   w.do (lệnh /api/act máy chủ soạn sẵn, kèm ô nhập w.nhap khi cần đặt tên hay trả lời), w.kh (xem kế hoạch, ở màn Giao việc), w.ai (mở bàn của người đó). */
(function(){
'use strict';
const CV=window.HM_CV,h=CV.h;
const SEV={cao:'Cần làm ngay',vua:'Nên xem',thap:'Ghi nhận'};
let G=null;

function mount(goc,apiVo,dh){
  const A=CV.api(apiVo,goc);
  G={goc,A,dh,nhap:{},moNhe:false,khoa:'',W:[],dong:CV.dongMoi(),huy:null};
  G.dem=h('b.cv-so-lon',{id:'cd-dem'},'');
  G.ul=h('ul.cv-watch',{'aria-live':'polite',onclick:bam,oninput:ev=>{const t=ev.target;if(t.dataset.nhap)G.nhap[t.dataset.nhap]=t.value}});
  goc.replaceChildren(h('div.cv-man.cv-can-de-y',CV.dau('Sự cố, máy mới chờ xác minh, tài liệu chờ duyệt và mọi việc cần anh xem.',G.dem),G.ul));
  G.huy=A.nghe(()=>ve());ve();
}
function unmount(){if(G&&G.huy)G.huy();if(G)G.goc.replaceChildren();G=null}

function ve(){
  const g=G;if(!g)return;const W=g.A.trangThai().watch||[];
  if(!g.A.co()){g.ul.replaceChildren(h('li.cv-mo','Đang đọc dữ liệu từ máy chủ…'));return}   /* chưa đọc được lần nào: không báo "Ổn" giả */
  const khoa=JSON.stringify(W.map(w=>w.ma+w.text+(w.goi_y||'')+w.nut));if(khoa===g.khoa)return;g.khoa=khoa;g.W=W;
  const nang=W.filter(w=>w.muc==='cao').length;g.dem.textContent=nang?nang+' cần làm ngay':'';
  const dg=document.activeElement,dgMa=dg&&dg.dataset&&g.ul.contains(dg)?(dg.dataset.nhap||''):'',dgCho=dgMa?[dg.selectionStart,dg.selectionEnd]:null;
  const chinh=[],nhe=[];W.forEach((w,i)=>(w.muc==='thap'?nhe:chinh).push(mot(w,i)));
  g.ul.replaceChildren(...(chinh.length?chinh:[h('li.cv-watch-mot.ok',h('p',h('b.cv-muc','Ổn'),'Không có gì cần xử lý.'))]),     /* replaceChildren gốc biến null thành chữ "null": chỉ trải mảng */
    ...(nhe.length?[h('li.cv-watch-them',(()=>{const d=h('details',{open:g.moNhe},h('summary',nhe.length+' ghi chú khác'),h('ul.cv-watch',nhe));
      d.addEventListener('toggle',()=>{if(G)G.moNhe=d.open});return d})())]:[]));
  g.dong([...g.ul.querySelectorAll('li[data-ma]')],li=>li.dataset.ma);
  if(dgMa){const t=g.ul.querySelector('[data-nhap="'+CSS.escape(dgMa)+'"]');if(t){t.focus();try{t.setSelectionRange(dgCho[0],dgCho[1])}catch(e){}}}
}
const coBan=ten=>!!ten&&(G.A.trangThai().staff||[]).some(u=>u.name===ten);   /* nút Xem bàn chỉ khi bàn đó có thật */
function mot(w,i){
  const nut=w.do?w.nut:w.kh?'Xem kế hoạch':coBan(w.ai)?'Xem bàn '+w.ai:'',dai=(w.nhap_dai||30)>60,gt=G.nhap[w.ma]!=null?G.nhap[w.ma]:(w.nhap||'');
  const o=w.nhap!=null?h('label.cv-nhap'+(dai?'.dai':''),h('span',w.nhap_ten||'Tên nhân viên'),
    dai?h('textarea',{rows:3,maxlength:w.nhap_dai,dataset:{nhap:w.ma}},gt):h('input',{maxlength:w.nhap_dai||30,value:gt,dataset:{nhap:w.ma}})):null;
  return h('li.cv-watch-mot.'+(SEV[w.muc]?w.muc:'thap'),{dataset:{ma:w.ma||''}},
    h('p',h('b.cv-muc',SEV[w.muc]||SEV.thap),w.text,w.goi_y?h('span.cv-goi-y',w.goi_y):null),o,
    nut?h('button.dna-nut',{type:'button',dataset:{w:i}},nut):null);
}
async function bam(ev){
  const g=G,b=ev.target.closest('button[data-w]');if(!b)return;const w=g.W[+b.dataset.w];if(!w)return;
  if(w.do){b.disabled=true;const inp=b.parentNode.querySelector('[data-nhap]');
    const j=await g.A.lam(inp?Object.assign({},w.do,{ten:inp.value.trim()}):w.do);if(G!==g)return;b.disabled=false;
    if(!j.error)delete g.nhap[w.ma];g.khoa='';ve()}
  else if(w.kh)CV.mo(g.dh,'giao-viec','kh');
  else if(coBan(w.ai))CV.mo(g.dh,'ban-lam-viec',w.ai);
}
CV.dang({ten:'can-de-y',nhan:'Cần để ý',nhom:'Điều hành',tu:'canh bao su co may moi xac minh cho duyet chuong',mount,unmount});
})();
