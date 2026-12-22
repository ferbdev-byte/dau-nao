# -*- coding: utf-8 -*-
"""B155 (B49-2 mục 1): kênh LAN (B44) và Syncthing đi kèm (B49-1) cùng chở một hộp thư thì một tệp có thể về hai lần
(việc đã nhận rồi Syncthing chở lại). Chọn một đường: kênh LAN thông thì dừng Syncthing đi kèm, không thông thì bật lại.
Syncthing người dùng tự cài không bao giờ bị dừng.

Chạy: python van-phong/test_server.py test_b155_chon_duong"""
from khung import *  # noqa: F401,F403
import threading  # noqa: E402
from unittest import mock  # noqa: E402

import kenh  # noqa: E402
import may_cai  # noqa: E402


class KenhGia:
    """Đủ cho kenh.chay: mỗi lượt lấy kết quả kế tiếp trong ket (True thông, False hỏng)."""

    def __init__(self, ket):
        self.ket, self.s, self.dia_chi, self.phien = list(ket), {'the': 'x', 'ma_cc': ''}, '', ''

    def luot(self):
        if not self.ket.pop(0):
            raise kenh.LoiKenh('Không tìm thấy máy chủ trong mạng nội bộ.')


def chay_het(k, **kw):
    dung = threading.Event()

    def cho(t):
        if not k.ket:
            dung.set()
    with mock.patch.object(kenh._DANH, 'wait', cho):
        kenh.chay('x', dung=dung, k=k, **kw)


class KenhChonDuong(unittest.TestCase):
    def test_thong_thi_lan_hong_thi_syncthing(self):
        goi = []
        chay_het(KenhGia([True, True, False, False, True]), doi_duong=lambda noi: goi.append(noi) or 'ok')
        # lượt đầu thông: dừng Syncthing một lần; hỏng: mỗi lượt đều bảo bật (bật lại được thì thôi); thông lại: dừng lại
        self.assertEqual(goi, [True, False, False, True])

    def test_thong_lau_thi_hoi_lai_dinh_ky(self):
        """Lúc mở bật Syncthing chậm hơn lượt kênh đầu (dừng thì 'khong-kem', rồi Syncthing mới lên): không có lần đổi trạng thái nào nữa,
        nên khi thông lâu vẫn hỏi dừng lại mỗi HOI_LAI lượt."""
        goi = []
        chay_het(KenhGia([True] * (2 * kenh.HOI_LAI + 1)), doi_duong=lambda noi: goi.append(noi) or 'ok')
        self.assertEqual(goi, [True, True, True])

    def test_doi_duong_hong_khong_lam_hong_kenh(self):
        ghi = []

        def hong(noi):
            raise OSError('không chạy được syncthing.exe')
        chay_het(KenhGia([True]), doi_duong=hong, ghi=ghi.append)
        self.assertTrue(kenh.KT['noi'])                 # kênh vẫn thông, chỉ ghi nhật ký
        self.assertTrue(any('OSError' in x for x in ghi), ghi)

    def test_ghi_nhat_ky_khi_ket_qua_doi(self):
        ghi, kq = [], iter(['da-dung', 'da-bat', 'dang-chay', 'dang-chay'])
        chay_het(KenhGia([True, False, False, False]), doi_duong=lambda noi: next(kq), ghi=ghi.append)
        self.assertEqual([x for x in ghi if x.startswith('duong')], ['duong-lan: da-dung', 'duong-syncthing: da-bat', 'duong-syncthing: dang-chay'])


class MayGia(may_cai.May):
    def __init__(self, may_chu=False, dang_chay=(), ma=0):
        self.may_chu, self.dang_chay, self.ma, self.goi = may_chu, list(dang_chay), ma, []

    def la_may_chu(self):
        return self.may_chu

    def syncthing_dang_chay(self):
        return self.dang_chay

    def chay_cho(self, argv, env, het_gio):
        self.goi.append(argv)
        if isinstance(self.ma, Exception):
            raise self.ma
        return self.ma


class DungSyncthingKem(unittest.TestCase):
    def setUp(self):
        d = tempfile.mkdtemp(dir=TMP)
        st = os.path.join(d, 'syncthing')
        for ten, gt in (('ST_DIR', st), ('ST_EXE', os.path.join(st, 'syncthing.exe')), ('ST_HOME', os.path.join(st, 'cau-hinh'))):
            p = mock.patch.object(may_cai, ten, gt)
            p.start()
            self.addCleanup(p.stop)
        self.thu_muc = os.path.join(d, 'lam')
        os.makedirs(self.thu_muc)

    def test_dung_dung_ban_di_kem(self):
        may = MayGia(dang_chay=[(12, 'C:/Syncthing/syncthing.exe'), (13, may_cai.ST_EXE)])
        self.assertEqual(may_cai.dung_dong_bo(may), 'da-dung')
        self.assertEqual(may.goi, [[may_cai.ST_EXE, 'cli', '--home=' + may_cai.ST_HOME, 'operations', 'shutdown']])

    def test_khong_dung_syncthing_tu_cai(self):
        may = MayGia(dang_chay=[(12, 'C:/Syncthing/syncthing.exe')])
        self.assertEqual(may_cai.dung_dong_bo(may), 'khong-kem')
        self.assertEqual(may.goi, [])

    def test_may_chu_khong_lam_gi(self):
        may = MayGia(may_chu=True, dang_chay=[(13, may_cai.ST_EXE)])
        self.assertEqual(may_cai.dung_dong_bo(may), 'may-chu')
        self.assertEqual(may.goi, [])

    def test_lenh_dung_hong(self):
        for ma in (1, OSError('x'), TimeoutError('x')):
            self.assertEqual(may_cai.dung_dong_bo(MayGia(dang_chay=[(13, may_cai.ST_EXE)], ma=ma)), 'loi-dung', ma)

    def test_chon_duong(self):
        may = MayGia(dang_chay=[(13, may_cai.ST_EXE)])
        self.assertEqual(may_cai.chon_duong(self.thu_muc, True, may), 'da-dung')
        self.assertEqual(may_cai.chon_duong(self.thu_muc, False, may), 'chua-cai da-ghi')     # không thông: bat_dong_bo như lúc mở


class MayCham(MayGia):
    """Xem tiến trình chậm (powershell thật mất cỡ một giây): hai lời gọi cùng lúc đều thấy chưa có Syncthing nếu không khoá."""

    def syncthing_dang_chay(self):
        r = list(self.dang_chay)
        time.sleep(0.2)
        return r

    def chay_ngam(self, argv, cwd, env, co, im=False):
        self.goi.append(argv)
        self.dang_chay.append((99, may_cai.ST_EXE))

    def cong_tra_loi(self, cong, het_gio=2):
        return True


class HaiLuongCungBat(DungSyncthingKem):
    def test_luc_mo_va_kenh_hong_cung_luc_chi_bat_mot_lan(self):
        """Lúc mở khoi_dong bật Syncthing trong một luồng; lượt kênh đầu hỏng gọi chon_duong(False) cùng lúc: chỉ được một syncthing serve."""
        viet(may_cai.ST_EXE, 'exe')
        may = MayCham()
        with mock.patch.object(may_cai, 'tao_cau_hinh', lambda m: True), mock.patch.object(may_cai, '_cong', lambda t: 8384):
            ls = [threading.Thread(target=may_cai.bat_dong_bo, args=(self.thu_muc, may)),
                  threading.Thread(target=may_cai.chon_duong, args=(self.thu_muc, False, may))]
            for t in ls:
                t.start()
            for t in ls:
                t.join(10)
        self.assertEqual(len([a for a in may.goi if a[1:2] == ['serve']]), 1, may.goi)


class BanViecNoiHaiDuong(unittest.TestCase):
    def test_khoi_dong_trao_chon_duong_cho_kenh(self):
        with open(os.path.join(GOC, 'tram', 'khoi_dong.py'), encoding='utf-8') as f:
            kd = f.read()
        self.assertIn('may_cai.chon_duong', kd)
        self.assertIn("'doi_duong'", kd)


if __name__ == '__main__':
    unittest.main()
