# -*- coding: utf-8 -*-
"""B62: Bàn Việc và app Host vừa mọi màn laptop, PC. Mở trang thật trong trình duyệt không cửa sổ rồi đổi khung nhìn qua cả ma trận
(cỡ cửa sổ, mức phóng to của trình duyệt, "Chữ to hơn"), ở mỗi ô so hộp bao của các phần tử thật:
không cuộn ngang, không phần tử nào thò ra ngoài khung, không chữ bị cắt, không hai khối hay hai chỗ bấm đè nhau, nhãn IN HOA của bản đồ
không đè tia, vòng tròn, thẻ bên; Bàn Việc thêm: chữ từ 16 px, chỗ bấm từ 44 px, màn thấp vẫn thấy ô hỏi trợ lý và thẻ Cần bạn làm.

CI đo mọi màn của Bàn Việc và của app Host (bản mô phỏng) trên ma trận gọn (ma_tran).
Đặt DO_B62=<thư mục> để đo đủ ma trận và chụp ảnh từng màn vào đó
(b62-<màn>-<rộng>x<cao>.png, kèm một ảnh ghép lưới cho mỗi màn, một tệp .txt liệt kê chỗ hỏng); DO_B62_TEN=<tiền tố> đổi tiền tố tên ảnh (vd b62-truoc);
DO_B62_CHU=<phông> ép trang sang phông khác (máy CI Linux không có phông của Windows, chữ rộng hơn: thử bằng Verdana trước khi đẩy).
Không có trình duyệt thì bỏ qua."""
import base64

from khung import *  # noqa: F401,F403
import test_giao_dien as gd
from test_ban_viec_moi import BOC, DRIVE_MOT, DRIVE_SAI, KY_NANG, TEN_CHUAN, TEP_CHUAN, TL_CHUA

# khung nhìn (CSS px, đã trừ thanh tác vụ và viền cửa sổ): laptop 1280 và 1366, 1440, 1920×1080 ở Windows 125% và 150%, 1600, 1920, 2560, siêu rộng, hai cửa sổ thu nhỏ
KHUNG_NHIN = ((1280, 649), (1366, 657), (1440, 789), (1536, 735), (1280, 632), (1600, 789), (1920, 969), (2560, 1329), (3440, 1329), (1024, 640), (820, 600))
PHONG = (1, 1.25, 1.5)          # mức phóng to của trình duyệt: khung nhìn CSS nhỏ đi đúng bấy nhiêu lần
RA = os.environ.get('DO_B62', '')
TEN_ANH = os.environ.get('DO_B62_TEN', 'b62')
CHU = os.environ.get('DO_B62_CHU', '')      # ép cả trang sang một phông khác (vd Verdana, rộng như phông của máy CI Linux) để thử trước khi đẩy


def ma_tran(du=bool(RA)):
    """Các ô phải đạt: (rộng, cao, phóng, chữ to). du: đủ 11 × 3 × 2 ô; không thì ma trận gọn cho CI: đủ mười một cỡ ở 100%,
    hai cỡ laptop phổ biến nhất ở mọi mức phóng và Chữ to hơn, cùng các ô từng hỏng (màn thấp có Chữ to hơn, cửa sổ nhỏ phóng 150%)."""
    if du:
        return [(w, h, z, c) for w, h in KHUNG_NHIN for z in PHONG for c in (False, True)]
    return ([(w, h, 1, False) for w, h in KHUNG_NHIN]
            + [(w, h, z, c) for w, h in ((1366, 657), (1536, 735)) for z in PHONG for c in (False, True) if z != 1 or c]
            + [(1280, 649, 1, True), (1280, 632, 1, True), (1920, 969, 1.5, True), (1920, 969, 1, True), (1024, 640, 1, True), (820, 600, 1.5, True), (3440, 1329, 1, True)])


# Đo màn đang mở. o: {thay: [bộ chọn phải nằm trọn trong khung nhìn], catDuoc: bộ chọn chữ được phép cắt bằng dấu ba chấm,
# cuon: bộ chọn được phép có thanh cuộn ngang riêng, duBam: hai chỗ bấm được lấn nhau mấy px, chu: đo cỡ chữ và chỗ bấm (Bàn Việc)}
DO = r"""(function(o){
var W=innerWidth,H=innerHeight,ra=[],G=document.querySelector('.hm'),man=document.getElementById('hm-man'),chinh=document.getElementById('hm-chinh'),coMan=man&&!man.hidden;
var hop=function(e){var r=e.getBoundingClientRect();return{l:r.left,t:r.top,r:r.right,b:r.bottom,w:r.width,h:r.height}};
var hien=function(e){if(!e.getClientRects().length||e.matches('.vh')||(e.checkVisibility&&!e.checkVisibility()))return false;var s=getComputedStyle(e);return s.visibility!=='hidden'&&+s.opacity>.01};      /* .vh: nhãn chỉ cho trình đọc màn hình; checkVisibility: nội dung <details> đang đóng */
var ten=function(e){return e.tagName.toLowerCase()+(e.id?'#'+e.id:'')+(typeof e.className==='string'&&e.className.trim()?'.'+e.className.trim().split(/\s+/).slice(0,2).join('.'):'')+' "'+(e.textContent||e.placeholder||'').trim().replace(/\s+/g,' ').slice(0,24)+'"'};
var de=function(a,b,du){return Math.min(a.r,b.r)-Math.max(a.l,b.l)>du&&Math.min(a.b,b.b)-Math.max(a.t,b.t)>du};
var catBoi=function(e){for(var p=e.parentElement;p&&p!==document.documentElement;p=p.parentElement){if(getComputedStyle(p).overflowX!=='visible')return p}return null};
var trong=function(e){return !coMan||!chinh.contains(e)};          /* màn phủ đang mở: trang chính nằm dưới, không xét */
var tat=[].filter.call(G.querySelectorAll('*'),function(e){return trong(e)&&hien(e)&&!(e.closest('svg')&&e.tagName.toLowerCase()!=='svg')});
var chuRieng=function(e){return [].some.call(e.childNodes,function(n){return n.nodeType===3&&n.textContent.trim()})};
/* 1. cuộn ngang */
var D=document.documentElement;if(D.scrollWidth>W+1)ra.push('cuộn ngang cả trang: '+D.scrollWidth+' > '+W);
tat.forEach(function(e){var s=getComputedStyle(e);if((s.overflowX==='auto'||s.overflowX==='scroll')&&e.scrollWidth>e.clientWidth+1&&!(o.cuon&&e.matches(o.cuon)))ra.push('cuộn ngang trong '+ten(e)+': '+e.scrollWidth+' > '+e.clientWidth)});
/* 2. thò ra ngoài khung nhìn theo chiều ngang (phần tử nằm trong khối tự cắt hay tự cuộn thì khối đó chịu) */
var ngoai=[];tat.forEach(function(e){var r=hop(e);if(r.w<1||r.h<1||(r.r<=W+1&&r.l>=-1)||catBoi(e))return;if(ngoai.some(function(p){return p.contains(e)}))return;ngoai.push(e);
  ra.push('thò ngoài khung: '+ten(e)+' '+Math.round(r.l)+'..'+Math.round(r.r)+' / '+W)});
/* 3. chữ bị cắt: khối có chữ mà tự cắt (overflow khác visible, không cuộn) */
tat.forEach(function(e){if(!chuRieng(e)||(o.catDuoc&&e.matches(o.catDuoc)))return;var s=getComputedStyle(e);
  if((s.overflowX==='hidden'||s.overflowX==='clip')&&e.scrollWidth>e.clientWidth+1)ra.push('chữ bị cắt ngang: '+ten(e));
  if((s.overflowY==='hidden'||s.overflowY==='clip')&&e.scrollHeight>e.clientHeight+1)ra.push('chữ bị cắt dọc: '+ten(e))});
var noi=function(e){for(var p=e;p&&p!==G;p=p.parentElement){var s=getComputedStyle(p),c=s.position;if((c==='fixed'&&p!==man&&!p.matches('.hm-tren'))||(c==='absolute'&&+s.zIndex>=10))return true}return false};      /* bảng nổi (thẻ trả lời, bảng Thêm, dòng báo) đo riêng */
/* nút, ô nhập thò ra ngoài thẻ chứa nó */
tat.forEach(function(e){if(!e.matches('button,a.dna-nut,input,select,textarea,.dna-chip'))return;var t=e.parentElement.closest('.dna-the,.hm-the,.hm-tren,.bv-moi');if(!t||getComputedStyle(e).position==='absolute'||noi(e)!==noi(t))return;
  var a=hop(e),b=hop(t);if(a.r>b.r+1||a.l<b.l-1)ra.push('thò ngoài thẻ: '+ten(e)+' trong '+ten(t))});
/* 4. khối đè khối, chỗ bấm đè chỗ bấm */
var K=tat.filter(function(e){return e.matches('.dna-the,.hm-the,.hm-so,.hm-tren,.bv-moi,.bv-lau,.hm-loi,.hm-mat,.m-chinh-dau,.hm-man-dau,.bd-vao,.bd-duoi>section')&&!noi(e)});
K=K.filter(function(e){return !K.some(function(p){return p!==e&&p.contains(e)})});
for(var i=0;i<K.length;i++)for(var j=i+1;j<K.length;j++)if(de(hop(K[i]),hop(K[j]),1))ra.push('khối đè nhau: '+ten(K[i])+' × '+ten(K[j]));
var B=tat.filter(function(e){return e.matches('button,a[href],input:not([type=file]):not([type=hidden]),select,textarea,summary')&&hop(e).w>0});
for(i=0;i<B.length;i++)for(j=i+1;j<B.length;j++){if(B[i].contains(B[j])||B[j].contains(B[i])||noi(B[i])!==noi(B[j]))continue;
  var l1=B[i].closest('label'),l2=B[j].closest('label');if(l1&&l1===l2)continue;
  if(de(hop(B[i]),hop(B[j]),o.duBam==null?2:o.duBam))ra.push('chỗ bấm đè nhau: '+ten(B[i])+' × '+ten(B[j]))}
/* bảng nổi phải nằm trọn trong khung nhìn theo chiều ngang */
tat.forEach(function(e){if(getComputedStyle(e).position!=='fixed'||e===man||e.matches('.hm-tren'))return;var r=hop(e);if(r.l<-1||r.r>W+1)ra.push('bảng nổi thò ngoài khung: '+ten(e))});
/* 5. bản đồ: nhãn IN HOA không đè nhãn khác, vòng tròn khác, thẻ bên, tia; vòng tròn và lõi không nằm dưới thẻ bên */
[].forEach.call(G.querySelectorAll('.bd-zoom'),function(z){if(!trong(z)||!hien(z))return;var sv=z.querySelector('svg');if(!sv)return;
  var nhan=[].filter.call((z.closest('.bd-giua')||z).querySelectorAll('.m-chinh-nhan,.bd-ten b'),hien),the=K.filter(function(e){return e.matches('.dna-the,.hm-the')}),
    vong=[].map.call(sv.querySelectorAll('.bd-vong'),function(c){return{i:c.parentNode.dataset.i,h:hop(c)}}),loi=sv.querySelector('.bd-troi>circle');
  var chu=function(e){var r=hop(e),s=getComputedStyle(e);return{l:r.l+parseFloat(s.paddingLeft),r:r.r-parseFloat(s.paddingRight),t:r.t+parseFloat(s.paddingTop),b:r.b-parseFloat(s.paddingBottom)}};
  var co=function(h,k){var x=(h.r-h.l)*(1-k)/2,y=(h.b-h.t)*(1-k)/2;return{l:h.l+x,r:h.r-x,t:h.t+y,b:h.b-y}};
  if(loi)vong.push({i:'loi',h:co(hop(loi),.5)});
  nhan.forEach(function(a,x){var ha=chu(a);
    nhan.forEach(function(b,y){if(y>x&&de(ha,chu(b),0))ra.push('nhãn đè nhãn: '+ten(a)+' × '+ten(b))});
    the.forEach(function(t){if(de(ha,hop(t),0))ra.push('nhãn đè thẻ: '+ten(a)+' × '+ten(t))});
    vong.forEach(function(v){if(v.i!==a.dataset.i&&!(v.i==='loi'&&a.dataset.i==='-1')&&de(ha,v.h,0))ra.push('nhãn đè vòng tròn: '+ten(a)+' × vòng '+v.i)});
    var dem=0;[].forEach.call(sv.querySelectorAll('line.bd-tia,line.bd-soi'),function(d){var m=d.getScreenCTM();if(!m||!hien(d))return;
      var x1=+d.getAttribute('x1'),y1=+d.getAttribute('y1'),x2=+d.getAttribute('x2'),y2=+d.getAttribute('y2');
      for(var k=0;k<=40;k++){var px=x1+(x2-x1)*k/40,py=y1+(y2-y1)*k/40,sx=m.a*px+m.c*py+m.e,sy=m.b*px+m.d*py+m.f;if(sx>ha.l&&sx<ha.r&&sy>ha.t&&sy<ha.b){dem++;return}}});
    if(dem)ra.push('nhãn đè tia: '+ten(a)+' ('+dem+' tia)')});
  [].forEach.call((z.closest('.bd-giua')||z).querySelectorAll('.bd-ten i'),function(t){if(!hien(t))return;var ht=hop(t);      /* mũi tên nối thẻ với bản đồ */
    nhan.forEach(function(a){if(de(chu(a),ht,0))ra.push('mũi tên thẻ đè nhãn: '+ten(a))});vong.forEach(function(v){if(de(v.h,ht,0))ra.push('mũi tên thẻ đè vòng tròn: vòng '+v.i)})});
  vong.forEach(function(v){the.forEach(function(t){if(de(v.h,hop(t),0))ra.push('thẻ đè vòng tròn: vòng '+v.i+' × '+ten(t))})})});
/* 6. phải thấy mà không cuộn */
(o.thay||[]).forEach(function(s){var e=document.querySelector(s);if(!e||!hien(e)){ra.push('không thấy '+s);return}var r=hop(e);if(r.t<-1||r.b>H+1||r.l<-1||r.r>W+1)ra.push('phải cuộn mới thấy '+s+': '+Math.round(r.t)+'..'+Math.round(r.b)+' / '+H)});
/* 7. Bàn Việc: chữ từ 16 px (nhãn IN HOA trang trí được nhỏ hơn), chỗ bấm cao từ 44 px */
if(o.chu){tat.forEach(function(e){if(e.closest('.dna-nhan,.m-chinh-nhan,svg')||!chuRieng(e))return;if(parseFloat(getComputedStyle(e).fontSize)<16)ra.push('chữ nhỏ hơn 16 px: '+ten(e))});
  B.forEach(function(e){var c=(e.type==='checkbox'||e.type==='radio')&&e.closest('label')||e;if(c.offsetHeight<44)ra.push('chỗ bấm thấp hơn 44 px: '+ten(e)+' '+c.offsetHeight)})}      /* ô đánh dấu: cả dòng nhãn là chỗ bấm */
return JSON.stringify(ra)})"""

HAI_KHUNG = "new Promise(function(r){requestAnimationFrame(function(){requestAnimationFrame(function(){setTimeout(r,0)})})})"
VIEC = {'cho': {'so': 2, 'ds': [{'ten': 'Soạn báo giá cho Thép Tuấn Phát'}, {'ten': 'Đối chiếu phiếu cân tháng 11 với sổ quỹ'}]},
        'lam': {'so': 1, 'ds': [{'ten': 'Rà hợp đồng mua phế liệu Hoà Phát'}]}, 'xong': {'so': 1, 'ds': [{'ten': 'Lập bảng công nợ'}]}}
DUYET = {'ds': [{'tep': 'd%d' % i, 'sha': 's%d' % i, 'ten': 'HD_ThepTuanPhat_2026-12-0%d.docx' % (i + 1), 'ban': 'Binh', 'n': 1, 'tu': 1796000000, 'xem': ['Hợp đồng mua bán phế liệu số %d' % i]}
                for i in range(3)], 'so_lay': [{'ten': 'BG_KhachB_2026-12-01.xlsx', 'ban': 'Binh', 'luc': 1796000000, 'cach': 'tu-dong'}]}
SEP = {'sep': True, 'ban': ['Binh', 'Chi', 'Dung'], 'nhan': [], 'gui': [{'ma': 'sd-1', 'ten': 'HD_ThepTuanPhat_2026-12-01.docx', 'den': ['Binh', 'Chi'], 'luc': 1796000000, 'han': '2026-12-10',
                                                                       'viec': 'Xem và ký nháy', 'tt': [{'ban': 'Binh', 'xem': True}, {'ban': 'Chi'}]}], 'kho': [], 'tra': {}}
DAY = {'ten_chuan': TEN_CHUAN, 'ho_so': TEP_CHUAN, 'viec': VIEC, 'duyet': DUYET, 'sep_day': SEP, 'ban_moi': True, 'ban_moi_so': 107}
# B70: màn Quản lý dùng đúng bộ mẫu đầy của bản xem thử (cong-cu/do-b24/xem_quan_ly.py)
sys.path.insert(0, os.path.join(GOC, 'cong-cu', 'do-b24'))
import xem_quan_ly  # noqa: E402
import tin_mau  # noqa: E402
sys.path.insert(0, os.path.join(GOC, 'tram'))
import giao_dien  # noqa: E402
import tin_nhan  # noqa: E402
_QL = xem_quan_ly.mau_day(time.time())
GIAO_QL = {'ds': xem_quan_ly.ds_cua(_QL, 'Nhân viên A'), 'ql': _QL, 'cho_gui': [], 'tra': []}
# Màn của Bàn Việc: (tên, trạng thái thêm vào /api/state .tram, địa chỉ, mã chạy sau mỗi lần đổi khung, điều kiện đã vẽ xong, tuỳ chọn đo)
CHINH = {'thay': ['#bv-hoi', '#c-can']}
MAN_BV = (
    ('chinh', {'viec': VIEC, 'duyet': None}, '#/', '', "document.querySelector('#bd-sao .bd-nut')", CHINH),
    ('chinh-day', DAY, '#/', '', "!document.getElementById('c-dv').hidden&&!document.getElementById('bv-moi').hidden", {}),
    ('them', {'viec': VIEC}, '#/', "var b=document.getElementById('bv-them');if(b.getAttribute('aria-expanded')!=='true')b.click()", "!document.getElementById('bv-them-bang').hidden", {}),
    ('tra-loi', {'viec': VIEC, 'ten_chuan': TEN_CHUAN, 'ho_so': TEP_CHUAN},
     '#/', "if(document.getElementById('c-tra').hidden){var o=document.getElementById('c-tim-o');o.value='hop dong';o.form.requestSubmit()}", "!document.getElementById('c-tra').hidden", {}),
    ('chuan-bi-may', {'lo_drive': DRIVE_SAI, 'claude': TL_CHUA}, '#/', '', "document.querySelector('#hm-chinh .m-cai')", {}),
    ('mot-buoc', {'lo_drive': DRIVE_MOT, 'claude': TL_CHUA}, '#/', '', "document.querySelector('#cd-mot .hm-nut-chinh')", {}),     # B69: thẻ một lần bấm
    ('huong-dan', {'ten_chuan': TEN_CHUAN}, '#/man/huong-dan', '', "document.querySelector('#hm-man .m-hd-muc')", {}),
    ('huong-dan-bao-mat', {'ten_chuan': TEN_CHUAN}, '#/man/huong-dan/bao-mat', '', "document.querySelector('#hm-man .m-hd-muc')", {}),
    ('ky-nang', {'ky_nang': KY_NANG}, '#/man/ky-nang', '', "document.querySelector('#hm-man .m-kn')", {}),
    ('duyet', DAY, '#/man/duyet', '', "document.querySelector('#hm-man [data-lam]')", {}),
    ('viec', DAY, '#/man/viec', '', "!document.getElementById('hm-man').hidden", {}),
    ('quan-ly', {'giao': GIAO_QL, 'duyet': DUYET}, '#/man/quan-ly', '', "document.querySelector('#ql-so .m-ql-so')", {}),
    # B73: màn Tin nhắn với bộ mẫu của bản xem thử (tin_mau.py): danh sách người, rồi một cuộc trò chuyện đang mở
    ('tin-nhan-ds', {}, '#/man/tin-nhan', '', "document.querySelector('#tn-ds .m-tn-dong')", {}),
    ('tin-nhan', {}, '#/man/tin-nhan/n%3AB%C3%ACnh', '', "document.querySelector('#tn-tin .m-tn-b')&&document.querySelector('#tn-o')", {}),
    ('may-nay', {}, '#/man/may-nay', '', "!document.getElementById('hm-man').hidden", {}),
    ('phien-ban', {}, '#/man/phien-ban', '', "!document.getElementById('hm-man').hidden", {}),
    ('so-sach', {}, '#/man/so-sach', '', "!document.getElementById('hm-man').hidden", {}),
    ('an-giang', {}, '#/man/an-giang', '', "!document.getElementById('hm-man').hidden", {}),
)
# Màn của app Host (bản mô phỏng: số liệu ví dụ, không lệnh nào tới máy chủ)
MAN_HOST = ('', 'ban-tin', 'giao-viec', 'can-de-y', 'tai-lieu', 'ai-tai-lieu', 'tong-quan', 'bao-cao', 'an-giang', 'ke-toan', 'phong-ban/backup', 'ban-lam-viec/B%C3%A0n%20m%E1%BA%ABu%20An',
            'quan-ly', 'dinh-ky', 'nhat-ky', 'may-chu', 'mo-phong', 'suc-khoe')


class _Khung:
    """Phần chung của hai lớp: đổi khung nhìn, đo, chụp."""

    def cho(self, js, han=10):
        het = time.time() + han
        while not self.td.tinh('!!(' + js + ')'):
            if time.time() > het:
                self.fail('chờ quá %d giây: %s' % (han, js))
            time.sleep(0.05)

    def khung_nhin(self, w, h, z):
        self.td.gui('Emulation.setDeviceMetricsOverride', width=round(w / z), height=round(h / z), deviceScaleFactor=z, mobile=False)

    def chup(self, ten, w, h, z, to):
        if not RA:
            return
        os.makedirs(RA, exist_ok=True)
        duoi = ('-p%d' % round(z * 100) if z != 1 else '') + ('-chu-to' if to else '')
        p = os.path.join(RA, '%s-%s-%dx%d%s.png' % (TEN_ANH, ten, w, h, duoi))
        with open(p, 'wb') as f:
            f.write(base64.b64decode(self.td.gui('Page.captureScreenshot', format='png')['data']))
        self.anh.setdefault(ten, []).append((os.path.basename(p), '%d×%d%s%s' % (w, h, ' · phóng %d%%' % round(z * 100) if z != 1 else '', ' · chữ to' if to else '')))

    def ghep(self):
        """Một ảnh ghép lưới cho mỗi màn (các ô 100%, chữ thường và chữ to), dựng bằng chính trình duyệt: không cần thư viện ảnh."""
        for ten, ds in self.anh.items():
            o = ''.join('<figure><img src="%s"><figcaption>%s</figcaption></figure>' % a for a in ds if 'phóng' not in a[1])
            trang = os.path.join(RA, '%s-%s-luoi.html' % (TEN_ANH, ten))
            with open(trang, 'w', encoding='utf-8') as f:
                f.write('<!doctype html><meta charset="utf-8"><style>body{margin:0;padding:16px;background:#222;color:#eee;font:14px sans-serif;display:grid;grid-template-columns:repeat(4,1fr);gap:12px}'
                        'figure{margin:0}img{width:100%;display:block;border:1px solid #555}figcaption{padding:4px 0}</style>' + o)
            self.td.gui('Emulation.setDeviceMetricsOverride', width=2400, height=1400, deviceScaleFactor=1, mobile=False)
            self.td.gui('Page.navigate', cho='Page.loadEventFired', url='file:///' + trang.replace(os.sep, '/'))
            self.td.tinh("Promise.all([].map.call(document.images,function(i){return i.decode().catch(function(){})})).then(function(){return 1})")
            with open(trang[:-5] + '.png', 'wb') as f:
                f.write(base64.b64decode(self.td.gui('Page.captureScreenshot', format='png', captureBeyondViewport=True)['data']))
            os.remove(trang)

    def bao(self, loi):
        if RA:
            with open(os.path.join(RA, '%s-%s.txt' % (TEN_ANH, type(self).__name__)), 'w', encoding='utf-8') as f:
                f.write('\n'.join(loi) + '\n')
        self.assertEqual(loi, [], '%d chỗ hỏng:\n%s' % (len(loi), '\n'.join(loi[:60])))


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
@unittest.skipUnless(gd.TRINH_DUYET, 'không có Chrome, Chromium hay Edge trên máy này')
class B62BanViec(_Khung, unittest.TestCase):

    def dat(self, them):
        self.td.tinh('window.__them=%s;HM.api.hoiNgay().then(function(){return 1})' % json.dumps(them, ensure_ascii=False))

    def test_moi_man_moi_khung_nhin(self):
        url = ban_viec_thu(self, 'du-man')
        giao_dien.S['tin_nhan'] = tin_nhan.TinNhan(giao_dien.S['thu_muc'], gui=tin_mau.mau().kenh)      # B73: máy chủ nhắn tin mẫu, không gọi mạng
        td = self.td = TrinhDuyet('thuong', '1366x768')
        self.addCleanup(td.dong)
        self.anh, loi = {}, []
        td.den(url)
        td.tinh("localStorage.setItem('bv-hd','1');localStorage.setItem('bv-tour-tat','1');localStorage.setItem('hm-hieu-ung','tat')")     # không hộp hướng dẫn lần đầu (cả hộp từng bước B131: nó cuộn màn tới nút nó chỉ giữa lúc đo); bản đồ đứng yên để hai lần đo cho cùng một kết quả
        td.tai_lai()
        self.cho("document.querySelector('#bd-sao .bd-nut')")
        td.tinh(BOC)
        if CHU:
            td.tinh("document.head.insertAdjacentHTML('beforeend','<style>*{font-family:'+%s+'!important}</style>')" % json.dumps(CHU))
        for ten, them, hash_, moi_lan, xong, o in MAN_BV:
            td.tinh("location.hash='#/'")
            self.dat(them)
            self.cho("!!document.querySelector('#hm-chinh .m-cai')===%s" % ('true' if 'lo_drive' in them else 'false'))      # trang chính đã đổi xong giữa Chuẩn bị máy và bản đồ rồi mới mở màn
            td.tinh("location.hash=%s" % json.dumps(hash_))
            for w, h, z, to in ma_tran():
                self.khung_nhin(w, h, z)
                td.tinh("document.getElementById('bv').classList.toggle('chu-to',%s);dispatchEvent(new Event('resize'));%s;%s" % ('true' if to else 'false', moi_lan or '0', HAI_KHUNG))
                self.cho(xong)
                td.tinh("scrollTo(0,0);document.getElementById('hm-man').scrollTop=0;" + HAI_KHUNG)
                tuy = dict(o, chu=True, catDuoc='.hm-logo small,.hm-logo b')
                c = z * (1.15 if to else 1)      # "Chữ to hơn" phóng cả trang 1,15 lần: trang chỉ còn chừng ấy chỗ
                if w / c < 1100 or h / c < 520:
                    tuy.pop('thay', None)      # trang hẹp dưới 1100 px đã xếp thẻ dưới bản đồ, hay cửa sổ quá thấp: phải cuộn là đúng
                kq = json.loads(td.tinh(DO + '(%s)' % json.dumps(tuy)))
                loi += ['%s %dx%d phóng %d%%%s: %s' % (ten, w, h, round(z * 100), ' chữ to' if to else '', x) for x in kq]
                self.chup(ten, w, h, z, to)
            td.tinh("var b=document.getElementById('bv-them');if(b&&b.getAttribute('aria-expanded')==='true')b.click();var d=document.querySelector('[data-lam=dong-tra]');if(d)d.click()")
        self.assertEqual(td.loi, [], td.loi)
        if RA:
            self.ghep()
        self.bao(loi)


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
@unittest.skipUnless(gd.TRINH_DUYET, 'không có Chrome, Chromium hay Edge trên máy này')
class B62Host(_Khung, unittest.TestCase):

    def test_moi_man_moi_khung_nhin(self):
        td = self.td = TrinhDuyet('thuong', '1366x768')
        self.addCleanup(td.dong)
        self.anh, loi = {}, []
        td.den(BASE + '/host-moi?mo-phong=1')
        td.tinh("localStorage.setItem('hm-hieu-ung','tat')")
        td.tai_lai()
        self.cho("document.querySelector('#bd-sao .bd-nut')")
        if CHU:
            td.tinh("document.head.insertAdjacentHTML('beforeend','<style>*{font-family:'+%s+'!important}</style>')" % json.dumps(CHU))
        for man in MAN_HOST:
            ten = 'host-' + (man.split('/')[0] or 'ban-do')
            td.tinh("location.hash=%s" % json.dumps('#/man/' + man if man else '#/'))
            for w, h, z, to in ma_tran():
                if to:
                    continue      # "Chữ to hơn" là của Bàn Việc
                self.khung_nhin(w, h, z)
                td.tinh("dispatchEvent(new Event('resize'));" + HAI_KHUNG)
                self.cho("document.getElementById('hm-man').hidden===%s" % ('false' if man else 'true'))
                td.tinh("scrollTo(0,0);document.getElementById('hm-man').scrollTop=0;" + HAI_KHUNG)
                kq = json.loads(td.tinh(DO + '(%s)' % json.dumps({'catDuoc': '.hm-logo b,.hm-tim span,.bd-pb-dau .dna-nhan,.bd-pb-ds>span,.bd-qt li,.bd-vao-ds small'})))
                loi += ['%s %dx%d phóng %d%%: %s' % (ten, w, h, round(z * 100), x) for x in kq]
                self.chup(ten, w, h, z, to)
        self.assertEqual(td.loi, [], td.loi)
        if RA:
            self.ghep()
        self.bao(loi)
