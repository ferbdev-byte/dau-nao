/* ================= host-moi/chuyen-dong.js: bộ vẽ và chuyển động dùng chung của app Host mới và trang Bàn Việc (B45) =================
   Một ngôn ngữ hình cho cả hai phía: đám hạt ấm ở tâm, nút tròn có chùm tia kiểu bồ công anh, nút thở và trôi, chốt sáng chạy trên đường nối,
   gợn sóng khi một nút có tin, loạt hạt bắn giữa tâm và một nút, số đếm lên. Bản đồ công ty (ban-do/ban-do.js) và bản đồ của một bàn
   (ban-viec/man/chinh.js) cùng gọi các hàm ở đây, mỗi bên tự giữ vòng vẽ của mình.
   Một "cảnh" D là đối tượng có: pos (toạ độ nút theo viewBox), nut, tia, lech, loe, tieu, muc (3 đủ … 0 không trôi), chu (chữ mờ trôi), ban (loạt hạt).
   Công tắc hiệu ứng nhớ theo trình duyệt (localStorage hm-hieu-ung=tat): mặc định bật. Không gọi máy chủ, không đọc trạng thái. */
HM.cd={
  MAU:['#fff4e6','#ffd9a8','#ff9f43','#ffb86b','#ffffff'],      /* màu hạt: trắng ấm tới cam */
  SANG:'#ffe6c4',                                                 /* màu chốt sáng chạy trên đường */
  hat:[],                                                         /* đám hạt ở tâm: trang trí, không phải số liệu */
  bat:()=>{try{return localStorage.getItem('hm-hieu-ung')!=='tat'}catch(e){return true}},
  dat:b=>{try{b?localStorage.removeItem('hm-hieu-ung'):localStorage.setItem('hm-hieu-ung','tat')}catch(e){}},
  em:p=>1-Math.pow(1-Math.max(0,Math.min(1,p)),3),               /* nhả chậm dần (ease-out bậc ba) */
  ngau:(i,j)=>{const x=Math.sin(i*78.233+j*12.9898)*43758.5453;return x-Math.floor(x)},      /* số giả ngẫu nhiên cố định theo chỉ số: chùm tia không nhảy giữa các lần vẽ */
  vua:(w,h,W,H)=>{const k=Math.min(w/W,h/H);return{k,ox:(w-W*k)/2,oy:(h-H*k)/2}},      /* SVG vẽ kiểu "vừa khung": tỉ lệ và lề để canvas khớp toạ độ */
  /* một chốt sáng ở vị trí u (0..1) trên đoạn a→b: mờ ở hai đầu, rõ ở giữa */
  chot:(x,ax,ay,bx,by,u,al,z)=>{x.globalAlpha=al*Math.sin(Math.PI*u);x.beginPath();x.arc(ax+(bx-ax)*u,ay+(by-ay)*u,z,0,6.283);x.fill()},
  /* gợn sóng lan ra quanh một điểm: tuoi 0..1, bán kính r0 → r1 */
  gon:(x,cx,cy,tuoi,r0,r1)=>{if(!(tuoi>=0&&tuoi<1))return;x.globalAlpha=(1-tuoi)*.8;x.strokeStyle='#ffd9a8';x.lineWidth=2*(1-tuoi)+.5;x.beginPath();x.arc(cx,cy,r0+(r1-r0)*tuoi,0,6.283);x.stroke()},
  /* khớp canvas với kích thước đang hiện (màn nét cao tối đa 2 lần) rồi xoá; trả {x, w, h} hay null khi chưa có chỗ vẽ */
  khung:c=>{const w=c.clientWidth,h=c.clientHeight;if(!w||!h)return null;const dp=Math.min(2,window.devicePixelRatio||1);
    if(c.width!==Math.round(w*dp)||c.height!==Math.round(h*dp)){c.width=Math.round(w*dp);c.height=Math.round(h*dp)}
    const x=c.getContext('2d');x.setTransform(dp,0,0,dp,0,0);x.clearRect(0,0,w,h);return{x,w,h}},
  /* SVG của một nút: đường nối từ tâm, chùm tia (mỗi tia một thứ thật: {lop, ten, r}), quầng sáng, vòng tròn, chữ hay hình bên trong.
     o: {i, a (góc), x, y, cx, cy, mau, dong (đang có việc), chu, trong (SVG thay cho chữ), tia, r (bán kính vòng, mặc định 18),
         dai (hệ số chiều dài tia, mặc định r/18: vòng lớn mà cần tia ngắn thì đặt nhỏ hơn), lop} */
  svgNut(o){const f=n=>n.toFixed(1),n=Math.min(30,o.tia.length),sp=n>1?Math.min(.5,(o.xoe||4.4)/n):0,R=o.r||18;      /* xoe: chùm tia xoè rộng nhất bao nhiêu radian (B62: Bàn Việc bó chùm lại để tia không chạm nhãn chữ) */
    let s='<g class="bd-nut'+(o.dong?' dong':'')+(o.lop?' '+o.lop:'')+'" data-i="'+o.i+'" style="--mau:'+o.mau+'"><line class="bd-tia" x1="'+o.cx+'" y1="'+o.cy+'" x2="'+f(o.x)+'" y2="'+f(o.y)+'"/>'
      +'<g class="bd-chum">';
    for(let j=0;j<n;j++){const t=o.tia[j],b=o.a+(j-(n-1)/2)*sp,d=(48+56*HM.cd.ngau(o.i,j))*(o.dai||R/18),px=o.x+d*Math.cos(b),py=o.y+d*Math.sin(b);
      s+='<g class="bd-ra"><line class="bd-soi" x1="'+f(o.x)+'" y1="'+f(o.y)+'" x2="'+f(px)+'" y2="'+f(py)+'"/><circle class="bd-diem '+t.lop+'" cx="'+f(px)+'" cy="'+f(py)+'" r="'+t.r+'"><title>'+HM.esc(t.ten)+'</title></circle></g>'}
    return s+'</g><circle class="bd-quang" cx="'+f(o.x)+'" cy="'+f(o.y)+'" r="'+R*5/3+'"/><circle class="bd-vong" cx="'+f(o.x)+'" cy="'+f(o.y)+'" r="'+R+'"/>'
      +(o.trong||'<text class="bd-so-nut" x="'+f(o.x)+'" y="'+f(o.y+4)+'">'+o.chu+'</text>')+'</g>'},
  /* gom phần tử để thở sau mỗi lần vẽ đồ thị: mỗi tia một tần số 0,3-0,8 Hz, một pha, một biên độ 8-20% chiều dài (số cố định theo chỉ số) */
  gan(D,sao){const DO={ky:.7,chung:.45,tep:.75},ng=HM.cd.ngau;D.nut=[];D.tia=[];if(!sao)return;      /* DO: độ mờ gốc của chấm theo loại (khớp ban-do.css); nhịp nháy nhân lên */
    sao.querySelectorAll('.bd-nut').forEach((g,i)=>{const p=D.pos[i],n={g,dong:g.classList.contains('dong'),tia:g.querySelector('.bd-tia'),vong:g.querySelector('.bd-vong'),quang:g.querySelector('.bd-quang'),ra:[]};
      n.r=+n.quang.getAttribute('r')*.6;      /* bán kính gốc của vòng: quầng không đổi cỡ, vòng thì đang thở */
      g.querySelectorAll('.bd-ra').forEach((e,j)=>{const c=e.lastElementChild,k=/matrix\(([\d.]+)/.exec(e.getAttribute('transform')||''),r={e,c,x:p[0],y:p[1],dx:+c.getAttribute('cx')-p[0],dy:+c.getAttribute('cy')-p[1],s:k?+k[1]:1,
        o:DO[c.classList[1]]||1,
        f:6.283*(.3+.5*ng(i+7,j)),ph:6.283*ng(i,j+31),a:.08+.12*ng(i+3,j+5),f2:6.283*(.2+.6*ng(i+11,j)),ph2:6.283*ng(j,i+13)};n.ra.push(r);D.tia.push(r)});
      D.nut.push(n)})},
  /* nhịp thở mỗi khung: nút trôi tự nhiên (tổng sóng lệch tần, không quay tròn), vòng nút và quầng sáng phồng xẹp, mỗi tia dài ngắn riêng.
     Hạ bậc: 1 chỉ một phần ba số tia thở, 0 không trôi không thở tia; nút vẫn thở */
  tho(D,t,CX,CY){const q=t/1000,troi=D.muc>0;
    D.nut.forEach((n,i)=>{const dx=troi?5*Math.sin(q*.23+i*1.7)+3*Math.sin(q*.61+i*4.1):0,dy=troi?5*Math.sin(q*.19+i*2.9)+3*Math.sin(q*.53+i*.7):0;D.lech[i]=[dx,dy];
      n.g.setAttribute('transform','translate('+dx.toFixed(2)+' '+dy.toFixed(2)+')');n.tia.setAttribute('x1',(CX-dx).toFixed(2));n.tia.setAttribute('y1',(CY-dy).toFixed(2));
      const tieu=i===D.tieu,tuoi=(t-(D.loe[i]||-1e9))/1400,loe=tuoi<1?1-tuoi:0;
      n.vong.setAttribute('r',(n.r*(1+(tieu?.045:.025)*Math.sin(q*(tieu?2.2:1.5)+i*1.3))+4*loe).toFixed(2));
      n.quang.style.opacity=(Math.min(.9,.1+.08*Math.sin(q*1.05+i*2.1)+(tieu?.14:0)+.6*loe).toFixed(3))});      /* style, không phải thuộc tính: CSS của lớp đè thuộc tính trình bày SVG */
    if(troi)D.tia.forEach((r,j)=>{if(D.muc<2&&j%3)return;const s=1+r.a*Math.sin(q*r.f+r.ph);r.s=s;
      r.e.setAttribute('transform','matrix('+s.toFixed(4)+' 0 0 '+s.toFixed(4)+' '+(r.x*(1-s)).toFixed(2)+' '+(r.y*(1-s)).toFixed(2)+')');
      r.c.style.opacity=(r.o*(.55+.45*Math.sin(q*r.f2+r.ph2))).toFixed(2)})},
  /* lớp canvas phía sau đồ thị: chữ mờ trôi, đám hạt ở tâm, chốt sáng trên đường, gợn sóng, loạt hạt đang bay */
  veHat(D,c,t,W,H,CX,CY){const kh=HM.cd.khung(c);if(!kh)return;const x=kh.x,w=kh.w,h=kh.h,K=HM.cd.vua(w,h,W,H),cx=K.ox+CX*K.k,cy=K.oy+CY*K.k,q=t/1000,P=HM.cd.chot;
    x.font='10px ui-monospace,Consolas,monospace';x.fillStyle='rgba(255,255,255,.075)';      /* chữ mờ tên việc và kỹ năng thật, trôi lên chậm ở hai dải */
    (D.chu||[]).forEach((s,i)=>{x.fillText(s,(i%2?w*.7:w*.03)+(i*29%40),((i*57-q*5)%h+h)%h)});
    const th=.5+.5*Math.sin(q*1.2566);      /* đám mây tâm thở chu kỳ 5 giây: dày lại, nở ra rồi thưa */
    HM.cd.hat.forEach((p,i)=>{if(D.muc<3&&i%3)return;const a=p.a+q*(p.v+.35/(p.r+10)),r=p.r*K.k*(.9+.12*th)*(1+.05*Math.sin(q*.4+p.f));      /* hạt trong quay nhanh hơn hạt ngoài: xoáy xoắn; hạ bậc: một phần ba số hạt */
      const nh=Math.sin(q*p.n*2.3+p.f*7)>.985,s=nh?p.s*1.8:p.s;      /* thỉnh thoảng một hạt nháy */
      x.globalAlpha=nh?1:p.o*(.45+.55*Math.sin(q*p.n+p.f))*(.55+.45*th);x.fillStyle=p.m;x.fillRect(cx+r*Math.cos(a)-s/2,cy+r*Math.sin(a)-s/2,s,s)});
    /* chốt sáng chạy trên đường: tâm ra nút, nút ra đầu tia khi nút có việc đang làm hay vừa có tin; im thì một chốt chậm */
    const noi=i=>{const l=D.lech[i]||[0,0];return[K.ox+(D.pos[i][0]+l[0])*K.k,K.oy+(D.pos[i][1]+l[1])*K.k]};
    x.fillStyle=HM.cd.SANG;
    D.nut.forEach((n,i)=>{const [nx,ny]=noi(i),tuoi=(t-(D.loe[i]||-1e9))/1400,hd=n.dong||tuoi<4,so=hd?(D.muc>2?3:1):1;
      for(let k=0;k<so;k++)P(x,cx,cy,nx,ny,(q/(hd?1.6:4.5)+k/so+i*.37)%1,hd?.95:.45,hd?2.2:1.5);
      if(hd)n.ra.forEach((r,j)=>{if(j%4!==Math.floor(q)%4)return;P(x,nx,ny,nx+r.dx*r.s*K.k,ny+r.dy*r.s*K.k,(q*1.1+j*.13)%1,.85,1.4)});
      HM.cd.gon(x,nx,ny,tuoi,(n.r+2)*K.k,(n.r+48)*K.k)});
    /* loạt hạt đang bay giữa tâm và một nút (HM.cd.ban): lệch nhẹ hai bên đường, tới nơi thì nơi đó gợn sóng */
    if(D.ban&&D.ban.length){x.fillStyle=HM.cd.SANG;D.ban=D.ban.filter(b=>{const u=(t-b.t0)/b.dai;if(u<0)return true;if(u>=1||!D.pos[b.i]){if(b.xong)b.xong();return false}
      const [nx,ny]=noi(b.i),e=HM.cd.em(u)*.35+u*.65,p=b.huong>0?e:1-e,d=Math.hypot(nx-cx,ny-cy)||1,s=b.lech*Math.sin(Math.PI*u);
      x.globalAlpha=Math.min(1,.35+Math.sin(Math.PI*u));x.beginPath();x.arc(cx+(nx-cx)*p-(ny-cy)/d*s,cy+(ny-cy)*p+(nx-cx)/d*s,b.z,0,6.283);x.fill();return true})}
    HM.cd.gon(x,cx,cy,(t-(D.loeTam||-1e9))/1400,26*K.k,96*K.k);
    x.globalAlpha=1},
  /* bắn một loạt hạt giữa tâm và nút i: huong 1 từ tâm ra nút, -1 từ nút về tâm; tới nơi thì nơi đó lóe sáng rồi gọi xong().
     Hiệu ứng tắt hay trang ẩn thì chỉ gọi xong(): việc thật không bao giờ chờ hình. */
  ban(D,i,huong,xong,so){const kt=()=>{const t=performance.now();if(huong>0)D.loe[i]=t;else D.loeTam=t;if(xong)try{xong()}catch(e){HM.baoLoi(e,'chuyển động')}};
    if(!HM.cd.bat()||document.hidden||!D.nut[i]){kt();return}
    const t=performance.now(),n=so||7;D.ban=D.ban||[];
    for(let j=0;j<n;j++)D.ban.push({i,t0:t+j*85,dai:900+j*20,huong,lech:(j%2?-1:1)*(2+j%3*2),z:j?1.6+(j%3)*.5:3,xong:j===n-1?kt:null})},
  /* số trong một phần tử đếm lên tới giá trị mới trong 0,8 giây; data-so giữ ngay số thật (bài kiểm và mã khác đọc ở đó) */
  demSo(el,den){den=Number(den)||0;const co=el.dataset.so!==undefined,tu=Number(el.dataset.so);el.dataset.so=String(den);
    if(!co||!HM.cd.bat()||tu===den){el.textContent=String(den);return}
    const t0=performance.now(),buoc=t=>{if(el.dataset.so!==String(den))return;const p=(t-t0)/800;el.textContent=String(Math.round(tu+(den-tu)*HM.cd.em(p)));if(p<1)requestAnimationFrame(buoc)};requestAnimationFrame(buoc)}
};
for(let i=0;i<820;i++){const u=Math.random();HM.cd.hat.push({r:Math.sqrt(-2*Math.log(1-u*.997))*72,a:Math.random()*6.283,v:(Math.random()-.5)*.05+.012,
  s:.8+Math.random()*1.8,o:.35+Math.random()*.6,n:.5+Math.random()*2,f:Math.random()*6.283,m:HM.cd.MAU[i%5]})}
