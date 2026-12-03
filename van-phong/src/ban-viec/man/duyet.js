/* ================= man/duyet.js: màn Duyệt tài liệu của Bàn Việc (B45) =================
   Chỉ người được giao duyệt mới có màn này (tram.duyet). Mỗi tài liệu chờ duyệt một dòng với ba nút: Xem (mở phần xem trước và chỗ khác bản
   trước ngay dưới dòng), Trả lại (mở ô ghi lý do ngay dưới dòng), Duyệt (hỏi lại rồi mới gửi). Gửi qua cổng duyet: {lenh: duyet|tra, tep, sha, ly};
   hệ thống xét lại quyền rồi ghi sổ, file trên Drive không đổi chỗ. Dưới danh sách: các lần vừa bấm (đang chờ ghi nhận, đã ghi nhận, chưa ghi
   được kèm lý do) và sổ ai đã lấy tài liệu nào, có một ô tìm.
   Khung dựng một lần. Ô lý do là một phần tử riêng, không nằm trong chuỗi HM.dat ghi: nó được nhấc ra trước khi danh sách ghi lại rồi đặt về
   đúng dòng, nên chữ đang gõ không mất khi trạng thái về mỗi 5 giây. */
const E=HM.esc,boDau=s=>String(s==null?'':s).normalize('NFD').replace(/[̀-ͯ]/g,'').replace(/đ/g,'d').replace(/Đ/g,'D').toLowerCase();
const CACH={'tu-dong':'tự động','duoc-duyet':'được duyệt',link:'theo link'};
/* các lần bấm từ lúc mở trang: câu trả lời chỉ mang mã phiếu, nên tên file phải nhớ ở đây. {ma, tep, sha, ten, tra, kq} */
const GUI=[];
const lucPhieu=ma=>{const m=/^dv-\d{4}(\d\d)(\d\d)-(\d\d)(\d\d)/.exec(ma||'');return m?'Lần bấm lúc '+m[3]+':'+m[4]+' ngày '+m[2]+'/'+m[1]:'Một lần bấm trước'};
const NUT=(lam,x,chu,them)=>'<button type="button" class="dna-nut" data-lam="'+lam+'" data-khoa="'+lam+':'+E(x.tep)+'" data-tep="'+E(x.tep)+'" aria-label="'+E(chu+' '+x.ten)+'"'+(them||'')+'>'+chu+'</button>';
const XEM=x=>'<div class="m-duyet-xem">'
  +((x.xem||[]).length?'<h3>Xem trước</h3><pre tabindex="0" aria-label="'+E('Xem trước '+x.ten)+'">'+E(x.xem.join('\n'))+'</pre>':'<p class="bv-phu">Không xem trước được loại file này. Mở bản trên Drive để xem.</p>')
  +((x.khac||[]).length?'<h3>Khác bản trước</h3><pre tabindex="0" aria-label="'+E('Khác bản trước của '+x.ten)+'">'+x.khac.map(l=>{l=String(l);return'<span'+(l[0]==='+'?' class="bv-tot"':l[0]==='-'?' class="bv-loi"':'')+'>'+E(l)+'</span>'}).join('\n')+'</pre>':'')+'</div>';
HM.dangKy({ten:'duyet',nhan:'Duyệt tài liệu',them:true,duoc:t=>!!t.duyet,
  mount(goc,api){
    goc.innerHTML='<div class="m-duyet bv-cot"><p class="bv-phu" id="d-dan"></p><div class="bv-cot" id="d-co" hidden>'
      +'<section class="dna-the" aria-labelledby="d-cho-t"><h2 class="bv-t" id="d-cho-t">Chờ bạn duyệt</h2><ul class="bv-ds" id="d-ds"></ul></section>'
      +'<section class="dna-the" id="d-tra-o" aria-labelledby="d-tra-t" hidden><h2 class="bv-t" id="d-tra-t">Các lần bạn vừa bấm</h2><ul class="bv-ds" id="d-tra" aria-live="polite"></ul></section>'
      +'<section class="dna-the" id="d-so-o" aria-labelledby="d-so-t" hidden><h2 class="bv-t" id="d-so-t">Ai đã lấy tài liệu</h2>'
        +'<input class="bv-o" id="d-loc" type="text" autocomplete="off" maxlength="200" aria-label="Tìm trong danh sách ai đã lấy tài liệu" placeholder="Gõ tên file hoặc tên người, không dấu cũng được">'
        +'<ul class="bv-ds" id="d-so"></ul></section></div></div>';
    const $=id=>goc.querySelector('#'+id),ds=$('d-ds'),oLoc=$('d-loc');
    const ly=document.createElement('form');ly.className='m-duyet-ly';ly.noValidate=true;
    ly.innerHTML='<label class="bv-nhan" for="d-ly">Lý do trả lại</label><textarea class="bv-o" id="d-ly" maxlength="300" placeholder="Ví dụ: thiếu chữ ký ở trang 2"></textarea>'
      +'<div class="bv-hang"><button type="button" class="dna-nut" data-lam="thoi">Thôi</button><button type="submit" class="dna-nut hm-nut-chinh">Gửi trả lại</button></div>';
    const oLy=ly.querySelector('textarea');
    let D=null,xem='',traTep='',dsH=null,soN=20;
    const tim=tep=>((D&&D.ds)||[]).find(x=>x.tep===tep),dongCua=tep=>[...ds.children].find(l=>l.dataset.tep===tep);
    const dong=x=>{const cho=GUI.find(g=>g.tep===x.tep&&g.sha===x.sha&&!g.kq),mo=xem===x.tep,k=x.kq;
      return'<li data-tep="'+E(x.tep)+'"><span>'+E(x.ten)+'<small>'+E(['Của '+x.ban,'bản '+x.n,x.tu?'chờ từ '+HM.ngay(x.tu):''].join(', ').replace(/, $/,''))+'</small>'
        +(k?'<small class="'+(k.q==='duyet'?'bv-tot':'bv-canh')+'">'+E((k.q==='duyet'?'Đã duyệt':'Đã trả lại')+(k.ai?' ('+k.ai+')':''))+'</small>':'')
        +(cho?'<small class="bv-canh">Bạn đã bấm '+(cho.tra?'Trả lại':'Duyệt')+'. Đang chờ ghi nhận.</small>':'')+'</span>'
        +NUT('xem',x,mo?'Đóng xem':'Xem',' aria-expanded="'+mo+'"')+(cho?'':NUT('tra',x,'Trả lại')+NUT('duyet',x,'Duyệt'))+(mo?XEM(x):'')+'</li>'};
    const veDs=()=>{const h=D.ds.length?D.ds.map(dong).join(''):'<li><span class="bv-phu">Không có tài liệu nào chờ bạn duyệt.</span></li>';
      if(h===dsH)return;dsH=h;
      const go=ly.contains(document.activeElement);ly.remove();HM.dat(ds,h);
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
      HM.dat($('d-so'),ra.length?ra.slice(0,soN).map(x=>'<li><span>'+E(x.ten)+'<small>'+E([x.ban,x.luc?HM.gio(x.luc)+' ngày '+HM.ngay(x.luc):'',CACH[x.cach]||x.cach].filter(Boolean).join(', '))+'</small></span></li>').join('')
        +(ra.length>soN?'<li><span class="bv-phu">Còn '+(ra.length-soN)+' dòng nữa.</span><button type="button" class="dna-nut" data-lam="them" data-khoa="them">Xem thêm</button></li>':'')
        :'<li><span class="bv-phu">Không có dòng nào khớp.</span></li>')};
    const ve=s=>{const d=((s&&s.tram)||{}).duyet||null;D=d&&{ds:d.ds||[],so_lay:d.so_lay||[]};
      $('d-co').hidden=!d;
      $('d-dan').textContent=d?'Đây là tài liệu mọi người để trong thư mục Chờ duyệt trên Drive. Bạn bấm Duyệt hay Trả lại thì hệ thống ghi vào sổ; file trên Drive vẫn ở chỗ cũ.':'Bạn chưa được giao duyệt tài liệu.';
      if(!d)return;
      const tra=d.tra||[];GUI.forEach(g=>{if(!g.kq)g.kq=tra.find(x=>x.ma===g.ma)||null});
      $('d-cho-t').textContent='Chờ bạn duyệt ('+D.ds.length+')';
      veDs();veTra(tra);veSo()};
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
      them:()=>{soN+=20;veSo()}
    });
    ly.addEventListener('submit',e=>{e.preventDefault();const x=tim(traTep),chu=oLy.value.trim().replace(/\s+/g,' ');
      if(!x)return dongLy();
      if(chu.length<3){HM.bao('Viết lý do trả lại, ít nhất 3 chữ cái.',true);return oLy.focus()}
      gui(ly.querySelector('[type=submit]'),x,true,chu)});
    oLoc.addEventListener('input',()=>{soN=20;veSo()});
    this.bo=api.nghe(ve);
  },
  unmount(){this.bo&&this.bo()}
});
