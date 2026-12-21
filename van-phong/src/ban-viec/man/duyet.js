/* ================= man/duyet.js: màn Duyệt tài liệu của Bàn Việc (B45) =================
   Chỉ người được giao duyệt mới có màn này (tram.duyet). Mỗi tài liệu chờ duyệt một dòng với ba nút: Xem (mở phần xem trước và chỗ khác bản
   trước ngay dưới dòng), Trả lại (mở ô ghi lý do ngay dưới dòng), Duyệt (hỏi lại rồi mới gửi). Gửi qua cổng duyet: {lenh: duyet|tra, tep, sha, ly};
   hệ thống xét lại quyền rồi ghi sổ, file trên Drive không đổi chỗ. Dưới danh sách: các lần vừa bấm (đang chờ ghi nhận, đã ghi nhận, chưa ghi
   được kèm lý do) và sổ ai đã lấy tài liệu nào, có một ô tìm.
   B59: file chưa ai xét đứng trên (mỗi dòng có ô chọn để duyệt hàng loạt, hỏi lại trước khi gửi); file đã xét mà còn ở Chờ duyệt xếp riêng bên
   dưới. Ô lý do trả lại có các lý do hay gặp, bấm là điền. Mở màn này là đã xem: thẻ Chờ duyệt ở trang chính thôi nhấp (khoá bv-dv-thay).
   B59 phần 2: khối "Bạn đã gửi": file người duyệt đưa vào kho công ty hay gửi cho người khác (lúc bỏ file), từng người đã xem, đã làm xong,
   hay nhờ chia sẻ thư mục; nút Thu hồi và Bỏ khỏi kho (hỏi lại trước). Phiếu đang chờ file về máy chủ hay không làm được thì kể ở cuối khối.
   Khung dựng một lần. Ô lý do là một phần tử riêng, không nằm trong chuỗi HM.dat ghi: nó được nhấc ra trước khi danh sách ghi lại rồi đặt về
   đúng dòng, nên chữ đang gõ không mất khi trạng thái về mỗi 5 giây. */
const E=HM.esc,boDau=s=>String(s==null?'':s).normalize('NFD').replace(/[̀-ͯ]/g,'').replace(/đ/g,'d').replace(/Đ/g,'D').toLowerCase();
const CACH={'tu-dong':'tự động','duoc-duyet':'được duyệt',link:'theo link'};
/* các lần bấm từ lúc mở trang: câu trả lời chỉ mang mã phiếu, nên tên file phải nhớ ở đây. {ma, tep, sha, ten, tra, kq} */
const GUI=[],CHON=new Set();
const GOI_LY=['Thiếu chữ ký','Thiếu trang hay phụ lục','Sai số liệu','Sai tên khách hay đối tác','Đặt tên file chưa đúng','Ảnh chụp mờ, khó đọc'];
const lucPhieu=ma=>{const m=/^dv-\d{4}(\d\d)(\d\d)-(\d\d)(\d\d)/.exec(ma||'');return m?'Lần bấm lúc '+m[3]+':'+m[4]+' ngày '+m[2]+'/'+m[1]:'Một lần bấm trước'};
const TT_SD=x=>x.lam?'đã làm xong ✓':x.nho?'nhờ chia sẻ thư mục':x.xem?'đã xem':'chưa xem';
const SD=(sd,now)=>{const gui=(sd.gui||[]).filter(x=>!x.thu),kho=(sd.kho||[]).filter(x=>!x.thu),tra=Object.keys(sd.tra||{}).filter(k=>sd.tra[k].tt!=='nhan').sort().reverse().slice(0,3);
  return gui.map(x=>'<li>'+HM.tp.loai(x.ten)+'<span>'+E(x.ten)+'<small>'+E('Gửi cho '+x.den.join(', ')+' '+HM.truoc(x.luc,now)+(x.han?', hạn '+x.han.slice(8,10)+'/'+x.han.slice(5,7):''))+'</small>'
      +(x.viec?'<small>'+E('Việc: '+x.viec)+'</small>':'')
      +'<small class="m-duyet-tts">'+x.tt.map(t=>HM.tp.tt(t.lam?'ok':t.nho?'cho':t.xem?'moi':'',t.ban+': '+TT_SD(t))).join('')+'</small></span>'
      +'<button type="button" class="dna-nut" data-lam="sd-thu" data-ma="'+E(x.ma)+'" data-khoa="sd-thu:'+E(x.ma)+'" aria-label="'+E('Thu hồi '+x.ten)+'">Thu hồi</button></li>')
    .concat(kho.map(x=>'<li>'+HM.tp.loai(x.ten)+'<span>'+E(x.ten)+'<small class="bv-tot">'+E('Đã duyệt, trong kho công ty từ '+HM.ngay(x.luc))+'</small></span>'
      +'<button type="button" class="dna-nut m-duyet-an" data-lam="sd-thu" data-ma="'+E(x.ma)+'" data-khoa="sd-thu:'+E(x.ma)+'" aria-label="'+E('Bỏ khỏi kho '+x.ten)+'">Bỏ khỏi kho</button></li>'))
    .concat(tra.map(k=>{const m=/^sd-\d{4}(\d\d)(\d\d)-(\d\d)(\d\d)/.exec(k),luc=m?'Lần bỏ file lúc '+m[3]+':'+m[4]+' ngày '+m[2]+'/'+m[1]:'Một lần bỏ file';
      return'<li><span class="'+(sd.tra[k].tt==='cho'?'bv-canh':'bv-loi')+'">'+E(luc+': '+(sd.tra[k].tt==='cho'?'đang chờ file về công ty.':HM.loiDoc(sd.tra[k].loi)))+'</span></li>'})).join('')};
const NUT=(lam,x,chu,them)=>'<button type="button" class="dna-nut" data-lam="'+lam+'" data-khoa="'+lam+':'+E(x.tep)+'" data-tep="'+E(x.tep)+'" aria-label="'+E(chu+' '+x.ten)+'"'+(them||'')+'>'+chu+'</button>';
const XEM=x=>'<div class="m-duyet-xem">'
  +((x.xem||[]).length?'<h3>Xem trước</h3><pre tabindex="0" aria-label="'+E('Xem trước '+x.ten)+'">'+E(x.xem.join('\n'))+'</pre>':'<p class="bv-phu">Không xem trước được loại file này. Mở bản trên Drive để xem.</p>')
  +((x.khac||[]).length?'<h3>Khác bản trước</h3><pre tabindex="0" aria-label="'+E('Khác bản trước của '+x.ten)+'">'+x.khac.map(l=>{l=String(l);return'<span'+(l[0]==='+'?' class="bv-tot"':l[0]==='-'?' class="bv-loi"':'')+'>'+E(l)+'</span>'}).join('\n')+'</pre>':'')+'</div>';
HM.dangKy({ten:'duyet',nhan:'Duyệt tài liệu',them:true,duoc:t=>!!t.duyet,
  mount(goc,api){
    goc.innerHTML='<div class="m-duyet bv-cot"><p class="bv-phu" id="d-dan"></p><div class="bv-cot" id="d-co" hidden>'
      +'<section class="dna-the bd-pb tp-the" style="--mau:var(--dna-cho)" aria-labelledby="d-cho-t"><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan" id="d-cho-t">Chờ bạn duyệt</h2></span>'
        +'<div class="bv-hang m-duyet-loat" id="d-loat" hidden><span class="bv-phu" id="d-loat-so" aria-live="polite"></span><button type="button" class="dna-nut" data-lam="chon-het">Chọn hết</button>'
        +'<button type="button" class="dna-nut hm-nut-chinh" data-lam="duyet-loat" data-khoa="duyet-loat">Duyệt các file đã chọn</button></div><ul class="bv-ds" id="d-ds"></ul></section>'
      +'<section class="dna-the bd-pb tp-the" style="--mau:var(--dna-p6)" id="d-xet-o" aria-labelledby="d-xet-t" hidden><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan" id="d-xet-t">Đã xét, file vẫn ở Chờ duyệt</h2></span><ul class="bv-ds" id="d-xet"></ul></section>'
      +'<section class="dna-the bd-pb tp-the" style="--mau:var(--dna-p2)" id="d-sd-o" aria-labelledby="d-sd-t" hidden><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan" id="d-sd-t">Bạn đã gửi</h2></span><ul class="bv-ds" id="d-sd" aria-live="polite"></ul></section>'
      +'<section class="dna-the bd-pb tp-the" style="--mau:var(--dna-p3)" id="d-tra-o" aria-labelledby="d-tra-t" hidden><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan" id="d-tra-t">Các lần bạn vừa bấm</h2></span><ul class="bv-ds" id="d-tra" aria-live="polite"></ul></section>'
      +'<section class="dna-the bd-pb tp-the" style="--mau:var(--dna-p4)" id="d-so-o" aria-labelledby="d-so-t" hidden><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan" id="d-so-t">Ai đã lấy tài liệu</h2></span>'
        +'<input class="bv-o" id="d-loc" type="text" autocomplete="off" maxlength="200" aria-label="Tìm trong danh sách ai đã lấy tài liệu" placeholder="Gõ tên file hoặc tên người, không dấu cũng được">'
        +'<ul class="bv-ds" id="d-so"></ul></section></div></div>';
    const $=id=>goc.querySelector('#'+id),ds=$('d-ds'),oLoc=$('d-loc'),xet=$('d-xet');
    const ly=document.createElement('form');ly.className='m-duyet-ly';ly.noValidate=true;
    ly.innerHTML='<label class="bv-nhan" for="d-ly">Lý do trả lại (bắt buộc)</label><div class="m-duyet-goi" role="group" aria-label="Lý do hay gặp, bấm là điền">'
      +GOI_LY.map(x=>'<button type="button" class="dna-nut" data-lam="goi-ly">'+E(x)+'</button>').join('')+'</div>'
      +'<textarea class="bv-o" id="d-ly" maxlength="300" placeholder="Ví dụ: thiếu chữ ký ở trang 2"></textarea>'
      +'<div class="bv-hang"><button type="button" class="dna-nut" data-lam="thoi">Thôi</button><button type="submit" class="dna-nut hm-nut-chinh">Gửi trả lại</button></div>';
    const oLy=ly.querySelector('textarea');
    let D=null,xem='',traTep='',dsH=null,soN=20;
    const tim=tep=>((D&&D.tat)||[]).find(x=>x.tep===tep),dongCua=tep=>[...ds.children,...xet.children].find(l=>l.dataset.tep===tep);
    const dong=x=>{const cho=GUI.find(g=>g.tep===x.tep&&g.sha===x.sha&&!g.kq),mo=xem===x.tep,k=x.kq;
      const o=!k&&!cho?'<label class="m-duyet-chon-o"><input type="checkbox" class="m-duyet-chon" data-tep="'+E(x.tep)+'"'+(CHON.has(x.tep)?' checked':'')+' aria-label="'+E('Chọn '+x.ten+' để duyệt cùng lúc')+'"></label>':'';
      return'<li data-tep="'+E(x.tep)+'">'+o+HM.tp.loai(x.ten)+'<span>'+E(x.ten)+'<small>'+E(['Của '+x.ban,'bản '+x.n,x.tu?'chờ từ '+HM.ngay(x.tu):''].join(', ').replace(/, $/,''))+'</small>'
        +(k?HM.tp.tt(k.q==='duyet'?'ok':'loi',(k.q==='duyet'?'Đã duyệt':'Đã trả lại')+(k.ai?' ('+k.ai+')':''))
          :cho?HM.tp.tt('cho','Bạn đã bấm '+(cho.tra?'Trả lại':'Duyệt')+'. Đang chờ ghi nhận.'):HM.tp.tt('moi','Chờ bạn xét'))+'</span>'
        +NUT('xem',x,mo?'Đóng xem':'Xem',' aria-expanded="'+mo+'"')+(cho?'':NUT('tra',x,'Trả lại')+NUT('duyet',x,'Duyệt'))+(mo?XEM(x):'')+'</li>'};
    /* B88: nhóm theo ngày gửi (giữ thứ tự sẵn có): mỗi lần đổi ngày một dòng tiêu đề nhỏ */
    const tenNgay=t=>{if(!t)return'Chưa rõ ngày';const d=new Date(t*1000).toDateString(),h=new Date();if(d===h.toDateString())return'Hôm nay';
        h.setDate(h.getDate()-1);return d===h.toDateString()?'Hôm qua':'Ngày '+HM.ngay(t)},
      theoNgay=ds=>{let tr=null;return ds.map(x=>{const n=tenNgay(x.tu),h=n!==tr?'<li class="m-duyet-ngay"><h3 class="dna-nhan">'+n+'</h3></li>':'';tr=n;return h+dong(x)}).join('')};
    const veLoat=()=>{const n=D.ds.filter(x=>CHON.has(x.tep)&&!GUI.some(g=>g.tep===x.tep&&g.sha===x.sha&&!g.kq)).length;
      $('d-loat').hidden=D.ds.length<2;$('d-loat-so').textContent=n?'Đã chọn '+n+' file.':'Chọn nhiều file rồi duyệt một lần.';$('d-loat').querySelector('[data-lam="duyet-loat"]').disabled=!n};
    const veDs=()=>{[...CHON].forEach(t=>{if(!D.ds.some(x=>x.tep===t))CHON.delete(t)});veLoat();
      const h=(D.ds.length?theoNgay(D.ds):'<li class="m-duyet-rong">'+HM.tp.rong('tep','Không có tài liệu nào chờ bạn duyệt. Khi có người gửi file hay xin xem tài liệu, việc hiện ở đây và nút Duyệt ở trang chính sáng lên.')+'</li>')+'\u0000'+theoNgay(D.xet);
      if(h===dsH)return;dsH=h;
      const go=ly.contains(document.activeElement);ly.remove();const p=h.split('\u0000');HM.dat(ds,p[0]);HM.dat(xet,p[1]);$('d-xet-o').hidden=!D.xet.length;
      const li=traTep?dongCua(traTep):null;
      if(li){li.appendChild(ly);if(go)oLy.focus({preventScroll:true})}
      else if(traTep){traTep='';HM.bao('Tài liệu bạn đang trả lại không còn chờ duyệt nữa.',true)}};
    const veTra=tra=>{
      const cho=GUI.filter(g=>!g.kq).map(g=>'<li><span class="bv-canh">'+E('“'+g.ten+'”: đã gửi lời '+(g.tra?'trả lại':'duyệt')+', đang chờ ghi nhận.')+'</span></li>');
      const xong=tra.slice(0,5).map(x=>{const g=GUI.find(y=>y.ma===x.ma),ten=g?'“'+g.ten+'”':lucPhieu(x.ma);
        return x.tt==='nhan'?'<li><span class="bv-tot">'+E(ten+': đã ghi nhận'+(g?(g.tra?' trả lại.':' duyệt.'):'.'))+'</span></li>'
          :'<li><span class="bv-loi">'+E(ten+': chưa ghi được. '+HM.loiDoc(x.loi))+'</span></li>'});
      $('d-tra-o').hidden=!(cho.length+xong.length);HM.dat($('d-tra'),cho.concat(xong).join(''))};
    const veSo=()=>{const tat=(D&&D.so_lay)||[],q=boDau(oLoc.value.trim()),ra=q?tat.filter(x=>boDau(x.ten+' '+x.ban).indexOf(q)>=0):tat;
      $('d-so-o').hidden=!tat.length;
      HM.dat($('d-so'),ra.length?ra.slice(0,soN).map(x=>'<li>'+HM.tp.loai(x.ten)+'<span>'+E(x.ten)+'<small>'+E([x.ban,x.luc?HM.gio(x.luc)+' ngày '+HM.ngay(x.luc):'',CACH[x.cach]||x.cach].filter(Boolean).join(', '))+'</small></span></li>').join('')
        +(ra.length>soN?'<li><span class="bv-phu">Còn '+(ra.length-soN)+' dòng nữa.</span><button type="button" class="dna-nut" data-lam="them" data-khoa="them">Xem thêm</button></li>':'')
        :'<li><span class="bv-phu">Không có dòng nào khớp.</span></li>')};
    const ve=s=>{const d=((s&&s.tram)||{}).duyet||null,tat=d?d.ds||[]:[];D=d&&{tat,ds:tat.filter(x=>!x.kq),xet:tat.filter(x=>x.kq),so_lay:d.so_lay||[]};
      if(D){const th=HM.bv.dvThay();D.ds.forEach(x=>th.add(x.tep+':'+x.sha));HM.nho.ghi('bv-dv-thay',JSON.stringify([...th].slice(-300)))}      /* đã xem: thẻ ở trang chính thôi nhấp */
      $('d-co').hidden=!d;
      $('d-dan').textContent=d?'Đây là file mọi người gửi chờ bạn duyệt. Bạn bấm Duyệt hay Trả lại thì công ty ghi lại. File trên Drive vẫn nằm ở chỗ cũ.':'Bạn chưa được giao duyệt tài liệu.';
      if(!d)return;
      const tra=d.tra||[];GUI.forEach(g=>{if(!g.kq)g.kq=tra.find(x=>x.ma===g.ma)||null});
      $('d-cho-t').textContent='Chờ bạn duyệt ('+D.ds.length+')';$('d-xet-t').textContent='Đã xét, file vẫn ở Chờ duyệt ('+D.xet.length+')';
      veDs();veTra(tra);veSo();
      const sd=((s&&s.tram)||{}).sep_day,h=sd&&sd.sep?SD(sd,((s&&s.tram)||{}).now||Date.now()/1000):'';$('d-sd-o').hidden=!h;HM.dat($('d-sd'),h)};
    const dongLy=()=>{const li=ly.parentNode;traTep='';oLy.value='';ly.remove();const n=li&&li.querySelector('[data-lam="tra"]');if(n)n.focus()};
    const gui=async(nut,x,tra,chu)=>{
      const j=await HM.lam(nut,'duyet',{lenh:tra?'tra':'duyet',tep:x.tep,sha:x.sha,ly:chu},'Đã gửi lời '+(tra?'trả lại':'duyệt')+'. Vài phút nữa hệ thống ghi nhận.');
      if(!j)return;
      GUI.unshift({ma:j.ma,tep:x.tep,sha:x.sha,ten:x.ten,tra,kq:null});if(tra)dongLy();ve(api.trang());
      const li=dongCua(x.tep),n=li&&li.querySelector('button');if(n)n.focus({preventScroll:true})};
    HM.bam(goc,{
      xem:b=>{xem=xem===b.dataset.tep?'':b.dataset.tep;veDs()},
      tra:b=>{const x=tim(b.dataset.tep);if(!x)return;if(traTep!==x.tep)oLy.value='';traTep=x.tep;oLy.setAttribute('aria-label','Lý do trả lại '+x.ten);b.closest('li').appendChild(ly);oLy.focus()},
      thoi:dongLy,
      /* bản đang xem (x) được giữ từ trước khi hỏi lại: trong lúc hộp hỏi mở mà có bản mới thì hệ thống từ chối mã băm cũ, không duyệt nhầm bản chưa xem */
      duyet:async b=>{const x=tim(b.dataset.tep);if(x&&await HM.hoi('Duyệt tài liệu “'+x.ten+'” của '+x.ban+'?','Duyệt'))gui(b,x,false,'')},
      them:()=>{soN+=20;veSo()},
      'sd-thu':async b=>{const sd=(api.ban().sep_day)||{},x=(sd.gui||[]).concat(sd.kho||[]).find(y=>y.ma===b.dataset.ma);if(!x)return;const kho=!x.den;
        if(await HM.hoi(kho?'Bỏ “'+x.ten+'” khỏi kho công ty? File không còn là bản đã duyệt.':'Thu hồi “'+x.ten+'”? '+x.den.join(', ')+' sẽ không thấy file này nữa.',kho?'Bỏ khỏi kho':'Thu hồi'))
          HM.lam(b,'sep-day',{lenh:'thu',goc:x.ma},kho?'Đã gửi lời bỏ khỏi kho. Chừng một phút nữa công ty ghi nhận.':'Đã gửi lời thu hồi. Chừng một phút nữa công ty ghi nhận.')},
      'goi-ly':b=>{const c=oLy.value.trim();oLy.value=c?c.replace(/[.;,]?$/,'; ')+b.textContent:b.textContent;oLy.focus()},
      'chon-het':()=>{const het=D.ds.every(x=>CHON.has(x.tep));D.ds.forEach(x=>het?CHON.delete(x.tep):CHON.add(x.tep));dsH=null;veDs()},
      /* duyệt hàng loạt: hỏi lại một lần, kể tên vài file; gửi từng phiếu (máy chủ xét từng file, file có bản mới sau lúc xem thì bị từ chối riêng) */
      'duyet-loat':async b=>{const ds=D.ds.filter(x=>CHON.has(x.tep)&&!GUI.some(g=>g.tep===x.tep&&g.sha===x.sha&&!g.kq));if(!ds.length)return;
        if(!await HM.hoi('Duyệt cùng lúc '+ds.length+' file: '+ds.slice(0,3).map(x=>'“'+x.ten+'”').join(', ')+(ds.length>3?' và '+(ds.length-3)+' file khác':'')+'?','Duyệt '+ds.length+' file'))return;
        let ok=0;b.disabled=true;for(const x of ds){const j=await HM.api.lam('duyet',{lenh:'duyet',tep:x.tep,sha:x.sha,ly:''});if(j&&j.ma){ok++;GUI.unshift({ma:j.ma,tep:x.tep,sha:x.sha,ten:x.ten,tra:false,kq:null});CHON.delete(x.tep)}}
        b.disabled=false;HM.bao(ok===ds.length?'Đã gửi lời duyệt '+ok+' file. Vài phút nữa hệ thống ghi nhận.':'Gửi được '+ok+' trong '+ds.length+' file. Bấm lại cho các file còn lại.',ok===ds.length?'':true);
        dsH=null;ve(api.trang())}
    });
    goc.addEventListener('change',e=>{const c=e.target.closest('.m-duyet-chon');if(!c)return;c.checked?CHON.add(c.dataset.tep):CHON.delete(c.dataset.tep);veLoat()});
    ly.addEventListener('submit',e=>{e.preventDefault();const x=tim(traTep),chu=oLy.value.trim().replace(/\s+/g,' ');
      if(!x)return dongLy();
      if(chu.length<3){HM.bao('Viết lý do trả lại, ít nhất 3 chữ cái.',true);return oLy.focus()}
      gui(ly.querySelector('[type=submit]'),x,true,chu)});
    oLoc.addEventListener('input',()=>{soN=20;veSo()});
    this.bo=api.nghe(ve);
  },
  unmount(){this.bo&&this.bo()}
});
