/* ================= ban-viec/api.js: chỗ duy nhất của trang Bàn Việc gọi Bàn Việc trên máy này (B45) =================
   Cùng hợp đồng với host-moi/api.js: HM.api.trang(), nghe(f), mat(), lam(...), doc(...). Hỏi /api/state 5 giây một lần, báo cho mọi màn đang nghe.
   Lệnh chỉ gửi tới các cổng kể trong CONG (trang không gọi được địa chỉ tự do); trả {ok, ...} hay {loi}, không ném lỗi. Màn không tự gọi fetch. */
HM.api=(()=>{
  let S=null,lan=0,mat=false,hen=0,truoc=null;const nghe=new Set();
  /* cổng ghi (POST) và cổng đọc (GET) mà trang được gọi; cổng khác bị từ chối ngay ở trang */
  const CONG=['dang-nhap','doi-mat-khau','dang-xuat','dung','cap-nhat','da-hieu','lo-drive','claude','ho-so','xin','lay-lai','gop-y','mo','duyet','lay-chung',
    'ke-toan/giai-trinh','ke-toan/so','an-giang/sua','ky-nang','ky-nang-them'];
  const DOC=['tra','tra-chung','ke-toan','ke-toan/huong-dan','thu-muc-chung','an-giang'];
  const TINH={'an-giang':'/an-giang.json'};      /* danh sách xã là tệp đặt sẵn cạnh trang, không phải cổng /api */
  const bao=()=>nghe.forEach(f=>{try{f(S)}catch(e){HM.baoLoi(e,'màn đang mở')}});
  async function hoi(){
    try{const r=await fetch('/api/state',{cache:'no-store'});if(!r.ok)throw new Error('mã '+r.status);
      const s=await r.json(),t=s.tram||{},k={khoa:!!(t.khoa&&t.khoa.can),ban:t.phien_ban};
      if(truoc&&(truoc.khoa!==k.khoa||truoc.ban!==k.ban)){location.reload();return}      /* vừa khoá, vừa mở khoá hay vừa lên bản mới: tải lại cùng trang */
      truoc=k;S=s;lan=0;mat=false;bao()}
    catch(e){if(++lan>=2&&!mat){mat=true;bao()}}
    clearTimeout(hen);hen=setTimeout(hoi,5000);
  }
  const A={
    chay:hoi,
    trang:()=>S,                          /* /api/state mới nhất (null khi chưa có) */
    ban:()=>(S&&S.tram)||{},              /* phần của bàn này */
    mat:()=>mat,                          /* Bàn Việc trên máy này không trả lời hai lượt liền */
    nghe(f){nghe.add(f);if(S)try{f(S)}catch(e){HM.baoLoi(e,'màn đang mở')}return()=>nghe.delete(f)},
    hoiNgay(){clearTimeout(hen);return hoi()},
    /* Bàn Việc trên máy còn sống không (/api/ping, mở cả lúc đang thay bản mới); JSON hay null */
    async song(){try{return await(await fetch('/api/ping',{cache:'no-store'})).json()}catch(e){return null}},
    /* gửi một lệnh: cong là tên cổng trong CONG, than là thân JSON. Xong thì hỏi lại trạng thái để màn vẽ theo trạng thái mới. */
    async lam(cong,than){
      if(CONG.indexOf(cong)<0)return{loi:'Cổng không được phép.'};
      try{const r=await fetch('/api/'+cong,{method:'POST',headers:{'Content-Type':'application/json','X-Tram':'1'},body:JSON.stringify(than||{})});
        const j=await r.json().catch(()=>({loi:'Bàn Việc trả lời không đọc được. Thử lại sau vài giây.'}));
        if(j&&j.khoa){location.reload();return j}
        await A.hoiNgay();return j||{loi:'Chưa làm được. Thử lại sau vài giây.'}}
      catch(e){return{loi:'Không gọi được Bàn Việc trên máy này. Thử lại sau vài giây.'}}},
    /* hỏi một cổng đọc (GET) kể trong DOC, kèm ?ma= nếu có; trả JSON hay null (không gọi được, không có quyền) */
    async doc(cong,ma){if(DOC.indexOf(cong)<0)return null;
      try{const r=await fetch(TINH[cong]||'/api/'+cong+(ma!=null?'?ma='+encodeURIComponent(ma):''),TINH[cong]?{}:{cache:'no-store'});return r.ok?await r.json():null}catch(e){return null}}
  };
  return A;
})();
