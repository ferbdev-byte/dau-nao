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
      HM.bao(j.gop?'Bạn đã xin tài liệu này rồi, em gộp vào yêu cầu cũ.':'Đã gửi xin xem. Có kết quả em báo ngay; xem ở Thêm › Xin tài liệu.',false,7000)},true)}
};
/* ---------- màn Xin tài liệu: người khác xin tài liệu của bộ phận bạn, việc bạn cần chia sẻ hay gỡ, yêu cầu của bạn, nhật ký (sếp) ---------- */
const XM={goc:null,hen:0,tc:''};
function xNut(chu,lam,ma,chinh){return'<button type="button" class="dna-nut'+(chinh?' hm-nut-chinh':'')+'" data-lam="'+lam+'" data-ma="'+XE(ma)+'">'+chu+'</button>'}
function xVe(){const g=XM.goc,d=XT.ds;if(!g)return;
  if(!d||!d.ten)return HM.dat(g,'<div class="bv-cot"><div class="dna-the"><p class="bv-phu">'+(d?'Máy này chưa gắn với ai trong danh sách người của công ty. Nhờ người điều hành thêm.':'Đang lấy danh sách từ công ty…')+'</p></div></div>');
  const T=(tieu,ds,rong)=>'<section class="dna-the"><h2 class="bv-t">'+tieu+(ds.length?' ('+ds.length+')':'')+'</h2>'+(ds.length?'<ul class="bv-ds">'+ds.join('')+'</ul>':'<p class="bv-phu">'+rong+'</p>')+'</section>';
  const duyet=(d.can_duyet||[]).map(v=>'<li><span><b>'+XE(v.nguoi)+'</b> xin xem '+xTen(v)+'<small>Bộ phận '+XE(v.bp_ten)+' · Lý do: '+XE(v.ly||'')+' · '+xLuc(v.luc)+'</small>'
    +(v.tt!=='cho'?'<small class="bv-tot">Đã được '+XE(v.ai||'người khác')+' '+(v.tt==='tu-choi'?'từ chối':v.tt==='huy'?'huỷ':'đồng ý')+'.</small>':'')+'</span>'
    +(v.tt!=='cho'?'':XM.tc===v.ma?'<form class="m-xin-tc" data-ma="'+XE(v.ma)+'"><label class="bv-nhan" for="xin-tc">Lý do không đồng ý</label><input class="bv-o" id="xin-tc" name="ly" maxlength="200" required data-go>'
      +'<div class="bv-hang"><button type="submit" class="dna-nut hm-nut-chinh">Gửi</button><button type="button" class="dna-nut" data-lam="xm-thoi">Thôi</button></div></form>'
      :'<div class="bv-hang">'+xNut('Đồng ý','xm-dong-y',v.ma,true)+xNut('Từ chối','xm-tu-choi',v.ma)+'</div>')+'</li>');
  const chia=(d.can_chia||[]).map(v=>'<li><span>Chia sẻ '+xTen(v)+' cho <b>'+XE(v.nguoi)+'</b><small>'+(v.gmail?'Gmail: '+XE(v.gmail)+' · ':'')+'Bấm Chia sẻ trên Drive, dán Gmail, chọn Người xem, đặt hạn '+d.han_ngay+' ngày nếu Drive cho chọn.</small></span>'
    +'<div class="bv-hang">'+xNut('Mở để chia sẻ','xm-mo-chia',v.ma,true)+xNut('Đã chia sẻ xong','xm-da-chia',v.ma)+'</div></li>');
  const go=(d.can_go||[]).map(v=>'<li><span>Hết hạn xem: gỡ quyền của <b>'+XE(v.nguoi)+'</b> ở '+xTen(v)+'<small>Mở file, bấm Chia sẻ, bỏ '+XE(v.gmail||v.nguoi)+'. Công ty không tự gỡ.</small></span>'
    +'<div class="bv-hang">'+xNut('Mở để gỡ','xm-mo-chia',v.ma,true)+xNut('Đã gỡ xong','xm-da-go',v.ma)+'</div></li>');
  const cua=(d.cua_toi||[]).map(v=>'<li><span>'+xTen(v)+'<small>'+xTT[v.tt]+(v.ai?' · '+XE(v.ai):'')+(v.tt==='tu-choi'&&v.ly_tc?' · Lý do: '+XE(v.ly_tc):'')
    +(v.tt==='dong-y'?(v.chia?' · Đã chia sẻ cho bạn':' · Chờ người giữ bấm Chia sẻ')+' · Hết hạn '+xLuc(v.han):'')+'</small></span>'
    +(v.tt==='dong-y'?xNut('Mở trên Drive','xm-mo',v.ma,true):v.tt==='cho'?xNut('Huỷ','xm-huy',v.ma):'')+'</li>');
  const nk=(d.nhat_ky||[]).map(v=>'<li><span>'+XE(v.nguoi)+' xin '+xTen(v)+'<small>'+xLuc(v.luc)+' · Bộ phận '+XE(v.bp_ten)+' · '+xTT[v.tt]+(v.ai?' · '+XE(v.ai)+' '+xLuc(v.luc_xet):'')+'</small></span></li>');
  HM.dat(g,'<div class="bv-cot m-xin">'+T('Có người xin tài liệu',duyet,'Chưa ai xin tài liệu của bộ phận bạn.')
    +(chia.length?T('Bạn cần chia sẻ',chia,''):'')+(go.length?T('Hết hạn, nhờ bạn gỡ chia sẻ',go,''):'')
    +T('Bạn đã xin',cua,'Bạn chưa xin tài liệu nào. Gõ tên tài liệu ở ô Tìm tài liệu, thấy ở người khác thì bấm Xin xem.')
    +(d.sep?T('Nhật ký xin tài liệu',nk,'Chưa có ai xin tài liệu.'):'')+'</div>')}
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
      'xm-mo-chia':b=>xMoChia(b.dataset.ma),
      'xm-da-chia':async b=>{if(await xBam(b,'da-chia'))HM.bao('Đã báo người xin: bạn đã chia sẻ.')},
      'xm-da-go':async b=>{if(await xBam(b,'da-go'))HM.bao('Đã ghi: bạn đã gỡ chia sẻ.')},
      'xm-huy':async b=>{if(await HM.hoi('Huỷ yêu cầu xin xem này?','Huỷ yêu cầu','Giữ lại')&&await xBam(b,'huy'))HM.bao('Đã huỷ yêu cầu.')},
      'xm-mo':async b=>{const j=await HM.xin.goi('mo',{ma:b.dataset.ma});if(!j||j.loi)HM.bao(HM.loiDoc(j&&j.loi),true);else HM.bao('Đã mở trên Drive. Chưa xem được thì chờ người giữ bấm Chia sẻ.')}});
    goc.addEventListener('submit',async e=>{const f=e.target.closest('.m-xin-tc');if(!f)return;e.preventDefault();const ly=f.elements.ly.value.trim();
      if(ly.length<3)return HM.bao('Ghi lý do không đồng ý, ít nhất 3 chữ.',true);if(await xBam(f,'tu-choi',ly)){XM.tc='';xVe();HM.bao('Đã báo người xin kèm lý do.')}})},
  unmount(){clearInterval(XM.hen);XM.goc=null;XM.tc=''}});
/* ---------- màn Bộ phận (chỉ đọc): bộ phận nào giữ loại tài liệu nào, ai duyệt, để biết hỏi ai ---------- */
const XB={goc:null};
function xbVe(){const g=XB.goc,d=XT.ds;if(!g)return;
  if(!d||!d.bo_phan||!d.bo_phan.length)return HM.dat(g,'<div class="bv-cot"><div class="dna-the"><p class="bv-phu">Đang lấy danh sách bộ phận từ công ty…</p></div></div>');
  const cua=d.bo_phan.find(b=>b.ma===d.bp);
  HM.dat(g,'<div class="bv-cot m-xin"><p class="bv-phu">'+(cua?'Bạn thuộc bộ phận '+XE(cua.ten)+'.':'Bạn chưa thuộc bộ phận nào. Người điều hành sẽ gán.')+' Tài liệu của bộ phận khác: tìm ở ô Tìm tài liệu rồi bấm Xin xem.</p>'
    +d.bo_phan.map(b=>'<section class="dna-the"><h2 class="bv-t">'+XE(b.ten)+'</h2><ul class="bv-ds">'
      +'<li><span>Người trong bộ phận<small>'+XE(b.nguoi.join(', ')||'Chưa có ai: chỉ sếp duyệt')+'</small></span></li>'
      +'<li><span>Người duyệt khi có ai xin xem<small>'+XE(xDs(b.duyet))+'</small></span></li>'
      +'<li><span>Loại tài liệu bộ phận giữ<small>'+XE(b.loai.join(', ')||'Chưa có loại nào')+'</small></span></li></ul></section>').join('')+'</div>')}
HM.dangKy({ten:'bo-phan',nhan:'Bộ phận',them:true,thu:7,
  mount(goc){XB.goc=goc;xbVe();HM.xin.goi('ds').then(xbVe)},unmount(){XB.goc=null}});
/* ở mọi màn: có người xin tài liệu của bộ phận bạn, hay yêu cầu của bạn vừa có kết quả: báo một dòng */
let xTruoc=null;
HM.api.nghe(s=>{const x=(s&&s.tram&&s.tram.xin)||null;if(!x)return;const n=(x.duyet||0)+(x.chia||0)+(x.go||0),kq={};(x.cua||[]).forEach(([m,t])=>{kq[m]=t});
  if(xTruoc&&HM.dh.hien()!=='xin-tai-lieu'){
    if(n>xTruoc.n)HM.bao('Có người xin tài liệu hay cần bạn chia sẻ. Bấm Thêm, chọn Xin tài liệu.',false,9000);
    else{const moi=Object.keys(kq).find(m=>xTruoc.kq[m]==='cho'&&kq[m]!=='cho');if(moi)HM.bao(kq[moi]==='dong-y'?'Yêu cầu xin xem của bạn đã được đồng ý. Bấm Thêm, chọn Xin tài liệu để mở.':'Yêu cầu xin xem của bạn đã có kết quả. Bấm Thêm, chọn Xin tài liệu.',false,9000)}}
  xTruoc={n,kq}});
