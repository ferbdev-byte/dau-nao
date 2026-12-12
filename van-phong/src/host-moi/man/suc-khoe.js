/* ================= host-moi/man/suc-khoe.js: màn Sức khoẻ máy chủ (B85) =================
   Chỉ trên trang điều hành Host: Claude của máy chủ (% gói 5 giờ và tuần, lượt gọi, đăng nhập, báo đỏ khi hỏng ba lần liền), máy host (CPU, RAM,
   ổ đĩa, GPU, nhiệt độ, thời gian chạy, màn hình xanh, máy chủ sập, lính canh bật lại, biểu đồ 24 giờ), mạng và hệ thống.
   Số máy và Claude lấy qua api.sucKhoe() (máy chủ thu mỗi phút, thienkhu/may_chu/suc_khoe.py), lấy lại mỗi phút khi màn đang mở; mạng và hệ thống
   lấy từ /api/state. Chỉ bày số đo thật; không đọc được thì ghi rõ. Không có lệnh nào. */
(()=>{
  let w=null,api=null,bo=null,hen=0,R=null,loi='';
  const VIEC={'phan-loai':'Phân loại tài liệu Drive','hop-dong':'Kiểm hợp đồng','tom-tat':'Tóm tắt cuối ngày','hoc':'Học từ phản hồi','danh-gia':'Đánh giá kỹ năng',
    'tu-tao':'Tự soạn kỹ năng','tro-ly':'Trợ lý (kế hoạch, quản lý, AI tài liệu)','dat-ten':'Đặt tên tài liệu','hoi-he-thong':'Hỏi hệ thống'};
  const luc=t=>t?HM.gio(t)+' '+HM.ngay(t):'';
  const iso=s=>{const t=Date.parse(s||'');return isNaN(t)?0:t/1000};
  const gb=b=>(HM.so(b)/1073741824).toFixed(1).replace('.',',')+' GB';
  const so=(v,dv)=>v==null?null:String(v).replace('.',',')+(dv||'');
  /* một ô số: giá trị null là không đọc được; xau thì viền đỏ */
  const o=(nhan,gia,phu,xau)=>'<div class="sk-o'+(xau?' xau':'')+'">'+HM.ui.so(nhan,gia==null?'Không đọc được':gia,phu||'')+'</div>';
  const luoi=ds=>'<div class="sk-luoi">'+ds.join('')+'</div>';
  const dem=(d,nhan)=>d?o(nhan,d.ngay+' / '+d.tuan,'24 giờ / 7 ngày'+(d.cuoi?' · gần nhất '+luc(d.cuoi):''),d.ngay>0):o(nhan,null,'chưa đọc được sổ sự kiện');
  const the=(tieu,phai,noi,lop)=>HM.ui.the({tieu,phai,noi,lop:'sk-the'+(lop?' '+lop:'')});

  function bao(c){if(!(c.lien_hong>=3))return'';
    return the('Claude trên máy chủ hỏng '+c.lien_hong+' lần liền','Cần sửa',
      '<p class="sk-chu">'+HM.esc('Lý do: '+(c.loi_chu||'không rõ')+'.')+'</p>'
      +'<p class="sk-chu">'+HM.esc('Cách sửa: trên máy host mở cửa sổ cmd, chạy claude auth login. Muốn ít phải đăng nhập lại thì chạy claude setup-token.')+'</p>'
      +'<p class="hm-mo">'+HM.esc('Máy chủ tạm giãn các lượt tự động. Lượt kế tiếp lúc '+luc(c.thu_lai)+'. Gọi được thì thẻ này tự tắt.')+'</p>','sk-bao')}

  function cua(x,nhan,now){if(!x||x.pt==null)return o(nhan,'Chưa đọc được %',x&&x.reset?'làm mới lúc '+luc(x.reset):'các lượt gần đây chưa kèm số này');
    return o(nhan,so(x.pt,'%'),x.reset&&x.reset<now?'đã làm mới lúc '+luc(x.reset)+', chờ lượt sau đọc lại':'làm mới lúc '+luc(x.reset)+' · đọc lúc '+luc(x.luc),x.pt>=90)}

  function claude(c,now){const g=c.gioi_han||{},L=c.luot||{},h=L.hom_nay||{},t=L.tuan||{},dn=c.dang_nhap,het=iso(c.het_han)||iso(dn&&dn.het_han),ga=c.goi_ai||{};
    const tt=c.lien_hong?'Hỏng':c.ok_luc?'Gọi được':'Chưa gọi lần nào';
    const phu=c.lien_hong?(c.loi_chu||'không rõ vì sao')+' (lúc '+luc(c.hong_luc)+')':dn&&!dn.co?'Claude Code báo chưa đăng nhập':[c.ok_luc?'lúc '+luc(c.ok_luc):'',het?'phiên hết hạn '+luc(het):''].filter(Boolean).join(' · ');
    const viec=Object.keys(Object.assign({},t.viec||{},h.viec||{})).sort();
    const bang=HM.ui.bang(['Việc','Hôm nay được / hỏng','7 ngày được / hỏng'],viec.map(v=>{const a=(h.viec||{})[v]||[0,0],b=(t.viec||{})[v]||[0,0];
      return[HM.esc(VIEC[v]||v),HM.esc(a[0]+' / '+a[1]),HM.esc(b[0]+' / '+b[1])]}),'Chưa có lượt nào trong 7 ngày.');
    const dnChu=(dn?(dn.co?'Đăng nhập bằng '+(dn.cach||'không rõ')+(dn.goi?', gói '+dn.goi:''):'Chưa đăng nhập'):'Chưa đọc được trạng thái đăng nhập')
      +'. Mã đăng nhập dài hạn (CLAUDE_CODE_OAUTH_TOKEN): '+(c.ma_dai_han?'có':'không có')+'.';
    return the('Claude trên máy chủ',tt,
      luoi([cua(g.five_hour,'Giới hạn 5 giờ',now),cua(g.seven_day,'Giới hạn tuần',now),
        o('Lượt gọi hôm nay',String(h.tong||0),'được '+(h.ok||0)+' · hỏng '+(h.hong||0),h.hong>0),o('Lần gọi gần nhất',tt,phu,c.lien_hong>0)])
      +'<p class="hm-mo">'+HM.esc(dnChu)+'</p>'+bang
      +'<p class="hm-mo">'+HM.esc('7 ngày: '+(t.tong||0)+' lượt, được '+(t.ok||0)+', hỏng '+(t.hong||0)+'. Chữ vào '+(t.chu_vao||0)+', chữ ra '+(t.chu_ra||0)+' (chừng 4 chữ một token). Trần gọi AI hôm nay: '+(ga.so||0)+' / '+(ga.tran||'không đặt')+'.')+'</p>'
      +'<p class="hm-mo">'+HM.esc('Số % đọc từ lượt máy chủ gọi Claude gần nhất, không tốn thêm lượt. Các phiên Claude khác trên máy này dùng chung gói, nên % thật có thể cao hơn.')+'</p>',
      c.lien_hong?'loi':'')}

  /* biểu đồ nhỏ 24 giờ: i = cột trong mẫu [lúc, CPU %, RAM %, lượt Claude]; chỉ số, không có chữ nào từ ngoài trong SVG */
  function bd(mau,i,ten,dv,max,now){const W=288,H=44,ds=mau.filter(x=>typeof x[i]==='number'),m=max||Math.max(1,...ds.map(x=>x[i]));
    const X=t=>((t-(now-86400))/86400*W).toFixed(1),Y=v=>(H-2-v/m*(H-4)).toFixed(1);
    const ve=i===3?ds.filter(x=>x[i]>0).map(x=>'<rect x="'+X(x[0])+'" y="'+Y(x[i])+'" width="1.5" height="'+(H-2-Y(x[i])).toFixed(1)+'"/>').join('')
      :'<polyline points="'+ds.map(x=>X(x[0])+','+Y(x[i])).join(' ')+'"/>';
    const cuoi=ds.length?ds[ds.length-1][i]:null,dinh=ds.length?Math.max(...ds.map(x=>x[i])):null;
    const chu=ten+' 24 giờ'+(i===3?': '+ds.reduce((a,x)=>a+x[i],0)+' lượt':cuoi==null?': chưa có mẫu':': lúc này '+so(cuoi,dv)+', cao nhất '+so(dinh,dv));
    return'<figure class="sk-bd"><figcaption>'+HM.esc(chu)+'</figcaption><svg viewBox="0 0 '+W+' '+H+'" preserveAspectRatio="none" aria-hidden="true">'+ve+'</svg></figure>'}

  function may(j,s){const m=j.may||{},ram=m.ram,od=m.o||[],sk=j.su_kien,kho=((s.conf||{}).kho||'').slice(0,2).toUpperCase(),now=j.luc;
    const ds=[o('CPU phút vừa qua',so(m.cpu,'%'),m.cpu5==null?'':'trung bình 5 phút: '+so(m.cpu5,'%'),m.cpu5>=90),
      o('RAM',ram?so(Math.round(ram[0]*1000/ram[1])/10,'%'):null,ram?'dùng '+gb(ram[0])+' / '+gb(ram[1]):'')];
    od.filter((d,i)=>i===0||d.o!==od[0].o).forEach(d=>ds.push(o('Ổ '+d.o+(kho===String(d.o).toUpperCase()?' (chứa Kho)':''),gb(d.trong)+' trống','tổng '+gb(d.tong),d.trong<d.tong*.1)));
    ds.push(o('GPU',so(m.gpu,'%'),''),o('Nhiệt độ',m.nhiet==null?null:so(m.nhiet,' °C'),'vùng nhiệt Windows báo, không cài thêm phần mềm'),
      o('Máy chạy liền',m.chay==null?null:Math.floor(m.chay/86400)+' ngày '+Math.floor(m.chay%86400/3600)+' giờ',m.bat_luc?'khởi động lúc '+luc(m.bat_luc):''),
      dem(sk&&sk.xanh,'Màn hình xanh'),dem(sk&&sk.sap,'Máy chủ sập'),dem(j.canh,'Lính canh bật lại máy chủ'));
    const mau=j.mau||[];
    return the('Máy host','thu mỗi phút, giữ 7 ngày',luoi(ds)+'<div class="sk-bds">'+bd(mau,1,'CPU','%',100,now)+bd(mau,2,'RAM','%',100,now)+bd(mau,3,'Lượt Claude','',0,now)+'</div>')}

  function mang(j,s){const kb=s.kenh_ban||{},st=s.staff||[],kenh=u=>((u.may_nay||{}).giao||{}).kenh;
    return the('Mạng','',luoi([o('Internet',j.internet==null?'Chưa đo':j.internet?'Có':'Không','thử mở kết nối tới github.com mỗi phút',j.internet===false),
      o('Kênh bàn, cổng '+(kb.cong||8770),kb.chay?'Đang mở':kb.bat?'Không chạy':'Đang tắt',kb.loi||'',kb.bat&&!kb.chay),
      o('Bàn đang nối kênh',String(st.filter(u=>kenh(u)==='lan').length),'qua mạng nội bộ'),
      o('Bàn đi hộp thư',String(st.filter(u=>kenh(u)==='hop-thu').length),'qua Syncthing, chậm hơn kênh')]))}

  function heThong(j,s){const ht=j.he_thong||{},tb=s.tai_ban_viec||{},bk=s.backup||{},up=s.update||{},ml=s.muc_luc||{},dr=ht.drive||{},ki=ht.kiem||{},ci=ht.ci;
    const h=(ten,chu,xau)=>[HM.esc(ten),'<span class="'+(xau?'sk-xau':'')+'">'+HM.esc(chu)+'</span>'];
    const dong=[h('Bàn Việc đang phát',tb.phien_ban?HM.banMa(tb.phien_ban):'chưa có')]
      .concat((s.staff||[]).map(u=>{const mn=u.may_nay||{};return h('Bàn '+u.name,(u.ban_viec||'chưa rõ bản')+(mn.luc?' Lần cuối nối '+luc(mn.luc)+'.':' Chưa nối lần nào.'))}))
      .concat([h('Kéo Google Drive',dr.xong?'thành công lúc '+luc(dr.xong)+(dr.keo>dr.xong?'; lượt lúc '+luc(dr.keo)+' không xong':''):'chưa có lượt nào xong',!dr.xong||dr.keo>dr.xong),
        h('Mục lục tài liệu',(ml.tong||0)+' tài liệu'+(ml.quet?', quét lúc '+luc(ml.quet):'')),
        h('Lỗi quét gần nhất',ht.quet_loi?luc(ht.quet_loi.luc)+': '+ht.quet_loi.chu:'không có',!!ht.quet_loi),
        h('Sao lưu',!bk.installed?'CHƯA CÀI':bk.last?'lần cuối '+luc(bk.last):'CHƯA SAO LƯU LẦN NÀO',!bk.installed||!bk.last),
        h('Tự cập nhật','đang chạy bản '+(up.head||'chưa rõ')+(up.checked?', kiểm lúc '+luc(up.checked):'')+(ki.luc?'; lượt kiểm thử gần nhất '+luc(ki.luc)+(ki.hong?' HỎNG':' đạt'):''),!!ki.hong),
        h('CI GitHub',!ci?'chưa đọc được':ci.tt==='chay-duoc'?'chạy được':ci.tt==='khong-chay'?'không chạy (hết phút hay chưa trả tiền), đang kiểm trên máy host':ci.tt==='hong'?'lượt gần nhất hỏng':'chưa có lượt nào',!!ci&&ci.tt!=='chay-duoc')]);
    return the('Hệ thống','',HM.ui.bang([],dong))}

  function ve(){if(!w)return;const s=api.trang(),tt=w.querySelector('.sk-tt');
    HM.dat(tt,HM.esc(loi||(R?'Số đo lúc '+HM.gio(R.luc)+' '+HM.ngay(R.luc)+'. Máy chủ thu mỗi phút, màn lấy lại mỗi phút khi đang mở.':'Đang lấy số đo từ máy chủ…')));
    tt.classList.toggle('loi',!!loi);
    if(!R||!s)return;
    HM.dat(w.querySelector('.sk-ds'),bao(R.claude)+claude(R.claude,R.luc)+may(R,s)+mang(R,s)+heThong(R,s))}
  async function nap(){clearTimeout(hen);const j=await api.sucKhoe();if(!w)return;
    if(j.error)loi=j.error;else{loi='';R=j}ve();hen=setTimeout(nap,60000)}

  HM.dangKy({ten:'suc-khoe',nhan:'Sức khoẻ máy chủ',nhom:'Điều hành',tu:'suc khoe claude phan tram gioi han cpu ram o dia gpu nhiet do man hinh xanh sap mang ci',
    mount(noi,a){api=a;w=document.createElement('div');w.className='m-suc-khoe';
      w.innerHTML='<p class="hm-mo sk-tt" role="status"></p><div class="sk-ds"></div>';noi.append(w);
      bo=a.nghe(ve);nap()},
    unmount(){clearTimeout(hen);bo&&bo();bo=null;w=null}
  });
})();
