/* ================= host-moi/man/phong-ban.js: màn Phòng ban (nhóm C), tham số là mã phòng =================
   Không tham số: lưới mọi toà có sẵn (s.toa) và phòng ban mô-đun (s.phong). Có tham số: thẻ của một phòng (tình hình, chi tiết, lệnh, nhật ký của phòng).
   Lệnh lấy từ chính phòng đó khai (lenh: {ma, nut, hoi, kieu}) và gửi {do:'phong', ma, lenh, gia_tri}; lệnh có câu hỏi thì hiện ô nhập ngay trong màn.
   Lệnh kieu 'thu-muc' (B76) thì mở ô chọn thư mục và gửi file chữ qua api.taiKyNang({phong, lenh, files}). Phòng gửi kèm x.bang thì bày thành bảng dưới thẻ.
   Chỉ bày lệnh phòng tự khai, không viết cứng mã phòng nào (lệnh máy chủ cũ như quét lại, gửi thử thông báo nằm ở màn máy chủ của nhóm khác).
   Lệnh có chữ ngắt, thôi, xoá, tắt, bỏ phải bấm hai lần trong 6 giây, như nút Ngắt Google Drive của trang cũ. */
const pbE=HM.esc;
/* màu phòng: theo thứ tự toà rồi phòng ban, như bản đồ (HM.mau) */
const pbDs=s=>(s.toa||[]).concat(s.phong||[]);
const pbMau=(s,ma)=>{const i=pbDs(s).findIndex(x=>x.ma===ma);return HM.mau(i<0?0:i)};
const pbTt=x=>x.off?'off':x.st==='ready'?'ready':x.st==='wait'?'wait':x.st==='loi'||x.st==='bad'?'loi':'off';
const pbTtChu=x=>x.pill||(x.off?'Chưa bật':x.st==='ready'?'Ổn':x.st==='wait'?'Cần để ý':x.st==='loi'||x.st==='bad'?'Có lỗi':'Chưa rõ');
/* shortcut: nhận lệnh nguy theo chữ trên nút; khi phòng khai được cờ nguy trong lenh thì đọc cờ đó */
const PB_NGUY=/^(ngắt|thôi|xoá|xóa|tắt|bỏ|gỡ)/i,PB_HAI={k:'',luc:0};
/* mọi lệnh của một phòng: [chữ trên nút, thân lệnh hay null (lệnh có câu hỏi hay cần thư mục), câu hỏi, mã lệnh, cần thư mục] */
const pbLenh=(s,x)=>(x.lenh||[]).filter(l=>l&&l.ma&&l.nut).map(l=>[String(l.nut),l.hoi||l.kieu==='thu-muc'?null:{do:'phong',ma:x.ma,lenh:l.ma},l.hoi?String(l.hoi):'',l.ma,l.kieu==='thu-muc']);
/* bảng một phòng gửi kèm thẻ (x.bang: {ten, cot, dong}): chữ của máy chủ, ghi qua HM.esc */
const pbBang=x=>[x.bang].concat(Array.isArray(x.bang_them)?x.bang_them:[]).map(b=>{if(!b||!Array.isArray(b.dong)||!b.dong.length)return'';      /* B77: bang_them là các bảng sau bảng đầu */
  return HM.ui.the({tieu:b.ten||'Danh sách',phai:String(b.dong.length),lop:'pb-bang',noi:HM.ui.bang(b.cot||[],b.dong.map(r=>(r||[]).map(c=>pbE(c).replace(/\n/g,'<br>'))))})}).join('');
function pbLuoi(s,dh){const ds=pbDs(s);
  return'<header class="m-dau"><h3>Phòng ban</h3><p>Mỗi phòng là một hệ thống trung tâm canh. Bấm một phòng để xem tình hình, chi tiết và lệnh của phòng đó.</p></header>'
    +'<div class="m-so">'+HM.ui.so('Phòng ban',String(ds.length),'','ban')+HM.ui.so('Ổn',String(ds.filter(x=>pbTt(x)==='ready').length),'','sao_luu')
    +HM.ui.so('Cần để ý',String(ds.filter(x=>pbTt(x)==='wait'||pbTt(x)==='loi').length),'','chuong')+HM.ui.so('Chưa bật',String(ds.filter(x=>pbTt(x)==='off').length),'','dong')+'</div>'
    +(ds.length?'<div class="m-luoi">'+ds.map((x,i)=>HM.ui.the({bam:true,tieu:x.ten,phai:pbTtChu(x),mau:HM.mau(i),khoa:'pb-'+x.ma,du:{mo:x.ma},lop:'tt-'+(HM.ui.lop(pbTt(x))||'tat'),
      noi:'<span class="hm-mo">'+pbE(HM.ngan(x.text||x.vai_tro||'',140))+'</span>'+((x.lenh||[]).length?'<span class="m-dong"><span>'+HM.so((x.lenh||[]).length)+' lệnh</span></span>':'')})).join('')+'</div>':HM.ui.rong('Chưa có phòng ban nào.'));
}
function pbMot(s,x,api){
  const mau=pbMau(s,x.ma),tt=pbTt(x),L=pbLenh(s,x),ev=api.suKien().filter(e=>e.phong===x.ma||e.kind===x.ma).slice(-40).reverse();
  const khac=pbDs(s).filter(y=>y.ma!==x.ma);
  return'<header class="m-dau" style="--mau:'+mau+'"><i class="dna-cham" aria-hidden="true"></i><h3>'+pbE(x.ten)+'</h3>'+HM.ui.chip({ten:pbTtChu(x),tt,mau})
      +(x.vai_tro?'<p>'+pbE(x.vai_tro)+'</p>':'')+'</header>'
    +'<div class="m-hai"><div class="m-cot">'
      +HM.ui.the({tieu:'Tình hình',mau,lop:'m-noi',noi:'<span>'+pbE(x.text||'Chưa có tin.')+'</span>'+(x.detail?'<span class="hm-mo pb-ct">'+pbE(x.detail)+'</span>':'')})
      +HM.ui.the({tieu:'Nhật ký của phòng',phai:ev.length?String(ev.length):'',noi:HM.ui.nhatKy(ev.map(e=>({t:e.t,ai:x.ten,viec:e.text})),'Từ lúc mở trang chưa có việc gì của phòng này.')})
    +'</div><div class="m-cot">'
      +HM.ui.the({tieu:'Lệnh',phai:L.length?String(L.length):'',noi:L.length?'<div class="m-nut">'+L.map((l,i)=>HM.ui.nut(l[0],{khoa:'pbl-'+x.ma+'-'+i,du:{lam:i},loai:PB_NGUY.test(l[0])?'nguy':i?'':'chinh'})).join('')+'</div>'
        :HM.ui.rong('Phòng này chưa khai lệnh nào để bấm từ trang.')})
      +HM.ui.the({tieu:'Phòng khác',noi:'<div class="m-chip">'+khac.map(y=>HM.ui.chip({ten:y.ten,tt:pbTt(y),mau:pbMau(s,y.ma),khoa:'pbk-'+y.ma,du:{mo:y.ma}})).join('')+'</div>'})
    +'</div></div>'+pbBang(x);
}
HM.dangKy({ten:'phong-ban',nhan:'Phòng ban',nhom:'Phòng ban',tu:'phong ban toa dong bo sao luu bao cao he thong',
  mount(goc,api,dh,tham){
    const ac=this.ac=new AbortController();let hoi=null;   /* lệnh đang chờ người điều hành gõ giá trị */
    goc.innerHTML='<div class="m-c m-phong-ban"><p class="m-bao" role="status" aria-live="polite" data-bao></p>'
      +'<form class="dna-the" data-hoi hidden novalidate>'+HM.ui.o({id:'pb-hoi',nhan:'',bat:true})+'<div class="m-nut"><button type="submit" class="dna-nut hm-nut-chinh">Gửi</button><button type="button" class="dna-nut" data-thoi>Thôi</button></div></form>'
      +'<input type="file" hidden multiple webkitdirectory data-thu-muc aria-label="Chọn thư mục">'
      +'<div data-ve></div></div>';
    const $=k=>goc.querySelector('[data-'+k+']'),fm=$('hoi'),tm=$('thu-muc');let nap=null;   /* lệnh đang chờ người điều hành chọn thư mục */
    const tim=s=>pbDs(s).find(x=>x.ma===tham);
    const ve=()=>{const s=api.trang();if(!s)return;const x=tham&&tim(s);
      HM.dat($('ve'),!tham?pbLuoi(s,dh):x?pbMot(s,x,api):HM.ui.rong('Không thấy phòng ban có mã “'+tham+'”. Có thể phòng đã gỡ khỏi máy chủ.')+pbLuoi(s,dh))};
    const bao=j=>{const p=$('bao');if(!p||ac.signal.aborted)return;p.textContent=j.error||j.msg||'Đã gửi.';p.className='m-bao '+(j.error?'loi':'ok')};
    const gui=async(body,b)=>{if(b)b.disabled=true;const j=await api.lam(body);if(b)b.disabled=false;bao(j);return j};
    goc.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;const d=b.dataset;
      if(d.mo)return dh.mo('phong-ban',d.mo);
      if('thoi' in d){fm.hidden=true;hoi=null;return}
      if(d.lam!=null){const s=api.trang(),x=s&&tim(s),l=x&&pbLenh(s,x)[+d.lam];if(!l)return;
        if(l[1]&&PB_NGUY.test(l[0])&&!(PB_HAI.k===x.ma+l[3]&&Date.now()-PB_HAI.luc<6000)){PB_HAI.k=x.ma+l[3];PB_HAI.luc=Date.now();return bao({msg:'Bấm “'+l[0]+'” lần nữa trong 6 giây để làm.'})}
        if(l[1]){PB_HAI.k='';return gui(l[1],b)}
        if(l[4]){nap={ma:x.ma,lenh:l[3]};fm.hidden=true;hoi=null;bao({msg:l[2]||'Chọn thư mục để gửi.'});tm.value='';return tm.click()}
        hoi={ma:x.ma,lenh:l[3]};fm.querySelector('.hm-o span').textContent=l[2];const o=fm.querySelector('#pb-hoi');o.value='';o.maxLength=900;fm.hidden=false;o.focus()}},{signal:ac.signal});
    fm.addEventListener('submit',async e=>{e.preventDefault();const v=fm.querySelector('#pb-hoi').value.trim();if(!hoi||!v)return;
      const j=await gui({do:'phong',ma:hoi.ma,lenh:hoi.lenh,gia_tri:v.slice(0,900)},fm.querySelector('[type=submit]'));if(!j.error){fm.hidden=true;hoi=null}},{signal:ac.signal});
    /* lệnh cần thư mục (phòng khai kieu 'thu-muc'): chỉ đọc file chữ, giữ đường dẫn trong thư mục, gửi qua cổng /api/skill; phòng tự kiểm từng file */
    tm.addEventListener('change',async()=>{const fs=Array.prototype.slice.call(tm.files||[]);if(!nap||!fs.length)return;const viec=nap;nap=null;
      const chu=fs.filter(f=>/\.(md|txt|csv)$/i.test(f.name)&&f.size<=200000).slice(0,400);let tong=0;
      const vua=chu.filter(f=>(tong+=f.size)<=1500000),bo=fs.length-vua.length;
      if(!vua.length)return bao({error:'Không có file chữ nào (.md, .txt, .csv) trong thư mục vừa chọn.'});
      let files;try{files=await Promise.all(vua.map(async f=>({path:f.webkitRelativePath||f.name,text:await f.text()})))}catch(x){return bao({error:'Không đọc được file trong thư mục vừa chọn.'})}
      bao({msg:'Đang gửi '+files.length+' file lên máy chủ…'});const j=await api.taiKyNang({phong:viec.ma,lenh:viec.lenh,files});
      bao(j.error?j:{msg:(j.msg||'Đã gửi.')+(bo?' Bỏ qua '+bo+' file không phải chữ hoặc quá lớn.':'')})},{signal:ac.signal});
    goc.addEventListener('keydown',e=>{if(e.key==='Escape'&&/^(INPUT|TEXTAREA)$/.test(e.target.tagName)&&e.target.value){e.preventDefault();e.target.blur()}},{signal:ac.signal});   /* Esc trong ô đang gõ dở: rời ô, không về bản đồ mất chữ */
    this.bo=api.nghe(ve);
  },
  unmount(){this.bo&&this.bo();this.ac&&this.ac.abort()},
  lenh(s,api,dh){return pbDs(s).map(x=>({nhan:'Phòng '+x.ten,phu:'Phòng ban',tu:x.ma+' '+(x.vai_tro||''),chay:()=>dh.mo('phong-ban',x.ma)}))}
});
