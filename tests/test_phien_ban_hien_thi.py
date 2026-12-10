# -*- coding: utf-8 -*-
"""B58: số phiên bản người dùng thấy. Bàn Việc bản 96 hiện là "Phiên bản 1"; Host ghi kèm mã nội bộ; cập nhật vẫn so số nội bộ.

Chạy cùng mọi kiểm thử khác: python van-phong/test_server.py (hay chỉ file này: python van-phong/test_server.py test_phien_ban_hien_thi)."""
from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
import tram

# B76: số bản của một kỹ năng (màn Kỹ năng) là số người dùng cần thấy, không phải số nội bộ của Bàn Việc
KY_NANG = ('x.phien_ban', 'e(x.phien_ban', 'e(d.phien_ban', 'e(x.ban', 'e(j.ban')


class PhienBanHienThi(unittest.TestCase):
    def doc(self, *p):
        with open(os.path.join(GOC, *p), encoding='utf-8') as f:
            return f.read()

    def test_host_ghi_kem_ma_noi_bo(self):
        self.assertEqual(mien.ban_chu(96), 'phiên bản 1 (mã 96)')
        self.assertEqual(mien.ban_chu(97), 'phiên bản 2 (mã 97)')
        self.assertEqual(mien.ban_chu(79), 'bản cũ (mã 79)')           # bàn còn chạy bản trước mốc
        self.assertEqual(mien.ban_chu(None), 'bản None')                # giá trị lạ không văng
        self.assertIn('phiên bản 1 (mã 96) đang được mở cho mọi bàn', mien.luot_thu_the({'tt': 'dang-mo', 'ban': 96, 'g': 1, 'ban_thu': 'An'}, 'x')['text'])

    def test_moc_mot_cho_va_trang_dung_cung_moc(self):
        self.assertEqual(self.doc('van-phong', 'thienkhu', 'mien.py').count('\nGOC_HIEN_THI = '), 1)
        for trang in ('ban-viec.html', 'host-moi.html', 'index.html'):
            self.assertNotIn('GOC_HIEN_THI_TU_MIEN', self.doc('van-phong', trang), trang)    # build.py đã điền mốc
        for trang in ('ban-viec.html', 'host-moi.html'):
            self.assertIn('HM.GOC_HIEN_THI=%d;' % mien.GOC_HIEN_THI, self.doc('van-phong', trang))

    def test_ban_viec_khong_in_so_noi_bo(self):
        h = self.doc('van-phong', 'ban-viec.html')
        self.assertNotRegex(h, r"[Bb]ản '\s*\+\s*(e\()?(t|th|p)\.phien_ban")
        self.assertNotRegex(h, r"'Bản '\s*\+\s*n\b")
        for x in re.findall(r"[Bb]ản '\s*\+\s*([\w.(]+)", h):               # còn lại: số phiên bản tài liệu Drive (màn Duyệt) và hai hàm hiển thị
            self.assertIn(x, ('x.n', '(HM.so(n', '(n') + KY_NANG, x)
        self.assertIn("'Bàn Việc '+HM.banHien(t.phien_ban)", h)            # Thêm, Máy này
        self.assertIn("' ('+HM.banHien(t.ban_moi_so)+')'", h)              # dải bản mới (B60)

    def test_cap_nhat_van_so_so_noi_bo(self):
        import khoi_dong
        self.assertGreater(tram.PHIEN_BAN, mien.GOC_HIEN_THI)            # bản đang chạy hiện ra từ 1 trở lên
        d = os.path.join(GOC, 'tests', 'mau-hop-thu', '_hop-thu', 'cap-nhat')
        self.assertEqual(khoi_dong.ban_moi_so(os.path.join(d, 'Tram.exe')), 99999)   # số nội bộ của phiếu, trang mới trừ mốc
        cu = tempfile.mkdtemp(dir=TMP)
        with open(os.path.join(cu, 'phien-ban.json'), 'w', encoding='utf-8') as f:
            json.dump({'phien_ban': tram.PHIEN_BAN}, f)
        self.assertEqual(khoi_dong.ban_moi_so(os.path.join(cu, 'Tram.exe')), 0)       # không lớn hơn bản đang chạy (so số nội bộ): không phải bản mới
        self.assertEqual(khoi_dong.ban_moi_so(os.path.join(GOC, 'khong-co', 'Tram.exe')), 0)


if __name__ == '__main__':
    unittest.main()
