# -*- coding: utf-8 -*-
"""App Host mới (B38-3, van-phong/src/host-moi): vỏ và bản đồ công ty. Mở /host-moi thật trong trình duyệt không cửa sổ (cùng cách với test_ban_do.py):
bản đồ đủ khối (đầu vào, đồ thị, thẻ nhóm, bảng điểm, cần duyệt, nhật ký, quy trình), bảng lệnh Ctrl K liệt kê màn, màn chưa có thì báo trong vỏ,
Esc về bản đồ, bớt chuyển động thì vòng vẽ đứng yên. Phần mã: chỉ api.js gọi máy chủ, bản đồ một vòng requestAnimationFrame. Không có trình duyệt thì bỏ qua."""
import html as _html
import re
import shutil
import subprocess

from khung import *  # noqa: F401,F403
import test_giao_dien as gd

SRC = os.path.join(HERE, 'src', 'host-moi')

CHEN = r"""<script>(function(){var loi=[];addEventListener('error',function(e){if(e instanceof ErrorEvent)loi.push('JS: '+e.message)},true);
var ce=console.error;console.error=function(){loi.push('CONSOLE: '+[].map.call(arguments,String).join(' '));return ce.apply(console,arguments)};
addEventListener('load',function(){setTimeout(function(){
 var $=function(i){return document.getElementById(i)},n=function(s){return document.querySelectorAll(s).length},
  kq={vao:n('#bd-vao .hm-chip'),nut:n('#bd-sao .bd-nut'),the:n('.bd-pb'),sao:($('bd-sao')||{}).textContent||'',so:n('.bd-o-so'),can:n('.bd-can'),
  nk:n('#bd-nk tr,#bd-nk .hm-rong'),qt:n('#bd-qt>li'),thanh_ben:n('aside,nav.ben,#ben'),loi_vo:$('hm-loi').textContent,cd:($('hm-chinh')||{}).dataset.chuyenDong||''};
 document.dispatchEvent(new KeyboardEvent('keydown',{key:'k',ctrlKey:true,bubbles:true}));
 kq.lenh_mo=$('hm-lenh').open;kq.lenh=[].map.call(document.querySelectorAll('#hm-lenh-ds b'),function(b){return b.textContent});$('hm-lenh').close();
 location.hash='#/man/khong-co-man-nay';
 setTimeout(function(){kq.man_hien=!$('hm-man').hidden;kq.man_t=$('hm-man-t').textContent;kq.inert=$('hm-chinh').inert;
  document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));
  setTimeout(function(){kq.ve=location.hash;kq.man_an=$('hm-man').hidden;kq.loi=loi;
   var p=document.createElement('pre');p.id='__ket-qua';p.textContent=JSON.stringify(kq);document.body.appendChild(p)},300)},300)},2500)})})();</script>"""

# chuyển động thật: lấy mẫu 6 lần, 1,4 giây một lần (sau 1 giây đầu): nhóm đang soi, độ trôi của nút đầu, độ dài tia đầu.
# Trình duyệt không cửa sổ in DOM (--dump-dom) chỉ gọi requestAnimationFrame một lần và giờ ảo không đẩy performance.now(): thay bằng hẹn giờ 16 ms,
# đồng hồ Date.now() (giờ ảo đẩy cả hai).
# ?tat-tay=1: anh đã bấm "Tắt hiệu ứng (theo Windows)" trên trình duyệt này.
MAU = r"""<script>(function(){var loi=[];addEventListener('error',function(e){if(e instanceof ErrorEvent)loi.push('JS: '+e.message)},true);
var T0=Date.now();window.requestAnimationFrame=function(cb){return setTimeout(function(){cb(Date.now()-T0)},16)};window.cancelAnimationFrame=clearTimeout;
var F=window.fetch;window.fetch=function(u){return F.apply(this,arguments).then(function(r){if(String(u).indexOf('/api/state')<0||!r.ok)return r;      // kho mẫu chưa có vai: thêm hai vai để đồ thị có nhóm, tia
 return r.json().then(function(j){if(!(j.vai||[]).length)j.vai=[{name:'mua-hang',ten:'Mua hàng',skills:['can','bao-gia','so-quy']},{name:'ban-hang',ten:'Bán hàng',skills:['hop-dong','cong-no']}];
  if((j.staff||[]).length&&!(j.staff[0].agents||[]).length)j.staff[0].agents=[{name:'tro-ly',vai:'mua-hang',active:true}];      // bàn đầu có một trợ lý giữ vai: nhóm đó có bàn để sự kiện trạm tìm tới
  return new Response(JSON.stringify(j),{status:200,headers:{'Content-Type':'application/json'}})})})};
if(/tat-tay/.test(location.search))try{localStorage.setItem('hm-hieu-ung','tat')}catch(e){}
addEventListener('load',function(){var kq={tieu:[],vi_tri:[],tia:[]},n=0,$=function(i){return document.getElementById(i)};
 setTimeout(function lay(){var t=document.querySelector('#bd-sao .bd-nut.tieu'),v=document.querySelector('#bd-sao .bd-nut'),a=document.querySelector('#bd-sao .bd-ra');
  kq.tieu.push(t?t.dataset.i:'');kq.tia.push(a?a.getAttribute('transform')||'':'');kq.vi_tri.push(v?v.getAttribute('transform')||'':'');
  if(++n<6){setTimeout(lay,1400);return}
  var b=((HM.api.trang()||{}).staff||[])[0];      // trạm tương tác (B45): sự kiện đúng khuôn thì nút có dòng chữ nổi, chữ lạ không thành thẻ; sai khuôn hay bàn lạ thì bỏ
  if(b){HM.api.baoTram({loai:'tram-gui',ban:b.name,viec:'hoi',nhan:'<img src=x onerror=alert(1)>'});HM.api.baoTram({loai:'la',ban:b.name});HM.api.baoTram({loai:'host-gui',ban:'khong-co-ban-nay'});HM.api.baoTram(null);
   var c=document.querySelectorAll('.bd-su');kq.su=[c.length,c[0]?c[0].textContent:'',c[0]?c[0].children.length:-1]}
  kq.cd=($('hm-chinh')||{}).dataset.chuyenDong||'';kq.muc=($('hm-chinh')||{}).dataset.muc||'';kq.loi_vo=$('hm-loi').textContent;kq.hu=!$('bd-hu').hidden;kq.chip=$('bd-hu-nut').textContent;kq.so_ra=document.querySelectorAll('#bd-sao .bd-ra').length;kq.loi=loi;
  var p=document.createElement('pre');p.id='__ket-qua';p.textContent=JSON.stringify(kq);document.body.appendChild(p)},1000)})})();</script>"""


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
@unittest.skipUnless(gd.TRINH_DUYET, 'không có Chrome, Chromium hay Edge trên máy này')
class HostMoiTrinhDuyet(unittest.TestCase):
    chay = gd.GiaoDien.chay

    @classmethod
    def setUpClass(cls):
        cls.tam = tempfile.mkdtemp(dir=TMP)
        with open(os.path.join(HERE, 'host-moi.html'), encoding='utf-8') as f:
            goc = f.read()
        cls.trang = os.path.join(cls.tam, 'host-moi.html')
        with open(cls.trang, 'w', encoding='utf-8', newline='\n') as f:
            f.write(goc.replace('<head>', '<head>' + CHEN, 1))
        cls.trang_mau = os.path.join(cls.tam, 'host-moi-mau.html')
        with open(cls.trang_mau, 'w', encoding='utf-8', newline='\n') as f:
            f.write(goc.replace('<head>', '<head>' + MAU, 1))

    def mo(self, co=(), mau=False, tham=''):
        cu = srv.STATIC['/host-moi']
        srv.STATIC['/host-moi'] = (self.trang_mau if mau else self.trang, 'text/html; charset=utf-8')
        self.addCleanup(srv.STATIC.__setitem__, '/host-moi', cu)
        ra, loi_tr = self.chay(BASE + '/host-moi' + tham + '#/',['--disable-3d-apis', '--window-size=1440,950', '--dump-dom'] + list(co), 9500 if mau else 6000)
        if b'<html' not in ra[:2000].lower():
            self.skipTest('trình duyệt không in được trang: ' + loi_tr.strip()[-300:])
        m = re.search(rb'<pre id="__ket-qua">(.*?)</pre>', ra, re.S)
        self.assertTrue(m, 'trang không chạy tới cuối đoạn kiểm tra')
        kq = json.loads(_html.unescape(m.group(1).decode('utf-8')))
        self.assertEqual((kq['loi'], kq['loi_vo']), ([], ''), kq)
        return kq

    def test_vo_va_ban_do(self):
        kq = self.mo()
        self.assertEqual(kq['thanh_ben'], 0, kq)                                    # không còn thanh bên
        self.assertGreaterEqual(kq['vao'], 3, kq)                                   # máy chủ, Bàn Việc, Claude, rồi toà và phòng máy chủ khai
        self.assertEqual(kq['nut'], kq['the'], kq)                                  # mỗi nút đồ thị một thẻ, kể cả KB
        self.assertIn('KB', kq['sao'])
        self.assertIn('ĐẦU NÃO', kq['sao'])
        self.assertEqual((kq['so'], kq['can']), (6, 4), kq)
        self.assertGreaterEqual(kq['nk'], 1, kq)
        self.assertGreaterEqual(kq['qt'], 1, kq)
        self.assertTrue(kq['lenh_mo'], kq)                                          # Ctrl K mở bảng lệnh
        self.assertIn('Bản đồ công ty', kq['lenh'])
        self.assertIn('Bản tin 7 giờ sáng', kq['lenh'])                             # màn đăng ký nào cũng tự có trong bảng lệnh
        self.assertEqual((kq['man_hien'], kq['man_t'], kq['inert']), (True, 'Chưa có màn này', True), kq)
        self.assertEqual((kq['ve'], kq['man_an']), ('#/', True), kq)               # Esc về bản đồ

    def test_chuyen_dong_that(self):
        """Không bớt chuyển động: vòng chạy, soi đổi nhóm (5 giây một nhóm), nút trôi; không hạ bậc nhầm, không dải lỗi."""
        kq = self.mo(['--force-prefers-no-reduced-motion'], mau=True)
        if kq['cd'] != 'chay':
            self.skipTest('trình duyệt này vẫn báo bớt chuyển động: ' + kq['cd'])
        self.assertGreaterEqual(len(set(kq['tieu'])), 2, kq)                        # soi đổi nhóm ít nhất một lần trong 7 giây
        self.assertGreaterEqual(len(set(kq['vi_tri'])), 2, kq)                      # nút đồ thị trôi
        self.assertGreaterEqual(len(set(kq['tia'])), 3, kq)                         # tia thở: dài ngắn theo nhịp riêng
        self.assertEqual(kq['loi_vo'], '', kq)                                     # máy chậm hay ít nhân (CI 2 nhân bắt đầu bậc 1) không phải lỗi
        self.assertNotEqual(kq['chip'], 'Hiệu ứng: tắt', kq)
        if 'su' in kq:                                                              # kho mẫu có bàn: một dòng chữ nổi cho sự kiện đúng khuôn, chữ của sự kiện là chữ thường
            self.assertEqual((kq['su'][0], kq['su'][2]), (1, 0), kq)
            self.assertIn('<img', kq['su'][1], kq)

    def test_windows_bot_chuyen_dong_van_chay(self):
        """B38-6: máy chủ của anh tắt Hiệu ứng hoạt ảnh của Windows mà trang vẫn chạy, không cần bấm gì; chip "Hiệu ứng" hiện để tắt."""
        kq = self.mo(['--force-prefers-reduced-motion'], mau=True)
        self.assertEqual((kq['cd'], kq['hu']), ('chay', True), kq)
        self.assertIn(kq['chip'], ('Hiệu ứng: bật', 'Hiệu ứng: nhẹ'), kq)     # nhẹ: máy ít nhân hay chậm thì vẫn hạ bậc
        self.assertGreaterEqual(len(set(kq['tieu'])), 2, kq)
        self.assertGreaterEqual(len(set(kq['tia'])), 3, kq)

    def test_tat_tay_thi_dung_yen(self):
        """Anh bấm tắt trên trình duyệt này (Windows bớt chuyển động): bản đồ đứng yên, chip "Hiệu ứng: tắt", không dải lỗi."""
        kq = self.mo(['--force-prefers-reduced-motion'], mau=True, tham='?tat-tay=1')
        self.assertEqual((kq['cd'], kq['hu'], kq['chip']), ('dung', True, 'Hiệu ứng: tắt'), kq)
        self.assertEqual(len(set(kq['tieu'])), 1, kq)
        self.assertEqual(kq.get('su', [0])[0], 0, kq)                               # đã tắt hiệu ứng: sự kiện trạm không vẽ chữ nổi


class HostMoiMa(unittest.TestCase):
    """Không cần trình duyệt: máy chủ phục vụ /host-moi, ràng buộc trong mã."""

    def doc(self, *p):
        with open(os.path.join(SRC, *p), encoding='utf-8') as f:
            return f.read()

    def test_may_chu_phuc_vu(self):
        r = urllib.request.urlopen(BASE + '/host-moi', timeout=10)
        self.assertEqual(r.headers.get('Cache-Control'), 'no-store')               # B38-6: Chrome, Edge --app, WebView2 lấy bản mới ngay sau khi máy chủ tự cập nhật
        h = r.read().decode('utf-8')
        self.assertNotRegex(h, r'<script[^>]+src=|<link[^>]+stylesheet')        # một tệp: không có JS, CSS riêng nào để trình duyệt giữ bản cũ
        self.assertIn('id="hm-chinh"', h)
        self.assertIn('HM.chay();', h)

    def test_chi_api_goi_may_chu(self):
        for ten in os.listdir(SRC) + ['ban-do/' + x for x in os.listdir(os.path.join(SRC, 'ban-do'))]:
            if ten.endswith('.js') and ten != 'api.js':
                self.assertNotIn('fetch(', self.doc(*ten.split('/')), ten)
                self.assertNotIn('XMLHttpRequest', self.doc(*ten.split('/')), ten)

    def test_ban_do_mot_vong_ve(self):
        m = self.doc('ban-do', 'ban-do.js')
        self.assertEqual(m.count('requestAnimationFrame('), 2)                     # bdChay mở vòng, bdVong tự gọi lại: chỉ một vòng
        for x in ('setTimeout(', 'setInterval('):
            self.assertNotIn(x, m)
        for x in ('visibilitychange', 'document.hidden', 'HM.botCD.matches', 'offsetParent', 'document.hasFocus', 't-BD.batDau>=3000', 't-BD.doTu>=5000', 't-BD.doiLuc>=60000', 'hm-hieu-ung'):
            self.assertIn(x, m)
        self.assertNotIn('EventSource', m)                                        # dòng sự kiện trạm mở ở api.js; bản đồ chỉ nghe qua api.ngheTram
        a = self.doc('api.js')
        self.assertEqual(a.count("new EventSource('/api/su-kien-tram')"), 1)       # địa chỉ cố định, một dòng nối
        self.assertIn('HM.moPhong&&HM.moPhong.bat)){dong=new EventSource', a)       # bản mô phỏng không nối tới máy chủ
        # trình duyệt không cửa sổ không nối: dòng sự kiện không bao giờ xong làm --dump-dom treo tới hết 90 giây (main đỏ sau #283 + #284)
        self.assertIn('!/Headless/.test(navigator.userAgent)&&!(HM.moPhong', a)
        self.assertNotIn("HM.baoLoi('máy vẽ", m)                                  # máy chậm không phải lỗi: chip "Hiệu ứng: nhẹ", không dải lỗi

    def test_ha_bac_tung_buoc(self):
        """Đo bằng trung vị, chỉ khi có tiêu điểm và sau 3 giây đầu; chậm thì hạ một bậc (3→2→1→0), không tắt; 60 giây sau thử lại bậc cao hơn."""
        node = shutil.which('node')
        if not node:
            self.skipTest('không có node')
        m = self.doc('ban-do', 'ban-do.js')
        doan = m[m.index('const bdTrungVi'):m.index('function bdVong')]
        js = r'''const BD={goc:null,muc:3,tran:3,batDau:0,tr:0,doTu:0,mau:[],doiLuc:0,fps:0},HM={$:()=>null};let tieuDiem=true;
const document={visibilityState:'visible',hasFocus:()=>tieuDiem};
''' + doan + r'''
const chay=(tu,den,buoc)=>{for(let t=tu;t<=den;t+=buoc)bdDo(t)};const kq={};
kq.tv=bdTrungVi([10,500,12,11,9000,13]);
chay(0,2900,50);kq.dau=[BD.muc,BD.mau.length];                     // 3 giây đầu: không đo
chay(3000,9000,8);kq.nhanh=BD.muc;                                  // 120 khung/giây: giữ bậc 3
tieuDiem=false;chay(9008,20000,100);kq.mat_tieu_diem=BD.muc;         // mất tiêu điểm: khung thưa không tính
tieuDiem=true;chay(20100,27000,50);kq.cham1=BD.muc;                  // 20 khung/giây: hạ một bậc
chay(27050,33000,50);kq.cham2=BD.muc;
chay(33050,90000,50);kq.cham_het=BD.muc;                             // xuống tới 0 rồi đứng, không tắt vòng
const t0=BD.doiLuc;chay(90050,t0+60010,8);kq.thu_lai=BD.muc;kq.fps=Math.round(BD.fps);
console.log(JSON.stringify(kq));'''
        r = subprocess.run([node, '-e', js], capture_output=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr.decode('utf-8', 'replace'))
        kq = json.loads(r.stdout.decode('utf-8'))
        self.assertEqual(kq['tv'], 12)
        self.assertEqual(kq['dau'], [3, 0])
        self.assertEqual((kq['nhanh'], kq['mat_tieu_diem'], kq['cham1'], kq['cham2'], kq['cham_het']), (3, 3, 2, 1, 0), kq)
        self.assertGreaterEqual(kq['thu_lai'], 1, kq)                                # 60 giây sau thử lại bậc cao hơn, máy nhanh thì giữ

    def test_bieu_tuong_phong_co_tren_trang(self):
        """Phòng tự khai biểu tượng (Phong.icon); tên phải có trong bộ biểu tượng của trang, tên lạ hay hỏng thì máy chủ gửi rỗng (trang dùng chữ cái đầu)."""
        co = set(re.findall(r"(\w+):'M", re.search(r'const HM_IC=\{(.*?)\};', self.doc('ui.js'), re.S).group(1)))
        thu = os.path.join(HERE, 'thienkhu', 'phong')
        khai = {f: re.findall(r"^    icon = '(\w*)'", open(os.path.join(thu, f), encoding='utf-8').read(), re.M) for f in os.listdir(thu) if f.endswith('.py') and f != '__init__.py'}
        for f, ds in khai.items():
            for x in ds:
                self.assertIn(x, co, f)
        from thienkhu import phong as ph

        class Thu(ph.Phong):
            ma, ten = 'thu', 'Thử'
        p = Thu()
        self.assertEqual(ph.mo_ta(p, {}, 0)['icon'], '')
        p.icon = 'ke_toan\n'                                                       # xuống dòng cuối chuỗi không lọt bộ lọc
        self.assertEqual(ph.mo_ta(p, {}, 0)['icon'], '')
        p.icon = '"><img>'
        self.assertEqual(ph.mo_ta(p, {}, 0)['icon'], '')
        p.icon = 'ke_toan'
        self.assertEqual(ph.mo_ta(p, {}, 0)['icon'], 'ke_toan')

    def test_khong_viet_cung_ten(self):
        for ten in ('ui.js', 'api.js', 'vo.js', 'vo.html', 'ban-do/ban-do.js'):
            self.assertNotIn('Bảo Long', self.doc(*ten.split('/')), ten)


if __name__ == '__main__':
    unittest.main()
