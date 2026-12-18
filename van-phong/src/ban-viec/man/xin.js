/* ================= man/xin.js: xin xem tài liệu thuộc bộ phận khác (B80) =================
   File chỉ đi qua Google Drive: công ty không chép file hộ ai. Người giữ tự bấm Chia sẻ trên Drive của họ; Bàn Việc chỉ mở file trên Drive và
   chép sẵn Gmail người xin. Trang gọi cổng xin-tai-lieu của Bàn Việc trên máy này: {lenh: ds|tim|gui|bam|mo|chep, ...} -> {ok, ds, tra, cho, ...}.
   Không nối được mạng công ty thì Bàn Việc ghi phiếu vào hộp thư và trả {phieu}; trang chờ câu trả lời trong tra[phieu] (HM.xin.cho).
   HM.xin dùng chung: trang chính gọi HM.xin.tim và HM.xin.ketQua để bày nhóm "Ở người khác" dưới kết quả tìm, HM.xin.gan cho nút Xin xem.
   Tên tài liệu, tên người là dữ liệu: luôn qua HM.esc. */
const XE=HM.esc,XT={ds:null};
const xTT={cho:'Đang chờ duyệt','dong-y':'Đã đồng ý','tu-choi':'Không đồng ý','het-han':'Hết hạn xem',huy:'Đã huỷ'};
const xLuc=s=>{if(!s)return'';const d=new Date(s*1000),p=n=>String(n).padStart(2,'0');return p(d.getHours())+':'+p(d.getMinutes())+' '+p(d.getDate())+'/'+p(d.getMonth()+1)};
const xDs=a=>(a||[]).join(', ')||'sếp';
const xTen=x=>x.ten?'“'+XE(x.ten)+'”':'tài liệu thuộc bộ phận '+XE(x.bp_ten);
HM.xin={
  ds:()=>XT.ds,
  async goi(lenh,than){const j=await HM.api.lam('xin-tai-lieu',Object.assign({lenh},than||{}),false,true);if(j&&j.ds)XT.ds=j.ds;return j},
  /* đường hộp thư: chờ câu trả lời của công ty cho phiếu vừa ghi, tối đa 2 phút */
  async cho(j){if(!j||j.loi||!j.phieu)return j;const ma=j.phieu;
    for(let i=0;i<40;i++){await new Promise(x=>setTimeout(x,3000));const k=await HM.xin.goi('ds'),t=k&&k.tra&&k.tra[ma];if(t)return t.error?{loi:t.error}:Object.assign({ok:true},t)}
    return{loi:'Mạng công ty đang chậm. Em vẫn giữ yêu cầu và tự gửi, có kết quả em báo.',mang:true}},
  async lam(lenh,than){return HM.xin.cho(await HM.xin.goi(lenh,than))},
  /* câu hỏi trợ lý kiểu "hợp đồng X ở đâu", "ai giữ ...": phần tên tài liệu, hay '' khi không phải câu hỏi chỗ để */
  cau(q){const s=String(q||'');if(!/(ở\s*đâu|o\s*dau|của\s*ai|cua\s*ai|ai\s*giữ|ai\s*giu)/i.test(s))return'';
    return s.replace(/(ở\s*đâu|o\s*dau|nằm|của\s*ai|cua\s*ai|ai\s*giữ|ai\s*giu|hồ\s*sơ|ho\s*so|tài\s*liệu|tai\s*lieu|file|cho\s*em|vậy|\?)/gi,' ').replace(/\s+/g,' ').trim()},
  /* tìm ở người khác: x = {q, loc, dang, loi, kq, mo, da}; xong thì x.kq là danh sách công ty trả */
  async tim(x){x.dang=true;x.loi='';const j=await HM.xin.lam('tim',{q:x.q,bp:x.loc});x.dang=false;
    if(!j||j.loi){x.loi=(j&&j.loi)||'Chưa hỏi được công ty.';x.kq=[]}else x.kq=j.kq||[];return x},
  ketQua(x){if(!x)return'';const dau='<h3 class="dna-nhan">Ở người khác</h3>';
    if(x.dang)return dau+'<p class="bv-phu">Đang hỏi công ty xem người khác có tài liệu này không…</p>';
    if(x.loi)return dau+'<p class="bv-canh">'+XE(HM.loiDoc(x.loi))+'</p>';
    const bp=(XT.ds&&XT.ds.bo_phan)||[],loc=bp.length?'<div class="bv-hang m-xin-loc" role="group" aria-label="Lọc theo bộ phận">'
      +[['','Mọi bộ phận']].concat(bp.map(b=>[b.ma,b.ten])).map(([m,t])=>'<button type="button" class="dna-chip" data-lam="xin-loc" data-bp="'+XE(m)+'" aria-pressed="'+(x.loc===m)+'">'+XE(t)+'</button>').join('')+'</div>':'';
    if(!x.kq.length)return dau+loc+'<p class="bv-phu">Người khác cũng không có tài liệu nào khớp'+(x.loc?' trong bộ phận này':'')+'.</p>';
    const nhom=[];x.kq.forEach(a=>{let g=nhom.find(n=>n.bp===a.bp);if(!g)nhom.push(g={bp:a.bp,ten:a.bp_ten,ds:[]});g.ds.push(a)});
    return loc+nhom.map(g=>'<h3 class="dna-nhan">Bộ phận '+XE(g.ten)+' ('+g.ds.length+')</h3><ul class="bv-ds">'+g.ds.map(a=>{
      const phu=a.an?'Người duyệt: '+xDs(a.duyet):'Bộ phận '+a.bp_ten+' · Người giữ: '+a.giu+' · Người duyệt: '+xDs(a.duyet);
      const nut=x.mo===a.k?'<form class="m-xin-f" data-k="'+XE(a.k)+'"><label class="bv-nhan" for="xin-ly">Lý do xin xem (một dòng)</label>'
          +'<input class="bv-o" id="xin-ly" name="ly" type="text" maxlength="200" autocomplete="off" required data-go>'
          +'<div class="bv-hang"><button type="submit" class="dna-nut hm-nut-chinh">Gửi</button><button type="button" class="dna-nut" data-lam="xin-thoi">Thôi</button></div></form>'
        :x.da&&x.da[a.k]?'<span class="bv-tot">Đã gửi xin</span>':'<button type="button" class="dna-nut" data-lam="xin-xem" data-k="'+XE(a.k)+'">Xin xem</button>';
      return'<li><span>'+(a.an?'Có tài liệu phù hợp, thuộc bộ phận '+XE(a.bp_ten):XE(a.ten))+'<small>'+XE(phu)+'</small></span>'+nut+'</li>'}).join('')+'</ul>').join('')},
  /* gắn nút Xin xem, Thôi, lọc bộ phận và ô lý do trong một khung. lay(): x hiện tại; ve(): vẽ lại khung */
  gan(goc,lay,ve){
    HM.bam(goc,{'xin-xem':b=>{const x=lay();if(!x)return;x.mo=b.dataset.k;ve();const o=goc.querySelector('#xin-ly');if(o)o.focus()},
      'xin-thoi':()=>{const x=lay();if(x){x.mo='';ve()}},
      'xin-loc':b=>{const x=lay();if(!x)return;x.loc=b.dataset.bp;x.mo='';HM.xin.tim(x).then(()=>{if(lay()===x)ve()});ve()}});
    goc.addEventListener('submit',async e=>{const f=e.target.closest('.m-xin-f');if(!f)return;e.preventDefault();e.stopPropagation();const x=lay(),ly=f.elements.ly.value.trim();
      if(ly.length<3)return HM.bao('Ghi lý do xin xem, ít nhất 3 chữ.',true);const nut=f.querySelector('[type=submit]');nut.disabled=true;
      const j=await HM.xin.lam('gui',{k:f.dataset.k,ly});if(nut.isConnected)nut.disabled=false;
      if(!j||j.loi)return HM.bao(HM.loiDoc(j&&j.loi),j&&j.mang?'cho':true);
      if(x){x.da=x.da||{};x.da[f.dataset.k]=1;x.mo=''}ve();
      HM.bao(j.gop?'Bạn đã xin tài liệu này rồi, em gộp vào yêu cầu cũ.':'Đã gửi xin xem. Có kết quả em báo ngay; xem ở Thêm › Tài liệu.',false,7000)},true)}
};
/* ---------- màn Xin tài liệu (B82 gọn): ba thẻ có số đếm, mỗi yêu cầu một dòng, lọc nhanh, nhật ký 50 dòng một trang ----------
   Thẻ "Cần tôi duyệt": việc người giữ cần chia sẻ hay gỡ chia sẻ, rồi yêu cầu bộ phận bạn được xin. Khung (thẻ, lọc, ô tìm) dựng một lần;
   lần lấy lại 6 giây một lần chỉ vẽ lại danh sách, nên chữ đang gõ trong ô tìm không mất. */
const XM={goc:null,hen:0,tc:'',the:'',loc:'',q:'',mo:'',trang:0};
const XVIEC={chia:'Cần chia sẻ',go:'Cần gỡ chia sẻ'},XLOP={cho:'cho',chia:'cho',go:'cho','dong-y':'ok','tu-choi':'loi'},XMAU={duyet:'var(--dna-p2)',cua:'var(--dna-p6)',nk:'var(--dna-p3)'},XLOC=[['','Tất cả'],['cho','Chờ duyệt'],['dong-y','Đã đồng ý'],['tu-choi','Từ chối']],XTRANG=50;
const xKd=s=>String(s||'').normalize('NFD').replace(/[̀-ͯ]/g,'').replace(/đ/gi,'d').toLowerCase();
function xNut(chu,lam,ma,chinh){return'<button type="button" class="dna-nut'+(chinh?' hm-nut-chinh':'')+'" data-lam="'+lam+'" data-ma="'+XE(ma)+'">'+chu+'</button>'}
function xCacThe(d){const duyet=(d.can_chia||[]).length+(d.can_go||[]).length+(d.can_duyet||[]).filter(v=>v.tt==='cho').length;
  return[['duyet','Cần tôi duyệt',duyet],['cua','Tôi đã xin',(d.cua_toi||[]).length]].concat(d.sep?[['nk','Nhật ký',-1]]:[])}
function xDong(the,d){
  if(the==='duyet')return(d.can_chia||[]).map(v=>Object.assign({viec:'chia'},v)).concat((d.can_go||[]).map(v=>Object.assign({viec:'go'},v)),d.can_duyet||[]);
  return(the==='cua'?d.cua_toi:d.nhat_ky)||[]}
function xLocDong(ds){const k=xKd(XM.q).trim();
  return ds.filter(v=>(!XM.loc||(XM.loc==='dong-y'?v.tt==='dong-y'||v.tt==='het-han':v.tt===XM.loc))&&(!k||xKd([v.ten,v.bp_ten,v.nguoi,v.giu].join(' ')).includes(k)))}
function xNutDong(the,v){
  if(v.viec==='chia')return xNut('Mở để chia sẻ','xm-mo-chia',v.ma,true)+xNut('Đã chia sẻ xong','xm-da-chia',v.ma);
  if(v.viec==='go')return xNut('Mở để gỡ','xm-mo-chia',v.ma,true)+xNut('Đã gỡ xong','xm-da-go',v.ma);
  if(the==='duyet'&&v.tt==='cho')return xNut('Đồng ý','xm-dong-y',v.ma,true)+xNut('Từ chối','xm-tu-choi',v.ma);
  if(the==='cua')return v.tt==='dong-y'?xNut('Mở trên Drive','xm-mo',v.ma,true):v.tt==='cho'?xNut('Huỷ','xm-huy',v.ma):'';
  return''}
function xChiTiet(the,v,d){const c=[];
  if(v.ly)c.push('Lý do xin: '+XE(v.ly));
  if(v.viec==='chia')c.push((v.gmail?'Gmail người xin: '+XE(v.gmail)+'. ':'')+'Bấm Chia sẻ trên Drive, dán Gmail, chọn Người xem, đặt hạn '+d.han_ngay+' ngày nếu Drive cho chọn.');
  if(v.viec==='go')c.push('Mở file, bấm Chia sẻ, bỏ '+XE(v.gmail||v.nguoi)+'. Công ty không tự gỡ.');
  if(v.ai&&v.tt!=='cho')c.push((v.tt==='tu-choi'?'Không đồng ý: ':v.tt==='huy'?'Huỷ: ':'Đồng ý: ')+XE(v.ai)+(v.luc_xet?' lúc '+xLuc(v.luc_xet):''));
  if(v.ly_tc)c.push('Lý do không đồng ý: '+XE(v.ly_tc));
  if(v.tt==='dong-y'&&the==='cua')c.push((v.chia?'Đã chia sẻ cho bạn.':'Chờ người giữ bấm Chia sẻ.')+' Hết hạn '+xLuc(v.han)+'.');
  if(v.giu)c.push('Người giữ: '+XE(v.giu));
  return c.map(x=>'<p>'+x+'</p>').join('')}
function xMotDong(the,v,d){const k=(v.viec||'')+v.ma,mo=XM.mo===k,id='xm-ct-'+XE(k);
  const tt=v.viec||v.tt,ai=the==='cua'?(v.giu||''):v.nguoi;
  return'<li class="m-xin-dong'+(mo?' mo':'')+'"><button type="button" class="m-xin-tom" data-lam="xm-dong" data-k="'+XE(k)+'" aria-expanded="'+mo+'"'+(mo?' aria-controls="'+id+'"':'')+'>'
    +HM.tp.loai(v.ten)+'<b>'+(v.ten?XE(v.ten):'Tài liệu kín')+'</b><span>'+XE(ai||'')+'</span><span>'+XE(v.bp_ten||'')+'</span><span>'+xLuc(v.luc)+'</span></button>'
    +'<i class="tp-tt m-xin-tt '+(XLOP[tt]||'')+'">'+XE(XVIEC[v.viec]||xTT[v.tt]||'')+'</i><div class="m-xin-nut">'+xNutDong(the,v)+'</div>'
    +(mo?'<div class="m-xin-ct" id="'+id+'">'+xChiTiet(the,v,d)+'</div>':'')
    +(XM.tc===v.ma&&the==='duyet'&&!v.viec?'<form class="m-xin-tc" data-ma="'+XE(v.ma)+'"><label class="bv-nhan" for="xin-tc">Lý do không đồng ý</label><input class="bv-o" id="xin-tc" name="ly" maxlength="200" required data-go>'
      +'<div class="bv-hang"><button type="submit" class="dna-nut hm-nut-chinh">Gửi</button><button type="button" class="dna-nut" data-lam="xm-thoi">Thôi</button></div></form>':'')+'</li>'}
const XRONG={duyet:'Chưa ai xin tài liệu của bộ phận bạn. Có người xin thì yêu cầu hiện ở đây, bạn bấm Đồng ý hay Không đồng ý.',
  cua:'Bạn chưa xin tài liệu nào. Muốn xem tài liệu của bàn khác: gõ tên vào ô Tìm tài liệu ở trang chính, rồi bấm Xin xem. Người giữ đồng ý là bạn mở được.',
  nk:'Chưa có ai xin tài liệu. Mỗi lần có người xin xem, dòng ghi lại hiện ở đây.'};
function xVe(){const g=XM.goc,d=XT.ds;if(!g)return;
  if(!d||!d.ten){delete g.dataset.khung;return HM.dat(g,HM.tp.rong('nguoi',d?'Máy này chưa gắn với ai trong danh sách người của công ty. Nhờ người điều hành thêm.':'Đang lấy danh sách từ công ty…'))}
  const the=xCacThe(d);if(!the.some(t=>t[0]===XM.the))XM.the=the[0][2]>0?'duyet':'cua';
  if(g.dataset.khung!==the.map(t=>t[0]).join()){g.dataset.khung=the.map(t=>t[0]).join();
    HM.dat(g,'<div class="bv-cot m-xin">'+HM.tp.dau('tep','Xin xem tài liệu của bộ phận khác','File chỉ đi qua Google Drive. Người giữ tự bấm Chia sẻ, công ty không chép file hộ ai.','var(--dna-p6)')+'<div class="bv-hang m-xin-the" role="tablist" aria-label="Xem phần nào">'+the.map(t=>'<button type="button" class="dna-chip" role="tab" id="xm-t-'+t[0]+'" data-lam="xm-the" data-the="'+t[0]+'" aria-controls="xm-noi"></button>').join('')+'</div>'
      +'<div class="m-xin-loc"><div class="bv-hang" role="group" aria-label="Lọc theo trạng thái">'+XLOC.map(l=>'<button type="button" class="dna-chip" data-lam="xm-loc" data-loc="'+l[0]+'">'+l[1]+'</button>').join('')+'</div>'
      +'<label class="vh bv-vh" for="xm-q">Tìm theo tên tài liệu hay tên người</label><input class="bv-o m-xin-q" id="xm-q" type="search" placeholder="Tìm tên tài liệu, tên người" autocomplete="off" maxlength="80"></div>'
      +'<div id="xm-noi" role="tabpanel"></div></div>');
    g.querySelector('#xm-q').value=XM.q}
  the.forEach(t=>{const b=g.querySelector('#xm-t-'+t[0]);b.innerHTML=XE(t[1])+(t[2]>=0?'<b>'+t[2]+'</b>':'');b.setAttribute('aria-selected',String(XM.the===t[0]));b.classList.toggle('dang',XM.the===t[0])});
  g.querySelectorAll('[data-lam="xm-loc"]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.loc===XM.loc)));
  const p=g.querySelector('#xm-noi');p.setAttribute('aria-labelledby','xm-t-'+XM.the);p.style.setProperty('--mau',XMAU[XM.the]);
  const ds=xLocDong(xDong(XM.the,d)),nk=XM.the==='nk',so=Math.max(1,Math.ceil(ds.length/XTRANG));if(XM.trang>=so)XM.trang=so-1;
  const hien=nk?ds.slice(XM.trang*XTRANG,(XM.trang+1)*XTRANG):ds;
  HM.dat(p,!ds.length?HM.tp.rong(XM.loc||XM.q?'tim':'tep',XM.loc||XM.q?'Không có yêu cầu nào khớp. Gõ ít chữ hơn hay bỏ lọc bộ phận.':XRONG[XM.the])
    :'<ul class="m-xin-ds">'+hien.map(v=>xMotDong(XM.the,v,d)).join('')+'</ul>'
      +(nk&&so>1?'<div class="bv-hang m-xin-trang"><button type="button" class="dna-nut" data-lam="xm-trang" data-b="-1"'+(XM.trang?'':' disabled')+'>Trang trước</button><span>'
        +(XM.trang*XTRANG+1)+' tới '+Math.min(ds.length,(XM.trang+1)*XTRANG)+' trong '+ds.length+'</span><button type="button" class="dna-nut" data-lam="xm-trang" data-b="1"'+(XM.trang<so-1?'':' disabled')+'>Trang sau</button></div>':''))}
async function xBam(b,q,ly){const j=await HM.xin.lam('bam',{ma:b.dataset.ma,q,ly:ly||''});if(!j||j.loi){HM.bao(HM.loiDoc(j&&j.loi),j&&j.mang?'cho':true);await HM.xin.goi('ds');xVe();return null}
  await HM.xin.goi('ds');xVe();return j}
async function xMoChia(ma){const c=await HM.xin.goi('chep',{ma}),m=await HM.xin.goi('mo',{ma});if(!m||m.loi)return HM.bao(HM.loiDoc(m&&m.loi),true);
  HM.bao('Đã mở tài liệu trên Drive.'+(c&&c.da_chep?' Gmail người xin đã chép sẵn: bấm Chia sẻ rồi dán.':c&&c.gmail?' Gmail người xin: '+c.gmail+'.':''),false,9000)}
HM.dangKy({ten:'xin-tai-lieu',nhan:'Xin tài liệu',them:true,thu:6,dem:t=>{const x=(t&&t.xin)||{};return(x.duyet||0)+(x.chia||0)+(x.go||0)},
  mount(goc){XM.goc=goc;xVe();const lay=()=>{if(document.visibilityState==='visible')HM.xin.goi('ds').then(xVe)};lay();XM.hen=setInterval(lay,6000);
    HM.bam(goc,{'xm-dong-y':async b=>{const ma=b.dataset.ma;if(!await xBam(b,'dong-y'))return;
        if(((XT.ds||{}).can_chia||[]).some(v=>v.ma===ma))xMoChia(ma);else HM.bao('Đã đồng ý. Người giữ tài liệu sẽ bấm Chia sẻ.')},
      'xm-tu-choi':b=>{XM.tc=b.dataset.ma;xVe();const o=goc.querySelector('#xin-tc');if(o)o.focus()},
      'xm-thoi':()=>{XM.tc='';xVe()},
      'xm-the':b=>{XM.the=b.dataset.the;XM.mo='';XM.tc='';XM.trang=0;xVe()},
      'xm-loc':b=>{XM.loc=b.dataset.loc;XM.trang=0;xVe()},
      'xm-dong':b=>{XM.mo=XM.mo===b.dataset.k?'':b.dataset.k;xVe()},
      'xm-trang':b=>{XM.trang+=+b.dataset.b;xVe();const p=goc.querySelector('#xm-noi');if(p)p.scrollIntoView({block:'start'})},
      'xm-mo-chia':b=>xMoChia(b.dataset.ma),
      'xm-da-chia':async b=>{if(await xBam(b,'da-chia'))HM.bao('Đã báo người xin: bạn đã chia sẻ.')},
      'xm-da-go':async b=>{if(await xBam(b,'da-go'))HM.bao('Đã ghi: bạn đã gỡ chia sẻ.')},
      'xm-huy':async b=>{if(await HM.hoi('Huỷ yêu cầu xin xem này?','Huỷ yêu cầu','Giữ lại')&&await xBam(b,'huy'))HM.bao('Đã huỷ yêu cầu.')},
      'xm-mo':async b=>{const j=await HM.xin.goi('mo',{ma:b.dataset.ma});if(!j||j.loi)HM.bao(HM.loiDoc(j&&j.loi),true);else HM.bao('Đã mở trên Drive. Chưa xem được thì chờ người giữ bấm Chia sẻ.')}});
    goc.addEventListener('input',e=>{if(e.target.id==='xm-q'){XM.q=e.target.value;XM.trang=0;xVe()}});
    goc.addEventListener('submit',async e=>{const f=e.target.closest('.m-xin-tc');if(!f)return;e.preventDefault();const ly=f.elements.ly.value.trim();
      if(ly.length<3)return HM.bao('Ghi lý do không đồng ý, ít nhất 3 chữ.',true);if(await xBam(f,'tu-choi',ly)){XM.tc='';xVe();HM.bao('Đã báo người xin kèm lý do.')}})},
  unmount(){clearInterval(XM.hen);XM.goc=null;XM.tc='';XM.mo=''}});
/* ---------- màn Bộ phận (chỉ đọc; B88: lưới thẻ theo kiểu trang chính): mỗi bộ phận một thẻ có màu riêng (vạch, chấm), tên lớn, dòng "X người · Y người
   duyệt", vòng chữ cái đầu của người duyệt, loại tài liệu dạng chip; bộ phận của bạn đứng đầu, viền sáng, nhãn "Bộ phận của bạn". Bấm thẻ thì danh
   sách người đầy đủ trượt ra ngay trong thẻ. Hai cột ở 1366 px, một cột khi hẹp. ---------- */
const XB={goc:null,mo:''};
function xbThe(b,i,cua){const mo=XB.mo===b.ma,id='bp-ct-'+XE(b.ma),n=b.nguoi.length,dy=b.duyet||[];
  return'<li class="dna-the bd-pb tp-the m-bp-the'+(cua?' cua':'')+(mo?' mo':'')+'" style="--mau:'+HM.tp.MAU[i%HM.tp.MAU.length]+'">'
    +'<button type="button" class="m-bp-mo" data-lam="bp-mo" data-ma="'+XE(b.ma)+'" aria-expanded="'+mo+'"'+(mo?' aria-controls="'+id+'"':'')+'>'
    +'<span class="m-bp-ten"><i class="dna-cham" aria-hidden="true"></i><b>'+XE(b.ten)+'</b>'+(cua?'<span class="dna-nhan m-bp-cua">Bộ phận của bạn</span>':'')+'<i class="m-bp-mui" aria-hidden="true"></i></span>'
    +'<span class="m-bp-so">'+(n?'<span>'+n+' người · '+(dy.length?dy.length+' người duyệt':'sếp duyệt')+'</span>':HM.tp.tt('cho','Chưa có ai: chỉ sếp duyệt'))+HM.tp.vong(dy,2,'Người duyệt')+'</span>'
    +'<span class="m-bp-loai">'+(b.loai.length?b.loai.map(l=>'<i>'+XE(l)+'</i>').join(''):'<span class="bv-phu">Chưa có loại tài liệu nào</span>')+'</span></button>'
    +(mo?'<div class="m-bp-ct" id="'+id+'"><p><b>Người trong bộ phận</b>'+XE(b.nguoi.join(', ')||'chưa có ai')+'</p><p><b>Người duyệt khi có ai xin xem</b>'+XE(xDs(b.duyet))+'</p></div>':'')+'</li>'}
function xbVe(){const g=XB.goc,d=XT.ds;if(!g)return;
  if(!d||!d.bo_phan||!d.bo_phan.length)return HM.dat(g,HM.tp.rong('nguoi','Đang lấy danh sách bộ phận từ công ty…'));
  const cua=d.bo_phan.find(b=>b.ma===d.bp),ds=d.bo_phan.map((b,i)=>[b,i]),xep=(cua?ds.filter(x=>x[0]===cua):[]).concat(ds.filter(x=>x[0]!==cua));
  HM.dat(g,'<div class="bv-cot m-bp'+(XB.da?' da':'')+'">'+HM.tp.dau('nguoi',cua?'Bạn thuộc bộ phận <b>'+XE(cua.ten)+'</b>.':'Bạn chưa thuộc bộ phận nào. Người điều hành sẽ gán.','Cần tài liệu bộ phận khác thì tìm rồi bấm Xin xem. Bấm một thẻ để xem đủ tên người.',cua?HM.tp.MAU[d.bo_phan.indexOf(cua)%HM.tp.MAU.length]:'')
    +'<ul class="m-bp-luoi tp-luoi">'+xep.map(([b,i])=>xbThe(b,i,b===cua)).join('')+'</ul></div>');XB.da=1}
HM.dangKy({ten:'bo-phan',nhan:'Bộ phận',them:true,thu:7,
  mount(goc){XB.goc=goc;xbVe();HM.xin.goi('ds').then(xbVe);HM.bam(goc,{'bp-mo':b=>{XB.mo=XB.mo===b.dataset.ma?'':b.dataset.ma;xbVe()}})},unmount(){XB.goc=null;XB.mo='';XB.da=0}});
/* ở mọi màn: có người xin tài liệu của bộ phận bạn, hay yêu cầu của bạn vừa có kết quả: báo một dòng */
let xTruoc=null;
HM.api.nghe(s=>{const x=(s&&s.tram&&s.tram.xin)||null;if(!x)return;const n=(x.duyet||0)+(x.chia||0)+(x.go||0),kq={};(x.cua||[]).forEach(([m,t])=>{kq[m]=t});
  if(xTruoc&&HM.dh.hien()!=='xin-tai-lieu'){
    if(n>xTruoc.n)HM.bao('Có người xin tài liệu hay cần bạn chia sẻ. Bấm Thêm, chọn Tài liệu.',false,9000);
    else{const moi=Object.keys(kq).find(m=>xTruoc.kq[m]==='cho'&&kq[m]!=='cho');if(moi)HM.bao(kq[moi]==='dong-y'?'Yêu cầu xin xem của bạn đã được đồng ý. Bấm Thêm, chọn Tài liệu để mở.':'Yêu cầu xin xem của bạn đã có kết quả. Bấm Thêm, chọn Tài liệu.',false,9000)}}
  xTruoc={n,kq}});
