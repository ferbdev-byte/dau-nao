
/* ================= Sổ ai lấy tài liệu nào (B35): máy chủ ghi một dòng mỗi lần giao tài liệu cho một bàn; trang chỉ lọc theo bàn, ngày, tên tệp.
   Máy chủ chỉ gửi sổ cho người đã vào trang điều hành, tên giống bí mật đã che sẵn; không có nội dung tệp. ================= */
var slKey='';
function slCach(c){return{'tu-dong':'Tự động','duoc-duyet':'Được duyệt','link':'Theo link',zalo:'Qua Zalo'}[c]||c}      /* hàm (được kéo lên đầu): updOps gọi renderSl trước khi tệp này chạy, hằng số lúc đó chưa có thì trang chết khi sổ có dòng */
function slNgay(t){const d=new Date(t*1000);return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')}
function renderSl(){
  const el=$('sl');if(!el)return;
  const ds=live?(LIVE.so_lay||[]):[],b=$('sl-ban').value,n=$('sl-ngay').value,q=norm($('sl-ten').value||''),k=JSON.stringify([ds,b,n,q]);if(k===slKey)return;slKey=k;
  const bs=[...new Set(ds.map(x=>x.ban))].sort(),kb=JSON.stringify(bs),sb=$('sl-ban');
  if(sb.dataset.k!==kb){sb.dataset.k=kb;sb.innerHTML='<option value="">Mọi bàn</option>'+bs.map(x=>'<option'+(x===b?' selected':'')+'>'+esc(x)+'</option>').join('')}
  const ra=ds.filter(x=>(!b||x.ban===b)&&(!n||slNgay(x.luc)===n)&&(!q||norm(x.ten).indexOf(q)>=0)).slice(0,200);
  $('sl-ds').innerHTML=ra.map(x=>'<li><b>'+esc(x.ten)+'</b><small>'+esc(x.ban)+' · '+new Date(x.luc*1000).toLocaleString('vi-VN')+' · '+esc(slCach(x.cach))+'</small></li>').join('')
    ||'<li class="none">'+(ds.length?'Không có lượt lấy nào khớp bộ lọc.':live?'Chưa có lượt lấy nào, hoặc bạn chưa đăng nhập trang điều hành.':'Sổ này chỉ có ở chế độ trực tiếp.')+'</li>';
}
if($('sl')){['sl-ban','sl-ngay','sl-ten'].forEach(id=>$(id).addEventListener('input',renderSl));$('sl-f').addEventListener('submit',ev=>ev.preventDefault())}
