/* ================= man/cai-dat.js: màn "Chuẩn bị máy", bắt buộc trước trang chính (B47) =================
   Bàn Việc trên máy tự kiểm hai thứ và soạn sẵn câu chữ: Google Drive (tram.lo_drive) và trợ lý (tram.claude). Màn này chỉ vẽ lại đúng câu đó,
   kể cả câu báo máy đang đăng nhập Drive bằng tài khoản không phải của công ty. Còn bước nào chưa xong thì màn thay trang chính: không có nút
   bỏ qua, chỉ có "Kiểm tra lại". Máy chưa báo một trong hai trạng thái (bản Bàn Việc cũ) thì không chặn vì bước đó.
   Trợ lý đang nghỉ, chưa kiểm được (mất mạng) hay máy không cài được trợ lý thì không chặn: người dùng không tự sửa được, khoá họ ngoài cửa là vô ích.
   Hai khối và các nút của chúng dùng lại ở màn Máy này (HM.bv.cai). */
const LOP={xong:'ok',dang:'cho chay',cho:'cho',loi:'loi'};
const NUT_TL={'thu-lai':'Thử cài lại','dang-nhap':'Đăng nhập trợ lý','nhan-dieu-hanh':'Nhờ người điều hành giúp'};
const xongDrive=d=>!d||d.tt==='san-sang';
const xongTL=c=>!c||!c.buoc||['san-sang','tro-ly-nghi','chua-kiem-duoc','khong-ho-tro'].indexOf(c.buoc)>=0;
const nut=(cong,x,chinh)=>x&&x.lenh&&x.nhan?'<button type="button" class="dna-nut'+(chinh?' hm-nut-chinh':'')+'" data-lam="cai" data-cong="'+cong+'" data-lenh="'+HM.esc(x.lenh)+'">'+HM.esc(x.nhan)+'</button>':'';
const khoi=(xong,ten,trong)=>'<section class="dna-the bd-pb" style="--mau:var(--dna-'+(xong?'ok':'cho')+')"><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">'+ten+'</h2><em>'+(xong?'Đã xong':'Chưa xong')+'</em></span>'+trong+'</section>';
HM.bv.cai={
  xong:t=>xongDrive(t.lo_drive)&&xongTL(t.claude),
  ve(t){const d=t.lo_drive,c=t.claude,xd=xongDrive(d),xc=xongTL(c);
    return(d?khoi(xd,'Bước 1 · Google Drive','<ul class="m-cai-ds">'+(d.dong||[]).filter(x=>x&&(x.ten||x.cau)).map(x=>'<li><i class="dna-cham '+(LOP[x.tt]||'')+'" aria-hidden="true"></i><span><b>'+HM.esc(x.ten||'')+'</b>'
        +(x.cau?'<small>'+HM.esc(HM.loiDoc(x.cau))+'</small>':'')+'</span></li>').join('')+'</ul>'+(xd?'':'<div class="bv-hang">'+nut('lo-drive',d.nut,true)+nut('lo-drive',d.nut_phu)+'</div>')):'')
      +(c?khoi(xc,'Bước 2 · Trợ lý',(c.cau?'<p>'+HM.esc(HM.loiDoc(c.cau))+'</p>':'')+(c.nhac?'<p class="bv-phu">'+HM.esc(HM.loiDoc(c.nhac))+'</p>':'')
        +'<div class="bv-hang">'+(Array.isArray(c.nut)?c.nut:[]).filter(l=>NUT_TL[l]).map((l,i)=>nut('claude',{lenh:l,nhan:NUT_TL[l]},!xc&&i===0)).join('')+'</div>'):'')
      ||'<p class="hm-rong">Máy này chưa báo tình trạng Drive và trợ lý: chưa có gì phải làm.</p>'},
  /* việc của các nút: lệnh là lệnh Bàn Việc trên máy tự kể ra; Kiểm tra lại thì nhờ máy dò lại Drive (khi máy cho phép) rồi hỏi lại trạng thái */
  lam:{cai:b=>HM.lam(b,b.dataset.cong==='claude'?'claude':'lo-drive',{lenh:b.dataset.lenh}),
    'kiem-lai':async b=>{const d=HM.api.ban().lo_drive;b.disabled=true;if(d&&d.thu_lai)await HM.api.lam('lo-drive',{lenh:'thu-lai'});else await HM.api.hoiNgay();if(b.isConnected)b.disabled=false;HM.bao('Đã kiểm tra lại.')}}
};
HM.dangKy({ten:'cai-dat',nhan:'Chuẩn bị máy',uu:3,
  chan:t=>!HM.bv.cai.xong(t),
  mount(goc,api){
    goc.innerHTML='<div class="m-khoa m-cai"><section class="dna-the"><h1 tabindex="-1">Chuẩn bị máy trước khi làm việc</h1>'
      +'<p class="bv-phu">Các bước dưới đây xong hết (chấm xanh) thì Bàn Việc mới mở. Làm xong một bước thì bấm Kiểm tra lại.</p>'
      +'<div class="bv-cot" id="cd-noi"></div><button type="button" class="dna-nut hm-nut-chinh" data-lam="kiem-lai">Kiểm tra lại</button></section></div>';
    HM.bam(goc,HM.bv.cai.lam);
    this.bo=api.nghe(s=>HM.dat(goc.querySelector('#cd-noi'),HM.bv.cai.ve((s&&s.tram)||{})));
  },
  unmount(){this.bo&&this.bo()}
});
