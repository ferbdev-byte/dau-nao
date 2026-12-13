/* ================= host-moi/api.js: chỗ duy nhất của app Host mới gọi máy chủ =================
   Hỏi /api/state mỗi 2 giây (6 giây khi trang bị ẩn), gom sự kiện qua các lượt (mỗi lượt máy chủ chỉ gửi sự kiện mới sau ?since=),
   báo cho mọi màn đang nghe. Lệnh gửi qua POST /api/act cùng khuôn với trang cũ (X-DauNao). Màn không tự gọi fetch. */
HM.api=(()=>{
  let S=null,since=0,lan=0,mat=false,hen=0,dong=null;const ev=[],nghe=new Set(),ngheT=new Set();
  const bao=()=>nghe.forEach(f=>{try{f(S)}catch(e){HM.baoLoi(e,'màn đang mở')}});
  async function hoi(){
    try{const mp=HM.moPhong&&HM.moPhong.bat,r=mp?null:await fetch('/api/state?since='+since,{cache:'no-store'});if(r&&!r.ok)throw new Error('máy chủ trả mã '+r.status);
      const s=mp?HM.moPhong.trang(since):await r.json(),dau=!S;     /* bản mô phỏng (man/mo-phong.js): không hỏi máy chủ */
      (s.events||[]).forEach(e=>{if(e.id>since){since=e.id;ev.push(e)}});if(ev.length>300)ev.splice(0,ev.length-300);
      if(dau)since=Math.max(since,s.last_event||0);
      S=s;lan=0;mat=false;bao()}
    catch(e){if(++lan>=3&&!mat){mat=true;bao()}}
    clearTimeout(hen);hen=setTimeout(hoi,document.hidden?6000:2000);
  }
  const A={
    chay:hoi,
    trang:()=>S,                 /* trạng thái mới nhất từ /api/state (null khi chưa có) */
    suKien:()=>ev,               /* sự kiện gom từ lúc mở trang, cũ trước mới sau, tối đa 300 */
    mat:()=>mat,                 /* mất kết nối sau 3 lượt hỏi hỏng liền */
    nghe(f){nghe.add(f);if(S)try{f(S)}catch(e){HM.baoLoi(e,'màn đang mở')}return()=>nghe.delete(f)},   /* trả hàm bỏ nghe; gọi trong unmount */
    hoiNgay(){clearTimeout(hen);return hoi()},
    /* trạm tương tác (B45): {loai:'tram-gui'|'host-gui', ban, viec, nhan, luc}. Nguồn là dòng sự kiện GET /api/su-kien-tram của máy chủ (SSE);
       bản mô phỏng tự gọi baoTram. Sự kiện là dữ liệu từ ngoài: dòng không đúng khuôn thì bỏ, màn chỉ được vẽ, không làm theo.
       shortcut: máy chủ chưa có cổng này (hay trả mã khác 200) thì trình duyệt thôi hẳn cho tới lần tải trang sau; cần nối lại thì mở lại ở hoi().
       Trình duyệt không cửa sổ (chữ Headless trong tên trình duyệt) không nối: dòng sự kiện là một yêu cầu mạng không bao giờ xong, nên đồng hồ ảo
       (--virtual-time-budget, --dump-dom) của nó đứng mãi và trang không bao giờ in ra. Không ai ngồi xem thì cũng không cần hình động. */
    baoTram(e){if(!e||typeof e.ban!=='string'||(e.loai!=='tram-gui'&&e.loai!=='host-gui'))return;ngheT.forEach(f=>{try{f(e)}catch(x){HM.baoLoi(x,'màn đang mở')}})},
    ngheTram(f){ngheT.add(f);
      if(!dong&&window.EventSource&&!/Headless/.test(navigator.userAgent)&&!(HM.moPhong&&HM.moPhong.bat)){dong=new EventSource('/api/su-kien-tram');dong.onmessage=m=>{try{A.baoTram(JSON.parse(m.data))}catch(x){}}}
      return()=>ngheT.delete(f)},
    /* gửi lệnh: body như /api/act của máy chủ ({do:'...', ...}); trả {msg} hay {error}, không ném lỗi.
       im=true: không hỏi lại trạng thái sau lệnh (lệnh gửi liên tục, như ô đăng nhập Facebook mỗi giây một hình) */
    async lam(body,im){if(HM.moPhong&&HM.moPhong.bat){const j=HM.moPhong.lam(body);if(!im)await A.hoiNgay();return j}
      try{const r=await fetch('/api/act',{method:'POST',headers:{'Content-Type':'application/json','X-DauNao':'1'},body:JSON.stringify(body)});
        const j=await r.json().catch(()=>({error:'Máy chủ trả lời không đọc được (mã '+r.status+').'}));if(!im)await A.hoiNgay();return j}   /* chờ trạng thái mới: nút bật lại theo trạng thái mới */
      catch(e){return{error:'Không gọi được máy chủ.'}}},
    /* tải kỹ năng chung lên: POST /api/skill, thân {ten, files:[{path, text}]} như trang cũ; trả {msg, ten} hay {error}, không ném lỗi; chế độ mô phỏng không gửi */
    async taiKyNang(body){if(HM.moPhong&&HM.moPhong.bat)return{error:'Tải kỹ năng lên chỉ có ở bản trực tiếp trên máy host.'};
      try{const r=await fetch('/api/skill',{method:'POST',headers:{'Content-Type':'application/json','X-DauNao':'1'},body:JSON.stringify(body)});
        const j=await r.json().catch(()=>({error:'Máy chủ trả lời không đọc được (mã '+r.status+').'}));A.hoiNgay();return j}
      catch(e){return{error:'Không gọi được máy chủ.'}}},
    /* B85: số đo của màn Sức khoẻ, GET /api/suc-khoe (cần vào được trang điều hành); trả JSON hay {error}, không ném lỗi; mô phỏng không gửi */
    async sucKhoe(){if(HM.moPhong&&HM.moPhong.bat)return{error:'Bản mô phỏng: màn Sức khoẻ chỉ có số đo thật ở chế độ trực tiếp, không gửi gì tới máy chủ.'};
      try{const r=await fetch('/api/suc-khoe',{cache:'no-store'});
        return r.ok?await r.json().catch(()=>({error:'Máy chủ trả lời không đọc được.'})):{error:r.status===401?'Phiên đăng nhập đã hết. Tải lại trang để đăng nhập.':'Máy chủ không trả số đo (mã '+r.status+').'}}
      catch(e){return{error:'Không gọi được máy chủ.'}}},
    /* hỏi đáp và AI tài liệu (B38-3A): chỉ hai cổng POST này, trả JSON hay {error}, không ném lỗi; máy chủ xét quyền ở mỗi lần gọi */
    async goi(url,body){if(url!=='/api/ask'&&url!=='/api/tai-lieu')return{error:'Cổng không được phép.'};
      if(HM.moPhong&&HM.moPhong.bat)return{error:'Bản mô phỏng: hỏi đáp và AI tài liệu chỉ có ở chế độ trực tiếp, không gửi gì tới máy chủ.'};
      try{const r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json','X-DauNao':'1'},body:JSON.stringify(body)});
        return await r.json().catch(()=>({error:'Máy chủ trả lời không đọc được (mã '+r.status+').'}))}catch(e){return{error:'Không gọi được máy chủ.'}}}
  };
  return A;
})();
