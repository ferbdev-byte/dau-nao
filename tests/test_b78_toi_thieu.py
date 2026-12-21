# -*- coding: utf-8 -*-
"""B78: phiếu phát hành mang 'toi_thieu'. Bàn chạy dưới số đó tự cập nhật ngay khi thấy (bước dừng chờ việc đang chạy xong), không chờ cửa sổ rảnh;
thay hỏng thì trang hiện dải chặn "Cần cập nhật Bàn Việc..." có nút Cập nhật ngay, thử lại sau 5 phút thay vì 30. Máy chủ: đặt bản vào hộp thư ngay,
trang điều hành báo bàn còn dưới mức tối thiểu."""
from khung import *  # noqa: F401,F403
from unittest import mock  # noqa: E402
import khoi_dong  # noqa: E402


def doc_chu(*p):
    with open(os.path.join(GOC, *p), encoding='utf-8') as f:
        return f.read()


class NenB78TT(unittest.TestCase):
    def setUp(self):
        cu = dict(giao_dien.S)
        self.addCleanup(lambda: (giao_dien.S.clear(), giao_dien.S.update(cu)))
        for k in ('ban_moi_tu', 'dem_tu', 'de_sau_luc', 'hoan_toi', 'ban_luc', 'thao_tac_luc', 'bat_buoc', 'xem_luc', 'mo_luc', 'hong', 'dang_cap'):
            giao_dien.S.pop(k, None)
        self.d = tempfile.mkdtemp(prefix='b78tt-', dir=TMP)
        self.addCleanup(shutil.rmtree, self.d, True)
        self.p = os.path.join(self.d, 'Tram.exe')
        self.addCleanup(setattr, tram, 'PHIEN_BAN', tram.PHIEN_BAN)
        tram.PHIEN_BAN = 130

    def phieu(self, **k):
        viet(os.path.join(self.d, 'phien-ban.json'), json.dumps(dict({'sha256': 'a' * 64, 'size': 1, 'phien_ban': 131}, **k)))


class BanDuoiToiThieu(NenB78TT):
    def setUp(self):
        super().setUp()
        self.goi = []
        for ten, gia_tri in (('da_ranh', lambda d: False),
                             ('lam_cap_nhat', lambda tim, d, **k: self.goi.append((tim(), k.get('lai'))) or True)):
            p = mock.patch.object(khoi_dong, ten, gia_tri)
            p.start()
            self.addCleanup(p.stop)

    def chay(self, now):
        with mock.patch.object(khoi_dong.time, 'time', lambda: now):
            return khoi_dong.tu_cap_nhat(self.p, 'ban')

    def test_thay_toi_thieu_thi_cap_nhat_ngay_du_dang_dung(self):
        self.phieu(toi_thieu=131)
        now = time.time()
        giao_dien.S.update(xem_luc=now, mo_luc=now, thao_tac_luc=now, hoan_toi=now + 1800)     # cửa sổ vừa mở, đang gõ, vừa bấm Để sau; trợ lý chưa rảnh
        self.assertTrue(khoi_dong.ban_bat_buoc(self.p))
        self.assertTrue(self.chay(now))
        self.assertEqual(self.goi, [(self.p, 60)])          # B83: hỏng thì thử lại sau 1 phút

    def test_khong_co_hay_da_dat_toi_thieu_thi_theo_luat_cu(self):
        for k in ({}, {'toi_thieu': 130}, {'toi_thieu': '131'}, {'toi_thieu': True}):
            self.phieu(**k)
            self.assertFalse(khoi_dong.ban_bat_buoc(self.p), k)
        now = time.time()
        giao_dien.S.update(xem_luc=now, thao_tac_luc=now)
        self.assertFalse(self.chay(now))
        self.assertEqual(self.goi, [])

    def test_hong_thi_cho_1_phut(self):
        self.phieu(toi_thieu=131)
        now = time.time()
        giao_dien.S['ban_moi_tu'] = now + 60
        self.assertFalse(self.chay(now + 59))
        self.assertTrue(self.chay(now + 60))
        self.assertEqual(len(self.goi), 1)


class ThayHong(NenB78TT):
    def test_lam_cap_nhat_hong_hen_lai_theo_lai(self):
        self.phieu(toi_thieu=131)
        with mock.patch.object(khoi_dong, 'buoc_dung', lambda *a: True), mock.patch.object(khoi_dong, 'cap_nhat', lambda *a: False), mock.patch.object(khoi_dong, '_nha', lambda g: None), \
                mock.patch.object(khoi_dong, '_o', lambda t: os.path.join(self.d, 'khong-co-' + t)):
            now = time.time()
            self.assertFalse(khoi_dong.lam_cap_nhat(lambda: self.p, 'ban', lai=60))
            self.assertAlmostEqual(giao_dien.S['ban_moi_tu'], now + 60, delta=5)
            self.assertFalse(khoi_dong.lam_cap_nhat(lambda: self.p, 'ban'))
            self.assertAlmostEqual(giao_dien.S['ban_moi_tu'], now + 1800, delta=5)

    def test_trang_co_dai_chan(self):
        js = doc_chu('van-phong', 'src', 'ban-viec', 'man', 'cap-nhat.js')
        self.assertIn('t.bat_buoc', js)
        self.assertIn('Cần cập nhật Bàn Việc để dùng kỹ năng và làm việc ở mọi mạng.', js)
        gd = doc_chu('tram', 'giao_dien.py')
        self.assertEqual(gd.count("'bat_buoc': bool(S.get('bat_buoc'))"), 2)       # cả màn khoá lẫn màn chính
        self.assertIn("1800 if not S.get('bat_buoc') else 60", gd)
        kd = doc_chu('tram', 'khoi_dong.py')
        self.assertIn("giao_dien.S['bat_buoc'] = bool(p) and ban_bat_buoc(p)", kd)

    def test_phieu_phat_hanh_ghi_toi_thieu(self):
        self.assertFalse(hasattr(tram, 'TOI_THIEU'))       # B83: không viết tay nữa, phiếu ghi chính số bản vừa phát
        for p in (('cong-cu', 'phat-hanh.py'), ('tram', 'dong_goi.py')):
            self.assertIn("'toi_thieu': tram.PHIEN_BAN", doc_chu(*p), p)


class MayChuB78TT(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix='b78tt-mc-', dir=TMP)
        self.addCleanup(shutil.rmtree, self.d, True)
        self.ch = os.path.join(self.d, 'Chung')
        viet(os.path.join(self.ch, 'Tram.exe'), 'x' * 10)

    def ph(self, **k):
        viet(os.path.join(self.ch, 'phien-ban.json'), json.dumps(dict({'sha256': 'b' * 64, 'size': 10, 'luc': time.time(), 'phien_ban': 132}, **k)))
        return hop_thu.ban_phat_hanh(self.ch)

    def test_doc_va_chep_toi_thieu(self):
        self.assertEqual(self.ph(toi_thieu=131)['toi_thieu'], 131)
        self.assertEqual(self.ph()['toi_thieu'], 0)
        self.assertEqual(self.ph(toi_thieu='x')['toi_thieu'], 0)
        ph = self.ph(toi_thieu=131)
        self.assertTrue(hop_thu.dat_ban_moi(self.d, 'An', self.ch, ph))
        with open(os.path.join(self.d, 'Nhan-vien', 'An', hop_thu.TEN, hop_thu.CAP_NHAT, 'phien-ban.json'), encoding='utf-8') as f:
            self.assertEqual(json.load(f)['toi_thieu'], 131)

    def test_duoi_toi_thieu_thi_dat_ngay(self):
        now = time.time()
        ag = [{'active': True, 'tram': 130}]
        self.assertFalse(hop_thu.can_bu(ag, self.ph(), now))                          # bản thường: chờ 15 phút cho bàn tự lấy qua Chung
        self.assertTrue(hop_thu.can_bu(ag, self.ph(toi_thieu=131), now))              # dưới tối thiểu: đặt ngay
        self.assertFalse(hop_thu.can_bu([{'active': True, 'tram': 131}], self.ph(toi_thieu=131), now))

    def test_can_de_y(self):
        st = [{'name': 'An', 'may_nay': {'ban': 129}}, {'name': 'Binh', 'may_nay': {'ban': 131}}, {'name': 'Chi'}, {'name': 'Dung', 'may_nay': {'ban': 0}}]
        w = mien.duoi_toi_thieu_can_de_y(st, 131)
        self.assertEqual([x['ai'] for x in w], ['An'])
        self.assertIn('An', w[0]['text'])
        self.assertEqual(mien.duoi_toi_thieu_can_de_y(st, 0), [])
        self.assertEqual(mien.duoi_toi_thieu_can_de_y(None, 131), [])
        self.assertIn('mien.duoi_toi_thieu_can_de_y', doc_chu('van-phong', 'thienkhu', 'may_chu', 'bao_cao.py'))


if __name__ == '__main__':
    unittest.main()
