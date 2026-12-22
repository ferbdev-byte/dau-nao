/* ================= man/chinh.js: trang chính của Bàn Việc = bản đồ của một bàn (B45, cho người ít dùng máy tính) =================
   Cùng ngôn ngữ hình với bản đồ công ty của app Host, vẽ bằng chính bộ vẽ đó (host-moi/chuyen-dong.js, host-moi/ban-do/ban-do.css):
   - Giữa: lõi sáng là bàn của bạn (tên người), đám hạt bay quanh.
   - Ba nút tròn lớn quanh lõi, mỗi nút một việc, một màu, một thẻ bên: Bỏ file vào Drive, Tìm tài liệu, Việc của tôi (số việc nằm trong nút).
     Mỗi tia của nút là một thứ thật: file trên Drive, file đã lấy về, việc được giao. Bấm nút tròn, dòng chữ dưới nút hay thẻ đều làm được việc đó.
   - Phía trên: nút Công ty. Hạt chạy từ lõi lên khi bàn gửi đi (hỏi, tìm), chạy xuống khi công ty trả lời hay giao việc.
   - Cột phải: Cần bạn làm (tối đa ba việc, mỗi việc một câu một nút; không có thì "Hôm nay không có gì cần làm.").
   - Ô Hỏi trợ lý nằm ở thanh trên (vo.html); câu trả lời hiện thành thẻ bên trượt vào từ phải.
   Công ty chỉ lấy file người dùng tự bỏ vào thư mục Drive của họ. B50: thẻ Bỏ file vào Drive có nút Chọn file và nhận kéo thả; file người
   dùng tự chọn đi thẳng vào thư mục Drive của chính họ trên máy này (HM.api.up), không qua đường nào khác. Trang không tự chọn file thay ai.
   Khung dựng một lần khi mở; phần đổi theo trạng thái ghi bằng HM.dat (chỉ ghi khi đổi) nên chữ đang gõ trong ô tìm không mất.
   Một vòng requestAnimationFrame; dừng khi trang ẩn, có màn khác phủ lên hay người dùng tắt hiệu ứng trong nút Thêm. */
const W=660,H=600,CX=330,CY=320;      /* ba nút lớn cân quanh lõi: hai nút trái cách đều trên dưới, nút phải ngang lõi */
/* B62: nhãn của nút nằm phía không có tia nào đi qua: nút phía trên lõi (và nút ngang lõi) thì nhãn ở trên, nút phía dưới thì nhãn ở dưới; chùm tia bó lại, chĩa ngang ra phía thẻ của nó */
const NUT=[{ma:'drive',ten:'Bỏ file vào Drive',mau:'var(--dna-p2)',x:158,y:214,r:30,icon:'tep',tren:1},
  {ma:'tim',ten:'Tìm tài liệu',mau:'var(--dna-p6)',x:158,y:426,r:30,icon:'tim'},
  {ma:'viec',ten:'Việc của tôi',mau:'var(--dna-p8)',x:502,y:320,r:30,tren:1},
  {ma:'cty',ten:'Công ty',mau:'var(--dna-chu2)',x:330,y:64,r:13}];
const C={goc:null,api:null,dh:null,s:null,canh:null,dung:false,truoc:null,tra:null,can:null,khiDoi:null,keo:null,up:{tt:'',loi:[]},doi:new Map(),gui:false,cho:[],henUp:0,loai:'',
  D:{pos:NUT.map(n=>[n.x,n.y]),nut:[],tia:[],lech:[],loe:{},tieu:-1,muc:(navigator.hardwareConcurrency||4)<=2?1:3,chu:[],ban:[]}};
const $=id=>C.goc.querySelector('#'+id);
const GOI=[['truoc','Hôm nay tôi nên làm gì trước?'],['ten','Đặt tên file thế nào cho đúng?'],['de','Để hợp đồng ở thư mục nào?'],['xoa','Tôi lỡ xoá file, lấy lại thế nào?']];
/* câu trả lời cho các câu gợi ý: lấy từ việc thật của bàn và cách làm của công ty, không gọi AI */
const TRA={
  truoc(t){const c=HM.bv.canLam(t,1)[0],v=HM.bv.viec(t);
    return c?c.cau+' Bấm nút "'+c.nut+'" ở mục Cần bạn làm.':v.mo?'Bạn không phải làm gì thêm. Trợ lý đang lo '+v.mo+' việc được giao; xong sẽ báo ở mục Việc của tôi.':'Hôm nay không có gì cần làm. Có giấy tờ mới thì bỏ vào Drive.'},
  ten(t){const dm=HM.bv.tc(t);      /* B52: mã loại lấy từ bảng tên chuẩn công ty phát, không viết cứng ở trang */
    return'Đặt tên theo mẫu: loại giấy tờ, tên khách, ngày. '+(dm?'Ví dụ '+dm.loai[0].vi_du+'. '+dm.loai.slice(0,6).map(x=>x.ma+' là '+x.ten.toLowerCase()).join(', ')+'.':'Bảng mã loại của công ty chưa về tới máy này.')+(dm?' Bấm "Cách đặt tên file" để xem cả bảng.':'')},
  de:()=>'Đang soạn thì để trong thư mục Đang làm trên Drive của bạn. Soạn xong, cần người xem thì kéo sang Chờ duyệt. Người duyệt xem xong sẽ chuyển sang Đã duyệt.',
  xoa:()=>'File bạn xoá trên Drive nằm trong Thùng rác của Google Drive 30 ngày. Bấm nút Hướng dẫn ở góc trên bên phải, tới câu hỏi Lỡ xoá file rồi bấm Mở Thùng rác của Drive; bấm chuột phải vào file, chọn Khôi phục. Không thấy file ở đó thì báo người điều hành.',
  /* B53: "Hỏi trợ lý về file này": kể đúng những gì máy biết về file (tên, loại, khách, ngày, thư mục, lời nhắc), nói thật là không đọc nội dung */
  tep(t,ma){const B=HM.bv,f=B.tep(t).find(x=>x.ma===ma);if(!f)return'Em không còn thấy file này trên Drive của bạn. Có thể nó vừa bị đổi tên hay chuyển chỗ; thử tìm lại.';
    const p=B.tach(f.ten),dm=B.tc(t),l=p&&dm&&dm.loai.find(x=>B.lien(x.ma)===B.lien(p.loai)||B.lien(x.ten)===B.lien(p.loai)),n=p&&p.ngay.split('-'),nh=(((t.ho_so||{}).nhac)||[]).find(x=>x&&x.ma===ma);
    return(p?'Theo tên thì đây là '+(l?l.ten.toLowerCase():'giấy tờ loại '+p.loai)+' của '+B.tachTu(p.doi)+', ngày '+n[2]+'/'+n[1]+'/'+n[0]+'.':'Tên file này chưa theo cách đặt tên của công ty nên em không đọc ra được loại, khách và ngày.')
      +(B.NGAN[f.o]?' File đang nằm ở thư mục '+B.NGAN[f.o]+' trên Drive của bạn.':'')+(nh&&B.NHAC[nh.loai]?' Lưu ý: file này '+B.NHAC[nh.loai]:'')
      +' Em chỉ biết tên và chỗ để file, không đọc nội dung bên trong. Bấm Mở để xem.'}
};
const NGUON={xoa:'cách làm của Google Drive',truoc:'việc của bạn trên máy này',ten:'bảng tên chuẩn của công ty',de:'cách làm của công ty',tep:'tên và chỗ để file trên Drive của bạn'};
/* B53: file đã mở gần đây, nhớ theo máy này (chỉ mã file; tên lấy lại từ danh sách thật mỗi lần vẽ, file không còn thì tự rơi) */
const ganDay=()=>{try{const d=JSON.parse(HM.nho.doc('bv-gan')||'[]');return Array.isArray(d)?d.filter(x=>typeof x==='string').slice(0,5):[]}catch(e){return[]}};
const daMo=ma=>{if(ma)HM.nho.ghi('bv-gan',JSON.stringify([ma].concat(ganDay().filter(x=>x!==ma)).slice(0,5)))};
/* hướng dẫn lần mở đầu: ba bước, mỗi lần một bước, lúc nào cũng có nút Bỏ qua; bản đầy đủ là màn Hướng dẫn (B56, man/huong-dan.js) */
const BUOC=[['Bỏ file vào Drive','Kéo file vào thư mục Drive của bạn. Hệ thống tự lấy về công ty, bạn không phải gửi đi đâu.'],
  ['Tìm tài liệu','Gõ tên khách hay tên giấy tờ vào ô Tìm tài liệu là ra.'],['Hỏi trợ lý','Bấm ô Hỏi trợ lý ở trên cùng rồi chọn một câu gợi ý. Cần xem kỹ từng việc thì bấm nút Hướng dẫn ở góc trên bên phải.']];
HM.huongDan=()=>{if(document.querySelector('dialog.bv-hd'))return;const d=document.createElement('dialog');let i=0;d.className='bv-hop bv-hd dna';d.setAttribute('aria-label','Hướng dẫn ba bước');
  const ve=()=>{d.innerHTML='<p class="bv-buoc">Bước '+(i+1)+' trong 3</p><h2>'+HM.esc(BUOC[i][0])+'</h2><p>'+HM.esc(BUOC[i][1])+'</p><div class="bv-hang"><button type="button" class="dna-nut" value="bo">Bỏ qua</button>'
    +'<button type="button" class="dna-nut hm-nut-chinh" value="tiep">'+(i<2?'Tiếp':'Bắt đầu dùng')+'</button></div>';d.querySelector('[value="tiep"]').focus()};
  d.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;if(b.value==='tiep'&&i<2){i++;ve()}else d.close()});
  d.addEventListener('close',()=>{HM.nho.ghi('bv-hd','1');d.remove()});HM.$('bv').appendChild(d);d.showModal();ve()};
/* ---------- khung: dựng một lần ---------- */
/* B56: dấu ? nhỏ ở đầu mỗi khối mở thẳng mục hướng dẫn của khối đó (mã mục là tên tệp trong docs/huong-dan-ban-viec) */
const MUC=['bo-file','tim','viec'],HOI=(muc,ten)=>'<a class="bv-hoi-nho" href="#/man/huong-dan/'+muc+'" aria-label="Xem hướng dẫn: '+HM.esc(ten)+'" title="Xem hướng dẫn mục này"><span aria-hidden="true">?</span></a>';
const DAU=(i,phai)=>'<span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan" id="c-t'+i+'">'+HM.esc(NUT[i].ten)+'</h2>'+(phai||'')+HOI(MUC[i],NUT[i].ten)+'</span>';
const THE=(i,trong,phai)=>'<li style="--mau:'+NUT[i].mau+'" data-i="'+i+'"><section class="dna-the bd-pb" aria-labelledby="c-t'+i+'">'+DAU(i,phai)+trong+'</section><span class="bd-ten" aria-hidden="true"><i></i></span></li>';
const NHAN=(i,them)=>'<span class="m-chinh-nhan m-'+NUT[i].ma+'" data-i="'+i+'" data-lam="nut" style="--mau:'+NUT[i].mau+'" aria-hidden="true">'+HM.esc(NUT[i].ten.toUpperCase())+(them||'')+'</span>';
const KHUNG=()=>'<div class="bd m-chinh" id="bd">'
  +'<header class="m-chinh-dau"><h1 id="c-chao">Chào anh/chị</h1><p class="bv-phu">Bấm vào vòng tròn, dòng chữ hay thẻ đều được.</p></header>'
  +'<div id="c-moi"></div>'
  +'<div class="bd-giua">'
    +'<ul class="bd-cot trai">'
      +THE(0,'<p>File đi thẳng vào Drive của bạn. Hệ thống không tự lấy file.</p><div class="m-chinh-chua" id="c-bo-chua" role="status" hidden></div>'
        +'<div class="bv-hang"><button type="button" class="dna-nut hm-nut-chinh" data-lam="chon-file">Chọn file</button><button type="button" class="dna-nut" data-lam="mo-drive">Mở Drive của tôi</button></div>'
        +'<div class="bv-hang"><a class="dna-nut m-chinh-video" id="c-video-bv" href="#/man/video-ban-viec" hidden>Xem video hướng dẫn</a>'      /* B133, B134: video theo vai, xem lại và tua được (man/video-dau.js); hiện khi máy đã có tệp */
        +'<a class="dna-nut" href="#/man/tai-lieu-cua-toi">Tài liệu của tôi</a></div>'      /* B87: file công ty đã nhận, tới bước nào (man/tai-lieu.js) */
        +'<label class="m-chinh-luon" id="c-luon-o"><input type="checkbox" id="c-luon"><span>Bỏ vào và gửi sếp duyệt luôn</span></label>'      /* B59: file vào thẳng Chờ duyệt */
        /* B59 phần 2: người duyệt bỏ file thì chọn: chỉ mình tôi (mặc định), đã duyệt đưa vào kho công ty, hay gửi cho người khác kèm việc và hạn */
        +'<fieldset class="m-chinh-sd" id="c-sd-o" hidden><legend>Sau khi bỏ file</legend>'
          +'<label><input type="radio" name="c-sd" value="" checked><span>Chỉ mình tôi</span></label>'
          +'<label><input type="radio" name="c-sd" value="kho"><span>Đã duyệt, đưa vào kho công ty</span></label>'
          +'<label><input type="radio" name="c-sd" value="gui"><span>Gửi cho người khác</span></label>'
          +'<div class="m-chinh-sd-gui" id="c-sd-gui" hidden><div class="m-chinh-sd-ban" id="c-sd-ban" role="group" aria-label="Gửi cho ai"></div>'
            +'<input class="bv-o" id="c-sd-viec" type="text" maxlength="500" aria-label="Việc cần làm, không bắt buộc" placeholder="Việc cần làm (không bắt buộc)">'
            +'<label class="m-chinh-sd-han"><span>Hạn</span><input class="bv-o" id="c-sd-han" type="date" aria-label="Hạn, không bắt buộc"></label></div></fieldset>'
        +'<input type="file" id="c-up-o" multiple hidden tabindex="-1" aria-label="Chọn file để bỏ vào Drive">'
        +'<p class="bd-pb-mo">Kéo file thả vào bất cứ đâu trên trang này cũng được.</p><div class="m-chinh-up" id="c-up" role="status"></div><div id="c-nhan" role="status"></div>'
        +'<a class="bv-lien" id="c-ten-file" href="#/man/huong-dan/ten-chuan" hidden>Cách đặt tên file</a>')
      +THE(1,'<form class="m-chinh-f" data-f="tim" role="search"><div class="m-chinh-fh"><input class="bv-o" id="c-tim-o" name="q" type="text" autocomplete="off" maxlength="300" aria-label="Tìm tài liệu" placeholder="Tên khách hoặc tên giấy tờ">'
        +'<button type="submit" class="dna-nut hm-nut-chinh">Tìm</button></div><p class="bd-pb-mo">Gõ không dấu cũng được.</p><button type="button" class="bv-lien" id="c-gan" data-lam="gan-day" hidden></button>'
        /* B52: tìm theo tên chuẩn. Ba ô chọn nhanh (loại, khách, tháng) ghép với chữ gõ ở trên; chỉ hiện khi công ty đã phát bảng tên chuẩn */
        +'<div class="m-chinh-tc" id="c-tc" hidden><p class="bd-pb-mo">Hoặc chọn nhanh theo tên chuẩn:</p><div class="m-chinh-chip" id="c-tc-loai" role="group" aria-label="Loại giấy tờ"></div>'
        +'<input class="bv-o" id="c-tc-doi" name="doi" type="text" autocomplete="off" maxlength="60" list="c-tc-ds" aria-label="Tên khách hay đối tác" placeholder="Khách hay đối tác"><datalist id="c-tc-ds"></datalist>'
        +'<div class="m-chinh-fh"><select class="bv-o" id="c-tc-tu" name="tu" aria-label="Từ tháng"></select><select class="bv-o" id="c-tc-den" name="den" aria-label="Đến tháng"></select></div></div></form>')
    +'</ul>'
    +'<div class="bd-sao-o"><div class="bd-zoom"><canvas id="bd-hat" aria-hidden="true"></canvas>'
      +'<svg id="bd-sao" viewBox="0 0 '+W+' '+H+'" role="img" aria-label="Bản đồ bàn của bạn: bạn ở giữa, ba vòng tròn là ba việc hay làm, phía trên là công ty"></svg>'
      +NHAN(0)+NHAN(1)+NHAN(2,' (<span id="c-so">0</span>)')+NHAN(3)+'<span class="m-chinh-nhan tam" data-i="-1" id="c-ten" aria-hidden="true"></span></div></div>'
    +'<ul class="bd-cot phai">'
      /* B70: chỉ bàn người quản lý có thẻ này; số lấy từ bảng tổng quan máy chủ trả (tram.giao.ql) */
      +'<li class="m-chinh-dv" id="c-ql" style="--mau:var(--dna-p4)" hidden><section class="dna-the bd-pb" aria-labelledby="c-ql-t"><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i>'
        +'<h2 class="dna-nhan" id="c-ql-t">Quản lý</h2></span><p class="bd-pb-mo" id="c-ql-phu" aria-live="polite"></p>'
        +'<a class="dna-nut hm-nut-chinh" href="#/man/quan-ly">Mở màn Quản lý</a></section></li>'
      +THE(2,'<span class="bd-pb-ds" id="c-viec"></span><span class="bd-pb-mo" id="c-viec-phu"></span><a class="dna-nut hm-nut-chinh" href="#/man/viec">Xem việc của tôi<b class="bv-dem" id="c-viec-dem" hidden></b></a>','<em id="c-dem"></em>')
      /* B59: chỉ bàn người duyệt có thẻ này; nhấp sáng khi có file mới chưa xem */
      +'<li class="m-chinh-dv" id="c-dv" style="--mau:var(--dna-p3)" hidden><section class="dna-the bd-pb" aria-labelledby="c-dv-t"><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i>'
        +'<h2 class="dna-nhan" id="c-dv-t">Chờ duyệt (<span id="c-dv-so">0</span>)</h2>'+HOI('gui-duyet','Duyệt file')+'</span><p class="bd-pb-mo" id="c-dv-phu" aria-live="polite"></p>'
        +'<a class="dna-nut hm-nut-chinh" href="#/man/duyet">Mở màn Duyệt</a></section></li>'
      /* B146: nhờ khách đánh giá trên Google: nhân viên tự chép lời nhắn có link rồi dán gửi khách qua Zalo; máy không tự nhắn cho ai */
      +'<li class="m-chinh-dv" id="c-dg" style="--mau:var(--dna-p6)" hidden><section class="dna-the bd-pb" aria-labelledby="c-dg-t"><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i>'
        +'<h2 class="dna-nhan" id="c-dg-t">Nhờ khách đánh giá</h2></span><p class="bd-pb-mo">Thu mua xong, chép lời nhắn này rồi dán gửi khách qua Zalo. Không hứa quà, không xin số sao.</p>'
        +'<button type="button" class="dna-nut hm-nut-chinh" data-lam="dg-chep">Chép lời nhắn gửi khách</button></section></li>'
      +'<li class="m-chinh-can" style="--mau:var(--dna-p5)"><section aria-labelledby="c-can-t"><span class="bd-pb-dau"><h2 class="dna-nhan" id="c-can-t">Cần bạn làm</h2>'+HOI('viec','Cần bạn làm')+'</span><ul id="c-can"></ul></section></li>'
    +'</ul></div>'
  +'<aside class="dna-the bd-pb m-chinh-tra" id="c-tra" aria-live="polite" aria-label="Trợ lý trả lời" hidden></aside></div>';
/* ---------- đồ thị: lõi, ba nút việc, nút công ty; mỗi tia một thứ thật ---------- */
function sao(t){const B=HM.bv,v=B.viec(t),len=C.up.tt==='gui'||C.up.tt==='dang',da=C.up.tt==='xong'&&!C.up.het;      /* B50: đang đưa file lên thì chốt sáng chạy từ lõi ra vòng Drive; vừa lên xong thì vòng sáng xanh có dấu ✓ */
  const tia=[B.tep(t).map(x=>({lop:x.o==='duyet'?'ok':'tep',r:2.6,ten:x.ten})),
    (t.nhan||[]).filter(x=>x&&x.ten).map(x=>({lop:'tep',r:2.6,ten:'Đã lấy về: '+x.ten})),
    v.dsLam.map(x=>({lop:'ok',r:3.4,ten:'Trợ lý đang làm: '+B.tenViec(x)})).concat(v.dsCho.map(x=>({lop:'cho',r:2.8,ten:'Chờ tới lượt: '+B.tenViec(x)})),v.dsXong.map(x=>({lop:'ky',r:2.4,ten:'Đã xong: '+B.tenViec(x)}))),[]];
  let o='<defs><radialGradient id="bd-tam"><stop offset="0" stop-color="#fff" stop-opacity=".85"/><stop offset=".3" stop-color="#ffd9a8" stop-opacity=".28"/><stop offset="1" stop-color="#ff9f43" stop-opacity="0"/></radialGradient></defs><g class="bd-troi">'
    +'<circle cx="'+CX+'" cy="'+CY+'" r="70" fill="url(#bd-tam)"/>';
  NUT.forEach((n,i)=>{const ok=!i&&da;o+=HM.cd.svgNut({i,a:n.x<CX?Math.PI:0,xoe:.8,x:n.x,y:n.y,cx:CX,cy:CY,mau:ok?'var(--dna-ok)':n.mau,r:n.r,dai:1.05,lop:'m-'+n.ma+(ok?' xong':''),tia:tia[i],
    dong:i===2&&v.lam>0||!i&&len,chu:i===2?String(v.mo):ok?'✓':'',
    trong:ok?'':n.icon?HM.icon(n.icon,'m-chinh-ic').replace('<svg ','<svg x="'+(n.x-12)+'" y="'+(n.y-12)+'" width="24" height="24" '):i===3?'<circle class="bd-diem '+(HM.daNoi(C.s)?'ok':'tat')+'" cx="'+n.x+'" cy="'+n.y+'" r="4.5"/>':''})});
  (t.tac_nhan||[]).forEach((a,i,A)=>{const g=i*2*Math.PI/Math.max(1,A.length)+.4,r=26+(i%2)*12;      /* trợ lý của bàn: chấm nhỏ quanh lõi */
    o+='<circle class="bd-diem ok" cx="'+(CX+r*Math.cos(g)).toFixed(1)+'" cy="'+(CY+r*Math.sin(g)).toFixed(1)+'" r="4.2"><title>'+HM.esc('Trợ lý '+(i+1)+(a&&a.viec?': '+a.viec:''))+'</title></circle>'});
  return o+'</g>'}
/* dòng chữ dưới mỗi nút và vòng vẽ: cảnh dùng chung của Bàn Việc (HM.bv.canh, HM.bv.datNhan trong _chung.js) */
const datNhan=()=>HM.bv.datNhan(C.goc,{W,H},i=>i<0?{x:CX,y:CY+82}:{x:NUT[i].x,y:NUT[i].y+(i===3?0:(NUT[i].tren?-1:1)*(NUT[i].r+14)),tren:NUT[i].tren});
const chay=()=>{if(C.canh)C.canh.chay()};
/* rê chuột hay Tab tới nút, dòng chữ, thẻ: cả bộ ba cùng sáng */
function soi(i){C.D.tieu=i;C.goc.querySelectorAll('.tieu').forEach(n=>n.classList.remove('tieu'));if(i>=0)C.goc.querySelectorAll('[data-i="'+i+'"]').forEach(n=>n.classList.add('tieu'))}
/* thẻ của nút i lóe sáng một nhịp (vừa có tin về nút đó) */
function loe(i){C.D.loe[i]=performance.now();const li=C.goc&&C.goc.querySelector('.bd-cot>li[data-i="'+i+'"]');if(!li)return;li.classList.remove('loe');void li.offsetWidth;li.classList.add('loe')}
/* ---------- vẽ theo trạng thái ---------- */
function ve(s){C.s=s;const t=(s&&s.tram)||{},B=HM.bv,v=B.viec(t),ten=HM.tenGoi(t);
  $('c-chao').textContent='Chào anh/chị'+(ten?' '+ten:'');$('c-ten').textContent=(ten||'Bàn của bạn').toUpperCase();
  /* vừa lên bản mới: các dòng thay đổi của những bản người dùng chưa xem */
  const cu=+t.ban_da_xem||0,pb=+t.phien_ban||0,td=t.thay_doi||{},moi=cu&&cu<pb?Object.keys(td).map(Number).filter(n=>n>cu&&n<=pb).sort((a,b)=>b-a).reduce((ra,n)=>ra.concat(td[n]||[]),[]).filter(x=>typeof x==='string'&&x).slice(0,4):[];
  HM.dat($('c-moi'),moi.length?'<section class="dna-the bd-pb m-chinh-moi" style="--mau:var(--dna-p3)"><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">Bàn Việc vừa có bản mới</h2></span><ul>'
    +moi.map(x=>'<li>'+HM.esc(x)+'</li>').join('')+'</ul><button type="button" class="dna-nut" data-lam="da-hieu">Đã hiểu</button></section>':'');
  /* B50: file đã chép vào thư mục Drive; Bàn Việc trên máy kể ở up_drive khi Drive đẩy xong hay không đẩy được. Khớp theo mã lượt (ma) máy
     cấp lúc nhận file, không theo tên: một file cùng tên của lần trước không làm lượt này thành "đã lên". Còn file chờ thì chưa báo xong. */
  let hong=false;(t.up_drive||[]).forEach(x=>{const ten=x&&C.doi.get(x.ma);if(!ten||x.tt!=='xong'&&x.tt!=='loi')return;C.doi.delete(x.ma);
    if(x.tt==='loi'){C.up.loi.push(HM.ngan(ten,40)+': '+HM.loiDoc(x.cau));hong=true}});
  if(!C.gui){if(hong)datUp('loi');else if(C.up.tt==='dang'&&!C.doi.size)datUp('xong')}
  veChua(t);if(C.cho.length&&!C.gui&&t.bo_file&&t.bo_file.san){const ds=C.cho.splice(0);setTimeout(()=>dua(ds),0)}      /* B63: sửa xong thì tự bỏ tiếp file đang chờ */      /* còn đang gửi thì chỉ ghi lỗi: dua() bày khi gửi hết */
  HM.dat($('c-nhan'),HM.td.the(t));      /* B87: chỉ một dòng tóm tắt lần gửi gần nhất (hay đang chờ công ty nhận); từng file ở màn Tài liệu của tôi */
  if(HM.dat($('bd-sao'),sao(t)))HM.cd.gan(C.D,$('bd-sao'));
  if(C.D.tieu>=0)soi(C.D.tieu);
  C.D.chu=v.dsLam.concat(v.dsCho).map(B.tenViec).concat(B.tep(t).map(x=>x.ten)).filter(Boolean).slice(0,14).map(x=>HM.ngan(x,30));
  /* thẻ Việc của tôi: việc trợ lý đang làm (chấm nhấp nháy) rồi việc chờ tới lượt, tối đa ba dòng */
  /* B73: có việc cần bạn làm thì thẻ kể hai việc gấp nhất kèm nhãn, nút mang chấm số; cùng nguồn với khối Cần bạn làm của màn Việc của tôi */
  const dong=v.dsLam.map(x=>[x,'ok chay']).concat(v.dsCho.map(x=>[x,'cho'])).slice(0,3),gap=B.vc(t).can,cd=$('c-viec-dem');
  cd.hidden=!gap.length;cd.textContent=gap.length||'';cd.parentNode.setAttribute('aria-label','Xem việc của tôi'+(gap.length?', '+gap.length+' việc cần bạn làm':''));
  HM.dat($('c-viec'),gap.length?gap.slice(0,2).map(i=>'<span><i class="dna-cham '+(i.chip[0]==='moi'?'ok':i.chip[0])+'" aria-hidden="true"></i><span>'+HM.esc(i.ten)+' <em class="m-v-chip '+i.chip[0]+'">'+HM.esc(i.chip[1])+'</em></span></span>').join(''):dong.length?dong.map(d=>'<span><i class="dna-cham '+d[1]+'" aria-hidden="true"></i>'+HM.esc(B.tenViec(d[0]))+'</span>').join(''):'<span class="hm-mo">Chưa có việc nào được giao.</span>');
  $('c-viec-phu').textContent=v.mo?(v.lam?'Trợ lý đang làm '+v.lam+' việc':'Trợ lý chưa bắt đầu')+(v.cho?', '+v.cho+' việc chờ tới lượt.':'.'):v.xong?'Đã xong '+v.xong+' việc.':'';
  $('c-dem').textContent=v.mo+' việc';HM.cd.demSo($('c-so'),v.mo);
  /* cần bạn làm: dòng mới so với lần vẽ trước thì trượt vào */
  const can=B.canLam(t,3),cuCan=C.can;C.can=can.map(c=>c.cau);
  HM.dat($('c-can'),can.length?can.map(c=>'<li class="dna-the bd-pb'+(cuCan&&cuCan.indexOf(c.cau)<0?' moi':'')+'"><span>'+HM.esc(c.cau)+'</span>'+(c.dv?'<button type="button" class="dna-nut" data-lam="dv-sua" data-tep="'+HM.esc(c.dv)+'" data-khoa="dv-sua:'+HM.esc(c.dv)+'">'+HM.esc(c.nut)+'</button>'
    :c.tep?'<button type="button" class="dna-nut" data-lam="mo-tep" data-tep="'+HM.esc(c.tep)+'">'+HM.esc(c.nut)+'</button>'
    :'<a class="dna-nut" href="#/man/'+c.den+'">'+HM.esc(c.nut)+'</a>')+'</li>').join(''):'<li class="dna-the bd-pb"><span class="bv-phu">Hôm nay không có gì cần làm.</span></li>');
  /* công ty vừa giao việc, trợ lý vừa làm xong, file vừa về: hạt chạy từ Công ty xuống lõi rồi nút đó lóe sáng */
  const dem={mo:v.mo,xong:v.xong,nhan:(t.nhan||[]).length},tr=C.truoc;C.truoc=dem;
  if(tr&&(dem.mo>tr.mo||dem.xong>tr.xong)){HM.cd.ban(C.D,3,-1,()=>loe(2));      /* B53: kèm một dòng báo nhẹ ở đáy trang, không bật hộp chặn */
    HM.bao(dem.xong>tr.xong?'Trợ lý vừa làm xong một việc. Bấm Việc của tôi để xem kết quả.':'Công ty vừa giao việc mới. Trợ lý tự làm, bạn không phải bấm gì.','',9000)}
  if(tr&&dem.nhan>tr.nhan)HM.cd.ban(C.D,3,-1,()=>loe(1));
  veDv(t);veQl(t);$('c-dg').hidden=!t.danh_gia;
  const gan=ganDay().filter(ma=>B.tep(t).some(f=>f.ma===ma)).length;$('c-gan').hidden=!gan;$('c-gan').textContent='Gần đây đã mở ('+gan+')';
  HM.$('bv-hoi').classList.toggle('dang',v.lam>0);      /* trợ lý đang làm việc: biểu tượng ở ô hỏi thở */
  /* B52: chip loại theo bảng tên chuẩn; gợi ý khách và tháng lấy từ chính các file đúng chuẩn của bàn (chỉ thứ có thật) */
  const dm=B.tc(t),e=HM.esc,chuan=dm?B.tep(t).map(f=>B.tach(f.ten)).filter(Boolean):[];$('c-tc').hidden=$('c-ten-file').hidden=!dm;      /* B56: chưa có bảng tên chuẩn (hay công ty tắt) thì lối sang mục đặt tên file cũng ẩn */
  if(dm){HM.dat($('c-tc-loai'),dm.loai.map(x=>'<button type="button" class="dna-nut'+(C.loai===x.ma?' chon':'')+'" data-lam="tc-loai" data-ma="'+e(x.ma)+'" aria-pressed="'+(C.loai===x.ma)+'">'+e(x.ten)+'</button>').join(''));
    HM.dat($('c-tc-ds'),[...new Set(chuan.map(p=>B.tachTu(p.doi.split('_')[0])))].sort().slice(0,60).map(x=>'<option value="'+e(x)+'">').join(''));
    const th=[...new Set(chuan.map(p=>p.ngay.slice(0,7)))].sort().reverse().slice(0,36).map(x=>'<option value="'+x+'">'+x.slice(5)+'/'+x.slice(0,4)+'</option>').join('');
    [['tu','Từ tháng'],['den','Đến tháng']].forEach(k=>{const o=$('c-tc-'+k[0]),g=o.value;if(HM.dat(o,'<option value="">'+k[1]+'</option>'+th))o.value=g})}
  datNhan();chay()}
/* ---------- B59: gửi duyệt và duyệt ----------
   Nhân viên: file vừa bỏ (công ty đã nhận) và kết quả tìm có dòng trạng thái duyệt và nút "Gửi sếp duyệt" hay "Sửa và gửi lại" (HM.bv.dvHtml).
   Sếp vừa duyệt hay trả lại một file của bạn: hạt chạy từ Công ty xuống lõi, thẻ Tìm lóe sáng, một dòng báo ở đáy trang.
   Người duyệt (t.duyet): thẻ Chờ duyệt (N) ở cột phải, nhấp sáng khi có file mới chưa xem (khoá bv-dv-thay, màn Duyệt ghi); mỗi quyết định
   máy chủ đã ghi nhận thì hạt chạy từ lõi lên Công ty (đang có màn phủ thì chờ tới lúc về trang chính). */
function veDv(t){const B=HM.bv,d=t.duyet,li=$('c-dv');
  const kq={};B.tep(t).forEach(f=>{if(f.kq&&(f.kq.q==='duyet'||f.kq.q==='tra'))kq[f.ma]=[f.kq.q,f.kq.luc,f.ten,f.kq.ly]});
  if(C.kq)Object.keys(kq).filter(m=>!C.kq[m]||C.kq[m][1]!==kq[m][1]).slice(0,1).forEach(m=>{const k=kq[m];HM.cd.ban(C.D,3,-1,()=>loe(1),12);
    HM.bao(k[0]==='duyet'?'Sếp đã duyệt “'+HM.ngan(k[2],40)+'”.':'Sếp trả lại “'+HM.ngan(k[2],40)+'”: '+(k[3]||'không ghi lý do')+'. Bấm Sửa và gửi lại ở mục Cần bạn làm.',k[0]==='duyet'?'':'cho',9000)});
  C.kq=kq;li.hidden=!d;$('c-luon-o').hidden=!!d;if(d)$('c-luon').checked=false;veSd(t);
  if(!d)return;
  const cho=(d.ds||[]).filter(x=>!x.kq),thay=B.dvThay(),moi=cho.filter(x=>!thay.has(x.tep+':'+x.sha)).length,nhan=(d.tra||[]).filter(x=>x.tt==='nhan').length;
  $('c-dv-so').textContent=cho.length;li.classList.toggle('nhap',moi>0);
  $('c-dv-phu').textContent=moi?moi+' file mới chưa xem. Bấm Mở màn Duyệt để xem trước và duyệt.':cho.length?'Còn '+cho.length+' file chờ bạn quyết định.':'Không có file nào chờ bạn duyệt. Nhân viên gửi file cho bạn duyệt thì file hiện ở đây.';
  if(C.dvNhan!=null&&nhan>C.dvNhan){if(C.dung)C.hatCty=true;else HM.cd.ban(C.D,3,1,null,12)}
  C.dvNhan=nhan}
/* B70: thẻ Quản lý: cần quyết mấy mục, trễ hạn mấy việc; nhấp sáng khi có việc trễ hạn hay mục cần quyết */
function veQl(t){const g=(t&&t.giao)||{},q=g.ql,li=$('c-ql');li.hidden=!HM.gv.laQL(t);if(li.hidden)return;
  if(!q){$('c-ql-phu').textContent='Đang lấy dữ liệu từ công ty…';li.classList.remove('nhap');return}
  const c=q.can,can=(c.duyet||[]).length+c.cho_nhan.length+c.tra.length+c.chuyen_nhieu.length+(c.giup||[]).length+(c.ban_cu||[]).length,tre=q.chay.tre_han.length;
  li.classList.toggle('nhap',can+tre>0);
  $('c-ql-phu').textContent=(can?'Cần bạn quyết: '+can+' mục. ':'Không có gì cần bạn quyết. ')+q.chay.tong+' việc đang chạy'+(tre?', '+tre+' việc trễ hạn.':'.')}
/* B59 phần 2: khối chọn của người duyệt (máy chủ ghi sep_day.sep và danh sách bàn gửi được). Chỉ vẽ lại ô chọn bàn khi danh sách đổi, giữ ô đã đánh dấu. */
function veSd(t){const sd=t.sep_day,o=$('c-sd-o'),la=!!(sd&&sd.sep),nhan=((sd||{}).nhan||[]).map(x=>x.ma);
  /* file sếp vừa gửi cho bàn này: hạt từ Công ty xuống lõi, vòng Việc của tôi lóe, một dòng báo */
  if(C.sdNhan){const moi=((sd||{}).nhan||[]).find(x=>C.sdNhan.indexOf(x.ma)<0);if(moi){HM.cd.ban(C.D,3,-1,()=>loe(2),12);
    HM.bao(moi.tu+' vừa gửi cho bạn “'+HM.ngan(moi.ten,40)+'”'+(moi.viec?'. Việc: '+HM.ngan(moi.viec,60):'')+'. Xem ở Việc của tôi.','',9000)}}
  C.sdNhan=nhan;o.hidden=!la;if(!la)return;
  const ds=sd.ban||[],k=ds.join('|');if(C.sdBan===k)return;C.sdBan=k;
  const da=new Set([...o.querySelectorAll('#c-sd-ban input:checked')].map(x=>x.value));
  HM.dat($('c-sd-ban'),ds.length?ds.map(b=>'<label><input type="checkbox" value="'+HM.esc(b)+'"'+(da.has(b)?' checked':'')+'><span>'+HM.esc(b)+'</span></label>').join(''):'<p class="bv-phu">Chưa có ai để gửi.</p>')}
/* lựa chọn lúc bắt đầu bỏ file: null (chỉ mình tôi), hay thân phiếu sep-day cho từng file */
function chonSd(){const o=$('c-sd-o');if(o.hidden)return null;const l=(o.querySelector('input[name=c-sd]:checked')||{}).value;if(!l)return null;
  if(l==='kho')return{lenh:'kho'};
  return{lenh:'gui',den:[...o.querySelectorAll('#c-sd-ban input:checked')].map(x=>x.value),viec:$('c-sd-viec').value.trim(),han:$('c-sd-han').value}}
/* B57: chặng của từng file vừa bỏ, Bàn Việc trên máy tính từ danh sách file công ty ghi cho bàn (tram/bo_file.py); mới nhất trước */
const CHANG=['drive','nhan','tim'],vua=t=>(t.up_drive||[]).filter(x=>x&&(CHANG.indexOf(x.chang)>=0||x.chang==='mat')).reverse();      /* mat: file đã rời thư mục Đang làm */
/* ---------- B50: bỏ file vào Drive ngay trong trang ----------
   Người dùng tự bấm Chọn file hay tự kéo thả. Mỗi file đi ba chặng: gửi cho Bàn Việc trên máy (gui: thanh tiến trình là phần đã gửi thật), máy chép
   vào thư mục Drive của bạn và Drive đẩy lên (dang: vạch chạy, vì Drive không báo phần trăm), rồi xong hay loi.
   C.up = {tt, ten, thu, loi: [câu lỗi], het} là dòng đang bày; C.doi (Map mã lượt → tên) là các file máy đã nhận, đang chờ Drive đẩy xong;
   C.gui đúng suốt lúc một loạt file còn đang gửi (khoá riêng, không suy từ dòng đang bày).
   Hai thứ này sống qua lần dựng lại trang chính (màn chặn hiện rồi tắt): lượt gửi dở vẫn chạy tiếp, không lẫn với lượt sau. */
function veUp(){const u=C.up,cho=u.tt==='gui'||u.tt==='dang';if(!C.goc)return;
  HM.dat($('c-up'),!u.tt?'':u.tt==='loi'?u.loi.map(x=>'<p class="bv-loi">'+HM.esc(x)+'</p>').join('')
    :'<p'+(cho?'':' class="bv-tot"')+'>'+(cho?'Đang đưa lên Drive: ':'✓ Đã lên Drive: ')+HM.esc(HM.ngan(u.ten,40)+(u.thu||''))+'</p>'
      +(cho?'<div class="m-chinh-tt'+(u.tt==='dang'?' cho':'')+'" role="progressbar" aria-label="Tiến trình đưa file lên Drive"><i></i></div>':''))}
/* B63: ô Bỏ file báo ngay khi chưa bỏ được (trước khi chọn file), kèm nút sửa đúng của bước Drive đang vướng; file đã chọn lúc đó giữ lại "chờ bỏ" */
const NUT_LD=(n,chinh)=>n&&n.lenh?'<button type="button" class="dna-nut'+(chinh?' hm-nut-chinh':'')+'" data-lam="ld" data-lenh="'+HM.esc(n.lenh)+'">'+HM.esc(n.nhan||'')+'</button>':'';
function veChua(t){const el=$('c-bo-chua'),b=t.bo_file;if(!el)return;if(!b||b.san){el.hidden=true;HM.dat(el,'');return}
  HM.dat(el,'<p class="bv-loi">'+HM.esc(HM.loiDoc(b.cau))+'</p>'
    +(b.giu?'<p class="bv-phu">Bạn vẫn bỏ file được: Bàn Việc giữ file trên máy, Drive sẵn sàng thì tự bỏ vào và báo bạn.'+(b.cho?' Đang giữ '+(+b.cho)+' file.':'')+'</p>':'')      /* B68 phần 2 */
    +(C.cho.length?'<p class="bv-phu">'+C.cho.length+' file đang chờ bỏ: sửa xong Bàn Việc tự bỏ tiếp, bạn không phải chọn lại.</p>':'')
    +'<div class="bv-hang">'+NUT_LD(b.nut,true)+NUT_LD(b.nut_phu)+(b.thu_lai?NUT_LD({lenh:'thu-lai',nhan:'Kiểm tra lại'}):'')+'</div>');el.hidden=false}
/* đổi chặng: ghi dòng trạng thái; bắt đầu gửi thì một loạt hạt từ lõi ra vòng Drive, lên xong thì loạt hạt lớn rồi thẻ lóe, vòng giữ dấu ✓ mười giây.
   Chờ Drive quá 5 phút mà máy không kể gì: nói thật là chưa rõ và chỉ lối tự xem, không để vạch chạy mãi. */
function datUp(tt){clearTimeout(C.henUp);C.up.tt=tt;C.up.het=false;veUp();
  if(tt==='loi')HM.bao(C.up.loi[C.up.loi.length-1],true);
  if(tt==='dang')C.henUp=setTimeout(()=>{C.doi.clear();C.up.loi.push('Drive chưa báo đã đẩy xong '+HM.ngan(C.up.ten,40)+'. Bấm "Mở Drive của tôi" để xem file đã lên chưa.');doiUp('loi')},300000);
  if(!C.goc)return;
  if(tt==='gui')HM.cd.ban(C.D,0,1);
  if(tt==='xong'){HM.cd.ban(C.D,0,1,()=>loe(0),14);C.henUp=setTimeout(()=>{C.up.het=true;if(C.goc&&C.s)ve(C.s)},10000)}}
const doiUp=tt=>{datUp(tt);if(C.goc&&C.s)ve(C.s)};
/* B52: tên chưa đúng chuẩn mà đoán được tên chuẩn (HM.bv.goiYTen) thì hỏi từng file trước khi đưa lên. Trang không tự đổi: người dùng bấm
   "Dùng tên này" thì file lên Drive với tên gợi ý, bấm "Giữ tên cũ" thì lên với tên cũ. Không đoán được thì không hỏi. */
async function tenChuan(ds){const dm=HM.bv.tc(C.api.ban()),ra=[],hai=n=>('0'+n).slice(-2);if(!dm)return ds;
  for(const f of ds){const d=new Date(f.lastModified||Date.now()),g=HM.bv.goiYTen(f.name,dm,d.getFullYear()+'-'+hai(d.getMonth()+1)+'-'+hai(d.getDate()));
    ra.push(g&&await HM.hoi('Tên file “'+f.name+'” chưa theo cách đặt tên của công ty. Tên gợi ý: '+g,'Dùng tên này','Giữ tên cũ')?new File([f],g,{type:f.type,lastModified:f.lastModified}):f)}
  return ra}
/* đưa lần lượt từng file; một file hỏng thì ghi lỗi của nó rồi đưa tiếp file sau. Gửi hết mới sang chờ Drive (ve() báo xong khi không còn file chờ). */
async function dua(ds){if(!ds.length)return;if(C.gui)return HM.bao('Đang đưa file trước lên. Chờ một chút rồi chọn tiếp.');
  const bf=(C.api.ban()||{}).bo_file;if(bf&&bf.san===false&&!bf.giu){      /* B68 phần 2: bf.giu thì máy giữ file chờ Drive, cứ gửi */C.cho.push(...ds);veChua(C.api.ban());HM.bao('Chưa bỏ được: '+HM.loiDoc(bf.cau)+' File đã chọn được giữ lại, sửa xong tự bỏ tiếp.',true);return}
  const luon=$('c-luon').checked,sd=chonSd();      /* B59: lựa chọn lúc bắt đầu gửi; đổi giữa chừng không làm loạt này lẫn lộn */
  if(sd&&sd.lenh==='gui'&&!sd.den.length){HM.bao('Chọn người nhận trước, hay chọn Chỉ mình tôi.',true);return}
  C.gui=true;ds=await tenChuan(ds);const u=C.up={tt:'',loi:[]},n=ds.length;let giu=0;
  for(let i=0;i<n;i++){const ten=ds[i].name;u.ten=ten;u.thu=n>1?' ('+(i+1)+'/'+n+')':'';doiUp('gui');
    const r=await C.api.up(ds[i],p=>{const b=C.goc&&C.goc.querySelector('#c-up .m-chinh-tt');if(b){b.setAttribute('aria-valuenow',Math.round(p*100));b.firstChild.style.width=Math.round(p*100)+'%'}},luon);
    /* máy nhận rồi mà không cấp mã lượt thì không có gì để khớp: nói chưa rõ, không đoán theo tên */
    if(r&&r.cho){C.cho.push(ds[i]);u.loi.push(HM.ngan(ten,40)+': '+HM.loiDoc(r.loi)+' File được giữ lại, sửa xong tự bỏ tiếp.')}
    else if(!r||!r.ok)u.loi.push(HM.ngan(ten,40)+': '+HM.loiDoc(r&&r.loi));
    else if(r.tt==='cho-drive')giu++;      /* B68 phần 2: máy giữ file chờ Drive, tự bỏ vào sau; phiếu gửi sếp chưa làm cho file này */
    else if(r.tt!=='xong'&&(r.ma==null||r.ma===''))u.loi.push(HM.ngan(ten,40)+': Chưa rõ file đã lên Drive chưa. Bấm "Mở Drive của tôi" để xem.');
    else{if(r.tt!=='xong')C.doi.set(r.ma,String(r.ten||ten));if(n===1)u.ten=String(r.ten||ten);
      /* B59 phần 2: phiếu theo tên file vừa bỏ; máy chủ làm khi đã nhận file (thường chừng một phút) */
      if(sd){const k=await C.api.lam('sep-day',Object.assign({ten:String(r.ten||ten)},sd));if(!k||!k.ok)u.loi.push(HM.ngan(ten,40)+': '+HM.loiDoc(k&&k.loi))}}}
  C.gui=false;if(n>1){u.ten=n+' file';u.thu=''}if(luon&&n>u.loi.length+giu)u.thu=(u.thu||'')+', đã vào Chờ duyệt';
  if(sd&&n>u.loi.length+giu){u.thu=(u.thu||'')+(sd.lenh==='kho'?', sẽ vào kho công ty':', sẽ gửi cho '+sd.den.join(', '));HM.cd.ban(C.D,3,1)}
  if(n>u.loi.length+giu)HM.td.batDau();      /* B87: có file lên Drive: thẻ chờ công ty nhận */
  doiUp(u.loi.length?'loi':giu===n?'':'dang');
  if(giu&&!u.loi.length)HM.bao('Đã giữ '+giu+' file trên máy này. Google Drive sẵn sàng là Bàn Việc tự bỏ vào và báo bạn.'+(sd?' Chọn gửi sếp lại sau khi file đã vào Drive.':''),'cho',true)}
/* ---------- hỏi trợ lý, tìm tài liệu: một thẻ trả lời trượt vào từ phải ---------- */
const DS=(ten,dong)=>dong.length?'<h3 class="dna-nhan">'+ten+'</h3><ul class="bv-ds">'+dong.join('')+'</ul>':'';
/* B52: file đúng chuẩn hiện tên tách ba phần có màu (loại, khách, ngày), dòng phụ đọc bằng lời; file tên tự do hiện như cũ */
function TEN(f,dm){const B=HM.bv,e=HM.esc,p=f.chuan,l=p&&dm&&dm.loai.find(x=>B.lien(x.ma)===B.lien(p.loai)||B.lien(x.ten)===B.lien(p.loai)),n=p&&p.ngay.split('-');
  return(p?B.tenMau(p):e(f.ten))
    +'<small>'+e((p?[l?l.ten:'',B.tachTu(p.doi),n[2]+'/'+n[1]+'/'+n[0]]:[]).concat(B.NGAN[f.o]||[]).filter(Boolean).join(' · '))+'</small>'}
/* B53: mỗi dòng kết quả là một bản xem trước: tên, loại · khách · ngày · thư mục, đường dẫn ngắn và lần sửa gần nhất; hai nút Mở và Hỏi trợ lý về file này.
   Câu trả lời hiện dần từng chữ bằng CSS (chữ thật có đủ trong trang ngay từ đầu), kèm dòng Nguồn và nút "Chưa đúng" (vòng học B46). */
function veTra(moi){const r=C.tra,el=$('c-tra'),e=HM.esc,now=(C.api.ban().now)||Date.now()/1000;if(!r){el.hidden=true;return}
  const tieu=r.kieu==='tim'?'Kết quả tìm':r.kieu==='gan'?'Gần đây đã mở':'Trợ lý trả lời';
  HM.dat(el,'<span class="bd-pb-dau"><i class="dna-cham ok" aria-hidden="true"></i><h2 class="dna-nhan">'+tieu+'</h2>'+HOI(r.kieu==='hoi'?'hoi-tro-ly':'tim',tieu)
    +'<button type="button" class="dna-nut" data-lam="dong-tra">Đóng</button></span><p class="m-chinh-cau">'+e(r.q)+'</p>'
    +(r.tl?'<p class="m-chinh-tl">'+r.tl.split(' ').map((w,i)=>'<span style="animation-delay:'+Math.min(i*30,1500)+'ms">'+e(w)+'</span>').join(' ')+'</p>':'')
    +(r.buoc&&r.buoc.length?'<ol class="m-hd-buoc m-chinh-buoc">'+r.buoc.map(x=>'<li>'+e(x)+'</li>').join('')+'</ol>':'')      /* B131: câu "làm sao": các bước đánh số */
    +(r.goi?'<ul class="m-tg-ds m-chinh-thu">'+r.goi.map(x=>'<li>'+e(x)+'</li>').join('')+'</ul><div class="bv-hang"><button type="button" class="dna-nut" data-lam="hoi-o">Hỏi trợ lý</button></div>':'')
    +DS(r.khac?'Của bạn':'Trên Drive của bạn',r.tai.map(f=>{const g=HM.bv.tep(C.api.ban()).find(x=>x.ma===f.ma);if(g)f=Object.assign({},f,g);const dv=HM.bv.dvHtml(f,C.api.ban());      /* B59: trạng thái mới nhất, kể cả sau khi bấm gửi */
      return'<li><span>'+TEN(f,r.dm)+'<small>'+e('Drive của bạn › '+(HM.bv.NGAN[f.o]||'Ngoài ba thư mục')+(f.tu?' · sửa '+HM.truoc(f.tu,now):''))+'</small>'+dv.chu+'</span>'
      +'<div class="bv-hang"><button type="button" class="dna-nut" data-lam="mo-tep" data-tep="'+e(f.ma)+'">Mở</button><button type="button" class="dna-nut" data-lam="hoi-tep" data-tep="'+e(f.ma)+'">Hỏi trợ lý về file này</button>'+dv.nut+'</div></li>'}))
    +(r.khac&&HM.xin?HM.xin.ketQua(r.khac):'')
    +(r.nguon?'<p class="bv-phu m-chinh-nguon">Nguồn: '+e(r.nguon)+'.</p>':'')
    +(r.kieu==='hoi'?'<div class="m-chinh-sai"><span class="bv-phu">Trợ lý trả lời chưa đúng?</span><button type="button" class="dna-nut bv-sai" data-lam="chua-dung">Chưa đúng</button></div>':''));
  el.hidden=false;if(moi){el.classList.remove('vao');void el.offsetWidth;el.classList.add('vao')}}
/* B43: hệ thống không lấy file hộ ai, nên không còn đường xin tài liệu ở công ty về máy. Tìm chỉ dò trong danh sách file của chính bạn mà máy đã biết;
   ba câu gợi ý trả lời ngay từ trạng thái của máy. Câu gõ tự do chưa có ai trả lời: nói thật, không giả vờ đang hỏi. */
/* B72: báo công ty câu vừa gõ ở ô Tìm và file mở từ kết quả đó, để ô tìm của công ty học cách mọi người gọi tên giấy tờ. Chỉ câu đã gõ và tên file
   của chính bạn, không có nội dung file. Gửi im lặng: hỏng thì thôi, việc tìm không chờ nó. */
function baoTim(t){try{Promise.resolve(HM.api.lam('ho-so',Object.assign({lenh:'bao-tim'},t))).catch(()=>{})}catch(e){}}
function baoLay(ma){const f=C.tra&&C.tra.cau&&C.tra.tai.find(x=>x.ma===ma);if(f)baoTim({lay:f.ten})}
function hoi(q,ma,kieu,bo,tep){const t=C.api.ban(),B=HM.bv,r=C.tra={q,kieu:kieu||'hoi',tl:'',tai:[],dm:B.tc(t),nguon:'',goi:null};
  /* B80: tìm cả ở người khác (công ty trả tên, bộ phận, người duyệt; tài liệu kín chỉ ghi bộ phận). Câu hỏi trợ lý "... ở đâu" cũng hỏi như vậy */
  /* B130: câu hỏi về chính hệ thống (đếm file, file mới nhất, chờ duyệt, việc, kỹ năng, cách dùng): trả lời từ dữ liệu thật của bàn (man/_hoi.js), không hỏi công ty */
  const he=r.kieu==='hoi'&&!ma&&HM.hoiHe?HM.hoiHe.tra(q,t,t.now):null;
  const qk=he?'':r.kieu==='tim'?(bo&&bo.q)||'':r.kieu==='hoi'&&!ma&&HM.xin?HM.xin.cau(q):'';if(qk&&HM.xin)r.khac={q:qk,loc:'',dang:true,kq:[],mo:'',da:{}};
  if(kieu==='gan'){const ds=B.tep(t);r.tai=ganDay().map(m=>ds.find(f=>f.ma===m)).filter(Boolean).map(f=>Object.assign({chuan:B.tach(f.ten)},f))}
  else if(he){r.tl=he.tl;r.nguon=he.nguon;r.buoc=he.buoc||null;r.tai=he.tai.map(f=>Object.assign({chuan:B.tach(f.ten)},f))}
  else if(ma&&TRA[ma]){r.tl=TRA[ma](t,tep);r.nguon=NGUON[ma];const f=tep&&B.tep(t).find(x=>x.ma===tep);if(f)r.tai=[Object.assign({chuan:B.tach(f.ten)},f)]}      /* hỏi về một file: kèm chính dòng file đó để bấm Mở */
  else{r.tai=B.tim(B.tep(t),bo||{q:r.kieu==='hoi'&&qk||q},r.dm).slice(0,bo?8:5);HM.cd.ban(C.D,1,-1);      /* B130: câu "... ở đâu" tìm theo phần tên giấy tờ */
    r.cau=kieu==='tim'&&bo?bo.q:'';if(r.cau&&r.cau!==C.cauBao){C.cauBao=r.cau;baoTim({cau:r.cau,ten:r.tai.map(f=>f.ten)})}
    if(r.tai.length){if(r.kieu==='hoi'){r.tl='Em tìm theo tên file và thấy '+r.tai.length+' file dưới đây.'+(qk&&HM.hoiHe?' File đầu tiên nằm ở '+HM.hoiHe.o(r.tai[0])+' trên Drive của bạn. Bấm Mở để xem.':'');r.nguon='tên file trên Drive của bạn'}}
    else{r.tl=(kieu==='tim'?(B.tep(t).length?'Không thấy file nào của bạn có tên như vậy.'      /* B131: nói vì sao không ra và làm gì tiếp */
        :'Drive của bạn chưa có file nào nên chưa tìm được. Bấm nút Bỏ file vào Drive, chọn file, vài phút sau tìm lại.'):'Em chưa hiểu câu này. Thử hỏi theo một trong các kiểu dưới đây.')+(r.khac?'':' Tài liệu của người khác thì hỏi người điều hành.');
      if(kieu!=='tim'&&HM.hoiHe)r.goi=HM.hoiHe.MAU;      /* B130: câu không hiểu: ba câu mẫu đúng kiểu trợ lý trả lời được */
      /* B53: không ra kết quả thì chỉ cách gõ khác, kèm lối sang ô Hỏi trợ lý */
      if(kieu==='tim')r.goi=['Gõ ít chữ hơn, ví dụ chỉ tên khách: tuan phat.','Gõ không dấu cũng được: hop dong, bao gia, phieu can.'].concat(r.dm?['Hoặc bấm một loại giấy tờ ở phần chọn nhanh trong thẻ Tìm tài liệu.']:[])}}
  /* B57: câu tìm khớp file vừa bỏ mà công ty chưa nhận: nói file đang tới, không nói "không thấy". Không khớp thì vẫn "không thấy", kèm một câu nhắc */
  if(r.kieu!=='gan'&&!ma&&!he){const cho=vua(t).filter(x=>x.chang==='drive'||x.chang==='mat'),khop=B.tim(cho,bo||{q},r.dm).slice(0,3),
    noi=HM.daNoi(C.s)?'':' Bàn đang chưa nối được với công ty, nối lại xong danh sách mới cập nhật.';
    if(khop.length)r.tl=(r.tai.length&&r.tl?r.tl+' ':'')+khop.map(x=>'File vừa bỏ “'+HM.ngan(x.ten,40)+'”: '+x.cau).join(' ')+noi+(r.tai.length?'':' Chờ ít phút rồi tìm lại.');
    else if(cho.length&&!r.tai.length)r.tl+=' Bạn vừa bỏ '+cho.length+' file công ty chưa nhận: đang tìm file đó thì chờ ít phút rồi tìm lại.'+noi}
  if(r.khac){const x=r.khac;
    HM.xin.tim(x).then(()=>{if(C.tra!==r)return;const a=x.kq[0];
      if(r.kieu==='hoi'&&a){r.tl=(a.an?'Có tài liệu phù hợp':'Tài liệu “'+a.ten+'”')+' thuộc bộ phận '+a.bp_ten+'. Người duyệt: '+((a.duyet||[]).join(', ')||'sếp')+'. Cần xem thì bấm Xin xem.';r.nguon='danh sách tài liệu của công ty'}
      /* B131: tìm không ra trong Drive của bạn mà có ở bàn khác: nói file ở bàn ai, bấm gì, ai đồng ý thì mở được */
      else if(a&&!r.tai.length){const ai=a.an?'người duyệt của bộ phận '+a.bp_ten:a.giu||'người giữ';
        r.tl=(a.an?'Không có trong Drive của bạn. Có tài liệu phù hợp ở bộ phận '+a.bp_ten+'.':'File “'+a.ten+'” không nằm trong Drive của bạn mà ở bàn '+ai+' (bộ phận '+a.bp_ten+').')
          +' Bấm Xin xem bên dưới, ghi một dòng lý do. '+ai.charAt(0).toUpperCase()+ai.slice(1)+' đồng ý là bạn mở được.';r.nguon='danh sách tài liệu của công ty'}
      veTra()})}
  veTra(true)}
HM.dangKy({ten:'chinh',nhan:'Trang chính',goc:true,
  mount(goc,api,dh){C.goc=goc;C.api=api;C.dh=dh;C.truoc=null;C.can=null;C.tra=null;C.dung=false;C.kq=null;C.dvNhan=null;C.hatCty=false;C.sdBan=null;C.sdNhan=null;goc.innerHTML=KHUNG();veUp();C.canh=HM.bv.canh(goc,C.D,{W,H,CX,CY},()=>C.dung);const bd=goc.firstElementChild;
    const moDrive=b=>{HM.cd.ban(C.D,0,1);HM.td.batDau();HM.lam(b,'mo-drive',{},'Đã mở Drive của bạn trong trình duyệt. Kéo file vào đó là xong.')};
    /* việc của một nút: bấm nút tròn, dòng chữ dưới nút hay thẻ đều tới đây */
    const chon=()=>$('c-up-o').click();      /* mở hộp chọn file của Windows: người dùng tự chọn */
    const lamNut=i=>{if(i===0)chon();else if(i===1)$('c-tim-o').focus();else if(i===2)dh.mo('viec');
      else if(i===3)HM.bao(HM.daNoi(C.s)?'Bàn của bạn đang nối với công ty.':'Đang kết nối lại với công ty. Bạn cứ làm việc, em tự nối lại.')};
    HM.bam(goc,{
      'da-hieu':b=>HM.lam(b,'da-hieu'),
      'mo-drive':moDrive,
      'chon-file':chon,
      ld:b=>HM.lam(b,'lo-drive',{lenh:b.dataset.lenh},'Bàn Việc đã nhận. Thấy thư mục Drive của bạn là ô Bỏ file tự mở lại.'),      /* B63: nút sửa của bước Drive */
      'mo-tep':async b=>{if(await HM.lam(b,'ho-so',{lenh:'mo-drive',tep:b.dataset.tep},'Đã mở file trong trình duyệt.')){baoLay(b.dataset.tep);daMo(b.dataset.tep);if(C.goc&&C.s)ve(C.s)}},
      'hoi-tep':b=>{baoLay(b.dataset.tep);const f=HM.bv.tep(C.api.ban()).find(x=>x.ma===b.dataset.tep);hoi('Hỏi về file '+(f?f.ten:'này'),'tep','hoi',null,b.dataset.tep)},
      'gan-day':()=>hoi('Các file bạn mở gần đây trên máy này','','gan'),
      'hoi-o':()=>HM.$('bv-hoi-o').focus(),
      'chua-dung':()=>HM.chuaDung('Hỏi trợ lý: '+C.tra.q+(C.tra.tl?' | Trả lời: '+C.tra.tl:'')),
      nut:b=>lamNut(+b.dataset.i),
      'tc-loai':b=>{C.loai=C.loai===b.dataset.ma?'':b.dataset.ma;if(C.s)ve(C.s);tim()},      /* bấm chip là tìm ngay; bấm lần nữa là bỏ chọn */
      'dong-tra':()=>{C.tra=null;veTra()},
      /* B59: nhân viên tự bấm gửi duyệt hay sửa và gửi lại; gửi xong hạt chạy từ lõi lên Công ty */
      'dv-gui':async b=>{if(await HM.bv.lamDv(b,C.api)){HM.cd.ban(C.D,3,1);if(C.s)ve(C.s);if(C.tra)veTra()}},
      'dv-sua':b=>HM.bv.lamDv(b,C.api),
      'dg-chep':()=>{const d=C.s&&C.s.tram&&C.s.tram.danh_gia;if(!d)return;
        (navigator.clipboard?navigator.clipboard.writeText(d.loi):Promise.reject()).then(()=>HM.bao('Đã chép lời nhắn. Mở Zalo, vào khung chat của khách, bấm Ctrl V rồi gửi.'),
          ()=>HM.bao('Chưa chép được. Lời nhắn: '+d.loi,true,20000))}
    });
    bd.addEventListener('click',e=>{if(e.target.closest('button,a,input,label,form,fieldset,[data-lam],#c-tra'))return;const n=e.target.closest('#bd-sao .bd-nut,.bd-cot>li[data-i]');if(n)lamNut(+n.dataset.i)});
    /* B52: chữ gõ tự do ghép với ba ô chọn nhanh thành một câu tìm; cau là câu đó viết bằng lời để bày trên thẻ kết quả */
    const tim=go=>{const f=bd.querySelector('form[data-f="tim"]').elements,q=f.q.value.trim(),dm=HM.bv.tc(C.api.ban()),lo=dm&&dm.loai.find(x=>x.ma===C.loai),th=x=>x.slice(5)+'/'+x.slice(0,4),
        bo={q:q.length>1?q:'',loai:lo?lo.ma:'',doi:f.doi.value.trim(),tu:f.tu.value,den:f.den.value};
      if(!(bo.q||bo.loai||bo.doi||bo.tu||bo.den)){if(go)f.q.focus();else{C.tra=null;veTra()}return}
      if(go)f.q.value='';
      hoi([bo.q,lo&&lo.ten,bo.doi,bo.tu&&bo.den?(bo.tu===bo.den?'tháng '+th(bo.tu):'từ '+th(bo.tu)+' đến '+th(bo.den)):bo.tu?'từ tháng '+th(bo.tu):bo.den?'đến tháng '+th(bo.den):''].filter(Boolean).join(' · '),'','tim',bo)};
    bd.addEventListener('submit',e=>{e.preventDefault();tim(true)});
    bd.addEventListener('change',e=>{if(e.target.id==='c-up-o'){dua([...e.target.files]);e.target.value=''}else if(e.target.closest('#c-tc'))tim();else if(e.target.name==='c-sd')$('c-sd-gui').hidden=e.target.value!=='gui'});
    /* B53: kéo file vào bất cứ đâu trên trang chính (cả thanh trên): cả trang hiện khung "thả ra", vòng, dòng chữ và thẻ Bỏ file vào Drive cùng sáng; thả ra
       là đưa lên. Nghe ở document (trước lưới chặn của vỏ ở window); đang có màn phủ hay hộp hỏi thì không nhận */
    const nhan=()=>C.goc&&HM.$('hm-man').hidden&&!document.querySelector('dialog[open]'),keo=b=>{bd.classList.toggle('keo',b);if(b!==(C.D.tieu===0))soi(b?0:-1)};
    C.keo={dragover:e=>{if(!nhan()||[].indexOf.call((e.dataTransfer||{}).types||[],'Files')<0)return;e.preventDefault();keo(true)},
      dragleave:e=>{if(!e.relatedTarget)keo(false)},
      drop:e=>{const ds=[...((e.dataTransfer||{}).files||[])];keo(false);if(!nhan()||!ds.length)return;e.preventDefault();dua(ds)}};
    Object.keys(C.keo).forEach(k=>document.addEventListener(k,C.keo[k]));
    const co=e=>e.target.closest&&e.target.closest('#bd-sao .bd-nut,.bd-cot>li[data-i],.m-chinh-nhan[data-lam]');
    bd.addEventListener('mouseover',e=>{const n=co(e);if(n)soi(+n.dataset.i)});
    bd.addEventListener('mouseout',e=>{const n=co(e);if(n&&!n.contains(e.relatedTarget))soi(-1)});
    bd.addEventListener('focusin',e=>{const n=e.target.closest('.bd-cot>li[data-i]');if(n)soi(+n.dataset.i)});
    bd.addEventListener('focusout',e=>{if(e.target.closest('.bd-cot>li[data-i]'))soi(-1)});
    bd.addEventListener('animationend',e=>{if(e.animationName==='m-chinh-loe')e.target.closest('li').classList.remove('loe')});
    C.khiDoi=()=>{datNhan();chay()};addEventListener('resize',C.khiDoi);document.addEventListener('visibilitychange',C.khiDoi);
    HM.goiY=GOI;HM.hoiTroLy=(q,ma)=>hoi(q,ma,'hoi');
    if(HM.xin)HM.xin.gan(goc,()=>C.tra&&C.tra.khac,()=>veTra());      /* B80: nút Xin xem, lọc bộ phận, ô lý do trong thẻ kết quả */
    this.bo=api.nghe(s=>{try{ve(s)}catch(e){HM.baoLoi(e,'Trang chính')}});
    if(HM.nho.doc('bv-hd')!=='1')HM.huongDan();
  },
  unmount(){this.bo&&this.bo();removeEventListener('resize',C.khiDoi);document.removeEventListener('visibilitychange',C.khiDoi);Object.keys(C.keo||{}).forEach(k=>document.removeEventListener(k,C.keo[k]));
    if(C.canh)C.canh.huy();C.canh=null;C.goc=null;C.tra=null;HM.hoiTroLy=null;HM.goiY=null;HM.$('bv-hoi').classList.remove('dang')},
  dung(){C.dung=true},      /* có màn khác phủ lên: vòng tự dừng ở khung kế */
  tiep(){C.dung=false;chay();if(C.hatCty){C.hatCty=false;setTimeout(()=>{if(C.goc)HM.cd.ban(C.D,3,1,null,12)},300)}}
});
