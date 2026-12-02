# -*- coding: utf-8 -*-
"""B38-2 nhóm A: Giao việc, Cần để ý, Tài liệu (kho và sổ lấy), AI tài liệu theo DNA, sau cờ GIAO_DIEN_HOST_MOI (thử bằng ?ban-do=1).
Mở trang thật trong trình duyệt không cửa sổ (cùng cách test_ban_do.py): cờ tắt thì bốn màn y như cũ; cờ bật thì bốn màn mang lớp DNA, có đầu màn,
mở được từ bản đồ (nút Giao việc) và từ bảng lệnh Ctrl K; màn đang ẩn (như AI tài liệu khi máy chủ có mật khẩu mà chưa đăng nhập quản trị) không có lối mở. Không lỗi JavaScript."""
import html as _html
import re

from khung import *  # noqa: F401,F403
import test_giao_dien as gd

CHEN = r"""<script>(function(){var loi=[];addEventListener('error',function(e){if(e instanceof ErrorEvent)loi.push('JS: '+e.message)},true);
var ce=console.error;console.error=function(){loi.push('CONSOLE: '+[].map.call(arguments,String).join(' '));return ce.apply(console,arguments)};
addEventListener('load',function(){setTimeout(function(){
 var $=function(i){return document.getElementById(i)},chon=function(){var b=document.querySelector('#ben [role=tablist] [aria-selected=true]');return b?b.dataset.the:''},
  kq={h2a:['viec','ops','khotl','aitl'].filter(function(i){return $(i).classList.contains('h2a')&&$(i).classList.contains('dna')}),
   dau:getComputedStyle(document.querySelector('#viec .h2a-dau')).display,nut_ai:!!document.querySelector('#bd [data-mo-the="aitl"]:not([hidden])')};
 var b=document.querySelector('#bd [data-mo-the="viec"]');if(b&&!$('bd').hidden)b.click();kq.sau_bam=chon();
 $('pal-open').click();kq.pal=$('pal-ls').textContent;if($('pal').open)$('pal').close();
 $('aitl').hidden=true;      /* màn AI tài liệu ẩn (máy chủ có mật khẩu, chưa đăng nhập quản trị): lối mở phải biến mất theo */
 setTimeout(function(){kq.nut_ai2=!!document.querySelector('#bd [data-mo-the="aitl"]:not([hidden])');$('pal-open').click();kq.pal2=$('pal-ls').textContent;if($('pal').open)$('pal').close();
  /* số đếm lên: số đổi hai lần liền nhau; xong hoạt cảnh thì chữ thật là số cuối mã cũ ghi, không còn lớp phủ */
  var n=$('n-lam');n.textContent='4';setTimeout(function(){n.textContent='2';setTimeout(function(){kq.dem=[n.textContent,n.classList.contains('h2a-dem')];kq.loi=loi;var p=document.createElement('pre');p.id='__ket-qua';p.textContent=JSON.stringify(kq);document.body.appendChild(p)},900)},100)},300)},2500)})})();</script>"""


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
@unittest.skipUnless(gd.TRINH_DUYET, 'không có Chrome, Chromium hay Edge trên máy này')
class CongViecDNA(unittest.TestCase):
    chay = gd.GiaoDien.chay

    @classmethod
    def setUpClass(cls):
        cls.tam = tempfile.mkdtemp(dir=TMP)
        with open(os.path.join(HERE, 'index.html'), encoding='utf-8') as f:
            goc = f.read()
        cls.trang = os.path.join(cls.tam, 'trang.html')
        with open(cls.trang, 'w', encoding='utf-8', newline='\n') as f:
            f.write(goc.replace('<head>', '<head>' + CHEN, 1))

    def mo(self, duoi):
        cu = srv.STATIC['/']
        srv.STATIC['/'] = (self.trang, 'text/html; charset=utf-8')
        self.addCleanup(srv.STATIC.__setitem__, '/', cu)
        ra, loi_tr = self.chay(BASE + '/' + duoi, ['--disable-3d-apis', '--window-size=1280,800', '--dump-dom'], 6000)
        if b'<html' not in ra[:2000].lower():
            self.skipTest('trình duyệt không in được trang: ' + loi_tr.strip()[-300:])
        m = re.search(rb'<pre id="__ket-qua">(.*?)</pre>', ra, re.S)
        self.assertTrue(m, 'trang không chạy tới cuối đoạn kiểm tra')
        kq = json.loads(_html.unescape(m.group(1).decode('utf-8')))
        self.assertEqual(kq['loi'], [], kq)
        return kq

    def test_co_tat_giu_nguyen(self):
        kq = self.mo('')
        self.assertEqual((kq['h2a'], kq['dau']), ([], 'none'), kq)                 # cờ tắt: bốn màn không mang lớp DNA, không có đầu màn mới
        self.assertNotIn('Mở Giao việc', kq['pal'])

    def test_co_bat(self):
        kq = self.mo('?ban-do=1')
        self.assertEqual(kq['h2a'], ['viec', 'ops', 'khotl', 'aitl'], kq)
        self.assertNotEqual(kq['dau'], 'none', kq)
        self.assertEqual(kq['sau_bam'], 'viec', kq)                                 # nút Giao việc trên bản đồ mở màn Giao việc
        self.assertIn('Mở Giao việc', kq['pal'])                                     # Ctrl K có lối mở từng màn
        self.assertIn('Mở Cần để ý', kq['pal'])
        self.assertTrue(kq['nut_ai'] and 'Mở AI tài liệu' in kq['pal'], kq)        # máy chủ thử chưa đặt mật khẩu: AI tài liệu hiện, có lối mở
        self.assertFalse(kq['nut_ai2'] or 'Mở AI tài liệu' in kq['pal2'], kq)      # màn ẩn thì nút trên bản đồ và dòng Ctrl K ẩn theo
        self.assertFalse(kq['dem'][1], kq)                                          # đếm lên xong thì bỏ lớp phủ, chữ thật luôn là số mã cũ ghi
        self.assertIn(kq['dem'][0], ('2', '0'), kq)                                 # '0': máy chủ thử không có việc, mã cũ ghi lại số thật

    def test_mo_phong(self):
        kq = self.mo('?ban-do=1#mo-phong')
        self.assertEqual(kq['h2a'], ['viec', 'ops', 'khotl', 'aitl'], kq)          # mô phỏng cũng dùng màn mới (số liệu mô phỏng đã ghi rõ ở thanh bên)


class CongViecMa(unittest.TestCase):
    """Không cần trình duyệt: hai tệp riêng của nhóm có trong trang dựng sẵn, không gọi máy chủ, không vòng vẽ theo nhịp."""

    def test_trong_trang_va_chi_doc(self):
        with open(os.path.join(HERE, 'index.html'), encoding='utf-8') as f:
            trang = f.read()
        for x in ('const H2A_MAN=', '.h2a .h2a-dau{', '(window.palMan||[]).forEach(f=>f(L));', 'data-mo-the="viec">Giao việc</button>'):
            self.assertIn(x, trang)
        with open(os.path.join(HERE, 'src', 'js', 'h2-cong-viec.js'), encoding='utf-8') as f:
            ma = f.read()
        for cam in ('fetch(', 'hostAct(', 'XMLHttpRequest', 'localStorage', 'setInterval(', 'innerHTML'):
            self.assertNotIn(cam, ma)
        with open(os.path.join(HERE, 'src', 'css', 'h2-cong-viec.css'), encoding='utf-8') as f:
            self.assertIn('prefers-reduced-motion:reduce', f.read())                # bớt chuyển động thì đứng yên


if __name__ == '__main__':
    unittest.main()
