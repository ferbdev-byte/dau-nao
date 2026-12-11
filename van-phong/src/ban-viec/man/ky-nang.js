/* ================= man/ky-nang.js: màn "Kỹ năng của trợ lý" (B47) =================
   Kỹ năng là lời dặn cho trợ lý làm một loại việc. Dữ liệu do Bàn Việc trên máy kể trong tram.ky_nang (chưa có thì ghi "chưa có"):
     dang: [{ma, ten, mo_ta, nguon: cong-ty | vai | toi, bat}]   kỹ năng đang có trên máy này
     kho:  [{ma, ten, mo_ta, ly_do, da_cai}]                     thư viện của công ty, đã lọc theo việc của bàn
   Hai thẻ chọn: "Đang dùng" (của công ty và theo việc của bạn thì luôn bật, không tắt hay xoá được; của tôi thì bật, tắt, xoá, đề xuất cho công ty)
   và "Lấy từ công ty" (nút Cài). Lệnh: POST /api/ky-nang {lenh: cai | bat | tat | xoa | de-xuat | xin-xem, ma}.
   B63: kỹ năng của tôi bị chặn (quet, chưa duyet) dẫn từng bước: 1 vì sao (giai_thich.vi_sao), 2 sửa thế nào (giai_thich.sua, nút Thêm bản
   đã sửa), 3 gửi người điều hành xem (nút xin-xem; xem.tt: cho → đang chờ, tu-choi → lý do). Không có nút Bật khi còn chặn.
   "Thêm kỹ năng của tôi": chọn hay kéo thả một thư mục (hay tệp .zip) có tệp SKILL.md. Trang chỉ đọc tệp chữ (.md .txt .csv), tự bung zip bằng
   DecompressionStream của trình duyệt (không thư viện), gửi POST /api/ky-nang-them {ten, tep: {đường dẫn: chữ}}. Bàn Việc trên máy rà trước;
   có chỗ đáng ngờ (quet) thì không bật và màn kể lại từng chỗ. Đây là chỗ duy nhất của trang nhận tệp: giấy tờ thì vẫn chỉ bỏ vào Drive.
   B76: thêm luat: [{...}] (quy tắc công ty, luôn theo) và tong (số mục cả thư viện công ty đang phát; 0 thì ghi "Công ty chưa đưa kỹ năng nào lên").
   Mỗi mục công ty phát kèm tang, phien_ban, nguoi_duyet, luc, cap_nhat: màn ghi tác dụng một dòng (câu đầu của mo_ta), tầng, bản, ai duyệt, ngày nào,
   và "Vừa cập nhật lên bản n" trong 7 ngày sau khi máy nhận bản mới. Kỹ năng của tôi kèm ban (bản thứ mấy) và dx: {tt: cho | duyet | bo, tang,
   phien_ban}: thẻ có ba bước (Bàn Việc rà, bật cho riêng bạn, cả công ty dùng) kèm trạng thái từng bước.
   B77: thêm vai: [mã vai] máy chủ đang chọn cho bàn này theo việc người dùng làm; nhóm "Theo việc của bạn" ghi ra một dòng.
   B78: thêm duong: {kenh: lan | hop-thu | chua-noi, luc}: màn ghi đang nhận qua mạng nội bộ hay qua hộp thư và lần nhận cuối. Kỹ năng sạch Bàn Việc
   tự gửi lên công ty: dx.tt gui (đã gửi qua hộp thư, chờ công ty nhận), cho (công ty đã nhận), loi (kèm ly_do, bấm Đề xuất để gửi lại).
   Thả thư mục ở đâu trên màn này cũng nhận, và lần thả nào cũng có lời báo.
   B79: thêm tu_tao: [{ma, ten, viec, n, mo_ta, tt, hq, chu, da_dung}] (kỹ năng trợ lý soạn sẵn theo việc người dùng hay làm, chỉ của riêng họ) và
   tu_tao_tat (công tắc của riêng họ). Mục chưa dùng thì có thẻ "Trợ lý đề xuất": Dùng thử (lệnh tro-ly-dung), Sửa (ô chữ, Lưu và dùng thử gửi kèm
   chu), Bỏ (tro-ly-bo). Dùng thử chỉ bật cho riêng bạn, vào nhóm Của tôi với nhãn "Trợ lý đề xuất" (tro_ly) và kết quả đo hq {du, tot, giam}:
   tốt thì có nút Lưu lên thư viện công ty (lệnh de-xuat như mọi kỹ năng của tôi). Cuối nhóm Của tôi có nút tắt hay bật lại gợi ý. */
const DUOI=/\.(md|txt|csv)$/i,TRAN=300*1024,TRAN_TEP=60;
const NGUON={'quy-tac':['Quy tắc công ty','p8'],'cong-ty':['Của công ty','p2'],vai:['Theo việc của bạn','p6'],toi:['Của tôi','p3']};
/* tệp zip thành [[đường dẫn, chữ]]: đọc mục lục ở cuối tệp, chỉ lấy tệp chữ đủ nhỏ; kiểu nén 0 (để nguyên) và 8 (deflate) */
async function bungZip(buf){const v=new DataView(buf),u=new Uint8Array(buf),td=new TextDecoder(),ra=[];let e=buf.byteLength-22;
  while(e>=0&&v.getUint32(e,true)!==0x06054b50)e--;if(e<0)throw new Error('zip');
  let p=v.getUint32(e+16,true);
  for(let i=v.getUint16(e+10,true);i>0&&ra.length<TRAN_TEP;i--){if(p+46>buf.byteLength||v.getUint32(p,true)!==0x02014b50)throw new Error('zip');
    const cach=v.getUint16(p+10,true),nen=v.getUint32(p+20,true),that=v.getUint32(p+24,true),dai=v.getUint16(p+28,true),o=v.getUint32(p+42,true),ten=td.decode(u.subarray(p+46,p+46+dai));
    p+=46+dai+v.getUint16(p+30,true)+v.getUint16(p+32,true);if(ten.endsWith('/')||!DUOI.test(ten)||that>TRAN||o+30>buf.byteLength)continue;
    const d0=o+30+v.getUint16(o+26,true)+v.getUint16(o+28,true),khuc=u.subarray(d0,d0+nen);
    if(cach===0)ra.push([ten,td.decode(khuc)]);
    else if(cach===8&&window.DecompressionStream)ra.push([ten,await new Response(new Blob([khuc]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).text()])}
  return ra}
/* một mục được kéo thả (tệp hay thư mục) thành [[đường dẫn, File]] */
const docMuc=(en,goc,ra)=>new Promise(xong=>{if(ra.length>400)return xong();
  if(en.isFile)en.file(f=>{ra.push([goc+en.name,f]);xong()},()=>xong());
  else{const r=en.createReader(),lay=()=>r.readEntries(async ds=>{if(!ds.length)return xong();for(const x of ds)await docMuc(x,goc+en.name+'/',ra);lay()},()=>xong());lay()}});
/* gom [[đường dẫn, File]] thành {ten, tep} đúng khuôn một kỹ năng, hay ném lời báo cho người dùng */
async function gom(ds){let cap=[],ten='';
  const zip=ds.length===1&&/\.zip$/i.test(ds[0][0])?ds[0]:null;
  if(zip){ten=zip[0].replace(/^.*\//,'').replace(/\.zip$/i,'');if(zip[1].size>20*1024*1024)throw new Error('Tệp zip này lớn quá 20 MB. Kỹ năng chỉ gồm vài tệp chữ.');
    try{cap=await bungZip(await zip[1].arrayBuffer())}catch(e){throw new Error('Không đọc được tệp zip này.')}}
  else for(const x of ds.filter(x=>DUOI.test(x[0])&&x[1].size<=TRAN).slice(0,TRAN_TEP))cap.push([x[0],await x[1].text()]);
  cap=cap.map(x=>[String(x[0]).replace(/\\/g,'/').replace(/^\/+/,''),x[1]]);
  const goc=cap.map(x=>x[0]).filter(d=>/(^|\/)SKILL\.md$/i.test(d)).sort((a,b)=>a.length-b.length)[0];
  if(goc==null)throw new Error('Trong đó không có tệp SKILL.md nên chưa phải là một kỹ năng.');
  const dau=goc.slice(0,goc.length-8),tep={};let tong=0;
  cap.forEach(x=>{if(x[0].indexOf(dau)===0&&!/(^|\/)\.\.?(\/|$)/.test(x[0])){tep[x[0].slice(dau.length)]=x[1];tong+=x[1].length}});
  if(tong>TRAN)throw new Error('Kỹ năng này dài quá (hơn 300 KB chữ). Bỏ bớt tệp không cần rồi thử lại.');
  ten=HM.bv.kd(dau.replace(/\/$/,'').split('/').pop()||ten).replace(/ /g,'-').slice(0,40)||'ky-nang';
  return{ten,tep}}
/* bản đồ nhỏ đầu màn, cùng bộ vẽ và cùng cảnh với trang chính: lõi là trợ lý, ba vòng là ba nguồn kỹ năng (số trong vòng là số kỹ năng),
   mỗi kỹ năng một tia (xanh: đang bật). Cài hay bật thêm một kỹ năng thì một loạt hạt chạy từ vòng đó về trợ lý. */
const KB={W:660,H:320,CX:330,CY:150},VT=[['cong-ty',130,110,'CÔNG TY'],['vai',530,110,'THEO VIỆC'],['toi',330,262,'CỦA TÔI']];
HM.dangKy({ten:'ky-nang',nhan:'Kỹ năng của trợ lý',them:true,thu:30,luon:true,      /* B68 phần 2: thêm kỹ năng của tôi không chờ bước Drive */
  mount(goc,api){let the='dang',truoc=null,sua='';
    const B={pos:VT.map(v=>[v[1],v[2]]),nut:[],tia:[],lech:[],loe:{},tieu:-1,muc:(navigator.hardwareConcurrency||4)<=2?1:3,chu:[],ban:[]};
    const vt=i=>i<0?{x:KB.CX,y:KB.CY-38,tren:1}:{x:VT[i][1],y:VT[i][2]+30};      // tên lõi nằm trên lõi: bên dưới là đường nối xuống nút Của tôi
    goc.innerHTML='<div class="bv-cot m-kn"><p class="bv-phu">Kỹ năng là lời dặn để trợ lý làm tốt một loại việc, ví dụ soạn báo giá.</p><p class="bv-phu" id="kn-duong" role="status"></p>'
      +'<div id="kn-canh" hidden><div class="bd m-kn-bd"><div class="bd-sao-o"><div class="bd-zoom"><canvas class="bd-hat" aria-hidden="true"></canvas>'
        +'<svg class="bd-sao" viewBox="0 0 '+KB.W+' '+KB.H+'" role="img" aria-label="Trợ lý ở giữa; ba vòng là kỹ năng của công ty, kỹ năng theo việc của bạn và kỹ năng của riêng bạn. Số trong vòng là số kỹ năng."></svg>'
        +VT.map((v,i)=>'<span class="m-chinh-nhan" data-i="'+i+'" style="--mau:var(--dna-'+NGUON[v[0]][1]+')" aria-hidden="true">'+v[3]+'</span>').join('')
        +'<span class="m-chinh-nhan tam" data-i="-1" aria-hidden="true">TRỢ LÝ</span></div></div></div></div>'
      +'<div class="bv-hang" role="tablist" aria-label="Xem kỹ năng nào"><button type="button" class="dna-chip" role="tab" id="kn-t-dang" data-lam="the" data-the="dang"></button><button type="button" class="dna-chip" role="tab" id="kn-t-kho" data-lam="the" data-the="kho"></button></div>'
      +'<div class="bv-cot" id="kn-noi" role="tabpanel"></div>'
      +'<section class="dna-the bd-pb" style="--mau:var(--dna-p3)" id="kn-them" hidden><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">Thêm kỹ năng của tôi</h2></span>'
        +'<p>Một kỹ năng là một thư mục, bên trong có tệp tên SKILL.md ghi lời dặn. Kéo thư mục đó (hay tệp .zip của nó) thả vào ô dưới, hoặc bấm chọn. Thả lại thư mục cùng tên là cập nhật lên bản mới.</p>'
        +'<ol class="m-kn-tb"><li><strong>Bàn Việc rà</strong>Đọc trước từng dòng, tìm chỗ lạ.</li><li><strong>Bật cho riêng bạn</strong>Không có gì lạ thì bật ngay.</li>'
          +'<li><strong>Cả công ty dùng</strong>Bạn bấm Đề xuất cho công ty. Người điều hành duyệt và chọn tầng. Công ty phát xuống các bàn, mỗi lần sửa là một bản mới.</li></ol>'
        +'<div class="m-kn-tha" id="kn-tha"><span>Thả thư mục kỹ năng vào đây</span><div class="bv-hang"><button type="button" class="dna-nut" data-lam="chon" data-o="kn-o-muc">Chọn thư mục</button><button type="button" class="dna-nut" data-lam="chon" data-o="kn-o-zip">Chọn tệp .zip</button></div>'
        +'<input type="file" id="kn-o-muc" webkitdirectory hidden><input type="file" id="kn-o-zip" accept=".zip" hidden></div><div id="kn-kq" role="status"></div></section></div>';
    const $=id=>goc.querySelector('#'+id),e=HM.esc,canh=$('kn-canh'),C=this.canh=HM.bv.canh(canh,B,KB);
    const veBanDo=D=>{const n=VT.map(v=>D.filter(x=>x.nguon===v[0])),svg=canh.querySelector('svg');
      let o='<defs><radialGradient id="kn-tam"><stop offset="0" stop-color="#fff" stop-opacity=".85"/><stop offset=".3" stop-color="#ffd9a8" stop-opacity=".28"/><stop offset="1" stop-color="#ff9f43" stop-opacity="0"/></radialGradient></defs>'
        +'<g class="bd-troi"><circle cx="'+KB.CX+'" cy="'+KB.CY+'" r="56" fill="url(#kn-tam)"/>';
      n.forEach((ds,i)=>{const v=VT[i];o+=HM.cd.svgNut({i,a:i===2?0:Math.atan2(v[2]-KB.CY,v[1]-KB.CX),x:v[1],y:v[2],cx:KB.CX,cy:KB.CY,mau:'var(--dna-'+NGUON[v[0]][1]+')',r:24,dai:.8,
        tia:ds.slice(0,12).map(x=>({lop:x.bat===false?'tat':'ok',r:3,ten:x.ten||x.ma})),chu:String(ds.length)})});
      if(HM.dat(svg,o+'</g>'))HM.cd.gan(B,svg);
      const nay=n.map(ds=>ds.filter(x=>x.bat!==false).length);if(truoc)nay.forEach((x,i)=>{if(x>truoc[i])HM.cd.ban(B,i,-1,null,12)});truoc=nay;
      HM.bv.datNhan(canh,KB,vt);C.chay()};
    this.khiDoi=()=>{HM.bv.datNhan(canh,KB,vt);C.chay()};addEventListener('resize',this.khiDoi);
    /* B76: tác dụng một dòng là câu đầu của mô tả; ngày duyệt viết ngày/tháng/năm */
    const tacDung=t=>{t=String(t||'');const m=/^.*?[.!?](?=\s|$)/.exec(t);return m?m[0]:t};
    const ngay=s=>{const d=new Date(s*1000);return s>0&&!isNaN(d)?('0'+d.getDate()).slice(-2)+'/'+('0'+(d.getMonth()+1)).slice(-2)+'/'+d.getFullYear():''};
    const dong=(x,phai,sau,duoi)=>'<li><span>'+e(x.ten||x.ma)+(x.mo_ta?'<small>'+e(tacDung(x.mo_ta))+'</small>':'')+(x.ly_do?'<small>Hợp với bạn vì: '+e(x.ly_do)+'</small>':'')+(sau||'')+'</span>'+phai+(duoi||'')+'</li>';
    /* mục công ty phát: tầng, bản, ai duyệt, ngày nào; máy vừa nhận bản mới (7 ngày) thì ghi thêm một dòng */
    const duyetBoi=x=>{const n=ngay(x.luc);
      return(x.phien_ban?'<small>'+e((x.tang?'Tầng: '+x.tang+'. ':'')+'Bản '+x.phien_ban+(x.nguoi_duyet?', '+x.nguoi_duyet+' duyệt'+(n?' ngày '+n:''):'')+'.')+'</small>':'')
        +(x.cap_nhat>0&&Date.now()/1000-x.cap_nhat<7*86400?'<small class="bv-tot">Vừa cập nhật lên bản '+e(x.phien_ban)+'.</small>':'')};
    /* kỹ năng của tôi: ba bước kèm trạng thái từng bước */
    const tienDo=x=>{const d=x.dx||{};
      const b3=d.tt==='gui'?['cho','Đã gửi lên công ty. Chờ công ty nhận.']
        :d.tt==='loi'&&/^(Trùng|Giống)/.test(d.ly_do||'')?['loi','Công ty không nhận: '+e(d.ly_do)]
        :d.tt==='loi'?['loi','Chưa gửi được: '+e(d.ly_do||'')+' Bấm Đề xuất cho công ty để gửi lại.']
        :d.tt==='cho'?['cho','Công ty đã nhận, chờ sếp duyệt.']
        :d.tt==='chan'?['loi',e(d.ly_do||'Bị chặn. Mục đã vào hàng Chờ duyệt.')]
        :d.tt==='duyet'?['xong','Công ty đã nhận và đã phát'+(d.phien_ban?' bản '+e(d.phien_ban):'')+(d.tang?', tầng '+e(d.tang):'')+'. Các bàn tự nhận.']
        :d.tt==='bo'?['loi','Người điều hành chưa nhận. Sửa rồi thả lại bản mới nếu muốn gửi lại.']
        :x.duyet?['','Kỹ năng này chỉ bật cho riêng bạn.']:['','Chưa gửi. Muốn cả công ty dùng thì bấm Đề xuất cho công ty.'];
      return'<ol class="m-kn-tb" aria-label="Ba bước của kỹ năng này"><li class="xong"><strong>Bàn Việc rà</strong>'+(x.duyet?'Người điều hành đã xem và cho bật.':'Không thấy gì lạ.')+'</li>'
        +'<li'+(x.bat?' class="xong"':'')+'><strong>Bật cho riêng bạn</strong>'+(x.bat?'Đang bật.':'Đang tắt.')+'</li>'
        +'<li'+(b3[0]?' class="'+b3[0]+'"':'')+'><strong>Cả công ty dùng</strong>'+b3[1]+'</li></ol>'};
    const chan=x=>Array.isArray(x.quet)&&x.quet.length>0&&!x.duyet;
    const buoc=x=>{const g=x.giai_thich||{},v=x.xem||{},q=(x.quet||[]).filter(y=>typeof y==='string');
      return'<ol class="m-kn-buoc"><li><b>Vì sao chưa bật</b>'+e(g.vi_sao||'Kỹ năng này có chỗ cần người điều hành xem trước.')
          +(q.length?'<details><summary>Các dòng bị chặn ('+q.length+')</summary><ul class="m-tg-ds">'+q.map(y=>'<li>'+e(y)+'</li>').join('')+'</ul></details>':'')+'</li>'
        +'<li><b>Sửa thế nào</b>'+e(g.sua||'')+' <button type="button" class="dna-nut" data-lam="chon" data-o="kn-o-muc">Thêm bản đã sửa</button></li>'
        +'<li><b>Gửi người điều hành xem</b>'+(v.tt==='cho'?'<em class="bv-canh">Đang chờ người điều hành xem.</em>'
          :v.tt==='tu-choi'?'<em class="bv-loi">Người điều hành không cho bật: '+e(v.ly_do||'')+'</em> Sửa theo bước 2 rồi thêm lại.'
          :'Kỹ năng vẫn cần đúng những việc trên? Bấm nút dưới để gửi. Người điều hành đọc các dòng này rồi quyết định có cho bật không. '+N('xin-xem',x.ma,'Gửi người điều hành xem',true))+'</li></ol>'};
    /* B79: kỹ năng trợ lý soạn theo việc bạn hay làm. Chưa bấm Dùng thử thì không bật gì */
    const hieuQua=h=>!h||!h.du?'Đang đo. Sau 7 ngày dùng thử, Bàn Việc so số lần bạn bấm Chưa đúng trước và sau.'
      :h.giam>0?'Ít bị sửa hơn '+h.giam+'% so với trước khi dùng.':h.tot?'Không bị sửa nhiều hơn trước.':'Chưa thấy tốt hơn trước. Bạn sửa lời dặn hay xoá kỹ năng này.';
    const deXuat=ds=>!ds.length?'':'<section class="dna-the bd-pb" style="--mau:var(--dna-p3)" id="kn-dx"><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">Trợ lý đề xuất</h2><em>'+ds.length+'</em></span>'
      +'<p class="bv-phu">Trợ lý soạn sẵn kỹ năng theo việc bạn hay làm. Chỉ bạn thấy. Bạn bấm Dùng thử thì kỹ năng mới bật, và chỉ bật cho riêng bạn.</p>'
      +'<ul class="bv-ds">'+ds.map(x=>dong({ten:'Trợ lý thấy bạn hay làm '+x.viec+' ('+x.n+' lần). Thử kỹ năng '+x.ten+'?',mo_ta:x.mo_ta},
          N('tro-ly-dung',x.ma,'Dùng thử',true)+'<button type="button" class="dna-nut" data-lam="sua" data-ma="'+e(x.ma)+'">Sửa</button>'+N('tro-ly-bo',x.ma,'Bỏ'),'',
          sua===x.ma?'<div class="m-kn-sua"><label class="bv-nhan">Lời dặn của kỹ năng<textarea class="bv-o" id="kn-sua-o" rows="14" spellcheck="false">'+e(x.chu||'')+'</textarea></label>'
            +'<div class="bv-hang"><button type="button" class="dna-nut hm-nut-chinh" data-lam="luu-sua" data-ma="'+e(x.ma)+'">Lưu và dùng thử</button><button type="button" class="dna-nut" data-lam="sua" data-ma="">Thôi</button></div></div>':'')).join('')+'</ul></section>';
    const N=(lenh,ma,chu,chinh)=>'<button type="button" class="dna-nut'+(chinh?' hm-nut-chinh':'')+'" data-lam="lenh" data-lenh="'+lenh+'" data-ma="'+e(ma)+'">'+chu+'</button>';
    const ve=s=>{const K=((s&&s.tram)||{}).ky_nang,co=!!K&&typeof K==='object',D=co?(K.dang||[]).filter(x=>x&&x.ma):[],kho=co?(K.kho||[]).filter(x=>x&&x.ma):[];
      const L=co?(K.luat||[]).filter(x=>x&&x.ma):[],rong=co&&K.tong===0;      /* rong: cả thư viện công ty chưa có mục nào */
      const vai=co&&Array.isArray(K.vai)?K.vai.filter(v=>typeof v==='string'&&v):[];      /* B77: các vai công ty đang chọn cho bàn này */
      const TT=co&&Array.isArray(K.tu_tao)?K.tu_tao.filter(x=>x&&x.ma&&x.tt==='moi'&&!x.da_dung):[];      /* B79: đề xuất chưa dùng */
      if(sua&&!TT.some(x=>x.ma===sua))sua='';
      $('kn-t-dang').textContent='Đang dùng ('+D.length+')';$('kn-t-kho').textContent='Lấy từ công ty ('+kho.filter(x=>!x.da_cai).length+')';
      ['dang','kho'].forEach(k=>{$('kn-t-'+k).setAttribute('aria-selected',String(the===k));$('kn-t-'+k).classList.toggle('dang',the===k)});
      $('kn-them').hidden=!co;canh.hidden=!co;if(co)veBanDo(D);
      const du=co&&K.duong||{},luc=du.luc>0?new Date(du.luc*1000):null;      /* B78: đường đang dùng, lần nhận cuối */
      $('kn-duong').innerHTML=!co?'':K.tong<0||du.kenh==='chua-noi'&&!luc?'<span class="bv-canh">Chưa lấy được kỹ năng từ công ty. Bàn Việc đang thử lại.</span>'
        :'Nhận từ công ty '+(du.kenh==='hop-thu'?'qua hộp thư':du.kenh==='lan'?'qua mạng nội bộ':'')+(luc?', lần cuối '+('0'+luc.getHours()).slice(-2)+':'+('0'+luc.getMinutes()).slice(-2)+' ngày '+ngay(du.luc):'')+'.';
      if(!co)return HM.dat($('kn-noi'),'<section class="dna-the"><p class="bv-phu">Chưa có. Máy này chưa nhận được danh sách kỹ năng từ công ty.</p></section>');
      HM.dat($('kn-noi'),the==='kho'?'<section class="dna-the bd-pb" style="--mau:var(--dna-p2)"><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">Thư viện của công ty</h2></span>'
          +(kho.length?'<ul class="bv-ds">'+kho.map(x=>dong(x,x.da_cai?'<em class="bv-tot">Đã cài</em>':N('cai',x.ma,'Cài',true))).join('')+'</ul>'
            :'<p class="bv-phu">'+(rong?'Công ty chưa đưa kỹ năng nào lên.':'Chưa có kỹ năng nào của công ty hợp với việc của bạn.')+'</p>')+'</section>'
        :deXuat(TT)+(rong?'<section class="dna-the"><p>Công ty chưa đưa kỹ năng nào lên.</p><p class="bv-phu">Khi người điều hành duyệt kỹ năng đầu tiên, máy bạn tự nhận về trong 15 phút. Bạn vẫn thêm được kỹ năng của riêng mình ở dưới.</p></section>':'')
        +Object.keys(NGUON).map(k=>{const ds=L.concat(D).filter(x=>x.nguon===k);if(!ds.length&&k!=='toi')return'';
          return'<section class="dna-the bd-pb" style="--mau:var(--dna-'+NGUON[k][1]+')"><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">'+NGUON[k][0]+'</h2><em>'+ds.length+'</em></span>'
            +(k==='vai'&&vai.length?'<p class="bv-phu">Công ty tự chọn theo việc bạn làm: '+e(vai.join(', '))+'.</p>':'')
            +(ds.length?'<ul class="bv-ds">'+ds.map(x=>k!=='toi'?dong(x,'<em class="bv-phu">'+(k==='quy-tac'?'Luôn theo':'Luôn bật')+'</em>',duyetBoi(x))
              :chan(x)?dong(x,N('xoa',x.ma,'Xoá'),buoc(x))
              :dong(x,N(x.bat?'tat':'bat',x.ma,x.bat?'Tắt':'Bật',!x.bat)+(x.duyet||x.dx&&x.dx.tt!=='loi'||x.tro_ly&&!(x.hq&&x.hq.tot)?''
                      :N('de-xuat',x.ma,x.tro_ly?'Lưu lên thư viện công ty':'Đề xuất cho công ty',!!x.tro_ly))+N('xoa',x.ma,'Xoá'),
                    (x.tro_ly?'<small class="bv-canh">Trợ lý đề xuất</small><small>'+e(hieuQua(x.hq))+'</small>':'')+(x.ban>1?'<small>Bản '+e(x.ban)+' của bạn.</small>':''),
                    x.tro_ly&&!x.dx?'':tienDo(x))).join('')+'</ul>'
              :'<p class="bv-phu">Bạn chưa thêm kỹ năng nào của riêng mình.</p>')
            +(k==='toi'&&Array.isArray(K.tu_tao)?'<p class="bv-phu">'+(K.tu_tao_tat?'Đang tắt gợi ý kỹ năng theo việc bạn hay làm. '+N('tro-ly-bat','','Bật lại gợi ý')
              :'Trợ lý tự gợi ý kỹ năng theo việc bạn hay làm, chỉ bạn thấy. '+N('tro-ly-tat','','Tắt gợi ý'))+'</p>':'')+'</section>'}).join(''))};
    const XONG={'tro-ly-dung':'Đã bật cho riêng bạn. Trợ lý dùng từ việc kế tiếp.','tro-ly-bo':'Đã bỏ đề xuất này.','tro-ly-tat':'Đã tắt gợi ý kỹ năng.',
      'tro-ly-bat':'Đã bật lại gợi ý kỹ năng.',cai:'Đã cài. Trợ lý dùng được từ việc kế tiếp.',bat:'Đã bật.',tat:'Đã tắt.',xoa:'Đã xoá.','de-xuat':'Đã gửi đề xuất về công ty.','xin-xem':'Đã gửi. Đang chờ người điều hành xem.'};
    const gui=async ds=>{const kq=$('kn-kq');kq.innerHTML='<p class="bv-phu">Đang đọc…</p>';let k;
      try{k=await gom(ds)}catch(err){kq.innerHTML='<p class="bv-loi">'+e(err.message)+'</p>';return}
      const j=await api.lam('ky-nang-them',k),q=(j&&Array.isArray(j.quet)?j.quet:[]).filter(x=>typeof x==='string');
      kq.innerHTML=!j||j.loi?'<p class="bv-loi">'+e(HM.loiDoc(j&&j.loi))+'</p>'
        :q.length?'<p class="bv-canh">Đã lưu kỹ năng "'+e(k.ten)+'" nhưng chưa bật. Làm theo ba bước:</p>'+buoc({ma:j.ma,quet:q,giai_thich:j.giai_thich})
        :'<p class="bv-tot">'+(j.ban>1?'Đã cập nhật kỹ năng "'+e(k.ten)+'" lên bản '+e(j.ban)+'.':'Đã thêm và bật kỹ năng "'+e(k.ten)+'" cho riêng bạn.')
          +(j.dx&&j.dx.tt!=='loi'?' Đã gửi lên công ty.':'')+'</p>'+tienDo({bat:true,dx:j.dx})};
    HM.bam(goc,{
      the:b=>{the=b.dataset.the;ve(api.trang())},
      chon:b=>$(b.dataset.o).click(),
      sua:b=>{sua=b.dataset.ma||'';ve(api.trang());const o=$('kn-sua-o');if(o)o.focus()},
      'luu-sua':b=>{const o=$('kn-sua-o');HM.lam(b,'ky-nang',{lenh:'tro-ly-dung',ma:b.dataset.ma,chu:o?o.value:''},XONG['tro-ly-dung']).then(j=>{if(j){sua='';ve(api.trang())}})},
      lenh:async b=>{const l=b.dataset.lenh;if(!XONG[l])return;if(l==='xoa'&&!await HM.hoi('Xoá kỹ năng này khỏi máy của bạn?','Xoá'))return;HM.lam(b,'ky-nang',{lenh:l,ma:b.dataset.ma},XONG[l])}
    });
    goc.addEventListener('change',ev=>{const o=ev.target;if(o.type!=='file'||!o.files.length)return;gui([].map.call(o.files,f=>[f.webkitRelativePath||f.name,f]));o.value=''});
    const tha=$('kn-tha'),coTep=ev=>ev.dataTransfer&&[].indexOf.call(ev.dataTransfer.types||[],'Files')>=0;
    /* B78: cả màn nhận thả (trước chỉ ô nhỏ; thả lệch ra ngoài thì trang chung bắt mà không báo gì) */
    ['dragenter','dragover'].forEach(k=>goc.addEventListener(k,ev=>{if(!coTep(ev)||$('kn-them').hidden)return;ev.preventDefault();tha.classList.add('tren')}));
    goc.addEventListener('dragleave',ev=>{if(!goc.contains(ev.relatedTarget))tha.classList.remove('tren')});
    goc.addEventListener('drop',async ev=>{if(!coTep(ev)||$('kn-them').hidden)return;ev.preventDefault();tha.classList.remove('tren');
      const kq=$('kn-kq'),ra=[],muc=[].map.call(ev.dataTransfer.items||[],i=>i.webkitGetAsEntry&&i.webkitGetAsEntry()).filter(Boolean);
      kq.innerHTML='<p class="bv-phu">Đang đọc…</p>';tha.scrollIntoView({block:'nearest'});
      for(const en of muc)await docMuc(en,'',ra);
      if(ra.length)gui(ra);else kq.innerHTML='<p class="bv-loi">Không thấy tệp nào trong đó. Thả thư mục kỹ năng (có tệp SKILL.md) hay tệp .zip của nó.</p>'});
    this.bo=api.nghe(ve);
  },
  unmount(){this.bo&&this.bo();removeEventListener('resize',this.khiDoi);if(this.canh)this.canh.huy();this.canh=null}
});
