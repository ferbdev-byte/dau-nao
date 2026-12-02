# -*- coding: utf-8 -*-
"""B38-2 nhóm B: Tổng quan, Báo cáo điều hành, An Giang theo DNA, sau cờ GIAO_DIEN_HOST_MOI (bật thử bằng ?ban-do=1).
Mở trang thật trong trình duyệt không cửa sổ (cùng cách với test_ban_do.py): cờ bật thì ba màn mang lớp DNA, Tổng quan không còn giữ sân 3D
(chỉ trang Sơ đồ văn phòng), mở An Giang thì AI tài liệu và Báo cáo điều hành không hiện chồng lên, bản đồ có nút mở ba màn, bảng lệnh Ctrl K
có mục mở từng trang; cờ tắt thì không gì đổi. Không có trình duyệt thì bỏ qua."""
import html as _html
import re
from pathlib import Path

from khung import *  # noqa: F401,F403
import test_giao_dien as gd

CHEN = r"""<script>(function(){var loi=[];addEventListener('error',function(e){if(e instanceof ErrorEvent)loi.push('JS: '+e.message)},true);
var ce=console.error;console.error=function(){loi.push('CONSOLE: '+[].map.call(arguments,String).join(' '));return ce.apply(console,arguments)};
addEventListener('load',function(){setTimeout(function(){
 var $=function(i){return document.getElementById(i)},chon=function(){var b=document.querySelector('#ben [role=tablist] [aria-selected=true]');return b?b.dataset.the:''},
  hien=function(i){var e=$(i);return !!e&&!e.hidden&&getComputedStyle(e).display!=='none'},tq=$('tq'),san=tq.querySelector('.tq-san'),
  kq={lop:['tq','bcdh','ag'].map(function(i){return $(i).classList.contains('h2b')&&$(i).classList.contains('dna')}),
   san_tq:!!tq.querySelector('[data-san]'),san_an:!!san&&san.hidden,ten_dau:!!$('hq-ten')&&$('hq-ten').parentNode.parentNode===tq,
   nut_bd:[].map.call(document.querySelectorAll('.h2b-mo [data-bd-the]'),function(b){return b.dataset.bdThe})};
 if(window.moThe){moThe('ag');kq.ag=[chon(),hien('aitl'),hien('bcdh'),hien('tq')];moThe('bd')}
 var b=document.querySelector('.h2b-mo [data-bd-the="tq"]');if(b&&!b.hidden)b.click();else if(window.moThe)moThe('tq');kq.sau_bam=chon();
 kq.kpi=[].map.call(document.querySelectorAll('#tq-kpi .kpi-so'),function(e){return e.textContent});
 $('pal-open').click();$('pal-in').value='Mở Tổng quan';$('pal-in').dispatchEvent(new Event('input'));kq.pal=$('pal-ls').textContent;$('pal').close();
 var k=$('tq-kpi');k.innerHTML='<article class="kpi"><p class="kpi-so"><span>40</span> tệp</p></article>';
 setTimeout(function(){kq.dem_giua=k.textContent;k.innerHTML='<article class="kpi"><p class="kpi-so"><span>7</span> tệp</p></article>'},60);
 setTimeout(function(){kq.dem_cuoi=k.textContent;kq.loi=loi;var p=document.createElement('pre');p.id='__ket-qua';p.textContent=JSON.stringify(kq);document.body.appendChild(p)},900)},2500)})})();</script>"""


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
@unittest.skipUnless(gd.TRINH_DUYET, 'không có Chrome, Chromium hay Edge trên máy này')
class DieuHanhDna(unittest.TestCase):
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

    def test_co_bat(self):
        kq = self.mo('?ban-do=1')
        self.assertEqual(kq['lop'], [True, True, True], kq)                        # ba màn mang lớp DNA
        self.assertEqual((kq['san_tq'], kq['san_an'], kq['ten_dau']), (False, True, True), kq)   # sân 3D rời Tổng quan, tên công ty lên đầu
        self.assertEqual(kq['ag'], ['ag', False, False, False], kq)                 # mở An Giang: AI tài liệu, Báo cáo điều hành, Tổng quan không hiện chồng
        self.assertEqual(kq['nut_bd'], ['tq', 'bcdh', 'ag'], kq)
        giua = re.match(r'\s*(\d+) tệp$', kq['dem_giua'])                          # số lớn đang đếm từ 0 lên 40: không âm, không vượt
        self.assertTrue(giua and int(giua.group(1)) <= 40, kq)
        self.assertEqual(kq['dem_cuoi'], '7 tệp', kq)                               # đổi giữa chừng thì dừng đúng ở số mới
        self.assertEqual(kq['sau_bam'], 'tq', kq)                                   # nút trên bản đồ mở đúng màn
        self.assertIn('Mở Tổng quan', kq['pal'])                             # bảng lệnh có mục mở trang
        for s in kq['kpi']:
            self.assertNotRegex(s, r'^\s*-', kq)

    def test_co_tat_khong_doi(self):
        kq = self.mo('')
        self.assertEqual(kq['lop'], [False, False, False], kq)
        self.assertEqual((kq['san_tq'], kq['ten_dau'], kq['nut_bd']), (True, False, []), kq)
        self.assertEqual(kq['ag'], ['ag', False, False, False], kq)                 # lỗi hiện chồng cũng sửa khi cờ tắt
        self.assertEqual(kq['sau_bam'], 'tq', kq)
        self.assertNotIn('Mở Tổng quan', kq['pal'])                                     # bảng lệnh như cũ
        self.assertEqual((kq['dem_giua'], kq['dem_cuoi']), ('40 tệp', '7 tệp'), kq)   # không đếm số

    def test_khung_cu(self):
        kq = self.mo('?ban-do=1&khung=cu')                                          # khung cũ (lớp hq): Tổng quan cũng phải ẩn khi mở trang khác
        self.assertEqual(kq['ag'], ['ag', False, False, False], kq)
        self.assertEqual(kq['dem_cuoi'], '7 tệp', kq)


class NguonDieuHanhDna(unittest.TestCase):
    """Nguồn: tệp riêng của nhóm B đã ghép, chỉ áp sau cờ, không viết cứng tên công ty."""

    def test_nguon(self):
        src = os.path.join(HERE, 'src')
        build = Path(os.path.join(src, 'build.py')).read_text(encoding='utf-8')
        self.assertEqual(build.count('"h2-dieu-hanh"'), 2)
        self.assertLess(build.index('"h2-dieu-hanh",     # B38-2 nhóm B: lớp'), build.index('"trang")'))   # chạy trước trang.js
        js = Path(os.path.join(src, 'js', 'h2-dieu-hanh.js')).read_text(encoding='utf-8')
        self.assertIn('const H2B=HOST_MOI&&', js)
        self.assertNotIn('Bảo Long', js)
        css = Path(os.path.join(src, 'css', 'h2-dieu-hanh.css')).read_text(encoding='utf-8')
        self.assertIn('.bang>#bcdh.an,.bang>#aitl.an{display:none}', css)
        sl = Path(os.path.join(src, 'js', 'so-lay.js')).read_text(encoding='utf-8')
        self.assertNotRegex(sl, r'(?m)^(const|let) ')                              # updOps gọi renderSl trước khi so-lay.js chạy: hằng cấp tệp chưa có thì trang chết


if __name__ == '__main__':
    unittest.main()
