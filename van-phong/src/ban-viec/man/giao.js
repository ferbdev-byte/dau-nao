/* ================= man/giao.js: Giao việc (B65) =================
   Máy chủ công ty quyết mọi thứ (đọc hiểu, đề xuất người nhận, ai nhận trước, ai được thấy); trang chỉ vẽ và gửi lệnh qua cổng giao-viec
   ({loai: giao_doc|giao_gui|giao_bam, d}, GIAO-THUC mục 23). /api/state `tram.giao` = {ds (lần hỏi cuối), cho_gui (lệnh đang gửi qua hộp thư), tra, kenh, tu}.
   B71: không nối được mạng nội bộ của công ty thì Bàn Việc gửi qua hộp thư đồng bộ: lệnh trả cho_gui (đang gửi), đọc hiểu trả cho_hop
   (trang hỏi lại sau ít giây); có trả lời thì tra mang câu đã gửi hay câu lỗi, trang báo một lần. Bàn người quản lý luôn thấy mục.
   - Màn "Giao việc" (chỉ người quyền cao nhất): ô gõ việc như nhắn tin, kèm file trong Drive của mình nếu muốn; "Xem đề xuất" ra thẻ xác nhận:
     mọi ô sửa được, danh sách người làm được kèm lý do, chọn người chính, cùng làm hay ai nhận trước; "Giao" mới gửi (tu_giao bật thì đề xuất
     chắc chắn tự gửi). Dưới thẻ: việc bạn đã giao (Duyệt, Trả lại, Sửa, Huỷ, Thu hồi & giao lại) và việc bạn theo dõi.
   - HM.gv dùng chung với màn Việc của tôi: thẻ một việc, nút theo đúng trạng thái, hộp hỏi lý do (dialog: chữ đang gõ không mất khi trang vẽ lại).
   - Báo khi có đổi: so trạng thái mới với lần trước (việc mới giao cho bạn, người nhận đã nhận, đã nộp), một dòng HM.bao mỗi lần. */
const GE=HM.esc,P2=n=>String(n).padStart(2,'0');
const GV=HM.gv={
  ds:t=>((t&&t.giao)||{}).ds||null,
  /* B71: bàn người quản lý luôn có mục Quản lý và Giao việc: quyền lấy từ giao-ds.json, duyet.json hay sep-day.json đã đồng bộ */
  laQL:t=>{const d=GV.ds(t);return!!((d&&(d.cao_nhat||d.quan_ly))||(t&&t.duyet)||(t&&t.sep_day&&t.sep_day.sep))},
  /* chưa có dữ liệu: không ẩn gì, ghi đang lấy; chờ quá 2 phút thì nói vì sao */
  dangLay(t){const g=(t&&t.giao)||{},lau=g.tu&&Date.now()/1000-g.tu>120;
    return'<p class="bv-canh">'+(!t||!t.giao?'Phần giao việc chưa chạy trên máy này. Mở lại Bàn Việc giúp em.':'Đang lấy dữ liệu từ công ty…'
      +(lau?' Đã chờ hơn 2 phút. Máy này chưa nhận được gì từ công ty. Kiểm tra máy có Internet rồi chờ thêm. Lâu quá thì báo người điều hành.':''))+'</p>'},
  gio(s){if(!s)return'';const d=new Date(s*1000);return P2(d.getHours())+':'+P2(d.getMinutes())+' '+P2(d.getDate())+'/'+P2(d.getMonth()+1)},
  ngay:s=>s?s.slice(8,10)+'/'+s.slice(5,7):'',
  id:()=>Date.now().toString(36)+Math.random().toString(36).slice(2,8),
  TT:{cho:'Chờ nhận',nhan:'Đang làm',nop:'Đã nộp, đang chờ file về công ty',xem:'Chờ người giao xem',xong:'Xong',tra:'Đã trả về người giao',huy:'Đã huỷ'},
  LAM:{giao:'giao',nhan:'nhận',tra:'trả về',chuyen:'chuyển',xong:'nộp',nop_phan:'nộp phần',da_xem:'đã xem',duyet:'duyệt',tra_lai:'trả lại',sua:'sửa',huy:'huỷ',giao_lai:'giao lại',gop:'gộp thêm',ve:'file về',tu_choi:'không nhận',uu_tien:'đổi ưu tiên',nhac:'nhắc'},
  /* gửi một tin; đi đường hộp thư thì Bàn Việc báo đang gửi (cho_gui) */
  async gui(nut,loai,d,ok){const r=await HM.lam(nut,'giao-viec',{loai,d},ok);if(r&&r.cho_gui)HM.bao(r.msg,'cho',8000);return r},
  /* hộp hỏi: o = {chon: {nhan, ds: [[giá trị, chữ]]}, ngay: {nhan, gt}, ly: {nhan, can, gt}, nut}. Trả {chon, han, ly} hay null */
  hop:(tieu,o)=>new Promise(xong=>{const d=document.createElement('dialog');d.className='bv-hop dna m-giao-hop';d.setAttribute('aria-label',tieu);
    d.innerHTML='<form><p>'+GE(tieu)+'</p>'
      +(o.chon?'<label class="bv-nhan"><span>'+GE(o.chon.nhan)+'</span><select class="bv-o" name="chon">'+o.chon.ds.map(x=>'<option value="'+GE(x[0])+'">'+GE(x[1])+'</option>').join('')+'</select></label>':'')
      +(o.ngay?'<label class="bv-nhan"><span>'+GE(o.ngay.nhan)+'</span><input class="bv-o" type="date" name="han" value="'+GE(o.ngay.gt||'')+'"></label>':'')
      +(o.ly?'<label class="bv-nhan"><span>'+GE(o.ly.nhan)+'</span><textarea class="bv-o" name="ly" maxlength="300">'+GE(o.ly.gt||'')+'</textarea></label>':'')
      +'<p class="bv-canh" role="alert"></p><div class="bv-hang"><button type="button" class="dna-nut" value="thoi">Thôi</button><button type="submit" class="dna-nut hm-nut-chinh">'+GE(o.nut)+'</button></div></form>';
    const f=d.querySelector('form'),loi=d.querySelector('[role=alert]');let kq=null;
    d.addEventListener('click',e=>{if(e.target.closest('[value=thoi]'))d.close()});
    f.addEventListener('submit',e=>{e.preventDefault();const g=k=>f.elements[k]?f.elements[k].value.trim():'';
      if(o.ly&&o.ly.can&&!g('ly')){loi.textContent='Ghi lý do giúp em, để người kia biết.';return f.elements.ly.focus()}
      if(o.chon&&!g('chon')){loi.textContent='Chọn một người.';return}
      kq={chon:g('chon'),han:g('han'),ly:g('ly')};d.close()});
    d.addEventListener('close',()=>{d.remove();xong(kq)});HM.$('bv').appendChild(d);d.showModal();const o1=f.querySelector('select,textarea,input');if(o1)o1.focus()}),
  /* người làm được loại việc của v (theo bảng năng lực), trừ mình và người giao */
  lamDuoc(ds,v,ten){const lv=(ds.loai_viec||[]).find(x=>x.ten===v.loai);return((lv&&lv.nguoi)||(ds.nguoi||[]).map(x=>x.ten)).filter(n=>n!==ten&&n!==v.tu)},
  /* thẻ một việc. vai: cua_toi | cung_lam | da_giao | theo_doi. Nút mang data-lam="gv" data-gv="<lệnh>" data-ma */
  the(v,ten,vai){const e=GE,N=(gv,chu,chinh)=>'<button type="button" class="dna-nut'+(chinh?' hm-nut-chinh':'')+'" data-lam="gv" data-gv="'+gv+'" data-ma="'+e(v.ma)+'" data-khoa="gv:'+gv+':'+e(v.ma)+'" aria-label="'+e(chu+': '+(v.tieu_de||v.noi_dung||'việc'))+'">'+chu+'</button>';
    const nut=[],cau=[],tenV=v.tieu_de||String(v.noi_dung||'').split('\n')[0].slice(0,80)||v.ten_tep||'Việc chưa đặt tên';
    const khac=v.kieu==='ai_truoc'&&v.den&&v.den!==ten,chuyenToi=v.chuyen&&v.chuyen.cho===ten,mo=['cho','nhan','nop','xem'].indexOf(v.tt)>=0;
    if(vai==='cua_toi'){
      if(khac)cau.push(['bv-tot',v.den+' đã nhận lúc '+GV.gio(v.nhan[v.den])+'. Việc này không còn chờ bạn.']);
      else if(chuyenToi){cau.push(['bv-canh',v.den+' muốn chuyển việc này cho bạn: '+(v.chuyen.ly||'')]);nut.push(N('nhan','Nhận',1),N('tu-choi','Không nhận'))}
      else if(v.tt==='cho'){cau.push(['bv-canh',v.kieu==='ai_truoc'?'Ai nhận trước thì làm. Bấm Nhận nếu bạn làm.':'Chờ bạn bấm Nhận.']);nut.push(N('nhan','Nhận',1),N('tra','Không phải việc của tôi'))}
      else{if(v.phai_xem){cau.push(['bv-canh','Người giao vừa sửa việc này. Đọc lại rồi bấm Đã xem.']);nut.push(N('da-xem','Đã xem',1))}
        if(v.tt==='nhan'){if(v.ly_do&&v.lan)cau.push(['bv-loi','Bị trả lại: '+v.ly_do]);nut.push(N('xong','Xong',!v.phai_xem),N('chuyen','Chuyển'),N('tra','Không phải việc của tôi'))}
        else{cau.push(['bv-canh',GV.TT[v.tt]||v.tt]);nut.push(N('xong','Nộp lại'))}}
      if(v.chuyen&&!chuyenToi&&v.den===ten)cau.push(['bv-canh','Đang chờ '+v.chuyen.cho+' nhận việc bạn chuyển. Việc vẫn ở chỗ bạn tới lúc đó.']);
      if(v.nhac_tay&&mo)cau.push(['bv-canh',v.nhac_tay.ai+' nhắc lúc '+GV.gio(v.nhac_tay.luc)+': '+v.nhac_tay.chu])}
    else if(vai==='cung_lam'){cau.push(['','Bạn làm cùng, '+v.den+' làm chính.']);if(!v.nhan[ten]&&mo)nut.push(N('nhan','Nhận',1));if(mo)nut.push(N('nop-phan','Nộp phần của tôi'))}
    else if(vai==='da_giao'){const ai=v.den||(v.ung||[]).join(' hay ');
      cau.push([v.tt==='xem'?'bv-canh':v.tt==='xong'?'bv-tot':v.tt==='tra'?'bv-loi':'',(GV.TT[v.tt]||v.tt)+(ai?' · '+ai:'')+(v.den&&v.nhan[v.den]?' (nhận lúc '+GV.gio(v.nhan[v.den])+')':'')]);
      if(v.tt==='tra'&&v.ly_do)cau.push(['bv-loi','Lý do: '+v.ly_do]);
      if((v.nhac||{}).cho&&v.tt==='cho')cau.push(['bv-canh','Chưa ai nhận sau một lúc. Có thể giao cho người khác.']);
      if((v.nhac||{}).vang&&v.tt==='nhan')cau.push(['bv-canh',v.den+' mấy giờ nay không mở Bàn Việc.']);
      if((v.nhac||{}).qua_han&&mo)cau.push(['bv-loi','Quá hạn mà chưa nộp.']);
      if(v.ban_ron)cau.push(['',v.ban_ron]);if(v.chuyen_nhieu)cau.push(['bv-canh',v.chuyen_nhieu]);
      if(v.chuyen)cau.push(['bv-canh',v.den+' đang chuyển việc cho '+v.chuyen.cho+': '+(v.chuyen.ly||'')]);
      if(v.tt==='xem')nut.push(N('duyet','Duyệt',1),N('tra-lai','Trả lại'));
      if(mo)nut.push(N('sua','Sửa'),N('giao-lai','Thu hồi & giao lại'),N('huy','Huỷ'));
      if(v.tt==='tra')nut.push(N('giao-lai','Giao lại',1),N('huy','Huỷ'))}
    else cau.push(['',(GV.TT[v.tt]||v.tt)+' · '+v.tu+' giao cho '+(v.den||(v.ung||[]).join(' hay '))]);
    const ket=v.ket&&(v.ket.ten_tep||v.ket.ghi_chu)?'<small>Kết quả: '+e([v.ket.ten_tep,v.ket.ghi_chu].filter(Boolean).join(' · '))+'</small>':'';
    const phan=Object.keys(v.phan||{}).map(k=>'<small>Phần của '+e(k)+': '+e([v.phan[k].ten_tep,v.phan[k].ghi_chu].filter(Boolean).join(' · '))+'</small>').join('');
    const tep=[v.tep,(v.ket||{}).tep].filter(Boolean);
    return'<li class="m-giao-the" data-ma="'+e(v.ma)+'"><span><b>'+(v.uu_tien==='gap'&&mo?'<em class="m-ql-gap">Gấp</em> ':'')+e(tenV)+'</b>'
      +'<small>'+e([vai==='da_giao'?'':'Từ '+v.tu,'giao '+GV.gio(v.luc),v.han?'hạn '+GV.ngay(v.han):'',v.khach?'khách '+v.khach+(v.sdt?' ('+v.sdt+')':''):''].filter(Boolean).join(' · '))+'</small>'
      +(v.noi_dung&&v.noi_dung!==tenV?'<small class="m-giao-nd">'+e(v.noi_dung)+'</small>':'')+(v.ghi_chu?'<small>Ghi chú: '+e(v.ghi_chu)+'</small>':'')
      +(v.bo_sung||[]).map(x=>'<small>'+e(x.ai+' thêm: '+x.chu)+'</small>').join('')
      +cau.map(c=>'<small class="'+c[0]+'">'+e(c[1])+'</small>').join('')+ket+phan
      +((v.xem||[]).length?'<details data-ma="'+e(v.ma)+'"><summary>Xem trước file</summary><pre class="m-viec-xem">'+e(v.xem.join('\n'))+'</pre></details>':'')
      +((v.lich||[]).length>1?'<details data-ma="'+e(v.ma)+':lich"><summary>Lịch sử</summary><ul class="m-giao-lich">'+v.lich.map(x=>'<li>'+e(GV.gio(x.luc)+' · '+x.ai+' · '+(GV.LAM[x.lam]||x.lam)+(x.ly?': '+x.ly:''))+'</li>').join('')+'</ul></details>':'')
      +'</span><span class="bv-hang">'+tep.map((m,i)=>'<button type="button" class="dna-nut" data-lam="gv" data-gv="mo" data-tep="'+e(m)+'">'+(i||!v.tep?'Mở kết quả trên Drive':'Mở file trên Drive')+'</button>').join('')+nut.join('')
      +(mo&&vai!=='theo_doi'&&HM.man['tin-nhan']?'<a class="bv-lien" href="#/man/tin-nhan/'+encodeURIComponent('v:'+v.ma)+'">Nhắn về việc này</a>':'')+'</span></li>'},      /* B73: người chỉ theo dõi không ở trong luồng tin của việc */
  /* dòng lệnh đang gửi qua hộp thư và câu máy chủ trả cho lệnh đi chậm */
  cho(t){const g=(t&&t.giao)||{},e=GE;
    return((g.cho_gui||[]).length?'<p class="bv-canh">Đang gửi '+g.cho_gui.length+' lệnh tới công ty. Có trả lời thì em báo ở đây.</p>':'')
      +(g.tra||[]).slice(-3).map(x=>x.loi?'<p class="bv-loi">'+e(GV.gio(x.luc)+': '+x.loi)+'</p>':'<p class="bv-tot">'+e(GV.gio(x.luc)+': đã gửi. '+x.ok)+'</p>').join('')},
  /* câu trả lời mới của lệnh đi chậm: báo một lần */
  traK:null,
  baoTra(t){const x=(((t&&t.giao)||{}).tra||[]).slice(-1)[0],k=x?x.luc+'|'+(x.loi||x.ok):'';
    if(GV.traK!==null&&k&&k!==GV.traK)HM.bao(x.loi||'Đã gửi tới công ty. '+x.ok,!!x.loi,9000);GV.traK=k},
  khoi:(mau,tieu,so,dong,rong,them)=>'<section class="dna-the bd-pb" style="--mau:var(--dna-'+mau+')"><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">'+tieu+'</h2><em>'+so+' việc</em></span>'
    +(them||'')+(dong.length?'<ul class="bv-ds m-giao-ds">'+dong.join('')+'</ul>':'<p class="bv-phu">'+rong+'</p>')+'</section>',
  /* một bấm trên thẻ: hỏi thêm cái cần (lý do, người, file) rồi gửi giao_bam */
  async bam(nut,api){const ma=nut.dataset.ma,lenh=nut.dataset.gv,t=api.ban(),ds=GV.ds(t)||{},ten=ds.ten;
    if(lenh==='mo')return HM.lam(nut,'giao-viec',{loai:'mo',tep:nut.dataset.tep},'Đã mở file trên Drive. Không mở được thì nhờ người gửi chia sẻ thư mục.');
    const v=['cua_toi','cung_lam','da_giao','theo_doi'].map(k=>ds[k]||[]).flat().find(x=>x.ma===ma);if(!v)return HM.bao('Việc này không còn trong danh sách.',true);
    const B=(l,d,ok)=>GV.gui(nut,'giao_bam',Object.assign({ma,lenh:l,id:GV.id()},d||{}),ok).then(r=>{if(r)api.hoiNgay();return r});
    let k;
    switch(lenh){
      case'nhan':return B('nhan',{},'Đã nhận. Người giao thấy ngay.');
      case'da-xem':return B('da_xem',{},'Đã báo người giao là bạn đã xem.');
      case'tra':k=await GV.hop('Không phải việc của bạn? Việc quay về '+v.tu+'.',{ly:{nhan:'Lý do',can:1},nut:'Trả về người giao'});return k&&B('tra',{ly_do:k.ly},'Đã trả việc về '+v.tu+'.');
      case'tu-choi':k=await GV.hop('Không nhận việc '+v.den+' chuyển? Việc ở lại chỗ '+v.den+'.',{ly:{nhan:'Lý do',can:1},nut:'Không nhận'});return k&&B('tra',{ly_do:k.ly},'Đã báo không nhận.');
      case'chuyen':{const ng=GV.lamDuoc(ds,v,ten);if(!ng.length)return HM.bao('Không còn ai khác làm được loại việc này. Bấm "Không phải việc của tôi" để trả về người giao.',true);
        k=await GV.hop('Chuyển việc cho người khác. Việc vẫn ở chỗ bạn tới khi người kia bấm Nhận.',{chon:{nhan:'Chuyển cho',ds:ng.map(n=>[n,n])},ly:{nhan:'Lý do',can:1},nut:'Chuyển'});
        return k&&B('chuyen',{cho:k.chon,ly_do:k.ly},'Đã gửi lời chuyển cho '+k.chon+'.')}
      case'xong':case'nop-phan':{const tep=HM.bv.tep(t).filter(f=>f.o!=='mat').slice(0,40);
        k=await GV.hop(lenh==='xong'?'Nộp kết quả. Bỏ file vào Drive của bạn trước, rồi chọn ở đây; không có file thì ghi chú.':'Nộp phần của bạn cho '+v.den+' xem.',
          {chon:{nhan:'File kết quả trong Drive của bạn',ds:[['-','Không kèm file']].concat(tep.map(f=>[f.ma,f.ten]))},ly:{nhan:'Ghi chú'},nut:'Nộp'});
        if(!k)return;const f=tep.find(x=>x.ma===k.chon);if(!f&&!k.ly)return HM.bao('Chọn một file hay ghi chú cho người giao.',true);
        return B(lenh==='xong'?'xong':'nop_phan',{tep:f?f.ma:'',ten_tep:f?f.ten:'',ghi_chu:k.ly},lenh==='xong'?'Đã nộp.':'Đã nộp phần của bạn.')}
      case'duyet':return(await HM.hoi('Duyệt xong việc "'+(v.tieu_de||'này')+'"?','Duyệt'))&&B('duyet',{},'Đã duyệt. Việc đóng lại.');
      case'tra-lai':k=await GV.hop('Trả lại cho '+v.den+' làm tiếp.',{ly:{nhan:'Cần sửa gì',can:1},nut:'Trả lại'});return k&&B('tra_lai',{ly_do:k.ly},'Đã trả lại cho '+v.den+'.');
      case'huy':k=await GV.hop('Huỷ việc này? File đã nộp vẫn giữ.',{ly:{nhan:'Lý do',can:1},nut:'Huỷ việc'});return k&&B('huy',{ly_do:k.ly},'Đã huỷ việc.');
      case'sua':k=await GV.hop('Sửa việc. Người làm sẽ được báo đọc lại.',{ngay:{nhan:'Hạn',gt:v.han},ly:{nhan:'Ghi chú',gt:v.ghi_chu},nut:'Lưu'});return k&&B('sua',{han:k.han,ghi_chu:k.ly},'Đã sửa. Người làm được báo đọc lại.');
      case'giao-lai':{const ng=(ds.nguoi||[]).filter(x=>x.co_ban&&x.ten!==ten).map(x=>x.ten);
        k=await GV.hop('Giao lại cho ai? Người đang giữ thôi giữ việc này.',{chon:{nhan:'Giao cho',ds:ng.map(n=>[n,n])},nut:'Giao lại'});return k&&B('giao_lai',{cho:k.chon},'Đã giao lại cho '+k.chon+'.')}
    }},
  /* báo khi có đổi so với lần trước (lần đầu chỉ ghi nhớ) */
  truoc:null,
  baoDoi(t){const ds=GV.ds(t);if(!ds)return;const moi={};['cua_toi','da_giao','cung_lam'].forEach(k=>(ds[k]||[]).forEach(v=>{moi[k+':'+v.ma]=v.tt+'|'+(v.den||'')+'|'+(v.sua||0)+'|'+((v.nhac_tay||{}).luc||0)}));
    const cu=GV.truoc;GV.truoc=moi;if(!cu)return;let cau='';
    (ds.cua_toi||[]).forEach(v=>{const c=cu['cua_toi:'+v.ma];if(c&&!cau&&v.nhac_tay&&c!==moi['cua_toi:'+v.ma]&&!c.endsWith('|'+v.nhac_tay.luc))cau=v.nhac_tay.ai+' nhắc bạn: '+v.nhac_tay.chu+' ('+(v.tieu_de||'việc được giao')+')'});
    (ds.cua_toi||[]).forEach(v=>{if(!cu['cua_toi:'+v.ma]&&!cau)cau=(v.chuyen&&v.chuyen.cho===ds.ten?v.den+' muốn chuyển cho bạn: ':v.tu+' vừa giao việc cho bạn: ')+(v.tieu_de||v.noi_dung||'')});
    (ds.da_giao||[]).forEach(v=>{const c=cu['da_giao:'+v.ma];if(!c||cau||c===moi['da_giao:'+v.ma])return;
      cau=v.tt==='nhan'&&!c.startsWith('nhan')?v.den+' đã nhận việc "'+(v.tieu_de||'')+'"':v.tt==='xem'?v.den+' đã nộp việc "'+(v.tieu_de||'')+'"':v.tt==='tra'?'Việc "'+(v.tieu_de||'')+'" quay về bạn: '+(v.ly_do||''):''});
    if(cau)HM.bao(cau,false,9000)}
};
HM.api.nghe(s=>{try{GV.baoDoi((s&&s.tram)||{});GV.baoTra((s&&s.tram)||{})}catch(e){}});

/* ---------- màn Giao việc ---------- */
const GK={chu:'',tep:'',kq:null,sua:{},doi:0,id:'',hen:0,lan:0,hl:0,den:'',them:[],kieu:'',khac:''};
const gOpt=(ds,gt)=>ds.map(x=>'<option value="'+GE(x[0])+'"'+(x[0]===gt?' selected':'')+'>'+GE(x[1])+'</option>').join('');
function gThe(goc,t){const r=GK.kq,ds=GV.ds(t)||{},e=GE,box=goc.querySelector('#g-the');if(!r){box.hidden=true;box.innerHTML='';return}
  const d=Object.assign({},r.doc,GK.sua),dx=r.de_xuat||{},lv=(ds.loai_viec||[]).find(x=>x.ma===d.loai),uv=dx.ung_vien||[];
  const ng=(ds.nguoi||[]).filter(x=>x.co_ban&&x.ten!==ds.ten&&!uv.some(u=>u.ten===x.ten)).map(x=>[x.ten,x.ten+(x.vai_tro?' ('+x.vai_tro+')':'')]);
  box.hidden=false;
  box.innerHTML='<span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">Xác nhận trước khi giao</h2></span>'
    +(r.claude_doc==='dang'?'<p class="bv-phu">Trợ lý công ty đang đọc kỹ thêm…</p>':'')
    +'<div class="m-giao-luoi">'
    +'<label class="bv-nhan"><span>Việc</span><input class="bv-o" name="tieu_de" maxlength="120" value="'+e(d.tieu_de||'')+'"></label>'
    +'<label class="bv-nhan"><span>Khách '+(d.khach?(d.khach_cu?'<b class="bv-tot">khách cũ</b>':'<b class="bv-canh">khách mới</b>'):'')+'</span><input class="bv-o" name="khach" maxlength="80" value="'+e(d.khach||'')+'"></label>'
    +'<label class="bv-nhan"><span>Số điện thoại</span><input class="bv-o" name="sdt" inputmode="tel" maxlength="20" value="'+e(d.sdt||'')+'"></label>'
    +'<label class="bv-nhan"><span>Loại việc</span><select class="bv-o" name="loai">'+gOpt([['','Chưa rõ']].concat((ds.loai_viec||[]).map(x=>[x.ma,x.ten])),d.loai)+'</select></label>'
    +(lv&&lv.buoc.length?'<label class="bv-nhan"><span>Bước</span><select class="bv-o" name="buoc">'+gOpt([['','Không rõ']].concat(lv.buoc.map(b=>[b.ma,b.ten])),d.buoc)+'</select></label>':'')
    +'<label class="bv-nhan"><span>Hạn</span><input class="bv-o" type="date" name="han" value="'+e(d.han||'')+'"></label>'
    +'<label class="bv-nhan m-giao-rong"><span>Ghi chú (chữ còn lại của bạn, không bỏ chữ nào)</span><textarea class="bv-o" name="ghi_chu" maxlength="1000">'+e(d.ghi_chu||'')+'</textarea></label></div>'
    +(d.hoi_khach?'<p class="bv-canh">'+e(d.hoi_khach)+' <button type="button" class="dna-nut" data-lam="g-khach" data-gt="'+e(d.khach_goi_y)+'">Đúng, là '+e(d.khach_goi_y)+'</button></p>':'')
    +(!d.ro&&(d.goi_y_loai||[]).length?'<p class="bv-canh">Em chưa chắc loại việc. Chọn giúp em: '+d.goi_y_loai.map(m=>{const x=(ds.loai_viec||[]).find(y=>y.ma===m);return x?'<button type="button" class="dna-nut" data-lam="g-loai" data-gt="'+e(m)+'">'+e(x.ten)+'</button>':''}).join(' ')+'</p>':'')
    +(r.trung||[]).map(x=>'<p class="bv-canh">'+e(x.cau)+' <button type="button" class="dna-nut" data-lam="g-gop" data-ma="'+e(x.ma)+'">Gộp vào việc này</button></p>').join('')
    +'<fieldset class="m-giao-chon"><legend>Giao cho</legend>'+(dx.hoi?'<p class="bv-canh">'+e(dx.hoi)+'</p>':'')
    +uv.map(u=>'<label class="m-giao-ng"><input type="radio" name="den" value="'+e(u.ten)+'"'+(u.ten===(GK.den||dx.chon)?' checked':'')+'><span><b>'+e(u.ten)+'</b><small>'+e(u.ly_do)+'</small>'+(u.ban_ron?'<small class="bv-canh">'+e(u.ban_ron)+'</small>':'')+'</span>'
      +'<input type="checkbox" name="them" value="'+e(u.ten)+'" aria-label="'+e('Đánh dấu '+u.ten+' (cùng làm hay ai nhận trước)')+'"'+(GK.them.indexOf(u.ten)>=0?' checked':'')+'></label>').join('')
    +(ng.length?'<label class="bv-nhan"><span>Hay người khác</span><select class="bv-o" name="khac">'+gOpt([['','Không']].concat(ng),GK.khac)+'</select></label>':'')
    +((dx.khac||[]).length?'<p class="bv-phu">'+e(dx.khac.map(x=>x.ten+': '+x.ly_do).join(' · '))+'</p>':'')
    +'<div class="m-giao-kieu" role="radiogroup" aria-label="Cách giao">'+[['mot','Một người làm'],['cung','Cùng làm: người chọn ở trên làm chính, người đánh dấu ô bên phải làm phụ'],['ai_truoc','Ai nhận trước làm: những người đánh dấu ô bên phải']]
      .map(k=>'<label><input type="radio" name="kieu" value="'+k[0]+'"'+((GK.kieu||'mot')===k[0]?' checked':'')+'> '+k[1]+'</label>').join('')+'</div></fieldset>'
    +(r.tep?'<p class="bv-phu">Kèm file: '+e(r.tep.ten)+'. Người nhận xem trước và mở trên Drive bằng quyền của họ.</p>':'')
    +'<p class="bv-loi" role="alert" id="g-loi"></p><div class="bv-hang"><button type="button" class="dna-nut" data-lam="g-thoi">Thôi</button><button type="button" class="dna-nut hm-nut-chinh" data-lam="g-giao">Giao</button></div>'}
/* các ô đang có trên thẻ xác nhận */
function gO(goc){const f=goc.querySelector('#g-the'),g=k=>{const o=f.querySelector('[name='+k+']');return o?o.value.trim():''};
  const den=(f.querySelector('[name=den]:checked')||{}).value||'',khac=g('khac'),them=[...f.querySelectorAll('[name=them]:checked')].map(x=>x.value);
  return{tieu_de:g('tieu_de'),khach:g('khach'),sdt:g('sdt'),loai:g('loai'),buoc:g('buoc'),han:g('han'),ghi_chu:g('ghi_chu'),den:khac||den,them,kieu:(f.querySelector('[name=kieu]:checked')||{}).value||'mot'}}
function gDoc(goc,api,nut){const ds=GV.ds(api.ban())||{};clearTimeout(GK.hen);
  const d={chu:GK.chu,tep:GK.tep||undefined};['khach','sdt','loai','buoc','han'].forEach(k=>{if(k in GK.sua)d[k]=GK.sua[k]});
  return GV.gui(nut,'giao_doc',d).then(r=>{if(!r)return;
    if(r.cho_hop){if(!GK.hl)HM.bao(r.msg,'cho',8000);if(GK.hl++<40)GK.hen=setTimeout(()=>gDoc(goc,api),3000);else{GK.hl=0;HM.bao('Công ty chưa trả lời. Thử lại sau ít phút.',true)}return}
    GK.hl=0;GK.kq=r;if(!GK.id)GK.id=GV.id();gThe(goc,api.ban());
    if(r.claude_doc==='dang'&&GK.lan++<16)GK.hen=setTimeout(()=>{if(GK.kq===r)gDoc(goc,api)},2500);
    const dx=r.de_xuat||{};if(ds.tu_giao&&dx.chon&&r.doc.ro&&!(r.trung||[]).length&&!r.doc.hoi_khach){GK.den=dx.chon;gGiao(goc,api,null,'Đã tự giao cho '+dx.chon+' (đề xuất chắc chắn).')}})}
async function gGiao(goc,api,nut,ok){const r=GK.kq;if(!r)return;const x=gO(goc),loi=goc.querySelector('#g-loi'),dx=r.de_xuat||{};
  if(nut===null)x.den=GK.den;
  const d={noi_dung:GK.chu,tieu_de:x.tieu_de,ghi_chu:x.ghi_chu,khach:x.khach,sdt:x.sdt,loai:x.loai,buoc:x.buoc,han:x.han,tep:GK.tep||'',kieu:x.kieu,doi:GK.doi,de_xuat:dx.chon||'',id:GK.id};
  if(x.kieu==='ai_truoc'){d.ung=x.them.concat(x.den&&x.them.indexOf(x.den)<0?[x.den]:[]);if(d.ung.length<2){if(loi)loi.textContent='Ai nhận trước làm: đánh dấu ít nhất hai người.';return}}
  else{if(!x.den){if(loi)loi.textContent='Chọn người làm.';return}d.den=x.den;if(x.kieu==='cung'){d.phu=x.them.filter(n=>n!==x.den);if(!d.phu.length){if(loi)loi.textContent='Cùng làm: đánh dấu thêm người làm phụ.';return}}}
  const j=await GV.gui(nut,'giao_gui',d,ok||'Đã giao. Người nhận thấy ngay trên Bàn Việc của họ.');if(!j)return;
  const o=goc.querySelector('#g-chu');Object.assign(GK,{chu:'',tep:'',kq:null,sua:{},doi:0,id:'',den:'',them:[],kieu:'',khac:'',lan:0});o.value='';delete o.dataset.go;gThe(goc,api.ban());api.hoiNgay()}
HM.dangKy({ten:'giao',nhan:'Giao việc',them:true,thu:15,duoc:t=>GV.laQL(t),
  mount(goc,api,dh,tham){Object.assign(GK,{kq:null,sua:{},doi:0,id:'',den:'',them:[],kieu:'',khac:tham||'',lan:0,hl:0});      /* B73: mở từ ngăn người của màn Quản lý thì người đó được chọn sẵn ở ô Hay người khác */
    goc.innerHTML='<div class="bv-cot m-giao"><section class="dna-the bd-pb" style="--mau:var(--dna-p4)"><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">Giao việc mới</h2></span>'
      +(tham?'<p class="bv-tot" id="g-cho">Giao cho '+GE(tham)+'. Bạn vẫn đổi người được ở bước xác nhận.</p>':'')
      +'<p class="bv-phu">Gõ như nhắn tin: việc gì, khách nào, số điện thoại, hạn. Công ty đọc rồi đề xuất người làm; bạn xem lại rồi mới giao.</p>'
      +'<label class="bv-nhan"><span>Việc cần giao</span><textarea class="bv-o" id="g-chu" maxlength="2000" placeholder="Ví dụ: soạn hợp đồng abc, Nguyễn Văn Bình 0909 123 456, hạn 15/12"></textarea></label>'
      +'<label class="bv-nhan"><span>Kèm file trong Drive của bạn (không bắt buộc)</span><select class="bv-o" id="g-tep"><option value="">Không kèm file</option></select></label>'
      +'<div class="bv-hang"><button type="button" class="dna-nut hm-nut-chinh" data-lam="g-doc">Xem đề xuất</button></div><div id="g-tat"></div></section>'
      +'<section class="dna-the bd-pb" id="g-the" style="--mau:var(--dna-p4)" hidden></section><div id="g-ds" class="bv-cot"></div></div>';
    const chu=goc.querySelector('#g-chu'),sel=goc.querySelector('#g-tep'),the=goc.querySelector('#g-the');
    HM.bam(goc,{'g-doc':b=>{Object.assign(GK,{chu:chu.value.trim(),tep:sel.value,sua:{},lan:0,hl:0,den:tham||'',doi:0,id:'',them:[],kieu:'',khac:tham||''});      /* B73: người chọn sẵn từ ngăn người giữ qua lượt đọc (ô tròn nếu máy cũng đề xuất họ, không thì ô Hay người khác) */
        if(!GK.chu&&!GK.tep)return HM.bao('Gõ việc cần giao hay chọn một file.',true);return gDoc(goc,api,b)},
      'g-khach':b=>{GK.sua.khach=b.dataset.gt;gDoc(goc,api,b)},'g-loai':b=>{GK.sua.loai=b.dataset.gt;gDoc(goc,api,b)},
      'g-gop':async b=>{if(!await HM.hoi('Gộp chữ bạn vừa gõ vào việc đang có, không giao thêm việc mới?','Gộp vào'))return;
        const j=await GV.gui(b,'giao_gui',{gop:b.dataset.ma,noi_dung:GK.chu,id:GK.id||GV.id()},'Đã gộp vào việc đang có.');if(j){GK.kq=null;chu.value='';gThe(goc,api.ban());api.hoiNgay()}},
      'g-thoi':()=>{clearTimeout(GK.hen);GK.hl=0;GK.kq=null;gThe(goc,api.ban())},'g-giao':b=>gGiao(goc,api,b),
      gv:b=>GV.bam(b,api)});
    /* ô của thẻ xác nhận: khách, số, loại, bước, hạn đổi thì máy chủ xếp lại người nhận; đổi người thì đếm số lần đổi */
    the.addEventListener('change',e=>{const o=e.target,n=o.name,x=gO(goc);GK.kieu=x.kieu;GK.them=x.them;
      if(['khach','sdt','loai','buoc','han'].indexOf(n)>=0){GK.sua[n]=o.value.trim();GK.sua.tieu_de=x.tieu_de===(GK.kq.doc.tieu_de||'')?undefined:x.tieu_de;
        if(GK.sua.tieu_de===undefined)delete GK.sua.tieu_de;gDoc(goc,api)}
      else if(n==='den'||n==='khac'){if(x.den!==GK.den){GK.doi++;GK.den=x.den}GK.khac=x.den===(goc.querySelector('[name=khac]')||{}).value?x.den:''}
      else if(n==='tieu_de'||n==='ghi_chu')GK.sua[n]=o.value});
    goc.addEventListener('toggle',e=>{const d=e.target;if(d.dataset&&d.dataset.ma)this.mo[d.open?'add':'delete'](d.dataset.ma)},true);this.mo=new Set();
    let tepTruoc='';
    this.bo=api.nghe(s=>{const t=(s&&s.tram)||{},ds=GV.ds(t),e=GE;
      const tep=HM.bv.tep(t).filter(f=>f.o!=='mat').slice(0,60),k=tep.map(f=>f.ma).join('|');
      if(k!==tepTruoc){tepTruoc=k;const gt=sel.value;sel.innerHTML='<option value="">Không kèm file</option>'+tep.map(f=>'<option value="'+e(f.ma)+'">'+e(f.ten)+'</option>').join('');sel.value=gt}
      HM.dat(goc.querySelector('#g-tat'),!ds?GV.dangLay(t):!ds.bat?'<p class="bv-canh">Giao việc chưa bật: công ty cần ít nhất hai người có Bàn Việc trong sơ đồ người.</p>':!ds.cao_nhat?'<p class="bv-canh">Chỉ người quyền cao nhất trong sơ đồ người giao việc được. Bạn vẫn theo dõi việc ở màn Quản lý.</p>':'');
      if(!ds)return;const dg=ds.da_giao||[],td=ds.theo_doi||[];
      HM.dat(goc.querySelector('#g-ds'),GV.khoi('p4','Việc bạn đã giao',dg.length,dg.map(v=>GV.the(v,ds.ten,'da_giao')),'Bạn chưa giao việc nào.',GV.cho(t))
        +(td.length?GV.khoi('p7','Việc bạn theo dõi',td.length,td.map(v=>GV.the(v,ds.ten,'theo_doi')),''):''));
      goc.querySelectorAll('#g-ds details[data-ma]').forEach(d=>{if(this.mo.has(d.dataset.ma))d.open=true})});
  },
  unmount(){this.bo&&this.bo();clearTimeout(GK.hen)}
});
