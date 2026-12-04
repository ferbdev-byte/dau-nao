# -*- coding: utf-8 -*-
"""B60: Bàn Việc lên bản mới cả khi cửa sổ luôn mở (lỗi thật 04/12: bàn giữ cửa sổ mở cả ngày, kẹt bản cũ).

Cửa sổ mở: dải Cập nhật ngay / Để sau, không chặn. Tự cập nhật khi không ai thao tác 10 phút, khi Để sau quá 24 giờ hay ngoài giờ làm,
báo trước một phút có Huỷ; không bao giờ khi trang đang dở (bỏ file, ô nhập chưa gửi). Máy chủ thấy bàn thử "chờ cập nhật vì đang mở"."""
from khung import *  # noqa: F401,F403
import inspect  # noqa: E402
from unittest import mock  # noqa: E402
import khoi_dong  # noqa: E402
from thienkhu.phong.ban_thu import BanThu  # noqa: E402


def luc(gio):
    """Một mốc giờ địa phương trong ngày mẫu."""
    return time.mktime((2026, 12, 4, gio, 0, 0, 0, 0, -1))


class DuocTuKhiMo(unittest.TestCase):
    def test_cac_nhanh(self):
        f, now = khoi_dong.duoc_tu_khi_mo, luc(10)
        self.assertFalse(f(now, {'thao_tac_luc': now - 30}))                                   # đang dùng, trong giờ làm
        self.assertTrue(f(now, {'thao_tac_luc': now - 600}))                                   # rời máy 10 phút
        self.assertFalse(f(now, {'thao_tac_luc': now - 600, 'ban_luc': now - 5}))              # đang bỏ file hay gõ dở: không bao giờ
        self.assertFalse(f(now, {'thao_tac_luc': now - 600, 'hoan_toi': now + 60}))            # vừa Để sau, Huỷ
        self.assertFalse(f(now, {'thao_tac_luc': now, 'de_sau_luc': now - 3600}))              # Để sau chưa tới 24 giờ
        self.assertTrue(f(now, {'thao_tac_luc': now, 'de_sau_luc': now - 86400}))              # Để sau quá 24 giờ
        for gio in (19, 22, 6):
            self.assertTrue(f(luc(gio), {'thao_tac_luc': luc(gio)}), gio)                      # ngoài giờ làm
            self.assertFalse(f(luc(gio), {'thao_tac_luc': luc(gio), 'ban_luc': luc(gio)}), gio)
        self.assertFalse(f(luc(7), {}))                                                        # không biết lần thao tác: coi như đang dùng


class NenS(unittest.TestCase):
    def setUp(self):
        cu = dict(giao_dien.S)
        self.addCleanup(lambda: (giao_dien.S.clear(), giao_dien.S.update(cu)))
        for k in ('ban_moi_tu', 'dem_tu', 'de_sau_luc', 'hoan_toi', 'ban_luc', 'thao_tac_luc'):
            giao_dien.S.pop(k, None)


class TuCapNhat(NenS):
    def setUp(self):
        super().setUp()
        self.goi = []
        for ten, gia_tri in (('da_ranh', lambda d: True), ('lam_cap_nhat', lambda tim, d: self.goi.append(tim()) or True)):
            p = mock.patch.object(khoi_dong, ten, gia_tri)
            p.start()
            self.addCleanup(p.stop)

    def chay(self, now):
        with mock.patch.object(khoi_dong.time, 'time', lambda: now):
            return khoi_dong.tu_cap_nhat('moi.exe', 'ban')

    def test_cua_so_dong_thi_thay_ngay(self):
        now = luc(10)
        giao_dien.S.update(xem_luc=now - 60, thao_tac_luc=now)
        self.assertTrue(self.chay(now))
        self.assertEqual(self.goi, ['moi.exe'])

    def test_cua_so_mo_ranh_10_phut_bao_truoc_mot_phut(self):
        now = luc(10)
        giao_dien.S.update(xem_luc=now, thao_tac_luc=now - 700)
        self.assertFalse(self.chay(now))                                  # phút đầu: chỉ bắt đầu đếm ngược
        self.assertEqual((giao_dien.S['dem_tu'], self.goi), (now, []))
        giao_dien.S['xem_luc'] = now + 60
        self.assertTrue(self.chay(now + 60))                              # phút sau vẫn được: thay
        self.assertEqual((giao_dien.S['dem_tu'], self.goi), (0, ['moi.exe']))

    def test_dang_dung_thi_khong_va_quay_lai_thi_thoi_dem(self):
        now = luc(10)
        giao_dien.S.update(xem_luc=now, thao_tac_luc=now - 10)
        self.assertFalse(self.chay(now))
        self.assertEqual((giao_dien.S['dem_tu'], self.goi), (0, []))
        giao_dien.S['thao_tac_luc'] = now - 700
        self.chay(now)
        giao_dien.S.update(xem_luc=now + 60, thao_tac_luc=now + 50)       # người dùng quay lại trong phút đếm ngược
        self.assertFalse(self.chay(now + 60))
        self.assertEqual((giao_dien.S['dem_tu'], self.goi), (0, []))

    def test_huy_trong_luc_dem(self):
        now = luc(20)
        giao_dien.S.update(xem_luc=now, thao_tac_luc=now)
        self.chay(now)
        self.assertEqual(giao_dien.S['dem_tu'], now)                      # ngoài giờ làm: đếm ngược dù đang dùng
        giao_dien.S.update(dem_tu=0, hoan_toi=now + 1800, xem_luc=now + 60)   # bấm Huỷ (cổng de-sau)
        self.assertFalse(self.chay(now + 60))
        self.assertEqual(self.goi, [])

    def test_chua_ranh_thi_khong(self):
        now = luc(22)
        giao_dien.S.update(xem_luc=now - 60, thao_tac_luc=now)
        with mock.patch.object(khoi_dong, 'da_ranh', lambda d: False):
            self.assertFalse(self.chay(now))
        self.assertEqual(self.goi, [])


class CongTrang(NenS):
    """Phía máy: trang kể lần thao tác, việc dở qua header của /api/state; Để sau, Huỷ qua /api/cap-nhat, không cần đăng nhập."""

    def setUp(self):
        super().setUp()
        giao_dien.S.update(thu_muc=tempfile.mkdtemp(dir=TMP), chung='', tac_nhan=[], luong=[], ten='NhanvienD', ban_moi=True, ban_moi_so=200,
                           bat_dau=time.time())
        sv = giao_dien.Sv(('127.0.0.1', 0), giao_dien.H)
        threading.Thread(target=sv.serve_forever, daemon=True).start()
        self.addCleanup(lambda: (sv.shutdown(), sv.server_close()))
        self.goc = 'http://127.0.0.1:%d' % sv.server_address[1]

    def goi(self, duong, body=None, dau=None):
        rq = urllib.request.Request(self.goc + duong, data=None if body is None else json.dumps(body).encode('utf-8'),
                                    headers=dict({'X-Tram': '1', 'Content-Type': 'application/json'}, **(dau or {})))
        with urllib.request.urlopen(rq, timeout=10) as r:
            return json.loads(r.read().decode('utf-8'))

    def test_header_va_de_sau(self):
        t = self.goi('/api/state', dau={'X-Ranh': '700'})['tram']
        self.assertEqual((t['ban_moi'], t['ban_de_sau'], t['tu_sau']), (True, False, 0))
        self.assertAlmostEqual(giao_dien.S['thao_tac_luc'], time.time() - 700, delta=5)
        self.assertNotIn('ban_luc', giao_dien.S)
        self.goi('/api/state', dau={'X-Ranh': 'abc', 'X-Ban': '1'})              # số lạ: coi như vừa có người
        self.assertAlmostEqual(giao_dien.S['thao_tac_luc'], time.time(), delta=5)
        self.assertAlmostEqual(giao_dien.S['ban_luc'], time.time(), delta=5)
        giao_dien.S['dem_tu'] = time.time() - 20
        self.assertTrue(35 <= self.goi('/api/state')['tram']['tu_sau'] <= 41)       # đếm ngược
        self.assertEqual(self.goi('/api/cap-nhat', {'lenh': 'de-sau'}), {'ok': True})   # chưa đăng nhập vẫn bấm được
        t = self.goi('/api/state')['tram']
        self.assertEqual((t['ban_de_sau'], t['tu_sau']), (True, 0))
        dau = giao_dien.S['de_sau_luc']
        self.assertGreater(giao_dien.S['hoan_toi'], time.time() + 1700)
        self.goi('/api/cap-nhat', {'lenh': 'de-sau'})
        self.assertEqual(giao_dien.S['de_sau_luc'], dau)                         # 24 giờ tính từ lần Để sau đầu tiên


class PhatHanhThu(unittest.TestCase):
    def test_may_nay_cho_mo(self):
        d = tempfile.mkdtemp(dir=TMP)
        for gt, mong in ((True, True), ('co', False), (None, False)):
            viet(os.path.join(d, 'may-nay.json'), json.dumps({'v': 1, 'phien_ban': 101, **({} if gt is None else {'cho_cap_nhat': gt})}))
            self.assertIs(hop_thu.may_nay_cho_mo(d, time.time()), mong, gt)
            self.assertNotIn('cho_mo', hop_thu.may_nay(d, time.time()))           # may_nay giữ dạng cũ
        self.assertFalse(hop_thu.may_nay_cho_mo(os.path.join(d, 'khong-co'), time.time()))

    def test_the_va_can_de_y(self):
        tt = {'ban': 200, 'g': 1, 'ban_thu': 'Cuong', 'tt': 'da-dat', 'ly_do': '', 'cho_mo': True}
        the = mien.luot_thu_the(tt, 'Phát hành')
        self.assertEqual(the['pill'], 'Chờ cập nhật')
        self.assertIn('đang mở Bàn Việc nên chờ cập nhật', the['text'])
        self.assertEqual(mien.luot_thu_the(dict(tt, cho_mo=False), 'Phát hành')['pill'], 'Chờ lên')
        tt.update(tt='dung-chua-len', ly_do='chua-len')
        self.assertIn('chờ cập nhật vì đang mở', mien.luot_thu_the(tt, 'Phát hành')['text'])
        w = [x for x in mien.luot_thu_can_de_y(tt, 'Phát hành') if x['ma'] == 'ban-thu-luot']
        self.assertTrue(w and 'chờ cập nhật vì đang mở Bàn Việc' in w[0]['text'], w)
        w = [x for x in mien.luot_thu_can_de_y(dict(tt, cho_mo=False), 'Phát hành') if x['ma'] == 'ban-thu-luot']
        self.assertIn('còn chạy bản cũ', w[0]['text'])

    def test_phong_mang_cho_mo_tu_quan_sat(self):
        luot, qs = {'ban': 200, 'giu_luc': 1.0, 'tt': 'da-dat'}, {'cho_mo': True}
        p = BanThu(quan_sat=lambda now: qs, doc_luot_may_chu=lambda: (luot, 'chinh'), sua_luot=lambda f: (luot, 'chinh'),
                   tep_cai_lech=lambda: False, dat_lai=lambda: None, mo=None, tu_mo_bat=lambda: False, chon=lambda: ('', ''),
                   kiem_so=lambda: None, nhan=lambda m: None, doi_chieu=lambda: None)
        with mock.patch.object(mien, 'luot_thu_trang_thai', lambda *a: {'tt': 'da-dat', 'ban': 200, 'g': 1}):
            self.assertTrue(p.kiem(None, 10)['cho_mo'])
            qs['cho_mo'] = False
            self.assertFalse(p.kiem(None, 10)['cho_mo'])

    def test_ban_viec_ke_cho_cap_nhat(self):
        self.assertIn("d['cho_cap_nhat'] = True", inspect.getsource(khoi_dong.chay_ca))


if __name__ == '__main__':
    unittest.main()
