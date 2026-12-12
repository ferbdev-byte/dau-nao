# -*- coding: utf-8 -*-
"""B89: Nhật ký nhận dễ thấy hơn trên trang điều hành Host.

Nút Nhật ký nhận ở thanh trên (cạnh chuông) có số hôm nay và chấm vàng hay đỏ; thẻ Hôm nay nhận đầu cột trái bản đồ (tài liệu, kỹ năng,
thanh tiến trình cả ngày, ba người gửi nhiều nhất, nút Xem nhật ký). Chip cũ ở dải Đầu vào giữ nguyên, Ctrl K vẫn tìm được.
Chỉ Host: trang Bàn Việc không có nút hay thẻ này. Bài trình duyệt chạy thật chuỗi B87 (Drive giả, sổ mục lục thật).
Chạy: python van-phong/test_server.py test_b89_nhat_ky_de_thay"""
import re

from khung import *  # noqa: F401,F403
from unittest import mock

import test_b87_nhat_ky_nhan as t87

SRC = os.path.join(GOC, 'van-phong', 'src')


def doc(*p):
    with open(os.path.join(*p), encoding='utf-8') as f:
        return f.read()


class NhatKyNhanMaNguon(unittest.TestCase):
    def test_nut_thanh_tren_canh_chuong(self):
        vo = doc(SRC, 'host-moi', 'vo.html')
        self.assertLess(vo.index('id="hm-nhan"'), vo.index('id="hm-chuong"'))
        for x in ('id="hm-nhan-so"', 'id="hm-nhan-cham"', '>Nhật ký nhận<'):
            self.assertIn(x, vo)

    def test_so_lay_tu_nkn_xem_va_bam_mo_man(self):
        js = doc(SRC, 'host-moi', 'man', 'nhan.js')
        self.assertIn("HM.api.lam({do:'nkn_xem'})", js)
        self.assertIn("HM.dh.mo('nhat-ky-nhan')", js)
        self.assertIn('HM.moPhong&&HM.moPhong.bat', js)          # bản mô phỏng không hỏi máy chủ
        self.assertNotIn('innerHTML', js)

    def test_the_tren_ban_do_va_giu_chip_cu(self):
        bd = doc(SRC, 'host-moi', 'ban-do', 'ban-do.js')
        self.assertIn("HM.dat('bd-trai',bdNhan()+ben(true))", bd)
        self.assertIn("ten:'Nhật ký nhận',phu:'ai đẩy gì lên hôm nay'", bd)      # chip cũ ở dải Đầu vào
        self.assertIn("'bd-mo':'nhat-ky-nhan'", bd)
        the = bd[bd.index('function bdNhan'):bd.index('/* ---------- vẽ cả màn')]
        for x in ('Hôm nay nhận', 'Xem nhật ký', 'dự kiến xong', 'tài liệu', 'kỹ năng', 'bd-nhan-thanh', 't.top'):
            self.assertIn(x, the)
        self.assertEqual(re.findall(r"\+(?:t|y|p)\.(?:nguoi|loi)\+", the), [])     # chữ từ máy chủ luôn qua HM.esc

    def test_css_chi_token_va_chi_o_host(self):
        css = doc(SRC, 'host-moi', 'man', 'nhan.css')
        phan = css[css.index('/* B89'):]
        self.assertEqual(re.findall(r'#[0-9a-fA-F]{3,8}\b|rgba?\(', phan), [])
        self.assertIn('prefers-reduced-motion', phan)
        for t in ('vo.css', os.path.join('ban-do', 'ban-do.css')):      # Bàn Việc ghép lại hai tệp này
            self.assertNotIn('hm-nhan', doc(SRC, 'host-moi', t))
            self.assertNotIn('bd-nhan', doc(SRC, 'host-moi', t))
        bv = doc(GOC, 'van-phong', 'ban-viec.html')
        for x in ('hm-nhan', 'bd-nhan', 'Hôm nay nhận'):
            self.assertNotIn(x, bv)
        self.assertIn('id="hm-nhan"', doc(GOC, 'van-phong', 'host-moi.html'))


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
class NhatKyNhanTrenTrang(t87._NenB87):
    """Trang thật 1366x768: nút và thẻ hiện số thật của nkn_xem, không cuộn ngang, bấm mở màn Nhật ký nhận."""

    def setUp(self):
        import test_giao_dien as gd
        if not gd.TRINH_DUYET:
            self.skipTest('không có Chrome, Chromium hay Edge trên máy này')
        self.td = TrinhDuyet('thuong', '1366x768')       # mở trước: _NenB87 cấm mở tiến trình
        self.addCleanup(self.td.dong)
        super().setUp()
        self.keo()
        self.s.quet(self.s.t)
        t87.NK.ghi_kn('An', 'ky_nang_de_xuat_lo', {'lo': 'ab12cd', 'kq': [{'tt': 'duyet'}, {'tt': 'cho'}, {'tt': 'chan'}]}, self.s.t)

    def cho(self, js, bao, giay=30):
        het = time.monotonic() + giay      # time.time bị giả trong bài: hạn chờ đo bằng đồng hồ khác
        while not self.td.tinh(js):
            self.assertLess(time.monotonic(), het, bao + ': ' + str(self.td.tinh("document.getElementById('hm-nhan').outerHTML+' | '+JSON.stringify(HM.nhanHomNay||null)")))
            time.sleep(0.1)

    def test_nut_va_the_hom_nay_nhan(self):
        T, now = self.td.tinh, self.s.t
        with mock.patch.object(t87.NK.time, 'time', lambda: now + 10), mock.patch.dict(t87.NK.snap, {'staff_base': [{'name': 'An'}]}):
            self.td.den(BASE + '/host-moi?giam=1#/')      # bản đồ đứng yên: trình duyệt không cửa sổ vẽ hạt bằng CPU
            j = t87.NK.nkn_act('nkn_xem', {})
            tl, kn = sum(y['tl'] for y in j['tong']), sum(y['kn'] for y in j['tong'])
            self.assertGreaterEqual(tl, 11)
            self.cho("document.getElementById('hm-nhan-so').textContent.indexOf('%d tệp')===0" % tl, 'nút thanh trên chưa có số')
            so = T("document.getElementById('hm-nhan-so').textContent")
            for x in ('%d kỹ năng' % kn, 'chờ duyệt', 'lỗi'):
                self.assertIn(x, so)
            self.assertEqual(T("document.getElementById('hm-nhan-cham').className"), 'dna-cham loi')     # có kỹ năng bị chặn: chấm đỏ
            self.assertTrue(T("document.getElementById('hm-nhan').classList.contains('cao')"))
            self.cho("!!document.querySelector('#bd-trai>li.bd-nhan-o:first-child .bd-nhan-so')", 'thẻ Hôm nay nhận chưa có số')
            the = T("document.querySelector('.bd-nhan').textContent")
            for x in ('Hôm nay nhận', str(tl), 'tài liệu', 'kỹ năng', 'An', 'chờ duyệt', 'Xem nhật ký'):
                self.assertIn(x, the)
            self.assertTrue(T("!!document.querySelector('.bd-nhan-thanh[role=img]')"))
            self.assertLessEqual(T("document.documentElement.scrollWidth"), T("innerWidth"), 'bản đồ cuộn ngang ở 1366x768')
            self.assertEqual(T("document.querySelectorAll('#bd-vao [data-bd-mo=\"nhat-ky-nhan\"]').length"), 1, 'chip cũ ở dải Đầu vào mất')
            t87._anh(self.td, 'b89-ban-do')
            T("document.getElementById('hm-nhan').click()")
            self.cho("location.hash==='#/man/nhat-ky-nhan'", 'bấm nút không mở màn Nhật ký nhận')
            T("location.hash='#/'")
            self.cho("location.hash==='#/'&&!!document.querySelector('.bd-nhan .dna-nut')", 'chưa về bản đồ')
            T("document.querySelector('.bd-nhan .dna-nut').click()")
            self.cho("location.hash==='#/man/nhat-ky-nhan'", 'nút Xem nhật ký không mở màn')


if __name__ == '__main__':
    unittest.main()
