/* ================= ban-viec/vo.js: vỏ trang Bàn Việc (B45), viết trên nền app Host mới =================
   Dùng chung với máy chủ: css/dna.css, host-moi/vo.css (vỏ, thẻ, nút), host-moi/ui.js (HM.ui, HM.dat, HM.icon, HM.esc). Hợp đồng một màn như
   host-moi/README.md: HM.dangKy({ten, nhan, mount(goc, api, dh, tham), unmount}). Riêng của Bàn Việc:
     goc:true      trang chính (một màn duy nhất, không thanh bên, không bảng lệnh, không phím tắt phải nhớ)
     chan(t), uu   màn chặn: khi chan(t) đúng thì thay trang chính và đóng mọi màn khác (màn khoá, cập nhật, cài đặt máy); uu nhỏ xét trước
     them:true     có mục trong nút Thêm ở góc phải (B88: màn nằm trong một khu của HM.KHU thì lối vào là lối của khu); duoc(t) (không bắt buộc) cho biết bàn này có được thấy mục đó không
     luon:true     mở được cả khi một màn chặn đang đứng (B56: màn Hướng dẫn, để người đang kẹt ở Chuẩn bị máy đọc được cách làm)
   Địa chỉ: #/ là trang chính, #/man/<ten>[/<tham>] là một màn mở phủ lên. Esc hay nút "Về trang chính" để quay lại.
   Thanh trên như app Host: tên, ô Hỏi trợ lý (thanh lệnh), chip kết nối (chấm xanh "Đã kết nối", xám "Đang kết nối lại…"), nút "? Hướng dẫn"
   (B56, luôn thấy, kể cả ở màn chặn), nút Thêm. Không băng
   đỏ: người dùng không sửa được kết nối; chỉ khi chưa nối lại quá 30 phút mới hiện một dòng nhờ báo người điều hành.
   Chuyển động theo app Host (host-moi/chuyen-dong.js): mặc định bật dù Windows bớt chuyển động, tắt được trong nút Thêm (lớp .tinh trên #bv). */
HM.dangKy=o=>{if(!o||!/^[a-z][a-z0-9-]{1,30}$/.test(o.ten||'')||typeof o.mount!=='function')throw new Error('màn đăng ký sai khuôn: '+(o&&o.ten));HM.man[o.ten]=o};
const VO={dang:null,goc:null,diem:null,lucNoi:Date.now()};
/* B88: 5 khu. Nút Thêm chỉ còn một lối vào cho mỗi khu; trong khu, các màn là thẻ (hàng thẻ #bv-khu dưới tên màn). Màn vẫn đăng ký và mở
   như cũ (#/man/<ten>, HM.dh.mo), nên lối tắt cũ tự vào đúng khu, đúng thẻ. Màn không có trên máy này (chưa cài, hay duoc(t) sai) thì không có thẻ. */
HM.KHU=[{ma:'viec',nhan:'Việc',ds:['viec','giao','quan-ly','tin-nhan','so-sach','an-giang']},
  {ma:'tai-lieu',nhan:'Tài liệu',ds:['tai-lieu-cua-toi','xin-tai-lieu','duyet','bo-phan']},
  {ma:'ky-nang',nhan:'Kỹ năng',ds:['ky-nang']},
  {ma:'may',nhan:'Máy & bản',ds:['may-nay','phien-ban']},
  {ma:'huong-dan',nhan:'Hướng dẫn',ds:['huong-dan','xem-video','video-ban-viec']}];
const voThay=(o,t)=>{try{return!!o&&(!o.duoc||!!o.duoc(t))}catch(e){return false}};
const voKhu=ten=>HM.KHU.find(k=>k.ds.indexOf(ten)>=0);
const voKhuDs=(k,t)=>k.ds.map(n=>HM.man[n]).filter(o=>voThay(o,t));
const voSo=(o,t)=>{try{return o.dem?+o.dem(t)||0:0}catch(e){return 0}};
const voDemHtml=n=>n?'<b class="bv-dem">'+(n>99?'99+':n)+'</b><span class="vh bv-vh"> chưa đọc</span>':'';
HM.dh={
  mo:(ten,tham)=>{location.hash=!ten||ten==='chinh'?'#/':'#/man/'+ten+(tham!=null&&tham!==''?'/'+encodeURIComponent(tham):'')},
  ve:()=>{location.hash='#/'},
  hien:()=>VO.dang?VO.dang.ten:VO.goc?VO.goc.ten:''
};
/* nhớ nhỏ trên máy này (đã xem hướng dẫn chưa); trình duyệt không cho thì thôi */
HM.nho={doc:k=>{try{return localStorage.getItem(k)}catch(e){return null}},ghi:(k,v)=>{try{localStorage.setItem(k,v)}catch(e){}}};
/* dòng báo ngắn ở đáy trang: phản hồi cho một lần bấm. loi: true là hỏng thật (viền đỏ); 'cho' là đang làm hay chưa nối được, máy tự thử lại (viền vàng, không đỏ). lau: số mili giây giữ dòng báo (tin tự đến như "vừa có việc mới" giữ lâu hơn cho người đọc chậm) */
let voHenBao=0;
HM.bao=(chu,loi,lau)=>{const b=HM.$('bv-bao');b.textContent=chu||'';b.classList.toggle('loi',loi===true);b.classList.toggle('cho',loi==='cho');b.classList.toggle('mo',!!chu);clearTimeout(voHenBao);if(chu)voHenBao=setTimeout(()=>b.classList.remove('mo'),lau||(loi?7000:4500))};
/* lời của Bàn Việc có thể kèm đường dẫn trên máy: người đọc không cần, bỏ đi */
HM.loiDoc=s=>String(s==null?'':s).replace(/\s*(?:Thư mục|Đường dẫn)?:?\s*(?:(?<!\w)[A-Za-z]:[\\/]|\\\\|(?<![\w.\/])\/[\w.-]+\/)\S*/g,'').trim()||'Chưa làm được. Thử lại sau vài giây.';
/* bấm một nút gửi lệnh: khoá nút và quay vòng nhỏ trên nút trong lúc chờ; chờ quá nửa giây thì có dòng "Đang làm"; xong hay lỗi đều báo bằng lời thường
   (B53: không lần bấm nào im lặng). Lỗi do chưa gọi được máy (j.mang) thì báo dịu, không đỏ. Trả lời của Bàn Việc hay null. */
HM.lam=async(nut,cong,than,xong)=>{let cham=false;if(nut){nut.disabled=true;nut.classList.add('dang-lam');nut.setAttribute('aria-busy','true')}
  const hen=setTimeout(()=>{cham=true;HM.bao('Đang làm, chờ một chút…','cho')},600),j=await HM.api.lam(cong,than);clearTimeout(hen);
  if(nut){nut.classList.remove('dang-lam');nut.removeAttribute('aria-busy');if(nut.isConnected)nut.disabled=false}
  if(!j||j.loi){HM.bao(HM.loiDoc(j&&j.loi),j&&j.mang?'cho':true);return null}if(xong||cham)HM.bao(xong||'Đã xong.');return j};
/* gắn việc cho các nút mang data-lam trong một màn: viec = {ten: hàm(nut, e)} */
HM.bam=(goc,viec)=>goc.addEventListener('click',e=>{const b=e.target.closest('[data-lam]');if(b&&goc.contains(b)&&!b.disabled&&viec[b.dataset.lam]){e.preventDefault();viec[b.dataset.lam](b,e)}});
/* tên gọi: chữ cuối của họ tên ("Nguyễn Văn An" → "An") */
HM.tenGoi=t=>{const n=String(t.nguoi_dung||t.ten||'').trim().split(/\s+/);return n[n.length-1]||''};
HM.baoLoi=(e,noi)=>{const t=(noi?noi+': ':'')+String(e&&e.message||e);HM.loi.push({t:Date.now()/1000,chu:t});if(HM.loi.length>50)HM.loi.shift();
  const el=HM.$('hm-loi');if(el){el.hidden=false;el.textContent='Phần "'+(noi||'này')+'" đang gặp trục trặc. Các phần khác vẫn dùng được. Báo người điều hành giúp em.'}if(window.console)console.error(t)};
/* hộp hỏi lại trước một việc khó quay lui (thoát, lấy lại hàng loạt): trả true khi người dùng đồng ý. thoi: chữ trên nút từ chối (mặc định "Thôi") */
HM.hoi=(cau,dongY,thoi)=>new Promise(xong=>{const d=document.createElement('dialog');d.className='bv-hop dna';
  d.innerHTML='<p>'+HM.esc(cau)+'</p><div class="bv-hang"><button type="button" class="dna-nut" value="khong">'+HM.esc(thoi||'Thôi')+'</button><button type="button" class="dna-nut hm-nut-chinh" value="co">'+HM.esc(dongY)+'</button></div>';
  d.addEventListener('click',e=>{const b=e.target.closest('button');if(b){d.returnValue=b.value;d.close()}});
  d.addEventListener('close',()=>{d.remove();xong(d.returnValue==='co')});HM.$('bv').appendChild(d);d.showModal()});
/* B53: "Chưa đúng": hộp nhỏ để người dùng viết câu sửa khi trợ lý trả lời hay làm chưa đúng; câu đi về công ty theo vòng học (cổng phan-hoi).
   viec: câu hỏi hay việc đang nói tới. Lỗi hiện ngay trong hộp (dòng báo ở đáy trang nằm dưới nền mờ của hộp); gửi được mới đóng, chữ đang gõ không mất. */
HM.chuaDung=(viec,tl)=>{const d=document.createElement('dialog');d.className='bv-hop bv-cd dna';d.setAttribute('aria-label','Báo trợ lý làm chưa đúng');
  /* B73, tl: báo về một việc trợ lý đã làm (màn Việc của tôi). Một câu hỏi, vài lựa chọn nhanh điền sẵn vào ô, và nói rõ điều sẽ xảy ra: lời báo vào
     vòng học của công ty (người điều hành đọc), trợ lý không làm lại việc. */
  d.innerHTML='<form><label class="bv-nhan"><span>'+(tl?'Sai chỗ nào?':'Đúng ra phải thế nào? Công ty đọc để dạy lại trợ lý.')+'</span><textarea class="bv-o" name="cau" maxlength="800"></textarea></label>'
    +(tl?'<div class="bv-hang" role="group" aria-label="Chọn nhanh">'+['Làm sai việc được giao','Làm thiếu, chưa xong','Số liệu sai','Viết khó hiểu'].map(x=>'<button type="button" class="dna-chip" data-nhanh>'+x+'</button>').join('')+'</div>'
      +'<p class="bv-phu">Lời báo này gửi về công ty. Người điều hành đọc rồi sửa cách làm của trợ lý cho lần sau. Trợ lý không tự làm lại việc này. Cần làm lại ngay thì báo người giao việc.</p>':'')
    +'<p class="bv-canh" role="alert"></p><div class="bv-hang"><button type="button" class="dna-nut" value="thoi">Thôi</button><button type="submit" class="dna-nut hm-nut-chinh">Gửi cho công ty</button></div></form>';
  const o=d.querySelector('textarea'),loi=d.querySelector('[role=alert]'),gui=d.querySelector('[type=submit]');
  d.addEventListener('click',e=>{const n=e.target.closest('[data-nhanh]');if(n){o.value=n.textContent;o.focus()}if(e.target.closest('[value=thoi]'))d.close()});
  d.addEventListener('submit',async e=>{e.preventDefault();const chu=o.value.trim();if(chu.length<8){loi.textContent='Viết rõ hơn một chút để công ty biết phải sửa thế nào.';return o.focus()}
    gui.disabled=true;gui.classList.add('dang-lam');loi.textContent='';const j=await HM.api.lam('phan-hoi',{viec:String(viec).slice(0,200),cau_sua:chu});gui.disabled=false;gui.classList.remove('dang-lam');
    if(j&&j.ok){d.close();HM.bao('Đã gửi cho công ty. Cảm ơn bạn, công ty sẽ xem và dạy lại trợ lý.')}else loi.textContent=HM.loiDoc(j&&j.loi)});
  d.addEventListener('close',()=>d.remove());HM.$('bv').appendChild(d);d.showModal();o.focus()};

/* ---- màn phủ: mỗi lần mở một khung mới, sự kiện của màn cũ đi theo khung cũ ---- */
addEventListener('pointerdown',e=>{VO.diem=[e.clientX,e.clientY]},true);
addEventListener('keydown',()=>{VO.diem=null},true);
/* ---- B60: Bàn Việc trên máy chỉ tự cập nhật khi cửa sổ đang mở nếu không ai bấm phím, chuột 10 phút và không có gì đang dở ----
   HM.ranh(): số giây từ lần thao tác cuối. HM.dangBan(): đang gửi lệnh, bỏ file, có hộp hỏi đang mở, hay một ô nhập đã gõ mà chưa gửi
   (data-go: gõ vào thì đặt, bấm gửi hay một nút cùng khối thì gỡ). api.js kể hai số này mỗi lần hỏi /api/state. */
VO.thaoTac=Date.now();
['pointerdown','pointermove','keydown','wheel'].forEach(k=>addEventListener(k,()=>{VO.thaoTac=Date.now()},{capture:true,passive:true}));
addEventListener('input',e=>{const o=e.target;if(o.matches&&o.matches('textarea,input:not([type=checkbox]):not([type=radio]):not([type=file])'))o.dataset.go='1'},true);
const voDaGui=k=>{if(k)k.querySelectorAll('[data-go]').forEach(o=>delete o.dataset.go)};
addEventListener('submit',e=>voDaGui(e.target),true);
addEventListener('click',e=>{const b=e.target.closest&&e.target.closest('button');if(b)voDaGui(b.closest('form,section,.dna-the'))},true);
HM.ranh=()=>Math.floor((Date.now()-VO.thaoTac)/1000);
HM.dangBan=()=>HM.api.dangGui()>0||!!document.querySelector('dialog[open]')||[].some.call(document.querySelectorAll('[data-go]'),o=>!!o.value.trim());
function voKhung(cha){const k=document.createElement('div');cha.replaceChildren(k);return k}
function voDong(){if(!VO.dang)return;const d=VO.dang;VO.dang=null;try{if(d.o.unmount)d.o.unmount()}catch(e){HM.baoLoi(e,d.o.nhan)}}
function voDinhTuyen(){
  const m=/^#\/man\/([a-z0-9-]+)(?:\/(.*))?$/.exec(location.hash),p=HM.$('hm-man'),noi=HM.$('hm-man-noi'),chinh=HM.$('hm-chinh');
  const o=m&&(!(VO.goc&&VO.goc.chan)||(HM.man[m[1]]||{}).luon)?HM.man[m[1]]:null;      /* đang ở màn chặn thì chỉ mở được màn khai luon (Hướng dẫn) */
  /* B75: vẫn màn đang mở, chỉ đổi phần sau tên màn (mở một bài, về danh sách): màn khai doi(tham) thì tự đổi; vỏ không dựng lại, không chạy lại hiệu ứng mở, không cuộn về đầu */
  if(o&&o.doi&&VO.dang&&VO.dang.o===o){voThem(false);HM.$('hm-ve-chu').textContent=VO.goc&&VO.goc.chan?'Quay lại':'Về trang chính';
    let t='';try{t=m[2]?decodeURIComponent(m[2]):''}catch(e){}try{o.doi(t)}catch(e){HM.baoLoi(e,o.nhan)}return}
  voDong();voThem(false);noi.replaceChildren();
  if(!o||o.goc||o.chan){p.hidden=true;document.documentElement.classList.remove('hm-co-man');chinh.inert=false;
    if(m)history.replaceState(null,'','#/');if(VO.goc&&VO.goc.tiep)VO.goc.tiep();return}
  if(VO.goc&&VO.goc.dung)VO.goc.dung();
  let tham='';try{tham=m[2]?decodeURIComponent(m[2]):''}catch(e){}
  p.style.transformOrigin=VO.diem?VO.diem[0]+'px '+VO.diem[1]+'px':'50% 30%';
  p.hidden=false;p.classList.remove('vao');void p.offsetWidth;p.classList.add('vao');p.scrollTop=0;
  document.documentElement.classList.add('hm-co-man');chinh.inert=true;
  HM.$('hm-man-t').textContent=o.nhan;HM.$('hm-ve-chu').textContent=VO.goc&&VO.goc.chan?'Quay lại':'Về trang chính';
  try{o.mount(voKhung(noi),HM.api,HM.dh,tham);VO.dang={ten:m[1],o};voBaoMan(m[1])}catch(e){HM.baoLoi(e,o.nhan);noi.innerHTML=HM.ui.rong('Phần này đang gặp trục trặc. Bấm "Về trang chính" để dùng tiếp.')}
  voKhuVe();HM.$('hm-man-t').focus({preventScroll:true});
  HM.$('hm-tour').hidden=!(HM.tour&&HM.tour.co(m[1]));if(HM.tour)HM.tour.tu(m[1]);      /* B131: hướng dẫn từng bước lần đầu mở màn; nút ? mở lại */
}
/* B124: báo công ty màn vừa mở (chỉ mã màn, cùng tin bao-tim của ô Tìm); một màn mở lại trong một phút thì không báo lại; hỏng thì thôi */
function voBaoMan(t){const n=Date.now();if(VO.goc&&VO.goc.chan)return;      /* B263: màn chặn (chưa đăng nhập): không báo, Bàn Việc trả "chưa đăng nhập" */
  if(VO.bao&&VO.bao[t]&&n-VO.bao[t]<60000)return;(VO.bao=VO.bao||{})[t]=n;try{Promise.resolve(HM.api.lam('ho-so',{lenh:'bao-tim',man:t},false,true)).catch(()=>{})}catch(e){}}
/* hàng thẻ của khu đang mở: chỉ khi khu có từ hai thẻ trở lên trên máy này */
function voKhuVe(){const n=HM.$('bv-khu'),ten=VO.dang&&VO.dang.ten,k=ten&&voKhu(ten),t=HM.api.ban(),ds=k?voKhuDs(k,t):[];
  n.hidden=ds.length<2;if(n.hidden)return n.replaceChildren();n.setAttribute('aria-label','Các thẻ trong khu '+k.nhan);
  HM.dat(n,'<span class="dna-nhan">'+HM.esc(k.nhan)+'</span>'+ds.map(o=>'<a class="dna-chip" href="#/man/'+o.ten+'"'+(o.ten===ten?' aria-current="page"':'')+'>'+HM.esc(o.nhan)+voDemHtml(voSo(o,t))+'</a>').join(''))}
/* ---- trang chính hay màn chặn: chọn theo trạng thái, chỉ dựng lại khi đổi ---- */
/* B68 phần 2: file thả ở màn không có ô Bỏ file: đưa qua cùng cổng up-drive. Drive chưa sẵn sàng thì máy giữ file chờ (tt cho-drive); không nhận được thì nói vì sao */
async function voThaFile(ds){const bf=HM.api.ban().bo_file;      /* B78: màn Kỹ năng tự nhận thả; tới đây là chưa nhận được, không im lặng */
  if(/^#\/man\/ky-nang/.test(location.hash))return HM.bao('Muốn thêm kỹ năng thì thả vào ô Thêm kỹ năng của tôi.',true);
  if(!ds.length||!bf)return;
  if(!bf.san&&!bf.giu)return HM.bao(HM.loiDoc(bf.cau),true,true);
  if(voThaFile.dang)return HM.bao('Đang nhận file trước. Chờ một chút rồi thả tiếp.');
  voThaFile.dang=1;HM.bao('Đang nhận '+ds.length+' file…','cho');let ok=0,giu=0;const loi=[];
  try{for(const f of ds){const r=await HM.api.up(f);if(r&&r.ok){if(r.tt==='cho-drive')giu++;else ok++}else loi.push(HM.ngan(f.name,40)+': '+HM.loiDoc(r&&r.loi))}}
  finally{voThaFile.dang=0}
  HM.bao((ok?'Đã bỏ '+ok+' file vào Drive. ':'')+(giu?'Đã giữ '+giu+' file trên máy này. Google Drive sẵn sàng là Bàn Việc tự bỏ vào và báo bạn. ':'')+loi.join(' '),loi.length?true:giu?'cho':false,true)}
/* B68 phần 2: số file máy đang giữ chờ Drive giảm thì máy vừa bỏ chúng vào Drive: báo ở màn nào cũng thấy */
let voChoTruoc=0;
function voDaBo(s){const bf=s&&s.tram&&s.tram.bo_file;if(!bf)return;const c=+bf.cho||0;
  if(c<voChoTruoc)HM.bao('Drive đã sẵn sàng: đã bỏ '+(voChoTruoc-c)+' file đang giữ vào Drive.',false,true);voChoTruoc=c}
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
/* chấm số trên nút Thêm: cộng số của mọi màn có dem (tin nhắn chưa đọc, yêu cầu xin tài liệu chờ bạn); title kể từng mục */
/* B83: ghi chú nhỏ của một màn ở lối vào (o.ghi(t), như "Cần xem hết video hướng dẫn"); rỗng thì không có gì */
function voGhi(o,t){let g='';try{g=o.ghi?o.ghi(t===undefined?HM.api.ban():t):''}catch(e){}return g?'<small class="bv-ghi">'+HM.esc(g)+'</small>':''}
function voDem(){const b=HM.$('bv-them'),t=HM.api.ban();if(!b)return;
  const ds=Object.values(HM.man).filter(o=>o.dem&&voThay(o,t)).map(o=>[o.nhan,voSo(o,t)]).filter(x=>x[1]>0),n=ds.reduce((a,x)=>a+x[1],0);
  if(n)b.dataset.dem=n>99?'99+':n;else delete b.dataset.dem;b.title=ds.map(x=>x[0]+': '+x[1]).join(', ');if(VO.dang)voKhuVe()}
/* mục của nút Thêm: mỗi khu một lối vào (vào thẻ có số chờ, không thì thẻ đầu), số gộp của cả khu; màn them:true chưa xếp khu thì đứng riêng như cũ */
function voMuc(t,hien){const kh=voKhu(hien),ra=[];
  HM.KHU.forEach(k=>{const ds=voKhuDs(k,t);if(!ds.length)return;const so=ds.reduce((a,o)=>a+voSo(o,t),0),den=ds.find(o=>voSo(o,t))||ds[0],ghi=ds.map(o=>voGhi(o,t)).find(Boolean)||'';
    ra.push('<a class="bv-khu-vao" href="#/man/'+den.ten+'"'+(k===kh?' aria-current="page"':'')+'><span><b>'+HM.esc(k.nhan)+'</b>'+(ds.length>1?'<small>'+HM.esc(ds.map(o=>o.nhan).join(' · '))+'</small>':'')+ghi+'</span>'+voDemHtml(so)+'</a>')});
  Object.values(HM.man).filter(o=>o.them&&!voKhu(o.ten)&&voThay(o,t)).sort((a,b)=>(a.thu||60)-(b.thu||60))
    .forEach(o=>ra.push('<a href="#/man/'+o.ten+'"'+(o.ten===hien?' aria-current="page"':'')+'>'+HM.esc(o.nhan)+voGhi(o,t)+voDemHtml(voSo(o,t))+'</a>'));
  return ra.join('')}
function voThem(mo){
  const b=HM.$('bv-them'),bang=HM.$('bv-them-bang');if(mo===!bang.hidden)return;
  if(mo){const t=HM.api.ban(),hien=HM.dh.hien();
    bang.innerHTML=voMuc(t,hien)
      +'<a href="#/man/huong-dan/bao-mat">Bảo mật &amp; dữ liệu</a>'      /* B61: thẳng tới mục Hệ thống làm việc thế nào, bảo mật và dữ liệu */
      +'<hr><button type="button" data-lam="chu-to" aria-pressed="'+voChuTo()+'">'+(voChuTo()?'Chữ cỡ thường':'Chữ to hơn')+'</button>'
      +'<button type="button" data-lam="hieu-ung" aria-pressed="'+HM.cd.bat()+'">'+(HM.cd.bat()?'Tắt hiệu ứng chuyển động':'Bật hiệu ứng chuyển động')+'</button>'
      +'<button type="button" data-lam="dang-xuat">Đăng xuất</button><button type="button" data-lam="thoat">Thoát Bàn Việc</button>'
      +(t.phien_ban?'<a class="bv-them-ban" href="#/man/phien-ban">Bàn Việc '+HM.esc(HM.banHien(t.phien_ban).toLowerCase())+' (mã '+(+t.phien_ban)+')</a>':'')}      /* B137: chủ thấy ngay máy đang chạy bản nào */
  bang.hidden=!mo;b.setAttribute('aria-expanded',String(mo));
  if(mo){const a=bang.querySelector('a,button');if(a)a.focus()}
}
/* B53: chữ to hơn cho người mắt kém: phóng cả trang 1,15 lần (lớp .chu-to trên #bv), nhớ theo máy này */
const voChuTo=()=>HM.nho.doc('bv-chu-to')==='1';
/* B62: bố cục đổi theo bề rộng thật của trang, tức đã chia mức "Chữ to hơn" (@media không biết mức đó): lớp .hep dưới 1100 px (thẻ bên xếp dưới
   bản đồ), .nho dưới 900 px (thanh trên chỉ còn hình). --bv-dau: thanh trên cộng dải bản mới đang hiện, để màn phủ và thẻ trả lời nằm ngay dưới. */
HM.co=()=>{const b=HM.$('bv'),z=b.classList.contains('chu-to')?1.15:1,w=innerWidth/z,m=HM.$('bv-moi');b.classList.toggle('thap',innerHeight/z<600);b.classList.toggle('vua',w<1340);b.classList.toggle('hep',w<1100);b.classList.toggle('nho',w<900);
  b.style.setProperty('--bv-dau',(b.querySelector('.hm-tren').offsetHeight+(m.hidden?0:m.offsetHeight))+'px')};
/* hiệu ứng bật hay tắt: lớp .tinh cho CSS, trang chính dừng hay chạy lại vòng vẽ */
function voHieuUng(){const b=HM.cd.bat();HM.$('bv').classList.toggle('tinh',!b);if(VO.goc&&VO.goc.tiep&&HM.$('hm-man').hidden)VO.goc.tiep()}
HM.chay=()=>{
  voHieuUng();HM.$('bv').classList.toggle('chu-to',voChuTo());HM.co();addEventListener('resize',HM.co,true);HM.$('hm-chinh').innerHTML='<p class="hm-rong bv-cho">Đang mở Bàn Việc…</p>';
  HM.$('bv-them').addEventListener('click',()=>voThem(HM.$('bv-them-bang').hidden));
  HM.$('hm-tour').addEventListener('click',()=>{if(HM.tour)HM.tour.mo(HM.dh.hien(),true)});      /* B131 */
  /* ô Hỏi trợ lý: câu hỏi chuyển cho trang chính (HM.hoiTroLy, do man/chinh.js đặt); ô nhận tiêu điểm thì hiện các câu gợi ý (HM.goiY) */
  const hoi=HM.$('bv-hoi'),oHoi=HM.$('bv-hoi-o'),goi=HM.$('bv-goi'),gui=(q,ma)=>{goi.hidden=true;HM.dh.ve();if(HM.hoiTroLy)HM.hoiTroLy(q,ma)};
  hoi.addEventListener('submit',e=>{e.preventDefault();const q=oHoi.value.trim();if(!q)return oHoi.focus();oHoi.value='';gui(q)});
  const moGoi=()=>{const ds=HM.goiY||[];HM.dat(goi,'<p class="dna-nhan">Gợi ý</p>'+ds.map(g=>'<button type="button" data-lam="goi" data-cau="'+HM.esc(g[0])+'">'+HM.esc(g[1])+'</button>').join('')+(HM.man['ky-nang']?'<hr><a href="#/man/ky-nang">Kỹ năng của trợ lý'+voGhi(HM.man['ky-nang'])+'</a>':''));goi.hidden=!!oHoi.value||!ds.length};
  goi.addEventListener('click',e=>{if(e.target.closest('a'))goi.hidden=true});
  ['focus','click','input'].forEach(k=>oHoi.addEventListener(k,moGoi));
  hoi.addEventListener('focusout',e=>{if(!hoi.contains(e.relatedTarget))goi.hidden=true});
  hoi.addEventListener('click',e=>{if(e.target===hoi||e.target.closest('svg'))oHoi.focus()});
  HM.bam(goi,{goi:b=>gui(b.textContent,b.dataset.cau)});
  HM.bam(HM.$('bv-them-bang'),{
    'chu-to':()=>{const b=!voChuTo();HM.nho.ghi('bv-chu-to',b?'1':'0');HM.$('bv').classList.toggle('chu-to',b);voThem(false);dispatchEvent(new Event('resize'));HM.bao(b?'Đã phóng chữ to hơn trên máy này.':'Đã về cỡ chữ thường.')},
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
  /* B50: thả file vào chỗ không nhận thì trình duyệt không được mở file đó thay cho Bàn Việc (cửa sổ này không có nút quay lại); trang chính nhận ở mọi chỗ (B53, man/chinh.js).
     B68 phần 2: bàn có ô Bỏ file thì màn chặn (Chuẩn bị máy) và màn phủ cũng nhận file thả vào (voThaFile), không im lặng; bàn không có thì như cũ */
  const voCoFile=e=>!e.defaultPrevented&&e.dataTransfer&&[].indexOf.call(e.dataTransfer.types||[],'Files')>=0;
  addEventListener('dragover',e=>{if(voCoFile(e)){e.preventDefault();e.dataTransfer.dropEffect=HM.api.ban().bo_file?'copy':'none'}});
  addEventListener('drop',e=>{if(voCoFile(e)){e.preventDefault();voThaFile([].slice.call(e.dataTransfer.files||[]))}});
  addEventListener('hashchange',voDinhTuyen);
  HM.api.nghe(s=>{voThanhTren(s);voChonGoc(s);voDaBo(s);voDem()});
  HM.moiGan();
  voThanhTren(null);HM.api.chay();
};
