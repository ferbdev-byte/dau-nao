/* ================= ban-viec/vo.js: vỏ trang Bàn Việc (B45), viết trên nền app Host mới =================
   Dùng chung với máy chủ: css/dna.css, host-moi/vo.css (vỏ, thẻ, nút), host-moi/ui.js (HM.ui, HM.dat, HM.icon, HM.esc). Hợp đồng một màn như
   host-moi/README.md: HM.dangKy({ten, nhan, mount(goc, api, dh, tham), unmount}). Riêng của Bàn Việc:
     goc:true      trang chính (một màn duy nhất, không thanh bên, không bảng lệnh, không phím tắt phải nhớ)
     chan(t), uu   màn chặn: khi chan(t) đúng thì thay trang chính và đóng mọi màn khác (màn khoá, cập nhật, cài đặt máy); uu nhỏ xét trước
     them:true     có mục trong nút Thêm ở góc phải; duoc(t) (không bắt buộc) cho biết bàn này có được thấy mục đó không
   Địa chỉ: #/ là trang chính, #/man/<ten>[/<tham>] là một màn mở phủ lên. Esc hay nút "Về trang chính" để quay lại.
   Thanh trên như app Host: tên, ô Hỏi trợ lý (thanh lệnh), chip kết nối (chấm xanh "Đã kết nối", xám "Đang kết nối lại…"), nút Thêm. Không băng
   đỏ: người dùng không sửa được kết nối; chỉ khi chưa nối lại quá 30 phút mới hiện một dòng nhờ báo người điều hành.
   Chuyển động theo app Host (host-moi/chuyen-dong.js): mặc định bật dù Windows bớt chuyển động, tắt được trong nút Thêm (lớp .tinh trên #bv). */
HM.dangKy=o=>{if(!o||!/^[a-z][a-z0-9-]{1,30}$/.test(o.ten||'')||typeof o.mount!=='function')throw new Error('màn đăng ký sai khuôn: '+(o&&o.ten));HM.man[o.ten]=o};
const VO={dang:null,goc:null,diem:null,lucNoi:Date.now()};
HM.dh={
  mo:(ten,tham)=>{location.hash=!ten||ten==='chinh'?'#/':'#/man/'+ten+(tham!=null&&tham!==''?'/'+encodeURIComponent(tham):'')},
  ve:()=>{location.hash='#/'},
  hien:()=>VO.dang?VO.dang.ten:VO.goc?VO.goc.ten:''
};
/* nhớ nhỏ trên máy này (đã xem hướng dẫn chưa); trình duyệt không cho thì thôi */
HM.nho={doc:k=>{try{return localStorage.getItem(k)}catch(e){return null}},ghi:(k,v)=>{try{localStorage.setItem(k,v)}catch(e){}}};
/* dòng báo ngắn ở đáy trang: phản hồi cho một lần bấm */
let voHenBao=0;
HM.bao=(chu,loi)=>{const b=HM.$('bv-bao');b.textContent=chu||'';b.classList.toggle('loi',!!loi);b.classList.toggle('mo',!!chu);clearTimeout(voHenBao);if(chu)voHenBao=setTimeout(()=>b.classList.remove('mo'),loi?7000:4500)};
/* lời của Bàn Việc có thể kèm đường dẫn trên máy: người đọc không cần, bỏ đi */
HM.loiDoc=s=>String(s==null?'':s).replace(/\s*(?:Thư mục|Đường dẫn)?:?\s*(?:(?<!\w)[A-Za-z]:[\\/]|\\\\|(?<![\w.\/])\/[\w.-]+\/)\S*/g,'').trim()||'Chưa làm được. Thử lại sau vài giây.';
/* bấm một nút gửi lệnh: khoá nút trong lúc chờ, lỗi thì báo bằng lời thường; trả lời của Bàn Việc hay null */
HM.lam=async(nut,cong,than,xong)=>{if(nut)nut.disabled=true;const j=await HM.api.lam(cong,than);if(nut&&nut.isConnected)nut.disabled=false;
  if(!j||j.loi){HM.bao(HM.loiDoc(j&&j.loi),true);return null}if(xong)HM.bao(xong);return j};
/* gắn việc cho các nút mang data-lam trong một màn: viec = {ten: hàm(nut, e)} */
HM.bam=(goc,viec)=>goc.addEventListener('click',e=>{const b=e.target.closest('[data-lam]');if(b&&goc.contains(b)&&!b.disabled&&viec[b.dataset.lam]){e.preventDefault();viec[b.dataset.lam](b,e)}});
/* tên gọi: chữ cuối của họ tên ("Nguyễn Thị Mẫu" → "NhanvienD") */
HM.tenGoi=t=>{const n=String(t.nguoi_dung||t.ten||'').trim().split(/\s+/);return n[n.length-1]||''};
HM.baoLoi=(e,noi)=>{const t=(noi?noi+': ':'')+String(e&&e.message||e);HM.loi.push({t:Date.now()/1000,chu:t});if(HM.loi.length>50)HM.loi.shift();
  const el=HM.$('hm-loi');if(el){el.hidden=false;el.textContent='Phần "'+(noi||'này')+'" đang gặp trục trặc. Các phần khác vẫn dùng được. Báo người điều hành giúp em.'}if(window.console)console.error(t)};
/* hộp hỏi lại trước một việc khó quay lui (thoát, lấy lại hàng loạt): trả true khi người dùng đồng ý. thoi: chữ trên nút từ chối (mặc định "Thôi") */
HM.hoi=(cau,dongY,thoi)=>new Promise(xong=>{const d=document.createElement('dialog');d.className='bv-hop dna';
  d.innerHTML='<p>'+HM.esc(cau)+'</p><div class="bv-hang"><button type="button" class="dna-nut" value="khong">'+HM.esc(thoi||'Thôi')+'</button><button type="button" class="dna-nut hm-nut-chinh" value="co">'+HM.esc(dongY)+'</button></div>';
  d.addEventListener('click',e=>{const b=e.target.closest('button');if(b){d.returnValue=b.value;d.close()}});
  d.addEventListener('close',()=>{d.remove();xong(d.returnValue==='co')});HM.$('bv').appendChild(d);d.showModal()});

/* ---- màn phủ: mỗi lần mở một khung mới, sự kiện của màn cũ đi theo khung cũ ---- */
addEventListener('pointerdown',e=>{VO.diem=[e.clientX,e.clientY]},true);
addEventListener('keydown',()=>{VO.diem=null},true);
function voKhung(cha){const k=document.createElement('div');cha.replaceChildren(k);return k}
function voDong(){if(!VO.dang)return;const d=VO.dang;VO.dang=null;try{if(d.o.unmount)d.o.unmount()}catch(e){HM.baoLoi(e,d.o.nhan)}}
function voDinhTuyen(){
  const m=/^#\/man\/([a-z0-9-]+)(?:\/(.*))?$/.exec(location.hash),p=HM.$('hm-man'),noi=HM.$('hm-man-noi'),chinh=HM.$('hm-chinh');
  voDong();voThem(false);noi.replaceChildren();
  const o=m&&!(VO.goc&&VO.goc.chan)?HM.man[m[1]]:null;                       /* đang ở màn chặn thì không mở màn nào khác */
  if(!o||o.goc||o.chan){p.hidden=true;document.documentElement.classList.remove('hm-co-man');chinh.inert=false;
    if(m)history.replaceState(null,'','#/');if(VO.goc&&VO.goc.tiep)VO.goc.tiep();return}
  if(VO.goc&&VO.goc.dung)VO.goc.dung();
  let tham='';try{tham=m[2]?decodeURIComponent(m[2]):''}catch(e){}
  p.style.transformOrigin=VO.diem?VO.diem[0]+'px '+VO.diem[1]+'px':'50% 30%';
  p.hidden=false;p.classList.remove('vao');void p.offsetWidth;p.classList.add('vao');p.scrollTop=0;
  document.documentElement.classList.add('hm-co-man');chinh.inert=true;
  HM.$('hm-man-t').textContent=o.nhan;
  try{o.mount(voKhung(noi),HM.api,HM.dh,tham);VO.dang={ten:m[1],o}}catch(e){HM.baoLoi(e,o.nhan);noi.innerHTML=HM.ui.rong('Phần này đang gặp trục trặc. Bấm "Về trang chính" để dùng tiếp.')}
  HM.$('hm-man-t').focus({preventScroll:true});
}
/* ---- trang chính hay màn chặn: chọn theo trạng thái, chỉ dựng lại khi đổi ---- */
function voChonGoc(s){
  if(!s)return;const t=s.tram||{};
  const ds=Object.values(HM.man),chan=ds.filter(o=>o.chan).sort((a,b)=>(a.uu||0)-(b.uu||0)).find(o=>{try{return o.chan(t)}catch(e){return false}});
  const o=chan||ds.find(x=>x.goc);if(!o||o===VO.goc)return;
  if(VO.goc&&VO.goc.unmount)try{VO.goc.unmount()}catch(e){HM.baoLoi(e,VO.goc.nhan)}
  VO.goc=o;HM.$('bv-them-o').hidden=HM.$('bv-hoi').hidden=!!o.chan;
  try{o.mount(voKhung(HM.$('hm-chinh')),HM.api,HM.dh,'')}catch(e){HM.baoLoi(e,o.nhan)}
  voDinhTuyen();
}
/* ---- thanh trên: tên công ty, chấm kết nối, dòng "quá 30 phút" ---- */
HM.daNoi=s=>{const t=(s&&s.tram)||{},n=(t.noi||{}).tt;
  return!!s&&!HM.api.mat()&&n!=='mat'&&(t.vang||{}).tt!=='tam'&&(n==='noi'||(t.tuoi!=null&&t.tuoi<=300))};
/* B44: kênh mạng nội bộ chưa nối được lần nào và chưa có bản trạng thái máy chủ: nói thẳng, không nói "đang kết nối lại" */
HM.chuaNoi=s=>{const t=(s&&s.tram)||{};return!!s&&!HM.daNoi(s)&&!(t.noi||{}).tt&&t.tuoi==null};
function voThanhTren(s){
  const t=(s&&s.tram)||{},noi=HM.daNoi(s),LAU=1800;if(noi)VO.lucNoi=Date.now();
  HM.$('bv-cham').className='dna-cham'+(noi?' ok':'');HM.$('bv-noi').classList.toggle('dang',noi);
  HM.$('bv-noi-chu').textContent=noi?'Đã kết nối':HM.chuaNoi(s)?'Chưa kết nối được máy chủ':'Đang kết nối lại…';
  HM.$('bv-lau').hidden=noi||!(t.tuoi>LAU||Date.now()-VO.lucNoi>LAU*1000);
  const cty=s&&s.cong_khai&&s.org?String(s.org):'';HM.$('bv-cty').textContent=cty;document.title='Bàn Việc'+(cty?' · '+cty:'');
}
/* ---- nút Thêm: mọi mục khác nằm trong một bảng nhỏ ---- */
function voThem(mo){
  const b=HM.$('bv-them'),bang=HM.$('bv-them-bang');if(mo===!bang.hidden)return;
  if(mo){const t=HM.api.ban(),hien=HM.dh.hien();
    bang.innerHTML=Object.values(HM.man).filter(o=>o.them&&(!o.duoc||o.duoc(t))).sort((a,b)=>(a.thu||60)-(b.thu||60)).map(o=>'<a href="#/man/'+o.ten+'"'+(o.ten===hien?' aria-current="page"':'')+'>'+HM.esc(o.nhan)+'</a>').join('')
      +'<hr><button type="button" data-lam="hieu-ung" aria-pressed="'+HM.cd.bat()+'">'+(HM.cd.bat()?'Tắt hiệu ứng chuyển động':'Bật hiệu ứng chuyển động')+'</button>'
      +'<button type="button" data-lam="dang-xuat">Đăng xuất</button><button type="button" data-lam="thoat">Thoát Bàn Việc</button>'}
  bang.hidden=!mo;b.setAttribute('aria-expanded',String(mo));
  if(mo){const a=bang.querySelector('a,button');if(a)a.focus()}
}
/* hiệu ứng bật hay tắt: lớp .tinh cho CSS, trang chính dừng hay chạy lại vòng vẽ */
function voHieuUng(){const b=HM.cd.bat();HM.$('bv').classList.toggle('tinh',!b);if(VO.goc&&VO.goc.tiep&&HM.$('hm-man').hidden)VO.goc.tiep()}
HM.chay=()=>{
  voHieuUng();HM.$('hm-chinh').innerHTML='<p class="hm-rong bv-cho">Đang mở Bàn Việc…</p>';
  HM.$('bv-them').addEventListener('click',()=>voThem(HM.$('bv-them-bang').hidden));
  /* ô Hỏi trợ lý: câu hỏi chuyển cho trang chính (HM.hoiTroLy, do man/chinh.js đặt); ô nhận tiêu điểm thì hiện các câu gợi ý (HM.goiY) */
  const hoi=HM.$('bv-hoi'),oHoi=HM.$('bv-hoi-o'),goi=HM.$('bv-goi'),gui=(q,ma)=>{goi.hidden=true;HM.dh.ve();if(HM.hoiTroLy)HM.hoiTroLy(q,ma)};
  hoi.addEventListener('submit',e=>{e.preventDefault();const q=oHoi.value.trim();if(!q)return oHoi.focus();oHoi.value='';gui(q)});
  const moGoi=()=>{const ds=HM.goiY||[];HM.dat(goi,'<p class="dna-nhan">Gợi ý</p>'+ds.map(g=>'<button type="button" data-lam="goi" data-cau="'+HM.esc(g[0])+'">'+HM.esc(g[1])+'</button>').join('')+(HM.man['ky-nang']?'<hr><a href="#/man/ky-nang">Kỹ năng của trợ lý</a>':''));goi.hidden=!!oHoi.value||!ds.length};
  goi.addEventListener('click',e=>{if(e.target.closest('a'))goi.hidden=true});
  ['focus','click','input'].forEach(k=>oHoi.addEventListener(k,moGoi));
  hoi.addEventListener('focusout',e=>{if(!hoi.contains(e.relatedTarget))goi.hidden=true});
  hoi.addEventListener('click',e=>{if(e.target===hoi||e.target.closest('svg'))oHoi.focus()});
  HM.bam(goi,{goi:b=>gui(b.textContent,b.dataset.cau)});
  HM.bam(HM.$('bv-them-bang'),{
    'hieu-ung':()=>{HM.cd.dat(!HM.cd.bat());voHieuUng();voThem(false);HM.bao(HM.cd.bat()?'Đã bật hiệu ứng chuyển động.':'Đã tắt hiệu ứng chuyển động trên máy này.')},
    'dang-xuat':async b=>{if(await HM.lam(b,'dang-xuat'))location.reload()},
    thoat:async b=>{voThem(false);if(await HM.hoi('Thoát Bàn Việc trên máy này? Trợ lý sẽ nghỉ cho tới khi bạn mở lại Bàn Việc.','Thoát')){await HM.api.lam('dung');HM.bao('Bàn Việc đã thoát. Bạn đóng cửa sổ này được rồi.')}}
  });
  HM.$('bv-them-bang').addEventListener('click',e=>{if(e.target.closest('a'))voThem(false)});
  document.addEventListener('click',e=>{if(!HM.$('bv-them-o').contains(e.target))voThem(false)});
  document.addEventListener('keydown',e=>{
    if(e.key!=='Escape'||e.defaultPrevented||document.querySelector('dialog[open]'))return;
    if(!HM.$('bv-them-bang').hidden){e.preventDefault();voThem(false);HM.$('bv-them').focus();return}
    if(!HM.$('bv-goi').hidden){e.preventDefault();HM.$('bv-goi').hidden=true;return}
    if(!HM.$('hm-man').hidden){e.preventDefault();HM.dh.ve()}});
  HM.$('hm-man').addEventListener('click',e=>{if(e.target.closest('[data-hm-ve]')){e.preventDefault();HM.dh.ve()}});
  /* B50: thả file lệch ra ngoài bản đồ của trang chính thì không làm gì (kéo chữ vào ô nhập vẫn như thường); để mặc thì trình duyệt mở file đó thay cho Bàn Việc, mà cửa sổ này không có nút quay lại */
  ['dragover','drop'].forEach(k=>addEventListener(k,e=>{if(!e.defaultPrevented&&e.dataTransfer&&[].indexOf.call(e.dataTransfer.types||[],'Files')>=0){e.preventDefault();e.dataTransfer.dropEffect='none'}}));
  addEventListener('hashchange',voDinhTuyen);
  HM.api.nghe(s=>{voThanhTren(s);voChonGoc(s)});
  voThanhTren(null);HM.api.chay();
};
