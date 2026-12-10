/* ================= man/viec.js: màn "Việc của tôi" (B45) =================
   Ba khối theo đúng ba trạng thái Bàn Việc trên máy kể: trợ lý đang làm, chờ tới lượt, đã xong. Mỗi việc một câu; việc đã xong có kết quả thì
   bấm "Xem kết quả" để mở ngay tại dòng; mỗi việc đã xong có nút "Chưa đúng" để báo công ty khi trợ lý làm sai (B53). /api/state chỉ gửi đoạn đầu mỗi danh sách: còn bao nhiêu việc chưa kể thì ghi rõ. */
const KHOI=(mau,ten,so,dong,rong)=>'<section class="dna-the bd-pb" style="--mau:var(--dna-'+mau+')"><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">'+ten+'</h2><em>'+so+' việc</em></span>'
  +(dong.length?'<ul class="bv-ds">'+dong.join('')+'</ul>':'<p class="bv-phu">'+rong+'</p>')+(dong.length&&so>dong.length?'<p class="bv-phu">Còn '+(so-dong.length)+' việc nữa chưa kể ở đây.</p>':'')+'</section>';
/* B59: giấy tờ gửi sếp duyệt: file đang chờ, đã có kết quả (Đã duyệt ✓, Bị từ chối kèm lý do và nút Sửa và gửi lại), rồi vài file đang làm mới nhất
   có nút Gửi sếp duyệt. Người duyệt không có khối này (file của họ không vào hàng chờ của ai). */
const DUYET=(t,e)=>{const B=HM.bv,tep=B.tep(t);if(t.duyet||!tep.length)return'';
  const co=tep.filter(f=>f.o==='cho'||f.kq||B.dvCho[f.ma]).filter(f=>B.dv(f,t)).slice(0,8),lam=tep.filter(f=>f.o==='lam'&&co.indexOf(f)<0).slice(0,Math.max(0,8-co.length));
  const dong=co.concat(lam).map(f=>{const d=B.dvHtml(f,t);return'<li><span>'+e(f.ten)+'<small>'+e(B.NGAN[f.o]||'Ngoài ba thư mục')+'</small>'+d.chu+'</span>'+d.nut+'</li>'});
  return'<section class="dna-the bd-pb" style="--mau:var(--dna-p3)"><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">Gửi sếp duyệt</h2><em>'
    +tep.filter(f=>f.o==='cho').length+' file đang ở Chờ duyệt</em></span><p class="bv-phu">Bấm Gửi sếp duyệt là file chuyển sang thư mục Chờ duyệt trên Drive của bạn. Sếp duyệt hay trả lại thì hiện ngay ở đây.</p>'
    +(dong.length?'<ul class="bv-ds">'+dong.join('')+'</ul>':'<p class="bv-phu">Chưa có file nào để gửi duyệt.</p>')+'</section>'};
/* B59 phần 2: file sếp gửi cho bàn này. Xem trước là đoạn đầu bản trên máy chủ (không chép file về máy); Mở trên Drive mở bằng quyền Drive của
   chính người dùng, không mở được thì bấm Nhờ sếp chia sẻ thư mục (máy không tự đổi quyền Drive). Mở xem là báo đã xem; có việc kèm thì có nút Đã làm xong. */
const NGAY=s=>s?s.slice(8,10)+'/'+s.slice(5,7)+'/'+s.slice(0,4):'',QUA=(x,now)=>x.han&&!x.da_lam&&new Date(x.han+'T23:59:59').getTime()/1000<now;
const NHAN=(t,e,now)=>{const ds=((t.sep_day||{}).nhan)||[];if(!ds.length)return'';
  return'<section class="dna-the bd-pb" style="--mau:var(--dna-p7)" id="v-nhan"><span class="bd-pb-dau"><i class="dna-cham" aria-hidden="true"></i><h2 class="dna-nhan">File được gửi cho bạn</h2><em>'+ds.length+' file</em></span>'
    +'<ul class="bv-ds m-viec-nhan">'+ds.map(x=>'<li><span>'+e(x.ten)+'<small>'+e(x.tu)+' gửi '+e(HM.truoc(x.luc,now))+(x.han?' · Hạn '+e(NGAY(x.han)):'')+'</small>'
      +(x.viec?'<b class="m-viec-lam">Việc: '+e(x.viec)+'</b>':'')
      +'<small class="'+(x.da_lam?'bv-tot':QUA(x,now)?'bv-loi':x.da_xem?'':'bv-canh')+'">'+(x.da_lam?'Đã làm xong ✓':QUA(x,now)?'Quá hạn, chưa làm xong':x.da_xem?'Đã xem':'Chưa xem')+(x.nho?' · Đã nhờ sếp chia sẻ thư mục':'')+'</small>'
      +(x.xem.length?'<details data-ma="'+e(x.ma)+'"><summary>Xem trước</summary><pre class="m-viec-xem">'+e(x.xem.join('\n'))+'</pre></details>':'<small>Không có bản xem trước cho file này. Bấm Mở trên Drive.</small>')+'</span>'
      +'<span class="bv-hang"><button type="button" class="dna-nut" data-lam="sd-mo" data-ma="'+e(x.ma)+'">Mở trên Drive</button>'
      +(x.nho?'':'<button type="button" class="dna-nut" data-lam="sd-nho" data-ma="'+e(x.ma)+'">Nhờ sếp chia sẻ thư mục</button>')
      +(x.viec&&!x.da_lam?'<button type="button" class="dna-nut hm-nut-chinh" data-lam="sd-lam" data-ma="'+e(x.ma)+'">Đã làm xong</button>':'')+'</span></li>').join('')+'</ul>'
    +'<p class="bv-phu">Mở trên Drive không được thì bấm Nhờ sếp chia sẻ thư mục: sếp sẽ thấy lời nhờ của bạn.</p></section>'};
/* B65: việc người quản lý giao cho bạn qua máy chủ công ty (thẻ và nút ở man/giao.js, HM.gv): việc của tôi, việc làm cùng. */
const GIAO=t=>{const G=HM.gv,ds=G&&G.ds(t);if(!ds||!ds.bat||!ds.ten)return'';const ct=ds.cua_toi||[],cl=ds.cung_lam||[];
  return G.khoi('p4','Việc được giao cho bạn',ct.length+cl.length,ct.map(v=>G.the(v,ds.ten,'cua_toi')).concat(cl.map(v=>G.the(v,ds.ten,'cung_lam'))),
    'Chưa có việc nào được giao cho bạn.',(ds.nhieu_nguoi?'<p class="bv-canh">'+HM.esc(ds.nhieu_nguoi)+'</p>':'')+G.cho(t))};
const sd=(api,lenh,ma,ok)=>b=>HM.lam(b,'sep-day',{lenh,goc:ma||b.dataset.ma},ok).then(r=>{if(r)api.hoiNgay();return r});
HM.dangKy({ten:'viec',nhan:'Việc của tôi',
  mount(goc,api){goc.innerHTML='<div class="bv-cot m-viec"></div>';
    HM.bam(goc,{'chua-dung':b=>HM.chuaDung('Việc được giao: '+b.dataset.viec),      /* B53: trợ lý làm chưa đúng thì báo công ty (vòng học) */
      'dv-gui':async b=>{if(await HM.bv.lamDv(b,api))api.hoiNgay()},'dv-sua':b=>HM.bv.lamDv(b,api),
      'sd-mo':sd(api,'mo',null,'Đã mở file trên Drive. Không mở được thì bấm Nhờ sếp chia sẻ thư mục.'),
      'sd-nho':sd(api,'nho',null,'Đã nhờ sếp chia sẻ thư mục.'),
      gv:b=>HM.gv.bam(b,api),
      'sd-lam':async b=>{if(await HM.hoi('Báo với sếp là bạn đã làm xong việc kèm file này?','Đã làm xong','Chưa'))sd(api,'lam',null,'Đã báo sếp là bạn làm xong.')(b)}});
    /* mở Xem trước lần đầu là báo đã xem (mỗi file một lần) */
    goc.addEventListener('toggle',e=>{const d=e.target;if(!d.dataset||!d.dataset.ma)return;this.mo[d.open?'add':'delete'](d.dataset.ma);if(!d.open)return;const x=(((api.ban().sep_day||{}).nhan)||[]).find(y=>y.ma===d.dataset.ma);
      if(x&&!x.da_xem&&!this.da.has(x.ma)){this.da.add(x.ma);api.lam('sep-day',{lenh:'xem',goc:x.ma})}},true);this.da=new Set();this.mo=new Set();this.thay=new Set();
    this.bo=api.nghe(s=>{const t=(s&&s.tram)||{},B=HM.bv,v=B.viec(t),now=t.now||Date.now()/1000,e=HM.esc,luc=(chu,x)=>x.luc?'<small>'+chu+' '+e(HM.truoc(x.luc,now))+'</small>':'';
      /* B73: bày việc được giao lên màn là báo công ty "người này đã thấy", mỗi việc một lần, để người giao biết ai đã xem (GIAO-THUC mục 23).
         Việc chưa mang dấu `thay` là từ máy chủ bản cũ: không gửi. Việc người khác đã nhận trước không còn chờ mình: không gửi. */
      const ds=HM.gv.ds(t);if(ds&&ds.ten&&!document.hidden)(ds.cua_toi||[]).concat(ds.cung_lam||[]).forEach(x=>{
        if(!x.thay||x.thay[ds.ten]||this.thay.has(x.ma)||['cho','nhan','nop','xem'].indexOf(x.tt)<0||(x.kieu==='ai_truoc'&&x.den&&x.den!==ds.ten))return;
        this.thay.add(x.ma);api.lam('giao-viec',{loai:'giao_bam',d:{ma:x.ma,lenh:'thay'}})});
      HM.dat(goc.firstElementChild,GIAO(t)+
        KHOI('p8','Trợ lý đang làm',v.lam,v.dsLam.map(x=>'<li><i class="dna-cham ok chay" aria-hidden="true"></i><span>'+e(B.tenViec(x))+luc('Bắt đầu',x)+'</span></li>'),'Trợ lý chưa làm việc nào.')
        +KHOI('p5','Chờ tới lượt',v.cho,v.dsCho.map(x=>'<li><i class="dna-cham cho" aria-hidden="true"></i><span>'+e(B.tenViec(x))+luc('Giao',x)+'</span></li>'),'Không có việc nào đang chờ.')
        +KHOI('p6','Đã xong',v.xong,v.dsXong.map(x=>'<li><span>'+e(B.tenViec(x))+luc('Xong',x)+(x.ket_qua?'<details><summary>Xem kết quả</summary><p>'+e(HM.loiDoc(x.ket_qua))+'</p></details>':'')+'</span>'
          +'<button type="button" class="dna-nut bv-sai" data-lam="chua-dung" data-viec="'+e(B.tenViec(x))+'">Chưa đúng</button></li>'),'Chưa có việc nào xong.')
        +NHAN(t,e,now)+DUYET(t,e));
      goc.querySelectorAll('details[data-ma]').forEach(d=>{if(this.mo.has(d.dataset.ma))d.open=true})});      /* vẽ lại không gập phần Xem trước đang mở */
  },
  unmount(){this.bo&&this.bo()}
});
