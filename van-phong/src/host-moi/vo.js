/* ================= host-moi/vo.js: vỏ app Host mới (B38-3) =================
   Không có thanh bên: bản đồ công ty là màn chính (đăng ký với goc:true), mọi màn khác mở thành khung phủ phóng ra từ chỗ vừa bấm.
   Địa chỉ: #/ là bản đồ, #/man/<ten> hay #/man/<ten>/<tham> là một màn. Thanh trên: tên công ty, ô tìm (Ctrl K hay /), chuông Cần để ý,
   giờ, tài khoản. Bảng lệnh liệt kê mọi màn đã đăng ký và lệnh màn tự khai. Lỗi một màn hiện trong vỏ, không làm hỏng màn khác. */
HM.dangKy=o=>{if(!o||!/^[a-z][a-z0-9-]{1,30}$/.test(o.ten||'')||typeof o.mount!=='function')throw new Error('màn đăng ký sai khuôn: '+(o&&o.ten));HM.man[o.ten]=o};
const VO={dang:null,goc:null,diem:null};
HM.dh={
  mo:(ten,tham)=>{location.hash=ten==='ban-do'||!ten?'#/':'#/man/'+ten+(tham!=null&&tham!==''?'/'+encodeURIComponent(tham):'')},
  ve:()=>{location.hash='#/'},
  hien:()=>VO.dang?VO.dang.ten:'ban-do'
};
/* khung phủ mở ra từ chỗ vừa bấm: nhớ toạ độ con trỏ (bàn phím thì từ giữa màn) */
addEventListener('pointerdown',e=>{VO.diem=[e.clientX,e.clientY]},true);
addEventListener('keydown',()=>{VO.diem=null},true);
function voDong(){if(!VO.dang)return;const d=VO.dang;VO.dang=null;try{if(d.o.unmount)d.o.unmount()}catch(e){HM.baoLoi(e,d.o.nhan)}}
function voDinhTuyen(){
  const m=/^#\/man\/([a-z0-9-]+)(?:\/(.*))?$/.exec(location.hash),p=HM.$('hm-man'),noi=HM.$('hm-man-noi'),chinh=HM.$('hm-chinh');
  voDong();noi.innerHTML='';noi.__h=null;
  if(!m){p.hidden=true;document.documentElement.classList.remove('hm-co-man');chinh.inert=false;
    if(VO.goc&&VO.goc.tiep)try{VO.goc.tiep()}catch(e){HM.baoLoi(e,'bản đồ')}return}
  const o=HM.man[m[1]];let tham='';try{tham=m[2]?decodeURIComponent(m[2]):''}catch(e){}
  if(VO.goc&&VO.goc.dung)try{VO.goc.dung()}catch(e){}
  p.style.transformOrigin=VO.diem?VO.diem[0]+'px '+VO.diem[1]+'px':'50% 30%';
  p.hidden=false;p.classList.remove('vao');void p.offsetWidth;p.classList.add('vao');
  document.documentElement.classList.add('hm-co-man');chinh.inert=true;
  HM.$('hm-man-t').textContent=o?o.nhan:'Chưa có màn này';
  if(!o)noi.innerHTML=HM.ui.rong('Màn này chưa có trong app mới. Mở bảng lệnh (Ctrl K) để xem các màn đã có.');
  else try{o.mount(noi,HM.api,HM.dh,tham);VO.dang={ten:m[1],o}}catch(e){HM.baoLoi(e,o.nhan);noi.innerHTML=HM.ui.rong('Màn '+o.nhan+' gặp lỗi khi mở. Các màn khác vẫn dùng được.')}
  HM.$('hm-man-t').focus({preventScroll:true});
}
/* thanh trên: đổi theo trạng thái máy chủ, không hẹn giờ riêng (máy chủ trả lời mỗi 2 giây) */
function voThanhTren(s){
  const mat=HM.api.mat();HM.$('hm-mat').hidden=!mat;if(!s)return;
  if(s.org&&HM.$('hm-cty').textContent!==s.org){HM.$('hm-cty').textContent=s.org;document.title=s.org+' · Bản đồ công ty'}
  const W=s.watch||[],n=W.filter(w=>w.muc==='cao'||w.muc==='vua').length,cao=W.some(w=>w.muc==='cao'),b=HM.$('hm-chuong-so'),c=HM.$('hm-chuong');
  b.hidden=!n;b.textContent=n;c.classList.toggle('cao',cao);c.setAttribute('aria-label',n?n+' việc cần để ý':'Không có việc cần để ý');
  const d=new Date(),thu=['Chủ nhật','Thứ Hai','Thứ Ba','Thứ Tư','Thứ Năm','Thứ Sáu','Thứ Bảy'][d.getDay()];
  HM.$('hm-ngay').textContent=thu+' '+HM.ngay(d/1000);HM.$('hm-gio').textContent=HM.gio(d/1000);
}
/* ---- bảng lệnh: Ctrl K hay /; gõ để lọc (không cần dấu), mũi tên chọn, Enter chạy, Esc đóng ---- */
const voBo=s=>String(s).normalize('NFD').replace(/[̀-ͯ]/g,'').replace(/đ/g,'d').replace(/Đ/g,'D').toLowerCase();
let voMuc=[],voChon=0;
function voLenhMuc(){
  const ds=[{nhan:'Bản đồ công ty',phu:'Màn chính',chay:()=>HM.dh.ve()}],s=HM.api.trang();
  Object.values(HM.man).forEach(o=>{if(!o.goc&&!o.an)ds.push({nhan:o.nhan,phu:o.nhom||'Màn',tu:o.tu||'',chay:()=>HM.dh.mo(o.ten)});
    if(o.lenh&&s)try{(o.lenh(s,HM.api,HM.dh)||[]).forEach(l=>{if(l&&l.nhan&&typeof l.chay==='function')ds.push(l)})}catch(e){HM.baoLoi(e,o.nhan)}});
  return ds;
}
function voLoc(){const q=voBo(HM.$('hm-lenh-o').value).split(/\s+/).filter(Boolean);
  voMuc=voLenhMuc().filter(l=>{const t=voBo(l.nhan+' '+(l.phu||'')+' '+(l.tu||''));return q.every(w=>t.indexOf(w)>=0)}).slice(0,40);voChon=Math.min(voChon,Math.max(0,voMuc.length-1));voVeLenh()}
function voVeLenh(){HM.$('hm-lenh-ds').innerHTML=voMuc.length?voMuc.map((l,i)=>'<li role="option" id="hm-lenh-'+i+'" aria-selected="'+(i===voChon)+'" data-i="'+i+'"><b>'+HM.esc(l.nhan)+'</b>'+(l.phu?'<small>'+HM.esc(l.phu)+'</small>':'')+'</li>').join(''):'<li class="hm-rong" role="option" aria-disabled="true">Không tìm thấy. Thử từ khác.</li>';
  HM.$('hm-lenh-o').setAttribute('aria-activedescendant',voMuc.length?'hm-lenh-'+voChon:'');const c=HM.$('hm-lenh-'+voChon);if(c)c.scrollIntoView({block:'nearest'})}
function voMoLenh(){const d=HM.$('hm-lenh');if(d.open)return;HM.$('hm-lenh-o').value='';voChon=0;d.showModal();voLoc();HM.$('hm-lenh-o').focus()}
function voChay(i){const l=voMuc[i];if(!l)return;HM.$('hm-lenh').close();try{l.chay()}catch(e){HM.baoLoi(e,'bảng lệnh')}}
HM.chay=()=>{
  HM.$('hm-tim').addEventListener('click',voMoLenh);
  HM.$('hm-chuong').addEventListener('click',()=>HM.dh.mo('can-de-y'));
  HM.$('hm-lenh-o').addEventListener('input',()=>{voChon=0;voLoc()});
  HM.$('hm-lenh-o').addEventListener('keydown',e=>{if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();voChon=(voChon+(e.key==='ArrowDown'?1:-1)+voMuc.length)%Math.max(1,voMuc.length);voVeLenh()}else if(e.key==='Enter'){e.preventDefault();voChay(voChon)}});
  HM.$('hm-lenh-ds').addEventListener('click',e=>{const li=e.target.closest('[data-i]');if(li)voChay(+li.dataset.i)});
  HM.$('hm-lenh').addEventListener('click',e=>{if(e.target===HM.$('hm-lenh'))HM.$('hm-lenh').close()});      /* bấm ra ngoài hộp thì đóng */
  document.addEventListener('keydown',e=>{const go=/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)||e.target.isContentEditable;
    if((e.ctrlKey||e.metaKey)&&(e.key==='k'||e.key==='K')||e.key==='/'&&!go&&!e.ctrlKey&&!e.metaKey&&!e.altKey){e.preventDefault();voMoLenh();return}
    if(e.key==='Escape'&&!HM.$('hm-man').hidden&&!HM.$('hm-lenh').open&&!e.defaultPrevented){e.preventDefault();HM.dh.ve()}});
  HM.$('hm-man').addEventListener('click',e=>{if(e.target.closest('[data-hm-ve]')){e.preventDefault();HM.dh.ve()}});
  /* B100: trong cửa sổ app pywebview, link mở trang ngoài (target=_blank: Google, Render, Facebook...) đi qua cầu nối app/ThienKhu.pyw để mở bằng trình duyệt
     hệ thống; app chạy bằng Edge --app thì Edge tự mở cửa sổ mới, không cần cầu nối */
  document.addEventListener('click',e=>{const a=e.target.closest&&e.target.closest('a[target="_blank"][href]'),c=window.pywebview&&window.pywebview.api;
    if(!a||!c||typeof c.mo!=='function'||e.defaultPrevented||!/^https?:/.test(a.href))return;e.preventDefault();c.mo(a.href)});
  addEventListener('hashchange',voDinhTuyen);
  HM.api.nghe(voThanhTren);
  VO.goc=Object.values(HM.man).find(o=>o.goc)||null;
  if(VO.goc)try{VO.goc.mount(HM.$('hm-chinh'),HM.api,HM.dh,'')}catch(e){HM.baoLoi(e,VO.goc.nhan)}
  /* B106: mở app (không có địa chỉ màn) là vào màn Hôm nay; bản đồ vẫn ở nút về. Trang mở thẳng từ tệp (bài kiểm trình duyệt) giữ bản đồ */
  if(!location.hash&&location.protocol!=='file:'&&HM.man['hom-nay'])history.replaceState(null,'','#/man/hom-nay');
  voDinhTuyen();HM.api.chay();
};
