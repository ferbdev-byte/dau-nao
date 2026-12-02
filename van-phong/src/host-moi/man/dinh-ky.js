/* ================= host-moi/man/dinh-ky.js: màn Định kỳ (nhóm C) =================
   Việc định kỳ trung tâm tự giao đúng giờ (lich_add, lich_bat, lich_del), số lần gọi AI hôm nay, đội máy chủ (doi_may_bat, doi_may_tat)
   và đội hình (doi_mau, doi_xuat, doi_nhap). Dữ liệu từ /api/state: lich, goi_ai, doi_may, staff, vai.
   Ô đặt việc dựng một lần lúc mở màn, nằm ngoài vùng vẽ lại (gõ dở không bị vẽ đè); chỉ các lựa chọn "Giao cho" và "Vai" theo trạng thái. */
const dkE=HM.esc,DK_XOA={id:'',luc:0};
const DK_NHIP=[['ngay','Mỗi ngày'],['ngay-lam','Thứ Hai đến thứ Bảy'],['tuan','Mỗi tuần'],['thang','Mỗi tháng'],['tai-lieu','Khi có tài liệu mới']];
const DK_THU=['Thứ Hai','Thứ Ba','Thứ Tư','Thứ Năm','Thứ Sáu','Thứ Bảy','Chủ nhật'];
const DK_MUC=['Hợp đồng','Báo giá','Hoá đơn','Phiếu cân','Biên bản','Công nợ','Báo cáo'];
const dkChon=(id,nhan,ds,gia)=>'<label class="hm-o"><span>'+dkE(nhan)+'</span><select id="'+id+'" name="'+id.slice(3)+'">'+ds.map(([v,t])=>'<option value="'+dkE(v)+'"'+(v===gia?' selected':'')+'>'+dkE(t)+'</option>').join('')+'</select></label>';
function dkVe(s){
  const ds=s.lich||[],ai=s.goi_ai||{},dm=s.doi_may||{},bat=ds.filter(l=>l.bat).length,loi=ds.filter(l=>l.loi).length;
  const doi=dm.bat?'Đội máy chủ đang bật: '+((dm.vai||[]).length?dm.vai.length+' trợ lý giữ các vai '+dm.vai.join(', ')+', làm việc trong thư mục '+(dm.nguoi||'')+'.':'đang mở trợ lý.')
    +((dm.thieu||[]).length?' Vai chưa ghi kỹ năng nên chưa có trợ lý: '+dm.thieu.join(', ')+'.':''):'Đội máy chủ đang tắt. Bật lên thì mỗi vai có một trợ lý chạy ngay trên máy chủ, nhận việc như một nhân viên.';
  const li=ds.map(l=>'<li class="'+(l.bat?'':'tat')+'"><b><i class="dna-cham '+(!l.bat?'':l.loi?'loi':'ok')+'" aria-hidden="true"></i>'+dkE(l.ten)+'</b>'
    +'<span>'+dkE((l.mo_ta||'')+(l.kieu==='lon'?', đầu não lập kế hoạch':', giao '+(l.nguoi||'')+(l.vai?' (vai '+l.vai+')':'')))+'</span>'
    +'<small>'+dkE((l.bat?(l.toi?'Lần tới: '+l.toi+'. ':''):'Đang tạm dừng. ')+'Đã chạy '+(l.so_lan||0)+' lần.'+(l.lan_cuoi?' Lần gần nhất ngày '+l.lan_cuoi+'.':''))+'</small>'
    +(l.loi?'<small class="canh">Kỳ gần nhất không giao được: '+dkE(l.loi)+'</small>':'')
    +'<div class="m-nut">'+HM.ui.nut(l.bat?'Tạm dừng':'Chạy lại',{khoa:'dk-bat-'+l.id,du:{lich:'lich_bat',id:l.id}})+HM.ui.nut('Xoá',{khoa:'dk-xoa-'+l.id,du:{lich:'lich_del',id:l.id},loai:'nguy'})+'</div></li>').join('');
  return{so:'<div class="m-so">'+HM.ui.so('AI hôm nay',String(ai.so||0),ai.tran?'trần '+ai.tran+' lần mỗi ngày':'lần gọi','claude')+HM.ui.so('Việc định kỳ',String(ds.length),'','lich')
      +HM.ui.so('Đang chạy',String(bat),ds.length-bat?(ds.length-bat)+' việc tạm dừng':'','viec')+HM.ui.so('Kỳ lỗi',String(loi),loi?'xem dòng màu vàng':'không có','chuong')+'</div>',
    ds:HM.ui.the({tieu:'Việc định kỳ',phai:ds.length?String(ds.length):'',noi:li?'<ul class="m-ds">'+li+'</ul>':HM.ui.rong('Chưa có việc định kỳ nào. Đặt một việc ở ô bên cạnh, trung tâm tự giao đúng giờ mỗi kỳ.')}),
    doi:HM.ui.the({tieu:'Đội máy chủ',phai:dm.bat?'Đang bật':'Đang tắt',lop:dm.bat?'m-noi':'',mau:dm.bat?'var(--dna-ok)':'',noi:'<span class="hm-mo">'+dkE(doi)+'</span><div class="m-nut">'
      +HM.ui.nut(dm.bat?'Tắt đội máy chủ':'Bật đội máy chủ',{khoa:'dk-doi',du:{doi:dm.bat?'doi_may_tat':'doi_may_bat'},loai:dm.bat?'':'chinh',icon:'may'})+'</div>'
      +'<span class="m-phu">Đội hình là các vai và việc định kỳ gói trong một file chữ, để chép sang máy khác hay giữ lại.</span><div class="m-nut">'
      +HM.ui.nut('Tạo đội hình mẫu',{khoa:'dk-mau',du:{doi:'doi_mau'}})+HM.ui.nut('Xuất ra file',{khoa:'dk-xuat',du:{doi:'doi_xuat'},icon:'tep'})+HM.ui.nut('Nhập từ file',{khoa:'dk-nhap',du:{doi:'doi_nhap'}})+'</div>'})};
}
HM.dangKy({ten:'dinh-ky',nhan:'Định kỳ',nhom:'Điều hành',tu:'dinh ky lich lap lai hen gio doi may chu doi hinh ai hom nay',
  mount(goc,api){
    const ac=this.ac=new AbortController();let khoaChon='';
    const form='<form class="dna-the" data-dat novalidate><span class="hm-the-dau"><span class="dna-nhan">Đặt việc định kỳ</span></span>'
      +HM.ui.o({id:'dk-ten',nhan:'Tên gọi',goiY:'Ví dụ: Tổng kết ngày',bat:true})+HM.ui.o({id:'dk-viec',nhan:'Việc cần làm mỗi kỳ',kieu:'nhieu',dong:3,goiY:'Viết rõ việc, kết quả cần có',bat:true})
      +'<div class="m-hang"><label class="hm-o"><span>Giao cho</span><select id="dk-nguoi" name="nguoi"></select></label><label class="hm-o"><span>Vai</span><select id="dk-vai" name="vai"></select></label></div>'
      +'<div class="m-hang">'+dkChon('dk-nhip','Lặp',DK_NHIP,'ngay')+'<span data-khi="tuan" hidden>'+dkChon('dk-thu','Vào',DK_THU.map((t,i)=>[String(i),t]),'0')+'</span>'
      +'<span data-khi="thang" hidden>'+HM.ui.o({id:'dk-ngay',nhan:'Ngày trong tháng',kieu:'number',gia:'1'})+'</span>'
      +'<span data-khi="tai-lieu" hidden>'+dkChon('dk-muc','Thuộc mục',DK_MUC.map(t=>[t,t]),DK_MUC[0])+'</span>'
      +'<span data-khi="gio">'+HM.ui.o({id:'dk-gio',nhan:'Giờ (24 giờ)',gia:'08:00',goiY:'08:00'})+'</span></div>'
      +'<div class="m-nut"><button type="submit" class="dna-nut hm-nut-chinh">'+HM.icon('lich')+'Đặt việc định kỳ</button></div></form>';
    goc.innerHTML='<div class="m-c m-dinh-ky"><header class="m-dau"><h3>Định kỳ</h3><p>Việc trung tâm tự giao đúng giờ mỗi kỳ, cho một bàn hay cho đầu não lập kế hoạch; cùng đội máy chủ và số lần gọi AI hôm nay.</p></header>'
      +'<p class="m-bao" role="status" aria-live="polite" data-bao></p><div data-so></div><div class="m-hai"><div class="m-cot" data-ds></div><div class="m-cot"><div data-doi></div>'+form+'</div></div></div>';
    const $=k=>goc.querySelector('[data-'+k+']'),fm=$('dat');
    const doiNhip=()=>{const v=fm.querySelector('#dk-nhip').value;fm.querySelectorAll('[data-khi]').forEach(x=>{const k=x.dataset.khi;x.hidden=k==='gio'?v==='tai-lieu':k!==v})};
    fm.querySelector('#dk-ngay').min='1';fm.querySelector('#dk-ngay').max='28';fm.querySelector('#dk-ten').maxLength=60;fm.querySelector('#dk-viec').maxLength=1500;doiNhip();
    const ve=()=>{const s=api.trang();if(!s)return;const v=dkVe(s);HM.dat($('so'),v.so);HM.dat($('ds'),v.ds);HM.dat($('doi'),v.doi);   /* ô đặt việc nằm ngoài các vùng vẽ lại: gõ dở không mất */
      const ng=(s.staff||[]).map(u=>u.name),vs=(s.vai||[]).map(v=>v.name),k=JSON.stringify([ng,vs]);if(k===khoaChon)return;khoaChon=k;
      [['#dk-nguoi',[['','Đầu não lập kế hoạch']].concat(ng.map(n=>[n,'Bàn '+n]))],['#dk-vai',[['','Không cần vai']].concat(vs.map(n=>[n,n]))]].forEach(([id,ds])=>{const sel=fm.querySelector(id),cu=sel.value;
        sel.innerHTML=ds.map(([v,t])=>'<option value="'+dkE(v)+'">'+dkE(t)+'</option>').join('');sel.value=ds.some(x=>x[0]===cu)?cu:id==='#dk-nguoi'&&ng[0]?ng[0]:''})};
    const bao=j=>{const p=$('bao');if(!p||ac.signal.aborted)return;p.textContent=j.error||j.msg||'Đã gửi.';p.className='m-bao '+(j.error?'loi':'ok')},
      gui=async(body,b)=>{if(b)b.disabled=true;const j=await api.lam(body);if(b)b.disabled=false;bao(j);return j};
    fm.addEventListener('change',e=>{if(e.target.id==='dk-nhip')doiNhip()},{signal:ac.signal});
    fm.addEventListener('submit',async e=>{e.preventDefault();const g=id=>fm.querySelector('#dk-'+id).value,d={do:'lich_add',ten:g('ten').trim(),viec:g('viec').trim(),nguoi:g('nguoi'),vai:g('vai'),nhip:g('nhip'),thu:g('thu'),ngay:g('ngay'),gio:g('gio'),muc:g('muc')};
      if(!d.ten||!d.viec)return bao({error:'Ghi tên gọi và việc cần làm mỗi kỳ.'});d.kieu=d.nguoi?'viec':'lon';
      const j=await gui(d,fm.querySelector('[type=submit]'));if(!j.error){fm.querySelector('#dk-ten').value='';fm.querySelector('#dk-viec').value=''}},{signal:ac.signal});
    goc.addEventListener('click',e=>{const b=e.target.closest('button');if(!b||!b.dataset)return;const d=b.dataset;
      if(d.lich==='lich_del'&&!(DK_XOA.id===d.id&&Date.now()-DK_XOA.luc<6000)){DK_XOA.id=d.id;DK_XOA.luc=Date.now();return bao({msg:'Bấm Xoá lần nữa để xoá việc định kỳ này. Việc đã giao trước đó vẫn nằm trong hộp thư.'})}
      if(d.lich){DK_XOA.id='';return gui({do:d.lich,id:d.id},b)}
      if(d.doi)return gui({do:d.doi},b)},{signal:ac.signal});
    goc.addEventListener('keydown',e=>{if(e.key==='Escape'&&/^(INPUT|TEXTAREA)$/.test(e.target.tagName)&&e.target.value){e.preventDefault();e.target.blur()}},{signal:ac.signal});   /* Esc trong ô đang gõ dở: rời ô, không về bản đồ mất chữ */
    this.bo=api.nghe(ve);
  },
  unmount(){this.bo&&this.bo();this.ac&&this.ac.abort()},
  lenh(s,api,dh){return[{nhan:'Đặt việc định kỳ mới',phu:'Định kỳ',chay:()=>{dh.mo('dinh-ky');setTimeout(()=>{const o=document.getElementById('dk-ten');if(o)o.focus()},60)}}]}
});
