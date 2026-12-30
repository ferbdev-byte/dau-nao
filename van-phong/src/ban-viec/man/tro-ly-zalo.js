/* ================= man/tro-ly-zalo.js: màn Trợ lý Zalo của bàn người điều hành (B265b, bản demo) =================
   Ba phần, mỗi phần một địa chỉ và nhiều nhất một nút chính: tình trạng và điều cần để ý (#/man/tro-ly-zalo), hỏi về các nhóm (/hoi),
   kích hoạt xã (/kich-hoat). Chỉ bàn công ty cho phép mới thấy (tram.tro_ly_zalo.duoc).
   Dữ liệu từ /api/state: tram.tro_ly_zalo = {duoc, mau (đúng khi là dữ liệu mẫu), tt: nghe | mat | tat, tu, kiem (giây), lam (câu chỉ việc cần làm),
   canh: [{muc: loi | canh, text, goi_y, luc}], nhom: [{ma, ten, xa}]} (xa rỗng: nhóm chưa kích hoạt). Chữ của từng mục do công ty soạn, màn chỉ vẽ.
   Gửi: cổng tro-ly-zalo {lenh: 'hoi', q} -> {ok, tl, nguon}; {lenh: 'kich-hoat', nhom, xa} -> {ok}. Tên xã gợi ý từ api.doc('an-giang'), tải một lần.
   Màn không gửi tin vào nhóm và không có phần duyệt tiền. */
const ZE=HM.esc,PHAN=[['','Tình trạng'],['hoi','Hỏi về các nhóm'],['kich-hoat','Kích hoạt xã']];
const ZTT={nghe:['ok','Đang nghe tin nhắn'],mat:['loi','Mất đăng nhập'],tat:['loi','Đang tắt']};
const ZMAU=['Hôm nay các nhóm báo bao nhiêu kg?','Hôm nay nhóm nào đã báo?','Xã nào còn ấp chưa kích hoạt?'];
const Z={goc:null,phan:'',ve:null,hoi:[],xa:null};      /* hoi: các câu vừa hỏi, mới nhất đứng đầu; xa: tên xã để gợi ý */
const zl=t=>t&&t.tro_ly_zalo&&t.tro_ly_zalo.duoc?t.tro_ly_zalo:null;
const zSo=z=>z?(z.canh||[]).length+(z.tt==='nghe'?0:1):0;
const zLuc=(s,now)=>HM.gio(s)+(HM.ngay(s)===HM.ngay(now)?'':' ngày '+HM.ngay(s));
/* tên xã khớp chữ gõ, gõ không dấu cũng ra, không tính chữ Xã, Phường, Đặc khu ở đầu: trùng cả tên thì chỉ lấy tên đó, không thì các tên có chứa chữ gõ */
const zBo=x=>HM.bv.kd(x).replace(/^(xa|phuong|dac khu) /,'');
const zXa=chu=>{const k=zBo(chu),ds=Z.xa||[],dung=ds.filter(x=>zBo(x)===k);return!k?[]:dung.length?dung:ds.filter(x=>zBo(x).indexOf(k)>=0)};
const KHUNG={
  '':'<div id="tlz-tt"></div><section class="dna-the" aria-labelledby="tlz-canh-t"><h2 class="dna-nhan" id="tlz-canh-t">Cần để ý</h2><ul class="bv-ds" id="tlz-canh"></ul></section>',
  hoi:'<form class="dna-the" id="tlz-hoi-f">'
    +'<div class="m-tro-ly-zalo-hang"><input class="bv-o" id="tlz-q" type="text" maxlength="300" autocomplete="off" aria-label="Câu hỏi về các nhóm Zalo" placeholder="Gõ câu hỏi về các nhóm"><button type="submit" class="dna-nut hm-nut-chinh">Hỏi</button></div>'
    +'<div class="bv-hang" role="group" aria-label="Câu hỏi hay dùng">'+ZMAU.map(c=>'<button type="button" class="dna-chip" data-lam="mau">'+c+'</button>').join('')+'</div></form>'
    +'<section class="dna-the" aria-label="Trả lời của trợ lý Zalo" id="tlz-tra-o" hidden><ul class="m-tro-ly-zalo-tra" id="tlz-tra" role="log"></ul></section>',
  'kich-hoat':'<div id="tlz-kh-rong"></div><form class="dna-the" id="tlz-kh-f" hidden><label class="bv-nhan">Nhóm Zalo chưa kích hoạt<select class="bv-o" id="tlz-nhom"></select></label>'
    +'<label class="bv-nhan">Xã, phường, đặc khu<input class="bv-o" id="tlz-xa" type="text" maxlength="60" autocomplete="off" placeholder="Gõ tên, gõ không dấu cũng được"></label>'
    +'<div class="bv-hang" id="tlz-goi" role="group" aria-label="Chọn đúng xã, phường" hidden></div><p class="bv-canh" id="tlz-kh-loi" role="alert"></p>'
    +'<div class="bv-hang"><button type="submit" class="dna-nut hm-nut-chinh">Kích hoạt</button></div></form>'
    +'<p class="bv-phu" id="tlz-da"></p>'};
const VE={
  ''(q,z,now){const tt=ZTT[z.tt]||['cho','Chưa rõ tình trạng'],mat=z.tt!=='nghe',ds=z.canh||[];
    HM.dat(q('tlz-tt'),HM.tp.the('var(--dna-'+tt[0]+')','Trợ lý Zalo','<p class="bv-t">'+tt[1]+(mat&&z.tu?' từ '+zLuc(z.tu,now)+', đã '+HM.dai(now-z.tu):'')+'</p>'
      +(mat?'<p>Trợ lý chưa nhận được tin. '+ZE(z.lam||'')+'</p>':''),{song:!mat,phai:z.kiem?'kiểm lúc '+HM.gio(z.kiem):''}));
    HM.dat(q('tlz-canh-t'),'Cần để ý'+(ds.length?' ('+ds.length+')':''));
    HM.dat(q('tlz-canh'),ds.length?ds.map(c=>'<li><i class="dna-cham '+(c.muc==='loi'?'loi':'cho')+'" aria-hidden="true"></i><span>'+ZE(c.text)+(c.goi_y?'<small>'+ZE(c.goi_y)+'</small>':'')+'</span>'
      +(c.luc?'<small class="m-tro-ly-zalo-luc">'+zLuc(c.luc,now)+'</small>':'')+'</li>').join(''):'<li><span class="bv-phu">Không có gì cần để ý.</span></li>')},
  hoi(q){q('tlz-tra-o').hidden=!Z.hoi.length;
    HM.dat(q('tlz-tra'),Z.hoi.map(h=>'<li><b>'+ZE(h.q)+'</b><p>'+ZE(h.tl)+'</p>'+(h.nguon?'<small class="bv-phu">Nguồn: '+ZE(h.nguon)+'</small>':'')+'</li>').join(''))},
  'kich-hoat'(q,z){const nhom=z.nhom||[],cho=nhom.filter(n=>!n.xa),da=nhom.length-cho.length;
    q('tlz-kh-f').hidden=!cho.length;
    HM.dat(q('tlz-kh-rong'),cho.length?'':HM.tp.rong('nguoi','Không có nhóm nào chờ kích hoạt. Trợ lý vào nhóm mới thì nhóm hiện ở đây.'));
    HM.dat(q('tlz-nhom'),cho.map(n=>'<option value="'+ZE(n.ma)+'">'+ZE(n.ten)+'</option>').join(''));
    HM.dat(q('tlz-da'),da?'Đã kích hoạt '+da+' nhóm.':'')}};
function zVe(){const g=Z.goc;if(!g||!g.isConnected)return;const t=HM.api.ban(),z=zl(t),so=zSo(z),q=id=>g.querySelector('#'+id),than=q('tlz-than');
  HM.dat(q('tlz-the'),PHAN.map(p=>'<a class="dna-chip" href="#/man/tro-ly-zalo'+(p[0]?'/'+p[0]:'')+'"'+(p[0]===Z.phan?' aria-current="page"':'')+'>'+p[1]
    +(!p[0]&&so?'<b class="bv-dem">'+so+'</b><span class="bv-vh"> điều cần để ý</span>':'')+'</a>').join('')+(z&&z.mau?HM.tp.tt('cho','Dữ liệu mẫu'):''));
  than.hidden=!z;q('tlz-mat').hidden=!!z;if(!z)return;
  if(Z.ve!==Z.phan){Z.ve=Z.phan;than.innerHTML=KHUNG[Z.phan]}      /* khung của một phần dựng một lần, nên chữ đang gõ không mất khi trạng thái về */
  VE[Z.phan](q,z,t.now||Date.now()/1000)}
async function zHoi(mau){const g=Z.goc,o=g.querySelector('#tlz-q'),nut=g.querySelector('#tlz-hoi-f [type=submit]');
  if(nut.disabled)return;      /* đang chờ câu trước: bấm câu mẫu không gửi thêm câu thứ hai, không đổi chữ đang gõ */
  if(mau)o.value=mau;const c=o.value.trim();if(!c)return o.focus();
  const j=await HM.lam(nut,'tro-ly-zalo',{lenh:'hoi',q:c});if(!j)return;
  Z.hoi.unshift({q:c,tl:String(j.tl||'Trợ lý chưa trả lời được câu này.'),nguon:String(j.nguon||'')});Z.hoi.length=Math.min(Z.hoi.length,5);
  if(o.isConnected&&o.value.trim()===c)o.value='';zVe()}      /* trong lúc chờ đã gõ câu khác thì giữ câu đó */
/* gợi ý dưới ô tên, từ chữ thứ hai: nhiều nhất tám nơi khớp chữ đang gõ, bấm là điền đúng tên */
function zGoi(){const g=Z.goc,o=g.querySelector('#tlz-xa'),goi=g.querySelector('#tlz-goi'),ds=zBo(o.value).length>1?zXa(o.value):[],hien=ds.length>0&&ds[0]!==o.value.trim();
  goi.hidden=!hien;goi.innerHTML=hien?ds.slice(0,8).map(x=>'<button type="button" class="dna-chip" data-lam="xa">'+ZE(x)+'</button>').join('')
    +(ds.length>8?'<span class="bv-phu">và '+(ds.length-8)+' nơi nữa, gõ thêm chữ</span>':''):''}
async function zKichHoat(){const g=Z.goc,q=id=>g.querySelector('#'+id),s=q('tlz-nhom'),o=q('tlz-xa'),loi=q('tlz-kh-loi'),chu=o.value.trim();
  loi.textContent='';if(!chu){loi.textContent='Gõ tên xã, phường của nhóm này.';return o.focus()}
  const ds=Z.xa?zXa(chu):[chu];      /* chưa tải được tên xã thì gửi nguyên chữ gõ, công ty xét */
  if(ds.length!==1){loi.textContent=ds.length?'Có '+ds.length+' xã, phường khớp. Chọn một nơi, hay gõ thêm chữ.':'Không thấy xã, phường nào tên như vậy. Gõ lại tên.';return o.focus()}
  /* ma: nhóm nêu trong câu hỏi lại. Danh sách nhóm có đổi trong lúc hộp hỏi đang mở thì lệnh vẫn mang đúng nhóm đó, công ty xét */
  const xa=ds[0],ma=s.value,ten=s.options[s.selectedIndex].text,nut=q('tlz-kh-f').querySelector('[type=submit]');o.value=xa;zGoi();
  if(!await HM.hoi('Kích hoạt nhóm “'+ten+'” cho '+xa+'? Trợ lý sẽ trả lời trong nhóm này.','Kích hoạt'))return;
  if(await HM.lam(nut,'tro-ly-zalo',{lenh:'kich-hoat',nhom:ma,xa},'Đã kích hoạt nhóm “'+ten+'” cho '+xa+'.')&&o.isConnected&&o.value===xa)o.value=''}
HM.dangKy({ten:'tro-ly-zalo',nhan:'Trợ lý Zalo',them:true,thu:8,duoc:t=>!!zl(t),dem:t=>zSo(zl(t)),
  mount(goc,api,dh,tham){Z.goc=goc;Z.ve=null;
    goc.innerHTML='<div class="m-tro-ly-zalo bv-cot"><nav class="bv-khu" id="tlz-the" aria-label="Các phần của Trợ lý Zalo"></nav><div class="bv-cot" id="tlz-than"></div>'
      +'<p class="bv-phu" id="tlz-mat" hidden>Máy này chưa được mở phần Trợ lý Zalo.</p></div>';
    goc.addEventListener('submit',e=>{e.preventDefault();if(e.target.id==='tlz-hoi-f')zHoi();else zKichHoat()});
    goc.addEventListener('input',e=>{if(e.target.id==='tlz-xa')zGoi()});
    HM.bam(goc,{mau:b=>zHoi(b.textContent),
      xa:b=>{goc.querySelector('#tlz-xa').value=b.textContent;zGoi();goc.querySelector('#tlz-kh-loi').textContent='';goc.querySelector('#tlz-kh-f [type=submit]').focus()}});
    if(!Z.xa)api.doc('an-giang').then(j=>{if(j&&Array.isArray(j.xa)){Z.xa=j.xa.map(x=>String(x.ten||'')).filter(Boolean);if(Z.goc&&Z.goc.querySelector('#tlz-xa'))zGoi()}});
    this.doi(tham);this.bo=api.nghe(zVe)},
  doi(tham){Z.phan=PHAN.some(p=>p[0]===tham)?tham:'';zVe()},
  unmount(){this.bo&&this.bo();Z.goc=null}
});
/* ở mọi màn: trợ lý mất đăng nhập hay tắt thì báo một dòng, kể cả lúc vừa mở trang, trừ khi đang mở màn này
   (xét địa chỉ: lần báo đầu về trước khi vỏ mở màn, nên HM.dh.hien() lúc đó còn rỗng) */
let zTruoc='nghe';
HM.api.nghe(s=>{const z=zl(s&&s.tram);if(!z)return;
  if(z.tt!=='nghe'&&z.tt!==zTruoc&&!/^#\/man\/tro-ly-zalo/.test(location.hash))HM.bao('Trợ lý Zalo '+(z.tt==='tat'?'đang tắt':'mất đăng nhập')+'. Bấm Thêm, chọn Trợ lý Zalo để xem.',true,9000);
  zTruoc=z.tt});
