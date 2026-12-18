/* ================= man/_hoi.js: câu hỏi về chính hệ thống ở ô Hỏi trợ lý (B130) =================
   Đếm file, file mới nhất, file chờ duyệt, việc của tôi, kỹ năng ở đâu, cách dùng một màn: trả lời ngay từ dữ liệu thật của bàn (danh sách file
   của bạn mà công ty đã biết, việc được giao, mục lục màn Hướng dẫn), không gọi AI. Chỉ file của chính bàn này: tài liệu của người khác đi đường
   Xin xem (man/xin.js), không đếm, không kể tên. Không dựng HTML: chinh.js vẽ câu trả lời. */
HM.hoiHe={
  MAU:['Tôi có bao nhiêu file?','File mới nhất của tôi là file nào?','Hợp đồng tháng 11 ở đâu?'],
  /* loại câu hỏi: dem, moi, cho, viec, kn, cach; '' khi không phải câu hỏi về hệ thống (câu "... ở đâu" vẫn đi đường tìm file) */
  hieu(q){const k=' '+HM.bv.kd(q)+' ';
    if(/ (cach|lam sao|lam the nao|the nao|ra sao|huong dan|dung man|man nao) /.test(k))return'cach';      /* B131: câu "làm sao" trả lời bằng các bước */
    if(/ (skill|ky nang|kien thuc) /.test(k))return'kn';
    if(/ viec /.test(k)&&!/ viec lam /.test(k))return'viec';
    if(/ cho duyet | chua duyet /.test(k))return'cho';
    if(/ (moi nhat|gan nhat|gan day nhat|vua bo|moi bo|file moi|tai lieu moi) /.test(k))return'moi';
    if(/ (bao nhieu|may file|may tai lieu|so file|so luong|dem) /.test(k))return'dem';
    return''},
  /* {tl, nguon, tai: [file]} hay null khi không phải câu hỏi về hệ thống */
  tra(q,t,now){const ma=HM.hoiHe.hieu(q);return ma?HM.hoiHe[ma](t,now||t.now||Date.now()/1000,q):null},
  o:f=>HM.bv.NGAN[f.o]?'thư mục '+HM.bv.NGAN[f.o]:'ngoài ba thư mục Đang làm, Chờ duyệt, Đã xong',
  dem(t){const B=HM.bv,ds=B.tep(t),dm=B.tc(t);
    if(!ds.length)return{tl:'Công ty chưa thấy file nào của bạn trên Drive. Bỏ file vào Drive là công ty tự nhận.',nguon:'danh sách file của bạn',tai:[]};
    const o={},l={};let tu=0;
    ds.forEach(f=>{o[f.o]=(o[f.o]||0)+1;const p=B.tach(f.ten),x=p&&dm&&dm.loai.find(y=>B.lien(y.ma)===B.lien(p.loai)||B.lien(y.ten)===B.lien(p.loai));
      if(x)l[x.ten.toLowerCase()]=(l[x.ten.toLowerCase()]||0)+1;else tu++});
    const thu=Object.keys(B.NGAN).filter(k=>o[k]).map(k=>o[k]+' ở '+B.NGAN[k]).concat(Object.keys(o).filter(k=>!B.NGAN[k]).length?[Object.keys(o).filter(k=>!B.NGAN[k]).reduce((s,k)=>s+o[k],0)+' ở ngoài ba thư mục']:[]),
      loai=Object.keys(l).sort((a,b)=>l[b]-l[a]).slice(0,5).map(k=>l[k]+' '+k);
    return{tl:'Công ty đang giữ '+ds.length+' file của bạn: '+thu.join(', ')+'.'+(loai.length?' Theo loại: '+loai.join(', ')+(tu?', '+tu+' file tên chưa theo mẫu':'')+'.':'')
      +' Em chỉ đếm file của bạn. File của người khác thì hỏi “tên giấy tờ ở đâu”, bạn có quyền thì em chỉ chỗ.',nguon:'danh sách file của bạn trên Drive',tai:[]}},
  moi(t,now){const B=HM.bv,ds=B.tep(t).slice().sort((a,b)=>(b.tu||0)-(a.tu||0));
    if(!ds.length)return{tl:'Công ty chưa thấy file nào của bạn trên Drive.',nguon:'danh sách file của bạn',tai:[]};
    const f=ds[0];return{tl:'File mới nhất của bạn là “'+f.ten+'”'+(f.tu?', sửa '+HM.truoc(f.tu,now):'')+', nằm ở '+HM.hoiHe.o(f)+' trên Drive của bạn. Bấm Mở để xem.',
      nguon:'danh sách file của bạn trên Drive',tai:ds.slice(0,3)}},
  cho(t){const ds=HM.bv.tep(t).filter(f=>f.o==='cho'),sep=t.duyet?' File người khác gửi bạn duyệt nằm ở màn Duyệt.':'';
    return{tl:(ds.length?'Bạn có '+ds.length+' file ở thư mục Chờ duyệt'+(ds.length>5?', dưới đây là 5 file đầu':'')+'.':'Bạn không có file nào ở thư mục Chờ duyệt.')+sep,
      nguon:'danh sách file của bạn trên Drive',tai:ds.slice(0,5)}},
  viec(t){const B=HM.bv,v=B.viec(t),ten=v.dsCho.concat(v.dsLam).slice(0,3).map(B.tenViec);
    return{tl:(v.mo||v.xong?'Bạn có '+v.cho+' việc đang chờ, trợ lý đang làm '+v.lam+' việc, đã xong '+v.xong+' việc.':'Bạn chưa có việc nào được giao.')
      +(ten.length?' Việc đang mở: '+ten.join('; ')+'.':'')+' Bấm nút Việc của tôi để xem từng việc.',nguon:'việc của bạn trên máy này',tai:[]}},
  kn:()=>({tl:'Kỹ năng và kiến thức của trợ lý nằm ở màn Kỹ năng. Bấm ô Hỏi trợ lý rồi chọn “Kỹ năng của trợ lý”, hay bấm nút Thêm, chọn Kỹ năng.'
    +' Ở đó có kỹ năng của công ty, theo việc của bạn và của riêng bạn.',nguon:'cách làm của công ty',tai:[]}),
  /* cách dùng: mục Hướng dẫn trùng nhiều chữ nhất với câu hỏi, chỉ mục bàn này được thấy (cùng luật với man/huong-dan.js) */
  cach(t,now,q){const B=HM.bv,BO=' cach dung lam sao the nao huong dan man nao toi cua minh thi gi la o de cho voi va ra ',
      tu=B.kd(q).split(' ').filter(w=>w.length>1&&BO.indexOf(' '+w+' ')<0),
      an=m=>!!m.vai&&(m.vai==='quan-ly'?!((HM.gv&&HM.gv.ds(t))||{}).cao_nhat:(m.vai==='sep')!==!!t.duyet),
      ds=(HM.hdMuc||[]).filter(m=>!an(m)).map(m=>{const c=' '+B.kd(m.ten+' '+(m.mo_ta||''))+' ';return{m,d:tu.filter(w=>c.indexOf(' '+w)>=0).length}}).filter(x=>x.d).sort((a,b)=>b.d-a.d);
    if(!ds.length)return{tl:'Bấm nút Hướng dẫn ở góc trên bên phải: mỗi việc có một mục ngắn, kèm ảnh.',nguon:'màn Hướng dẫn',tai:[]};
    const m=ds[0].m,buoc=HM.hoiHe.buoc(m.html);
    return{tl:(buoc.length?'Làm theo '+buoc.length+' bước dưới đây.':m.mo_ta||'')+' Xem đủ ở mục “'+m.ten+'” trong màn Hướng dẫn (nút Hướng dẫn ở góc trên bên phải).',
      nguon:'màn Hướng dẫn',tai:[],buoc}},
  /* B131: các bước đánh số của một bài Hướng dẫn (danh sách số đầu tiên build.py dựng từ "1. ..."), chữ thường, tối đa 8 bước */
  buoc(html){const ol=/<ol[^>]*>([\s\S]*?)<\/ol>/.exec(String(html||''));if(!ol)return[];
    const r=[],re=/<li[^>]*>([\s\S]*?)<\/li>/g;let x;
    while((x=re.exec(ol[1]))&&r.length<8){const s=x[1].replace(/<[^>]+>/g,'').replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/&quot;/g,'"').replace(/&#39;/g,"'").replace(/&amp;/g,'&').replace(/\s+/g,' ').trim();if(s)r.push(s)}
    return r}
};
