/* ================= host-moi/man/ban-lam-viec.js: màn Bàn làm việc (nhóm C), tham số là tên bàn =================
   Không tham số: lưới mọi bàn nhân viên (s.staff). Có tham số: một bàn: số việc trong hộp thư, trợ lý Claude của bàn, giao việc (assign),
   kỹ năng riêng (đưa thành kỹ năng chung: skill_share), máy đã ghép, tài khoản Bàn Việc, mở thư mục bàn trên máy host (open staff:).
   Lưới còn có kỹ năng chung của công ty (tải lên: HM.api.taiKyNang → /api/skill, chỉ file chữ) và tủ máy AI Lab (giao việc cho model: task).
   Ô nhập nằm ngoài vùng vẽ lại, gõ dở không mất. Không đọc nội dung file của nhân viên: chỉ số đếm và tên máy chủ đã gửi. */
const blE=HM.esc;
const blMay=u=>{const d=u.devices||[],on=d.filter(x=>x.connected);return[on.length?'ready':d.length?'wait':'off',on.length?'Máy '+on[0].name+' đang kết nối':d.length?'Máy '+d[0].name+' ngoại tuyến':'Chưa ghép máy']};
const blViec=u=>(u.agents||[]).filter(a=>a.active).length;
function blLuoi(s){const ds=s.staff||[];
  return'<header class="m-dau"><h3>Bàn làm việc</h3><p>Mỗi bàn là thư mục làm việc của một người trong kho, cùng máy đã ghép và trợ lý Claude của bàn đó. Bấm một bàn để xem và giao việc.</p></header>'
    +'<div class="m-so">'+HM.ui.so('Bàn',String(ds.length),'','ban')+HM.ui.so('Đang kết nối',String(ds.filter(u=>blMay(u)[0]==='ready').length),'','may')
    +HM.ui.so('Trợ lý đang trực',String(ds.reduce((n,u)=>n+blViec(u),0)),'','claude')+HM.ui.so('Việc đang chờ',String(ds.reduce((n,u)=>n+(u.inbox||0),0)),'trong hộp thư các bàn','viec')+'</div>'
    +(ds.length?'<div class="m-luoi">'+ds.map((u,i)=>{const[tt,may]=blMay(u),n=blViec(u);
      return HM.ui.the({bam:true,tieu:'Bàn '+u.name,phai:n?n+' trợ lý đang trực':'',mau:HM.mau(i),khoa:'bl-'+u.name,du:{mo:u.name},
        noi:'<span class="m-dong"><span><i class="dna-cham '+HM.ui.lop(tt==='ready'?'ok':tt==='wait'?'cho':'')+'" aria-hidden="true"></i> '+blE(may)+'</span></span>'
          +(u.ban_viec?'<span class="m-dong"><span>'+blE(u.ban_viec)+'</span></span>':'')      /* B83: bản Bàn Việc, chưa lên bản mới vì sao */
          +(u.video_dau?'<span class="m-dong"><span>'+blE(u.video_dau)+'</span></span>':'')      /* B133: đã xem hết video hướng dẫn lúc nào */
          +'<span class="m-dong"><span>Chờ <b>'+HM.so(u.inbox)+'</b></span><span>Đang làm <b>'+HM.so(u.doing)+'</b></span><span>Xong <b>'+HM.so(u.done)+'</b></span><span>File hôm nay <b>'+HM.so(u.today)+'</b></span></span>'})}).join('')+'</div>'
      :HM.ui.rong('Chưa có bàn nhân viên nào trong kho.'));
}
/* kỹ năng chung (s.skills) và tủ máy AI Lab (s.models, dự án s.ao.projects): chỉ ở lưới, không tham số */
const blKnChung=s=>{const sk=s.skills||[];return sk.length?'<ul class="m-ds">'+sk.slice(0,12).map(k=>'<li><b>'+blE(k.name)+'</b>'+(k.desc?'<span>'+blE(HM.ngan(k.desc,160))+'</span>':'')
  +(k.t?'<small>'+blE('Cập nhật '+HM.truoc(k.t,s.now))+'</small>':'')+'</li>').join('')+'</ul>':HM.ui.rong('Chưa có. Tải một kỹ năng lên, hoặc mở một bàn rồi bấm “Đưa thành kỹ năng chung”.')};
const BL_PHIEN={idle:'đang chờ lệnh',ready:'đang chờ lệnh',working:'đang làm',active:'đang làm',waiting_input:'chờ trả lời',blocked:'đang bị chặn',exited:'đã thoát'};
const blTu=s=>'<ul class="m-ds">'+(s.models||[]).map(m=>'<li class="'+(m.auth==='authorized'?'':'tat')+'"><b><i class="dna-cham '+(m.auth==='authorized'?'ok':'')+'" aria-hidden="true"></i>'+blE(m.label||m.id)
  +'<small>'+(m.auth==='authorized'?'sẵn sàng':'chưa sẵn sàng')+'</small></b>'+((m.sessions||[]).length?(m.sessions||[]).slice(0,3).map(x=>'<span>'+blE(HM.ngan(x.name||x.id||'',44)+': '+(x.role==='orchestrator'?'điều phối, ':'thợ, ')+(x.status==='merged'?'PR đã gộp':BL_PHIEN[x.activity]||BL_PHIEN[x.status]||x.activity||'không rõ')+(x.pr?', PR #'+x.pr:''))+'</span>').join(''):'<small>Chưa có phiên nào.</small>')+'</li>').join('')+'</ul>';
function blMot(s,u){
  const i=(s.staff||[]).indexOf(u),mau=HM.mau(i),[tt,may]=blMay(u),ag=u.agents||[],sk=u.skills||[],t=u.tai_khoan||{},now=s.now;
  const dau='<header class="m-dau" style="--mau:'+mau+'"><i class="dna-cham" aria-hidden="true"></i><h3>Bàn '+blE(u.name)+'</h3>'+HM.ui.chip({ten:may,tt,icon:'may'})
    +'<p>Thư mục Nhan-vien\\'+blE(u.name)+': '+HM.so(u.files)+' file'+(u.last?', file mới nhất '+blE(HM.truoc(u.last,now)):'')+'.</p></header>';
  const so='<div class="m-so">'+HM.ui.so('Việc chờ',String(u.inbox||0),u.inbox_old?'việc cũ nhất '+HM.truoc(u.inbox_old,now):'trong hộp thư','viec')
    +HM.ui.so('Đang làm',String(u.doing||0),u.doing_old?'lâu nhất '+HM.truoc(u.doing_old,now):'','claude')+HM.ui.so('Đã xong',String(u.done||0),'','sao_luu')+HM.ui.so('File hôm nay',String(u.today||0),'thêm hoặc sửa','tep')+'</div>';
  const tro=ag.length?'<ul class="m-ds">'+ag.slice(0,12).map(a=>'<li class="'+(a.active?'':'tat')+'"><b><i class="dna-cham '+(a.active?'ok':'')+'" aria-hidden="true"></i>'+blE(a.name)
      +(a.vai?'<small>vai '+blE(a.vai)+'</small>':'')+(a.nguon&&a.nguon!=='claude'?'<small>'+blE(a.nguon)+'</small>':'')+'</b>'
      +'<span>'+blE((a.active?'Đang làm: ':'Lần cuối: ')+HM.ngan(a.viec||'không ghi việc',110))+'</span>'+(a.ky_nang&&a.ky_nang.length?'<small>Kỹ năng: '+blE(a.ky_nang.join(', '))+'</small>':'')
      +(a.t?'<small>'+blE(HM.truoc(a.t,now))+'</small>':'')+'</li>').join('')+'</ul>':HM.ui.rong('Chưa có Claude nào của bàn này báo về.');
  const kn=sk.length?'<ul class="m-ds">'+sk.slice(0,12).map((k,j)=>'<li><b>'+blE(k.name)+(k.chung?'<small>đã có bản chung</small>':'')+'</b>'+(k.desc?'<span>'+blE(HM.ngan(k.desc,160))+'</span>':'')
      +(k.chay?'<small class="canh">Có '+HM.so(k.chay)+' file chạy được, không được chép sang phần chung.</small>':'')
      +'<div class="m-nut">'+HM.ui.nut(k.chung?'Cập nhật bản chung':'Đưa thành kỹ năng chung',{khoa:'bl-sk-'+k.name,du:{skill:k.name}})+'</div></li>').join('')+'</ul>'
    :HM.ui.rong('Chưa có kỹ năng nào. Người ở bàn này bỏ thư mục kỹ năng (có file SKILL.md) vào _ky-nang trong thư mục làm việc của mình thì kỹ năng tự hiện ở đây.');
  const dv=(u.devices||[]).map(d=>HM.ui.chip({ten:d.name,phu:d.connected?'đang kết nối':d.lien_lac?'liên lạc '+HM.truoc(d.lien_lac,now):'ngoại tuyến',tt:d.connected?'ready':'wait',icon:'may'})).join('');
  const tk=u.name===(s.doi_may||{}).nguoi?'Bàn của đội máy chủ: trợ lý chạy ngay trên máy chủ, không cần tài khoản Bàn Việc.':!t.co?'Chưa có tài khoản Bàn Việc.':t.khoa?'Tài khoản Bàn Việc đang khoá.':t.tam?'Đã cấp mật khẩu tạm, người dùng chưa đặt mật khẩu mới.':'Tài khoản Bàn Việc: '+(t.ten||'chưa ghi tên')+'.';
  /* B71: Bàn Việc kể giao việc đang đi đường nào (may-nay.json): mạng nội bộ, hộp thư đồng bộ, hay chưa nối */
  const gv=(u.may_nay||{}).giao,gvChu=!gv?'':(gv.kenh==='lan'?'Giao việc: nối qua mạng nội bộ':gv.kenh==='hop-thu'?'Giao việc: nối qua hộp thư đồng bộ':'Giao việc: chưa nối được với công ty')
    +(gv.luc?', nhận danh sách việc '+HM.truoc(gv.luc,now):', chưa nhận danh sách việc lần nào')+(gv.cho?', còn '+gv.cho+' lệnh chờ trả lời':'')+'.';
  return{dau,so,
    trai:HM.ui.the({tieu:'Trợ lý Claude của bàn',phai:ag.length?String(ag.length):'',mau,lop:ag.some(a=>a.active)?'m-noi':'',noi:tro})
      +HM.ui.the({tieu:'Kỹ năng của bàn',phai:sk.length?String(sk.length):'',noi:kn}),
    phai:HM.ui.the({tieu:'Máy và tài khoản',noi:(dv?'<div class="m-chip">'+dv+'</div>':HM.ui.rong('Chưa có máy nhân viên nào ghép vào thư mục này.'))
      +'<span class="hm-mo">'+blE(tk)+'</span>'+(u.ban_viec?'<span class="hm-mo">'+blE(u.ban_viec)+'</span>':'')+(u.video_dau?'<span class="hm-mo">'+blE(u.video_dau)+'</span>':'')+(gvChu?'<span class="hm-mo">'+blE(gvChu)+'</span>':'')+'<div class="m-nut">'+HM.ui.nut('Mở thư mục bàn trên máy host',{khoa:'bl-mo',du:{'mo-tm':u.name},icon:'tep'})
      +(u.name===(s.doi_may||{}).nguoi?'':HM.ui.nut('Tài khoản ở màn Quản lý',{khoa:'bl-ql',du:{'mo-ql':'1'},icon:'mui'}))+'</div>'})};
}
HM.dangKy({ten:'ban-lam-viec',nhan:'Bàn làm việc',nhom:'Phòng ban',tu:'ban lam viec nhan vien agent tro ly claude giao viec ky nang may',
  mount(goc,api,dh,tham){
    const ac=this.ac=new AbortController();
    goc.innerHTML='<div class="m-c m-ban-lam-viec"><div data-dau></div><p class="m-bao" role="status" aria-live="polite" data-bao></p><div data-so></div>'
      +'<div class="m-hai"><div class="m-cot" data-trai></div><div class="m-cot">'
      +'<form class="dna-the" data-giao novalidate hidden><span class="hm-the-dau"><span class="dna-nhan">Giao việc cho bàn này</span></span>'
      +HM.ui.o({id:'bl-viec',nhan:'Việc cần làm',kieu:'nhieu',dong:3,goiY:'Viết rõ việc và kết quả cần có, ít nhất 8 ký tự',bat:true})
      +'<label class="hm-o"><span>Vai</span><select id="bl-vai"></select></label>'
      +'<span class="m-phu">Việc vào hộp thư của bàn. Máy của bàn đang tắt thì việc chờ tới khi Bàn Việc mở lên.</span>'
      +'<div class="m-nut"><button type="submit" class="dna-nut hm-nut-chinh">'+HM.icon('mui')+'Giao việc</button></div></form>'
      +'<div data-phai></div></div></div><div data-luoi></div>'
      +(tham?'':'<div class="m-hai"><section class="dna-the hm-the"><span class="hm-the-dau"><span class="dna-nhan">Kỹ năng chung của công ty</span><em data-kn-so></em></span><div data-kn></div>'
        +'<div class="m-nut">'+HM.ui.nut('Tải thư mục kỹ năng lên',{loai:'chinh',du:{up:'dir'},icon:'tep'})+HM.ui.nut('Chọn file SKILL.md',{du:{up:'le'}})+'</div>'
        +'<input type="file" hidden multiple webkitdirectory data-tep="dir" aria-label="Chọn thư mục kỹ năng"><input type="file" hidden multiple accept=".md,.txt,.csv" data-tep="le" aria-label="Chọn file kỹ năng">'
        +'<span class="m-phu">Một kỹ năng là một thư mục có file SKILL.md. Chỉ nhận file chữ (.md, .txt, .csv); kỹ năng tải lên thành kỹ năng chung cho cả công ty.</span></section>'
        +'<form class="dna-the" data-tu novalidate hidden><span class="hm-the-dau"><span class="dna-nhan">Tủ máy AI Lab</span></span><div data-tu-ds></div>'
        +'<div class="m-hang"><label class="hm-o"><span>Model</span><select id="bl-model"></select></label><label class="hm-o"><span>Dự án</span><select id="bl-duan"></select></label></div>'
        +HM.ui.o({id:'bl-task',nhan:'Việc cần giao',kieu:'nhieu',dong:2,goiY:'Viết rõ việc, ít nhất 8 ký tự',bat:true})
        +'<div class="m-nut"><button type="submit" class="dna-nut hm-nut-chinh">'+HM.icon('mui')+'Giao cho model</button></div></form></div>')+'</div>';
    const $=k=>goc.querySelector('[data-'+k+']'),fm=$('giao'),tu=$('tu');let khoaVai='',khoaTu='';
    fm.querySelector('#bl-viec').maxLength=600;
    const ve=()=>{const s=api.trang();if(!s)return;const u=tham&&(s.staff||[]).find(x=>x.name===tham);fm.hidden=!u;
      if(!u){['dau','so','trai','phai'].forEach(k=>HM.dat($(k),''));
        HM.dat($('luoi'),(tham?HM.ui.rong('Không thấy bàn “'+tham+'” trong kho.'):'')+blLuoi(s));if(tham)return;
        HM.dat($('kn'),blKnChung(s));$('kn-so').textContent=(s.skills||[]).length||'';
        const ms=s.models||[],pj=((s.ao||{}).projects||[]);tu.hidden=!ms.length;if(!ms.length)return;HM.dat($('tu-ds'),blTu(s));
        const k=JSON.stringify([ms.map(m=>[m.id,m.label,m.auth]),pj.map(p=>[p.id,p.name])]);if(k===khoaTu)return;khoaTu=k;
        [['#bl-model',ms.map(m=>[m.id,(m.label||m.id)+(m.auth==='authorized'?'':' (chưa sẵn sàng)')])],['#bl-duan',pj.length?pj.map(p=>[p.id,p.name||p.id]):[['','Dự án mặc định']]]].forEach(([id,ds])=>{
          const sel=tu.querySelector(id),cu=sel.value;sel.innerHTML=ds.map(([v,t])=>'<option value="'+blE(v)+'">'+blE(t)+'</option>').join('');if(ds.some(x=>x[0]===cu))sel.value=cu});return}
      HM.dat($('luoi'),'');const v=blMot(s,u);['dau','so','trai','phai'].forEach(k=>HM.dat($(k),v[k]));
      const vs=(s.vai||[]).map(x=>x.name),k=vs.join('\n');if(k!==khoaVai){khoaVai=k;const sel=fm.querySelector('#bl-vai'),cu=sel.value;
        sel.innerHTML='<option value="">Không cần vai</option>'+vs.map(n=>'<option>'+blE(n)+'</option>').join('');sel.value=vs.indexOf(cu)>=0?cu:''}};
    const bao=j=>{const p=$('bao');if(!p||ac.signal.aborted)return;p.textContent=j.error||j.msg||'Đã gửi.';p.className='m-bao '+(j.error?'loi':'ok')};
    const gui=async(body,b)=>{if(b)b.disabled=true;const j=await api.lam(body);if(b)b.disabled=false;bao(j);return j};
    goc.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;const d=b.dataset;
      if(d.mo)return dh.mo('ban-lam-viec',d.mo);
      if(d.moQl)return dh.mo('quan-ly');
      if(d.moTm)return gui({do:'open',target:'staff:'+d.moTm},b);
      if(d.skill)return gui({do:'skill_share',staff:tham,skill:d.skill},b);
      if(d.up){const i=goc.querySelector('[data-tep="'+d.up+'"]');i.value='';i.click()}},{signal:ac.signal});
    /* tải kỹ năng lên như trang cũ: chỉ file chữ tới 300 KB, tối đa 40 file; một file .md lẻ thì coi là SKILL.md */
    goc.addEventListener('change',async e=>{const i=e.target;if(!i.dataset||!i.dataset.tep)return;const fs=Array.prototype.slice.call(i.files||[]);if(!fs.length)return;
      const rel=f=>{const p=(f.webkitRelativePath||f.name).split('/');return p.length>1?p.slice(1).join('/'):p[0]},goc0=(fs[0].webkitRelativePath||'').split('/')[0]||'';
      const chu=fs.filter(f=>/\.(md|txt|csv)$/i.test(f.name)&&f.size<=300000),bo=fs.length-chu.length;
      if(!chu.length)return bao({error:'Không có file chữ nào (.md, .txt, .csv) trong những gì vừa chọn.'});
      let files;try{files=await Promise.all(chu.slice(0,40).map(async f=>({path:rel(f),text:await f.text()})))}catch(x){return bao({error:'Không đọc được file vừa chọn trên máy này.'})}
      if(!files.some(f=>/^skill\.md$/i.test(f.path))){const md=files.filter(f=>/\.md$/i.test(f.path));if(md.length===1)md[0].path='SKILL.md'}
      bao({msg:'Đang gửi '+files.length+' file lên máy host…'});const j=await api.taiKyNang({ten:goc0||chu[0].name.replace(/\.[^.]+$/,''),files});
      bao(j.error?j:{msg:(j.msg||'Đã gửi.')+(bo?' Bỏ qua '+bo+' file không phải chữ.':'')})},{signal:ac.signal});
    if(tu)tu.addEventListener('submit',async e=>{e.preventDefault();const o=tu.querySelector('#bl-task'),t=o.value.trim();if(t.length<8)return bao({error:'Viết rõ việc cần giao, ít nhất 8 ký tự.'});
      const j=await gui({do:'task',model:tu.querySelector('#bl-model').value,text:t,project:tu.querySelector('#bl-duan').value},tu.querySelector('[type=submit]'));if(!j.error)o.value=''},{signal:ac.signal});
    fm.addEventListener('submit',async e=>{e.preventDefault();const o=fm.querySelector('#bl-viec'),t=o.value.trim();
      if(t.length<8)return bao({error:'Viết rõ việc cần giao, ít nhất 8 ký tự.'});
      const j=await gui({do:'assign',staff:tham,text:t,can:fm.querySelector('#bl-vai').value},fm.querySelector('[type=submit]'));if(!j.error)o.value=''},{signal:ac.signal});
    goc.addEventListener('keydown',e=>{if(e.key==='Escape'&&/^(INPUT|TEXTAREA)$/.test(e.target.tagName)&&e.target.value){e.preventDefault();e.target.blur()}},{signal:ac.signal});   /* Esc trong ô đang gõ dở: rời ô, không về bản đồ mất chữ */
    this.bo=api.nghe(ve);
  },
  unmount(){this.bo&&this.bo();this.ac&&this.ac.abort()},
  lenh(s,api,dh){return(s.staff||[]).map(u=>({nhan:'Bàn '+u.name,phu:'Bàn làm việc',tu:'nhan vien giao viec',chay:()=>dh.mo('ban-lam-viec',u.name)}))
    .concat([{nhan:'Tải kỹ năng chung lên',phu:'Bàn làm việc',tu:'ky nang skill',chay:()=>dh.mo('ban-lam-viec')}])}
});
