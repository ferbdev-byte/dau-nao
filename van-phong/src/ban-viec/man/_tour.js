/* ================= man/_tour.js: hướng dẫn từng bước khi mở một màn lần đầu (B131) =================
   Mỗi màn 3-5 bước, mỗi bước chỉ vào đúng chỗ trên màn (viền sáng quanh nút) và nói bằng lời thường, có ví dụ. Có nút Bỏ qua, Quay lại, Tiếp;
   "Không tự mở hướng dẫn nữa" tắt cho mọi màn. Nút ? cạnh tên màn (#hm-tour, vo.html) mở lại bất cứ lúc nào.
   Bước nào không thấy chỗ chỉ (màn đang trống, nút chưa hiện) thì bỏ qua bước đó. Nhớ theo máy này: bv-tour-<màn>, bv-tour-tat.
   Hộp không chặn trang (dialog.show): người dùng vẫn bấm được vào nút đang được chỉ. */
HM.TOUR={
  viec:[['#v-can','Ô này là việc bạn cần làm ngay. Ví dụ: “Nhận việc soạn báo giá cho anh Bình”. Bấm nút trên dòng đó để làm.'],
    ['#v-tab','Hàng này chia việc theo nhóm: cần làm, người khác giao, đã xong. Bấm một nhóm để xem.'],
    ['#v-than','Mỗi dòng là một việc. Làm xong thì bấm Đã làm xong, việc chuyển sang nhóm đã xong.']],
  'tai-lieu-cua-toi':[['#td-tom','Dòng này cho biết công ty đã nhận bao nhiêu file của bạn.'],
    ['#td-q','Gõ tên file để tìm. Ví dụ gõ “tuan phat” là ra mọi file của khách Tuấn Phát. Gõ không dấu cũng được.'],
    ['#td-loc','Bấm một loại giấy tờ để chỉ xem loại đó, ví dụ Hợp đồng. Bấm lại để bỏ lọc.'],
    ['#td-ds','Đây là các file của bạn. Bấm Mở để xem file trên Drive.']],
  'xin-tai-lieu':[['#xm-q','Gõ tên tài liệu hay tên người để lọc. Ví dụ “hợp đồng”.'],
    ['#hm-man-noi .bv-ds','Mỗi dòng là một lần xin xem: ai xin, xin tài liệu gì, đang chờ hay đã đồng ý.'],
    ['','Muốn xem tài liệu của bàn khác: về trang chính, gõ tên vào ô Tìm tài liệu, bấm Xin xem. Người giữ đồng ý là bạn mở được.']],
  duyet:[['#d-ds','Đây là các file chờ bạn duyệt, xếp theo ngày. Ví dụ: “Báo giá Thép An Bình” của chị NhanvienD.'],
    ['#d-ds .dna-nut','Bấm để xem trước, rồi bấm Duyệt hay Trả lại. Trả lại thì ghi một dòng lý do để người gửi sửa.'],
    ['#d-loat','Nhiều file giống nhau thì chọn nhiều file rồi duyệt một lần ở đây.']],
  'ky-nang':[['#kn-video','Lần đầu thì bấm Xem video hướng dẫn. Vài phút là hiểu trợ lý làm được gì.'],
    ['#kn-tim','Gõ tên việc để tìm kỹ năng. Ví dụ “báo giá”.'],
    ['#hm-man-noi .dna-the','Mỗi thẻ là một kỹ năng: trợ lý làm việc đó theo cách của công ty. Bấm vào để xem hay sửa lời dặn.']],
  'tin-nhan':[['#tn-ds','Bên này là người và cuộc trò chuyện. Bấm tên một người để nhắn.'],
    ['#tn-o','Gõ tin vào ô này. Ví dụ “Chị NhanvienD ơi, báo giá Tuấn Phát em gửi rồi nhé”.'],
    ['#tn-gui','Bấm Gửi. Chưa gửi được thì tin hiện chữ đỏ; bạn gõ lại rồi gửi.']],
  giao:[['#g-chu','Gõ việc cần giao như nhắn tin. Ví dụ “soạn hợp đồng Tuấn Phát, hạn 15/12”.'],
    ['#g-ng','Chọn người nhận việc.'],
    ['#g-than .hm-nut-chinh','Bấm nút này để giao. Người nhận thấy việc ngay trên Bàn Việc của họ.'],
    ['#g-ds','Việc đã giao hiện ở đây, kèm chữ cho biết: chờ nhận, đang làm hay đã xong.']],
  'quan-ly':[['#ql-can','Mục này là việc cần bạn quyết, ví dụ việc trễ hạn. Bấm một dòng để xử lý.'],
    ['#ql-tim','Gõ tên việc, khách hay người để tìm nhanh. Ví dụ “Tuấn Phát”.'],
    ['#ql-bang','Bảng mọi việc đang chạy: ai làm, hạn ngày nào.']],
  'so-sach':[['#ss-cho','Các khoản tiền chờ bạn xem. Bấm một khoản để xem chi tiết.'],
    ['#ss-xong','Các khoản đã xử lý xong nằm ở đây.']],
  'an-giang':[['#ag-tim','Gõ tên để tìm, gõ không dấu cũng được. Ví dụ “nguyen van a”.'],
    ['#ag-ds','Kết quả hiện ở đây. Bấm một dòng để xem chi tiết.'],
    ['#ag-them','Bấm đây để thêm mới.']],
  'may-nay':[['#mn-noi','Dòng này cho biết máy đang nối với công ty hay chưa.'],
    ['#mn-cai','Phần cài đặt của máy. Thường bạn không phải đổi gì.']],
  'huong-dan':[['#hd-o','Gõ việc bạn muốn làm. Ví dụ “bỏ file” hay “tìm hợp đồng”.'],
    ['#hd-ml','Mục lục các bài, xếp theo việc. Bấm một bài để đọc.'],
    ['#hd-giup','Đọc xong, bấm Có hay Chưa để báo bài có giúp được bạn không.']]
};
const TU_CUOI=['#hm-tour','Quên cách dùng thì bấm nút dấu hỏi này để xem lại các bước.'];
HM.tour={
  co:ten=>!!HM.TOUR[ten],
  /* chỗ được chỉ: phải có trên trang và đang hiện; '' là bước nói chung (hộp nằm giữa màn) */
  cho:s=>{if(!s)return document.body;const e=document.querySelector(s);return e&&!e.closest('[hidden]')&&e.getClientRects().length?e:null},
  /* các bước còn chỗ chỉ của màn, cộng bước cuối chỉ nút ?; ít hơn hai bước thật thì không mở */
  buoc(ten){const ds=(HM.TOUR[ten]||[]).filter(b=>HM.tour.cho(b[0]));return ds.length?ds.concat([TU_CUOI]):[]},
  /* lần đầu mở màn: tự mở sau khi màn vẽ xong, nếu người dùng chưa tắt và không có hộp nào đang mở */
  tu(ten){const cu=document.querySelector('.bv-tour');if(cu&&cu.dong)cu.dong();
    if(!HM.tour.co(ten)||HM.nho.doc('bv-tour-tat')==='1'||HM.nho.doc('bv-tour-'+ten)==='1')return;
    setTimeout(()=>{if(HM.dh.hien()===ten&&!document.querySelector('dialog[open]'))HM.tour.mo(ten,false)},700)},
  mo(ten,lai){const ds=HM.tour.buoc(ten);if(!ds.length){HM.bao('Màn này chưa có hướng dẫn từng bước. Bấm nút Hướng dẫn ở góc trên bên phải.');return}
    const cu=document.querySelector('.bv-tour');if(cu&&cu.dong)cu.dong();
    /* div role=dialog, không phải <dialog>: các màn tạm ngưng phím tắt khi có dialog[open], hộp này không được chặn màn */
    const d=document.createElement('div');let i=0,chi=null;d.className='bv-tour dna';d.setAttribute('role','dialog');d.setAttribute('aria-label','Hướng dẫn từng bước');
    const bo=()=>{if(chi)chi.classList.remove('bv-tour-chi');chi=null};
    /* toạ độ tính theo khung nhìn thật rồi chia mức "Chữ to hơn" (#bv phóng 1,15 lần); đổi cỡ cửa sổ thì đặt lại */
    const dat=()=>{if(!d.isConnected)return;const z=HM.$('bv').classList.contains('chu-to')?1.15:1,o=d.getBoundingClientRect(),w=o.width,h=o.height,
        r=chi&&chi!==document.body?chi.getBoundingClientRect():null;
      let x=(innerWidth-w)/2,y=(innerHeight-h)/2;
      if(r){x=Math.min(Math.max(16,r.left),innerWidth-w-16);y=innerHeight-r.bottom>h+24?r.bottom+12:Math.max(16,r.top-h-12)}
      d.style.left=Math.round(Math.max(0,x)/z)+'px';d.style.top=Math.round(Math.max(0,Math.min(y,innerHeight-h))/z)+'px'};
    addEventListener('resize',dat);
    const ve=()=>{const vao=lai||d.contains(document.activeElement);bo();const b=ds[i],e=HM.tour.cho(b[0]);if(e&&e!==document.body){chi=e;e.classList.add('bv-tour-chi');e.scrollIntoView({block:'center',behavior:'instant'})}
      d.innerHTML='<p class="bv-tour-so">Bước '+(i+1)+' trong '+ds.length+'</p><p class="bv-tour-chu">'+HM.esc(b[1])+'</p><div class="bv-hang">'
        +'<button type="button" class="dna-nut" value="bo">Bỏ qua</button>'+(i?'<button type="button" class="dna-nut" value="lui">Quay lại</button>':'')
        +'<button type="button" class="dna-nut hm-nut-chinh" value="tiep">'+(i===ds.length-1?'Xong':'Tiếp')+'</button></div>'
        +(lai?'':'<button type="button" class="dna-nut bv-tour-tat" value="tat">Không tự mở hướng dẫn nữa</button>');
      /* tự mở thì không giành bàn phím: người dùng đang bấm phím trên màn (lên xuống, Esc) vẫn điều khiển màn */
      requestAnimationFrame(dat);const n=d.querySelector('[value=tiep]');if(n&&vao)n.focus()};
    const dong=d.dong=()=>{bo();HM.nho.ghi('bv-tour-'+ten,'1');removeEventListener('resize',dat);d.remove()};
    d.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;
      if(b.value==='tiep'){if(i<ds.length-1){i++;ve()}else dong()}else if(b.value==='lui'){i=Math.max(0,i-1);ve()}
      else if(b.value==='tat'){HM.nho.ghi('bv-tour-tat','1');dong();HM.bao('Đã tắt. Cần xem lại thì bấm nút dấu hỏi cạnh tên màn.')}else dong()});
    d.addEventListener('keydown',e=>{if(e.key==='Escape'){e.preventDefault();dong()}});
    HM.$('bv').appendChild(d);ve()}
};
