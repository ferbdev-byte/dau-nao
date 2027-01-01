/* ================= ban-viec/api.js: chỗ duy nhất của trang Bàn Việc gọi Bàn Việc trên máy này (B45) =================
   Cùng hợp đồng với host-moi/api.js: HM.api.trang(), nghe(f), mat(), lam(...), doc(...). Hỏi /api/state 5 giây một lần, báo cho mọi màn đang nghe.
   Lệnh chỉ gửi tới các cổng kể trong CONG (trang không gọi được địa chỉ tự do); trả {ok, ...} hay {loi}, không ném lỗi. Màn không tự gọi fetch.
   Ngoài CONG chỉ có một cổng viết sẵn: up-drive (HM.api.up), nhận file người dùng tự chọn. */
HM.api=(()=>{
  let S=null,lan=0,mat=false,hen=0,truoc=null,nhip=5000,gui=0;const nghe=new Set();
  /* cổng ghi (POST) và cổng đọc (GET) mà trang được gọi; cổng khác bị từ chối ngay ở trang */
  const CONG=['dang-nhap','doi-mat-khau','dang-xuat','dung','cap-nhat','da-hieu','lo-drive','mo-drive','claude','ho-so','gop-y','mo','duyet',
    'ke-toan/giai-trinh','ke-toan/so','an-giang/sua','ky-nang','ky-nang-them','chon-ky-nang','phan-hoi','mo-thung-rac','gui-duyet','sep-day','giao-viec','xin-tai-lieu','keo-ngay','video-dau','tro-ly-zalo'];
  const LAI=['da-hieu','lo-drive','mo-drive','claude','ho-so','mo','mo-thung-rac'];      /* B53: cổng được tự thử lại khi máy chưa trả lời */
  const DOC=['ke-toan','ke-toan/huong-dan','an-giang'];
  const TINH={'an-giang':'/an-giang.json'};      /* danh sách xã là tệp đặt sẵn cạnh trang, không phải cổng /api */
  const bao=()=>nghe.forEach(f=>{try{f(S)}catch(e){HM.baoLoi(e,'màn đang mở')}});
  async function hoi(){
    /* B60: kể bao lâu rồi không ai thao tác và có gì đang dở không, để Bàn Việc trên máy biết lúc nào tự cập nhật được */
    const dau=HM.ranh?{'X-Ranh':String(HM.ranh())}:{};if(HM.dangBan&&HM.dangBan())dau['X-Ban']='1';
    try{const r=await fetch('/api/state',{cache:'no-store',headers:dau});if(!r.ok)throw new Error('mã '+r.status);
      const s=await r.json(),t=s.tram||{},k={khoa:!!(t.khoa&&t.khoa.can),ban:t.phien_ban};
      if(truoc&&(truoc.khoa!==k.khoa||truoc.ban!==k.ban)){location.reload();return}      /* vừa khoá, vừa mở khoá hay vừa lên bản mới: tải lại cùng trang */
      truoc=k;S=s;lan=0;mat=false;bao()}
    catch(e){if(++lan>=2&&!mat){mat=true;bao()}}
    clearTimeout(hen);hen=setTimeout(hoi,nhip);
  }
  const A={
    chay:hoi,
    trang:()=>S,                          /* /api/state mới nhất (null khi chưa có) */
    ban:()=>(S&&S.tram)||{},              /* phần của bàn này */
    mat:()=>mat,                          /* Bàn Việc trên máy này không trả lời hai lượt liền */
    nghe(f){nghe.add(f);if(S)try{f(S)}catch(e){HM.baoLoi(e,'màn đang mở')}return()=>nghe.delete(f)},
    hoiNgay(){clearTimeout(hen);return hoi()},
    nhip(ms){nhip=ms},
    dangGui:()=>gui,                      /* B60: số lệnh, lượt bỏ file đang chờ máy trả lời */                    /* B53: màn Chuẩn bị máy hỏi dày hơn để bước vừa làm xong sáng ngay; màn khác 5 giây */
    /* Bàn Việc trên máy còn sống không (/api/ping, mở cả lúc đang thay bản mới); JSON hay null */
    async song(){try{return await(await fetch('/api/ping',{cache:'no-store'})).json()}catch(e){return null}},
    /* gửi một lệnh: cong là tên cổng trong CONG, than là thân JSON. Xong thì hỏi lại trạng thái để màn vẽ theo trạng thái mới. */
    async lam(cong,than,lai,yen){      /* yen: không hỏi lại trạng thái sau lệnh (B78: thả 1.000 kỹ năng là 1.000 lệnh liền nhau) */
      if(CONG.indexOf(cong)<0)return{loi:'Cổng không được phép.'};
      gui++;try{const r=await fetch('/api/'+cong,{method:'POST',headers:{'Content-Type':'application/json','X-Tram':'1'},body:JSON.stringify(than||{})});
        const j=await r.json().catch(()=>({loi:'Bàn Việc trả lời không đọc được. Thử lại sau vài giây.'}));
        if(j&&j.khoa){if(!(S&&S.tram&&S.tram.khoa&&S.tram.khoa.can))location.reload();return j}      /* B263: đang ở màn khoá rồi thì không tải lại (tải lại mãi = chớp) */
        if(!yen)await A.hoiNgay();return j||{loi:'Chưa làm được. Thử lại sau vài giây.'}}
      /* B53: Bàn Việc trên máy chưa trả lời: báo dịu (mang: không phải lỗi của người dùng). Chỉ lệnh làm hai lần cũng không sao (LAI) mới tự thử lại
         một lần sau 2 giây rưỡi: lệnh có thể đã tới nơi mà câu trả lời rơi mất, gửi lại góp ý hay đổi mật khẩu là làm hai lần. */
      catch(e){if(!lai&&LAI.indexOf(cong)>=0){await new Promise(x=>setTimeout(x,2500));return A.lam(cong,than,true,yen)}
        return{mang:true,loi:'Bàn Việc trên máy này chưa trả lời. '+(lai?'Em đã thử lại một lần; chờ':'Chờ')+' vài giây rồi bấm lại giúp em.'}}
      finally{gui--}},
    /* B73: cổng tin nhắn của Bàn Việc trên máy này. Màn Tin nhắn hỏi 3 giây một lần nên không kéo theo lượt hỏi lại trạng thái như lam(). {ok, ds, cho, hong} hay {loi}, không ném lỗi. */
    async tin(loai,d){
      try{const r=await fetch('/api/tin-nhan',{method:'POST',headers:{'Content-Type':'application/json','X-Tram':'1'},body:JSON.stringify({loai,d:d||{}})});
        const j=await r.json().catch(()=>null);if(j&&j.khoa){location.reload();return j}
        return j&&(j.ok||j.loi)?j:{loi:'Bàn Việc trả lời không đọc được. Thử lại sau vài giây.'}}
      catch(e){return{mang:true,loi:'Bàn Việc trên máy này chưa trả lời. Chờ vài giây rồi gửi lại giúp em.'}}},
    /* B50: đưa một file người dùng vừa tự chọn hay kéo thả vào thư mục Drive của họ trên máy này. Trang không biết đường dẫn trên máy nên thân
       là chính file đó, tên ở X-Ten. tien(p) nhận phần đã gửi 0..1 (XMLHttpRequest vì fetch không báo tiến trình gửi).
       Trả {ok, ten, tt: 'dang'|'xong'} hay {loi}, không ném lỗi. Máy chưa có cổng này (mã khác 200) thì là {loi}: không bao giờ giả vờ đã xong.
       B59: duyet đúng (người dùng chọn "Bỏ vào và gửi duyệt luôn") thì máy đặt file vào thẳng ngăn Chờ duyệt. */
    up(tep,tien,duyet){const HONG={loi:'Chưa đưa được file vào Drive. Bấm "Mở Drive của tôi" rồi kéo file vào đó.'};
      gui++;return new Promise(x0=>{const xong=j=>{gui--;x0(j)},x=new XMLHttpRequest();x.open('POST','/api/up-drive');
        x.setRequestHeader('X-Tram','1');x.setRequestHeader('X-Ten',encodeURIComponent(tep.name));x.setRequestHeader('Content-Type','application/octet-stream');if(duyet)x.setRequestHeader('X-Gui-Duyet','1');
        x.upload.onprogress=e=>{if(tien&&e.lengthComputable)tien(e.loaded/e.total)};
        x.onload=()=>{let j=null;try{j=JSON.parse(x.responseText)}catch(e){}
          if(j&&j.khoa){location.reload();return xong(j)}
          A.hoiNgay();xong(x.status===200&&j&&(j.ok||j.loi)?j:HONG)};
        x.onerror=x.onabort=()=>xong(HONG);x.send(tep)})},
    /* hỏi một cổng đọc (GET) kể trong DOC, kèm ?ma= nếu có; trả JSON hay null (không gọi được, không có quyền) */
    async doc(cong,ma){if(DOC.indexOf(cong)<0)return null;
      try{const r=await fetch(TINH[cong]||'/api/'+cong+(ma!=null?'?ma='+encodeURIComponent(ma):''),TINH[cong]?{}:{cache:'no-store'});return r.ok?await r.json():null}catch(e){return null}}
  };
  return A;
})();
