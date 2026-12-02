# -*- coding: utf-8 -*-
"""App Host mới (B38-3, van-phong/src/host-moi): vỏ và bản đồ công ty. Mở /host-moi thật trong trình duyệt không cửa sổ (cùng cách với test_ban_do.py):
bản đồ đủ khối (đầu vào, đồ thị, thẻ nhóm, bảng điểm, cần duyệt, nhật ký, quy trình), bảng lệnh Ctrl K liệt kê màn, màn chưa có thì báo trong vỏ,
Esc về bản đồ, bớt chuyển động thì vòng vẽ đứng yên. Phần mã: chỉ api.js gọi máy chủ, bản đồ một vòng requestAnimationFrame. Không có trình duyệt thì bỏ qua."""
import html as _html
import re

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

    def mo(self, co=()):
        cu = srv.STATIC['/host-moi']
        srv.STATIC['/host-moi'] = (self.trang, 'text/html; charset=utf-8')
        self.addCleanup(srv.STATIC.__setitem__, '/host-moi', cu)
        ra, loi_tr = self.chay(BASE + '/host-moi', ['--disable-3d-apis', '--window-size=1440,950', '--dump-dom'] + list(co), 6000)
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

    def test_bot_chuyen_dong_dung_yen(self):
        kq = self.mo(['--force-prefers-reduced-motion'])
        self.assertEqual(kq['cd'], 'dung', kq)


class HostMoiMa(unittest.TestCase):
    """Không cần trình duyệt: máy chủ phục vụ /host-moi, ràng buộc trong mã."""

    def doc(self, *p):
        with open(os.path.join(SRC, *p), encoding='utf-8') as f:
            return f.read()

    def test_may_chu_phuc_vu(self):
        h = urllib.request.urlopen(BASE + '/host-moi', timeout=10).read().decode('utf-8')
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
        for x in ('visibilitychange', 'document.hidden', 'HM.botCD.matches', '>=30', '++BD.cham>=2', 'offsetParent'):
            self.assertIn(x, m)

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
