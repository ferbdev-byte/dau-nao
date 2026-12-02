# -*- coding: utf-8 -*-
"""B38-2C: sáu màn Công ty và Điều hành (Phòng ban, Bàn làm việc, Sơ đồ văn phòng, Quản lý, Định kỳ, Nhật ký) theo DNA, sau cờ GIAO_DIEN_HOST_MOI
(bật thử bằng ?ban-do=1). Mở trang thật trong trình duyệt không cửa sổ (cách của test_ban_do.py): vào từng màn qua hàng lối vào trên bản đồ,
màn mở đúng, mang lớp DNA, có dải đầu với số đo; không lỗi console. Cờ tắt thì màn cũ y nguyên. Không có trình duyệt thì bỏ qua."""
import html as _html
import re

from khung import *  # noqa: F401,F403
import test_giao_dien as gd

MAN = ['pb', 'nv', 'sodo', 'ql', 'lich', 'nk']
CHEN = r"""<script>(function(){var loi=[];addEventListener('error',function(e){if(e instanceof ErrorEvent)loi.push('JS: '+e.message)},true);
var ce=console.error;console.error=function(){loi.push('CONSOLE: '+[].map.call(arguments,String).join(' '));return ce.apply(console,arguments)};
addEventListener('load',function(){setTimeout(function(){
 var $=function(i){return document.getElementById(i)},chon=function(){var b=document.querySelector('#ben [role=tablist] [aria-selected=true]');return b?b.dataset.the:''},kq={man:{}};
 kq.loi_vao=[].map.call(document.querySelectorAll('#h2c-loi [data-mo-the]'),function(b){return b.dataset.moThe});
 kq.co_h2c=document.querySelectorAll('.h2c').length;
 var L=[];(window.palMan||[]).forEach(function(f){f(L)});kq.pal=L.map(function(x){return x.t});
 [].forEach.call(document.querySelectorAll('#h2c-loi [data-mo-the]'),function(b){b.click();var k=b.dataset.moThe,s=$(k);
  kq.man[k]={chon:chon(),hien:!!s&&!s.hidden&&!s.classList.contains('an'),dna:!!s&&s.classList.contains('dna')&&s.classList.contains('h2c'),so:s?s.querySelectorAll('.h2c-so .dna-so').length:0}});
 setTimeout(function(){kq.so_lech=[].filter.call(document.querySelectorAll('.h2c-so b'),function(x){return x.textContent!==String(x.dataset.so)}).length;kq.so_tong=document.querySelectorAll('.h2c-so b').length;kq.loi=loi;var p=document.createElement('pre');p.id='__ket-qua';p.textContent=JSON.stringify(kq);document.body.appendChild(p)},1200)},2500)})})();</script>"""


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
@unittest.skipUnless(gd.TRINH_DUYET, 'không có Chrome, Chromium hay Edge trên máy này')
class CongTyDna(unittest.TestCase):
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

    def test_co_tat_giu_man_cu(self):
        kq = self.mo('')
        self.assertEqual((kq['co_h2c'], kq['loi_vao']), (0, []), kq)               # cờ tắt: không đổi gì màn cũ
        self.assertNotIn('Mở Phòng ban', kq['pal'], kq)

    def test_vao_tung_man_tu_ban_do(self):
        kq = self.mo('?ban-do=1')
        self.assertEqual(kq['loi_vao'], MAN, kq)                                    # đủ sáu lối vào, theo tầng PHÒNG BAN rồi ĐIỀU HÀNH
        for ten in ('Mở Phòng ban', 'Mở Bàn làm việc', 'Mở Sơ đồ văn phòng', 'Mở Quản lý', 'Mở Định kỳ', 'Mở Nhật ký'):
            self.assertIn(ten, kq['pal'], kq)                                       # Ctrl K mở được từng màn
        for k in MAN:
            m = kq['man'][k]
            self.assertEqual((m['chon'], m['hien'], m['dna']), (k, True, True), (k, m))
            self.assertGreaterEqual(m['so'], 0 if k == 'sodo' else 2, (k, m))       # dải đầu có ô số đo thật (Sơ đồ chỉ có lối sang bản đồ)
        self.assertEqual((kq['so_lech'], kq['so_tong'] >= 13), (0, True), kq)        # số đếm lên dừng đúng giá trị đo


class CongTyDnaMa(unittest.TestCase):
    """Không cần trình duyệt: tệp riêng của nhóm, chỉ đọc dữ liệu trang, có lối Ctrl K, nằm sau cờ."""

    def test_chi_doc_va_sau_co(self):
        with open(os.path.join(HERE, 'src', 'js', 'h2-cong-ty.js'), encoding='utf-8') as f:
            ma = f.read()
        for cam in ('fetch(', 'hostAct(', 'XMLHttpRequest', 'localStorage', 'setInterval(', '?cu='):
            self.assertNotIn(cam, ma)                                              # không gọi máy chủ, không vẽ theo nhịp, không đường quay về
        self.assertIn('HOST_MOI&&live', ma)
        self.assertIn('window.palMan', ma)                                       # Ctrl K mở được từng màn
        with open(os.path.join(HERE, 'index.html'), encoding='utf-8') as f:
            trang = f.read()
        for x in ('function h2cVe', '.h2c-dau{', 'id="h2c-loi"'):
            self.assertIn(x, trang)
        with open(os.path.join(HERE, 'src', 'css', 'h2-cong-ty.css'), encoding='utf-8') as f:
            self.assertIn('prefers-reduced-motion', f.read())


if __name__ == '__main__':
    unittest.main()
