/* ================= man/huong-dan.js: màn "Hướng dẫn" (B56; B66 sắp lại theo việc; B75 làm lại giao diện và điều hướng) =================
   Chữ và ảnh của các bài không viết ở đây: build.py dựng HM.hdMuc = [{ma, ten, nhom, vai, moi, mo_ta, html}] từ docs/huong-dan-ban-viec/NN-<mã>.md
   (một nguồn; sửa hướng dẫn là sửa tệp .md rồi dựng lại). Mỗi bài là một việc người dùng muốn làm ("Tôi muốn...").
   Hai trang trong một màn, đổi qua lại không dựng lại màn (vỏ gọi doi(tham), vo.js):
     #/man/huong-dan        trang đầu (#hd-trang): ô tìm lớn; trong #hd-ml lần lượt là nhóm của người duyệt và giao việc (chỉ vai đó thấy, đứng đầu),
                            khối nổi bật (video hướng dẫn dùng Bàn Việc, B134, "Bắt đầu từ đây" ba bài cho người mới), "Xem gần đây", rồi các nhóm.
                            Mỗi bài một thẻ: biểu tượng, tên, một câu mô tả (mo_ta hay câu đầu bài), số bước và thời gian đọc, nhãn Có video / Mới / Đã đọc.
                            Nhóm có bài bao-loi mang màu cảnh báo, bài đó là thẻ lớn đứng đầu nhóm.
     #/man/huong-dan/<mã>   một bài (#hd-bai): cột chữ vừa đọc, mục lục bên phải khi bài có từ ba mục con, ảnh bấm để phóng to, "Bài này có giúp
                            bạn không?" (Chưa thì viết vài chữ, gửi qua cổng gop-y), bài liên quan, bài trước và bài sau. Về danh sách thì trang đầu
                            giữ đúng chỗ đang cuộn.
   Ô tìm (bỏ dấu, gõ là lọc): mọi từ phải là đầu một từ trong tên hay nội dung bài; bài khớp ở tên đứng trước; mục con khớp hiện ngay dưới thẻ,
   bấm là tới đúng mục con đó. Mở bài từ kết quả thì lớp Kỹ thuật (details.m-hd-kt) chứa chữ tìm tự mở. Không bài nào khớp thì mời góp ý.
   Bàn phím: / tới ô tìm, mũi tên lên xuống đi qua các thẻ, Enter mở, Esc xoá chữ tìm hay về danh sách.
   Theo vai: bài vai "sep" chỉ bàn người duyệt (tram.duyet) thấy; bài vai "nhan-vien" thì bàn người duyệt không thấy; bài vai "quan-ly" chỉ bàn
   có màn Giao việc (B65: giao.ds.cao_nhat) thấy. Bài ten-chuan (kèm bảng mã loại công ty phát) chỉ hiện khi có bảng tên chuẩn (HM.bv.tc).
   Địa chỉ tới một bài đang ẩn thì về bài gần nhất còn hiện, không có thì về danh sách.
   Nhớ trên máy này (localStorage): bv-hd-doc (bài đã mở), bv-hd-gan (bốn bài mở gần nhất), bv-hd-giup (câu trả lời Có / Chưa của từng bài).
   luon:true: mở được cả khi một màn chặn đang đứng (vo.js). Khung dựng một lần mỗi lần mở: chữ đang gõ không mất khi trạng thái về. */
const MAU=['p2','p6','cho','p8'],KHAN='bao-loi',DAU=['la-gi','lan-dau','bo-file'],GY='Góp ý cho người điều hành',NH_GY='Chưa thấy điều bạn cần',DC='#/man/huong-dan';
const SVG=d=>'<svg class="dna-ic" viewBox="0 0 20 20" aria-hidden="true"><path d="'+d+'"/></svg>';
/* biểu tượng của từng bài: hình vẽ riêng ở HINH, hay một hình có sẵn của HM.icon (SAN); bài chưa khai thì dùng hình tờ giấy */
const HINH={duyet:'M10 2.5a7.5 7.5 0 1 1 0 15 7.5 7.5 0 0 1 0-15zM6.5 10.2l2.4 2.4 4.6-5',gui:'M17 3L8.5 11.5M17 3l-5.5 14-3-5.5L3 8.5z','bo-file':'M10 13V3.5M6 7.5l4-4 4 4M3.5 13v3.5h13V13',
  'nhan-viec':'M3.5 11l2-7h9l2 7v5.5h-13zM3.5 11h4l1 2h3l1-2h4','ten-chuan':'M3.5 3.5h6l7 7-6 6-7-7zM7 7h.01','bao-loi':'M10 3l7.5 13h-15zM10 8v4M10 14.2h.01',
  'mat-mang':'M3 8.5a10 10 0 0 1 14 0M5.7 11.6a6.2 6.2 0 0 1 8.6 0M8.4 14.3a2.4 2.4 0 0 1 3.2 0','hoi-dap':'M10 2.5a7.5 7.5 0 1 1 0 15 7.5 7.5 0 0 1 0-15zM7.8 8a2.3 2.3 0 1 1 3.3 2.1c-.7.4-1.1.9-1.1 1.7M10 14.3h.01',
  'lan-dau':'M3 4h14v9.5H3zM7.5 16.5h5M10 13.5v3','gop-y':'M3.5 4h13v9.5h-7l-3.5 3v-3h-2.5z',phat:'M7 4.5l8.5 5.5L7 15.5z',tick:'M4.5 10.5l3.5 3.5 7.5-8'};
HINH['sep-gui']=HINH['gui-duyet']=HINH.gui;
const SAN={'giao-viec':'nguoi','quan-ly':'so',tim:'tim',viec:'viec','hoi-tro-ly':'claude','ky-nang':'sach','la-gi':'ban','bao-mat':'khoa','tu-ngu':'bao_cao'};
const BT=ma=>HINH[ma]?SVG(HINH[ma]):HM.icon(SAN[ma]||'tep');
/* một dòng mô tả và biểu tượng của từng nhóm trên trang đầu (tên nhóm lấy từ dòng nhom của bài; nhóm lạ thì không có mô tả) */
const TA={'Dành cho người duyệt và giao việc':['Duyệt file, gửi file, giao việc và theo dõi việc của mọi người.',HM.icon('nguoi')],
  'Việc hằng ngày':['Gửi file, tìm file, làm việc được giao, hỏi trợ lý.',HM.icon('lich')],
  'Khi gặp trục trặc':['Máy báo lỗi, mất mạng hay chưa biết làm sao thì xem ở đây trước.',SVG(HINH['bao-loi'])],
  'Mới dùng và tìm hiểu thêm':['Bàn Việc là gì, chuẩn bị máy, công ty thấy gì ở máy bạn.',HM.icon('sach')],
  [NH_GY]:['',SVG(HINH['gop-y'])]};
const KHOI=(mau,ma,ten,trong)=>'<section class="m-hd-muc" style="--mau:var(--dna-'+mau+')" id="hd-'+ma+'" data-ma="'+ma+'" hidden><h2 class="bv-t" tabindex="-1"><i class="m-hd-t-ic">'+BT(ma)+'</i>'+ten+'</h2>'+trong+'</section>';
function BANG(dm){const B=HM.bv,e=HM.esc;
  const mau=x=>{const p=B.tach(x);return p?B.tenMau(p):e(x)},l=dm.loai[0],p=B.tach(l.vi_du),n=p&&p.ngay.split('-');
  const sai=p?[[B.kd(l.ten)+' '+B.kd(B.tachTu(p.doi)),'thiếu ngày, có dấu cách'],[l.ma+'_'+p.doi+'_'+n[2]+'-'+n[1]+'-'+n[0],'ngày viết ngược'],[l.ma+'_'+p.ngay,'thiếu tên khách']]:[];
  return'<table class="m-tg-bang"><thead><tr><th scope="col">Mã</th><th scope="col">Nghĩa</th><th scope="col">Ví dụ tên đầy đủ</th><th scope="col" aria-label="Chép mẫu"></th></tr></thead><tbody>'
    +dm.loai.map(x=>'<tr><td><span class="bv-tc"><b class="l">'+e(x.ma)+'</b></span></td><td>'+e(x.ten)+'</td><td>'+mau(x.vi_du)+'</td><td><button type="button" class="dna-nut" data-lam="chep" data-chu="'+e(x.vi_du)+'">Chép mẫu</button></td></tr>').join('')+'</tbody></table>'
    +'<ul class="m-tg-ds">'+[dm.doi_tac,dm.ngay].filter(Boolean).map(x=>'<li>'+e(x)+'</li>').join('')+'</ul>'
    +(sai.length?'<h3>Ba ví dụ sai và cách viết đúng</h3><ul class="m-tg-ds">'+sai.map(x=>'<li><span class="bv-loi">Sai:</span> <span class="m-tg-sai">'+e(x[0])+'</span> ('+x[1]+'). <span class="bv-tot">Đúng:</span> '+mau(l.vi_du)+'</li>').join('')+'</ul>':'')}
HM.dangKy({ten:'huong-dan',nhan:'Hướng dẫn',them:true,thu:45,luon:true,
  doi(t){if(this.doiTham)this.doiTham(t)},      /* vỏ gọi khi địa chỉ đổi mà màn vẫn mở: không dựng lại */
  mount(goc,api,dh,tham){const e=HM.esc,B=HM.bv,$=id=>goc.querySelector('#'+id),P=HM.$('hm-man'),tat={},theo={};
    const M=(HM.hdMuc||[]).concat([{ma:'gop-y',ten:GY,nhom:NH_GY,vai:'',mo_ta:'Kể cho người điều hành. Họ đọc và trả lời ngay trong Bàn Việc.'}]),NH=[...new Set(M.map(m=>m.nhom))];M.forEach(m=>{theo[m.ma]=m});
    const mau=m=>m.nhom===NH_GY?'p3':MAU[NH.indexOf(m.nhom)%MAU.length],ngan=t=>{const s=t.replace(/^Tôi muốn /,'');return s[0].toUpperCase()+s.slice(1)};
    const nho=(k,rong)=>{try{const d=JSON.parse(HM.nho.doc(k)||'null');return d&&typeof d==='object'?d:rong}catch(x){return rong}};
    const daDoc=new Set([].concat(nho('bv-hd-doc',[])).filter(x=>theo[x])),giup=nho('bv-hd-giup',{});
    let chon='',gan=[].concat(nho('bv-hd-gan',[])).filter(x=>theo[x]),cuonDs=0,tuDs=false,den=null,veO=false,now=Date.now()/1000,loaiGy='Khác',daiGy=800;
    goc.innerHTML='<div class="m-hd">'
      +'<div class="m-hd-trang" id="hd-trang"><section class="m-hd-tim" role="search"><h2 class="m-hd-hoi"><label for="hd-o">Bạn muốn làm gì?</label></h2>'
        +'<div class="m-hd-o">'+HM.icon('tim')+'<input id="hd-o" type="search" autocomplete="off" maxlength="60" aria-describedby="hd-dem" placeholder="Ví dụ: bỏ file, tìm hợp đồng"><kbd aria-hidden="true" title="Bấm phím / để tới ô tìm">/</kbd></div>'
        +'<p class="bv-phu" id="hd-dem" role="status"></p></section>'
        +'<div id="hd-kq" hidden></div>'
        +'<div class="m-hd-rong" id="hd-rong" hidden><p>Thử gõ ít chữ hơn. Vẫn không thấy thì kể điều bạn cần cho người điều hành.</p><a class="dna-nut hm-nut-chinh" href="'+DC+'/gop-y">'+GY+'</a></div>'
        +'<nav class="m-hd-ml" id="hd-ml" aria-label="Các việc có hướng dẫn"></nav></div>'
      +'<div class="m-hd-bai" id="hd-bai" hidden><div class="m-hd-duong" id="hd-ve"><button type="button" class="dna-nut" data-lam="ve">'+HM.icon('ve')+'Tất cả hướng dẫn</button><span class="bv-phu" id="hd-o-nhom"></span></div>'
        +'<div class="m-hd-khung"><aside class="m-hd-mluc" id="hd-mluc" aria-labelledby="hd-mluc-t" hidden></aside><div class="m-hd-nd">'
          +M.slice(0,-1).map(m=>KHOI(mau(m),m.ma,e(m.ten),m.html+(m.ma==='ten-chuan'?'<div class="bv-cot" id="hd-tc"></div>':''))).join('')
          +KHOI('p3','gop-y',GY,'<p>Hướng dẫn chưa có điều bạn cần, hay Bàn Việc chỗ nào chưa ổn: kể ở đây. Người điều hành đọc và trả lời.</p>'
            +'<form id="hd-f" class="bv-cot"><label class="bv-nhan"><span>Chuyện gì?</span><select class="bv-o" id="hd-loai"></select></label>'
            +'<label class="bv-nhan"><span>Kể ngắn gọn</span><textarea class="bv-o" id="hd-nd" placeholder="Ví dụ: phiếu cân hôm qua bị xếp nhầm chỗ."></textarea></label>'
            +'<div class="bv-hang"><button type="submit" class="dna-nut hm-nut-chinh">Gửi góp ý</button></div></form><ul class="bv-ds" id="hd-ds"></ul>')
          +'<section class="m-hd-giup" id="hd-giup" aria-labelledby="hd-giup-t"><h3 id="hd-giup-t">Bài này có giúp bạn không?</h3>'
            +'<div class="bv-hang"><button type="button" class="dna-nut" data-lam="giup" value="co">Có</button><button type="button" class="dna-nut" data-lam="giup" value="chua">Chưa</button></div>'
            +'<form id="hd-giup-f" class="bv-cot" hidden><label class="bv-nhan"><span>Bạn còn vướng chỗ nào?</span><textarea class="bv-o" id="hd-giup-nd" maxlength="600" placeholder="Ví dụ: làm tới bước 2 thì không thấy nút Chọn file."></textarea></label>'
            +'<div class="bv-hang"><button type="submit" class="dna-nut hm-nut-chinh">Gửi cho người điều hành</button></div></form><p class="bv-phu" id="hd-giup-kq" role="status"></p></section>'
          +'<section class="m-hd-lq" id="hd-lq"></section><nav class="m-hd-ke" id="hd-ke" aria-label="Bài trước và bài sau"></nav></div></div></div></div>';
    /* số liệu của từng bài, đọc một lần từ chính bài đã dựng: câu mô tả, số bước, thời gian đọc, có video không, bài nào được nhắc tới; và chữ đã bỏ dấu để tìm */
    const TT={},CS=[],chu=x=>' '+B.kd(x.innerHTML.replace(/<[^>]*>/g,' ')),dem=x=>x.trim().split(/\s+/).length;      /* thẻ thành dấu cách: chữ đầu một đoạn không dính vào tiêu đề đứng trước */
    goc.querySelectorAll('.m-hd-muc').forEach(s=>{const ma=s.dataset.ma,m=theo[ma],p=s.querySelector(':scope>p'),buoc=s.querySelector(':scope>.m-hd-buoc'),ds=[...s.querySelectorAll('.m-hd-doan')];
      const than=chu(s),kt=[...s.querySelectorAll('.m-hd-kt')].map(d=>({el:d,chu:chu(d)}));
      ds.forEach((d,i)=>{d.id='hd-'+ma+'-'+i;d.querySelector('h3').tabIndex=-1});
      /* số bước là của danh sách bước chính (đứng ngay trong bài); bài hỏi đáp thì đếm mục. Thời gian đọc không tính lớp Kỹ thuật đang thu gọn */
      TT[ma]={mo:m.mo_ta||(p?p.textContent.split(/(?<=[.?!]) /)[0]:''),video:!!s.querySelector('a[href^="#/man/video-ban-viec"]'),
        phu:ma==='gop-y'?'':(buoc?buoc.children.length+' bước, ':ds.length>1?ds.length+' mục, ':'')+'đọc '+Math.max(1,Math.round((dem(than)-kt.reduce((n,k)=>n+dem(k.chu),0))/200))+' phút',
        lq:[...s.querySelectorAll('a[href^="'+DC+'/"]')].map(a=>a.getAttribute('href').slice(DC.length+1))};
      CS.push({ma,ten:' '+B.kd(m.ten),than,doan:ds.map(d=>({ten:d.querySelector('h3').textContent,chu:chu(d)})),kt})});
    goc.querySelectorAll('.m-hd-anh img').forEach(i=>{i.tabIndex=0;i.setAttribute('role','button');i.setAttribute('aria-label','Phóng to ảnh: '+i.alt);i.title='Bấm để phóng to'});
    /* một thẻ bài: sau là phần đứng dưới thẻ trong cùng dòng (các mục con khớp chữ tìm) */
    const NHAN=m=>(TT[m.ma].video&&HM.man['video-ban-viec']?'<i class="dna-nhan m-hd-n video">Có video</i>':'')
      +(daDoc.has(m.ma)?'<i class="dna-nhan m-hd-n da">Đã đọc</i>':m.moi&&now-Date.parse(m.moi)/1000<2592000?'<i class="dna-nhan m-hd-n moi">Mới</i>':'');
    const THE=(m,lop,sau)=>'<li data-ma="'+m.ma+'"'+(lop?' class="'+lop+'"':'')+'><a class="m-hd-the" href="'+DC+'/'+m.ma+'" style="--mau:var(--dna-'+mau(m)+')"><i class="m-hd-bt" aria-hidden="true">'+BT(m.ma)+'</i>'
      +'<span class="m-hd-the-c"><b>'+e(ngan(m.ten))+'</b><span class="bv-phu">'+e(TT[m.ma].mo)+'</span><span class="m-hd-the-d"><span>'+e(TT[m.ma].phu)+'</span>'+NHAN(m)+'</span></span>'
      +(lop==='m-hd-sos'?'<span class="m-hd-sos-nut">Xem cách xử lý'+HM.icon('mui')+'</span>':'')+'</a>'+(sau||'')+'</li>';
    const hien=()=>M.filter(m=>!tat[m.ma]);
    /* trang đầu: nhóm theo vai đứng trước, rồi khối nổi bật, xem gần đây, các nhóm còn lại. Dựng theo vai nên không có ô ẩn làm lệch lưới */
    const NHOM=(n,ds)=>{const vai=ds.every(m=>m.vai&&m.vai!=='nhan-vien'),khan=ds.some(m=>m.ma===KHAN),ta=TA[n]||['',HM.icon('tep')];
      return'<section class="m-hd-nhom'+(vai?' vai':'')+(khan?' khan':'')+'" style="--mau:var(--dna-'+mau(ds[0])+')"><div class="m-hd-nhom-dau"><i aria-hidden="true">'+ta[1]+'</i><div><h3 class="bv-t">'+e(n)+'</h3>'
        +(ta[0]?'<p class="bv-phu">'+e(ta[0])+'</p>':'')+'</div></div><ul class="m-hd-luoi">'+ds.map(m=>THE(m,m.ma===KHAN?'m-hd-sos':'')).join('')+'</ul></section>'};
    const veDs=()=>{const H=hien(),vd=!!HM.man['video-ban-viec'],dau=DAU.map(x=>theo[x]).filter(m=>m&&!tat[m.ma]),g=gan.map(x=>theo[x]).filter(m=>!tat[m.ma]).slice(0,3);
      const nhom=NH.map(n=>[n,H.filter(m=>m.nhom===n)]).filter(x=>x[1].length),laVai=x=>x[1].every(m=>m.vai&&m.vai!=='nhan-vien');
      HM.dat($('hd-ml'),nhom.filter(laVai).map(x=>NHOM(x[0],x[1])).join('')
        +'<div class="m-hd-noi'+(vd?' co-video':'')+'">'
          +(vd?'<a class="m-hd-video" href="#/man/video-ban-viec"><i class="m-hd-phat" aria-hidden="true">'+SVG(HINH.phat)+'</i><span><b>Video hướng dẫn dùng Bàn Việc</b><span class="bv-phu">Xem lại cách dùng từng màn, tua tới đoạn cần xem.</span></span></a>':'')
          +(dau.length?'<section class="m-hd-dau" aria-labelledby="hd-dau-t"><h3 class="bv-t" id="hd-dau-t">Bắt đầu từ đây</h3><p class="bv-phu">Mới dùng Bàn Việc thì đọc lần lượt các bài này.</p><ol>'
            +dau.map((m,i)=>{const d=daDoc.has(m.ma);return'<li><a href="'+DC+'/'+m.ma+'"'+(d?' class="da"':'')+'><i aria-hidden="true">'+(d?SVG(HINH.tick):i+1)+'</i><span>'+e(ngan(m.ten))+'</span>'+(d?'<em class="dna-nhan">Đã đọc</em>':'')+'</a></li>'}).join('')+'</ol></section>':'')+'</div>'
        +(g.length?'<section class="m-hd-gan" aria-labelledby="hd-gan-t"><h3 class="dna-nhan" id="hd-gan-t">Xem gần đây</h3><ul>'+g.map(m=>'<li><a class="dna-nut" href="'+DC+'/'+m.ma+'">'+BT(m.ma)+'<span>'+e(ngan(m.ten))+'</span></a></li>').join('')+'</ul></section>':'')
        +nhom.filter(x=>!laVai(x)).map(x=>NHOM(x[0],x[1])).join(''))};
    /* phần quanh bài đang mở: tên nhóm, mục lục, câu hỏi có giúp không, bài liên quan (bài được nhắc tới trong bài, rồi bài cùng nhóm), bài trước và sau */
    const veGiup=loi=>{const g=giup[chon];goc.querySelectorAll('[data-lam=giup]').forEach(b=>b.setAttribute('aria-pressed',String(b.value===g)));
      $('hd-giup-kq').textContent=loi||(g==='co'?'Cảm ơn bạn.':g==='gui'?'Đã gửi cho người điều hành.':'')};
    const veBai=()=>{const H=hien(),i=H.findIndex(m=>m.ma===chon),m=H[i],c=CS.find(x=>x.ma===chon);if(!m)return;const ml=c.doan.length>2,gy=chon==='gop-y';
      $('hd-o-nhom').textContent=m.nhom;$('hd-bai').classList.toggle('co-mluc',ml);$('hd-mluc').hidden=!ml;
      HM.dat($('hd-mluc'),ml?'<h3 class="dna-nhan" id="hd-mluc-t">Trong bài này</h3><ul>'+c.doan.map((d,j)=>'<li><button type="button" data-lam="toi" data-den="hd-'+chon+'-'+j+'"><i class="so" aria-hidden="true">'+(j+1)+'</i><span>'+e(d.ten)+'</span></button></li>').join('')+'</ul>':'');
      dangDoc();
      const lq=gy?[]:[...new Set(TT[chon].lq.concat(H.filter(x=>x.nhom===m.nhom).map(x=>x.ma)))].map(x=>theo[x]).filter(x=>x&&x.ma!==chon&&x.ma!=='gop-y'&&!tat[x.ma]).slice(0,2);
      HM.dat($('hd-lq'),lq.length?'<h3 class="bv-t">Bài liên quan</h3><ul class="m-hd-luoi gon">'+lq.map(x=>THE(x)).join('')+'</ul>':'');
      const ke=(x,nhan,lop)=>x?'<a class="m-hd-ke-o '+lop+'" href="'+DC+'/'+x.ma+'"><span class="dna-nhan">'+nhan+'</span><b>'+e(ngan(x.ten))+'</b></a>':'';
      HM.dat($('hd-ke'),ke(H[i-1],'Bài trước','truoc')+ke(H[i+1],'Bài sau','sau'));
      $('hd-giup').hidden=gy;if($('hd-giup').dataset.ma!==chon){$('hd-giup').dataset.ma=chon;$('hd-giup-f').hidden=true;veGiup()}};
    /* B88: mục lục sáng mục đang đọc: mục cuối cùng có đầu đã cuộn qua dòng 120px dưới mép trên (cuộn hết bài thì mục cuối) */
    let hen=0;const dangDoc=()=>{hen=0;const ml=$('hd-mluc');if(!chon||ml.hidden)return;const bs=[...ml.querySelectorAll('button')],moc=P.getBoundingClientRect().top+120;let k=0;
      bs.forEach((b,i)=>{const d=$(b.dataset.den);if(d&&d.getBoundingClientRect().top<=moc)k=i});if(P.scrollTop+P.clientHeight>=P.scrollHeight-4)k=bs.length-1;
      bs.forEach((b,i)=>{if(i===k)b.setAttribute('aria-current','location');else b.removeAttribute('aria-current')})},
      cuon=()=>{if(!hen)hen=requestAnimationFrame(dangDoc)};
    P.addEventListener('scroll',cuon,{passive:true});this.boCuon=()=>{P.removeEventListener('scroll',cuon);if(hen)cancelAnimationFrame(hen)};
    /* bài cần mở theo địa chỉ: mã cũ (xoa: câu Lỡ xoá file; ten-file: cách đặt tên) vẫn tới đúng chỗ; bài đang ẩn thì về bài gần nhất còn hiện */
    const mo=()=>{let m=/^[a-z-]+$/.test(tham||'')?tham:'';m={xoa:'hoi-dap','ten-file':'ten-chuan'}[m]||m;
      if(tat[m])m={'gui-duyet':'duyet','ten-chuan':'bo-file'}[m]||'';return m&&!tat[m]&&$('hd-'+m)?m:''};
    /* gõ là lọc: mọi từ (đã bỏ dấu) phải là đầu một từ trong bài; bài khớp ngay ở tên đứng trước; tối đa ba mục con khớp hiện dưới thẻ */
    const tu=()=>B.kd($('hd-o').value).split(' ').filter(Boolean),du=(q,x)=>q.every(w=>x.indexOf(' '+w)>=0);
    const loc=()=>{const q=tu(),co=q.length>0,kq=co?CS.filter(c=>!tat[c.ma]&&du(q,c.than)).map(c=>[du(q,c.ten)?0:1,c]).sort((a,b)=>a[0]-b[0]).map(x=>x[1]):[];
      HM.dat($('hd-kq'),kq.length?'<ul class="m-hd-luoi">'+kq.map(c=>{const dn=c.doan.map((d,j)=>[d,j]).filter(x=>du(q,x[0].chu));
        return THE(theo[c.ma],'',dn.length&&dn.length<c.doan.length?'<ul class="m-hd-kq-doan">'+dn.slice(0,3).map(x=>'<li><a href="'+DC+'/'+c.ma+'" data-doan="'+x[1]+'">'+e(x[0].ten)+'</a></li>').join('')+'</ul>':'')}).join('')+'</ul>':'');
      $('hd-ml').hidden=co;$('hd-kq').hidden=!kq.length;$('hd-rong').hidden=!co||kq.length>0;
      $('hd-dem').textContent=!co?'':kq.length?'Có '+kq.length+' bài khớp.':'Không có bài nào chứa chữ đó. Gõ ít chữ hơn, ví dụ “bỏ file” hay “tìm”. Hoặc hỏi ở ô Hỏi trợ lý trên cùng.'};
    /* bày đúng trang: danh sách hay một bài; bài vừa mở thì ghi nhớ đã đọc và xem gần đây */
    const bay=()=>{if(chon&&chon!=='gop-y'&&gan[0]!==chon){daDoc.add(chon);gan=[chon].concat(gan.filter(x=>x!==chon)).slice(0,4);HM.nho.ghi('bv-hd-doc',JSON.stringify([...daDoc]));HM.nho.ghi('bv-hd-gan',JSON.stringify(gan))}
      goc.querySelectorAll('.m-hd-muc').forEach(s=>{s.hidden=s.dataset.ma!==chon});$('hd-trang').hidden=!!chon;$('hd-bai').hidden=!chon;veDs();if(chon)veBai();else loc()};
    /* vỏ báo địa chỉ đổi: đổi trang ngay trong màn. Vào bài thì nhớ chỗ đang cuộn của danh sách, về thì trả đúng chỗ đó và đặt tiêu điểm lại thẻ vừa mở */
    this.doiTham=t=>{const cu=chon;tham=t;chon=mo();if(cu===chon)return;goc.querySelectorAll('.m-hd-kt[open]').forEach(d=>{d.open=false});
      if(!cu){cuonDs=P.scrollTop;tuDs=true}bay();
      if(!chon){P.scrollTop=cuonDs;const a=veO?$('hd-o'):[...$('hd-trang').querySelectorAll('li[data-ma="'+cu+'"]>a')].find(x=>x.offsetParent);veO=false;if(a)a.focus({preventScroll:true});return}
      P.scrollTop=0;let d=null;
      if(den&&den.ma===chon){const c=CS.find(x=>x.ma===chon),j=den.doan!=null?+den.doan:du(den.q,c.ten)?-1:c.doan.findIndex(x=>du(den.q,x.chu));
        c.kt.forEach(k=>{if(den.q.length&&du(den.q,k.chu))k.el.open=true});d=j>=0?$('hd-'+chon+'-'+j):null}
      den=null;if(d)d.scrollIntoView({block:'start'});(d?d.querySelector('h3'):$('hd-'+chon).querySelector('h2')).focus({preventScroll:true})};
    $('hd-o').addEventListener('input',()=>{loc();P.scrollTop=0});
    /* bấm một kết quả tìm: nhớ chữ đang tìm và mục con được bấm, để bài mở ra tới đúng chỗ */
    goc.addEventListener('click',ev=>{const a=ev.target.closest('a[href^="'+DC+'/"]'),i=ev.target.closest('.m-hd-anh img');
      if(a&&$('hd-kq').contains(a))den={ma:a.getAttribute('href').slice(DC.length+1),doan:a.dataset.doan,q:tu()};if(i)phong(i)});
    /* ảnh bấm để phóng to: một hộp phủ, bấm đâu cũng đóng, Esc cũng đóng; đóng xong tiêu điểm về lại ảnh */
    const phong=i=>{const d=document.createElement('dialog'),a=new Image();d.className='m-hd-phong dna';d.setAttribute('aria-label','Ảnh phóng to');
      a.src=i.src;a.alt=i.alt;a.style.width='min(92vw,'+Math.round(i.naturalWidth*1.8)+'px)';d.innerHTML='<button type="button" class="dna-nut">Đóng</button>';d.appendChild(a);
      d.addEventListener('click',()=>d.close());d.addEventListener('close',()=>{d.remove();i.focus({preventScroll:true})});HM.$('bv').appendChild(d);d.showModal()};
    HM.bam(goc,{ve:()=>{location.hash=DC},'thung-rac':b=>HM.lam(b,'mo-thung-rac',{},'Đã mở Thùng rác của Drive trong trình duyệt.'),
      toi:b=>{const d=$(b.dataset.den);d.scrollIntoView({block:'start',behavior:HM.cd.bat()?'smooth':'auto'});d.querySelector('h3').focus({preventScroll:true})},
      giup:b=>{giup[chon]=b.value;HM.nho.ghi('bv-hd-giup',JSON.stringify(giup));veGiup();$('hd-giup-f').hidden=b.value!=='chua';if(b.value==='chua')$('hd-giup-nd').focus()},
      chep:b=>(navigator.clipboard?navigator.clipboard.writeText(b.dataset.chu):Promise.reject()).then(()=>HM.bao('Đã chép mẫu '+b.dataset.chu+'. Dán vào tên file rồi sửa tên khách và ngày.'),()=>HM.bao('Chưa chép được. Bôi đen tên mẫu rồi bấm chuột phải, chọn Sao chép.',true))});
    $('hd-f').addEventListener('submit',async ev=>{ev.preventDefault();const nd=$('hd-nd'),c=nd.value.trim();if(c.length<3)return nd.focus();
      if(await HM.lam($('hd-f').querySelector('[type=submit]'),'gop-y',{loai:$('hd-loai').value,noi_dung:c},'Đã gửi góp ý. Người điều hành trả lời thì hiện ở ngay đây.'))nd.value=''});
    /* "Chưa": vài chữ về chỗ còn vướng đi cùng tên bài tới người điều hành, qua đúng cổng góp ý sẵn có */
    $('hd-giup-f').addEventListener('submit',async ev=>{ev.preventDefault();const nd=$('hd-giup-nd'),c=nd.value.trim();if(c.length<5){veGiup('Viết thêm vài chữ để người điều hành hiểu bạn vướng ở đâu.');return nd.focus()}
      if(await HM.lam($('hd-giup-f').querySelector('[type=submit]'),'gop-y',{loai:loaiGy,noi_dung:('Hướng dẫn “'+theo[chon].ten+'” chưa giúp được: '+c).slice(0,daiGy)},'Đã gửi cho người điều hành.')){
        nd.value='';giup[chon]='gui';HM.nho.ghi('bv-hd-giup',JSON.stringify(giup));$('hd-giup-f').hidden=true;veGiup()}});
    goc.addEventListener('keydown',ev=>{if((ev.key==='Enter'||ev.key===' ')&&ev.target.matches('.m-hd-anh img')){ev.preventDefault();phong(ev.target)}});
    /* bàn phím của màn (nghe trước vỏ): / tới ô tìm; Esc xoá chữ tìm, hay từ bài về danh sách nếu đã đi từ danh sách vào; Enter trong ô tìm mở kết quả đầu;
       mũi tên lên xuống đi qua ô tìm và các thẻ đang thấy. Hộp thoại, bảng Thêm hay gợi ý đang mở thì nhường */
    const phim=ev=>{const o=$('hd-o'),tr=ev.target,k=ev.key;
      if(ev.defaultPrevented||ev.ctrlKey||ev.metaKey||ev.altKey||document.querySelector('dialog[open]')||!HM.$('bv-them-bang').hidden||!HM.$('bv-goi').hidden)return;
      if(k==='/'&&!/^(INPUT|TEXTAREA|SELECT)$/.test(tr.tagName)){ev.preventDefault();if(chon){veO=true;location.hash=DC}else{o.focus();o.select()}}
      else if(k==='Escape'){if(tr===o&&o.value){ev.preventDefault();o.value='';loc()}else if(chon&&tuDs){ev.preventDefault();location.hash=DC}}
      else if(k==='Enter'&&tr===o){const a=$('hd-kq').querySelector('a');if(a&&!$('hd-kq').hidden){ev.preventDefault();a.click()}}
      else if((k==='ArrowDown'||k==='ArrowUp')&&!chon){const ds=[o].concat([...$('hd-trang').querySelectorAll('a')].filter(a=>a.offsetParent)),i=ds.indexOf(tr),d=i<0?null:ds[i+(k==='ArrowDown'?1:-1)];
        if(d){ev.preventDefault();d.focus()}}};
    document.addEventListener('keydown',phim,true);this.boPhim=()=>document.removeEventListener('keydown',phim,true);
    const ve=s=>{const t=(s&&s.tram)||{},G=t.gop_y||{},dm=B.tc(t),cu=chon,L=(G.loai||[]).filter(x=>typeof x==='string');now=t.now||Date.now()/1000;
      M.forEach(m=>{tat[m.ma]=!!m.vai&&(m.vai==='quan-ly'?!((HM.gv&&HM.gv.ds(t))||{}).cao_nhat:(m.vai==='sep')!==!!t.duyet)});tat['ten-chuan']=!dm;chon=mo();
      if(dm&&$('hd-tc'))HM.dat($('hd-tc'),BANG(dm));
      HM.dat($('hd-loai'),L.map(x=>'<option>'+e(x)+'</option>').join(''));loaiGy=L.indexOf('Khác')>=0||!L.length?'Khác':L[L.length-1];
      if(G.dai>0)daiGy=$('hd-nd').maxLength=G.dai;
      HM.dat($('hd-ds'),(G.ds||[]).filter(x=>x&&x.nd).map(x=>'<li><span>'+e(x.nd)+'<small>'+e([x.loai,x.luc?'gửi '+HM.truoc(x.luc,now):'',x.tra?'':x.xem?'người điều hành đã xem':'chưa ai xem'].filter(Boolean).join(' · '))+'</small>'
        +(x.tra?'<small class="bv-tot">Trả lời: '+e(HM.loiDoc(x.tra))+'</small>':'')+'</span></li>').join(''));
      bay();if(cu!==chon)P.scrollTop=0};
    ve(api.trang());this.bo=api.nghe(ve);
  },
  unmount(){if(this.bo)this.bo();if(this.boPhim)this.boPhim();if(this.boCuon)this.boCuon();this.doiTham=null}
});
