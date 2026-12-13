/* ================= host-moi/man/suc-khoe.js: màn Sức khoẻ máy chủ (B85) =================
   Chỉ trên trang điều hành Host: Claude của máy chủ (% gói 5 giờ và tuần, lượt gọi, đăng nhập, báo đỏ khi hỏng ba lần liền), máy host (CPU, RAM,
   ổ đĩa, GPU, nhiệt độ, thời gian chạy, màn hình xanh, máy chủ sập, lính canh bật lại, mạng, biểu đồ 24 giờ) và hệ thống.
   Số máy và Claude lấy qua api.sucKhoe() (máy chủ thu mỗi phút, thienkhu/may_chu/suc_khoe.py), lấy lại mỗi phút khi màn đang mở; mạng và hệ thống
   lấy từ /api/state. Chỉ bày số đo thật; không đọc được thì ghi rõ. Không có lệnh nào.
   Giao diện theo màn nhóm C (lớp chung .m-c, man/cong-ty.css): mỗi khối là một thẻ như thẻ phòng, chấm trạng thái và một dòng tóm tắt; số % là vòng
   sáng, biểu đồ 24 giờ là đường mảnh sáng như bản đồ. Đỏ, vàng chỉ cho thứ cần để ý. */
(()=>{
  let w=null,api=null,bo=null,hen=0,R=null,loi='',dau=true;
  const E=HM.esc;
  const VIEC={'phan-loai':'Phân loại tài liệu Drive','hop-dong':'Kiểm hợp đồng','tom-tat':'Tóm tắt cuối ngày','hoc':'Học từ phản hồi','danh-gia':'Đánh giá kỹ năng',
    'tu-tao':'Tự soạn kỹ năng','tro-ly':'Trợ lý (kế hoạch, quản lý, AI tài liệu)','dat-ten':'Đặt tên tài liệu','hoi-he-thong':'Hỏi hệ thống'};
  const MAU={claude:'var(--dna-p3)',may:'var(--dna-p4)',ht:'var(--dna-p6)'};
  const TT={ok:'Ổn',cho:'Cần để ý',loi:'Có sự cố','':'Chưa có số'};
  const luc=t=>t?HM.gio(t)+' '+HM.ngay(t):'';
  const iso=s=>{const t=Date.parse(s||'');return isNaN(t)?0:t/1000};
  const gb=b=>(HM.so(b)/1073741824).toFixed(1).replace('.',',')+' GB';
  const so=(v,dv)=>v==null?null:String(v).replace('.',',')+(dv||'');
  const xau=(...ds)=>ds.includes('loi')?'loi':ds.includes('cho')?'cho':'ok';
  /* chấm + tên + số nhỏ; chip chỉ để đọc (span), không phải nút */
  const chip=(ten,gia,tt)=>'<span class="dna-chip sk-chip"><i class="dna-cham '+(tt||'')+'" aria-hidden="true"></i>'+E(ten)+(gia!=null&&gia!==''?'<small>'+E(gia)+'</small>':'')+'</span>';
  /* vòng %: pt null là không đọc được (vòng trống, ghi rõ); muc 'cho' | 'loi' đổi màu cung */
  const vong=(nhan,pt,chu,phu,muc)=>'<figure class="sk-vong'+(muc?' '+muc:'')+'"><div class="sk-vong-o"><svg viewBox="0 0 100 100" aria-hidden="true"><circle class="nen" cx="50" cy="50" r="42"/>'
    +(pt!=null?'<circle class="cung" cx="50" cy="50" r="42" pathLength="100" stroke-dasharray="'+Math.max(.5,Math.min(100,pt)).toFixed(1)+' 100"/>':'')+'</svg><b>'+E(pt==null?'—':chu)+'</b></div>'
    +'<figcaption>'+E(nhan)+'<small>'+E(pt==null?'chưa đọc được %':phu||'')+'</small></figcaption></figure>';
  const lon=(nhan,gia,phu,muc)=>'<div class="sk-lon'+(muc?' '+muc:'')+'"><small>'+E(nhan)+'</small><b>'+E(gia)+'</b>'+(phu?'<em>'+E(phu)+'</em>':'')+'</div>';
  const the=(tieu,tt,tom,noi,mau)=>HM.ui.the({tieu,phai:TT[tt],phu:tom,mau,noi,lop:'sk-the tt-'+(tt||'tat')});
  const demTt=d=>!d?'':d.ngay>0?'loi':d.tuan>0?'cho':'ok';

  function bao(c){if(!(c.lien_hong>=3))return'';
    return HM.ui.the({tieu:'Claude trên máy chủ hỏng '+c.lien_hong+' lần liền',phai:'Cần sửa',mau:'var(--dna-loi)',lop:'sk-the sk-bao m-noi tt-loi',
      noi:'<p class="sk-chu">'+E('Lý do: '+(c.loi_chu||'không rõ')+'.')+'</p>'
        +'<p class="sk-chu">'+E('Cách sửa: trên máy host mở cửa sổ cmd, chạy claude auth login. Muốn ít phải đăng nhập lại thì chạy claude setup-token.')+'</p>'
        +'<p class="hm-mo">'+E('Máy chủ tạm giãn các lượt tự động. Lượt kế tiếp lúc '+luc(c.thu_lai)+'. Gọi được thì thẻ này tự tắt.')+'</p>'})}

  function cua(x,nhan,now){if(!x||x.pt==null)return vong(nhan,null);
    return vong(nhan,x.pt,so(Math.round(x.pt),'%'),x.reset&&x.reset<now?'đã làm mới, chờ lượt sau':'làm mới '+luc(x.reset),x.pt>=90?'loi':x.pt>=75?'cho':'')}

  function claude(c,now){const g=c.gioi_han||{},L=c.luot||{},h=L.hom_nay||{},t=L.tuan||{},dn=c.dang_nhap,het=iso(c.het_han)||iso(dn&&dn.het_han),ga=c.goi_ai||{};
    const tt=c.lien_hong>=3?'loi':c.lien_hong||h.hong>0?'cho':c.ok_luc||h.ok?'ok':'';
    const lan=c.lien_hong?'Hỏng':c.ok_luc?'Gọi được':'Chưa gọi';
    const phu=c.lien_hong?(c.loi_chu||'không rõ vì sao')+', lúc '+luc(c.hong_luc):dn&&!dn.co?'Claude Code báo chưa đăng nhập':c.ok_luc?'lúc '+luc(c.ok_luc):'';
    const tuan=(g.seven_day||{}).pt;
    const tom=(tuan!=null?'Gói tuần đã dùng '+Math.round(tuan)+'%. ':'')+'Hôm nay '+(h.tong||0)+' lượt'+(h.hong?', hỏng '+h.hong:'')+'.'+(c.lien_hong?' Lần gần nhất hỏng.':'');
    const viec=Object.keys(Object.assign({},t.viec||{},h.viec||{})).sort();
    const chips=viec.map(v=>{const a=(h.viec||{})[v]||[0,0],b=(t.viec||{})[v]||[0,0];
      return chip(VIEC[v]||v,'hôm nay '+a[0]+' được, '+a[1]+' hỏng · 7 ngày '+b[0]+' được, '+b[1]+' hỏng',b[1]>b[0]?'loi':a[1]||b[1]?'cho':'ok')}).join('');
    const dnChu=(dn?(dn.co?'Đăng nhập bằng '+(dn.cach||'không rõ')+(dn.goi?', gói '+dn.goi:''):'Chưa đăng nhập'):'Chưa đọc được trạng thái đăng nhập')
      +(het?'. Phiên hết hạn '+luc(het):'')+'. Mã đăng nhập dài hạn (CLAUDE_CODE_OAUTH_TOKEN): '+(c.ma_dai_han?'có':'không có')+'.';
    return the('Claude trên máy chủ',tt,tom,
      '<div class="sk-hang"><div class="sk-vongs">'+cua(g.five_hour,'Giới hạn 5 giờ',now)+cua(g.seven_day,'Giới hạn tuần',now)+'</div>'
        +'<div class="sk-cot">'+lon('Lượt gọi hôm nay',String(h.tong||0),'được '+(h.ok||0)+' · hỏng '+(h.hong||0),h.hong>0?'cho':'')
          +lon('7 ngày',String(t.tong||0),'được '+(t.ok||0)+' · hỏng '+(t.hong||0))+'</div>'
        +'<div class="sk-cot">'+lon('Lần gọi gần nhất',lan,phu,c.lien_hong>=3?'loi':c.lien_hong?'cho':'')+'<p class="hm-mo">'+E(dnChu)+'</p></div></div>'
      +(chips?'<div class="sk-chips" aria-label="Lượt gọi theo việc">'+chips+'</div>':HM.ui.rong('Chưa có lượt nào trong 7 ngày.'))
      +'<p class="hm-mo sk-ghi">'+E('Chữ vào '+(t.chu_vao||0)+', chữ ra '+(t.chu_ra||0)+' trong 7 ngày (chừng 4 chữ một token). Trần gọi AI hôm nay: '+(ga.so||0)+' / '+(ga.tran||'không đặt')
        +'. Số % đọc từ lượt máy chủ gọi Claude gần nhất, không tốn thêm lượt; các phiên Claude khác trên máy này dùng chung gói nên % thật có thể cao hơn.')+'</p>',MAU.claude)}

  /* biểu đồ 24 giờ: đường mảnh sáng (CPU, RAM) hay vạch (lượt Claude); i = cột trong mẫu [lúc, CPU %, RAM %, lượt Claude]; chỉ số, không chữ từ ngoài trong SVG */
  function bd(mau,i,ten,dv,max,now){const W=300,H=56,ds=mau.filter(x=>typeof x[i]==='number'),m=max||Math.max(1,...ds.map(x=>x[i]));
    const X=t=>((t-(now-86400))/86400*W).toFixed(1),Y=v=>(H-2-v/m*(H-6)).toFixed(1);
    const diem=ds.map(x=>X(x[0])+','+Y(x[i])).join(' ');
    const ve=i===3?ds.filter(x=>x[i]>0).map(x=>'<rect x="'+X(x[0])+'" y="'+Y(x[i])+'" width="1.6" height="'+(H-2-Y(x[i])).toFixed(1)+'"/>').join('')
      :ds.length?'<polygon class="vung" points="'+X(ds[0][0])+','+(H-2)+' '+diem+' '+X(ds[ds.length-1][0])+','+(H-2)+'"/><polyline points="'+diem+'"/>':'';
    const cuoi=ds.length?ds[ds.length-1][i]:null,dinh=ds.length?Math.max(...ds.map(x=>x[i])):null;
    const chu=i===3?ds.reduce((a,x)=>a+x[i],0)+' lượt':cuoi==null?'chưa có mẫu':'lúc này '+so(cuoi,dv)+' · cao nhất '+so(dinh,dv);
    return'<figure class="sk-bd"><figcaption><span>'+E(ten+' 24 giờ')+'</span><b>'+E(chu)+'</b></figcaption><svg viewBox="0 0 '+W+' '+H+'" preserveAspectRatio="none" aria-hidden="true">'
      +'<line x1="0" y1="'+(H-2)+'" x2="'+W+'" y2="'+(H-2)+'"/>'+ve+'</svg></figure>'}

  function may(j,s){const m=j.may||{},ram=m.ram,od=(m.o||[]).filter((d,i,a)=>a.findIndex(x=>x.o===d.o)===i),sk=j.su_kien,now=j.luc,kho=((s.conf||{}).kho||'').slice(0,2).toUpperCase();
    const kb=s.kenh_ban||{},st=s.staff||[],kenh=u=>((u.may_nay||{}).giao||{}).kenh;
    const ramPt=ram&&ram[1]?Math.round(ram[0]*1000/ram[1])/10:null;
    const ttCpu=m.cpu5>=90?'cho':'',ttRam=ramPt>=90?'cho':'';
    const ttO=od.map(d=>d.trong<d.tong*.1?'loi':d.trong<d.tong*.2?'cho':'');
    const vo=od.map((d,i)=>{const dung=d.tong?100-d.trong*100/d.tong:null;
      return vong('Ổ '+d.o+(kho===String(d.o).toUpperCase()?' (Kho)':''),dung,dung==null?'':Math.round(dung)+'%','trống '+gb(d.trong),ttO[i])});
    const tXanh=demTt(sk&&sk.xanh),tSap=demTt(sk&&sk.sap),tCanh=!j.canh?'':j.canh.tuan>0?'cho':'ok';
    const dem=(d,ten,t)=>chip(ten,d?d.ngay+' trong 24 giờ · '+d.tuan+' trong 7 ngày'+(d.cuoi?' · gần nhất '+luc(d.cuoi):''):'chưa đọc được sổ sự kiện',t);
    const tt=xau(tXanh,tSap,tCanh,ttCpu,ttRam,...ttO,j.internet===false?'loi':'');
    const tom='CPU '+(m.cpu==null?'không đọc được':so(m.cpu,'%'))+' · RAM '+(ramPt==null?'không đọc được':so(ramPt,'%'))
      +(sk?' · '+(sk.xanh.tuan?sk.xanh.tuan+' lần màn hình xanh':'không lần màn hình xanh nào')+', '+(sk.sap.tuan?sk.sap.tuan+' lần máy chủ sập':'không lần sập nào')+' trong 7 ngày':'')+'.';
    const mau=j.mau||[];
    return the('Máy host',tt,tom,
      '<div class="sk-hang"><div class="sk-vongs">'+vong('CPU',m.cpu,so(Math.round(m.cpu),'%'),m.cpu5==null?'':'5 phút: '+so(m.cpu5,'%'),ttCpu)
          +vong('RAM',ramPt,so(Math.round(ramPt),'%'),ram?gb(ram[0])+' / '+gb(ram[1]):'',ttRam)+vo.join('')+'</div>'
        +'<div class="sk-cot">'+lon('GPU',m.gpu==null?'Không đọc được':so(m.gpu,'%'),'')
          +lon('Nhiệt độ',m.nhiet==null?'Không đọc được':so(m.nhiet,' °C'),'vùng nhiệt Windows báo')
          +lon('Chạy liền',m.chay==null?'Không đọc được':Math.floor(m.chay/86400)+' ngày '+Math.floor(m.chay%86400/3600)+' giờ',m.bat_luc?'khởi động '+luc(m.bat_luc):'')+'</div></div>'
      +'<div class="sk-chips">'+dem(sk&&sk.xanh,'Màn hình xanh',tXanh)+dem(sk&&sk.sap,'Máy chủ sập',tSap)+dem(j.canh,'Lính canh bật lại máy chủ',tCanh)+'</div>'
      +'<div class="sk-chips">'+chip('Internet',j.internet==null?'chưa đo':j.internet?'có':'không',j.internet==null?'':j.internet?'ok':'loi')
        +chip('Kênh bàn, cổng '+(kb.cong||8770),kb.chay?'đang mở':kb.bat?'không chạy':'đang tắt',kb.chay?'ok':kb.bat?'loi':'')
        +chip('Bàn nối kênh',String(st.filter(u=>kenh(u)==='lan').length),'')+chip('Bàn đi hộp thư',String(st.filter(u=>kenh(u)==='hop-thu').length),'')+'</div>'
      +'<div class="sk-bds">'+bd(mau,1,'CPU','%',100,now)+bd(mau,2,'RAM','%',100,now)+bd(mau,3,'Lượt Claude','',0,now)+'</div>',MAU.may)}

  function heThong(j,s){const ht=j.he_thong||{},tb=s.tai_ban_viec||{},bk=s.backup||{},up=s.update||{},ml=s.muc_luc||{},dr=ht.drive||{},ki=ht.kiem||{},ci=ht.ci;
    const dong=(ten,chu,t)=>'<li><i class="dna-cham '+(t||'')+'" aria-hidden="true"></i><span>'+E(ten)+'</span><b class="'+(t==='loi'||t==='cho'?t:'')+'">'+E(chu)+'</b></li>';
    const tDr=!dr.xong||dr.keo>dr.xong?'cho':'ok',tBk=!bk.installed||!bk.last?'loi':'ok',tUp=ki.hong?'loi':'ok',tCi=!ci?'':ci.tt==='chay-duoc'?'ok':'cho',tQl=ht.quet_loi?'cho':'ok';
    /* B92: hệ thống ngoài một phòng ban canh (web quản lý...) không trả lời hai lần liền thì phòng nêu mục mức cao; thẻ này đỏ theo */
    const ngoai=(s.watch||[]).filter(x=>x&&x.muc==='cao'&&x.do&&x.do.do==='phong'),tNg=ngoai.length?'loi':'ok';
    const can=[tBk==='loi'&&(!bk.installed?'sao lưu chưa cài':'chưa sao lưu lần nào'),tUp==='loi'&&'lượt kiểm tự cập nhật hỏng',tDr==='cho'&&'kéo Drive chưa xong',
      tQl==='cho'&&'có lỗi quét',tCi==='cho'&&'CI GitHub không chạy',tNg==='loi'&&'dịch vụ ngoài không trả lời'].filter(Boolean);
    const ban=(s.staff||[]).map(u=>{const mn=u.may_nay||{};return chip('Bàn '+u.name,(u.ban_viec||'chưa rõ bản')+(mn.luc?' · nối '+luc(mn.luc):' · chưa nối'),mn.luc?'ok':'')}).join('');
    return the('Hệ thống',xau(tDr,tBk,tUp,tCi,tQl,tNg),can.length?'Cần để ý: '+can.join(', ')+'.':'Các phần của máy chủ đang chạy bình thường.',
      '<ul class="sk-ht">'
        +dong('Bàn Việc đang phát',tb.phien_ban?HM.banMa(tb.phien_ban):'chưa có','')
        +dong('Kéo Google Drive',dr.xong?'xong lúc '+luc(dr.xong)+(dr.keo>dr.xong?'; lượt '+luc(dr.keo)+' không xong':''):'chưa có lượt nào xong',tDr)
        +dong('Mục lục tài liệu',(ml.tong||0)+' tài liệu'+(ml.quet?', quét '+luc(ml.quet):''),'')
        +dong('Lỗi quét gần nhất',ht.quet_loi?luc(ht.quet_loi.luc)+': '+ht.quet_loi.chu:'không có',tQl)
        +dong('Sao lưu',!bk.installed?'CHƯA CÀI':bk.last?'lần cuối '+luc(bk.last):'CHƯA SAO LƯU LẦN NÀO',tBk)
        +dong('Tự cập nhật','bản '+(up.head||'chưa rõ')+(up.checked?', kiểm '+luc(up.checked):'')+(ki.luc?'; kiểm thử '+luc(ki.luc)+(ki.hong?' HỎNG':' đạt'):''),tUp)
        +dong('CI GitHub',!ci?'chưa đọc được':ci.tt==='chay-duoc'?'chạy được':ci.tt==='khong-chay'?'không chạy (hết phút), đang kiểm trên máy host':ci.tt==='hong'?'lượt gần nhất hỏng':'chưa có lượt nào',tCi)
        +dong('Dịch vụ ngoài',ngoai.length?ngoai.map(x=>x.text).join(' '):'đều trả lời',tNg)
      +'</ul>'+(ban?'<div class="sk-chips" aria-label="Các bàn">'+ban+'</div>':''),MAU.ht)}

  function ve(){if(!w)return;const s=api.trang(),tt=w.querySelector('.sk-tt');
    HM.dat(tt,E(loi||(R?'Số đo lúc '+HM.gio(R.luc)+' '+HM.ngay(R.luc)+'. Máy chủ thu mỗi phút; màn lấy lại mỗi phút khi đang mở.':'Đang lấy số đo từ máy chủ…')));
    tt.classList.toggle('loi',!!loi);
    if(!R||!s)return;
    const kq=[claude(R.claude,R.luc),may(R,s),heThong(R,s)];
    const chung=kq.some(h=>h.includes(' tt-loi'))?'loi':kq.some(h=>h.includes(' tt-cho'))?'cho':'ok';
    w.querySelector('.m-dau').style.setProperty('--mau',chung==='loi'?'var(--dna-loi)':chung==='cho'?'var(--dna-cho)':'var(--dna-ok)');
    HM.dat(w.querySelector('.sk-dau-tt'),chip(chung==='loi'?'Có sự cố':chung==='cho'?'Có phần cần để ý':'Mọi phần ổn','',chung));
    if(HM.dat(w.querySelector('.sk-ds'),bao(R.claude)+kq.join(''))&&dau){dau=false;w.classList.add('sk-vao');setTimeout(()=>w&&w.classList.remove('sk-vao'),1400)}}
  async function nap(){clearTimeout(hen);const j=await api.sucKhoe();if(!w)return;
    if(j.error)loi=j.error;else{loi='';R=j}ve();hen=setTimeout(nap,60000)}

  HM.dangKy({ten:'suc-khoe',nhan:'Sức khoẻ máy chủ',nhom:'Điều hành',tu:'suc khoe claude phan tram gioi han cpu ram o dia gpu nhiet do man hinh xanh sap mang ci',
    mount(noi,a){api=a;dau=true;w=document.createElement('div');w.className='m-c m-suc-khoe';
      w.innerHTML='<header class="m-dau"><i class="dna-cham" aria-hidden="true"></i><h3>Sức khoẻ máy chủ</h3><span class="sk-dau-tt"></span>'
        +'<p class="sk-tt" role="status"></p></header><div class="sk-ds"></div>';noi.append(w);
      bo=a.nghe(ve);nap()},
    unmount(){clearTimeout(hen);bo&&bo();bo=null;w=null}
  });
})();
